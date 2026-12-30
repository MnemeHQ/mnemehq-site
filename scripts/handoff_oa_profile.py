#!/usr/bin/env python3
"""Put an exported Open Architecture bundle on a branch of this repository, or change nothing.

In order: copy profile.json and manifest.json byte for byte to
data/open-architecture/bundles/<slug>/v<N>/, add or replace the project's entry
in data/open-architecture/published.json, run verify_oa_profile_anchors.py,
regenerate site/open-architecture/ with build_oa_profile.py, and stop. If any
step refuses, the data files and pages are put back as they were, and anything
that could not be put back is named. A version folder and a verification record
that already exist are never rewritten.

Before any of that it refuses an export that the engine's hand-off record does
not show to be from a kept run under the site's selection rule, a source
repository listed under another name, and a version whose earlier versions do
not verify; see handoff_oa_profile_rules.py. It drafts the two editorial files
as far as no judgement is needed.

A new version must be the next number after what is published and must name that
snapshot as its parent; one number may be skipped with the operator's approval.
Published is what the local origin/main lists, or its version folders show, so
fetch first. The version folders here must be exactly those plus the one being
handed off. Core is taken from a clone at the contract pin, whatever that clone
has checked out, so the record names the Core that ran.

It never commits, pushes or merges, and it refuses to run on main. Publishing
is the merge of the pull request, which a person does.

Usage:
  python scripts/handoff_oa_profile.py --bundle EXPORT/<slug>/v<N> \\
      --handoff-record FILE [--earlier-manifest FILE ...] [--approval FILE ...] \\
      --clone OWNER/REPO=PATH [--clone OWNER/REPO=PATH ...] \\
      --core-clone DIR --data-engine-clone DIR --data-engine-commit SHA \\
      [--meta-description TEXT] [--run-date YYYY-MM-DD]

Exit codes: 0 the change is in the working tree; 1 refused (nothing changed,
unless the message says something was not put back); 2 usage error.
"""
from __future__ import annotations

import argparse
import functools
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from collections.abc import Callable
from datetime import date, timedelta
from pathlib import Path
from typing import Any, TextIO

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_oa_profile as builder  # noqa: E402
import handoff_oa_profile_rules as rules  # noqa: E402
import oa_profile_contract as contract  # noqa: E402
import verify_oa_profile_anchors as verifier  # noqa: E402

PUBLISHED = builder.REPO.joinpath(*builder.DATA_SUBDIR, "published.json")
SECTION_REL = builder.SECTION_OUT.relative_to(builder.REPO).as_posix()
BUNDLE_FILES = ("profile.json", "manifest.json")
BUNDLES_REL = "/".join([*builder.DATA_SUBDIR, "bundles"])
PROTECTED_BRANCHES = ("main", "master")
# Merging to main publishes, because the site deploys from it. The local reference is read; nothing is fetched.
PUBLISHED_REF = "refs/remotes/origin/main"
PRESENTATION_FIELDS = ("standfirst", "collections", "selected_findings", "selection_note", "curated_by")
# A test with a hand-written table of source types per project.
SOURCE_TABLE_FILE = "scripts/test_oa_profile_published.py"
SOURCE_TABLE_TEST = "test_source_type_chip_is_derived_from_the_cited_paths"


Refused = rules.Refused


class NotPutBack(Exception):
    def __init__(self, left: list[str], cause: BaseException) -> None:
        super().__init__(f"{cause}")
        self.left = left


def say(text: str, stream: TextIO | None = None) -> None:
    """Print, and carry on if the reader has gone: a closed pipe must not leave a change half done."""
    stream = stream or sys.stdout
    try:
        print(text, file=stream, flush=True)
    except OSError:
        devnull = os.open(os.devnull, os.O_WRONLY)
        os.dup2(devnull, stream.fileno())
        os.close(devnull)


def warn(text: str) -> None:
    say(f"handoff_oa_profile: WARNING: {text}", sys.stderr)


