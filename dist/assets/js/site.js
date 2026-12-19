'use strict';

/* site.js — 全站交互
   原则：所有功能都是"增强"。禁用 JS 时页面完整可读，只是少了滚动高亮、
   中文速览切换与入场动画。零网络请求；仅记住亮/暗主题偏好（localStorage）。 */

(function () {
  var doc = document;

  /* ── 顶栏滚动态 ───────────────────────────────────────────────────── */
  var header = doc.querySelector('.site-header');
  if (header) {
    var lastState = false;
    var onScroll = function () {
      var next = window.scrollY > 40;
      if (next !== lastState) {
        header.classList.toggle('is-scrolled', next);
        lastState = next;
      }
    };
    onScroll();
    window.addEventListener('scroll', onScroll, { passive: true });
  }

  /* ── 移动端菜单：点击链接后自动收起 ───────────────────────────────── */
  var menu = doc.querySelector('.menu');
  if (menu) {
    menu.addEventListener('click', function (e) {
      var a = e.target.closest ? e.target.closest('a[href]') : null;
      if (a) { menu.open = false; }
    });
    doc.addEventListener('click', function (e) {
      if (menu.open && !menu.contains(e.target)) { menu.open = false; }
    });
    doc.addEventListener('keydown', function (e) {
      if (menu.open && e.key === 'Escape') { menu.open = false; }
    });
  }

  /* ── 目录高亮 ─────────────────────────────────────────────────────── */
  var tocLinks = Array.prototype.slice.call(doc.querySelectorAll('[data-toc] a[href^="#"]'));
  var chips = Array.prototype.slice.call(doc.querySelectorAll('[data-toc-chips] a[href^="#"]'));
  if (tocLinks.length && 'IntersectionObserver' in window) {
    var byId = {};
    tocLinks.concat(chips).forEach(function (a) {
      var id = a.getAttribute('href').slice(1);
      (byId[id] = byId[id] || []).push(a);
    });
    var targets = Object.keys(byId)
      .map(function (id) { return doc.getElementById(id); })
      .filter(Boolean);

    var visible = {};
    var setActive = function (id) {
      tocLinks.concat(chips).forEach(function (a) {
        a.classList.toggle('is-active', a.getAttribute('href') === '#' + id);
      });
    };

    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        visible[en.target.id] = en.isIntersecting ? en.intersectionRatio : 0;
      });
      var best = null, bestRatio = 0;
      targets.forEach(function (t) {
        var r = visible[t.id] || 0;
        if (r > bestRatio) { bestRatio = r; best = t.id; }
      });
      if (best) { setActive(best); }
    }, { rootMargin: '-25% 0px -55% 0px', threshold: [0, .2, .5, 1] });

    targets.forEach(function (t) { io.observe(t); });

    /* 点击目录时立刻高亮，不等滚动结束 */
    tocLinks.concat(chips).forEach(function (a) {
      a.addEventListener('click', function () {
        setActive(a.getAttribute('href').slice(1));
      });
    });
  }

  /* ── 中文速览：只显示中文导读与要点，收起英文正文 ─────────────────── */
  var zhToggle = doc.querySelector('[data-zh-toggle]');
  if (zhToggle) {
    var proseList = Array.prototype.slice.call(doc.querySelectorAll('.prose[data-zh-only]'));
    var sync = function (on) {
      proseList.forEach(function (p) { p.setAttribute('data-zh-only', on ? 'true' : 'false'); });
      zhToggle.setAttribute('aria-pressed', on ? 'true' : 'false');
      zhToggle.textContent = on ? '显示英文正文' : '中文速览';
    };
    zhToggle.hidden = false;
    sync(false);
    zhToggle.addEventListener('click', function () {
      var on = zhToggle.getAttribute('aria-pressed') !== 'true';
      sync(on);
    });
  }

  /* ── 动效系统 ─────────────────────────────────────────────────────────
     GSAP + ScrollTrigger 已本地化（assets/js/vendor/）。所有动效都是增强：
     · 无 GSAP / 禁 JS：正文完整，.enter 走 IntersectionObserver + CSS 回退
     · prefers-reduced-motion：全部关闭，内容直接可见
     · 触屏（非精确指针）：不做倾斜/磁吸/视差，只保留入场与滚动叙事 */
  var reducedMQ = window.matchMedia('(prefers-reduced-motion: reduce)');
  var fineMQ = window.matchMedia('(hover: hover) and (pointer: fine)');
  var REDUCED = reducedMQ.matches;
  var FINE = fineMQ.matches;
  var G = window.gsap;
  var ST = window.ScrollTrigger;
  var MOTION = !!G && !REDUCED;
  if (G && ST) { G.registerPlugin(ST); }
  if (MOTION) { doc.documentElement.classList.add('js-motion'); }

  function toArray(sel, scope) {
    return Array.prototype.slice.call((scope || doc).querySelectorAll(sel));
  }
  function cssNum(name, fallback) {
    var v = parseFloat(getComputedStyle(doc.documentElement).getPropertyValue(name));
    return isNaN(v) ? fallback : v;
  }

  /* 模板签名曲线 cubic-bezier(.22,.61,.36,1) 的数值求解（牛顿迭代），
     注册成 GSAP ease，保证与 CSS 入场材质同一条曲线 */
  function bezierEase(x1, y1, x2, y2) {
    function calc(t, a1, a2) { return ((1 - 3 * a2 + 3 * a1) * t + (3 * a2 - 6 * a1)) * t * t + 3 * a1 * t; }
    function slope(t, a1, a2) { return 3 * (1 - 3 * a2 + 3 * a1) * t * t + 2 * (3 * a2 - 6 * a1) * t + 3 * a1; }
    return function (p) {
      if (p <= 0) { return 0; }
      if (p >= 1) { return 1; }
      var t = p, i, s;
      for (i = 0; i < 6; i++) {
        s = slope(t, x1, x2);
        if (s === 0) { break; }
        t -= (calc(t, x1, x2) - p) / s;
      }
      return calc(t, y1, y2);
    };
  }
  if (G) { G.registerEase('dsSignature', bezierEase(.22, .61, .36, 1)); }

  /* ── 顶部滚动进度条（无 GSAP 也工作；纯指示器，reduced-motion 下保留）── */
  var progress = doc.querySelector('[data-progress]');
  if (progress) {
    var paintProgress = function () {
      var el = doc.documentElement;
      var max = el.scrollHeight - el.clientHeight;
      progress.style.transform = 'scaleX(' + (max > 0 ? Math.min(1, window.scrollY / max) : 0) + ')';
    };
    paintProgress();
    window.addEventListener('scroll', paintProgress, { passive: true });
    window.addEventListener('resize', paintProgress);
  }

  /* ── 背景星点（Canvas，确定性随机；闪烁 + 随指针视差）───────────────── */
  var starCanvas = doc.querySelector('[data-stars]');
  var starRAF = 0;
  if (starCanvas && starCanvas.getContext) {
    var ctx = starCanvas.getContext('2d');
    var stars = [];
    var rootStyle = getComputedStyle(doc.documentElement);
    var starColor = (rootStyle.getPropertyValue('--ds-star') || '').trim() || 'rgba(190,214,255,1)';
    var coreColor = (rootStyle.getPropertyValue('--ds-star-core') || '').trim() || 'rgba(233,242,255,1)';
    /* 光晕预渲染成精灵图，避免每帧 shadowBlur / 每颗星建渐变 */
    var halo = doc.createElement('canvas');
    halo.width = halo.height = 64;
    (function () {
      var hc = halo.getContext('2d');
      var n = starColor.match(/[\d.]+/g) || [190, 214, 255];
      var rgb = n[0] + ',' + n[1] + ',' + n[2];
      var g = hc.createRadialGradient(32, 32, 0, 32, 32, 32);
      g.addColorStop(0, coreColor);
      g.addColorStop(.18, 'rgba(' + rgb + ', .95)');
      g.addColorStop(.45, 'rgba(' + rgb + ', .28)');
      g.addColorStop(1, 'rgba(' + rgb + ', 0)');
      hc.fillStyle = g;
      hc.fillRect(0, 0, 64, 64);
    })();
    var mulberry32 = function (seed) {
      return function () {
        seed |= 0; seed = (seed + 0x6D2B79F5) | 0;
        var t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
        t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
        return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
      };
    };
    var buildStars = function () {
      var rect = starCanvas.getBoundingClientRect();
      var dpr = Math.min(2, window.devicePixelRatio || 1);
      starCanvas.width = Math.max(1, Math.round(rect.width * dpr));
      starCanvas.height = Math.max(1, Math.round(rect.height * dpr));
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      var rand = mulberry32(20261212);
      var count = Math.min(460, Math.round(rect.width * rect.height / 3800));
      stars = [];
      for (var i = 0; i < count; i++) {
        var big = rand();
        stars.push({
          x: rand() * rect.width,
          y: rand() * rect.height,
          r: .8 + big * big * 2.4,
          a: .3 + rand() * .6,
          sp: .5 + rand() * 1.4,
          ph: rand() * Math.PI * 2,
          flare: big > .93
        });
      }
    };
    var paintStars = function (t) {
      var rect = starCanvas.getBoundingClientRect();
      ctx.clearRect(0, 0, rect.width, rect.height);
      for (var i = 0; i < stars.length; i++) {
        var s = stars[i];
        var tw = REDUCED ? 1 : (.7 + .3 * Math.sin(t * .002 * s.sp + s.ph));
        var a = s.a * tw;
        var d = s.r * 7;
        ctx.globalAlpha = a * .55;
        ctx.drawImage(halo, s.x - d / 2, s.y - d / 2, d, d);
        ctx.globalAlpha = Math.min(1, a * 1.15);
        ctx.fillStyle = coreColor;
        ctx.beginPath();
        ctx.arc(s.x, s.y, s.r * .62, 0, Math.PI * 2);
        ctx.fill();
        if (s.flare) {
          var L = s.r * 6.5;
          ctx.globalAlpha = a * .5;
          ctx.strokeStyle = coreColor;
          ctx.lineWidth = .7;
          ctx.beginPath();
          ctx.moveTo(s.x - L, s.y); ctx.lineTo(s.x + L, s.y);
          ctx.moveTo(s.x, s.y - L); ctx.lineTo(s.x, s.y + L);
          ctx.stroke();
        }
      }
      ctx.globalAlpha = 1;
    };
    var starLoop = function (t) {
      starRAF = 0;
      if (REDUCED || doc.hidden) { return; }
      paintStars(t);
      starRAF = requestAnimationFrame(starLoop);
    };
    var startStars = function () {
      if (!starRAF && !REDUCED && !doc.hidden) { starRAF = requestAnimationFrame(starLoop); }
    };
    buildStars();
    paintStars(0);
    startStars();
    doc.addEventListener('visibilitychange', function () {
      if (doc.hidden) {
        if (starRAF) { cancelAnimationFrame(starRAF); starRAF = 0; }
      } else { startStars(); }
    });
    var starResizeTimer = 0;
    window.addEventListener('resize', function () {
      clearTimeout(starResizeTimer);
      starResizeTimer = setTimeout(function () { buildStars(); paintStars(0); }, 150);
    });
  }

  /* ── 按钮径向扩散：圆心＝指针进入点，半径＝到最远一角的距离 ────────────
     大按钮（如「浏览十六型」）贴边进入时，固定 150% 的圆半径只有 0.75×宽，
     盖不满整条按钮；这里按实际几何算出直径写进 --btn-fill-d。 */
  var btnFill = function (btn, cx, cy) {
    var r = btn.getBoundingClientRect();
    if (!r.width || !r.height) { return; }
    var px = Math.max(0, Math.min(r.width, cx - r.left));
    var py = Math.max(0, Math.min(r.height, cy - r.top));
    var far = 0;
    [[0, 0], [r.width, 0], [0, r.height], [r.width, r.height]].forEach(function (c) {
      var d = Math.sqrt(Math.pow(c[0] - px, 2) + Math.pow(c[1] - py, 2));
      if (d > far) { far = d; }
    });
    btn.style.setProperty('--bx', (px / r.width * 100).toFixed(1) + '%');
    btn.style.setProperty('--by', (py / r.height * 100).toFixed(1) + '%');
    /* 1.08 留一点余量，视觉上光环略溢出按钮边缘，不会切出一条缝 */
    btn.style.setProperty('--btn-fill-d', (far * 2 * 1.08).toFixed(1) + 'px');
  };
  toArray('.btn').forEach(function (btn) {
    if (FINE) {
      btn.addEventListener('pointerenter', function (e) { btnFill(btn, e.clientX, e.clientY); });
    }
    /* 键盘聚焦没有指针坐标：圆心取正中，半径＝半对角线 */
    btn.addEventListener('focus', function () {
      var r = btn.getBoundingClientRect();
      if (r.width && r.height) { btnFill(btn, r.left + r.width / 2, r.top + r.height / 2); }
    });
  });
  /* 窗口变宽变窄后按钮尺寸变了，旧的像素直径会失准，清掉让下次进入重算 */
  var btnFillTimer = 0;
  window.addEventListener('resize', function () {
    clearTimeout(btnFillTimer);
    btnFillTimer = setTimeout(function () {
      toArray('.btn').forEach(function (btn) {
        btn.style.removeProperty('--btn-fill-d');
        btn.style.removeProperty('--bx');
        btn.style.removeProperty('--by');
      });
    }, 200);
  });

  /* ── 入场 / 滚动叙事 / 3D 倾斜 / 磁吸 / 视差（GSAP 路径）────────────── */
  var enters = toArray('.enter');
  if (!MOTION) {
    /* 回退：IntersectionObserver + CSS 关键帧（模板材质） */
    if (enters.length) {
      if (!('IntersectionObserver' in window) || REDUCED) {
        enters.forEach(function (el) { el.classList.add('is-in'); });
      } else {
        var eio = new IntersectionObserver(function (entries) {
          entries.forEach(function (en) {
            if (en.isIntersecting) {
              en.target.classList.add('is-in');
              eio.unobserve(en.target);
            }
          });
        }, { threshold: .12 });
        enters.forEach(function (el) { eio.observe(el); });
      }
    }
  } else {
    var ENTER_Y = cssNum('--ds-enter-y', 24);
    var ENTER_BLUR = cssNum('--ds-enter-blur', 10);
    var FROM = { y: ENTER_Y, opacity: 0, filter: 'blur(' + ENTER_BLUR + 'px)' };
    var TO = { y: 0, opacity: 1, filter: 'blur(0px)', duration: .9, ease: 'dsSignature' };

    /* 分组入场：容器进视口后子项按 60ms 交错 */
    toArray('[data-stagger]').forEach(function (box) {
      var kids = Array.prototype.slice.call(box.children);
      if (!kids.length) { return; }
      var vars = { y: 0, opacity: 1, filter: 'blur(0px)', duration: .85, ease: 'dsSignature', stagger: .06 };
      if (ST) { vars.scrollTrigger = { trigger: box, start: 'top 86%', once: true }; }
      G.fromTo(kids, FROM, vars);
    });

    /* 散落的 .enter（不在分组容器里的）逐个入场 */
    enters.forEach(function (el) {
      if (el.parentElement && el.parentElement.hasAttribute('data-stagger')) { return; }
      var vars = { y: 0, opacity: 1, filter: 'blur(0px)', duration: .9, ease: 'dsSignature' };
      if (ST) { vars.scrollTrigger = { trigger: el, start: 'top 90%', once: true }; }
      G.fromTo(el, FROM, vars);
    });

    /* 小节标题的轻量上浮（无 .enter 标记的区块头） */
    if (ST) {
      toArray('.section-head, .test-head').forEach(function (head) {
        G.from(head, {
          y: 18, opacity: 0, duration: .7, ease: 'dsSignature',
          scrollTrigger: { trigger: head, start: 'top 90%', once: true }
        });
      });

      /* 角色色线：从左画出 */
      toArray('.role-line').forEach(function (line) {
        G.from(line, {
          scaleX: 0, duration: .7, ease: 'dsSignature',
          scrollTrigger: { trigger: line, start: 'top 92%', once: true }
        });
      });

      /* Hero 景深：随滚动 1:1 可倒放（scrub），不 pin。
         文案缓升微放大、预览窗更快上移、星云背景反向缓慢放大 —— 三层速度差 */
      var hero = doc.querySelector('.hero');
      if (hero) {
        var depth = G.timeline({
          scrollTrigger: { trigger: hero, start: 'top top', end: 'bottom top', scrub: true }
        });
        var copy = hero.querySelector('[data-hero-copy]');
        var win = hero.querySelector('[data-hero-window]');
        var bg = hero.querySelector('[data-hero-bg]');
        if (copy) { depth.to(copy, { yPercent: -16, scale: 1.07, ease: 'none' }, 0); }
        if (win) { depth.to(win, { yPercent: -32, ease: 'none' }, 0); }
        if (bg) { depth.to(bg, { scale: 1.18, yPercent: 8, ease: 'none' }, 0); }
      }
    }

    /* 3D 倾斜卡 + 指针眩光（仅精确指针） */
    if (FINE) {
      var TILT = cssNum('--ds-tilt-max', 6);
      var PERSP = cssNum('--ds-tilt-perspective', 800);
      toArray('[data-tilt]').forEach(function (card) {
        G.set(card, { transformPerspective: PERSP });
        var rx = G.quickTo(card, 'rotationX', { duration: .5, ease: 'power3.out' });
        var ry = G.quickTo(card, 'rotationY', { duration: .5, ease: 'power3.out' });
        var lift = G.quickTo(card, 'y', { duration: .45, ease: 'power3.out' });
        card.addEventListener('pointerenter', function () { lift(-4); });
        card.addEventListener('pointermove', function (e) {
          var r = card.getBoundingClientRect();
          if (!r.width || !r.height) { return; }
          var px = (e.clientX - r.left) / r.width;
          var py = (e.clientY - r.top) / r.height;
          ry((px - .5) * 2 * TILT);
          rx(-(py - .5) * 2 * TILT);
          card.style.setProperty('--gx', (px * 100).toFixed(1) + '%');
          card.style.setProperty('--gy', (py * 100).toFixed(1) + '%');
        });
        card.addEventListener('pointerleave', function () { rx(0); ry(0); lift(0); });
      });

      /* 主 CTA 磁吸：指针靠近时轻微跟随，离开弹回 */
      var MAGNET = cssNum('--ds-magnet-range', 5);
      toArray('.hero-cta .btn-primary').forEach(function (btn) {
        var mx = G.quickTo(btn, 'x', { duration: .35, ease: 'power3.out' });
        var my = G.quickTo(btn, 'y', { duration: .35, ease: 'power3.out' });
        btn.addEventListener('pointermove', function (e) {
          var r = btn.getBoundingClientRect();
          mx(Math.max(-MAGNET, Math.min(MAGNET, (e.clientX - r.left - r.width / 2) * .18)));
          my(Math.max(-MAGNET, Math.min(MAGNET, (e.clientY - r.top - r.height / 2) * .3)));
        });
        btn.addEventListener('pointerleave', function () { mx(0); my(0); });
      });

      /* 背景辉光 / 星点随指针视差（fixed 层整体轻移） */
      var bgLayer = doc.querySelector('[data-bg-parallax]');
      if (bgLayer) {
        var RANGE = cssNum('--ds-parallax-bg', 14);
        var bx = G.quickTo(bgLayer, 'x', { duration: .9, ease: 'power2.out' });
        var by = G.quickTo(bgLayer, 'y', { duration: .9, ease: 'power2.out' });
        window.addEventListener('pointermove', function (e) {
          bx((e.clientX / window.innerWidth - .5) * 2 * -RANGE);
          by((e.clientY / window.innerHeight - .5) * 2 * -RANGE);
        }, { passive: true });
      }

      /* Hero 星云随指针的次级视差（与滚动 scrub 的 scale 分属性合成） */
      var heroBg = doc.querySelector('[data-hero-bg]');
      if (heroBg) {
        var HRANGE = cssNum('--ds-parallax-hero', 10);
        var hx = G.quickTo(heroBg, 'x', { duration: .8, ease: 'power2.out' });
        var hy = G.quickTo(heroBg, 'y', { duration: .8, ease: 'power2.out' });
        window.addEventListener('pointermove', function (e) {
          hx((e.clientX / window.innerWidth - .5) * 2 * HRANGE);
          hy((e.clientY / window.innerHeight - .5) * 2 * HRANGE);
        }, { passive: true });
      }
    }
  }

  /* 运行中切到 reduced-motion：停掉所有补间与滚动触发，内容直接可见 */
  var onReducedChange = function () {
    REDUCED = reducedMQ.matches;
    if (!REDUCED) { return; }
    if (starRAF) { cancelAnimationFrame(starRAF); starRAF = 0; }
    if (G) {
      if (ST) { ST.getAll().forEach(function (t) { t.kill(); }); }
      G.globalTimeline.clear();
      G.set(toArray('.enter, [data-tilt], [data-stagger] > *, .section-head, .test-head, .role-line, [data-hero-copy], [data-hero-window], [data-hero-bg], [data-bg-parallax]'), { clearProps: 'all' });
    }
    doc.documentElement.classList.remove('js-motion');
    toArray('.enter').forEach(function (el) { el.classList.add('is-in'); });
  };
  if (reducedMQ.addEventListener) { reducedMQ.addEventListener('change', onReducedChange); }

  /* ── 亮 / 暗主题切换（首屏防闪烁脚本已在 <head> 内联设置 data-theme）────── */
  (function () {
    var KEY = 'wkx2mbti.theme';
    var root = doc.documentElement;
    var toggles = toArray('[data-theme-toggle]');
    if (!toggles.length) { return; }

    var sync = function () {
      var light = root.getAttribute('data-theme') === 'light';
      var text = light ? '切换到暗色模式' : '切换到亮色模式';
      toggles.forEach(function (btn) {
        btn.setAttribute('aria-label', text);
        btn.setAttribute('title', text);
        btn.setAttribute('aria-pressed', light ? 'true' : 'false');
      });
      var meta = doc.querySelector('meta[name="color-scheme"]');
      if (meta) { meta.setAttribute('content', light ? 'light dark' : 'dark light'); }
    };

    var apply = function (theme) {
      var next = theme === 'light' ? 'light' : 'dark';
      root.setAttribute('data-theme', next);
      sync();
    };

    toggles.forEach(function (btn) {
      btn.addEventListener('click', function () {
        var next = root.getAttribute('data-theme') === 'light' ? 'dark' : 'light';
        apply(next);
        try { localStorage.setItem(KEY, next); } catch (e) { /* 存储不可用时仅本次生效 */ }
      });
    });

    /* 另一标签页 / 窗口切换后保持同步 */
    window.addEventListener('storage', function (e) {
      if (e.key === KEY) { apply(e.newValue); }
    });

    sync();
  })();
})();
