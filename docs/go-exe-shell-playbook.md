# Go + WebView2 单文件 exe 外壳：仿 macOS 标题栏实现手册

> 用途：把本项目已经跑通的「Go 静态二进制 + `//go:embed` 内嵌静态站 + WebView2 独立窗口 + 自绘仿 macOS 标题栏」
> 这套写法，原样搬到别的项目里。本文是**可移植的规格书**，不是本项目的历史台账；
> 本项目的决策记录见 `docs/project.md` 的 D25，实测数字见 §12.13。
>
> 真值来源（改动时以源码为准）：`pack/main.go`、`pack/titlebar.go`、`pack/titlebar_inject.js`、
> `pack/winres/winres.json`、`pack/winres/manifest.xml`、`build.bat`、`build/make_ico.py`。
>
> 目标形态：一个约 10 MB 的绿色单文件 exe，双击即用；无原生标题栏，左上角红黄绿「红绿灯」，
> 居中标题，空白处拖动 / 双击最大化，四边四角热区缩放，Win11 抗锯齿圆角 / Win10 区域裁剪圆角，
> 页面滚动条隐藏；断网、中文路径、含空格目录、端口被占都能启动；关窗即退、无孤儿进程。

---

## 0. 一张图看懂整体架构

```
┌──────────────────────────── MBTI-16.exe（单文件，~10 MB）────────────────────────────┐
│  Go 进程（-H=windowsgui，无控制台）                                                    │
│                                                                                       │
│  ┌─ main.go ─────────────────────────────────────────────────────────────────────┐   │
│  │  main()                                                                        │   │
│  │   ├─ 单实例：CreateMutexW("Local\\<App>-SingleInstance")                        │   │
│  │   │    └─ 已有实例 → EnumWindows 找「同类名+同 exe」窗口 → SW_RESTORE + 置前 → 退出│   │
│  │   ├─ 静态服务：//go:embed all:dist → fs.Sub("dist") → http.FileServer          │   │
│  │   │    ├─ 监听 127.0.0.1:0（系统分配随机端口，天然规避端口占用）                 │   │
│  │   │    └─ 缺失路径回落 404.html（带 404 状态码）；/__ready 探针写日志            │   │
│  │   ├─ WebView2：NewWithOptions{Title,Width,Height,Center,IconId:1,DataPath}    │   │
│  │   ├─ w.Init(readyMarker)            // 页面加载完回敲 /__ready                  │   │
│  │   ├─ w.Bind("__wbOpenAuthor", fn)   // 外链走系统默认浏览器（ShellExecuteW）     │   │
│  │   ├─ installTitleBar(w)             // titlebar.go：子类化窗口过程               │   │
│  │   ├─ w.Bind("__wbWinCmd", tb.command)  // 页面 → Go 的窗口命令通道              │   │
│  │   ├─ w.Init(titleBarScript)         // 注入 titlebar_inject.js（document 创建时）│   │
│  │   ├─ w.Navigate("http://127.0.0.1:<port>/index.html")                          │   │
│  │   └─ w.Run()                       // 消息循环；Destroy → WM_DESTROY 自然退出   │   │
│  └────────────────────────────────────────────────────────────────────────────────┘   │
│                                                                                       │
│  ┌─ WebView2（子进程 msedgewebview2.exe，铺满整个客户区）─────────────────────────┐  │
│  │  站点 dist/（原样，不被 exe 特化）                                              │  │
│  │  ＋ document-start 注入的 titlebar_inject.js：                                  │  │
│  │     <html data-mac="1" data-mac-active="1" data-theme="dark">                  │  │
│  │     <div id="mac-titlebar"> 38px 固定条：红绿灯 + 居中标题                      │  │
│  │     边缘 10px 缩放热区 + 失焦变灰 + 隐藏根滚动条 + 站内 sticky 偏移补偿          │  │
│  └────────────────────────────────────────────────────────────────────────────────┘  │
└───────────────────────────────────────────────────────────────────────────────────────┘
```

**核心分工（路线 A）：Go 管窗口行为，网页层画红绿灯。**
Go 只做 Win32 层面的事（去原生标题栏、圆角、最大化矩形、进入系统移动/缩放循环、下发激活/最大化状态）；
标题栏的视觉与鼠标命中全部在注入脚本里，所以能直接复用站点主题 token、字体、亮暗主题。

**为什么只在 exe 宿主生效**：注入脚本只通过 `w.Init(titlebarScript)` 进 WebView2，
`dist/` 里没有它，浏览器版 / GitHub Pages / 导出的离线报告零影响。

---

## 1. 文件清单（新项目照抄的最小集）

| 文件 | 职责 | 行数量级 |
|---|---|---|
| `pack/main.go` | 单实例、内嵌站点、本地 HTTP、WebView2 窗口、日志与崩溃兜底、错误分级提示 | ~430 |
| `pack/titlebar.go` | 窗口子类化、消息处理、圆角双路径、命令分发、原生拖拽/缩放循环、激活态真值 | ~450 |
| `pack/titlebar_inject.js` | 注入的标题栏 CSS + DOM + 事件 + 激活态同步 + 缩放热区 | ~295 |
| `pack/winres/winres.json` | go-winres 配置：图标 / 版本信息 / manifest | ~35 |
| `pack/winres/manifest.xml` | asInvoker、permonitorv2 DPI、longPathAware、Win10/11 supportedOS | ~25 |
| `pack/rsrc_windows_amd64.syso` | go-winres 生成物，`go build` 只认包目录下这份（`build.bat` 会同步） | 二进制 |
| `pack/go.mod` / `go.sum` | `github.com/jchv/go-webview2`（pin 到 commit）+ `go-winloader` + `x/sys` | — |
| `build/make_ico.py` | 用 PIL 画多尺寸 ico（16…256）+ 导出 512/256 png 给 go-winres | ~120 |
| `build.bat` | 一键：建站 → 同步 dist → 生成资源 → 编译 → 汇总 | ~90 |

Go 版本：1.27.5（`go.mod`）；依赖只有 go-webview2 一条链，纯 Go、无 CGO（`CGO_ENABLED=0`）。

---

## 2. 启动生命周期（main.go 逐段要点）

### 2.1 进程入口与日志

