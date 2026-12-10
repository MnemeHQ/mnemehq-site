#!/usr/bin/env python3
"""Bump the cache-busting `?v=` of one surface file everywhere it is linked.

Browsers and the CDN cache CSS hard, so a changed `surface-*.css` must ship under a new `?v=`
(PUBLISHING.md: a changed static asset ships under a new name or version). This rewrites every
page under site/, every template under templates/, and `scripts/surface_assets.py`, so the pages,
the builders and `check_surface.py` all agree.

Usage:
  python scripts/bump_surface_version.py surface-v1.css 20261212a
  python scripts/bump_surface_version.py surface-v1.css 20261212a --dry-run
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import surface_assets  # noqa: E402

VERSION_RE = re.compile(r"^[0-9]{8}[a-z]$")


def bump(name: str, new: str, dry_run: bool = False) -> int:
    if name not in surface_assets.VERSIONS:
        raise SystemExit(f"unknown file {name!r}; known: {', '.join(sorted(surface_assets.VERSIONS))}")
    if not VERSION_RE.match(new):
        raise SystemExit(f"version {new!r} must look like 20261212a (date plus one letter)")
    old = surface_assets.VERSIONS[name]
    if old == new:
        raise SystemExit(f"{name} is already at {new}")
    pat = re.compile(rf"(/assets/(?:css|js)/{re.escape(name)}\?v=){re.escape(old)}\b")
    changed = 0
    for root in ("site", "templates"):
        for path in (REPO_ROOT / root).rglob("*.html"):
            raw = path.read_bytes().decode("utf-8")
            out, n = pat.subn(rf"\g<1>{new}", raw)
            if n and not dry_run:
                path.write_bytes(out.encode("utf-8"))  # bytes in, bytes out: keeps line endings
            changed += bool(n)
    consts = REPO_ROOT / "scripts" / "surface_assets.py"
    src = consts.read_bytes().decode("utf-8")
    line = f'"{name}": "{old}"'
    if line not in src:
        raise SystemExit("surface_assets.py does not contain the expected VERSIONS entry")
    if not dry_run:
        consts.write_bytes(src.replace(line, f'"{name}": "{new}"').encode("utf-8"))
    print(f"{name}: {old} -> {new} in {changed} page(s){' (dry run)' if dry_run else ''}")
    return 0


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 2:
        raise SystemExit(__doc__)
    sys.exit(bump(args[0], args[1], dry_run="--dry-run" in sys.argv))
