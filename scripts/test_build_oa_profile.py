"""The OA profile builder must fail closed, escape everything and keep fixtures out of site/."""
from __future__ import annotations

import copy
import json
import re
import shutil
import sys
from pathlib import Path
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_oa_profile as b  # noqa: E402
import oa_profile_contract as c  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
OA = REPO / "tests" / "open_architecture"
VALID = OA / "contract" / "valid"
SOURCE = OA / "contract" / "source"
EXPECTED = OA / "expected"
GOLDEN = EXPECTED / "synthetic-example" / "index.html"
PUBLISHED = REPO / "data" / "open-architecture" / "published.json"
SHA = "0a5f1c7e0a5f1c7e0a5f1c7e0a5f1c7e0a5f1c7e"
REPO_NAME = "example/synthetic-architecture"

P0 = json.loads((VALID / "profile.json").read_bytes())
M0 = json.loads((VALID / "manifest.json").read_bytes())

INJECTIONS = (
    "</script><img src=x onerror=alert(1)>",
    '"><svg onload=1>',
    "' onmouseover='",
    "&amp;",
)


# -- helpers -------------------------------------------------------------------


def seal(p: dict[str, Any], m: dict[str, Any]) -> None:
    digest = c.profile_digest(p)
    m["profile_sha256"] = digest
    m["approval"]["approved_profile_sha256"] = digest
    m["snapshot_digest"] = c.manifest_digest(m)


def make_bundle(root: Path, name: str = "bundle", p_fn=None, m_fn=None, reseal: bool = True) -> Path:
    p, m = copy.deepcopy(P0), copy.deepcopy(M0)
    if p_fn:
        p_fn(p)
    if m_fn:
        m_fn(m)
    if reseal:
        seal(p, m)
    d = root / name
    d.mkdir(parents=True)
    (d / "profile.json").write_bytes(json.dumps(p, indent=2).encode("utf-8"))
    (d / "manifest.json").write_bytes(json.dumps(m, indent=2).encode("utf-8"))
    return d


def run(args: list[str], capsys) -> tuple[int, list[str], str]:
    code = b.main(args)
    captured = capsys.readouterr()
    reasons = [line[len("reason: "):] for line in captured.err.splitlines() if line.startswith("reason: ")]
    return code, reasons, captured.out


def render(bundle: Path, source: Path = SOURCE) -> str:
    pages = b.render_all(b.load_bundles([str(bundle)], str(source), True))
    assert len(pages) == 1
    return next(iter(pages.values()))


def main_region(page: str) -> str:
    return page[page.index('<main id="main-content"') : page.index("</main>")]


def jsonld(page: str) -> Any:
    start = page.index('<script type="application/ld+json">') + len('<script type="application/ld+json">')
    return json.loads(page[start : page.index("</script>", start)])


# -- pass path and determinism -------------------------------------------------


def test_valid_bundle_renders_the_golden_bytes(tmp_path, capsys):
    out = tmp_path / "out"
    code, reasons, _ = run(["--bundle", str(VALID), "--source-root", str(SOURCE), "--allow-synthetic",
                            "--out", str(out)], capsys)
    assert (code, reasons) == (0, [])
    assert (out / "synthetic-example" / "index.html").read_bytes() == GOLDEN.read_bytes()
    assert sorted(p.name for p in tmp_path.iterdir()) == ["out"]  # no staging left behind


def test_two_renders_are_byte_identical_and_lf_only():
    first, second = render(VALID), render(VALID)
    assert first == second
    assert first.encode("utf-8") == GOLDEN.read_bytes()
    assert b"\r" not in GOLDEN.read_bytes()


def test_check_passes_on_match_and_fails_on_one_byte(tmp_path, capsys):
    args = ["--bundle", str(VALID), "--source-root", str(SOURCE), "--allow-synthetic"]
    assert run(args + ["--check", str(EXPECTED)], capsys)[:2] == (0, [])
    copy_dir = tmp_path / "expected"
    shutil.copytree(EXPECTED, copy_dir)
    target = copy_dir / "synthetic-example" / "index.html"
    data = bytearray(target.read_bytes())
    data[-2] ^= 0x01
    target.write_bytes(bytes(data))
    assert run(args + ["--check", str(copy_dir)], capsys)[:2] == (1, ["check_mismatch"])


def test_check_flags_missing_and_unexpected_files(tmp_path, capsys):
    args = ["--bundle", str(VALID), "--source-root", str(SOURCE), "--allow-synthetic", "--check"]
    empty = tmp_path / "empty"
    empty.mkdir()
    assert run(args + [str(empty)], capsys)[:2] == (1, ["check_expected_missing"])
    extra = tmp_path / "extra"
    shutil.copytree(EXPECTED, extra)
    (extra / "stale").mkdir()
    (extra / "stale" / "index.html").write_bytes(b"x")
    assert run(args + [str(extra)], capsys)[:2] == (1, ["check_unexpected_file"])


# -- fail closed ---------------------------------------------------------------


def test_gate_failure_writes_nothing_and_reports_sorted_codes(tmp_path, capsys):
    good = make_bundle(tmp_path, "good")

    def bad_fn(p):
        p["summary"] = "ghp_leak"
        p["relationships"][0]["to"] = "cmp-missing"
    bad = make_bundle(tmp_path, "bad", p_fn=bad_fn)
    out = tmp_path / "out"
    code, reasons, _ = run(["--bundle", str(good), "--bundle", str(bad), "--source-root", str(SOURCE),
                            "--allow-synthetic", "--out", str(out)], capsys)
    assert code == 1
    assert reasons == ["unknown_relationship_component", "unsafe_string_content"]
    assert reasons == sorted(reasons)
    assert not out.exists()


def test_duplicate_slug_across_bundles(tmp_path, capsys):
    one, two = make_bundle(tmp_path, "one"), make_bundle(tmp_path, "two")
    out = tmp_path / "out"
    code, reasons, _ = run(["--bundle", str(one), "--bundle", str(two), "--source-root", str(SOURCE),
                            "--allow-synthetic", "--out", str(out)], capsys)
    assert (code, reasons) == (1, ["duplicate_slug"])
    assert not out.exists()


@pytest.mark.parametrize("out_arg", ["site/oa-test-output", "tests/../site/oa-test-output", "site", "SITE/x"])
def test_output_inside_site_tree_is_refused(capsys, monkeypatch, out_arg):
    monkeypatch.chdir(REPO)
    if out_arg == "SITE/x" and not Path("SITE").exists():
        pytest.skip("case-sensitive filesystem")
    code, reasons, _ = run(["--bundle", str(VALID), "--source-root", str(SOURCE), "--allow-synthetic",
                            "--out", out_arg], capsys)
    assert (code, reasons) == (1, ["output_inside_site_tree"])
    assert not (REPO / "site" / "oa-test-output").exists()
    assert not (REPO / "site" / "x").exists()


def _tree_snapshot(root: Path) -> dict[str, bytes]:
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()}


def test_output_inside_site_tree_absolute(capsys):
    """Ad hoc --bundle mode never writes the published section, even its exact path."""
    out = REPO / "site" / "open-architecture"
    before = _tree_snapshot(out)
    code, reasons, _ = run(["--bundle", str(VALID), "--source-root", str(SOURCE), "--allow-synthetic",
                            "--out", str(out)], capsys)
    assert (code, reasons) == (1, ["output_inside_site_tree"])
    assert _tree_snapshot(out) == before


def test_guard_and_gate_codes_are_reported_together(capsys):
    code, reasons, _ = run(["--bundle", str(VALID), "--source-root", str(SOURCE),
                            "--out", str(REPO / "site" / "x")], capsys)
    assert (code, reasons) == (1, ["output_inside_site_tree", "synthetic_bundle"])


