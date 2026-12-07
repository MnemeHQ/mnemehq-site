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
    for raw in ("<img", "<svg", "onerror=alert(1)>", '"><svg'):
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
    assert "<dt>Scope</dt><dd>Unknown</dd>" in body
    assert "<dt>Rationale</dt><dd>Unknown</dd>" in body
    assert "<dt>Lifecycle</dt><dd>Unknown</dd>" in body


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
    assert "Independent research, not affiliated with Synthetic Example (fixture)" in body
    assert "Independent validation: deferred" in body
    assert "Observed, not enforcement proof" in body
    assert "Neither is enforcement proof." in body
    assert "Documented in the cited source" in body and "Inferred from the cited source" in body
    for value in ("synthetic-example@v1", M0["snapshot_digest"], "2026-12-04", "oa-mvp-method/0.1-synthetic",
                  f"Pinned revision: {REPO_NAME} at {SHA[:12]}", f"{REPO_NAME} at {SHA}"):
        assert value in body
    assert 'href="/open-architecture/methodology/" data-oa-event="oa_methodology_click"' in body
    assert 'href="/audit/" class="cta-btn-primary" data-cta-intent="audit"' in body
    assert 'data-oa-event="oa_maintainer_review_click">Request a review or correction</a>' in body
    assert "No review by the project has been recorded." in body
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
    assert listed == sorted(["", "methodology/"] + slugs)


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
