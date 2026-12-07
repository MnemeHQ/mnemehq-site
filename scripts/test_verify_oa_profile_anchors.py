"""The publication-time git-object reader reads exact blob bytes at a pin and fails closed."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import oa_profile_contract as c  # noqa: E402
import verify_oa_profile_anchors as v  # noqa: E402

CRLF_BLOB = b"# Title\r\nline two\nline three"


def _git(repo: Path, *args: str) -> str:
    out = subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "core.autocrlf=false",
         "-C", str(repo), *args],
        check=True, capture_output=True,
    )
    return out.stdout.decode().strip()


@pytest.fixture()
def clone(tmp_path: Path) -> tuple[Path, str, str]:
    repo = tmp_path / "upstream"
    repo.mkdir()
    _git(repo, "init", "-q")
    (repo / "docs").mkdir()
    (repo / "docs" / "adr 1.md").write_bytes(CRLF_BLOB)
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "first")
    first = _git(repo, "rev-parse", "HEAD")
    (repo / "docs" / "adr 1.md").write_bytes(b"changed later\n")
    _git(repo, "commit", "-q", "-am", "second")
    second = _git(repo, "rev-parse", "HEAD")
    return repo, first, second


def test_reads_exact_bytes_at_the_pinned_commit(clone):
    repo, first, second = clone
    read = v.git_object_source_reader({"example/upstream": repo})
    assert read("example/upstream", first, "docs/adr 1.md") == CRLF_BLOB
    assert read("example/upstream", second, "docs/adr 1.md") == b"changed later\n"


def test_span_hash_uses_raw_bytes(clone):
    repo, first, _ = clone
    raw = v.git_object_source_reader({"example/upstream": repo})("example/upstream", first, "docs/adr 1.md")
    evidence = {"id": "ev", "start_line": 1, "end_line": 2,
                "content_sha256": c.sha256_digest(b"# Title\r\nline two\n")}
    c.verify_anchor(evidence, raw)


@pytest.mark.parametrize("repository,commit,path", [
    ("example/other", None, "docs/adr 1.md"),
    ("example/upstream", "f" * 40, "docs/adr 1.md"),
    ("example/upstream", None, "docs/missing.md"),
    ("example/upstream", None, "../escape.md"),
    ("example/upstream", "HEAD", "docs/adr 1.md"),
])
def test_fails_closed(clone, repository, commit, path):
    repo, first, _ = clone
    read = v.git_object_source_reader({"example/upstream": repo})
    with pytest.raises(c.PublicationContractError) as exc:
        read(repository, commit or first, path)
    assert exc.value.reasons == ("anchor_source_unreadable",)


def test_clone_argument_parsing():
    assert v._parse_clone("owner/repo=C:/x") == ("owner/repo", Path("C:/x"))
    for bad in ("owner/repo", "not a repo=x", "owner/repo="):
        with pytest.raises(Exception):
            v._parse_clone(bad)
