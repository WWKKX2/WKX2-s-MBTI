// WKX2's MBTI · Windows 单文件外壳
//
// 形态：Go 静态二进制 + //go:embed 内嵌整个 dist/ + WebView2 独立窗口。
// 运行：在 127.0.0.1 的随机空闲端口上起静态服务，窗口指向它。
//
//	不用 file:// 是因为 WebView2 下 file:// 的 localStorage 行为不稳定，
//	而"测试历史"依赖 localStorage。
//
// 关闭语义（项目文档 D4）：不主动 Terminate 杀进程。
//
//	· 用户点 X → 库内 WM_CLOSE → DestroyWindow → WM_DESTROY → 消息循环自然结束
//	· 程序内部要关窗时走 w.Dispatch(func(){ w.Destroy() })
//
// 兼容性：只用 syscall 里的 Win32 调用，不依赖 golang.org/x/sys 的版本演进，
// 避免与 go-webview2 自带的 x/sys 版本要求打架。
//
// 绿色版：不写注册表、不落配置文件；仅在 --debug 时往 %TEMP% 写日志。
package main

import (
	"embed"
	"errors"
	"fmt"
	"io/fs"
	"net"
	"net/http"
	"os"
	"path"
	"path/filepath"
	"runtime/debug"
	"strings"
	"syscall"
	"time"
	"unsafe"

	webview2 "github.com/jchv/go-webview2"
)

//go:embed all:dist
var embedded embed.FS

const (
	appTitle  = "WKX2's MBTI｜十六型人格图谱"
	mutexName = `Local\WKX2-MBTI-SingleInstance`
	wantW     = 1280
	wantH     = 860
	winClass  = "webview" // go-webview2 注册的窗口类名

	errAlreadyExists = 183 // ERROR_ALREADY_EXISTS
	procQueryLimited = 0x1000
)

var (
	user32   = syscall.NewLazyDLL("user32.dll")
	kernel32 = syscall.NewLazyDLL("kernel32.dll")
	dwmapi   = syscall.NewLazyDLL("dwmapi.dll")
	shell32  = syscall.NewLazyDLL("shell32.dll")

	procShellExecuteW    = shell32.NewProc("ShellExecuteW")

	procCreateMutexW     = kernel32.NewProc("CreateMutexW")
	procOpenProcess      = kernel32.NewProc("OpenProcess")
	procCloseHandle      = kernel32.NewProc("CloseHandle")
	procQueryImageName   = kernel32.NewProc("QueryFullProcessImageNameW")
	procEnumWindows      = user32.NewProc("EnumWindows")
	procGetClassNameW    = user32.NewProc("GetClassNameW")
	procGetWinThreadPid  = user32.NewProc("GetWindowThreadProcessId")
	procShowWindow       = user32.NewProc("ShowWindow")
	procIsIconic         = user32.NewProc("IsIconic")
	procSetForeground    = user32.NewProc("SetForegroundWindow")
	procGetSystemMetrics = user32.NewProc("GetSystemMetrics")
	procMessageBoxW      = user32.NewProc("MessageBoxW")
	procDwmSetAttr       = dwmapi.NewProc("DwmSetWindowAttribute")
)

var (
	debugLog *os.File
	ringBuf  []string

	mutexHandle uintptr
	lastErr     error
)

var errAlreadyRunning = errors.New("已有实例在运行")

// mustSelf 返回当前 exe 路径（失败时给空串，仅供日志）。
func mustSelf() string {
	self, err := os.Executable()
	if err != nil {
		return "?"
	}
	return self
}

// readyMarker 注入给页面：JS 世界跑通后回来敲一下门，日志里就能区分
// 「浏览器没起来」和「起来了但页面脚本报错」。
const readyMarker = `try{fetch('/__ready',{cache:'no-store'})}catch(e){}`

func logf(format string, args ...interface{}) {
	line := time.Now().Format("15:04:05.000 ") + fmt.Sprintf(format, args...)
	ringBuf = append(ringBuf, line)
	if len(ringBuf) > 200 {
		ringBuf = ringBuf[len(ringBuf)-200:]
	}
	if debugLog != nil {
		debugLog.WriteString(line + "\n")
		debugLog.Sync()
	}
}