```go
func main() {
    // 日志固定写 %LOCALAPPDATA%\<AppName>\app.log（每次启动覆盖写），用户遇到白屏可直接把 app.log 发来
    homeDir := filepath.Dir(dataDir())
    os.MkdirAll(homeDir, 0o755)
    if f, err := os.OpenFile(filepath.Join(homeDir, "app.log"),
        os.O_CREATE|os.O_WRONLY|os.O_TRUNC, 0o644); err == nil {
        debugLog = f
    }
    logf("start exe=%s", mustSelf())
    logf("dataDir=%s", dataDir())
    // --debug 额外写 %TEMP%\wkx2-mbti.log（追加）
    ...
    if runApp() { return }
    ...
}
```

- `logf` 带毫秒时间戳，同时进 200 行内存环形缓冲 `ringBuf`（崩溃落盘时一并写出）。
- `dumpCrash(kind, msg)`：在 **exe 同级** 写 `启动失败-请把此文件发给开发者.txt`（含事件流 + PANIC 调用栈），
  再 `MessageBoxW` 弹中文提示。绿色版不污染系统目录。
- 失败分三类：`errAlreadyRunning`（静默退出）、`isWebView2Failure`（目录受限 → 弹「复制到桌面/文档/U盘再双击」）、
  其他（弹「界面初始化失败 + 原因 + 装 WebView2 运行时」并 `os.Exit(1)`）。

### 2.2 单实例（命名互斥体 + 按 exe 找窗口）

```go
const mutexName = `Local\WKX2-MBTI-SingleInstance`   // Local\ 前缀：只在本会话生效，多用户互不干扰

func acquireSingle() bool {
    r, _, e := procCreateMutexW.Call(0, 0, uintptr(unsafe.Pointer(name)))
    if r == 0 { return true }                          // 互斥体都建不了：放行启动
    if errno, ok := e.(syscall.Errno); ok && uintptr(errno) == 183 { // ERROR_ALREADY_EXISTS
        if hwnd := findOwnWindow(); hwnd != 0 {
            if iconic, _, _ := procIsIconic.Call(hwnd); iconic != 0 {
                procShowWindow.Call(hwnd, 9)           // SW_RESTORE
            }
            procSetForeground.Call(hwnd)               // 拉到前台
        }
        return false
    }
    mutexHandle = r                                   // 句柄故意不关：随进程退出释放，覆盖整个生命周期
    return true
}
```

- `findOwnWindow()` 用 `EnumWindows` 遍历顶层窗口，条件是 **窗口类名 == "webview"**（go-webview2 注册的类名）
  **且进程 exe 基名相同**（`OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION)` + `QueryFullProcessImageNameW`）。
  **不要按标题匹配**：页面 `<title>` 会被 WebView2 同步改掉。
- 第二个实例静默退出，不弹窗。

### 2.3 内嵌站点 + 随机端口 HTTP

```go
//go:embed all:dist
var embedded embed.FS

func siteHandler() (http.Handler, error) {
    sub, _ := fs.Sub(embedded, "dist")
    files := http.FileServer(http.FS(sub))
    notFound, _ := fs.ReadFile(sub, "404.html")
    return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
        if r.URL.Path == "/__ready" { logf("页面 JS 已执行（渲染成功）"); w.WriteHeader(204); return }
        rel := strings.TrimPrefix(path.Clean("/"+strings.TrimPrefix(r.URL.Path, "/")), "/")
        if rel == "" { rel = "index.html" }
        st, err := fs.Stat(sub, rel)
        if err != nil || st.IsDir() {
            w.Header().Set("Content-Type", "text/html; charset=utf-8")
            w.WriteHeader(http.StatusNotFound)
            w.Write(notFound)
            return
        }
        files.ServeHTTP(w, r)
    }), nil
}

ln, _ := net.Listen("tcp", "127.0.0.1:0")   // 只回环 + 端口 0 让系统分配
go (&http.Server{Handler: handler}).Serve(ln)
```

- **不用 `file://`**：WebView2 下 `file://` 的 localStorage 行为不稳定，而站点的「测试历史」依赖 localStorage。
- 随机端口天然规避「端口被占」，也避免和别的本地服务撞端口。
- 站点侧约束（否则嵌进 exe 后 404）：全部相对路径、**无前导 `/`**、禁 CDN、禁 `fetch()` 取内容、
  字体用本地 woff2 或系统栈。

### 2.4 WebView2 窗口选项

```go
wid, hei := windowSize()          // 期望 1280×860；按屏幕 88% 收口，避免小屏超出工作区
opts := webview2.WebViewOptions{
    Debug:     false,
    AutoFocus: true,
    DataPath:  dataDir(),         // 见 2.5，必须显式指定
    WindowOptions: webview2.WindowOptions{
        Title:  appTitle,         // "WKX2's MBTI｜十六型人格图谱"
        Width:  wid,
        Height: hei,
        Center: true,
        IconId: 1,                // exe 资源第 1 号图标（go-winres RT_GROUP_ICON "#1"）
    },
}
// --noicon 排障开关：IconId = 0
w := webview2.NewWithOptions(opts)
w.Init(readyMarker)               // const readyMarker = `try{fetch('/__ready',{cache:'no-store'})}catch(e){}`
w.Bind("__wbOpenAuthor", openAuthorPage)
if tb := installTitleBar(w); tb != nil {
    w.Bind("__wbWinCmd", tb.command)   // 必须 install 之后再 Bind
}
w.Init(titleBarScript)            // 在 Navigate 之前注入，保证 document 创建时就带上
w.Navigate(url)
w.Run()
```

**顺序很关键**：`NewWithOptions` → `Init(readyMarker)` → `Bind` → `installTitleBar` → `Bind("__wbWinCmd")`
→ `Init(titleBarScript)` → `Navigate` → `Run`。

### 2.5 WebView2 用户数据目录（必须显式指定）

```go
func dataDir() string {
    base := os.Getenv("LOCALAPPDATA")
    if base == "" { base = os.Getenv("APPDATA") }
    if base == "" { base = os.TempDir() }
    return filepath.Join(base, "WKX2MBTI", "WebView2")
}
```

不指定时 WebView2 会在 exe 同级建 `<exe名>.exe.WebView2`，两个坑：

