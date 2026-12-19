'use strict';

/* jungian-bank.js — 荣格八维扩展题库：切换题库 / 题干搜索 / 功能标签开关
   纯本地交互，不发请求。无 JS 时 9 套题目全部平铺可读。 */

(function () {
  var root = document.getElementById('jb-bank');
  if (!root) { return; }

  var tabs = Array.prototype.slice.call(root.querySelectorAll('.jb-tab'));
  var sets = Array.prototype.slice.call(root.querySelectorAll('.jb-set'));
  var search = document.getElementById('jb-search');
  var traitBox = document.getElementById('jb-traits');
  var matchEl = document.getElementById('jb-match');
  var active = sets.length ? sets[0].getAttribute('data-set') : '';
  var query = '';

  function setById(id) {
    for (var i = 0; i < sets.length; i++) {
      if (sets[i].getAttribute('data-set') === id) { return sets[i]; }
    }
    return null;
  }

  function applyFilter() {
    var sec = setById(active);
    if (!sec) { return; }
    var items = Array.prototype.slice.call(sec.querySelectorAll('.jb-item'));
    var q = query.trim().toLowerCase();
    var shown = 0;
    items.forEach(function (li) {
      var hit = !q || (li.textContent || '').toLowerCase().indexOf(q) !== -1;
      li.hidden = !hit;
      if (hit) { shown += 1; }
    });
    if (matchEl) {
      if (q) {
        matchEl.textContent = '当前题库匹配 ' + shown + ' / ' + items.length + ' 题';
      } else {
        matchEl.textContent = '当前题库共 ' + items.length + ' 题';
      }
    }
  }

  function selectSet(id) {
    active = id;
    tabs.forEach(function (btn) {
      var on = btn.getAttribute('data-set') === id;
      btn.setAttribute('aria-selected', on ? 'true' : 'false');
      btn.classList.toggle('is-active', on);
    });
    sets.forEach(function (sec) {
      sec.hidden = sec.getAttribute('data-set') !== id;
    });
    applyFilter();
  }

  tabs.forEach(function (btn) {
    btn.addEventListener('click', function () {
      selectSet(btn.getAttribute('data-set'));
    });
  });

  if (search) {
    search.addEventListener('input', function () {
      query = search.value || '';
      applyFilter();
    });
  }

  if (traitBox) {
    traitBox.addEventListener('change', function () {
      root.classList.toggle('show-traits', traitBox.checked);
    });
  }

  if (active) { selectSet(active); }
})();