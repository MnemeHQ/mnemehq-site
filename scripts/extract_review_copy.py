#!/usr/bin/env python3
"""Print a built page's reader-facing copy for the ChatGPT plain-language review.

Usage: python scripts/extract_review_copy.py <page.html>

Procedure: docs/site/chatgpt-copy-review.md.
"""
from __future__ import annotations

import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

CODE_MARKER = "[CODE BLOCK, DO NOT EDIT]"
SKIP = {"script", "style", "svg", "nav", "pre"}
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
BLOCK = {
    "h1", "h2", "h3", "h4", "p", "li", "ul", "ol", "div", "section", "aside", "table", "tr",
    "summary", "details", "figcaption", "blockquote", "main", "footer",
}
SHARE = {
    "og:title": "title", "og:description": "description",
    "twitter:title": "title", "twitter:description": "description",
}
HEADINGS = {"h1": "H1: ", "h2": "H2: ", "h3": "H3: "}


class _Copy(HTMLParser):
    def __init__(self, main_only: bool) -> None:
        super().__init__()
        self.main_only = main_only
        self.in_main = not main_only
        self.title = ""
        self.description = ""
        self.share: dict[str, str] = {}
        self.lines: list[str] = []
        self.json_ld: list[str] = []
        self._buffer = ""
        self._prefix = ""
        self._cells = 0
        self._skip_tag = ""
        self._skip_depth = 0
        self._in_title = False
        self._in_json_ld = False
        self._in_button = False

    def _flush(self) -> None:
        text = " ".join(self._buffer.split())
        if text:
            self.lines.append(self._prefix + text)
        self._buffer, self._prefix, self._cells = "", "", 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "script" and a.get("type") == "application/ld+json":
            self._in_json_ld = True
            self.json_ld.append("")
        if self._skip_depth:
            if tag == self._skip_tag:
                self._skip_depth += 1
            return
        if tag == "title":
            self._in_title = True
        elif tag == "meta" and a.get("name") == "description":
            self.description = a.get("content") or ""
        elif tag == "meta" and (a.get("property") or a.get("name")) in SHARE:
            self.share[a.get("property") or a.get("name")] = a.get("content") or ""
        elif tag == "main":
            self.in_main = True
        if tag in SKIP or (a.get("aria-hidden") == "true" and tag not in VOID):
            if tag == "pre" and self.in_main:
                self._flush()
                self.lines.append(CODE_MARKER)
            self._skip_tag, self._skip_depth = tag, 1
            return
        if tag == "code" and self.in_main:
            self._buffer += "`"
        elif tag == "br":
            self._buffer += " "
        elif tag in ("td", "th"):
            if self._cells:
                self._buffer += " | "
            self._cells += 1
        elif tag in BLOCK:
            self._flush()
            self._prefix = HEADINGS.get(tag, "")
        elif tag == "a" and re.search(r"cta|btn", a.get("class") or ""):
            self._flush()
            self._in_button = True

    def handle_endtag(self, tag):
        if tag == "script":
            self._in_json_ld = False
        if self._skip_depth:
            if tag == self._skip_tag:
                self._skip_depth -= 1
            return
        if tag == "title":
            self._in_title = False
        elif tag == "code" and self.in_main:
            self._buffer += "`"
        elif tag in BLOCK:
            self._flush()
            if tag == "main" and self.main_only:
                self.in_main = False
        elif tag == "a" and self._in_button:
            self._flush()
            self._in_button = False

    def handle_data(self, data):
        if self._in_json_ld:
            self.json_ld[-1] += data
        elif self._skip_depth:
            return
        elif self._in_title:
            self.title += data
        elif self.in_main:
            self._buffer += data


def _faq_lines(blocks: list[str]) -> list[str]:
    lines = []
    for block in blocks:
        try:
            data = json.loads(block)
        except json.JSONDecodeError:
            continue
        for node in data.get("@graph", [data]):
            if node.get("@type") != "FAQPage":
                continue
            for question in node.get("mainEntity", []):
                lines.append("FAQ Q: " + question.get("name", ""))
                lines.append("FAQ A: " + question.get("acceptedAnswer", {}).get("text", ""))
    return lines


def _share_lines(parser: _Copy) -> list[str]:
    """Social titles and descriptions that no longer match the page's own."""
    own = {"title": parser.title.strip(), "description": parser.description.strip()}
    return [
        f"{name.upper().replace(':', ' ')} (differs): {parser.share[name].strip()}"
        for name, field in SHARE.items()
        if name in parser.share and parser.share[name].strip() != own[field]
    ]


def extract_copy(html: str) -> str:
    """Title, description, social text that differs, copy in <main>, then the FAQ JSON-LD."""
    parser = _Copy(main_only="<main" in html)
    parser.feed(html)
    parser.close()
    parser._flush()
    head = [f"TITLE: {parser.title.strip()}", f"DESCRIPTION: {parser.description.strip()}"]
    return "\n".join(head + _share_lines(parser) + parser.lines + _faq_lines(parser.json_ld)) + "\n"


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: python scripts/extract_review_copy.py <page.html>", file=sys.stderr)
        return 2
    sys.stdout.reconfigure(encoding="utf-8")
    print(extract_copy(Path(argv[1]).read_text(encoding="utf-8")), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