1. exe 放在含撇号 / 空格 / 中文的目录（本项目目录就叫 `WKX2's MBTI`）会让
   `CreateCoreWebView2Controller` 回调返回空对象，**实测直接 panic**；
2. localStorage 跟着 exe 位置跑，换个目录就「丢历史」。

放到 `%LOCALAPPDATA%\<AppName>\WebView2` 后：exe 随便挪，历史仍在。

### 2.6 关闭语义（硬约束）

- **禁止 `Terminate()`**（`pack.policy` 规则会扫源码）：实测 `Terminate()` 后窗口消失但进程常驻。
- 用户点 X：库内 `WM_CLOSE → DestroyWindow → WM_DESTROY`，消息循环自然结束。
- 程序内部关窗：`w.Dispatch(func(){ w.Destroy() })`（标题栏关闭按钮即走这条）。
- 退出后不应残留 `msedgewebview2` 进程。

### 2.7 绿色版约束

不写注册表、不落配置文件；只在 `%LOCALAPPDATA%\<AppName>\` 写 `app.log` 与 WebView2 缓存。

---

## 3. 标题栏 Go 侧（titlebar.go）

### 3.1 安装：子类化窗口过程

```go
func installTitleBar(w webview2.WebView) *titleBar {
    hwnd := uintptr(w.Window())
    if hwnd == 0 { return nil }
    t := &titleBar{w: w, hwnd: hwnd, active: true}
    // 初始 active / zoomed 从系统读一次（IsZoomed / GetForegroundWindow）
    ...
    // 圆角：Win11 走 DWM；Win10 等走 SetWindowRgn
    win11CornerAvailable = isWin11OrLater()          // ntdll!RtlGetVersion，build >= 22000
    if win11CornerAvailable {
        var pref int32 = 2                            // DWMWCP_ROUND
        procDwmSetAttr.Call(hwnd, 33 /*DWMWA_WINDOW_CORNER_PREFERENCE*/,
            uintptr(unsafe.Pointer(&pref)), 4)
    } else {
        t.roundByRegion = true
    }
    orig, _, err := procSetWindowLongPtrW.Call(hwnd, ^uintptr(3) /*GWLP_WNDPROC*/, tbWndProcCallback)
    if orig == 0 { logf("标题栏子类化失败：%v", err); return nil }
    origWndProc = orig
    curTitleBar = t
    // 已创建好的窗口不会自己重算非客户区：发一次 SWP_FRAMECHANGED 触发 WM_NCCALCSIZE
    procSetWindowPos.Call(hwnd, 0, 0, 0, 0, 0,
        0x0001|0x0002|0x0004|0x0010|0x0020 /*NOSIZE|NOMOVE|NOZORDER|NOACTIVATE|FRAMECHANGED*/)
    t.applyCorners()
    logf("标题栏已安装（仿 macOS，hwnd=%#x，圆角=%s）", hwnd, cornerMode)
    return t
}
```

- 全程只用 `syscall.NewLazyDLL` 手写 Win32 调用（`user32` / `gdi32` / `ntdll` / `dwmapi` / `kernel32` / `shell32`），
  不依赖 `golang.org/x/sys` 的版本演进，避免与 go-webview2 自带的 x/sys 版本要求打架。
- 窗口过程回调 `syscall.NewCallback(titleBarWndProc)`，函数内 `defer recover()` 兜住 panic 只记日志。
- `curTitleBar` / `origWndProc` 是包级变量（单窗口应用够用）。

### 3.2 窗口过程处理的消息

| 消息 | 值 | 处理 | 为什么 |
|---|---|---|---|
| `WM_NCCALCSIZE` | 0x0083 | `wp != 0` 时 **返回 0**，客户区 = 整窗；若已最大化，把 `rgrc[0]` 夹回所在显示器 `rcWork` | 去掉原生标题栏与非客户区；最大化时系统给的窗口矩形比工作区四周各外扩 8px（thick-frame 固有行为），不收会让客户区压住任务栏 8px |
| `WM_GETMINMAXINFO` | 0x0024 | `applyWorkAreaMax`：`MaxPosition = rcWork.Left-Top` 相对 `rcMonitor`，`MaxSize = rcWork 宽高` | 无边框窗口最大化默认盖住任务栏；多显示器按 `MonitorFromWindow(hwnd, MONITOR_DEFAULTTONEAREST)` 算 |
| `WM_ACTIVATE` | 0x0006 | `active = wp&0xffff != 0`，变化时 `evalBool("__macSetActive", active)` | 红绿灯失焦变灰 |
| `WM_SIZE` | 0x0005 | 重读 `IsZoomed`，变化时 `evalBool("__macSetZoomed", zoomed)`；并 `applyCorners()` | 最大化/还原状态 + Win10 区域圆角随尺寸重建 |
| `WM_DPICHANGED` | 0x02E0 | `applyCorners()` | 跨 DPI 显示器时按新 DPI 重算圆角半径 |
| `WM_NCDESTROY` | 0x0082 | 还原原窗口过程（`SetWindowLongPtrW(hwnd, GWLP_WNDPROC, orig)`），`origWndProc = 0` | 子类化收尾 |

其余消息一律 `CallWindowProcW(origWndProc, hwnd, msg, wp, lp)` 转发。
`lpPtr(lp)` 把 LPARAM 位模式还原为 `unsafe.Pointer`（`*(*unsafe.Pointer)(unsafe.Pointer(&lp))`），
避免 `go vet` 的 unsafeptr 误报。

### 3.3 窗口命令通道（页面 → Go）

`w.Bind("__wbWinCmd", tb.command)` 暴露给页面，**回调不在 UI 线程**，一律 `t.w.Dispatch(...)` 回 UI 线程：

| 命令 | 动作 |
|---|---|
| `close` | `t.w.Destroy()`（沿用 D4：`WM_CLOSE→DestroyWindow` 自然退出，不 `Terminate`） |
| `min` | `ShowWindow(hwnd, SW_MINIMIZE=6)` |
| `max` | `IsZoomed ? ShowWindow(SW_RESTORE=9) : ShowWindow(SW_MAXIMIZE=3)` |
| `drag` | `systemLoop(HTCAPTION=2)` |
| `resize:left/right/top/bottom/top-left/top-right/bottom-left/bottom-right` | `systemLoop(HTLEFT=10 … HTBOTTOMRIGHT=17)` |
| `sync` | `syncState()`：重算激活 + 最大化并下发页面 |

```go
func (t *titleBar) systemLoop(ht uintptr) {
    if ht != htCaption {
        if z, _, _ := procIsZoomed.Call(t.hwnd); z != 0 { return } // 最大化时不允许边缘缩放
    }
    var pt winPoint
    procGetCursorPos.Call(uintptr(unsafe.Pointer(&pt)))
    lp := uintptr(uint16(pt.X)) | uintptr(uint16(pt.Y))<<16      // MAKELPARAM 的坐标
    procReleaseCapture.Call()
    procSendMessageW.Call(t.hwnd, wmNCLButtonDown, ht, lp)        // 进入系统原生移动/缩放循环
}
```

**为什么拖拽/缩放要绕「页面 JS → Go」而不是父窗口 `WM_NCHITTEST`**：
WebView2 子窗口铺满整个客户区，鼠标命中的是子窗口，父窗口收不到 `WM_NCHITTEST`。
页面捕获后发命令回 Go，用 `ReleaseCapture + SendMessage(WM_NCLBUTTONDOWN, HTCAPTION/HT*)`
进入系统原生 NC 循环 —— 保留 Aero Snap、双击最大化、系统动画，手感与原生标题栏一致。

### 3.4 激活态判定（唯一权威来源 = 系统真值）

踩过的坑：页面 `window` 的 `focus` / `blur` 与真实窗口激活态不一致
（WebView2 内点击页面内容、DOM 焦点在按钮/链接间移动、原生拖动/缩放循环结束都会乱触发），
而且站内翻页不触发新的 `WM_ACTIVATE`。所以：

```go
// 系统真值：GetForegroundWindow 等于宿主，或其 GA_ROOT 祖先等于宿主
func (t *titleBar) activeNow() bool {
    fg, _, _ := procGetForegroundWin.Call()
    if fg == 0 { return false }
    if fg == t.hwnd { return true }
    root, _, _ := procGetAncestor.Call(fg, 2 /*GA_ROOT*/)
    return root == t.hwnd
}

