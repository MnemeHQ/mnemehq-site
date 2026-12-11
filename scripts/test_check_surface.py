"""Tests for scripts/check_surface.py."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_surface  # noqa: E402
from surface_assets import VERSIONS  # noqa: E402

V = VERSIONS["surface-v1.css"]


def page(site: Path, rel: str, *, cls: str = "surface", links: str | None = None, style: str = "", extra: str = "") -> None:
    if links is None:
        links = (
            '<link rel="stylesheet" href="/assets/css/base.css?v=1">'
            f'<link rel="stylesheet" href="/assets/css/surface-v1.css?v={V}">'
        )
    cattr = f' class="{cls}"' if cls else ""
    sattr = f' style="{style}"' if style else ""
    d = site / rel if rel else site
    d.mkdir(parents=True, exist_ok=True)
    (d / "index.html").write_text(
        f"<html><head>{links}</head><body{cattr}{sattr}>{extra}</body></html>", encoding="utf-8"
    )


def asset(site: Path, name: str) -> None:
    p = site / "assets" / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("x", encoding="utf-8")


def run(site: Path) -> list[str]:
    asset(site, "css/base.css")
    asset(site, "css/surface-v1.css")
    errors, _ = check_surface.scan(site)
    # The builders live in the real repo, so their wiring is checked for real in every run.
    return errors


def test_clean_commercial_and_reference(tmp_path):
    page(tmp_path, "pricing")
    page(tmp_path, "concepts/x", cls="surface surface-flat surface-ref")
    page(tmp_path, "insights/a", cls="", links='<link rel="stylesheet" href="/assets/css/base.css?v=1">')
    assert run(tmp_path) == []


def test_new_commercial_page_without_surface_fails(tmp_path):
    page(tmp_path, "pricing/new", cls="", links='<link rel="stylesheet" href="/assets/css/base.css?v=1">')
    errs = run(tmp_path)
    assert any("does not link" in e for e in errs)
    assert any("missing body class" in e for e in errs)


def test_unclassified_section_fails(tmp_path):
    page(tmp_path, "brandnew")
    assert any("has no surface tier" in e for e in run(tmp_path))


def test_reference_needs_flat_and_commercial_forbids_it(tmp_path):
    page(tmp_path, "docs/a", cls="surface")
    page(tmp_path, "pricing", cls="surface surface-flat")
    errs = run(tmp_path)
    assert any("docs/a" in e and "surface-flat" in e for e in errs)
    assert any("pricing" in e and "must not carry" in e for e in errs)


def test_insights_must_not_link_surface(tmp_path):
    page(tmp_path, "insights/a")
    assert any("must not link surface CSS" in e for e in run(tmp_path))


def test_exempt_page_may_skip(tmp_path):
    page(tmp_path, "audit/workspace", cls="", links='<link rel="stylesheet" href="/assets/css/base.css?v=1">')
    assert run(tmp_path) == []


def test_missing_mark_image_fails(tmp_path):
    page(tmp_path, "pricing", style="--mark-img:url('/assets/images/nope.webp')")
    assert any("nope.webp does not exist" in e for e in run(tmp_path))


def test_existing_mark_image_passes(tmp_path):
    asset(tmp_path, "images/yes.webp")
    page(tmp_path, "pricing", style="--mark-img:url('/assets/images/yes.webp');--mark-img-2:url('/assets/images/yes.webp')")
    assert run(tmp_path) == []


def test_version_drift_fails(tmp_path):
    page(tmp_path, "pricing")
    page(
        tmp_path,
        "about",
        links=(
            '<link rel="stylesheet" href="/assets/css/base.css?v=1">'
            '<link rel="stylesheet" href="/assets/css/surface-v1.css?v=19990101a">'
        ),
    )
    errs = run(tmp_path)
    assert any("2 versions" in e for e in errs)


def test_version_must_match_builder_constant(tmp_path):
    page(
        tmp_path,
        "pricing",
        links=(
            '<link rel="stylesheet" href="/assets/css/base.css?v=1">'
            '<link rel="stylesheet" href="/assets/css/surface-v1.css?v=19990101a">'
        ),
    )
    assert any("surface_assets.VERSIONS says" in e for e in run(tmp_path))


def test_load_order(tmp_path):
    page(
        tmp_path,
        "pricing",
        links=(
            f'<link rel="stylesheet" href="/assets/css/surface-v1.css?v={V}">'
            '<link rel="stylesheet" href="/assets/css/base.css?v=1">'
        ),
    )
    assert any("after base.css" in e for e in run(tmp_path))


def test_toc_needs_assets_and_four_titles(tmp_path):
    page(tmp_path, "use-cases/x", cls="surface has-surface-toc", extra='<h2 class="section-title">a</h2>' * 3)
    errs = run(tmp_path)
    assert any("surface-toc-v1.js" in e for e in errs)
    assert any("four or more" in e for e in errs)


def test_ref_implies_flat(tmp_path):
    page(tmp_path, "pricing", cls="surface surface-ref")
    assert any("'surface-ref' needs 'surface-flat'" in e for e in run(tmp_path))


HOME_LINKS = (
    '<link rel="stylesheet" href="/assets/css/base.css?v=1">'
    f'<link rel="stylesheet" href="/assets/css/surface-home-v1.css?v={VERSIONS["surface-home-v1.css"]}">'
)


def test_homepage_with_its_own_surface_passes(tmp_path):
    asset(tmp_path, "css/surface-home-v1.css")
    page(tmp_path, "", cls="home-v2 surface-home", links=HOME_LINKS)
    assert run(tmp_path) == []


def test_homepage_without_surface_fails(tmp_path):
    page(tmp_path, "", cls="home-v2", links='<link rel="stylesheet" href="/assets/css/base.css?v=1">')
    assert any("homepage must link" in e for e in run(tmp_path))


def test_home_css_is_homepage_only(tmp_path):
    asset(tmp_path, "css/surface-home-v1.css")
    page(tmp_path, "pricing", cls="surface surface-home", links=HOME_LINKS + f'<link rel="stylesheet" href="/assets/css/surface-v1.css?v={V}">')
    assert any("homepage only" in e for e in run(tmp_path))


OA_LINKS = (
    '<link rel="stylesheet" href="/assets/css/base.css?v=1">'
    f'<link rel="stylesheet" href="/assets/css/surface-v1.css?v={V}">'
    f'<link rel="stylesheet" href="/assets/css/surface-oa-v1.css?v={VERSIONS["surface-oa-v1.css"]}">'
)


def test_open_architecture_tier_passes(tmp_path):
    asset(tmp_path, "css/surface-oa-v1.css")
    page(tmp_path, "open-architecture", cls="surface surface-flat", links=OA_LINKS)
    assert run(tmp_path) == []


def test_open_architecture_needs_its_stylesheet_and_flat(tmp_path):
    page(tmp_path, "open-architecture/x", cls="surface")
    errs = run(tmp_path)
    assert any("surface-oa-v1.css" in e for e in errs)
    assert any("surface surface-flat" in e for e in errs)


def test_open_architecture_does_not_use_chips(tmp_path):
    asset(tmp_path, "css/surface-oa-v1.css")
    page(tmp_path, "open-architecture", cls="surface surface-flat surface-ref", links=OA_LINKS)
    assert any("do not use 'surface-ref'" in e for e in run(tmp_path))


def test_the_real_site_is_clean():
    errors, _ = check_surface.scan(check_surface.REPO_ROOT / "site")
    assert errors == []
