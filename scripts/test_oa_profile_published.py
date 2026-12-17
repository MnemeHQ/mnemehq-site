"""Published mode: only allowlisted, approved, verified, non-synthetic bundles reach site/."""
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
DATA = REPO / "data" / "open-architecture"
PUBLISHED = DATA / "published.json"
SECTION = REPO / "site" / "open-architecture"
VALID = REPO / "tests" / "open_architecture" / "contract" / "valid"
P0 = json.loads((VALID / "profile.json").read_bytes())
M0 = json.loads((VALID / "manifest.json").read_bytes())
REAL = json.loads(PUBLISHED.read_bytes())


# -- helpers -------------------------------------------------------------------


def seal(p: dict[str, Any], m: dict[str, Any]) -> None:
    digest = c.profile_digest(p)
    m["profile_sha256"] = digest
    m["approval"]["approved_profile_sha256"] = digest
    m["snapshot_digest"] = c.manifest_digest(m)


def real_like(p_fn=None, m_fn=None, synthetic: bool = False) -> tuple[dict[str, Any], dict[str, Any]]:
    """The pinned fixture turned into a non-synthetic, disclaimer-carrying bundle."""
    p, m = copy.deepcopy(P0), copy.deepcopy(M0)
    p["limitations"] = list(p["limitations"]) + [b.DISCLAIMER]
    m["synthetic"] = synthetic
    if p_fn:
        p_fn(p)
    if m_fn:
        m_fn(m)
    seal(p, m)
    return p, m


def write_root(tmp: Path, p: dict[str, Any], m: dict[str, Any], *, entry_fn=None, record_fn=None,
               write_record: bool = True) -> tuple[Path, Path]:
    """A repo-shaped tmp root with one bundle, its record and an allowlist."""
    slug = m["profile_slug"]
    bundle = tmp / "data" / "open-architecture" / "bundles" / slug / "v1"
    bundle.mkdir(parents=True)
    (bundle / "profile.json").write_bytes(c.canonical_json(p))
    (bundle / "manifest.json").write_bytes(json.dumps(m, indent=2).encode("utf-8"))
    record_rel = f"data/open-architecture/verification/{slug}/v1.json"
    if write_record:
        record = b.derived_record_fields(p, m, bundle)
        record.update({
            "reader_detail": "test",
            "site_check_publishable": [],
            "core_commit": b.pin_commit(),
            "core_check_publishable": [],
            "data_engine_commit": "a" * 40,
            "run_date": "2026-12-06",
        })
        if record_fn:
            record_fn(record)
        path = tmp / record_rel
        path.parent.mkdir(parents=True)
        path.write_bytes(json.dumps(record, indent=2).encode("utf-8"))
    entry = {
        "slug": slug,
        "profile_version": m["profile_version"],
        "snapshot_id": m["snapshot_id"],
        "snapshot_digest": m["snapshot_digest"],
        "profile_sha256": m["profile_sha256"],
        "approval_ref": m["approval"]["approval_ref"],
        "bundle": f"data/open-architecture/bundles/{slug}/v1",
        "verification": record_rel,
    }
    if entry_fn:
        entry_fn(entry)
    allowlist = tmp / "data" / "open-architecture" / "published.json"
    allowlist.write_bytes(json.dumps({
        "allowlist_version": b.ALLOWLIST_VERSION,
        "publication_policy_ref": "https://example.invalid/policy",
        "profiles": [entry],
    }).encode("utf-8"))
    return allowlist, bundle


def codes(tmp: Path, allowlist: Path) -> list[str]:
    with pytest.raises(b.BuildError) as exc:
        b.load_published(allowlist, root=tmp)
    return list(exc.value.reasons)


def run(args: list[str], capsys) -> tuple[int, list[str]]:
    code = b.main(args)
    err = capsys.readouterr().err
    return code, [line[len("reason: "):] for line in err.splitlines() if line.startswith("reason: ")]


def snapshot(root: Path) -> dict[str, bytes]:
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()}


# -- the committed publication -------------------------------------------------


def test_committed_section_matches_a_fresh_render(capsys):
    code, reasons = run(["--published", str(PUBLISHED), "--check", str(SECTION)], capsys)
    assert (code, reasons) == (0, [])


def test_committed_bundles_pass_the_gate_except_anchor_reads():
    for entry in REAL["profiles"]:
        bundle = REPO / entry["bundle"]
        assert c.check_publishable(bundle, source_reader=None, allow_synthetic=False) == [
            "anchor_verification_unavailable"
        ]
        manifest = c.load_json_file(bundle / "manifest.json")
        assert manifest["synthetic"] is False
        assert c.sha256_digest((bundle / "profile.json").read_bytes()) == entry["profile_sha256"]


def test_committed_records_vouch_for_their_bundles():
    loaded = b.load_published(PUBLISHED)
    assert [p["project_slug"] for p, _, _ in loaded] == [e["slug"] for e in REAL["profiles"]]
    for entry in REAL["profiles"]:
        record = json.loads((REPO / entry["verification"]).read_bytes())
        assert record["site_check_publishable"] == [] and record["core_check_publishable"] == []
        assert record["reader"] == "git-objects-at-pin" and record["allow_synthetic"] is False
        assert record["core_commit"] == b.pin_commit()


def test_data_files_are_byte_exact_without_eol_conversion():
    assert (DATA / ".gitattributes").read_bytes().splitlines()[-1] == b"* -text"


