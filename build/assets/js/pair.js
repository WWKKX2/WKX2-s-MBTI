'use strict';

/* pair.js — 配对实验室（pair.html）
   与 build/pair_model.py 使用同一套确定性结构推导规则：
     · 只给可核对计数（四字母同向/分歧、共有阳面功能数、主导互通与优势补位），不打「适配百分比」；
     · 引文与中文要点全部来自构建期注入的 #pair-data（存档原文与本项目译文）；
     · 所有状态只在本机内存与 localStorage（收藏配对 wkx2mbti.pairs.v1）中处理，零网络请求。 */

(function () {
  var dataEl = document.getElementById('pair-data');
  if (!dataEl) { return; }
  var data = JSON.parse(dataEl.textContent);
  var TYPES = data.types || {};
  var FNS = data.functions || {};
  var CTX_LIST = data.contexts || [];
  var CTX_BY_KEY = {};
  CTX_LIST.forEach(function (c) { CTX_BY_KEY[c.key] = c; });
  var POS_SHORT = data.pos_short || ['主导', '辅助', '第三', '劣势'];
  var AXIS_ORDER = ['EI', 'SN', 'TF', 'JP'];
  var FAV_KEY = 'wkx2mbti.pairs.v1';

  var SHAPE_META = {
    mirror_self: ['同型镜像', '两人四字母与阳面功能栈完全一致，天然容易理解彼此的思路与节奏，但盲点和压力反应也高度重叠。'],
    same_pool: ['同组阳面栈 · 顺序重排', '双方前四位由同一组四个功能组成，只是使用优先级与熟练顺序不同：你视为主角的，可能是对方的配角。'],
    first_last_swap: ['首尾互换 · 主导对劣势', 'A 的主导恰好是 B 的劣势、B 的主导也恰好是 A 的劣势：一方毫不费力的能力正是另一方最吃力的地方。'],
    dom_bridge: ['主导互通 · 同核或呼应', '双方共享主导功能，或一方的主导思维落在另一方前两位的能力区里——存在天然的「听懂彼此在说什么」的桥梁。'],
    dual_track: ['双轨并行 · 各有主航道', '双方的主导路径不在彼此前两位内，各自用不同的方式切入世界；理解差异比追求一致更省力。']
  };

  function escHtml(s) {
    return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }

  function fnName(fid) { return FNS[fid] ? FNS[fid].name_zh : fid; }

  /* ── 与 pair_model.analyze 逐条对齐的推导 ───────────────────────────── */
  function compute(aCode, bCode, ctxKey) {
    if (!TYPES[aCode] || !TYPES[bCode] || !CTX_BY_KEY[ctxKey]) { return null; }
    var ta = TYPES[aCode], tb = TYPES[bCode];
    var sa = ta.stack.slice(), sb = tb.stack.slice();

    var axisRows = AXIS_ORDER.map(function (ak) {
      var la = ta.axes[ak], lb = tb.axes[ak];
      return {
        axis: ak, name_zh: data.axis_meta[ak].name_zh, name_en: data.axis_meta[ak].name_en,
        a_letter: la, b_letter: lb, a_label: ta.labels[la] || la, b_label: tb.labels[lb] || lb,
        same: la === lb
      };
    });
    var sameAxes = axisRows.filter(function (r) { return r.same; }).length;

    var matrix = [];
    var sameCount = 0, attitudeCount = 0;
    for (var i = 0; i < 4; i++) {
      var row = [];
      for (var j = 0; j < 4; j++) {
        var fa = sa[i], fb = sb[j], kind, label;
        if (fa === fb) { kind = 'same'; label = '同频'; sameCount++; }
        else if (fa.charAt(0) === fb.charAt(0)) { kind = 'attitude'; label = '同根异向'; attitudeCount++; }
        else { kind = 'distinct'; label = '异质'; }
        row.push({ fa: fa, fb: fb, kind: kind, label: label });
      }
      matrix.push(row);
    }

    var shared = [];
    for (i = 0; i < 4; i++) {
      j = sb.indexOf(sa[i]);
      if (j >= 0) {
        shared.push({ fn: sa[i], name_zh: fnName(sa[i]), ia: i, ib: j, pos_a: POS_SHORT[i], pos_b: POS_SHORT[j] });
      }
    }

    var samePosFlip = [];
    for (i = 0; i < 4; i++) {
      if (sa[i] !== sb[i] && sa[i].charAt(0) === sb[i].charAt(0)) {
        samePosFlip.push({ pos: POS_SHORT[i], fa: sa[i], fb: sb[i] });
      }
    }

    var domLinks = [];
    if (sa[0] === sb[0]) {
      domLinks.push({
        kind: 'same_dom', fn: sa[0],
        text: '双方主导功能都是 ' + sa[0] + '（' + fnName(sa[0]) + '）——接收与处理世界的第一反应相同。'
      });
    } else {
      var jb = sb.slice(0, 2).indexOf(sa[0]);
      if (jb >= 0) {
        domLinks.push({
          kind: 'a_dom_in_b', fn: sa[0], pos_b: jb,
          text: 'A 的主导 ' + sa[0] + '（' + fnName(sa[0]) + '）是 B 的' + POS_SHORT[jb] + '功能——B 能自然理解并使用 A 最在意的思路。'
        });
      }
      var ia = sa.slice(0, 2).indexOf(sb[0]);
      if (ia >= 0) {
        domLinks.push({
          kind: 'b_dom_in_a', fn: sb[0], pos_a: ia,
          text: 'B 的主导 ' + sb[0] + '（' + fnName(sb[0]) + '）是 A 的' + POS_SHORT[ia] + '功能——A 能自然接住 B 看世界的方式。'
        });
      }
    }

    var compLinks = [];
    [['a', 'b', sa, sb], ['b', 'a', sb, sa]].forEach(function (tri) {
      var weakSide = tri[0], strongSide = tri[1], ws = tri[2], os = tri[3];
      var wf = ws[3];
      var pos = os.slice(0, 2).indexOf(wf);
      if (pos >= 0) {
        compLinks.push({
          weak_side: weakSide, strong_side: strongSide, fn: wf, strong_pos: pos,
          text: (weakSide === 'a' ? 'A' : 'B') + ' 的劣势 ' + wf + '（' + fnName(wf) + '，最不熟练的一环）恰好在 ' +
                (strongSide === 'a' ? 'A' : 'B') + ' 的' + POS_SHORT[pos] + '位置。'
        });
      }
    });

    var tertiarySame = sa[2] === sb[2];

    var shapeKey;
    if (aCode === bCode) { shapeKey = 'mirror_self'; }
    else if (sa.slice().sort().join(',') === sb.slice().sort().join(',')) { shapeKey = 'same_pool'; }
    else if (sa[0] === sb[3] && sb[0] === sa[3]) { shapeKey = 'first_last_swap'; }
    else if (domLinks.length) { shapeKey = 'dom_bridge'; }
    else { shapeKey = 'dual_track'; }
    var shapeMeta = SHAPE_META[shapeKey];

    var diffMap = {
      EI: '先约定表达与回应的时间差：一方可以先在讨论中理清思路，另一方有权说「我想一下，晚点回你」；重要话题提前把背景发出来，不把当场沉默当成拒绝或赞同。',
      SN: '把「大图景」和「具体步骤」分两轮说：先对齐这件事为什么值得做、最终要去哪，再列出看得见的例子、时间节点和验收标准，避免一方嫌对方空、另一方嫌对方碎。',
      TF: '反馈分两层给：先点明对方投入的心思或这件事对人的影响，再讨论逻辑漏洞与取舍标准；分歧针对事不对人，把「这个方案有问题」和「你不重视我」分开。',
      JP: '把「必须锁死的事」和「可以临时变的事」分开约定：先写明截止时间、负责人和不可挪动的节点，其余部分允许保留弹性，不用临时变化去否定整体计划。'
    };
    var ctxExtra = {
      relationships: {
        EI: ' 约会或深聊后给内向一方留一点独处回血的时间，不是冷淡。',
        TF: ' 争执当下先问一句「你现在更想让我听你说，还是一起想办法」，往往能少走很多弯路。',
        JP: ' 纪念日、出行预算这类事提前对齐，临时起意的小惊喜留给可协商的部分。',
        SN: ' 把「你从来都不……」换成最近一次具体发生的事和当时的感受。'
      },
      friends: {
        EI: ' 维系友情不必用同样的聊天频率衡量：提前约固定活动比等临时消息更稳。',
        SN: ' 分享日常时一方爱讲具体经历、一方爱聊联想和脑洞，轮流当听众即可。',
        TF: ' 朋友吐槽时先分清对方要共鸣还是要建议，再决定怎么接话。',
        JP: ' 约见面给明确时间和地点，同时允许对方提前一两天微调。'
      },
      work: {
        EI: ' 会议前发议程，会后留书面补充窗口，避免决策只发生在反应快的人嘴里。',
        SN: ' 立项文档同时写「目标与非目标」和「里程碑清单」，评审时对照同一页纸说话。',
        TF: ' 评审方案时把事实依据、风险优先级和人的承受度分开列，不用语气强弱代替论证。',
        JP: ' 用短迭代 + 明确交付边界兼顾确定性：锁死本次验收范围，新想法进下一批清单。'
      },
      careers: {
        EI: ' 选岗位时除了职位名称，也看每天是独立深做为主还是高频跨团队沟通为主。',
        SN: ' 评估职业机会时同时核对「三年后的成长曲线」和「明天上班具体做什么活」。',
        TF: ' 谈职业选择时把薪酬逻辑、成长空间与个人价值感都摆上桌面，不必强迫自己只用一个标准。',
        JP: ' 一方适合先把路径规划清楚，另一方适合先小成本试做再决定，用「试行期 + 复盘日」折中。'
      }
    };

    var tips = [];
    axisRows.forEach(function (r) {
      if (r.same) { return; }
      var ak = r.axis;
      var basis = r.name_zh + '（' + ak + '）不同：A 偏 ' + r.a_letter + ' · ' + r.a_label + '，B 偏 ' + r.b_letter + ' · ' + r.b_label;
      tips.push({ basis: basis, text: diffMap[ak] + ((ctxExtra[ctxKey] || {})[ak] || '') });
    });

    if (sameAxes === 4) {
      tips.push({
        basis: '四个字母倾向全部相同（同向 4 / 4）',
        text: '相似的默认设置让沟通很省力，但最容易掉进的坑是「以为对方不用说也懂」。遇到重要决定，把各自默认的期待讲出来核对一遍。'
      });
    }
    if (compLinks.length) {
      tips.push({
        basis: '优势补位：' + compLinks[0].text,
        text: '分工时可以顺水推舟：让更擅长那一环的人多承担对应环节的主导，另一方负责核对与兜底；但「互补」不是长期单向包办，疲惫时要明说。'
      });
    }
    if (domLinks.length && aCode !== bCode) {
      tips.push({
        basis: '主导互通：双方共享 ' + domLinks[0].fn + ' 的高频使用区',
        text: '遇到意见僵持时，从双方都熟悉、位置靠前的这个功能切入（比如先谈共同认定的目标或事实），比直接争对错更容易找到共同语言。'
      });
    }
    if (shared.length >= 2 && tips.length < 6) {
      var sn = shared.slice(0, 3).map(function (s) { return s.fn + '（' + s.name_zh + '）'; }).join('、');
      var sf = shared.map(function (s) { return s.fn; }).join('、');
      tips.push({
        basis: '阳面共有 ' + shared.length + ' 个功能：' + sf,
        text: '你们共有 ' + sn + ' 这些前四位心理习惯——合作或深聊时从这些双方都自然使用的思维方式切入，磨合成本更低。'
      });
    }
    if (samePosFlip.length) {
      var fl = samePosFlip[0];
      tips.push({
        basis: '同位置内外倾相反：' + fl.pos + '位置 A 为 ' + fl.fa + '、B 为 ' + fl.fb,
        text: '同样处在「' + fl.pos + '」的位置，A 更习惯往内收（' + fl.fa + ' 先在自己心里推演/对照），B 更习惯往外放（' + fl.fb +
              ' 先在外部试探/验证）。一方还在酝酿时另一方已经动手试了，给彼此留出节奏差。'
      });
    }

    var extraPool = [];
    if (shared.length) {
      var s0 = shared[0];
      extraPool.push({
        basis: '首位共有阳面功能：' + s0.fn + '（A 的' + s0.pos_a + ' / B 的' + s0.pos_b + '）',
        text: s0.fn + '（' + s0.name_zh + '）在双方栈里都很靠前，可以直接用它的语言沟通（' + FNS[s0.fn].tagline +
              '）。各自位置靠后的环节（A 的劣势 ' + sa[3] + '、B 的劣势 ' + sb[3] + '）则提前说清谁来补位、怎么提醒。'
      });
    }
    var ctxObj = CTX_BY_KEY[ctxKey];
    extraPool.push({
      basis: '语境落点：' + ctxObj.name_zh + '（存档 ' + ctxObj.name_en + '）',
      text: '把下方存档原文对照里的中文要点当作聊天提纲，各自指出「哪一句最像我、哪一句最不像我」，比按标签互相归类更能校准真实差异。'
    });
    extraPool.push({
      basis: '压力边界：劣势功能 A ' + sa[3] + ' / B ' + sb[3],
      text: '状态好时的优势合作不能外推到高压时刻：双方都累的时候，优先减少临时变更与模糊指令，把分工和下一步动作写短、写具体，等状态恢复再讨论分歧本身。'
    });
    var seenBasis = {};
    tips.forEach(function (t) { seenBasis[t.basis] = true; });
    for (var k = 0; k < extraPool.length && tips.length < 3; k++) {
      if (!seenBasis[extraPool[k].basis]) {
        tips.push(extraPool[k]);
        seenBasis[extraPool[k].basis] = true;
      }
    }

    return {
      a: aCode, b: bCode, ctx: ctxKey,
      same_axes: sameAxes, diff_axes: 4 - sameAxes,
      axis_rows: axisRows,
      stack_a: sa, stack_b: sb,
      matrix: matrix,
      matrix_same_cells: sameCount, matrix_attitude_cells: attitudeCount,
      shared: shared, shared_count: shared.length,
      same_pos_flip: samePosFlip,
      dom_links: domLinks, comp_links: compLinks,
      tertiary_same: tertiarySame,
      shape: { key: shapeKey, label: shapeMeta[0], desc: shapeMeta[1] },
      tips: tips.slice(0, 7),
      ex_a: ta.ctx[ctxKey], ex_b: tb.ctx[ctxKey],
      summary_a: ta.summary_zh, summary_b: tb.summary_zh
    };
  }

  /* 纯函数参考接口：方便在控制台或自动化测试里核对 Python/JS 一致性 */
  window.__pairCompute = compute;

  /* ── 渲染（标签结构与 pair_model.py 完全一致）──────────────────────── */
  function fnBadge(fid, posLabel) {
    var f = FNS[fid];
    var inner = (posLabel ? '<i>' + escHtml(posLabel) + '</i>' : '') +
      '<b>' + escHtml(fid) + '</b><em>' + escHtml(f.name_zh) + '</em>';
    return '<a class="rs-item p-fn-badge" style="--fn-color: var(' + f.color_token + ')" href="functions.html#fn-' +
      escHtml(f.slug) + '">' + inner + '</a>';
  }

  function renderRelView(r) {
    var ta = TYPES[r.a], tb = TYPES[r.b];
    var ctxObj = CTX_BY_KEY[r.ctx];

    var axisHtml = r.axis_rows.map(function (row) {
      return '<div class="p-axis-row' + (row.same ? ' is-same' : ' is-diff') + '">' +
        '<div class="p-axis-pole"><b>' + escHtml(row.a_letter) + '</b><span>' + escHtml(row.a_label) + '</span></div>' +
        '<div class="p-axis-mid"><span class="p-axis-tag">' + (row.same ? '同向' : '不同') + '</span>' +
        '<em>' + escHtml(row.name_zh) + '</em></div>' +
        '<div class="p-axis-pole is-right"><b>' + escHtml(row.b_letter) + '</b><span>' + escHtml(row.b_label) + '</span></div></div>';
    }).join('');

    var stackA = r.stack_a.map(function (fid, i) { return fnBadge(fid, POS_SHORT[i]); }).join('');
    var stackB = r.stack_b.map(function (fid, i) { return fnBadge(fid, POS_SHORT[i]); }).join('');

    var headCells = '';
    for (var j = 0; j < 4; j++) {
      headCells += '<th scope="col"><span>' + escHtml(POS_SHORT[j]) + '</span><b>' + escHtml(r.stack_b[j]) + '</b></th>';
    }
    var bodyRows = '';
    for (var i = 0; i < 4; i++) {
      var cells = '';
      for (j = 0; j < 4; j++) {
        var c = r.matrix[i][j];
        var title = c.label + '：A ' + POS_SHORT[i] + ' ' + c.fa + ' ／ B ' + POS_SHORT[j] + ' ' + c.fb;
        cells += '<td data-kind="' + c.kind + '" title="' + escHtml(title) + '"><span class="p-mk">' + escHtml(c.label) + '</span></td>';
      }
      bodyRows += '<tr><th scope="row"><span>' + escHtml(POS_SHORT[i]) + '</span><b>' + escHtml(r.stack_a[i]) + '</b></th>' + cells + '</tr>';
    }

    var linksA = r.dom_links.map(function (x) { return '<li>' + escHtml(x.text) + '</li>'; });
    var linksB = r.comp_links.map(function (x) { return '<li>' + escHtml(x.text) + '</li>'; });
    if (r.tertiary_same && r.a !== r.b) {
      linksB.push('<li>双方第三功能同为 ' + escHtml(r.stack_a[2]) + '（' + escHtml(fnName(r.stack_a[2])) + '）——放松与安全感场景里有共同的乐趣语言。</li>');
    }
    var groups = [linksA, linksB].filter(function (g) { return g.length > 0; });
    var linksHtml = groups.length
      ? groups.map(function (g) { return '<ul class="p-link-list">' + g.join('') + '</ul>'; }).join('')
      : '<p class="p-muted">这组配对的阳面前四位没有直接的主导互通或劣势-优势补位关系，属于各自走各自主航道的组合。</p>';

    var tipsHtml = r.tips.map(function (t) {
      return '<li class="p-tip"><div class="p-tip-basis"><span>触发依据</span>' + escHtml(t.basis) + '</div><p>' + escHtml(t.text) + '</p></li>';
    }).join('');

    function quoteCard(ex, t, href, sideName) {
      var qhtml = '';
      if (ex.quote) {
        var by = ex.quote.by ? '<footer>—— ' + escHtml(ex.quote.by) + '</footer>' : '';
        qhtml = '<blockquote class="p-quote">' + escHtml(ex.quote.text) + by + '</blockquote>';
      }
      var en = ex.en_open
        ? '<details class="p-en-details"><summary>英文存档首段原文</summary><p lang="en">' + escHtml(ex.en_open) + '</p></details>'
        : '';
      return '<article class="p-quote-card card" style="--card-accent: var(--type-' + t.slug + ')">' +
        '<div class="p-quote-head"><span class="p-side-tag">' + escHtml(sideName) + '</span>' +
        '<a class="p-code-link" href="type/' + t.slug + '.html">' + escHtml(t.code) + ' · ' + escHtml(t.name_zh) + '</a></div>' +
        '<h3>' + escHtml(ex.title_zh) + '<span class="en">' + escHtml(ex.title_en) + '</span></h3>' +
        '<p class="p-lead-zh">' + escHtml(ex.lead_zh) + '</p>' +
        qhtml + en +
        '<div class="p-quote-foot"><span class="p-src">来源：' + escHtml(ex.source_file) + '（中文要点为本项目译文）</span>' +
        '<a class="p-more-link" href="' + href + '">读完整「' + escHtml(ex.title_zh) + '」板块 →</a></div></article>';
    }

    var relA = 'type/' + ta.slug + '.html#s-' + r.ctx;
    var relB = 'type/' + tb.slug + '.html#s-' + r.ctx;

    return '<div class="p-rel-view" data-view="rel">' +
      '<section class="p-verdict card" data-tilt style="--card-accent: var(--type-' + ta.slug + ')">' +
        '<div class="p-verdict-top"><span class="p-shape-badge">结构形态 · 非打分</span>' +
        '<span class="p-count-line">四字母同向 ' + r.same_axes + ' / 分歧 ' + r.diff_axes + ' · 阳面共有功能 ' + r.shared_count +
        ' 个 · 主导互通 ' + r.dom_links.length + ' 条 · 优势补位 ' + r.comp_links.length + ' 组</span></div>' +
        '<h2 class="p-shape-title">' + escHtml(r.shape.label) + '</h2>' +
        '<p class="p-shape-desc">' + escHtml(r.shape.desc) + '</p></section>' +

      '<div class="p-two-col">' +
        '<section class="card p-panel"><div class="p-panel-head"><h3>四字母倾向对照</h3>' +
        '<span class="p-panel-sub">同向 ' + r.same_axes + ' / 4</span></div>' +
        '<div class="p-axis-list">' + axisHtml + '</div></section>' +

        '<section class="card p-panel"><div class="p-panel-head"><h3>阳面功能栈并排</h3>' +
        '<span class="p-panel-sub">主导 → 辅助 → 第三 → 劣势</span></div>' +
        '<div class="p-stack-line"><div class="p-stack-who">' + escHtml(r.a) + '</div><div class="p-stack-items">' + stackA + '</div></div>' +
        '<p class="p-stack-summary">' + escHtml(r.summary_a) + '</p>' +
        '<div class="p-stack-line"><div class="p-stack-who is-b">' + escHtml(r.b) + '</div><div class="p-stack-items">' + stackB + '</div></div>' +
        '<p class="p-stack-summary">' + escHtml(r.summary_b) + '</p>' +
        linksHtml + '</section>' +
      '</div>' +

      '<section class="card p-panel p-matrix-panel">' +
        '<div class="p-panel-head"><h3>阳面 4×4 功能交叉矩阵</h3>' +
        '<span class="p-panel-sub">同频 = 同一功能同一态度 · 同根异向 = 同一心理过程内外倾相反 · 异质 = 不同心理过程</span></div>' +
        '<div class="p-matrix-grid"><div class="p-matrix-side">A：' + escHtml(r.a) + '（行）</div>' +
        '<div class="table-scroll"><table class="p-matrix"><thead><tr><th scope="col"><span>B ↓</span></th>' + headCells + '</tr></thead>' +
        '<tbody>' + bodyRows + '</tbody></table></div><div class="p-matrix-legend">' +
        '<span><i data-kind="same"></i>同频</span><span><i data-kind="attitude"></i>同根异向</span>' +
        '<span><i data-kind="distinct"></i>异质</span></div></div></section>' +

      '<section class="p-section-block"><div class="section-head"><h2>沟通与相处提示</h2>' +
      '<p class="p-head-note">语境：' + escHtml(ctxObj.name_zh) + ' · 每条提示都标明由哪条字母差异或功能栈关系触发，可按实际相处核对，不是固定结论</p></div>' +
      '<ol class="p-tips-list">' + tipsHtml + '</ol></section>' +

      '<section class="p-section-block">' +
        '<div class="section-head"><h2>存档原文怎么说「' + escHtml(ctxObj.name_zh) + '」</h2>' +
        '<p class="p-head-note">中文要点为本项目译文，英文引文逐字取自 16personalities 存档；点击卡片底部链接进入该型完整板块</p></div>' +
        '<div class="p-two-col p-quote-grid">' +
        quoteCard(r.ex_a, ta, relA, 'A 方视角') +
        quoteCard(r.ex_b, tb, relB, 'B 方视角') +
        '</div></section></div>';
  }

  function renderCompareView(aCode, bCode) {
    var ta = TYPES[aCode], tb = TYPES[bCode];
    var ia = ta.intro || [], ib = tb.intro || [];
    var n = Math.max(ia.length, ib.length);
    var introRows = '';
    function cellHtml(s) {
      var paras = s.paras.map(function (p) { return '<p>' + escHtml(p) + '</p>'; }).join('');
      var quotes = s.quotes.map(function (q) {
        var f = q.by ? '<footer>—— ' + escHtml(q.by) + '</footer>' : '';
        return '<blockquote class="p-mini-quote">' + escHtml(q.text) + f + '</blockquote>';
      }).join('');
      return '<div class="p-cmp-item"><h4>' + escHtml(s.heading) + '</h4>' + quotes + paras + '</div>';
    }
    for (var i = 0; i < n; i++) {
      var left = i < ia.length ? cellHtml(ia[i]) : '<div class="p-cmp-item is-empty"></div>';
      var right = i < ib.length ? cellHtml(ib[i]) : '<div class="p-cmp-item is-empty"></div>';
      introRows += '<div class="p-cmp-row">' + left + right + '</div>';
    }

    var leadRows = data.sections.map(function (sk) {
      return '<div class="p-lead-row"><div class="p-lead-sec">' + escHtml(sk.title_zh) + '</div>' +
        '<div class="p-lead-cell"><p>' + escHtml(ta.leads[sk.key] || '') + '</p>' +
        '<a href="type/' + ta.slug + '.html#s-' + escHtml(sk.key) + '">去 ' + escHtml(aCode) + ' 读全文 →</a></div>' +
        '<div class="p-lead-cell"><p>' + escHtml(tb.leads[sk.key] || '') + '</p>' +
        '<a href="type/' + tb.slug + '.html#s-' + escHtml(sk.key) + '">去 ' + escHtml(bCode) + ' 读全文 →</a></div></div>';
    }).join('');

    return '<div class="p-compare-view" data-view="compare">' +
      '<section class="card p-panel">' +
        '<div class="p-panel-head"><h3>中文导读原文 · 逐段并排</h3>' +
        '<span class="p-panel-sub">左：' + escHtml(aCode) + ' ' + escHtml(ta.name_zh) + ' ｜ 右：' + escHtml(bCode) + ' ' + escHtml(tb.name_zh) + '（存档中文站原文）</span></div>' +
        '<div class="p-cmp-cols-head"><span>左 · ' + escHtml(aCode) + '</span><span>右 · ' + escHtml(bCode) + '</span></div>' +
        '<div class="p-cmp-list">' + introRows + '</div></section>' +
      '<section class="card p-panel" style="margin-top:var(--ds-space-5)">' +
        '<div class="p-panel-head"><h3>8 个板块中文要点并排</h3>' +
        '<span class="p-panel-sub">本项目译文 · 每栏附对应完整板块跳转</span></div>' +
        '<div class="p-lead-table">' + leadRows + '</div></section></div>';
  }

  /* ── 状态、UI 同步与事件 ───────────────────────────────────────────── */
  var state = { a: data.default.a, b: data.default.b, ctx: data.default.ctx, mode: 'rel' };
  var viewEl = document.getElementById('pair-view');
  var noteEl = document.getElementById('pair-note');

  function parseHash() {
    var raw = location.hash.replace(/^#/, '');
    if (!raw) { return false; }
    var params = new URLSearchParams(raw);
    var a = (params.get('a') || '').toUpperCase();
    var b = (params.get('b') || '').toUpperCase();
    var ctx = params.get('ctx') || '';
    var changed = false;
    if (TYPES[a] && a !== state.a) { state.a = a; changed = true; }
    if (TYPES[b] && b !== state.b) { state.b = b; changed = true; }
    if (CTX_BY_KEY[ctx] && ctx !== state.ctx) { state.ctx = ctx; changed = true; }
    return changed;
  }

  function syncHash() {
    var h = '#a=' + encodeURIComponent(state.a) + '&b=' + encodeURIComponent(state.b) + '&ctx=' + encodeURIComponent(state.ctx);
    if (location.hash !== h && window.history && history.replaceState) {
      try { history.replaceState(null, '', h); } catch (e) { /* 忽略 file:// 受限环境 */ }
    }
  }

  function setNote(msg) {
    if (!noteEl) { return; }
    noteEl.textContent = msg;
    noteEl.classList.add('is-live');
    window.clearTimeout(noteEl._t);
    noteEl._t = window.setTimeout(function () { noteEl.classList.remove('is-live'); }, 3600);
  }

  function stackMiniHtml(code) {
    var t = TYPES[code];
    return t.stack.map(function (fid, i) {
      return '<span class="pm-item" style="--fn-color: var(' + FNS[fid].color_token + ')">' +
        '<i>' + escHtml(POS_SHORT[i]) + '</i><b>' + escHtml(fid) + '</b></span>';
    }).join('<span class="pm-sep" aria-hidden="true">·</span>');
  }

  function renderPickerSummary() {
    ['a', 'b'].forEach(function (side) {
      var code = state[side];
      var t = TYPES[code];
      var card = document.getElementById('pair-card-' + side);
      if (card) { card.style.setProperty('--card-accent', 'var(--type-' + t.slug + ')'); }
      var codeEl = document.getElementById('pa-code-' + side);
      if (codeEl) { codeEl.textContent = t.code; }
      var nameEl = document.getElementById('pa-name-' + side);
      if (nameEl) { nameEl.textContent = t.name_zh + ' · ' + t.nickname_en; }
      var tagEl = document.getElementById('pa-tag-' + side);
      if (tagEl) { tagEl.textContent = t.tagline; }
      var roleEl = document.getElementById('pa-role-' + side);
      if (roleEl) { roleEl.textContent = t.role_name_zh; }
      var stEl = document.getElementById('pa-stack-' + side);
      if (stEl) { stEl.innerHTML = stackMiniHtml(code); }
      var linkEl = document.getElementById('pa-link-' + side);
      if (linkEl) { linkEl.setAttribute('href', 'type/' + t.slug + '.html'); }
    });
  }

  function renderChipRows() {
    var rowA = document.getElementById('pair-row-a');
    var rowB = document.getElementById('pair-row-b');
    if (rowA) {
      Array.prototype.forEach.call(rowA.querySelectorAll('[data-pick]'), function (b) {
        var on = b.getAttribute('data-pick') === state.a;
        b.classList.toggle('is-active', on);
        b.setAttribute('aria-pressed', on ? 'true' : 'false');
      });
    }
    if (rowB) {
      Array.prototype.forEach.call(rowB.querySelectorAll('[data-pick]'), function (b) {
        var on = b.getAttribute('data-pick') === state.b;
        b.classList.toggle('is-active', on);
        b.setAttribute('aria-pressed', on ? 'true' : 'false');
      });
    }
    Array.prototype.forEach.call(document.querySelectorAll('[data-ctx]'), function (b) {
      var on = b.getAttribute('data-ctx') === state.ctx;
      b.classList.toggle('is-active', on);
      b.setAttribute('aria-pressed', on ? 'true' : 'false');
    });
    Array.prototype.forEach.call(document.querySelectorAll('[data-pmode]'), function (b) {
      var on = b.getAttribute('data-pmode') === state.mode;
      b.classList.toggle('is-active', on);
      b.setAttribute('aria-pressed', on ? 'true' : 'false');
    });
    var descEl = document.getElementById('pair-ctx-desc');
    if (descEl) { descEl.textContent = CTX_BY_KEY[state.ctx].intro; }
  }

  function bindRenderedTilt() {
    if (typeof window.__siteBindTilt === 'function' && viewEl) {
      window.__siteBindTilt(viewEl);
    }
  }

  function renderAll(pushHash) {
    renderPickerSummary();
    renderChipRows();
    if (viewEl) {
      if (state.mode === 'rel') {
        viewEl.innerHTML = renderRelView(compute(state.a, state.b, state.ctx));
      } else {
        viewEl.innerHTML = renderCompareView(state.a, state.b);
      }
      bindRenderedTilt();
    }
    renderFavUI();
    if (pushHash !== false) { syncHash(); }
  }

  /* ── 收藏配对（localStorage）───────────────────────────────────────── */
  function lsRead() {
    try {
      var v = JSON.parse(localStorage.getItem(FAV_KEY) || '[]');
      return Object.prototype.toString.call(v) === '[object Array]' ? v.filter(function (x) {
        return x && TYPES[x.a] && TYPES[x.b] && CTX_BY_KEY[x.ctx];
      }) : [];
    } catch (e) { return []; }
  }

  function lsWrite(list) {
    try { localStorage.setItem(FAV_KEY, JSON.stringify(list)); return true; }
    catch (e) { return false; }
  }

  function favIndex(list) {
    for (var i = 0; i < list.length; i++) {
      if (list[i].a === state.a && list[i].b === state.b && list[i].ctx === state.ctx) { return i; }
    }
    return -1;
  }

  function renderFavUI() {
    var list = lsRead();
    var btn = document.getElementById('btn-pair-fav');
    var idx = favIndex(list);
    if (btn) {
      btn.textContent = idx >= 0 ? '★ 已收藏（点击取消）' : '☆ 收藏这组配对';
      btn.classList.toggle('is-faved', idx >= 0);
      btn.setAttribute('aria-pressed', idx >= 0 ? 'true' : 'false');
    }
    var box = document.getElementById('pair-favs');
    if (!box) { return; }
    if (!list.length) {
      box.hidden = true;
      box.innerHTML = '';
      return;
    }
    box.hidden = false;
    box.innerHTML = '<div class="pair-favs-head"><span>已收藏的组合（只存本机，可在「档案室」备份导出）</span>' +
      '<a href="archive.html">去档案室管理 →</a></div><div class="pair-favs-list">' +
      list.map(function (it, i) {
        var on = it.a === state.a && it.b === state.b && it.ctx === state.ctx;
        var ctxObj = CTX_BY_KEY[it.ctx];
        return '<div class="pair-fav-chip' + (on ? ' is-current' : '') + '">' +
          '<button type="button" class="pair-fav-open" data-fi="' + i + '">' +
          '<b>' + escHtml(it.a) + '</b><span>×</span><b>' + escHtml(it.b) + '</b><em>' + escHtml(ctxObj.short) + '</em></button>' +
          '<button type="button" class="pair-fav-del" data-fd="' + i + '" aria-label="删除这组收藏">×</button></div>';
      }).join('') + '</div>';
    Array.prototype.forEach.call(box.querySelectorAll('[data-fi]'), function (b) {
      b.addEventListener('click', function () {
        var it = lsRead()[parseInt(b.getAttribute('data-fi'), 10)];
        if (!it) { return; }
        state.a = it.a; state.b = it.b; state.ctx = it.ctx; state.mode = 'rel';
        renderAll(true);
      });
    });
    Array.prototype.forEach.call(box.querySelectorAll('[data-fd]'), function (b) {
      b.addEventListener('click', function () {
        var next = lsRead();
        next.splice(parseInt(b.getAttribute('data-fd'), 10), 1);
        lsWrite(next);
        renderFavUI();
      });
    });
  }

  /* ── 控件绑定 ──────────────────────────────────────────────────────── */
  var rowA = document.getElementById('pair-row-a');
  var rowB = document.getElementById('pair-row-b');
  [['pair-row-a', 'a'], ['pair-row-b', 'b']].forEach(function (pair) {
    var row = document.getElementById(pair[0]);
    if (!row) { return; }
    Array.prototype.forEach.call(row.querySelectorAll('[data-pick]'), function (btn) {
      btn.addEventListener('click', function () {
        state[pair[1]] = btn.getAttribute('data-pick');
        renderAll(true);
      });
    });
  });

  Array.prototype.forEach.call(document.querySelectorAll('[data-ctx]'), function (btn) {
    btn.addEventListener('click', function () {
      state.ctx = btn.getAttribute('data-ctx');
      renderAll(true);
    });
  });

  Array.prototype.forEach.call(document.querySelectorAll('[data-pmode]'), function (btn) {
    btn.addEventListener('click', function () {
      state.mode = btn.getAttribute('data-pmode');
      renderAll(true);
    });
  });

  var swapBtn = document.getElementById('btn-pair-swap');
  if (swapBtn) {
    swapBtn.addEventListener('click', function () {
      var tmp = state.a; state.a = state.b; state.b = tmp;
      renderAll(true);
      setNote('已交换 A / B 位置：结构计数不变，视角与原文顺序已互换。');
    });
  }

  var randBtn = document.getElementById('btn-pair-random');
  if (randBtn) {
    randBtn.addEventListener('click', function () {
      var pool = data.order;
      var a = pool[Math.floor(Math.random() * pool.length)];
      var b = pool[Math.floor(Math.random() * pool.length)];
      state.a = a; state.b = b;
      renderAll(true);
    });
  }

  document.addEventListener('click', function (e) {
    var t = e.target && e.target.closest ? e.target.closest('[data-preset]') : null;
    if (!t) { return; }
    var parts = (t.getAttribute('data-preset') || '').split(',');
    if (parts.length !== 3 || !TYPES[parts[0]] || !TYPES[parts[1]] || !CTX_BY_KEY[parts[2]]) { return; }
    state.a = parts[0]; state.b = parts[1]; state.ctx = parts[2]; state.mode = 'rel';
    renderAll(true);
  });

  var favBtn = document.getElementById('btn-pair-fav');
  if (favBtn) {
    favBtn.addEventListener('click', function () {
      var list = lsRead();
      var idx = favIndex(list);
      if (idx >= 0) {
        list.splice(idx, 1);
        lsWrite(list);
        setNote('已取消收藏这组配对。');
      } else {
        list.unshift({ a: state.a, b: state.b, ctx: state.ctx, ts: Date.now() });
        if (lsWrite(list.slice(0, 30))) {
          setNote('已收藏到本机（最多保留 30 组），可同步到档案室导出备份。');
        } else {
          setNote('当前浏览器不允许本地存储，收藏未保存。');
        }
      }
      renderFavUI();
    });
  }

  /* 复制分享链接：Clipboard API 优先，降级用隐藏 textarea */
  function copyText(text) {
    if (navigator.clipboard && navigator.clipboard.writeText && window.isSecureContext) {
      return navigator.clipboard.writeText(text).then(function () { return true; }).catch(function () { return copyFallback(text); });
    }
    return Promise.resolve(copyFallback(text));
  }

  function copyFallback(text) {
    var ta = document.createElement('textarea');
    ta.value = text;
    ta.style.position = 'fixed';
    ta.style.opacity = '0';
    document.body.appendChild(ta);
    ta.select();
    var ok = false;
    try { ok = document.execCommand('copy'); } catch (e) { ok = false; }
    if (ta.parentNode) { ta.parentNode.removeChild(ta); }
    return ok;
  }

  var shareBtn = document.getElementById('btn-pair-share');
  if (shareBtn) {
    shareBtn.addEventListener('click', function () {
      syncHash();
      copyText(location.href).then(function (ok) {
        setNote(ok ? '配对链接已复制，发给别人打开就是当前这组类型与语境。' : '复制受限，请直接复制浏览器地址栏里的链接。');
      });
    });
  }

  /* ── 导出：自包含可打印 HTML 报告 ───────────────────────────────────── */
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

  function nowStamp() {
    var d = new Date();
    function p(n) { return String(n).padStart(2, '0'); }
    return d.getFullYear() + '-' + p(d.getMonth() + 1) + '-' + p(d.getDate()) + ' ' + p(d.getHours()) + ':' + p(d.getMinutes());
  }

  function buildReportHtml(r) {
    var ta = TYPES[r.a], tb = TYPES[r.b], ctxObj = CTX_BY_KEY[r.ctx];
    var axisTr = r.axis_rows.map(function (row) {
      return '<tr><td>' + escHtml(row.name_zh) + '</td><td><b>' + escHtml(row.a_letter) + '</b> ' + escHtml(row.a_label) + '</td>' +
        '<td><b>' + escHtml(row.b_letter) + '</b> ' + escHtml(row.b_label) + '</td><td>' + (row.same ? '同向' : '不同') + '</td></tr>';
    }).join('');
    function stackRows(stack) {
      return stack.map(function (fid, i) {
        return '<tr><td>' + escHtml(POS_SHORT[i]) + '</td><td><b>' + escHtml(fid) + '</b></td><td>' + escHtml(fnName(fid)) +
          '</td><td>' + escHtml(FNS[fid].tagline) + '</td></tr>';
      }).join('');
    }
    var tipsLi = r.tips.map(function (t) {
      return '<li><div class="basis">触发依据：' + escHtml(t.basis) + '</div><p>' + escHtml(t.text) + '</p></li>';
    }).join('');
    function linkList(arr) {
      return arr.length ? '<ul>' + arr.map(function (x) { return '<li>' + escHtml(x.text) + '</li>'; }).join('') + '</ul>' : '<p class="muted">无直接的主导互通或优势补位条目。</p>';
    }
    function exBlock(ex, t) {
      var q = ex.quote ? '<blockquote>' + escHtml(ex.quote.text) +
        (ex.quote.by ? '<footer>—— ' + escHtml(ex.quote.by) + '</footer>' : '') + '</blockquote>' : '';
      return '<div class="ex"><h3>' + escHtml(t.code) + ' · ' + escHtml(t.name_zh) + ' ｜ ' + escHtml(ex.title_zh) + '</h3>' +
        '<p class="lead">' + escHtml(ex.lead_zh) + '</p>' + q +
        '<p class="src">英文引文与出处：' + escHtml(ex.source_file) + '（中文要点为本项目译文）</p></div>';
    }
    var leadTr = data.sections.map(function (sk) {
      return '<tr><th>' + escHtml(sk.title_zh) + '</th><td>' + escHtml(ta.leads[sk.key] || '') + '</td><td>' + escHtml(tb.leads[sk.key] || '') + '</td></tr>';
    }).join('');

    var htmlDoc = '<!DOCTYPE html>\n<html lang="zh-CN">\n<head>\n<meta charset="utf-8">\n' +
      '<meta name="viewport" content="width=device-width, initial-scale=1">\n' +
      '<title>' + escHtml(r.a) + ' × ' + escHtml(r.b) + ' · 配对实验室报告</title>\n' +
      '<style>\n:root{color-scheme:light}\n*{box-sizing:border-box}\n' +
      'body{margin:0;padding:40px 18px;background:#f4f5f8;color:#181b22;font-family:"Microsoft YaHei","PingFang SC","Noto Sans SC",sans-serif;line-height:1.75}\n' +
      '.sheet{max-width:840px;margin:0 auto;background:#fff;border:1px solid #e5e8ef;border-radius:16px;padding:44px 48px}\n' +
      '.top{display:flex;justify-content:space-between;gap:12px;border-bottom:1px solid #eceef3;padding-bottom:14px;font-size:13px;color:#6b7280}\n' +
      '.codes{font-size:56px;font-weight:700;letter-spacing:-.02em;margin:24px 0 4px}\n' +
      '.names{margin:0 0 20px;color:#4b5262;font-size:16px}\n' +
      '.shape{padding:18px 20px;border-radius:12px;background:#f6f4ff;border-left:4px solid #6d4aff;margin:20px 0 28px}\n' +
      '.shape h2{margin:0 0 6px;font-size:21px}.shape p{margin:0;color:#444a58}\n' +
      '.meta-line{font-size:13px;color:#5b6272;margin:10px 0 0}\n' +
      'h2.sec{margin:34px 0 10px;font-size:13px;letter-spacing:.14em;color:#7b8190;text-transform:uppercase}\n' +
      'table{width:100%;border-collapse:collapse;font-size:14px;margin-bottom:8px}\n' +
      'th,td{border-bottom:1px solid #eceef3;padding:9px 8px;text-align:left;vertical-align:top}\n' +
      'th{color:#6b7280;font-weight:600;background:#fafbfc}\n' +
      'ul{padding-left:20px;margin:8px 0;font-size:14px}li{margin-bottom:6px}\n' +
      'ol.tips{list-style:none;padding:0;margin:0}ol.tips li{border:1px solid #eceef3;border-radius:10px;padding:12px 16px;margin-bottom:10px;break-inside:avoid}\n' +
      'ol.tips .basis{font-size:12px;color:#6d4aff;font-weight:600}ol.tips p{margin:4px 0 0;font-size:14px}\n' +
      '.ex{margin-bottom:16px;padding:16px 18px;border:1px solid #eceef3;border-radius:12px;break-inside:avoid}\n' +
      '.ex h3{margin:0 0 8px;font-size:15px}.ex .lead{margin:0 0 8px;font-size:14px}\n' +
      'blockquote{margin:8px 0;padding:8px 14px;border-left:3px solid #c4b5fd;background:#faf9ff;font-size:13px;color:#374151}\n' +
      'blockquote footer{font-size:12px;color:#6b7280;margin-top:4px}.src,.muted{font-size:12px;color:#8a909e}\n' +
      '.foot{margin-top:34px;padding-top:16px;border-top:1px solid #eceef3;font-size:12px;color:#8a909e}\n' +
      '@media print{body{padding:0;background:#fff}.sheet{border:0;padding:0;border-radius:0}h2.sec{break-after:avoid}tr{break-inside:avoid}}\n' +
      '@media (max-width:640px){.sheet{padding:26px 20px}.codes{font-size:40px}}\n' +
      '</style>\n</head>\n<body>\n<div class="sheet">\n' +
      '<div class="top"><span><b>WKX2\'s MBTI · 配对实验室</b></span><span>' + escHtml(ctxObj.name_zh) + '语境 · ' + nowStamp() + '</span></div>' +
      '<div class="codes">' + escHtml(r.a) + ' <span style="color:#9ca3af;font-weight:400">×</span> ' + escHtml(r.b) + '</div>' +
      '<p class="names">' + escHtml(ta.name_zh) + '（' + escHtml(ta.role_name_zh) + '） 与 ' + escHtml(tb.name_zh) + '（' + escHtml(tb.role_name_zh) + '）</p>' +
      '<div class="shape"><h2>' + escHtml(r.shape.label) + '</h2><p>' + escHtml(r.shape.desc) + '</p>' +
      '<p class="meta-line">四字母同向 ' + r.same_axes + ' / 分歧 ' + r.diff_axes + ' · 阳面共有功能 ' + r.shared_count + ' 个 · 主导互通 ' + r.dom_links.length +
      ' 条 · 优势补位 ' + r.comp_links.length + ' 组（可核对计数，不是配对成功率）</p></div>' +
      '<h2 class="sec">四字母倾向对照</h2><table><thead><tr><th>维度</th><th>A · ' + escHtml(r.a) + '</th><th>B · ' + escHtml(r.b) + '</th><th>关系</th></tr></thead><tbody>' + axisTr + '</tbody></table>' +
      '<h2 class="sec">A 方阳面功能栈（由四字母推导）</h2><table><thead><tr><th>位置</th><th>代码</th><th>名称</th><th>一句话</th></tr></thead><tbody>' + stackRows(r.stack_a) + '</tbody></table>' +
      '<p class="muted">' + escHtml(r.summary_a) + '</p>' +
      '<h2 class="sec">B 方阳面功能栈（由四字母推导）</h2><table><thead><tr><th>位置</th><th>代码</th><th>名称</th><th>一句话</th></tr></thead><tbody>' + stackRows(r.stack_b) + '</tbody></table>' +
      '<p class="muted">' + escHtml(r.summary_b) + '</p>' +
      '<h2 class="sec">主导互通</h2>' + linkList(r.dom_links) +
      '<h2 class="sec">优势补位</h2>' + linkList(r.comp_links) +
      '<h2 class="sec">沟通与相处提示（每条附触发依据）</h2><ol class="tips">' + tipsLi + '</ol>' +
      '<h2 class="sec">存档原文要点与引文（' + escHtml(ctxObj.name_zh) + '）</h2>' + exBlock(r.ex_a, ta) + exBlock(r.ex_b, tb) +
      '<h2 class="sec">8 个板块中文要点并排</h2><table><thead><tr><th>板块</th><th>' + escHtml(r.a) + '</th><th>' + escHtml(r.b) + '</th></tr></thead><tbody>' + leadTr + '</tbody></table>' +
      '<div class="foot"><p>本报告由 WKX2\'s MBTI 在本地浏览器生成，未上传任何数据。结构结论由四字母与通行阳面功能栈（Grant/Brownsword 排法）确定性推导，不构成心理诊断、婚恋建议或招聘依据。</p>' +
      '<p>类型描述与英文引文 © 16Personalities（NERIS Analytics Limited），本站为非官方衍生作品；中文要点为本项目译文。</p></div>' +
      '</div>\n</body>\n</html>\n';
    return { html: htmlDoc, filename: '配对报告-' + r.a + '-x-' + r.b + '-' + r.ctx + '.html' };
  }

  /* ── 导出：1080×1350 PNG 配对卡片 ───────────────────────────────────── */
  function cssVar(name) {
    return (window.getComputedStyle(document.documentElement).getPropertyValue(name) || '').trim();
  }
  /* 卡片固定深底，类型色需提亮到柔和浅色调（亮/暗主题导出都保证高对比） */
  function mixWhite(hex, ratio) {
    var m = String(hex || '').trim().replace('#', '');
    if (m.length === 3) { m = m[0] + m[0] + m[1] + m[1] + m[2] + m[2]; }
    if (m.length !== 6 || /[^0-9a-fA-F]/.test(m)) { return 'rgb(193,173,202)'; }
    var n = parseInt(m, 16);
    var r = Math.round(((n >> 16) & 255) + (255 - ((n >> 16) & 255)) * ratio);
    var g = Math.round(((n >> 8) & 255) + (255 - ((n >> 8) & 255)) * ratio);
    var b = Math.round((n & 255) + (255 - (n & 255)) * ratio);
    return 'rgb(' + r + ',' + g + ',' + b + ')';
  }
  function roundRect(ctx, x, y, w, h, r) {
    var rr = Math.min(r, h / 2, w / 2);
    ctx.beginPath();
    ctx.moveTo(x + rr, y); ctx.arcTo(x + w, y, x + w, y + h, rr);
    ctx.arcTo(x + w, y + h, x, y + h, rr); ctx.arcTo(x, y + h, x, y, rr);
    ctx.arcTo(x, y, x + w, y, rr); ctx.closePath();
  }
  function wrapText(ctx, text, x, y, maxW, lineH, maxLines) {
    var NO_START = '，。、；：？！）】》」』,.!?;:%';
    var line = '', lines = [];
    for (var i = 0; i < text.length; i++) {
      var test = line + text[i];
      if (line && ctx.measureText(test).width > maxW) {
        if (NO_START.indexOf(text[i]) >= 0 && line.length > 1) {
          lines.push(line.slice(0, -1));
          line = line.charAt(line.length - 1) + text[i];
        } else {
          lines.push(line); line = text[i];
        }
      } else { line = test; }
    }
    if (line) { lines.push(line); }
    if (maxLines && lines.length > maxLines) {
      var rest = lines.slice(maxLines - 1).join('');
      lines = lines.slice(0, maxLines);
      var base = rest.replace(/[，。、；：\s]+$/g, '');
      while (base.length > 1 && ctx.measureText(base + '…').width > maxW) { base = base.slice(0, -1); }
      lines[maxLines - 1] = base.replace(/[，、；：]+$/g, '') + '…';
    }
    lines.forEach(function (l, i) { ctx.fillText(l, x, y + i * lineH); });
    return lines.length;
  }

  function drawPairCard(r) {
    var W = 1080, H = 1350, PAD = 76;
    var canvas = document.createElement('canvas');
    canvas.width = W * 2; canvas.height = H * 2;
    var ctx = canvas.getContext('2d');
    ctx.scale(2, 2);
    var F_D = '"Host Grotesk","DM Sans","Microsoft YaHei","PingFang SC",sans-serif';
    var F_B = '"DM Sans","Microsoft YaHei","PingFang SC","Noto Sans SC",sans-serif';
    var F_M = '"Fragment Mono",ui-monospace,monospace';

    var bg = ctx.createLinearGradient(0, 0, 0, H);
    bg.addColorStop(0, '#0b1326'); bg.addColorStop(0.55, '#0a0d16'); bg.addColorStop(1, '#121026');
    ctx.fillStyle = bg; ctx.fillRect(0, 0, W, H);

    var g1 = ctx.createRadialGradient(220, 150, 10, 220, 150, 560);
    g1.addColorStop(0, 'rgba(112,88,255,0.28)'); g1.addColorStop(1, 'rgba(112,88,255,0)');
    ctx.fillStyle = g1; ctx.fillRect(0, 0, W, H);
    var g2 = ctx.createRadialGradient(900, 1160, 10, 900, 1160, 620);
    g2.addColorStop(0, 'rgba(56,140,255,0.2)'); g2.addColorStop(1, 'rgba(56,140,255,0)');
    ctx.fillStyle = g2; ctx.fillRect(0, 0, W, H);

    ctx.fillStyle = '#8ea6d8';
    for (var s = 0; s < 90; s++) {
      var sx = ((s * 197 + 53) % 997) / 997 * W;
      var sy = ((s * 331 + 91) % 991) / 991 * H;
      ctx.globalAlpha = 0.18 + (s % 5) * 0.08;
      ctx.fillRect(sx, sy, s % 7 === 0 ? 2.4 : 1.5, s % 7 === 0 ? 2.4 : 1.5);
    }
    ctx.globalAlpha = 1;

    ctx.fillStyle = '#9aa8c7'; ctx.font = '500 20px ' + F_M;
    ctx.fillText('PAIR ATLAS  ·  配对实验室', PAD, 92);
    ctx.fillStyle = '#7d8aa8'; ctx.font = '400 19px ' + F_B;
    var ctxObj = CTX_BY_KEY[r.ctx];
    ctx.textAlign = 'right';
    ctx.fillText(ctxObj.name_zh + '语境  ·  ' + nowStamp(), W - PAD, 92);
    ctx.textAlign = 'left';

    var ta = TYPES[r.a], tb = TYPES[r.b];
    var acA = mixWhite(cssVar('--type-' + ta.slug) || '#88619a', 0.48);
    var acB = mixWhite(cssVar('--type-' + tb.slug) || '#4c9aff', 0.48);

    ctx.fillStyle = acA; ctx.font = '700 128px ' + F_D;
    ctx.fillText(ta.code, PAD, 262);
    ctx.fillStyle = acB; ctx.textAlign = 'right';
    ctx.fillText(tb.code, W - PAD, 262);
    ctx.textAlign = 'center';
    ctx.fillStyle = '#8d97b5'; ctx.font = '300 64px ' + F_D;
    ctx.fillText('×', W / 2, 250);

    ctx.font = '500 26px ' + F_B;
    ctx.textAlign = 'left'; ctx.fillStyle = '#f2f5ff';
    ctx.fillText(ta.name_zh + ' · ' + ta.nickname_en, PAD, 314);
    ctx.textAlign = 'right'; ctx.fillStyle = '#f2f5ff';
    ctx.fillText(tb.name_zh + ' · ' + tb.nickname_en, W - PAD, 314);
    ctx.textAlign = 'left';

    /* 结构形态卡 */
    roundRect(ctx, PAD, 352, W - PAD * 2, 146, 22);
    ctx.fillStyle = 'rgba(124,102,255,0.11)'; ctx.fill();
    ctx.strokeStyle = 'rgba(154,132,255,0.38)'; ctx.lineWidth = 1.5; ctx.stroke();
    ctx.fillStyle = '#b9a8ff'; ctx.font = '500 19px ' + F_M;
    ctx.fillText('结构形态 · 可核对计数而非配对打分', PAD + 30, 392);
    ctx.fillStyle = '#ffffff'; ctx.font = '600 36px ' + F_B;
    ctx.fillText(r.shape.label, PAD + 30, 440);
    ctx.fillStyle = '#c7cfe3'; ctx.font = '400 21px ' + F_B;
    var cntLine = '四字母同向 ' + r.same_axes + '/4 · 共有阳面功能 ' + r.shared_count + ' 个 · 主导互通 ' + r.dom_links.length + ' · 优势补位 ' + r.comp_links.length;
    ctx.fillText(cntLine, PAD + 30, 476);

    /* 四字母对照 4 行 */
    r.axis_rows.forEach(function (row, i) {
      var y = 560 + i * 64;
      roundRect(ctx, PAD, y - 36, W - PAD * 2, 52, 12);
      ctx.fillStyle = row.same ? 'rgba(56,189,170,0.10)' : 'rgba(255,255,255,0.045)';
      ctx.fill();
      ctx.fillStyle = '#ffffff'; ctx.font = '700 26px ' + F_D;
      ctx.fillText(row.a_letter, PAD + 24, y);
      ctx.fillStyle = '#9aa5c2'; ctx.font = '400 20px ' + F_B;
      ctx.fillText(row.a_label, PAD + 58, y - 1);
      ctx.textAlign = 'center'; ctx.fillStyle = '#aeb8d2';
      ctx.fillText(row.name_zh + ' · ' + (row.same ? '同向' : '不同'), W / 2, y - 1);
      ctx.textAlign = 'right'; ctx.fillStyle = '#ffffff'; ctx.font = '700 26px ' + F_D;
      ctx.fillText(row.b_letter, W - PAD - 24, y);
      var lw = ctx.measureText(row.b_letter).width;
      ctx.fillStyle = '#9aa5c2'; ctx.font = '400 20px ' + F_B;
      ctx.fillText(row.b_label, W - PAD - 24 - lw - 10, y - 1);
      ctx.textAlign = 'left';
    });

    /* 阳面栈对比（A / B 分组清晰标注） */
    ctx.fillStyle = '#9aa8c7'; ctx.font = '500 20px ' + F_M;
    ctx.fillText('阳面功能栈（主导 → 辅助 → 第三 → 劣势）', PAD, 836);
    var groupW = 3 * 106 + 96;
    [ { code: r.a, label: ta.name_zh, stack: r.stack_a, col: acA, x0: PAD },
      { code: r.b, label: tb.name_zh, stack: r.stack_b, col: acB, x0: W - PAD - groupW } ].forEach(function (g) {
      ctx.textAlign = 'center';
      ctx.fillStyle = g.col; ctx.font = '600 17px ' + F_B;
      ctx.fillText((g.x0 === PAD ? 'A 方 · ' : 'B 方 · ') + g.code + ' ' + g.label, g.x0 + groupW / 2, 864);
      g.stack.forEach(function (fid, i) {
        var bx = g.x0 + i * 106, by = 878, bw = 96, bh = 68;
        roundRect(ctx, bx, by, bw, bh, 12);
        ctx.fillStyle = 'rgba(255,255,255,0.06)'; ctx.fill();
        ctx.strokeStyle = 'rgba(180,190,255,0.25)';
        ctx.stroke();
        ctx.fillStyle = '#f5f7ff'; ctx.font = '600 25px ' + F_D;
        ctx.fillText(fid, bx + bw / 2, by + 34);
        ctx.fillStyle = '#9aa8c7'; ctx.font = '400 14px ' + F_B;
        ctx.fillText(POS_SHORT[i], bx + bw / 2, by + 56);
      });
      ctx.textAlign = 'left';
    });
    ctx.strokeStyle = 'rgba(160,175,220,0.2)'; ctx.lineWidth = 1;
    ctx.beginPath(); ctx.moveTo(W / 2, 856); ctx.lineTo(W / 2, 948); ctx.stroke();

    /* 前 3 条提示摘要 */
    ctx.fillStyle = '#9aa8c7'; ctx.font = '500 20px ' + F_M;
    ctx.fillText('相处提示摘要（完整依据见网页报告）', PAD, 1016);
    ctx.font = '400 23px ' + F_B; ctx.fillStyle = '#e6ebfb';
    var ty = 1062;
    r.tips.slice(0, 3).forEach(function (t, i) {
      ctx.fillStyle = '#a996ff'; ctx.font = '600 22px ' + F_D;
      ctx.fillText(String(i + 1), PAD, ty);
      ctx.fillStyle = '#e6ebfb'; ctx.font = '400 23px ' + F_B;
      wrapText(ctx, t.text, PAD + 34, ty, W - PAD * 2 - 34, 34, 2);
      ty += 74;
    });

    ctx.strokeStyle = 'rgba(160,175,220,0.18)'; ctx.lineWidth = 1;
    ctx.beginPath(); ctx.moveTo(PAD, 1268); ctx.lineTo(W - PAD, 1268); ctx.stroke();
    ctx.fillStyle = '#8f9ab8'; ctx.font = '400 18px ' + F_B;
    ctx.fillText("WKX2's MBTI · 结构推导参考（非心理诊断 / 非适配概率）", PAD, 1304);
    ctx.textAlign = 'right'; ctx.fillText('wwkkx2.github.io', W - PAD, 1304);
    ctx.textAlign = 'left';
    return canvas;
  }

  function canvasToBlob(canvas) {
    var out = document.createElement('canvas');
    out.width = 1080; out.height = 1350;
    var octx = out.getContext('2d');
    octx.imageSmoothingEnabled = true; octx.imageSmoothingQuality = 'high';
    octx.drawImage(canvas, 0, 0, 1080, 1350);
    return new Promise(function (resolve) {
      if (out.toBlob) { out.toBlob(function (b) { resolve(b); }, 'image/png'); return; }
      var bin = atob(out.toDataURL('image/png').split(',')[1]);
      var buf = new Uint8Array(bin.length);
      for (var i = 0; i < bin.length; i++) { buf[i] = bin.charCodeAt(i); }
      resolve(new Blob([buf], { type: 'image/png' }));
    });
  }

  function ensureFonts() {
    if (!document.fonts || !document.fonts.load) { return Promise.resolve(); }
    return Promise.all([
      document.fonts.load('700 80px "Host Grotesk"'),
      document.fonts.load('500 24px "DM Sans"'),
      document.fonts.load('400 20px "Fragment Mono"')
    ]).then(function () { return document.fonts.ready; }).catch(function () {});
  }

  var repBtn = document.getElementById('btn-pair-report');
  if (repBtn) {
    repBtn.addEventListener('click', function () {
      var r = compute(state.a, state.b, state.ctx);
      var out = buildReportHtml(r);
      var ok = downloadBlob(new Blob([out.html], { type: 'text/html;charset=utf-8' }), out.filename);
      setNote(ok ? ('已导出 ' + out.filename + '：用浏览器打开即可打印成 PDF。') : '这个浏览器不允许下载文件。');
    });
  }

  var cardBtn = document.getElementById('btn-pair-card');
  if (cardBtn) {
    cardBtn.addEventListener('click', function () {
      var r = compute(state.a, state.b, state.ctx);
      cardBtn.disabled = true;
      ensureFonts().then(function () { return canvasToBlob(drawPairCard(r)); }).then(function (blob) {
        var name = '配对卡片-' + r.a + '-x-' + r.b + '.png';
        downloadBlob(blob, name);
        setNote('已保存 ' + name + '（1080×1350）。');
      }).catch(function () {
        setNote('图片生成失败，请改用「导出报告」。');
      }).then(function () { cardBtn.disabled = false; });
    });
  }

  /* ── 初始启动：优先消费 URL hash ───────────────────────────────────── */
  if (parseHash()) {
    renderAll(true);
  } else {
    /* 默认组合静态直出：若 DOM 已由 Python 预渲染且与当前 hash 一致，仍统一由 JS 渲染一次保证绑定 */
    renderAll(true);
  }
  window.addEventListener('hashchange', function () {
    if (parseHash()) { renderAll(true); }
  });
  if (rowA || rowB) { bindRenderedTilt(); }
})();
