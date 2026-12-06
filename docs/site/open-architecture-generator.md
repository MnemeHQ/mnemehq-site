# Open Architecture profile generator

Runbook for `scripts/build_oa_profile.py` and `scripts/oa_profile_contract.py`
(site issue MnemeHQ/mnemehq-site#389, parent MnemeHQ/mneme-growth-ops#161).

This tooling is **synthetic-only**. It renders no real profile and writes nothing
under `site/`. Independent validation of every profile is deferred. A page that
passes the gate is internally consistent, approved for exactly its digest and
anchored to pinned source. That does not make the profile correct.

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

One deliberate difference: Core raises `TypeError` when a schema-invalid bundle
puts an object where a string belongs (for example `"commit_sha": {}`). The port
returns reason codes for those inputs instead. For every other input it returns
Core's codes.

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

## CLI

```
python scripts/build_oa_profile.py --bundle DIR [--bundle DIR ...] \
    --source-root DIR (--out DIR | --check EXPECTED_DIR) [--allow-synthetic]
```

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

To regenerate the golden page after an intended change, use the same command
with `--out tests/open_architecture/expected` in place of `--check ...`.

The page copies its head, consent, style, nav and footer from
`site/docs/decision-model/index.html`, so a shared-chrome change there also
changes the golden page. The workflow is path-filtered to the OA files, so that
drift shows up on the next OA pull request. Regenerate the golden page there and
review the diff.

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
| Builder | `duplicate_slug`, `output_inside_site_tree`, `output_not_generator_owned`, `output_write_failed`, `chrome_marker_missing`, `chrome_unavailable` |
| `--check` | `check_mismatch`, `check_expected_missing`, `check_unexpected_file` |

Digest equality alone never counts as approval: a manifest with no approval
block fails with `approval_missing` even when every digest matches.

## Synthetic boundary

- Fixtures live under `tests/open_architecture/`, never under `site/`. Any
  `--out` path that resolves inside `site/` fails with `output_inside_site_tree`,
  including relative and `..` paths. Only the later publication-prep PR may
  lift this guard.
- Synthetic bundles render with the base URL `https://synthetic.invalid` and
  `<meta name="robots" content="noindex, nofollow">`. Canonical, Open Graph and
  JSON-LD URLs all use that base, so no fixture page points at or is indexed
  under mnemehq.com.
- A test asserts that no file under `site/` mentions `synthetic-example` or
  `synthetic.invalid`, and that `site/sitemap.xml` has no `/open-architecture/`
  entry.

## Rendering rules

- Every text node and attribute is escaped with `html.escape(quote=True)`. No
  raw HTML from a bundle reaches the page. The gate's `<script` check does not
  catch `</script>`, so output escaping is the real defence. JSON-LD is
  serialised with `ensure_ascii=True` and `<`, `>` and `&` written as `<`,
  `>` and `&`.
- A null `rationale`, `scope` or `lifecycle` renders as "Unknown". Nothing is
  invented to fill it.
- Empty `components`, `relationships` or `controls` omit the whole section,
  with no "none found" wording. An empty array is not a negative claim about
  the project.
- Controls carry an Observed or Candidate label and the words "not enforcement
  proof".
- Evidence links are pinned GitHub blob URLs, built only from fields that
  passed validation, with the path percent-encoded per segment.
- `maintainer_consent_ref` and the approver identity are never rendered. There
  are no scores, coverage figures or Protected labels.
- Output is deterministic: no clock reads, profile array order preserved, UTF-8,
  LF newlines.

## Deferred to the publication-prep PR

- Any real profile, and any page, index, methodology page, sitemap, `llms.txt`,
  nav, footer, OG card or `cards.yaml` entry under `site/`.
- Lifting `output_inside_site_tree`.
- Deciding how CI verifies anchors for real profiles (committed source spans, a
  network reader in a trusted step, or a verified #57 export). Until then a real
  bundle without a source root fails with `anchor_verification_unavailable` or
  `anchor_source_unreadable`.
- GA4 events, CTA destinations, the evidence-backed component diagram, and the
  prose review gates for `site/` content.
