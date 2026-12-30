"""Website hand-off: an exported bundle becomes a change on a branch of this repository, or nothing.

Each test copies the Open Architecture parts of the repository to a temporary
directory and runs the real hand-off script, anchor verifier and page builder
there, against a throwaway upstream repository. Core and the data engine are
throwaway clones too (CI has no Core checkout): the copied site is pinned to the
stand-in Core's commit, and its check_publishable returns no codes unless a test
asks it to.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_oa_profile as b  # noqa: E402
import handoff_oa_profile_rules as rules  # noqa: E402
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
RULE_REL = "docs/site/open-architecture-selection-rule.md"
DECISION = "dec-storage-through-adapter"  # the fixture's one documented decision
CORE_STUB = """\
import os
import stat


def check_publishable(bundle, *, source_reader, allow_synthetic):
    act = os.environ.get("OA_TEST_CORE")
    if act == "edit-published":
        published = bundle.parents[2] / "published.json"
        published.write_bytes(published.read_bytes() + b"\\n")
    if act == "edit-presentation":
        presentation = bundle.parents[2] / "presentation.json"
        presentation.write_bytes(presentation.read_bytes() + b"\\n")
    if act == "hold-folder":
        os.chmod(bundle / "profile.json", stat.S_IREAD)
        os.chmod(bundle, stat.S_IREAD | stat.S_IEXEC)
    return [f"stub_{act}"] if act else []
