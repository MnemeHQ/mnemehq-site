# Open Architecture profile generator

Runbook for `scripts/build_oa_profile.py` and `scripts/oa_profile_contract.py`
(site issue MnemeHQ/mnemehq-site#389, parent MnemeHQ/mneme-growth-ops#161).

The generator renders the published `/open-architecture/` section (index,
methodology and one page per approved profile) from the bundles allowlisted in
`data/open-architecture/published.json`, and renders synthetic fixtures for
tests. Independent validation of every profile is deferred. A page that passes
the gate is internally consistent, approved for exactly its digest and anchored
to pinned source. That does not make the profile correct.

## Contract pin

The contract is MnemeHQ/mneme#862, merged in Core PR #864 at commit
`6a4bceb681aaf865964e049c98cb883d9c215743`. These files are byte-for-byte copies
in `tests/open_architecture/contract/`:

| Copy | Core source path |
|---|---|
| `schema/oa-profile.v0.schema.json` | `mneme/open_architecture/schema/oa-profile.v0.schema.json` |
| `schema/oa-snapshot-manifest.v0.schema.json` | `mneme/open_architecture/schema/oa-snapshot-manifest.v0.schema.json` |
| `valid/profile.json`, `valid/manifest.json` | `tests/open_architecture/fixtures/publication/valid/` |
| `source/example/synthetic-architecture/<sha>/docs/adr/0001-example.md` | `tests/open_architecture/fixtures/publication/source/...` |

`PIN.json` records the commit and the sha256 of every copy. The nested
`.gitattributes` (`* -text`) keeps Git from converting line endings, because the
fixture digests and anchor hashes are computed over exact bytes.

The site does not import Core's `publication.py` and does not depend on
`jsonschema` or `mneme-hq`. `oa_profile_contract.py` is a stdlib port that uses
Core's reason-code strings. `test_oa_profile_contract.py` asserts that:

- every copied file still matches its `PIN.json` hash and contains no CR;
- every required-key set, const, enum, pattern and minimum in the port equals
  the copied schema JSON;
- the schemas use no JSON Schema keyword the port does not implement.

The port is version-aware, but only one version exists today. `CONTRACTS` in
`oa_profile_contract.py` maps each accepted profile `schema_version` to a
`Contract`: its paired manifest `schema_version`, its tables (patterns, consts,
enums), its structural and semantic validators, and the paths of its pinned
schema copies. Its only entry is `oa-profile/0.1` (`CONTRACT_V0_1`, manifest
`oa-snapshot-manifest/0.1`, the v0 schemas above); the module-level tables
(`PATTERNS`, `CONSTS`, `ENUMS`, `*_REQUIRED`) are that entry's tables. The
validators read the profile's `schema_version` first and select the contract
(`contract_for`). A missing, non-string or unregistered version, including
`oa-profile/0.2`, fails closed with `profile_schema_invalid` and a detail
naming the supported versions; no version's rules are applied to it. The
manifest's version is looked up the same way (`manifest_schema_invalid`) and
must be the one the profile's contract pairs with. Single-version today: the
pin (one Core commit, one `PIN.json`), the fixtures and golden page, the
gate-level checks in `check_publishable`, and the authoring skeleton in
`oa_author.py` (which writes `oa-profile/0.1`).

Non-scalar values: at the pinned commit, Core raises `TypeError` when a
schema-invalid bundle puts a list or object where a string belongs (for example
`"commit_sha": {}`). Core fixed this after the pin in MnemeHQ/mneme#865 (source
revision and evidence repository/commit, relationship from/to/kind, decision
review status, approved source ref repository/commit). The port has always
mapped such values to a no-match stand-in (`_h()`) after the schema failure is
recorded, so it returns reason codes and never raises. A parametrised test
covers each #865 field and a fuzz test replaces every fixture field with a list
or object. For every valid input the port returns Core's codes and digests.

### Re-pinning

1. In a Core checkout, pick the merged commit to pin. Never pin a branch head.
2. Copy each file with `git show <commit>:<source path> > <copy>`. Never use an
   editor or a text-mode read/write.
3. Update `PIN.json` (commit, PR, per-file sha256).
4. Run `python -m pytest scripts/test_oa_profile_contract.py -q`. A schema
   change fails the parity tests until the port is updated.
5. Diff Core's `publication.py` between the old and new pins. Semantic rules
   that the schema does not express (duplicate ids, orphan evidence, digest
   and approval rules, the gate checks) are only caught by reading that diff.
   Port every change, with the same reason codes.
6. Regenerate the golden page (below) and review the diff by hand.

### Adding a schema version

Do this only after Core has merged the new schema. For `oa-profile/0.2` (and
whatever manifest version it pairs with), one change adds all of:

1. **Pinned schema.** Copy the new schema files from the merged Core commit as
   in "Re-pinning" into a separate fixture directory with its own `PIN.json`
   and `.gitattributes`, together with a Core-sealed valid bundle and its
   source tree. The v0 copies and their `PIN.json` stay untouched.