def test_published_pages_carry_required_wording_and_ctas():
    audit_page = REPO / "site" / AUDIT_PATH_DIR / "index.html"
    assert audit_page.is_file()
    for entry in REAL["profiles"]:
        page = (SECTION / entry["slug"] / "index.html").read_text(encoding="utf-8")
        profile = c.load_json_file(REPO / entry["bundle"] / "profile.json")
        name = profile["project_name"]
        assert b.DISCLAIMER in profile["limitations"]
        assert b.e(b.DISCLAIMER) in page
        assert f"Mneme HQ did this work independently. {b.e(name)} is not affiliated" in page
        assert "<dt>Independent validation</dt><dd>Deferred</dd>" in page
        for rev in profile["source_revisions"]:
            assert rev["commit_sha"] in page
        assert entry["snapshot_id"] in page and entry["snapshot_digest"] in page
        assert '<meta name="robots" content="index, follow" />' in page
        url = f"https://mnemehq.com/open-architecture/{entry['slug']}/"
        assert f'<link rel="canonical" href="{url}" />' in page
        assert f'<meta property="og:image" content="{url}og-v2.png" />' in page
        assert (SECTION / entry["slug"] / "og-v2.png").is_file()
        assert f'<meta name="description" content="{b.e(entry["meta_description"])}" />' in page
        assert f'href="mailto:{b.REVIEW_EMAIL}?subject=Open%20Architecture%20review%3A' in page
        slug, snap = entry["slug"], entry["snapshot_id"].replace("@", "%40")
        assert (f'href="https://github.com/MnemeHQ/open-architecture/issues/new?template=decision-review.yml'
                f'&amp;profile={slug}&amp;snapshot={snap}" class="cta-btn-outline" rel="noopener"'
                f' target="_blank" data-oa-event="oa_maintainer_review_click">Review this page on GitHub{b.NEW_TAB_NOTE}</a>') in page
        assert page.count('class="cta-btn-primary"') == 1, "one primary action: the Audit, in the end block"
        for dec in profile["decisions"]:
            assert (f'href="https://github.com/MnemeHQ/open-architecture/issues/new?template=decision-review.yml'
                    f'&amp;title=Review%3A%20{slug}%20{dec["id"]}&amp;profile={slug}&amp;snapshot={snap}'
                    f'&amp;decision={dec["id"]}" class="oa-review-link"') in page
        assert page.count(f">Review this decision{b.NEW_TAB_NOTE}</a>") == len(profile["decisions"])
        assert (f'href="https://github.com/MnemeHQ/open-architecture/issues/new?template=missing-decision.yml'
                f'&amp;profile={slug}"') in page
        assert 'href="/audit/" class="cta-btn-primary"' in page and "Analyse your own repository" in page
        assert 'href="/open-architecture/methodology/"' in page
        for event in ("oa_source_click", "oa_maintainer_review_click", "oa_audit_cta_click",
                      "oa_methodology_click", "oa_missing_decision_click", "oa_related_click"):
            assert f'data-oa-event="{event}"' in page
        # Every link to another profile reports oa_profile_click with that profile's slug.
        for href in re.findall(r'<a [^>]*href="(/open-architecture/(?!methodology/)[a-z0-9-]+/)"', page):
            if href != f"/open-architecture/{slug}/":
                tag = re.search(rf'<a [^>]*href="{re.escape(href)}"[^>]*>', page).group(0)
                assert 'data-oa-event="oa_profile_click"' in tag
                assert f'data-oa-target="{href.strip("/").rsplit("/", 1)[-1]}"' in tag
        assert f'<meta name="mneme:oa-project" content="{entry["slug"]}" />' in page
        assert "—" not in page[page.index("<main"):page.index("</main>")]
        graph = json.loads(page.split('<script type="application/ld+json">')[1].split("</script>")[0])["@graph"]
        assert [n["@type"] for n in graph] == ["TechArticle", "BreadcrumbList"]
        article = graph[0]
        assert article["headline"] == b.profile_h1(profile) and f"<h1>{b.e(article['headline'])}</h1>" in page
        assert (article["datePublished"], article["dateModified"]) == b.PROFILE_DATES[entry["snapshot_id"]]
        assert f'<time datetime="{article["datePublished"]}">' in page
        assert article["author"] == b.AUTHOR and b.AUTHOR["@type"] == "Organization"
        assert ('href="/open-architecture/methodology/" data-oa-event="oa_methodology_click">'
                'Mneme HQ Open Architecture research</a>') in page
        assert "Theo Valmis" not in page
        assert article["identifier"] == entry["snapshot_id"]
        assert [n["version"] for n in article["isBasedOn"]] == [r["commit_sha"] for r in profile["source_revisions"]]
        assert article["about"]["codeRepository"] == profile["upstream_url"]
        for dec in profile["decisions"]:
            assert f'<a href="#{dec["id"]}">' in page and f'id="{dec["id"]}"' in page
        assert 'id="cite"' in page and 'id="related"' in page
        assert approval_identity_absent(page, entry)


AUDIT_PATH_DIR = b.AUDIT_URL_PATH.strip("/")


