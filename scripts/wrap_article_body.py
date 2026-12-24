#!/usr/bin/env python3
"""
Wrap the prose of an insight article in <div class="article-body"> and close
<article> and <main> before the site footer.

Article spacing, colour and heading styles are written against .article-body.
templates/article.html was cut from a published page between </header> and the
newsletter box, which took the wrapper and the closing tags with it, so 29
insights shipped with no space between paragraphs and with the site footer
squeezed into the article column (2026-11-14 to 2026-12-17). The template cannot
hold the wrapper itself: a body file may end with the contextual CTA, FAQ and
related panels, which belong after it. new_article.py calls wrap() instead.

The wrapper ends at the first of the contextual CTA, FAQ, related panel, article
footer or </article>. The mid-article CTA band stays inside, as on every other
insight. Only markup is added. Idempotent and CRLF-preserving.
check_insights.py fails an article without the wrapper and points here.

Usage:
  python scripts/wrap_article_body.py           # report only
  python scripts/wrap_article_body.py --write   # apply
"""
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
INSIGHTS = REPO_ROOT / "site" / "insights"
NON_ARTICLE = {"all", "topics", "research"}

ARTICLE_OPEN = re.compile(r'<article class="article-wrap"[^>]*>')
# An element carrying the class, not a CSS rule that mentions it.
BODY_ELEMENT = re.compile(r'<\w+\b[^>]*\bclass="(?:[^"]*\s)?article-body(?:\s[^"]*)?"')
SITE_FOOTER = "<footer style="
# What follows the prose, in any order; the first one present ends the wrapper.
PROSE_END = re.compile(
    r'<\w+\b[^>]*(?:data-mneme-cta="context"|class="(?:article-faq|related-panel|article-footer)")'
    r"|</article>|" + re.escape(SITE_FOOTER))


def close_article(text: str, start: int, nl: str) -> str:
    """Add whichever of </article> and </main> is missing before the site footer."""
    footer = text.find(SITE_FOOTER, start)
    if footer == -1:
        return text
    missing = [tag for tag in ("</article>", "</main>") if tag not in text[start:footer]]
    if not missing:
        return text
    before = text[:footer]
    if before.endswith(f"</article>{nl}{nl}"):
        before = before[:-len(nl)]  # keep </article> and </main> on adjacent lines
    return before + nl.join(missing) + nl + nl + text[footer:]


def wrap(text: str) -> str:
    article = ARTICLE_OPEN.search(text)
    if not article:
        return text
    nl = "\r\n" if "\r\n" in text else "\n"
    text = close_article(text, article.end(), nl)
    if BODY_ELEMENT.search(text):
        return text
    header = text.find("</header>", article.end())
    if header == -1:
        return text
    start = header + len("</header>")
    end = PROSE_END.search(text, start)
    if not end:
        return text
    # Whole lines only: open after the header's blank line, close before the
    # line the next panel starts on.
    while text.startswith(nl, start):
        start += len(nl)
    stop = text.rfind("\n", 0, end.start()) + 1
    return (text[:start] + f'  <div class="article-body">{nl}{nl}'
            + text[start:stop] + f"  </div><!-- /.article-body -->{nl}{nl}" + text[stop:])


def main() -> int:
    write = "--write" in sys.argv
    changed = []
    for page in sorted(INSIGHTS.glob("*/index.html")):
        if page.parent.name in NON_ARTICLE:
            continue
        text = page.read_bytes().decode("utf-8")
        new = wrap(text)
        if new != text:
            changed.append(page.parent.name)
            if write:
                page.write_bytes(new.encode("utf-8"))
    print(f"{'fixed' if write else 'would fix'} the article wrapper: {len(changed)} article(s)")
    for slug in changed:
        print(f"  {slug}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
