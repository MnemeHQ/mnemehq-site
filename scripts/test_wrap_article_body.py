#!/usr/bin/env python3
"""Tests for wrap_article_body.wrap() and the check_insights.py guard behind it.

templates/article.html has no prose wrapper and never closes <article> or <main>, so
29 insights shipped without <div class="article-body"> and lost all paragraph and
heading spacing (2026-11-14 to 2026-12-17).
"""
from __future__ import annotations

import unittest

import check_insights as ci
from wrap_article_body import wrap

PROSE = '<h2 id="a">A</h2>\n<p>One.</p>\n<aside class="cta-band">band</aside>\n<h2 id="b">B</h2>\n<p>Two.</p>\n'
CTX = '  <aside class="context-cta" data-mneme-cta="context">cta</aside>\n'
FAQ = '<section class="article-faq"><h2>FAQ</h2></section>\n'
RELATED = '  <section class="related-panel">r</section>\n'
FOOTER = '\n<footer style="border-top: 1px">site footer</footer>\n</body>\n</html>\n'


def page(rest: str, closed: bool = False) -> str:
    end = "</article>\n</main>\n" if closed else ""
    return ('<body>\n<main id="main-content">\n<article class="article-wrap">\n'
            '  <header class="article-header"><h1>T</h1></header>\n\n' + rest + end + FOOTER)


def body_of(html: str) -> str:
    return html.split('<div class="article-body">')[1].split("</div><!-- /.article-body -->")[0]


class TestWrap(unittest.TestCase):
    def test_wraps_prose_and_leaves_end_panels_outside(self):
        for tail in (CTX + FAQ + RELATED, FAQ + RELATED, RELATED, FAQ, ""):
            with self.subTest(tail=tail):
                out = wrap(page(PROSE + tail))
                self.assertEqual(body_of(out).strip(), PROSE.strip())

    def test_mid_article_band_stays_in_the_prose(self):
        self.assertIn("cta-band", body_of(wrap(page(PROSE + FAQ))))

    def test_closes_article_and_main_before_the_site_footer(self):
        out = wrap(page(PROSE + FAQ))
        self.assertEqual((out.count("</article>"), out.count("</main>")), (1, 1))
        self.assertLess(out.index("</article>"), out.index("</main>"))
        self.assertLess(out.index("</main>"), out.index("<footer style="))

    def test_does_not_close_twice(self):
        out = wrap(page(PROSE + FAQ, closed=True))
        self.assertEqual((out.count("</article>"), out.count("</main>")), (1, 1))

    def test_article_footer_stays_outside(self):
        foot = '<footer class="article-footer">back</footer>\n'
        self.assertNotIn("article-footer", body_of(wrap(page(PROSE + foot, closed=True))))

    def test_only_adds_markup(self):
        src = page(PROSE + CTX + FAQ)
        out = wrap(src)
        for added in ('  <div class="article-body">\n\n', "  </div><!-- /.article-body -->\n\n",
                      "</article>\n</main>\n\n"):
            self.assertEqual(out.count(added), 1)
            out = out.replace(added, "")
        self.assertEqual(out, src)

    def test_idempotent(self):
        once = wrap(page(PROSE + FAQ))
        self.assertEqual(wrap(once), once)

    def test_preserves_crlf(self):
        out = wrap(page(PROSE + FAQ).replace("\n", "\r\n"))
        self.assertEqual(out.count("\n"), out.count("\r\n"))

    def test_leaves_other_layouts_alone(self):
        self.assertEqual(wrap("<main><p>x</p></main>"), "<main><p>x</p></main>")


class TestGuard(unittest.TestCase):
    def test_flags_missing_wrapper_even_when_the_css_mentions_it(self):
        html = "<style>.article-body p { margin: 0 }</style>" + page(PROSE, closed=True)
        self.assertTrue(any("article-body" in e for e in ci.check_article_body("s", html)))

    def test_flags_unclosed_article_and_main(self):
        html = page('<div class="article-body">' + PROSE + "</div>")
        self.assertTrue(any("</article>" in e for e in ci.check_article_body("s", html)))

    def test_accepts_wrapped_page(self):
        self.assertEqual(ci.check_article_body("s", wrap(page(PROSE + CTX + FAQ))), [])


if __name__ == "__main__":
    unittest.main()