def test_published_tiers_show_exact_bundle_counts():
    presentations = {r["slug"]: r for r in c.load_json_file(REPO / "data" / "open-architecture" / "presentation.json")["profiles"]}
    for entry in REAL["profiles"]:
        page = (SECTION / entry["slug"] / "index.html").read_text(encoding="utf-8")
        profile = c.load_json_file(REPO / entry["bundle"] / "profile.json")
        manifest = c.load_json_file(REPO / entry["bundle"] / "manifest.json")
        pres = presentations[entry["slug"]]
        facts = b.profile_facts(profile, manifest)
        t1 = page[page.index('id="summary"'):page.index('id="meaning"')]
        for label, value in (
            ("Decisions", str(facts["decisions"])),
            ("Links to source lines", str(facts["evidence"])),
            ("With a stated reason", str(facts["rationale_stated"])),
            ("Inferred", str(facts["inferred"])),
        ):
            assert f'<dt>{label}</dt><dd class="oa-stat-value">{value}</dd>' in t1, (entry["slug"], label)
        assert t1.count('<div class="oa-stat') == 4 and "oa-stat-caption" not in t1 and "<p" not in t1
        assert 'class="oa-tip-btn"' not in t1 and "Confirmed by maintainers" not in t1
        t2 = page[page.index('id="meaning"'):page.index('id="decisions"')]
        assert f"<dt>Basis</dt><dd>{b.e(b.basis_line(profile, manifest))}</dd>" in t2
        for label, line in b.irt_points(profile, manifest):
            assert f"<strong>{label}:</strong> {b.e(line)}" in t2, (entry["slug"], label)
        assert "none" not in t2.lower(), entry["slug"]
        assert 'aria-label="Examples"' in t2 and b.e(pres["selection_note"]) in t2
        for dec_id in pres["selected_findings"]:
            assert f'<a href="#{dec_id}">' in t2
        assert f"<dt>Unique evidence links</dt><dd>{len(profile['evidence'])}</dd>" in page
        if "coverage" in pres:
            assert f"<dt>Selection basis</dt><dd>{b.e(pres['coverage']['basis'])}</dd>" in page
            assert f"<dt>Read from</dt><dd>{pres['coverage']['cited']} of {pres['coverage']['total']}" in t2
        assert "<strong>Accountability:</strong> Profiles do not record who decided or owns a decision." in t2
        assert "<dt>Governance</dt>" in t2 and "have not confirmed" not in t2
        index = (SECTION / "index.html").read_text(encoding="utf-8")
        assert f'<article class="oa-pcard" id="profile-{entry["slug"]}">' in index


def test_hub_is_a_three_tier_cascade():
    index = (SECTION / "index.html").read_text(encoding="utf-8")
    main = index[index.index("<main"):index.index("</main>")]
    presentations = {r["slug"]: r for r in c.load_json_file(REPO / "data" / "open-architecture" / "presentation.json")["profiles"]}
    loaded = [(c.load_json_file(REPO / e_["bundle"] / "profile.json"), c.load_json_file(REPO / e_["bundle"] / "manifest.json"))
              for e_ in REAL["profiles"]]
    total = sum(len(p["decisions"]) for p, _ in loaded)
    inferred = sum(b.profile_facts(p, m)["inferred"] for p, m in loaded)
    # Tier 1: four plain tiles, number and label only: no captions, no prose, no buttons, no bubbles.
    t1 = main[main.index('id="summary"'):main.index('id="profiles"')]
    with_reason = sum(b.profile_facts(p, m)["rationale_stated"] for p, m in loaded)
    cited = sum(b.profile_facts(p, m)["evidence"] for p, m in loaded)
    inferred_n = sum(b.profile_facts(p, m)["inferred"] for p, m in loaded)
    for label, value in (("Projects", len(loaded)), ("Decisions", total), ("Links to source lines", cited),
                         ("With a stated reason", with_reason), ("Inferred", inferred_n)):
        assert f'<dt>{label}</dt><dd class="oa-stat-value">{value}</dd>' in t1, label
    assert t1.count('<div class="oa-stat') == 5 and "cta-btn" not in t1 and "oa-tip-btn" not in t1
    assert "<p" not in t1 and "oa-stat-caption" not in t1 and "Maintain one of these projects?" not in main
    assert "oa-pcards-note" not in main
    # The purpose panel sits above the counts: four cards, each with an icon, a title and one line.
    panel = main[main.index('id="purpose-panel"'):main.index('id="summary"')]
    assert panel.count('class="oa-purpose-card"') == 4 and panel.count("<svg") == 4 and panel.count("<h3>") == 4
    # Tier 2: calm report cards. Name, a few fact rows, a link. Detail lives on the profile page.
    for (profile, manifest), entry in zip(loaded, REAL["profiles"]):
        card = main[main.index(f'id="profile-{entry["slug"]}"'):]
        card = card[:card.index("</article>")]
        for label, value in b.card_facts(profile, manifest, presentations[entry["slug"]]):
            assert f"<dt>{b.e(label)}</dt><dd>{b.e(value)}</dd>" in card, (entry["slug"], label)
        assert "<p class=\"oa-pcard-summary\"" not in card, "cards report facts, not a sentence"
        assert "oa-stat" not in card and "oa-chip" not in card and "oa-tip" not in card
        assert f'href="/open-architecture/{entry["slug"]}/#summary"' in card
    # The old busy blocks are gone and the long copy is one closed fold.
    for gone in ('id="research-status"', 'id="evaluator-steps"', "oa-tip-btn", 'class="oa-banner'):
        assert gone not in main, gone
    assert '<details class="oa-fold oa-method" id="about">' in main and "<details class=\"oa-fold oa-method\" id=\"about\" open" not in main
    assert main.index('id="about"') < main.index('id="purpose"') < main.index('id="method"')
    assert main.count('class="cta-btn-primary"') == 1, "the Audit is offered once, in the end block"