def test_synthetic_bundle_without_flag_is_refused(tmp_path, capsys):
    out = tmp_path / "out"
    code, reasons, _ = run(["--bundle", str(VALID), "--source-root", str(SOURCE), "--out", str(out)], capsys)
    assert (code, reasons) == (1, ["synthetic_bundle"])
    assert not out.exists()


def test_missing_source_root_fails_closed(tmp_path, capsys):
    code, reasons, _ = run(["--bundle", str(VALID), "--source-root", str(tmp_path / "nope"),
                            "--allow-synthetic", "--check", str(EXPECTED)], capsys)
    assert (code, reasons) == (1, ["anchor_source_unreadable"])


def test_failed_build_leaves_existing_output_untouched(tmp_path, capsys):
    out = tmp_path / "out"
    shutil.copytree(EXPECTED, out)
    before = (out / "synthetic-example" / "index.html").read_bytes()
    bad = make_bundle(tmp_path, "bad", p_fn=lambda p: p.update(summary="<script>x"))
    code, _, _ = run(["--bundle", str(bad), "--source-root", str(SOURCE), "--allow-synthetic",
                      "--out", str(out)], capsys)
    assert code == 1
    assert (out / "synthetic-example" / "index.html").read_bytes() == before


def test_output_dir_that_is_not_generator_owned_is_refused(tmp_path, capsys):
    out = tmp_path / "out"
    out.mkdir()
    (out / "README.md").write_bytes(b"keep me")
    code, reasons, _ = run(["--bundle", str(VALID), "--source-root", str(SOURCE), "--allow-synthetic",
                            "--out", str(out)], capsys)
    assert (code, reasons) == (1, ["output_not_generator_owned"])
    assert (out / "README.md").read_bytes() == b"keep me"


def test_write_failure_leaves_no_partial_output(tmp_path, monkeypatch):
    out = tmp_path / "out"
    pages = {"a/index.html": "a\n", "b/index.html": "b\n"}
    real_open = open
    calls = {"n": 0}

    def flaky_open(path, *args, **kwargs):
        calls["n"] += 1
        if calls["n"] == 2:
            raise OSError("disk full")
        return real_open(path, *args, **kwargs)

    monkeypatch.setattr("builtins.open", flaky_open)
    with pytest.raises(OSError):
        b.write_atomic(pages, out)
    monkeypatch.undo()
    assert not out.exists()
    assert list(tmp_path.iterdir()) == []


def test_rewrite_replaces_previous_output(tmp_path):
    out = tmp_path / "out"
    b.write_atomic({"old/index.html": "old\n"}, out)
    b.write_atomic({"new/index.html": "new\n"}, out)
    assert sorted(p.name for p in out.iterdir()) == ["new"]
    assert sorted(p.name for p in tmp_path.iterdir()) == ["out"]


@pytest.mark.parametrize("argv", [
    [],
    ["--bundle", "x", "--source-root", "y"],
    ["--bundle", "x", "--source-root", "y", "--out", "a", "--check", "b"],
    ["--source-root", "y", "--out", "a"],
])
def test_usage_errors_exit_2(argv, capsys):
    with pytest.raises(SystemExit) as exc:
        b.main(argv)
    assert exc.value.code == 2
    capsys.readouterr()


# -- escaping and injection ----------------------------------------------------


def _inject(p):
    payload = " ".join(INJECTIONS)
    p["summary"] = f"Summary {payload}"
    p["decisions"][0]["statement"] = f"Statement {payload}"
    p["decisions"][0]["limitations"] = [f"Limit {payload}"]
    p["components"][0]["name"] = f"Name {payload}"
    p["limitations"][0] = f"Profile limit {payload}"
    p["project_name"] = f"Proj {INJECTIONS[1]}"


def test_injection_strings_pass_the_gate_and_render_escaped(tmp_path):
    bundle = make_bundle(tmp_path, p_fn=_inject)
    reader = c.directory_source_reader(SOURCE)
    assert c.check_publishable(bundle, source_reader=reader, allow_synthetic=True) == []
    page = render(bundle)
    chrome = b.load_chrome()
    own = page.replace(chrome["head_start"], "").replace(chrome["consent"], "").replace(chrome["tail"], "")
    own = own.replace(chrome["body_start"], "").replace(chrome["style"], "").replace(b.ANALYTICS_SCRIPT, "")
    own = own.replace(b.PROFILE_SCRIPT, "")
    # The generator's own images (hero mark, README badge) are fixed markup.
    own = own.replace(b.OA_MARK, "").replace(b.OA_BADGE_IMG, "")
    # The dashboard draws its own fraction rings as inline <svg>; injected markup never renders.
    for raw in ("<img", "<svg onload", "onerror=alert(1)>", '"><svg'):
        assert raw not in own, raw
    assert own.count("</script") == 1  # only the JSON-LD block's own closing tag
    # Outside the JSON-LD block (where a quote is inert data) no raw quote survives.
    start = own.index('<script type="application/ld+json">')
    markup = own[:start] + own[own.index("</script>", start):]
    assert "' onmouseover='" not in markup
    assert "&amp;amp;" in own
    assert "&#x27; onmouseover=&#x27;" in own
    assert "&quot;&gt;&lt;svg onload=1&gt;" in own


def test_attributes_never_contain_unescaped_quotes(tmp_path):
    page = render(make_bundle(tmp_path, p_fn=_inject))
    for tag in re.findall(r"<(?:meta|link|a|div|li)\b[^>]*>", main_region(page) + page[: page.index("</head>")]):
        for value in re.findall(r'="([^"]*)"', tag):
            assert "<" not in value and ">" not in value and "'" not in value, tag


def test_jsonld_escapes_markup_and_still_parses(tmp_path):
    page = render(make_bundle(tmp_path, p_fn=_inject))
    start = page.index('<script type="application/ld+json">')
    block = page[start : page.index("</script>", start)]
    assert "\\u003c/script\\u003e" in block
    assert "<" not in block[len('<script type="application/ld+json">'):]
    data = jsonld(page)
    assert INJECTIONS[0] in data["@graph"][0]["description"]


def test_evidence_paths_are_percent_encoded(tmp_path):
    odd_path = "docs/my adr #1 \u00e9.md"
    src = tmp_path / "source"
    shutil.copytree(SOURCE, src)
    blob = src / "example" / "synthetic-architecture" / SHA / odd_path
    blob.parent.mkdir(parents=True, exist_ok=True)
    raw = (SOURCE / "example" / "synthetic-architecture" / SHA / "docs" / "adr" / "0001-example.md").read_bytes()
    blob.write_bytes(raw)

    def fn(p):
        p["evidence"][0]["path"] = odd_path
    page = render(make_bundle(tmp_path, p_fn=fn), source=src)
    assert (f"https://github.com/{REPO_NAME}/blob/{SHA}/docs/my%20adr%20%231%20%C3%A9.md#L1-L11"
            in page)
    assert b._blob_url(REPO_NAME, SHA, "a b/c?d#e.md") == (
        f"https://github.com/{REPO_NAME}/blob/{SHA}/a%20b/c%3Fd%23e.md")


# -- rendering semantics -------------------------------------------------------


def test_nulls_render_as_unknown():
    body = main_region(GOLDEN.read_text(encoding="utf-8"))
    assert '<p class="oa-fold-unknown">Why is <span>unknown</span></p>' in body
    assert "Lifecycle: unknown" in body
    assert "Scope: Unknown" not in body and "<dt>Scope</dt>" not in body


