/* surface-toc-v1.js: a sticky "On this page" bar for long pages.
 * Opt-in with <body class="surface has-surface-toc">. Builds the list from the page's
 * numbered section titles (main > .section-wrap > h2.section-title), so the numbers
 * match the chips in the headers. No dependencies; does nothing if fewer than four. */
(function () {
  'use strict';
  if (!document.body.classList.contains('has-surface-toc')) return;
  var titles = Array.prototype.slice.call(document.querySelectorAll('main > .section-wrap > h2.section-title'));
  if (titles.length < 4) return;

  var used = {};
  var items = titles.map(function (h, i) {
    var sec = h.parentElement;
    var text = h.textContent.replace(/\s+/g, ' ').replace(/[.:]$/, '').trim();
    if (!sec.id) {
      var slug = text.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '').slice(0, 48) || 'section';
      var id = slug, n = 2;
      while (used[id] || document.getElementById(id)) id = slug + '-' + n++;
      sec.id = id;
    }
    used[sec.id] = true;
    var num = (i < 9 ? '0' : '') + (i + 1);
    return { id: sec.id, text: text, num: num, el: sec };
  });

  var nav = document.createElement('div');
  nav.setAttribute('role', 'navigation');
  nav.className = 'surface-toc';
  nav.setAttribute('aria-label', 'On this page');
  var html = '<div class="surface-toc__bar"><div class="surface-toc__inner">' +
    '<button type="button" class="surface-toc__btn" aria-expanded="false" aria-controls="surface-toc-list">' +
    '<span class="surface-toc__label">On this page</span>' +
    '<span class="surface-toc__current" aria-hidden="true"></span>' +
    '<svg class="surface-toc__chev" width="14" height="14" viewBox="0 0 14 14" aria-hidden="true"><path d="M3 5l4 4 4-4" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>' +
    '</button></div><span class="surface-toc__progress" aria-hidden="true"></span></div>' +
    '<ol id="surface-toc-list" class="surface-toc__list" hidden>';
  items.forEach(function (it) {
    html += '<li><a href="#' + it.id + '"><span class="surface-toc__n">' + it.num + '</span>' +
      it.text.replace(/&/g, '&amp;').replace(/</g, '&lt;') + '</a></li>';
  });
  html += '</ol>';
  nav.innerHTML = html;
  document.body.appendChild(nav);

  var btn = nav.querySelector('.surface-toc__btn');
  var list = nav.querySelector('.surface-toc__list');
  var current = nav.querySelector('.surface-toc__current');
  var progress = nav.querySelector('.surface-toc__progress');
  var links = Array.prototype.slice.call(list.querySelectorAll('a'));
  var topNav = document.querySelector('body > nav:not(.breadcrumb-nav)');

  function setTop() {
    var h = topNav ? topNav.getBoundingClientRect().height : 0;
    document.documentElement.style.setProperty('--surface-toc-top', Math.round(h) + 'px');
  }
  function setOpen(open) {
    btn.setAttribute('aria-expanded', open ? 'true' : 'false');
    if (open) list.removeAttribute('hidden'); else list.setAttribute('hidden', '');
    nav.classList.toggle('is-open', open);
  }
  function setActive(i) {
    links.forEach(function (a, k) { if (k === i) a.setAttribute('aria-current', 'location'); else a.removeAttribute('aria-current'); });
    current.textContent = i >= 0 ? items[i].num + ' ' + items[i].text : '';
  }

  btn.addEventListener('click', function () { setOpen(btn.getAttribute('aria-expanded') !== 'true'); });
  list.addEventListener('click', function (e) { if (e.target.closest('a')) setOpen(false); });
  document.addEventListener('click', function (e) { if (!nav.contains(e.target)) setOpen(false); });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && btn.getAttribute('aria-expanded') === 'true') { setOpen(false); btn.focus(); }
  });

  var ticking = false;
  function update() {
    ticking = false;
    var first = items[0].el.getBoundingClientRect();
    var main = document.querySelector('main').getBoundingClientRect();
    var line = window.innerHeight * 0.3;
    var visible = first.top < line;
    nav.classList.toggle('is-visible', visible);
    if (!visible) setOpen(false);
    var idx = -1;
    for (var i = 0; i < items.length; i++) { if (items[i].el.getBoundingClientRect().top <= line) idx = i; else break; }
    setActive(idx);
    var total = main.height - window.innerHeight;
    progress.style.transform = 'scaleX(' + (total > 0 ? Math.min(1, Math.max(0, -main.top / total)) : 0) + ')';
  }
  function onScroll() { if (!ticking) { ticking = true; window.requestAnimationFrame(update); } }

  window.addEventListener('scroll', onScroll, { passive: true });
  window.addEventListener('resize', function () { setTop(); onScroll(); });
  setTop();
  update();
})();
