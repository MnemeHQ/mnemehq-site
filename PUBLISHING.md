# Publishing governance for mnemehq.com

**This repository, [MnemeHQ/mnemehq-site](https://github.com/MnemeHQ/mnemehq-site), is the
canonical source and the deployment owner for [mnemehq.com](https://mnemehq.com).** The site
content under `site/`, the validation and asset tooling under `scripts/`, and the deploy workflow
under `.github/workflows/` all live here, and production is deployed from here (see
[Deployment ownership](#deployment-ownership)).

This document is the **current, canonical source of publishing governance** for the website. It
is the rulebook to follow when adding or changing pages.

## Historical decision records

The normative rules below originated as Architecture Decision Records in the product repository,
[MnemeHQ/mneme](https://github.com/MnemeHQ/mneme), while the site still lived there. Those ADRs
(ADR-003, ADR-006, ADR-007, ADR-008, ADR-011, ADR-012, ADR-015) **remain in that repository as the
immutable historical record** of why these decisions were made. This document supersedes them as
the source of *current* governance for the website: where an ADR describes the site as living in
the core repository or names the core repository as the deploy owner, that framing is historical.
The [Provenance](#provenance) section maps every source ADR to the section here that carries its
rules forward. No rule from those seven ADRs was dropped, and none was weakened.

Unchanged local mirrors of those records live under [`docs/adr/history/`](docs/adr/history/).
They retain `status: superseded` and are excluded from the site's active compiled ADR set.

The site repository later adopted its own active ADR corpus for Mneme dogfooding; see
[`docs/adr/ADR-001-site-repository-governance.md`](docs/adr/ADR-001-site-repository-governance.md).
That repository-level decision does not copy, reactivate, or replace the seven historical records.
This document remains the canonical source for their current publishing rules.

---

## How these rules are enforced

Rules fall into three kinds. Each rule below is tagged with one:

- **[CI]** Mandatory, enforced automatically. A path-filtered PR workflow runs a validator and a
  failing check blocks the PR. See [Validators](#validators).
- **[OP]** Mandatory operator procedure. Not machine-checkable end to end; it is a required manual
  step at publish or deploy time. Skipping it produces a broken or unpublished page.
- **[ED]** Editorial guidance. Enforced by human review at PR time. These protect positioning and
  conversion quality; reviewers revert changes that break them.

---

## Pre-merge review gates (all content)

**[OP] Every PR that adds or substantially changes reader-facing prose passes two review gates
before it merges, and a commercial page passes a third.** This covers every content type: insights, how-to guides, concept pages, docs
and reference pages, integration and comparison pages, persona and landing pages, and the pricing
and product pages. "Substantially" means a new page, a new section, or a rewritten paragraph; a
typo fix, a link change, registration or a date bump is exempt. None of the gates is a CI check, so
record each result in the PR body's Validation section (and, for insights, in the scope brief).

1. **Claim audit (is it true?).** An adversarial review, run as a fresh reviewer with read-only
   access, checks every claim against its source:
   - Every external citation, figure and quote is verified against the live source.
   - Every sentence about Mneme is classified SHIPPED / VALIDATED EXPERIMENT / PLANNED /
     CONCEPTUAL, and none may imply a higher maturity than the truth.
   - Category and vision claims may lead implementation, per ADR-001's claim levels in
     MnemeHQ/mneme. Concrete claims stay literal: integrations and their support levels,
     enforcement paths, rule types, evidence, versions.
   - Behaviour claims are checked against the released version named in
     `scripts/core_version.json`, never against core `main`.
2. **Comprehension and slop filter (can a reader follow it?).** All three parts are required:
   1. **Slop:** score the prose with the `stop-slop` rubric (directness, rhythm, trust,
      authenticity, density, 10 points each). It must reach at least 35/50.
   2. **Lint:** `python scripts/lint_prose.py <page>` reports zero errors (house voice: no
      "bottleneck", no em dashes as connective tissue). Fix every warning, or justify it in the
      PR. Lint the built page; for a how-to guide, that is the page `build_howto_page.py` writes.
   3. **Cold read:** a reviewer who has seen only the built page, never the brief, chat or diff,
      reports four things: what the page gets them, whether they could follow it unaided, which
      terms were unclear or used before being defined, and which sentences confuse. Every unclear
      term is defined at first use or removed, including internal names such as ADR numbers or
      codenames. For a how-to guide, the cold reader also checks that every step can be
      reproduced from what the page shows.

3. **Plain-language review (commercial pages).** New or substantially rewritten
   [commercial pages](#commercial-pages) also get a ChatGPT review for plain language, after gates 1
   and 2 pass. Apply its edits, then run the claim audit and the lint again: plainer wording can drop
   a qualifier. Where an edit would change a fact, the fact wins. The owner reads the preview before
   merge. Procedure: [`docs/site/chatgpt-copy-review.md`](docs/site/chatgpt-copy-review.md).

The gates catch different defects. The claim audit does not check whether a reader can follow the
page, and the filter does not check whether a claim is true. Run both.

---

## Repository layout and current paths

```
site/                     the static site exactly as deployed to mnemehq.com
  _snippets/              shared nav/footer/head sources (inlined into pages by scripts/sync_shared.py)
  assets/                 css, js, self-hosted fonts (+ fonts/licenses/), OG sources
  insights/               insight articles, the archive (all/), and topic hubs (topics/)
  concepts/               concept pages and the /concepts/ hub
  for/                    persona / buyer landing pages
  sitemap.xml             canonical URL list
scripts/                  deploy, validation and asset tooling
.github/workflows/        PR validators + the manual/scheduled deploy workflow
docs/site/                operational runbooks (see Related runbooks)
docs/adr/                 active site-repository decisions compiled by Mneme
PUBLISHING.md             this document
```

All rules below reference these current paths. Site assets that belong on mnemehq.com live **only**
under `site/`, and `scripts/deploy_site.py` uploads from `site/`: a full deployment walks `site/`
and uploads the files present there, and a delta deployment uploads the added, copied, or modified
`site/` paths since the `site-deployed` tag (`git diff --diff-filter=ACM site-deployed..HEAD`).
Assets placed anywhere other than `site/` are not deployed.

---

## Deployment ownership

Production deployment of mnemehq.com is owned by **this repository** and is defined entirely by
[`.github/workflows/deploy-site.yml`](.github/workflows/deploy-site.yml):

- **Triggers:** push to `main` touching `site/**` or `scripts/deploy_site.py`; manual
  `workflow_dispatch`; and a daily `schedule` at 06:00 UTC. There is **no** `pull_request` trigger,
  so untrusted PR code never runs on the deploy runner.
- **Runner:** a dedicated, repository-scoped self-hosted runner labelled `mnemehq-site-deploy`
  (`runs-on: [self-hosted, mnemehq-site-deploy]`). It leaves egress from a static, cPanel-whitelisted
  IP. This is a separate runner registration from the core repository's runner; the two are not
  shared.
- **Mechanism:** `scripts/deploy_site.py` computes the changed-file delta since the `site-deployed`
  tag (or does a full upload when no tag exists), uploads via the cPanel Fileman API, purges the
  Cloudflare cache, runs post-deploy verification, then advances the `site-deployed` tag only after
  verification passes. IndexNow notifies search engines of updated URLs.
- **Credentials** are supplied at run time from repository secrets and variables (`CPANEL_API_TOKEN`,
  `CF_API_TOKEN`, `CF_ZONE_ID`, and the `CPANEL_HOST` / `CPANEL_PORT` variables). Their **values are
  never committed** to this repository and are not reproduced in any documentation.

**[OP]** Deploy behaviour changes (triggers, runner, upload/verify/purge logic) are owned by this
repository and are made only by editing the workflow and `scripts/deploy_site.py` here.

### Scheduled publishing (insights)

**[OP]** Insights go live one per day from 13:07 UTC (later fallback slots catch a skipped run) through
[`.github/workflows/scheduled-publish.yml`](.github/workflows/scheduled-publish.yml), not by merging
a batch PR by hand.

- **Queue.** Each article has its own PR labelled `scheduled-publish`. The PR adds the article
  directory (with its pre-rendered `og-v2.png`) and one manifest at `publish-queue/<slug>.json`. The
  manifest's `publish_on` date (UTC) is the single source of truth for the publish day.
  `python scripts/publish_queue.py list` shows the queue. Adding the label is the editorial
  go-ahead: the publisher merges with no further review, so add it only after the pre-merge
  gates pass and the owner has confirmed titles and dates.
- **Publish.** Each run picks at most one due PR (earliest `publish_on`, then lowest PR number).
  It requires the PR's checks to be green, then rebuilds the PR on a fresh checkout of `main`: it
  takes only the article directory and manifest from the branch and re-runs
  `scripts/register_insight.py` dated today. That script writes the sitemap entry, archive and hub
  cards with their `hasPart` entries, the OG record and reciprocal links, then runs the catalogue
  sync. Links to insights not yet on the site are parked (a related-list item as an HTML comment,
  an inline link as plain text) and restored when their target publishes, so queued articles that
  link to each other never ship a dead link. The run then executes the validators, force-pushes the result to the PR branch,
  squash-merges it and dispatches the deploy workflow. Rebuilding from `main` is what stops queued
  PRs from conflicting on the shared index files.
- **Failure.** A failed run labels the PR `publish-blocked` and comments the run link. Blocked PRs
  are skipped until a person removes the label. A missed day is not made up: the backlog drains
  one article per day.
- **Deployment evidence is unchanged.** A merge by the workflow token does not fire the
  push-triggered deploy, so the publisher dispatches it. Deployed still means a successful deploy
  run for the merged `main` SHA and `site-deployed` at that SHA.
- **Not scheduled:** concept pages, docs, landing pages and other site edits merge normally.

---

## Deploy and asset conventions

*Source: ADR-003. Historical rationale in the core ADR record.*

- **[OP] Canonical deploy path.** All site assets that belong on mnemehq.com live under `site/`.
  Do not place site assets in the repository root or other directories and expect them to deploy.
- **[OP] Working files stay out of `site/`.** Pages downloaded for editing, half-finished drafts,
  and scratch copies live in the repository root or a `scratch/` directory (gitignored), never under
  `site/`, and are never deployed.
- **[OP] Asset versioning for cache-busting.** cPanel shared hosting does not reliably overwrite
  files in place, and there is no CDN purge-by-hash. When a static asset (image, font) changes, ship
  it under a **new versioned filename** (`logo.png` -> `logo-v2.png` -> `logo-v3.png`;
  `og.png` -> `og-v2.png`) and update every HTML reference in the same change. Do **not** rely on
  query-string cache-busting (`?v=2`); it does not change the server-side file. (Current live assets
  include `logo-v3.png` and `favicon-v2.png`.)
- **[ED] Logo and image formats.** The site uses a dark background (`#0c0c0d`). The nav logo is a
  transparent PNG with light-coloured marks; the favicon is a square PNG; OG images are opaque PNG
  at exactly 1200x630 (see [OG images](#og-images)). The dark-navy 2000x2000 logo variant is not
  used on the dark site (it creates a visible box in the nav).
- **[CI] Nav and page structure.** All pages share the canonical nav and footer, with the correct
  `.active` state per section and homepage anchor links (`/#how-it-works`, `/#benchmarks`). Nav and
  footer consistency is enforced by `scripts/check_nav_footer.py`; the mobile sticky/hamburger nav
  is enforced by `scripts/check_sticky_nav.py`.
- **[ED] Typography.** Body / nav / UI text is **Inter**; the hero `h1` **only** uses **Instrument
  Serif**; code, terminal, and labels use **DM Mono**. Instrument Serif must not appear on `h2`,
  `h3`, or any sub-heading.
- **[CI] Hub-page completeness for every URL segment.** Every directory referenced from the nav,
  footer, or `site/sitemap.xml` must have an `index.html` at that directory. A subpage must never be
  reachable under a parent that returns 404 (add `/for/index.html` before shipping `/for/cto/`). The
  per-cohort hubs are checked by `scripts/check_for.py`, `scripts/check_compare.py`,
  `scripts/check_concepts_schema.py`, and `scripts/check_supported_languages.py`.
- **[CI] Breadcrumb depth mirrors URL depth.** Both the JSON-LD `BreadcrumbList` and the visible
  breadcrumb nav carry one `ListItem` per URL segment, in order (a page at `/for/cto/` has
  `Home -> For -> For CTOs`). When a hub page is added, every subpage's breadcrumb is updated to
  route through it in the same change.
- **[OP/ED] CSS class hygiene.** Every `class="..."` on an element inside `<body>` must resolve to a
  CSS rule on the same page (inline `<style>`) or an allowlisted state class (`active`, `open`,
  `hidden`, `selected`, `current`, `sr-only`). Typos in `class=` produce silent layout failures. The
  `style.classes` rule in `scripts/seo_check.py` surfaces violations, but `seo_check.py` runs
  **warn-only** inside `scripts/deploy_site.py` and does not block the PR or the deploy. Treat class
  hygiene as a mandatory review item at publish time.
- **[OP] Delta-deploy and file renames.** `scripts/deploy_site.py` computes its upload delta with
  `git diff --name-only --diff-filter=ACM site-deployed..HEAD`. Git-detected renames (`R`) are
  excluded by that filter and will not upload. When a rename is part of a deploy (for example
  `site/demo.html -> site/demo/index.html`), include the new path as a modified file (a
  trailing-newline edit on the post-rename path is the standing workaround) and remove the old path
  on the host so existing `.htaccess` rewrites do not redirect into a newly-empty directory.
- **Boundary note.** `theovalmis.com` pages are a separate personal site, never part of the Mneme
  deploy, and never live under `site/`.


---

## Interaction and UX design standards

These principles govern product and website interaction design. The goal is to reduce the amount of
thinking a user must do to understand the interface, choose an action, and continue a task. They are
**[ED]** standards: apply them during design and implementation review, and do not trade them away
for visual novelty.

1. **Easy to reach.** Put frequent destinations, primary actions, and the next likely step where the
   user can find and reach them without unnecessary navigation. Do not bury high-frequency actions
   behind extra menus or make users traverse unrelated sections to continue a task. On small screens,
   keep important controls comfortably reachable and avoid forcing repeated long-distance movement.

2. **Fewer choices.** Show the choices that matter for the current task and defer secondary options
   until they become relevant. Prefer progressive disclosure over presenting the entire product at
   once. Reducing choices must not hide required functionality; it should remove irrelevant decisions
   from the current moment.

3. **Show progress.** Multi-step flows must make state visible: what is complete, what is happening
   now, and what remains. Long-running or asynchronous actions must communicate status rather than
   leaving the user to infer whether anything happened.

4. **Familiar patterns.** Prefer established interaction conventions for navigation, forms, buttons,
   dialogs, search, settings, and common controls. Reuse the same pattern for the same kind of action
   across Mneme. Novel interaction mechanics require a clear user benefit, not merely a visual one.

5. **Clear hierarchy.** Each screen or section must make priority obvious through layout, spacing,
   typography, contrast, grouping, and action emphasis. There should be an identifiable primary
   focus and, where applicable, one clearly dominant primary action rather than several equally loud
   calls to action.

6. **Less to hold.** Minimize working-memory demands. Keep relevant context next to the decision or
   action it affects; preserve user state and sensible defaults; expose prior selections or results
   when they are needed; and do not require users to remember values, instructions, or earlier steps
   just to continue the current flow.

**Review test:** before shipping an interface change, ask whether a user can identify where to go,
what to choose, how far they have progressed, what interaction pattern is expected, what matters most,
and what context they still need without having to keep the rest of the product in their head.

---

## Insights articles

*Source: ADR-006 (SEO and schema) and ADR-015 (report-anchored titles). Historical rationale in the
core ADR record. The step-by-step registration procedure lives in
[`docs/site/insight-publishing-contract.md`](docs/site/insight-publishing-contract.md).*

**[CI]** `scripts/check_insights.py` (workflow
[`check-insights.yml`](.github/workflows/check-insights.yml)) is the publishing gate. For every
`site/insights/<slug>/index.html` it requires all of:

1. A sitemap entry in `site/sitemap.xml`.
2. An index card on at least one approved surface (the archive `site/insights/all/index.html` or a
   topic hub under `site/insights/topics/<hub>/index.html`).
3. A co-located `og.png` and `og:image` / `twitter:image` tags that resolve to a file under `site/`.
4. At least one incoming internal link.
5. A visible `<nav class="breadcrumb-nav">` breadcrumb with the three-item `Home -> Insights ->
   article` path.
6. A `BreadcrumbList` JSON-LD entry mirroring the visible breadcrumb.
7. A `TechArticle`/`Article` JSON-LD entry with matching `url` and non-empty `headline`.
8. A `CollectionPage` `hasPart` entry in the archive (or homepage) hub.

The same workflow runs `scripts/sync_insights_catalog.py --check` so every archive card's derived
`data-published` value and static `<time datetime>` element stay synchronized with its article's
canonical `article:published_time` metadata. Run the script without `--check` after adding or
updating an archive card.

When archive membership, card copy, schema, or catalogue UI changes materially, update the
`CollectionPage.dateModified` value and the `/insights/all/` sitemap `<lastmod>` to the same truthful
ISO date. Do not auto-bump either value during a routine or no-op catalogue date sync.

**[OP]** Required `<head>` scaffolding for every article (not all fully machine-checked): canonical
meta tags (`<title>` ending ` — Mneme HQ`, a 150-160 char `description`, `robots`, `canonical`,
`author`), `og:type=article` with the `article:*` properties (`published_time`, `author` -> the
`/founder/` URL, `section`), and Twitter card tags. Registration is a manual step: the pipeline does
**not** auto-discover articles, auto-insert sitemap or hub entries, or auto-create OG templates.

**[ED] Report-anchored titles (ADR-015).** When an article's spine is a named, searchable external
artifact (a report, study, survey, framework, playbook, or named system):

- Lead the `<title>` and `<h1>` with the **verbatim** searchable entity name (plus year if the name
  carries one), before any editorial angle, so it survives ~60-char title truncation and matches the
  query. Pair the entity with a hook (`<entity>: <angle>`); do not ship a bare keyword.
- Keep that entity string **identical** across all six title-bearing fields: `<title>`, `<h1>`,
  `og:title`/`twitter:title`, the JSON-LD `headline`, the `BreadcrumbList` final item `name`, and
  the inbound internal anchor text (index card + any cross-links).
- Lead the meta description (unified across `description`/`og:description`/`twitter:description`)
  with the source and a concrete figure **verified against the article body**, then pivot to the
  governance angle.
- The OG card headline leads with the same entity (see [OG images](#og-images)).
- **Do not retrofit** this onto original-concept or POV pieces; a report cited only as a supporting
  stat does not make an article report-anchored. Leaving a concept-first title on an original piece
  is correct.

**[ED] Editorial standards.** Publish an article only when it targets a distinct query, adds new
evidence to a thesis, creates an entry point from a named report/vendor/paper, or supports a
cornerstone through internal linking. Lead with the recognizable entity for SEO, then pivot to the
governance interpretation (News -> Problem -> Governance). Target engineering leaders, not individual
developers. Do not publish merely because a company announcement can be reframed as "this also needs
governance." House voice: concrete and declarative; never the word "bottleneck"; no em dashes as
connective tissue; the domain is always `mnemehq.com`.

## Video structured data

**[CI] VideoObject scope.** `VideoObject` JSON-LD is reserved for dedicated, video-first demo pages
under `/demo/` where a visible player or click-to-load video facade is part of the page experience.
Concept and insight pages may embed a supporting video, but they must not advertise that video as the
page's primary structured result. Do not create video-first pages solely for Google Video unless
Google Video is an approved acquisition channel. The validator is
[`scripts/check_video_markup.py`](scripts/check_video_markup.py).

---

## OG images

*Source: ADR-007. Historical rationale in the core ADR record. Superseded pipeline retired in the
og-card-system cutover; card copy and structure now live in the manifest, not per-page HTML
templates.*

**[OP]** Card copy, family, and layout data for every page live in one manifest,
[`site/og/cards.yaml`](site/og/cards.yaml), keyed by site-relative page path. There is no per-page
HTML template to hand-author. Render cards with:

```
python scripts/render_og.py --strict --out site
```

`--strict` requires every page to carry an explicit manifest record (a silently-derived generic
card is exactly the drift this system replaces). `--dry-run` validates every record without
touching a browser or writing files. `--only <path>` renders/validates a single page. Rendering is
pinned to a specific Chromium build so cards are reproducible; see `scripts/render_og.py --help`.
`scripts/check_og_coverage.py` (CI) enforces that every page has a record, every record has a page,
and every page's advertised `og:image` is exactly what the manifest would reproduce.

**[OP]** Per the asset-versioning rule above, cards render to the same file name across the whole
site: **`og-v2.png`**. Every page carries all four OG/Twitter image tags:

```html
<meta property="og:image"        content="https://mnemehq.com/<path>/og-v2.png" />
<meta property="og:image:width"  content="1200" />
<meta property="og:image:height" content="630" />
<meta property="og:image:alt"    content="<card alt text>" />
<meta name="twitter:image"       content="https://mnemehq.com/<path>/og-v2.png" />
<meta name="twitter:image:alt"   content="<card alt text>" />
```

**[ED] OG design system** (every OG image follows the site design language):

| Property | Value |
|---|---|
| Dimensions | 1200 x 630 px, exact (no skew, no letterbox) |
| Background | `#0c0c0d` |
| Accent | `#b5cc7a` (sage) |
| Text / muted | `#e8e8ec` / `#88889a` |
| Heading font | Instrument Serif (italic accent word in `#b5cc7a`) |
| Body font | DM Mono |
| Logo text | **"Mneme HQ"**, never "Mneme"; top-left, always visible |

LinkedIn caches OG images aggressively; use the LinkedIn Post Inspector to force a refresh after a
change.

---

## Commercial pages

*Source: owner and ChatGPT review, 2026-12-03 ("Website Commercial Clarity and Conversion"). ADR-001
in MnemeHQ/mneme governs the category; nothing here changes it.*

Commercial pages are the homepage, `/pricing/`, `/pilot/`, enterprise pages, `/use-cases/` pages and
`/for/` persona pages. Their reader is deciding whether Mneme is worth a next step. Most of them
arrive without the vocabulary the rest of the site uses, so these pages carry the strictest
plain-language rules on the site. The rules below add to the house rules elsewhere in this file
(the house voice that `scripts/lint_prose.py` enforces, including its banned words and no em dashes as connective tissue, and the terminology lock with its amendments) and
never relax them. Where an entry under [Conceptual authority and editorial
discipline](#conceptual-authority-and-editorial-discipline) is stricter, it wins.

**[ED] Each surface has one job.**

| Surface | Its job |
|---|---|
| Commercial pages | Sell the outcome: what changes for the team, and the next step |
| Product pages (`/how-it-works/`, `/architecture/`, `/demo/`, `/audit/`) | Explain the mechanism |
| Docs, how-to and setup pages | Explain the implementation |
| Insights, concepts and research | Build authority |

A commercial page that starts explaining the mechanism in depth links to the product page instead.

**[ED] Writing rules for commercial pages.**

1. **Problem before mechanism.** Open each page, and each major section, with the reader's problem
   in their words. Say how Mneme works only after the reader knows why it matters.
2. **One main message per section.** If a section needs two headings to describe it, split it.
3. **Explain each concept once, then link.** Define a term at first use in one plain sentence and
   link to the page that owns it. Do not define it again further down the page.
4. **Claims match verified, shipped capability.** Every claim about Mneme passes the claim audit
   under [Pre-merge review gates](#pre-merge-review-gates-all-content) and names only what the
   released version does. Outcome language is allowed where ADR-001's claim levels allow it;
   integrations, enforcement paths, rule types and versions stay literal.
5. **Research is labelled as research.** Runtime, infrastructure and other work that is not
   shipped carries a visible "research" or "in development" label, never a feature claim.
6. **Every section ends with a relevant next action.** A link or button that fits what the
   section just said: try it, see the demo, start a pilot, talk to us. One coral primary action per
   view, per the site-ux skill.
7. **No defensive disclaimers.** Don't add apology or self-protection lines (no measured savings,
   no case study yet, not a compliance tool). State how the mechanism works once, as a fact: how
   matching works and what it needs to run, in at most two short sentences. When something on offer
   is not available (for example, Enterprise is not for sale today), say it once, where the reader
   meets it.
8. **No unmeasured value figures.** Say what changes in review time and rework in plain words. A
   figure appears only when it is measured, or is labelled as an example. Never state a saving.

**[ED] One main reader per page.** Each use-case page names one main reader, recorded in the PR
body. The reader sets the page's depth and its primary next step. Do not write a separate copy of a
use case for each role. An industry changes the example and the terms, not the template.

| Main reader | Leads with | Primary next step |
|---|---|---|
| CTO, VP Engineering | Risk, review and rework cost | `Talk to the founder` (`/contact/`) |
| Head of engineering | Delivery and review capacity | `Request a pilot` (`/pilot/`) |
| Platform, DevEx | The same rules across agents and CI | `Run the 2-minute demo` (`/demo/`) |
| Lead, architect, engineer | The rule, the output, the limits | `Run Architecture Audit` (`/audit/`) or `Install Mneme` (`/docs/#quickstart`) |

**[ED] Terminology on commercial pages.**

| Term | Role | Rule on commercial pages |
|---|---|---|
| "the decision and control layer for agentic software development" | Category (ADR-001) | Verbatim. Do not paraphrase, shorten or swap in another category |
| Decision Governance | Outcome | Name it as the result a team gets, never as the category or a product name ("decision governance" in running prose) |
| Decision Engineering | Discipline (2026-11-26 entry) | Introduce briefly and link `/concepts/decision-engineering/`, only on pages where the 2026-11-26 entry allows the term, with its scope qualifier. It never appears on the homepage, pricing, product or audit pages; putting it there needs an ADR-001 amendment and an update to that entry first |
| architectural drift | The customer problem | Lead with it. Define it once in plain words ("code that slowly stops following the decisions your team made") |
| "epistemic governance", "decision applicability", "canonical decision identity" | Internal and research vocabulary | Do not use. Say what the reader gets instead (see the rewrite table) |

**[ED] Plain-language rewrites.** Use the right-hand column on commercial pages. The left-hand terms
stay correct on concept, docs and research pages.

| Instead of | Write |
|---|---|
| decision corpus | the decisions your team has recorded (never "rules file" or "memory store") |
| decision applicability | which decisions apply to this change |
| canonical decision identity, evidence identity | a record of which decision each verdict came from |
| effective resolution, precedence semantics | when two decisions disagree, which one wins |
| governance propagation | every agent and CI job enforces the same decisions |
| enforcement path | where Mneme enforces a decision: the agent hook, `mneme check`, CI |
| verification contract | a written test of whether a decision still holds (keep "verification contract" as the link text) |
| pre-action enforcement | Mneme stops the change before the file is written (only where that path ships) |
| epistemic governance | how a team knows which decisions are current and who made them |
| prove compliance | show which decision each verdict came from |

---

## Persona / buyer pages (`/for/<role>/`)

*Source: ADR-008. Historical rationale in the core ADR record.*

**[ED] Audience-appropriate primitives.**

- **CTO / VP Engineering (`/for/cto/`):** no code blocks, YAML, command-line invocations, or
  per-tool config filenames. Frame in review capacity, architectural debt, headcount efficiency,
  vendor consolidation, audit posture, decision continuity. A "Business Outcomes" ROI section is
  required.
- **Platform / DevEx (`/for/platform/`):** may include configuration patterns and one or two short
  YAML/rules snippets. Frame in tool consolidation, multi-agent coverage, governance-as-code, rollout
  staging, override governance.
- **Staff / Principal (`/for/principal-engineer/`):** may include code-level primitives (hook
  intercept points, decision-record schema, CI gate behaviour). Frame in decision-once-enforced,
  repeated-review elimination, override observability, structural integrity across sessions.

**[ED] CTA discipline.** CTAs route to the next sensible step per audience. **Hard rule:** the CTO
page uses no "View on GitHub" CTA in the body (its primary CTA is `Talk to the founder` ->
`/contact/`); universal footer nav-links to `/github` are chrome, not CTAs. Persona pages over ~1,000
words carry a single mid-document Roadmap CTA panel (`.mid-cta-wrap` / `.mid-cta`) pointing to
`/roadmap/`, between the body and the footer CTA.

**[CI/ED] Structure.** Every `/for/<role>/` subpage and the `/for/` hub render a visible breadcrumb
above the hero (in addition to the JSON-LD `BreadcrumbList`); the `/for/` cohort schema is checked by
`scripts/check_for.py` (CI), while layout-class hygiene is a warn-only `scripts/seo_check.py` finding
reviewed at publish time. The `/for/cto/` page must
contain, in order: Hero, The Problem (review capacity vs AI throughput), Business Outcomes (ROI
cards), Why Existing Approaches Do Not Scale (comparison table), How It Works (high-level, no
engineering primitives), mid-document Roadmap CTA, Proof, CTA footer. This order applies from the
phase 2 rewrite of `/for/cto/`; business value comes before the mechanism. Content review for persona pages is a
manual gate; edits that reintroduce engineering primitives on the CTO page are reverted on review.

---

## Concepts and the knowledge graph

*Source: ADR-011. Historical rationale in the core ADR record. Step-by-step in
[`docs/site/concept-publication.md`](docs/site/concept-publication.md).*

**[ED] Namespace boundary.** `/concepts/<slug>/` is the canonical-definitions namespace
(abstraction-first, stable references, tier-tagged); `/insights/<slug>/` is the applied-arguments
namespace. Insights point back to concepts; they do not redefine them. Content that blurs the
boundary (an opinion essay posing as a concept, or a definitional stub posing as an insight) is
recategorized.

**[ED] Asymmetric cross-references.** Cross-links use the shared `.related-panel` component (rich
card list: title plus a required one-line description, never a bare `<a>` list). The direction is
asymmetric by design: a concept page's panel is **Related operational essays** (points only to
`/insights/*`); an insight page's panel is **Related governance concepts** (points only to
`/concepts/*`).

**[ED] Concept tiers.** Concepts are organized as primitives -> properties -> outcomes, plus a
failure rail and an adjacent context set. Every concept declares its tier in the concept-graph
adjacency table, which is a **private** (ADR-002, Category 3) artifact held in the internal ops
store, not in this repository. The `/concepts/` hub diagram renders the tiers explicitly.

**[OP/private] Authority telemetry.** `scripts/graph_metrics.py` emits a weighted inbound-authority
score per concept (source weights: benchmark 5; demo / use-case / integration 3; compare / concept /
works-with 2; insight 1). The scores are **internal telemetry** and are never displayed on public
pages; the adjacency table, coverage matrix, and graph-health baselines live in the private ops
store. Only the analyzer script and the rendered HTML are public.

**[ED] SVG knowledge graph.** The `/concepts/` hub SVG is editorial; not every concept belongs in
it. A concept that occupies a structural position gets a node (following the `cmap-card-*` tier
conventions); a contextual or adjacent concept is instead listed, one slug per line, in
[`docs/site/svg-omitted.txt`](docs/site/svg-omitted.txt) so the local `scripts/check_concepts.py`
validator treats the omission as intentional.

---

## Conceptual authority and editorial discipline

*Source: ADR-012. Historical rationale in the core ADR record.*

**[ED] No glossary behaviour in `/concepts/`.** Every concept page must clear all of: body content
>= 1000 words; abstraction-first naming (no page titled after a feature, tool, or product surface,
such as "MnemeCheck CLI" or "Cursor Rules Format"); argument density (at least one explicit contrast
claim, "X is not Y, because ..."); and no SEO-stub pages. A page that fails any test is rejected,
deepened, or merged. `scripts/seo_check.py` surfaces sub-1000-word concept pages as warnings; the
rest is review.

**[ED] Diagrams are infrastructure evidence, not decoration.** Four diagrams are canonical
(governance propagation, enforcement checkpoints, provenance chain, architectural drift cascade) and
are **reused, not redrawn**; new pages embed the existing primitive. Shared visual conventions:
colour tokens (`--accent` active, `--teal` secondary, `--border2` neutral), glyph ordering (outcomes
top, primitives bottom), and label typography (DM Mono for metadata, Inter for nodes). Diagrams must
parse as valid SVG and be mobile-readable. No ornamental illustrations: if a claim reads better in
prose, the prose wins and the diagram is removed. On insight pages the rule is enforced:
`scripts/check_insights.py` fails on an inline diagram `<svg>` that is not a documented exception in
`docs/site/insight-diagram-exceptions.json` (insight publishing contract, check 11). (Which canonical
primitive lives on which page is defined in the private knowledge-graph roadmap.)

**[ED] Flagship concept pages.** The four highest-authority concepts (Governance Infrastructure,
Verification Contracts, Governance Before Generation, Architectural Governance) are flagship
canonical references and carry stricter minimums: >= 1500 words; >= 4 links to other concepts; >= 3
to insights; >= 2 to demos; >= 1 to a benchmark (or a benchmark-scenario citation); >= 2 diagrams
(at least one canonical primitive); full `TechArticle` + `DefinedTerm` JSON-LD. Flagships are
maintained continuously, not snapshotted.

**[ED] Concept-to-benchmark reinforcement.** Every concept that can be empirically measured cites the
benchmark assertion that grounds it; where the data has not published yet, it cites the benchmark
scenario that would produce it, so the citation slot is visible.

**[ED] Recurring frames and terminology lock.** The "X is not governance" series (memory, prompts,
review, observability, ...) uses the full insights template and cross-links every existing entry so
it compounds; new entries ship only when the conflation is real and structural. Terminology is
stable across `/concepts/`, `/insights/`, and `/architecture/`: use "decision corpus" (not "memory
store" / "rules file"), "verification contract" (not "test case" / "assertion"), "governance
propagation" (not "rule sync" / "config distribution"), "drift" (not "regression" / "tech debt" in
the AI-coding sense), and "enforcement" (not "validation" / "checking" for the governance layer).
New terminology requires explicit consideration and a documented amendment to this file.

**[ED] Terminology amendment, 2026-09-11: "decision layer" / "decision infrastructure".** Admitted as
thesis-level vocabulary for the *industry-wide* layer that would answer whether a proposed agent action
is consistent with decisions the organization already made, as distinct from identity (who the agent
is), authorization (what it may reach), and observability (what it did). Rules of use:

- In this thesis sense, it names an *architectural position*, not a Mneme feature. Never write the
  thesis-level claim as something Mneme ships in full. Mneme's shipped scope stays "architectural
  governance" / "architectural drift prevention" over architectural decisions in a repository — write
  "implements" or "applies to one class of decision," never "builds"/"provides" the layer itself.
- Use the thesis framing only on thesis and concept surfaces (`/insights/`, `/concepts/`, `/about/`).
  It does not belong on the homepage, product, pricing, or audit pages.
- "decision corpus" remains the term for the decisions themselves. The decision layer is what acts on
  the corpus; the corpus is not renamed.
- Do not introduce "agent economy" as Mneme positioning. It may be cited as a third-party framing with
  attribution, as in `/insights/agent-economy-needs-decision-infrastructure/`.
- **Carve-out, pre-existing product usage.** "Decision layer" / "typed-decision layer" already describes
  Mneme's shipped rule-evaluation component — the thing that serves the same decision corpus to every
  agent/tool touching one repo or org (see `/use-cases/multi-agent-workflow-governance/`,
  `/compare/aider/`, `/compare/rag-coding-memory/`). That product-level usage is unaffected by this
  amendment and may appear on any surface, including product/pricing/compare pages, because it
  describes a scoped, shipped capability rather than the thesis claim above. The distinction: "the
  decision layer" naming Mneme's own component is fine everywhere; "a/the decision layer for the agent
  economy" naming the broader industry primitive is thesis-only.

**[ED] Terminology amendment, 2026-10-12: "Decision Index".** Admitted as a product term for the
persisted, versioned record of decisions in the `decision_index` section of `project_memory.json`,
authoritative since mneme-hq 0.10.0 and documented at `/docs/decision-index/`. Rules of use:
capitalise it; use it for the shipped store, not as a synonym for "decision corpus" (the set of
decisions a team maintains) or for the industry-wide "decision layer"; do not call it a "memory
store". A version is "immutable"; say what the index records (version history, lifecycle, source)
and never imply it records approver identity, which it does not.

**[ED] Terminology amendment, 2026-10-14: "engineering coherence" and "engineering decision
governance".** Admitted as concept terms, each owned by one canonical concept page:
`/concepts/engineering-coherence/` and `/concepts/engineering-decision-governance/`. Articles use
the terms and link to those pages; they do not redefine them. Neither is a category, tagline or
hero term: ADR-001 keeps "the decision and control layer for agentic software development" as the
category and forbids "governance" as the category name, so no ADR-001/013/014 change is needed and
neither term may replace the category on any surface. Rules of use:

- **Engineering coherence** is the extent to which independently executed changes stay consistent
  with the decisions, boundaries, constraints and assumptions that govern a system. "Drift" keeps
  its locked meaning and is defined relative to it: architectural drift is the degradation of
  coherence over time. Do not use "coherence" for code style or formatting consistency. The short
  form "coherence" is fine after first use. Mneme does not "create" coherence; it carries decisions
  into independent execution.
- **Engineering decision governance** is the system that determines which engineering decisions
  govern a given change, why, and with what evidence. Its product meaning comes from ADR-031
  (Decision Governance Semantics, MnemeHQ/mneme): effective resolution, governance change and
  evidence identity. ADR-031 is accepted but unreleased; describe those three as Mneme's design
  direction, not as shipped behaviour, until a release ships them. Work merged to core `main` but
  listed under "Unreleased" in the core CHANGELOG is not shipped: anchor shipped claims to the
  released version (0.10.0 as of this amendment). The short form "decision
  governance" is fine after first use. It is the umbrella over `/concepts/precedence-semantics/`
  and `/concepts/decision-continuity/`, not a replacement for "decision corpus" (the decisions
  themselves), "Decision Index" (the shipped store) or "decision layer" (the thesis-level layer,
  2026-09-11 amendment).
- Mneme did not coin either phrase. Do not write or imply that it did.
- Not admitted: "decision engineering", "decision enforcement", "decision evidence" and "decision
  infrastructure" as new defined terms ("decision infrastructure" keeps its 2026-09-11 thesis
  meaning only). "Pre-action" names a mechanism, not a category. *Reversed for "decision
  engineering" only: the 2026-11-26 amendment below admits it. The rest of this bullet stands.*
  *Amended 2026-12-10: the engineering decision governance definition above now carries a closing
  clause; the 2026-12-10 entry below is canonical.*

**[ED] Terminology amendment, 2026-11-26: "Decision Engineering".** Admitted as a discipline term,
owned by one canonical concept page, `/concepts/decision-engineering/`. Owner decision 2026-11-26;
ADR basis: ADR-014 §5 and the ADR-001 terminology entry (MnemeHQ/mneme#850). ADR-014 §5 is the
source of truth: if this entry and the ADR disagree, the ADR wins; fix this entry. It extends the
2026-10-12 decision recorded in
`docs/site/scope-briefs/2026-10-07-business-type-and-decision-governance.md`, which adopted only
"engineering decision governance" and left this term unlocked. Both terms are now locked, with
different jobs:

- **Decision Engineering is the discipline.** Use this definition verbatim wherever the term is
  defined: *Decision Engineering is the discipline of discovering, formalising, distributing,
  enforcing and verifying the engineering decisions that AI coding agents must follow in agentic
  software development.* Its five stages are Discover, Formalise, Distribute, Enforce and Verify.
  They are iterative, not a one-way pipeline. Verify means conformance to the applicable
  decisions, not correctness of the decisions and not trusted attestation. Authority (acceptance,
  precedence, supersession, effective resolution) is cross-cutting, never a sixth stage. No other
  stage list is canonical.
- **Engineering decision governance is the result.** It keeps its 2026-10-14 entry and its
  ADR-031 (DG1) meaning: effective resolution, governance change and evidence identity.
  `/concepts/engineering-decision-governance/` keeps that definition and is not renamed. Write that
  the discipline produces decision governance; never the reverse, and never use the two as
  synonyms.
- **Disambiguation is required, as its own statement.** Every page that defines the term, and any
  article that introduces it before linking to the concept page, says plainly that the term
  already has established meanings and Mneme did not coin it. Name at least decision
  intelligence (Gartner's research and the literature associated with Lorien Pratt) and the
  Manning book *Decision Engineering* by Grygoriy Gonchar; the concept page also names decision
  analysis and IBM's "architectural decision engineering" research (ADkwik, SEKE 2007). Both of
  the first two already cover putting decisions into practice, so never frame the difference as
  "they make decisions, Mneme makes them hold". Mneme's sense differs by its object and mechanism:
  machine-actionable representation, effective resolution, enforcement and verification of
  engineering decisions across AI coding agents, their harnesses and CI. Keep the disambiguation
  out of the definition sentence.
- **First external reference.** The first use on a page, and in any external piece, is the full
  form with its scope qualifier: "Decision Engineering for agentic software development". After
  that, "Decision Engineering" alone is fine. The qualifier tells a reader at first sight which of
  the established meanings is in play; it does not replace the disambiguation.
- **Position.** A peer of prompt engineering, context engineering and harness engineering. The
  canonical contrast, adapted to the surrounding voice: *Prompt engineering shapes what an agent
  is asked. Context engineering shapes what it knows. Decision Engineering shapes which
  engineering decisions it must respect, and checks that it did.* Never present the disciplines
  as a sequence in which decision engineering replaces the others, never draw it as a sixth
  runtime-stack layer, and never map the disciplines onto the ADR-014 layers.
- **Where it may appear.** Thesis and concept pages (`/insights/`, `/concepts/`, `/about/`) and
  external thought leadership (articles, talks, LinkedIn), always with the disambiguation. It is
  not a category, tagline or hero term and never appears on the homepage, product, pricing or
  audit pages; ADR-001 keeps "the decision and control layer for agentic software development" as
  the category, and moving the term there needs an ADR-001 amendment first.
- **How Mneme relates to it.** Mneme supports or applies the discipline, starting with
  architectural decisions. Never "Mneme is decision engineering", "the decision engineering
  platform", or "Mneme invented (or coined) decision engineering". When a page maps stages to
  Mneme, follow the ADR-014 §5.6 table: each mapping carries its claim-audit class (SHIPPED /
  PLANNED / CONCEPTUAL), names the released version for shipped claims, and keeps the table's
  qualifications (Discover finds candidate decisions, not reconstructed ones; Verify is
  conformance only; recorded identities are claims, not authenticated approvers).
- **Casing.** "Decision Engineering" in titles, headings and the defined-term name; "decision
  engineering" in running prose after first use, as with "context engineering". "Decision
  governance" stays lower case in prose, per the 2026-10-14 entry.
- **Still not admitted:** "Architectural Decision Engineering" (cite it as the 2007 research
  usage only), "Architecture-Driven Development", and "decision enforcement" and "decision
  evidence" as named disciplines. Decision governance or engineering decision governance as a
  commercial or product category is rejected (ADR-001 forbids governance as the category name).
- **Maturity update for the 2026-10-14 entry.** That entry anchored shipped claims to 0.10.0, when
  ADR-031 was unreleased. Since mneme-hq 0.11.0 (2026-11-07) the DG1 library ships (effective
  decision resolver, governance change resolution, canonical applicability, canonical evidence
  identity), `mneme check --json` carries canonical `rule_id` and `decision_version_id`, and ADR
  `date` no longer decides precedence. In 0.11.0 no retrieval or enforcement path consumes the
  resolver, and waivers are merged on `main` but unreleased. Anchor claims to the current released
  version and say that enforcement does not use the resolver yet.

**[ED] Terminology amendment, 2026-11-30: "Architectural Security Governance".** Admitted as a
pillar and use-case name. Owner decision 2026-11-30 (TheoV823). It names the security application of
architectural governance: a security architecture decision encoded as an enforceable constraint on
AI-generated code changes. Rules of use:

- **Not a category.** It is a pillar name, not the company category, tagline or hero term. Do not
  change the homepage category or tagline; ADR-001/013/014 (MnemeHQ/mneme) govern those, and moving
  the term there needs an ADR amendment first. It never appears as "Mneme is architectural security
  governance" or "the architectural security governance platform".
- **Shipped scope.** Claim as shipped only what core v0.11.0 ships: enforcement of encoded
  constraints on code changes through FORBID_LITERAL, FORBID_DEPENDENCY and FORBID_NUMERIC_ABOVE
  (FORBID_PATH and REQUIRE_PATH change no verdict), with PASS/WARN/FAIL verdicts (exit codes 0/1/2),
  run through `mneme check`, the Claude Code hook and CI. Concrete security claims stay literal: name
  the constraint kind and what it matches, not a security outcome. Anchor claims to the released
  version.
- **Never imply** semantic vulnerability or PII detection, SAST or SCA replacement, infrastructure
  or network policy enforcement, or runtime enforcement of agent tool authority. Runtime security
  material is labelled research.
- **Where it may appear.** Use-case, concept, comparison, insight and `/for/` pages. Industry pages
  make no customer claim until there is a case study; they need no line saying there isn't one.
- **Naming customers.** Name a customer or prospect only with written consent.

**[ED] Terminology amendment, 2026-12-10: "engineering decision governance" keeps intent, risk and
accountability explicit.** Owner decision 2026-12-10. ADR basis: ADR-014 §5.9 (amendment dated
2026-12-10, MnemeHQ/mneme#867, merge commit `9e2d703d0bf430fe6a2fac1683f6899f3bc8aaa7`), which is
the source of truth: if this entry and the ADR disagree, the ADR wins; fix this entry. It amends
the definition locked by the 2026-10-14 entry (which carries a pointer back here) and restated in
the 2026-11-26 entry. The canonical sentence is now, verbatim:

*Engineering decision governance is the system that determines which engineering decisions govern a
given change, why, and with what evidence, keeping each decision's intent, risk and accountability
explicit.*

The first part of the sentence is unchanged; the closing clause is new. Use the sentence verbatim
wherever the term is defined; the superseded wording (without the closing clause) is no longer
canonical. Rules of use:

- **Unchanged: ADR-031 stays the product meaning.** ADR-031 (DG1) covers effective resolution, governance
  change and evidence identity. Intent, risk and accountability are properties the decision's
  record makes explicit; they are not resolver inputs and add no precedence rule or trace cause,
  so no governance answer may be described as depending on them. The 2026-10-14 and 2026-11-26
  rules (concept owner page, not a category, tagline or hero term, the discipline produces it and
  never the reverse, claim anchoring to the released version) all stand. The Decision Engineering
  definition sentence is not changed by this amendment.
- **Intent** is why the decision was made and, separately, how firmly it is worded. Firmness is
  the statement-intent classification that ADR-026 originates; ADR-028 adds only the public
  `assess_decision_intent` API that returns that verdict. Do not merge the rationale a record
  states with the firmness of its wording, and do not attribute the classification to ADR-028.
- **Risk** means risk context: the consequences and risks that a decision's own record states.
  Risk context is distinct from enforcement feasibility, which is whether a decision can be
  checked deterministically (ADR-026 tier semantics, Mneme Potential). Never present enforcement
  feasibility, a tier or a Mneme Potential figure as a measure of risk. Mneme does not assess or
  score risk, and no risk field or risk calculation ships in core: never write or imply a risk score
  or estimate.
- **Accountability** means the recorded decision authority, ownership and provenance, including who
  is identified as having accepted the decision (ADR-027 acceptance; ADR-031 precedence and
  supersession). Recorded identities are preserved claims, never authenticated approvers: Mneme
  does not attest who approved, and RBAC, SSO, directory and enterprise-policy authority are out
  of scope. Write "recorded owner" or "recorded approver", never that Mneme establishes,
  verifies or enforces accountability. This is consistent with the 2026-10-12 "Decision Index"
  rule that the index records version history, lifecycle and source, not approver identity.
- **Claims.** Every use of the three terms on a page carries its claim-audit class (SHIPPED /
  PLANNED / CONCEPTUAL) and follows ADR-001 Claim Levels. Do not imply enforcement that does not
  ship. Profile pages and Open Architecture surfaces describe decisions; they never confer
  authority on them.
- **Where it may appear.** The same surfaces as the 2026-10-14 entry (concept, insight and
  documentation pages). The category line is unchanged, and the sentence does not move to the
  homepage, navigation, taglines, pricing or audit pages.


**[ED] Terminology amendment, 2026-12-31: "Time to Governance Evidence" (TTGE).** Admitted as the
name of a **proposed** metric, for insight and concept pages only. Owner decision 2026-12-31
(TheoV823). It is the elapsed time between an eligible change landing on a protected branch and
independently verifiable evidence that it met every requirement that applies to it; the insight
`/insights/time-to-evidence-agentic-software-development/` holds the canonical definition table,
and other pages link to it rather than restating it. Rules of use:

- **Proposed, not standard.** Always introduce it as a proposed metric. Never present it as an
  industry standard, a DORA metric or an established GRC measure.
- **Not a Mneme capability.** Mneme does not compute or report TTGE. Claim only what the released
  version ships that can serve as evidence (verdicts traced to the decision a rule belongs to, the
  JSON report, recorded waivers), anchored to that version.
- **Attribution.** "Time to evidence" is not our coinage: credit Michael Burtov's framing and
  acknowledge earlier use of the phrase. Never write that Mneme or anyone named coined it.
- **Where it may appear.** Insight and concept pages. It never appears on the homepage, pricing,
  product or audit pages, and it is not a category, tagline or hero term; moving it there needs an
  ADR-001 amendment first.

---

## Validators

Path-filtered PR workflows under `.github/workflows/` run these on every relevant PR; a failing check
blocks the PR. All are standard-library-only Python.

| Validator | Workflow | Enforces |
|---|---|---|
| `scripts/check_encoding.py site scripts` | `encoding-check.yml` | UTF-8, no mojibake or BOM in `site/` and `scripts/` |
| `scripts/check_nav_footer.py` | `nav-footer-check.yml` | shared nav/footer consistency |
| `scripts/check_sticky_nav.py` | `sticky-nav-check.yml` | mobile sticky/hamburger nav |
| `scripts/check_surface.py` | `surface-check.yml` | page surface system: every tiered page opted in, assets and `--mark-img` files exist, one `?v=` per surface file, builders keep the classes |
| `scripts/check_insights.py` | `check-insights.yml` | insight registration (sitemap, cards, OG, breadcrumb, schema, hub) |
| `scripts/sync_insights_catalog.py --check` | `check-insights.yml` | archive-card sortable and static publication dates match canonical article metadata |
| `scripts/check_insight_types.py` | `check-insights.yml` | one canonical content type per insight, identical across eyebrow, `article:section`, every insight card on any page, and the archive filter (consistency only: whether the label fits the article is a manual editorial review; see the insight publishing contract) |
| `scripts/check_compare.py` | `check-compare.yml` | `/compare/` hub invariants |
| `scripts/check_concepts_schema.py` | `check-concepts-schema.yml` | `/concepts/` schema graph |
| `scripts/check_for.py` | `check-for.yml` | `/for/` persona-cohort schema |
| `scripts/check_supported_languages.py` | `check-supported-languages.yml` | supported-languages schema |
| `scripts/test_deploy_verify.py` | `test-deploy-verify.yml` | deploy-verification helpers |
| `scripts/check_agent_discovery.py` | `agent-discovery-check.yml` | AI Catalog, Agent Skill integrity, MCP tool catalog/version links, llms.txt, and current-stable agreement with PyPI/core server metadata/official MCP Registry |
| `scripts/check_stale_mcp_claims.py` | `stale-mcp-claims-check.yml` | no pre-0.10.0 MCP storage claims ("Canonical reads are optional", proposals-only servers, the 0.9.0 limitations) and no nonexistent `draft` decision status anywhere in `site/` or `templates/` |
| `scripts/build_oa_profile.py --check` and `--published ... --check` (plus `scripts/test_oa_profile_contract.py`, `scripts/test_build_oa_profile.py`, `scripts/test_oa_profile_published.py`, `scripts/test_verify_oa_profile_anchors.py`, `scripts/test_handoff_oa_profile.py`) | `open-architecture-check.yml` | Open Architecture profile gate: the stdlib port of the pinned Core publication contract fails closed on schema, digest, approval, anchor and content violations, the synthetic golden page re-renders byte for byte, and the published `/open-architecture/` section re-renders byte for byte from the allowlisted, approved bundles and their committed anchor verification records (see `docs/site/open-architecture-generator.md`) |

The agent-discovery workflow also runs daily. Its local job is repository-only; its external-trust job checks the current stable version against PyPI, the core repository's `server.json`, and the official MCP Registry so a release/discovery mismatch cannot remain silent.

The separate `mcp-tool-catalog-check.yml` workflow installs the exact released `mneme-hq[mcp]` version and proves that `site/.well-known/mcp/decision-tools.json` still matches the live MCP `tools/list` contract.

Two more validators run **outside** the PR-check workflows:

- `scripts/seo_check.py` runs inside `scripts/deploy_site.py` as a warn-only pre-flight (CSS class
  hygiene, word-count floors); it never blocks a deploy but its findings are the CSS-hygiene and
  concept-length gates referenced above.
- `scripts/check_concepts.py` is a **local** concept-hub validator (run it before opening a concept
  PR); it is not wired to a CI workflow. It reads `docs/site/svg-omitted.txt`.

---

## Provenance

Every source ADR (retained historically in [MnemeHQ/mneme](https://github.com/MnemeHQ/mneme)) maps to
the section here that carries its current rules forward:

| Source ADR (core) | Scope | Carried forward in |
|---|---|---|
| **ADR-003** Site Publishing Guidelines | `site.publishing` | [Deploy and asset conventions](#deploy-and-asset-conventions); nav/typography/hub/breadcrumb/CSS rules; [Deployment ownership](#deployment-ownership) |
| **ADR-006** Insights Article SEO and Schema Requirements | `site.insights_seo` | [Insights articles](#insights-articles) + [`docs/site/insight-publishing-contract.md`](docs/site/insight-publishing-contract.md) |
| **ADR-007** OG Image Generation | `site.og_images` | [OG images](#og-images) |
| **ADR-008** Persona / Buyer-Page Content Standards | `site.persona_pages` | [Persona / buyer pages](#persona--buyer-pages-forrole) |
| **ADR-011** Knowledge-graph content architecture | `site.knowledge_graph` | [Concepts and the knowledge graph](#concepts-and-the-knowledge-graph) + [`docs/site/concept-publication.md`](docs/site/concept-publication.md) |
| **ADR-012** Conceptual-authority discipline | `site.conceptual_authority` | [Conceptual authority and editorial discipline](#conceptual-authority-and-editorial-discipline) |
| **ADR-015** Report-Anchored Insight Titles | `site.insights_seo.report_titles` | [Insights articles -> Report-anchored titles](#insights-articles) |

The historical `scripts/deploy.py` name used in ADR-003 is now `scripts/deploy_site.py`. References in
the source ADRs to the site or deploy tooling living in the core repository are historical; both live
here now.

---

## Related runbooks

- [`docs/site/insight-publishing-contract.md`](docs/site/insight-publishing-contract.md) — the full
  step-by-step contract for registering a new insight article.
- [`docs/site/concept-publication.md`](docs/site/concept-publication.md) — the checklist for
  publishing a new `/concepts/` page.
- [`docs/site/svg-omitted.txt`](docs/site/svg-omitted.txt) — the intentional-omission allowlist read
  by `scripts/check_concepts.py`.