def git(repo: Path, *args: str, stdin: bytes | None = None) -> subprocess.CompletedProcess[bytes]:
    env = dict(os.environ, GIT_NO_LAZY_FETCH="1", GIT_NO_REPLACE_OBJECTS="1", GIT_TERMINAL_PROMPT="0")
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, env=env, check=False, input=stdin)


def current_branch() -> str | None:
    """The checked-out branch, or None on a detached head or outside git."""
    # The full ref, not --short: a tag named main would turn the short form into heads/main.
    result = git(builder.REPO, "symbolic-ref", "-q", "HEAD")
    if result.returncode != 0:
        return None
    return result.stdout.decode("utf-8", "replace").strip().removeprefix("refs/heads/")


def load_data_file(path: Path) -> Any:
    try:
        return contract.load_json_file(path)
    except (contract.PublicationContractError, OSError, ValueError) as exc:
        raise Refused(f"{path.relative_to(builder.REPO).as_posix()} cannot be read: {exc}") from None


def check_allowlist(data: Any, name: str) -> dict[str, Any]:
    entries = data.get("profiles") if isinstance(data, dict) else None
    if not isinstance(entries, list) or not all(
        isinstance(e, dict) and builder.ALLOWLIST_ENTRY_REQUIRED <= set(e) and isinstance(e["profile_version"], int)
        for e in entries
    ):
        raise Refused(f"{name} is not a published allowlist")
    return data


def load_allowlist() -> dict[str, Any]:
    return check_allowlist(load_data_file(PUBLISHED), PUBLISHED.name)


def committed_bytes(rel: str, rev: str = "HEAD") -> bytes | None:
    """A file as a commit has it, whatever this checkout has done to it since."""
    result = git(builder.REPO, "cat-file", "blob", f"{rev}:{rel}")
    return result.stdout if result.returncode == 0 else None


def published_commit() -> str:
    result = git(builder.REPO, "rev-parse", "--verify", "-q", f"{PUBLISHED_REF}^{{commit}}")
    if result.returncode != 0:
        raise Refused("there is no local origin/main, so what is published cannot be told: fetch origin and run again")
    return result.stdout.decode("ascii").strip()


def listing_at(rev: str, name: str) -> list[dict[str, Any]]:
    rel = PUBLISHED.relative_to(builder.REPO).as_posix()
    data = committed_bytes(rel, rev)
    if data is None:
        return []
    try:
        parsed = contract.load_json_strict(data)
    except contract.PublicationContractError as exc:
        raise Refused(f"{name} cannot be read: {exc}") from None
    return check_allowlist(parsed, name)["profiles"]


def check_listings(published: list[dict[str, Any]], here: list[dict[str, Any]]) -> None:
    """Refuse a branch or checkout that lacks a listing origin/main has: it would drop it on merge."""
    mine = {entry["slug"]: entry for entry in here}
    for entry in published:
        ours = mine.get(entry["slug"])
        if ours is None or ours["profile_version"] < entry["profile_version"] or (
                ours["profile_version"] == entry["profile_version"]
                and ours["snapshot_digest"] != entry["snapshot_digest"]):
            raise Refused(f"published.json here does not have {entry['snapshot_id']} as origin/main lists it: bring "
                          "the branch up to date with main, or discard the change to published.json")


def committed_tree(rev: str) -> dict[str, str]:
    """The files of the version folders in a commit, each with its blob id."""
    result = git(builder.REPO, "ls-tree", "-r", "-z", rev, "--", f"{BUNDLES_REL}/")
    if result.returncode != 0:
        raise Refused(f"git cannot list {BUNDLES_REL} at {rev}")
    records = (record.split("\t", 1) for record in result.stdout.decode("utf-8", "replace").split("\0") if record)
    return {rel: meta.split()[2] for meta, rel in records}


