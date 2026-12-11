"""The OA author helper: skeleton, evidence span and draft check for hand-written bundles."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import oa_author as a  # noqa: E402
import oa_profile_contract as c  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
OA = REPO / "tests" / "open_architecture"
VALID = OA / "contract" / "valid"
SOURCE = OA / "contract" / "source"
SHA = "0a5f1c7e0a5f1c7e0a5f1c7e0a5f1c7e0a5f1c7e"
UPSTREAM = "example/synthetic-architecture"
ADR = "docs/adr/0001-example.md"
PUBLISHED_BUNDLE = REPO / "data" / "open-architecture" / "bundles" / "adrkit" / "v1"


def new_args(out: Path, **over: str) -> list[str]:
    values = {"--slug": "demo-project", "--name": "Demo Project", "--repo": UPSTREAM, "--commit": SHA,
              "--license": "MIT", "--date": "2026-12-11"}
    values.update(over)
    return ["new", "--out", str(out)] + [x for kv in values.items() for x in kv]


def run(argv: list[str], capsys) -> tuple[int, str, str]:
    code = a.main(argv)
    captured = capsys.readouterr()
    return code, captured.out, captured.err


def test_new_writes_exactly_the_two_bundle_files_as_lf_json(tmp_path, capsys):
    out = tmp_path / "bundle"
    code, _, _ = run(new_args(out), capsys)
    assert code == 0
    assert sorted(p.name for p in out.iterdir()) == ["manifest.json", "profile.json"]
    for p in out.iterdir():
        raw = p.read_bytes()
        assert b"\r" not in raw and raw.endswith(b"\n")
        c.load_json_strict(raw)
    profile = c.load_json_file(out / "profile.json")
    manifest = c.load_json_file(out / "manifest.json")
    assert c.profile_schema_errors(profile) == [] and c.manifest_schema_errors(manifest) == []
    assert manifest["snapshot_id"] == "demo-project@v1" and manifest["synthetic"] is False


def test_new_refuses_a_non_empty_folder_and_bad_values_and_writes_nothing(tmp_path, capsys):
    busy = tmp_path / "busy"
    busy.mkdir()
    (busy / "keep.txt").write_text("x")
    assert run(new_args(busy), capsys)[0] == 1
    assert [p.name for p in busy.iterdir()] == ["keep.txt"]
    for bad in ({"--slug": "Not A Slug"}, {"--commit": "abc"}, {"--date": "tomorrow"}, {"--repo": "no-slash"}):
        out = tmp_path / f"bad-{len(bad)}-{next(iter(bad.values()))[:3]}"
        code, _, err = run(new_args(out, **bad), capsys)
        assert code == 1 and err and not out.exists(), bad


def test_a_fresh_skeleton_is_a_valid_draft_but_fails_the_real_gate(tmp_path, capsys):
    out = tmp_path / "bundle"
    run(new_args(out), capsys)
    code, stdout, _ = run(["check", str(out), "--draft"], capsys)
    assert code == 0, stdout
    assert "0 blocking" in stdout and "todo: profile.json summary" in stdout
    assert "pending: profile_digest_mismatch" in stdout and "pending: snapshot_digest_mismatch" in stdout
    code, stdout, _ = run(["check", str(out)], capsys)
    assert code == 1
    assert "reason: profile_digest_mismatch" in stdout and "reason: todo_placeholder: profile.json summary" in stdout


def test_a_structural_mistake_is_blocking_even_in_draft_mode(tmp_path, capsys):
    out = tmp_path / "bundle"
    run(new_args(out), capsys)
    profile = c.load_json_file(out / "profile.json")
    profile["decisions"][0]["evidence_ids"] = ["ev-nowhere"]
    (out / "profile.json").write_bytes(a.dump(profile))
    code, stdout, _ = run(["check", str(out), "--draft"], capsys)
    assert code == 1
    assert "reason: dangling_evidence_ref" in stdout and "reason: orphan_evidence" in stdout


def test_evidence_prints_the_span_hash_the_gate_expects(capsys):
    code, stdout, _ = run(["evidence", "--source-root", str(SOURCE), "--repo", UPSTREAM, "--commit", SHA,
                           "--path", ADR, "--start", "1", "--end", "11", "--id", "ev-adr-storage-adapter"], capsys)
    assert code == 0
    printed = json.loads(stdout)
    fixture = next(e for e in c.load_json_file(VALID / "profile.json")["evidence"]
                   if e["id"] == "ev-adr-storage-adapter")
    assert printed == fixture


@pytest.mark.parametrize("path,start,end", [("docs/adr/missing.md", "1", "2"), (ADR, "1", "9999"), (ADR, "0", "1")])
def test_evidence_fails_on_a_missing_file_or_a_bad_span(path, start, end, capsys):
    code, stdout, err = run(["evidence", "--source-root", str(SOURCE), "--repo", UPSTREAM, "--commit", SHA,
                             "--path", path, "--start", start, "--end", end], capsys)
    assert code == 1 and stdout == "" and "anchor_" in err


def test_a_skeleton_filled_in_and_sealed_passes_the_real_gate(tmp_path, capsys):
    out = tmp_path / "bundle"
    run(new_args(out), capsys)
    _, evidence_json, _ = run(["evidence", "--source-root", str(SOURCE), "--repo", UPSTREAM, "--commit", SHA,
                               "--path", ADR, "--start", "1", "--end", "11", "--id", "ev-todo-first-evidence"],
                              capsys)
    profile = c.load_json_file(out / "profile.json")
    manifest = c.load_json_file(out / "manifest.json")
    profile["evidence"] = [json.loads(evidence_json)]
    profile["summary"] = "A profile written from the skeleton."
    profile["decisions"][0].update(title="Store through the adapter", statement="Records go through one adapter.")
    manifest["exclusions"] = ["Nothing else was read."]
    manifest["license_attribution"] = {"basis": "MIT upstream.", "attribution_text": "Synthetic example."}
    manifest["approval"].update(approval_ref="ref-1", approved_by="owner")
    # Sealing is the data engine's and the owner's step; the test does it the way the gate expects.
    digest = c.profile_digest(profile)
    manifest["profile_sha256"] = manifest["approval"]["approved_profile_sha256"] = digest
    manifest["snapshot_digest"] = c.manifest_digest(manifest)
    (out / "profile.json").write_bytes(a.dump(profile))
    (out / "manifest.json").write_bytes(a.dump(manifest))
    code, stdout, _ = run(["check", str(out), "--source-root", str(SOURCE)], capsys)
    assert (code, a.todo_paths(profile), a.todo_paths(manifest)) == (0, [], []), stdout
    assert "gate passed" in stdout


def test_check_without_a_source_root_reports_anchors_as_pending_for_a_real_bundle(capsys):
    code, stdout, _ = run(["check", str(PUBLISHED_BUNDLE)], capsys)
    assert code == 1 and "reason: anchor_verification_unavailable" in stdout
    code, stdout, _ = run(["check", str(PUBLISHED_BUNDLE), "--draft"], capsys)
    assert code == 0 and "0 blocking" in stdout and "0 todo" in stdout


def test_todo_paths_finds_nested_markers_and_ignores_other_values():
    doc = {"a": "fine", "b": ["x", {"c": "TODO: y"}], "d": 3, "e": None, "f": "TODO"}
    assert a.todo_paths(doc) == ["b[1].c", "f"]


def test_check_never_reads_a_copy_of_the_synthetic_fixture_as_publishable(capsys):
    code, stdout, _ = run(["check", str(VALID), "--source-root", str(SOURCE)], capsys)
    assert code == 1 and "reason: synthetic_bundle" in stdout
    code, stdout, _ = run(["check", str(VALID), "--source-root", str(SOURCE), "--draft"], capsys)
    assert code == 0, stdout


def test_hints_cover_only_known_codes():
    known = {code for code in a.HINTS}
    text = (REPO / "docs" / "site" / "open-architecture-generator.md").read_text(encoding="utf-8")
    for code in known:
        assert f"`{code}`" in text, f"{code} is not a documented reason code"