def test_presentation_file_is_bound_to_the_approved_digests_and_never_touches_bundles():
    data = c.load_json_file(REPO / "data" / "open-architecture" / "presentation.json")
    assert data["presentation_version"] == b.PRESENTATION_VERSION
    digests = {e_["slug"]: e_["snapshot_digest"] for e_ in REAL["profiles"]}
    assert {r["slug"] for r in data["profiles"]} <= set(digests)
    for rec in data["profiles"]:
        assert rec["snapshot_digest"] == digests[rec["slug"]]
    # Presentation edits cannot move a digest: the bundle digests are checked against the allowlist.
    for entry in REAL["profiles"]:
        assert c.sha256_digest((REPO / entry["bundle"] / "profile.json").read_bytes()) == entry["profile_sha256"]


def test_presentation_with_a_stale_digest_or_unknown_decision_fails_closed(tmp_path):
    loaded = b.load_published(PUBLISHED)
    good = c.load_json_file(REPO / "data" / "open-architecture" / "presentation.json")
    for mutate in (
        lambda d: d["profiles"][0].update(snapshot_digest="sha256:" + "0" * 64),
        lambda d: d["profiles"][0].update(selected_findings=["dec-not-real", "a", "b"]),
        lambda d: d["profiles"][0].update(selected_findings=d["profiles"][0]["selected_findings"][:2]),
        lambda d: d["profiles"][0]["coverage"].update(cited=d["profiles"][0]["coverage"]["total"] + 1),
        lambda d: d.update(presentation_version="oa-presentation/9"),
        lambda d: d["profiles"][0].update(collections=["not-a-collection"]),
        lambda d: d["profiles"][0].update(collections=[]),
        lambda d: d["profiles"][0].update(collections=["ai-agents", "ai-agents"]),
        lambda d: d["profiles"][0].update(standfirst=""),
        lambda d: d["profiles"][0].update(standfirst=" leading space"),
        lambda d: d["profiles"][0].update(standfirst="two\nlines"),
        lambda d: d["profiles"][0].update(standfirst=" ".join(["word"] * (b.STANDFIRST_MAX_WORDS + 1))),
        lambda d: d["profiles"][0].update(standfirst=7),
    ):
        data = copy.deepcopy(good)
        mutate(data)
        path = tmp_path / "presentation.json"
        path.write_text(json.dumps(data), encoding="utf-8")
        with pytest.raises(b.BuildError) as err:
            b.load_presentation(path, loaded)
        assert "presentation_invalid" in err.value.reasons
    assert b.load_presentation(tmp_path / "missing.json", loaded) == {}


def test_a_profile_can_be_in_at_most_two_collections(tmp_path, monkeypatch):
    monkeypatch.setitem(b.COLLECTIONS, "extra", "Extra")
    loaded = b.load_published(PUBLISHED)
    data = copy.deepcopy(c.load_json_file(REPO / "data" / "open-architecture" / "presentation.json"))
    data["profiles"][0]["collections"] = ["ai-agents", "developer-tooling", "extra"]
    path = tmp_path / "presentation.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(b.BuildError) as err:
        b.load_presentation(path, loaded)
    assert "presentation_invalid" in err.value.reasons
    data["profiles"][0]["collections"] = ["ai-agents", "extra"]
    path.write_text(json.dumps(data), encoding="utf-8")
    assert b.load_presentation(path, loaded)


def test_the_hero_uses_the_standfirst_and_the_bundle_summary_stays_the_fallback():
    pres = {r["slug"]: r for r in c.load_json_file(REPO / "data" / "open-architecture" / "presentation.json")["profiles"]}
    for entry in REAL["profiles"]:
        page = (SECTION / entry["slug"] / "index.html").read_text(encoding="utf-8")
        profile = c.load_json_file(REPO / entry["bundle"] / "profile.json")
        sf = pres[entry["slug"]]["standfirst"]
        assert 1 <= len(sf.split()) <= b.STANDFIRST_MAX_WORDS and len(sf.split()) < len(profile["summary"].split())
        assert f'<p class="lede">{b.e(sf)}</p>' in page, entry["slug"]
        assert f"{len(profile['decisions'])} decisions" in sf, "a hand-written count must match the bundle"
        assert b.e(profile["summary"]) not in page[page.index("<main"):page.index("</main>")]
        # The approved summary is untouched, and the validation status still shows on the page.
        assert "<dt>Independent validation</dt><dd>Deferred</dd>" in page
    # Without a standfirst the approved summary is the line.
    profile = c.load_json_file(REPO / REAL["profiles"][0]["bundle"] / "profile.json")
    manifest = c.load_json_file(REPO / REAL["profiles"][0]["bundle"] / "manifest.json")
    body = b.render_body(profile, manifest, presentation=None)
    assert f'<p class="lede">{b.e(profile["summary"])}</p>' in body


