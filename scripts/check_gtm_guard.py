#!/usr/bin/env python3
"""Fail when a page loads Google Tag Manager without the production-host guard.

Since #383 (2026-12-03) every page's GTM bootstrap runs only on the production
host, so GA4 records no page views from localhost, 127.0.0.1 or a copy of the
site on another host (docs/site/gtm-tagging-requirements.md):

    <script>if(location.hostname==='mnemehq.com'&&location.protocol==='https:')(function(w,d,s,l,i){...gtm.js...})(...);</script>

A page built from the article template before #383 still carries the bare
IIFE. The scheduled publisher rebuilds a queued article on main but copies the
article's own HTML, so nothing else would catch such a page before it ships
(it happened on 2026-12-04, #340).

Usage:
  python scripts/check_gtm_guard.py              # check site/**/*.html and templates/article.html
  python scripts/check_gtm_guard.py PATH...      # check only these files
  python scripts/check_gtm_guard.py --fix [PATH...]  # insert the guard where it is missing

Exit 1 when a loader is unguarded (after --fix: when one could not be fixed).
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GUARD = "if(location.hostname==='mnemehq.com'&&location.protocol==='https:')"
GTM_SRC = "googletagmanager.com/gtm.js"

# The standard GTM snippet: an IIFE taking (w,d,s,l,i), optionally preceded by
# the guard, inside one <script> element.
LOADER = re.compile(
    r"(?P<open><script\b[^>]*>\s*)"
    r"(?P<guard>" + re.escape(GUARD) + r"\s*)?"
    r"(?P<iife>\(function\(w,d,s,l,i\)[^<]*?" + re.escape(GTM_SRC) + r")"
)


def default_paths() -> list[Path]:
    paths = sorted((ROOT / "site").rglob("*.html"))
    paths.append(ROOT / "templates" / "article.html")
    return paths


def check_text(text: str) -> tuple[int, int]:
    """Return (unguarded loaders, gtm.js references the loader pattern missed)."""
    loaders = list(LOADER.finditer(text))
    unguarded = sum(1 for m in loaders if m.group("guard") is None)
    unrecognised = max(text.count(GTM_SRC) - len(loaders), 0)
    return unguarded, unrecognised


def fix_text(text: str) -> str:
    return LOADER.sub(
        lambda m: m.group(0) if m.group("guard") else m.group("open") + GUARD + m.group("iife"),
        text,
    )


def rel(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return str(path)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("paths", nargs="*", type=Path)
    parser.add_argument("--fix", action="store_true", help="insert the guard where it is missing")
    args = parser.parse_args(argv)

    paths = args.paths or default_paths()
    failures: list[str] = []
    fixed: list[str] = []
    checked = 0
    for path in paths:
        if not path.is_file():
            failures.append(f"{rel(path)}: file not found")
            continue
        raw = path.read_bytes().decode("utf-8")
        if GTM_SRC not in raw:
            continue
        checked += 1
        if args.fix:
            new = fix_text(raw)
            if new != raw:
                path.write_bytes(new.encode("utf-8"))
                fixed.append(rel(path))
                raw = new
        unguarded, unrecognised = check_text(raw)
        if unguarded:
            failures.append(f"{rel(path)}: {unguarded} GTM loader(s) without the production-host guard")
        if unrecognised:
            failures.append(
                f"{rel(path)}: {unrecognised} gtm.js reference(s) outside the standard loader; "
                "guard it by hand and extend this check"
            )

    for name in fixed:
        print(f"fixed: {name}")
    if failures:
        print("FAIL: GTM must load only on https://mnemehq.com. Missing guard:")
        print(f"  <script>{GUARD}(function(w,d,s,l,i){{...}})(...);</script>")
        for line in failures:
            print(f"  {line}")
        if not args.fix:
            print("Fix with: python scripts/check_gtm_guard.py --fix")
        return 1
    print(f"OK: {checked} page(s) with GTM, every loader guarded to the production host.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