def test_empty_arrays_omit_their_sections(tmp_path):
    def fn(p):
        p["components"], p["relationships"], p["controls"] = [], [], []
        p["evidence"] = [ev for ev in p["evidence"] if ev["id"] != "ev-adr-lint-rule"]
    body = main_region(render(make_bundle(tmp_path, p_fn=fn)))
    assert 'id="components"' not in body and 'id="controls"' not in body
    assert "Relationships" not in body
    for word in ("none", "no components", "no controls", "not found"):
        assert word not in body.lower()


def test_components_without_relationships_omit_the_relationship_list(tmp_path):
    def fn(p):
        p["relationships"] = []
    body = main_region(render(make_bundle(tmp_path, p_fn=fn)))
    assert 'id="components"' in body
    assert "Relationships" not in body


def test_required_wording_is_present():
    body = main_region(GOLDEN.read_text(encoding="utf-8"))
    assert "<h1>Synthetic Example (fixture) Architecture and Engineering Decisions</h1>" in body
    assert "Mneme HQ did this work independently. Synthetic Example (fixture) is not affiliated" in body
    assert "<dt>Independent validation</dt><dd>Deferred</dd>" in body
    assert "Observed, not enforcement proof" in body
    assert "Neither is enforcement proof." in body
    assert ">Documented</li>" in body and ">Inferred</li>" in body
    for value in ("synthetic-example@v1", M0["snapshot_digest"], "2026-12-04", "oa-mvp-method/0.1-synthetic",
                  f">{SHA[:7]}{b.NEW_TAB_NOTE}</a>", f"{REPO_NAME} at {SHA}"):
        assert value in body
    assert 'href="/open-architecture/methodology/" data-oa-event="oa_methodology_click"' in body
    assert 'href="/audit/" class="cta-btn-primary" data-cta-intent="audit"' in body
    page_review = b.e(b.page_review_url(P0, M0))
    assert (f'<a href="{page_review}" class="cta-btn-outline" rel="noopener" target="_blank"'
            f' data-oa-event="oa_maintainer_review_click">Review this page on GitHub{b.NEW_TAB_NOTE}</a>') in body
    assert (f'<a href="{b.e(b.missing_decision_url(P0))}" class="oa-act" rel="noopener" target="_blank"'
            f' data-oa-event="oa_missing_decision_click">suggest a missing decision{b.NEW_TAB_NOTE}</a>') in body
    assert b.REVIEW_EFFORT_LINE in body
    assert "Request a review or correction" not in body
    assert "<strong>Accountability:</strong> Profiles do not record who decided or owns a decision." in body
    assert "have not confirmed" not in body, "no unconfirmed-status sentence; the Maintainers row invites review"
    for item in M0["exclusions"]:
        assert b.e(item) in body


def test_candidate_control_label(tmp_path):
    body = main_region(render(make_bundle(tmp_path, p_fn=lambda p: p["controls"][0].update(status="candidate"))))
    assert "Candidate, not enforcement proof" in body


def test_consent_ref_and_approver_are_never_rendered(tmp_path):
    def fn(p):
        p["decisions"][0]["review_status"] = "maintainer_confirmed"
        p["decisions"][0]["maintainer_consent_ref"] = "consent-record-7f3a"
    page = render(make_bundle(tmp_path, p_fn=fn))
    assert "consent-record-7f3a" not in page
    assert M0["approval"]["approved_by"] not in page
    assert M0["approval"]["approval_ref"] not in page
    assert "Confirmed by a maintainer" in page


def test_no_scores_coverage_or_protected_labels():
    body = main_region(GOLDEN.read_text(encoding="utf-8")).lower()
    for word in ("coverage", "protected", "score", "% "):
        assert word not in body


# -- dashboard: exact counts, data-backed signals, decision panels ---------------


def has_stat(body: str, label: str, value: str) -> bool:
    """A Tier 1 stat: its label, then the exact value. No information bubble."""
    pattern = (f'<dt>{re.escape(label)}</dt><dd class="oa-stat-value">{re.escape(value)}</dd>')
    return re.search(pattern, body) is not None


def tier(body: str, start: str, end: str) -> str:
    return body[body.index(start):body.index(end)]


def test_tier1_stats_are_exact_counts_from_the_bundle():
    body = main_region(GOLDEN.read_text(encoding="utf-8"))
    facts = b.profile_facts(P0, M0)
    t1 = tier(body, 'id="summary"', 'id="meaning"')
    assert [l for l in re.findall(r"<dt>([^<]+)</dt>", t1)] == [
        "Decisions", "Links to source lines", "With a stated reason", "Inferred"]
    assert has_stat(t1, "Decisions", str(len(P0["decisions"])))
    assert has_stat(t1, "Links to source lines", str(facts["evidence"]))
    assert has_stat(t1, "With a stated reason", str(facts["rationale_stated"]))
    assert has_stat(t1, "Inferred", str(facts["inferred"]))
    assert t1.count('<div class="oa-stat') == 4 and "oa-stat-caption" not in t1 and "<p" not in t1
    assert "Confirmed by maintainers" not in t1 and 'class="oa-tip-btn"' not in t1, "Tier 1 must read without hovering"
    # Low-value numbers live in the Snapshot section, not in the tiers.
    assert "Licence" not in t1 and M0["snapshot_digest"] not in t1
    snapshot = body[body.index('id="snapshot"'):body.index('id="cite"')]
    assert f"<dt>Unique evidence links</dt><dd>{len(P0['evidence'])}</dd>" in snapshot
    assert "<dt>Licence</dt><dd>MIT</dd>" in snapshot
    assert "<dt>Independent validation</dt><dd>Deferred</dd>" in snapshot

def test_decision_panels_have_no_information_bubbles_and_the_labels_are_explained_once():
    body = main_region(GOLDEN.read_text(encoding="utf-8"))
    panels = tier(body, 'id="decisions"', 'id="method"')
    assert 'class="oa-tip-btn"' not in panels and 'class="oa-dec-meta"' not in panels
    assert "Documented means the project's own documents state it." in panels
    assert "unknown means we show no status" in panels
    # Every fact appears once per panel: the chips carry interpretation and lifecycle.
    assert panels.count("Lifecycle: ") == len(P0["decisions"])


def test_tier2_carries_the_basis_intent_risk_accountability_and_the_review_route():
    body = main_region(GOLDEN.read_text(encoding="utf-8"))
    t1 = tier(body, 'id="summary"', 'id="meaning"')
    assert 'class="cta-btn-primary"' not in t1 and "cta-row" not in t1, "the Audit CTA appears once, at the bottom"
    t2 = tier(body, 'id="meaning"', 'id="decisions"')
    name = P0["project_name"]
    assert b.basis_line(P0, M0) == f"Mneme HQ did this work independently. {name} is not affiliated."
    assert "have not confirmed this reading" not in t2, "the Accountability line says it once, not the Basis row"
    assert f"<dt>Basis</dt><dd>{b.e(b.basis_line(P0, M0))}</dd>" in t2
    for label, line in b.irt_points(P0, M0):
        assert f"<strong>{label}:</strong> {b.e(line)}" in t2
    assert "<dt>Version read</dt><dd>Commit <a href=" in t2 and f">{SHA[:7]}{b.NEW_TAB_NOTE}</a>" in t2
    assert f'data-oa-event="oa_maintainer_review_click">Confirm or correct this page{b.NEW_TAB_NOTE}</a>' in t2
    assert "Reviews are public." in t2
    assert "oa_audit_cta_click" not in t2 and "Architecture Audit" not in t2
    assert 'class="cta-btn-primary"' not in t2