def checkout_tree() -> dict[str, str]:
    """The same for the files in this checkout, hashed as git would commit them."""
    rels = sorted(p.relative_to(builder.REPO).as_posix()
                  for p in (builder.REPO / BUNDLES_REL).rglob("*") if p.is_file())
    result = git(builder.REPO, "hash-object", "--stdin-paths", stdin="".join(f"{r}\n" for r in rels).encode("utf-8"))
    if result.returncode != 0:
        raise Refused(f"git cannot hash the files under {BUNDLES_REL}")
    return dict(zip(rels, result.stdout.decode("ascii").split(), strict=True))


def added_on_branch(commit: str) -> set[str]:
    """Every version folder file that a commit of this branch added or changed, also if it is gone again."""
    result = git(builder.REPO, "log", "-m", "--format=", "--name-only", "--no-renames", "--diff-filter=AM",
                 f"{commit}..HEAD", "--", BUNDLES_REL)
    if result.returncode != 0:
        raise Refused("git cannot read the history of this branch")
    return {line for line in result.stdout.decode("utf-8", "replace").splitlines() if line}


def check_bundles(commit: str, handing_off: str, published: dict[str, str]) -> None:
    """Refuse unless the version folders are origin/main's plus the one being handed off."""
    head, here = committed_tree("HEAD"), checkout_tree()
    for rel, blob in sorted(published.items()):
        if head.get(rel) != blob:
            raise Refused(f"the branch does not have {rel} as origin/main does: bring the branch up to date with main")
        if here.get(rel) != blob:
            raise Refused(f"{rel} differs from origin/main: discard the change")
    new = f"{handing_off}/"
    for rel in sorted((head.keys() | here.keys() | added_on_branch(commit)) - published.keys()):
        if not rel.startswith(new) or any(p.startswith(new) for p in published):
            raise Refused(f"{rel} is not on origin/main and is not part of the version being handed off. Delete it "
                          "if it was never committed; otherwise start again from a branch that does not have it")


def version_folders(slug: str, published: dict[str, str]) -> dict[int, dict[str, Any]]:
    """The manifests of the project's published version folders."""
    pattern = re.compile(re.escape(f"{BUNDLES_REL}/{slug}/v") + r"([1-9][0-9]*)/")
    numbers = sorted({int(match[1]) for rel in published if (match := pattern.match(rel))})
    return {n: rules.folder_manifest(builder.REPO / BUNDLES_REL / slug / f"v{n}", slug, n) for n in numbers}


def cited_manifests(entries: list[dict[str, Any]]) -> dict[str, set[Path]]:
    """For each project that is listed or has version folders, the manifests that name its sources."""
    cited: dict[str, set[Path]] = {}
    for entry in entries:
        cited.setdefault(entry["slug"], set()).add(builder.REPO / entry["bundle"] / "manifest.json")
    for path in (builder.REPO / BUNDLES_REL).glob("*/v*/manifest.json"):
        cited.setdefault(path.parent.parent.name, set()).add(path)
    return cited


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


def holds_exactly(folder: Path, files: dict[str, bytes]) -> bool:
    return (
        folder.is_dir()
        and sorted(p.name for p in folder.iterdir()) == sorted(files)
        and all((folder / name).is_file() and (folder / name).read_bytes() == data for name, data in files.items())
    )


def check_listing(entry: dict[str, Any], listed: dict[str, Any] | None, published: dict[str, Any] | None,
                  on_main: bool) -> None:
    """Refuse an export that does not fit the listing in this checkout, which may not be on origin/main."""
    if listed is None:
        return
    version = entry["profile_version"]
    if version < listed["profile_version"]:
        raise Refused(f"{entry['snapshot_id']} is older than the published {listed['snapshot_id']}")
    if version == listed["profile_version"]:
        if entry["snapshot_digest"] != listed["snapshot_digest"]:
            # The listing may be one a killed run left behind, so its parent check cannot be taken as done.
            if on_main:
                advice = "Export the change as a new version."
            else:
                advice = ("That version is not on origin/main: discard all uncommitted changes under "
                          "data/open-architecture/ and site/open-architecture/ and run again, or start from a "
                          "branch that does not have it.")
            raise Refused(f"published.json already lists {listed['snapshot_id']} with a different snapshot. {advice}")
    elif published is None or published["snapshot_digest"] != listed["snapshot_digest"]:
        raise Refused(f"the listing of {listed['snapshot_id']} is not on origin/main: discard it, or start again "
                      "from a branch that does not have it, before handing off another version")


