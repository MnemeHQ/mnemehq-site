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
    for wanted in ("H1: Main heading", "See x.py now.", "[CODE BLOCK, DO NOT EDIT]",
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
