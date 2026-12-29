#!/usr/bin/env python3
"""Put an exported Open Architecture bundle on a branch of this repository, or change nothing.

In order: copy profile.json and manifest.json byte for byte to
data/open-architecture/bundles/<slug>/v<N>/, add or replace the project's entry
in data/open-architecture/published.json, run verify_oa_profile_anchors.py,
regenerate site/open-architecture/ with build_oa_profile.py, and stop. If any
step refuses, the data files are put back as they were. A version folder and a
verification record that already exist are never rewritten.

It never commits, pushes or merges, and it refuses to run on main. Publishing
is the merge of the pull request, which a person does.

Usage (--core-root is prepared as for verify_oa_profile_anchors.py, see
docs/site/open-architecture-generator.md):
  python scripts/handoff_oa_profile.py --bundle EXPORT/<slug>/v<N> \\
      --clone OWNER/REPO=PATH [--clone OWNER/REPO=PATH ...] \\
      --data-engine-commit SHA --core-root DIR \\
      [--meta-description TEXT] [--run-date YYYY-MM-DD]

Exit codes: 0 the change is in the working tree; 1 refused (nothing changed);
2 usage error.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_oa_profile as builder  # noqa: E402
import oa_profile_contract as contract  # noqa: E402
import verify_oa_profile_anchors as verifier  # noqa: E402

PUBLISHED = builder.REPO.joinpath(*builder.DATA_SUBDIR, "published.json")
BUNDLE_FILES = ("profile.json", "manifest.json")
PROTECTED_BRANCHES = (None, "main", "master")


class Refused(Exception):
    pass


def current_branch() -> str | None:
    """The checked-out branch, or None on a detached head or outside git."""
    # The full ref, not --short: a tag named main would turn the short form into heads/main.
    result = subprocess.run(["git", "-C", str(builder.REPO), "symbolic-ref", "-q", "HEAD"],
                            capture_output=True, text=True, check=False)
    return result.stdout.strip().removeprefix("refs/heads/") if result.returncode == 0 else None


def read_export(bundle: Path) -> tuple[dict[str, Any], dict[str, bytes]]:
    """The manifest and exact file bytes of an export that passes the site's gate (anchors come later)."""
    codes = contract.check_publishable(bundle, source_reader=None, allow_synthetic=False)
    codes = [code for code in codes if code != "anchor_verification_unavailable"]
    if codes:
        raise Refused(f"{bundle} fails the publication gate: {', '.join(codes)}")
    files = {name: (bundle / name).read_bytes() for name in BUNDLE_FILES}
    return json.loads(files["manifest.json"]), files


def new_entry(manifest: dict[str, Any], previous: dict[str, Any] | None, meta: str | None) -> dict[str, Any]:
    slug, version = manifest["profile_slug"], manifest["profile_version"]
    entry = {
        "slug": slug,
        "profile_version": version,
        "snapshot_id": manifest["snapshot_id"],
        "snapshot_digest": manifest["snapshot_digest"],
        "profile_sha256": manifest["profile_sha256"],
        "approval_ref": manifest["approval"]["approval_ref"],
        "bundle": f"data/open-architecture/bundles/{slug}/v{version}",
        "verification": f"data/open-architecture/verification/{slug}/v{version}.json",
    }
    # A description is written about one snapshot; it is kept only for that same snapshot.
    if meta is None and previous and previous["snapshot_digest"] == entry["snapshot_digest"]:
        meta = previous.get("meta_description")
    if meta is not None:
        entry["meta_description"] = meta
    return entry


def check_versions(entry: dict[str, Any], previous: dict[str, Any] | None, files: dict[str, bytes]) -> None:
    if previous and entry["profile_version"] < previous["profile_version"]:
        raise Refused(f"{entry['snapshot_id']} is older than the published {previous['snapshot_id']}")
    folder = builder.REPO / entry["bundle"]
    if folder.exists() and (
        sorted(p.name for p in folder.iterdir()) != sorted(files)
        or any((folder / name).read_bytes() != data for name, data in files.items())
    ):
        raise Refused(f"{entry['bundle']} already holds different bytes. A version folder is never "
                      "overwritten: export the change as a new version.")


def check_recorded_engine(entry: dict[str, Any], engine_commit: str) -> None:
    record = builder.REPO / entry["verification"]
    if not record.is_file():
        return
    recorded = contract.load_json_file(record).get("data_engine_commit")
    if recorded != engine_commit:
        raise Refused(f"{entry['verification']} records data engine commit {recorded}, not {engine_commit}. "
                      "The record of a version is never rewritten.")


def run_tool(script: str, *args: str, quiet: bool = False) -> None:
    sys.stdout.flush()
    command = [sys.executable, str(builder.REPO / "scripts" / script), *args]
    stdout = subprocess.DEVNULL if quiet else None
    if subprocess.run(command, cwd=builder.REPO, stdout=stdout, check=False).returncode != 0:
        raise Refused(f"{script} refused; its reason lines are above")