def test_tier2_selected_findings_come_only_from_the_presentation_record():
    body = main_region(GOLDEN.read_text(encoding="utf-8"))
    assert "Selected findings" not in body
    ids = [d["id"] for d in P0["decisions"]]
    pres = {"selected_findings": ids[:2], "selection_note": "Chosen by us.", "curated_by": "test"}
    out = b.render_tier2(P0, M0, pres)
    for dec in P0["decisions"][:2]:
        assert f'<a href="#{dec["id"]}">{b.e(dec["title"])}</a>' in out
    assert "Chosen by us." in out and 'aria-label="Examples"' in out and "All 2 decisions" not in out
    assert "<dt>Examples</dt>" not in b.render_tier2(P0, M0, None)
    cov = {"coverage": {"total": 7, "cited": 2, "unit": "ADRs", "noun": "records", "basis": "7 ADRs at the pin."}}
    assert "<dt>Read from</dt><dd>2 of 7 ADRs</dd>" in b.render_tier2(P0, M0, cov)
    inv = {"inventory": {"clause": "read from 2 general documents. No ADRs", "caption": "from 2 general documents"}}
    assert "<dt>Read from</dt><dd>2 general documents</dd>" in b.render_tier2(P0, M0, inv)
    assert "<dt>Read from</dt>" not in b.render_tier2(P0, M0, None)
    prop = copy.deepcopy(P0)
    prop["decisions"][0]["lifecycle"] = "proposed"
    assert "1 is a proposal the project has not adopted." in b.render_tier2(prop, M0, None)

def test_ring_geometry_is_the_exact_fraction():
    assert 'stroke-dasharray="88.9 100"' in b._ring(8, 9)
    assert 'stroke-dasharray="100 100"' in b._ring(10, 10)
    assert 'stroke-dasharray="0 100"' in b._ring(0, 9) and "oa-ring--zero" in b._ring(0, 9)
    assert "%" not in b._ring(1, 3)


def test_our_own_reading_row_and_status_row_follow_the_data():
    out = b.render_tier2(P0, M0, None)
    assert "<dt>Inferred</dt>" in out and "Check the evidence first." in out
    assert "<dt>Status stated</dt><dd>1 of 2</dd>" in out
    p = copy.deepcopy(P0)
    for d in p["decisions"]:
        d.update(interpretation="documented", lifecycle="Accepted", rationale="Stated.")
    out = b.render_tier2(p, M0, None)
    assert "<dt>Inferred</dt>" not in out and "<dt>Status stated</dt><dd>2 of 2</dd>" in out
    for d in p["decisions"]:
        d.update(lifecycle=None)
    assert "<dt>Status stated</dt><dd>0 of 2</dd>" in b.render_tier2(p, M0, None)

def test_intent_risk_accountability_lines_come_from_bundle_counts():
    pts = dict(b.irt_points(P0, M0))
    assert list(pts) == ["Intent", "Risk", "Accountability"]
    assert pts["Intent"] == "We recorded a reason for 1 of 2 decisions."
    assert pts["Risk"] == "Profiles do not capture a decision's consequences or risks."
    assert pts["Accountability"] == "Profiles do not record who decided or owns a decision."
    p = copy.deepcopy(P0)
    for d in p["decisions"]:
        d.update(rationale="Stated.")
    p["decisions"][0]["review_status"] = "maintainer_confirmed"
    pts = dict(b.irt_points(p, M0))
    assert pts["Intent"] == "We recorded a reason for all 2 decisions."
    assert pts["Accountability"] == "Profiles do not record who decided or owns a decision.", \
        "accountability is about the decision; maintainer review is about the record and shows in the Maintainers row"
    for d in p["decisions"]:
        d.update(rationale=None)
    assert dict(b.irt_points(p, M0))["Intent"] == "We recorded no reason for any of the 2 decisions."
    for k, v in b.irt_points(p, M0) + b.irt_points(P0, M0):
        assert "none" not in v.lower() and "not yet" not in v.lower()
    out = b.render_tier2(P0, M0, None)
    assert "<dt>Governance</dt>" in out and "Intent, risk, accountability" not in out
    assert "<li><strong>Risk:</strong> Profiles do not capture" in out


def test_basis_line_follows_review_statuses(tmp_path):
    body = main_region(GOLDEN.read_text(encoding="utf-8"))
    assert "<strong>Accountability:</strong> Profiles do not record who decided or owns a decision." in body
    assert "have not confirmed" not in body, "no unconfirmed-status sentence; the Maintainers row invites review"

    def fn(p):
        p["decisions"][0]["review_status"] = "maintainer_confirmed"
        p["decisions"][0]["maintainer_consent_ref"] = "consent-record-7f3a"
    body = main_region(render(make_bundle(tmp_path, p_fn=fn)))
    assert "1 of 2 decisions confirmed or corrected by the maintainers." in body
    assert "<dt>Maintainers</dt><dd>1 of 2 decisions confirmed or corrected by the maintainers. " in body

def _hub_bundles(reviewed: int = 0, validation: str = "deferred"):
    p = copy.deepcopy(P0)
    p["independent_validation"] = validation
    for d in p["decisions"][:reviewed]:
        d["review_status"] = "maintainer_confirmed"
        d["maintainer_consent_ref"] = "consent-record-7f3a"
    return [(p, M0)]


def labels_of(out):
    return re.findall(r"<dt>([^<]+)</dt>", out)


def test_hub_first_view_is_four_plain_counts():
    out = b.render_programme_summary(_hub_bundles())
    assert "<p" not in out, "the hero lede says what OA is; limits and the review route live on other pages"
    assert labels_of(out) == ["Projects", "Decisions", "Links to source lines", "With a stated reason", "Inferred"]
    assert "oa-stat-caption" not in out, "number panels carry a label and no sub-line"
    assert "Confirmed by maintainers" not in out and "Maintain one of these projects?" not in out
    assert "cta-btn" not in out and "oa-tip-btn" not in out


def test_hub_counts_come_from_the_bundles():
    bundles = _hub_bundles()
    profile = bundles[0][0]
    out = b.render_programme_summary(bundles)
    facts = b.profile_facts(profile, M0)
    assert f'<dt>Decisions</dt><dd class="oa-stat-value">{len(profile["decisions"])}</dd>' in out
    assert f'<dt>Links to source lines</dt><dd class="oa-stat-value">{facts["evidence"]}</dd>' in out
    assert f'<dt>With a stated reason</dt><dd class="oa-stat-value">{facts["rationale_stated"]}</dd>' in out
    profile["decisions"][0]["rationale"] = None
    out = b.render_programme_summary(bundles)
    assert f'<dt>With a stated reason</dt><dd class="oa-stat-value">{b.profile_facts(profile, M0)["rationale_stated"]}</dd>' in out


def test_card_facts_are_short_report_rows():
    rows = dict(b.card_facts(P0, M0, None))
    assert rows["Decisions"] == str(len(P0["decisions"])) and "Read from" not in rows
    cov = {"coverage": {"total": 40, "cited": 8, "unit": "ADRs", "noun": "x", "basis": "x"}}
    assert dict(b.card_facts(P0, M0, cov))["Read from"] == "8 of 40 decision records"
    cov["coverage"]["unit"] = "records and principles"
    assert dict(b.card_facts(P0, M0, cov))["Read from"] == "8 of 40 records and principles"
    inv = {"inventory": {"clause": "read from 3 general documents. The project keeps no ADRs", "caption": "x"}}
    assert dict(b.card_facts(P0, M0, inv))["Read from"] == "3 general documents"


