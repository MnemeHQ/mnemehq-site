(function(){
  'use strict';
  /* Open Architecture click events (MnemeHQ/mnemehq-site#389). Loaded only
   * by /open-architecture/ pages, which build_oa_profile.py generates.
   *
   * oa_source_click | oa_maintainer_review_click | oa_audit_cta_click |
   * oa_methodology_click | oa_missing_decision_click
   *   { project_slug, profile_version, source_page, page_type }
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
    oa_missing_decision_click: true
  };

  function meta(name) {
    var m = document.querySelector('meta[name="' + name + '"]');
    var v = m && m.getAttribute('content');
    return v ? v.trim().slice(0, 100) : undefined;
  }

  var PROJECT_SLUG = meta('mneme:oa-project');
  var PROFILE_VERSION = meta('mneme:oa-profile-version');
  var SOURCE_PAGE = window.location.pathname.replace(/\/+$/, '') || '/';

  document.addEventListener('click', function(e){
    if (!e.target.closest) return;
    var el = e.target.closest('[data-oa-event]');
    if (!el) return;
    var name = el.getAttribute('data-oa-event');
    if (!EVENTS.hasOwnProperty(name)) return;
    var params = { event: name, page_type: 'open_architecture', source_page: SOURCE_PAGE };
    if (PROJECT_SLUG) params.project_slug = PROJECT_SLUG;
    if (PROFILE_VERSION) params.profile_version = PROFILE_VERSION;
    window.dataLayer = window.dataLayer || [];
    window.dataLayer.push(params);
  }, true);
})();
