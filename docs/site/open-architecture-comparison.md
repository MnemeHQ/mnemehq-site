# Open Architecture comparison pages

Rule version: `oa-comparison/0.1`, written 2026-12-17. Internal; not rendered on the site.
Status: proposed. The owner reviews these rules before the first comparison is drafted.

Related: `docs/site/open-architecture-generator.md` (the profile contract; where this document is silent, that
contract applies), `docs/site/open-architecture-selection-rule.md` (how a profile's decisions are chosen), and
task 4 of the OA search and discovery plan (`docs/plans/2026-12-17-oa-search-discovery-plan.md` in
MnemeHQ/mneme-growth-ops). Owner decisions D1 and D3 of 2026-12-17 allow single comparison pages before a
collection has five profiles, and choose the first pair from projects already in, or addable to, the
ten-profile MVP order.

## Purpose

A comparison page puts two Open Architecture profiles side by side on one engineering problem, such as how two
developer portals organise plugins. It serves readers who search for "<project> vs <project>" or "<approach> vs
<approach>". It shows what each project's own records decide about that problem, and where they differ. It never
says which project is better.

## When a comparison may be written

All four must hold. If one fails, there is no page.

1. **Both projects have published profiles.** Each is in `data/open-architecture/published.json` with an approved
   bundle. A comparison never reads a project that has no profile, and never reads a project's files directly: it
   uses only the decisions in the two profiles.
2. **They share a topic.** The topic and its aspects (the rows) are named in the data file and approved by the
   owner with the pair. Each project has at least two documented decisions placed in those rows. A page where
   one side fills fewer than half the rows is not written.
3. **The owner picks the pair** (D3), after the candidates are listed with their US search volume and a look at
   the live search results for the comparison query.
4. **Exactly two projects.** The URL, title and layout below assume two.

## Where it lives

- URL: `/open-architecture/compare/<a>-vs-<b>/`, slugs in alphabetical order, so each pair has one URL.
- Before the first page: add `compare` to `RESERVED_SLUGS` in `scripts/build_oa_profile.py`, and update
  `test_no_fixture_reaches_the_site_tree` in `scripts/test_build_oa_profile.py`, which lists every
  `/open-architecture/` URL the sitemap may contain.
- Each compared profile links to the page from a new "Compared with" line in its Related block, marked
  `data-oa-event="oa_profile_click"` with `data-oa-target` set to the comparison slug. Mneme links in Related
  keep `oa_related_click`. The hub links to comparisons only once there are at least two.
- The page is indexed, self-canonical, and listed in `site/sitemap.xml` and `site/llms-full.txt` (and in
  `site/llms.txt` only if it stays under its size limit).

## Page shape

Short, per the owner's review of the ADR examples page (2026-12-17): a reader who arrives from search should get
the answer in one screen, with the research detail one click away on the profiles.

1. **Title and lede.** H1 "`<A>` vs `<B>`: `<topic>`", where the topic names the shared problem, such as "how
   plugins are organised". The lede is at most 40 words: one sentence on the problem and one on what the page
   compares.
2. **Independence line**, in the byline style: "Mneme HQ did this work independently. `<A>` and `<B>` are not
   affiliated with Mneme HQ." It is followed by the review status, derived from the decisions on the page in the
   same way the profiles derive it: while none carries a maintainer review status, "The maintainers have not
   confirmed these summaries."
3. **Number tiles.** For each project: decisions compared and source files cited. Counts only.
4. **Side by side.** One row per aspect, at most six rows. Each cell restates one or more of that project's
   decisions in at most 30 words, shows the decision's Lifecycle chip as the profile does, and links to the
   decision on the project's profile (`/open-architecture/<slug>/#<decision id>`). A project with no decision
   placed in a row shows "Not among the decisions in our `<Project>` profile", never a guess.
5. **Where they differ.** At most three items. An item names the two decisions and gives each project's reason
   from the decision's `rationale` only when both are present. If either is null, the item states the difference
   without reasons. The words used for a missing reason are "Why: Unknown", as on the profiles.
6. **What this does not tell you.** Fixed bullets: the page covers what the records say, not whether the code
   follows them; each profile reads a selection of the project's records, so a missing decision may exist in a
   record not selected; and each project was read at its own pinned commit, shown with the date it was read.
7. **Next.** Links to both profiles, then the end block. As on the profiles, the Audit is the only primary
   button, once, in the end block (`data-cta-intent="audit"`, `data-oa-event="oa_audit_cta_click"`); the ADR
   checker may appear as an outline button.

Word budget: at most 250 words of page prose, not counting the side-by-side cells.

## Content rules

- **Traceable.** Every cell and sentence rests on decision ids in the two approved bundles. Nothing comes from
  the projects' websites, blogs or issues.
- **No verdict.** Banned in the editorial wording (headings, lede, cells, "where they differ"): better, best,
  worse, superior, more mature, wins, ahead, leader, modern, outdated, recommended choice, "you should choose",
  and any score, rating, ranking or percentage. Text quoted from the bundles is checked by the claim audit, not by
  the word list, because a record may itself use "best" or "should".
- **Documented only.** Inferred decisions are never used; the build fails if one is placed.
- **Keep the record's force.** A cell's verb matches its decision's statement: "should", "recommends" and "prefer"
  stay so, and a rule in a record is not described as the repository's current state. The Lifecycle chip shows
  where each decision stands; "unknown" stays "unknown".
- **No Mneme product claims** on the page outside the Related and end blocks.
- **No diagrams** unless every element maps to a cited decision. None by default.
- **Dates.** Show each profile's `reviewed_at` date and the short pinned commit. If the two dates are more than
  twelve months apart, the lede says so, or the page waits until the older profile has a new snapshot.

## How it is built

Generated, not hand-written, following the ADR examples page.

- One data file per page, `data/open-architecture/comparisons/<a>-vs-<b>.json`: both projects' slugs and their
  `snapshot_digest`s (as `presentation.json` binds its records), the topic, the rows (an aspect id and title,
  plus, per project, the decision ids and a cell of at most 30 words), and the "where they differ" items with
  their decision ids.
- `build_oa_profile.py` renders it and fails closed when a project has no published profile, a digest does not
  match (a new snapshot needs the page reviewed again), a decision id is not in the bundle or is inferred, a cell
  is over 30 words or more than one line, a banned word appears in the editorial wording, a row has no decision on
  either side, a side fills fewer than half the rows, or two cited decision ids would collide as page anchors.
- Statements, lifecycles, reasons and links come from the bundles. The data file holds only the editorial cell
  wording and the grouping, so no bundle or digest changes and no re-approval is needed.
- Search surface: `TechArticle` JSON-LD with an `about` entry for each project and an `isBasedOn`
  `SoftwareSourceCode` entry for each pinned revision (commit as `version`), plus a `BreadcrumbList`; publication
  dates are constants, as for the other section pages.
- OG card: a record in `site/og/cards.yaml`. Paths under `open-architecture/` default to the editorial family;
  set the family explicitly so the card reads as a comparison.
- Analytics: the page sets `page_type: open_architecture` and both slugs (a comparison meta tag beside
  `mneme:oa-project`, added to `oa-analytics` and the GTM tagging requirements); cell links fire
  `oa_profile_click` with `data-oa-target`, and source links fire `oa_source_click`.

## Review gates

In order, all required before merge:

1. The topic, rows and pair approved by the owner, then a text draft of the page shown in chat before any build.
2. Claim audit by a fresh Opus agent (`.claude/skills/claim-audit/SKILL.md`), every sentence checked against the
   bundles and the upstream records at the pinned commits, repeated with a new auditor until `VERDICT: PASS`.
3. `stop-slop` at least 35/50, `scripts/lint_prose.py` with zero errors, and a cold read of the built page.
4. `site-ux` at least 40/50 for the first page, which introduces the side-by-side layout.

## Measuring

Each page gets the measurement set in `docs/plans/2026-12-17-oa-search-measurement.md` (growth-ops), and a
30-day check of impressions and clicks on its comparison query before a second comparison is written.

## Open questions for the owner

1. Raise the minimum from two documented decisions per project to three, so a page has more than a thin table?
2. Show the ADR checker as the outline button in the end block, or the methodology?