2. **Contract entry.** In `oa_profile_contract.py`, add the version's own
   tables and structural validators (a hand mirror of the new schema; reuse
   the generic helpers such as `_object`, `_array` and `_date`, but `_pattern`,
   `_const` and `_enum` read the 0.1 tables today, so give them a table
   argument first), its semantic rules ported from Core's `publication.py`,
   and a `Contract` naming the new fixture directory, pin and schema files.
   Register it in `CONTRACTS`. Keep Core's reason codes.
3. **Renderer entry.** Add the version's page renderer to `PROFILE_RENDERERS`
   in `build_oa_profile.py`; a test requires its keys to equal `CONTRACTS`.
   Port the hub's `profile_facts` and `card_facts` if they read fields that
   changed.
4. **Fixtures.** Point the new parity tests at the new fixture directory.
5. **Golden page.** Render the new valid bundle with `--allow-synthetic --out`
   into its own directory under `tests/open_architecture/expected/` and add it
   to `GOLDEN_FIXTURES` in `test_build_oa_profile.py`.
6. **Tests.** Parametrise the schema parity tests over both versions, move
   `oa-profile/0.2` out of the unsupported-version cases in
   `test_oa_profile_contract.py`, and add negatives for the new fields. The
   existing 0.1 tests, fixtures and golden page must pass unchanged: published
   0.1 profiles keep rendering under 0.1.
7. **Authoring and docs.** Decide whether `oa_author.py init` writes the new
   version, and update this document's single-version notes.

## CLI

```
python scripts/build_oa_profile.py --bundle DIR [--bundle DIR ...] \
    --source-root DIR (--out DIR | --check EXPECTED_DIR) [--allow-synthetic]
python scripts/build_oa_profile.py --published data/open-architecture/published.json \
    (--out site/open-architecture | --check site/open-architecture)
```

Ad hoc mode (`--bundle`) is for fixtures and local previews; it never writes
inside `site/`. Published mode is described in "Published profiles" below.

- `--bundle`: a directory holding exactly `profile.json` and `manifest.json`.
  Repeat it for several profiles.
- `--source-root`: an offline blob tree, `<root>/<owner>/<repo>/<sha>/<path>`.
  The builder never fetches from the network. Paths that resolve outside the
  root are refused.
- `--out`: writes `<slug>/index.html` for every bundle. The directory is
  replaced wholesale, and the builder refuses one that holds anything other
  than its own output. Pages are rendered into a temporary sibling directory
  and swapped in, so a failed run never leaves partial output.
- `--check`: renders in memory and fails on any byte difference from
  `EXPECTED_DIR`, a missing page or an extra file.
- `--allow-synthetic`: accepts `synthetic: true` bundles. Fixtures only.

Exit codes: `0` pass, `1` any gate, guard or check failure, `2` usage error. On
failure stderr prints one `reason: <code>` line per code, sorted.

CI (`.github/workflows/open-architecture-check.yml`) runs both test files and:

```
python scripts/build_oa_profile.py --bundle tests/open_architecture/contract/valid \
    --source-root tests/open_architecture/contract/source --allow-synthetic \
    --check tests/open_architecture/expected
```

and, for the published section:

```
python scripts/build_oa_profile.py --published data/open-architecture/published.json \
    --check site/open-architecture
```

To regenerate the golden page after an intended change, use the same command
with `--out tests/open_architecture/expected` in place of `--check ...`. To
regenerate the published section, run the second command with
`--out site/open-architecture`.

The page copies its head, consent, style, nav and footer from
`site/docs/decision-model/index.html`, so a shared-chrome change there also
changes the golden page and the published pages. The workflow's path filter
includes that page, so a pull request that edits it fails the OA check until the
golden page and the section are regenerated in the same pull request. A
site-wide `sync_shared.py` run rewrites the chrome of both identically, so it
does not cause drift on its own.

## Fail-closed reason codes

Nothing is written unless every bundle passes the full gate and every guard.

| Stage | Codes |
|---|---|
| Strict JSON | `json_duplicate_key`, `json_non_finite_number`, `json_float_not_allowed`, `json_not_utf8`, `json_invalid`, `profile_unparseable`, `manifest_unparseable` |
| Bundle | `bundle_file_set_invalid` |
| Schema | `profile_schema_invalid`, `manifest_schema_invalid` |
| Profile semantics | `duplicate_id`, `duplicate_evidence_id`, `banned_id_prefix`, `self_relationship`, `unknown_relationship_component`, `duplicate_relationship`, `dangling_evidence_ref`, `orphan_evidence`, `duplicate_source_revision`, `invalid_line_span`, `evidence_revision_not_pinned`, `maintainer_consent_mismatch` |
| Digests and approval | `profile_digest_mismatch`, `approval_digest_mismatch`, `snapshot_digest_mismatch`, `approval_missing`, `profile_slug_mismatch`, `snapshot_id_mismatch`, `parent_digest_rule_violation`, `source_revision_not_approved`, `approved_ref_license_mismatch`, `license_basis_missing` |
| Anchors | `anchor_hash_mismatch`, `anchor_span_out_of_range`, `anchor_source_unreadable`, `anchor_verification_unavailable` |
| Gate content | `active_holdout_risk`, `private_source`, `denylisted_key`, `unsafe_string_content`, `synthetic_bundle` |
| Builder | `duplicate_slug`, `output_inside_site_tree`, `output_not_generator_owned`, `output_write_failed`, `chrome_marker_missing`, `chrome_unavailable`, `template_unavailable`, `template_invalid`, `schema_version_unsupported` |
| Published allowlist | `allowlist_invalid`, `allowlist_mismatch`, `reserved_slug`, `disclaimer_missing` |
| Verification record | `verification_record_missing`, `verification_record_invalid`, `verification_record_mismatch`, `verification_record_failed` |
| `--check` | `check_mismatch`, `check_expected_missing`, `check_unexpected_file` |

