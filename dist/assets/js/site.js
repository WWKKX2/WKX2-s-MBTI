'use strict';
(function () {
var doc = document;
var reducedMQ = window.matchMedia('(prefers-reduced-motion: reduce)');
var fineMQ = window.matchMedia('(hover: hover) and (pointer: fine)');
var REDUCED = reducedMQ.matches;
var FINE = fineMQ.matches;
var MOTION = !REDUCED && 'IntersectionObserver' in window && !!window.requestAnimationFrame;
function toArray(sel, scope) {
return Array.prototype.slice.call((scope || doc).querySelectorAll(sel));
}
function cssNum(name, fallback) {
if (!rootCS) { rootCS = getComputedStyle(doc.documentElement); }
var v = parseFloat(rootCS.getPropertyValue(name));
return isNaN(v) ? fallback : v;
}
var rootCS = null;
function clamp(v, lo, hi) { return v < lo ? lo : (v > hi ? hi : v); }
var header = doc.querySelector('.site-header');
var progress = doc.querySelector('[data-progress]');
var heroDepth = null;
var scrollHooks = [];
var scrollMax = 0;
var scrollMeasured = false;
var headerState = false;
var scrollQueued = false;
var lastProgress = 0;
function measureScroll() {
scrollMeasured = true;
var el = doc.documentElement;
scrollMax = Math.max(0, el.scrollHeight - el.clientHeight);
lastProgress = -1;
if (heroDepth) { heroDepth.measure(); }
for (var hi = 0; hi < scrollHooks.length; hi++) {
if (scrollHooks[hi].measure) { scrollHooks[hi].measure(); }
}
}
function paintScroll() {
scrollQueued = false;
var y = window.scrollY || window.pageYOffset || 0;
if (header) {
var next = y > 40;
if (next !== headerState) {
header.classList.toggle('is-scrolled', next);
headerState = next;
}
}
if (progress) {
var sc = scrollMax > 0 ? Math.min(1, y / scrollMax) : 0;
if (sc !== lastProgress) {
lastProgress = sc;
progress.style.transform = 'scaleX(' + sc.toFixed(4) + ')';
}
}
if (heroDepth) { heroDepth.update(y); }
for (var hj = 0; hj < scrollHooks.length; hj++) {
if (scrollHooks[hj].update) { scrollHooks[hj].update(y); }
}
}
function queueScroll() {
if (!scrollMeasured) { measureScroll(); }
if (!scrollQueued) { scrollQueued = true; requestAnimationFrame(paintScroll); }
}
window.addEventListener('scroll', queueScroll, { passive: true });
window.addEventListener('resize', function () {
measureScroll();
queueScroll();
});
if ('ResizeObserver' in window) {
try {
new ResizeObserver(function () { measureScroll(); queueScroll(); }).observe(doc.body);
} catch (e) { }
}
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
toArray('.gh-home, .gh-menu-link, .footer-author a').forEach(function (a) {
a.addEventListener('click', function (e) {
if (typeof window.__wbOpenAuthor === 'function' && !e.metaKey && !e.ctrlKey) {
e.preventDefault();
window.__wbOpenAuthor();
}
});
});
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
tocLinks.concat(chips).forEach(function (a) {
a.addEventListener('click', function () {
setActive(a.getAttribute('href').slice(1));
});
});
}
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
measureScroll();
});
}
var starCanvas = doc.querySelector('[data-stars]');
var starRAF = 0;
if (starCanvas && starCanvas.getContext) {
var sctx = starCanvas.getContext('2d');
var stars = [];
var starW = 0, starH = 0;
var starLastPaint = 0;
var STAR_FRAME = 48;
var rootStyle = getComputedStyle(doc.documentElement);
var starColor = (rootStyle.getPropertyValue('--ds-star') || '').trim() || 'rgba(190,214,255,1)';
var coreColor = (rootStyle.getPropertyValue('--ds-star-core') || '').trim() || 'rgba(233,242,255,1)';
var starNums = starColor.match(/[\d.]+/g) || [190, 214, 255];
var starRGB = starNums[0] + ',' + starNums[1] + ',' + starNums[2];
var sprite = doc.createElement('canvas');
sprite.width = sprite.height = 64;
(function () {
var sc = sprite.getContext('2d');
var g = sc.createRadialGradient(32, 32, 0, 32, 32, 32);
g.addColorStop(0, coreColor);
g.addColorStop(.13, coreColor);
g.addColorStop(.19, 'rgba(' + starRGB + ', .9)');
g.addColorStop(.34, 'rgba(' + starRGB + ', .42)');
g.addColorStop(.62, 'rgba(' + starRGB + ', .1)');
g.addColorStop(1, 'rgba(' + starRGB + ', 0)');
sc.fillStyle = g;
sc.fillRect(0, 0, 64, 64);
})();
var flareSprite = doc.createElement('canvas');
flareSprite.width = flareSprite.height = 64;
(function () {
var fc = flareSprite.getContext('2d');
fc.strokeStyle = coreColor;
fc.lineWidth = 1.6;
fc.lineCap = 'round';
fc.beginPath();
fc.moveTo(32, 3); fc.lineTo(32, 61);
fc.moveTo(3, 32); fc.lineTo(61, 32);
fc.stroke();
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
var dpr = Math.min(1.5, window.devicePixelRatio || 1);
starW = Math.max(1, (window.innerWidth || 1) + 60);
starH = Math.max(1, (window.innerHeight || 1) + 60);
starCanvas.width = Math.round(starW * dpr);
starCanvas.height = Math.round(starH * dpr);
sctx.setTransform(dpr, 0, 0, dpr, 0, 0);
var rand = mulberry32(20261212);
var count = Math.min(300, Math.round(starW * starH / 5000));
stars = [];
for (var i = 0; i < count; i++) {
var big = rand();
stars.push({
x: rand() * starW,
y: rand() * starH,
r: .8 + big * big * 2.4,
a: .3 + rand() * .6,
sp: .5 + rand() * 1.4,
ph: rand() * Math.PI * 2,
flare: big > .93
});
}
};
var paintStars = function (t) {
sctx.clearRect(0, 0, starW, starH);
for (var i = 0; i < stars.length; i++) {
var s = stars[i];
var tw = REDUCED ? 1 : (.7 + .3 * Math.sin(t * .002 * s.sp + s.ph));
var a = s.a * tw;
var d = s.r * 7.4;
sctx.globalAlpha = Math.min(1, a * 1.05);
sctx.drawImage(sprite, s.x - d * .5, s.y - d * .5, d, d);
if (s.flare) {
var L = s.r * 6.5;
sctx.globalAlpha = a * .5;
sctx.drawImage(flareSprite, s.x - L, s.y - L, L * 2, L * 2);
}
}
sctx.globalAlpha = 1;
};
var starLoop = function (t) {
starRAF = 0;
if (REDUCED || doc.hidden) { return; }
if (t - starLastPaint >= STAR_FRAME) {
starLastPaint = t;
paintStars(t);
}
starRAF = requestAnimationFrame(starLoop);
};
var startStars = function () {
if (starW && !starRAF && !REDUCED && !doc.hidden) {
starLastPaint = 0;
starRAF = requestAnimationFrame(starLoop);
}
};
var initStars = function () { buildStars(); paintStars(0); startStars(); };
if (window.requestAnimationFrame) {
requestAnimationFrame(function () { setTimeout(initStars, 0); });
} else {
setTimeout(initStars, 0);
}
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
btn.style.setProperty('--btn-fill-d', (far * 2 * 1.08).toFixed(1) + 'px');
};
toArray('.btn').forEach(function (btn) {
if (FINE) {
btn.addEventListener('pointerenter', function (e) { btnFill(btn, e.clientX, e.clientY); });
}
btn.addEventListener('focus', function () {
var r = btn.getBoundingClientRect();
if (r.width && r.height) { btnFill(btn, r.left + r.width / 2, r.top + r.height / 2); }
});
});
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
var enters = toArray('.enter');
var staggers = toArray('[data-stagger]');
var extraReveals = [];
if (MOTION) {
doc.documentElement.classList.add('js-motion');
extraReveals = toArray('.section-head, .test-head, .role-line');
}
if (REDUCED || !('IntersectionObserver' in window)) {
enters.forEach(function (el) { el.classList.add('is-in', 'is-done'); });
staggers.forEach(function (el) {
el.classList.add('is-in', 'is-done');
toArray('*', el).forEach(function (k) { if (k.parentElement === el) { k.classList.add('is-done'); } });
});
extraReveals.forEach(function (el) { el.classList.add('is-in', 'is-done'); });
} else {
var revealIO = new IntersectionObserver(function (entries) {
for (var i = 0; i < entries.length; i++) {
if (entries[i].isIntersecting) {
var target = entries[i].target;
target.classList.add('is-in');
setTimeout(function (el) { el.classList.add('is-done'); }.bind(null, target), 1100);
revealIO.unobserve(target);
}
}
}, { threshold: 0, rootMargin: '0px 0px -10% 0px' });
var staggerIO = new IntersectionObserver(function (entries) {
for (var i = 0; i < entries.length; i++) {
if (entries[i].isIntersecting) {
var box = entries[i].target;
box.classList.add('is-in');
var kids = box.children, wait = Math.max(0, kids.length - 1) * 60 + 980;
setTimeout(function (list) {
for (var j = 0; j < list.length; j++) { list[j].classList.add('is-done'); }
}.bind(null, Array.prototype.slice.call(kids)), Math.min(wait, 1800));
staggerIO.unobserve(box);
}
}
}, { threshold: 0, rootMargin: '0px 0px -14% 0px' });
staggers.forEach(function (box) {
var kids = box.children;
for (var i = 0; i < kids.length; i++) { kids[i].style.setProperty('--i', String(i)); }
staggerIO.observe(box);
});
enters.forEach(function (el) {
if (el.parentElement && el.parentElement.hasAttribute('data-stagger')) { return; }
revealIO.observe(el);
});
extraReveals.forEach(function (el) { revealIO.observe(el); });
}
if (MOTION) {
var TILT = cssNum('--ds-tilt-max', 6);
var PERSP = cssNum('--ds-tilt-perspective', 800);
var MAGNET = cssNum('--ds-magnet-range', 5);
var BGRANGE = cssNum('--ds-parallax-bg', 14);
var HRANGE = cssNum('--ds-parallax-hero', 10);
var hero = doc.querySelector('.hero');
var heroCopy = hero ? hero.querySelector('[data-hero-copy]') : null;
var heroWin = hero ? hero.querySelector('[data-hero-window]') : null;
var heroBg = hero ? hero.querySelector('[data-hero-bg]') : null;
var bgLayer = doc.querySelector('[data-bg-parallax]');
var winTilt = null;
var bgPx = { x: 0, y: 0 };
function writeWinTilt(p) {
if (!winTilt) { return; }
var st = winTilt;
st.p = p;
st.el.style.transform = 'perspective(' + PERSP + 'px) translate3d(0,' + (-32 * p).toFixed(2) + '%,0) translateY(' + st.lift.toFixed(2) + 'px) rotateX(' + st.rx.toFixed(2) + 'deg) rotateY(' + st.ry.toFixed(2) + 'deg)';
}
if (hero) {
var hTop = 0, hH = 1, heroLastP = -1, heroMeasured = false;
var writeHero = function (p) {
if (p === heroLastP) { return; }
heroLastP = p;
if (heroCopy) {
heroCopy.style.transform = 'translate3d(0,' + (-16 * p).toFixed(2) + '%,0) scale(' + (1 + .07 * p).toFixed(4) + ')';
}
if (heroBg) {
heroBg.style.transform = 'translate3d(' + bgPx.x.toFixed(2) + 'px,' + bgPx.y.toFixed(2) + 'px,0) translateY(' + (8 * p).toFixed(2) + '%) scale(' + (1 + .18 * p).toFixed(4) + ')';
}
if (heroWin) { writeWinTilt(p); }
};
heroDepth = {
measure: function () {
var r = hero.getBoundingClientRect();
hTop = r.top + (window.scrollY || 0);
hH = Math.max(1, r.height);
heroLastP = -1;
heroMeasured = true;
},
update: function (y) {
if (REDUCED) { return; }
if (!heroMeasured) {
if (!(y > 0)) { return; }
heroDepth.measure();
}
var p = clamp((y - hTop) / hH, 0, 1);
if (p > 0.0005) { p = Math.round(p * 1000) / 1000; }
writeHero(p);
}
};
}
if (FINE) {
var tilts = [];
var tiltActive = [];
var activeTasks = [];
var motionRAF = 0, motionLast = 0;
function motionFrame(now) {
motionRAF = 0;
if (REDUCED || doc.hidden) { motionLast = 0; return; }
var dt = motionLast ? Math.min(.05, (now - motionLast) / 1000) : .016;
motionLast = now;
var keep = false;
for (var i = activeTasks.length - 1; i >= 0; i--) {
if (activeTasks[i](dt)) { keep = true; } else { activeTasks.splice(i, 1); }
}
if (keep) { motionRAF = requestAnimationFrame(motionFrame); } else { motionLast = 0; }
}
function wakeMotion() {
if (!motionRAF && !REDUCED && !doc.hidden) { motionRAF = requestAnimationFrame(motionFrame); }
}
function addTask(task) {
if (activeTasks.indexOf(task) < 0) { activeTasks.push(task); }
wakeMotion();
}
function approach(cur, target, dt, rate) {
var k = 1 - Math.exp(-dt * rate);
return cur + (target - cur) * k;
}
window.__siteBindTilt = function (scope) {
var els = (scope || doc).querySelectorAll('[data-tilt]');
for (var n = 0; n < els.length; n++) { bindOneTilt(els[n]); }
};
function bindOneTilt(card) {
if (!card || card.getAttribute('data-tilt-bound') === '1') { return; }
card.setAttribute('data-tilt-bound', '1');
var st = { el: card, rx: 0, ry: 0, lift: 0, trx: 0, try_: 0, tlift: 0, p: 0, rect: null, hover: false };
if (card === heroWin) { winTilt = st; }
var stepTilt = function (dt) {
st.rx = approach(st.rx, st.trx, dt, 11);
st.ry = approach(st.ry, st.try_, dt, 11);
st.lift = approach(st.lift, st.tlift, dt, 10);
var done = Math.abs(st.rx - st.trx) < .02 && Math.abs(st.ry - st.try_) < .02 && Math.abs(st.lift - st.tlift) < .02;
if (done) { st.rx = st.trx; st.ry = st.try_; st.lift = st.tlift; }
if (card === heroWin) {
writeWinTilt(heroLastP > 0 ? heroLastP : 0);
} else if (done && !st.hover) {
card.style.transform = '';
} else {
card.style.transform = 'perspective(' + PERSP + 'px) translateY(' + st.lift.toFixed(2) + 'px) rotateX(' + st.rx.toFixed(2) + 'deg) rotateY(' + st.ry.toFixed(2) + 'deg)';
}
if (done && !st.hover) { card.classList.remove('is-tilting'); st.rect = null; }
return !done;
};
st.run = stepTilt;
tilts.push(st);
card.addEventListener('pointerenter', function () {
st.hover = true;
st.rect = card.getBoundingClientRect();
st.tlift = -4;
card.classList.add('is-tilting');
addTask(stepTilt);
});
card.addEventListener('pointermove', function (e) {
var r = st.rect || card.getBoundingClientRect();
if (!r.width || !r.height) { return; }
var px = clamp((e.clientX - r.left) / r.width, 0, 1);
var py = clamp((e.clientY - r.top) / r.height, 0, 1);
st.try_ = (px - .5) * 2 * TILT;
st.trx = -(py - .5) * 2 * TILT;
card.style.setProperty('--gx', (px * 100).toFixed(1) + '%');
card.style.setProperty('--gy', (py * 100).toFixed(1) + '%');
addTask(stepTilt);
});
card.addEventListener('pointerleave', function () { st.hover = false; st.trx = 0; st.try_ = 0; st.tlift = 0; addTask(stepTilt); });
}
toArray('[data-tilt]').forEach(bindOneTilt);
toArray('.hero-cta .btn-primary').forEach(function (btn) {
var st = { x: 0, y: 0, tx: 0, ty: 0 };
var stepMag = function (dt) {
st.x = approach(st.x, st.tx, dt, 10);
st.y = approach(st.y, st.ty, dt, 10);
var done = Math.abs(st.x - st.tx) < .02 && Math.abs(st.y - st.ty) < .02;
if (done) { st.x = st.tx; st.y = st.ty; }
btn.style.transform = done ? '' : 'translate3d(' + st.x.toFixed(2) + 'px,' + st.y.toFixed(2) + 'px,0)';
return !done;
};
btn.addEventListener('pointermove', function (e) {
var r = btn.getBoundingClientRect();
st.tx = clamp((e.clientX - r.left - r.width / 2) * .18, -MAGNET, MAGNET);
st.ty = clamp((e.clientY - r.top - r.height / 2) * .3, -MAGNET, MAGNET);
addTask(stepMag);
});
btn.addEventListener('pointerleave', function () { st.tx = 0; st.ty = 0; addTask(stepMag); });
});
if (bgLayer) {
var bgX = 0, bgY = 0, bgTX = 0, bgTY = 0;
var stepBg = function (dt) {
bgX = approach(bgX, bgTX, dt, 4);
bgY = approach(bgY, bgTY, dt, 4);
var done = Math.abs(bgX - bgTX) < .02 && Math.abs(bgY - bgTY) < .02;
if (done) { bgX = bgTX; bgY = bgTY; }
bgLayer.style.transform = 'translate3d(' + bgX.toFixed(2) + 'px,' + bgY.toFixed(2) + 'px,0)';
return !done;
};
window.addEventListener('pointermove', function (e) {
bgTX = (e.clientX / window.innerWidth - .5) * 2 * -BGRANGE;
bgTY = (e.clientY / window.innerHeight - .5) * 2 * -BGRANGE;
addTask(stepBg);
}, { passive: true });
}
if (heroBg) {
var stepHeroBg = function (dt) {
bgPx.x = approach(bgPx.x, bgPx.tx || 0, dt, 4.5);
bgPx.y = approach(bgPx.y, bgPx.ty || 0, dt, 4.5);
var done = Math.abs(bgPx.x - (bgPx.tx || 0)) < .02 && Math.abs(bgPx.y - (bgPx.ty || 0)) < .02;
if (done) { bgPx.x = bgPx.tx || 0; bgPx.y = bgPx.ty || 0; }
heroBg.style.transform = 'translate3d(' + bgPx.x.toFixed(2) + 'px,' + bgPx.y.toFixed(2) + 'px,0) translateY(' + (8 * (heroLastP > 0 ? heroLastP : 0)).toFixed(2) + '%) scale(' + (1 + .18 * (heroLastP > 0 ? heroLastP : 0)).toFixed(4) + ')';
return !done;
};
window.addEventListener('pointermove', function (e) {
bgPx.tx = (e.clientX / window.innerWidth - .5) * 2 * HRANGE;
bgPx.ty = (e.clientY / window.innerHeight - .5) * 2 * HRANGE;
addTask(stepHeroBg);
}, { passive: true });
}
}
}
var onReducedChange = function () {
REDUCED = reducedMQ.matches;
if (!REDUCED) { return; }
if (starRAF) { cancelAnimationFrame(starRAF); starRAF = 0; }
if (typeof motionRAF === 'number' && motionRAF) { cancelAnimationFrame(motionRAF); motionRAF = 0; }
doc.documentElement.classList.remove('js-motion');
toArray('.enter, [data-stagger], .section-head, .test-head, .role-line').forEach(function (el) {
el.classList.add('is-in', 'is-done');
});
toArray('[data-stagger] > *').forEach(function (el) { el.classList.add('is-done'); });
toArray('[data-tilt], [data-hero-copy], [data-hero-window], [data-hero-bg], [data-bg-parallax], .hero-cta .btn-primary').forEach(function (el) {
el.classList.remove('is-tilting');
el.style.transform = '';
});
for (var hr = 0; hr < scrollHooks.length; hr++) {
if (scrollHooks[hr].reset) { scrollHooks[hr].reset(); }
}
};
if (reducedMQ.addEventListener) { reducedMQ.addEventListener('change', onReducedChange); }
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
var flip = function (btn) {
var next = root.getAttribute('data-theme') === 'light' ? 'dark' : 'light';
var commit = function () {
apply(next);
try { localStorage.setItem(KEY, next); } catch (e) { }
};
if (doc.startViewTransition && !REDUCED) {
var r = btn.getBoundingClientRect();
var cx = r.left + r.width / 2, cy = r.top + r.height / 2;
var far = Math.ceil(Math.sqrt(Math.pow(Math.max(cx, window.innerWidth - cx), 2) + Math.pow(Math.max(cy, window.innerHeight - cy), 2)));
var vt = doc.startViewTransition(commit);
vt.ready.then(function () {
root.animate(
{ clipPath: ['circle(0px at ' + cx + 'px ' + cy + 'px)', 'circle(' + far + 'px at ' + cx + 'px ' + cy + 'px)'] },
{ duration: 560, easing: 'cubic-bezier(.22,.61,.36,1)', pseudoElement: '::view-transition-new(root)' }
);
}).catch(function () { });
} else {
commit();
}
};
toggles.forEach(function (btn) {
btn.addEventListener('click', function () { flip(btn); });
});
window.addEventListener('storage', function (e) {
if (e.key === KEY) { apply(e.newValue); }
});
sync();
})();
(function () {
var PT_KEY = 'wkx2mbti.pt';
var root = doc.documentElement;
var reduceMQ = window.matchMedia ? window.matchMedia('(prefers-reduced-motion: reduce)') : null;
var isReduced = function () { return !!(reduceMQ && reduceMQ.matches); };
var nowMs = function () { return (window.performance && performance.now) ? performance.now() : Date.now(); };
var LEAVE_MS = 300;
var bar = doc.createElement('div');
bar.className = 'pt-bar';
bar.setAttribute('aria-hidden', 'true');
doc.body.appendChild(bar);
var barTimers = [];
function barLater(fn, ms) { barTimers.push(window.setTimeout(fn, ms)); }
function barStop() {
for (var i = 0; i < barTimers.length; i++) { clearTimeout(barTimers[i]); }
barTimers = [];
}
function barSet(p) { bar.style.transform = 'scaleX(' + Math.max(0, Math.min(1, p)).toFixed(4) + ')'; }
function barBegin() {
barStop();
bar.style.transition = 'none';
barSet(0);
root.classList.add('pt-loading');
bar.classList.add('is-on');
requestAnimationFrame(function () {
bar.style.transition = '';
barLater(function () { barSet(.16); }, 0);
barLater(function () { barSet(.46); }, 110);
});
}
function barComplete() {
barStop();
barSet(1);
barLater(function () {
bar.classList.remove('is-on');
root.classList.remove('pt-loading');
}, 250);
}
var leaving = false;
var navTimer = 0;
var veil = null;
function ensureVeil() {
if (veil) { return veil; }
veil = doc.createElement('div');
veil.className = 'pt-veil';
veil.setAttribute('aria-hidden', 'true');
veil.innerHTML = '<div class="pt-orb"><i class="pt-ring"></i><i class="pt-ring pt-ring-in"></i><i class="pt-core"></i></div><p class="pt-veil-label"></p>';
doc.body.appendChild(veil);
return veil;
}
var PAGE_LABEL = {
'index.html': '首页',
'types.html': '十六型人格',
'functions.html': '荣格八维',
'functions-test.html': '八维测试',
'functions-bank.html': '扩展题库',
'test.html': '人格测试',
'method.html': '方法论',
'404.html': '404'
};
function labelFor(a, url) {
var custom = a.getAttribute('data-pt-label');
if (custom) { return custom; }
try {
var segs = url.pathname.split('/');
var file = segs[segs.length - 1] || 'index.html';
if (segs[segs.length - 2] === 'type') {
var code = file.replace(/\.html$/, '').toUpperCase();
if (/^[EI][NS][TF][JP]$/.test(code)) { return code + ' · 类型档案'; }
}
if (PAGE_LABEL[file]) { return PAGE_LABEL[file]; }
} catch (e) { }
var text = (a.textContent || '').replace(/[\s→←↗↓↑·]+/g, ' ').trim();
return text ? text.slice(0, 14) : '下一页';
}
doc.addEventListener('click', function (e) {
if (!e.isTrusted || e.defaultPrevented) { return; }
if (e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) { return; }
if (isReduced()) { return; }
var a = e.target && e.target.closest ? e.target.closest('a[href]') : null;
if (!a) { return; }
if (a.hasAttribute('download') || a.hasAttribute('data-no-transition')) { return; }
if (a.closest && a.closest('[data-no-transition]')) { return; }
var target = a.getAttribute('target');
if (target && target !== '_self') { return; }
var raw = a.getAttribute('href');
if (!raw || raw.charAt(0) === '#') { return; }
if (/^(mailto:|tel:|javascript:|blob:|data:)/i.test(raw)) { return; }
var url;
try { url = new URL(a.href, location.href); } catch (err) { return; }
if (url.protocol !== location.protocol || url.host !== location.host) { return; }
if (url.pathname === location.pathname && url.search === location.search) { return; }
e.preventDefault();
if (leaving) { return; }
leaving = true;
var v = ensureVeil();
var lbl = v.querySelector('.pt-veil-label');
if (lbl) { lbl.textContent = '正在前往 · ' + labelFor(a, url); }
root.classList.remove('pt-boot');
void v.offsetWidth;
root.classList.add('pt-leaving');
barBegin();
barLater(function () { barSet(.86); }, 120);
var dest = url.href;
navTimer = window.setTimeout(function () {
navTimer = 0;
try { sessionStorage.setItem(PT_KEY, String(Date.now())); } catch (err) { }
window.location.href = dest;
}, LEAVE_MS);
});
window.addEventListener('pageshow', function (e) {
if (!e.persisted) { return; }
if (navTimer) { clearTimeout(navTimer); navTimer = 0; }
leaving = false;
barStop();
root.classList.remove('pt-leaving', 'pt-boot', 'pt-loading');
bar.classList.remove('is-on');
barSet(0);
try { sessionStorage.removeItem(PT_KEY); } catch (err) { }
});
window.addEventListener('pagehide', function () {
if (navTimer) { clearTimeout(navTimer); navTimer = 0; }
});
if (root.classList.contains('pt-boot')) {
var tBoot = nowMs();
var bootDone = false;
barBegin();
var finishBoot = function () {
if (bootDone || leaving) { return; }
bootDone = true;
barLater(function () {
if (leaving) { return; }
barSet(.92);
barComplete();
root.classList.remove('pt-boot');
}, Math.max(0, 760 - (nowMs() - tBoot)));
};
if (doc.readyState === 'complete') { finishBoot(); }
window.addEventListener('load', finishBoot, { once: true });
barLater(finishBoot, 1600);
} else {
var tLoad = nowMs();
var loadDone = false;
barBegin();
var finishLoad = function () {
if (loadDone || leaving) { return; }
loadDone = true;
barLater(function () {
if (leaving) { return; }
barSet(.92);
barComplete();
}, Math.max(0, 420 - (nowMs() - tLoad)));
};
if (doc.readyState === 'complete') { finishLoad(); }
window.addEventListener('load', finishLoad, { once: true });
barLater(finishLoad, 2200);
}
})();
(function () {
var h1 = doc.querySelector('.hero h1');
if (!h1) { return; }
var lines = toArray('.hero-line', h1);
if (!lines.length) { return; }
var probe = doc.createElement('canvas');
if (!(probe.getContext && probe.getContext('2d'))) { return; }
var CFG = { density: 4, flow: 0, trail: .42, force: 1 };
var MAX_PARTS = 6000;
var PAD_LARGE = 250, PAD_SMALL = 150;
var IDLE_GAP = 40;
var canvas = null, ctx = null;
var W = 0, H = 0, OW = 0, OH = 0, PAD = 0, SCALE = 1, SMALL = false;
var parts = [];
var colors = null;
var raf = 0, last = 0, lastPaint = 0, elapsed = 0, running = false, inView = false, dead = false;
var settled = false;
var idleBatch = null;
var ptr = { x: -9999, y: -9999, active: false };
var rings = [];
var rebuildTimer = 0, resizeTimer = 0;
var io = null, ro = null, mo = null;
function parseColor(raw) {
var s = (raw || '').trim();
var m = s.match(/^#([0-9a-f]{3,8})$/i);
if (m) {
var h = m[1];
if (h.length === 3 || h.length === 4) { h = h.charAt(0) + h.charAt(0) + h.charAt(1) + h.charAt(1) + h.charAt(2) + h.charAt(2); }
if (h.length >= 6) { return [parseInt(h.slice(0, 2), 16), parseInt(h.slice(2, 4), 16), parseInt(h.slice(4, 6), 16)]; }
}
m = s.match(/^rgba?\(\s*([\d.]+)[,\s]+([\d.]+)[,\s]+([\d.]+)/i);
if (m) { return [+m[1], +m[2], +m[3]]; }
return null;
}
function token(name, fallback) {
var v = getComputedStyle(doc.documentElement).getPropertyValue(name);
return parseColor(v) || fallback;
}
function lerpRGB(a, b, t) {
return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
}
function readColors() {
var ink = token('--ds-color-text-primary', [244, 240, 230]);
var accent = token('--ds-accent-300', [178, 237, 227]);
var azure = token('--ds-azure-400', [140, 195, 226]);
var gold = token('--ds-gold-400', [224, 183, 116]);
var grad = [];
for (var i = 0; i < 8; i++) {
var t = (i + .5) / 8;
grad.push(t <= .54 ? lerpRGB(accent, azure, t / .54) : lerpRGB(azure, gold, Math.min(1, (t - .54) / .46)));
}
colors = { ink: ink, accent: accent, azure: azure, gold: gold, grad: grad };
}
function isLight() { return doc.documentElement.getAttribute('data-theme') === 'light'; }
function rgba(c, a) {
var al = Math.max(0, Math.min(1, a));
return 'rgba(' + Math.round(c[0]) + ',' + Math.round(c[1]) + ',' + Math.round(c[2]) + ',' + al.toFixed(3) + ')';
}
function rasterize() {
if (!ctx) { return; }
var rect = h1.getBoundingClientRect();
if (rect.width < 2 || rect.height < 2) { return; }
SMALL = window.innerWidth < 640;
W = rect.width; H = rect.height;
PAD = SMALL ? PAD_SMALL : PAD_LARGE;
OW = W + PAD * 2; OH = H + PAD * 2;
SCALE = Math.min(1.5, window.devicePixelRatio || 1);
canvas.width = Math.max(1, Math.round(OW * SCALE));
canvas.height = Math.max(1, Math.round(OH * SCALE));
canvas.style.left = -PAD + 'px';
canvas.style.top = -PAD + 'px';
canvas.style.width = OW + 'px';
canvas.style.height = OH + 'px';
ctx.setTransform(SCALE, 0, 0, SCALE, 0, 0);
ctx.globalCompositeOperation = 'source-over';
ctx.clearRect(0, 0, OW, OH);
var off = doc.createElement('canvas');
off.width = canvas.width; off.height = canvas.height;
var octx = off.getContext('2d', { willReadFrequently: true });
octx.scale(SCALE, SCALE);
octx.fillStyle = '#ffffff';
octx.textBaseline = 'middle';
octx.textAlign = 'left';
var meta = [], fs = 94;
lines.forEach(function (span) {
var r = span.getBoundingClientRect();
var cs = getComputedStyle(span);
fs = parseFloat(cs.fontSize) || fs;
var x = PAD + r.left - rect.left;
var yc = PAD + r.top - rect.top + r.height / 2;
octx.font = cs.fontStyle + ' ' + cs.fontWeight + ' ' + cs.fontSize + ' ' + cs.fontFamily;
if ('letterSpacing' in octx) {
octx.letterSpacing = (cs.letterSpacing && cs.letterSpacing !== 'normal') ? cs.letterSpacing : '0px';
}
octx.fillText((span.textContent || '').trim(), x, yc);
meta.push({
left: x, right: x + r.width,
top: PAD + r.top - rect.top, bottom: PAD + r.bottom - rect.top,
accent: span.classList.contains('hero-line-accent')
});
});
var data = octx.getImageData(0, 0, off.width, off.height).data;
var inkDev = 0, i;
for (i = 3; i < data.length; i += 4) { if (data[i] > 120) { inkDev++; } }
if (!inkDev) { parts = []; return; }
var inkCss = inkDev / (SCALE * SCALE);
var stepCss = Math.min(3.2, Math.max(1.05, fs * CFG.density * .0055));
if (inkCss / (stepCss * stepCss) > MAX_PARTS) { stepCss = Math.sqrt(inkCss / MAX_PARTS); }
var dotR = Math.max(.62, Math.min(1.35, stepCss * .34));
parts = [];
for (var fy = stepCss * .5; fy < OH; fy += stepCss) {
var dyDev = Math.round(fy * SCALE);
if (dyDev >= off.height) { break; }
for (var fx = stepCss * .5; fx < OW; fx += stepCss) {
var dxDev = Math.round(fx * SCALE);
if (dxDev >= off.width) { break; }
if (data[(dyDev * off.width + dxDev) * 4 + 3] <= 120) { continue; }
var hx = fx, hy = fy;
var li = 0, bestD = Infinity, k, mm, d;
for (k = 0; k < meta.length; k++) {
mm = meta[k];
d = hy < mm.top ? mm.top - hy : (hy > mm.bottom ? hy - mm.bottom : 0);
if (d < bestD) { bestD = d; li = k; }
}
mm = meta[li];
var tt = 0;
if (mm.accent) { tt = Math.max(0, Math.min(1, (hx - mm.left) / Math.max(1, mm.right - mm.left))); }
parts.push({
hx: hx + (Math.random() - .5) * stepCss * .3,
hy: hy + (Math.random() - .5) * stepCss * .3,
x: hx + (Math.random() - .5) * 22,
y: hy + (Math.random() - .5) * 22,
vx: (Math.random() - .5) * .4,
vy: (Math.random() - .5) * .4,
seed: Math.random() * Math.PI * 2,
ease: .5 + Math.random() * .65,
r: dotR,
hot: 0,
accent: mm.accent,
g: Math.min(7, Math.floor(tt * 8))
});
}
}
idleBatch = null;
settled = false;
}
function burst(x, y) {
var R = Math.min(PAD - 12, Math.min(260, Math.max(180, window.innerWidth * .22)));
for (var i = 0; i < parts.length; i++) {
var p = parts[i];
var dx = p.x - x, dy = p.y - y;
var d = Math.sqrt(dx * dx + dy * dy) || 1;
if (d < R) {
var s = (1 - d / R) * 9 * CFG.force;
p.vx += (dx / d) * s;
p.vy += (dy / d) * s;
}
}
rings.push({ x: x, y: y, r0: 8, r1: R, t: elapsed });
if (rings.length > 4) { rings.shift(); }
idleBatch = null;
settled = false;
}
function step(dt) {
var damp = Math.pow(.865, dt);
var t = elapsed;
var breath = .5 + .5 * Math.sin(t * .62);
var flowAmp = CFG.flow ? (.048 + .09 * breath * breath) * CFG.flow : 0;
var R = SMALL ? 96 : 132;
var R2 = R * R;
var px = ptr.x, py = ptr.y, pOn = ptr.active;
var energy = 0;
for (var i = 0; i < parts.length; i++) {
var p = parts[i];
var ax = (p.hx - p.x) * .024;
var ay = (p.hy - p.y) * .024;
if (flowAmp) {
var a = Math.sin(p.hy * .0075 + t * .42 + p.seed) + Math.cos(p.hx * .006 - t * .31) + Math.sin((p.hx + p.hy) * .004 + t * .19);
var amp = flowAmp * p.ease;
ax += Math.cos(a * 1.15) * amp;
ay += Math.sin(a * 1.15) * amp;
}
if (pOn) {
var ddx = p.x - px, ddy = p.y - py;
var d2 = ddx * ddx + ddy * ddy;
if (d2 < R2 && d2 > .01) {
var dist = Math.sqrt(d2);
var f = 1 - dist / R;
var repel = f * f * 2.35 * CFG.force;
ax += (ddx / dist) * repel;
ay += (ddy / dist) * repel;
}
}
p.vx = (p.vx + ax * dt) * damp;
p.vy = (p.vy + ay * dt) * damp;
p.x += p.vx * dt;
p.y += p.vy * dt;
var v2 = p.vx * p.vx + p.vy * p.vy;
energy += v2;
if (v2 > 5.29) { p.hot = .14; }
else if (p.hot > 0) { p.hot = Math.max(0, p.hot - .016 * dt); }
}
return energy;
}
function buildBatch() {
var paths = { ink: null, hot: null };
var gpaths = [null, null, null, null, null, null, null, null];
for (var i = 0; i < parts.length; i++) {
var p = parts[i];
var path;
if (p.hot > 0) {
path = paths.hot || (paths.hot = new Path2D());
} else if (p.accent) {
path = gpaths[p.g] || (gpaths[p.g] = new Path2D());
} else {
path = paths.ink || (paths.ink = new Path2D());
}
var r = p.r * (p.vx * p.vx + p.vy * p.vy > 9 ? 1.25 : 1) * .92;
path.rect(p.x - r, p.y - r, r * 2, r * 2);
}
return { paths: paths, gpaths: gpaths };
}
function draw() {
if (!ctx) { return; }
var light = isLight();
var t = elapsed;
var pulse = .86 + .14 * Math.sin(t * .62 + .5);
ctx.setTransform(SCALE, 0, 0, SCALE, 0, 0);
ctx.globalCompositeOperation = 'destination-out';
ctx.fillStyle = 'rgba(0,0,0,' + CFG.trail + ')';
ctx.fillRect(0, 0, OW, OH);
ctx.globalCompositeOperation = light ? 'source-over' : 'lighter';
var batch;
if (settled) {
if (!idleBatch) { idleBatch = buildBatch(); }
batch = idleBatch;
} else {
batch = buildBatch();
}
var paths = batch.paths, gpaths = batch.gpaths;
var i;
var C = colors || { ink: [255, 255, 255], gold: [230, 194, 122], grad: [] };
if (paths.ink) { ctx.fillStyle = rgba(C.ink, (light ? .70 : .34) * pulse); ctx.fill(paths.ink); }
for (i = 0; i < 8; i++) {
if (!gpaths[i]) { continue; }
ctx.fillStyle = rgba(C.grad[i] || C.gold, (light ? .72 : .36) * pulse);
ctx.fill(gpaths[i]);
}
if (paths.hot) { ctx.fillStyle = rgba(C.gold, (light ? .74 : .40) * pulse); ctx.fill(paths.hot); }
for (i = rings.length - 1; i >= 0; i--) {
var rg = rings[i];
var k = (t - rg.t) / .75;
if (k >= 1) { rings.splice(i, 1); continue; }
var e = 1 - Math.pow(1 - k, 3);
ctx.beginPath();
ctx.arc(rg.x, rg.y, rg.r0 + (rg.r1 - rg.r0) * e, 0, Math.PI * 2);
ctx.lineWidth = 1.4 * (1 - k) + .3;
ctx.strokeStyle = rgba(C.gold, (1 - k) * .55);
ctx.stroke();
}
ctx.globalCompositeOperation = 'source-over';
}
function tick(now) {
raf = 0;
if (!running || REDUCED || doc.hidden || !inView || dead) { last = 0; return; }
if (settled && lastPaint && now - lastPaint < IDLE_GAP - 2) {
raf = requestAnimationFrame(tick);
return;
}
lastPaint = now;
var dt = last ? Math.min((now - last) / 16.667, 10) : 1;
if (dt <= 0) { dt = 1; }
last = now;
if (settled) {
elapsed += .016 * dt;
} else {
var n = Math.max(1, Math.ceil(dt)), sub = dt / n;
var energy = 0;
for (var s = 0; s < n; s++) { elapsed += .016 * sub; energy += step(sub); }
settled = !ptr.active && !rings.length && energy < .03;
}
draw();
raf = requestAnimationFrame(tick);
}
function kick() {
if (raf || !running || REDUCED || doc.hidden || !inView || dead) { return; }
last = 0;
lastPaint = 0;
raf = requestAnimationFrame(tick);
}
function localXY(e) {
var r = canvas.getBoundingClientRect();
return { x: (e.clientX - r.left) * (OW / Math.max(1, r.width)), y: (e.clientY - r.top) * (OH / Math.max(1, r.height)) };
}
function onMove(e) { var q = localXY(e); ptr.x = q.x; ptr.y = q.y; ptr.active = true; idleBatch = null; settled = false; }
function onDown(e) { var q = localXY(e); ptr.x = q.x; ptr.y = q.y; ptr.active = true; idleBatch = null; settled = false; burst(q.x, q.y); }
function onLeave() { ptr.active = false; ptr.x = -9999; ptr.y = -9999; }
function onVis() {
if (doc.hidden) { if (raf) { cancelAnimationFrame(raf); raf = 0; } last = 0; lastPaint = 0; }
else { kick(); }
}
function onResize() {
clearTimeout(resizeTimer);
resizeTimer = setTimeout(function () { rasterize(); kick(); }, 180);
}
function destroy() {
dead = true;
running = false;
if (raf) { cancelAnimationFrame(raf); raf = 0; }
clearTimeout(rebuildTimer);
clearTimeout(resizeTimer);
if (io) { io.disconnect(); io = null; }
if (ro) { ro.disconnect(); ro = null; }
if (mo) { mo.disconnect(); mo = null; }
doc.removeEventListener('visibilitychange', onVis);
window.removeEventListener('resize', onResize);
h1.removeEventListener('pointermove', onMove);
h1.removeEventListener('pointerdown', onDown);
h1.removeEventListener('pointerleave', onLeave);
h1.removeEventListener('pointercancel', onLeave);
if (canvas && canvas.parentNode) { canvas.parentNode.removeChild(canvas); }
canvas = null; ctx = null; parts = []; rings = [];
ptr.active = false;
h1.classList.remove('is-breath-type');
}
function setup() {
dead = false;
canvas = doc.createElement('canvas');
canvas.className = 'hero-particle';
canvas.setAttribute('aria-hidden', 'true');
h1.insertBefore(canvas, h1.firstChild);
ctx = canvas.getContext('2d');
h1.classList.add('is-breath-type');
readColors();
running = true;
inView = true;
rasterize();
h1.addEventListener('pointermove', onMove);
h1.addEventListener('pointerdown', onDown);
h1.addEventListener('pointerleave', onLeave);
h1.addEventListener('pointercancel', onLeave);
if ('IntersectionObserver' in window) {
io = new IntersectionObserver(function (es) {
inView = es[es.length - 1].isIntersecting;
if (inView) { kick(); }
}, { rootMargin: '80px' });
io.observe(h1);
}
if ('ResizeObserver' in window) {
ro = new ResizeObserver(function () {
clearTimeout(rebuildTimer);
rebuildTimer = setTimeout(function () { rasterize(); kick(); }, 180);
});
ro.observe(h1);
} else {
window.addEventListener('resize', onResize);
}
mo = new MutationObserver(function () { readColors(); });
mo.observe(doc.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
doc.addEventListener('visibilitychange', onVis);
kick();
if (doc.fonts && doc.fonts.ready && doc.fonts.ready.then) {
doc.fonts.ready.then(function () { if (!dead) { rasterize(); kick(); } });
}
}
if (!REDUCED) {
var bootBreath = function () { if (!REDUCED && !canvas) { setup(); } };
if (window.requestAnimationFrame) {
requestAnimationFrame(function () { setTimeout(bootBreath, 0); });
} else {
setTimeout(bootBreath, 0);
}
}
if (reducedMQ.addEventListener) {
reducedMQ.addEventListener('change', function () {
if (reducedMQ.matches) { destroy(); }
else if (!canvas) { setup(); }
});
}
})();
(function () {
var docMain = doc.querySelector('.doc-main');
var introBlock = doc.querySelector('.intro-block');
if (!docMain || !introBlock) { return; }
var CKEY = 'wkx2mbti.clips.v1';
var CMAX = 500;
function clean(s) { return String(s || '').replace(/\s+\n/g, '\n').trim(); }
var codeEl = doc.querySelector('.type-hero .code');
var code = codeEl ? codeEl.textContent.trim() : '';
var mPath = location.pathname.match(/type\/([^\/]+)\.html$/i);
var slug = mPath ? decodeURIComponent(mPath[1]) : (code.toLowerCase());
if (!code) { return; }
function lsRead() {
try {
var v = JSON.parse(localStorage.getItem(CKEY) || '[]');
return Object.prototype.toString.call(v) === '[object Array]' ? v : [];
} catch (e) { return []; }
}
function lsWrite(list) {
try { localStorage.setItem(CKEY, JSON.stringify(list.slice(0, CMAX))); return true; }
catch (e) { return false; }
}
var inlineBtns = [];
function clipIdFor(anchor) { return code + '|' + anchor; }
function syncInlineBtns() {
var list = lsRead(), has = {};
list.forEach(function (c) { if (c && c.id) { has[c.id] = true; } });
inlineBtns.forEach(function (rec) {
var on = !!has[rec.cid];
rec.btn.classList.toggle('is-clipped', on);
rec.btn.setAttribute('aria-pressed', on ? 'true' : 'false');
rec.btn.textContent = on ? '★ 已摘抄' : '☆ 摘抄';
});
}
function makeBar(targetEl, info) {
var id = targetEl.id || info.anchor;
targetEl.id = id;
var bar = doc.createElement('div');
bar.className = 'clip-bar';
var btn = doc.createElement('button');
btn.type = 'button';
btn.className = 'clip-btn';
btn.textContent = '☆ 摘抄';
btn.setAttribute('aria-pressed', 'false');
btn.setAttribute('aria-label', '摘抄：' + info.sec_title);
bar.appendChild(btn);
targetEl.parentNode.insertBefore(bar, targetEl.nextSibling);
var rec = { cid: clipIdFor(id), btn: btn };
inlineBtns.push(rec);
btn.addEventListener('click', function () {
var list = lsRead();
var cid = clipIdFor(id);
var idx = -1;
for (var i = 0; i < list.length; i++) { if (list[i] && list[i].id === cid) { idx = i; break; } }
if (idx >= 0) {
list.splice(idx, 1);
if (lsWrite(list)) { showToast('已移除这条摘抄。', false); }
else { showToast('当前浏览器不允许写入本地存储。', true); }
} else {
list.unshift({
id: cid, type: code, slug: slug, anchor: id,
section: info.section, sec_title: info.sec_title, kind: info.kind,
text: info.text(), note: '', ts: Date.now()
});
if (lsWrite(list)) { showToast('已摘抄到本机。', true); }
else { showToast('摘抄失败：本地存储不可用或已满。', true); }
}
syncInlineBtns();
});
}
toArray('.intro-item', introBlock).forEach(function (item, i) {
var h = item.querySelector('h3');
var heading = h ? h.textContent.trim() : '';
makeBar(item, {
anchor: 'clip-intro-' + i,
section: 'intro',
sec_title: heading ? ('中文导读 · ' + heading) : '中文导读',
kind: 'zh_intro',
text: function () {
return toArray('p', item).map(function (p) { return p.textContent.trim(); }).filter(Boolean).join('\n\n');
}
});
});
toArray('.sec[id^="s-"]', docMain).forEach(function (sec) {
var lead = sec.querySelector('.prose-lead');
if (!lead) { return; }
var key = sec.id.slice(2);
var titleEl = sec.querySelector('.sec-title .zh');
var titleZh = titleEl ? titleEl.textContent.trim() : key;
makeBar(lead, {
anchor: 'clip-lead-' + key,
section: key,
sec_title: titleZh,
kind: 'zh_lead',
text: function () { return lead.textContent.trim(); }
});
});
syncInlineBtns();
var toastEl = null, toastTimer = 0;
function showToast(msg, withLink) {
if (!toastEl) {
toastEl = doc.createElement('div');
toastEl.className = 'clip-toast';
toastEl.setAttribute('role', 'status');
doc.body.appendChild(toastEl);
}
toastEl.innerHTML = '';
var span = doc.createElement('span');
span.textContent = msg + (withLink ? ' ' : '');
toastEl.appendChild(span);
if (withLink) {
var a = doc.createElement('a');
a.href = '../archive.html#clips';
a.textContent = '去档案室写备注 →';
toastEl.appendChild(a);
}
toastEl.classList.add('is-show');
window.clearTimeout(toastTimer);
toastTimer = window.setTimeout(function () { toastEl.classList.remove('is-show'); }, withLink ? 4600 : 2400);
}
var pop = doc.createElement('div');
pop.className = 'clip-sel-pop';
pop.hidden = true;
pop.innerHTML = '<button type="button" class="clip-sel-btn">☆ 摘抄选中内容</button>';
doc.body.appendChild(pop);
var pendingSel = null;
function hidePop() { pop.hidden = true; pendingSel = null; }
function inspectSelection() {
var sel = window.getSelection();
if (!sel || sel.rangeCount < 1 || sel.isCollapsed) { hidePop(); return; }
var txt = clean(sel.toString());
if (txt.length < 6 || txt.length > 6000) { hidePop(); return; }
var an = sel.anchorNode;
var el = an ? (an.nodeType === 1 ? an : an.parentElement) : null;
if (!el || !el.closest || !el.closest('.prose, .intro-block')) { hidePop(); return; }
if (el.closest('.clip-bar, .prose-lead')) {
if (el.closest('.clip-bar')) { hidePop(); return; }
}
var range = sel.getRangeAt(0);
var rect = range.getBoundingClientRect();
if (!rect || (!rect.width && !rect.height)) { hidePop(); return; }
var secEl = el.closest('.sec');
var key = secEl ? secEl.id.slice(2) : 'intro';
var tEl = secEl ? secEl.querySelector('.sec-title .zh') : null;
var secTitle = tEl ? tEl.textContent.trim() : '中文导读';
var anchor = secEl ? secEl.id : (el.closest('.intro-item') && el.closest('.intro-item').id) || 'intro';
var kind = el.closest('.prose-en') ? 'en_sel' : (el.closest('.prose-lead') ? 'zh_lead' : 'zh_intro');
var container = el.closest('.sec, .intro-item');
var secId = container && container.id ? container.id : anchor;
pendingSel = { text: txt.slice(0, 6000), section: key, sec_title: secTitle, anchor: secId, kind: kind };
pop.hidden = false;
var pw = pop.offsetWidth || 140;
var left = Math.max(10, Math.min(window.innerWidth - pw - 10, rect.left + rect.width / 2 - pw / 2));
var top = rect.top - 46;
if (top < 10) { top = Math.min(window.innerHeight - 52, rect.bottom + 10); }
pop.style.left = Math.round(left) + 'px';
pop.style.top = Math.round(top) + 'px';
}
doc.addEventListener('mouseup', function (e) {
if (pop.contains(e.target)) { return; }
window.setTimeout(inspectSelection, 12);
});
doc.addEventListener('keyup', function (e) {
if (e.key === 'Shift' || e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
window.setTimeout(inspectSelection, 12);
}
});
window.addEventListener('scroll', function () { if (!pop.hidden) { hidePop(); } }, { passive: true });
doc.addEventListener('mousedown', function (e) {
if (!pop.hidden && !pop.contains(e.target)) {
window.setTimeout(function () {
var sel = window.getSelection();
if (!sel || sel.isCollapsed) { hidePop(); }
}, 30);
}
});
function doSaveSelection() {
if (!pendingSel) { hidePop(); return; }
var h = 0, s = pendingSel.text;
for (var i = 0; i < s.length; i++) { h = ((h << 5) - h + s.charCodeAt(i)) | 0; }
var cid = code + '|sel|' + Math.abs(h) + '|' + pendingSel.anchor;
var list = lsRead();
for (var k = 0; k < list.length; k++) {
if (list[k] && list[k].id === cid) {
hidePop();
showToast('这段文字已经在你的摘抄里了。', true);
return;
}
}
list.unshift({
id: cid, type: code, slug: slug, anchor: pendingSel.anchor,
section: pendingSel.section, sec_title: pendingSel.sec_title, kind: pendingSel.kind,
text: pendingSel.text, note: '', ts: Date.now()
});
var ok = lsWrite(list);
var sel = window.getSelection();
if (sel && sel.removeAllRanges) { sel.removeAllRanges(); }
hidePop();
if (ok) { showToast('已摘抄选中文段。', true); }
else { showToast('摘抄失败：本地存储不可用或已满。', false); }
}
var popBtn = pop.querySelector('.clip-sel-btn');
popBtn.addEventListener('mousedown', function (e) { e.preventDefault(); });
popBtn.addEventListener('click', doSaveSelection);
var JUMP_KEY = 'wkx2mbti.clipJump.v1';
function takeJumpToken(hash) {
try {
var raw = window.sessionStorage.getItem(JUMP_KEY);
if (!raw) { return null; }
var t = JSON.parse(raw);
if (!t || t.hash !== hash || (Date.now() - (t.ts || 0)) > 15000) { return null; }
window.sessionStorage.removeItem(JUMP_KEY);
return t;
} catch (e) { return null; }
}
function expandEnglish() {
toArray('.prose[data-zh-only]', doc).forEach(function (p) { p.setAttribute('data-zh-only', 'false'); });
var zt = doc.querySelector('[data-zh-toggle]');
if (zt) { zt.setAttribute('aria-pressed', 'false'); zt.textContent = '中文速览'; }
}
function flashHashTarget() {
var raw = location.hash || '';
if (raw.length < 2) { return; }
var id = raw.slice(1);
try { id = decodeURIComponent(id); } catch (e) { }
var flashEl = null;
if (id.indexOf('clip-') === 0) {
flashEl = doc.getElementById(id);
} else if (id.indexOf('s-') === 0) {
var tok = takeJumpToken(raw);
if (!tok) { return; }
if (tok.en) { expandEnglish(); }
var sec = doc.getElementById(id);
if (sec) {
flashEl = tok.en ? (sec.querySelector('.prose-en p') || sec) : (sec.querySelector('.prose-lead') || sec);
}
}
if (!flashEl) { return; }
var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
flashEl.classList.remove('clip-flash');
flashEl.scrollIntoView({ block: 'center', behavior: reduce ? 'auto' : 'smooth' });
window.setTimeout(function () { flashEl.classList.add('clip-flash'); }, reduce ? 0 : 180);
window.setTimeout(function () { flashEl.classList.remove('clip-flash'); }, 2800);
}
window.addEventListener('hashchange', flashHashTarget);
window.setTimeout(flashHashTarget, 160);
})();
(function () {
function mqListen(mq, fn) {
if (mq.addEventListener) { mq.addEventListener('change', fn); }
else if (mq.addListener) { mq.addListener(fn); }
}
function pad2(n) { return n < 10 ? '0' + n : String(n); }
function signed(n) { return (n >= 0 ? '+' : '') + Math.round(n); }
(function () {
var px = doc.querySelector('[data-px]');
if (!px) { return; }
var pin = px.querySelector('[data-px-pin]');
var layers = toArray('[data-k], [data-x]', pin);
var halo = px.querySelector('[data-px-halo]');
var title = px.querySelector('.px-title');
var dial = px.querySelector('[data-px-dial]');
var pctEl = px.querySelector('[data-px-pct]');
var readEl = px.querySelector('[data-px-read]');
var chapters = toArray('[data-px-chapter]', px);
var steps = toArray('[data-px-step]', px);
var fnNodes = toArray('[data-px-fn]', px);
var fnChips = toArray('[data-px-chip]', px);
var CH_AT = [0.26, 0.52, 0.78];
var STEP_AT = [0.13, 0.39, 0.65, 0.89];
var pxTop = 0, pxTotal = 1, pxLast = -1, pxMeasured = false, pxDamp = 1;
var curP = 0.5, curCh = -1, curLit = -1;
var ptrX = 0, ptrY = 0, ptrTX = 0, ptrTY = 0, ptrRAF = 0, ptrLast = 0;
function measurePx() {
var r = px.getBoundingClientRect();
pxTop = r.top + (window.scrollY || window.pageYOffset || 0);
pxTotal = Math.max(1, px.offsetHeight - window.innerHeight);
pxDamp = window.innerWidth < 760 ? 0.45 : 1;
pxLast = -1;
pxMeasured = true;
}
function applyPx(p, ex, ey) {
var e2 = (p - 0.5) * 2;
for (var i = 0; i < layers.length; i++) {
var el = layers[i];
var ky = parseFloat(el.getAttribute('data-k')) || 0;
var kx = parseFloat(el.getAttribute('data-x')) || 0;
var ty = -e2 * ky + ey * ky * 0.075;
var tx = e2 * kx * pxDamp + ex * (kx || ky) * 0.075;
el.style.transform = !kx && Math.abs(tx) < 0.05
? 'translate3d(0,' + ty.toFixed(1) + 'px,0)'
: 'translate3d(' + tx.toFixed(1) + 'px,' + ty.toFixed(1) + 'px,0)';
}
if (halo) {
halo.style.transform = 'translate3d(' + (-e2 * 34 - ex * 30).toFixed(1) + 'px,'
+ (-e2 * 86 - ey * 22).toFixed(1) + 'px,0)';
}
if (title) {
title.style.transform = 'translate3d(' + (ex * 4).toFixed(1) + 'px,'
+ (-e2 * 22 + ey * 3).toFixed(1) + 'px,0)';
}
if (dial) { dial.style.strokeDashoffset = (100 - p * 100).toFixed(2); }
if (pctEl) { pctEl.textContent = pad2(Math.round(p * 100)) + '%'; }
if (readEl) {
readEl.textContent = '远 ' + signed(e2 * 52) + ' · 中 ' + signed(e2 * 96) + ' · 近 ' + signed(e2 * 140) + ' · 前 ' + signed(e2 * 184) + ' px';
}
}
function setChapter(ch) {
if (ch === curCh) { return; }
curCh = ch;
for (var c = 0; c < chapters.length; c++) {
if (c === ch) { chapters[c].classList.add('is-active'); }
else { chapters[c].classList.remove('is-active'); }
}
for (var s = 0; s < steps.length; s++) {
if (s === ch) { steps[s].setAttribute('aria-current', 'true'); }
else { steps[s].removeAttribute('aria-current'); }
}
}
function setLit(n) {
if (n === curLit) { return; }
curLit = n;
for (var f = 0; f < fnNodes.length; f++) { fnNodes[f].classList.toggle('is-lit', f < n); }
for (var g = 0; g < fnChips.length; g++) { fnChips[g].classList.toggle('is-lit', g < n); }
}
function resetPx() {
layers.forEach(function (el) { el.style.transform = ''; });
if (halo) { halo.style.transform = ''; }
if (title) { title.style.transform = ''; }
if (dial) { dial.style.strokeDashoffset = '100'; }
if (ptrRAF) { cancelAnimationFrame(ptrRAF); ptrRAF = 0; }
ptrX = ptrTX = ptrY = ptrTY = 0;
curCh = -1; curLit = -1;
setChapter(0); setLit(0);
pxLast = -1;
}
function updatePx(y) {
if (REDUCED || !MOTION) { return; }
if (y + window.innerHeight < pxTop || y > pxTop + px.offsetHeight) { return; }
var p = clamp((y - pxTop) / pxTotal, 0, 1);
if (Math.abs(p - pxLast) < 0.0001) { return; }
pxLast = p;
curP = p;
applyPx(p, ptrX, ptrY);
setChapter(p < CH_AT[0] ? 0 : p < CH_AT[1] ? 1 : p < CH_AT[2] ? 2 : 3);
var lit = 0;
if (p >= CH_AT[0]) {
lit = p < CH_AT[1] ? Math.min(8, Math.floor((p - CH_AT[0]) / (CH_AT[1] - CH_AT[0]) * 8) + 1) : 8;
}
setLit(lit);
}
function ptrFrame(ts) {
ptrRAF = 0;
if (REDUCED || !MOTION || !pxMeasured) { ptrLast = 0; return; }
var dt = ptrLast ? Math.min(80, Math.max(8, ts - ptrLast)) : 16.7;
ptrLast = ts;
var k = 1 - Math.pow(0.86, dt / 16.7);
ptrX += (ptrTX - ptrX) * k;
ptrY += (ptrTY - ptrY) * k;
var settled = Math.abs(ptrX - ptrTX) < 0.002 && Math.abs(ptrY - ptrTY) < 0.002;
if (settled) { ptrX = ptrTX; ptrY = ptrTY; }
var y = window.scrollY || window.pageYOffset || 0;
if (y + window.innerHeight > pxTop && y < pxTop + px.offsetHeight) { applyPx(curP, ptrX, ptrY); }
if (!settled) { ptrRAF = requestAnimationFrame(ptrFrame); } else { ptrLast = 0; }
}
function wakePtr() {
if (!ptrRAF && !REDUCED && MOTION) { ptrLast = 0; ptrRAF = requestAnimationFrame(ptrFrame); }
}
if (MOTION) {
px.addEventListener('pointermove', function (e) {
if (e.pointerType === 'touch') { return; }
ptrTX = clamp((e.clientX / window.innerWidth - 0.5) * 2, -1, 1);
ptrTY = clamp((e.clientY / window.innerHeight - 0.5) * 2, -1, 1);
wakePtr();
}, { passive: true });
px.addEventListener('pointerleave', function () { ptrTX = 0; ptrTY = 0; wakePtr(); });
}
steps.forEach(function (btn) {
btn.addEventListener('click', function () {
var idx = clamp(parseInt(btn.getAttribute('data-px-step'), 10) || 0, 0, STEP_AT.length - 1);
if (!pxMeasured) { measurePx(); }
var y = Math.round(pxTop + pxTotal * STEP_AT[idx]);
if (!MOTION || REDUCED) { window.scrollTo(0, y); }
else { window.scrollTo({ top: y, behavior: 'smooth' }); }
});
});
scrollHooks.push({ measure: measurePx, update: updatePx, reset: resetPx });
})();
(function () {
var shell = doc.querySelector('.snap-shell');
if (!shell) { return; }
var slides = toArray('[data-snap-slide]', shell);
var dots = toArray('.sn-dot', shell);
if (!slides.length) { return; }
var root = doc.documentElement;
var snapMQ = window.matchMedia('(min-width: 980px) and (prefers-reduced-motion: no-preference)');
var active = -2;
var setActive = function (idx) {
if (idx === active) { return; }
active = idx;
for (var i = 0; i < dots.length; i++) {
if (i === idx) { dots[i].setAttribute('aria-current', 'true'); }
else { dots[i].removeAttribute('aria-current'); }
}
shell.classList.toggle('is-live', idx >= 0 && root.classList.contains('snap-on'));
};
var syncMode = function () {
var on = snapMQ.matches;
root.classList.toggle('snap-on', on);
if (!on) { setActive(-1); }
};
mqListen(snapMQ, syncMode);
syncMode();
if ('IntersectionObserver' in window) {
var ratios = {};
var snapIO = new IntersectionObserver(function (entries) {
for (var i = 0; i < entries.length; i++) {
var idx = parseInt(entries[i].target.getAttribute('data-snap-idx'), 10);
ratios[idx] = entries[i].isIntersecting ? entries[i].intersectionRatio : 0;
}
var best = -1, bestR = 0.0001;
for (var k = 0; k < slides.length; k++) {
if ((ratios[k] || 0) > bestR) { bestR = ratios[k]; best = k; }
}
setActive(best);
}, { rootMargin: '-36% 0px -36% 0px', threshold: [0, 0.05, 0.1, 0.15, 0.2, 0.25, 0.3] });
slides.forEach(function (s, i) {
s.setAttribute('data-snap-idx', String(i));
snapIO.observe(s);
});
}
dots.forEach(function (dot) {
dot.addEventListener('click', function () {
var idx = parseInt(dot.getAttribute('data-snap-i'), 10) || 0;
var s = slides[idx];
if (!s) { return; }
var y = Math.round(s.getBoundingClientRect().top + (window.scrollY || window.pageYOffset || 0));
if (REDUCED) { window.scrollTo(0, y); }
else { window.scrollTo({ top: y, behavior: 'smooth' }); }
});
});
scrollHooks.push({
reset: function () {
root.classList.remove('snap-on');
shell.classList.remove('is-live');
setActive(-1);
}
});
})();
(function () {
var hs = doc.querySelector('[data-hs]');
if (!hs) { return; }
var pin = hs.querySelector('.hs-pin');
var track = hs.querySelector('[data-hs-track]');
if (!pin || !track) { return; }
var fnCards = toArray('.hs-fn', track);
var numEl = hs.querySelector('[data-hs-num]');
var barEl = hs.querySelector('[data-hs-bar]');
var hsMQ = window.matchMedia('(min-width: 761px) and (prefers-reduced-motion: no-preference)');
var hsMax = 0, hsTop = 0, hsLast = -1, hsCenters = [], hsQueued = false, hsNumCur = '';
function setNum(idx) {
var n = pad2(clamp(idx + 1, 1, Math.max(1, fnCards.length)));
if (n !== hsNumCur) { hsNumCur = n; if (numEl) { numEl.textContent = n; } }
}
function measureHs() {
if (!hs.classList.contains('is-pinned')) { return; }
hsTop = hs.getBoundingClientRect().top + (window.scrollY || window.pageYOffset || 0);
hsLast = -1;
}
function layoutHs() {
hsQueued = false;
if (!hsMQ.matches) {
hs.classList.remove('is-pinned');
hs.style.height = '';
track.style.transform = '';
hsMax = 0; hsLast = -1; hsCenters = [];
return;
}
if (!hs.classList.contains('is-pinned')) { hs.classList.add('is-pinned'); }
track.style.transform = '';
hsMax = Math.max(0, Math.round(track.scrollWidth - window.innerWidth));
hsCenters = fnCards.map(function (c) {
var r = c.getBoundingClientRect();
return r.left + r.width / 2;
});
var h = Math.round(window.innerHeight + hsMax) + 'px';
if (hs.style.height !== h) { hs.style.height = h; }
measureHs();
measureScroll();
queueScroll();
}
function scheduleHs() {
if (hsQueued) { return; }
hsQueued = true;
requestAnimationFrame(layoutHs);
}
function resetHs() {
hs.classList.remove('is-pinned');
hs.style.height = '';
track.style.transform = '';
if (barEl) { barEl.style.transform = 'scaleX(0)'; }
hsMax = 0; hsLast = -1; hsCenters = [];
scheduleHs();
}
function updateHs(y) {
if (!hsMax || !hs.classList.contains('is-pinned') || REDUCED) { return; }
var p = clamp((y - hsTop) / hsMax, 0, 1);
if (Math.abs(p - hsLast) < 0.0001) { return; }
hsLast = p;
track.style.transform = 'translate3d(' + (-p * hsMax).toFixed(1) + 'px,0,0)';
if (barEl) { barEl.style.transform = 'scaleX(' + p.toFixed(4) + ')'; }
if (fnCards.length) {
var center = p * hsMax + window.innerWidth / 2;
var best = 0, bestD = Infinity;
for (var i = 0; i < hsCenters.length; i++) {
var d = Math.abs(hsCenters[i] - center);
if (d < bestD) { bestD = d; best = i; }
}
setNum(best);
}
}
mqListen(hsMQ, function () {
if (!hsMQ.matches) {
hs.classList.remove('is-pinned');
hs.style.height = '';
track.style.transform = '';
hsMax = 0;
}
scheduleHs();
});
window.addEventListener('resize', scheduleHs);
window.addEventListener('load', scheduleHs);
if (doc.fonts && doc.fonts.ready && doc.fonts.ready.then) {
doc.fonts.ready.then(scheduleHs).catch(function () {});
}
if ('ResizeObserver' in window) {
try { new ResizeObserver(scheduleHs).observe(track); } catch (e) { }
}
track.addEventListener('focusin', function (e) {
if (!hsMax || !hs.classList.contains('is-pinned')) { return; }
var card = e.target && e.target.closest ? e.target.closest('.hs-card') : null;
if (!card) { return; }
var r = card.getBoundingClientRect();
if (r.left >= 0 && r.right <= window.innerWidth) { return; }
var y = window.scrollY || window.pageYOffset || 0;
var p = clamp((y - hsTop) / hsMax, 0, 1);
var naturalCenter = r.left + r.width / 2 + p * hsMax;
var np = clamp((naturalCenter - window.innerWidth / 2) / hsMax, 0, 1);
window.scrollTo(0, Math.round(hsTop + np * hsMax));
});
scrollHooks.push({ measure: measureHs, update: updateHs, reset: resetHs });
scheduleHs();
})();
})();
})();
