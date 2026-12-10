(function(){
  'use strict';
  /* Open Architecture pages (MnemeHQ/mnemehq-site#389). Two small
   * progressive enhancements; the pages read in full without this script.
   *
   * 1. Long decision statements are clamped to two lines behind a
   *    "Show more" button. The full text stays in the DOM.
   * 2. Information bubbles (.oa-tip): CSS already shows them on hover and
   *    keyboard focus. This adds tap to toggle, Escape to dismiss, closing on
   *    an outside tap, and a horizontal nudge so a bubble stays on screen.
   * 3. The README badge Markdown gets a Copy button (clipboard only).
   * 4. A link or address that points inside the closed Method, limits and
   *    citation fold (or any closed details) opens it and scrolls to the target.
   * No data is sent anywhere. */
  var root = document.documentElement;
  root.className += (root.className ? ' ' : '') + 'oa-js';

  function clamp(el) {
    if (!el.id) return;
    el.classList.add('is-clamped');
    if (el.scrollHeight <= el.clientHeight + 2) {
      el.classList.remove('is-clamped');
      return;
    }
    var btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'oa-more';
    btn.textContent = 'Show more';
    btn.setAttribute('aria-expanded', 'false');
    btn.setAttribute('aria-controls', el.id);
    btn.addEventListener('click', function(){
      var open = btn.getAttribute('aria-expanded') === 'true';
      el.classList.toggle('is-clamped', open);
      btn.setAttribute('aria-expanded', open ? 'false' : 'true');
      btn.textContent = open ? 'Show more' : 'Show less';
    });
    el.parentNode.insertBefore(btn, el.nextSibling);
  }

  function place(tip) {
    var text = tip.querySelector('.oa-tip-text');
    if (!text) return;
    text.style.setProperty('--oa-shift', '0px');
    var r = text.getBoundingClientRect();
    var vw = root.clientWidth;
    var shift = 0;
    if (r.right > vw - 12) shift = vw - 12 - r.right;
    if (r.left + shift < 12) shift = 12 - r.left;
    text.style.setProperty('--oa-shift', Math.round(shift) + 'px');
  }

  function setupTips() {
    var tips = document.querySelectorAll('.oa-tip');
    function closeAll(except) {
      for (var i = 0; i < tips.length; i++) {
        if (tips[i] !== except) tips[i].classList.remove('is-open');
      }
    }
    for (var i = 0; i < tips.length; i++) {
      (function(tip){
        var btn = tip.querySelector('.oa-tip-btn');
        if (!btn) return;
        function show() { tip.classList.remove('is-dismissed'); place(tip); }
        tip.addEventListener('mouseenter', show);
        btn.addEventListener('focus', show);
        tip.addEventListener('mouseleave', function(){ tip.classList.remove('is-dismissed'); });
        btn.addEventListener('click', function(ev){
          ev.preventDefault();
          ev.stopPropagation();
          var open = !tip.classList.contains('is-open');
          closeAll(tip);
          tip.classList.toggle('is-open', open);
          if (open) show();
          else tip.classList.add('is-dismissed');
        });
        btn.addEventListener('blur', function(){ tip.classList.remove('is-dismissed'); });
      })(tips[i]);
    }
    document.addEventListener('click', function(ev){
      if (!ev.target.closest || !ev.target.closest('.oa-tip')) closeAll(null);
    });
    document.addEventListener('keydown', function(ev){
      if (ev.key !== 'Escape' && ev.key !== 'Esc') return;
      for (var i = 0; i < tips.length; i++) {
        if (tips[i].classList.contains('is-open') || tips[i].matches(':hover') || tips[i].contains(document.activeElement)) {
          tips[i].classList.remove('is-open');
          tips[i].classList.add('is-dismissed');
        }
      }
    });
  }

  function setupCopy() {
    var pres = document.querySelectorAll('.oa-badge-code');
    for (var i = 0; i < pres.length; i++) {
      (function(pre){
        if (!navigator.clipboard) return;
        var btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'oa-copy cta-btn-outline';
        var label = pre.getAttribute('data-copy-label') || 'Copy';
        btn.textContent = label;
        btn.addEventListener('click', function(){
          navigator.clipboard.writeText(pre.textContent).then(function(){
            btn.textContent = 'Copied';
            setTimeout(function(){ btn.textContent = label; }, 2000);
          }, function(){ btn.textContent = 'Select and copy the text'; });
        });
        pre.parentNode.insertBefore(btn, pre.nextSibling);
      })(pres[i]);
    }
  }

  function openForHash() {
    var id = decodeURIComponent((location.hash || '').slice(1));
    if (!id) return;
    var target = document.getElementById(id);
    if (!target) return;
    var opened = false;
    for (var d = target.closest('details'); d; d = d.parentElement && d.parentElement.closest('details')) {
      if (!d.open) { d.open = true; opened = true; }
    }
    if (opened) {
      /* Jump, not glide: the layout just changed, and smooth scrolling can be cancelled by it. */
      setTimeout(function(){ target.scrollIntoView({ behavior: 'auto', block: 'start' }); }, 0);
    }
  }

  function setup() {
    openForHash();
    window.addEventListener('hashchange', openForHash);
    var els = document.querySelectorAll('[data-oa-clamp]');
    for (var i = 0; i < els.length; i++) clamp(els[i]);
    setupTips();
    setupCopy();
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', setup);
  else setup();
})();