Digest equality alone never counts as approval: a manifest with no approval
block fails with `approval_missing` even when every digest matches.

## Synthetic boundary

- Fixtures live under `tests/open_architecture/`, never under `site/`. In ad hoc
  mode any `--out` path that resolves inside `site/` fails with
  `output_inside_site_tree`, including relative and `..` paths and
  `site/open-architecture/` itself. Published mode lifts the guard for exactly
  `site/open-architecture/`, and only when every allowlisted bundle passes; a
  synthetic bundle in the allowlist fails with `synthetic_bundle` and keeps
  `output_inside_site_tree`. `--allow-synthetic` cannot be combined with
  `--published`.
- Synthetic bundles render with the base URL `https://synthetic.invalid` and
  `<meta name="robots" content="noindex, nofollow">`. Canonical, Open Graph and
  JSON-LD URLs all use that base, so no fixture page points at or is indexed
  under mnemehq.com.
- A test asserts that no file under `site/` mentions `synthetic-example` or
  `synthetic.invalid`, and that the sitemap's `/open-architecture/` entries are
  exactly the index, the methodology page and the allowlisted slugs.

## Rendering rules

- Every text node and attribute is escaped with `html.escape(quote=True)`. No
  raw HTML from a bundle reaches the page. The gate's `<script` check does not
  catch `</script>`, so output escaping is the real defence. JSON-LD is
  serialised with `ensure_ascii=True` and `<`, `>` and `&` written as `<`,
  `>` and `&`.
- A null `rationale` or `lifecycle` renders as "Unknown" (a null rationale shows
  as "Why: Unknown" on the decision panel); a null `scope` follows the Applies to
  rule below. Nothing is invented to fill it.
- Empty `components`, `relationships` or `controls` omit the whole section,
  with no "none found" wording. An empty array is not a negative claim about
  the project.
- Controls carry an Observed or Candidate label and the words "not enforcement
  proof".
- Evidence links are pinned GitHub blob URLs, built only from fields that
  passed validation, with the path percent-encoded per segment.
- `maintainer_consent_ref`, the approval reference and the approver identity
  are never rendered. There are no scores, coverage figures or Protected labels.
- Every profile page shows the non-affiliation line, "Independent validation:
  deferred", the pinned revision, and the snapshot id, version and digest. For
  published bundles, where it is required, the standard disclaimer from the
  profile's limitations appears in a "Read this first" note. "Nobody from the
  project has been asked to review this profile" appears only while no decision
  carries a maintainer review status.
- Upstream links carry `data-oa-event="oa_source_click"`; see "Analytics".
- Titles use `<h1> | Mneme HQ` (no em dash).
- Search and citation surface: profile pages and the methodology are
  `TechArticle` JSON-LD (author, publisher, `datePublished`/`dateModified`,
  `about` the upstream project, `isBasedOn` each pinned revision as
  `SoftwareSourceCode` with `version` = commit and an SPDX licence URL); the
  index is a `CollectionPage` whose `mainEntity` is an `ItemList` of the
  profiles and the methodology. Every page also carries a `BreadcrumbList`.
- Publication dates are constants (`PROFILE_DATES` per snapshot id,
  `SECTION_DATES`), never the clock. They drive the JSON-LD dates, the
  `article:*` meta and the visible byline. A snapshot with no entry renders
  undated.
