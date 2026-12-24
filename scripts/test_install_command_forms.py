"""The version synchronizer and install-command gate must read `&quot;` quoting.

HTML pages quote the requirement as `&quot;mneme-hq==X&quot;`. Both scripts once
skipped that form, so a release bump left those pages on the old version and
`--check` still passed. The bare-name cases live in the gate's own self-test
table, because the gate scans this file too.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_install_command  # noqa: E402
import sync_core_version  # noqa: E402

STALE = (
    "<code>pipx install &quot;mneme-hq==0.5.1&quot;</code>\n"
    "<code>pipx install &quot;mneme-hq[mcp]==0.5.1&quot;</code>\n"
    "<code>pip install &quot;mneme-hq&quot;</code>\n"
)
CURRENT = (
    "<code>pipx install &quot;mneme-hq==0.6.0&quot;</code>\n"
    "<code>pipx install &quot;mneme-hq[mcp]==0.6.0&quot;</code>\n"
    "<code>pip install &quot;mneme-hq>=0.6.0&quot;</code>\n"
)


def test_synchronizer_rewrites_quot_entity_commands():
    assert sync_core_version.replace_requirements(STALE, "0.6.0") == CURRENT


def test_synchronizer_check_reports_stale_quot_entity_commands(tmp_path, monkeypatch):
    page = tmp_path / "index.html"
    page.write_text(STALE, encoding="utf-8")
    monkeypatch.setattr(sync_core_version, "ROOT", tmp_path)
    monkeypatch.setattr(sync_core_version, "target_files", lambda: [page])
    assert len(sync_core_version.findings("0.6.0")) == 3

    page.write_text(CURRENT, encoding="utf-8")
    assert sync_core_version.findings("0.6.0") == []


def test_synchronizer_self_test_passes():
    assert sync_core_version.self_test() == 0


def test_install_command_gate_self_test_passes():
    assert check_install_command.self_test() == 0


def test_current_release_label_syncs_on_listed_pages_only(tmp_path, monkeypatch):
    label = "<div>Available today, current release mneme-hq {}. Since 0.5.0.</div>\n"
    roadmap = tmp_path / "site" / "roadmap" / "index.html"
    insight = tmp_path / "site" / "insights" / "dated" / "index.html"
    for page in (roadmap, insight):
        page.parent.mkdir(parents=True)
        page.write_bytes(label.format("0.5.1").encode())
    monkeypatch.setattr(sync_core_version, "ROOT", tmp_path)
    monkeypatch.setattr(sync_core_version, "MANIFEST_PATH", tmp_path / "core_version.json")
    assert len(sync_core_version.current_release_findings("0.6.0")) == 1

    sync_core_version.synchronize("0.6.0")
    assert roadmap.read_bytes().decode() == label.format("0.6.0")
    assert insight.read_bytes().decode() == label.format("0.5.1")
    assert sync_core_version.current_release_findings("0.6.0") == []


def test_missing_current_release_label_is_reported(tmp_path, monkeypatch):
    monkeypatch.setattr(sync_core_version, "ROOT", tmp_path)
    assert len(sync_core_version.current_release_findings("0.6.0")) == 1
