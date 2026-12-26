'use strict';

/* jungian-quiz.js — 荣格八维自评（三档：长版 96 / 精简版 48 / Caloz 原版 30）
   设计约束：
     · 页面 HTML 默认平铺精简版 48 题（无 JS 时可读、可作答）；
       JS 启动后清空静态题面，按所选模式动态生成题目并切成步进模式。
     · 三种模式共用 1–5 计分题标尺：
         - 陈述题：正向记 v，反向记 6 − v（v ∈ 1..5）；
         - Caloz 两两对比题：A 端功能记 v，B 端功能记 6 − v；
         - Caloz 选择题 / 传统四维题：记录作答，不计入功能分。
     · 题库与计分规则由构建期注入 <script type="application/json" id="jungian-data">，
       运行时不发起任何网络请求。
     · 每次开始用 Fisher–Yates 打乱显示顺序 order；answer 按规范序存储，计分与顺序无关。
     · 历史只写本机 localStorage（键 wkx2mbti.jungian8.v1），最多 20 条；
       旧版无 mode 字段的 48 题记录按 quick 模式回看。 */

(function () {
  var dataEl = document.getElementById('jungian-data');
  var quiz = document.getElementById('quiz');
  if (!dataEl || !quiz) { return; }

  var data = JSON.parse(dataEl.textContent);
  var MODES = data.modes || {};
  var scale = data.scale || { min: 1, max: 5, labels_zh: ['非常不符合', '比较不符合', '中立', '比较符合', '非常符合'] };
  var labels = scale.labels_zh || [];
  var PAIR_LABELS = scale.pair_labels_zh || ['坚决选 A', '略偏 A', '中立 / 两者皆可', '略偏 B', '坚决选 B'];
  var FUNC = data.functions || {};
  var TYPES = data.types || {};
  var FN_ORDER = data.function_order || Object.keys(FUNC);
  var POS = data.positions || {};
  var STACK_KEYS = ['dominant', 'auxiliary', 'tertiary', 'inferior'];
  var SHADOW_KEYS = ['nemesis', 'critic', 'trickster', 'demon'];
  var WEIGHTS = (data.scoring && data.scoring.stack_weights) || { dominant: 4, auxiliary: 3, tertiary: 2, inferior: 1 };

  var startCard = document.getElementById('jt-start-card');
  var quizWrap = document.getElementById('quiz-wrap');
  var resultWrap = document.getElementById('result');
  var jumpBar = document.getElementById('jump');
  var progEl = document.getElementById('jt-progress');
  var prevBtn = document.getElementById('btn-prev');
  var nextBtn = document.getElementById('btn-next');
  var hintEl = document.getElementById('qbar-hint');

  var modeId = data.default_mode && MODES[data.default_mode] ? data.default_mode : Object.keys(MODES)[0];
  var MODE = MODES[modeId] || { id: 'quick', label: '精简版 · 48 题', short: '48 题', items: [] };
  var ITEMS = MODE.items || [];
  var TOTAL = ITEMS.length;
  var echoEls = {};
  var domByCi = {};
  var answer = [];
  var order = [];
  var current = 0;

  function pad2(n) { return String(n).padStart(2, '0'); }

  function escHtml(s) {
    return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  function nl2br(s) { return escHtml(s).replace(/\n/g, '<br>'); }

  function shortText(s, n) {
    var t = String(s || '').replace(/\s+/g, ' ').trim();
    return t.length > n ? t.slice(0, n) + '…' : t;
  }

  function shuffle(arr) {
    for (var i = arr.length - 1; i > 0; i--) {
      var j = Math.floor(Math.random() * (i + 1));
      var t = arr[i]; arr[i] = arr[j]; arr[j] = t;
    }
    return arr;
  }

  function fnMeta(fid) { return FUNC[fid] || { id: fid, name_zh: fid, color: '--ds-color-brand', glyph: '' }; }

  function fnColor(fid) { return 'var(' + fnMeta(fid).color + ')'; }

  function readLabel(it, v) {
    if (it.kind === 'pair') { return PAIR_LABELS[v - 1] || String(v); }
    if (it.kind === 'choice') {
      var o = it.opts && it.opts[v - 1];
      return o ? (o.label + ' · ' + shortText(o.text, 30)) : String(v);
    }
    return labels[v - 1] || String(v);
  }

  function itemText(it) {
    if (it.kind === 'stmt') { return it.text; }
    if (it.kind === 'pair') {
      return it.prompt || ('A：' + shortText(it.A.text, 38) + ' ／ B：' + shortText(it.B.text, 38));
    }
    return it.prompt || '请选择最符合的一项。';
  }

  function legendText(it) {
    if (it.kind === 'stmt') { return it.text; }
    if (it.kind === 'pair') { return it.prompt || '下面两种描述，你更接近哪一端？'; }
    return it.prompt || '请选择最符合的一项。';
  }

  function srcLabel(it) {
    if (it.src === 'own') { return '自编 · 中文'; }
    if (it.src === 'k2c') { return 'Keys2Cognition · 中英对照'; }
    if (it.kind === 'pair') {
      return it.scored ? 'Caloz · 两两对比' : 'Caloz · 传统四维（不计分）';
    }
    return 'Caloz · 多选（不计分）';
  }

  function meanOf(arr) {
    if (!arr.length) { return 0; }
    var s = 0;
    for (var i = 0; i < arr.length; i++) { s += arr[i]; }
    return s / arr.length;
  }

  /* ── 计分（三模式共用）─────────────────────────────────────────────────
     1) 每项功能按 1–5 计分题求平均 mean_f，统一标尺：
          stmt 正向 = v，反向 = 6 − v；Caloz 对比题 A 端 = v、B 端 = 6 − v。
     2) overall = 八项 mean 的平均；c_f = mean_f − overall。
     3) 每型按阳面栈加权：fit_T = (4·c_dom + 3·c_aux + 2·c_ter + 1·c_inf) / 10。
     4) 匹配指数 = clamp(50 + 25·fit_T, 0, 100)，只是相对排序的换算，不是概率。 */
  function computeScores(ans, mId) {
    var M = MODES[mId] || MODES.quick;
    var items = M.items || [];
    var sums = {};
    var counts = {};
    FN_ORDER.forEach(function (f) { sums[f] = 0; counts[f] = 0; });
    items.forEach(function (it, i) {
      var v = (ans && ans[i]) ? ans[i] : (it.kind === 'choice' ? 1 : 3);
      if (it.kind === 'stmt') {
        var keyed = it.dir > 0 ? v : (6 - v);
        if (sums[it.fn] === undefined) { sums[it.fn] = 0; counts[it.fn] = 0; }
        sums[it.fn] += keyed;
        counts[it.fn] += 1;
      } else if (it.kind === 'pair' && it.scored) {
        sums[it.A.fn] += v;
        counts[it.A.fn] += 1;
        sums[it.B.fn] += (6 - v);
        counts[it.B.fn] += 1;
      }
    });
    var means = {};
    var meanList = [];
    FN_ORDER.forEach(function (f) {
      means[f] = counts[f] ? sums[f] / counts[f] : 3;
      meanList.push(means[f]);
    });
    var overall = meanOf(meanList);
    var centered = {};
    FN_ORDER.forEach(function (f) { centered[f] = means[f] - overall; });

    var functions = FN_ORDER.map(function (f) {
      var n = counts[f];
      var rawMin = n;
      var rawMax = 5 * n;
      var rawPct = rawMax > rawMin ? (sums[f] - rawMin) / (rawMax - rawMin) * 100 : 0;
      return {
        id: f, sum: sums[f], mean: means[f], centered: centered[f], n: n,
        rawMin: rawMin, rawMax: rawMax,
        rawPct: Math.max(0, Math.min(100, rawPct))
      };
    });
    var ranked = functions.slice().sort(function (a, b) {
      return b.sum - a.sum || FN_ORDER.indexOf(a.id) - FN_ORDER.indexOf(b.id);
    });
    var countList = FN_ORDER.map(function (f) { return counts[f]; });

    var fits = Object.keys(TYPES).map(function (code) {
      var t = TYPES[code];
      var wsum = 0;
      var wt = 0;
      (t.stack || []).forEach(function (fid, i) {
        var w = WEIGHTS[STACK_KEYS[i]] || 0;
        if (typeof centered[fid] === 'number') { wsum += w * centered[fid]; }
        wt += w;
      });
      var fit = wt ? wsum / wt : 0;
      var idx = Math.max(0, Math.min(100, 50 + 25 * fit));
      return { code: code, fit: fit, index: idx, t: t };
    });
    fits.sort(function (a, b) {
      return b.fit - a.fit || a.code.localeCompare(b.code);
    });

    var lo = Math.min.apply(null, meanList);
    var hi = Math.max.apply(null, meanList);
    var nMin = Math.min.apply(null, countList);
    var nMax = Math.max.apply(null, countList);
    return {
      mode: M.id, sums: sums, counts: counts, means: means, centered: centered, overall: overall,
      functions: functions, ranked: ranked, fits: fits,
      rawMin: nMin, rawMax: 5 * nMax, nPerFn: counts[FN_ORDER[0]] || 0,
      spread: hi - lo, topCode: fits.length ? fits[0].code : ''
    };
  }

  /* ── 进度条 ───────────────────────────────────────────────────────── */
  function renderProgress() {
    if (!progEl) { return; }
    var done = answer.filter(function (v) { return v > 0; }).length;
    var pct = TOTAL ? done / TOTAL * 100 : 0;
    progEl.innerHTML = '<div class="jt-prog-head"><span>' + escHtml(MODE.label) + ' · 已完成 ' + done + ' / ' + TOTAL + '</span>' +
      '<span class="jt-prog-pct">' + Math.round(pct) + '%</span></div>' +
      '<div class="jt-prog-track"><i style="width:' + pct.toFixed(1) + '%"></i></div>';
  }

  function show(pos, focus) {
    if (!TOTAL) { return; }
    current = Math.max(0, Math.min(TOTAL - 1, pos));
    var curCi = order[current];
    var qs = quiz.querySelectorAll('.q');
    for (var k = 0; k < qs.length; k++) {
      var ci = parseInt(qs[k].getAttribute('data-ci'), 10);
      qs[k].classList.toggle('is-current', ci === curCi);
    }
    if (jumpBar) {
      for (var j = 0; j < jumpBar.children.length; j++) {
        var b = jumpBar.children[j];
        b.setAttribute('aria-current', j === current ? 'true' : 'false');
        var bci = parseInt(b.getAttribute('data-ci'), 10);
        b.setAttribute('data-done', answer[bci] > 0 ? '1' : '0');
      }
    }
    if (prevBtn) { prevBtn.disabled = current === 0; }
    var answered = answer.filter(function (v) { return v > 0; }).length;
    if (nextBtn) {
      nextBtn.textContent = current === TOTAL - 1 ? '查看结果' : '下一题 →';
    }
    if (hintEl) {
      var left = TOTAL - answered;
      hintEl.textContent = left > 0 ? ('还有 ' + left + ' 题未答') : ('已答完 ' + TOTAL + ' 题');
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

  /* ── 历史记录（本机 localStorage）───────────────────────────────────── */
  var HKEY = 'wkx2mbti.jungian8.v1';
  var HMAX = 20;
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

  function normalizeRec(rec) {
    if (!rec) { return null; }
    var m = (rec.mode && MODES[rec.mode]) ? rec.mode : 'quick';
    var M = MODES[m];
    var need = M.items.length;
    var ans = (rec.ans && rec.ans.length === need) ? rec.ans.slice() : new Array(need).fill(0);
    return {
      v: 1, mode: m, ts: rec.ts || Date.now(),
      code: rec.code || '', index: rec.index,
      ans: ans
    };
  }

  function makeRecord() {
    var r = computeScores(answer, modeId);
    return {
      v: 1, mode: modeId, ts: Date.now(), code: r.topCode,
      index: Math.round(r.fits[0] ? r.fits[0].index : 50),
      ans: answer.slice()
    };
  }

  function histSave(rec) {
    if (!histOK) { return; }
    var list = histRead();
    list.unshift({ v: 1, mode: rec.mode, ts: rec.ts, code: rec.code, index: rec.index, ans: rec.ans.slice() });
    histWrite(list.slice(0, HMAX));
    histRender();
  }

  function fmtHistTime(ts) {
    var d = new Date(ts);
    var now = new Date();
    var s = pad2(d.getMonth() + 1) + '-' + pad2(d.getDate()) + ' ' + pad2(d.getHours()) + ':' + pad2(d.getMinutes());
    return d.getFullYear() === now.getFullYear() ? s : d.getFullYear() + '-' + s;
  }

  function histSummary(rec) {
    var r = computeScores(rec.ans, rec.mode);
    return r.ranked.slice(0, 4).map(function (x) { return x.id + ' ' + x.sum; }).join(' · ');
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
      var norm = normalizeRec(rec);
      var M = MODES[norm.mode] || MODES.quick;
      var t = TYPES[norm.code];
      var name = t ? t.name_zh : norm.code;
      var summary = histSummary(norm);
      return '<li class="history-item">' +
        '<button class="history-open" type="button" data-i="' + i + '">' +
          '<span class="history-code">' + escHtml(norm.code) + '</span>' +
          '<span class="history-mode">' + escHtml(M.short) + '</span>' +
          '<span class="history-name">' + escHtml(name) + '</span>' +
          '<span class="history-time">' + fmtHistTime(norm.ts) + '</span>' +
          '<span class="history-axes">' + escHtml(summary) + '</span>' +
        '</button>' +
        '<button class="history-del" type="button" data-del="' + i + '"' +
          ' aria-label="删除 ' + fmtHistTime(norm.ts) + ' 的 ' + escHtml(norm.code) + ' 记录">×</button>' +
      '</li>';
    }).join('');

    Array.prototype.slice.call(ol.querySelectorAll('.history-open')).forEach(function (btn) {
      btn.addEventListener('click', function () {
        var rec = normalizeRec(histRead()[parseInt(btn.getAttribute('data-i'), 10)]);
        if (!rec) { return; }
        histWasStart = !startCard.hidden;
        startCard.hidden = true;
        quizWrap.hidden = true;
        paintResult(rec, { fromHistory: true });
      });
    });
    Array.prototype.slice.call(ol.querySelectorAll('.history-del')).forEach(function (btn) {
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

  /* ── 结果渲染 ─────────────────────────────────────────────────────── */
  function stackHtml(t, r, recMode) {
    var stack = t.stack || [];
    var shadow = t.shadow || [];
    var items = stack.map(function (fid, i) {
      var fm = fnMeta(fid);
      var fobj = r.functions.filter(function (x) { return x.id === fid; })[0];
      var fmax = fobj ? fobj.rawMax : r.rawMax;
      return '<span class="rs-item" style="--fn-color:' + fnColor(fid) + '">' +
        '<i>' + escHtml(POS[STACK_KEYS[i]] || '') + '</i><b>' + fid + '</b>' +
        '<em>' + escHtml(fm.name_zh) + '</em>' +
        '<span class="rs-score">' + (r.sums[fid] || 0) + '/' + fmax + '</span></span>';
    }).join('<span class="rs-arrow" aria-hidden="true">→</span>');
    var shadowLine = shadow.map(function (fid) { return fid + ' ' + fnMeta(fid).name_zh; }).join(' → ');
    return '<div class="result-stack">' +
      '<div class="result-stack-head"><h3>认知功能栈</h3>' +
        '<a class="more" href="functions.html#stack-matrix">功能栈总表 →</a></div>' +
      '<div class="result-stack-bar">' + items + '</div>' +
      '<div class="result-stack-shadow">阴影功能：' + escHtml(shadowLine) + '</div>' +
      '<p class="result-stack-note">功能顺序由类型按通行八维理论推导（不是实测出来的）；每个功能后的数字是你在本次自评里的原始分（' +
        r.rawMin + '–' + r.rawMax + '）。' + (recMode.id === 'caloz' ? '仅统计前 24 道两两对比题。' : '') + '</p>' +
    '</div>';
  }

  function functionRowsHtml(r) {
    return r.ranked.map(function (x, idx) {
      var fm = fnMeta(x.id);
      var delta = x.centered;
      var deltaTxt = (delta >= 0 ? '+' : '') + delta.toFixed(2);
      var deltaCls = delta >= 0 ? 'is-pos' : 'is-neg';
      return '<li class="jt-fn-row" style="--fn-color:' + fnColor(x.id) + '">' +
        '<span class="jt-fn-rank">' + (idx + 1) + '</span>' +
        '<span class="jt-fn-glyph" aria-hidden="true">' + fm.glyph + '</span>' +
        '<div class="jt-fn-main">' +
          '<div class="jt-fn-head">' +
            '<b class="jt-fn-code">' + x.id + '</b>' +
            '<span class="jt-fn-name">' + escHtml(fm.name_zh) + '</span>' +
            '<span class="jt-fn-delta ' + deltaCls + '" title="相对你八项平均的偏离（每小题平均分）">' + deltaTxt + '</span>' +
            '<span class="jt-fn-raw">' + x.sum + ' / ' + x.rawMax + '</span>' +
          '</div>' +
          '<div class="jt-fn-bar"><i style="width:' + x.rawPct.toFixed(1) + '%"></i></div>' +
        '</div>' +
      '</li>';
    }).join('');
  }

  function altRowsHtml(r) {
    return r.fits.slice(1, 3).map(function (f, i) {
      var t = f.t;
      return '<li class="jt-alt-row" style="--card-accent: var(' + t.accent + ')">' +
        '<span class="jt-alt-rank">' + (i + 2) + '</span>' +
        '<a class="jt-alt-link" href="' + t.href + '"><b>' + escHtml(t.code) + '</b>' +
          '<span>' + escHtml(t.name_zh) + ' · ' + escHtml(t.nickname_en) + '</span></a>' +
        '<span class="jt-alt-bar" aria-hidden="true"><i style="width:' + f.index.toFixed(1) + '%"></i></span>' +
        '<span class="jt-alt-index">' + Math.round(f.index) + '</span>' +
      '</li>';
    }).join('');
  }

  function spreadNote(r) {
    var parts = [];
    if (r.fits.length > 1) {
      var gap = r.fits[0].index - r.fits[1].index;
      if (gap < 3) {
        parts.push('第一名与第二名的匹配指数只差 ' + gap.toFixed(1) + ' 分，你的功能轮廓不足以把这两型清晰分开，可以把两型都读一读。');
      }
    }
    if (r.spread < 0.6) {
      parts.push('八项功能的得分比较平均（最高与最低的平均分只差 ' + r.spread.toFixed(2) + '），区分度有限，这份结果更应当作参考而不是结论。');
    }
    return parts.join(' ');
  }

  function paintResult(rec, opts) {
    opts = opts || {};
    rec = normalizeRec(rec);
    if (!rec) { return; }
    var recMode = MODES[rec.mode] || MODES.quick;
    var r = computeScores(rec.ans, rec.mode);
    var top = r.fits[0];
    if (!top) { return; }
    var t = top.t;
    var total = recMode.items.length;
    var sNote = spreadNote(r);

    var review = recMode.items.map(function (it, i) {
      var v = (rec.ans && rec.ans[i]) || (it.kind === 'choice' ? 1 : 3);
      return '<li><span class="n">' + pad2(i + 1) + '</span>' +
        '<span>' + escHtml(itemText(it)) + '</span>' +
        '<span class="v">' + escHtml(readLabel(it, v)) + '</span></li>';
    }).join('');

    var flag = opts.fromHistory
      ? '<div class="result-history-flag">' +
          '<span class="flag-text">正在查看 ' + fmtHistTime(rec.ts) + ' 的记录（' + escHtml(recMode.label) + '）</span>' +
          '<button class="btn btn-ghost btn-xs" type="button" id="btn-close-view">收起</button>' +
        '</div>'
      : '';

    var note = opts.fromHistory
      ? '这是当时那次测试的结果快照，分数不会随后变化。记录只存在你自己的浏览器里，随时可以删。'
      : '本结果由你的 ' + total + ' 个作答（' + recMode.label + '）在本机算出，没有上传；这次结果已记入下方的测试历史，只存在这台设备的浏览器里。';

    resultWrap.innerHTML = flag +
      '<div class="result-card card jt-result-card" style="--card-accent: var(' + t.accent + ')">' +
        '<div class="jt-verdict-label">最接近的类型 · 按功能栈加权拟合 · ' + escHtml(recMode.short) + '</div>' +
        '<div class="result-top">' +
          '<div class="result-code">' + escHtml(t.code) + '</div>' +
          '<div class="result-names"><span class="zh">' + escHtml(t.name_zh) + '</span>' +
            '<span class="en">' + escHtml(t.nickname_en) + ' · ' + escHtml(t.role_name_zh) + '</span></div>' +
          '<span class="result-glyph" aria-hidden="true">' + t.glyph + '</span>' +
        '</div>' +
        '<div class="jt-fit-line">' +
          '<span class="jt-fit-index">匹配指数 <b>' + Math.round(top.index) + '</b><span> / 100</span></span>' +
          '<span class="jt-fit-bar" aria-hidden="true"><i style="width:' + top.index.toFixed(1) + '%"></i></span>' +
          '<span class="jt-fit-note">相对指数，不是概率或准确率</span>' +
        '</div>' +
        '<p class="jt-type-lead">' + escHtml(t.tagline) + '</p>' +
        '<p class="jt-mode-note">' + escHtml(recMode.formula_note || '') + '</p>' +
        stackHtml(t, r, recMode) +
        (sNote ? '<p class="jt-caution">' + escHtml(sNote) + '</p>' : '') +
        '<div class="jt-section-head"><h3>八项功能得分</h3>' +
          '<span>原始分 ' + r.rawMin + '–' + r.rawMax + ' · 每项 ' + r.nPerFn + ' 题 · 条形为原始分区间位置 · +/− 为相对你八项平均的偏离</span></div>' +
        '<ol class="jt-fn-list">' + functionRowsHtml(r) + '</ol>' +
        '<div class="jt-section-head"><h3>其他接近的类型</h3>' +
          '<span>同一套八项得分，按各自功能栈重新加权</span></div>' +
        '<ol class="jt-alt-list">' + altRowsHtml(r) + '</ol>' +
        '<div class="result-actions">' +
          '<a class="btn btn-primary" href="' + t.href + '">读 ' + escHtml(t.code) + ' 完整解读 →</a>' +
          '<button class="btn btn-secondary" type="button" id="btn-retry">重测（重排题序）</button>' +
          '<a class="btn btn-ghost" href="functions.html">八维详解</a>' +
          '<a class="btn btn-ghost" href="test.html">十六型测试</a>' +
        '</div>' +
        '<div class="result-export">' +
          '<button class="btn btn-ghost btn-sm" type="button" id="btn-export-report" title="生成一份可打印为 PDF 的网页报告">' +
            '<span aria-hidden="true">↓</span> 导出报告</button>' +
          '<span class="result-export-note" id="export-note">本机生成，不上传</span>' +
        '</div>' +
        '<div class="result-note">' + note + '</div>' +
        '<details class="review"><summary>展开我的 ' + total + ' 个作答</summary>' +
          '<ol>' + review + '</ol></details>' +
      '</div>';
    resultWrap.hidden = false;

    var retry = document.getElementById('btn-retry');
    if (retry) {
      retry.addEventListener('click', function () {
        startSession(rec.mode, true);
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
    bindExport(rec);
    if (opts.scroll !== false) {
      resultWrap.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
  }

  function renderResult() {
    sessionActive = false;
    clearResume();
    var rec = makeRecord();
    paintResult(rec, {});
    histSave(rec);
  }

  /* ── 导出报告（自包含浅色 HTML，可打印为 PDF）─────────────────────── */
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

  function nowStamp() {
    var d = new Date();
    return d.getFullYear() + '-' + pad2(d.getMonth() + 1) + '-' + pad2(d.getDate()) +
      ' ' + pad2(d.getHours()) + ':' + pad2(d.getMinutes());
  }

  function buildReport(rec) {
    rec = normalizeRec(rec);
    var recMode = MODES[rec.mode] || MODES.quick;
    var r = computeScores(rec.ans, rec.mode);
    var top = r.fits[0];
    var t = top.t;
    var total = recMode.items.length;
    var accent = '#3b6fd4';
    try {
      accent = (window.getComputedStyle(document.documentElement).getPropertyValue(t.accent) || '').trim() || accent;
    } catch (e) { /* 读取失败时沿用默认色 */ }

    var fnRows = r.ranked.map(function (x) {
      var fm = fnMeta(x.id);
      return '<tr><td class="lead-pole">' + x.id + '</td><td>' + escHtml(fm.name_zh) + '</td>' +
        '<td class="num">' + x.sum + ' / ' + x.rawMax + '</td>' +
        '<td class="num">' + (x.centered >= 0 ? '+' : '') + x.centered.toFixed(2) + '</td>' +
        '<td class="num">' + Math.round(x.rawPct) + '%</td></tr>';
    }).join('');

    var altRows = r.fits.slice(0, 3).map(function (f, i) {
      return '<tr><td>' + (i + 1) + '</td><td class="lead-pole">' + escHtml(f.code) + '</td>' +
        '<td>' + escHtml(f.t.name_zh) + ' · ' + escHtml(f.t.nickname_en) + '</td>' +
        '<td class="num">' + Math.round(f.index) + ' / 100</td></tr>';
    }).join('');

    var stackRows = (t.stack || []).map(function (fid, i) {
      var fobj = r.functions.filter(function (x) { return x.id === fid; })[0];
      var fmax = fobj ? fobj.rawMax : r.rawMax;
      return '<tr><td>' + escHtml(POS[STACK_KEYS[i]] || '') + '</td>' +
        '<td class="lead-pole">' + fid + '</td><td>' + escHtml(fnMeta(fid).name_zh) + '</td>' +
        '<td class="num">' + (r.sums[fid] || 0) + ' / ' + fmax + '</td></tr>';
    }).join('');
    var shadowLine = (t.shadow || []).map(function (fid) { return fid + ' ' + fnMeta(fid).name_zh; }).join(' → ');

    var answers = recMode.items.map(function (it, i) {
      var v = (rec.ans && rec.ans[i]) || (it.kind === 'choice' ? 1 : 3);
      return '<li><span class="n">' + pad2(i + 1) + '</span>' +
        '<span class="qtext">' + escHtml(itemText(it)) + '</span>' +
        '<span class="v">' + escHtml(readLabel(it, v)) + '</span></li>';
    }).join('');

    var sNote = spreadNote(r);
    var scoreExplain = '每项功能 ' + r.nPerFn + ' 道计分题，统一按 1–5 标尺计分：自编陈述题正向记 1–5 分、反向记 6 − 作答；' +
      'Keys2Cognition 陈述题按符合程度记 1–5 分；Caloz 两两对比题对 A 端功能记 v、对 B 端功能记 6 − v。' +
      '原始分范围 ' + r.rawMin + '–' + r.rawMax + '；「相对个人均值」= 该项每小题平均分 − 八项每小题平均分的平均；区间位置 = (原始分 − ' + r.rawMin + ') / ' + (r.rawMax - r.rawMin) + '。';

    var html = '<!DOCTYPE html>\n<html lang="zh-CN">\n<head>\n<meta charset="utf-8">\n' +
      '<meta name="viewport" content="width=device-width, initial-scale=1">\n' +
      '<title>' + escHtml(t.code) + ' ' + escHtml(t.name_zh) + ' · 荣格八维自评报告</title>\n' +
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
      '.brand{font-weight:600;font-size:15px;letter-spacing:.01em}\n' +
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
      'td.lead-pole{color:' + accent + ';font-weight:500}\n' +
      'td.num{font-family:"Fragment Mono",ui-monospace,monospace;white-space:nowrap;color:#3b414e}\n' +
      'ol.answers{list-style:none;margin:0;padding:0;font-size:13px;color:#3b414e}\n' +
      'ol.answers li{display:flex;gap:12px;align-items:baseline;padding:7px 0;' +
        'border-bottom:1px dashed #f1f2f5}\n' +
      'ol.answers .n{flex:0 0 26px;font-family:"Fragment Mono",ui-monospace,monospace;color:#adb2bb}\n' +
      'ol.answers .qtext{flex:1 1 auto}\n' +
      'ol.answers .v{flex:0 0 auto;color:#5c6270;text-align:right}\n' +
      '.caution{margin:18px 0 0;padding:12px 14px;border-radius:10px;background:#fff7e8;' +
        'border:1px solid #f0dfbd;color:#6b5320;font-size:13px}\n' +
      'footer{margin-top:38px;padding-top:18px;border-top:1px solid #edeff3;' +
        'font-size:12px;line-height:1.75;color:#8b919b}\n' +
      'footer p{margin:0 0 6px}\n' +
      '@media print{body{padding:0;background:#fff}.sheet{border:0;border-radius:0;' +
        'box-shadow:none;padding:24px 0;max-width:none}h2{break-after:avoid}' +
        'ol.answers li{break-inside:avoid}}\n' +
      '@media (max-width:640px){.sheet{padding:32px 22px}.code{font-size:56px}' +
        'header{flex-wrap:wrap}.meta{text-align:left}ol.answers li{flex-wrap:wrap;gap:4px 12px}}\n' +
      '</style>\n</head>\n<body>\n<div class="sheet">\n' +
      '<header><div class="brand"><i></i>' + escHtml(data.site_name) + '</div>' +
        '<div class="meta">荣格八维自评 · ' + escHtml(recMode.label) + ' · ' + total + ' 题 · 报告<br>' + nowStamp() + '</div></header>\n' +
      '<div class="code">' + escHtml(t.code) + '</div>\n' +
      '<h1>' + escHtml(t.name_zh) + ' · ' + escHtml(t.nickname_en) + '</h1>\n' +
      '<p class="sub">' + escHtml(t.role_name_zh) + '</p>\n' +
      '<p class="lead">' + escHtml(t.tagline) + '</p>\n' +
      '<p class="lead" style="border-left-color:#e5e8ed;color:#5c6270;font-size:14px">' +
        '最接近的类型：' + escHtml(t.code) + '，匹配指数 ' + Math.round(top.index) + ' / 100。' +
        '该指数由八项功能相对得分与各型功能栈加权算出，只是本站的相对排序换算，不是概率或准确率。</p>\n' +
      (sNote ? '<p class="caution">' + escHtml(sNote) + '</p>\n' : '') +
      '<h2>类型拟合排序（前三）</h2>\n' +
      '<table><thead><tr><th>排名</th><th>类型</th><th>名称</th><th>匹配指数</th></tr></thead>' +
        '<tbody>' + altRows + '</tbody></table>\n' +
      '<h2>八项功能得分</h2>\n' +
      '<table><thead><tr><th>功能</th><th>名称</th><th>原始分</th><th>相对个人均值</th><th>区间位置</th></tr></thead>' +
        '<tbody>' + fnRows + '</tbody></table>\n' +
      '<p class="lead" style="border-left-color:#e5e8ed;color:#5c6270;font-size:14px">' + escHtml(scoreExplain) + '</p>\n' +
      '<h2>类型功能栈</h2>\n' +
      '<table><thead><tr><th>位置</th><th>功能</th><th>名称</th><th>你的得分</th></tr></thead>' +
        '<tbody>' + stackRows + '</tbody></table>\n' +
      '<p class="lead" style="border-left-color:#e5e8ed;color:#5c6270;font-size:14px">' +
        '阴影功能：' + escHtml(shadowLine) + '。功能顺序由类型按通行八维理论推导，不是实测；得分是你的自评原始分。</p>\n' +
      '<h2>' + total + ' 个作答</h2>\n' +
      '<ol class="answers">' + answers + '</ol>\n' +
      '<footer>' +
        '<p>' + escHtml(recMode.source_note || '') +
        ' 计分规则由本项目实现，未经过独立信效度检验；功能栈对应关系依据 C. G. Jung《心理类型》(1921) 与通行的 Grant/Brownsword、Beebe 模型。' +
        '结果仅供自我探索参考，不构成心理诊断或任何专业意见。</p>' +
        '<p>完整解读见本站「十六型 → ' + escHtml(t.code) + '」页面。' +
        '本报告由 ' + escHtml(data.site_name) + ' 在你的浏览器里生成，未上传任何数据、未写入任何存储。</p>\n' +
      '</footer>\n</div>\n</body>\n</html>\n';

    var fnameMode = recMode.short.replace(/\s+/g, '');
    return { html: html, filename: 'MBTI-八维-' + t.code + '-' + fnameMode + '-报告.html' };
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

  function bindExport(rec) {
    var btnReport = document.getElementById('btn-export-report');
    if (!btnReport) { return; }
    btnReport.addEventListener('click', function () {
      var out = buildReport(rec);
      var ok = downloadBlob(new Blob([out.html], { type: 'text/html;charset=utf-8' }), out.filename);
      setNote(ok ? ('已保存 ' + out.filename + '，用浏览器打开即可，Ctrl+P 可存成 PDF。') : '这个浏览器不允许下载，请换一个浏览器试试。');
    });
  }

  /* ── 动态题面与绑定 ───────────────────────────────────────────────── */
  function radioScale(it) {
    var html = '';
    for (var v = 1; v <= 5; v++) {
      var lab = it.kind === 'pair' ? PAIR_LABELS[v - 1] : labels[v - 1];
      html += '<label><input type="radio" name="' + attrName(it.id) + '" value="' + v + '" ' +
        'aria-label="' + escHtml(lab) + '"><span class="dot"></span></label>';
    }
    return html;
  }

  function attrName(s) { return String(s).replace(/[^A-Za-z0-9_-]/g, '_'); }

  function questionHtml(it, i) {
    var head = '<div class="q-head"><span class="q-index">' + pad2(i + 1) + ' / ' + TOTAL + '</span>' +
      '<span class="q-axis">' + escHtml(srcLabel(it)) + '</span></div>';
    var legend = '<legend class="visually-hidden"></legend>';
    if (it.kind === 'stmt') {
      var en = it.text_en ? '<p class="en">' + escHtml(it.text_en) + '</p>' : '';
      return '<fieldset class="q q-jungian" id="q-' + escHtml(it.id) + '" data-ci="' + i + '" data-kind="stmt">' +
        head + legend +
        '<div class="q-stmt"><p class="zh">' + escHtml(it.text) + '</p>' + en + '</div>' +
        '<div class="scale">' + radioScale(it) + '</div>' +
        '<div class="scale-legend"><span>非常不符合</span><span>中立</span><span>非常符合</span></div>' +
        '<div class="q-echo"></div></fieldset>';
    }
    if (it.kind === 'pair') {
      var prompt = it.prompt ? '<div class="q-stmt jt-caloz-prompt"><p class="zh">' + escHtml(it.prompt) + '</p></div>' : '';
      return '<fieldset class="q q-jungian q-caloz" id="q-' + escHtml(it.id) + '" data-ci="' + i + '" data-kind="pair">' +
        head + legend + prompt +
        '<div class="jt-caloz-opts">' +
          '<div class="jt-caloz-opt"><span class="jt-caloz-tag" aria-hidden="true">A</span><div class="jt-caloz-text">' + nl2br(it.A.text) + '</div></div>' +
          '<div class="jt-caloz-opt"><span class="jt-caloz-tag" aria-hidden="true">B</span><div class="jt-caloz-text">' + nl2br(it.B.text) + '</div></div>' +
        '</div>' +
        '<div class="scale">' + radioScale(it) + '</div>' +
        '<div class="scale-legend"><span>更符合 A</span><span>中立</span><span>更符合 B</span></div>' +
        '<div class="q-echo"></div></fieldset>';
    }
    var opts = (it.opts || []).map(function (o, k) {
      return '<label class="jt-choice-opt">' +
        '<input type="radio" name="' + attrName(it.id) + '" value="' + (k + 1) + '" aria-label="' + escHtml(o.label + ' ' + shortText(o.text, 40)) + '">' +
        '<span class="jt-choice-tag">' + escHtml(o.label) + '</span>' +
        '<span class="jt-choice-text">' + nl2br(o.text) + '</span></label>';
    }).join('');
    return '<fieldset class="q q-jungian q-caloz" id="q-' + escHtml(it.id) + '" data-ci="' + i + '" data-kind="choice">' +
      head + legend +
      '<div class="q-stmt jt-caloz-prompt"><p class="zh">' + escHtml(it.prompt) + '</p></div>' +
      '<div class="jt-choice-list">' + opts + '</div>' +
      '<div class="q-echo"></div></fieldset>';
  }

  function buildQuizDom() {
    domByCi = {};
    echoEls = {};
    quiz.innerHTML = '<div class="qset-label">' + escHtml(MODE.label) + ' · ' + TOTAL + ' 题</div>';
    var parts = [];
    ITEMS.forEach(function (it, i) {
      parts.push(questionHtml(it, i));
    });
    quiz.insertAdjacentHTML('beforeend', parts.join(''));
    quiz.setAttribute('data-mode', 'stepper');
    Array.prototype.slice.call(quiz.querySelectorAll('.q')).forEach(function (fs) {
      var ci = parseInt(fs.getAttribute('data-ci'), 10);
      domByCi[ci] = fs;
      echoEls[ci] = fs.querySelector('.q-echo');
    });
  }

  function clearEchoes() {
    Object.keys(echoEls).forEach(function (k) { if (echoEls[k]) { echoEls[k].innerHTML = ''; } });
  }

  function decorateOrder() {
    for (var pos = 0; pos < TOTAL; pos++) {
      var it = ITEMS[order[pos]];
      var fs = domByCi[order[pos]];
      if (!fs) { continue; }
      var idxEl = fs.querySelector('.q-index');
      if (idxEl) { idxEl.textContent = pad2(pos + 1) + ' / ' + TOTAL; }
      var lg = fs.querySelector('legend');
      if (lg) { lg.textContent = '第 ' + (pos + 1) + ' 题：' + legendText(it); }
    }
  }

  function buildJump() {
    if (!jumpBar) { return; }
    jumpBar.innerHTML = '';
    var frag = document.createDocumentFragment();
    for (var p = 0; p < TOTAL; p++) {
      var b = document.createElement('button');
      b.type = 'button';
      b.textContent = String(p + 1);
      b.setAttribute('aria-label', '跳到第 ' + (p + 1) + ' 题');
      b.dataset.idx = String(p);
      b.dataset.ci = String(order[p]);
      b.addEventListener('click', function (e) { show(parseInt(e.currentTarget.dataset.idx, 10), true); });
      frag.appendChild(b);
    }
    jumpBar.appendChild(frag);
  }

  function begin(focus, mId) {
    sessionActive = false;
    if (mId && MODES[mId]) { modeId = mId; }
    MODE = MODES[modeId];
    ITEMS = MODE.items || [];
    TOTAL = ITEMS.length;
    buildQuizDom();
    answer = new Array(TOTAL).fill(0);
    order = [];
    for (var i = 0; i < TOTAL; i++) { order.push(i); }
    shuffle(order);
    decorateOrder();
    buildJump();
    show(0, focus);
  }

  function startSession(mId, focus) {
    startCard.hidden = true;
    quizWrap.hidden = false;
    resultWrap.hidden = true;
    resultWrap.innerHTML = '';
    begin(focus !== false, mId);
    sessionActive = true;
    window.scrollTo({ top: Math.max(0, quizWrap.offsetTop - 80), behavior: 'smooth' });
  }

  Array.prototype.forEach.call(document.querySelectorAll('[data-jt-mode]'), function (btn) {
    btn.addEventListener('click', function () {
      startSession(btn.getAttribute('data-jt-mode'), true);
    });
  });

  quiz.addEventListener('change', function (e) {
    var inp = e.target;
    if (!inp || inp.type !== 'radio') { return; }
    var fs = inp.closest ? inp.closest('.q') : null;
    if (!fs) { return; }
    var ci = parseInt(fs.getAttribute('data-ci'), 10);
    var v = parseInt(inp.value, 10);
    if (!v || !ITEMS[ci]) { return; }
    answer[ci] = v;
    var echo = echoEls[ci];
    if (echo) { echo.innerHTML = '你选的是：<b>' + escHtml(readLabel(ITEMS[ci], v)) + '</b>'; }
    var pos = order.indexOf(ci);
    renderProgress();
    if (jumpBar && jumpBar.children[pos]) {
      jumpBar.children[pos].setAttribute('data-done', '1');
    }
    var answered = answer.filter(function (x) { return x > 0; }).length;
    if (hintEl) {
      var left = TOTAL - answered;
      hintEl.textContent = left > 0 ? ('还有 ' + left + ' 题未答') : ('已答完 ' + TOTAL + ' 题');
    }
    saveResume(pos >= 0 && pos < TOTAL - 1 ? pos + 1 : pos);
    if (pos >= 0 && pos < TOTAL - 1) {
      var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
      var go = function () { if (current === pos) { show(pos + 1, true); } };
      if (reduce) { go(); } else { window.setTimeout(go, 320); }
    }
  });

  if (prevBtn) { prevBtn.addEventListener('click', function () { show(current - 1, true); }); }
  if (nextBtn) {
    nextBtn.addEventListener('click', function () {
      if (current === TOTAL - 1) {
        var answered = answer.filter(function (x) { return x > 0; }).length;
        if (answered < TOTAL) {
          for (var p = 0; p < TOTAL; p++) {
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

  /* ── 断点续答 + 键盘快捷键（只写本机 localStorage，不改计分）────────── */
  var RKEY = 'wkx2mbti.resume.jungian.v1';
  var sessionActive = false;

  function clearResume() {
    try { localStorage.removeItem(RKEY); } catch (e) { /* 静默降级 */ }
  }

  function saveResume(atPos) {
    if (!sessionActive || !quizWrap || quizWrap.hidden) { return; }
    var answered = 0;
    for (var i = 0; i < answer.length; i++) { if (answer[i] > 0) { answered++; } }
    if (answered < 1) { return; }
    try {
      localStorage.setItem(RKEY, JSON.stringify({
        v: 1, mode: modeId, order: order.slice(), answer: answer.slice(),
        current: typeof atPos === 'number' ? atPos : current, ts: Date.now()
      }));
    } catch (e) { /* 容量受限时跳过 */ }
  }

  function validResume(r) {
    if (!r || r.v !== 1 || !MODES[r.mode]) { return false; }
    var need = (MODES[r.mode].items || []).length;
    if (!need || !Array.isArray(r.order) || r.order.length !== need) { return false; }
    if (!Array.isArray(r.answer) || r.answer.length !== need) { return false; }
    var seen = {}, answered = 0;
    for (var i = 0; i < need; i++) {
      var x = r.order[i];
      if (typeof x !== 'number' || x !== Math.floor(x) || x < 0 || x >= need || seen[x]) { return false; }
      seen[x] = true;
      var v = r.answer[i];
      if (typeof v !== 'number' || v !== Math.floor(v) || v < 0 || v > 10) { return false; }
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

  function renderResumeBanner() {
    var box = document.getElementById('jt-resume-banner');
    if (!box) { return; }
    var r = loadResume();
    if (!r) { box.hidden = true; box.innerHTML = ''; return; }
    box.hidden = false;
    var M = MODES[r.mode];
    var totalR = M.items.length;
    var done = r.answer.filter(function (x) { return x > 0; }).length;
    var d = new Date(typeof r.ts === 'number' ? r.ts : Date.now());
    var stamp = pad2(d.getMonth() + 1) + '-' + pad2(d.getDate()) + ' ' + pad2(d.getHours()) + ':' + pad2(d.getMinutes());
    var pos = Math.max(0, Math.min(totalR - 1, typeof r.current === 'number' ? r.current : 0));
    box.innerHTML =
      '<div class="resume-card-inner">' +
        '<div class="resume-head"><span class="resume-pill">未完成进度 · 可断点续答</span><span class="resume-ts">保存于 ' + stamp + '</span></div>' +
        '<p class="resume-line">上次在答<b>' + escHtml(M.label) + '</b>，已完成 <b>' + done + ' / ' + totalR + '</b> 题，停在第 <b>' + (pos + 1) + '</b> 题。长版中途休息也不会丢进度。</p>' +
        '<div class="resume-actions">' +
          '<button class="btn btn-primary btn-sm" type="button" id="btn-jt-resume-go">继续上次作答 →</button>' +
          '<button class="btn btn-ghost btn-sm" type="button" id="btn-jt-resume-drop">放弃这份进度</button>' +
        '</div>' +
        '<p class="resume-tip">也可以直接在下方另选版本重新开始，会替换这份进度。</p>' +
      '</div>';
    document.getElementById('btn-jt-resume-go').addEventListener('click', function () {
      resumeSession(r);
    });
    document.getElementById('btn-jt-resume-drop').addEventListener('click', function () {
      clearResume();
      renderResumeBanner();
    });
  }

  function resumeSession(r) {
    sessionActive = false;
    modeId = r.mode;
    MODE = MODES[modeId];
    ITEMS = MODE.items || [];
    TOTAL = ITEMS.length;
    buildQuizDom();
    order = r.order.slice();
    answer = r.answer.slice();
    decorateOrder();
    buildJump();
    for (var ci = 0; ci < TOTAL; ci++) {
      var v = answer[ci];
      if (v > 0 && domByCi[ci]) {
        var inp = domByCi[ci].querySelector('input[value="' + v + '"]');
        if (inp) { inp.checked = true; }
        if (echoEls[ci]) { echoEls[ci].innerHTML = '你选的是：<b>' + escHtml(readLabel(ITEMS[ci], v)) + '</b>'; }
      }
    }
    quiz.querySelectorAll('input[type="radio"]').forEach(function (el) { el.tabIndex = -1; });
    startCard.hidden = true;
    quizWrap.hidden = false;
    resultWrap.hidden = true;
    resultWrap.innerHTML = '';
    sessionActive = true;
    var pos = Math.max(0, Math.min(TOTAL - 1, typeof r.current === 'number' ? r.current : 0));
    show(pos, true);
    var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    window.scrollTo({ top: Math.max(0, quizWrap.offsetTop - 80), behavior: reduce ? 'auto' : 'smooth' });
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

  /* 启动：清空无 JS 兜底题面（保留在源码里供禁用脚本时阅读），按需动态生成 */
  quiz.innerHTML = '';
  quiz.removeAttribute('data-mode');
  quizWrap.hidden = true;
  resultWrap.hidden = true;
  bindHistoryUI();
  renderResumeBanner();
})();