def test_decision_panels_keep_anchors_evidence_and_a_quiet_review_link():
    body = main_region(GOLDEN.read_text(encoding="utf-8"))
    evidence = {ev["id"]: ev for ev in P0["evidence"]}
    for i, dec in enumerate(P0["decisions"], start=1):
        assert f'id="{dec["id"]}"' in body and f'<a href="#{dec["id"]}">' in body
        assert f'<span class="oa-dec-num" aria-hidden="true">{i:02d}</span>' in body
        assert f'<p class="oa-stmt" id="{dec["id"]}-statement" data-oa-clamp>{b.e(dec["statement"])}</p>' in body
        first = evidence[dec["evidence_ids"][0]]
        assert b.e(c.pinned_github_url(first)) in body
        current = f'https://github.com/{REPO_NAME}/blob/HEAD/{first["path"]}'
        assert (f'<p class="oa-fold-latest"><a href="{current}" rel="nofollow noopener" target="_blank"'
                f' data-oa-event="oa_source_click">Check it still holds at the latest version{b.NEW_TAB_NOTE}</a></p>') in body
        review = (
            "https://github.com/MnemeHQ/open-architecture/issues/new?template=decision-review.yml"
            f"&amp;title=Review%3A%20synthetic-example%20{dec['id']}&amp;profile=synthetic-example"
            f"&amp;snapshot=synthetic-example%40v1&amp;decision={dec['id']}"
        )
        assert (f'<a href="{review}" class="oa-review-link" rel="noopener" target="_blank"'
                f' data-oa-event="oa_maintainer_review_click">Review this decision{b.NEW_TAB_NOTE}</a>') in body
    assert ">or email</a>" not in body, "the email fallback is page-level, not repeated on every panel"
    assert body.count(f'href="mailto:{b.REVIEW_EMAIL}?subject=') == 1
    assert "Ask the maintainers to confirm" not in body
    assert '<details class="oa-fold"><summary>Why</summary>' in body
    assert '<summary>Limits <span class="oa-count">1</span></summary>' in body
    assert ">Documented</li>" in body and ">Inferred</li>" in body
    assert "Lifecycle: Accepted" in body and "Lifecycle: unknown" in body


def test_page_order_is_tier1_tier2_decisions_then_the_folded_method():
    body = main_region(GOLDEN.read_text(encoding="utf-8"))
    order = ['id="summary"', 'id="meaning"', 'id="decisions"', 'id="readme-badge"', 'id="method"',
             'id="about-this-profile"', 'id="limitations"', 'id="source"', 'id="snapshot"', 'id="cite"',
             'id="related"', 'id="review"']
    positions = [body.index(marker) for marker in order]
    assert positions == sorted(positions)
    for gone in ('id="at-a-glance"', 'id="review-status"', 'id="signals"', 'id="next-steps"'):
        assert gone not in body
    assert b.e(b.glance_text(P0, M0)) in body
    assert 'id="readme-badge"' not in body[body.index('id="method"'):body.index('id="related"')], \
        "the badge sits above the fold, not inside it"
    method = body[body.index('id="method"'):body.index('id="related"')]
    assert method.startswith('id="method"') and "<summary>Method, limits and citation</summary>" in method
    assert '<details class="oa-fold oa-method" id="method" open' not in body, "the fold starts closed"
    assert body.count("Read this first") == 0


def _no_scope(p):
    for d in p["decisions"]:
        d["scope"] = None


def _one_scope(text):
    def fn(p):
        _no_scope(p)
        p["decisions"][0]["scope"] = text
    return fn


def test_scope_chip_is_absent_when_no_decision_has_a_scope(tmp_path):
    body = main_region(render(make_bundle(tmp_path, p_fn=_no_scope)))
    assert "Applies to" not in body and "Scope: " not in body and "not recorded" not in body


def test_no_scope_page_matches_the_golden_without_its_scope_marks(tmp_path):
    """With no scope anywhere the page is the golden with only the scope chips and legend taken out
    (and the digests of the changed bundle), so profiles without scope render as they did."""
    bundle = make_bundle(tmp_path, p_fn=_no_scope)
    page = render(bundle)
    m = json.loads((bundle / "manifest.json").read_bytes())
    expected = GOLDEN.read_text(encoding="utf-8")
    for d in P0["decisions"]:
        label = d["scope"] if d["scope"] is not None else b.SCOPE_ABSENT
        modifier = "" if d["scope"] is not None else " oa-chip--quiet"
        chip = f'<li class="oa-chip{modifier}">{b.e(f"{b.SCOPE_LABEL}: {label}")}</li>'
        assert expected.count(chip) == 1
        expected = expected.replace(chip, "")
    assert expected.count(f" {b.SCOPE_LEGEND}") == 1
    expected = expected.replace(f" {b.SCOPE_LEGEND}", "")
    for key in ("profile_sha256", "snapshot_digest"):
        expected = expected.replace(M0[key], m[key])
        expected = expected.replace(M0[key][:12], m[key][:12])
    assert page == expected


def test_one_scope_shows_it_and_marks_the_others_not_recorded(tmp_path):
    body = main_region(render(make_bundle(tmp_path, p_fn=_one_scope("public API only"))))
    first, rest = P0["decisions"][0]["id"], [d["id"] for d in P0["decisions"][1:]]
    assert rest

    def panel(dec_id):
        start = body.index(f'<article class="oa-dec')
        start = body.index(f'id="{dec_id}"', start)
        return body[start : body.index("</article>", start)]
    assert '<li class="oa-chip">Applies to: public API only</li>' in panel(first)
    assert "not recorded" not in panel(first)
    for dec_id in rest:
        assert '<li class="oa-chip oa-chip--quiet">Applies to: not recorded</li>' in panel(dec_id)
    assert body.count("Applies to: not recorded") == len(rest)
    chips = "".join(re.findall(r'<ul class="oa-chips" aria-label="Decision facts">.*?</ul>', body))
    assert "Scope: " not in body and "not stated" not in chips.lower() and "none" not in chips.lower()


def test_scope_legend_appears_only_when_a_scope_is_recorded(tmp_path):
    sentence = ("Applies to is where the project says the decision holds, quoted or closely paraphrased from"
                " the cited lines; it is not something Mneme enforces.")
    assert b.SCOPE_LEGEND == sentence and len(sentence.split()) < 30
    without = main_region(render(make_bundle(tmp_path, "a", p_fn=_no_scope)))
    with_scope = main_region(render(make_bundle(tmp_path, "b", p_fn=_one_scope("web layer"))))
    assert sentence not in without
    assert with_scope.count(sentence) == 1
    head = with_scope[with_scope.index('id="decisions-heading"') : with_scope.index("</p>", with_scope.index('id="decisions-heading"'))]
    assert head.endswith(f"unknown means we show no status. {sentence}")


def test_scope_text_is_escaped(tmp_path):
    for payload in INJECTIONS:
        body = main_region(render(make_bundle(tmp_path, f"s{INJECTIONS.index(payload)}", p_fn=_one_scope(payload))))
        assert f"Applies to: {b.e(payload)}</li>" in body
        assert f"Applies to: {payload}</li>" not in body


def test_golden_shows_the_known_scope_under_its_new_label():
    known = [d["scope"] for d in P0["decisions"] if d["scope"] is not None]
    body = main_region(GOLDEN.read_text(encoding="utf-8"))
    assert known and f"Applies to: {b.e(known[0])}" in body
    assert "Scope: " not in body


def test_profile_pages_load_the_section_stylesheet_and_script():
    page = GOLDEN.read_text(encoding="utf-8")
    assert b.STYLESHEET_LINK in page and b.PROFILE_SCRIPT in page
    for asset in (b.STYLESHEET_PATH, "/assets/js/oa-profile-v3.js"):
        assert (REPO / "site" / asset.lstrip("/")).is_file()