// dumpCrash：出错时留一份可诊断的现场（exe 同级，绿色版不污染系统目录）。
func dumpCrash(kind, msg string) {
	var b strings.Builder
	b.WriteString("WKX2's MBTI 启动失败\n")
	b.WriteString(time.Now().Format("2006-01-02 15:04:05") + "  " + kind + "\n")
	b.WriteString(msg + "\n\n--- 事件 ---\n")
	for _, l := range ringBuf {
		b.WriteString(l + "\n")
	}
	if st := debug.Stack(); len(st) > 0 && kind == "PANIC" {
		b.WriteString("\n--- 调用栈 ---\n")
		b.Write(st)
	}
	self, _ := os.Executable()
	out := filepath.Join(filepath.Dir(self), "启动失败-请把此文件发给开发者.txt")
	os.WriteFile(out, []byte(b.String()), 0o644)
	fmt.Fprintln(os.Stderr, b.String())
}

func fatal(msg string) {
	logf("FATAL %s", msg)
	dumpCrash("FATAL", msg)
	p, _ := syscall.UTF16PtrFromString(msg)
	procMessageBoxW.Call(0, uintptr(unsafe.Pointer(p)), 0, 0x10) // MB_ICONERROR
	os.Exit(1)
}

// acquireSingle 用命名互斥体做单实例。返回 false 表示已有实例（已尝试把它拉到前台）。
func acquireSingle() bool {
	name, err := syscall.UTF16PtrFromString(mutexName)
	if err != nil {
		return true
	}
	r, _, e := procCreateMutexW.Call(0, 0, uintptr(unsafe.Pointer(name)))
	if r == 0 {
		logf("CreateMutexW 失败(%v)，放行启动", e)
		return true
	}
	if errno, ok := e.(syscall.Errno); ok && uintptr(errno) == errAlreadyExists {
		if hwnd := findOwnWindow(); hwnd != 0 {
			if iconic, _, _ := procIsIconic.Call(hwnd); iconic != 0 {
				procShowWindow.Call(hwnd, 9) // SW_RESTORE
			}
			procSetForeground.Call(hwnd)
		}
		return false
	}
	// 句柄故意不关：随进程退出释放，保证互斥体覆盖整个生命周期
	mutexHandle = r
	return true
}

// findOwnWindow 遍历顶层窗口，找「同类名 + 同可执行文件」的那一个。
// 不用标题匹配，是因为页面 <title> 可能被 WebView2 同步改掉。
func findOwnWindow() uintptr {
	self, err := os.Executable()
	if err != nil {
		return 0
	}
	base := strings.ToLower(filepath.Base(self))

	var found uintptr
	cb := syscall.NewCallback(func(hwnd, _ uintptr) uintptr {
		var pid uint32
		procGetWinThreadPid.Call(hwnd, uintptr(unsafe.Pointer(&pid)))
		if pid == 0 || !sameExe(pid, base) {
			return 1
		}
		var buf [64]uint16
		n, _, _ := procGetClassNameW.Call(hwnd, uintptr(unsafe.Pointer(&buf[0])), uintptr(len(buf)))
		if n > 0 && strings.EqualFold(syscall.UTF16ToString(buf[:n]), winClass) {
			found = hwnd
			return 0 // 停止枚举
		}
		return 1
	})
	procEnumWindows.Call(cb, 0)
	return found
}

func sameExe(pid uint32, base string) bool {
	h, _, _ := procOpenProcess.Call(procQueryLimited, 0, uintptr(pid))
	if h == 0 {
		return false
	}
	defer procCloseHandle.Call(h)
	buf := make([]uint16, 512)
	size := uint32(len(buf))
	r, _, _ := procQueryImageName.Call(h, 0, uintptr(unsafe.Pointer(&buf[0])), uintptr(unsafe.Pointer(&size)))
	if r == 0 || size == 0 {
		return false
	}
	return strings.EqualFold(filepath.Base(syscall.UTF16ToString(buf[:size])), base)
}

