(function(){
  'use strict';
  /* Open Architecture click events (MnemeHQ/mnemehq-site#389). Loaded only
   * by /open-architecture/ pages, which build_oa_profile.py generates.
   *
   * oa_source_click | oa_maintainer_review_click | oa_audit_cta_click |
   * oa_methodology_click | oa_missing_decision_click | oa_profile_click |
   * oa_related_click
   *   { project_slug, profile_version, source_page, page_type }
   *
   * oa_profile_click adds target_slug (from data-oa-target, the profile the
   * link opens). oa_decision_open fires when a visitor opens the Why, Limits
   * or Evidence fold of a decision, and carries decision_id (the decision's
   * public anchor id) and panel (why | limits | evidence).
   *
   * project_slug and profile_version come from the page's
   * <meta name="mneme:oa-project"> and <meta name="mneme:oa-profile-version">
   * and are omitted on pages without them (the index and methodology). No
   * link text, URL or other visitor data is sent. Same dev-host guard as
   * site/_snippets/cta-analytics.js; GTM Consent Mode governs delivery, as
   * for every dataLayer event. Inert until GTM's canonical router regex
   * includes these names (docs/site/gtm-tagging-requirements.md).
   *
   * The audit CTA also carries data-cta-intent="audit", so the canonical
   * cta_click funnel event fires from cta-analytics.js as on every page. */
  var h = window.location.hostname;
  if (!h || h === 'localhost' || h === '127.0.0.1' || h === '0.0.0.0' || h === '::1') return;
  if (h.indexOf('127.') === 0 || /\.(local|test|localhost|invalid)$/.test(h)) return;

  var EVENTS = {
    oa_source_click: true,
    oa_maintainer_review_click: true,
    oa_audit_cta_click: true,
    oa_methodology_click: true,
    oa_missing_decision_click: true,
    oa_profile_click: true,
    oa_related_click: true,
    oa_decision_open: true
  };
  var PANELS = { why: true, limits: true, evidence: true };

  function meta(name) {
    var m = document.querySelector('meta[name="' + name + '"]');
    var v = m && m.getAttribute('content');
    return v ? v.trim().slice(0, 100) : undefined;
  }

  var PROJECT_SLUG = meta('mneme:oa-project');
  var PROFILE_VERSION = meta('mneme:oa-profile-version');
  var SOURCE_PAGE = window.location.pathname.replace(/\/+$/, '') || '/';

  function push(name, extra) {
    var params = { event: name, page_type: 'open_architecture', source_page: SOURCE_PAGE };
    if (PROJECT_SLUG) params.project_slug = PROJECT_SLUG;
    if (PROFILE_VERSION) params.profile_version = PROFILE_VERSION;
    for (var k in extra) if (extra[k]) params[k] = extra[k];
    window.dataLayer = window.dataLayer || [];
    window.dataLayer.push(params);
  }

  document.addEventListener('click', function(e){
    if (!e.target.closest) return;
    var el = e.target.closest('[data-oa-event]');
    if (!el) return;
    var name = el.getAttribute('data-oa-event');
    if (!EVENTS.hasOwnProperty(name)) return;
    var extra = {};
    if (name === 'oa_profile_click') {
      var t = el.getAttribute('data-oa-target');
      if (t) extra.target_slug = t.slice(0, 100);
    }
    push(name, extra);
  }, true);

  /* toggle does not bubble, so listen in the capture phase. Only a decision's
   * own folds count (an article.oa-dec with an id), and only when opening. */
  document.addEventListener('toggle', function(e){
    var d = e.target;
    if (!d || !d.open || !d.matches || !d.matches('details.oa-fold')) return;
    var dec = d.closest('article.oa-dec[id]');
    if (!dec) return;
    var s = d.querySelector('summary');
    var panel = s ? (s.textContent || '').trim().split(/\s+/)[0].toLowerCase() : '';
    if (!PANELS.hasOwnProperty(panel)) return;
    push('oa_decision_open', { decision_id: dec.id.slice(0, 100), panel: panel });
  }, true);
})();