- Page structure, a three-tier cascade (profile pages): hero with identity chips (no
  information bubbles), then
  1. **Tier 1, senior leaders** (`render_tier1`, `id="summary"`): one plain sentence
     (`tier1_text`: what we read, whether maintainers reviewed it, that it shows
     documents and not code), four plain stats (decisions with "read from X of the
     project's Y", documented, inferred in amber when above zero, confirmed by
     maintainers as a neutral tile, never amber, captioned "of N, open for
     review"; no bubbles). The zero is shown as it is. No buttons: the
     Architecture Audit is offered once, in the end block;
  2. **Tier 2, heads of department** (`render_tier2`, `id="meaning"`): selected
     examples (only when the presentation file has a record, plain links), an
     "Governance" row (`irt_points`: intent counts decisions
     with a stated rationale; risk is stated as not recorded; accountability is
     the accountability of the decision, and says deciders and owners are not
     recorded; whether maintainers have reviewed the profile is a property of
     the record, not of the decision, and shows in the Maintainers row only when
     some decisions are confirmed; no "none", no "not yet" promise for fields
     the schema lacks; see
     the methodology section `#intent-risk-accountability`), up to three "how
     far to trust it" points (`trust_points`; the gap point covers missing
     status only, since a missing reason is on the Intent line) and next steps for
     maintainers and evaluators, whose links use the coral action colour
     (`oa-act`; coral marks actions on these pages);
  3. **Tier 3, team leads, engineers and analysts**: one panel per decision, then
     components and controls, then the badge card (`render_badge`, outside the
     fold), then one closed `<details id="method">` fold holding About this
     profile, Limitations, Source, Snapshot and How to cite. `oa-profile-v3.js` opens the fold when a link or address
     points inside it. Related and the end CTA block follow outside the fold.
  The hub (`templates/open-architecture/index.html`) follows the same cascade:
  a first view (`render_programme_summary`: the purpose line, one status
  sentence, four plain tiles for projects, decisions, inferred and confirmed by
  maintainers, the last neutral and captioned "of N, open for review", then the
  one maintainer note, "Maintain one of these projects?", with a coral `oa-act`
  link to the review repository's README; no buttons, no bubbles), then calm
  cards (`render_profile_cards`: project, one plain line from `card_line` using
  the presentation file, a link), "How to read a profile", and the purpose and
  method copy in one closed `<details id="about">` fold. The status sentence is
  built from the data: it says the profiles are exploratory and open for
  review, then either that no maintainer has confirmed a decision yet (adding
  "or independent reviewer" only while every profile's `independent_validation`
  is `deferred`) or how many of the decisions the maintainers have confirmed,
  then the non-affiliation line. The
  Architecture Audit is offered once, in the end block. Styles live in
  `site/assets/css/open-architecture-v6.css` (v5 stays served unchanged; a
  changed stylesheet ships under a new name); the script clamps long statements,
  drives the information bubbles on hub cards, the badge Copy buttons and opens the fold for deep links.
- Presentation file (`data/open-architecture/presentation.json`, version
  `oa-presentation/0.1`): editorial choices kept outside the approved bundles and
  bound to each snapshot digest. Per profile: 3 to 5 `selected_findings` (decision
  ids, with a `selection_note`; selection, not ranking by importance), an optional
  `coverage` (`total`, `cited`, `unit`, `noun`, `basis`: "drawn from `cited` of
  `total` `noun`", derived from the pinned source tree, shown with its basis under
  Snapshot) or, for projects with nothing to count, an `inventory` (`clause`,
  `caption`). Optionally one or two `collections` (names from the curated
  `COLLECTIONS` list in `build_oa_profile.py`: "Developer tooling", "AI agents"): a
  profile-level grouping shown as a "Collection" row on the hub card. A collection
  is the problem domain a profile's decisions address, not the kind of project; a
  profile is in one or two; a new one is added only when about five profiles are
  queued for it. There are no
  decision-level tags, and collection pages or hub filters wait until a collection
  has about five profiles. An optional `standfirst` (one line, 20 words or fewer)
  replaces the bundle `summary` as the line under the profile title; the approved
  `summary` stays in the bundle and is only the fallback when no standfirst is set,
  so shortening the hero needs no re-approval. The validation status stays in
  Snapshot and Limitations. An optional `explainer` (`heading`, `note`, and two
  to five `items`, each a `title`, a one-line `body` of 30 words or fewer and the
  `decision_ids` it rests on) renders a short plain-language "how the project is
  organised" section after the decisions and before "Method, limits and citation"; each item
  links to its first decision and says how many it draws on. Every sentence must
  trace to the cited decisions (claim audit before merge); it is editorial, so it
  needs no re-approval. Owner decision D2 of 2026-12-17, piloted on Backstage. A stale
  digest, unknown decision id, unknown collection, bad standfirst or explainer, or malformed record fails the build
  (`presentation_invalid`); a missing file renders without these items. It never
  changes a bundle, a manifest or a digest. A new snapshot version needs a new
  record.
- Decisions are shown in source order (`ordered_decisions`): by the kind of cited file (ADRs, design
  principles, README, guides, other documents), then by that file's number or name, then by id. It is a
  presentation order computed from the cited paths, so it changes no bundle or digest and ranks nothing
  by importance. The jump list and the panels use the same order.
- Which decisions a profile includes, and what is recorded about the choice, follows
  `docs/site/open-architecture-selection-rule.md` (rule `oa-selection/0.1`) for the fifth profile onwards
  and for any new version of an existing one. The four v1 profiles predate it; that document's worked check
  says where they differ.
- Tier 1 stats are exact counts from the bundle (`profile_facts`). Evidence link
  count, licence, digest and profile version sit in the Snapshot section. There
  are no scores, ratings or percentages.
- Every external GitHub link (source lines, repository, review forms) opens in a
  new tab with `rel="noopener"` and a visually hidden "(opens in a new tab)" note;
  internal anchors and the Audit link stay in the same tab.
- The Source chip (`source_label`) is the kind of file a decision comes from, read
  only from the paths it cites: ADR (a path under `adr/`, `adrs/` or
  `architecture-decisions/`), design principles, README, guide (CONTRIBUTING or a
  file with "guide" in its name) or document; a decision that cites several kinds
  shows them in a fixed order ("README + guide"). It judges nothing and adds no
  data to the bundle.
- Decision panels have no information bubbles: the labels are explained once in
  the line above the list (Documented, Inferred, Source, Lifecycle, unknown). Scope
  shows as an "Applies to: <scope>" chip, and only on a profile where at least one
  decision records a scope (`profile_has_scope`). There, a decision without one shows a
  quiet "Applies to: not recorded" chip (not "not stated": some sources do state scope),
  and the line above the list adds one sentence: "Applies to is where the project says
  the decision holds, quoted or closely paraphrased from the cited lines; it is not
  something Mneme enforces." A profile with no scope anywhere shows no scope chip and no
  extra sentence. The Evidence fold is the same either way.
- Each decision panel keeps its `#dec-...` anchor and shows chips (Documented or
  Inferred, Source, Lifecycle, Applies to under the rule above, and review status when
  known), the statement,
  a list of folds (Why, Limits, Evidence) and one action row: the pinned cited
  lines and "Review this decision". The Evidence fold ends with "Check it still
  holds at the latest version" (`blob/HEAD/<path>`, the latest version, not the
  one read). The email fallback is page-level only. None of this adds a claim
  about the profiled project.
