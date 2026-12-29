"""Website hand-off: an exported bundle becomes a change on a branch of this repository, or nothing.

Each test copies the Open Architecture parts of the repository to a temporary
directory and runs the real hand-off script, anchor verifier and page builder
there, against a throwaway upstream repository. Core and the data engine are
throwaway clones too (CI has no Core checkout): the copied site is pinned to the
stand-in Core's commit, and its check_publishable returns no codes unless a test
asks it to.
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
REAL_PIN = b.pin_commit()
RUN_DATE = "2026-12-06"  # after the fixture's approval date, never in the future
CORE_STUB = """\
import os
import stat


def check_publishable(bundle, *, source_reader, allow_synthetic):
    act = os.environ.get("OA_TEST_CORE")
    if act == "edit-published":
        published = bundle.parents[2] / "published.json"
        published.write_bytes(published.read_bytes() + b"\\n")
    if act == "hold-folder":
        os.chmod(bundle / "profile.json", stat.S_IREAD)
        os.chmod(bundle, stat.S_IREAD | stat.S_IEXEC)
    return [f"stub_{act}"] if act else []
"""
COPIED_DIRS = ("scripts", "templates/open-architecture", "tests/open_architecture/contract",
               "data/open-architecture", "site/open-architecture")
COPIED_FILES = ("site/docs/decision-model/index.html", "site/sitemap.xml")


def commit_all(repo: Path, message: str) -> str:
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", message)
    return git(repo, "rev-parse", "HEAD")


def git(repo: Path, *args: str) -> str:
    out = subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "core.autocrlf=false",
         "-C", str(repo), *args],
        check=True, capture_output=True,
    )
    return out.stdout.decode().strip()


class World:
    """A copy of the site repository on a feature branch, and upstream, Core and data engine clones."""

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

        self.core = tmp / "core-clone"
        package = self.core / "mneme" / "open_architecture"
        package.mkdir(parents=True)
        (self.core / "mneme" / "__init__.py").write_text("", encoding="utf-8")
        (package / "__init__.py").write_text("", encoding="utf-8")
        self.core_publication = package / "publication.py"
        self.core_publication.write_text(CORE_STUB, encoding="utf-8")
        git(self.core, "init", "-q")
        self.pin = commit_all(self.core, "core")
        pinned = [self.site / "tests" / "open_architecture" / "contract" / "PIN.json"]
        pinned += sorted(self.data("verification").rglob("*.json"))
        for path in pinned:
            path.write_bytes(path.read_bytes().replace(REAL_PIN.encode(), self.pin.encode()))
        commit_all(self.site, "base")

        self.engine = tmp / "engine-clone"
        self.engine.mkdir()
        git(self.engine, "init", "-q")
        (self.engine / "README.md").write_text("one", encoding="utf-8")
        self.engine_sha = commit_all(self.engine, "one")
        (self.engine / "README.md").write_text("two", encoding="utf-8")
        self.engine_sha_2 = commit_all(self.engine, "two")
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

    def command(self, bundle: Path, *extra: str, relative: bool = False, clone: Path | None = None) -> list[str]:
        def arg(path: Path) -> str:
            return path.relative_to(self.tmp).as_posix() if relative else str(path)

        return [sys.executable, str(self.site / "scripts" / "handoff_oa_profile.py"),
                "--bundle", arg(bundle), "--clone", f"{REPOSITORY}={arg(clone or self.clone)}",
                "--core-clone", arg(self.core), "--data-engine-clone", arg(self.engine),
                "--data-engine-commit", self.engine_sha, "--run-date", RUN_DATE, *extra]

    def handoff(self, bundle: Path, *extra: str, relative: bool = False,
                core: str = "") -> subprocess.CompletedProcess[str]:
        env = dict(os.environ, OA_TEST_CORE=core)
        return subprocess.run(self.command(bundle, *extra, relative=relative), cwd=self.tmp, env=env,
                              capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)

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
    assert (record["data_engine_commit"], record["run_date"]) == (world.engine_sha, RUN_DATE)
    assert record["core_commit"] == world.pin
    assert (world.site / "site" / "open-architecture" / SLUG / "index.html").is_file()

    # Nothing outside the data folder and the generated section changes.
    after = world.files()
    changed = {k for k in before.keys() | after.keys() if before.get(k, b"") != after.get(k, b"")}
    assert all(k.startswith(("data/open-architecture/", "site/open-architecture/")) for k in changed), changed
    # What the script leaves to a person is named.
    for text in ("Still to do", "og-v2.png", "PROFILE_DATES", "presentation.json", "sitemap.xml",
                 "llms.txt", "llms-full.txt", "selection_note", "selected_findings",
                 "test_source_type_chip_is_derived_from_the_cited_paths"):
        assert text in result.stdout, result.stdout
    assert "meta description" not in result.stdout
    assert "WARNING" not in result.stdout + result.stderr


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
    assert "WARNING" not in result.stdout + result.stderr


def test_a_second_run_on_a_later_day_leaves_the_version_files_and_record_alone(world):
    bundle = world.export()
    assert world.handoff(bundle).returncode == 0
    first = world.files()
    version_files = sorted(world.data("bundles", SLUG, "v1").iterdir()) + [world.data("verification", SLUG, "v1.json")]
    for path in version_files:
        os.utime(path, (1_000_000_000, 1_000_000_000))

    result = world.handoff(bundle, "--run-date", "2026-12-10")
    assert result.returncode == 0, result.stdout + result.stderr
    assert world.files() == first
    assert [path.stat().st_mtime for path in version_files] == [1_000_000_000] * 3


def test_a_recorded_version_refuses_a_different_engine_commit(world):
    bundle = world.export()
    assert world.handoff(bundle).returncode == 0
    before = world.files()
    result = world.handoff(bundle, "--data-engine-commit", world.engine_sha_2)
    assert_refused(world, result, before, world.engine_sha, "never rewritten")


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


@pytest.mark.parametrize("branch", ["main", "master", "Main", None])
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


@pytest.mark.parametrize("committed", [True, False])
def test_refuses_to_overwrite_a_version_folder_with_different_bytes(world, committed):
    assert world.handoff(world.export()).returncode == 0
    if committed:
        commit_all(world.site, "version 1")
    changed = world.export(summary="Different content under the same version.")
    before = world.files()
    result = world.handoff(changed)
    advice = "as a new version" if committed else "discard all uncommitted changes"
    assert_refused(world, result, before, "already lists", advice)
    assert ("discard" in result.stderr) is not committed


def test_a_different_snapshot_under_the_listed_version_is_refused_even_with_its_folder_gone(world):
    """A killed run can leave v2 listed; deleting its folder must not let another v2 past the parent check."""
    first = world.export()
    assert world.handoff(first).returncode == 0
    commit_all(world.site, "version 1")
    assert world.handoff(world.export(version=2, parent=snapshot_digest(first), summary="Second.")).returncode == 0
    shutil.rmtree(world.data("bundles", SLUG, "v2"))
    world.data("verification", SLUG, "v2.json").unlink()
    other = world.export(version=2, parent="sha256:" + "0" * 64, summary="Another second.")
    before = world.files()
    assert_refused(world, world.handoff(other), before, "already lists", "discard all uncommitted changes")


def test_an_extra_file_in_a_version_folder_is_refused_before_anything_is_written(world):
    bundle = world.export()
    assert world.handoff(bundle).returncode == 0
    commit_all(world.site, "version 1")
    (world.data("bundles", SLUG, "v1") / "notes.txt").write_text("stray", encoding="utf-8")
    before = world.files()
    assert_refused(world, world.handoff(bundle), before, "does not hold exactly")


def test_a_half_copied_folder_left_by_a_killed_run_is_named_for_deletion(world):
    bundle = world.export()
    folder = world.data("bundles", SLUG, "v1")
    folder.mkdir(parents=True)
    shutil.copy2(bundle / "profile.json", folder / "profile.json")
    before = world.files()
    result = world.handoff(bundle)
    assert_refused(world, result, before, "delete")
    assert "as a new version" not in result.stderr


@pytest.mark.parametrize("version,parent,needle", [
    (2, "sha256:" + "0" * 64, "parent_snapshot_digest"),
    (3, None, "next version"),
])
def test_a_new_version_must_follow_the_published_one(world, version, parent, needle):
    first = world.export()
    assert world.handoff(first).returncode == 0
    wrong = world.export(version=version, parent=parent or snapshot_digest(first), summary="Later.")
    before = world.files()
    assert_refused(world, world.handoff(wrong), before, needle)


def test_a_first_listing_above_version_1_is_allowed_with_a_warning(world):
    result = world.handoff(world.export(version=5, parent="sha256:" + "1" * 64))
    assert result.returncode == 0, result.stdout + result.stderr
    assert "WARNING" in result.stderr and "parent_snapshot_digest" in result.stderr


def test_the_core_check_runs_the_pinned_commit_whatever_the_clone_has_checked_out(world):
    world.core_publication.write_text(
        "def check_publishable(bundle, *, source_reader, allow_synthetic):\n    return ['later_core']\n",
        encoding="utf-8")
    commit_all(world.core, "a later commit that is not the pin")
    world.core_publication.write_text("raise RuntimeError('uncommitted edit')\n", encoding="utf-8")
    result = world.handoff(world.export())
    assert result.returncode == 0, result.stdout + result.stderr


def test_a_run_date_one_day_before_the_approval_is_accepted(world):
    """An approval written in UTC can be a day ahead of the local date of the run (approval 2026-12-04)."""
    result = world.handoff(world.export(), "--run-date", "2026-12-03")
    assert result.returncode == 0, result.stdout + result.stderr


# Runs the script with one file behaving as if another program (a virus scanner, say) holds it.
HOLDING_LAUNCHER = """\
import os
import pathlib
import runpy
import subprocess
import sys

