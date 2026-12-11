#!/usr/bin/env python3
"""Shared constants for the page surface system (site/assets/css/surface-v1.css).

Two things import this: the page builders (`build_howto_page.py`, `build_setup_page.py`) so a
regenerated page keeps its surface links and body class, and `check_surface.py` / `bump_surface_version.py`.

The version strings below must match the `?v=` on every page that links the file. That is
checked by `check_surface.py`; change them with `bump_surface_version.py`, never by hand.
"""
from __future__ import annotations

# Cache-busting versions, one per file. Bump with scripts/bump_surface_version.py.
VERSIONS = {
    "surface-v1.css": "20261210e",
    "surface-reference-v1.css": "20261211a",
    "surface-commercial-v1.css": "20261211a",
    "surface-demo-v1.css": "20261211a",
    "surface-home-v1.css": "20261210a",
    "surface-oa-v1.css": "20261211c",
    "surface-toc-v1.css": "20261210c",
    "surface-toc-v1.js": "20261210c",
}


def css_link(name: str) -> str:
    return f'  <link rel="stylesheet" href="/assets/css/{name}?v={VERSIONS[name]}">\n'


def reference_links() -> str:
    """Stylesheet links for a reference-tier page, in the order they must load (after base.css)."""
    return css_link("surface-v1.css") + css_link("surface-reference-v1.css")


def reference_body_class(chips: bool = True) -> str:
    """Body class for a reference-tier page: line field, plus numbered chips unless `chips` is False (hubs)."""
    return "surface surface-flat surface-ref" if chips else "surface surface-flat"


def oa_links() -> str:
    """Open Architecture pages: the shared layer, then the section's own file (after base.css)."""
    return css_link("surface-v1.css") + css_link("surface-oa-v1.css")


def oa_body_class() -> str:
    """Open Architecture pages carry the line field only; the section's CSS adds chips on the methodology cards."""
    return "surface surface-flat"