def test_every_profile_is_in_a_curated_collection_and_the_hub_card_shows_it():
    pres = {r["slug"]: r for r in c.load_json_file(REPO / "data" / "open-architecture" / "presentation.json")["profiles"]}
    index = (SECTION / "index.html").read_text(encoding="utf-8")
    for entry in REAL["profiles"]:
        cols = pres[entry["slug"]]["collections"]
        assert 1 <= len(cols) <= 2 and set(cols) <= set(b.COLLECTIONS), entry["slug"]
        label = ", ".join(b.COLLECTIONS[c_] for c_ in cols)
        card = index[index.index(f'id="profile-{entry["slug"]}"'):]
        card = card[:card.index("</article>")]
        assert f"<dt>Collection</dt><dd>{b.e(label)}</dd>" in card, entry["slug"]
    # Collections group profiles; decisions carry no tags.
    for entry in REAL["profiles"]:
        profile = c.load_json_file(REPO / entry["bundle"] / "profile.json")
        assert not any({"tags", "tag", "collections"} & set(d) for d in profile["decisions"])


def test_generated_copy_does_not_assume_decision_records():
    """Some profiles cite documentation, not ADRs: generated copy must stay source-neutral.

    Approved profile and manifest text is removed first; "Related on Mneme" describes Mneme
    pages, never the project, and is out of scope.
    """
    for entry in REAL["profiles"]:
        profile = c.load_json_file(REPO / entry["bundle"] / "profile.json")
        page = (SECTION / entry["slug"] / "index.html").read_text(encoding="utf-8")
        body = page[page.index("<main"):page.index('id="related"')]
        manifest = c.load_json_file(REPO / entry["bundle"] / "manifest.json")
        approved = [profile["summary"], *profile["limitations"], *(manifest.get("exclusions") or [])]
        approved += [d[k] for d in profile["decisions"] for k in ("title", "statement", "rationale") if d[k]]
        pres = {r["slug"]: r for r in c.load_json_file(REPO / "data" / "open-architecture" / "presentation.json")["profiles"]}[entry["slug"]]
        for part in (pres.get("coverage") or {}).values():
            approved.append(str(part))
        approved += [pres["selection_note"], pres.get("standfirst", ""), *(pres.get("inventory") or {}).values()]
        approved.append(b.SOURCE_LEGEND)
        for text in sorted(approved, key=len, reverse=True):
            body = body.replace(b.e(text), "")
        assert "decision record" not in body.lower(), entry["slug"]


def approval_identity_absent(page: str, entry: dict[str, Any]) -> bool:
    manifest = c.load_json_file(REPO / entry["bundle"] / "manifest.json")
    return manifest["approval"]["approved_by"] not in page and entry["approval_ref"] not in page


def test_index_and_methodology_pages():
    index = (SECTION / "index.html").read_text(encoding="utf-8")
    for entry in REAL["profiles"]:
        assert (f'<a href="/open-architecture/{entry["slug"]}/" data-oa-event="oa_profile_click"'
                f' data-oa-target="{entry["slug"]}">') in index
        assert (f'<a class="oa-pcard-link" href="/open-architecture/{entry["slug"]}/#summary"'
                f' data-oa-event="oa_profile_click" data-oa-target="{entry["slug"]}">') in index
    assert 'href="/open-architecture/methodology/"' in index
    assert '<link rel="canonical" href="https://mnemehq.com/open-architecture/" />' in index
    methodology = (SECTION / "methodology" / "index.html").read_text(encoding="utf-8")
    assert "<h1>Open Architecture methodology</h1>" in methodology
    for heading in ("Data used", "Evidence hierarchy", "Documented and inferred decisions",
                    "Versions and immutable snapshots", "Review and correction", "How reviews work",
                    "Limitations"):
        assert f"<h2>{heading}</h2>" in methodology
    for verdict in ("Confirm", "Correct", "Reject", "Unclear"):
        assert f"{verdict} (" in methodology
    assert 'href="https://github.com/MnemeHQ/open-architecture#ground-rules"' in methodology
    examples = (SECTION / "adr-examples" / "index.html").read_text(encoding="utf-8")
    assert "<!-- oa:" not in examples
    for page in (index, methodology, examples):
        main = page[page.index("<main"):page.index("</main>")]
        assert "—" not in main and "bottleneck" not in main.lower()
    index_graph = json.loads(index.split('<script type="application/ld+json">')[1].split("</script>")[0])["@graph"]
    assert [n["@type"] for n in index_graph] == ["CollectionPage", "BreadcrumbList"]
    listed = [item["url"] for item in index_graph[0]["mainEntity"]["itemListElement"]]
    assert listed == [f"https://mnemehq.com/open-architecture/{e['slug']}/" for e in REAL["profiles"]] + [
        "https://mnemehq.com/open-architecture/adr-examples/",
        "https://mnemehq.com/open-architecture/methodology/"]
    method_graph = json.loads(methodology.split('<script type="application/ld+json">')[1].split("</script>")[0])["@graph"]
    assert [n["@type"] for n in method_graph] == ["TechArticle", "BreadcrumbList"]
    assert f'<time datetime="{b.SECTION_DATES[0]}">' in methodology
    assert "<!-- oa:" not in index and "<!-- oa:" not in methodology


def test_analytics_asset_allowlists_exactly_the_oa_events():
    js = (REPO / "site" / "assets" / "js" / "oa-analytics-v2.js").read_text(encoding="utf-8")
    events = set(re.findall(r"\b(oa_[a-z_]+): true", js))
    assert events == {"oa_source_click", "oa_maintainer_review_click", "oa_audit_cta_click",
                      "oa_methodology_click", "oa_missing_decision_click", "oa_profile_click",
                      "oa_related_click", "oa_decision_open"}
    assert "project_slug" in js and "profile_version" in js
    assert b.ANALYTICS_SCRIPT.strip() == '<script src="/assets/js/oa-analytics-v2.js" defer></script>'