func (t *titleBar) syncState() {
    t.active = t.activeNow()
    logf("标题栏 sync → active=%v（前台=%#x 宿主=%#x）", t.active, fg, t.hwnd)
    t.evalBool("__macSetActive", t.active)
    t.zoomed = IsZoomed(t.hwnd)
    t.evalBool("__macSetZoomed", t.zoomed)
}
```

`evalBool` 拼一句 `try{window.<fn>&&window.<fn>(<bool>)}catch(e){}`，经 `w.Dispatch → w.Eval` 执行。

### 3.5 圆角双路径

| 系统 | 判定 | 手段 | 特点 |
|---|---|---|---|
| Win11 22000+ | `ntdll!RtlGetVersion` 取真实 build（不受 manifest 兼容性声明影响） | `DwmSetWindowAttribute(hwnd, DWMWA_WINDOW_CORNER_PREFERENCE=33, 2)` | 自带抗锯齿；最大化自动去圆角 |
| Win10 等 | 其余 | `SetWindowRgn` + `CreateRoundRectRgn(0, 0, w+1, h+1, 2r, 2r)` | 边缘无抗锯齿，但形状是真圆角 |

- 半径 `10 DIP`（macOS 11+ 窗口圆角约 10pt），`GetDpiForWindow` 缩放：
  `r = (10*dpi + 48) / 96`，下限 4。
- `applyCorners()` 规则：最小化跳过（避免拿 -32000 图标坐标建区域）；最大化传 `NULL` 区域清空；
  普通态按 `GetWindowRect` 当前尺寸重建。`SetWindowRgn` 失败要 `DeleteObject(rgn)`（成功后所有权归系统，不能再删）。
- 安装日志标注 `圆角=DWM` / `圆角=SetWindowRgn`，便于排查。

---

## 4. 注入脚本（titlebar_inject.js）

由 `//go:embed titlebar_inject.js` + `w.Init(titleBarScript)` 在 document 创建时注入。

### 4.1 约定（与 Go 侧对齐）

| 项 | 约定 |
|---|---|
| 窗口命令 | `window.__wbWinCmd('close' \| 'min' \| 'max' \| 'drag' \| 'resize:<edge>' \| 'sync')` |
| 状态回调 | `window.__macSetActive(bool)` / `window.__macSetZoomed(bool)`（由 Go 调） |
| 宿主标记 | `<html data-mac="1">`，激活态 `<html data-mac-active="1\|0">` |
| 标题栏高度 | 38px，只影响 CSS 占位，Go 不参与鼠标命中（命中全在网页里） |
| 缩放热区 | `var EDGE = 10;`（CSS px，四边四角同宽） |
| 只作用顶层 | `if (window.top !== window) return;` |

### 4.2 视觉规格（照抄值）