// windowSize 按屏幕尺寸收一点，避免小屏上窗口超出工作区。
func windowSize() (uint, uint) {
	w, h := uint(wantW), uint(wantH)
	if sw, _, _ := procGetSystemMetrics.Call(0); sw > 0 {
		if lim := uint(int(sw) * 88 / 100); lim < w {
			w = lim
		}
	}
	if sh, _, _ := procGetSystemMetrics.Call(1); sh > 0 {
		if lim := uint(int(sh) * 88 / 100); lim < h {
			h = lim
		}
	}
	return w, h
}

// siteHandler：embed 的 dist 当站点根，缺失路径回落到 404.html（带 404 状态码）。
func siteHandler() (http.Handler, error) {
	sub, err := fs.Sub(embedded, "dist")
	if err != nil {
		return nil, err
	}
	files := http.FileServer(http.FS(sub))
	notFound, _ := fs.ReadFile(sub, "404.html")

	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		// 页面 JS 跑通后会请求这里，用来在日志里确认"真的渲染出来了"。
		if r.URL.Path == "/__ready" {
			logf("页面 JS 已执行（渲染成功）")
			w.WriteHeader(http.StatusNoContent)
			return
		}
		rel := strings.TrimPrefix(path.Clean("/"+strings.TrimPrefix(r.URL.Path, "/")), "/")
		if rel == "" {
			rel = "index.html"
		}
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

// dataDir 给 WebView2 指定一个固定、纯 ASCII、可写的用户数据目录。
// 不指定时 WebView2 会在 exe 同级建 "<exe名>.exe.WebView2"，这有两个坑：
//  1. exe 放在含撇号/空格/中文的目录（本项目目录就叫 WKX2's MBTI）会让
//     CreateCoreWebView2Controller 回调返回空对象，实测直接 panic；
//  2. 历史记录（localStorage）会跟着 exe 位置跑，换个目录就"丢历史"。
//
// 放到 %LOCALAPPDATA% 后，exe 可以随便挪，历史仍然在。
func dataDir() string {
	base := os.Getenv("LOCALAPPDATA")
	if base == "" {
		base = os.Getenv("APPDATA")
	}
	if base == "" {
		base = os.TempDir()
	}
	return filepath.Join(base, "WKX2MBTI", "WebView2")
}

// isWebView2Failure 判断这次失败是不是"WebView2 起不来"这一类（受限目录的典型症状）。
func isWebView2Failure(e error) bool {
	if e == nil {
		return false
	}
	s := e.Error()
	return strings.Contains(s, "nil pointer") ||
		strings.Contains(s, "内存地址") ||
		strings.Contains(s, "WebView2")
}

// runApp 跑完整生命周期；返回 true 表示正常跑完消息循环。
func runApp() bool {
	defer func() {
		if r := recover(); r != nil {
			lastErr = fmt.Errorf("%v", r)
			logf("PANIC %v\n%s", r, debug.Stack())
		}
	}()

	if !acquireSingle() {
		lastErr = errAlreadyRunning
		return false
	}

	handler, err := siteHandler()
	if err != nil {
		lastErr = fmt.Errorf("内嵌资源读取失败：%v", err)
		return false
	}

	// 端口 0 = 系统分配空闲端口，天然规避"端口被占"这条失败路径
	ln, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		lastErr = fmt.Errorf("本地端口监听失败：%v", err)
		return false
	}
	url := "http://" + ln.Addr().String() + "/index.html"
	go (&http.Server{Handler: handler}).Serve(ln)
	logf("serving %s", url)

	wid, hei := windowSize()
	opts := webview2.WebViewOptions{
		Debug:     false,
		AutoFocus: true,
		DataPath:  dataDir(),
		WindowOptions: webview2.WindowOptions{
			Title:  appTitle,
			Width:  wid,
			Height: hei,
			Center: true,
			IconId: 1, // exe 资源第 1 号图标（go-winres 生成）
		},
	}
	for _, a := range os.Args[1:] {
		if a == "--noicon" { // 排障用
			opts.WindowOptions.IconId = 0
		}
	}
	w := webview2.NewWithOptions(opts)
	if w == nil {
		lastErr = errors.New("WebView2 初始化失败，未拿到窗口对象")
		return false
	}
	logf("WebView2 窗口对象已创建")

	// Init 的回调只在页面加载完成后执行一次，用来确认"真的画出来了"。
	w.Init(readyMarker)

	// 作者主页外链：在 exe 里由系统默认浏览器打开，不在 WebView2 内弹 _blank 小窗，
	// 也不把离线窗口导航离开。函数不接参数，只能打开这一个固定地址。
	if err := w.Bind("__wbOpenAuthor", openAuthorPage); err != nil {
		logf("绑定作者主页打开失败：%v", err)
	}

	// 仿 macOS 标题栏：Go 分子类化窗口（去原生标题栏 / 最大化补偿 / 圆角 / 窗口命令），
	// 红绿灯由注入到页面里的标题栏绘制（只在 exe 宿主内生效）。
	if tb := installTitleBar(w); tb != nil {
		if err := w.Bind("__wbWinCmd", tb.command); err != nil {
			logf("绑定窗口控制失败：%v", err)
		}
	}
	w.Init(titleBarScript)

	w.Navigate(url)
	logf("navigate %s (窗口 %dx%d)", url, wid, hei)

	w.Run()
	logf("消息循环正常退出")
	return true
}