def test_profile_pages_carry_the_oa_mark_and_a_readme_badge():
    page = GOLDEN.read_text(encoding="utf-8")
    assert b.OA_MARK in page and b.OA_BADGE_IMG in page
    for asset in (b.OA_SYMBOL_PATH, b.OA_BADGE_PATH):
        assert (REPO / "site" / asset.lstrip("/")).is_file()
    # The Markdown links the hosted badge to this exact profile, with no tracking parameters.
    url = "https://synthetic.invalid/open-architecture/synthetic-example/"
    md = f"[![Open Architecture: View profile](https://mnemehq.com{b.OA_BADGE_PATH})]({url})"
    assert b.badge_markdown(url) == md and b.e(md) in page
    assert "utm_" not in md
    for word in ("Certified", "Approved", "Verified"):
        assert word not in page.split('id="readme-badge"')[1].split("</section>")[0]

# -- synthetic boundary --------------------------------------------------------


def test_synthetic_output_is_noindex_on_an_invalid_base():
    page = GOLDEN.read_text(encoding="utf-8")
    assert '<meta name="robots" content="noindex, nofollow" />' in page
    assert '<link rel="canonical" href="https://synthetic.invalid/open-architecture/synthetic-example/" />' in page
    assert 'content="https://synthetic.invalid/open-architecture/synthetic-example/"' in page
    assert "mnemehq.com/open-architecture" not in page
    graph = jsonld(page)["@graph"]
    urls = [graph[0]["url"], graph[0]["@id"]] + [item["item"] for item in graph[1]["itemListElement"]]
    assert all(u.startswith("https://synthetic.invalid/") for u in urls)
    assert '"index, follow"' not in page


def test_non_synthetic_base_url_is_production_only_when_synthetic_is_false():
    assert b.page_base_url({"synthetic": False}) == "https://mnemehq.com"
    assert b.page_base_url({"synthetic": True}) == "https://synthetic.invalid"
    assert b.page_base_url({}) == "https://synthetic.invalid"


def test_no_fixture_reaches_the_site_tree():
    for path in (REPO / "site").rglob("*"):
        if path.suffix.lower() not in {".html", ".xml", ".txt", ".json", ".yaml", ".js"} or not path.is_file():
            continue
        text = path.read_bytes()
        assert b"synthetic-example" not in text, path
        assert b"synthetic.invalid" not in text, path
    sitemap = (REPO / "site" / "sitemap.xml").read_text(encoding="utf-8")
    listed = sorted(re.findall(r"<loc>https://mnemehq\.com/open-architecture/([^<]*)</loc>", sitemap))
    slugs = [entry["slug"] + "/" for entry in json.loads(PUBLISHED.read_bytes())["profiles"]]
    assert listed == sorted(["", "methodology/", "adr-examples/"] + slugs)


# -- chrome --------------------------------------------------------------------


def test_chrome_markers_exist_in_the_source_page():
    text = b.CHROME_PAGE.read_text(encoding="utf-8")
    for marker in b.CHROME_MARKERS:
        assert marker in text, marker


def test_chrome_parts_refuses_a_page_without_markers():
    with pytest.raises(b.BuildError) as exc:
        b.chrome_parts("<html><head></head><body></body></html>")
    assert exc.value.reasons == ("chrome_marker_missing",)


def test_rendered_page_carries_the_shared_nav_and_footer():
    page = GOLDEN.read_text(encoding="utf-8")
    source = b.CHROME_PAGE.read_text(encoding="utf-8")
    nav = source[source.index('<nav class="site-nav">') : source.index("</nav>", source.index('<nav class="site-nav">'))]
    footer = source[source.index("<footer") : source.index("</footer>")]
    assert nav in page
    assert footer in page


# -- GitHub review links -----------------------------------------------------------


def test_review_urls_are_exact_and_percent_encoded():
    form = "https://github.com/MnemeHQ/open-architecture/issues/new?template="
    assert b.decision_review_url(P0, M0, "dec-x") == (
        f"{form}decision-review.yml&title=Review%3A%20synthetic-example%20dec-x"
        "&profile=synthetic-example&snapshot=synthetic-example%40v1&decision=dec-x"
    )
    assert b.page_review_url(P0, M0) == (
        f"{form}decision-review.yml&profile=synthetic-example&snapshot=synthetic-example%40v1"
    )
    assert b.missing_decision_url(P0) == f"{form}missing-decision.yml&profile=synthetic-example"
    # Reserved characters in any field never leak into the query unencoded.
    odd = b.decision_review_url({"project_slug": "a b"}, {"snapshot_id": "a&b@v1"}, "dec/1?#=")
    assert odd.endswith("&title=Review%3A%20a%20b%20dec%2F1%3F%23%3D&profile=a%20b"
                        "&snapshot=a%26b%40v1&decision=dec%2F1%3F%23%3D")


def test_every_review_route_offers_github_not_only_mailto():
    page = GOLDEN.read_text(encoding="utf-8")
    body = main_region(page)
    review_links = re.findall(r'<a href="([^"]+)"[^>]*data-oa-event="oa_maintainer_review_click"', body)
    github = [u for u in review_links if u.startswith(b.REVIEW_REPO_URL)]
    mailto = [u for u in review_links if u.startswith("mailto:")]
    assert set(review_links) == set(github) | set(mailto)
    # One GitHub button per decision, plus the page-level links; email is always the fallback.
    assert body.count(f'>Review this decision{b.NEW_TAB_NOTE}</a>') == len(P0["decisions"])
    # Tier 2 and the end block each carry a page-level GitHub route, never mailto alone.
    assert len(github) == len(P0["decisions"]) + 2
    for start, end in (('id="meaning"', 'id="decisions"'), ('id="review"', "</aside>")):
        region = body[body.index(start):body.index(end, body.index(start))]
        assert b.REVIEW_REPO_URL in region, start
    for tag in re.findall(r'<a [^>]*href="https://github\.com/MnemeHQ/open-architecture[^>]*>', body):
        assert 'rel="noopener" target="_blank"' in tag
        assert 'data-oa-event="oa_maintainer_review_click"' in tag or 'data-oa-event="oa_missing_decision_click"' in tag
    assert body.count('data-oa-event="oa_missing_decision_click"') == 1
    assert "Reviews are public." in body


def test_source_kind_reads_the_path_and_nothing_else():
    cases = {
        "docs/adr/0001-record-architecture-decisions-in-git.md": "adr",
        "docs/architecture-decisions/adr010-luxon-date-library.md": "adr",
        "docs/adr/xxx-first-class-store.md": "adr",
        "docs/development/design-principles.md": "principles",
        "README.md": "readme",
        "CONTRIBUTING.md": "guide",
        "RUNTIME_GUIDE.md": "guide",
        "docs/notes.md": "document",
    }
    for path, kind in cases.items():
        assert b.source_kind(path) == kind, path
    assert b.source_label(["README.md", "RUNTIME_GUIDE.md", "CONTRIBUTING.md"]) == "README + guide"
    assert b.source_label(["docs/adr/0001-a.md", "docs/adr/0004-b.md"]) == "ADR"
    assert b.source_label(["docs/notes.md", "README.md"]) == "README + document"


def test_decision_panels_show_the_source_chip_between_interpretation_and_lifecycle():
    body = main_region(GOLDEN.read_text(encoding="utf-8"))
    chips = re.findall(r'<ul class="oa-chips" aria-label="Decision facts">(.*?)</ul>', body)
    assert chips and all(c_.count("Source: ") == 1 for c_ in chips)
    for c_ in chips:
        assert c_.index("Source: ") < c_.index("Lifecycle: ")
    assert b.SOURCE_LEGEND in body


