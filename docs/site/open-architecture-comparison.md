# Open Architecture comparison pages

Rule version: `oa-comparison/0.1`, written 2026-12-17. Internal; not rendered on the site.
Status: proposed. The owner reviews these rules before the first comparison is drafted.

Related: `docs/site/open-architecture-generator.md` (the profile contract), `docs/site/open-architecture-selection-rule.md`
(how a profile's decisions are chosen), and task 4 of the OA search and discovery plan
(`docs/plans/2026-12-17-oa-search-discovery-plan.md` in MnemeHQ/mneme-growth-ops). Owner decisions D1 and D3 of
2026-12-17 allow single comparison pages before a collection has five profiles, and choose the first pair from
projects already in, or addable to, the ten-profile MVP order.

## Purpose

A comparison page puts two Open Architecture profiles side by side on one engineering problem, such as how two
developer portals organise plugins. It serves readers who search for "<project> vs <project>" or "<approach> vs
<approach>". It shows what each project's own records decide about that problem, and where they differ. It never
says which project is better.

## When a comparison may be written

All four must hold. If one fails, there is no page.

1. **Both projects have published profiles.** Each is in `data/open-architecture/published.json` with an approved
   bundle. A comparison never reads a project that has no profile.
2. **They share a topic.** Each project has at least two documented decisions on the same engineering problem.
   Write the decision ids down before drafting. "Not recorded" may appear, but a page where one side is mostly
   "Not recorded" is not a comparison and is not written.
3. **The owner picks the pair** (D3), after the candidates are listed with their US search volume and a look at
   the live search results for the comparison query.
4. **Two projects, three at most.** Three only when all three share the topic under rule 2.

## Where it lives

- URL: `/open-architecture/compare/<a>-vs-<b>/`, slugs in alphabetical order, so each pair has one URL.
- `compare` must be added to `RESERVED_SLUGS` in `scripts/build_oa_profile.py` before the first page, so no
  profile can take that slug. (Not done yet; it lands with the first comparison.)
- Each compared profile links to the page from its Related block. The hub links to comparisons only once there
  are at least two.

## Page shape

Short, per the owner's review of the ADR examples page (2026-12-17): a reader who arrives from search should get
the answer in one screen, with the research detail one click away on the profiles.

1. **Title and lede.** H1 "`<A>` vs `<B>`: `<topic>`", where the topic names the shared problem, such as "how plugins are organised".
   The lede is at most 40 words: one sentence on the problem and one on what the page compares.
2. **Independence line**, in the byline style, always: "Summaries by Mneme HQ, which is not affiliated with these
   projects. The maintainers have not confirmed them."
3. **Number tiles.** For each project: decisions compared and ADR files cited. Counts only.
4. **Side by side.** One row per aspect of the topic, at most six rows. Each cell is one line restating a cited
   decision and links to that decision on the project's profile. A project with no decision on an aspect shows
   "Not recorded in the records we read", never a guess.
5. **Where they differ, and why.** At most three items. Each names the two decisions and gives each project's
   reason only where its record states one (the decision's `rationale`); otherwise "reason not recorded".
6. **What this does not tell you.** Two or three fixed bullets: the page covers what the records say, not
   whether the code follows them; each project was read at its own pinned commit, given with its date; and absent
   decisions are absent from the records read, not proof of absence.
7. **Next.** Links to both profiles and to the ADR files, then one end block with one primary button (the ADR
   checker or the Audit, never both as primary).

Word budget: at most 250 words of page prose, not counting the side-by-side cells.

## Content rules

- **Traceable.** Every cell and sentence rests on decision ids in the two approved bundles. Nothing comes from
  the projects' marketing pages, blogs or issues.
- **No verdict.** Banned in headings, cells and prose: better, best, worse, superior, more mature, wins, ahead,
  leader, modern, outdated, recommended choice, "you should choose", and any score, rating, ranking or
  percentage. The generator contract already bans scores, ratings and percentages.
- **Documented only.** Inferred decisions are left out. If one is essential, it carries the "Inferred" label and
  the claim audit checks it.
- **Keep the record's force.** A record that recommends stays "recommends"; one that is proposed stays "proposed".
  A rule in a record is not described as the repository's current state.
- **Absence is not a negative.** Write "Not recorded in the records we read", not "does not support".
- **No Mneme product claims** in the comparison itself. Mneme links appear only in the Related and end blocks.
- **No diagrams** unless every element maps to a cited decision. None by default.
- **Pinned and dated.** Both pinned commits and the dates they were read appear on the page.

## How it is built

Recommended: generated, not hand-written, following the ADR examples page.

- One data file per page, `data/open-architecture/comparisons/<a>-vs-<b>.json`: the topic, the rows (an aspect
  plus, per project, the decision ids and a one-line cell text), the "where they differ" items and their
  decision ids.
- `build_oa_profile.py` renders it and fails closed when a decision id is not in the bundle or is inferred, a
  project has no published profile, a cell is over one line or a banned word appears.
- Statements, reasons and links come from the bundles. The data file holds only the editorial cell wording and
  the grouping, so no bundle or digest changes and no re-approval is needed.

The plan suggested writing the first two by hand. Generation is recommended instead, because the ADR examples page
showed that the same checks catch wording drift before review, and the builder already has the pieces.

## Review gates

In order, all required before merge:

1. A text draft of the page shown to the owner in chat before any build.
2. Claim audit by a fresh Opus agent (`.claude/skills/claim-audit/SKILL.md`), every sentence checked against the
   bundles and the upstream records at the pinned commits, repeated with a new auditor until `VERDICT: PASS`.
3. `stop-slop` at least 35/50, `scripts/lint_prose.py` with zero errors, and a cold read of the built page.
4. `site-ux` at least 40/50 for the first page, which introduces the side-by-side layout.

## Measuring

Each page gets the measurement set in `docs/plans/2026-12-17-oa-search-measurement.md` (growth-ops), and a
30-day check of impressions and clicks on its comparison query before a second comparison is written.

## Open questions for the owner

1. Generated (recommended) or hand-written for the first page?
2. Should the minimum be raised from two shared decisions per project to three, so a page has more than a thin
   table?
3. ADR checker or Audit as the end block's primary button?