def check_versions(entry: dict[str, Any], manifest: dict[str, Any], previous: dict[str, Any] | None,
                   files: dict[str, bytes], folders: dict[int, dict[str, Any]], earlier: list[Path],
                   approvals: list[dict[str, Any]], on_main: bool) -> list[dict[str, Any]]:
    """Refuse a version that does not follow what is published; return the approvals that let it follow."""
    version = entry["profile_version"]
    used = []
    if previous is None:
        if version > 1:  # earlier versions exist and were never published
            rules.check_chain(manifest, folders, earlier)
    elif version < previous["profile_version"]:
        raise Refused(f"{entry['snapshot_id']} is older than the published {previous['snapshot_id']}")
    elif version == previous["profile_version"]:
        if entry["snapshot_digest"] != previous["snapshot_digest"]:
            raise Refused(f"{previous['snapshot_id']} is already published with a different snapshot: export the "
                          "change as a new version")
    else:
        skipped = previous["profile_version"] + 1
        if version == skipped:
            if manifest["parent_snapshot_digest"] != previous["snapshot_digest"]:
                raise Refused(f"parent_snapshot_digest is not the digest of the published {previous['snapshot_id']}")
        else:
            next_is = f"the next version after the published {previous['snapshot_id']} is v{skipped}, not v{version}"
            only = f"v{version} is taken over a v{skipped} that was never published only with"
            if version != skipped + 1:
                raise Refused(next_is)
            if not earlier:
                raise Refused(f"{next_is}. {only} its manifest (--earlier-manifest) and the operator's "
                              f"{rules.UNPUBLISHED_PARENT} approval (--approval)")
            chain = rules.check_chain(manifest, folders, earlier)
            approval = rules.parent_approval(approvals, chain)
            if approval is None:
                raise Refused(f"{next_is}. {only} an operator-written {rules.UNPUBLISHED_PARENT} approval "
                              f"(--approval) naming, in order, {', '.join(chain)}")
            used.append(approval)

    folder = builder.REPO / entry["bundle"]
    if folder.exists() and not holds_exactly(folder, files):
        if on_main:
            advice = "A published version folder is never overwritten: export the change as a new version."
        else:
            advice = "It is not on origin/main, so an interrupted run may have left it: delete it and run again."
        raise Refused(f"{entry['bundle']} does not hold exactly this export's two files. {advice}")
    return used


def committed_rule() -> bytes:
    """The site's selection rule as committed, whatever this checkout has done to its line endings."""
    data = committed_bytes(rules.RULE_REL)
    if data is None:
        raise Refused(f"the selection rule {rules.RULE_REL} is not committed on this branch")
    return data


def check_recorded_values(engine_clone: Path, engine_commit: str, run_date: str, manifest: dict[str, Any]) -> None:
    """The record keeps these for good, so refuse what can be shown to be wrong."""
    if not builder._SHA_RE.fullmatch(engine_commit):
        raise Refused("--data-engine-commit must be a 40-hex commit")
    if git(engine_clone, "cat-file", "-e", f"{engine_commit}^{{commit}}").returncode != 0:
        raise Refused(f"{engine_commit} is not a commit in {engine_clone}")
    try:
        day = date.fromisoformat(run_date) if re.fullmatch(r"\d{4}-\d{2}-\d{2}", run_date) else None
    except ValueError:
        day = None
    if day is None:
        raise Refused(f"--run-date {run_date!r} is not a YYYY-MM-DD date")
    if day > date.today():
        raise Refused(f"--run-date {run_date} is in the future")
    approved = manifest["approval"]["approval_date"]
    # One day of slack: an approval stamped in UTC can be a day ahead of the local date west of it.
    if day < date.fromisoformat(approved) - timedelta(days=1):
        raise Refused(f"--run-date {run_date} is before the approval of this snapshot ({approved})")