def apply_change(entry: dict[str, Any], files: dict[str, bytes], allowlist: dict[str, Any],
                 verify_args: list[str]) -> None:
    """Copy, list, verify and render. On any failure, put the data files back."""
    folder = builder.REPO / entry["bundle"]
    record = builder.REPO / entry["verification"]
    old_allowlist = PUBLISHED.read_bytes()
    had_folder, had_record = folder.exists(), record.is_file()
    new_dirs = [d for d in (folder.parent, record.parent) if not d.exists()]
    done = False
    try:
        if not had_folder:  # an existing folder already holds these bytes (check_versions)
            folder.mkdir(parents=True)
            for name, data in files.items():
                (folder / name).write_bytes(data)
        PUBLISHED.write_bytes((json.dumps(allowlist, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))
        # With a record already there the anchors are checked again, but nothing is written (--dry-run).
        run_tool("verify_oa_profile_anchors.py", "--slug", entry["slug"], *verify_args,
                 *(["--dry-run"] if had_record else []), quiet=had_record)
        # The builder swaps the section in only when every profile passes, so it needs no undo.
        run_tool("build_oa_profile.py", "--published", str(PUBLISHED), "--out", str(builder.SECTION_OUT))
        done = True
    finally:
        if not done:
            PUBLISHED.write_bytes(old_allowlist)
            if not had_record:
                record.unlink(missing_ok=True)
            if not had_folder:
                shutil.rmtree(folder, ignore_errors=True)
            for directory in new_dirs:
                if directory.is_dir() and not any(directory.iterdir()):
                    directory.rmdir()


def still_to_do(entry: dict[str, Any]) -> list[str]:
    """What this change still needs from a person before the pull request is complete."""
    slug = entry["slug"]
    url = f"{builder.PRODUCTION_BASE_URL}/{builder.SECTION_PATH}/{slug}/"
    card = f"site/{builder.SECTION_PATH}/{slug}/{builder.CARD_NAME}"
    todo = []
    if not (builder.REPO / card).is_file():
        todo.append(f"social card {card} (site/og/cards.yaml, scripts/render_og.py)")
    elif entry["profile_version"] > 1:  # the builder carries an older version's card over
        todo.append(f"social card {card}: check it fits version {entry['profile_version']}")
    if entry["snapshot_id"] not in builder.PROFILE_DATES:
        todo.append(f"publication dates: add {entry['snapshot_id']!r} to PROFILE_DATES in scripts/build_oa_profile.py")
    path = builder.PRESENTATION_PATH
    records = json.loads(path.read_bytes())["profiles"] if path.is_file() else []
    if not any(rec.get("slug") == slug for rec in records):
        todo.append("record in data/open-architecture/presentation.json (standfirst, collection)")
    if "meta_description" not in entry:
        todo.append("meta description (run again with --meta-description)")
    for name in ("sitemap.xml", "llms.txt", "llms-full.txt"):
        listing = builder.SITE_DIR / name
        if not (listing.is_file() and url in listing.read_text(encoding="utf-8")):
            todo.append(f"site/{name} does not list {url}")
    return todo


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--bundle", required=True, metavar="DIR",
                        help="exported bundle folder holding profile.json and manifest.json")
    parser.add_argument("--clone", action="append", required=True, type=verifier._parse_clone,
                        metavar="OWNER/REPO=PATH", help="local clone of each cited repository; repeatable")
    parser.add_argument("--data-engine-commit", required=True, metavar="SHA",
                        help="mneme-data-engine commit that exported and sealed the bundle")
    parser.add_argument("--core-root", required=True, metavar="DIR",
                        help="tree of MnemeHQ/mneme at the contract pin")
    parser.add_argument("--meta-description", default=None, metavar="TEXT",
                        help=f"page description, at most {builder.META_DESCRIPTION_MAX} characters")
    parser.add_argument("--run-date", default=None, metavar="YYYY-MM-DD")
    args = parser.parse_args(argv)

    try:
        branch = current_branch()
        if branch in PROTECTED_BRANCHES:
            raise Refused(f"check out a feature branch first (branch now: {branch or 'none, detached head'})")
        manifest, files = read_export(Path(args.bundle))

        allowlist = contract.load_json_file(PUBLISHED)
        entries = allowlist["profiles"]
        slug = manifest["profile_slug"]
        matches = [i for i, e in enumerate(entries) if e["slug"] == slug]
        previous = entries[matches[0]] if matches else None
        entry = new_entry(manifest, previous, args.meta_description)
        check_versions(entry, previous, files)
        check_recorded_engine(entry, args.data_engine_commit)
        if matches:
            entries[matches[0]] = entry
        else:
            entries.append(entry)

        verify_args = ["--data-engine-commit", args.data_engine_commit,
                       "--core-root", str(Path(args.core_root).resolve())]
        for repository, clone in args.clone:
            verify_args += ["--clone", f"{repository}={clone.resolve()}"]
        if args.run_date:
            verify_args += ["--run-date", args.run_date]
        apply_change(entry, files, allowlist, verify_args)
    except Refused as exc:
        print(f"handoff_oa_profile: REFUSED, nothing changed: {exc}", file=sys.stderr)
        return 1

    print(f"handoff_oa_profile: OK, {entry['snapshot_id']} is in the working tree on {branch}. "
          "Nothing was committed or published.")
    todo = still_to_do(entry)
    if todo:
        print("Still to do before the pull request is complete:")
        for item in todo:
            print(f"  - {item}")
    print("Then run the local Open Architecture tests (docs/site/open-architecture-generator.md).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
