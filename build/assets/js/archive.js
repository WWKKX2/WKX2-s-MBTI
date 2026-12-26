'use strict';

/* archive.js — 本地档案室（archive.html）
   聚合 4 组本机 localStorage 业务键（不动主题偏好 wkx2mbti.theme）：
     · wkx2mbti.history.v1    — 十六型测试历史（兼容 v1/v2）
     · wkx2mbti.jungian8.v1   — 荣格八维测试历史
     · wkx2mbti.clips.v1      — 类型页段落摘抄与备注
     · wkx2mbti.pairs.v1      — 配对实验室收藏的组合
   导出：schema = "wkx2mbti.backup.v1" 的单文件 JSON。
   导入：先在内存里做严格结构与字段校验，再写入 localStorage；写入失败自动回滚到旧值。
   全程零网络请求。 */

(function () {
  var dataEl = document.getElementById('archive-data');
  if (!dataEl) { return; }
  var data = JSON.parse(dataEl.textContent);

  var KEYS = {
    type: 'wkx2mbti.history.v1',
    j8: 'wkx2mbti.jungian8.v1',
    clips: 'wkx2mbti.clips.v1',
    pairs: 'wkx2mbti.pairs.v1'
  };
  var SCHEMA = 'wkx2mbti.backup.v1';
  var LIMITS = { type: 20, j8: 20, clips: 500, pairs: 30 };
  var AXIS_ORDER = ['EI', 'SN', 'TF', 'JP'];
  var AXIS_COLORS = {
    EI: 'var(--ds-violet-400)',
    SN: 'var(--ds-azure-400)',
    TF: 'var(--ds-gold-400)',
    JP: 'var(--ds-teal-400)'
  };
  var FN_ORDER = data.function_order || [];
  var J8_MODES = data.j8_modes || {};
  var TYPES = data.types || {};
  var CTX_LIST = data.contexts || [];
  var CTX_BY_KEY = {};
  CTX_LIST.forEach(function (c) { CTX_BY_KEY[c.key] = c; });

  function escHtml(s) {
    return String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }

  function pad2(n) { return String(n).padStart(2, '0'); }

  function fmtTime(ts, withTime) {
    var d = new Date(typeof ts === 'number' && isFinite(ts) ? ts : 0);
    var base = pad2(d.getMonth() + 1) + '-' + pad2(d.getDate());
    return withTime ? (base + ' ' + pad2(d.getHours()) + ':' + pad2(d.getMinutes())) : (d.getFullYear() + '-' + base);
  }

  function lsReadRaw(key) {
    try {
      var raw = localStorage.getItem(key);
      if (!raw) { return []; }
      var v = JSON.parse(raw);
      return Array.isArray(v) ? v : [];
    } catch (e) { return []; }
  }

  function lsWrite(key, val) {
    localStorage.setItem(key, JSON.stringify(val));
  }

  /* ── 十六型记录标准化（兼容 v1 raw 与 v2 pct/oe）───────────────────── */
  function axisPct(rec, ak) {
    if (rec.pct && typeof rec.pct[ak] === 'number' && isFinite(rec.pct[ak])) {
      return Math.max(0, Math.min(100, rec.pct[ak]));
    }
    var src = rec.oe || rec.raw;
    if (src && typeof src[ak] === 'number' && isFinite(src[ak])) {
      var r = data.range || [8, 40];
      return Math.max(0, Math.min(100, (src[ak] - r[0]) / (r[1] - r[0]) * 100));
    }
    return 50;
  }

  function normTypeRec(rec) {
    if (!rec || typeof rec !== 'object' || !TYPES[rec.code]) { return null; }
    var pct = {};
    AXIS_ORDER.forEach(function (ak) { pct[ak] = axisPct(rec, ak); });
    var mode = rec.mode === 'full' ? 'full' : 'quick';
    var letters = AXIS_ORDER.map(function (ak) {
      var meta = data.axes[ak];
      return pct[ak] > 50 ? meta.high_pole : meta.low_pole;
    }).join('');
    return { ts: typeof rec.ts === 'number' ? rec.ts : 0, code: rec.code, mode: mode, pct: pct,
             oe: rec.oe || rec.raw || null, ip: rec.ip || null, letters: letters };
  }

  /* ── 八维计分：按测试页 computeScores 同一口径用紧凑题库重算 ────────── */
  function computeJ8(rec) {
    if (!rec || typeof rec !== 'object') { return null; }
    var mid = (rec.mode && J8_MODES[rec.mode]) ? rec.mode : 'quick';
    var M = J8_MODES[mid];
    if (!M) { return null; }
    var ans = Array.isArray(rec.ans) ? rec.ans : [];
    var sums = {}, counts = {};
    FN_ORDER.forEach(function (f) { sums[f] = 0; counts[f] = 0; });
    M.items.forEach(function (t, i) {
      var v = ans[i] ? ans[i] : 3;
      if (t[0] === 's') {
        var keyed = t[2] > 0 ? v : (6 - v);
        sums[t[1]] += keyed; counts[t[1]] += 1;
      } else if (t[0] === 'p' && t[3]) {
        sums[t[1]] += v; counts[t[1]] += 1;
        sums[t[2]] += (6 - v); counts[t[2]] += 1;
      }
    });
    var means = {}, rawPct = {};
    FN_ORDER.forEach(function (f) {
      means[f] = counts[f] ? sums[f] / counts[f] : 3;
      rawPct[f] = counts[f] ? (sums[f] - counts[f]) / (4 * counts[f]) * 100 : 50;
      rawPct[f] = Math.max(0, Math.min(100, rawPct[f]));
    });
    var ranked = FN_ORDER.map(function (f) { return { id: f, sum: sums[f] }; }).sort(function (a, b) {
      return b.sum - a.sum || FN_ORDER.indexOf(a.id) - FN_ORDER.indexOf(b.id);
    });
    return { mode: mid, sums: sums, means: means, rawPct: rawPct, ranked: ranked, short: M.short };
  }

  window.__arcComputeJ8 = computeJ8;

  /* ── SVG：十六型四维倾向轨迹折线 ───────────────────────────────────── */
  function renderTypeChart(listDesc) {
    var box = document.getElementById('arc-type-chart');
    if (!box) { return; }
    if (!listDesc.length) {
      box.innerHTML = '<div class="arc-empty"><p><b>还没有十六型测试记录</b></p>' +
        '<p>做完一次简版（32 题）或完整版（82 题），这里会自动汇总历次四维倾向；测过两次以上即可看到轨迹折线。</p>' +
        '<a class="btn btn-primary btn-sm" href="test.html">去测十六型 →</a></div>';
      return;
    }
    var listAsc = listDesc.slice().sort(function (a, b) { return a.ts - b.ts; });
    var axisNote = AXIS_ORDER.map(function (ak) {
      var m = data.axes[ak];
      return '<span style="--c:' + AXIS_COLORS[ak] + '"><i></i>' + escHtml(ak) + '（100 端 = ' + escHtml(m.high_pole) +
        ' ' + escHtml(data.axes[ak].name_zh) + ' / 0 端 = ' + escHtml(m.low_pole) + '）</span>';
    }).join('');

    var svgHtml = '';
    if (listAsc.length >= 2) {
      var L = 58, R = 694, T = 24, B = 214, W = 720, H = 268;
      var pw = R - L, ph = B - T;
      var grid = '';
      [0, 25, 50, 75, 100].forEach(function (p) {
        var y = B - (p / 100) * ph;
        grid += '<line x1="' + L + '" y1="' + y.toFixed(1) + '" x2="' + R + '" y2="' + y.toFixed(1) +
          '" class="arc-grid' + (p === 50 ? ' is-mid' : '') + '"/>' +
          '<text x="' + (L - 10) + '" y="' + (y + 4).toFixed(1) + '" text-anchor="end" class="arc-tick">' + p + '</text>';
      });
      var lines = '', dots = '', xlabels = '';
      AXIS_ORDER.forEach(function (ak) {
        var pts = listAsc.map(function (r, i) {
          var x = L + (i / (listAsc.length - 1)) * pw;
          var y = B - (r.pct[ak] / 100) * ph;
          return { x: x, y: y, r: r };
        });
        lines += '<polyline fill="none" points="' +
          pts.map(function (p) { return p.x.toFixed(1) + ',' + p.y.toFixed(1); }).join(' ') +
          '" style="stroke:' + AXIS_COLORS[ak] + '" stroke-width="2.4" stroke-linejoin="round" stroke-linecap="round"/>';
        pts.forEach(function (p) {
          var m = data.axes[ak];
          var pole = p.r.pct[ak] > 50 ? m.high_pole : m.low_pole;
          dots += '<circle cx="' + p.x.toFixed(1) + '" cy="' + p.y.toFixed(1) + '" r="4" style="fill:' + AXIS_COLORS[ak] +
            ';stroke:var(--ds-color-bg-surface-1)" stroke-width="2"><title>' + escHtml(fmtTime(p.r.ts, true) + ' · ' + p.r.code +
            ' · ' + m.name_zh + ' ' + Math.round(p.r.pct[ak]) + '%（偏 ' + pole + '）') + '</title></circle>';
        });
      });
      listAsc.forEach(function (r, i) {
        var x = L + (i / (listAsc.length - 1)) * pw;
        var shortD = fmtTime(r.ts, false).slice(5);
        xlabels += '<text x="' + x.toFixed(1) + '" y="' + (B + 20) + '" text-anchor="middle" class="arc-xlab">' + escHtml(shortD) + '</text>' +
          '<text x="' + x.toFixed(1) + '" y="' + (B + 38) + '" text-anchor="middle" class="arc-xcode">' + escHtml(r.code) + '</text>';
      });
      svgHtml = '<div class="arc-svg-wrap"><svg class="arc-line-svg" viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="十六型四维倾向历史折线图">' +
        grid + lines + dots + xlabels + '</svg></div>';
    } else {
      var only = listAsc[0];
      svgHtml = '<p class="arc-hint-line">目前只有 1 次记录，下方是这次结果的四维落点；再测一次后即可连成变化轨迹。</p>' +
        '<div class="arc-single-bars">' + AXIS_ORDER.map(function (ak) {
          var m = data.axes[ak];
          var p = only.pct[ak];
          var pole = p > 50 ? m.high_pole : m.low_pole;
          return '<div class="arc-sbar"><div class="arc-sbar-head"><span>' + escHtml(m.name_zh) + '（' + escHtml(m.low_pole) + '–' + escHtml(m.high_pole) + '）</span>' +
            '<b>偏 ' + pole + ' · ' + Math.round(p) + '%</b></div>' +
            '<div class="arc-sbar-track"><i style="left:' + p.toFixed(1) + '%;--c:' + AXIS_COLORS[ak] + '"></i></div></div>';
        }).join('') + '</div>';
    }

    /* 时间线下列表（最新在前） */
    var rows = listDesc.map(function (r) {
      var t = TYPES[r.code];
      var pctStr = AXIS_ORDER.map(function (ak) {
        var m = data.axes[ak];
        var p = r.pct[ak];
        return (p > 50 ? m.high_pole : m.low_pole) + Math.round(p);
      }).join(' · ');
      var detail = AXIS_ORDER.map(function (ak) {
        var m = data.axes[ak];
        var oeText = (r.oe && typeof r.oe[ak] === 'number') ? (' · 原始 ' + r.oe[ak] + '/' + data.range[1]) : '';
        return '<div class="arc-detail-item"><span>' + escHtml(m.name_zh) + '（' + ak + '）</span><b>' +
          Math.round(r.pct[ak]) + '% → ' + (r.pct[ak] > 50 ? m.high_pole : m.low_pole) + '</b><em>' + escHtml(oeText) + '</em></div>';
      }).join('');
      return '<details class="arc-hist-item">' +
        '<summary><span class="arc-hist-code" style="color:var(--type-' + t.slug + ')">' + escHtml(r.code) + '</span>' +
        '<span class="arc-hist-mode">' + (r.mode === 'full' ? '完整版 82' : '简版 32') + '</span>' +
        '<span class="arc-hist-axes">' + escHtml(pctStr) + '</span>' +
        '<span class="arc-hist-time">' + escHtml(fmtTime(r.ts, true)) + '</span></summary>' +
        '<div class="arc-hist-detail">' + detail + '</div></details>';
    }).join('');

    box.innerHTML = '<div class="arc-legend">' + axisNote + '</div>' + svgHtml +
      '<div class="arc-sublist-head">历次记录（点击展开分数，完整结果卡片与报告导出可在测试页「测试历史」打开）</div>' +
      '<div class="arc-hist-list">' + rows + '</div>' +
      '<p class="arc-foot-link"><a href="test.html#history">去十六型测试页打开完整结果卡片 / 导出 PNG →</a></p>';
  }

  /* ── SVG：八维雷达（最近一次 vs 上一次）───────────────────────────── */
  function renderJ8Radar(records) {
    var box = document.getElementById('arc-j8-radar');
    if (!box) { return; }
    var valid = [];
    records.forEach(function (rec) {
      var c = computeJ8(rec);
      if (c && Array.isArray(rec.ans)) {
        valid.push({ rec: rec, c: c, ts: typeof rec.ts === 'number' ? rec.ts : 0 });
      }
    });
    valid.sort(function (a, b) { return a.ts - b.ts; });

    if (!valid.length) {
      box.innerHTML = '<div class="arc-empty"><p><b>还没有荣格八维测试记录</b></p>' +
        '<p>八维自测有长版 96 / 精简 48 / Caloz 30 三档，测完后这里会画出八边形雷达图。</p>' +
        '<a class="btn btn-primary btn-sm" href="functions-test.html">去做八维测试 →</a></div>';
      return;
    }

    var now = valid[valid.length - 1];
    var prev = valid.length >= 2 ? valid[valid.length - 2] : null;
    var cx = 210, cy = 160, R = 108;
    function ptAt(i, ratio) {
      var ang = -Math.PI / 2 + i * (2 * Math.PI / FN_ORDER.length);
      return [cx + Math.cos(ang) * R * ratio, cy + Math.sin(ang) * R * ratio];
    }
    var grid = '';
    [0.25, 0.5, 0.75, 1].forEach(function (rr) {
      var pts = FN_ORDER.map(function (_, i) { return ptAt(i, rr).map(function (v) { return v.toFixed(1); }).join(','); }).join(' ');
      grid += '<polygon points="' + pts + '" class="arc-radar-grid' + (rr === 1 ? ' is-outer' : '') + '"/>';
    });
    var spokes = '', labels = '';
    FN_ORDER.forEach(function (f, i) {
      var pEnd = ptAt(i, 1);
      var pLbl = ptAt(i, 1.25);
      var cos = Math.cos(-Math.PI / 2 + i * (2 * Math.PI / FN_ORDER.length));
      var anchor = Math.abs(cos) < 0.2 ? 'middle' : (cos > 0 ? 'start' : 'end');
      spokes += '<line x1="' + cx + '" y1="' + cy + '" x2="' + pEnd[0].toFixed(1) + '" y2="' + pEnd[1].toFixed(1) + '" class="arc-radar-grid"/>';
      labels += '<text x="' + pLbl[0].toFixed(1) + '" y="' + (pLbl[1] + 4).toFixed(1) + '" text-anchor="' + anchor + '" class="arc-radar-lbl">' + f + '</text>';
    });
    function polyOf(c, isPrev) {
      var pts = FN_ORDER.map(function (f, i) {
        return ptAt(i, c.rawPct[f] / 100).map(function (v) { return v.toFixed(1); }).join(',');
      }).join(' ');
      var dots = '';
      if (!isPrev) {
        FN_ORDER.forEach(function (f, i) {
          var p = ptAt(i, c.rawPct[f] / 100);
          dots += '<circle cx="' + p[0].toFixed(1) + '" cy="' + p[1].toFixed(1) + '" r="3.4" class="arc-radar-dot">' +
            '<title>' + f + '：' + (c.means[f]).toFixed(2) + ' / 5</title></circle>';
        });
      }
      return '<polygon points="' + pts + '" class="' + (isPrev ? 'arc-radar-prev' : 'arc-radar-now') + '"/>' + dots;
    }

    var svg = '<div class="arc-radar-wrap"><svg viewBox="0 0 420 320" role="img" aria-label="荣格八维雷达图">' +
      grid + spokes + (prev ? polyOf(prev.c, true) : '') + polyOf(now.c, false) + labels + '</svg></div>';

    var fnsMeta = data.functions || {};
    var tableRows = FN_ORDER.map(function (f) {
      var mNow = now.c.means[f];
      var deltaHtml = '<span class="arc-muted">—</span>';
      if (prev) {
        var d = mNow - prev.c.means[f];
        var sign = d > 0.005 ? '+' : '';
        deltaHtml = '<span class="' + (Math.abs(d) < 0.005 ? 'arc-muted' : (d > 0 ? 'arc-up' : 'arc-down')) + '">' +
          sign + d.toFixed(2) + '</span>';
      }
      return '<tr><td><b>' + f + '</b> ' + escHtml((fnsMeta[f] || {}).name_zh || '') + '</td>' +
        '<td class="num">' + mNow.toFixed(2) + '</td><td class="num">' + deltaHtml + '</td></tr>';
    }).join('');

    var top = now.rec.code || (now.c.ranked[0] && now.c.ranked[0].id);
    var tMeta = TYPES[top];
    var legend = '<div class="arc-radar-legend"><span><i class="ln-now"></i>最近一次（' + escHtml(fmtTime(now.ts, false)) +
      ' · ' + escHtml(now.c.short) + '）</span>' +
      (prev ? '<span><i class="ln-prev"></i>上一次（' + escHtml(fmtTime(prev.ts, false)) + '）</span>' : '<span class="arc-muted">再测一次即可叠加对比虚线</span>') + '</div>';

    box.innerHTML = svg + legend +
      '<p class="arc-radar-top">最近一次拟合首位：<a href="type/' + (tMeta ? tMeta.slug : 'intj-architect') + '.html"><b>' + escHtml(top || '—') +
      '</b>' + (tMeta ? ' ' + escHtml(tMeta.name_zh) : '') + '</a>' +
      (typeof now.rec.index === 'number' ? ' · 匹配指数 ' + now.rec.index : '') + ' <span class="arc-muted">（栈加权指数，非概率）</span></p>' +
      '<div class="table-scroll"><table class="arc-table"><thead><tr><th>功能</th><th>最近一次均值（1–5）</th><th>较上次增减</th></tr></thead><tbody>' +
      tableRows + '</tbody></table></div>' +
      '<p class="arc-foot-link"><a href="functions-test.html#history">去八维测试页查看 16 型完整拟合与导出报告 →</a></p>';
  }

  /* ── 摘抄：筛选、备注自动保存、删除、Markdown 导出 ──────────────────── */
  var clipFilter = { q: '', type: '', sec: '' };

  function cleanNote(s, maxLen) {
    return String(s == null ? '' : s).slice(0, maxLen || 2000);
  }

  function readClipsClean() {
    return lsReadRaw(KEYS.clips).filter(function (c) {
      return c && typeof c.text === 'string' && c.text.length > 0 && TYPES[c.type];
    }).map(function (c) {
      return {
        id: String(c.id || (c.type + '|' + c.anchor + '|' + c.ts)),
        type: c.type,
        slug: (TYPES[c.type] && TYPES[c.type].slug) || c.slug || '',
        anchor: String(c.anchor || ('s-' + (c.section || 'introduction'))).replace(/[^A-Za-z0-9_-]/g, ''),
        section: String(c.section || 'introduction'),
        sec_title: String(c.sec_title || c.section || '').slice(0, 60),
        kind: ['zh_lead', 'zh_intro', 'en_sel'].indexOf(c.kind) >= 0 ? c.kind : 'zh_lead',
        text: cleanNote(c.text, 6000),
        note: cleanNote(c.note, 2000),
        ts: typeof c.ts === 'number' && isFinite(c.ts) ? c.ts : Date.now()
      };
    });
  }

  function filteredClips() {
    var q = clipFilter.q.trim().toLowerCase();
    return readClipsClean().filter(function (c) {
      if (clipFilter.type && c.type !== clipFilter.type) { return false; }
      if (clipFilter.sec && c.section !== clipFilter.sec) { return false; }
      if (q) {
        var hay = (c.text + ' ' + (c.note || '') + ' ' + c.type + ' ' + (c.sec_title || '')).toLowerCase();
        if (hay.indexOf(q) < 0) { return false; }
      }
      return true;
    }).sort(function (a, b) { return b.ts - a.ts; });
  }

  var KIND_LABEL = { zh_lead: '中文要点', zh_intro: '中文导读', en_sel: '英文选段' };

  function renderClips() {
    var listEl = document.getElementById('arc-clip-list');
    var countEl = document.getElementById('arc-clip-count');
    if (!listEl) { return; }
    var all = readClipsClean();
    var list = filteredClips();
    if (countEl) {
      countEl.textContent = (clipFilter.q || clipFilter.type || clipFilter.sec)
        ? ('显示 ' + list.length + ' / ' + all.length + ' 条') : ('共 ' + all.length + ' 条');
    }
    if (!all.length) {
      listEl.innerHTML = '<div class="arc-empty"><p><b>还没有摘抄段落</b></p>' +
        '<p>打开任意类型的详情页：在「中文导读」段落或各板块的「中文要点」旁点「☆ 摘抄」，或用鼠标选中任意一段文字后点弹出的「摘抄选中内容」。回来就能在这里统一检索、写备注、导出 Markdown。</p>' +
        '<a class="btn btn-primary btn-sm" href="types.html">去挑一个类型读 →</a></div>';
      return;
    }
    if (!list.length) {
      listEl.innerHTML = '<div class="arc-empty arc-empty-sm"><p>没有符合当前筛选条件的摘抄，换个关键词或清空筛选试试。</p></div>';
      return;
    }
    listEl.innerHTML = list.map(function (c) {
      var t = TYPES[c.type];
      var href = 'type/' + (t.slug || c.slug) + '.html#' + (c.anchor || ('s-' + c.section));
      var isEn = c.kind === 'en_sel';
      return '<article class="arc-clip card" data-cid="' + escHtml(c.id) + '" data-en="' + (isEn ? "1" : "0") + '">' +
        '<div class="arc-clip-top">' +
          '<div class="arc-clip-tags"><a class="arc-type-pill" style="--card-accent: var(--type-' + t.slug + ')" href="type/' + t.slug + '.html">' +
          escHtml(c.type) + ' · ' + escHtml(t.name_zh) + '</a>' +
          '<span class="arc-sec-pill">' + escHtml(c.sec_title || c.section) + '</span>' +
          '<span class="arc-kind-pill">' + escHtml(KIND_LABEL[c.kind] || '摘抄') + '</span></div>' +
          '<div class="arc-clip-ops"><span class="arc-time">' + escHtml(fmtTime(c.ts, true)) + '</span>' +
          '<a class="btn btn-ghost btn-xs" href="' + escHtml(href) + '">回到原文 ↗</a>' +
          '<button class="btn btn-ghost btn-xs arc-danger" type="button" data-del-clip="' + escHtml(c.id) + '">删除</button></div>' +
        '</div>' +
        '<blockquote class="arc-clip-text"' + (isEn ? ' lang="en"' : '') + '>' + escHtml(c.text) + '</blockquote>' +
        '<div class="arc-note-wrap"><label class="arc-note-label" for="note-' + escHtml(hashStr(c.id)) + '">我的备注</label>' +
        '<textarea id="note-' + escHtml(hashStr(c.id)) + '" class="arc-note" data-note-id="' + escHtml(c.id) + '" rows="2" ' +
        'placeholder="记下一句自己的理解、联想到的事，或打算怎么用……">' + escHtml(c.note || '') + '</textarea>' +
        '<span class="arc-save-flag" data-flag-for="' + escHtml(c.id) + '" aria-live="polite"></span></div>' +
        '</article>';
    }).join('');
  }

  function hashStr(s) {
    var h = 0;
    for (var i = 0; i < s.length; i++) { h = ((h << 5) - h + s.charCodeAt(i)) | 0; }
    return Math.abs(h);
  }

  var noteTimers = {};
  function flushNote(id) {
    if (noteTimers[id]) { window.clearTimeout(noteTimers[id]); delete noteTimers[id]; }
    var ta = document.querySelector('.arc-note[data-note-id="' + id.replace(/"/g, '') + '"]');
    if (!ta) { return; }
    var all = readClipsClean();
    for (var i = 0; i < all.length; i++) {
      if (all[i].id === id) {
        if (all[i].note === ta.value) { return; }
        all[i].note = ta.value;
        try {
          lsWrite(KEYS.clips, all);
          var flag = document.querySelector('[data-flag-for="' + id.replace(/"/g, '') + '"]');
          if (flag) {
            flag.textContent = '✓ 已自动保存到本机';
            window.clearTimeout(flag._t);
            flag._t = window.setTimeout(function () { flag.textContent = ''; }, 2000);
          }
        } catch (e) {
          setStatus('备注保存失败：浏览器本地存储空间不足或处于隐私模式。', true);
        }
        return;
      }
    }
  }

  function exportClipsMarkdown() {
    var list = filteredClips();
    if (!list.length) {
      setStatus('当前没有可导出的摘抄。', false);
      return;
    }
    var lines = [
      "# 我的段落摘抄 · WKX2's MBTI", '',
      '> 导出时间：' + fmtTime(Date.now(), true) + ' · 共 ' + list.length + ' 条 · 由本机档案室生成，未经网络传输', ''
    ];
    list.forEach(function (c, i) {
      lines.push('## ' + (i + 1) + '. ' + c.type + ' · ' + (c.sec_title || c.section) + '（' + (KIND_LABEL[c.kind] || '摘抄') + '）', '');
      String(c.text).split(/\n+/).forEach(function (ln) { lines.push('> ' + ln); });
      lines.push('');
      if (c.note && c.note.trim()) { lines.push('**我的备注**：' + c.note.trim(), ''); }
      lines.push('<!-- 原文锚点：type/' + (c.slug || (TYPES[c.type] && TYPES[c.type].slug)) + '.html#' + c.anchor + ' -->', '', '---', '');
    });
    var blob = new Blob([lines.join('\n')], { type: 'text/markdown;charset=utf-8' });
    downloadBlob(blob, 'MBTI-摘抄笔记-' + dateStamp() + '.md');
    setStatus('已导出 ' + list.length + ' 条摘抄为 Markdown 文件（含你的备注与原文锚点）。');
  }

  /* ── 收藏配对列表 ──────────────────────────────────────────────────── */
  function readPairsClean() {
    return lsReadRaw(KEYS.pairs).filter(function (p) {
      return p && TYPES[p.a] && TYPES[p.b] && CTX_BY_KEY[p.ctx];
    }).map(function (p) {
      return { a: p.a, b: p.b, ctx: p.ctx, ts: typeof p.ts === 'number' && isFinite(p.ts) ? p.ts : 0 };
    });
  }

  function renderPairs() {
    var box = document.getElementById('arc-fav-list');
    if (!box) { return; }
    var list = readPairsClean().sort(function (a, b) { return b.ts - a.ts; });
    if (!list.length) {
      box.innerHTML = '<div class="arc-empty arc-empty-sm"><p>还没有收藏配对组合。去<a href="pair.html">配对实验室</a>选好两型和语境后点「☆ 收藏这组配对」。</p></div>';
      return;
    }
    box.innerHTML = '<div class="arc-fav-grid">' + list.map(function (p, i) {
      var ta = TYPES[p.a], tb = TYPES[p.b];
      var href = 'pair.html#a=' + encodeURIComponent(p.a) + '&b=' + encodeURIComponent(p.b) + '&ctx=' + encodeURIComponent(p.ctx);
      return '<div class="arc-fav-card card" data-tilt>' +
        '<div class="arc-fav-codes"><span style="color:var(--type-' + ta.slug + ')">' + escHtml(p.a) + '</span><em>×</em>' +
        '<span style="color:var(--type-' + tb.slug + ')">' + escHtml(p.b) + '</span></div>' +
        '<p class="arc-fav-sub">' + escHtml(CTX_BY_KEY[p.ctx].name_zh) + '语境 · 收藏于 ' + escHtml(fmtTime(p.ts, false)) + '</p>' +
        '<div class="arc-fav-ops"><a class="btn btn-secondary btn-xs" href="' + escHtml(href) + '">打开这组配对 →</a>' +
        '<button class="btn btn-ghost btn-xs arc-danger" type="button" data-del-pair="' + i + '">移除</button></div></div>';
    }).join('') + '</div>';
    if (typeof window.__siteBindTilt === 'function') { window.__siteBindTilt(box); }

    Array.prototype.forEach.call(box.querySelectorAll('[data-del-pair]'), function (btn) {
      btn.addEventListener('click', function () {
        var sorted = readPairsClean().sort(function (a, b) { return b.ts - a.ts; });
        sorted.splice(parseInt(btn.getAttribute('data-del-pair'), 10), 1);
        lsWrite(KEYS.pairs, sorted);
        renderPairs();
        renderStats();
      });
    });
  }

  /* ── 导出 / 导入 / 清空 ────────────────────────────────────────────── */
  function readRawObjectArr(key) {
    return lsReadRaw(key).filter(function (x) { return x && typeof x === 'object'; });
  }

  function dateStamp() {
    var d = new Date();
    return d.getFullYear() + pad2(d.getMonth() + 1) + pad2(d.getDate()) + '-' + pad2(d.getHours()) + pad2(d.getMinutes());
  }

  function downloadBlob(blob, filename) {
    if (!blob) { return false; }
    var url = URL.createObjectURL(blob);
    var a = document.createElement('a');
    a.href = url; a.download = filename; a.rel = 'noopener';
    document.body.appendChild(a);
    a.click();
    window.setTimeout(function () {
      if (a.parentNode) { a.parentNode.removeChild(a); }
      URL.revokeObjectURL(url);
    }, 2000);
    return true;
  }

  function exportAll() {
    var payload = {
      schema: SCHEMA,
      app: "WKX2's MBTI",
      exported_at: Date.now(),
      data: {
        type_history: readRawObjectArr(KEYS.type).slice(0, LIMITS.type),
        jungian_history: readRawObjectArr(KEYS.j8).slice(0, LIMITS.j8),
        clips: readClipsClean(),
        pairs: readPairsClean()
      }
    };
    var text = JSON.stringify(payload, null, 2);
    var ok = downloadBlob(new Blob([text], { type: 'application/json;charset=utf-8' }),
      'WKX2-MBTI-本地档案-' + dateStamp() + '.json');
    setStatus(ok ? '已导出 JSON 备份（含测试历史、摘抄与收藏配对，不含主题偏好）。请把它保存在你找得到的位置。'
                 : '这个浏览器不允许下载文件，请换浏览器或桌面版试试。', !ok);
  }

  function isFiniteNum(v) { return typeof v === 'number' && isFinite(v); }
  function isIntIn(v, lo, hi) { return typeof v === 'number' && v === Math.floor(v) && v >= lo && v <= hi; }

  function cleanNumMap(obj, allowedKeys) {
    var out = {};
    if (!obj || typeof obj !== 'object') { return out; }
    allowedKeys.forEach(function (k) {
      if (isFiniteNum(obj[k])) { out[k] = obj[k]; }
    });
    return out;
  }

  function cleanAns(arr, maxLen) {
    if (!Array.isArray(arr)) { return []; }
    var n = Math.min(arr.length, maxLen);
    var out = [];
    for (var i = 0; i < n; i++) { out.push(isIntIn(arr[i], 0, 10) ? arr[i] : 0); }
    return out;
  }

  /* 纯函数校验器：绝不抛异常给未捕获调用方，返回结构化结果；不写任何存储 */
  function validateBackup(obj) {
    var warnings = [];
    if (!obj || typeof obj !== 'object' || Array.isArray(obj)) {
      return { ok: false, error: '备份文件不是有效的 JSON 对象。' };
    }
    if (obj.schema !== SCHEMA) {
      return { ok: false, error: '备份版本标识不符（需要 ' + SCHEMA + '，文件里是 ' + String(obj.schema || '缺失') + '）。' };
    }
    if (!obj.data || typeof obj.data !== 'object' || Array.isArray(obj.data)) {
      return { ok: false, error: '备份缺少 data 数据区。' };
    }
    var d = obj.data;
    var fields = ['type_history', 'jungian_history', 'clips', 'pairs'];
    fields.forEach(function (f) {
      if (d[f] != null && !Array.isArray(d[f])) {
        warnings.push('字段 ' + f + ' 不是数组，已忽略该字段。');
      }
    });

    var typeArr = Array.isArray(d.type_history) ? d.type_history : [];
    var typeOut = [], badType = 0;
    for (var i = 0; i < typeArr.length && typeOut.length < LIMITS.type * 4; i++) {
      var r = typeArr[i];
      if (!r || typeof r !== 'object' || !TYPES[r.code] || !isFiniteNum(r.ts)) { badType++; continue; }
      typeOut.push({
        v: 2, ts: r.ts, mode: r.mode === 'full' ? 'full' : 'quick', code: r.code,
        oe: cleanNumMap(r.oe || r.raw, AXIS_ORDER),
        ip: r.ip ? cleanNumMap(r.ip, AXIS_ORDER.concat(['ES'])) : null,
        pct: cleanNumMap(r.pct, AXIS_ORDER),
        ans: cleanAns(r.ans, 120)
      });
    }
    if (badType) { warnings.push('已剔除 ' + badType + ' 条无效十六型记录（类型代码未知或缺时间戳）。'); }

    var j8Arr = Array.isArray(d.jungian_history) ? d.jungian_history : [];
    var j8Out = [], badJ8 = 0;
    for (i = 0; i < j8Arr.length && j8Out.length < LIMITS.j8 * 4; i++) {
      var jr = j8Arr[i];
      if (!jr || typeof jr !== 'object' || !isFiniteNum(jr.ts)) { badJ8++; continue; }
      var jm = (jr.mode && J8_MODES[jr.mode]) ? jr.mode : 'quick';
      var need = J8_MODES[jm].total || J8_MODES[jm].n || J8_MODES[jm].len || J8_MODES[jm].items.length;
      var ans = cleanAns(jr.ans, 120);
      if (ans.length < need) {
        while (ans.length < need) { ans.push(0); }
      } else if (ans.length > need) {
        ans = ans.slice(0, need);
      }
      j8Out.push({
        v: 1, mode: jm, ts: jr.ts,
        code: (typeof jr.code === 'string' && TYPES[jr.code]) ? jr.code : '',
        index: isFiniteNum(jr.index) ? Math.round(jr.index) : undefined,
        ans: ans
      });
    }
    if (badJ8) { warnings.push('已剔除 ' + badJ8 + ' 条无效八维记录。'); }

    var clipArr = Array.isArray(d.clips) ? d.clips : [];
    var clipOut = [], badClip = 0;
    for (i = 0; i < clipArr.length && clipOut.length < LIMITS.clips * 2; i++) {
      var c = clipArr[i];
      if (!c || typeof c !== 'object' || !TYPES[c.type] || typeof c.text !== 'string' || !c.text.trim()) { badClip++; continue; }
      var anchor = String(c.anchor || 's-introduction');
      if (!/^[A-Za-z0-9_-]{1,80}$/.test(anchor)) { anchor = 's-introduction'; }
      var section = String(c.section || 'introduction');
      if (!/^[A-Za-z0-9_-]{1,40}$/.test(section)) { section = 'introduction'; }
      clipOut.push({
        id: String(c.id || (c.type + '|' + anchor + '|' + (isFiniteNum(c.ts) ? c.ts : 0))).replace(/[^A-Za-z0-9_|:.-]/g, '').slice(0, 100) ||
            ('c' + i + '|' + section),
        type: c.type,
        slug: TYPES[c.type].slug,
        anchor: anchor, section: section,
        sec_title: cleanNote(c.sec_title || section, 60),
        kind: ['zh_lead', 'zh_intro', 'en_sel'].indexOf(c.kind) >= 0 ? c.kind : 'zh_lead',
        text: cleanNote(c.text, 6000),
        note: cleanNote(c.note, 2000),
        ts: isFiniteNum(c.ts) ? c.ts : Date.now()
      });
    }
    if (badClip) { warnings.push('已剔除 ' + badClip + ' 条无效摘抄（类型未知或正文为空）。'); }

    var pairArr = Array.isArray(d.pairs) ? d.pairs : [];
    var pairOut = [], badPair = 0;
    for (i = 0; i < pairArr.length && pairOut.length < LIMITS.pairs * 4; i++) {
      var p = pairArr[i];
      if (!p || typeof p !== 'object' || !TYPES[p.a] || !TYPES[p.b] || !CTX_BY_KEY[p.ctx]) { badPair++; continue; }
      pairOut.push({ a: p.a, b: p.b, ctx: p.ctx, ts: isFiniteNum(p.ts) ? p.ts : Date.now() });
    }
    if (badPair) { warnings.push('已剔除 ' + badPair + ' 组无效收藏配对。'); }

    /* 截断到业务上限（历史按时间最新优先） */
    typeOut.sort(function (a, b) { return b.ts - a.ts; });
    typeOut = typeOut.slice(0, LIMITS.type);
    j8Out.sort(function (a, b) { return b.ts - a.ts; });
    j8Out = j8Out.slice(0, LIMITS.j8);
    pairOut = pairOut.slice(0, LIMITS.pairs);
    clipOut = clipOut.slice(0, LIMITS.clips);

    return {
      ok: true, warnings: warnings,
      data: { type_history: typeOut, jungian_history: j8Out, clips: clipOut, pairs: pairOut }
    };
  }

  window.__arcValidateBackup = validateBackup;

  function mergeUnique(incoming, existing, keyFn, cap, sortByTs) {
    var map = {}, order = [];
    existing.forEach(function (x) {
      var k = keyFn(x);
      if (!(k in map)) { order.push(k); }
      map[k] = x;
    });
    incoming.forEach(function (x) {
      var k = keyFn(x);
      if (!(k in map)) { order.push(k); map[k] = x; }
    });
    var out = order.map(function (k) { return map[k]; });
    if (sortByTs) { out.sort(function (a, b) { return (b.ts || 0) - (a.ts || 0); }); }
    return out.slice(0, cap);
  }

  function applyImport(validated, mode) {
    var d = validated.data;
    var keys = [KEYS.type, KEYS.j8, KEYS.clips, KEYS.pairs];
    var prev = {};
    keys.forEach(function (k) { prev[k] = localStorage.getItem(k); });

    var out;
    if (mode === 'replace') {
      out = d;
    } else {
      out = {
        type_history: mergeUnique(d.type_history, readRawObjectArr(KEYS.type),
          function (x) { return x.ts + '|' + (x.mode || 'quick'); }, LIMITS.type, true),
        jungian_history: mergeUnique(d.jungian_history, readRawObjectArr(KEYS.j8),
          function (x) { return x.ts + '|' + (x.mode || 'quick'); }, LIMITS.j8, true),
        clips: mergeUnique(d.clips, readClipsClean(), function (x) { return x.id; }, LIMITS.clips, false),
        pairs: mergeUnique(d.pairs, readPairsClean(), function (x) { return x.a + '|' + x.b + '|' + x.ctx; }, LIMITS.pairs, false)
      };
    }

    try {
      lsWrite(KEYS.type, out.type_history);
      lsWrite(KEYS.j8, out.jungian_history);
      lsWrite(KEYS.clips, out.clips);
      lsWrite(KEYS.pairs, out.pairs);
    } catch (e) {
      /* 回滚到导入前的值，避免写一半造成半新半旧 */
      keys.forEach(function (k) {
        try {
          if (prev[k] == null) { localStorage.removeItem(k); } else { localStorage.setItem(k, prev[k]); }
        } catch (e2) { /* 回滚尽力而为 */ }
      });
      return { ok: false, error: '写入本地存储失败（可能是空间不足或隐私模式），原有数据已尝试回滚，未丢失。' };
    }
    return {
      ok: true,
      counts: {
        type: out.type_history.length, j8: out.jungian_history.length,
        clips: out.clips.length, pairs: out.pairs.length
      }
    };
  }

  /* ── 顶部统计与存储占用 ────────────────────────────────────────────── */
  function renderStats() {
    var th = lsReadRaw(KEYS.type).length;
    var jh = lsReadRaw(KEYS.j8).length;
    var cl = readClipsClean().length;
    var pr = readPairsClean().length;
    var map = { 'stat-type': th, 'stat-j8': jh, 'stat-clips': cl, 'stat-pairs': pr };
    Object.keys(map).forEach(function (id) {
      var el = document.getElementById(id);
      if (el) { el.textContent = String(map[id]); }
    });
    var bytes = 0;
    Object.keys(KEYS).forEach(function (k) {
      var s = localStorage.getItem(KEYS[k]) || '';
      bytes += window.Blob ? new Blob([s]).size : s.length;
    });
    var kbEl = document.getElementById('arc-storage-size');
    if (kbEl) { kbEl.textContent = (bytes / 1024).toFixed(1) + ' KB'; }
  }

  function setStatus(msg, isErr) {
    var el = document.getElementById('arc-status');
    if (!el) { return; }
    el.textContent = msg;
    el.classList.toggle('is-err', !!isErr);
  }

  function renderAll() {
    var th = lsReadRaw(KEYS.type).map(normTypeRec).filter(Boolean).sort(function (a, b) { return b.ts - a.ts; });
    var jh = lsReadRaw(KEYS.j8);
    renderTypeChart(th);
    renderJ8Radar(jh);
    renderClips();
    renderPairs();
    renderStats();
  }

  /* ── 事件绑定 ──────────────────────────────────────────────────────── */
  function initControls() {
    var selT = document.getElementById('arc-clip-type');
    if (selT) {
      var opts = '<option value="">全部类型</option>';
      (data.order || Object.keys(TYPES)).forEach(function (code) {
        if (TYPES[code]) { opts += '<option value="' + code + '">' + code + ' · ' + escHtml(TYPES[code].name_zh) + '</option>'; }
      });
      selT.innerHTML = opts;
    }
    var selS = document.getElementById('arc-clip-sec');
    if (selS) {
      var sopts = '<option value="">全部板块</option><option value="intro">中文导读</option>';
      (data.sections || []).forEach(function (s) {
        sopts += '<option value="' + escHtml(s.key) + '">' + escHtml(s.title_zh) + '</option>';
      });
      selS.innerHTML = sopts;
    }
    var qEl = document.getElementById('arc-clip-q');
    if (qEl) { qEl.addEventListener('input', function () { clipFilter.q = qEl.value; renderClips(); }); }
    if (selT) { selT.addEventListener('change', function () { clipFilter.type = selT.value; renderClips(); }); }
    if (selS) { selS.addEventListener('change', function () { clipFilter.sec = selS.value; renderClips(); }); }

    var listEl = document.getElementById('arc-clip-list');
    if (listEl) {
      listEl.addEventListener('input', function (e) {
        var ta = e.target && e.target.getAttribute ? e.target.getAttribute('data-note-id') : null;
        if (!ta) { return; }
        if (noteTimers[ta]) { window.clearTimeout(noteTimers[ta]); }
        noteTimers[ta] = window.setTimeout(function () { flushNote(ta); }, 260);
      });
      listEl.addEventListener('focusout', function (e) {
        var ta = e.target && e.target.getAttribute ? e.target.getAttribute('data-note-id') : null;
        if (ta) { flushNote(ta); }
      });
      listEl.addEventListener('click', function (e) {
        var link = e.target && e.target.closest ? e.target.closest('a[href*="#"]') : null;
        if (link) {
          var card = link.closest('.arc-clip');
          var href = link.getAttribute('href') || '';
          var hIdx = href.indexOf('#');
          if (card && hIdx >= 0) {
            try {
              window.sessionStorage.setItem('wkx2mbti.clipJump.v1', JSON.stringify({
                hash: href.slice(hIdx), ts: Date.now(), en: card.getAttribute('data-en') === '1'
              }));
            } catch (err) { /* 隐私模式下忽略，仍可正常跳转 */ }
          }
          return;
        }
        var btn = e.target && e.target.closest ? e.target.closest('[data-del-clip]') : null;
        if (!btn) { return; }
        var id = btn.getAttribute('data-del-clip');
        var all = readClipsClean().filter(function (c) { return c.id !== id; });
        lsWrite(KEYS.clips, all);
        renderClips();
        renderStats();
        setStatus('已删除这条摘抄。');
      });
    }

    var mdBtn = document.getElementById('btn-arc-clips-md');
    if (mdBtn) { mdBtn.addEventListener('click', exportClipsMarkdown); }

    var expBtn = document.getElementById('btn-arc-export');
    if (expBtn) { expBtn.addEventListener('click', exportAll); }

    var fileInput = document.getElementById('arc-file');
    var pickBtn = document.getElementById('btn-arc-import');
    if (pickBtn && fileInput) {
      pickBtn.addEventListener('click', function () { fileInput.click(); });
      fileInput.addEventListener('change', function () {
        var f = fileInput.files && fileInput.files[0];
        if (!f) { return; }
        var modeSel = document.getElementById('arc-import-mode');
        var mode = (modeSel && modeSel.value === 'replace') ? 'replace' : 'merge';
        var reader = new FileReader();
        reader.onload = function () {
          fileInput.value = '';
          var parsed;
          try { parsed = JSON.parse(String(reader.result || '')); }
          catch (e) { setStatus('导入失败：文件不是有效的 JSON（' + e.message + '）。原有数据未做任何改动。', true); return; }
          var v = validateBackup(parsed);
          if (!v.ok) { setStatus('导入被拒绝：' + v.error + ' 原有数据未做任何改动。', true); return; }
          var res = applyImport(v, mode);
          if (!res.ok) { setStatus(res.error, true); return; }
          renderAll();
          var warnText = v.warnings.length ? (' 提示：' + v.warnings.join('；')) : '';
          setStatus((mode === 'replace' ? '已用备份覆盖恢复：' : '合并导入完成：') +
            '十六型 ' + res.counts.type + ' 条 · 八维 ' + res.counts.j8 + ' 条 · 摘抄 ' + res.counts.clips + ' 条 · 配对 ' +
            res.counts.pairs + ' 组（历史最多保留各 20 条，摘抄 500 条，配对 30 组）。' + warnText, false);
        };
        reader.onerror = function () { fileInput.value = ''; setStatus('读取文件失败，请重试。', true); };
        reader.readAsText(f, 'utf-8');
      });
    }

    var clearBtn = document.getElementById('btn-arc-clear');
    if (clearBtn) {
      var armed = false, timer = 0;
      clearBtn.addEventListener('click', function () {
        if (!armed) {
          armed = true;
          clearBtn.textContent = '再点一次确认清空（不可撤销，建议先导出）';
          clearBtn.classList.add('is-armed');
          timer = window.setTimeout(function () {
            armed = false;
            clearBtn.textContent = '清空本地档案数据';
            clearBtn.classList.remove('is-armed');
          }, 4500);
          return;
        }
        window.clearTimeout(timer);
        armed = false;
        Object.keys(KEYS).forEach(function (k) {
          try { localStorage.removeItem(KEYS[k]); } catch (e) { /* 静默 */ }
        });
        try {
          ['wkx2mbti.resume.type.v1', 'wkx2mbti.resume.jungian.v1'].forEach(function (k) { localStorage.removeItem(k); });
        } catch (e) { /* 静默 */ }
        clearBtn.textContent = '清空本地档案数据';
        clearBtn.classList.remove('is-armed');
        renderAll();
        setStatus('已清空测试历史、八维历史、摘抄、收藏配对与未完成进度。你的亮暗主题偏好保留不变。');
      });
    }

    /* 若从类型页「去档案页写备注」带 #clips 进来，平滑定位 */
    if (location.hash === '#clips') {
      var cEl = document.getElementById('clips');
      if (cEl) { window.setTimeout(function () { cEl.scrollIntoView({ behavior: 'smooth', block: 'start' }); }, 80); }
    }
  }

  initControls();
  renderAll();
  window.addEventListener('storage', function () { renderAll(); });
})();
