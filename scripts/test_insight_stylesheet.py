#!/usr/bin/env python3
"""Tests for the shared insight stylesheet: link_insight_editorial.stamp() and the
check_insights.py guard that keeps wide tables and code blocks scrollable on phones."""
from __future__ import annotations

import unittest

import check_insights as ci
import link_insight_editorial as li

REL = "insights/x/index.html"
BASE = '<link rel="stylesheet" href="/assets/css/base.css?v=20261204">'
CURRENT = f'<link rel="stylesheet" href="{li.MARKER}">'
OLD = '<link rel="stylesheet" href="/assets/css/insight-editorial-v2.css">'
ARTICLE = '<article class="article-wrap"></article>'
GOOD_CSS = (".article-body pre { overflow-x: auto; }\n"
            "@media (max-width: 640px) { .article-body table { display: block; overflow-x: auto; } }")


class TestStamp(unittest.TestCase):
    def test_links_the_current_file(self):
        self.assertEqual(li.stamp(BASE + ARTICLE, REL), f"{BASE}\n  {CURRENT}{ARTICLE}")

    def test_upgrades_an_older_version_in_place(self):
        self.assertEqual(li.stamp(BASE + OLD + ARTICLE, REL), BASE + CURRENT + ARTICLE)

    def test_idempotent(self):
        once = li.stamp(BASE + ARTICLE, REL)
        self.assertEqual(li.stamp(once, REL), once)

    def test_leaves_index_pages_alone(self):
        self.assertEqual(li.stamp(BASE + ARTICLE, "insights/all/index.html"), BASE + ARTICLE)


class TestGuard(unittest.TestCase):
    def test_accepts_the_current_stylesheet(self):
        self.assertEqual(ci.check_insight_stylesheet("x", BASE + CURRENT), [])

    def test_flags_a_missing_link(self):
        self.assertEqual(len(ci.check_insight_stylesheet("x", BASE)), 1)

    def test_flags_an_older_version(self):
        self.assertEqual(len(ci.check_insight_stylesheet("x", BASE + OLD)), 1)

    def test_flags_a_stylesheet_without_the_scroll_rules(self):
        self.assertEqual(ci.stylesheet_errors(GOOD_CSS), [])
        self.assertEqual(len(ci.stylesheet_errors("/* overflow-x: auto on table and pre */")), 2)

    def test_the_real_stylesheet_and_template_pass(self):
        self.assertEqual(ci.stylesheet_errors(ci.INSIGHT_CSS.read_text(encoding="utf-8")), [])
        template = (ci.REPO_ROOT / "templates" / "article.html").read_text(encoding="utf-8")
        self.assertEqual(ci.check_insight_stylesheet("template", template), [])


if __name__ == "__main__":
    unittest.main()