held = sys.argv.pop(1)
built = []
real_run, real_unlink = subprocess.run, os.unlink
real_read_bytes, real_read_text = pathlib.Path.read_bytes, pathlib.Path.read_text


def refuse(path):
    raise PermissionError(13, "held by another program", str(path))


def run(command, *args, **kwargs):
    result = real_run(command, *args, **kwargs)
    if any(str(part).endswith("build_oa_profile.py") for part in command):
        built.append(True)
    return result


def unlink(path, *args, **kwargs):
    if held == "publication.py" and str(path).endswith(held):
        refuse(path)
    return real_unlink(path, *args, **kwargs)


def read_bytes(self):
    if built and held == "index.html" and self.name == held:
        refuse(self)
    return real_read_bytes(self)


def read_text(self, *args, **kwargs):
    if built and held == "sitemap.xml" and self.name == held:
        refuse(self)
    return real_read_text(self, *args, **kwargs)


subprocess.run, os.unlink = run, unlink
pathlib.Path.read_bytes, pathlib.Path.read_text = read_bytes, read_text
sys.argv.pop(0)
runpy.run_path(sys.argv[0], run_name="__main__")
"""


@pytest.mark.parametrize("held", ["publication.py", "index.html", "sitemap.xml"])
def test_a_file_held_once_the_change_is_in_does_not_turn_success_into_failure(world, held):
    launcher = world.tmp / "holding_launcher.py"
    launcher.write_text(HOLDING_LAUNCHER, encoding="utf-8")
    scratch = world.tmp / "temp"  # the Core copy that cannot be deleted lands here, not in the system temp
    scratch.mkdir()
    command = world.command(world.export())
    env = dict(os.environ, OA_TEST_CORE="", TMPDIR=str(scratch), TEMP=str(scratch), TMP=str(scratch))
    result = subprocess.run([command[0], str(launcher), held, *command[1:]], cwd=world.tmp, env=env,
                            capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
    output = result.stdout + result.stderr
    assert result.returncode == 0, output
    assert "handoff_oa_profile: OK" in result.stdout and "REFUSED" not in output, output
    assert world.published()["profiles"][-1]["slug"] == SLUG


def test_refuses_a_core_clone_without_the_pinned_commit(world):
    bundle = world.export()
    before = world.files()
    assert_refused(world, world.handoff(bundle, "--core-clone", str(world.clone)), before, "pinned commit")


@pytest.mark.parametrize("option,value,needle", [
    ("--data-engine-commit", "b" * 40, "is not a commit in"),
    ("--data-engine-commit", "abc", "40"),
    ("--run-date", "2999-01-01", "future"),
    ("--run-date", "2026-12-01", "before the approval"),
    ("--run-date", "20261206", "YYYY-MM-DD"),
])
def test_refuses_a_value_that_would_be_recorded_but_cannot_be_right(world, option, value, needle):
    bundle = world.export()
    before = world.files()
    assert_refused(world, world.handoff(bundle, option, value), before, needle)


@pytest.mark.parametrize("target,content", [
    ("published.json", "{not json"),
    ("published.json", "[]"),
    ("published.json", '{"profiles": [{}]}'),
    ("record", "{not json"),
    ("record", "[]"),
])
def test_a_malformed_data_file_is_refused_without_a_traceback(world, target, content):
    bundle = world.export()
    if target == "record":
        assert world.handoff(bundle).returncode == 0
        path = world.data("verification", SLUG, "v1.json")
    else:
        path = world.data("published.json")
    path.write_text(content, encoding="utf-8")
    before = world.files()
    result = world.handoff(bundle)
    assert_refused(world, result, before, "REFUSED")
    assert "Traceback" not in result.stderr, result.stderr


def test_a_closed_output_pipe_does_not_leave_half_a_change(world):
    bundle = world.export()
    process = subprocess.Popen(world.command(bundle), cwd=world.tmp, stdout=subprocess.PIPE,
                               stderr=subprocess.DEVNULL, env=dict(os.environ, OA_TEST_CORE=""))
    process.stdout.close()
    assert process.wait(timeout=300) == 0
    assert world.published()["profiles"][-1]["slug"] == SLUG
    assert world.data("verification", SLUG, "v1.json").is_file()
    assert (world.site / "site" / "open-architecture" / SLUG / "index.html").is_file()


def test_a_build_that_fails_after_swapping_the_pages_in_leaves_them_as_they_were(world):
    script = world.site / "scripts" / "build_oa_profile.py"
    text = script.read_bytes()
    assert text.count(b"raise SystemExit(main())") == 1
    script.write_bytes(text.replace(b"raise SystemExit(main())", b"main()\n    raise SystemExit(1)"))
    bundle = world.export()
    before = world.files()
    assert_refused(world, world.handoff(bundle), before, "build_oa_profile.py refused", "nothing changed")


@pytest.mark.skipif(getattr(os, "geteuid", lambda: 1)() == 0, reason="root can delete read-only files")
def test_says_so_when_something_cannot_be_put_back(world):
    bundle = world.export()
    folder = world.data("bundles", SLUG, "v1")
    try:
        result = world.handoff(bundle, core="hold-folder")
        output = result.stdout + result.stderr
        assert result.returncode == 1, output
        assert "NOT put back" in result.stderr and f"bundles/{SLUG}/v1" in result.stderr, output
        assert "nothing changed" not in output
    finally:
        if folder.exists():
            os.chmod(folder, 0o700)
            os.chmod(folder / "profile.json", 0o600)


def test_warns_before_a_hand_edited_page_is_lost(world):
    page = world.site / "site" / "open-architecture" / "index.html"
    page.write_bytes(page.read_bytes() + b"<!-- edited by hand -->\n")
    result = world.handoff(world.export())
    assert result.returncode == 0, result.stdout + result.stderr
    assert "WARNING" in result.stderr and "site/open-architecture/index.html" in result.stderr


def test_warns_when_published_json_changed_while_the_script_ran(world):
    bundle = world.export()
    before = world.files()
    result = world.handoff(bundle, core="edit-published")
    assert_refused(world, result, before, "stub_edit-published", "WARNING", "published.json changed")


def test_a_presentation_record_without_a_selection_note_is_still_named(world):
    bundle = world.export()
    path = world.data("presentation.json")
    presentation = json.loads(path.read_bytes())
    presentation["profiles"].append({"slug": SLUG, "snapshot_digest": snapshot_digest(bundle),
                                     "collections": ["ai-agents"]})
    path.write_text(json.dumps(presentation, indent=2) + "\n", encoding="utf-8")
    result = world.handoff(bundle)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "selection_note" in result.stdout and "collections" not in result.stdout, result.stdout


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