def test_decisions_are_ordered_by_source_not_by_id():
    p = {
        "evidence": [
            {"id": "e1", "path": "docs/adr/0010-b.md"}, {"id": "e2", "path": "docs/adr/0002-a.md"},
            {"id": "e3", "path": "README.md"}, {"id": "e4", "path": "docs/design-principles.md"},
            {"id": "e5", "path": "docs/adr/0009-z.md"}, {"id": "e6", "path": "CONTRIBUTING.md"},
        ],
        "decisions": [
            {"id": "dec-a", "evidence_ids": ["e3"]},            # README
            {"id": "dec-b", "evidence_ids": ["e1"]},            # ADR 0010
            {"id": "dec-c", "evidence_ids": ["e2", "e1"]},      # ADR 0002 first, then 0010
            {"id": "dec-d", "evidence_ids": ["e4"]},            # design principles
            {"id": "dec-e", "evidence_ids": ["e5"]},            # ADR 0009
            {"id": "dec-f", "evidence_ids": ["e6"]},            # guide
        ],
    }
    before = [d["id"] for d in p["decisions"]]
    got = [d["id"] for d in b.ordered_decisions(p)]
    # ADRs by number (0002 < 0009 < 0010: natural, not text, order), then principles, README, guide.
    assert got == ["dec-c", "dec-e", "dec-b", "dec-d", "dec-a", "dec-f"]
    assert [d["id"] for d in p["decisions"]] == before, "presentation order never edits the bundle"
    p["decisions"].append({"id": "dec-0", "evidence_ids": ["e2"]})
    assert [d["id"] for d in b.ordered_decisions(p)][:2] == ["dec-0", "dec-c"], "ties break on the decision id"


def test_the_page_lists_decisions_in_the_same_order_as_the_jump_list(tmp_path):
    body = main_region(render(make_bundle(tmp_path)))
    toc = re.findall(r'<li><a href="#(dec-[^"]+)">', body[body.index('class="oa-toc"'):body.index("</details>", body.index('class="oa-toc"'))])
    panels = re.findall(r'<article class="oa-dec[^"]*" id="(dec-[^"]+)"', body)
    assert toc and toc == panels == [d["id"] for d in b.ordered_decisions(P0)]


# -- the profile section table ---------------------------------------------------


def _table_ctx(p=None, m=None):
    return b.section_context(p or P0, m or M0, siblings=[("/open-architecture/x/", "X")], presentation=None)


def test_section_table_entries_are_well_formed_and_unique():
    entries = list(b.iter_sections())
    ids = [s.id for s in entries]
    assert len(ids) == len(set(ids)), "section ids are unique"
    anchors = [s.anchor for s in entries if s.anchor]
    assert len(anchors) == len(set(anchors)), "DOM anchors are unique"
    for s in entries:
        assert (s.render is None) != (not s.children), f"{s.id}: a leaf renders, a container has children"
        if s.render is None:
            assert s.opening and s.closing, f"{s.id}: a container opens and closes its markup"
        else:
            assert not (s.opening or s.closing), f"{s.id}: a leaf carries no wrapper markup"


def test_every_section_in_the_table_renders_its_anchor_in_table_order():
    ctx = _table_ctx()
    page = b.render_sections(b.PROFILE_SECTIONS, ctx)
    cursor = -1
    for s in b.iter_sections():
        if not s.anchor or not s.applies(ctx):
            continue
        marker = f'id="{s.anchor}"'
        assert page.count(marker) == 1, f"{s.id}: {marker} appears once"
        at = page.index(marker)
        assert at > cursor, f"{s.id} is out of table order"
        cursor = at
    assert page == b.render_body(P0, M0, [("/open-architecture/x/", "X")], None)


def test_a_section_that_does_not_apply_renders_nothing():
    def fn(p):
        p["components"], p["relationships"], p["controls"] = [], [], []
        p["evidence"] = [ev for ev in p["evidence"] if ev["id"] != "ev-adr-lint-rule"]
    p = copy.deepcopy(P0)
    fn(p)
    ctx = _table_ctx(p)
    page = b.render_sections(b.PROFILE_SECTIONS, ctx)
    skipped = [s for s in b.iter_sections() if s.anchor and not s.applies(ctx)]
    assert {s.id for s in skipped} == {"components", "controls", "explainer"}
    for s in skipped:
        assert f'id="{s.anchor}"' not in page
    for s in b.iter_sections():
        if s.anchor and s.applies(ctx):
            assert f'id="{s.anchor}"' in page


def _without(sections, drop):
    out = []
    for s in sections:
        if s.id == drop:
            continue
        out.append(b.Section(s.id, s.render, s.applies, s.anchor, s.opening, s.closing, _without(s.children, drop)))
    return tuple(out)


def test_removing_or_reordering_a_table_entry_changes_only_that_section():
    ctx = _table_ctx()
    full = b.render_sections(b.PROFILE_SECTIONS, ctx)
    trimmed = b.render_sections(_without(b.PROFILE_SECTIONS, "badge"), ctx)
    assert trimmed == full.replace(b.render_badge(ctx.url), "")
    assert 'id="readme-badge"' in full and 'id="readme-badge"' not in trimmed

    (page,) = b.PROFILE_SECTIONS
    (breadcrumb, hero, wrap) = page.children
    swapped = b.Section(page.id, None, page.applies, page.anchor, page.opening, page.closing,
                        (hero, breadcrumb, wrap))
    reordered = b.render_sections((swapped,), ctx)
    assert sorted(reordered.split("\n")) == sorted(full.split("\n")), "the same lines, in a new order"
    assert reordered.index('<section class="hero">') < reordered.index('class="breadcrumb-nav"')


def test_table_containers_balance_their_markup():
    page = b.render_sections(b.PROFILE_SECTIONS, _table_ctx())
    for tag in ("div", "section", "details", "aside", "nav", "article"):
        assert page.count(f"<{tag}") == page.count(f"</{tag}>"), tag


# -- profile partials ------------------------------------------------------------

PARTIAL_DIR = REPO / "templates" / "open-architecture" / "profile"


def _partial_names_used() -> set[str]:
    source = (REPO / "scripts" / "build_oa_profile.py").read_text(encoding="utf-8")
    return set(re.findall(r'render_partial\(\s*"([a-z0-9-]+)"', source))


def test_every_partial_is_used_and_every_used_partial_exists():
    on_disk = {p.stem for p in PARTIAL_DIR.glob("*.html")}
    assert on_disk and on_disk == _partial_names_used()


def test_partials_are_lf_only_end_with_a_newline_and_have_well_formed_slots():
    for path in PARTIAL_DIR.glob("*.html"):
        raw = path.read_bytes()
        assert b"\r" not in raw and raw.endswith(b"\n"), path.name
        text = raw.decode("utf-8")
        assert text.count("{{") == text.count("}}") == len(b._SLOT_RE.findall(text)), f"{path.name}: stray braces"


def test_partial_slots_escape_values_unless_raw(monkeypatch, tmp_path):
    (tmp_path / "t.html").write_text("<p>{{a}}</p><i>{{b}}</i>\n", encoding="utf-8", newline="\n")
    monkeypatch.setattr(b, "PARTIAL_DIR", tmp_path)
    assert b.render_partial("t", a='<b>"x" & \'y\'</b>', b=b.Raw("<u>ok</u>")) == (
        "<p>&lt;b&gt;&quot;x&quot; &amp; &#x27;y&#x27;&lt;/b&gt;</p><i><u>ok</u></i>\n")


def test_a_value_that_looks_like_a_slot_is_not_expanded(monkeypatch, tmp_path):
    (tmp_path / "t.html").write_text("{{a}}|{{b}}\n", encoding="utf-8", newline="\n")
    monkeypatch.setattr(b, "PARTIAL_DIR", tmp_path)
    assert b.render_partial("t", a="{{b}}", b="x") == "{{b}}|x\n"