- The badge (`oa-badge-v3.svg`, 220 by 20, the size of a README status badge;
  v2 stays served for badges already in use) has Markdown and HTML snippets,
  each with a Copy button (`data-copy-label`).
- Profile pages add an answer-first summary built only from profile fields
  (decision count, documented/inferred split, repository and commit, a
  same-name disambiguation line), a decision list linking each stable
  `#dec-...` anchor, a "How to cite this profile" block and a "Related on
  Mneme" block (`RELATED_ON_MNEME`, existing Mneme pages only). None of this
  copy may add a claim about the profiled project.
- The profile page body is an ordered table, `PROFILE_SECTIONS` in `build_oa_profile.py`:
  each entry has an `id`, a renderer (or child entries with the markup that wraps them), an
  `applies` test and the DOM `anchor` it emits. Adding, removing or reordering a section is one
  edit to the table; `render_body` only walks it. A test iterates the table.
- Fixed wording and markup of those sections lives in partials under
  `templates/open-architecture/profile/<name>.html` (hero, decisions, components, controls, badge, about,
  limitations, source, snapshot, cite, related, review). A slot is `{{name}}`; `render_partial` fills it in one
  pass, escapes every value with `e()` unless the caller marks it `Raw`, and fails with `template_invalid` when
  slots and values differ. Loops stay in Python and arrive as `Raw` fragments. Tier 1, tier 2 and the decision
  panels are still Python.
- The page renderer is chosen by the bundle's `schema_version` (`PROFILE_RENDERERS`; today only
  `oa-profile/0.1`, the value the v0 schema requires). Its keys must equal the gate's `CONTRACTS`. A version
  with no renderer fails with `schema_version_unsupported`. Each registered version has one golden fixture, and a test fails when a
  registered version has none. A later schema, or a re-cut of an older profile, adds a renderer and a fixture
  and runs beside v0. The hub's counts and cards still read v0 fields and need the same treatment then.
- Output is deterministic: no clock reads, profile array order preserved, UTF-8,
  LF newlines.

## Published profiles

Published mode (`--published data/open-architecture/published.json`) renders
`site/open-architecture/index.html`, `methodology/index.html` and
`<slug>/index.html` for every allowlisted profile, and nothing else.

### Data layout

```
data/open-architecture/
  .gitattributes                 * -text (bytes are hashed; no EOL conversion)
  published.json                 the allowlist (oa-published/0.1)
  bundles/<slug>/v<N>/           profile.json + manifest.json, byte-for-byte as approved
  verification/<slug>/v<N>.json  anchor verification record (oa-anchor-verification/0.1)
templates/open-architecture/     index.html and methodology.html body fragments;
                                 profile/*.html partials for the profile page sections
```

Bundles live outside `site/`, so they are never deployed. Each allowlist entry
has `slug`, `profile_version`, `snapshot_id`, `snapshot_digest`,
`profile_sha256`, `approval_ref`, `bundle`, `verification` and an optional
`meta_description` (at most 170 characters; it must stay consistent with the
profile). Paths are repo-relative and must stay inside `data/open-architecture/`.

A bundle renders only when all of these hold:

- the full gate passes with `allow_synthetic=False`, with
  `anchor_verification_unavailable` as the only code (anchors are covered by
  the record, below);
- every allowlist field equals the manifest (slug, version, snapshot id,
  snapshot digest, profile digest, approval reference) and the manifest says
  `synthetic: false`;
- the profile's limitations contain the standard disclaimer
  (`build_oa_profile.DISCLAIMER`);
- the slug is not reserved (`methodology`);
- the verification record vouches for exactly this bundle (below).

### Anchor verification policy

Anchors are verified **once, at publication time**, against the pinned
upstream commit, by the person publishing, on a machine with clones of the
upstream repositories:

```
git -C <mneme checkout> archive <PIN.json commit> mneme | tar -x -C <core-root>
python scripts/verify_oa_profile_anchors.py --slug <slug> \
    --clone <owner>/<repo>=<clone path> \
    --data-engine-commit <mneme-data-engine commit that sealed the bundle> \
    --core-root <core-root>
```

The script reads each cited blob from git objects at the pinned commit
(`git cat-file blob <sha>:<path>`, commit object required, `GIT_NO_LAZY_FETCH=1`
so a partial clone can never fetch), checks that each clone's `origin` is the
cited GitHub repository, and runs both the site's stdlib gate and Core's
`check_publishable` (from the pinned Core tree) with `allow_synthetic=False`.
Only when every result is `[]` does it write the record. The record holds the
bundle identity and file digests, an order-independent digest of every anchor
(`anchors.digest`), the source repositories and commits, the reader, both gate
results, the Core commit (must equal the contract pin), the Data Engine commit
and the run date.

**CI cannot reach the clones.** CI therefore checks bundle integrity (strict
JSON, schema, digests, approval fields, slug and snapshot consistency, content
rules) and that the committed record matches the committed bundle: same
digests, same anchor set, Core commit equal to the pin, and both gate results
`[]`. Editing any anchor or re-sealing a bundle invalidates its record, so the
publisher must re-run the verification. CI does not re-read upstream bytes.

### Authoring a new profile

`scripts/oa_author.py` (stdlib only) helps a person writing a bundle by hand. It does not seal, approve or
publish anything.

```
python scripts/oa_author.py new --out DIR --slug SLUG --name NAME --repo OWNER/REPO --commit SHA40 --license SPDX
python scripts/oa_author.py evidence --source-root ROOT --repo OWNER/REPO --commit SHA40 --path PATH --start N --end M
python scripts/oa_author.py check DIR [--source-root ROOT] [--draft]
```

- `new` writes a skeleton `profile.json` and `manifest.json` (exactly the two files a bundle may hold) with
  one decision and one evidence entry, every unwritten field marked `TODO`, and zero digests.
- `evidence` prints an evidence entry for a cited line span, with the `content_sha256` the gate expects,
  read from the offline source tree (`<root>/<owner>/<repo>/<sha>/<path>`).
- `check` runs the publication gate and prints one `reason:` line per code with a plain explanation, plus a
  `reason: todo_placeholder` line for every field still holding `TODO`. `--draft` tolerates the steps that
  come later (digests, approval block, anchor reads without a source root), prints them as `pending:` and
  lists `TODO` fields as `todo:`, so the content can be fixed first. Plain `check` is the real gate and
  fails while anything is pending.

### Publishing a new profile or version

1. Get the owner's approval bound to the exact profile digest (recorded in
   the manifest's `approval`) under the publication policy
   (MnemeHQ/mneme#439).
2. Copy `profile.json` and `manifest.json` byte-for-byte to
   `data/open-architecture/bundles/<slug>/v<N>/`.
3. Add the allowlist entry, then run `verify_oa_profile_anchors.py` (above).
4. Add an OG record per new page in `site/og/cards.yaml` (family
   `editorial`; the label renders as "Research"), render the cards, then run
   `build_oa_profile.py --published ... --out site/open-architecture`. A rebuild
   keeps `og-vN.png` cards beside pages that are still rendered.
5. Add the URL to `site/sitemap.xml`, `site/llms-full.txt` and the compact
   Open Architecture line in `site/llms.txt` (kept within 30,000 characters),
   and add the snapshot's publication dates to `PROFILE_DATES`.
6. A correction is a new version (`v<N+1>`) whose manifest names the previous
   snapshot digest; never edit a committed bundle.

The index and methodology copy lives in `templates/open-architecture/`. The
hub's first-view status sentence and tiles are generated from the bundles; the
methodology's status sentences ("no profiled project ... has reviewed its
profile") are static: update them when a maintainer review is recorded.

### Website hand-off script

`scripts/handoff_oa_profile.py` does steps 2 and 3, and the build in step 4, from an exported bundle. Run it
on a feature branch (it refuses `main`, `master` and a detached head), with a clone of every cited
repository, a clone of Core that holds the contract pin commit and a clone of the data engine:

```
python scripts/handoff_oa_profile.py --bundle <export>/<slug>/v<N> \
    --handoff-record <export>/<slug>/v<N>.handoff.json \
    --clone <owner>/<repo>=<clone path> \
    --core-clone <mneme clone> \
    --data-engine-clone <mneme-data-engine clone> \
    --data-engine-commit <commit that sealed the bundle> \
    --meta-description "<at most 170 characters>"
```

It copies the two files byte for byte, adds or replaces the project's allowlist entry (older version folders
stay), verifies the anchors and regenerates the section. It never commits, pushes or merges, and it does not
repeat the step 1 approval check beyond the gate (the manifest's approval must name the exact profile
digest).

What it holds a new version and its record to:

- For a published project, a new version is the next number and its `parent_snapshot_digest` is the published
  snapshot's digest. One number may be skipped, and a project may be first listed above version 1, only as
  set out under "Versions that were never published".