def test_every_data_oa_event_in_the_pages_is_in_the_allowlist():
    js = (REPO / "site" / "assets" / "js" / "oa-analytics-v2.js").read_text(encoding="utf-8")
    allowed = set(re.findall(r"\b(oa_[a-z_]+): true", js))
    for page in (REPO / "site" / "open-architecture").rglob("index.html"):
        used = set(re.findall(r'data-oa-event="([^"]+)"', page.read_text(encoding="utf-8")))
        assert used <= allowed, (page, used - allowed)


def test_decision_open_fires_only_from_a_decisions_own_folds():
    js = (REPO / "site" / "assets" / "js" / "oa-analytics-v2.js").read_text(encoding="utf-8")
    assert "details.oa-fold" in js and "article.oa-dec[id]" in js
    # Every fold a decision renders starts with a panel name the script accepts.
    page = (REPO / "site" / "open-architecture" / "adrkit" / "index.html").read_text(encoding="utf-8")
    panels = set(re.findall(r'<details class="oa-fold"><summary>(Why|Limits|Evidence)\b', page))
    assert panels == {"Why", "Limits", "Evidence"}
    for forbidden in ("link_text", "href", "localStorage", "cookie"):
        assert forbidden not in js.split("*/", 1)[1]


# -- allowlist gate --------------------------------------------------------------


def test_real_like_bundle_passes(tmp_path):
    p, m = real_like()
    allowlist, _ = write_root(tmp_path, p, m)
    loaded = b.load_published(allowlist, root=tmp_path)
    assert loaded[0][0]["project_slug"] == "synthetic-example"


def test_synthetic_bundle_is_refused_even_when_allowlisted(tmp_path):
    p, m = real_like(synthetic=True)
    allowlist, _ = write_root(tmp_path, p, m)
    assert "synthetic_bundle" in codes(tmp_path, allowlist)


def test_synthetic_bundle_keeps_the_site_tree_guard(tmp_path, capsys, monkeypatch):
    p, m = real_like(synthetic=True)
    allowlist, _ = write_root(tmp_path, p, m)
    monkeypatch.setattr(b, "REPO", tmp_path)
    before = snapshot(SECTION)
    code, reasons = run(["--published", str(allowlist), "--out", str(SECTION)], capsys)
    assert code == 1
    assert "output_inside_site_tree" in reasons and "synthetic_bundle" in reasons
    assert snapshot(SECTION) == before


@pytest.mark.parametrize("field,value", [
    ("snapshot_digest", "sha256:" + "0" * 64),
    ("profile_sha256", "sha256:" + "0" * 64),
    ("profile_version", 2),
    ("snapshot_id", "synthetic-example@v2"),
    ("approval_ref", "https://example.invalid/other-approval"),
])
def test_allowlist_must_match_the_bundle(tmp_path, field, value):
    p, m = real_like()
    allowlist, _ = write_root(tmp_path, p, m, entry_fn=lambda e: e.update({field: value}))
    assert codes(tmp_path, allowlist) == ["allowlist_mismatch"]


def test_slug_mismatch_is_refused(tmp_path):
    p, m = real_like()
    allowlist, _ = write_root(tmp_path, p, m, entry_fn=lambda e: e.update(slug="other"))
    assert codes(tmp_path, allowlist) == ["allowlist_mismatch"]


@pytest.mark.parametrize("entry_fn", [
    lambda e: e.update(bundle="../outside"),
    lambda e: e.update(bundle="/abs/path"),
    lambda e: e.update(bundle="tests/open_architecture/contract/valid"),
    lambda e: e.update(verification="data/../x.json"),
    lambda e: e.update(extra="x"),
    lambda e: e.pop("approval_ref"),
    lambda e: e.update(meta_description=""),
    lambda e: e.update(meta_description="x" * 171),
])
def test_bad_allowlist_entries(tmp_path, entry_fn):
    p, m = real_like()
    allowlist, _ = write_root(tmp_path, p, m, entry_fn=entry_fn)
    assert codes(tmp_path, allowlist) == ["allowlist_invalid"]


def test_allowlist_file_shape(tmp_path):
    bad = tmp_path / "published.json"
    for payload in (b"{", b"[]", b'{"allowlist_version": "x", "publication_policy_ref": "y", "profiles": []}'):
        bad.write_bytes(payload)
        assert codes(tmp_path, bad) == ["allowlist_invalid"]


def test_missing_disclaimer_is_refused(tmp_path):
    p, m = real_like(p_fn=lambda p: p["limitations"].remove(b.DISCLAIMER))
    allowlist, _ = write_root(tmp_path, p, m)
    assert codes(tmp_path, allowlist) == ["disclaimer_missing"]


def test_gate_failures_still_fail_without_anchor_reads(tmp_path):
    p, m = real_like(p_fn=lambda p: p.update(summary="ghp_leak"))
    allowlist, _ = write_root(tmp_path, p, m)
    assert codes(tmp_path, allowlist) == ["unsafe_string_content"]


def test_unapproved_digest_is_refused(tmp_path):
    p, m = real_like()
    m = copy.deepcopy(m)
    m["approval"]["approved_profile_sha256"] = "sha256:" + "1" * 64
    m["snapshot_digest"] = c.manifest_digest(m)
    allowlist, _ = write_root(tmp_path, p, m)
    assert "approval_digest_mismatch" in codes(tmp_path, allowlist)