func openAuthorPage() {
	op, err1 := syscall.UTF16PtrFromString("open")
	u, err2 := syscall.UTF16PtrFromString("https://wwkkx2.github.io")
	if err1 != nil || err2 != nil {
		return
	}
	// ShellExecuteW(hwnd, "open", url, nil, nil, SW_SHOWNORMAL=1)
	r, _, _ := procShellExecuteW.Call(0, uintptr(unsafe.Pointer(op)), uintptr(unsafe.Pointer(u)), 0, 0, 1)
	logf("openAuthorPage ShellExecute r=%d", r)
}

func main() {
	// 默认把日志写到副本目录（不受限、可写），用户遇到白屏可直接把 app.log 发来。
	// --debug 时额外写到 %TEMP%（开发期方便）。
	homeDir := filepath.Dir(dataDir())
	os.MkdirAll(homeDir, 0o755)
	if f, err := os.OpenFile(filepath.Join(homeDir, "app.log"),
		os.O_CREATE|os.O_WRONLY|os.O_TRUNC, 0o644); err == nil {
		debugLog = f
	}
	logf("start exe=%s", mustSelf())
	logf("dataDir=%s", dataDir())

	for _, a := range os.Args[1:] {
		switch a {
		case "--debug":
			if f, err := os.OpenFile(filepath.Join(os.TempDir(), "wkx2-mbti.log"),
				os.O_CREATE|os.O_WRONLY|os.O_APPEND, 0o644); err == nil {
				debugLog = f
			}
			logf("debug 模式")
		}
	}
	if debugLog != nil {
		defer debugLog.Close()
	}

	// 默认原地跑：绿色单文件，放在桌面 / 文档 / U 盘都能直接双击。
	// 只有在"目录本身被系统策略限制"时才会失败（实测：从受限目录起的进程连同子进程
	// 一起被降权，WebView2 的 controller 回调永远拿空对象 → panic）。
	// 这种情况不留副本、不转投，只给一句明确指引，磁盘上始终只有这一个 exe。
	if runApp() {
		return
	}
	if errors.Is(lastErr, errAlreadyRunning) {
		return // 已有窗口，静默退出
	}

	if isWebView2Failure(lastErr) {
		msg := "这个目录受系统策略限制，程序没法在这里跑起来。\n\n" +
			"把 MBTI-16.exe 复制到桌面（或文档、U 盘）等普通文件夹，在那里双击即可。"
		dumpCrash("FATAL", "所在目录受限，WebView2 无法启动")
		p, _ := syscall.UTF16PtrFromString(msg)
		procMessageBoxW.Call(0, uintptr(unsafe.Pointer(p)), 0, 0x40)
		return
	}

	msg := "界面初始化失败"
	if lastErr != nil {
		msg += "：" + lastErr.Error()
	}
	msg += "\n\n请确认系统已安装 WebView2 运行时（Win10 1803+ 一般自带）。"
	dumpCrash("FATAL", msg)
	p, _ := syscall.UTF16PtrFromString(msg)
	procMessageBoxW.Call(0, uintptr(unsafe.Pointer(p)), 0, 0x10)
	os.Exit(1)
}
