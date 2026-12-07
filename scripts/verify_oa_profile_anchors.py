#!/usr/bin/env python3
"""Verify an approved Open Architecture bundle against pinned upstream git objects (site #389).

Run once, at publication time, on a machine that holds clones of the upstream
repositories. It runs the site's stdlib gate (scripts/oa_profile_contract.py)
with a source reader that reads each cited blob from git objects at the pinned
commit (`git cat-file blob <sha>:<path>`, lazy fetch disabled, so a partial
clone can never fetch from the network). Optionally it also runs Core's own
`check_publishable` from a checkout of the pinned Core commit. Only when every
gate returns [] does it write the verification record named in
data/open-architecture/published.json.

CI cannot reach the clones. It checks bundle integrity and this committed
record instead (build_oa_profile.py --published; policy in
docs/site/open-architecture-generator.md, "Anchor verification policy").

Usage:
  python scripts/verify_oa_profile_anchors.py --slug adrkit \\
      --clone mbeacom/adrkit=PATH [--clone OWNER/REPO=PATH ...] \\
      --data-engine-commit SHA --core-root DIR [--run-date YYYY-MM-DD] [--dry-run]

Exit codes: 0 verified (record written unless --dry-run); 1 verification failed
(nothing written; reason codes on stderr); 2 usage error.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from datetime import date
from pathlib import Path
from typing import Any, Callable

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_oa_profile as builder  # noqa: E402
import oa_profile_contract as contract  # noqa: E402

READER_DETAIL = (
    "git cat-file blob <commit_sha>:<path> in a local clone of each upstream repository, "
    "commit object required, GIT_NO_LAZY_FETCH=1"
)


def _git(clone: Path, *args: str) -> subprocess.CompletedProcess[bytes]:
    env = dict(os.environ, GIT_NO_LAZY_FETCH="1", GIT_TERMINAL_PROMPT="0")
    return subprocess.run(["git", "-C", str(clone), *args], capture_output=True, env=env, check=False)


def git_object_source_reader(clones: dict[str, Path]) -> Callable[[str, str, str], bytes]:
    """Read raw blob bytes at the pinned commit from local git objects; never fetch."""

    def read(repository: str, commit_sha: str, path: str) -> bytes:
        clone = clones.get(repository)
        if (
            clone is None
            or not contract._COMMIT_RE.fullmatch(commit_sha)
            or not contract._PATH_RE.fullmatch(path)
        ):
            raise contract.PublicationContractError(["anchor_source_unreadable"], ["no clone or bad locator"])
        if _git(clone, "cat-file", "-e", f"{commit_sha}^{{commit}}").returncode != 0:
            raise contract.PublicationContractError(["anchor_source_unreadable"], [f"{commit_sha} not in {clone}"])
        blob = _git(clone, "cat-file", "blob", f"{commit_sha}:{path}")
        if blob.returncode != 0:
            raise contract.PublicationContractError(["anchor_source_unreadable"], [f"{path} unreadable"])
        return blob.stdout

    return read


def _parse_clone(value: str) -> tuple[str, Path]:
    repository, sep, path = value.partition("=")
    if not sep or not contract._REPOSITORY_RE.fullmatch(repository) or not path:
        raise argparse.ArgumentTypeError(f"expected OWNER/REPO=PATH, got {value!r}")
    return repository, Path(path)


def _origin_matches(clone: Path, repository: str) -> bool:
    result = _git(clone, "remote", "get-url", "origin")
    url = result.stdout.decode("utf-8", "replace").strip().removesuffix(".git").rstrip("/")
    return result.returncode == 0 and url.lower() == f"https://github.com/{repository}".lower()


def core_check(core_root: Path, bundle: Path, reader: Callable[[str, str, str], bytes]) -> list[str]:
    sys.path.insert(0, str(core_root))
    try:
        from mneme.open_architecture import publication  # type: ignore[import-not-found]
    finally:
        sys.path.pop(0)
    if not builder._inside(Path(publication.__file__), core_root):
        raise SystemExit(f"Core publication module did not load from {core_root}: {publication.__file__}")
    return list(publication.check_publishable(bundle, source_reader=reader, allow_synthetic=False))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--slug", required=True)
    parser.add_argument("--clone", action="append", required=True, type=_parse_clone, metavar="OWNER/REPO=PATH")
    parser.add_argument("--data-engine-commit", required=True, metavar="SHA",
                        help="mneme-data-engine commit that exported and sealed the bundle")
    parser.add_argument("--core-root", required=True, metavar="DIR",
                        help="tree of MnemeHQ/mneme at the contract pin (git archive of PIN.json commit)")
    parser.add_argument("--run-date", default=None, metavar="YYYY-MM-DD")
    parser.add_argument("--published", default=str(builder.REPO / "data" / "open-architecture" / "published.json"))
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    if not builder._SHA_RE.fullmatch(args.data_engine_commit):
        parser.error("--data-engine-commit must be a 40-hex commit")
    run_date = args.run_date or date.today().isoformat()

    allowlist = contract.load_json_file(Path(args.published))
    entries = [e for e in allowlist["profiles"] if e.get("slug") == args.slug]
    if len(entries) != 1:
        parser.error(f"{args.slug!r} must appear exactly once in {args.published}")
    entry = entries[0]
    bundle = builder._repo_path(builder.REPO, entry["bundle"])
    record_path = builder._repo_path(builder.REPO, entry["verification"])
    if bundle is None or record_path is None:
        parser.error("allowlist paths must stay inside data/open-architecture/")

    clones = dict(args.clone)
    reasons: set[str] = set()
    for repository, clone in clones.items():
        if not _origin_matches(clone, repository):
            reasons.add("clone_origin_mismatch")
    reader = git_object_source_reader(clones)
    site_codes = contract.check_publishable(bundle, source_reader=reader, allow_synthetic=False)
    core_codes = core_check(Path(args.core_root), bundle, reader)
    reasons.update(site_codes)
    reasons.update(core_codes)
    if reasons:
        print(f"verify_oa_profile_anchors: FAIL ({args.slug})", file=sys.stderr)
        for code in sorted(reasons):
            print(f"reason: {code}", file=sys.stderr)
        return 1

    profile = contract.load_json_file(bundle / "profile.json")
    manifest = contract.load_json_file(bundle / "manifest.json")
    record: dict[str, Any] = builder.derived_record_fields(profile, manifest, bundle)
    record.update({
        "reader_detail": READER_DETAIL,
        "site_check_publishable": site_codes,
        "core_commit": builder.pin_commit(),
        "core_check_publishable": core_codes,
        "data_engine_commit": args.data_engine_commit,
        "run_date": run_date,
    })
    record = {key: record[key] for key in sorted(record)}
    assert set(record) == builder.RECORD_KEYS
    text = json.dumps(record, indent=2, ensure_ascii=True) + "\n"
    if args.dry_run:
        sys.stdout.write(text)
    else:
        record_path.parent.mkdir(parents=True, exist_ok=True)
        with open(record_path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        print(f"verify_oa_profile_anchors: OK ({args.slug}, {record['anchors']['count']} anchors) -> {record_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
