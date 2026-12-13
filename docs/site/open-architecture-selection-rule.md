# Open Architecture decision selection rule

Rule version: `oa-selection/0.1`, written 2026-12-11. Internal; not rendered on the site.

Related: `docs/site/open-architecture-generator.md` (the generator contract and the presentation file),
`templates/open-architecture/methodology.html` (the public methodology page), and the growth plan
`docs/plans/2026-12-11-open-architecture-hub-and-profiles-roadmap.md` in MnemeHQ/mneme-growth-ops
(section 3.3, "How many decisions per profile", and the outline in 3.4, which this rule follows).

## Purpose and scope

Each Open Architecture profile shows about ten decisions out of a project's larger set. Until now the
choice was curator judgement, limited by the exclusions each manifest lists. The criteria were not
written down, so a second curator could not reproduce a profile's set and a reader could not tell what
was left out or why.

This rule fixes how candidate decisions are found, screened and chosen. It applies to every profile cut
from the fifth onwards, and to any new version (`v<N+1>`) of the four existing profiles. The four
published v1 bundles are not re-cut to match it; the worked check below records where they differ.

The rule describes selection only. It does not change the schema, the gate, the builder or any page.
Where enforcing it needs a data or builder change, the change is listed under "Possible follow-ups" and
has not been made.

The method follows systematic-review practice: define the population, state inclusion and exclusion
criteria before looking at the candidates, apply the mechanical filters first, choose among the
remainder by a fixed order rather than by importance, and record the flow so the count of what was left
out is visible.

## Population

The population is every candidate decision in the project's own files at the pinned commit, read from
the sources the profile declares. What counts as a candidate depends on the kind of source. The kinds
and their names are the ones the builder already uses for the Source chip (`source_label`).

| Source kind | Unit | What counts as one candidate |
|---|---|---|
| ADR (files under `adr/`, `adrs/` or `architecture-decisions/`) | the record | Each record file is one candidate. A record that states two separate choices is still one candidate for counting; see "One record, several decisions" below. |
| Design principles | the principle | Each numbered or headed principle in the document is one candidate. |
| README | the section | A section that states a design choice the project makes (a "we do X", "X is never Y", "the library owns Z" statement) is one candidate. Feature lists, status tables, installation steps and roadmap items are not candidates. |
| Guide (CONTRIBUTING, files with "guide" in the name) | the section | As for README: a section that states a design rule or convention the project holds itself to. |
| Other document | the section | As for README, and only for documents the profile declares as sources. |

Rules that apply to every kind:

- The profile declares its source files before screening, in the manifest's `exclusions` and the
  coverage `basis` (or the inventory clause). Files outside the declared sources are not part of the
  population and are not counted as excluded.
- Templates, index or log pages, folder READMEs that describe the record process, and test fixtures are
  not part of the population. This matches how the coverage count already works (methodology page,
  "How many sources a profile read").
- The population is counted at the pinned commit, never later.

### Projects with no ADR set

Where a project keeps no decision records, the population is the design-stating sections of its README
and guides (and any other declared document), counted as above. Two differences follow:

1. The candidate count is a count of sections, which depends on how the curator splits the text. The
   record must say how sections were identified (for example, "second-level headings in README.md,
   CONTRIBUTING.md and RUNTIME_GUIDE.md that state a design choice").
2. There is no record-level total to show readers, so the profile keeps the existing `inventory` form
   ("read from N general documents; no ADRs to count") rather than a `coverage` figure. The candidate
   and eligible counts are still recorded internally.

Documents that describe example applications, demos or other projects in the same repository are not
sources for the library's own decisions.

## Inclusion and exclusion criteria

These are fixed before the candidates are read for selection. A curator who finds a case they do not
cover adds it to this document (with a new rule version) before using it, not after.

### Inclusion (all three must hold)

1. **States a choice.** The cited lines say the project does one thing rather than another, or holds
   itself to a rule. Description of how something works, without a choice, is not enough.
2. **Architecture-significant.** The choice constrains the structure, interfaces, data, dependencies,
   runtime behaviour or code conventions of the project. Choices about the project's process, licensing,
   governance or community are not architecture-significant for this purpose.
3. **Citable to a line range.** The choice can be anchored to a line range in a file at the pinned commit,
   so the evidence entry and its `content_sha256` can be produced.

### Exclusion (any one excludes)

| Code | Excluded when |
|---|---|
| `proposed` | The record's own status is Proposed, Draft, or its decision section says no decision has been taken. |
| `superseded` | The record says, or a later record says, that it is replaced. |
| `amended` | A later record amends it. The amending record is the candidate, and the amended one may be cited as context. |
| `template` | It is a template, index, log page or process README (normally already outside the population). |
| `process_only` | It is about how the project records decisions, contributes, licenses or governs itself, with no effect on the software's architecture. |
| `no_choice` | It describes without choosing (inclusion criterion 1 fails). |
| `not_citable` | No line range in the pinned files carries it (inclusion criterion 3 fails). |
| `roadmap` | It is a plan, a planned feature or something "being wired up". |

A record cited only as context (for example the superseded record that a replacing record points to)
stays excluded as a candidate but still counts as cited for the coverage figure, as the methodology page
already says.

Records whose status claims implementation, or that state no status at all (most principles and README
sections), are eligible. Their lifecycle stays null in the bundle unless the source states one the
schema accepts; eligibility does not depend on lifecycle.

### Inferred decisions

An inferred decision (`interpretation: inferred`) is a curator's synthesis across records, not a
candidate the project wrote down. It is outside the population, so it is never counted as identified,
eligible or selected. It still takes one of the profile's decision places, so it counts towards the size
limit below, and the number of selected candidates is the cap minus the number of inferred decisions.
If a profile includes one, the record lists it separately with the records it draws on.

## Target size

- **Cap: 10 decisions per profile**, counting inferred decisions. The schema has no maximum
  (`decisions` has `minItems: 1` only); 10 is a curator choice kept because it is readable and small
  enough for a maintainer to review.
- **Below the cap:** when fewer than 10 candidates are eligible, include all of them and stop. Do not
  fill the gap with excluded candidates (proposals, process records) or with extra decisions split from
  one record.
- **Above the cap:** not by curator choice. Going above needs an owner decision, recorded in the
  selection record with its reason. There is no standing exception.
- There is no minimum beyond the schema's one decision, but a profile with fewer than three eligible
  candidates cannot carry the 3 to 5 `selected_findings` examples and should be discussed with the owner
  before it is cut.

## Choosing when more than the cap is eligible

Never by importance, interest or how well a decision reads. The order is mechanical so that a second
curator gets the same set:

1. **Source order.** Sort the eligible candidates the way decisions already display
   (`ordered_decisions` in `build_oa_profile.py`): by source kind (ADRs, design principles, README,
   guides, other documents), then by the file's number or name in natural order, then by position in the
   file.
2. **One decision per candidate first.** Take one decision from each eligible candidate in that order
   until the cap is reached.
3. **Second decisions only if room is left.** If every eligible candidate has given one decision and
   the cap is not reached, a candidate that states a second, separate choice may give a second decision,
   again in source order.
4. **Stop at the cap.** Eligible candidates beyond the cap are recorded as "eligible, not selected
   (over cap)". That is their only reason; no other reason is given or implied.

### One record, several decisions

A record that states two separate choices may produce two decisions, but only under step 3. A decision
may cite several records (for example a replacing record and the one it replaces); it uses the slot of
the first eligible record it cites.

### Display order

Selection order and display order are the same rule, so nothing changes on the page: the builder
already shows decisions in source order. The 3 to 5 `selected_findings` examples are a separate,
editorial choice (see below) and are not governed by this rule.

## What to record for every profile

For each profile, record the selection flow:

| Field | Meaning |
|---|---|
| `rule_version` | This document's version, `oa-selection/0.1`. |
| `sources` | The declared source files or folders. |
| `identified` | Candidates in the population at the pinned commit. |
| `excluded` | Count per exclusion code, for example `{"proposed": 2, "superseded": 1}`. Aggregate counts; individual records are named only where the manifest already names them. |
| `eligible` | `identified` minus `excluded`. |
| `selected` | Decisions in the bundle that come from eligible candidates. |
| `not_selected_over_cap` | Eligible candidates left out only because of the cap. |
| `inferred` | Inferred decisions included, if any. |
| `section_basis` | For projects with no ADR set: how sections were identified. |
| `selected_by` | Who applied the rule (person or role). |
| `selected_on` | Date the rule was applied (ISO date). |
| `cap_exception` | Owner decision and reason, only if the cap was exceeded. |

Where it goes: a `selection` object on the profile's record in
`data/open-architecture/presentation.json`, beside `coverage` or `inventory`. The presentation file is
editorial data bound to the snapshot digest, so recording the flow there needs no bundle change and no
re-approval.

The builder does not accept that object today: `load_presentation` rejects any key outside its fixed
set (`_PRESENTATION_KEYS`) with `presentation_invalid`. Until the follow-up below lands, keep the record
in the pull request that adds the bundle, and put the counts that readers need into the coverage `basis`
sentence, which is already shown under Snapshot.

The bundle's `methodology_version` should name the selection rule version for new bundles. Existing
bundles carry `oa-mvp-export/0.1` and are not changed, because any bundle edit changes its digest.

### Relation to existing fields

- **`coverage`** (`total`, `cited`, `unit`, `noun`, `basis`) counts records *read*: how many of the
  project's records of a kind the decisions cite. It is not the eligible count. A profile can cite a
  record it excludes (a superseded record cited as context), and one record can give two decisions.
  The selection record adds the eligible count, which the plan asks to show beside the coverage figure.
- **`inventory`** stays the reader-facing form for projects with no ADR set. The selection record holds
  the section counts behind it.
- **`selection_note`** belongs to `selected_findings`, the 3 to 5 examples shown in tier 2. It says the
  examples were chosen and not ranked. It does not describe how the full decision set was chosen and
  should not be extended to do so.
- **`curated_by`** names who curated the presentation record. `selected_by` may be the same person;
  the two are kept apart because the examples and the decision set can be chosen at different times.
- **Manifest `exclusions`** (approved, digest-bound) name files left out of the sources or the set. The
  exclusion codes in the selection record should agree with them; the manifest is not edited to match.

## Worked check against the four published profiles

Counts are from the v1 bundles and `presentation.json` at `origin/main` on 2026-12-11. None of the four
was cut under this rule, and none records an eligible count, so "eligible" below is what the rule would
give from what the bundles and manifests state, not a re-read of the upstream files.

### adrkit (9 decisions, cites 8 of 40 ADRs)

- **Population.** 40 ADRs in `docs/adr` (0001 to 0040), template and fixtures excluded. In practice the
  population was narrower: the profile was drawn from the Batch 01 reference decisions (methodology page,
  "A frozen research set"), and its limitations say the nine decisions were "selected by a curator from
  a disclosed reference set". The size of that reference set is not recorded in this repository.
- **Exclusions.** The manifest excludes proposed, amended and superseded records and the template, but
  gives no counts, so the eligible count among the 40 is unknown.
- **Fit.** 8 documented decisions, one per record (0001, 0002, 0003, 0004, 0006, 0010, 0011, 0016), plus
  one inferred decision across 0001 and 0004. One per record fits step 2. The inferred decision fits the
  inferred rule and counts towards the cap (9 of 10).
- **Diverges.** The set is not the first eligible records in source order: 0005, 0007 to 0009 and 0012
  to 0015 are skipped without a recorded reason (they may be proposed or amended; the bundle does not
  say). `dec-apache-licence-with-dco` (ADR 0006) is mainly licensing and contributor sign-off and would
  fall under `process_only`, although the same record also sets the monorepo and semver policy.

### Backstage (10 decisions, cites 11 of 15 ADRs)

- **Population.** 15 ADRs in `docs/architecture-decisions` (adr001 to adr015), template and index
  excluded.
- **Exclusions.** ADR013 is superseded by ADR014 (per its own note); it is cited only as context for
  `dec-native-fetch-on-node`. Eligible: 14 at most.
- **Fit.** One decision per record from ten records, under the cap of 10. ADR013 counted as cited but not
  as a candidate matches the rule.
- **Diverges.** With 14 eligible and a cap of 10, the rule takes the first ten in source order (adr001 to
  adr010). The profile instead selects 002, 003, 004, 006, 007, 008, 009, 010, 011 and 014, and the
  limitations say ADR001, ADR005, ADR012 and ADR015 "were not selected for this draft" with no reason.
  Under the rule, adr001 and adr005 would be selected and adr011 and adr014 would be over cap, unless an
  earlier record is excluded on a stated code (adr001 may be a process record; the bundle does not say). The 16 Backstage Enhancement Proposals were declared out
  of the sources, which the rule allows.

### Counterfact (10 decisions, cites 9 of 15 records and principles)

- **Population.** 6 records in `docs/adr` (README excluded) and 9 principles in
  `docs/development/design-principles.md`: 15 candidates.
- **Exclusions under the rule.** `xxx-multiple-api-support` is Draft (`proposed`, already excluded by
  the manifest). `xxx-first-class-store` and `xxx-onboarding-first-run-experience` are Proposed
  (`proposed`). `000-architecture-decision-records` is about the ADR process (`process_only`). Eligible:
  2 records (001 and `xxx-package-oriented-monorepo`) and 9 principles, 11 in all.
- **What the rule would give.** 11 eligible, cap 10: one decision each from the two records and the
  first eight principles in document order.
- **Diverges.** The profile includes two decisions from Proposed records
  (`dec-first-run-survey-proposal`, `dec-shared-store-proposal`) and one from the process record
  (`dec-adr-process-in-docs`), and selects 4 of the 9 principles by curator choice. It takes two
  decisions from `xxx-package-oriented-monorepo` while eligible principles were left out, which step 3
  does not allow. The profile is open about the proposals (they are labelled as proposals in the
  statements and limitations), so this is a difference of method, not a disclosure gap.

### II Agent Runtime (10 decisions, 3 general documents, no ADR set)

- **Population.** Design-stating sections of `README.md`, `CONTRIBUTING.md` and `RUNTIME_GUIDE.md`.
  `example/*/ARCHITECTURE.md`, the empty `CLAUDE.md` behind `AGENTS.md`, SECURITY, code of conduct and
  module READMEs are declared out of the sources, which matches the no-ADR-set rule.
- **Exclusions.** Roadmap items and the README's feature and status tables are excluded, which matches
  `roadmap` and the README unit definition.
- **Fit.** 10 decisions, at the cap. All are documented, none inferred.
- **Diverges.** No candidate count was recorded and no section basis was stated, so it cannot be checked
  whether more than ten sections were eligible or whether source order was followed. Several decisions
  cite two or three documents, which is allowed; under the rule each takes the slot of the first
  eligible section it cites.

### Summary of the check

| Profile | Decisions | Inferred | Eligible (per rule, from stated data) | Selection order followed | Excluded kinds included |
|---|---|---|---|---|---|
| adrkit | 9 | 1 | unknown (exclusion counts not recorded) | no | 1 borderline `process_only` |
| Backstage | 10 | 0 | 14 | no | none |
| Counterfact | 10 | 0 | 11 | no | 2 `proposed`, 1 `process_only` |
| II Agent Runtime | 10 | 0 | unknown (no section count) | cannot tell | none |

No profile records its candidate or eligible count. All four record who selected (`curated_by`) and a
date only indirectly (the bundle's `reviewed_at`: 2026-12-06 for adrkit and Backstage, 2026-12-07 for
Counterfact and II Agent Runtime).

## Out of scope and deferred

- **Second-tier inventory.** A plain list of the remaining records (title and source link, no
  paraphrase) waits for automated decision reconstruction in the Data Engine.
- **Readiness score.** Not planned. The generator contract allows no scores, ratings or percentages,
  and a score would be a public verdict on projects Mneme HQ is not affiliated with.
- **Decision tags.** Skipped. The decision schema is closed to extra fields; revisit only with schema
  0.2, with a curated vocabulary.
- **Re-cutting the four v1 profiles.** Not required by this rule. A re-cut would be a new version
  (`v<N+1>`) with re-approval, and is expected to wait for schema 0.2 and the scope fields.
- **Choosing `selected_findings`.** The 3 to 5 tier-2 examples stay an editorial choice described by
  `selection_note`.
- **Changing the public methodology page.** The plan names it as a second home for the rule. Any change
  there is reader-facing copy and goes through the claim audit, `stop-slop`, `lint_prose.py` and a cold
  read; it is not part of this document.

## Possible follow-ups

None of these has been made.

1. **Accept a `selection` object in `presentation.json`.** Add the key to `_PRESENTATION_KEYS` and
   validate it in `load_presentation` (non-negative integers, `eligible = identified - sum(excluded)`,
   `selected + not_selected_over_cap <= eligible`, known exclusion codes, ISO date, rule version). Fail
   with `presentation_invalid` like the other fields.
2. **Check selected against the bundle.** Compare `selected` plus `inferred` with the bundle's decision
   count and its inferred count, and fail on a mismatch.
3. **Show the eligible count.** Add "N eligible" beside the coverage figure under Snapshot, as the plan
   suggests. This is reader-facing and goes through the prose gates.
4. **Stamp the rule version.** New bundles set `methodology_version` to a value that names
   `oa-selection/0.1`; the author helper (`scripts/oa_author.py new`) could write it into the skeleton.
5. **Backfill the four existing records** with the counts that can be established from the pinned source
   trees, marked as recorded after the fact, so the hub's profiles can all show an eligible count.
6. **Update the methodology page** (`templates/open-architecture/methodology.html`) to describe the rule
   in reader terms, through the prose gates.