| 元素 | 规格 |
|---|---|
| 条高 | `--wb-tb-h: 38px`，`position: fixed; top: 0; left: 0; right: 0; z-index: 2147483000` |
| 条底 | `var(--ds-psyche-header, rgba(16,16,22,.82))` + `backdrop-filter: blur(24px) saturate(160%)`（含 `-webkit-` 前缀）+ 底部 `1px solid var(--ds-psyche-border, rgba(128,128,128,.22))` |
| 内边距 | `0 12px 0 10px`，`display:flex; align-items:center`，`user-select:none; cursor:default` |
| 红绿灯 | 每颗按钮热区 `20×20`，内部圆点 `12×12`；三颗中心 `x = 20 / 40 / 60`，`y = 19` |
| 圆点颜色 | 关闭 `#ff5f57`，最小化 `#febc2e`，缩放 `#28c840` |
| 圆点质感 | `border-radius:50%`；`box-shadow: inset 0 0 0 .5px rgba(0,0,0,.20), inset 0 .5px 0 rgba(255,255,255,.22), 0 .5px 1px rgba(0,0,0,.18)` |
| 悬停符号 | 整组 `.mac-lights:hover` 时三颗同时浮现 × / − / ⤢（12×12 SVG，`opacity 0→1`，`.12s`）；**失焦时不出符号** |
| 按下 | `.mac-light:active .mac-dot{ filter: brightness(.82) }` |
| 失焦变灰 | 暗色 `#4c4e58`（`html[data-mac="1"][data-mac-active="0"]`），亮色 `#d3cfc8`（`[data-theme="light"]` 覆盖 `--wb-dot-off`）；失焦时阴影收成 `inset 0 0 0 .5px rgba(0,0,0,.12)` |
| 居中标题 | 绝对定位 `left:50%; transform:translateX(-50%)`；`font-size:13px; font-weight:600; letter-spacing:.01em; opacity:.86`；`max-width:44%` 溢出省略；`pointer-events:none`；色 `var(--wb-tb-text)` = `var(--ds-color-text-secondary, rgba(200,200,210,.85))`；字体 `var(--ds-font-display, system-ui, sans-serif)` |
| 焦点环 | `.mac-titlebar button:focus-visible{ outline:2px solid var(--ds-focus-ring,#6799fe); outline-offset:-2px; border-radius:50% }` |
| 宿主变量 | `--wb-tb-h: 38px`、`--wb-tb-border`、`--wb-tb-text`、`--wb-dot-off`，都带 fallback，站点无主题 token 也能用 |

三颗圆点内嵌的 SVG（stroke/fill 色值写死，深色符号压在彩色圆上）：

```html
<!-- 关闭 × -->
<svg class="mac-glyph" viewBox="0 0 12 12" aria-hidden="true"><path d="M3.3 3.3l5.4 5.4M8.7 3.3 3.3 8.7" stroke="#4d0000" stroke-opacity=".66" stroke-width="1.15" stroke-linecap="round" fill="none"/></svg>
<!-- 最小化 − -->
<svg class="mac-glyph" viewBox="0 0 12 12" aria-hidden="true"><path d="M3 6h6" stroke="#4d3300" stroke-opacity=".68" stroke-width="1.15" stroke-linecap="round" fill="none"/></svg>
<!-- 缩放 ⤢ -->
<svg class="mac-glyph" viewBox="0 0 12 12" aria-hidden="true"><path d="M2.8 2.8h4.6L2.8 7.4ZM9.2 9.2H4.6L9.2 4.6Z" fill="#004400" fill-opacity=".62"/></svg>
```

### 4.3 DOM 结构

```
<body>
  <div id="mac-titlebar" class="mac-titlebar" role="presentation">   ← insertBefore(body.firstChild)
    <div class="mac-lights" role="group" aria-label="窗口控制">
      <button type="button" class="mac-light mac-close" data-mac-cmd="close" aria-label="关闭" title="关闭"><span class="mac-dot">svg</span></button>
      <button type="button" class="mac-light mac-min"   data-mac-cmd="min"   aria-label="最小化" title="最小化">…</button>
      <button type="button" class="mac-light mac-zoom"  data-mac-cmd="max"   aria-label="最大化 / 还原" title="最大化 / 还原">…</button>
    </div>
    <div class="mac-title">WKX2's MBTI｜十六型人格图谱</div>
  </div>
  …站点原内容…
</body>
```

样式以 `<style id="mac-titlebar-style">` 一次性追加到 `head || documentElement`。
document-start 时 `documentElement` 可能还没建好：用 `MutationObserver` 等它出现后立刻补样式（赶在首绘前）。

### 4.4 交互逻辑

- **按钮**：`bar` 上委托 `click` → `closest('.mac-light')` → 读 `data-mac-cmd` → `sendCmd(cmd)` → `btn.blur()`。
- **拖动 / 双击**：`bar` 上 `mousedown`（仅左键、非按钮）→ `e.preventDefault()`；
  `e.detail === 2` 发 `max`，`e.detail === 1` 发 `drag`。
- **边缘缩放**：`document` 捕获阶段 `mousemove` → `edgeDir(x, y, innerWidth, innerHeight)`；
  `mousedown`（左键）命中热区 → `preventDefault + stopPropagation` → `sendCmd('resize:' + dir)`。
  - `edgeDir`：`x < 10` 左、`x >= w-10` 右、`y < 10` 上、`y >= h-10` 下，四角优先；
    最大化（`zoomed`）时直接返回空。
  - 光标：动态 `<style id="mac-cursor-style">` 写 `*{cursor:<dir>!important}`（保证压在按钮/链接上也显示缩放光标），
    无热区时清空；`mouseout` 且 `relatedTarget` 为空时清除。
  - 方向 → 光标：`left/right → ew-resize`，`top/bottom → ns-resize`，`top-left/bottom-right → nwse-resize`，
    `top-right/bottom-left → nesw-resize`。
- **激活态同步**（2026-12-26 修复后）：
  - Go 是唯一权威来源。`window.__macSetActive = hostSetActive`：置 `hostActiveKnown = true`，
    写 `sessionStorage['<app>.active']`，再 `setActive(v)`。
  - `mount()` 初始值：先读 `sessionStorage` 缓存（翻页瞬间不闪灰），没有才用 `document.hasFocus()` 兜底；
    随后立刻 `sendCmd('sync')` 向 Go 要一次真值。
  - `window` 的 `focus` / `blur` **仅在 `!hostActiveKnown` 时**才改状态，且每次都要 `sendCmd('sync')`；
    `visibilitychange` 变可见也发 `sync`。
- **最大化时**：`__macSetZoomed(true)` 清掉缩放光标，`edgeDir` 一律返回空。

### 4.5 站点侧适配（让页面让出 38px）

注入 CSS 统一用 `html[data-mac="1"]` 前缀，不污染浏览器版：