- **Published** means on `main`, because the site deploys from it. The script reads the local `origin/main`
  reference, fetches nothing and prints the commit it used, so fetch first. It refuses when there is none.
  Published is the project's entry in `published.json` there or, when there is none, its newest
  `bundles/<slug>/v<N>/` folder, so a project taken off the list but still holding version folders counts.
- The version folders on the branch, in the checkout and in the branch's commits must be exactly those of
  `origin/main`, compared file by file for every project, plus the one folder being handed off. A branch that
  lacks a folder or a listing `origin/main` has is refused (bring it up to date). A folder of an unmerged
  version is refused, also when a later commit removed it (start from a branch without it). So one branch
  carries one hand-off.
- A published version folder holds `manifest.json` and `profile.json` only, and the profile is the one the
  manifest names. The folders of a project form one chain and agree with its listing; an unlisted project
  with a missing number needs the missing manifests.
- Until the listing is on `origin/main`, only the same export can be run again, and it is checked in full
  every time, with the same `--earlier-manifest` and `--approval` files.
- Core is extracted from `--core-clone` at the pin, so uncommitted or later changes in that clone are not
  run, and the record names the Core that was.
- `--data-engine-commit` must be a commit in `--data-engine-clone`. That shows the commit exists, not that it
  sealed the bundle.
- `--run-date` (default today) is a `YYYY-MM-DD` date, not in the future and no more than one day before the
  approval date (an approval stamped in UTC can be a day ahead of the local date).

If a step refuses, the data files and the section are put back. If something cannot be put back (a file held
open, say), the message says so and names it; check those paths with git. A run that is killed outright
cannot put anything back: discard the uncommitted changes under `data/open-architecture/` and
`site/open-architecture/` and run it again. It warns when the build replaces pages that had uncommitted
changes, and when a restore discards an edit made to `published.json` while it ran.

When it succeeds it lists what a person still has to add: the social card, the dates, the presentation record
(`standfirst`, `collections`, `selected_findings`, `selection_note`, `curated_by`), the project's row in the
table in `test_source_type_chip_is_derived_from_the_cited_paths`
(`scripts/test_oa_profile_published.py`), the meta description and the sitemap and llms entries.

A version folder and its verification record are never overwritten: running the same export again checks the
anchors without rewriting the record (`--run-date` is not recorded then, and a different
`--data-engine-commit` is refused). A lower version than the published one is refused, and so is a different
snapshot under the listed version number. To redo an export that was committed but never merged, start again
from a branch that does not have it. After a killed run, discard the uncommitted changes.

The four subsections below enforce the operator's decisions 26 and 29 to 33 of 2026-12-29 (Growth Ops, OA
records workflow design, section 14). The code is `scripts/handoff_oa_profile_rules.py`.

#### The hand-off record: kept run and selection rule

The export folder holds exactly `profile.json` and `manifest.json`, and neither format changes. What else the
script needs to know is in a side file outside that folder, passed as `--handoff-record`. **The engine side
does not write it yet, so no export can be handed off until it does.**

```json
{
  "handoff_record_version": "oa-handoff-record/0.1",
  "snapshot_digest": "sha256:<snapshot_digest of the exported manifest.json>",
  "run": "kept",
  "selection_rule": {"version": "oa-selection/0.1", "sha256": "sha256:<64 hex>"}
}
```

The keys are exactly these. `run` is set when the attempt is created; anything but `"kept"`, including no
mark and no file, is refused. `selection_rule` is what the attempt recorded at start. The file is not signed:
it is only as good as whoever can write it.

What is compared:

- `selection_rule.version` with the `Rule version:` line of
  `docs/site/open-architecture-selection-rule.md`;
