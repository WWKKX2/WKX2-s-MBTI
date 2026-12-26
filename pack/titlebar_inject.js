/* WKX2's MBTI · 仿 macOS 标题栏注入脚本
   只由 exe 的 Go 外壳通过 WebView2 的 AddScriptToExecuteOnDocumentCreated 注入；
   浏览器版 / GitHub Pages / 导出的离线报告不会加载它。

   与 pack/titlebar.go 的约定：
     - 窗口命令：window.__wbWinCmd('close' | 'min' | 'max' | 'drag' | 'resize:<edge>')
     - 状态回调：window.__macSetActive(bool) / window.__macSetZoomed(bool)
     - 标题栏高度 38px 只影响 CSS 占位，Go 端不参与鼠标命中（命中全在网页里） */
(function () {
  'use strict';
  if (window.top !== window) { return; }
  var doc = document;

  var TITLE = "WKX2's MBTI｜十六型人格图谱";
  var EDGE = 10; // 边缘缩放热区（CSS px；原 5px 太窄难瞄，2026-12-26 按用户反馈放大到 10px）

  var CSS = [
    'html[data-mac="1"]{',
    '  --wb-tb-h: 38px;',
    '  --wb-tb-border: var(--ds-psyche-border, rgba(128,128,128,.22));',
    '  --wb-tb-text: var(--ds-color-text-secondary, rgba(200,200,210,.85));',
    '  --wb-dot-off: #4c4e58;',
    '}',
    'html[data-mac="1"][data-theme="light"]{ --wb-dot-off: #d3cfc8; }',

    /* 页面顶部让出标题栏高度；站内的 sticky 顶栏、目录、进度条、锚点偏移同步下移 */
    'html[data-mac="1"] body{ padding-top: var(--wb-tb-h); }',

    /* 隐藏页面右侧滚动条（仿 macOS：滚动条不可见、不占布局宽度；滚轮 / 键盘 / 触控板 / 拖选仍可滚动）
       只作用于宿主窗口的根滚动条，站内横向滚动容器（如宽表格 .table-scroll）保持原样 */
    'html[data-mac="1"]{ scrollbar-width: none; -ms-overflow-style: none; }',
    'html[data-mac="1"]::-webkit-scrollbar{ width: 0; height: 0; display: none; }',
    'html[data-mac="1"] .site-header{ top: var(--wb-tb-h); }',
    'html[data-mac="1"] .scroll-progress{ top: var(--wb-tb-h); }',
    'html[data-mac="1"] .toc-inner{ top: calc(var(--ds-header-h) + var(--wb-tb-h) + var(--ds-space-5)); }',
    'html[data-mac="1"] .toc-chips{ top: calc(var(--ds-header-h-mobile) + var(--wb-tb-h)); }',
    'html[data-mac="1"] .sec{ scroll-margin-top: calc(var(--ds-header-h) + var(--wb-tb-h) + 56px); }',
    'html[data-mac="1"] .q{ scroll-margin-top: calc(var(--ds-header-h) + var(--wb-tb-h) + 24px); }',
    'html[data-mac="1"] .result{ scroll-margin-top: calc(var(--ds-header-h) + var(--wb-tb-h) + 32px); }',
    'html[data-mac="1"] .cog-block{ scroll-margin-top: calc(var(--ds-header-h) + var(--wb-tb-h) + 16px); }',
    'html[data-mac="1"] .skip-link:focus{ top: calc(var(--wb-tb-h) + var(--ds-space-3)); }',

    /* ── 标题栏条 ── */
    '.mac-titlebar{',
    '  position: fixed; top: 0; left: 0; right: 0;',
    '  height: var(--wb-tb-h);',
    '  z-index: 2147483000;',
    '  display: flex; align-items: center;',
    '  box-sizing: border-box;',
    '  padding: 0 12px 0 10px;',
    '  background: var(--ds-psyche-header, rgba(16,16,22,.82));',
    '  -webkit-backdrop-filter: blur(24px) saturate(160%);',
    '  backdrop-filter: blur(24px) saturate(160%);',
    '  border-bottom: 1px solid var(--wb-tb-border);',
    '  -webkit-user-select: none; user-select: none;',
    '  cursor: default;',
    '}',

    /* ── 红绿灯 ── */
    '.mac-lights{ display: flex; align-items: center; height: 100%; flex: 0 0 auto; }',
    '.mac-light{',
    '  -webkit-appearance: none; appearance: none;',
    '  width: 20px; height: 20px; padding: 0; margin: 0;',
    '  border: 0; background: transparent;',
    '  display: inline-flex; align-items: center; justify-content: center;',
    '  cursor: default; outline: none; position: relative;',
    '}',
    '.mac-dot{',
    '  width: 12px; height: 12px; border-radius: 50%;',
    '  display: block; position: relative;',
    '  box-shadow: inset 0 0 0 .5px rgba(0,0,0,.20), inset 0 .5px 0 rgba(255,255,255,.22), 0 .5px 1px rgba(0,0,0,.18);',
    '  transition: background-color .16s ease, filter .1s ease, box-shadow .16s ease;',
    '}',
    '.mac-close .mac-dot{ background: #ff5f57; }',
    '.mac-min   .mac-dot{ background: #febc2e; }',
    '.mac-zoom  .mac-dot{ background: #28c840; }',

    /* hover 时三个圆同时浮现符号（仅窗口活动时） */
    '.mac-glyph{',
    '  position: absolute; inset: 0; width: 12px; height: 12px;',
    '  opacity: 0; transition: opacity .12s ease; pointer-events: none; display: block;',
    '}',
    '.mac-lights:hover .mac-glyph{ opacity: 1; }',
    'html[data-mac="1"][data-mac-active="0"] .mac-lights:hover .mac-glyph{ opacity: 0; }',
    '.mac-light:active .mac-dot{ filter: brightness(.82); }',

    /* 窗口失焦：三个圆变灰 */
    'html[data-mac="1"][data-mac-active="0"] .mac-dot{',
    '  background: var(--wb-dot-off);',
    '  box-shadow: inset 0 0 0 .5px rgba(0,0,0,.12);',
    '}',

    /* 居中标题 */
    '.mac-title{',
    '  position: absolute; left: 50%; top: 0;',
    '  height: 100%; line-height: var(--wb-tb-h);',
    '  transform: translateX(-50%);',
    '  max-width: 44%; overflow: hidden; white-space: nowrap; text-overflow: ellipsis;',
    '  font-family: var(--ds-font-display, system-ui, sans-serif);',
    '  font-size: 13px; font-weight: 600; letter-spacing: .01em;',
    '  color: var(--wb-tb-text); opacity: .86; pointer-events: none;',
    '}',
    '.mac-titlebar button:focus-visible{ outline: 2px solid var(--ds-focus-ring, #6799fe); outline-offset: -2px; border-radius: 50%; }'
  ].join('\n');

  var cssInjected = false;
  function ensureStyle() {
    var de = doc.documentElement;
    if (!de) { return false; }
    if (de.getAttribute('data-mac') !== '1') { de.setAttribute('data-mac', '1'); }
    if (!cssInjected) {
      var s = doc.createElement('style');
      s.id = 'mac-titlebar-style';
      s.textContent = CSS;
      (doc.head || de).appendChild(s);
      cssInjected = true;
    }
    return true;
  }

  // document-start 时 documentElement 可能还没建好：一旦出现立刻补样式（赶在首绘前）
  if (!ensureStyle()) {
    try {
      var mo = new MutationObserver(function () {
        if (ensureStyle()) { try { mo.disconnect(); } catch (e) {} }
      });
      mo.observe(doc, { childList: true });
    } catch (e) {}
  }

  function sendCmd(cmd) {
    try {
      if (typeof window.__wbWinCmd === 'function') { window.__wbWinCmd(cmd); }
    } catch (e) {}
  }

  var zoomed = false;
  var lastDir = '';
  var CURSORS = {
    left: 'ew-resize', right: 'ew-resize', top: 'ns-resize', bottom: 'ns-resize',
    'top-left': 'nwse-resize', 'bottom-right': 'nwse-resize',
    'top-right': 'nesw-resize', 'bottom-left': 'nesw-resize'
  };

  function edgeDir(x, y, w, h) {
    if (zoomed) { return ''; }
    var l = x < EDGE, r = x >= w - EDGE, t = y < EDGE, b = y >= h - EDGE;
    if (t && l) { return 'top-left'; }
    if (t && r) { return 'top-right'; }
    if (b && l) { return 'bottom-left'; }
    if (b && r) { return 'bottom-right'; }
    if (l) { return 'left'; }
    if (r) { return 'right'; }
    if (t) { return 'top'; }
    if (b) { return 'bottom'; }
    return '';
  }

  function setEdgeCursor(dir) {
    if (dir === lastDir) { return; }
    lastDir = dir;
    var st = doc.getElementById('mac-cursor-style');
    if (!st) {
      st = doc.createElement('style');
      st.id = 'mac-cursor-style';
      (doc.head || doc.documentElement).appendChild(st);
    }
    // !important 保证压在按钮/链接等自带 cursor 的元素上时仍显示缩放光标
    st.textContent = dir ? '*{cursor:' + CURSORS[dir] + '!important}' : '';
  }

  // 主进程（Go，WM_ACTIVATE / sync）是否已经给过激活状态；给过之后 window 的 focus/blur 不再覆盖它（只作兜底）
  var hostActiveKnown = false;

  function setActive(v) {
    if (!doc.documentElement) { return; }
    doc.documentElement.setAttribute('data-mac-active', v ? '1' : '0');
  }

  // Go 推来的激活状态（唯一权威来源）：记下来，并写入 sessionStorage，下一张页面挂载时先沿用，避免翻页瞬间闪灰
  function hostSetActive(v) {
    hostActiveKnown = true;
    try { sessionStorage.setItem('wkx2mac.active', v ? '1' : '0'); } catch (e) {}
    setActive(v);
  }

  function setZoomed(v) {
    zoomed = !!v;
    if (zoomed) { setEdgeCursor(''); }
  }

  function buildBar() {
    var bar = doc.createElement('div');
    bar.id = 'mac-titlebar';
    bar.className = 'mac-titlebar';
    bar.setAttribute('role', 'presentation');

    var lights = doc.createElement('div');
    lights.className = 'mac-lights';
    lights.setAttribute('role', 'group');
    lights.setAttribute('aria-label', '窗口控制');

    var defs = [
      ['close', 'mac-close', '关闭', '关闭', '<svg class="mac-glyph" viewBox="0 0 12 12" aria-hidden="true"><path d="M3.3 3.3l5.4 5.4M8.7 3.3 3.3 8.7" stroke="#4d0000" stroke-opacity=".66" stroke-width="1.15" stroke-linecap="round" fill="none"/></svg>'],
      ['min', 'mac-min', '最小化', '最小化', '<svg class="mac-glyph" viewBox="0 0 12 12" aria-hidden="true"><path d="M3 6h6" stroke="#4d3300" stroke-opacity=".68" stroke-width="1.15" stroke-linecap="round" fill="none"/></svg>'],
      ['max', 'mac-zoom', '最大化 / 还原', '最大化 / 还原', '<svg class="mac-glyph" viewBox="0 0 12 12" aria-hidden="true"><path d="M2.8 2.8h4.6L2.8 7.4ZM9.2 9.2H4.6L9.2 4.6Z" fill="#004400" fill-opacity=".62"/></svg>']
    ];
    for (var i = 0; i < defs.length; i++) {
      var d = defs[i];
      var b = doc.createElement('button');
      b.type = 'button';
      b.className = 'mac-light ' + d[1];
      b.setAttribute('data-mac-cmd', d[0]);
      b.setAttribute('aria-label', d[2]);
      b.title = d[3];
      var dot = doc.createElement('span');
      dot.className = 'mac-dot';
      dot.innerHTML = d[4];
      b.appendChild(dot);
      lights.appendChild(b);
    }
    bar.appendChild(lights);

    var title = doc.createElement('div');
    title.className = 'mac-title';
    title.textContent = TITLE;
    bar.appendChild(title);
    return bar;
  }

  function mount() {
    if (!doc.body || doc.getElementById('mac-titlebar')) { return; }
    ensureStyle();
    var bar = buildBar();
    doc.body.insertBefore(bar, doc.body.firstChild);

    // 按钮：点按发窗口命令
    bar.addEventListener('click', function (e) {
      var btn = e.target && e.target.closest ? e.target.closest('.mac-light') : null;
      if (!btn) { return; }
      e.preventDefault();
      var cmd = btn.getAttribute('data-mac-cmd');
      if (cmd) { sendCmd(cmd); }
      try { btn.blur(); } catch (err) {}
    });

    // 空白处：按下拖动 / 双击最大化还原（按钮自己的 click 不拖窗口）
    bar.addEventListener('mousedown', function (e) {
      if (e.button !== 0) { return; }
      var btn = e.target && e.target.closest ? e.target.closest('.mac-light') : null;
      if (btn) { return; }
      e.preventDefault();
      if (e.detail === 2) { sendCmd('max'); }
      else if (e.detail === 1) { sendCmd('drag'); }
    });

    // 窗口边缘缩放（WebView2 子窗口覆盖整窗，边缘热区由页面抓）
    doc.addEventListener('mousemove', function (e) {
      setEdgeCursor(edgeDir(e.clientX, e.clientY, window.innerWidth, window.innerHeight));
    }, true);
    doc.addEventListener('mouseout', function (e) {
      if (!e.relatedTarget) { setEdgeCursor(''); }
    }, true);
    doc.addEventListener('mousedown', function (e) {
      if (e.button !== 0) { return; }
      var d = edgeDir(e.clientX, e.clientY, window.innerWidth, window.innerHeight);
      if (!d) { return; }
      e.preventDefault();
      e.stopPropagation();
      sendCmd('resize:' + d);
    }, true);

    window.__macSetActive = hostSetActive;
    window.__macSetZoomed = setZoomed;
    /* 初始值：优先沿用上一页主进程给的结论（站内翻页不闪灰），没有再用 document.hasFocus() 兜底；
       随后立刻向主进程 sync 一次，拿回窗口真实的激活 / 最大化状态 ——
       站内翻页不会触发新的 WM_ACTIVATE，旧做法只靠 doc.hasFocus() 判激活，因此时准时不准 */
    var cachedActive = '';
    try { cachedActive = sessionStorage.getItem('wkx2mac.active') || ''; } catch (e) {}
    setActive(cachedActive === '1' ? true : cachedActive === '0' ? false : doc.hasFocus());
    /* 兜底：主进程还没发过状态时才信 window 的 focus/blur。
       WebView2 里点击页面内容、DOM 焦点在按钮 / 链接间移动、原生拖动 / 缩放循环结束等场景，
       window focus/blur 可能与窗口真实激活不一致，不能让它覆盖主进程的判定 */
    window.addEventListener('focus', function () { if (!hostActiveKnown) { setActive(true); } sendCmd('sync'); });
    window.addEventListener('blur', function () { if (!hostActiveKnown) { setActive(false); } sendCmd('sync'); });
    doc.addEventListener('visibilitychange', function () { if (!doc.hidden) { sendCmd('sync'); } });
    sendCmd('sync');
  }

  if (doc.readyState === 'loading') {
    doc.addEventListener('DOMContentLoaded', mount);
  } else {
    mount();
  }
})();