```css
html[data-mac="1"] body{ padding-top: var(--wb-tb-h); }
/* 隐藏根滚动条（仿 macOS 覆盖式：不占宽度、不可见；滚轮/键盘/触控板/拖选仍可滚动）
   只作用于根滚动条，站内横向滚动容器（如 .table-scroll）保持原样 */
html[data-mac="1"]{ scrollbar-width: none; -ms-overflow-style: none; }
html[data-mac="1"]::-webkit-scrollbar{ width: 0; height: 0; display: none; }
/* 站内 sticky 顶栏、进度条、TOC、锚点偏移同步下移 */
html[data-mac="1"] .site-header{ top: var(--wb-tb-h); }
html[data-mac="1"] .scroll-progress{ top: var(--wb-tb-h); }
html[data-mac="1"] .toc-inner{ top: calc(var(--ds-header-h) + var(--wb-tb-h) + var(--ds-space-5)); }
html[data-mac="1"] .toc-chips{ top: calc(var(--ds-header-h-mobile) + var(--wb-tb-h)); }
html[data-mac="1"] .sec{ scroll-margin-top: calc(var(--ds-header-h) + var(--wb-tb-h) + 56px); }
html[data-mac="1"] .q{ scroll-margin-top: calc(var(--ds-header-h) + var(--wb-tb-h) + 24px); }
html[data-mac="1"] .result{ scroll-margin-top: calc(var(--ds-header-h) + var(--wb-tb-h) + 32px); }
html[data-mac="1"] .cog-block{ scroll-margin-top: calc(var(--ds-header-h) + var(--wb-tb-h) + 16px); }
html[data-mac="1"] .skip-link:focus{ top: calc(var(--wb-tb-h) + var(--ds-space-3)); }
```

**移植到新项目时**：把 `.site-header` / `.scroll-progress` / `.toc-inner` 等换成新项目的选择器；
没有的选择器直接删。原则：**凡是 `position: sticky/fixed` 贴顶的、以及锚点 `scroll-margin-top` 的，都要加 38px**。
如果站点有顶部加载条，记得让它 `top: var(--wb-tb-h, 0px)`。

---

## 5. 资源：图标 / 版本信息 / manifest

### 5.1 图标（`build/make_ico.py`）

- 用 PIL 画：1024 超采样 → 圆角方底 + 竖向渐变 → 外发光 → 主体 → 高光 → 中心孔 → 导出 ico 多尺寸
  `[16, 20, 24, 32, 40, 48, 64, 96, 128, 256]`；同时导出 `app-512.png` / `app-256.png`
  （go-winres 只吃 png 且 ≤256）。
- exe 图标不能吃 `currentColor` / `var()`，色值写死成设计 token 的值。

### 5.2 `winres.json`

```json
{
  "RT_GROUP_ICON": { "#1": { "0000": ["../../build/assets/ico/app-256.png"] } },
  "RT_VERSION": { "#1": { "0000": {
      "fixed": { "file_version": "1.4.0.0", "product_version": "1.4.0.0" },
      "info": { "0409": {
          "CompanyName": "WKX2", "FileDescription": "WKX2's MBTI - 十六型人格图谱",
          "FileVersion": "1.4.0", "InternalName": "MBTI-16",
          "LegalCopyright": "…", "OriginalFilename": "MBTI-16.exe",
          "ProductName": "WKX2's MBTI", "ProductVersion": "1.4.0" } } } } },
  "RT_MANIFEST": { "#1": { "0000": "manifest.xml" } }
}
```

`IconId: 1` 对应的就是 `RT_GROUP_ICON "#1"`。版本号发版时记得同步升。

### 5.3 `manifest.xml`

- `requestedExecutionLevel level="asInvoker"`（不要求管理员）。
- `dpiAware=true/pm` + `dpiAwareness=permonitorv2`（否则 125%/150% 缩放下窗口发虚、圆角半径算错）。
- `longPathAware=true`。
- `supportedOS`：Win8.1 `{1f676c76-80e1-4239-95bb-83d0f6d0da78}` + Win10/11 `{8e0f7a12-bfb3-4fe8-b9a5-48fd50a15a9a}`。
- 注意：manifest 里声明 Win10 兼容会让 `GetVersionEx` 报假版本，所以圆角判定用 `ntdll!RtlGetVersion`。

---

## 6. 构建链（build.bat）

```
1/5  python build\build.py                     # 重新生成站点 dist\（含自检）
2/5  robocopy dist pack\dist /MIR /NFL /NDL /NJH /NJS /NP   # 镜像给 embed（errorlevel >= 8 才失败）
3/5  go-winres make --in winres.json --out rsrc --arch amd64 # 可选：没装就沿用已有 syso
     copy /y pack\winres\rsrc_windows_amd64.syso pack\rsrc_windows_amd64.syso
4/5  go build -trimpath -buildvcs=false -ldflags "-H=windowsgui -s -w" -o "..\MBTI-16.exe" .
5/5  打印体积 + 路径
```

- 环境变量：`GOPROXY=https://goproxy.cn,direct`、`GOTOOLCHAIN=local`、`CGO_ENABLED=0`；
  支持本机便携 Go（`D:\Dev\Go\go\bin\go.exe`、`D:\Dev\gopath`、`D:\Dev\gocache`）优先，其次 PATH。
