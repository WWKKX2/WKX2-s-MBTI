'use strict';

/* quiz.js — OEJTS 32 题量表：一题一屏 + 本地计分
   设计约束：
     · 页面 HTML 里 32 题默认平铺成长卷（无 JS 时完整可读、可作答）；
       JS 启动后才把 .quiz 切成步进模式（data-mode="stepper"），只显示当前题。
     · 题库由构建期注入 <script type="application/json" id="quiz-data">，
       运行时不发起任何网络请求。
     · 不发起网络请求；测试历史只写本机 localStorage（键 wkx2mbti.history.v1），
       最多 20 条，随时可在页面上单条删除或清空。 */

(function () {
  var dataEl = document.getElementById('quiz-data');
  var quiz = document.getElementById('quiz');
  if (!dataEl || !quiz) { return; }

  var data = JSON.parse(dataEl.textContent);
  var items = data.items;
  var scoring = data.scoring;
  var types = data.types;
  var total = items.length;

  var startCard = document.getElementById('start-card');
  var quizWrap = document.getElementById('quiz-wrap');
  var resultWrap = document.getElementById('result');
  var jumpBar = document.getElementById('jump');
  var progEl = document.getElementById('axis-progress');
  var prevBtn = document.getElementById('btn-prev');
  var nextBtn = document.getElementById('btn-next');
  var hintEl = document.getElementById('qbar-hint');
  var echoEls = {};
  var answer = new Array(total).fill(0);
  var current = 0;

  var AXES = Object.keys(scoring.axes);          // EI SN TF JP
  var AXIS_ORDER = ['EI', 'SN', 'TF', 'JP'];
  var axisItems = {};
  AXIS_ORDER.forEach(function (a) { axisItems[a] = []; });
  items.forEach(function (it, i) { axisItems[it.axis].push(i); });

  var readLabel = function (it, v) {
    if (v === 3) { return '两者皆可'; }
    if (v === 1) { return '完全偏「' + it.left_zh + '」'; }
    if (v === 2) { return '偏向「' + it.left_zh + '」'; }
    if (v === 4) { return '偏向「' + it.right_zh + '」'; }
    return '完全偏「' + it.right_zh + '」';
  };

  /* ── 进度点阵 ─────────────────────────────────────────────────────── */
  function renderProgress() {
    if (!progEl) { return; }
    var html = '';
    AXIS_ORDER.forEach(function (a) {
      var idxs = axisItems[a];
      var done = idxs.filter(function (i) { return answer[i] > 0; }).length;
      var cur = items[current].axis === a;
      var dots = '';
      for (var k = 0; k < idxs.length; k++) {
        dots += '<i class="dot' + (answer[idxs[k]] > 0 ? ' done' : '') + '"></i>';
      }
      html += '<span class="item' + (cur ? ' is-current' : '') + '">' +
        '<span class="dots">' + dots + '</span>' +
        scoring.axes[a].name_zh + ' ' + done + '/' + idxs.length +
        '</span>';
    });
    progEl.innerHTML = html;
  }

  /* ── 显示某一题 ───────────────────────────────────────────────────── */
  function show(i, focus) {
    current = Math.max(0, Math.min(total - 1, i));
    var qs = quiz.querySelectorAll('.q');
    for (var k = 0; k < qs.length; k++) {
      qs[k].classList.toggle('is-current', k === current);
    }
    if (jumpBar) {
      for (var j = 0; j < jumpBar.children.length; j++) {
        jumpBar.children[j].setAttribute('aria-current', j === current ? 'true' : 'false');
      }
    }
    if (prevBtn) { prevBtn.disabled = current === 0; }
    var answered = answer.filter(function (v) { return v > 0; }).length;
    var isLast = current === total - 1;
    if (nextBtn) {
      nextBtn.textContent = isLast ? '查看结果' : '下一题 →';
      /* 不禁用：未答满时点击会跳到第一个未答题，而不是把人卡住 */
    }
    if (hintEl) {
      var left = total - answered;
      hintEl.textContent = left > 0 ? ('还有 ' + left + ' 题未答') : '已答完 32 题';
    }
    renderProgress();
    if (focus) {
      var fieldset = qs[current];
      var first = fieldset.querySelector('input[type="radio"]:checked') ||
                  fieldset.querySelector('input[type="radio"]');
      if (first) { first.focus({ preventScroll: true }); }
    }
  }

  /* ── 计分 ─────────────────────────────────────────────────────────── */
  function score() {
    var values = {};
    items.forEach(function (it, i) { values[it.id] = answer[i] || 3; });

    var raw = {};
    AXIS_ORDER.forEach(function (a) {
      var expr = scoring.equations[a];
      /* 方程以常数开头（如 "30 - Q3 - Q7 …"），常数不是 Q 项，必须单独取出来当起始值 */
      var lead = expr.match(/^\s*(-?\d+)/);
      var sum = lead ? parseInt(lead[1], 10) : (scoring.axes[a].constant || 0);
      var tokens = expr.match(/[+-]|Q\d+/g) || [];
      var sign = 1;
      tokens.forEach(function (tk) {
        if (tk === '+') { sign = 1; }
        else if (tk === '-') { sign = -1; }
        else { sum += sign * values[tk]; sign = 1; }
      });
      raw[a] = sum;
    });

    var letters = '';
    AXIS_ORDER.forEach(function (a) {
      var meta = scoring.axes[a];
      letters += raw[a] > scoring.midpoint ? meta.high_pole : meta.low_pole;
    });
    return { raw: raw, code: letters };
  }

  function axisPct(v) {
    var mid = scoring.midpoint;
    var span = (scoring.range[1] - scoring.range[0]) / 2;   // 16
    return Math.min(100, Math.abs(v - mid) / span * 50);
  }

  function pad2(n) { return String(n).padStart(2, '0'); }

  /* 一次作答 → 一份可存档的快照。历史回看与当场结果用同一套数据，渲染才不会走样 */
  function makeSnapshot(r, t, ans) {
    return { v: 1, ts: Date.now(), code: r.code, raw: r.raw, ans: ans.slice(), t: t };
  }

  function fmtHistTime(ts) {
    var d = new Date(ts);
    var now = new Date();
    var s = pad2(d.getMonth() + 1) + '-' + pad2(d.getDate()) + ' ' + pad2(d.getHours()) + ':' + pad2(d.getMinutes());
    return d.getFullYear() === now.getFullYear() ? s : d.getFullYear() + '-' + s;
  }

  /* 渲染结果卡。snap 可以是刚算出来的，也可以是从历史里翻出来的旧快照 */
  function paintResult(snap, opts) {
    opts = opts || {};
    var t = snap.t;
    if (!t) { return; }

    var pcts = {};
    var axisRows = AXIS_ORDER.map(function (a) {
      var meta = scoring.axes[a];
      var v = snap.raw[a];
      var mid = scoring.midpoint;
      var pct = axisPct(v);
      pcts[a] = pct;
      var high = v > mid;
      var letter = high ? meta.high_pole : meta.low_pole;
      var other = high ? meta.low_pole : meta.high_pole;
      var fill = high
        ? '<span class="fill high" style="width:' + pct.toFixed(1) + '%"></span>'
        : '<span class="fill low" style="width:' + pct.toFixed(1) + '%"></span>';
      return '' +
        '<div class="track-row">' +
          '<div class="track-label"><span class="en">' + a + '</span>' +
            '<span class="zh">' + meta.name_zh + '</span>' +
            '<span class="score">' + v + ' / 40</span></div>' +
          '<div class="track">' + fill + '<span class="mid"></span>' +
            '<div class="track-ends"><span class="' + (high ? '' : 'on') + '">' + other + '</span>' +
            '<span class="' + (high ? 'on' : '') + '">' + letter + '</span></div>' +
          '</div>' +
          '<div class="score-cell">' + v + ' / 40</div>' +
        '</div>';
    }).join('');

    var review = items.map(function (it, i) {
      var v = (snap.ans && snap.ans[i]) || 3;
      return '<li><span class="n">' + String(i + 1).padStart(2, '0') + '</span>' +
        '<span>' + it.left_zh + ' / ' + it.right_zh + '</span>' +
        '<span class="v">' + readLabel(it, v) + '</span></li>';
    }).join('');

    var flag = opts.fromHistory
      ? '<div class="result-history-flag">' +
          '<span class="flag-text">正在查看 ' + fmtHistTime(snap.ts) + ' 的记录</span>' +
          '<button class="btn btn-ghost btn-xs" type="button" id="btn-close-view">收起</button>' +
        '</div>'
      : '';

    var note = opts.fromHistory
      ? '这是当时那次测试的结果快照，分数不会随后变化。记录只存在你自己的浏览器里，随时可以删。'
      : '分数区间 ' + scoring.range[0] + '–' + scoring.range[1] +
        '，中点 ' + scoring.midpoint + '。越靠两端倾向越明显，接近 ' + scoring.midpoint +
        ' 表示两侧均衡。本结果由你的 32 个作答在本机算出，没有上传；这次结果已记入下方的测试历史，' +
        '记录只存在这台设备的浏览器里。';

    resultWrap.innerHTML = flag +
      '<div class="result-card card" style="--card-accent: var(' + t.accent + ')">' +
        '<div class="result-top">' +
          '<div class="result-code">' + t.code + '</div>' +
          '<div class="result-names"><span class="zh">' + t.name_zh + '</span>' +
            '<span class="en">' + t.nickname_en + ' · ' + t.role_name_zh + '</span></div>' +
          '<span class="result-glyph" aria-hidden="true">' + t.glyph + '</span>' +
        '</div>' +
        '<div class="track-set">' + axisRows + '</div>' +
        '<div class="result-actions">' +
          '<a class="btn btn-primary" href="' + t.href + '">读 ' + t.code + ' 完整解读 →</a>' +
          '<button class="btn btn-secondary" type="button" id="btn-retry">重测</button>' +
          '<a class="btn btn-ghost" href="types.html">看十六型</a>' +
        '</div>' +
        '<div class="result-export">' +
          '<button class="btn btn-ghost btn-sm" type="button" id="btn-export-report" title="生成一份可打印为 PDF 的网页报告">' +
            '<span aria-hidden="true">↓</span> 导出报告</button>' +
          '<button class="btn btn-ghost btn-sm" type="button" id="btn-export-card" title="生成一张 1080×1350 的 PNG 结果卡片">' +
            '<span aria-hidden="true">↓</span> 导出卡片</button>' +
          '<span class="result-export-note" id="export-note">本机生成，不上传</span>' +
        '</div>' +
        '<div class="result-note">' + note + '</div>' +
        '<details class="review"><summary>展开我的 32 个作答</summary>' +
          '<ol>' + review + '</ol></details>' +
      '</div>';
    resultWrap.hidden = false;

    lastResult = { raw: snap.raw, code: snap.code, t: t, pcts: pcts };
    bindExport(lastResult);

    var retry = document.getElementById('btn-retry');
    if (retry) {
      retry.addEventListener('click', function () {
        answer = new Array(total).fill(0);
        lastResult = null;
        quiz.querySelectorAll('input[type="radio"]').forEach(function (inp) { inp.checked = false; });
        Object.keys(echoEls).forEach(function (k) { echoEls[k].innerHTML = ''; });
        resultWrap.hidden = true;
        resultWrap.innerHTML = '';
        quizWrap.hidden = false;
        show(0, true);
        window.scrollTo({ top: quizWrap.offsetTop - 80, behavior: 'smooth' });
      });
    }

    var closeView = document.getElementById('btn-close-view');
    if (closeView) {
      closeView.addEventListener('click', function () {
        resultWrap.hidden = true;
        resultWrap.innerHTML = '';
        quizWrap.hidden = false;
        var box = document.getElementById('history');
        if (box) { box.scrollIntoView({ behavior: 'smooth', block: 'start' }); }
      });
    }

    if (opts.scroll !== false) {
      resultWrap.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
  }

  function renderResult() {
    var r = score();
    var t = types[r.code];
    if (!t) { return; }
    var snap = makeSnapshot(r, t, answer);
    paintResult(snap, {});
    histSave(snap);
  }

  /* ══ 测试历史：只写本机 localStorage，不上传、不碰服务器 ═══════════════════
     每条记录存 32 个作答值 + 四维分数 + 当时的类型代码，回看时不再重算分数，
     保证「当时是 20/32/20/28，过多久看到的还是 20/32/20/28」。 */

  var HKEY = 'wkx2mbti.history.v1';
  var HMAX = 20;

  var histOK = (function () {
    try {
      var k = '__wkx2_probe__';
      localStorage.setItem(k, '1');
      localStorage.removeItem(k);
      return true;
    } catch (e) { return false; }
  })();

  function histRead() {
    if (!histOK) { return []; }
    try {
      var list = JSON.parse(localStorage.getItem(HKEY) || '[]');
      return Object.prototype.toString.call(list) === '[object Array]' ? list : [];
    } catch (e) { return []; }
  }

  function histWrite(list) {
    if (!histOK) { return false; }
    try { localStorage.setItem(HKEY, JSON.stringify(list)); return true; }
    catch (e) { return false; }
  }

  function histSave(snap) {
    if (!histOK) { return; }
    var list = histRead();
    list.unshift({ v: 1, ts: snap.ts, code: snap.code, raw: snap.raw, ans: snap.ans });
    histWrite(list.slice(0, HMAX));
    histRender();
  }

  function histAxesText(rec) {
    var meta = scoring.axes;
    return AXIS_ORDER.map(function (a) {
      var v = rec.raw[a];
      return (v > scoring.midpoint ? meta[a].high_pole : meta[a].low_pole) + ' ' + v;
    }).join(' · ');
  }

  function toArrayIn(root, sel) {
    return Array.prototype.slice.call(root.querySelectorAll(sel));
  }

  function histRender() {
    var box = document.getElementById('history');
    var ol = document.getElementById('history-list');
    if (!box || !ol) { return; }

    if (!histOK) {
      box.hidden = false;
      var empty = document.getElementById('history-empty');
      if (empty) { empty.hidden = false; }
      return;
    }

    var list = histRead();
    var link = document.getElementById('start-history');
    var count = document.getElementById('history-count');
    if (link) { link.hidden = list.length === 0; }
    if (count) { count.textContent = String(list.length); }

    box.hidden = list.length === 0;
    var foot = document.getElementById('history-foot');
    if (foot) { foot.hidden = list.length < 2; }

    ol.innerHTML = list.map(function (rec, i) {
      var t = types[rec.code];
      var name = t ? t.name_zh : rec.code;
      return '<li class="history-item">' +
        '<button class="history-open" type="button" data-i="' + i + '">' +
          '<span class="history-code">' + rec.code + '</span>' +
          '<span class="history-name">' + name + '</span>' +
          '<span class="history-time">' + fmtHistTime(rec.ts) + '</span>' +
          '<span class="history-axes">' + histAxesText(rec) + '</span>' +
        '</button>' +
        '<button class="history-del" type="button" data-del="' + i + '"' +
          ' aria-label="删除 ' + fmtHistTime(rec.ts) + ' 的 ' + rec.code + ' 记录">×</button>' +
      '</li>';
    }).join('');

    toArrayIn(ol, '.history-open').forEach(function (btn) {
      btn.addEventListener('click', function () {
        var rec = histRead()[parseInt(btn.getAttribute('data-i'), 10)];
        if (!rec || !types[rec.code]) { return; }
        quizWrap.hidden = true;
        paintResult({ ts: rec.ts, code: rec.code, raw: rec.raw, ans: rec.ans, t: types[rec.code] },
                    { fromHistory: true });
      });
    });
    toArrayIn(ol, '.history-del').forEach(function (btn) {
      btn.addEventListener('click', function () {
        var i = parseInt(btn.getAttribute('data-del'), 10);
        var next = histRead();
        next.splice(i, 1);
        histWrite(next);
        histRender();
      });
    });
  }

  function bindHistoryUI() {
    histRender();
    var clear = document.getElementById('btn-clear-history');
    if (!clear) { return; }
    var armed = false;
    var timer = 0;
    clear.addEventListener('click', function () {
      if (!armed) {
        armed = true;
        clear.textContent = '再点一次，清除全部 ' + histRead().length + ' 条';
        clear.classList.add('is-armed');
        timer = setTimeout(function () {
          armed = false;
          clear.textContent = '清除全部记录';
          clear.classList.remove('is-armed');
        }, 4000);
        return;
      }
      clearTimeout(timer);
      armed = false;
      histWrite([]);
      clear.textContent = '清除全部记录';
      clear.classList.remove('is-armed');
      histRender();
    });
  }

  /* ══ 导出：报告文档 + 结果卡片图片 ═══════════════════════════════════════
     两份文件都在内存里生成（拼 HTML 字符串 / 画 Canvas），再用
     Blob + <a download> 落到本机下载目录。没有网络请求。 */

  var lastResult = null;

  function nowStamp() {
    var d = new Date();
    return d.getFullYear() + '-' + pad2(d.getMonth() + 1) + '-' + pad2(d.getDate()) +
      ' ' + pad2(d.getHours()) + ':' + pad2(d.getMinutes());
  }

  function cssVar(name) {
    var v = window.getComputedStyle(document.documentElement).getPropertyValue(name);
    return (v || '').trim();
  }

  /* hex → [r,g,b]，非 hex 返回 null（只有一个类型色变量会走这条） */
  function hexToRgb(hex) {
    var m = /^#([0-9a-f]{3}|[0-9a-f]{6})$/i.exec(hex);
    if (!m) { return null; }
    var s = m[1];
    if (s.length === 3) { s = s[0] + s[0] + s[1] + s[1] + s[2] + s[2]; }
    return [parseInt(s.slice(0, 2), 16), parseInt(s.slice(2, 4), 16), parseInt(s.slice(4, 6), 16)];
  }

  function shade(hex, k) {
    /* k>0 向白混，k<0 向黑混；解析失败时原样返回 */
    var c = hexToRgb(hex);
    if (!c) { return hex; }
    var f = function (x) {
      return Math.round(k >= 0 ? x + (255 - x) * k : x * (1 + k));
    };
    return 'rgb(' + f(c[0]) + ', ' + f(c[1]) + ', ' + f(c[2]) + ')';
  }

  function alphaOf(hex, a) {
    var c = hexToRgb(hex);
    if (!c) { return 'rgba(137, 97, 154, ' + a + ')'; }
    return 'rgba(' + c[0] + ', ' + c[1] + ', ' + c[2] + ', ' + a + ')';
  }

  function downloadBlob(blob, filename) {
    if (!blob) { return false; }
    var url = URL.createObjectURL(blob);
    var a = document.createElement('a');
    a.href = url;
    a.download = filename;
    a.rel = 'noopener';
    document.body.appendChild(a);
    a.click();
    window.setTimeout(function () {
      if (a.parentNode) { a.parentNode.removeChild(a); }
      URL.revokeObjectURL(url);
    }, 2000);
    return true;
  }

  function escHtml(s) {
    return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  function strengthWord(delta) {
    if (delta <= 2) { return '接近中点，两侧均衡'; }
    if (delta <= 6) { return '轻度偏向'; }
    if (delta <= 10) { return '明显偏向'; }
    return '强烈偏向';
  }

  /* ── 报告文档：自包含单文件 HTML（浅色，可直接打印成 PDF）────────── */
  function buildReport(r) {
    var t = r.t;
    var accent = cssVar(t.accent) || '#88619a';
    var mid = scoring.midpoint;
    var range = scoring.range;

    var tableRows = AXIS_ORDER.map(function (a) {
      var meta = scoring.axes[a];
      var v = r.raw[a];
      var high = v > mid;
      var letter = high ? meta.high_pole : meta.low_pole;
      var word = data.letter_labels[letter] || '';
      return '<tr>' +
        '<td>' + escHtml(meta.name_zh) + '<span class="en"> ' + a + '</span></td>' +
        '<td class="lead-pole">' + escHtml(letter) + (word ? ' · ' + escHtml(word) : '') + '</td>' +
        '<td class="num">' + v + ' / ' + range[1] + '</td>' +
        '<td>' + strengthWord(Math.abs(v - mid)) + '</td>' +
      '</tr>';
    }).join('');

    var lead = AXIS_ORDER.map(function (a) {
      var meta = scoring.axes[a];
      var v = r.raw[a];
      var high = v > mid;
      var letter = high ? meta.high_pole : meta.low_pole;
      return meta.name_zh + ' ' + v + '/' + range[1] + '（' +
        (data.letter_labels[letter] || letter) + ' ' + letter + '）';
    }).join('、');

    var answers = items.map(function (it, i) {
      return '<li><span class="n">' + pad2(i + 1) + '</span>' +
        '<span class="pair">' + escHtml(it.left_zh) + ' / ' + escHtml(it.right_zh) + '</span>' +
        '<span class="v">' + escHtml(readLabel(it, answer[i] || 3)) + '</span></li>';
    }).join('');

    var html = '<!DOCTYPE html>\n<html lang="zh-CN">\n<head>\n<meta charset="utf-8">\n' +
      '<meta name="viewport" content="width=device-width, initial-scale=1">\n' +
      '<title>' + escHtml(t.code) + ' ' + escHtml(t.name_zh) + ' · 十六型测试报告</title>\n' +
      '<style>\n' +
      ':root{color-scheme:light}\n' +
      '*{box-sizing:border-box}\n' +
      'body{margin:0;padding:48px 20px;background:#f5f6f8;color:#14161a;' +
        'font-family:"DM Sans","Microsoft YaHei","PingFang SC","Noto Sans SC",sans-serif;' +
        'line-height:1.72;-webkit-font-smoothing:antialiased}\n' +
      '.sheet{max-width:780px;margin:0 auto;padding:52px 56px 44px;background:#fff;' +
        'border:1px solid #e5e8ed;border-radius:16px;box-shadow:0 1px 2px rgba(20,22,26,.04)}\n' +
      'header{display:flex;justify-content:space-between;align-items:baseline;gap:16px;' +
        'padding-bottom:16px;border-bottom:1px solid #edeff3}\n' +
      '.brand{font-weight:600;font-size:15px;letter-spacing:.01em;color:#14161a}\n' +
      '.brand i{display:inline-block;width:8px;height:8px;margin-right:7px;border-radius:2px;' +
        'background:' + accent + ';vertical-align:1px}\n' +
      '.meta{font-family:"Fragment Mono",ui-monospace,monospace;font-size:11px;line-height:1.7;' +
        'color:#8b919b;text-align:right;white-space:nowrap}\n' +
      '.code{font-family:"Host Grotesk","DM Sans",sans-serif;font-size:76px;line-height:1;' +
        'letter-spacing:-.03em;font-weight:600;color:' + accent + ';margin:34px 0 10px}\n' +
      'h1{margin:0;font-size:27px;line-height:1.3;font-weight:600}\n' +
      '.sub{margin:6px 0 0;font-size:14px;color:#5c6270}\n' +
      '.lead{margin:26px 0 0;padding:2px 0 2px 16px;border-left:3px solid ' + accent + ';' +
        'color:#3b414e;font-size:15px}\n' +
      'h2{margin:38px 0 12px;font-size:12px;letter-spacing:.14em;font-weight:600;' +
        'text-transform:uppercase;color:#8b919b}\n' +
      'table{width:100%;border-collapse:collapse;font-size:14px}\n' +
      'th,td{padding:10px 6px;text-align:left;border-bottom:1px solid #edeff3;vertical-align:top}\n' +
      'th{font-size:11px;font-weight:500;letter-spacing:.1em;text-transform:uppercase;color:#9aa0a9}\n' +
      'td .en{font-family:"Fragment Mono",ui-monospace,monospace;font-size:11px;color:#a4aab3}\n' +
      'td.lead-pole{color:' + accent + ';font-weight:500}\n' +
      'td.num{font-family:"Fragment Mono",ui-monospace,monospace;white-space:nowrap;color:#3b414e}\n' +
      'ol.answers{list-style:none;margin:0;padding:0;font-size:13px;color:#3b414e}\n' +
      'ol.answers li{display:flex;gap:12px;align-items:baseline;padding:7px 0;' +
        'border-bottom:1px dashed #f1f2f5}\n' +
      'ol.answers .n{flex:0 0 26px;font-family:"Fragment Mono",ui-monospace,monospace;color:#adb2bb}\n' +
      'ol.answers .pair{flex:1 1 auto}\n' +
      'ol.answers .v{flex:0 0 auto;color:#5c6270;text-align:right}\n' +
      'footer{margin-top:38px;padding-top:18px;border-top:1px solid #edeff3;' +
        'font-size:12px;line-height:1.75;color:#8b919b}\n' +
      'footer p{margin:0 0 6px}\n' +
      '@media print{body{padding:0;background:#fff}.sheet{border:0;border-radius:0;' +
        'box-shadow:none;padding:24px 0;max-width:none}' +
        'h2{break-after:avoid}ol.answers li{break-inside:avoid}}\n' +
      '@media (max-width:640px){.sheet{padding:32px 22px}.code{font-size:56px}' +
        'header{flex-wrap:wrap}.meta{text-align:left}ol.answers li{flex-wrap:wrap;gap:4px 12px}}\n' +
      '</style>\n</head>\n<body>\n<div class="sheet">\n' +
      '<header><div class="brand"><i></i>' + escHtml(data.site_name) + '</div>' +
        '<div class="meta">十六型简版测试 · 报告<br>' + nowStamp() + '</div></header>\n' +
      '<div class="code">' + escHtml(t.code) + '</div>\n' +
      '<h1>' + escHtml(t.name_zh) + ' · ' + escHtml(t.nickname_en) + '</h1>\n' +
      '<p class="sub">' + escHtml(t.role_name_zh) + '</p>\n' +
      '<p class="lead">' + escHtml(t.tagline) + '</p>\n' +
      '<p class="lead" style="border-left-color:#e5e8ed;color:#5c6270;font-size:14px">' +
        '32 道题的作答换算成四个维度：' + escHtml(lead) +
        '。分数区间 ' + range[0] + '–' + range[1] + '，中点 ' + mid +
        '；越靠近两端倾向越明显，越靠近中点两侧越均衡。</p>\n' +
      '<h2>四个维度</h2>\n' +
      '<table><thead><tr><th>维度</th><th>更接近</th><th>得分</th><th>倾向</th></tr></thead>' +
        '<tbody>' + tableRows + '</tbody></table>\n' +
      '<h2>三十二个作答</h2>\n' +
      '<ol class="answers">' + answers + '</ol>\n' +
      '<footer>' +
        '<p>题目来自 OEJTS 1.2（Open Extended Jungian Type Scales，CC BY-NC-SA 4.0），' +
        '中文译文由本站新译；计分方程按原量表在本机执行。</p>' +
        '<p>完整解读见本站「十六型 → ' + escHtml(t.code) + '」页面。' +
        '本报告由 ' + escHtml(data.site_name) + ' 在你的浏览器里生成，未上传任何数据、未写入任何存储。</p>' +
        '<p>本站为非官方衍生作品，类型描述来自 16personalities.com（NERIS Analytics Limited），' +
        '与其没有隶属关系。测试结果仅供自我探索参考，不构成心理诊断或任何专业意见。</p>' +
      '</footer>\n</div>\n</body>\n</html>\n';

    return { html: html, filename: 'MBTI-' + t.code + '-报告.html' };
  }

  /* ── 结果卡片：1080×1350 竖版图片（2 倍绘制）──────────────────────── */
  var CARD_W = 1080;
  var CARD_H = 1350;
  var F_DISPLAY = '"Host Grotesk","Microsoft YaHei","PingFang SC","Noto Sans SC",sans-serif';
  var F_BODY = '"DM Sans","Microsoft YaHei","PingFang SC","Noto Sans SC",sans-serif';
  var F_MONO = '"Fragment Mono",ui-monospace,Menlo,Consolas,monospace';

  function roundRect(ctx, x, y, w, h, r) {
    var rr = Math.min(r, h / 2, w / 2);
    ctx.beginPath();
    ctx.moveTo(x + rr, y);
    ctx.arcTo(x + w, y, x + w, y + h, rr);
    ctx.arcTo(x + w, y + h, x, y + h, rr);
    ctx.arcTo(x, y + h, x, y, rr);
    ctx.arcTo(x, y, x + w, y, rr);
    ctx.closePath();
  }

  function wrapText(ctx, text, x, y, maxW, lineH, maxLines) {
    var line = '';
    var lines = [];
    for (var i = 0; i < text.length; i++) {
      var test = line + text[i];
      if (line && ctx.measureText(test).width > maxW) {
        lines.push(line);
        line = text[i];
      } else {
        line = test;
      }
    }
    if (line) { lines.push(line); }
    if (maxLines && lines.length > maxLines) {
      lines = lines.slice(0, maxLines);
      lines[maxLines - 1] = lines[maxLines - 1].slice(0, -1) + '…';
    }
    lines.forEach(function (l, i) { ctx.fillText(l, x, y + i * lineH); });
    return lines.length;
  }

  function mulberry32(seed) {
    return function () {
      seed |= 0; seed = (seed + 0x6D2B79F5) | 0;
      var t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  function drawCard(r) {
    var t = r.t;
    var accent = cssVar(t.accent) || '#88619a';
    var accentLight = shade(accent, .28);
    var brand = cssVar('--ds-color-brand') || '#3b6fd4';
    var brandLight = cssVar('--ds-color-brand-light') || '#8fb4ff';
    var mid = scoring.midpoint;
    var range = scoring.range;
    var PAD = 88;
    var innerW = CARD_W - PAD * 2;

    var canvas = document.createElement('canvas');
    canvas.width = CARD_W * 2;
    canvas.height = CARD_H * 2;
    var ctx = canvas.getContext('2d');
    ctx.scale(2, 2);
    ctx.textBaseline = 'alphabetic';

    /* 背景：深蓝黑渐变 + 两团辉光 */
    var bg = ctx.createLinearGradient(0, 0, 0, CARD_H);
    bg.addColorStop(0, '#0b1220');
    bg.addColorStop(.46, '#0a0a0c');
    bg.addColorStop(1, '#0d1524');
    ctx.fillStyle = bg;
    ctx.fillRect(0, 0, CARD_W, CARD_H);

    var g1 = ctx.createRadialGradient(CARD_W * .18, CARD_H * .08, 0, CARD_W * .18, CARD_H * .08, CARD_W * .78);
    g1.addColorStop(0, 'rgba(45,95,158,.28)');
    g1.addColorStop(1, 'rgba(45,95,158,0)');
    ctx.fillStyle = g1;
    ctx.fillRect(0, 0, CARD_W, CARD_H);

    var g2 = ctx.createRadialGradient(CARD_W * .92, CARD_H * .82, 0, CARD_W * .92, CARD_H * .82, CARD_W * .6);
    g2.addColorStop(0, alphaOf(accent, .2));
    g2.addColorStop(1, alphaOf(accent, 0));
    ctx.fillStyle = g2;
    ctx.fillRect(0, 0, CARD_W, CARD_H);

    /* 星点：确定性随机，同一结果每次一样 */
    var rand = mulberry32(t.code.charCodeAt(0) * 977 + t.code.charCodeAt(3) * 31);
    ctx.fillStyle = '#9db8e8';
    for (var s = 0; s < 90; s++) {
      var sx = rand() * CARD_W;
      var sy = rand() * CARD_H;
      var sr = .6 + rand() * 1.4;
      ctx.globalAlpha = .1 + rand() * .3;
      ctx.beginPath();
      ctx.arc(sx, sy, sr, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.globalAlpha = 1;

    /* 顶部品牌渐变细条 */
    var bar = ctx.createLinearGradient(0, 0, CARD_W, 0);
    bar.addColorStop(0, brand);
    bar.addColorStop(1, brandLight);
    ctx.fillStyle = bar;
    ctx.fillRect(0, 0, CARD_W, 4);

    /* 品牌行 */
    ctx.fillStyle = accentLight;
    ctx.beginPath();
    ctx.moveTo(PAD + 11, 92);
    ctx.lineTo(PAD + 24, 105);
    ctx.lineTo(PAD + 11, 118);
    ctx.lineTo(PAD - 2, 105);
    ctx.closePath();
    ctx.fill();

    ctx.fillStyle = '#f4f6fa';
    ctx.font = '600 30px ' + F_DISPLAY;
    ctx.fillText(data.site_name, PAD + 40, 116);
    var nameW = ctx.measureText(data.site_name).width;

    var chipX = PAD + 40 + nameW + 16;
    roundRect(ctx, chipX, 92, 40, 26, 6);
    ctx.strokeStyle = 'rgba(244,246,250,.24)';
    ctx.lineWidth = 1;
    ctx.stroke();
    ctx.fillStyle = 'rgba(244,246,250,.62)';
    ctx.font = '400 16px ' + F_MONO;
    ctx.textAlign = 'center';
    ctx.fillText('16', chipX + 20, 110);
    ctx.textAlign = 'left';

    ctx.fillStyle = 'rgba(244,246,250,.38)';
    ctx.font = '400 19px ' + F_MONO;
    ctx.textAlign = 'right';
    ctx.fillText('OEJTS 1.2 · 32 ITEMS', CARD_W - PAD, 112);
    ctx.textAlign = 'left';

    ctx.strokeStyle = 'rgba(255,255,255,.09)';
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(PAD, 156.5);
    ctx.lineTo(CARD_W - PAD, 156.5);
    ctx.stroke();

    /* 类型代码 */
    ctx.fillStyle = accentLight;
    ctx.font = '600 196px ' + F_DISPLAY;
    ctx.fillText(t.code, PAD - 6, 404);

    /* 名称 */
    ctx.fillStyle = '#f7f8fb';
    ctx.font = '500 54px ' + F_BODY;
    ctx.fillText(t.name_zh, PAD, 494);
    var zhW = ctx.measureText(t.name_zh).width;

    ctx.fillStyle = 'rgba(244,246,250,.46)';
    ctx.font = '400 26px ' + F_MONO;
    ctx.fillText(t.nickname_en + ' · ' + t.role_name_zh, PAD + zhW + 20, 494);

    /* 标语 */
    ctx.fillStyle = 'rgba(244,246,250,.68)';
    ctx.font = '400 33px ' + F_BODY;
    wrapText(ctx, t.tagline, PAD, 582, innerW, 50, 2);

    /* 四维度 */
    var rowTop = 718;
    var rowGap = 120;
    var trackW = innerW;
    var halfW = trackW / 2;

    AXIS_ORDER.forEach(function (a, idx) {
      var meta = scoring.axes[a];
      var v = r.raw[a];
      var high = v > mid;
      var letter = high ? meta.high_pole : meta.low_pole;
      var other = high ? meta.low_pole : meta.high_pole;
      var pct = r.pcts[a] || 0;
      var y = rowTop + idx * rowGap;

      ctx.textAlign = 'left';
      ctx.fillStyle = 'rgba(244,246,250,.34)';
      ctx.font = '400 21px ' + F_MONO;
      ctx.fillText(a, PAD, y);

      ctx.fillStyle = 'rgba(244,246,250,.82)';
      ctx.font = '400 26px ' + F_BODY;
      ctx.fillText(meta.name_zh, PAD + 52, y);

      ctx.fillStyle = 'rgba(244,246,250,.5)';
      ctx.font = '400 22px ' + F_MONO;
      ctx.textAlign = 'right';
      ctx.fillText(v + ' / ' + range[1], CARD_W - PAD, y);
      ctx.textAlign = 'left';

      /* 轨道 */
      var ty = y + 26;
      roundRect(ctx, PAD, ty, trackW, 6, 3);
      ctx.fillStyle = 'rgba(255,255,255,.1)';
      ctx.fill();

      /* 从中心向外填充：与网页 .track .fill 同一几何 */
      var fillW = halfW * pct / 100;
      if (fillW > 1) {
        var fx = high ? PAD + halfW : PAD + halfW - fillW;
        var grad = ctx.createLinearGradient(fx, 0, fx + fillW, 0);
        grad.addColorStop(0, accent);
        grad.addColorStop(1, accentLight);
        roundRect(ctx, fx, ty, fillW, 6, 3);
        ctx.fillStyle = grad;
        ctx.fill();
      }

      /* 中点 */
      ctx.strokeStyle = 'rgba(255,255,255,.32)';
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(PAD + halfW, ty - 5);
      ctx.lineTo(PAD + halfW, ty + 11);
      ctx.stroke();

      /* 两端极字母：亮的那端用类型色 */
      ctx.font = '400 22px ' + F_MONO;
      ctx.fillStyle = high ? 'rgba(244,246,250,.42)' : accentLight;
      ctx.fillText(other, PAD, ty + 32);
      ctx.fillStyle = high ? accentLight : 'rgba(244,246,250,.42)';
      ctx.textAlign = 'right';
      ctx.fillText(letter, CARD_W - PAD, ty + 32);
      ctx.textAlign = 'left';
    });

    /* 页脚 */
    ctx.strokeStyle = 'rgba(255,255,255,.09)';
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(PAD, 1200.5);
    ctx.lineTo(CARD_W - PAD, 1200.5);
    ctx.stroke();

    ctx.fillStyle = 'rgba(244,246,250,.5)';
    ctx.font = '400 25px ' + F_BODY;
    ctx.fillText('32 题五点量表 · 全部在本机计算，未上传', PAD, 1252);

    ctx.fillStyle = 'rgba(244,246,250,.32)';
    ctx.font = '400 20px ' + F_BODY;
    ctx.fillText('非官方衍生作品 · 仅供自我探索', PAD, 1290);

    ctx.font = '400 20px ' + F_MONO;
    ctx.textAlign = 'right';
    ctx.fillText(nowStamp().slice(0, 10), CARD_W - PAD, 1290);
    ctx.textAlign = 'left';

    return canvas;
  }

  function cardToBlob(canvas) {
    /* 以 2 倍尺寸绘制、再高质量缩到 1080×1350 输出：
       文字与细线保留超采样后的锐利边缘，文件却只有一倍尺寸的体积 */
    var out = document.createElement('canvas');
    out.width = CARD_W;
    out.height = CARD_H;
    var octx = out.getContext('2d');
    octx.imageSmoothingEnabled = true;
    octx.imageSmoothingQuality = 'high';
    octx.drawImage(canvas, 0, 0, CARD_W, CARD_H);

    return new Promise(function (resolve) {
      if (out.toBlob) {
        out.toBlob(function (b) { resolve(b); }, 'image/png');
        return;
      }
      /* 老引擎回退：dataURL → Blob */
      var data = out.toDataURL('image/png');
      var bin = atob(data.split(',')[1]);
      var buf = new Uint8Array(bin.length);
      for (var i = 0; i < bin.length; i++) { buf[i] = bin.charCodeAt(i); }
      resolve(new Blob([buf], { type: 'image/png' }));
    });
  }

  function ensureFonts() {
    if (!document.fonts || !document.fonts.load) { return Promise.resolve(); }
    return Promise.all([
      document.fonts.load('600 196px "Host Grotesk"'),
      document.fonts.load('400 22px "Fragment Mono"'),
      document.fonts.load('500 54px "DM Sans"')
    ]).then(function () { return document.fonts.ready; }).catch(function () { });
  }

  function setNote(text, revert) {
    var note = document.getElementById('export-note');
    if (!note) { return; }
    if (!note.dataset.original) { note.dataset.original = note.textContent; }
    note.textContent = text;
    note.classList.add('is-done');
    if (revert !== false) {
      window.clearTimeout(note._t);
      note._t = window.setTimeout(function () {
        note.textContent = note.dataset.original;
        note.classList.remove('is-done');
      }, 4000);
    }
  }

  function bindExport(r) {
    var btnReport = document.getElementById('btn-export-report');
    var btnCard = document.getElementById('btn-export-card');

    if (btnReport) {
      btnReport.addEventListener('click', function () {
        var out = buildReport(r);
        var ok = downloadBlob(new Blob([out.html], { type: 'text/html;charset=utf-8' }), out.filename);
        setNote(ok ? ('已保存 ' + out.filename + '，用浏览器打开即可，Ctrl+P 可存成 PDF。') : '这个浏览器不允许下载，请换一个浏览器试试。');
      });
    }

    if (btnCard) {
      btnCard.addEventListener('click', function () {
        var label = btnCard.innerHTML;
        btnCard.disabled = true;
        btnCard.innerHTML = '生成中…';
        ensureFonts().then(function () {
          return cardToBlob(drawCard(r));
        }).then(function (blob) {
          var name = 'MBTI-' + r.t.code + '-卡片.png';
          var ok = downloadBlob(blob, name);
          setNote(ok ? ('已保存 ' + name + '（1080×1350），可以直接发出去。') : '这个浏览器不允许下载，请换一个浏览器试试。');
        }).catch(function () {
          setNote('图片生成失败，请改用「导出报告」。');
        }).then(function () {
          btnCard.disabled = false;
          btnCard.innerHTML = label;
        });
      });
    }
  }

  /* ── 绑定 32 个 fieldset ──────────────────────────────────────────── */
  var qs = Array.prototype.slice.call(quiz.querySelectorAll('.q'));
  qs.forEach(function (fieldset, i) {
    var echo = fieldset.querySelector('.q-echo');
    echoEls[i] = echo;
    fieldset.addEventListener('change', function (e) {
      var v = parseInt(e.target.value, 10);
      if (!v) { return; }
      answer[i] = v;
      if (echo) {
        echo.innerHTML = '你选的是：<b>' + readLabel(items[i], v) + '</b>';
      }
      renderProgress();
      var answered = answer.filter(function (x) { return x > 0; }).length;
      if (hintEl) {
        var left = total - answered;
        hintEl.textContent = left > 0 ? ('还有 ' + left + ' 题未答') : '已答完 32 题';
      }
      var isLast = i === total - 1;
      if (!isLast) {
        var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
        var go = function () { show(i + 1, true); };
        if (reduce) { go(); } else { window.setTimeout(go, 320); }
      }
    });
  });

  /* ── 跳转条 ───────────────────────────────────────────────────────── */
  if (jumpBar) {
    var frag = document.createDocumentFragment();
    for (var i = 0; i < total; i++) {
      var b = document.createElement('button');
      b.type = 'button';
      b.textContent = String(i + 1);
      b.setAttribute('aria-label', '跳到第 ' + (i + 1) + ' 题');
      b.dataset.idx = String(i);
      b.addEventListener('click', function (e) { show(parseInt(e.currentTarget.dataset.idx, 10), true); });
      frag.appendChild(b);
    }
    jumpBar.appendChild(frag);
  }

  /* ── 上一题 / 下一题 / 开始 ───────────────────────────────────────── */
  if (prevBtn) { prevBtn.addEventListener('click', function () { show(current - 1, true); }); }
  if (nextBtn) {
    nextBtn.addEventListener('click', function () {
      if (current === total - 1) {
        var answered = answer.filter(function (x) { return x > 0; }).length;
        if (answered < total) {
          var firstMissing = answer.indexOf(0);
          show(firstMissing, true);
          return;
        }
        quizWrap.hidden = true;
        renderResult();
        return;
      }
      show(current + 1, true);
    });
  }
  var startBtn = document.getElementById('btn-start');
  if (startBtn) {
    startBtn.addEventListener('click', function () {
      startCard.hidden = true;
      quizWrap.hidden = false;
      quizWrap.querySelectorAll('input[type="radio"]').forEach(function (inp) { inp.tabIndex = -1; });
      show(0, true);
    });
  }

  /* ── 切进步进模式（HTML 默认是长卷）───────────────────────────────── */
  quiz.setAttribute('data-mode', 'stepper');
  quizWrap.hidden = true;
  show(0, false);
  bindHistoryUI();
})();