def check_recorded_engine(entry: dict[str, Any], engine_commit: str) -> None:
    record = builder.REPO / entry["verification"]
    if not record.is_file():
        return
    data = load_data_file(record)
    if not isinstance(data, dict):
        raise Refused(f"{entry['verification']} is not a verification record")
    if data.get("data_engine_commit") != engine_commit:
        raise Refused(f"{entry['verification']} records data engine commit {data.get('data_engine_commit')}, "
                      f"not {engine_commit}. The record of a version is never rewritten.")


def extract_core(clone: Path, into: Path) -> None:
    """The mneme package exactly as committed at the contract pin, whatever the clone has checked out."""
    pin = builder.pin_commit()
    result = git(clone, "-c", "core.autocrlf=false", "-c", "core.eol=lf", "archive", "--format=tar", pin, "mneme")
    if result.returncode != 0:
        raise Refused(f"{clone} cannot provide Core at the pinned commit {pin}: "
                      f"{result.stderr.decode('utf-8', 'replace').strip()}")
    with tarfile.open(fileobj=io.BytesIO(result.stdout)) as archive:
        archive.extractall(into, filter="data")


def run_tool(script: str, *args: str, quiet: bool = False) -> None:
    # Captured and passed on, so the tool cannot fail halfway because our own output went away.
    command = [sys.executable, str(builder.REPO / "scripts" / script), *args]
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    result = subprocess.run(command, cwd=builder.REPO, env=env, capture_output=True, check=False)
    for data, stream in ((b"" if quiet else result.stdout, sys.stdout), (result.stderr, sys.stderr)):
        text = data.decode("utf-8", "replace").rstrip()
        if text:
            say(text, stream)
    if result.returncode != 0:
        raise Refused(f"{script} refused; its reason lines are above")


def read_tree(root: Path) -> dict[str, bytes]:
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()}


def _restore_file(target: Path, data: bytes) -> None:
    if not target.is_file() or target.read_bytes() != data:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)


def restore_tree(root: Path, before: dict[str, bytes]) -> None:
    """Put the files of ``root`` back one by one, so that one that is held does not stop the rest."""
    for path in [p for p in root.rglob("*") if p.is_file()]:
        if path.relative_to(root).as_posix() not in before:
            _attempt(path.unlink)
    for rel, data in before.items():
        _attempt(functools.partial(_restore_file, root / rel, data))
    for directory in sorted((p for p in root.rglob("*") if p.is_dir()), reverse=True):
        _attempt(directory.rmdir)  # succeeds only when empty


def uncommitted_pages() -> list[str]:
    """Section files that differ from the last commit, relative to the section folder."""
    result = git(builder.REPO, "status", "--porcelain", "-z", "--untracked-files=all", "--", SECTION_REL)
    entries = result.stdout.decode("utf-8", "replace").split("\0") if result.returncode == 0 else []
    return [entry[3:].removeprefix(f"{SECTION_REL}/") for entry in entries if entry]


def _attempt(action: Callable[[], object]) -> None:
    """One step of putting things back. What failed is found by looking afterwards."""
    try:
        action()
    except OSError:
        pass


def _read(path: Path) -> bytes | None:
    try:
        return path.read_bytes()
    except OSError:
        return None


def _holds(check: Callable[[], bool]) -> bool:
    """False also when it cannot be checked: a file that cannot be read is not known to be as it was."""
    try:
        return check()
    except OSError:
        return False