# -- verification records --------------------------------------------------------


def test_missing_record_is_refused(tmp_path):
    p, m = real_like()
    allowlist, _ = write_root(tmp_path, p, m, write_record=False)
    assert codes(tmp_path, allowlist) == ["verification_record_missing"]


@pytest.mark.parametrize("record_fn,expected", [
    (lambda r: r.update(anchors={"count": 2, "digest": "sha256:" + "0" * 64}), "verification_record_mismatch"),
    (lambda r: r.update(snapshot_digest="sha256:" + "0" * 64), "verification_record_mismatch"),
    (lambda r: r.update(profile_file_sha256="sha256:" + "0" * 64), "verification_record_mismatch"),
    (lambda r: r.update(core_commit="b" * 40), "verification_record_mismatch"),
    (lambda r: r.update(allow_synthetic=True), "verification_record_mismatch"),
    (lambda r: r.update(reader="directory"), "verification_record_mismatch"),
    (lambda r: r.update(site_check_publishable=["anchor_hash_mismatch"]), "verification_record_failed"),
    (lambda r: r.update(core_check_publishable=["anchor_source_unreadable"]), "verification_record_failed"),
    (lambda r: r.update(data_engine_commit="main"), "verification_record_invalid"),
    (lambda r: r.update(run_date="06/12/2026"), "verification_record_invalid"),
    (lambda r: r.update(reader_detail=""), "verification_record_invalid"),
    (lambda r: r.pop("run_date"), "verification_record_invalid"),
    (lambda r: r.update(extra=1), "verification_record_invalid"),
])
def test_record_must_vouch_for_this_bundle(tmp_path, record_fn, expected):
    p, m = real_like()
    allowlist, _ = write_root(tmp_path, p, m, record_fn=record_fn)
    assert codes(tmp_path, allowlist) == [expected]


def test_record_for_an_edited_anchor_is_refused(tmp_path):
    """Re-sealing a bundle with a changed anchor invalidates the old record."""
    p, m = real_like()
    allowlist, bundle = write_root(tmp_path, p, m)
    p2 = copy.deepcopy(p)
    p2["evidence"][0]["end_line"] = p2["evidence"][0]["end_line"] - 1
    m2 = copy.deepcopy(m)
    seal(p2, m2)
    (bundle / "profile.json").write_bytes(c.canonical_json(p2))
    (bundle / "manifest.json").write_bytes(json.dumps(m2, indent=2).encode("utf-8"))
    entry_data = json.loads(allowlist.read_bytes())
    entry = entry_data["profiles"][0]
    entry.update(snapshot_digest=m2["snapshot_digest"], profile_sha256=m2["profile_sha256"])
    allowlist.write_bytes(json.dumps(entry_data).encode("utf-8"))
    assert codes(tmp_path, allowlist) == ["verification_record_mismatch"]


def test_anchor_set_digest_ignores_evidence_order():
    p = copy.deepcopy(P0)
    q = copy.deepcopy(P0)
    q["evidence"] = list(reversed(q["evidence"]))
    assert b.anchor_set_digest(p) == b.anchor_set_digest(q)
    q["evidence"][0]["content_sha256"] = "sha256:" + "0" * 64
    assert b.anchor_set_digest(p) != b.anchor_set_digest(q)


# -- output guards ---------------------------------------------------------------


def test_published_mode_may_write_only_the_section(tmp_path, monkeypatch):
    site = tmp_path / "site"
    monkeypatch.setattr(b, "SITE_DIR", site)
    monkeypatch.setattr(b, "SECTION_OUT", site / "open-architecture")
    b.check_output_dir(site / "open-architecture", published=True)
    for other in (site, site / "docs", site / "open-architecture" / "adrkit"):
        with pytest.raises(b.BuildError) as exc:
            b.check_output_dir(other, published=True)
        assert exc.value.reasons == ("output_inside_site_tree",)
    with pytest.raises(b.BuildError) as exc:
        b.check_output_dir(site / "open-architecture", published=False)
    assert exc.value.reasons == ("output_inside_site_tree",)


def test_published_output_ownership(tmp_path):
    out = tmp_path / "out"
    (out / "adrkit").mkdir(parents=True)
    (out / "index.html").write_bytes(b"x")
    (out / "og-v2.png").write_bytes(b"png")
    (out / "adrkit" / "index.html").write_bytes(b"x")
    (out / "adrkit" / "og-v2.png").write_bytes(b"png")
    b.check_output_dir(out, published=True)
    with pytest.raises(b.BuildError):
        b.check_output_dir(out, published=False)
    (out / "adrkit" / "notes.txt").write_bytes(b"keep")
    with pytest.raises(b.BuildError) as exc:
        b.check_output_dir(out, published=True)
    assert exc.value.reasons == ("output_not_generator_owned",)


def test_rebuild_keeps_og_cards_and_drops_removed_pages(tmp_path):
    out = tmp_path / "out"
    b.write_atomic({"index.html": "i\n", "a/index.html": "a\n", "gone/index.html": "g\n"}, out, keep_assets=True)
    (out / "og-v2.png").write_bytes(b"root")
    (out / "a" / "og-v2.png").write_bytes(b"card")
    (out / "gone" / "og-v2.png").write_bytes(b"old")
    b.write_atomic({"index.html": "i2\n", "a/index.html": "a2\n"}, out, keep_assets=True)
    assert snapshot(out) == {"index.html": b"i2\n", "og-v2.png": b"root", "a/index.html": b"a2\n",
                             "a/og-v2.png": b"card"}


