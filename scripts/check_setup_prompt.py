#!/usr/bin/env python3
"""Fail CI when the agent setup prompt differs between the homepage and /docs/.

The same prompt is published in two places: `#agent-setup-prompt` on /docs/ and
`#home-setup-prompt` on the homepage. Both are copied into coding agents, so an
edit or version bump that reaches only one of them gives readers two different
instructions.

Usage:
  python scripts/check_setup_prompt.py
"""
from __future__ import annotations

import html
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DOCS = "site/docs/index.html"
HOME = "site/index.html"


def script_prompt(page: str) -> str | None:
    """Prompt from the /docs/ <script type="text/plain">, whose content is raw text."""
    m = re.search(r'<script[^>]*\bid="agent-setup-prompt"[^>]*>(.*?)</script>', page, re.S)
    return m.group(1).strip() if m else None


def pre_prompt(page: str) -> str | None:
    """Prompt from the homepage <pre>, where HTML entities are decoded by the browser."""
    m = re.search(r'<pre[^>]*\bid="home-setup-prompt"[^>]*>(.*?)</pre>', page, re.S)
    return html.unescape(m.group(1)).strip() if m else None


def problems(docs_page: str, home_page: str) -> list[str]:
    docs, home = script_prompt(docs_page), pre_prompt(home_page)
    found = []
    if not docs:
        found.append(f"{DOCS}: no prompt in #agent-setup-prompt")
    if not home:
        found.append(f"{HOME}: no prompt in #home-setup-prompt")
    if docs and home and docs != home:
        found.append(f"the setup prompts in {DOCS} and {HOME} differ; make them identical")
    return found


def main() -> int:
    # read_text() normalises newlines: the two pages use different conventions.
    found = problems(*((REPO_ROOT / p).read_text(encoding="utf-8") for p in (DOCS, HOME)))
    for item in found:
        print(f"check_setup_prompt: FAIL {item}")
    if not found:
        print("check_setup_prompt: OK")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
