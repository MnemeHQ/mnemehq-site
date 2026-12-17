# GTM/GA4 canonical tagging requirements

Status: canonical tags LIVE since 2026-08-30 (version 5). Legacy duplicate
tags PAUSED 2026-09-03 (version 6, "Attribution params + legacy duplicate
cutover"), which also added the three attribution DLVs.
Last verified against GTM container `GTM-KL7FB67N`: 2026-09-05 (version 7).
Open Architecture events routed 2026-12-14 (version 11, see the Open Architecture events section).

**2026-09-03 is the clean measurement baseline.** Canonical analytics did not
exist before 2026-08-30 and ran duplicated until 2026-09-03. Do not infer
anything about install intent, CTA performance or activation from the absence
or volume of these events before that date, and do not use pre-baseline data
as a control for the Wave 1 CTA routing experiment.

This document is the source of truth for site event delivery. The site pushes
structured objects to `window.dataLayer`; GTM reads those objects and sends GA4
events to measurement ID `G-ZZ9YG12PPX` (property `534820916`).

## 1. Canonical events

| Event | Meaning | Key event? |
|---|---|---|
| `cta_click` | A tagged conversion-oriented link was clicked | No |
| `code_copy` | An install/code control was copied | No |
| `setup_choice` | A visitor picked a goal or tool in the `/setup/` chooser | No |
| `pilot_form_start` | First interaction with the pilot form | No |
| `pilot_form_attempt` | A locally valid form was sent to Formspree | No |
| `pilot_form_error` | Validation or network/server failure | No |
| `pilot_form_success` | Formspree returned HTTP success | **Yes** |

`pilot_form_success` is the sole primary conversion. CTA clicks, code copies,
and page views remain funnel signals rather than GA4 key events.

## 2. Payload contract

### `cta_click`

```js
{
  event: 'cta_click',
  cta_intent: 'install|demo|pilot|github|quickstart|first_check|setup|evidence|benchmark|contribute|audit|start_audit|compare|docs|use_case|concept|integration|adr_check|contact|book_call',
  cta_position: 'nav|hero|mid|end',
  cta_component: 'hero_cluster|install_module|cta_band|end_block|nav|footer|concept_link|pricing_card|context|inline_link',
  cta_destination: '<href>',
  link_text: '<visible label, trimmed to 100 chars>',
  source_page: '<pathname of the page the click came from>',
  content_segment: 'developer_evaluation|problem_awareness',   // omitted if unsegmented
  page_type: 'homepage|docs|demo|audit|integration|use_case|insight|concept|team|pilot|pricing|benchmark|compare|setup|other'
}
```

Untagged links to `https://github.com/MnemeHQ/*` (shared nav, footer icon, prose
links) are also reported as `cta_click` with `cta_intent: 'github'`. Position and
component come from where the link sits: inside `<nav>` gives `nav`/`nav`, inside
`<footer>` gives `end`/`footer`, anything else gives `mid`/`inline_link`. Before
2026-12-11 only 22 of 403 pages carried a tagged GitHub CTA and no
`cta_intent=github` event was recorded; GitHub clicks were visible only as
Enhanced Measurement `click` with `link_url`. Explicitly tagged links keep their
own attributes.

### `code_copy`

```js
{
  event: 'code_copy',
  copy_context: '<copied command>',
  source_page: '<pathname>',
  content_segment: '<segment>',   // omitted if unsegmented
  page_type: '<page type>'
}
```

### `setup_choice`

Sent by `site/assets/js/setup-chooser-v3.js` through the `mneme:track` DOM event,
which `cta-analytics.js` forwards (so the dev-host guard and shared parameters
apply). One event per distinct user selection; the initial default and
URL-hash restores are not sent.

```js
{
  event: 'setup_choice',
  setup_goal: 'full|ci|mcp',
  setup_env: '<chooser id, e.g. claude-code, github-actions, cursor, other>',
  setup_env_status: '<catalogue status shown, e.g. Shipped, Experimental>',
  source_page: '/setup',
  page_type: 'setup'
}
```

The chooser's "Open the ... setup" and integration links are ordinary
`cta_click` events (`cta_intent: setup|integration`).

### Open Architecture events (routed since container version 11, 2026-12-14)

Sent by `site/assets/js/oa-analytics-v2.js` (v1 stays served for cached pages), loaded only on
`/open-architecture/` pages (site #389), for clicks on elements carrying `data-oa-event`, and for
opening a decision's Why, Limits or Evidence fold:

```js
{
  event: 'oa_source_click|oa_maintainer_review_click|oa_audit_cta_click|oa_methodology_click|oa_missing_decision_click|oa_profile_click|oa_related_click|oa_decision_open',
  project_slug: '<profile slug, e.g. adrkit>',   // omitted on the index and methodology pages
  profile_version: '<profile version, e.g. 1>',  // omitted on the index and methodology pages
  source_page: '<pathname>',
  page_type: 'open_architecture',
  target_slug: '<profile slug>',   // oa_profile_click only: hub cards and the sibling links on a profile
  decision_id: '<decision anchor id>', // oa_decision_open only
  panel: 'why|limits|evidence'         // oa_decision_open only
}
```

No link text, URL or visitor data is sent; the script applies the same dev-host
guard as `cta-analytics.js`. These events are **routed**: container version 11
(published 2026-12-14) extended the regex in section 4 with
`|oa_(source|maintainer_review|audit_cta|methodology|missing_decision|profile|related)_click|oa_decision_open`
and mapped five DLVs (`project_slug`, `profile_version`, `target_slug`, `decision_id`, `panel`) on the router tag.
The published `gtm.js` was checked for the regex and the five keys; delivery to GA4 and BigQuery has not
yet been checked. Events dispatched before 2026-12-14 were never routed. The five parameters were registered
as event-scoped GA4 custom dimensions on 2026-12-14 (OA project slug, OA profile version, OA target slug,
OA decision ID, OA decision panel), so they appear in GA4 reports for events received after that date, not
for earlier ones. They are funnel signals, not key events. The audit CTA on these pages also carries
`data-cta-intent="audit"`, so the canonical `cta_click` keeps counting it; do not
add `oa_audit_cta_click` to any conversion or funnel count that already uses
`cta_click`, or the click is counted twice.

### Attribution parameters

`source_page`, `link_text` and `content_segment` exist so a report can ask
which *content type* produced a conversion, not merely how many fired.

`content_segment` is declared per page by the CTA routing work as
`<meta name="mneme:content-segment" content="...">`. Pages that have not been
segmented omit the parameter rather than guessing a value. The two values
correspond to the two organic conversion motions:

| Segment | Motion |
|---|---|
| `developer_evaluation` | insight → demo/quickstart/compare → install / GitHub → usage → audit/pilot |
| `problem_awareness` | insight → Architecture Audit → baseline → demo → pilot |

### Dev-host suppression

`cta-analytics.js` returns before registering any listener when
`location.hostname` is a dev host (`localhost`, `127.0.0.0/8`, `::1`, `0.0.0.0`,
`*.local`, `*.test`, `*.localhost`) or the page is `file://`.

This is deliberate: localhost events reached the production property and were
visible in the BigQuery export as `page_location = http://localhost:3456/...`,
inflating `outbound_link_clicked` and corrupting landing-page attribution.
Suppressing at the source keeps BigQuery clean as well as GA4, which a GA4-side
data filter would not.

That guard only stops the site's own `dataLayer` events. GTM itself still loaded on
dev hosts, so GA4 Enhanced Measurement (`page_view`, `scroll`, `form_start`) kept
reaching production: 269 localhost and 127.0.0.1 events in the 30 days to
2026-12-01. A full copy of the site served on `mail.mnemehq.com` added 213 more.
Since 2026-12-03 every page's GTM bootstrap runs only when
`location.hostname === 'mnemehq.com'` and the protocol is `https:`, the same rule
the Audit app applies in `audit/frontend/src/analytics.ts`. New pages inherit it
from `templates/article.html`. A page that copies the GTM snippet must keep the
`if(location.hostname==='mnemehq.com'&&location.protocol==='https:')` prefix.
`scripts/check_gtm_guard.py` fails on any `site/**/*.html` page or the article
template that loads GTM without it (CI: `gtm-guard-check.yml`), and its `--fix`
mode inserts the prefix. The scheduled insight publisher applies `--fix` to the
article it rebuilds, so an article queued before 2026-12-03 ships guarded.

Analysis queries still filter `page_location` to `^https://mnemehq\.com/`,
because the export before 2026-12-03 contains the other hosts.

### Pilot form

All pilot events include `page_type=pilot` and `form_id=pilot-form`.
`pilot_form_error` also includes `error_type=validation|network`.

The names are deliberately prefixed with `pilot_`. GA4 enhanced measurement
already uses `form_start` and `form_submit`; reusing those names would merge
automatic and application-defined events.

## 3. GTM variables

Create Data Layer Variables (version 2) with these exact names:

| GTM variable name | Data layer key |
|---|---|
| `DLV - cta_intent` | `cta_intent` |
| `DLV - cta_position` | `cta_position` |
| `DLV - cta_component` | `cta_component` |
| `DLV - cta_destination` | `cta_destination` |
| `DLV - page_type` | `page_type` |
| `DLV - copy_context` | `copy_context` |
| `DLV - form_id` | `form_id` |
| `DLV - error_type` | `error_type` |
| `DLV - link_text` | `link_text` |
| `DLV - source_page` | `source_page` |
| `DLV - content_segment` | `content_segment` |
| `DLV - setup_goal` | `setup_goal` |
| `DLV - setup_env` | `setup_env` |
| `DLV - setup_env_status` | `setup_env_status` |
| `DLV - project_slug` | `project_slug` |
| `DLV - profile_version` | `profile_version` |
| `DLV - target_slug` | `target_slug` |
| `DLV - decision_id` | `decision_id` |
| `DLV - panel` | `panel` |

Do not rely on Event Settings to discover arbitrary data-layer keys. Each GA4
event parameter must be explicitly mapped to the corresponding DLV.

## 4. GTM trigger and router tag

Use one Custom Event trigger named `Custom Event - Canonical Analytics`:

- Event name: `^(cta_click|code_copy|setup_choice|pilot_form_(start|attempt|error|success)|audit_(screen_view|input_selected|start|complete|error|baseline_saved|reaudit_(start|complete)|comparison_view|decision_(toggle|view)|rule_copy|export)|oa_(source|maintainer_review|audit_cta|methodology|missing_decision|profile|related)_click|oa_decision_open)$`
  (the `audit_*` branch carries the hosted Audit's events, added in container version 7; the `oa_*` branches carry the Open Architecture events, added in version 11)
- Use regex matching: enabled
- Fires on: **All Custom Events**

Attach it to one GA4 Event tag named `GA4 - Canonical dataLayer event`:

- Measurement ID: `G-ZZ9YG12PPX`
- Event name: `{{Event}}`
- Event parameters: explicitly map every DLV listed in section 3

Parameters that are not present on an event resolve to `undefined` and are not
sent. This router preserves the originating event name while keeping one
auditable mapping instead of six near-identical tags.

## 5. GA4 custom dimensions

Register these event-scoped dimensions after parameters are visible in
Realtime/DebugView:

| Dimension | Parameter |
|---|---|
| CTA intent | `cta_intent` |
| CTA position | `cta_position` |
| CTA component | `cta_component` |
| Page type | `page_type` |
| Form ID | `form_id` |
| Form error type | `error_type` |
| Content segment | `content_segment` |
| Setup goal | `setup_goal` |
| Setup environment | `setup_env` |

Keep raw `cta_destination`, `copy_context`, `link_text` and `source_page` in
BigQuery. They can have many distinct values and do not need GA4
custom-dimension quota for current reports.

## 6. Reading the funnel: three buckets, not "key events"

GA4 key events alone are NOT Mneme's activation metric. Treating them as such
produces a materially wrong picture of the site.

A September 2026 analysis of organic Insight landing pages concluded that the
top articles produced "zero key events" and should therefore all be re-routed
to the Architecture Audit. That conclusion was wrong. The query counted a
hand-picked set of `cta_*` events and omitted `outbound_link_clicked`, which
had 393 events in the window -- 95 of them to the GitHub repository. Those are
product activations. Re-measuring with them included moved organic Insight
activation from 0% to ~5.4%, and the proposed blanket re-route would have
removed working developer activation paths from technical articles.

Compounding it, the single most important activation action -- copying
`pip install mneme-hq` -- appeared to be invisible. That was a second
measurement error, not a second bug: `code_copy` was absent from the query
window only because the canonical tags went live on 2026-08-30 and the window
ended 2026-09-01. `code_copy` fires correctly (first observed 2026-09-02).
Always check the window against the container's publish date before concluding
an event does not exist. An unmeasured action is not an absent one, and a
recently-instrumented one is not an unmeasured one.

### Mneme's funnel definition

Stop treating a bag of GA4 events as "key events". These three states are the
funnel; report against all of them or none:

| State | Members |
|---|---|
| **PLG activation** | `code_copy`, Quickstart/docs CTA, GitHub CTA, demo activation |
| **Evaluation** | Audit CTA, `audit_start`, `audit_complete`, comparison interaction |
| **Commercial** | baseline saved, pilot CTA, contact/pilot submission |

**Count unique sessions or users reaching a state -- never sum raw events.**
A state is binary per session: reached or not. This is what makes the funnel
robust even when a generic analytics event legitimately coexists with a
canonical one, and it is why the 2x/5x duplication corrupted raw totals while
leaving session-level rates intact.

### One canonical event per action -- not one event per action

The target is **one canonical Mneme event per user action, with no duplicate
canonical/legacy equivalent.** It is NOT "exactly one GA4 event per click".

GA4 Enhanced Measurement stays enabled, so a GitHub CTA click legitimately
produces both a canonical `cta_click` and a generic Enhanced Measurement
`click`. That is correct and useful. The rule is that the two must never be
counted as the same conversion: canonical events define the funnel states
above, and Enhanced Measurement events are generic context only.

The two organic motions in section 2 map onto these differently: the
developer/evaluation motion terminates in Activation, the architecture-leader
motion in Commercial. Optimising one bucket while blind to another is how a
product-led funnel gets traded away for a small number of commercial leads.

Corollary for any future query: enumerate the event names in the window first
(`SELECT event_name, COUNT(*) ... GROUP BY event_name`) rather than filtering
to a remembered list, and exclude dev hosts.

## 7. Legacy cutover -- COMPLETED 2026-09-03 (version 6)

The live container still has click-triggered legacy tags including
`cta_demo_click`, `cta_github_click`, and `install_command_copied`. The homepage
also previously fired `cta_clicked` directly.

Canonical and legacy were both live from 2026-08-30 to 2026-09-03, so every
tagged click in that window was counted more than once. Measured 2026-09-03,
grouping events by session and second:

| One user action | Events actually recorded |
|---|---|
| GitHub link click | `cta_github_click` + `outbound_link_clicked` (2x) |
| GitHub link click (worst observed) | `click` + `cta_github_click` x2 + `outbound_link_clicked` x2 (5x) |
| Demo CTA click | `cta_click` + `cta_demo_click` (2x) |

Any raw event count between 2026-08-30 and 2026-09-03 is inflated.
Session-level metrics that use `MAX(...)` per session are unaffected.

Paused in version 6, with the duplication each caused:

| Paused tag | Trigger | Duplicated |
|---|---|---|
| `GA4 - cta_demo_click` | Click - Demo | canonical `cta_click` (demo CTAs carry `data-cta-intent="demo"`) |
| `GA4 - cta_github_click` | Click - GitHub | canonical `cta_click` (GitHub CTAs carry `data-cta-intent="github"`) |
| `GA4 - install_command_copied` | Custom Event | `code_copy`; also dead -- no page emits that event |
| `GA4 - outbound_link_clicked` | Click - Outbound | Enhanced Measurement's native outbound `click` |

Deliberately NOT paused: Enhanced Measurement (generic outbound continues via
its native `click`), and `insight_article_clicked`, `use_case_viewed`,
`demo_page_viewed`, `contact_method_clicked`, `community_engagement_click`,
`benchmark_section_viewed`, `scroll_depth` -- none of which duplicate a
canonical event.

Verified against the live container (`gtm.js?id=GTM-KL7FB67N`) after publish:
`cta_demo_click`, `cta_github_click` and `outbound_link_clicked` are absent
entirely; `install_command_copied` survives only as an orphaned trigger
predicate with no tag attached, so it cannot fire. `cta_click`, `code_copy`,
the `pilot_form_*` regex, and all three new DLVs are present.

Still to confirm from the daily BigQuery export (first clean day 2026-09-04):
legacy event counts fall to zero. Delete the paused tags only after that.

1. Publish the canonical tags while legacy tags remain unchanged.
2. Verify exactly one canonical event per action in GTM Preview and DebugView.
3. Verify one daily BigQuery export.
4. Pause overlapping legacy tags; do not repoint them to `cta_click` because
   both the legacy click trigger and the data-layer trigger would then send the
   same event.
5. Confirm legacy counts fall to zero before deleting anything.

## 8. Verification checklist

- [ ] Homepage hero Install sends one `cta_click` with all parameters.
- [ ] Copy sends one `code_copy` and no `cta_click`, with
      `copy_context = pip install mneme-hq`.
- [ ] An Insight Audit CTA sends `cta_click` with `cta_intent=audit`,
      `cta_component=context`, and the article path in `source_page`.
- [ ] `content_segment` is present on segmented Insights and absent elsewhere.
- [ ] No event arrives with `page_location` on a localhost/dev host.
- [ ] Homepage team Pilot sends one `cta_click` with `cta_position=mid`.
- [ ] Invalid pilot form sends `pilot_form_start` and `pilot_form_error` only.
- [ ] Valid pilot submission sends `pilot_form_attempt`, then
      `pilot_form_success` only after Formspree returns HTTP success.
- [ ] DebugView shows parameters populated, not `(not set)`.
- [ ] BigQuery daily export contains the canonical events and parameters.
- [ ] `pilot_form_success` is marked as a GA4 key event.
- [ ] Obsolete key-event flags and overlapping legacy tags are removed only
      after the daily-export check.

### Cross-surface commercial funnel walkthrough (added 2026-09-07)

One session, three surfaces, one canonical event per action. Verify in GA4
DebugView with a production session; confirm parameters (not `(not set)`) and
that no identifiers (`audit_id`, repository strings) and no reconstructed
score (`protection_score`) appear anywhere in the payload:

| # | Step | Canonical event | Surface |
|---|------|-----------------|---------|
| 1 | Land on a segmented page, click the Audit CTA | `cta_click` with `cta_intent=audit`, `cta_position`, `cta_component`, `cta_destination=/audit/`, `source_page`, `content_segment` | static site |
| 2 | Start the audit from `/audit/` | `cta_click` with `cta_intent=start_audit`, `cta_destination=/audit/workspace/` | `/audit/` landing |
| 3 | Submit a repo in the workspace | `audit_start` with `input_type` | Audit workspace |
| 4 | Audit result rendered | `audit_complete` with `input_type`, `duration_ms` and the eight verbatim summary fields | Audit workspace |
| 5 | Click the pilot CTA in the result | `cta_click` with `cta_intent=request_pilot` (or `start_pilot` post-setup), `cta_position=audit_result`/`project`, `cta_destination` sanitized to `https://mnemehq.com/pilot/` | Audit workspace |
| 6 | First form interaction on `/pilot/` | `pilot_form_start` (`page_type=pilot`, `form_id=pilot-form`) | `/pilot/` |
| 7 | Valid submission | `pilot_form_attempt`, then `pilot_form_success` only after Formspree returns HTTP success | `/pilot/` |

Session-level rule: count sessions reaching the sequence (steps 1-7), never raw
event sums; the two surfaces share measurement ID `G-ZZ9YG12PPX`, so the funnel
is joinable, but steps 3-5 arrive from the workspace adapter (templated
`page_path`, sanitized `page_referrer`) while 1-2 and 6-7 arrive from
`cta-analytics.js` with the real pathname in `source_page`. Do not infer
step 5 origin from `page_referrer` alone.

A static emit-side gate for this contract is
`scripts/check_funnel_wiring.py` (CI: funnel wiring check); it pins the event
names, the one-`cta_click` taxonomy, the pilot handoff, and the identifier/score
prohibitions at their sources. DebugView and BigQuery confirmation of the
sequence itself still requires a production GA4 session.

## 9. Change log

- [x] 2026-08-30 — live GTM/GA4 configuration audited
- [x] 2026-08-30 — canonical event taxonomy and explicit parameter map defined
- [x] 2026-09-03 — attribution parameters (`source_page`, `link_text`,
      `content_segment`), dev-host suppression, `/audit/` nav tagging and the
      `audit` page_type added to `cta-analytics.js`; synced to all pages
- [ ] date — site event normalization deployed
- [x] 2026-08-30 — GTM variables, regex trigger, and router tag staged and verified in Preview
- [x] 2026-09-05 — version 7 published: Audit workspace DLVs, canonical
      event routing, sanitized virtual page views, automatic workspace
      page-view suppression, and the Audit-only `send_page_view=false` Google
      tag; GA4 browser-history page views disabled separately
- [x] 2026-09-03 — version 6 published: `DLV - link_text`, `DLV - source_page`,
      `DLV - content_segment` added and mapped onto the canonical tag (11
      parameters); `cta_demo_click`, `cta_github_click`,
      `install_command_copied` and `outbound_link_clicked` paused; verified
      against the live container
- [x] 2026-09-07 — cross-surface commercial funnel walkthrough added (§8);
      static emit-side gate `scripts/check_funnel_wiring.py` added with the
      funnel wiring check workflow. GA4 DebugView walkthrough of the full
      site -> audit -> pilot sequence and its BigQuery export confirmation
      remain open (require a production GA4 session; the two open items below
      stay open until then)
- [x] 2026-09-07 — P1 routing: `cta_intent=compare` and `page_type=compare`
      added to the contract (Wave 1 held-back articles already emitted
      `cta_intent=compare`; `pageType()` in `cta-analytics.js` previously
      bucketed /compare/ pages as `other`); all 13 /compare/ detail pages
      instrumented (`sweep_compare_cta.py`), six bridged pages carry
      audit-primary bridges while seven remain the tagged control group
- [x] 2026-10-29 — insight contextual CTAs tracked: `cta_intent=docs`
      (docs pages other than the quickstart anchor; already emitted by four
      pages), `use_case`, `concept` and `integration` added to the contract.
      160 contextual CTAs now send `cta_position=end`,
      `cta_component=context` (`sweep_context_cta_placement.py`); the 48
      Wave 1 links keep `cta_position=mid` unchanged. The values pass through
      `DLV - cta_intent` as strings; any report that groups intents by a
      fixed list needs the four new values added
- [x] 2026-10-30 — ADR checker interest test: `cta_intent=adr_check` and
      `cta_component=inline_link` added. Six ADR pages carry one inline link,
      "Is your ADR enforceable as written?", pointing at `/audit/` and marked
      `data-experiment="adr-check-interest"` for removal. Read clicks per
      session over three weeks; the decision rule and the plan live in
      `mneme-growth-ops/docs/plans/2026-10-29-adr-and-instructions-checker-tools.md`.
      The pages' contextual CTAs (including the 48 Wave 1 links) are unchanged
- [x] 2026-12-03 — `cta_intent=contact` added for "Talk to us" links to
      `/contact/`. First use: the Enterprise card on `/pricing/`
      (`cta_position=mid`, `cta_component=pricing_card`). The value passes
      through `DLV - cta_intent` as a string; no container change is needed.
      The pricing end block's pilot and GitHub buttons are now tagged too
      (`cta_position=end`, `cta_component=end_block`)
- [x] 2026-12-03 — `cta_intent=book_call` added for "Book a 30-minute call"
      links to the founder's public Google Calendar appointment page, on
      `/pricing/` and beside the `/pilot/` form (`cta_position=mid`,
      `cta_component=cta_band`). GA4 records
      the click only; Google Calendar does not report completed bookings back,
      so count bookings from the calendar itself
- [x] 2026-10-30 — scroll depth: container version 9 adds 25% and 75% to
      `scroll_depth`. Trigger `Scroll - 50%` is renamed `Scroll - 25/50/75%`
      and fires at 25, 50 and 75; `Scroll - 90%` is unchanged; tag
      `GA4 - scroll_depth` is unchanged, and `percent` stays
      `{{Scroll Depth Threshold}}`. Verified in the live `gtm.js`. Before this
      date only 50 and 90 exist, so compare reading depth at 25 and 75 only
      from 2026-10-31 on.
- [x] 2026-10-30 — ADR checker (`/tools/adr-checker/`): `tool_check_start`,
      `tool_check_complete` and `tool_check_error` added to the contract
      (section 11). Pending: the container change below and the checker's
      production deploy. The result view's link to `/audit/` sends
      `cta_click` with `cta_intent=audit`, `cta_position=mid`,
      `cta_component=context`, which is the pilot's result-to-Audit metric
- [ ] 2026-12-08 — governance ROI calculator (`/tools/governance-roi-calculator/`):
      `tool_calc_start`, `tool_calc_complete`, `tool_calc_copy` and
      `tool_calc_cta` added to the contract (section 12). Pending: the
      container change listed there and the page's production deploy.
- [x] 2026-08-30 — six low-cardinality GA4 dimensions created
- [ ] date — pilot success verified and legacy tags paused

## 10. Audit workspace extension — container live, application release pending

The BrowserRouter application at `/audit/workspace/` now owns a separate,
production-host-gated data-layer adapter. The adapter loads `GTM-KL7FB67N`
only for a production build running at exactly `https://mnemehq.com`; local,
preview, test, non-HTTPS, and deployment/build-kill-switched builds neither
load GTM nor push events. `VITE_AUDIT_GTM_ENABLED` is compiled into the bundle,
so changing it requires a rebuild and redeploy. Do not merge or deploy the
application change until the container work below is published, because the
current Google tag could otherwise create an automatic page view containing a
real BrowserRouter identifier.

GTM version 7, `Audit workspace analytics + SPA pageview privacy`, was
published on 2026-09-05. It contains 37 additions and 3 modifications. The
four paused legacy tags remain unchanged.

The application emits these canonical events:

| Event | Meaning | Parameters beyond attribution/context |
|---|---|---|
| `audit_screen_view` | One canonical Audit SPA screen became active | `audit_screen`, templated `page_path`, `page_location`, `page_title` |
| `audit_input_selected` | A URL, ZIP, or demo input was selected | `input_type`, `selection_method` |
| `audit_start` | A fresh create-audit request started | `input_type` |
| `audit_complete` | A fresh create response passed `mneme.audit/v1` validation | `input_type`, `duration_ms`, the eight shipped summary fields below |
| `audit_error` | A validation, API, re-audit, copy, or export operation failed | `stage`, allowlisted `error_code`, optional `format` |
| `audit_baseline_saved` | Baseline persistence was confirmed by the backend | none |
| `audit_reaudit_start` | A project re-audit request started | none |
| `audit_reaudit_complete` | The backend returned a completed re-audit | `duration_ms` |
| `audit_comparison_view` | A validated backend comparison loaded | compatibility, six backend state counts, two backend deltas |
| `audit_decision_toggle` | A decision card expanded or collapsed | `action` plus safe decision fields |
| `audit_decision_view` | A validated decision detail loaded | safe decision fields |
| `audit_rule_copy` | A proposed rule was successfully copied | safe decision fields |
| `audit_export` | An export response body was successfully read | `format` |
| `audit_setup_recognized` | The workspace surfaced a project in Mneme setup mode (M1.3) | none |

### M1.3 activation funnel mapping

The minimum activation funnel maps onto the existing analytics architecture
as follows — no new analytics platform:

| Funnel step | Mechanism |
|---|---|
| Audit completed | `audit_complete` event |
| Baseline saved | `audit_baseline_saved` event |
| Install intent | `cta_click` with `cta_intent=install_mneme_setup` (and `setup_command_copy`) |
| Setup started / completed | Recorded server-side by the Audit pairing API (setup reference redemption: `setup_audit_id`, `setup_completed_at`, `redeemed_mneme_version`); observed by the workspace as `audit_setup_recognized` |
| Pilot CTA clicked | `cta_click` with `cta_intent=start_pilot` (post-setup) or `request_pilot` |
| Pilot started | Recorded server-side: project lifecycle transitions to `pilot` via the explicit project update endpoint |
| Protection activated | Recorded server-side: project `activation_state=active` (explicit; post-M1.3) |
| Re-audit completed | `audit_reaudit_start` / `audit_reaudit_complete` events |

The eight Audit summary fields are `decisions_discovered`,
`protection_relevant`, `protected_count`, `mneme_ready_count`,
`requires_modelling_count`, `guidance_count`, `current_protection`, and
`identified_mneme_potential`. These values, all comparison counts, and both
comparison deltas are copied verbatim from validated backend responses.
Analytics must never calculate or reconstruct an Audit score.

Safe decision fields are `protection_classification`, `evidence_confidence`,
`has_proposed_rule`, and the allowlisted `rule_type`. Rule patterns, decision
text, evidence/source paths, repository data, audit/project/decision IDs,
commit SHAs, credentials, and tokens are never parameters.

Every Audit event also carries `page_type=audit`, a templated `source_page`,
and, where declared, `content_segment`. `cta_click` continues the existing
canonical contract and carries sanitized `cta_destination` and bounded
`link_text`; Audit and pilot identifiers/query values are stripped from the
destination. Screen paths use these templates only:

```
/audit/workspace/
/audit/workspace/audit/:auditId
/audit/workspace/audit/:auditId/decisions/:decisionId
/audit/workspace/audit/:auditId/gaps
/audit/workspace/project/:projectId
/audit/workspace/project/:projectId/compare
```

Audit CTA intents include `run_audit`, `try_demo`, `private_repo_docs`,
`install_mneme`, `discuss_pilot`, and the M1.3 activation intents
`install_mneme_setup` (Install Mneme → creates an opaque setup reference),
`setup_command_copy` (copy the setup command), and `start_pilot`
(post-setup pilot CTA), alongside the existing navigation, report, export,
baseline, and decision CTA intents.

### Release sequence

1. Before merging the replacement analytics PR, configure and publish GTM: add
   version-2 Data Layer Variables for every Audit parameter named above,
   plus `page_location`, `page_title`, and `page_referrer`; retain the existing
   attribution DLVs from section 3.
2. Extend `Custom Event - Canonical Analytics` and its single canonical GA4
   router tag to the Audit events. Explicitly map each event parameter; do not
   enable arbitrary parameter collection and do not resurrect paused legacy
   event tags.
3. Add `GA4 - Audit virtual page view`, triggered only by
   `audit_screen_view`, with GA4 event name `page_view` and the templated
   `page_path`, `page_location`, `page_title`, `page_referrer`, `page_type`,
   `audit_screen`, `source_page`, and `content_segment` values.
4. Exclude `/audit/workspace/` from the existing automatic page-load tag and
   configure its Audit-specific Google tag with `send_page_view=false`.
   Disable Enhanced Measurement browser-history page views so BrowserRouter
   transitions cannot transmit raw identifiers; the explicit virtual tag is
   the sole page-view source for the workspace.
5. Publish the container and record the new version/date here. Do not weaken
   the exact-production-host gate to force pre-merge application events into
   GTM Preview; the app cannot emit them on localhost or a preview hostname by
   design. Leave all four paused legacy tags untouched pending the separate
   zero-legacy BigQuery confirmation.
6. Immediately after the GTM publish, squash-merge the replacement analytics
   PR and allow the normal production deployment to complete. A merge or
   started deployment is not deployment proof; use the repository deployment
   evidence contract.
7. Immediately validate the deployed production workspace with Tag Assistant
   and GA4 DebugView: one templated `page_view` per screen; no raw identifiers;
   fresh-create `audit_start` then `audit_complete`; no completion on refresh;
   persistence-confirmed baseline events; mutually correct re-audit outcomes;
   backend comparison values; pattern-free decision/copy events; export only
   after body completion; and intact `source_page`, `link_text`, and
   `content_segment` CTA attribution.
8. If an identifier leaks or page views duplicate, disable the Audit GTM
   configuration immediately (or deploy a build with
   `VITE_AUDIT_GTM_ENABLED=false`) and roll back the application deployment as
   appropriate. Confirm the next BigQuery daily export before deleting any
   paused legacy configuration.

## 11. ADR checker events — routed in container version 12 (2026-12-17)

`/tools/adr-checker/` is a static page that posts one pasted ADR to the
stateless `POST /api/v1/check` endpoint on the Audit API. It pushes three
events of its own, with the same dev-host suppression as `cta-analytics.js`.
Every parameter is a category, a count or a duration. The pasted text, any
statement, rule pattern, heading or file name, and any hash of the content
are never sent.

| Event | Meaning | Parameters beyond `page_type`/`source_page` |
|---|---|---|
| `tool_check_start` | A check request was sent | `tool`, `input_size_bucket` |
| `tool_check_complete` | A response passed the page's shape check and rendered | `tool`, `duration_ms`, `mneme_ready_count`, `requires_modelling_count`, `guidance_count`, `unclassified_count`, `protected_capped` |
| `tool_check_error` | Local validation, the network or the API failed | `tool`, `error_code` |

Allowed values:

```
tool:               adr_checker
input_size_bucket:  lt_1kb|1_4kb|4_16kb|16_64kb
error_code:         http_<status>|network_error|invalid_response|missing_input|too_large
protected_capped:   true|false   (a pasted Mneme-format ADR that the Audit would call
                                  Protected; the checker reports it as Mneme-ready)
```

`page_type` is `other`: `pageType()` in `cta-analytics.js` has no `/tools`
entry, and `source_page` (`/tools/adr-checker`) identifies the page.

The counts belong in the **Evaluation** bucket (section 6) next to
`audit_start`/`audit_complete`, but report them separately: a checker
completion is one pasted file, not a repository audit.

Container work before the page ships:

1. Add `tool_check_start|tool_check_complete|tool_check_error` to the
   `Custom Event - Canonical Analytics` regex.
2. Add version-2 Data Layer Variables for `tool`, `input_size_bucket`,
   `mneme_ready_count`, `requires_modelling_count`, `guidance_count`,
   `unclassified_count` and `protected_capped` (`duration_ms` and
   `error_code` exist from section 10) and map them on
   `GA4 - Canonical dataLayer event`.
3. Publish, record the version here, and verify in Tag Assistant on the
   live page.

Pilot thresholds (30 days, from `scripts/audit_health_report.py`): 30
`tool_check_start`, 20 `tool_check_complete`, 4 result-to-Audit
`cta_click` events, 1 qualified pilot inquiry.

Container version 12, "Route ROI calculator and ADR checker tool events
(tool_calc_*, tool_check_*)", published 2026-12-17: the `Custom Event - Canonical
Analytics` regex gained `tool_check_(start|complete|error)` and
`tool_calc_(start|complete|copy|cta)`; five version-2 DLVs were added (`tool`,
`cta_target`, `input_size_bucket`, `unclassified_count`, `protected_capped`) and
mapped on `GA4 - Canonical dataLayer event` (the checker's other parameters were
already mapped). The regex and all five mappings were confirmed in the live
`gtm.js`. Before this version neither event family was routed, so GA4 has no
`tool_check_*` or `tool_calc_*` events before 2026-12-17: the ADR checker's
30-day review counted zero checks because of this gap, not as a usage result.
Delivery to GA4 and the BigQuery export is not yet verified against real traffic.

## 12. Governance ROI calculator events — routed in container version 12 (2026-12-17)

`/tools/governance-roi-calculator/` is a static page. The calculation runs in
the browser (`roi-calc-v2.js`) and nothing the visitor enters is sent
anywhere. It pushes four events of its own, with the same dev-host
suppression as `cta-analytics.js`. No event carries an input value, a result
or anything derived from them: not the violation count, hours, hourly cost,
coverage, break-even count or whether the estimate clears it.

| Event | Meaning | Parameters beyond `page_type`/`source_page` |
|---|---|---|
| `tool_calc_start` | The first input change in a page view | `tool` |
| `tool_calc_complete` | A valid result was on screen after the visitor changed the example values (once per page view) | `tool` |
| `tool_calc_copy` | The "Copy the business case" button was used | `tool` |
| `tool_calc_cta` | A click on the page's pilot or Audit button | `tool`, `cta_target` |

Allowed values:

```
tool:        governance_roi_calc
cta_target:  pilot|audit
```

`page_type` is `other`, as for the ADR checker (section 11). The pilot and
Audit buttons also send the canonical `cta_click` through `cta-analytics.js`;
`tool_calc_cta` exists so the tool's own funnel reads from one event family.
Report `tool_calc_cta` next to `cta_click`, never added to it.

Container work before the page ships:

1. Add `tool_calc_start|tool_calc_complete|tool_calc_copy|tool_calc_cta`
   to the `Custom Event - Canonical Analytics` regex.
2. Add a version-2 Data Layer Variable for `cta_target` (`tool` exists from
   section 11) and map it on `GA4 - Canonical dataLayer event`.
3. Publish, record the version here, and verify in Tag Assistant on the
   live page.

Provisional 30-day thresholds (sales-enablement asset with no search channel;
see the scope in `mneme-growth-ops`): 15 `tool_calc_complete`, 5
`tool_calc_copy`, 3 `tool_calc_cta`, and at least 1 pilot conversation where
the prospect used the calculator.
