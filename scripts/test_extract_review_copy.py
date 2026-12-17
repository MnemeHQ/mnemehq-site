"""extract_review_copy.py turns a built page into the text ChatGPT reviews."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from extract_review_copy import extract_copy  # noqa: E402

HTML = (
    '<html><head><title>Page title</title><meta name="description" content="Page summary">'
    '<script type="application/ld+json">{"@type":"FAQPage","mainEntity":[{"@type":"Question",'
    '"name":"Does it help?","acceptedAnswer":{"@type":"Answer","text":"Sometimes."}}]}</script></head>'
    '<body><nav>NAVTEXT</nav><main><h1>Main heading</h1><p>See <code>x.py</code> now.</p>'
    '<svg><text>SVGTEXT</text></svg><pre>import requests</pre>'
    '<a class="cta-btn-primary" href="/pilot/">Request a pilot</a></main><footer>FOOTTEXT</footer></body></html>'
)


def test_extract_copy():
    out = extract_copy(HTML)
    assert out.splitlines()[:2] == ["TITLE: Page title", "DESCRIPTION: Page summary"]
    for wanted in ("H1: Main heading", "See `x.py` now.", "[CODE BLOCK, DO NOT EDIT]",
                   "Request a pilot", "FAQ Q: Does it help?", "FAQ A: Sometimes."):
        assert wanted in out
    for unwanted in ("NAVTEXT", "SVGTEXT", "FOOTTEXT", "import requests"):
        assert unwanted not in out


def test_layout_around_the_copy_does_not_garble_it():
    out = extract_copy(
        '<main><span aria-hidden="true">ICON</span><img aria-hidden="true" src="x.png">'
        '<p>First<br>second.</p>'
        '<table><tr><th>Layer</th><th>Checks</th></tr><tr><td>Review</td><td>Intent</td></tr></table>'
        '<div><a class="cta-btn-primary" href="/a/">One</a> <a class="cta-btn-outline" href="/b/">Two</a></div>'
        '</main>'
    )
    lines = out.splitlines()
    assert "ICON" not in out
    assert "First second." in lines
    assert "Layer | Checks" in lines and "Review | Intent" in lines
    assert "One" in lines and "Two" in lines


def test_a_footer_inside_the_article_is_copy_but_the_site_footer_is_not():
    out = extract_copy(
        '<body><main><p>Body.</p><footer class="article-footer"><h2>Closing heading</h2>'
        '<a class="cta-btn-primary" href="/audit/">Run it</a></footer></main>'
        '<footer>SITEFOOTER</footer></body>'
    )
    assert "H2: Closing heading" in out and "Run it" in out
    assert "SITEFOOTER" not in out


def test_share_titles_and_descriptions_are_listed_only_when_they_differ():
    head = (
        '<head><title>T</title><meta name="description" content="D">'
        '<meta property="og:title" content="T"><meta property="og:description" content="Older D">'
        '<meta name="twitter:title" content="Short T"><meta name="twitter:description" content="D">'
        '</head>'
    )
    out = extract_copy(head + "<main><p>Body.</p></main>")
    assert "OG DESCRIPTION (differs): Older D" in out
    assert "TWITTER TITLE (differs): Short T" in out
    assert "OG TITLE" not in out and "TWITTER DESCRIPTION" not in out