def test_partial_slots_and_values_must_match(monkeypatch, tmp_path):
    (tmp_path / "t.html").write_text("{{a}}\n", encoding="utf-8", newline="\n")
    monkeypatch.setattr(b, "PARTIAL_DIR", tmp_path)
    for values in ({}, {"a": "1", "b": "2"}, {"b": "2"}):
        with pytest.raises(b.BuildError) as exc:
            b.render_partial("t", **values)
        assert exc.value.reasons == ("template_invalid",)


def test_missing_or_crlf_partials_fail_closed(monkeypatch, tmp_path):
    (tmp_path / "crlf.html").write_bytes(b"{{a}}\r\n")
    monkeypatch.setattr(b, "PARTIAL_DIR", tmp_path)
    with pytest.raises(b.BuildError) as exc:
        b.render_partial("nope")
    assert exc.value.reasons == ("template_unavailable",)
    with pytest.raises(b.BuildError) as exc:
        b.render_partial("crlf", a="x")
    assert exc.value.reasons == ("template_invalid",)


def test_injected_text_in_a_partial_slot_stays_escaped_on_the_page(tmp_path):
    def fn(p):
        p["limitations"] = ["{{name}} </script><img src=x onerror=alert(1)>"]
    body = main_region(render(make_bundle(tmp_path, p_fn=fn)))
    assert "<img src=x" not in body
    assert "{{name}} &lt;/script&gt;&lt;img src=x onerror=alert(1)&gt;" in body


# -- renderer per schema version ---------------------------------------------------

# One golden fixture per registered schema_version: the bundle that declares it, its offline source tree and
# the directory holding its expected page. A second version adds its own entry and its own expected directory.
GOLDEN_FIXTURES = {
    "oa-profile/0.1": {"bundle": VALID, "source": SOURCE, "expected": EXPECTED},
}


def test_every_registered_schema_version_has_a_golden_fixture_that_renders_byte_identical():
    assert set(b.PROFILE_RENDERERS) == set(GOLDEN_FIXTURES), "a registered version needs a golden fixture"
    for version, fixture in GOLDEN_FIXTURES.items():
        profile = json.loads((fixture["bundle"] / "profile.json").read_bytes())
        assert profile["schema_version"] == version
        pages = b.render_all(b.load_bundles([str(fixture["bundle"])], str(fixture["source"]), True))
        assert {name: page.encode("utf-8") for name, page in pages.items()} == {
            path.relative_to(fixture["expected"]).as_posix(): path.read_bytes()
            for path in sorted(fixture["expected"].rglob("*")) if path.is_file()
        }, version


def test_every_version_the_gate_accepts_has_a_renderer_and_no_other():
    assert set(b.PROFILE_RENDERERS) == set(b.contract.CONTRACTS)


def test_the_declared_schema_version_picks_the_renderer():
    assert b.profile_renderer(P0) is b.render_page_v0
    assert P0["schema_version"] == "oa-profile/0.1"


@pytest.mark.parametrize("version", ["oa-profile/0.2", "", None, 0, ["oa-profile/0.1"], {}])
def test_an_unregistered_schema_version_fails_closed(version):
    p = copy.deepcopy(P0)
    p["schema_version"] = version
    with pytest.raises(b.BuildError) as exc:
        b.render_all([(p, M0)])
    assert exc.value.reasons == ("schema_version_unsupported",)


def test_two_schema_versions_render_side_by_side(monkeypatch):
    calls: list[str] = []

    def render_v_next(profile, manifest, chrome, meta_description, siblings, presentation):
        calls.append(profile["project_slug"])
        return "<!doctype html><title>next</title>\n"

    monkeypatch.setitem(b.PROFILE_RENDERERS, "oa-profile/0.2", render_v_next)
    older, newer = copy.deepcopy(P0), copy.deepcopy(P0)
    newer["schema_version"], newer["project_slug"] = "oa-profile/0.2", "next-project"
    pages = b.render_all([(older, M0), (newer, M0)])
    assert pages["next-project/index.html"] == "<!doctype html><title>next</title>\n"
    assert 'id="decisions"' in pages["synthetic-example/index.html"], "the older profile still renders under v0"
    assert calls == ["next-project"]


# -- ADR examples page -----------------------------------------------------------


def _published_bundles():
    return [(p, m) for p, m, _ in b.load_published(PUBLISHED, root=REPO)]


def _examples():
    return json.loads(b.ADR_EXAMPLES_PATH.read_bytes())


def test_adr_examples_place_every_eligible_decision_once():
    bundles = _published_bundles()
    groups = b.resolve_adr_examples(_examples(), bundles)
    placed = [(ex.profile["project_slug"], ex.decision["id"]) for _, exs in groups for ex in exs]
    eligible = {
        (p["project_slug"], d["id"])
        for p, _ in bundles
        for d in p["decisions"]
        if b.adr_example_eligible(d, {ev["id"]: ev for ev in p["evidence"]})
    }
    assert len(placed) == len(set(placed))
    assert set(placed) == eligible


def test_adr_examples_only_cite_adr_files_and_documented_decisions():
    for _, exs in b.resolve_adr_examples(_examples(), _published_bundles()):
        for ex in exs:
            assert ex.decision["interpretation"] == "documented"
            assert all(b.source_kind(ex.evidence[i]["path"]) == "adr" for i in ex.decision["evidence_ids"])


@pytest.mark.parametrize("mutate, needle", [
    (lambda d: d["groups"][0]["items"].pop(), "eligible but not placed"),
    (lambda d: d["groups"][0]["items"].append(list(d["groups"][1]["items"][0])), "placed more than once"),
    (lambda d: d["groups"][0]["items"].append(["adrkit", "dec-git-authoritative-stores-derived"]), "inferred"),
    (lambda d: d["groups"][0]["items"].append(["counterfact", "dec-keep-running-when-broken"]), "other than an ADR"),
    (lambda d: d["groups"][0]["items"].append(["nope", "dec-x"]), "not a published profile"),
    (lambda d: d["groups"][0]["items"].append(["adrkit", "dec-missing"]), "not in the bundle"),
    (lambda d: d["groups"][1].update(id=d["groups"][0]["id"]), "repeated"),
    (lambda d: d.update(examples_version="x"), "examples_version"),
])
def test_adr_examples_fail_closed(mutate, needle):
    data = _examples()
    mutate(data)
    with pytest.raises(b.BuildError) as exc:
        b.resolve_adr_examples(data, _published_bundles())
    assert exc.value.reasons == ("adr_examples_invalid",)
    assert needle in " ".join(exc.value.details)


def test_adr_examples_page_renders_titles_and_pinned_links_from_the_bundles():
    loaded = b.load_published(PUBLISHED, root=REPO)
    pages = b.render_published(loaded)
    page = pages["adr-examples/index.html"]
    for p, _, _ in loaded:
        ev = {x["id"]: x for x in p["evidence"]}
        for d in p["decisions"]:
            if b.adr_example_eligible(d, ev):
                assert f"<strong>{b.e(d['title'])}</strong>" in page
                for i in d["evidence_ids"]:
                    x = ev[i]
                    assert b.e(b._blob_url(x["repository"], x["commit_sha"], x["path"])) in page
    assert page.count('<link rel="canonical" href="https://mnemehq.com/open-architecture/adr-examples/"') == 1
    assert "not affiliated with these projects" in page
    assert "maintainers have not confirmed" in page
    assert 'href="/tools/adr-checker/"' in page
    assert page.count('class="oa-pcard"') == 3
    assert "/open-architecture/adr-examples/" in pages["index.html"]


def test_adr_examples_need_project_format_facts():
    data = _examples()
    del data["projects"]["backstage"]
    with pytest.raises(b.BuildError) as exc:
        b.resolve_adr_examples(data, _published_bundles())
    assert "projects.backstage" in " ".join(exc.value.details)