- `selection_rule.sha256` with the SHA-256 of that **whole file**, as committed at `HEAD` of the branch the
  script runs on (the git blob, so a checkout's line endings and uncommitted edits do not count).

The engine's `scripts/oa_flow_prompts/oa-selection-0.1.md` is **not** compared. It is a shortened copy with
its own header, so its digest never matches. The engine has to record the digest of the site file its copy
was taken from. At commit `5cec34a5`, which that copy names, the file's digest is
`sha256:de1bfde9038488c1151ef793c1bb15b59146dbe970d45faaf8fbb2f31633be4b`. Nothing here checks that the copy
says the same as the file. Any edit to the file, also outside the rule itself, changes the digest and refuses
attempts started before it. Bring the branch up to date with `main` first: a stale branch compares with a
stale rule.

#### Versions that were never published

`--earlier-manifest FILE` (repeatable) takes the sealed `manifest.json` of a version that is not on the site.
Each must be schema-valid, carry its own `snapshot_digest`, have an approval that names its profile, not be
synthetic, and be the same project at a lower version. Versions 1 to N must then form one chain, each naming
the one before it as parent. A version with a published folder is read from it.

- **First listing above version 1:** every earlier version has to be given. No approval file is needed.
- **One version skipped** (v1 published, v2 sealed and never published, v3 now): give v2's manifest and an
  `unpublished_parent` approval naming the digests of v1, v2 and v3. Two skipped numbers in a row are
  refused.

Only the manifest of an unpublished version is read; nothing of it is copied, committed or rendered. A chain
that verifies shows the files agree with each other. It does not show that they came from the engine's sealed
record, and an earlier manifest says nothing about whether its run was kept.

#### One source repository, one name

Every repository in the export's `approved_public_source_refs` is compared with those of the other projects
that are listed or have version folders, so a renamed project does not escape, ignoring case and any trailing
`.git`. A match is refused unless a `shared_source_repository`
approval names it. It is asked for on every run that shares a repository, including a later version of either
project. A renamed or moved repository is not recognised.

#### Approval files

`--approval FILE` (repeatable). The operator writes each file by hand; no script or agent does. The script
cannot tell who wrote it, so this is a rule, not a lock. None is committed. Every file passed has to be
complete, name the snapshot being handed off and not be dated in the future (one day of slack). Once the
version is on `origin/main`, an `unpublished_parent` approval is neither asked for nor checked again, and the
script says so, with or without the file.

```json
{"approval_version": "oa-handoff-approval/0.1", "exception": "unpublished_parent",
 "approval_ref": "<link to the approval>", "approved_by": "<name>", "approval_date": "YYYY-MM-DD",
 "slug": "<slug>", "snapshot_digests": ["sha256:<v1>", "sha256:<v2>", "sha256:<v3>"]}
```

```json
{"approval_version": "oa-handoff-approval/0.1", "exception": "shared_source_repository",
 "approval_ref": "<link to the approval>", "approved_by": "<name>", "approval_date": "YYYY-MM-DD",
 "slug": "<slug>", "snapshot_digest": "sha256:<this export>", "repository": "owner/name",
 "other_slugs": ["<every listed project that cites it>"]}
```

#### Editorial files

The script drafts what needs no judgement, into the same branch, and never touches a bundle:

- `data/open-architecture/presentation.json`: a record holding only `slug` and `snapshot_digest`. For a new
  version it replaces the previous version's record and names the fields it dropped; if that record differs
  from the last commit on the branch, the run is refused so the text is not lost. A record already written for the new
  digest, or bound to any other digest, is left as it is (the builder refuses the second).
- `data/open-architecture/adr-examples.json`, new versions only: placements of decisions the version no longer
  has, or can no longer show there, are removed, with any group that leaves empty. Both are reported, and
  kept placements are listed for checking.

Left for the model writer, and then the person approving the pull request: every field of the presentation
record (`standfirst`, `collections`, `selected_findings`, `selection_note`, `curated_by`, `coverage` or
`inventory`, `explainer`), the group of each newly eligible ADR decision and `projects.<slug>` (`sections`,
`status`) for a project new to the file. No model writer exists yet. Until the ADR placements are made by
hand, a version with an unplaced eligible decision is refused (`adr_examples_invalid`, naming them) and
nothing changes. Edit the file and run the same command again.

### CTAs

- **Analyse your own repository**: `/audit/` (the Architecture Protection
  Audit landing page), primary button, `data-cta-intent="audit"` so the
  canonical `cta_click` fires as on every page.
- **Review this decision** (each decision panel, outline): the public review
  repository's decision-review issue form, prefilled with
  `title=Review: <slug> <decision id>`, `profile`, `snapshot` and `decision`
  (every value percent-encoded), opened in a new tab with `rel="noopener"`.
  Owner decision 2026-12-07: reviews happen in public in
  `MnemeHQ/open-architecture`.
- **Review this page on GitHub** (tier 2 "confirm or correct this page", end
  block): the same form prefilled with `profile` and `snapshot` only. The Audit
  is the only primary button, once, in the end block.
- **Suggest a missing decision** (tier 2): the missing-decision form prefilled
  with `profile`.
- **Email fallback** ("or email us"): `mailto:theo@mnemehq.com` (the Mneme
  domain contact also used on `/pilot/`) with the subject
  `Open Architecture review: <snapshot id>`, in the end block. Never the only
  review route.
- **Methodology**: `/open-architecture/methodology/`.

### Analytics

`site/assets/js/oa-analytics-v2.js`, loaded only by these pages, pushes
`oa_source_click`, `oa_maintainer_review_click`, `oa_audit_cta_click`,
`oa_methodology_click`, `oa_missing_decision_click`, `oa_profile_click` and `oa_related_click` to `dataLayer`
for clicks on elements with a matching `data-oa-event`, and `oa_decision_open` when a visitor opens the Why,
Limits or Evidence fold of a decision. `oa_profile_click` marks every link to a profile (the hub cards and the
sibling links on a profile) and adds `target_slug` from `data-oa-target`; `oa_related_click` marks the links to
Mneme insight, concept and integration pages; `oa_decision_open` adds `decision_id` and `panel`. Parameters: `project_slug` and `profile_version` (from the
page's `mneme:oa-project` and `mneme:oa-profile-version` meta tags, omitted on
the index and methodology), `page_type: open_architecture` and `source_page`.
No link text, URL or visitor data is sent. It uses the same dev-host guard as
`cta-analytics.js`, and GTM Consent Mode governs delivery. The events are inert
until the GTM router regex and DLVs include them
(`docs/site/gtm-tagging-requirements.md`).

## Still deferred

- The evidence-backed component diagram (no published profile has components).
- Prose review gates for any later profile or template change.