def test_check_ignores_og_cards_in_published_mode(tmp_path):
    out = tmp_path / "out"
    b.write_atomic({"index.html": "i\n"}, out)
    (out / "og-v2.png").write_bytes(b"png")
    assert b.compare_expected({"index.html": "i\n"}, out, html_only=True) == []
    assert b.compare_expected({"index.html": "i\n"}, out) == ["check_unexpected_file"]


@pytest.mark.parametrize("argv", [
    ["--published", "x", "--bundle", "y", "--check", "z"],
    ["--published", "x", "--source-root", "y", "--check", "z"],
    ["--published", "x", "--allow-synthetic", "--check", "z"],
    ["--published", "x"],
])
def test_published_usage_errors(argv, capsys):
    with pytest.raises(SystemExit) as exc:
        b.main(argv)
    assert exc.value.code == 2
    capsys.readouterr()


def test_reserved_slug_constant_covers_section_pages():
    assert {rel.split("/")[0] for rel in b.SECTION_PAGES if "/" in rel} <= b.RESERVED_SLUGS


def test_source_type_chip_is_derived_from_the_cited_paths():
    expected = {
        "adrkit": {"ADR": 9},
        "backstage": {"ADR": 10},
        "counterfact": {"ADR": 6, "design principles": 4},
        "agentruntime": {"guide": 3, "README + guide": 6, "README": 1},
    }
    for entry in REAL["profiles"]:
        profile = c.load_json_file(REPO / entry["bundle"] / "profile.json")
        evidence = {ev["id"]: ev for ev in profile["evidence"]}
        labels = [b.source_label([evidence[i]["path"] for i in d["evidence_ids"]]) for d in profile["decisions"]]
        counts: dict[str, int] = {}
        for label in labels:
            counts[label] = counts.get(label, 0) + 1
        assert counts == expected[entry["slug"]], entry["slug"]
        page = (SECTION / entry["slug"] / "index.html").read_text(encoding="utf-8")
        for label in set(labels):
            assert f'<li class="oa-chip">Source: {label}</li>' in page, (entry["slug"], label)
        assert page.count(">Source: ") == len(profile["decisions"])


def test_every_published_bundle_renders_under_the_schema_version_it_declares():
    assert REAL["profiles"]
    for entry in REAL["profiles"]:
        profile = json.loads((REPO / entry["bundle"] / "profile.json").read_bytes())
        version = profile["schema_version"]
        assert version in b.PROFILE_RENDERERS, f"{entry['slug']} declares {version}, which has no renderer"
        assert b.profile_renderer(profile) is b.PROFILE_RENDERERS[version]


def _backstage_index(data):
    return next(i for i, r in enumerate(data["profiles"]) if r["slug"] == "backstage")


@pytest.mark.parametrize("mutate, needle", [
    (lambda ex: ex["items"][0].update(decision_ids=["dec-not-real"]), "decision_ids"),
    (lambda ex: ex["items"][0].update(decision_ids=[]), "decision_ids"),
    (lambda ex: ex["items"][0].update(body=" ".join(["word"] * (b.EXPLAINER_BODY_MAX_WORDS + 1))), "over"),
    (lambda ex: ex["items"][0].update(body="two\nlines"), "one non-empty line"),
    (lambda ex: ex.update(items=ex["items"][:1]), "items"),
    (lambda ex: ex.update(extra="x"), "exactly heading, note and items"),
    (lambda ex: ex["items"][0].update(extra="x"), "exactly title, body and decision_ids"),
    (lambda ex: ex.update(heading=""), "heading"),
])
def test_an_invalid_explainer_fails_closed(tmp_path, mutate, needle):
    loaded = b.load_published(PUBLISHED)
    data = copy.deepcopy(c.load_json_file(REPO / "data" / "open-architecture" / "presentation.json"))
    mutate(data["profiles"][_backstage_index(data)]["explainer"])
    path = tmp_path / "presentation.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(b.BuildError) as err:
        b.load_presentation(path, loaded)
    assert "presentation_invalid" in err.value.reasons
    assert needle in " ".join(err.value.details)


def test_the_explainer_renders_on_its_profile_only_and_links_its_decisions():
    pres = {r["slug"]: r for r in c.load_json_file(REPO / "data" / "open-architecture" / "presentation.json")["profiles"]}
    for entry in REAL["profiles"]:
        page = (SECTION / entry["slug"] / "index.html").read_text(encoding="utf-8")
        ex = pres.get(entry["slug"], {}).get("explainer")
        if not ex:
            assert 'id="explainer"' not in page
            continue
        assert f'<h2 id="explainer-heading">{b.e(ex["heading"])}</h2>' in page
        # After the summary and scope, before the decision list; every cited id is a decision on this page.
        assert page.index('id="meaning"') < page.index('id="explainer"') < page.index('id="decisions"')
        for item in ex["items"]:
            assert f'<strong>{b.e(item["title"])}.</strong> {b.e(item["body"])}' in page
            assert f'<a href="#{item["decision_ids"][0]}">' in page
            for dec_id in item["decision_ids"]:
                assert f'<article class="oa-dec' in page and f'id="{dec_id}"' in page