def apply_change(entry: dict[str, Any], files: dict[str, bytes], allowlist: dict[str, Any],
                 verify_args: list[str], editorial: dict[Path, bytes]) -> None:
    """Copy, list, verify and render. On any failure, put everything back or name what is left."""
    folder = builder.REPO / entry["bundle"]
    record = builder.REPO / entry["verification"]
    old_allowlist = PUBLISHED.read_bytes()
    new_allowlist = (json.dumps(allowlist, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    had_folder, had_record = folder.exists(), record.is_file()
    new_dirs = [d for d in (folder.parent, record.parent) if not d.exists()]
    pages_before = read_tree(builder.SECTION_OUT)
    hand_edited = uncommitted_pages()
    old_editorial = {path: path.read_bytes() for path in editorial}

    def put_back() -> list[str]:
        written = {PUBLISHED: (old_allowlist, new_allowlist),
                   **{path: (old_editorial[path], data) for path, data in editorial.items()}}
        for path, (old, new) in written.items():
            if _read(path) not in (None, old, new):
                warn(f"{path.name} changed while the script ran; restoring it discards that edit")
            _attempt(functools.partial(path.write_bytes, old))
        if not had_record:
            _attempt(lambda: record.unlink(missing_ok=True))
        if not had_folder:
            shutil.rmtree(folder, ignore_errors=True)
        for directory in new_dirs:
            _attempt(directory.rmdir)  # succeeds only when empty
        _attempt(lambda: restore_tree(builder.SECTION_OUT, pages_before))

        left = [path.relative_to(builder.REPO).as_posix() for path, (old, _) in written.items() if _read(path) != old]
        if not had_record and not _holds(lambda: not record.exists()):
            left.append(entry["verification"])
        if not had_folder and not _holds(lambda: not folder.exists()):
            left.append(entry["bundle"])
        if not _holds(lambda: read_tree(builder.SECTION_OUT) == pages_before):
            left.append(SECTION_REL)
        return left

    try:
        if not had_folder:  # an existing folder already holds these bytes (check_versions)
            folder.mkdir(parents=True)
            for name, data in files.items():
                (folder / name).write_bytes(data)
        PUBLISHED.write_bytes(new_allowlist)
        for path, data in editorial.items():
            path.write_bytes(data)
        # With a record already there the anchors are checked again, but nothing is written (--dry-run).
        run_tool("verify_oa_profile_anchors.py", "--slug", entry["slug"], *verify_args,
                 *(["--dry-run"] if had_record else []), quiet=had_record)
        run_tool("build_oa_profile.py", "--published", str(PUBLISHED), "--out", str(builder.SECTION_OUT))
    except BaseException as exc:
        left = put_back()
        if left:
            raise NotPutBack(left, exc) from exc
        raise

    # The change is in from here on: nothing below may report it as refused.
    try:
        pages_after = read_tree(builder.SECTION_OUT)
    except OSError as exc:
        warn(f"the change is in place, but the pages could not be checked for lost hand edits: {exc}")
        return
    lost = sorted(rel for rel in hand_edited if pages_before.get(rel) != pages_after.get(rel))
    if lost:
        warn("the build rewrote pages that had uncommitted changes, so any hand edits in them are gone: "
             + ", ".join(f"{SECTION_REL}/{rel}" for rel in lost))


def still_to_do(entry: dict[str, Any], drafts: rules.Drafts) -> list[str]:
    """What this change still needs from a person before the pull request is complete."""
    slug, version = entry["slug"], entry["profile_version"]
    url = f"{builder.PRODUCTION_BASE_URL}/{builder.SECTION_PATH}/{slug}/"
    card = f"{SECTION_REL}/{slug}/{builder.CARD_NAME}"
    todo = []
    if not (builder.REPO / card).is_file():
        todo.append(f"social card {card} (site/og/cards.yaml, scripts/render_og.py)")
    elif version > 1:  # the builder carries an older version's card over
        todo.append(f"social card {card}: check it fits version {version}")
    if entry["snapshot_id"] not in builder.PROFILE_DATES:
        todo.append(f"publication dates: add {entry['snapshot_id']!r} to PROFILE_DATES in scripts/build_oa_profile.py")
    path = builder.PRESENTATION_PATH
    records = json.loads(path.read_bytes())["profiles"] if path.is_file() else []
    record = next((rec for rec in records if rec.get("slug") == slug), {})
    missing = [field for field in PRESENTATION_FIELDS if not record.get(field)]
    if missing:
        todo.append(f"data/open-architecture/presentation.json: the record for {slug} needs {', '.join(missing)}")
    if drafts.dropped:
        todo.append(f"data/open-architecture/presentation.json: dropped what was written for the previous version "
                    f"({', '.join(drafts.dropped)}); the old text is in git, write it again for this snapshot")
    if drafts.removed:
        todo.append(f"data/open-architecture/adr-examples.json: removed the placements this version no longer "
                    f"supports ({', '.join(drafts.removed)}); check the page reads well without them")
    if drafts.removed_groups:
        todo.append(f"data/open-architecture/adr-examples.json: that left these groups empty, so they were removed: "
                    f"{', '.join(drafts.removed_groups)}")
    if drafts.carried:
        todo.append(f"data/open-architecture/adr-examples.json: check the placements carried over from the "
                    f"previous version still fit ({', '.join(drafts.carried)})")
    table = builder.REPO / SOURCE_TABLE_FILE
    if not (table.is_file() and f'"{slug}": {{' in table.read_text(encoding="utf-8")):
        todo.append(f"add {slug} to the table in {SOURCE_TABLE_TEST} ({SOURCE_TABLE_FILE})")
    elif version > 1:
        todo.append(f"check the counts for {slug} in {SOURCE_TABLE_TEST} ({SOURCE_TABLE_FILE})")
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
    parser.add_argument("--handoff-record", type=Path, metavar="FILE",
                        help="the engine's record that this export is from a kept run (required)")
    parser.add_argument("--earlier-manifest", action="append", default=[], type=Path, metavar="FILE",
                        help="sealed manifest.json of an earlier version that is not on the site; repeatable")
    parser.add_argument("--approval", action="append", default=[], type=Path, metavar="FILE",
                        help="an exception the operator approved in writing; repeatable")
    parser.add_argument("--clone", action="append", required=True, type=verifier._parse_clone,
                        metavar="OWNER/REPO=PATH", help="local clone of each cited repository; repeatable")
    parser.add_argument("--core-clone", required=True, metavar="DIR",
                        help="local clone of MnemeHQ/mneme that holds the contract pin commit")
    parser.add_argument("--data-engine-clone", required=True, metavar="DIR",
                        help="local clone of mneme-data-engine that holds --data-engine-commit")
    parser.add_argument("--data-engine-commit", required=True, metavar="SHA",
                        help="mneme-data-engine commit that exported and sealed the bundle")
    parser.add_argument("--meta-description", default=None, metavar="TEXT",
                        help=f"page description, at most {builder.META_DESCRIPTION_MAX} characters")
    parser.add_argument("--run-date", default=None, metavar="YYYY-MM-DD")
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(errors="replace")

    try:
        branch = current_branch()
        if branch is None or branch.lower() in PROTECTED_BRANCHES:
            raise Refused(f"check out a feature branch first (branch now: {branch or 'none, detached head'})")
        commit = published_commit()
        say(f"handoff_oa_profile: published is judged from origin/main at {commit[:12]} (the local reference; "
            "nothing was fetched).")
        manifest, files = read_export(Path(args.bundle))
        rules.check_handoff_record(args.handoff_record, manifest["snapshot_digest"], committed_rule())
        run_date = args.run_date or date.today().isoformat()
        check_recorded_values(Path(args.data_engine_clone), args.data_engine_commit, run_date, manifest)

        allowlist = load_allowlist()
        entries = allowlist["profiles"]
        slug = manifest["profile_slug"]
        matches = [i for i, e in enumerate(entries) if e["slug"] == slug]
        listed = entries[matches[0]] if matches else None
        entry = new_entry(manifest, listed, args.meta_description)
        approvals = rules.load_approvals(args.approval, slug, manifest["snapshot_digest"])
        # What is published is read from origin/main, so anything not merged is checked again in full.
        listing = listing_at(commit, f"{PUBLISHED.name} on origin/main")
        check_listings(listing, listing_at("HEAD", f"the committed {PUBLISHED.name}"))
        check_listings(listing, entries)
        published = committed_tree(commit)
        on_main = any(rel.startswith(f"{entry['bundle']}/") for rel in published)
        published_entry = next((e for e in listing if e["slug"] == slug), None)
        check_listing(entry, listed, published_entry, on_main)
        check_bundles(commit, entry["bundle"], published)
        folders = version_folders(slug, published)
        previous = rules.published_state(slug, published_entry, folders)
        used = check_versions(entry, manifest, previous, files, folders, args.earlier_manifest, approvals, on_main)
        if published_entry is None and folders and len(folders) != max(folders):
            rules.check_chain(manifest, folders, args.earlier_manifest)  # a gap: every version must be accounted for
        used += rules.shared_approvals(rules.shared_repositories(manifest, cited_manifests(entries)), approvals)
        check_recorded_engine(entry, args.data_engine_commit)
        if matches:
            entries[matches[0]] = entry
        else:
            entries.append(entry)

        # A scanner holding a file of the temporary Core copy must not fail a change that is already in.
        with tempfile.TemporaryDirectory(prefix="oa-core-", ignore_cleanup_errors=True) as core_root:
            extract_core(Path(args.core_clone), Path(core_root))
            verify_args = ["--data-engine-commit", args.data_engine_commit, "--run-date", run_date,
                           "--core-root", core_root]
            for repository, clone in args.clone:
                verify_args += ["--clone", f"{repository}={clone.resolve()}"]
            drafts = rules.draft_editorial(
                json.loads(files["profile.json"]), entry, previous,
                committed_bytes(builder.PRESENTATION_PATH.relative_to(builder.REPO).as_posix()))
            apply_change(entry, files, allowlist, verify_args, drafts.files)
    except NotPutBack as exc:
        say(f"handoff_oa_profile: REFUSED ({exc}), and these were NOT put back, or could not be read to check. "
            f"Check them with git before doing anything else: {', '.join(exc.left)}", sys.stderr)
        return 1
    except (Refused, OSError) as exc:
        say(f"handoff_oa_profile: REFUSED, nothing changed: {exc}", sys.stderr)
        return 1

    say(f"handoff_oa_profile: OK, {entry['snapshot_id']} is in the working tree on {branch}. "
        "Nothing was committed or published.")
    for approval in used:
        say(f"handoff_oa_profile: this listing uses the operator's {approval['exception']} approval "
            f"{approval['approval_ref']}; say so in the pull request.")
    already = previous is not None and previous["snapshot_digest"] == entry["snapshot_digest"]
    for approval in approvals:
        if approval not in used:
            why = (f"was not checked again: {entry['snapshot_id']} is already published on origin/main"
                   if already else "was not needed")
            warn(f"the {approval['exception']} approval {approval['approval_ref']} {why}")
    version = entry["profile_version"]
    if already and not approvals and version > 1 and version - 1 not in folders:
        warn(f"{entry['snapshot_id']} is already published over a version that is not on the site; this run asks "
             "for no approval and checks none")
    try:
        todo = still_to_do(entry, drafts)
    except (OSError, ValueError) as exc:
        warn(f"the change is in place, but what is still to do could not be worked out: {exc}")
        todo = []
    if todo:
        say("Still to do before the pull request is complete:")
        for item in todo:
            say(f"  - {item}")
    say("Then run the local Open Architecture tests (docs/site/open-architecture-generator.md).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