- `-H=windowsgui` 隐藏控制台；`-s -w` 去符号表减体积；`-trimpath` 去本机路径。
- `go build` **只嵌入包目录（pack/）下的 `.syso`**，所以第 3 步要 copy 到 `pack/`。
- 产物只在项目根一份（`MBTI-16.exe`），`build.bat --nopause` 供自动化调用。
- 热编译（只改 Go/注入脚本）：进 `pack\` 直接 `go build`，约 4 秒。
- 体积参考：~10 MB（24 页站点 + 资源全内嵌）；预算 ≤ 12 MB。

---

## 7. 坑与禁忌（每一条都是踩过的）

| # | 坑 | 正确做法 |
|---|---|---|
| 1 | `w.Terminate()` 关窗后进程常驻 | 只走 `Dispatch + Destroy()`；`pack.policy` 规则扫源码禁 `Terminate(` |
| 2 | `file://` 下 localStorage 不稳定 | 起 `127.0.0.1:0` 本地 HTTP，随机端口 |
| 3 | 不指定 `DataPath`：中文/撇号路径下 WebView2 controller 回调 nil → panic；且历史随 exe 位置丢 | 固定 `%LOCALAPPDATA%\<AppName>\WebView2` |
| 4 | 目录带沙箱 ACL 时 WebView2 起不来（连子进程一起降权） | 不转投副本、不留副本；检测到这类失败直接弹中文指引让用户复制到桌面/文档/U盘 |
| 5 | 无边框窗口最大化盖住任务栏 | `WM_GETMINMAXINFO` 定 `rcWork` + `WM_NCCALCSIZE(wp≠0)` 把客户区夹回 `rcWork`（系统给的最大化矩形外扩 8px） |
| 6 | 子类化后原生标题栏还在 | 补一次 `SetWindowPos(SWP_FRAMECHANGED)` 触发 `WM_NCCALCSIZE` 重算 |
| 7 | Win10 上 `DWMWA_WINDOW_CORNER_PREFERENCE` 调用成功但无效 | 用 `RtlGetVersion` build 判定，Win10 走 `SetWindowRgn` 区域裁剪 |
| 8 | 页面 `focus/blur` 判激活时准时不准；站内翻页不触发 `WM_ACTIVATE` | 系统真值为唯一权威（`GetForegroundWindow`/`GetAncestor(GA_ROOT)`/`WM_ACTIVATE`）；页面 `focus/blur` 只兜底且每次都 `sync`；`sessionStorage` 缓存防翻页闪灰 |
| 9 | 窗口类名匹配 vs 标题匹配 | 按类名 `"webview"` + 同 exe 基名找已有窗口，别用标题（会被页面 `<title>` 改） |
| 10 | 边缘缩放热区 5px 太窄难瞄 | `EDGE = 10`（按用户反馈放大） |
| 11 | 滚动条占 17px、样式与 macOS 不符 | 只隐藏根滚动条，站内横向滚动容器不动 |
| 12 | `SetWindowRgn` 失败后区域句柄泄漏 | 失败才 `DeleteObject(rgn)`；成功后所有权归系统，不能再删 |
| 13 | 最小化时拿 -32000 坐标建区域 | `applyCorners` 遇 `IsIconic` 直接返回 |
| 14 | 站点有前导 `/` 路径或 CDN | 内嵌后必 404；全相对路径、零外部请求 |
| 15 | 注入脚本被浏览器版加载 | 只走 `w.Init(titleBarScript)`，不进 `dist/` |

---

## 8. 移植到新项目：适配清单

把三个源文件复制到新项目 `pack/`，按下表逐项替换（其余逻辑原样保留）：

| 位置 | 常量 / 符号 | 本项目值 | 新项目要改什么 |
|---|---|---|---|
| `main.go` | `appTitle` | `WKX2's MBTI｜十六型人格图谱` | 新应用名（与注入脚本 `TITLE` 保持一致，两处都要改） |
| `main.go` | `mutexName` | `Local\WKX2-MBTI-SingleInstance` | `Local\<新App>-SingleInstance` |
| `main.go` | `dataDir()` 末段 | `WKX2MBTI` | `%LOCALAPPDATA%\<新App>` |
| `main.go` | `wantW/wantH` | `1280 × 860` | 按站点设计宽度；保留 88% 收口 |
| `main.go` | `openAuthorPage` URL | `https://wwkkx2.github.io` | 新项目主页（或删掉这个 Bind） |
| `main.go` | `dumpCrash` 首行 / 错误文案 | `WKX2's MBTI 启动失败` / `MBTI-16.exe` | 新应用名 / exe 名 |
| `main.go` | `siteHandler` 的 `"dist"` | `dist` | 内嵌目录名（`//go:embed all:dist` 同步改） |
| `titlebar_inject.js` | `TITLE` | `WKX2's MBTI｜十六型人格图谱` | 新应用名 |
| `titlebar_inject.js` | `--wb-tb-h` 等变量 fallback | 暗 `rgba(16,16,22,.82)` | 新站点主题色；有 `--ds-*` 主题 token 时留 fallback 即可 |
| `titlebar_inject.js` | 失焦灰 `--wb-dot-off` | `#4c4e58` / `#d3cfc8` | 一般不用改（macOS 中性灰） |
| `titlebar_inject.js` | 站点偏移补偿选择器 | `.site-header` / `.scroll-progress` / `.toc-inner` … | 换新项目的选择器，没有的删 |
| `titlebar_inject.js` | `sessionStorage` 键 | `wkx2mac.active` | `<app>mac.active`（避免同源冲突，虽然端口随机一般不会撞） |
| `winres.json` | 版本 / 公司 / 文件名 / 描述 | `1.4.0` / `WKX2` / `MBTI-16` | 新项目信息 |
| `manifest.xml` | `assemblyIdentity name` / `description` | `WKX2.MBTI` | 新项目标识 |
| `build.bat` | 产物名 / 路径 / Go 便携路径 | `MBTI-16.exe` / `D:\Dev\Go` | 新 exe 名；`pack\dist` 镜像路径 |
| `make_ico.py` | 图形与配色 | 四角星 + `#6799FE` | 新图标 |

**不要改的**（这些是经过实测的通用部分）：子类化与消息处理、`systemLoop`、`applyWorkAreaMax`、
圆角双路径、`activeNow/syncState`、`EDGE=10`、红绿灯尺寸/颜色/悬停符号、`sync` 协议、`DataPath` 策略、关闭语义。

**新项目若没有亮暗双主题**：保留 `html[data-mac="1"][data-theme="light"]` 那条覆盖也不碍事（不命中就不生效），
或直接删掉亮色那条。

**新项目若站点不是多页而是 SPA**：注入脚本与多页无关，`mount()` 只跑一次；
但若 SPA 自己改 `<title>`，标题栏标题不会跟着变（注入脚本用固定 `TITLE`），需要的话在路由变化时同步 `.mac-title` 的 textContent。

---

## 9. 验收清单（可测项）

**构建**
- [ ] `go vet ./...` 通过；`node --check pack/titlebar_inject.js` 通过
- [ ] `build.bat --nopause` 全链通过；`dist` 与 `pack/dist` 逐文件 SHA-256 一致
- [ ] 二进制内嵌最新页面（体积在预算内，~10 MB）

**窗口行为**（`D:\TempRun\` 副本 + PrintWindow + UI Automation）
- [ ] 普通态：原生标题栏消失，客户区 = 窗口尺寸（如 1280×792），页面 `body` padding-top = 38px
- [ ] 最大化：`IsZoomed=True`，客户区 = 显示器工作区（**不盖任务栏**）；还原回到原尺寸
- [ ] 最小化：`IsIconic=True`，`ShowWindow(SW_RESTORE)` 能恢复
- [ ] 关闭（点红点）：进程退出，`app.log` 有「消息循环正常退出」，残留 `msedgewebview2` 进程 0 个
- [ ] 失焦：三圆变灰（暗 `rgb(76,78,88)`）；重新激活恢复三色
- [ ] 再双击同一 exe：进程数仍 1、窗口数仍 1，已有窗口被拉到前台
- [ ] 中文 + 空格目录可运行；断网可运行
- [ ] 圆角：Win10 用 `GetWindowRgn` 返回 COMPLEXREGION + `PtInRegion` 采样（四角端点在外、内侧 10px 在内、边中点在内）；最大化后无区域、还原后恢复；改窗口尺寸后区域随新尺寸重建
- [ ] 滚动条消失且可滚动（UIA `ScrollPattern.SetScrollPercent`）

**脚本交互**（无头 Chromium CDP 加载真实 `titlebar_inject.js` 的隔离页）
- [ ] 条高 38、三圆中心 x=20/40/60 y=19、直径 12、标题中心 x=视口宽/2、字号 13
- [ ] 悬停 `.mac-lights` → 三符号 `opacity 1`；移开 → 0；失焦悬停 → 0
- [ ] 按钮发 `close` / `min` / `max`；空白处单击 → `drag`，双击 → `max`
- [ ] 八方向热区（边界内 1px）→ 对应光标 + 对应 `resize:*` 命令；边界外 1px 无；内部无
- [ ] `__macSetZoomed(true)` 后边缘无光标无命令
- [ ] 失焦暗/亮灰值正确；失焦时按钮仍可发命令
- [ ] `__macSetActive(false)` 写缓存；此后 `focus`/`blur` 不覆盖状态只发 `sync`；reload 沿用缓存再 `sync`
- [ ] 亮色主题：条底 `rgba(248,245,238,0.84)`、标题色 `rgb(90,95,115)`、三色圆不变

**未能在本机验证、需新环境确认**
- Win11 DWM 抗锯齿圆角（本机是 Win10 19044）
- 真实鼠标拖动 / 边缘缩放 / 双击最大化的手感（`systemLoop` 只经代码审查 + 编译 + 同通道命令验证）

---

## 10. 给另一个项目的 Agent 的提示词模板

```text
请给这个项目做一个 Windows 单文件 exe 外壳，形态参照 D:/AI/Deepseekharness/WKX2's MBTI 的 pack/ 目录
（先读 docs/go-exe-shell-playbook.md 和 pack/main.go、pack/titlebar.go、pack/titlebar_inject.js）。

要求：
1. Go 静态二进制 + //go:embed all:<站点目录> + WebView2 独立窗口（github.com/jchv/go-webview2），
   -H=windowsgui，单文件、绿色版（不写注册表）。
2. 本地起 127.0.0.1:0 随机端口静态服务，缺失路径回落 404.html；不用 file://。
3. 单实例：命名互斥体 Local\<App>-SingleInstance，已有实例则按「窗口类名 webview + 同 exe 基名」找回窗口并置前。
4. DataPath 固定 %LOCALAPPDATA%\<App>\WebView2；日志写 %LOCALAPPDATA%\<App>\app.log；
   失败时在 exe 同级写「启动失败-请把此文件发给开发者.txt」并弹中文 MessageBox。
5. 关闭只走 Dispatch+Destroy()，禁止 Terminate()。
6. 仿 macOS 标题栏（路线 A：Go 管窗口行为，网页层画红绿灯）：
   - Go 子类化窗口过程：WM_NCCALCSIZE 去原生标题栏（最大化时客户区夹回 rcWork）、
     WM_GETMINMAXINFO 工作区最大化、WM_ACTIVATE/WM_SIZE 下发状态、Win11 DWM 圆角 /
     Win10 SetWindowRgn 圆角（半径 10 DIP）、WM_DPICHANGED 重算、WM_NCDESTROY 还原；
     子类化后补 SetWindowPos(SWP_FRAMECHANGED)。
   - w.Bind("__wbWinCmd")：close/min/max/drag/resize:<edge>/sync；
     drag 与 resize 用 ReleaseCapture + SendMessage(WM_NCLBUTTONDOWN, HTCAPTION/HT*) 进系统原生循环。
   - 激活态只认系统真值（GetForegroundWindow/GetAncestor(GA_ROOT)/WM_ACTIVATE），
     页面 focus/blur 仅兜底且每次都 sync，sessionStorage 缓存防翻页闪灰。
   - 注入 titlebar_inject.js：38px 固定条、左上红绿灯（20px 热区/12px 圆，中心 x=20/40/60 y=19，
     #ff5f57/#febc2e/#28c840，悬停出 ×/−/⤢，失焦变灰 #4c4e58 / 亮色 #d3cfc8）、居中 13px/600 标题、
     空白拖动/双击最大化、四边四角 EDGE=10 热区缩放、隐藏根滚动条、body 与站内 sticky 让出 38px。
   - 只在 exe 宿主注入，不进站点产物。
7. 图标/版本/manifest 用 go-winres（winres.json + manifest.xml：asInvoker、permonitorv2 DPI、longPathAware）。
8. 写 build.bat 一键：建站 → robocopy 到 pack\dist → go-winres → go build → 打印体积。

把适配清单里属于本项目的常量替换掉（应用名、exe 名、mutex、DataPath、主题色、站点选择器）。
完成后给出验收结果：go vet、node --check、build.bat、窗口行为实测。
```

---

## 11. 参考

- 本项目源码：`pack/main.go`、`pack/titlebar.go`、`pack/titlebar_inject.js`、`pack/winres/*`、`build.bat`、`build/make_ico.py`
- 决策与实测：`docs/project.md` D25、§12.13（exe 仿 macOS 标题栏实测台账）、§12.8（exe 基础验收）
- 机器看守：`build/check_repo.py` 的 `pack.policy` / `pack.titlebar` / `pack.exe` / `pack.dist_sync` / `dist.js_syntax`
- 视觉 token：`build/assets/css/tokens.css`（`--ds-psyche-header` / `--ds-psyche-border` / `--ds-color-text-secondary` / `--ds-font-display` / `--ds-focus-ring`）