"""
COPIED_DIRS = ("scripts", "templates/open-architecture", "tests/open_architecture/contract",
               "data/open-architecture", "site/open-architecture")
COPIED_FILES = ("site/docs/decision-model/index.html", "site/sitemap.xml", RULE_REL)


def commit_all(repo: Path, message: str) -> str:
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", message)
    return git(repo, "rev-parse", "HEAD")


def merge_to_main(repo: Path, message: str) -> str:
    """Commit, and move the local origin/main there: merging is publishing."""
    sha = commit_all(repo, message)
    git(repo, "update-ref", "refs/remotes/origin/main", "HEAD")
    return sha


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
        merge_to_main(self.site, "base")

        self.engine = tmp / "engine-clone"
        self.engine.mkdir()
        git(self.engine, "init", "-q")
        (self.engine / "README.md").write_text("one", encoding="utf-8")
        self.engine_sha = commit_all(self.engine, "one")
        (self.engine / "README.md").write_text("two", encoding="utf-8")
        self.engine_sha_2 = commit_all(self.engine, "two")
        self.exports = 0

    def export(self, *, version: int = 1, parent: str | None = None, summary: str | None = None,
               synthetic: bool = False, slug: str = SLUG, repository: str = REPOSITORY,
               edit: Callable[[dict[str, Any]], None] | None = None) -> Path:
        """An exported bundle folder, shaped like <export>/<slug>/v<N> from the engine."""
        def read(name: str) -> dict[str, Any]:
            text = (VALID / name).read_text(encoding="utf-8")
            text = text.replace(FIXTURE_SHA, self.sha).replace(FIXTURE_PATH, self.source_path)
            return json.loads(text.replace(REPOSITORY, repository))

        profile, manifest = read("profile.json"), read("manifest.json")
        profile["limitations"].append(b.DISCLAIMER)
        if summary:
            profile["summary"] = summary
        if edit:
            edit(profile)
        profile["project_slug"] = slug
        manifest.update(synthetic=synthetic, profile_version=version, snapshot_id=f"{slug}@v{version}",
                        parent_snapshot_digest=parent, profile_slug=slug)
        manifest["profile_sha256"] = manifest["approval"]["approved_profile_sha256"] = c.profile_digest(profile)
        manifest["snapshot_digest"] = c.manifest_digest(manifest)
        self.exports += 1
        bundle = self.tmp / f"export-{self.exports}" / slug / f"v{version}"
        bundle.mkdir(parents=True)
        (bundle / "profile.json").write_bytes(c.canonical_json(profile))
        (bundle / "manifest.json").write_bytes(json.dumps(manifest, indent=2).encode("utf-8"))
        self.write_record(bundle, self.record(bundle))
        return bundle

    def rule_digest(self) -> str:
        blob = subprocess.run(["git", "-C", str(self.site), "cat-file", "blob", f"HEAD:{RULE_REL}"],
                              check=True, capture_output=True).stdout
        return "sha256:" + hashlib.sha256(blob).hexdigest()

    def record(self, bundle: Path) -> dict[str, Any]:
        """The hand-off record the engine writes beside an export of a kept run."""
        return {
            "handoff_record_version": "oa-handoff-record/0.1",
            "snapshot_digest": snapshot_digest(bundle),
            "run": "kept",
            "selection_rule": {"version": "oa-selection/0.1", "sha256": self.rule_digest()},
        }

    @staticmethod
    def record_path(bundle: Path) -> Path:
        return bundle.parent / f"{bundle.name}.handoff.json"

    def write_record(self, bundle: Path, content: Any) -> Path:
        path = self.record_path(bundle)
        text = content if isinstance(content, str) else json.dumps(content, indent=2)
        path.write_text(text, encoding="utf-8")
        return path

    def chain(self, length: int) -> list[Path]:
        """Exports of versions 1 to ``length``, each naming the one before it as its parent."""
        bundles: list[Path] = []
        for version in range(1, length + 1):
            parent = snapshot_digest(bundles[-1]) if bundles else None
            bundles.append(self.export(version=version, parent=parent, summary=f"Summary number {version}."))
        return bundles

    def approval(self, exception: str, **fields: Any) -> list[str]:
        """The two arguments that hand the script an operator's approval file."""
        content = {"approval_version": "oa-handoff-approval/0.1", "exception": exception,
                   "approval_ref": "synthetic-exception-0001", "approved_by": "synthetic-approver-fixture",
                   "approval_date": "2026-12-05", "slug": SLUG}
        content.update(fields)
        content = {key: value for key, value in content.items() if value is not None}
        self.exports += 1
        path = self.tmp / f"approval-{self.exports}.json"
        path.write_text(json.dumps(content), encoding="utf-8")
        return ["--approval", str(path)]

    def command(self, bundle: Path, *extra: str, relative: bool = False, clone: Path | None = None) -> list[str]:
        def arg(path: Path) -> str:
            return path.relative_to(self.tmp).as_posix() if relative else str(path)

        return [sys.executable, str(self.site / "scripts" / "handoff_oa_profile.py"),
                "--handoff-record", arg(self.record_path(bundle)),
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


def publish(world: World, bundle: Path, *extra: str) -> None:
    """Hand off and merge: a later version builds only on what is on origin/main."""
    result = world.handoff(bundle, *extra)
    assert result.returncode == 0, result.stdout + result.stderr
    merge_to_main(world.site, f"publish {bundle.name}")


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
    merge_to_main(world.site, "version 1")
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
    merge_to_main(world.site, "version 1")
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
        merge_to_main(world.site, "version 1")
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
    merge_to_main(world.site, "version 1")
    assert world.handoff(world.export(version=2, parent=snapshot_digest(first), summary="Second.")).returncode == 0
    shutil.rmtree(world.data("bundles", SLUG, "v2"))
    world.data("verification", SLUG, "v2.json").unlink()
    other = world.export(version=2, parent="sha256:" + "0" * 64, summary="Another second.")
    before = world.files()
    assert_refused(world, world.handoff(other), before, "already lists", "discard all uncommitted changes")


def test_an_extra_file_in_a_version_folder_is_refused_before_anything_is_written(world):
    bundle = world.export()
    assert world.handoff(bundle).returncode == 0
    merge_to_main(world.site, "version 1")
    (world.data("bundles", SLUG, "v1") / "notes.txt").write_text("stray", encoding="utf-8")
    before = world.files()
    assert_refused(world, world.handoff(bundle), before, f"bundles/{SLUG}/v1/notes.txt")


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
    merge_to_main(world.site, "version 1")
    wrong = world.export(version=version, parent=parent or snapshot_digest(first), summary="Later.")
    before = world.files()
    assert_refused(world, world.handoff(wrong), before, needle)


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
    merge_to_main(world.site, "version 1")
    second = world.export(version=2, parent=snapshot_digest(first), summary="Second.")
    assert world.handoff(second).returncode == 0
    before = world.files()
    assert_refused(world, world.handoff(first), before, "older")


def test_an_anchor_failure_leaves_nothing_behind(world):
    bundle = world.export()
    git(world.clone, "remote", "set-url", "origin", "https://github.com/example/other.git")
    before = world.files()
    assert_refused(world, world.handoff(bundle), before, "clone_origin_mismatch")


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


# -- rule 30: only a kept run is handed off --------------------------------------


def test_refuses_an_export_without_a_handoff_record_option(world):
    bundle = world.export()
    command = world.command(bundle)
    at = command.index("--handoff-record")
    del command[at:at + 2]
    before = world.files()
    result = subprocess.run(command, cwd=world.tmp, env=dict(os.environ, OA_TEST_CORE=""), capture_output=True,
                            text=True, encoding="utf-8", errors="replace", check=False)
    assert_refused(world, result, before, "--handoff-record", "kept")


def test_refuses_a_handoff_record_that_is_not_there(world):
    bundle = world.export()
    world.record_path(bundle).unlink()
    before = world.files()
    assert_refused(world, world.handoff(bundle), before, "handoff.json", "cannot be read")


@pytest.mark.parametrize("run", ["rehearsal", "Kept", "", None, True, ["kept"], "missing"])
def test_refuses_anything_not_marked_as_a_kept_run(world, run):
    bundle = world.export()
    record = world.record(bundle)
    if run == "missing":
        del record["run"]
    else:
        record["run"] = run
    world.write_record(bundle, record)
    before = world.files()
    assert_refused(world, world.handoff(bundle), before, "kept")


def test_refuses_the_record_of_another_snapshot(world):
    bundle = world.export()
    other = world.export(summary="Another export.")
    world.write_record(bundle, world.record(other))
    before = world.files()
    assert_refused(world, world.handoff(bundle), before, "is for snapshot")


@pytest.mark.parametrize("content", [
    "{not json", "[]", "{}",
    '{"run": "rehearsal", "run": "kept"}',
])
def test_refuses_a_malformed_handoff_record(world, content):
    bundle = world.export()
    world.write_record(bundle, content)
    before = world.files()
    result = world.handoff(bundle)
    assert_refused(world, result, before, "hand-off record")
    assert "Traceback" not in result.stderr, result.stderr


@pytest.mark.parametrize("change", [
    {"handoff_record_version": "oa-handoff-record/0.2"},
    {"note": "extra"},
])
def test_refuses_a_handoff_record_of_another_shape(world, change):
    bundle = world.export()
    world.write_record(bundle, {**world.record(bundle), **change})
    before = world.files()
    assert_refused(world, world.handoff(bundle), before, "hand-off record")


# -- rule 26: the selection rule has not moved -----------------------------------


@pytest.mark.parametrize("selection_rule", [
    {"version": "oa-selection/0.1", "sha256": "sha256:" + "0" * 64},
    {"version": "oa-selection/0.2", "sha256": None},  # None: the true digest
    {"version": "oa-selection/0.1"},
    {"version": "oa-selection/0.1", "sha256": None, "commit": "5cec34a5"},
    "oa-selection/0.1",
])
def test_refuses_a_selection_rule_that_is_not_the_sites(world, selection_rule):
    bundle = world.export()
    if isinstance(selection_rule, dict) and "sha256" in selection_rule and selection_rule["sha256"] is None:
        selection_rule = {**selection_rule, "sha256": world.rule_digest()}
    world.write_record(bundle, {**world.record(bundle), "selection_rule": selection_rule})
    before = world.files()
    assert_refused(world, world.handoff(bundle), before, "selection rule")


def test_refuses_when_the_sites_rule_changed_after_the_attempt_started(world):
    bundle = world.export()
    rule = world.site / RULE_REL
    rule.write_bytes(rule.read_bytes() + b"\nOne more clause.\n")
    merge_to_main(world.site, "the rule changed")
    before = world.files()
    assert_refused(world, world.handoff(bundle), before, "selection rule", "changed")


def test_the_rule_compared_is_the_committed_one(world):
    """An edit in the working tree is not the site's rule; neither are a checkout's line endings."""
    bundle = world.export()
    rule = world.site / RULE_REL
    rule.write_bytes(rule.read_bytes().replace(b"\n", b"\r\n") + b"an uncommitted line\r\n")
    result = world.handoff(bundle)
    assert result.returncode == 0, result.stdout + result.stderr


def test_refuses_when_the_rule_is_not_committed(world):
    bundle = world.export()
    git(world.site, "rm", "-q", "--cached", RULE_REL)
    git(world.site, "commit", "-q", "-m", "no rule")
    before = world.files()
    assert_refused(world, world.handoff(bundle), before, "selection rule", "committed")


def test_refuses_when_the_sites_rule_names_no_version(world):
    rule = world.site / RULE_REL
    rule.write_bytes(rule.read_bytes().replace(b"Rule version:", b"Version:"))
    merge_to_main(world.site, "no version line")
    bundle = world.export()
    before = world.files()
    assert_refused(world, world.handoff(bundle), before, "names no selection rule version")


# -- rule 29: a first listing above version 1 ------------------------------------


def earlier(*bundles: Path) -> list[str]:
    return [arg for bundle in bundles for arg in ("--earlier-manifest", str(bundle / "manifest.json"))]


def altered_manifest(world: World, bundle: Path, *, redigest: bool = True, **changes: Any) -> list[str]:
    """--earlier-manifest for a copy of ``bundle``'s manifest with ``changes``."""
    manifest = json.loads((bundle / "manifest.json").read_bytes())
    manifest.update(changes)
    if redigest:
        manifest["snapshot_digest"] = c.manifest_digest(manifest)
    world.exports += 1
    path = world.tmp / f"altered-{world.exports}.json"
    path.write_text(json.dumps(manifest), encoding="utf-8")
    return ["--earlier-manifest", str(path)]


def test_refuses_a_first_listing_above_version_1_without_the_earlier_manifests(world):
    bundles = world.chain(3)
    before = world.files()
    assert_refused(world, world.handoff(bundles[2]), before, "version 1", "--earlier-manifest")
    assert_refused(world, world.handoff(bundles[2], *earlier(bundles[1])), before, "version 1")
    assert_refused(world, world.handoff(bundles[2], *earlier(bundles[0])), before, "version 2")


def test_a_first_listing_above_version_1_is_accepted_over_a_verified_chain(world):
    bundles = world.chain(3)
    result = world.handoff(bundles[2], *earlier(bundles[1], bundles[0]))
    assert result.returncode == 0, result.stdout + result.stderr
    assert world.published()["profiles"][-1]["snapshot_id"] == f"{SLUG}@v3"
    assert [p.name for p in world.data("bundles", SLUG).iterdir()] == ["v3"]
    # The same command again is the same listing: accepted, nothing changes.
    first = world.files()
    again = world.handoff(bundles[2], *earlier(bundles[1], bundles[0]))
    assert again.returncode == 0, again.stdout + again.stderr
    assert world.files() == first


# Each needle is that check's own wording, so that no other refusal can stand in for it.
@pytest.mark.parametrize("broken,needle", [
    ("first-link", "parent_snapshot_digest of version 2"),
    ("last-link", f"parent_snapshot_digest of {SLUG}@v3"),
    ("edited", "snapshot_digest is not the digest"),
    ("other-project", "not an earlier version"),
    ("not-approved", "approval does not name"),
    ("synthetic", "is a synthetic manifest"),
    ("not-a-manifest", "is not a sealed manifest"),
    ("twice", "more than once"),
    ("too-new", "not an earlier version"),
    ("misnamed", "snapshot_id does not match"),
])
def test_refuses_a_first_listing_whose_earlier_versions_do_not_verify(world, broken, needle):
    v1, v2, v3 = world.chain(3)
    good1, good2 = earlier(v1), earlier(v2)
    if broken == "first-link":
        good2 = altered_manifest(world, v2, parent_snapshot_digest="sha256:" + "0" * 64)
    elif broken == "last-link":  # a sound v2 that is not the one v3 was cut from
        good2 = altered_manifest(world, v2, exclusions=["something else"])
    elif broken == "edited":
        good2 = altered_manifest(world, v2, redigest=False, exclusions=["edited after sealing"])
    elif broken == "other-project":
        good2 = altered_manifest(world, v2, profile_slug="other-example", snapshot_id="other-example@v2")
    elif broken == "not-approved":
        good2 = altered_manifest(world, v2, profile_sha256="sha256:" + "2" * 64)
    elif broken == "synthetic":
        good2 = altered_manifest(world, v2, synthetic=True)
    elif broken == "not-a-manifest":
        good2 = altered_manifest(world, v2, schema_version="oa-snapshot-manifest/9")
    elif broken == "twice":
        good2 = good2 + earlier(v2)
    elif broken == "too-new":
        good2 = good2 + earlier(v3)
    elif broken == "misnamed":
        good2 = altered_manifest(world, v2, snapshot_id=f"{SLUG}@v9")
    before = world.files()
    assert_refused(world, world.handoff(v3, *good1, *good2), before, needle)


# -- rule 33: version 3 over a version 2 that was never published ----------------


def published_v1_then_v3(world: World) -> tuple[Path, Path, Path]:
    v1, v2, v3 = world.chain(3)
    result = world.handoff(v1)
    assert result.returncode == 0, result.stdout + result.stderr
    merge_to_main(world.site, "version 1")
    return v1, v2, v3


def parent_approval(world: World, *bundles: Path, **fields: Any) -> list[str]:
    fields.setdefault("snapshot_digests", [snapshot_digest(x) for x in bundles])
    return world.approval("unpublished_parent", **fields)


def test_version_3_keeps_an_unpublished_version_2_as_parent_when_approved(world):
    v1, v2, v3 = published_v1_then_v3(world)
    args = [*earlier(v2), *parent_approval(world, v1, v2, v3)]
    result = world.handoff(v3, *args)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "synthetic-exception-0001" in result.stdout
    assert world.published()["profiles"][-1]["snapshot_id"] == f"{SLUG}@v3"
    # Nothing of version 2's content is committed or rendered.
    assert sorted(p.name for p in world.data("bundles", SLUG).iterdir()) == ["v1", "v3"]
    assert sorted(p.name for p in world.data("verification", SLUG).iterdir()) == ["v1.json", "v3.json"]
    published = {rel: data for rel, data in world.files().items() if rel.startswith(("data/", "site/")) and data}
    assert any(b"Summary number 3." in data for data in published.values())
    for rel, data in published.items():
        assert b"Summary number 2." not in data, rel
    first = world.files()
    again = world.handoff(v3, *args)
    assert again.returncode == 0, again.stdout + again.stderr
    assert world.files() == first


@pytest.mark.parametrize("missing", ["manifest", "approval"])
def test_refuses_version_3_over_version_1_without_the_manifest_or_the_approval(world, missing):
    v1, v2, v3 = published_v1_then_v3(world)
    args = parent_approval(world, v1, v2, v3) if missing == "manifest" else earlier(v2)
    before = world.files()
    needle = "--earlier-manifest" if missing == "manifest" else "--approval"
    assert_refused(world, world.handoff(v3, *args), before, "next version", needle)


@pytest.mark.parametrize("fields", [
    {"snapshot_digests": "v2 wrong"},
    {"snapshot_digests": "v1 left out"},
    {"snapshot_digests": "wrong order"},
    {"slug": "other-example"},
    {"approval_ref": None},
    {"approved_by": "  "},
    {"approval_date": "yesterday"},
    {"approval_version": "oa-handoff-approval/9"},
    {"exception": "anything"},
    {"extra": "field"},
])
def test_refuses_an_approval_that_does_not_name_this_chain(world, fields):
    v1, v2, v3 = published_v1_then_v3(world)
    digests = [snapshot_digest(x) for x in (v1, v2, v3)]
    wrong = {"v2 wrong": [digests[0], "sha256:" + "0" * 64, digests[2]],
             "v1 left out": digests[1:], "wrong order": [digests[1], digests[0], digests[2]]}
    fields = dict(fields)
    if fields.get("snapshot_digests") in wrong:
        fields["snapshot_digests"] = wrong[fields["snapshot_digests"]]
    fields.setdefault("snapshot_digests", digests)
    exception = fields.pop("exception", "unpublished_parent")
    before = world.files()
    result = world.handoff(v3, *earlier(v2), *world.approval(exception, **fields))
    assert_refused(world, result, before, "approval")


@pytest.mark.parametrize("broken", ["v3 skips v2", "v2 not from v1", "edited folder", "committed other folder",
                                    "folder of another version", "v1 contradicts the site"])
def test_refuses_an_approved_version_3_whose_chain_does_not_hold(world, broken):
    v1, v2, v3 = published_v1_then_v3(world)
    manifest_args = earlier(v2)
    if broken == "v3 skips v2":
        v3 = world.export(version=3, parent=snapshot_digest(v1), summary="Summary number 3.")
        needle = f"parent_snapshot_digest of {SLUG}@v3"
    elif broken == "v2 not from v1":
        v2 = world.export(version=2, parent="sha256:" + "0" * 64, summary="Summary number 2.")
        v3 = world.export(version=3, parent=snapshot_digest(v2), summary="Summary number 3.")
        manifest_args = earlier(v2)
        needle = "parent_snapshot_digest of version 2"
    elif broken == "folder of another version":
        shutil.copy2(v2 / "manifest.json", world.data("bundles", SLUG, "v1", "manifest.json"))
        merge_to_main(world.site, "another version's manifest in the v1 folder")
        needle = f"version 1 is {SLUG}@v2"
    elif broken == "v1 contradicts the site":
        manifest_args = [*altered_manifest(world, v1, exclusions=["something else"]), *manifest_args]
        needle = "differs from the one on the site"
    else:
        other = world.export(summary="Not the listed version 1.")
        for name in ("profile.json", "manifest.json"):
            shutil.copy2(other / name, world.data("bundles", SLUG, "v1", name))
        needle = "differs from origin/main"
        if broken == "committed other folder":
            merge_to_main(world.site, "another manifest in the v1 folder")
            needle = "is not the published"
    before = world.files()
    result = world.handoff(v3, *manifest_args, *parent_approval(world, v1, v2, v3))
    assert_refused(world, result, before, needle)


def test_refuses_two_unpublished_versions_in_a_row(world):
    v1, v2, v3, v4 = world.chain(4)
    assert world.handoff(v1).returncode == 0
    merge_to_main(world.site, "version 1")
    before = world.files()
    result = world.handoff(v4, *earlier(v2, v3), *parent_approval(world, v1, v2, v3, v4))
    assert_refused(world, result, before, "next version")


def test_an_approval_for_another_export_is_refused_even_when_none_is_needed(world):
    v1, v2 = world.chain(2)
    before = world.files()
    assert_refused(world, world.handoff(v1, *parent_approval(world, v2)), before, "approval")


# -- rule 31: one source repository, one name ------------------------------------


OTHER = "other-example"


def sharing_approval(world: World, bundle: Path, **fields: Any) -> list[str]:
    values: dict[str, Any] = {"slug": OTHER, "snapshot_digest": snapshot_digest(bundle),
                              "repository": REPOSITORY, "other_slugs": [SLUG]}
    values.update(fields)
    return world.approval("shared_source_repository", **values)


MIXED = "Example/Synthetic-Architecture"


@pytest.mark.parametrize("listed,repository", [
    (REPOSITORY, REPOSITORY), (REPOSITORY, MIXED), (MIXED, REPOSITORY),
    (REPOSITORY, f"{REPOSITORY}.git"), (REPOSITORY, f"{REPOSITORY}.GIT"), (REPOSITORY, f"{REPOSITORY}.git.git"),
    (f"{REPOSITORY}.git", REPOSITORY),
])
def test_refuses_a_source_repository_already_listed_under_another_name(world, listed, repository):
    first = world.export(repository=listed)
    if listed.endswith(".git"):  # the verifier takes this origin for the suffixed name
        git(world.clone, "remote", "set-url", "origin", f"https://github.com/{REPOSITORY}.git/")
    command = [f"{listed}={world.clone}" if arg.startswith(f"{REPOSITORY}=") else arg for arg in world.command(first)]
    listing = subprocess.run(command, cwd=world.tmp, env=dict(os.environ, OA_TEST_CORE=""), capture_output=True,
                             text=True, encoding="utf-8", errors="replace", check=False)
    assert listing.returncode == 0, listing.stdout + listing.stderr
    merge_to_main(world.site, "first listing")
    second = world.export(slug=OTHER, repository=repository)
    before = world.files()
    assert_refused(world, world.handoff(second), before, "already listed", SLUG)


def test_a_shared_source_repository_is_accepted_with_an_approved_exception(world):
    publish(world, world.export())
    second = world.export(slug=OTHER)
    result = world.handoff(second, *sharing_approval(world, second))
    assert result.returncode == 0, result.stdout + result.stderr
    assert "synthetic-exception-0001" in result.stdout
    assert [e["slug"] for e in world.published()["profiles"][-2:]] == [SLUG, OTHER]


@pytest.mark.parametrize("fields", [
    {"slug": SLUG},
    {"snapshot_digest": "sha256:" + "0" * 64},
    {"repository": "example/another"},
    {"other_slugs": ["adrkit"]},
    {"other_slugs": [SLUG, "adrkit"]},
    {"other_slugs": SLUG},
])
def test_refuses_an_exception_that_does_not_name_what_is_shared(world, fields):
    publish(world, world.export())
    second = world.export(slug=OTHER)
    before = world.files()
    assert_refused(world, world.handoff(second, *sharing_approval(world, second, **fields)), before, "approval")


def test_refuses_when_a_listed_projects_repositories_cannot_be_read(world):
    bundle = world.export()
    world.data("bundles", "adrkit", "v1", "manifest.json").write_text("{not json", encoding="utf-8")
    merge_to_main(world.site, "an unreadable manifest on main")
    before = world.files()
    result = world.handoff(bundle)
    assert_refused(world, result, before, "adrkit", "cannot be read")
    assert "Traceback" not in result.stderr, result.stderr


# -- rule 32: the editorial files are drafted, never the interpretation ----------


def presentation_records(world: World) -> dict[str, dict[str, Any]]:
    return {r["slug"]: r for r in json.loads(world.data("presentation.json").read_bytes())["profiles"]}


def write_presentation_record(world: World, digest: str, **fields: Any) -> None:
    path = world.data("presentation.json")
    data = json.loads(path.read_bytes())
    data["profiles"] = [r for r in data["profiles"] if r["slug"] != SLUG]
    data["profiles"].append({"slug": SLUG, "snapshot_digest": digest, **fields})
    path.write_bytes((json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))


def test_a_new_project_gets_an_empty_presentation_record(world):
    bundle = world.export()
    others = presentation_records(world)
    result = world.handoff(bundle)
    assert result.returncode == 0, result.stdout + result.stderr
    records = presentation_records(world)
    assert records.pop(SLUG) == {"slug": SLUG, "snapshot_digest": snapshot_digest(bundle)}
    assert records == others


def test_a_new_version_gets_an_empty_record_and_the_dropped_fields_are_named(world):
    first, second = world.chain(2)
    assert world.handoff(first).returncode == 0
    write_presentation_record(world, snapshot_digest(first), collections=["ai-agents"],
                              standfirst="Written for version 1.", inventory={"clause": "a", "caption": "b"})
    merge_to_main(world.site, "version 1")
    others = presentation_records(world)
    del others[SLUG]
    result = world.handoff(second)
    assert result.returncode == 0, result.stdout + result.stderr
    records = presentation_records(world)
    assert records.pop(SLUG) == {"slug": SLUG, "snapshot_digest": snapshot_digest(second)}
    assert records == others
    for text in ("dropped", "collections", "standfirst", "inventory"):
        assert text in result.stdout, result.stdout


def test_a_record_already_written_for_the_new_snapshot_is_left_alone(world):
    first, second = world.chain(2)
    assert world.handoff(first).returncode == 0
    merge_to_main(world.site, "version 1")
    write_presentation_record(world, snapshot_digest(second), standfirst="Written for version 2.")
    written = world.data("presentation.json").read_bytes()
    result = world.handoff(second)
    assert result.returncode == 0, result.stdout + result.stderr
    assert world.data("presentation.json").read_bytes() == written


def test_a_record_of_an_unknown_snapshot_is_not_overwritten(world):
    first, second = world.chain(2)
    assert world.handoff(first).returncode == 0
    merge_to_main(world.site, "version 1")
    write_presentation_record(world, "sha256:" + "0" * 64, standfirst="Somebody's draft.")
    before = world.files()
    assert_refused(world, world.handoff(second), before, "presentation_invalid")


def place_adr_decision(world: World, decision: str) -> None:
    path = world.data("adr-examples.json")
    examples = json.loads(path.read_bytes())
    examples["projects"][SLUG] = {"sections": "Status, decision", "status": "A Status section"}
    examples["groups"].append({"id": "handoff-test", "heading": "Test", "items": [[SLUG, decision]]})
    path.write_bytes(rules.dump_adr_examples(examples))


def become_inferred(profile: dict[str, Any]) -> None:
    profile["decisions"][0]["interpretation"] = "inferred"


def renamed(profile: dict[str, Any]) -> None:
    profile["decisions"][0]["id"] = "dec-another-name"


def test_a_new_version_drops_the_adr_placements_it_no_longer_supports(tmp_path):
    world = World(tmp_path, source_path=FIXTURE_PATH)
    path = world.data("adr-examples.json")
    original = path.read_bytes()
    first = world.export()
    place_adr_decision(world, DECISION)
    assert world.handoff(first).returncode == 0
    merge_to_main(world.site, "version 1")

    second = world.export(version=2, parent=snapshot_digest(first), summary="Second.", edit=become_inferred)
    result = world.handoff(second)
    assert result.returncode == 0, result.stdout + result.stderr
    after = json.loads(path.read_bytes())
    assert [g["id"] for g in after["groups"]] == [g["id"] for g in json.loads(original)["groups"]]
    assert DECISION in result.stdout and "handoff-test" in result.stdout, result.stdout
    assert "groups empty, so they were removed: handoff-test" in result.stdout, result.stdout
    # Only the placements change: the other projects' text is byte for byte as it was.
    assert after["groups"] == json.loads(original)["groups"]


def test_a_new_version_keeps_placements_that_still_hold_and_says_to_check_them(tmp_path):
    world = World(tmp_path, source_path=FIXTURE_PATH)
    first = world.export()
    place_adr_decision(world, DECISION)
    assert world.handoff(first).returncode == 0
    merge_to_main(world.site, "version 1")
    placed = world.data("adr-examples.json").read_bytes()
    result = world.handoff(world.export(version=2, parent=snapshot_digest(first), summary="Second."))
    assert result.returncode == 0, result.stdout + result.stderr
    assert world.data("adr-examples.json").read_bytes() == placed
    assert "adr-examples.json" in result.stdout and DECISION in result.stdout, result.stdout


def test_a_newly_eligible_decision_is_left_for_the_writer_and_nothing_changes(tmp_path):
    world = World(tmp_path, source_path=FIXTURE_PATH)
    first = world.export()
    place_adr_decision(world, DECISION)
    assert world.handoff(first).returncode == 0
    merge_to_main(world.site, "version 1")
    second = world.export(version=2, parent=snapshot_digest(first), summary="Second.", edit=renamed)
    before = world.files()
    assert_refused(world, world.handoff(second), before, "adr_examples_invalid", "dec-another-name")


def test_a_failed_new_version_puts_the_drafted_editorial_files_back(tmp_path):
    world = World(tmp_path, source_path=FIXTURE_PATH)
    first = world.export()
    place_adr_decision(world, DECISION)
    assert world.handoff(first).returncode == 0
    merge_to_main(world.site, "version 1")
    second = world.export(version=2, parent=snapshot_digest(first), summary="Second.", edit=become_inferred)
    before = world.files()
    result = world.handoff(second, "--meta-description", "x" * (b.META_DESCRIPTION_MAX + 1))
    assert_refused(world, result, before, "allowlist_invalid")


@pytest.mark.parametrize("name,dump", [
    ("adr-examples.json", rules.dump_adr_examples),
    ("presentation.json", rules.dump_presentation),
])
def test_the_drafting_keeps_the_layout_of_the_real_editorial_files(name, dump):
    raw = (REPO / "data" / "open-architecture" / name).read_bytes()
    assert dump(json.loads(raw)) == raw.replace(b"\r\n", b"\n")


def test_a_malformed_adr_placement_is_refused_without_a_traceback(tmp_path):
    world = World(tmp_path, source_path=FIXTURE_PATH)
    first = world.export()
    place_adr_decision(world, DECISION)
    assert world.handoff(first).returncode == 0
    merge_to_main(world.site, "version 1")
    path = world.data("adr-examples.json")
    path.write_bytes(path.read_bytes().replace(f'"{DECISION}"]'.encode(), f'["{DECISION}"]]'.encode()))
    before = world.files()
    result = world.handoff(world.export(version=2, parent=snapshot_digest(first), summary="Second."))
    assert_refused(world, result, before, "adr_examples_invalid")
    assert "Traceback" not in result.stderr, result.stderr


def test_an_exception_covers_every_spelling_of_the_repository_it_names(world):
    publish(world, world.export())
    second = world.export(slug=OTHER, repository=f"{REPOSITORY}.git")
    suffixed = world.tmp / "clone-suffixed"  # an origin verifies one spelling only, so each name has a clone
    shutil.copytree(world.clone, suffixed)
    git(suffixed, "remote", "set-url", "origin", f"https://github.com/{REPOSITORY}.git/")
    result = world.handoff(second, "--clone", f"{REPOSITORY}.git={suffixed}", *sharing_approval(world, second))
    assert result.returncode == 0, result.stdout + result.stderr


# -- what is already published is read from the commit and the version folders ----


def delist(world: World) -> None:
    """Commit the removal of the project from the list and from the presentation file."""
    for name in ("published.json", "presentation.json"):
        path = world.data(name)
        data = json.loads(path.read_bytes())
        data["profiles"] = [p for p in data["profiles"] if p["slug"] != SLUG]
        path.write_bytes((json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))
    merge_to_main(world.site, "delisted")


def test_a_delisted_project_with_version_folders_counts_as_published(world):
    v1, v2, v3 = published_v1_then_v3(world)
    delist(world)
    before = world.files()
    w1 = world.export(summary="A self-made version 1.")
    w2 = world.export(version=2, parent=snapshot_digest(w1), summary="A self-made version 2.")
    w3 = world.export(version=3, parent=snapshot_digest(w2), summary="A self-made version 3.")
    assert_refused(world, world.handoff(w3, *earlier(w1, w2)), before, "differs from the one on the site")
    assert_refused(world, world.handoff(w2), before, "parent_snapshot_digest")
    assert_refused(world, world.handoff(w1), before, "already published with a different snapshot")
    assert_refused(world, world.handoff(v3, *earlier(v2)), before, "unpublished_parent")
    result = world.handoff(v3, *earlier(v2), *parent_approval(world, v1, v2, v3))
    assert result.returncode == 0, result.stdout + result.stderr


@pytest.mark.parametrize("broken,needle", [
    ("extra folder", "version folders"),
    ("listed folder gone", "version folders"),
    ("not a chain", "parent_snapshot_digest of version 2"),
    ("unsound", "snapshot_digest is not the digest"),
    ("deleted in the checkout", "differs from origin/main"),
])
def test_refuses_version_folders_that_do_not_match_the_listing(world, broken, needle):
    v1, v2, v3 = world.chain(3)
    publish(world, v1)
    folder = world.data("bundles", SLUG, "v2")
    if broken in ("extra folder", "not a chain"):
        source = v2 if broken == "extra folder" else world.export(version=2, parent="sha256:" + "0" * 64)
        shutil.copytree(source, folder)
    elif broken == "listed folder gone":
        git(world.site, "rm", "-q", "-r", f"data/open-architecture/bundles/{SLUG}/v1")
    elif broken == "unsound":
        path = world.data("bundles", SLUG, "v1", "manifest.json")
        path.write_bytes(path.read_bytes().replace(b"Synthetic fixture text", b"Edited text"))
    if broken != "deleted in the checkout":
        merge_to_main(world.site, broken)
    else:
        shutil.rmtree(world.data("bundles", SLUG, "v1"))
    before = world.files()
    assert_refused(world, world.handoff(v3, *earlier(v2)), before, needle)


@pytest.mark.parametrize("committed_versions", [0, 1])
def test_a_later_version_is_not_built_on_an_uncommitted_listing(world, committed_versions):
    v1, v2, v3 = world.chain(3)
    assert world.handoff(v1).returncode == 0
    if committed_versions:
        merge_to_main(world.site, "version 1")
        assert world.handoff(v2).returncode == 0
        later, args = v3, [*earlier(v2), *parent_approval(world, v1, v2, v3)]
    else:
        later, args = v2, []
    before = world.files()
    assert_refused(world, world.handoff(later, *args), before, "the listing of", "not on origin/main")


def test_an_uncommitted_listing_is_refused_when_its_folder_is_gone(world):
    v1, v2, v3 = published_v1_then_v3(world)
    assert world.handoff(v2).returncode == 0
    shutil.rmtree(world.data("bundles", SLUG, "v2"))
    before = world.files()
    result = world.handoff(v3, *earlier(v2), *parent_approval(world, v1, v2, v3))
    assert_refused(world, result, before, "the listing of", "not on origin/main")


def test_an_older_version_than_an_uncommitted_listing_is_refused_as_older(world):
    v1, v2 = world.chain(2)
    publish(world, v1)
    assert world.handoff(v2).returncode == 0
    before = world.files()
    assert_refused(world, world.handoff(v1), before, "is older than the published")


def test_an_uncommitted_version_folder_left_behind_is_refused(world):
    v1, v2, v3 = published_v1_then_v3(world)
    shutil.copytree(v2, world.data("bundles", SLUG, "v2"))
    before = world.files()
    result = world.handoff(v3, *earlier(v2), *parent_approval(world, v1, v2, v3))
    assert_refused(world, result, before, f"bundles/{SLUG}/v2", "not on origin/main")


@pytest.mark.parametrize("first_listing", [True, False])
def test_an_uncommitted_version_3_is_checked_again_every_time(world, first_listing):
    v1, v2, v3 = world.chain(3)
    if first_listing:
        args = earlier(v1, v2)
    else:
        publish(world, v1)
        args = [*earlier(v2), *parent_approval(world, v1, v2, v3)]
    assert world.handoff(v3, *args).returncode == 0
    before = world.files()
    assert_refused(world, world.handoff(v3), before, "--earlier-manifest")
    again = world.handoff(v3, *args)
    assert again.returncode == 0, again.stdout + again.stderr
    assert "not needed" not in again.stderr and world.files() == before


def test_a_committed_listing_says_its_approval_was_not_checked_again(world):
    v1, v2, v3 = published_v1_then_v3(world)
    args = [*earlier(v2), *parent_approval(world, v1, v2, v3)]
    publish(world, v3, *args)
    result = world.handoff(v3, *args)
    assert result.returncode == 0, result.stdout + result.stderr
    assert "not checked again" in result.stderr and "not needed" not in result.stderr, result.stderr


# -- "nothing changed" is only said when it is true -------------------------------

# From the moment the verifier starts, one named file cannot be read or written by the script itself.
LOCKING_LAUNCHER = """\
import pathlib
import runpy
import subprocess
import sys

held = sys.argv.pop(1)
locked = []
real_run = subprocess.run


def run(command, *args, **kwargs):
    if any(str(part).endswith("verify_oa_profile_anchors.py") for part in command):
        locked.append(True)
    return real_run(command, *args, **kwargs)


def guard(real):
    def method(self, *args, **kwargs):
        if locked and self.name == held:
            raise PermissionError(13, "held by another program", str(self))
        return real(self, *args, **kwargs)
    return method


subprocess.run = run
pathlib.Path.read_bytes = guard(pathlib.Path.read_bytes)
pathlib.Path.write_bytes = guard(pathlib.Path.write_bytes)
sys.argv.pop(0)
runpy.run_path(sys.argv[0], run_name="__main__")
"""


@pytest.mark.parametrize("held,named", [
    ("presentation.json", "data/open-architecture/presentation.json"),
    ("published.json", "data/open-architecture/published.json"),
    ("index.html", "site/open-architecture"),
])
def test_a_locked_file_is_named_and_the_rest_is_put_back(world, held, named):
    launcher = world.tmp / "locking_launcher.py"
    launcher.write_text(LOCKING_LAUNCHER, encoding="utf-8")
    command = world.command(world.export())
    git(world.clone, "remote", "set-url", "origin", "https://github.com/example/other.git")
    before = world.files()
    result = subprocess.run([command[0], str(launcher), held, *command[1:]], cwd=world.tmp,
                            env=dict(os.environ, OA_TEST_CORE=""), capture_output=True, text=True,
                            encoding="utf-8", errors="replace", check=False)
    output = result.stdout + result.stderr
    assert result.returncode == 1, output
    assert "NOT put back" in result.stderr and named in result.stderr, output
    assert "nothing changed" not in output and "Traceback" not in output, output
    after = world.files()
    differing = {rel for rel in before.keys() | after.keys() if before.get(rel, b"") != after.get(rel, b"")}
    assert differing <= {named}, differing


def test_warns_when_an_editorial_file_changed_while_the_script_ran(world):
    bundle = world.export()
    before = world.files()
    result = world.handoff(bundle, core="edit-presentation")
    assert_refused(world, result, before, "stub_edit-presentation", "WARNING", "presentation.json changed")


# -- smaller points ---------------------------------------------------------------


def test_an_uncommitted_presentation_record_is_not_replaced(world):
    first, second = world.chain(2)
    publish(world, first)
    write_presentation_record(world, snapshot_digest(first), standfirst="Not committed anywhere.")
    before = world.files()
    assert_refused(world, world.handoff(second), before, "presentation.json", "commit or discard")


def test_refuses_an_approval_dated_in_the_future(world):
    v1, v2, v3 = published_v1_then_v3(world)
    before = world.files()
    result = world.handoff(v3, *earlier(v2), *parent_approval(world, v1, v2, v3, approval_date="2999-01-01"))
    assert_refused(world, result, before, "in the future")


# -- published means origin/main --------------------------------------------------


def all_three(world: World, v1: Path, v2: Path, v3: Path) -> list[str]:
    return [*earlier(v2), *parent_approval(world, v1, v2, v3)]


def refused_before_and_after_a_commit(world: World, bundle: Path, args: list[str], *expected: str) -> None:
    for committed in (False, True):
        if committed:
            commit_all(world.site, "on the branch only")
        before = world.files()
        result = world.handoff(bundle, *args)
        assert_refused(world, result, before, "not on origin/main", *expected)
        assert "commit it" not in result.stderr, result.stderr


def test_an_unmerged_version_2_blocks_version_3_before_and_after_it_is_committed(world):
    v1, v2, v3 = published_v1_then_v3(world)
    assert world.handoff(v2).returncode == 0
    refused_before_and_after_a_commit(world, v3, all_three(world, v1, v2, v3))
    before = world.files()
    assert_refused(world, world.handoff(v3), before, "not on origin/main")


def test_a_version_folder_left_in_the_branch_history_is_refused(world):
    v1, v2, v3 = published_v1_then_v3(world)
    shutil.copytree(v2, world.data("bundles", SLUG, "v2"))
    commit_all(world.site, "version 2")
    shutil.rmtree(world.data("bundles", SLUG, "v2"))
    commit_all(world.site, "version 2 taken out again")
    before = world.files()
    result = world.handoff(v3, *all_three(world, v1, v2, v3))
    assert_refused(world, result, before, f"bundles/{SLUG}/v2", "not on origin/main")


def test_another_projects_unmerged_version_folder_is_refused(world):
    assert world.handoff(world.export()).returncode == 0
    commit_all(world.site, "first project, not merged")
    second = world.export(slug=OTHER)
    before = world.files()
    result = world.handoff(second, *sharing_approval(world, second))
    assert_refused(world, result, before, f"bundles/{SLUG}/v1", "not on origin/main")


@pytest.mark.parametrize("approved", [False, True])
def test_a_branch_cut_before_version_1_reached_main_is_refused(world, approved):
    base = git(world.site, "rev-parse", "HEAD")
    v1, v2, v3 = world.chain(3)
    publish(world, v1)
    git(world.site, "checkout", "-q", "-b", "cut-early", base)
    before = world.files()
    args = all_three(world, v1, v2, v3) if approved else earlier(v1, v2)
    assert_refused(world, world.handoff(v3, *args), before, "up to date with main")


def test_refuses_without_a_local_origin_main(world):
    git(world.site, "update-ref", "-d", "refs/remotes/origin/main")
    before = world.files()
    assert_refused(world, world.handoff(world.export()), before, "no local origin/main")


def test_says_which_commit_was_taken_as_published(world):
    sha = git(world.site, "rev-parse", "refs/remotes/origin/main")
    result = world.handoff(world.export())
    assert result.returncode == 0, result.stdout + result.stderr
    assert f"origin/main at {sha[:12]}" in result.stdout, result.stdout


@pytest.mark.parametrize("committed", [True, False])
def test_refuses_a_listing_of_origin_main_that_the_branch_dropped(world, committed):
    publish(world, world.export())
    path = world.data("published.json")
    data = json.loads(path.read_bytes())
    data["profiles"] = [p for p in data["profiles"] if p["slug"] != SLUG]
    path.write_bytes((json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode("utf-8"))
    if committed:
        commit_all(world.site, "delisted, not merged")
    second = world.export(slug=OTHER)
    before = world.files()
    result = world.handoff(second, *sharing_approval(world, second))
    assert_refused(world, result, before, f"{SLUG}@v1", "origin/main")


@pytest.mark.parametrize("given", [False, True])
def test_an_unlisted_project_with_a_gap_in_its_folders_needs_the_missing_manifests(world, given):
    v1, v2, v3 = world.chain(3)
    shutil.copytree(v2, world.data("bundles", SLUG, "v2"))
    merge_to_main(world.site, "a version 2 folder, never listed")
    before = world.files()
    if given:
        result = world.handoff(v3, *earlier(v1))
        assert result.returncode == 0, result.stdout + result.stderr
    else:
        assert_refused(world, world.handoff(v3), before, "--earlier-manifest")


def test_a_renamed_project_is_still_a_second_name_for_its_repository(world):
    publish(world, world.export())
    delist(world)
    second = world.export(slug=OTHER)
    before = world.files()
    assert_refused(world, world.handoff(second), before, "shared_source_repository", SLUG)
    result = world.handoff(second, *sharing_approval(world, second))
    assert result.returncode == 0, result.stdout + result.stderr


def test_a_listing_behind_its_version_folders_says_how_to_go_on(world):
    v1, v2, v3 = world.chain(3)
    publish(world, v1)
    old = world.data("published.json").read_bytes()
    publish(world, v2)
    world.data("published.json").write_bytes(old)
    merge_to_main(world.site, "list rolled back")
    for bundle in (v3, v1):
        before = world.files()
        assert_refused(world, world.handoff(bundle), before, "version folders", "pull request to main")


@pytest.mark.parametrize("change", ["profile edited", "stray file"])
@pytest.mark.parametrize("state", ["uncommitted", "committed", "merged"])
def test_an_older_version_folder_is_compared_whole(world, change, state):
    v1, v2 = world.chain(2)
    publish(world, v1)
    folder = world.data("bundles", SLUG, "v1")
    if change == "stray file":
        (folder / "notes.txt").write_text("private", encoding="utf-8")
    else:
        path = folder / "profile.json"
        path.write_bytes(path.read_bytes().replace(b"Summary number 1.", b"Edited summary.."))
    if state == "committed":
        commit_all(world.site, "changed")
    elif state == "merged":
        merge_to_main(world.site, "changed")
    before = world.files()
    assert_refused(world, world.handoff(v2), before, f"bundles/{SLUG}/v1")


@pytest.mark.parametrize("versions", [1, 2, 3])
def test_a_published_version_over_a_missing_one_says_no_approval_is_checked(world, versions):
    v1, v2, v3 = published_v1_then_v3(world)
    bundle = v1
    if versions == 2:
        publish(world, v2)
        bundle = v2
    elif versions == 3:
        publish(world, v3, *all_three(world, v1, v2, v3))
        bundle = v3
    result = world.handoff(bundle)
    assert result.returncode == 0, result.stdout + result.stderr
    assert ("asks for no approval" in result.stderr) is (versions == 3), result.stderr


def test_a_delisting_committed_on_the_branch_is_refused_even_when_the_checkout_restores_it(world):
    publish(world, world.export())
    listed = world.data("published.json").read_bytes()
    data = json.loads(listed)
    data["profiles"] = [p for p in data["profiles"] if p["slug"] != SLUG]
    world.data("published.json").write_bytes((json.dumps(data, indent=2) + "\n").encode("utf-8"))
    commit_all(world.site, "delisted, not merged")
    world.data("published.json").write_bytes(listed)
    second = world.export(slug=OTHER)
    before = world.files()
    result = world.handoff(second, *sharing_approval(world, second))
    assert_refused(world, result, before, f"{SLUG}@v1", "origin/main")


@pytest.mark.parametrize("field", ["profile_version", "snapshot_digest"])
def test_another_projects_listing_edited_in_the_checkout_is_refused(world, field):
    v1, v2 = world.chain(2)
    publish(world, v1)
    publish(world, v2)
    path = world.data("published.json")
    data = json.loads(path.read_bytes())
    entry = next(p for p in data["profiles"] if p["slug"] == SLUG)
    entry[field] = 1 if field == "profile_version" else "sha256:" + "0" * 64
    path.write_bytes((json.dumps(data, indent=2) + "\n").encode("utf-8"))
    second = world.export(slug=OTHER)
    before = world.files()
    result = world.handoff(second, *sharing_approval(world, second))
    assert_refused(world, result, before, f"{SLUG}@v2", "origin/main")


def test_a_file_committed_into_the_published_folder_being_handed_off_is_refused(world):
    v1 = world.export()
    publish(world, v1)
    stray = world.data("bundles", SLUG, "v1", "notes.txt")
    stray.write_text("private", encoding="utf-8")
    commit_all(world.site, "a stray file")
    stray.unlink()
    before = world.files()
    assert_refused(world, world.handoff(v1), before, f"bundles/{SLUG}/v1/notes.txt", "not on origin/main")


@pytest.mark.parametrize("in_checkout", [True, False])
def test_a_folder_that_main_has_since_removed_is_refused(world, in_checkout):
    publish(world, world.export())
    path = world.data("published.json")
    data = json.loads(path.read_bytes())
    data["profiles"] = [p for p in data["profiles"] if p["slug"] != SLUG]
    path.write_bytes((json.dumps(data, indent=2) + "\n").encode("utf-8"))
    shutil.rmtree(world.data("bundles", SLUG))
    merge_to_main(world.site, "the project is withdrawn")
    git(world.site, "checkout", "-q", "-b", "stale", "HEAD~1")
    if not in_checkout:  # the branch's last commit still holds it
        shutil.rmtree(world.data("bundles", SLUG))
    second = world.export(slug=OTHER)
    before = world.files()
    result = world.handoff(second, *sharing_approval(world, second))
    assert_refused(world, result, before, f"bundles/{SLUG}/v1", "not on origin/main")


def test_a_listed_project_whose_folder_is_gone_from_main_cannot_be_compared(world):
    publish(world, world.export())
    shutil.rmtree(world.data("bundles", SLUG))
    merge_to_main(world.site, "folder gone, still listed")
    second = world.export(slug=OTHER)
    before = world.files()
    assert_refused(world, world.handoff(second), before, "cannot be read", SLUG)


def test_a_change_to_a_published_folder_that_is_only_committed_is_refused(world):
    v1, v2 = world.chain(2)
    publish(world, v1)
    path = world.data("bundles", SLUG, "v1", "profile.json")
    original = path.read_bytes()
    path.write_bytes(original + b"\n")
    commit_all(world.site, "changed, not merged")
    path.write_bytes(original)
    before = world.files()
    assert_refused(world, world.handoff(v2), before, "the branch does not have", f"bundles/{SLUG}/v1/profile.json")


def test_an_edit_to_another_projects_published_folder_is_refused(world):
    path = world.data("bundles", "adrkit", "v1", "manifest.json")
    path.write_bytes(path.read_bytes() + b"\n")
    before = world.files()
    assert_refused(world, world.handoff(world.export()), before, "bundles/adrkit/v1/manifest.json differs")
