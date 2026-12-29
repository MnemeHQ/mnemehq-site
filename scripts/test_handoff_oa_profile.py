"""Website hand-off: an exported bundle becomes a change on a branch of this repository, or nothing.

Each test copies the Open Architecture parts of the repository to a temporary
directory and runs the real hand-off script, anchor verifier and page builder
there, against a throwaway upstream repository. Only the pinned Core tree is a
stand-in (CI has no Core checkout): its check_publishable returns no codes.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_oa_profile as b  # noqa: E402
import oa_profile_contract as c  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
VALID = REPO / "tests" / "open_architecture" / "contract" / "valid"
SOURCE_ROOT = REPO / "tests" / "open_architecture" / "contract" / "source"
FIXTURE_SHA = "0a5f1c7e0a5f1c7e0a5f1c7e0a5f1c7e0a5f1c7e"
FIXTURE_PATH = "docs/adr/0001-example.md"
REPOSITORY = "example/synthetic-architecture"
SLUG = "synthetic-example"
ENGINE_SHA = "a" * 40
COPIED_DIRS = ("scripts", "templates/open-architecture", "tests/open_architecture/contract",
               "data/open-architecture", "site/open-architecture")
COPIED_FILES = ("site/docs/decision-model/index.html", "site/sitemap.xml")


def git(repo: Path, *args: str) -> str:
    out = subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "core.autocrlf=false",
         "-C", str(repo), *args],
        check=True, capture_output=True,
    )
    return out.stdout.decode().strip()


class World:
    """A copy of the site repository on a feature branch, an upstream clone and a Core stand-in."""

    def __init__(self, tmp: Path, *, source_path: str = "README.md") -> None:
        self.tmp = tmp
        self.source_path = source_path
        self.site = tmp / "site-repo"
        for rel in COPIED_DIRS:
            shutil.copytree(REPO / rel, self.site / rel, ignore=shutil.ignore_patterns("__pycache__"))
        for rel in COPIED_FILES:
            (self.site / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(REPO / rel, self.site / rel)
        git(self.site, "init", "-q", "-b", "feat/handoff-test")

        self.clone = tmp / "upstream"
        target = self.clone / source_path
        target.parent.mkdir(parents=True)
        shutil.copy2(SOURCE_ROOT / REPOSITORY / FIXTURE_SHA / FIXTURE_PATH, target)
        git(self.clone, "init", "-q")
        git(self.clone, "add", "-A")
        git(self.clone, "commit", "-q", "-m", "source")
        git(self.clone, "remote", "add", "origin", f"https://github.com/{REPOSITORY}.git")
        self.sha = git(self.clone, "rev-parse", "HEAD")

        self.core = tmp / "core"
        package = self.core / "mneme" / "open_architecture"
        package.mkdir(parents=True)
        (self.core / "mneme" / "__init__.py").write_text("", encoding="utf-8")
        (package / "__init__.py").write_text("", encoding="utf-8")
        (package / "publication.py").write_text(
            "def check_publishable(bundle, *, source_reader, allow_synthetic):\n    return []\n", encoding="utf-8")
        self.exports = 0

    def export(self, *, version: int = 1, parent: str | None = None, summary: str | None = None,
               synthetic: bool = False) -> Path:
        """An exported bundle folder, shaped like <export>/<slug>/v<N> from the engine."""
        def read(name: str) -> dict[str, Any]:
            text = (VALID / name).read_text(encoding="utf-8")
            return json.loads(text.replace(FIXTURE_SHA, self.sha).replace(FIXTURE_PATH, self.source_path))

        profile, manifest = read("profile.json"), read("manifest.json")
        profile["limitations"].append(b.DISCLAIMER)
        if summary:
            profile["summary"] = summary
        manifest.update(synthetic=synthetic, profile_version=version, snapshot_id=f"{SLUG}@v{version}",
                        parent_snapshot_digest=parent)
        manifest["profile_sha256"] = manifest["approval"]["approved_profile_sha256"] = c.profile_digest(profile)
        manifest["snapshot_digest"] = c.manifest_digest(manifest)
        self.exports += 1
        bundle = self.tmp / f"export-{self.exports}" / SLUG / f"v{version}"
        bundle.mkdir(parents=True)
        (bundle / "profile.json").write_bytes(c.canonical_json(profile))
        (bundle / "manifest.json").write_bytes(json.dumps(manifest, indent=2).encode("utf-8"))
        return bundle

    def handoff(self, bundle: Path, *extra: str, cwd: Path | None = None, relative: bool = False,
                clone: Path | None = None) -> subprocess.CompletedProcess[str]:
        def arg(path: Path) -> str:
            return path.relative_to(self.tmp).as_posix() if relative else str(path)

        return subprocess.run(
            [sys.executable, str(self.site / "scripts" / "handoff_oa_profile.py"),
             "--bundle", arg(bundle), "--clone", f"{REPOSITORY}={arg(clone or self.clone)}",
             "--data-engine-commit", ENGINE_SHA, "--core-root", arg(self.core), "--run-date", "2026-12-28", *extra],
            cwd=cwd or self.tmp, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False,
        )

    def files(self) -> dict[str, bytes | None]:
        """Every file and directory of the site copy, except git data and bytecode."""
        out: dict[str, bytes | None] = {}
        for path in sorted(self.site.rglob("*")):
            rel = path.relative_to(self.site)
            if ".git" in rel.parts or "__pycache__" in rel.parts:
                continue
            out[rel.as_posix()] = path.read_bytes() if path.is_file() else None
        return out

    def published(self) -> dict[str, Any]:
        return json.loads((self.site / "data" / "open-architecture" / "published.json").read_bytes())

    def data(self, *parts: str) -> Path:
        return self.site.joinpath("data", "open-architecture", *parts)


@pytest.fixture()
def world(tmp_path: Path) -> World:
    return World(tmp_path)


def snapshot_digest(bundle: Path) -> str:
    return json.loads((bundle / "manifest.json").read_bytes())["snapshot_digest"]


def assert_refused(world: World, result: subprocess.CompletedProcess[str], before: dict, *expected: str) -> None:
    output = result.stdout + result.stderr
    assert result.returncode == 1, output
    for text in expected:
        assert text in output, output
    assert world.files() == before


# -- a change lands --------------------------------------------------------------


def test_new_project_is_copied_listed_verified_and_rendered(world):
    bundle = world.export()
    before = world.files()
    others = world.published()["profiles"]

    result = world.handoff(bundle, "--meta-description", "A throwaway test profile.", relative=True)
    assert result.returncode == 0, result.stdout + result.stderr

    copied = world.data("bundles", SLUG, "v1")
    for name in ("profile.json", "manifest.json"):
        assert (copied / name).read_bytes() == (bundle / name).read_bytes()
    manifest = json.loads((bundle / "manifest.json").read_bytes())
    profiles = world.published()["profiles"]
    assert profiles[:-1] == others
    assert profiles[-1] == {
        "slug": SLUG,
        "profile_version": 1,
        "snapshot_id": f"{SLUG}@v1",
        "snapshot_digest": manifest["snapshot_digest"],
        "profile_sha256": manifest["profile_sha256"],
        "approval_ref": manifest["approval"]["approval_ref"],
        "bundle": f"data/open-architecture/bundles/{SLUG}/v1",
        "verification": f"data/open-architecture/verification/{SLUG}/v1.json",
        "meta_description": "A throwaway test profile.",
    }
    record = json.loads(world.data("verification", SLUG, "v1.json").read_bytes())
    assert (record["data_engine_commit"], record["run_date"]) == (ENGINE_SHA, "2026-12-28")
    assert (world.site / "site" / "open-architecture" / SLUG / "index.html").is_file()

    # Nothing outside the data folder and the generated section changes.
    after = world.files()
    changed = {k for k in before.keys() | after.keys() if before.get(k, b"") != after.get(k, b"")}
    assert all(k.startswith(("data/open-architecture/", "site/open-architecture/")) for k in changed), changed
    # What the script leaves to a person is named.
    for text in ("Still to do", "og-v2.png", "PROFILE_DATES", "presentation.json", "sitemap.xml",
                 "llms.txt", "llms-full.txt"):
        assert text in result.stdout, result.stdout
    assert "meta description" not in result.stdout


def test_new_version_replaces_the_entry_and_keeps_the_old_folder(world):
    first = world.export()
    assert world.handoff(first, "--meta-description", "Version one.").returncode == 0
    order = [e["slug"] for e in world.published()["profiles"]]
    old_files = {p.name: p.read_bytes() for p in world.data("bundles", SLUG, "v1").iterdir()}

    second = world.export(version=2, parent=snapshot_digest(first), summary="A second throwaway summary.")
    result = world.handoff(second)
    assert result.returncode == 0, result.stdout + result.stderr

    profiles = world.published()["profiles"]
    assert [e["slug"] for e in profiles] == order
    entry = profiles[-1]
    assert (entry["profile_version"], entry["bundle"]) == (2, f"data/open-architecture/bundles/{SLUG}/v2")
    assert {p.name: p.read_bytes() for p in world.data("bundles", SLUG, "v1").iterdir()} == old_files
    assert world.data("verification", SLUG, "v1.json").is_file()
    assert world.data("verification", SLUG, "v2.json").is_file()
    # A description written for version 1 is not carried over to different content.
    assert "meta_description" not in entry
    assert "meta description" in result.stdout


def test_running_the_same_export_again_is_accepted_and_keeps_the_description(world):
    bundle = world.export()
    assert world.handoff(bundle, "--meta-description", "Kept.").returncode == 0
    first = world.files()
    result = world.handoff(bundle)
    assert result.returncode == 0, result.stdout + result.stderr
    assert world.files() == first


def test_a_second_run_on_a_later_day_leaves_the_version_files_and_record_alone(world):
    bundle = world.export()
    assert world.handoff(bundle).returncode == 0
    first = world.files()
    version_files = sorted(world.data("bundles", SLUG, "v1").iterdir()) + [world.data("verification", SLUG, "v1.json")]
    for path in version_files:
        os.utime(path, (1_000_000_000, 1_000_000_000))

    result = world.handoff(bundle, "--run-date", "2027-01-05")
    assert result.returncode == 0, result.stdout + result.stderr
    assert world.files() == first
    assert [path.stat().st_mtime for path in version_files] == [1_000_000_000] * 3


def test_a_recorded_version_refuses_a_different_engine_commit(world):
    bundle = world.export()
    assert world.handoff(bundle).returncode == 0
    before = world.files()
    assert_refused(world, world.handoff(bundle, "--data-engine-commit", "b" * 40), before, ENGINE_SHA)


@pytest.mark.parametrize("failing_step", ["verify", "build"])
def test_a_failed_second_run_leaves_the_published_version_intact(world, failing_step):
    bundle = world.export()
    assert world.handoff(bundle).returncode == 0
    before = world.files()
    extra, expected = [], "clone_origin_mismatch"
    if failing_step == "verify":
        git(world.clone, "remote", "set-url", "origin", "https://github.com/example/other.git")
    else:
        extra, expected = ["--meta-description", "x" * (b.META_DESCRIPTION_MAX + 1)], "allowlist_invalid"
    assert_refused(world, world.handoff(bundle, *extra), before, expected)


def test_the_old_social_card_is_still_named_on_a_second_run(world):
    first = world.export()
    assert world.handoff(first).returncode == 0
    (world.site / "site" / "open-architecture" / SLUG / "og-v2.png").write_bytes(b"card for version 1")
    second = world.export(version=2, parent=snapshot_digest(first), summary="Second.")
    for _ in range(2):
        result = world.handoff(second)
        assert result.returncode == 0, result.stdout + result.stderr
        assert "og-v2.png" in result.stdout, result.stdout


# -- nothing changes -------------------------------------------------------------


@pytest.mark.parametrize("branch", ["main", "master", None])
def test_refuses_the_main_branch_and_a_detached_head(world, branch):
    git(world.site, "commit", "-q", "--allow-empty", "-m", "base")
    git(world.site, "checkout", "-q", *(["-b", branch] if branch else ["--detach"]))
    bundle = world.export()
    before = world.files()
    assert_refused(world, world.handoff(bundle), before, "branch")


def test_a_tag_named_main_does_not_hide_the_main_branch(world):
    git(world.site, "commit", "-q", "--allow-empty", "-m", "base")
    git(world.site, "checkout", "-q", "-b", "main")
    git(world.site, "tag", "main")
    bundle = world.export()
    before = world.files()
    assert_refused(world, world.handoff(bundle), before, "branch")


def test_refuses_a_bundle_that_fails_the_gate(world):
    bundle = world.export(synthetic=True)
    before = world.files()
    assert_refused(world, world.handoff(bundle), before, "synthetic_bundle")


def test_refuses_an_export_folder_with_an_extra_file(world):
    bundle = world.export()
    (bundle / "notes.txt").write_text("private", encoding="utf-8")
    before = world.files()
    assert_refused(world, world.handoff(bundle), before, "bundle_file_set_invalid")


def test_refuses_to_overwrite_a_version_folder_with_different_bytes(world):
    assert world.handoff(world.export()).returncode == 0
    changed = world.export(summary="Different content under the same version.")
    before = world.files()
    assert_refused(world, world.handoff(changed), before, "v1", "new version")


def test_refuses_an_older_version_than_the_published_one(world):
    first = world.export()
    assert world.handoff(first).returncode == 0
    second = world.export(version=2, parent=snapshot_digest(first), summary="Second.")
    assert world.handoff(second).returncode == 0
    before = world.files()
    assert_refused(world, world.handoff(first), before, "older")


def test_an_anchor_failure_leaves_nothing_behind(world):
    bundle = world.export()
    git(world.clone, "remote", "set-url", "origin", "https://github.com/example/other.git")
    before = world.files()
    assert_refused(world, world.handoff(bundle), before, "clone_origin_mismatch")


def test_a_stale_presentation_record_stops_a_new_version_and_leaves_nothing_behind(world):
    first = world.export()
    assert world.handoff(first).returncode == 0
    path = world.data("presentation.json")
    presentation = json.loads(path.read_bytes())
    presentation["profiles"].append({"slug": SLUG, "snapshot_digest": snapshot_digest(first),
                                     "collections": ["ai-agents"]})
    path.write_text(json.dumps(presentation, indent=2) + "\n", encoding="utf-8")
    second = world.export(version=2, parent=snapshot_digest(first), summary="Second.")
    before = world.files()
    assert_refused(world, world.handoff(second), before, "presentation_invalid")


def test_unplaced_adr_decisions_stop_a_new_project_until_a_person_places_them(tmp_path):
    world = World(tmp_path, source_path=FIXTURE_PATH)
    bundle = world.export()
    before = world.files()
    assert_refused(world, world.handoff(bundle), before, "adr_examples_invalid", "not placed in any group")

    path = world.data("adr-examples.json")
    examples = json.loads(path.read_bytes())
    profile = json.loads((bundle / "profile.json").read_bytes())
    evidence = {ev["id"]: ev for ev in profile["evidence"]}
    eligible = [d["id"] for d in profile["decisions"] if b.adr_example_eligible(d, evidence)]
    examples["projects"][SLUG] = {"sections": "Status, decision", "status": "A Status section"}
    examples["groups"].append({"id": "handoff-test", "heading": "Test", "items": [[SLUG, d] for d in eligible]})
    path.write_text(json.dumps(examples, indent=2) + "\n", encoding="utf-8")

    result = world.handoff(bundle)
    assert result.returncode == 0, result.stdout + result.stderr
