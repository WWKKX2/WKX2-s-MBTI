'use strict';

/* quiz.js — 十六型测试（简版 OEJTS 32 题 / 完整版 82 题）：一题一屏 + 随机题序 + 本地计分
   设计约束：
     · 页面 HTML 里 82 题默认平铺成长卷（无 JS 时完整可读、可作答）；
       JS 启动后才把 .quiz 切成步进模式（data-mode="stepper"），只显示当前题。
     · 题库由构建期注入 <script type="application/json" id="quiz-data">，
       运行时不发起任何网络请求。
     · 每次开始（或重测）用 Fisher–Yates 打乱显示顺序 order；answer 仍按规范序
       （题目在题库里的固定下标）存储，计分只看题目 id，与显示顺序无关。
     · 测试历史只写本机 localStorage（键 wkx2mbti.history.v1），
       最多 20 条，随时可在页面上单条删除或清空。 */

(function () {
  var dataEl = document.getElementById('quiz-data');
  var quiz = document.getElementById('quiz');
  if (!dataEl || !quiz) { return; }

  var data = JSON.parse(dataEl.textContent);
  var scoring = data.scoring;
  var types = data.types;
  var ipipScale = data.ipip_scale || { min: 10, max: 50, midpoint: 30,
    labels_zh: ['非常不符合', '有些不符合', '中立', '有些符合', '非常符合'] };
  var extraMeta = data.extra_axis || { key: 'ES', name_zh: '情绪稳定性', high_label: '稳定', low_label: '敏感' };

  var AXES = Object.keys(scoring.axes);          // EI SN TF JP
  var AXIS_ORDER = ['EI', 'SN', 'TF', 'JP'];
  /* IPIP 四个因子换算到「OEJTS 高极方向」的符号：
     OEJTS 高极 = E / N / T / P；
     IPIP 高因子 = E（同向 +）、O（→N，+）、A（→F，与 T 反向 −）、C（→J，与 P 反向 −）。 */
  var IPIP_SIGN = { EI: 1, SN: 1, TF: -1, JP: -1 };

  /* 两套版本的规范题序（固定不变，与显示顺序无关）：
     quick = OEJTS 32 题；full = OEJTS 32 题 + IPIP-50 题。
     每个 item 带 ci（规范下标）、inst（oejts / ipip）、kind（pair / stmt）。 */
  var MODES = {
    quick: { key: 'quick', label: '简版', total: 0, items: [] },
    full: { key: 'full', label: '完整版', total: 0, items: [] }
  };
  data.items.forEach(function (it, i) {
    var q = { id: it.id, axis: it.axis, kind: 'pair', inst: 'oejts', ci: i,
              left_zh: it.left_zh, left_en: it.left_en, right_zh: it.right_zh, right_en: it.right_en };
    MODES.quick.items.push(q);
    MODES.full.items.push(q);
  });
  (data.ipip || []).forEach(function (it, j) {
    var q = { id: it.id, axis: it.axis, kind: 'stmt', inst: 'ipip', ci: data.items.length + j,
              high: it.high, zh: it.zh, en: it.en, dir: it.dir };
    MODES.full.items.push(q);
  });
  MODES.quick.total = MODES.quick.items.length;
  MODES.full.total = MODES.full.items.length;

  var mode = 'quick';
  var items = MODES.quick.items;
  var total = MODES.quick.total;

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
  var order = [];       // 显示顺序：order[显示位置] = 规范下标 ci
  var domByCi = {};     // 规范下标 → fieldset（绑定时一次性建好）
  var current = 0;      // 当前显示位置

  function setMode(m) {
    mode = MODES[m] ? m : 'quick';
    items = MODES[mode].items;
    total = MODES[mode].total;
    answer = new Array(total).fill(0);
    order = [];
    for (var i = 0; i < total; i++) { order.push(i); }
    current = 0;
  }
  setMode('quick');

  function axisItems() {
    var map = {};
    AXIS_ORDER.forEach(function (a) { map[a] = []; });
    items.forEach(function (it, i) {
      if (map[it.axis]) { map[it.axis].push(i); }
    });
    return map;
  }

  function shuffle(arr) {
    /* Fisher–Yates 洗牌：每个排列等概率 */
    for (var i = arr.length - 1; i > 0; i--) {
      var j = Math.floor(Math.random() * (i + 1));
      var t = arr[i]; arr[i] = arr[j]; arr[j] = t;
    }
    return arr;
  }

  function curItem() { return items[order[current]]; }

  /* ── 荣格八维：由四字母类型推导的功能栈（不是八维实测）─────────────── */
  var FUNC_BY_ID = data.functions || {};
  var STACK_POS_KEYS = ['dominant', 'auxiliary', 'tertiary', 'inferior'];

  function funcStack(t) { return (t && t.stack) ? t.stack : []; }
  function funcShadow(t) { return (t && t.shadow) ? t.shadow : []; }
  function fnLabel(fid) { return FUNC_BY_ID[fid] ? FUNC_BY_ID[fid].name_zh : fid; }
  function fnColor(fid) { return FUNC_BY_ID[fid] ? 'var(' + FUNC_BY_ID[fid].color + ')' : 'var(--ds-color-brand)'; }

  function stackHtml(t) {
    var pos = data.positions || {};
    var stack = funcStack(t);
    if (!stack.length) { return ''; }
    var items = stack.map(function (fid, i) {
      return '<span class="rs-item" style="--fn-color:' + fnColor(fid) + '">' +
        '<i>' + (pos[STACK_POS_KEYS[i]] || '') + '</i><b>' + fid + '</b><em>' + escHtml(fnLabel(fid)) + '</em></span>';
    }).join('<span class="rs-arrow" aria-hidden="true">→</span>');
    var shadow = funcShadow(t).map(function (fid) { return fid + ' ' + escHtml(fnLabel(fid)); }).join(' → ');
    return '<div class="result-stack">' +
      '<div class="result-stack-head"><h3>认知功能栈</h3><a class="more" href="functions.html">八维详解 →</a></div>' +
      '<div class="result-stack-bar">' + items + '</div>' +
      '<div class="result-stack-shadow">阴影功能：' + shadow + '</div>' +
      '<p class="result-stack-note">由类型 ' + t.code + ' 按通行八维理论推导（阳面主导 → 辅助 → 第三 → 劣势），不是八维实测结果。</p>' +
    '</div>';
  }

  var readLabel = function (it, v) {
    if (it.kind === 'stmt') {
      return (ipipScale.labels_zh || [])[v - 1] || '';
    }
    if (v === 3) { return '两者皆可'; }
    if (v === 1) { return '完全偏「' + it.left_zh + '」'; }
    if (v === 2) { return '偏向「' + it.left_zh + '」'; }
    if (v === 4) { return '偏向「' + it.right_zh + '」'; }
    return '完全偏「' + it.right_zh + '」';
  };

  /* ── 进度点阵 ─────────────────────────────────────────────────────── */
  function renderProgress() {
    if (!progEl) { return; }
    progEl.classList.toggle('is-full', mode === 'full');
    var map = axisItems();
    var curAxis = curItem() ? curItem().axis : '';
    var html = '';
    AXIS_ORDER.forEach(function (a) {
      var idxs = map[a];
      var done = idxs.filter(function (i) { return answer[i] > 0; }).length;
      var cur = curAxis === a;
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

  /* ── 显示某一题（pos 是显示位置，不是规范下标）─────────────────────── */
  function show(pos, focus) {
    current = Math.max(0, Math.min(total - 1, pos));
    var curCi = order[current];
    var qs = quiz.querySelectorAll('.q');
    for (var k = 0; k < qs.length; k++) {
      var ci = parseInt(qs[k].getAttribute('data-ci'), 10);
      qs[k].classList.toggle('is-current', ci === curCi);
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
      hintEl.textContent = left > 0 ? ('还有 ' + left + ' 题未答') : ('已答完 ' + total + ' 题');
    }
    renderProgress();
    if (focus) {
      var fieldset = domByCi[curCi];
      if (fieldset) {
        var first = fieldset.querySelector('input[type="radio"]:checked') ||
                    fieldset.querySelector('input[type="radio"]');
        if (first) { first.focus({ preventScroll: true }); }
      }
    }
    saveResume();
  }

  /* ── 计分 ─────────────────────────────────────────────────────────── */
  function oeScores() {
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
    return raw;
  }

  function ipipScores() {
    var sums = {};
    AXIS_ORDER.forEach(function (a) { sums[a] = 0; });
    sums[extraMeta.key] = 0;
    items.forEach(function (it, i) {
      if (it.inst !== 'ipip') { return; }
      var v = answer[i] || 3;
      var val = it.dir > 0 ? v : (6 - v);     /* 负向题：6 − 作答 */
      var k = it.axis;
      sums[k] = (sums[k] || 0) + val;
    });
    return sums;
  }

  function score() {
    var oe = oeScores();
    var ip = null;
    var pct = {};
    var spanOe = (scoring.range[1] - scoring.range[0]) / 2;          // 16
    var spanIp = (ipipScale.max - ipipScale.min) / 2;                 // 20
    AXIS_ORDER.forEach(function (a) {
      if (mode === 'full') {
        if (!ip) { ip = ipipScores(); }
        var z1 = (oe[a] - scoring.midpoint) / spanOe;                 // −1 … +1（OEJTS 高极方向）
        var z2 = (ip[a] - ipipScale.midpoint) / spanIp;               // −1 … +1（IPIP 因子高分方向）
        var z = (z1 + IPIP_SIGN[a] * z2) / 2;
        pct[a] = 50 + 50 * z;
      } else {
        pct[a] = (oe[a] - scoring.range[0]) / (scoring.range[1] - scoring.range[0]) * 100;
      }
    });
    var letters = '';
    AXIS_ORDER.forEach(function (a) {
      var meta = scoring.axes[a];
      letters += pct[a] > 50 ? meta.high_pole : meta.low_pole;
    });
    return { mode: mode, oe: oe, ip: ip, pct: pct, code: letters };
  }

  function pad2(n) { return String(n).padStart(2, '0'); }

  /* 一次作答 → 一份可存档的快照。历史回看与当场结果用同一套数据，渲染才不会走样。
     v2 记录：mode + OEJTS 原始分 oe + IPIP 因子分 ip（简版为 null）+ 0–100 位置 pct + 作答 ans */
  function makeSnapshot(r, t, ans) {
    return { v: 2, ts: Date.now(), mode: r.mode, code: r.code, oe: r.oe, ip: r.ip, pct: r.pct,
             ans: ans.slice(), t: t };
  }

  /* v1（旧版简版记录：只有 raw=OEJTS 原始分）→ v2，老历史照样能回看 */
  function normalizeSnap(rec) {
    if (!rec) { return null; }
    if (rec.v === 1 || (rec.v == null && rec.raw)) {
      var pct = {};
      AXIS_ORDER.forEach(function (a) {
        pct[a] = (rec.raw[a] - scoring.range[0]) / (scoring.range[1] - scoring.range[0]) * 100;
      });
      return { v: 2, ts: rec.ts, mode: 'quick', code: rec.code, oe: rec.raw, ip: null, pct: pct,
               ans: rec.ans || [], t: types[rec.code] };
    }
    return { v: 2, ts: rec.ts, mode: rec.mode || 'quick', code: rec.code, oe: rec.oe || rec.raw || {},
             ip: rec.ip || null, pct: rec.pct || {}, ans: rec.ans || [], t: types[rec.code] };
  }

  /* 快照 → 渲染所需的统一视图（网页结果卡 / 报告 / 卡片共用） */
  function viewOf(snap) {
    var t = snap.t || types[snap.code];
    var isFull = snap.mode === 'full';
    var rows = {};
    var pcts = {};
    AXIS_ORDER.forEach(function (a) {
      var meta = scoring.axes[a];
      var pv = (snap.pct && typeof snap.pct[a] === 'number')
        ? snap.pct[a]
        : (snap.oe[a] - scoring.range[0]) / (scoring.range[1] - scoring.range[0]) * 100;
      var high = pv > 50;
      pcts[a] = Math.min(50, Math.abs(pv - 50));
      rows[a] = {
        pv: pv,
        high: high,
        letter: high ? meta.high_pole : meta.low_pole,
        other: high ? meta.low_pole : meta.high_pole,
        oe: snap.oe ? snap.oe[a] : null,
        ip: snap.ip ? snap.ip[a] : null
      };
    });
    var extra = null;
    if (isFull && snap.ip && typeof snap.ip[extraMeta.key] === 'number') {
      var ev = snap.ip[extraMeta.key];
      extra = {
        raw: ev,
        pv: (ev - ipipScale.min) / (ipipScale.max - ipipScale.min) * 100,
        label: ev > ipipScale.midpoint ? extraMeta.high_label : extraMeta.low_label
      };
    }
    return {
      snap: snap, mode: snap.mode || 'quick', isFull: isFull, t: t,
      rows: rows, pcts: pcts, extra: extra,
      items: isFull ? MODES.full.items : MODES.quick.items
    };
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
    snap = normalizeSnap(snap);
    var t = snap && snap.t;
    if (!t) { return; }
    var view = viewOf(snap);
    var isFull = view.isFull;

    var axisRows = AXIS_ORDER.map(function (a) {
      var meta = scoring.axes[a];
      var row = view.rows[a];
      /* 网页轨道的填充量 = |位置 − 50|（0–50），与旧版 axisPct 的几何一致 */
      var fillW = Math.abs(row.pv - 50);
      var fill = row.high
        ? '<span class="fill high" style="width:' + fillW.toFixed(1) + '%"></span>'
        : '<span class="fill low" style="width:' + fillW.toFixed(1) + '%"></span>';
      var scoreLabel = isFull
        ? ('OE ' + row.oe + ' · IP ' + row.ip)
        : (row.oe + ' / ' + scoring.range[1]);
      var scoreCell = isFull
        ? (Math.round(row.pv) + ' / 100')
        : (row.oe + ' / ' + scoring.range[1]);
      return '' +
        '<div class="track-row">' +
          '<div class="track-label"><span class="en">' + a + '</span>' +
            '<span class="zh">' + meta.name_zh + '</span>' +
            '<span class="score">' + scoreLabel + '</span></div>' +
          '<div class="track">' + fill + '<span class="mid"></span>' +
            '<div class="track-ends"><span class="' + (row.high ? '' : 'on') + '">' + row.other + '</span>' +
            '<span class="' + (row.high ? 'on' : '') + '">' + row.letter + '</span></div>' +
          '</div>' +
          '<div class="score-cell">' + scoreCell + '</div>' +
        '</div>';
    }).join('');

    if (view.extra) {
      var ex = view.extra;
      var exHigh = ex.pv > 50;
      var exW = Math.abs(ex.pv - 50);
      axisRows += '' +
        '<div class="track-row is-extra">' +
          '<div class="track-label"><span class="en">' + extraMeta.key + '</span>' +
            '<span class="zh">' + extraMeta.name_zh + '（附加，不参与四字母）</span>' +
            '<span class="score">IPIP ' + ex.raw + ' / ' + ipipScale.max + '</span></div>' +
          '<div class="track">' +
            (exHigh
              ? '<span class="fill high" style="width:' + exW.toFixed(1) + '%"></span>'
              : '<span class="fill low" style="width:' + exW.toFixed(1) + '%"></span>') +
            '<span class="mid"></span>' +
            '<div class="track-ends"><span class="' + (exHigh ? '' : 'on') + '">' + extraMeta.low_label + '</span>' +
            '<span class="' + (exHigh ? 'on' : '') + '">' + extraMeta.high_label + '</span></div>' +
          '</div>' +
          '<div class="score-cell">' + ex.raw + ' / ' + ipipScale.max + '</div>' +
        '</div>';
    }

    var review = view.items.map(function (it, i) {
      var v = (snap.ans && snap.ans[i]) || 3;
      var prompt = it.kind === 'stmt' ? it.zh : (it.left_zh + ' / ' + it.right_zh);
      return '<li><span class="n">' + String(i + 1).padStart(2, '0') + '</span>' +
        '<span>' + escHtml(prompt) + '</span>' +
        '<span class="v">' + escHtml(readLabel(it, v)) + '</span></li>';
    }).join('');

    var flag = opts.fromHistory
      ? '<div class="result-history-flag">' +
          '<span class="flag-text">正在查看 ' + fmtHistTime(snap.ts) + ' 的记录（' +
            (isFull ? '完整版 · 82 题' : '简版 · 32 题') + '）</span>' +
          '<button class="btn btn-ghost btn-xs" type="button" id="btn-close-view">收起</button>' +
        '</div>'
      : '';

    var noteLive;
    if (isFull) {
      noteLive = '完整版：四个维度由 OEJTS 1.2（8–40，中点 24）与 IPIP-50（10–50，中点 30）' +
        '各自标准化后等权平均，换算成 0–100 的位置，中点 50；越靠两端倾向越明显，接近 50 表示两侧均衡。' +
        'IPIP 的第五个因子「情绪稳定性」只作附加参考，不参与四字母。' +
        '本结果由你的 ' + total + ' 个作答在本机算出，没有上传；这次结果已记入下方的测试历史，' +
        '记录只存在这台设备的浏览器里。';
    } else {
      noteLive = '分数区间 ' + scoring.range[0] + '–' + scoring.range[1] +
        '，中点 ' + scoring.midpoint + '。越靠两端倾向越明显，接近 ' + scoring.midpoint +
        ' 表示两侧均衡。本结果由你的 ' + total + ' 个作答在本机算出，没有上传；这次结果已记入下方的测试历史，' +
        '记录只存在这台设备的浏览器里。';
    }
    var note = opts.fromHistory
      ? '这是当时那次测试的结果快照，分数不会随后变化。记录只存在你自己的浏览器里，随时可以删。'
      : noteLive;

    resultWrap.innerHTML = flag +
      '<div class="result-card card" style="--card-accent: var(' + t.accent + ')">' +
        '<div class="result-top">' +
          '<div class="result-code">' + t.code + '</div>' +
          '<div class="result-names"><span class="zh">' + t.name_zh + '</span>' +
            '<span class="en">' + t.nickname_en + ' · ' + t.role_name_zh + '</span></div>' +
          '<span class="result-glyph" aria-hidden="true">' + t.glyph + '</span>' +
        '</div>' +
        '<div class="track-set">' + axisRows + '</div>' +
        stackHtml(t) +
        '<div class="result-actions">' +
          '<a class="btn btn-primary" href="' + t.href + '">读 ' + t.code + ' 完整解读 →</a>' +
          '<button class="btn btn-secondary" type="button" id="btn-retry">重测（同版本重排题序）</button>' +
          '<button class="btn btn-ghost" type="button" id="btn-change-mode">换版本</button>' +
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
        '<details class="review"><summary>展开我的 ' + view.items.length + ' 个作答</summary>' +
          '<ol>' + review + '</ol></details>' +
      '</div>';
    resultWrap.hidden = false;

    lastResult = view;
    bindExport(lastResult);

    var retry = document.getElementById('btn-retry');
    if (retry) {
      retry.addEventListener('click', function () {
        lastResult = null;
        resultWrap.hidden = true;
        resultWrap.innerHTML = '';
        quizWrap.hidden = false;
        beginMode(snap.mode || 'quick', true);
        window.scrollTo({ top: quizWrap.offsetTop - 80, behavior: 'smooth' });
      });
    }

    var changeMode = document.getElementById('btn-change-mode');
    if (changeMode) {
      changeMode.addEventListener('click', function () {
        lastResult = null;
        resultWrap.hidden = true;
        resultWrap.innerHTML = '';
        quizWrap.hidden = true;
        startCard.hidden = false;
        startCard.scrollIntoView({ behavior: 'smooth', block: 'center' });
      });
    }

    var closeView = document.getElementById('btn-close-view');
    if (closeView) {
      closeView.addEventListener('click', function () {
        resultWrap.hidden = true;
        resultWrap.innerHTML = '';
        if (histWasStart) {
          startCard.hidden = false;
          quizWrap.hidden = true;
        } else {
          startCard.hidden = true;
          quizWrap.hidden = false;
        }
        var box = document.getElementById('history');
        if (box) { box.scrollIntoView({ behavior: 'smooth', block: 'start' }); }
      });
    }

    if (opts.scroll !== false) {
      resultWrap.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
  }

  function renderResult() {
    sessionActive = false;
    clearResume();
    var r = score();
    var t = types[r.code];
    if (!t) { return; }
    var snap = makeSnapshot(r, t, answer);
    paintResult(snap, {});
    histSave(snap);
  }

  /* ══ 测试历史：只写本机 localStorage，不上传、不碰服务器 ═══════════════════
     每条记录存版本 + 逐题作答 + OEJTS/IPIP 分数 + 当时的类型代码，回看时不再重算分数，
     保证「当时是 20/32/20/28，过多久看到的还是 20/32/20/28」。v1 旧记录仍可回看。 */

  var HKEY = 'wkx2mbti.history.v1';
  var HMAX = 20;
  /* 从历史回看时记住进来之前是在起始卡还是答题中，收起后还原界面 */
  var histWasStart = false;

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
    list.unshift({ v: 2, ts: snap.ts, mode: snap.mode, code: snap.code,
                   oe: snap.oe, ip: snap.ip, pct: snap.pct, ans: snap.ans });
    histWrite(list.slice(0, HMAX));
    histRender();
  }

  function histAxesText(rec) {
    var n = normalizeSnap(rec);
    var meta = scoring.axes;
    var isFull = n.mode === 'full';
    return AXIS_ORDER.map(function (a) {
      if (isFull && n.pct && typeof n.pct[a] === 'number') {
        var pv = n.pct[a];
        return (pv > 50 ? meta[a].high_pole : meta[a].low_pole) + ' ' + Math.round(pv);
      }
      var v = (n.oe || {})[a];
      if (typeof v !== 'number') { return a; }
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
      var recFull = normalizeSnap(rec).mode === 'full';
      return '<li class="history-item">' +
        '<button class="history-open" type="button" data-i="' + i + '">' +
          '<span class="history-code">' + rec.code + '</span>' +
          '<span class="history-mode">' + (recFull ? '完整版 82' : '简版 32') + '</span>' +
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
        histWasStart = !startCard.hidden;
        startCard.hidden = true;
        quizWrap.hidden = true;
        paintResult(normalizeSnap(rec), { fromHistory: true });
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
  function buildReport(view) {
    var t = view.t;
    var isFull = view.isFull;
    var accent = cssVar(t.accent) || '#88619a';
    var mid = scoring.midpoint;
    var range = scoring.range;

    var tableRows = AXIS_ORDER.map(function (a) {
      var meta = scoring.axes[a];
      var row = view.rows[a];
      var word = data.letter_labels[row.letter] || '';
      var scoreText = isFull
        ? Math.round(row.pv) + ' / 100（OEJTS ' + row.oe + '/40 · IPIP ' + row.ip + '/50）'
        : row.oe + ' / ' + range[1];
      var delta = isFull ? Math.abs(row.pv - 50) / 50 * 16 : Math.abs(row.oe - mid);
      return '<tr>' +
        '<td>' + escHtml(meta.name_zh) + '<span class="en"> ' + a + '</span></td>' +
        '<td class="lead-pole">' + escHtml(row.letter) + (word ? ' · ' + escHtml(word) : '') + '</td>' +
        '<td class="num">' + escHtml(scoreText) + '</td>' +
        '<td>' + strengthWord(delta) + '</td>' +
      '</tr>';
    }).join('');

    if (view.extra) {
      tableRows += '<tr><td>' + escHtml(extraMeta.name_zh) + '（附加）<span class="en"> ' + extraMeta.key + '</span></td>' +
        '<td class="lead-pole">' + escHtml(view.extra.label) + '</td>' +
        '<td class="num">' + view.extra.raw + ' / ' + ipipScale.max + '</td>' +
        '<td>不参与四字母，仅供参考</td></tr>';
    }

    var lead = AXIS_ORDER.map(function (a) {
      var meta = scoring.axes[a];
      var row = view.rows[a];
      var val = isFull ? (Math.round(row.pv) + '/100') : (row.oe + '/' + range[1]);
      return meta.name_zh + ' ' + val + '（' +
        (data.letter_labels[row.letter] || row.letter) + ' ' + row.letter + '）';
    }).join('、');

    var answers = view.items.map(function (it, i) {
      var v = (view.snap.ans && view.snap.ans[i]) || 3;
      var prompt = it.kind === 'stmt' ? it.zh : (it.left_zh + ' / ' + it.right_zh);
      return '<li><span class="n">' + pad2(i + 1) + '</span>' +
        '<span class="pair">' + escHtml(prompt) + '</span>' +
        '<span class="v">' + escHtml(readLabel(it, v)) + '</span></li>';
    }).join('');

    var basisLine = isFull
      ? '82 道题（OEJTS 1.2 的 32 题 + IPIP-50 的 50 题）的作答换算成四个维度：' + escHtml(lead) +
        '。每个维度由 OEJTS 标准分与 IPIP 因子标准分等权平均，换算成 0–100 的位置，中点 50' +
        '；越靠近两端倾向越明显，越靠近 50 两侧越均衡。'
      : '32 道题的作答换算成四个维度：' + escHtml(lead) +
        '。分数区间 ' + range[0] + '–' + range[1] + '，中点 ' + mid +
        '；越靠近两端倾向越明显，越靠近中点两侧越均衡。';
    var sourceLine = isFull
      ? '题目来自 OEJTS 1.2（Open Extended Jungian Type Scales，CC BY-NC-SA 4.0，中文译文由本站新译）' +
        '与 IPIP-50（Goldberg 1992 Big-Five Factor Markers，公有领域；中文为 IPIP 官网收录的 Sih-Ci Jhu ' +
        '译本，繁转简、措辞未改）。OEJTS 方程按原量表执行；四维等权合成与 IPIP 映射由本站定义，未经独立信效度验证。'
      : '题目来自 OEJTS 1.2（Open Extended Jungian Type Scales，CC BY-NC-SA 4.0），' +
        '中文译文由本站新译；计分方程按原量表在本机执行。';

    var posMap = data.positions || {};
    var stackRows = funcStack(t).map(function (fid, i) {
      return '<tr><td>' + escHtml(posMap[STACK_POS_KEYS[i]] || '') + '</td>' +
        '<td class="lead-pole">' + fid + '</td><td>' + escHtml(fnLabel(fid)) + '</td></tr>';
    }).join('');
    var shadowLine = funcShadow(t).map(function (fid) { return fid + ' ' + fnLabel(fid); }).join(' → ');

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
        '<div class="meta">' + (isFull ? '完整版 82 题' : '简版 32 题') + ' · 报告<br>' + nowStamp() + '</div></header>\n' +
      '<div class="code">' + escHtml(t.code) + '</div>\n' +
      '<h1>' + escHtml(t.name_zh) + ' · ' + escHtml(t.nickname_en) + '</h1>\n' +
      '<p class="sub">' + escHtml(t.role_name_zh) + '</p>\n' +
      '<p class="lead">' + escHtml(t.tagline) + '</p>\n' +
      '<p class="lead" style="border-left-color:#e5e8ed;color:#5c6270;font-size:14px">' +
        basisLine + '</p>\n' +
      '<h2>四个维度</h2>\n' +
      '<table><thead><tr><th>维度</th><th>更接近</th><th>得分</th><th>倾向</th></tr></thead>' +
        '<tbody>' + tableRows + '</tbody></table>\n' +
      '<h2>认知功能栈（由类型推导）</h2>\n' +
      '<table><thead><tr><th>位置</th><th>功能</th><th>名称</th></tr></thead>' +
        '<tbody>' + stackRows + '</tbody></table>\n' +
      '<p class="lead" style="border-left-color:#e5e8ed;color:#5c6270;font-size:14px">' +
        '阴影功能：' + escHtml(shadowLine) + '。功能栈由四字母类型按通行八维理论推导，并非八维实测结果。</p>\n' +
      '<h2>' + view.items.length + ' 个作答</h2>\n' +
      '<ol class="answers">' + answers + '</ol>\n' +
      '<footer>' +
        '<p>' + sourceLine + '</p>' +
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

  function drawCard(view) {
    var t = view.t;
    var isFull = view.isFull;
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
    ctx.fillText(isFull ? 'OEJTS + IPIP-50 · 82 ITEMS' : 'OEJTS 1.2 · 32 ITEMS', CARD_W - PAD, 112);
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

    /* 认知功能栈：由类型推导，一行代码 + 右侧阴影 */
    ctx.fillStyle = 'rgba(244,246,250,.34)';
    ctx.font = '400 20px ' + F_BODY;
    ctx.fillText('功能栈 · 类型推导', PAD, 694);
    ctx.fillStyle = accentLight;
    ctx.font = '500 28px ' + F_DISPLAY;
    ctx.fillText(funcStack(t).join(' → '), PAD + 204, 694);
    ctx.fillStyle = 'rgba(244,246,250,.36)';
    ctx.font = '400 19px ' + F_MONO;
    ctx.textAlign = 'right';
    ctx.fillText('阴影 ' + funcShadow(t).join(' · '), CARD_W - PAD, 692);
    ctx.textAlign = 'left';

    /* 四维度 */
    var rowTop = 752;
    var rowGap = 106;
    var trackW = innerW;
    var halfW = trackW / 2;

    AXIS_ORDER.forEach(function (a, idx) {
      var meta = scoring.axes[a];
      var row = view.rows[a];
      var v = row.oe;
      var high = row.high;
      var letter = row.letter;
      var other = row.other;
      var pct = view.pcts[a] || 0;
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
      ctx.fillText(isFull ? (Math.round(row.pv) + ' / 100') : (v + ' / ' + range[1]), CARD_W - PAD, y);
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

    if (isFull && view.extra) {
      ctx.fillStyle = 'rgba(244,246,250,.42)';
      ctx.font = '400 20px ' + F_BODY;
      ctx.textAlign = 'right';
      ctx.fillText('附加 · 情绪稳定性（IPIP-50 第五因子） ' + view.extra.raw + ' / ' + ipipScale.max + ' · ' + view.extra.label,
                   CARD_W - PAD, 1172);
      ctx.textAlign = 'left';
    }

    /* 页脚 */
    ctx.strokeStyle = 'rgba(255,255,255,.09)';
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(PAD, 1200.5);
    ctx.lineTo(CARD_W - PAD, 1200.5);
    ctx.stroke();

    ctx.fillStyle = 'rgba(244,246,250,.5)';
    ctx.font = '400 25px ' + F_BODY;
    ctx.fillText(isFull ? '82 题五点量表 · OEJTS + IPIP-50 合成 · 本机计算，未上传'
                        : '32 题五点量表 · 全部在本机计算，未上传', PAD, 1252);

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

  /* ── 绑定全部 fieldset（按 data-ci 对应规范下标，与显示顺序无关）────── */
  function clearAnswersUI() {
    quiz.querySelectorAll('input[type="radio"]').forEach(function (inp) { inp.checked = false; });
    Object.keys(echoEls).forEach(function (k) { if (echoEls[k]) { echoEls[k].innerHTML = ''; } });
  }

  /* 按当前随机顺序重排题号与无障碍题注（DOM 里 82 题的位置不动） */
  function decorateOrder() {
    for (var pos = 0; pos < total; pos++) {
      var it = items[order[pos]];
      var fs = domByCi[it.ci];
      if (!fs) { continue; }
      var idxEl = fs.querySelector('.q-index');
      if (idxEl) { idxEl.textContent = pad2(pos + 1) + ' / ' + total; }
      var lg = fs.querySelector('legend');
      if (lg) {
        lg.textContent = it.kind === 'pair'
          ? ('第 ' + (pos + 1) + ' 题：' + it.left_zh + ' 还是 ' + it.right_zh)
          : ('第 ' + (pos + 1) + ' 题：' + it.zh);
      }
    }
  }

  function buildJump() {
    if (!jumpBar) { return; }
    jumpBar.innerHTML = '';
    var frag = document.createDocumentFragment();
    for (var p = 0; p < total; p++) {
      var b = document.createElement('button');
      b.type = 'button';
      b.textContent = String(p + 1);
      b.setAttribute('aria-label', '跳到第 ' + (p + 1) + ' 题');
      b.dataset.idx = String(p);
      b.addEventListener('click', function (e) { show(parseInt(e.currentTarget.dataset.idx, 10), true); });
      frag.appendChild(b);
    }
    jumpBar.appendChild(frag);
  }

  /* 进入某个版本：重置作答 → Fisher–Yates 随机题序 → 重编号 → 重建跳转条 → 显示第 1 题 */
  function beginMode(m, focus) {
    sessionActive = false;
    setMode(m);
    shuffle(order);
    decorateOrder();
    clearAnswersUI();
    buildJump();
    quizWrap.querySelectorAll('input[type="radio"]').forEach(function (inp) { inp.tabIndex = -1; });
    show(0, focus);
  }

  var qs = Array.prototype.slice.call(quiz.querySelectorAll('.q'));
  qs.forEach(function (fieldset) {
    var ci = parseInt(fieldset.getAttribute('data-ci'), 10);
    domByCi[ci] = fieldset;
    var echo = fieldset.querySelector('.q-echo');
    echoEls[ci] = echo;
    fieldset.addEventListener('change', function (e) {
      var v = parseInt(e.target.value, 10);
      if (!v) { return; }
      answer[ci] = v;
      if (echo) {
        echo.innerHTML = '你选的是：<b>' + escHtml(readLabel(items[ci], v)) + '</b>';
      }
      var pos = order.indexOf(ci);
      renderProgress();
      var answered = answer.filter(function (x) { return x > 0; }).length;
      if (hintEl) {
        var left = total - answered;
        hintEl.textContent = left > 0 ? ('还有 ' + left + ' 题未答') : ('已答完 ' + total + ' 题');
      }
      saveResume(pos >= 0 && pos < total - 1 ? pos + 1 : pos);
      if (pos >= 0 && pos < total - 1) {
        var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
        var go = function () { if (current === pos) { show(pos + 1, true); } };
        if (reduce) { go(); } else { window.setTimeout(go, 320); }
      }
    });
  });

  /* ── 上一题 / 下一题 / 两个版本的开始按钮 ─────────────────────────── */
  if (prevBtn) { prevBtn.addEventListener('click', function () { show(current - 1, true); }); }
  if (nextBtn) {
    nextBtn.addEventListener('click', function () {
      if (current === total - 1) {
        var answered = answer.filter(function (x) { return x > 0; }).length;
        if (answered < total) {
          /* 跳到当前显示顺序里第一个未答题 */
          for (var p = 0; p < total; p++) {
            if (answer[order[p]] === 0) { show(p, true); break; }
          }
          return;
        }
        quizWrap.hidden = true;
        renderResult();
        return;
      }
      show(current + 1, true);
    });
  }

  function bindStart(id, m) {
    var btn = document.getElementById(id);
    if (!btn) { return; }
    btn.addEventListener('click', function () {
      startCard.hidden = true;
      quizWrap.hidden = false;
      resultWrap.hidden = true;
      resultWrap.innerHTML = '';
      beginMode(m, true);
      sessionActive = true;
    });
  }
  bindStart('btn-start-quick', 'quick');
  bindStart('btn-start-full', 'full');

  /* ── 断点续答 + 键盘快捷键（只写本机 localStorage，不改变计分）──────────
     存的是「随机后的显示顺序 order + 按规范下标存的 answer + 当前位置 current」，
     刷新或误关后恢复时题目与答案仍严格一一对应。正常出结果即清除。 */
  var RKEY = 'wkx2mbti.resume.type.v1';
  var sessionActive = false;

  function clearResume() {
    try { localStorage.removeItem(RKEY); } catch (e) { /* 隐私模式下静默 */ }
  }

  function saveResume(atPos) {
    if (!sessionActive || !quizWrap || quizWrap.hidden) { return; }
    var answered = 0;
    for (var i = 0; i < answer.length; i++) { if (answer[i] > 0) { answered++; } }
    if (answered < 1) { return; }
    try {
      localStorage.setItem(RKEY, JSON.stringify({
        v: 1, mode: mode, order: order.slice(), answer: answer.slice(),
        current: typeof atPos === 'number' ? atPos : current, ts: Date.now()
      }));
    } catch (e) { /* 容量不足时仅本次不续答 */ }
  }

  function validResume(r) {
    if (!r || r.v !== 1 || (r.mode !== 'quick' && r.mode !== 'full')) { return false; }
    var need = MODES[r.mode].total;
    if (!Array.isArray(r.order) || r.order.length !== need) { return false; }
    if (!Array.isArray(r.answer) || r.answer.length !== need) { return false; }
    var seen = {}, answered = 0;
    for (var i = 0; i < need; i++) {
      var x = r.order[i];
      if (typeof x !== 'number' || x !== Math.floor(x) || x < 0 || x >= need || seen[x]) { return false; }
      seen[x] = true;
      var v = r.answer[i];
      if (typeof v !== 'number' || v !== Math.floor(v) || v < 0 || v > 5) { return false; }
      if (v > 0) { answered++; }
    }
    return answered >= 1;
  }

  function loadResume() {
    try {
      var r = JSON.parse(localStorage.getItem(RKEY) || 'null');
      return validResume(r) ? r : null;
    } catch (e) { return null; }
  }

  function resumeLabelOf(m) { return m === 'full' ? '完整版 · 82 题' : '简版 · 32 题'; }

  function renderResumeBanner() {
    var box = document.getElementById('resume-banner');
    if (!box) { return; }
    var r = loadResume();
    if (!r) { box.hidden = true; box.innerHTML = ''; return; }
    box.hidden = false;
    var totalR = MODES[r.mode].total;
    var done = r.answer.filter(function (x) { return x > 0; }).length;
    var d = new Date(typeof r.ts === 'number' ? r.ts : Date.now());
    function p2(n) { return String(n).padStart(2, '0'); }
    var stamp = p2(d.getMonth() + 1) + '-' + p2(d.getDate()) + ' ' + p2(d.getHours()) + ':' + p2(d.getMinutes());
    var pos = Math.max(0, Math.min(totalR - 1, typeof r.current === 'number' ? r.current : 0));
    box.innerHTML =
      '<div class="resume-card-inner">' +
        '<div class="resume-head"><span class="resume-pill">未完成进度 · 可断点续答</span><span class="resume-ts">保存于 ' + stamp + '</span></div>' +
        '<p class="resume-line">上次在答<b>' + resumeLabelOf(r.mode) + '</b>，已完成 <b>' + done + ' / ' + totalR + '</b> 题，停在第 <b>' + (pos + 1) + '</b> 题。题序与已选答案均已保存在这台设备上。</p>' +
        '<div class="resume-actions">' +
          '<button class="btn btn-primary btn-sm" type="button" id="btn-resume-go">继续上次作答 →</button>' +
          '<button class="btn btn-ghost btn-sm" type="button" id="btn-resume-drop">放弃这份进度</button>' +
        '</div>' +
        '<p class="resume-tip">也可以直接在下方另选版本重新开始，会替换这份进度。</p>' +
      '</div>';
    document.getElementById('btn-resume-go').addEventListener('click', function () {
      resumeSession(r);
    });
    document.getElementById('btn-resume-drop').addEventListener('click', function () {
      clearResume();
      renderResumeBanner();
    });
  }

  function resumeSession(r) {
    setMode(r.mode);
    order = r.order.slice();
    answer = r.answer.slice();
    decorateOrder();
    clearAnswersUI();
    buildJump();
    for (var ci = 0; ci < total; ci++) {
      var v = answer[ci];
      if (v > 0 && domByCi[ci]) {
        var inp = domByCi[ci].querySelector('input[value="' + v + '"]');
        if (inp) { inp.checked = true; }
        if (echoEls[ci]) { echoEls[ci].innerHTML = '你选的是：<b>' + escHtml(readLabel(items[ci], v)) + '</b>'; }
      }
    }
    quiz.querySelectorAll('input[type="radio"]').forEach(function (inp) { inp.tabIndex = -1; });
    startCard.hidden = true;
    quizWrap.hidden = false;
    resultWrap.hidden = true;
    resultWrap.innerHTML = '';
    sessionActive = true;
    var pos = Math.max(0, Math.min(total - 1, typeof r.current === 'number' ? r.current : 0));
    show(pos, true);
    if (window.scrollTo) {
      var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
      window.scrollTo({ top: Math.max(0, quizWrap.offsetTop - 90), behavior: reduce ? 'auto' : 'smooth' });
    }
  }

  document.addEventListener('keydown', function (e) {
    if (!quizWrap || quizWrap.hidden || !startCard.hidden || !resultWrap.hidden) { return; }
    if (quiz.getAttribute('data-mode') !== 'stepper') { return; }
    if (e.ctrlKey || e.metaKey || e.altKey) { return; }
    var t = e.target;
    var tag = t && t.tagName;
    if (tag === 'TEXTAREA' || tag === 'SELECT' || (t && t.isContentEditable) ||
        (tag === 'INPUT' && t.type !== 'radio' && t.type !== 'button')) { return; }
    if (e.key === 'ArrowLeft') {
      e.preventDefault();
      if (prevBtn && !prevBtn.disabled) { prevBtn.click(); }
      return;
    }
    if (e.key === 'ArrowRight') {
      e.preventDefault();
      if (nextBtn) { nextBtn.click(); }
      return;
    }
    if (e.key >= '1' && e.key <= '9') {
      var ci = order[current];
      var fs = domByCi[ci];
      if (!fs) { return; }
      var radios = fs.querySelectorAll('input[type="radio"]');
      var inp = radios[parseInt(e.key, 10) - 1];
      if (!inp || inp.disabled) { return; }
      e.preventDefault();
      inp.checked = true;
      inp.focus({ preventScroll: true });
      var ev = document.createEvent('Event');
      ev.initEvent('change', true, true);
      inp.dispatchEvent(ev);
    }
  });

  window.addEventListener('pageshow', function () { renderResumeBanner(); });

  /* ── 切进步进模式（HTML 默认是长卷）───────────────────────────────── */
  quiz.setAttribute('data-mode', 'stepper');
  quizWrap.hidden = true;
  beginMode('quick', false);
  bindHistoryUI();
  renderResumeBanner();
})();
