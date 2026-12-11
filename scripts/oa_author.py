#!/usr/bin/env python3
"""Author helper for Open Architecture profile bundles (stdlib only).

Three commands, for a person writing a new profile by hand:

  new       write a skeleton bundle (profile.json and manifest.json) with TODO markers
  evidence  print an evidence entry for a cited line span, with its content_sha256
  check     run the publication gate on a bundle and explain each failure

It does not seal a bundle, approve one or publish one. Digests and the approval block
belong to the sealing and approval steps (docs/site/open-architecture-generator.md,
"Publishing a new profile or version"). `check --draft` tolerates those pending steps so
the content can be fixed first; plain `check` is the real gate.

Usage:
  python scripts/oa_author.py new --out DIR --slug SLUG --name NAME --repo OWNER/REPO \\
      --commit SHA40 --license SPDX [--license-ref PATH] [--date YYYY-MM-DD]
  python scripts/oa_author.py evidence --source-root DIR --repo OWNER/REPO --commit SHA40 \\
      --path PATH --start N --end M [--id EV_ID]
  python scripts/oa_author.py check DIR [--source-root DIR] [--draft]

Exit codes: 0 pass; 1 the bundle or request has problems; 2 usage error.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_oa_profile as builder  # noqa: E402
import oa_profile_contract as contract  # noqa: E402

TODO = "TODO"
ZERO_DIGEST = "sha256:" + "0" * 64

# Codes that only mean "this bundle is not sealed, approved or anchor-verified yet".
PENDING_CODES = frozenset({
    "profile_digest_mismatch", "approval_digest_mismatch", "snapshot_digest_mismatch",
    "approval_missing", "synthetic_bundle", "anchor_verification_unavailable",
})

HINTS = {
    "bundle_file_set_invalid": "the folder must hold exactly profile.json and manifest.json",
    "profile_unparseable": "profile.json is missing or is not strict JSON",
    "manifest_unparseable": "manifest.json is missing or is not strict JSON",
    "json_duplicate_key": "a JSON object repeats a key",
    "json_float_not_allowed": "use integers; fractions are not allowed",
    "profile_schema_invalid": "profile.json does not match the profile schema (a required field, pattern or value)",
    "manifest_schema_invalid": "manifest.json does not match the manifest schema",
    "duplicate_id": "two decisions, components or controls share an id",
    "duplicate_evidence_id": "two evidence entries share an id",
    "dangling_evidence_ref": "an evidence_ids entry names evidence that does not exist",
    "orphan_evidence": "an evidence entry is not cited by any decision, component, relationship or control",
    "unknown_relationship_component": "a relationship names a component id that is not listed",
    "self_relationship": "a relationship points a component at itself",
    "duplicate_relationship": "the same from, to and kind appears twice",
    "invalid_line_span": "an evidence entry has end_line before start_line",
    "evidence_revision_not_pinned": "an evidence entry cites a repository and commit that source_revisions does not list",
    "duplicate_source_revision": "source_revisions lists the same repository and commit twice",
    "banned_id_prefix": "an id starts with a prefix the contract bans (BANNED_ID_PREFIXES in oa_profile_contract.py)",
    "maintainer_consent_mismatch": "a maintainer review_status needs maintainer_consent_ref, and the reverse",
    "anchor_hash_mismatch": "the cited lines do not hash to content_sha256: re-run `evidence` for that span",
    "anchor_span_out_of_range": "the cited line span is outside the file",
    "anchor_source_unreadable": "the cited file is not in the source root at <owner>/<repo>/<commit>/<path>",
    "anchor_verification_unavailable": "no --source-root, so anchors were not read",
    "profile_digest_mismatch": "profile_sha256 does not match profile.json (sealing step)",
    "approval_digest_mismatch": "approval.approved_profile_sha256 does not match profile.json (approval step)",
    "snapshot_digest_mismatch": "snapshot_digest does not match manifest.json (sealing step)",
    "approval_missing": "the approval block is missing or has an empty field (approval step)",
    "profile_slug_mismatch": "manifest.profile_slug differs from profile.project_slug",
    "snapshot_id_mismatch": "snapshot_id must be <slug>@v<profile_version>",
    "source_revision_not_approved": "a source revision is not in approved_public_source_refs",
    "approved_ref_license_mismatch": "an approved source ref states a different licence than the profile",
    "license_basis_missing": "license_attribution needs a basis and attribution_text",
    "unsafe_string_content": "a string holds control or invisible characters or a <script tag",
    "denylisted_key": "a key name is on the contract's denylist",
    "private_source": "a source revision is not in approved_public_source_refs, or upstream_url is not https://github.com/<an approved repository>",
    "active_holdout_risk": "cohort_declaration must be disclosed_excluded_from_blind_efficacy",
    "synthetic_bundle": "manifest.synthetic is true; a published bundle must say false",
}


def todo_paths(value: Any, path: str = "") -> list[str]:
    """JSON paths of every string that still holds a TODO marker."""
    if isinstance(value, str):
        return [path or "$"] if TODO in value else []
    if isinstance(value, dict):
        return [p for k, v in value.items() for p in todo_paths(v, f"{path}.{k}" if path else str(k))]
    if isinstance(value, list):
        return [p for i, v in enumerate(value) for p in todo_paths(v, f"{path}[{i}]")]
    return []


def dump(value: Any) -> bytes:
    return (json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def skeleton(slug: str, name: str, repo: str, commit: str, license_id: str, license_ref: str,
             on: str) -> tuple[dict[str, Any], dict[str, Any]]:
    profile: dict[str, Any] = {
        "schema_version": "oa-profile/0.1",
        "project_slug": slug,
        "project_name": name,
        "upstream_url": f"https://github.com/{repo}",
        "summary": f"{TODO}: one or two plain sentences on what this profile covers.",
        "reviewed_at": on,
        "methodology_version": "oa-mvp-export/0.1",
        "independent_validation": "deferred",
        "source_revisions": [
            {"repository": repo, "commit_sha": commit, "license": license_id, "license_ref": license_ref},
        ],
        "decisions": [{
            "id": "dec-todo-first-decision",
            "title": f"{TODO}: short title",
            "statement": f"{TODO}: the decision, paraphrased from the cited lines.",
            "rationale": None,
            "scope": None,
            "lifecycle": None,
            "interpretation": "documented",
            "review_status": "unreviewed",
            "evidence_ids": ["ev-todo-first-evidence"],
            "limitations": [],
        }],
        "components": [],
        "relationships": [],
        "controls": [],
        "evidence": [{
            "id": "ev-todo-first-evidence",
            "repository": repo,
            "commit_sha": commit,
            "path": f"{TODO}/path/in/the/repository.md",
            "start_line": 1,
            "end_line": 1,
            "content_sha256": ZERO_DIGEST,
        }],
        "limitations": [builder.DISCLAIMER],
    }
    manifest: dict[str, Any] = {
        "schema_version": "oa-snapshot-manifest/0.1",
        "snapshot_id": f"{slug}@v1",
        "profile_slug": slug,
        "profile_version": 1,
        "parent_snapshot_digest": None,
        "profile_sha256": ZERO_DIGEST,
        "approved_public_source_refs": [
            {"repository": repo, "commit_sha": commit, "license": license_id, "license_ref": license_ref},
        ],
        "exclusions": [f"{TODO}: what was deliberately left out of this profile."],
        "license_attribution": {
            "basis": f"{TODO}: why the licence permits citing this source.",
            "attribution_text": f"{TODO}: the project's copyright and licence line.",
        },
        "approval": {
            "approval_ref": TODO,
            "approved_by": TODO,
            "approval_date": on,
            "approved_profile_sha256": ZERO_DIGEST,
        },
        "publication_purpose": contract.PUBLICATION_PURPOSE,
        "cohort_declaration": contract.COHORT_DECLARATION,
        "synthetic": False,
        "snapshot_digest": ZERO_DIGEST,
    }
    return profile, manifest


def cmd_new(args: argparse.Namespace) -> int:
    out = Path(args.out)
    if out.exists() and any(out.iterdir()):
        print(f"oa_author: {out} exists and is not empty", file=sys.stderr)
        return 1
    profile, manifest = skeleton(args.slug, args.name, args.repo, args.commit, args.license,
                                 args.license_ref, args.date or date.today().isoformat())
    problems = contract.profile_schema_errors(profile) + contract.manifest_schema_errors(manifest)
    if problems:  # bad --slug, --repo, --commit or --date: say so before writing anything
        for line in problems:
            print(f"oa_author: {line}", file=sys.stderr)
        return 1
    out.mkdir(parents=True, exist_ok=True)
    (out / "profile.json").write_bytes(dump(profile))
    (out / "manifest.json").write_bytes(dump(manifest))
    print(f"oa_author: wrote {out / 'profile.json'} and {out / 'manifest.json'}")
    print(f"oa_author: fill every {TODO}, then: python scripts/oa_author.py check {out} --draft")
    return 0


def cmd_evidence(args: argparse.Namespace) -> int:
    reader = contract.directory_source_reader(args.source_root)
    try:
        raw = reader(args.repo, args.commit, args.path)
        digest = contract.span_sha256(raw, args.start, args.end)
    except contract.PublicationContractError as exc:
        print(f"oa_author: {', '.join(exc.reasons)}: {'; '.join(exc.details)}", file=sys.stderr)
        return 1
    entry = {
        "id": args.id or f"ev-{TODO.lower()}",
        "repository": args.repo,
        "commit_sha": args.commit,
        "path": args.path,
        "start_line": args.start,
        "end_line": args.end,
        "content_sha256": digest,
    }
    sys.stdout.buffer.write(dump(entry))
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    bundle = Path(args.bundle)
    reader = contract.directory_source_reader(args.source_root) if args.source_root else None
    codes = contract.check_publishable(bundle, source_reader=reader, allow_synthetic=False)
    todos: list[str] = []
    for name in ("profile.json", "manifest.json"):
        try:
            todos += [f"{name} {p}" for p in todo_paths(contract.load_json_file(bundle / name))]
        except (contract.PublicationContractError, OSError):
            pass
    pending = [c for c in codes if c in PENDING_CODES]
    blocking = [c for c in codes if c not in PENDING_CODES] if args.draft else list(codes)
    for code in blocking:
        print(f"reason: {code}: {HINTS.get(code, 'see docs/site/open-architecture-generator.md')}")
    for where in todos:
        print(f"{'todo' if args.draft else 'reason: todo_placeholder'}: {where}")
    if args.draft:
        for code in pending:
            print(f"pending: {code}: {HINTS.get(code, '')}")
        try:
            print(f"info: profile.json digest is {contract.profile_digest(contract.load_json_file(bundle / 'profile.json'))}")
        except (contract.PublicationContractError, OSError):
            pass
    failed = bool(blocking) or (bool(todos) and not args.draft)
    verdict = ("draft has problems" if failed else "draft content is valid") if args.draft else (
        "gate failed" if failed else "gate passed")
    print(f"oa_author: {verdict} ({len(blocking)} blocking, {len(todos)} todo, {len(pending)} pending)")
    return 1 if failed else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    new = sub.add_parser("new", help="write a skeleton bundle")
    new.add_argument("--out", required=True)
    new.add_argument("--slug", required=True)
    new.add_argument("--name", required=True)
    new.add_argument("--repo", required=True, help="OWNER/REPO of the upstream project")
    new.add_argument("--commit", required=True, help="the pinned 40-hex commit")
    new.add_argument("--license", required=True, help="SPDX id the upstream declares")
    new.add_argument("--license-ref", default="LICENSE")
    new.add_argument("--date", help="YYYY-MM-DD; default today")
    ev = sub.add_parser("evidence", help="print an evidence entry for a cited span")
    ev.add_argument("--source-root", required=True)
    ev.add_argument("--repo", required=True)
    ev.add_argument("--commit", required=True)
    ev.add_argument("--path", required=True)
    ev.add_argument("--start", required=True, type=int)
    ev.add_argument("--end", required=True, type=int)
    ev.add_argument("--id")
    chk = sub.add_parser("check", help="run the publication gate on a bundle")
    chk.add_argument("bundle")
    chk.add_argument("--source-root")
    chk.add_argument("--draft", action="store_true", help="tolerate the sealing, approval and anchor steps")
    args = parser.parse_args(argv)
    return {"new": cmd_new, "evidence": cmd_evidence, "check": cmd_check}[args.command](args)


if __name__ == "__main__":
    raise SystemExit(main())
