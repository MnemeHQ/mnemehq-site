#!/usr/bin/env python3
"""
Validates that every site/insights/<slug>/index.html is fully registered for
publishing. Per docs/site/insight-publishing-contract.md, a new insight needs
explicit registration in: sitemap, insights hub (card + JSON-LD hasPart),
local OG card (og-v2.png, or the manifest's per-record `card:` override), correct og:image / twitter:image meta tags, at least one
incoming internal link from elsewhere on the site, a breadcrumb nav, a
BreadcrumbList JSON-LD schema, and a TechArticle/Article JSON-LD schema.

Checks (all hard errors):
  Registration:
    ERROR  -- slug missing from site/sitemap.xml
    ERROR  -- slug has no card on site/insights/index.html
    ERROR  -- the expected OG card is missing in the article directory
    ERROR  -- og:image points to a PNG that does not exist
    ERROR  -- twitter:image points to a PNG that does not exist
    ERROR  -- no incoming internal links from elsewhere in site/
  Breadcrumb:
    ERROR  -- missing <nav class="breadcrumb-nav"> block
    ERROR  -- visible breadcrumb does not follow Home -> Insights -> topic -> article
    ERROR  -- BreadcrumbList JSON-LD missing or malformed
    ERROR  -- BreadcrumbList items do not match the visible breadcrumb
  Primary topic:
    ERROR  -- not exactly one eyebrow topic link to an existing topic hub
    ERROR  -- breadcrumb topic differs from the eyebrow topic
    ERROR  -- the primary topic hub has no card for the article
    ERROR  -- the archive card is not in the primary topic's section
  Article schema:
    ERROR  -- TechArticle/Article JSON-LD missing
    ERROR  -- TechArticle url does not match the article's canonical URL
    ERROR  -- TechArticle headline missing or empty
  Article layout:
    ERROR  -- the prose is not inside an .article-body element
    ERROR  -- <article> or <main> is not closed before the site footer
    ERROR  -- the current shared insight stylesheet is not linked
    ERROR  -- that stylesheet lost its scroll rules for wide tables or code blocks
  Hub schema:
    ERROR  -- slug missing from CollectionPage.hasPart on the hub
  Diagrams (docs/site/insight-diagram-exceptions.json):
    ERROR  -- an inline <svg> diagram in the article body is not a documented exception
    ERROR  -- an inline diagram has no aria-label, or shares one with another diagram
    ERROR  -- an exception matches no diagram on its page (stale)
    ERROR  -- primitive markup (.mneme-diagram) without /assets/css/diagrams-v2.css
    ERROR  -- the exceptions registry is missing, malformed or has an invalid entry

Exit codes:  0 = clean   1 = errors found
"""

from __future__ import annotations

import json
import re
import sys
from html import unescape
from pathlib import Path

import og_manifest
from link_insight_editorial import MARKER as INSIGHT_CSS_HREF
from wrap_article_body import BODY_ELEMENT

REPO_ROOT = Path(__file__).resolve().parent.parent
SITE_DIR = REPO_ROOT / "site"
INSIGHTS_DIR = SITE_DIR / "insights"
HUB = INSIGHTS_DIR / "index.html"
ARCHIVE = INSIGHTS_DIR / "all" / "index.html"
TOPICS_DIR = INSIGHTS_DIR / "topics"
SITEMAP = SITE_DIR / "sitemap.xml"
INSIGHT_CSS = SITE_DIR / INSIGHT_CSS_HREF.lstrip("/")
DIAGRAM_EXCEPTIONS = REPO_ROOT / "docs" / "site" / "insight-diagram-exceptions.json"

SITE_BASE = "https://mnemehq.com"

# Directories under site/insights/ that are index *surfaces*, not articles. They
# carry article cards but must never be validated as insight slugs themselves.
NON_ARTICLE_DIRS = {"all", "topics", "research"}


def index_surfaces() -> list[Path]:
    """Every approved index surface that may card an article: the curated
    homepage, the full archive, and each topic hub. The homepage is editorial
    (optional cards); the archive + hubs are where every slug must appear."""
    surfaces = [HUB, ARCHIVE]
    if TOPICS_DIR.is_dir():
        for child in sorted(TOPICS_DIR.iterdir()):
            idx = child / "index.html"
            if child.is_dir() and idx.exists():
                surfaces.append(idx)
    return [p for p in surfaces if p.exists()]


def article_slugs() -> list[str]:
    """Return every <slug> with an insights/<slug>/index.html, excluding the hub
    and the non-article index surfaces (all/, topics/)."""
    out = []
    for child in sorted(INSIGHTS_DIR.iterdir()):
        if not child.is_dir():
            continue
        if child.name in NON_ARTICLE_DIRS:
            continue
        if (child / "index.html").exists():
            out.append(child.name)
    return out


def sitemap_slugs() -> set[str]:
    """Return slugs listed under https://mnemehq.com/insights/<slug>/ in sitemap.xml."""
    if not SITEMAP.exists():
        return set()
    text = SITEMAP.read_text(encoding="utf-8")
    return set(re.findall(r"https://mnemehq\.com/insights/([^/]+)/", text))


def hub_card_slugs() -> set[str]:
    """Return slugs that have a card (<a ... class='insight-card-link'>) on ANY
    approved index surface (homepage, /all/ archive, or a topic hub). A slug is
    registered if it appears on at least one surface; the homepage is editorial
    and not required to card every slug."""
    slugs = set()
    for surface in index_surfaces():
        try:
            html = surface.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for m in re.finditer(r'<a\s+([^>]+)>', html):
            attrs = m.group(1)
            if "insight-card-link" not in attrs:
                continue
            href_m = re.search(r'href="/insights/([^/"]+)/"', attrs)
            if href_m and href_m.group(1) not in NON_ARTICLE_DIRS:
                slugs.add(href_m.group(1))
    return slugs


def article_meta_image_urls(article_html: str) -> tuple[str | None, str | None]:
    """Return (og:image, twitter:image) URL values from an article's meta tags."""
    og = re.search(r'<meta\s+property="og:image"\s+content="([^"]+)"', article_html)
    tw = re.search(r'<meta\s+name="twitter:image"\s+content="([^"]+)"', article_html)
    return (og.group(1) if og else None, tw.group(1) if tw else None)


def site_url_to_local_path(url: str) -> Path | None:
    """Convert an absolute mnemehq.com URL to a local site/ path, or None if foreign."""
    if not url.startswith(SITE_BASE + "/"):
        return None
    rel = url[len(SITE_BASE) + 1:]
    return SITE_DIR / rel


def article_canonical_url(slug: str) -> str:
    return f"{SITE_BASE}/insights/{slug}/"


def jsonld_blocks(html: str) -> list:
    """Parse every <script type="application/ld+json"> block. Flatten @graph arrays.
    Returns a list of dicts (each schema entity). Skips blocks that fail to parse."""
    out = []
    for m in re.finditer(
        r'<script\s+type="application/ld\+json">(.*?)</script>',
        html,
        re.DOTALL,
    ):
        try:
            data = json.loads(m.group(1))
        except json.JSONDecodeError:
            continue
        graph = data.get("@graph", [data]) if isinstance(data, dict) else [data]
        for node in graph:
            if isinstance(node, dict):
                out.append(node)
    return out


def find_breadcrumb_block(html: str) -> str | None:
    """Return the inner HTML of <nav class="...breadcrumb-nav..."> (attribute order
    agnostic), or None if no such nav is present."""
    for m in re.finditer(r'<nav\b([^>]*)>(.*?)</nav>', html, re.DOTALL):
        attrs = m.group(1)
        if re.search(r'class="[^"]*\bbreadcrumb-nav\b[^"]*"', attrs):
            return m.group(2)
    return None


def parse_visible_breadcrumb(nav_html: str) -> list[dict]:
    """From the inner HTML of breadcrumb-nav, return list of {href, text, is_current}."""
    items = []
    for li_m in re.finditer(r'<li\b([^>]*)>(.*?)</li>', nav_html, re.DOTALL):
        attrs = li_m.group(1)
        body = li_m.group(2).strip()
        is_current = 'aria-current' in attrs
        a_m = re.search(r'<a\s+[^>]*href="([^"]+)"[^>]*>(.*?)</a>', body, re.DOTALL)
        if a_m:
            href = a_m.group(1)
            text = re.sub(r'<[^>]+>', '', a_m.group(2)).strip()
        else:
            href = None
            text = re.sub(r'<[^>]+>', '', body).strip()
        items.append({"href": href, "text": text, "is_current": is_current})
    return items


EYEBROW_TOPIC_RE = re.compile(
    r'<a\b[^>]*class="[^"]*\beyebrow-topic\b[^"]*"[^>]*href="/insights/topics/([a-z0-9-]+)/"'
    r'|<a\b[^>]*href="/insights/topics/([a-z0-9-]+)/"[^>]*class="[^"]*\beyebrow-topic\b'
)


def eyebrow_topics(html: str) -> list[str]:
    """Topic-hub slugs linked from the article eyebrow (exactly one expected)."""
    return [a or b for a, b in EYEBROW_TOPIC_RE.findall(html)]


def check_topic(slug: str, html: str, archive_html: str) -> list[str]:
    """One primary topic: eyebrow link, breadcrumb, hub card and archive section agree."""
    errors: list[str] = []
    topics = eyebrow_topics(html)
    if len(topics) != 1:
        return [f"{slug}: expected one eyebrow-topic link to /insights/topics/<hub>/, found {len(topics)}"]
    hub = topics[0]
    hub_page = TOPICS_DIR / hub / "index.html"
    if not hub_page.exists():
        return [f"{slug}: eyebrow topic {hub!r} has no hub page at site/insights/topics/{hub}/"]
    nav_inner = find_breadcrumb_block(html) or ""
    items = parse_visible_breadcrumb(nav_inner)
    if len(items) == 4 and items[2]["href"] != f"/insights/topics/{hub}/":
        errors.append(f"{slug}: breadcrumb topic {items[2]['href']!r} differs from eyebrow topic {hub!r}")
    hub_html = hub_page.read_text(encoding="utf-8")
    if not re.search(rf'<a\b[^>]*href="/insights/{re.escape(slug)}/"[^>]*class="[^"]*\binsight-card-link\b', hub_html):
        errors.append(f"{slug}: primary topic hub {hub!r} has no insight card for it")
    section = None
    for m in re.finditer(r'<div class="cards-section" id="([a-z0-9-]+)">', archive_html):
        end = archive_html.find('<div class="cards-section"', m.end())
        if f'href="/insights/{slug}/"' in archive_html[m.end(): end if end != -1 else len(archive_html)]:
            section = m.group(1)
            break
    if section != hub:
        errors.append(f"{slug}: archive card is in section {section!r}, expected primary topic {hub!r}")
    return errors


def check_breadcrumb(slug: str, html: str) -> list[str]:
    """Verify visible breadcrumb nav follows Home -> Insights -> topic -> article."""
    errors: list[str] = []
    nav_inner = find_breadcrumb_block(html)
    if nav_inner is None:
        errors.append(
            f'Missing breadcrumb nav block in {slug}: expected '
            f'<nav class="breadcrumb-nav"> with Home -> Insights -> topic -> article'
        )
        return errors

    items = parse_visible_breadcrumb(nav_inner)
    if len(items) != 4:
        errors.append(
            f"Breadcrumb in {slug} has {len(items)} items, expected 4 "
            f"(Home, Insights, topic, article)"
        )
        return errors

    if items[0]["href"] != "/":
        errors.append(
            f"Breadcrumb item 1 in {slug} should link to /, "
            f"found href={items[0]['href']!r}"
        )
    if items[1]["href"] != "/insights/":
        errors.append(
            f"Breadcrumb item 2 in {slug} should link to /insights/, "
            f"found href={items[1]['href']!r}"
        )
    if not re.fullmatch(r"/insights/topics/[a-z0-9-]+/", items[2]["href"] or ""):
        errors.append(
            f"Breadcrumb item 3 in {slug} should link to its topic hub "
            f"/insights/topics/<hub>/, found href={items[2]['href']!r}"
        )
    if not items[3]["is_current"] and items[3]["href"] is not None:
        errors.append(
            f"Breadcrumb item 4 in {slug} should be the current page "
            f"(no <a> or aria-current); found a link to {items[3]['href']!r}"
        )
    return errors


def check_breadcrumb_jsonld(slug: str, blocks: list[dict], topic: str | None = None) -> list[str]:
    """Verify a BreadcrumbList JSON-LD entry matches Home -> Insights -> topic -> article."""
    errors: list[str] = []
    bcs = [b for b in blocks if b.get("@type") == "BreadcrumbList"]
    if not bcs:
        errors.append(f"BreadcrumbList JSON-LD missing from {slug}")
        return errors
    if len(bcs) > 1:
        errors.append(
            f"BreadcrumbList JSON-LD appears {len(bcs)} times in {slug}; expected exactly 1"
        )

    bc = bcs[0]
    items = bc.get("itemListElement", [])
    if len(items) != 4:
        errors.append(
            f"BreadcrumbList in {slug} has {len(items)} itemListElement entries, "
            f"expected 4"
        )
        return errors

    expected = [
        (1, f"{SITE_BASE}/"),
        (2, f"{SITE_BASE}/insights/"),
        (3, f"{SITE_BASE}/insights/topics/{topic}/" if topic else items[2].get("item")),
        (4, article_canonical_url(slug)),
    ]
    for pos, want_url in expected:
        item = items[pos - 1]
        got_pos = item.get("position")
        got_url = item.get("item")
        if got_pos != pos:
            errors.append(
                f"BreadcrumbList item {pos} in {slug} has position={got_pos!r}, "
                f"expected {pos}"
            )
        if got_url != want_url:
            errors.append(
                f"BreadcrumbList item {pos} in {slug} item should be {want_url!r}, "
                f"found {got_url!r}"
            )
    return errors


def check_article_schema(slug: str, blocks: list[dict]) -> list[str]:
    """Verify a TechArticle/Article JSON-LD entry has matching url and headline."""
    errors: list[str] = []
    articles = [b for b in blocks if b.get("@type") in ("TechArticle", "Article")]
    if not articles:
        errors.append(
            f"TechArticle/Article JSON-LD missing from {slug}: add a schema.org "
            f"TechArticle entry with url and headline"
        )
        return errors
    if len(articles) > 1:
        errors.append(
            f"TechArticle/Article JSON-LD appears {len(articles)} times in {slug}; "
            f"expected exactly 1"
        )

    art = articles[0]
    want_url = article_canonical_url(slug)
    got_url = art.get("url")
    if got_url != want_url:
        errors.append(
            f"TechArticle url in {slug} should be {want_url!r}, found {got_url!r}"
        )
    headline = art.get("headline")
    if not (isinstance(headline, str) and headline.strip()):
        errors.append(f"TechArticle headline missing or empty in {slug}")
    return errors


def hub_haspart_slugs() -> set[str]:
    """Slugs that a CollectionPage JSON-LD claims as a part, across the archive
    and homepage. The authoritative full hasPart lives on the /all/ archive; the
    homepage may list only the curated subset."""
    slugs: set[str] = set()
    for surface in (ARCHIVE, HUB):
        if not surface.exists():
            continue
        try:
            html = surface.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for node in jsonld_blocks(html):
            if node.get("@type") != "CollectionPage":
                continue
            for part in node.get("hasPart", []) or []:
                url = part.get("url", "") if isinstance(part, dict) else ""
                m = re.match(r"https://mnemehq\.com/insights/([^/]+)/", url)
                if m and m.group(1) not in NON_ARTICLE_DIRS:
                    slugs.add(m.group(1))
    return slugs


_ARCHIVE_HTML: str | None = None


def _archive_html() -> str:
    global _ARCHIVE_HTML
    if _ARCHIVE_HTML is None:
        _ARCHIVE_HTML = ARCHIVE.read_text(encoding="utf-8") if ARCHIVE.exists() else ""
    return _ARCHIVE_HTML


def incoming_link_pages(slug: str) -> list[Path]:
    """Find every site/**.html that contains /insights/<slug>/, excluding the article itself."""
    needle = f"/insights/{slug}/"
    article_dir = INSIGHTS_DIR / slug
    hits: list[Path] = []
    for path in SITE_DIR.rglob("*.html"):
        # Skip the article's own files
        try:
            path.relative_to(article_dir)
            continue
        except ValueError:
            pass
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        if needle in text:
            hits.append(path)
    return hits


def expected_card(slug: str, manifest: dict) -> str:
    """OG card filename for an insight: the manifest's per-record ``card``
    override (PUBLISHING.md:105 versioning), else the og-v2.png default."""
    record = manifest.get(f"insights/{slug}/") or {}
    return record.get("card", og_manifest.DEFAULT_CARD)


_MANIFEST: dict | None = None


def _manifest() -> dict:
    global _MANIFEST
    if _MANIFEST is None:
        _MANIFEST = og_manifest.load(og_manifest.REPO / "site" / "og" / "cards.yaml")
    return _MANIFEST


def check_slug(
    slug: str,
    sitemap_set: set[str],
    hub_card_set: set[str],
    hub_haspart_set: set[str],
) -> list[str]:
    """Return a list of error messages for this slug (empty = clean)."""
    errors: list[str] = []
    article_dir = INSIGHTS_DIR / slug
    article_path = article_dir / "index.html"
    rel = f"site/insights/{slug}/"

    # 1. sitemap
    if slug not in sitemap_set:
        errors.append(f"Missing sitemap entry for {rel}")

    # 2. hub card
    if slug not in hub_card_set:
        errors.append(f"Missing insights index card for {slug}")

    # 3. the manifest's OG card (og-v2.png unless overridden) is present
    card = expected_card(slug, _manifest())
    og_path = article_dir / card
    if not og_path.exists():
        errors.append(f"Missing {card} for {rel}")

    # 4. og:image / twitter:image point to existing PNGs
    try:
        html = article_path.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError) as exc:
        errors.append(f"Could not read {article_path.relative_to(REPO_ROOT)}: {exc}")
        return errors

    og_url, tw_url = article_meta_image_urls(html)
    for label, url in (("og:image", og_url), ("twitter:image", tw_url)):
        if url is None:
            errors.append(f"{label} meta tag missing in {rel}")
            continue
        local = site_url_to_local_path(url)
        if local is None:
            errors.append(
                f"{label} for {slug} points off-site ({url}); expected a mnemehq.com PNG"
            )
            continue
        if not local.exists():
            errors.append(
                f"{label} for {slug} points to a PNG that does not exist: {url}"
            )

    # 5. at least one incoming internal link from another site page
    incoming = incoming_link_pages(slug)
    if not incoming:
        errors.append(f"No incoming internal links found for {slug}")

    # 6. visible breadcrumb
    errors.extend(check_breadcrumb(slug, html))

    # 7. BreadcrumbList + TechArticle JSON-LD
    blocks = jsonld_blocks(html)
    topics = eyebrow_topics(html)
    errors.extend(check_breadcrumb_jsonld(slug, blocks, topics[0] if len(topics) == 1 else None))
    errors.extend(check_article_schema(slug, blocks))

    # 7b. one primary topic, consistent across eyebrow, breadcrumb, hub and archive
    errors.extend(check_topic(slug, html, _archive_html()))

    # 8. hub CollectionPage hasPart includes this slug
    if slug not in hub_haspart_set:
        errors.append(
            f"Missing hub CollectionPage hasPart entry for {slug}: add "
            f'{{"@type": "Article", "name": "<title>", '
            f'"url": "{article_canonical_url(slug)}"}} to the hasPart array '
            f"in site/insights/index.html"
        )

    # 9. inline body links must be styled (accessibility): an unstyled <a> in the
    #    article body falls back to the browser-default blue (~2:1 contrast on the
    #    #0c0c0d background — a WCAG fail). Require a `.article-body a` color rule.
    if not re.search(r"\.article-body a\s*\{[^}]*color\s*:", html):
        errors.append(
            f"Inline body links not styled in {slug}: add a "
            f"`.article-body a {{ color: #8be0c8; ... }}` rule. Unstyled links render "
            f"the inaccessible browser-default blue on the dark background."
        )
    # 9b. that rule, and all paragraph and heading spacing, only reaches prose
    #     inside an .article-body element.
    errors.extend(check_article_body(slug, html))

    # 9c. wide tables and code blocks scroll on phones through the shared stylesheet
    errors.extend(check_insight_stylesheet(slug, html))

    # 10. contextual CTA placement and tracking (docs/site/cta-system.md):
    #     it follows the prose, so it sits before the FAQ, and every link in it
    #     carries data-cta-intent so cta_click can report it.
    errors.extend(check_context_cta(slug, html))

    # 12. mid-article CTA band (templates/cta-components.html, component 4).
    #     new_article.py stamps it; this catches pages built any other way.
    if 'class="cta-band"' not in html:
        errors.append(
            f"No mid-article CTA band in {slug}: "
            f"run python scripts/insert_mid_cta_band.py --write"
        )

    return errors


def check_article_body(slug: str, html: str) -> list[str]:
    """The prose sits in an .article-body element, and <article> and <main> close
    before the site footer."""
    errors: list[str] = []
    fix = "run python scripts/wrap_article_body.py --write"
    start = html.find("<body")
    body = html[start:] if start != -1 else html
    if not BODY_ELEMENT.search(body):
        errors.append(
            f"No article-body element in {slug}: the prose loses its paragraph and "
            f"heading spacing; {fix}"
        )
    footer = body.find("<footer style=")
    content = body[:footer] if footer != -1 else body
    for tag in ("</article>", "</main>"):
        if tag not in content:
            errors.append(
                f"No {tag} before the site footer in {slug}: the footer is laid out "
                f"inside the article; {fix}"
            )
    return errors


def check_insight_stylesheet(slug: str, html: str) -> list[str]:
    """The article links the current shared stylesheet, not an older version."""
    if f'href="{INSIGHT_CSS_HREF}"' in html:
        return []
    return [
        f"{INSIGHT_CSS_HREF} not linked in {slug}: wide tables and code blocks would be "
        f"cut off on phones; run python scripts/link_insight_editorial.py --write"
    ]


def stylesheet_errors(css: str) -> list[str]:
    """The shared stylesheet still makes tables and code blocks scroll."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.DOTALL)
    return [
        f"{INSIGHT_CSS_HREF} has no `.article-body {tag} {{ ... overflow-x: auto }}` rule: "
        f"wide {label} would be cut off on phones"
        for tag, label in (("table", "tables"), ("pre", "code blocks"))
        if not re.search(rf"\.article-body {tag}\s*\{{[^}}]*overflow-x:\s*auto", css)
    ]


def check_context_cta(slug: str, html: str) -> list[str]:
    errors: list[str] = []
    i = html.find(CONTEXT_CTA_MARKER)
    if i == -1:
        return errors  # absence is a slug_warnings() warning, not an error
    faq = html.find('class="article-faq"')
    if faq != -1 and i > faq:
        errors.append(
            f"Contextual CTA in {slug} sits after the FAQ; move it to the end of the "
            f"prose (python scripts/sweep_context_cta_placement.py --write)"
        )
    start = html.rfind("<", 0, i)
    tag = re.match(r"<(\w+)", html[start:]).group(1)
    depth, end = 0, len(html)
    for m in re.finditer(rf"<(/?){tag}\b[^>]*>", html[start:]):
        depth += -1 if m.group(1) else 1
        if depth == 0:
            end = start + m.end()
            break
    for a in re.findall(r"<a\s[^>]*>", html[start:end]):
        if "data-cta-intent" not in a:
            errors.append(
                f"Untracked link in the contextual CTA of {slug}: add data-cta-intent, "
                f"data-cta-position and data-cta-component "
                f"(python scripts/sweep_context_cta_placement.py --write)"
            )
            break
    return errors


# /audit/ joined the funnel with the Wave 1 CTA routing (sweep_audit_cta.py):
# it is the primary conversion target on problem-awareness articles and the
# secondary on developer/evaluation ones, so a page whose only in-body funnel
# link is the Audit is correctly routed, not unrouted.
FUNNEL_RE = re.compile(r'href="/(?:pilot|demo|use-cases|compare|audit)/')

# Every article carries a topic-matched contextual conversion CTA, inserted by
# scripts/insert_contextual_ctas.py and marked with this attribute.
CONTEXT_CTA_MARKER = 'data-mneme-cta="context"'


def inbound_counts(slugs: list[str]) -> dict[str, int]:
    """One pass over site/**.html: count distinct pages linking to each
    /insights/<slug>/ (excluding the article's own index.html). Mesh warning."""
    slug_set = set(slugs)
    refs: dict[str, set[str]] = {s: set() for s in slugs}
    for path in SITE_DIR.rglob("*.html"):
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        is_article_index = path.name == "index.html" and path.parent.name in slug_set
        for s in set(re.findall(r'/insights/([^/"]+)/', text)):
            if s in slug_set and not (is_article_index and path.parent.name == s):
                refs[s].add(str(path))
    return {s: len(v) for s, v in refs.items()}


def article_region(html: str) -> str:
    """The article's own content, excluding the global nav and site footer, so
    funnel/CTA checks don't trivially pass on the footer's nav links."""
    m = re.search(r"<article\b.*?</article>", html, re.DOTALL)
    if m:
        return m.group(0)
    # Older template variant: content lives in <div class="article-wrap"> with
    # no <article> wrapper. Slice from there to the global site <footer style=…>.
    start = html.find('class="article-wrap"')
    if start == -1:
        return ""
    end = html.find("<footer style=", start)
    return html[start:end] if end != -1 else html[start:]


def slug_warnings(slug: str, html: str, inbound: int) -> list[str]:
    """Non-blocking quality warnings: mesh depth and in-body funnel link."""
    warns: list[str] = []
    if inbound < 3:
        warns.append(
            f"under-meshed: only {inbound} inbound internal link(s) "
            f"(aim for >= 3 reciprocal related-essays links)"
        )
    region = article_region(html)
    if not FUNNEL_RE.search(region):
        warns.append(
            "no in-body funnel link (/pilot, /demo, /use-cases, /compare, or /audit) "
            "beyond the global nav and GitHub CTA"
        )
    if CONTEXT_CTA_MARKER not in region:
        warns.append(
            "no topic-matched contextual CTA in the article body "
            "(run scripts/insert_contextual_ctas.py)"
        )
    return warns


def check_toc(slug: str, html: str) -> list[str]:
    """Every "In this article" link must land on a heading id on the page, so a
    renamed or removed section cannot leave a dead entry behind."""
    m = re.search(r'<nav class="toc".*?</nav>', html, re.DOTALL)
    if not m:
        return []
    ids = set(re.findall(r'\bid="([^"]+)"', html))
    return [
        f'Contents box in {slug} links to #{a}, which no element on the page has: '
        f"update the entry to match the renamed heading, or delete the box and run "
        f"python scripts/insert_insight_toc.py --write"
        for a in re.findall(r'href="#([^"]+)"', m.group(0)) if a not in ids
    ]


# Diagrams (docs/site/insight-publishing-contract.md, check 11). An inline <svg>
# in the article body is a diagram unless it is a decorative icon marked
# aria-hidden="true". A diagram either reuses a canonical primitive from
# site/assets/css/diagrams-v2.css (HTML and CSS, so no <svg>) or is a documented
# exception in DIAGRAM_EXCEPTIONS, keyed by page and aria-label.

DIAGRAM_REUSE = ("existing-primitive", "shared-pattern", "bespoke")
MIN_RATIONALE = 20
SVG_OPEN_RE = re.compile(r"<svg\b([^>]*)>", re.IGNORECASE)
PRIMITIVE_RE = re.compile(r'class="[^"]*\bmneme-diagram\b')
DIAGRAMS_CSS_RE = re.compile(r'<link\b[^>]*href="/assets/css/diagrams(?:-v\d+)?\.css(?:\?[^"]*)?"')


def _norm_label(label: str) -> str:
    return re.sub(r"\s+", " ", unescape(label)).strip()


def article_diagrams(html: str) -> list[str | None]:
    """The normalized aria-label of each inline diagram <svg> in the article body,
    in page order; None for a diagram without one."""
    labels: list[str | None] = []
    for m in SVG_OPEN_RE.finditer(article_region(html)):
        attrs = m.group(1)
        if re.search(r'\baria-hidden\s*=\s*"true"', attrs):
            continue
        label = re.search(r'\baria-label\s*=\s*"([^"]*)"', attrs)
        labels.append((_norm_label(label.group(1)) if label else "") or None)
    return labels


def check_diagrams(slug: str, html: str, registered: list[str]) -> list[str]:
    """Each inline diagram is a documented exception and each exception for this
    page still matches a diagram; primitive markup needs the primitives stylesheet."""
    errors: list[str] = []
    expected = {_norm_label(label) for label in registered}
    seen: set[str] = set()
    for label in article_diagrams(html):
        if label is None:
            errors.append(
                f'Inline diagram <svg> in {slug} has no aria-label: give it role="img" and an '
                f'aria-label, or mark a decorative icon aria-hidden="true"'
            )
        elif label in seen:
            errors.append(f"Two inline diagrams in {slug} share the aria-label {label!r}; give each its own")
        else:
            seen.add(label)
            if label not in expected:
                errors.append(
                    f"Unregistered inline diagram in {slug}: {label!r}. Reuse a primitive from "
                    f"site/assets/css/diagrams-v2.css, or document the exception in "
                    f"docs/site/insight-diagram-exceptions.json "
                    f"(docs/site/insight-publishing-contract.md, check 11)"
                )
    for label in sorted(expected - seen):
        errors.append(
            f"Stale diagram exception for {slug}: no inline diagram is labelled {label!r}; "
            f"remove the entry or update its label"
        )
    if PRIMITIVE_RE.search(article_region(html)) and not DIAGRAMS_CSS_RE.search(html):
        errors.append(f"{slug} uses diagram primitive markup but does not link /assets/css/diagrams-v2.css")
    return errors


def load_diagram_exceptions(path: Path = DIAGRAM_EXCEPTIONS) -> object:
    """Parse the exceptions registry; ValueError if it is missing or not JSON."""
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise ValueError(f"{path.name} is missing; it lists the documented inline-diagram exceptions") from None
    except json.JSONDecodeError as exc:
        raise ValueError(f"{path.name} is not valid JSON: {exc}") from None


def check_diagram_registry(registry: object, slugs: set[str]) -> list[str]:
    """Schema errors in the exceptions registry, and entries for pages that are not
    insight articles. Whether an entry still matches a diagram is check_diagrams'."""
    if not (
        isinstance(registry, dict)
        and isinstance(registry.get("patterns"), dict)
        and isinstance(registry.get("exceptions"), list)
    ):
        return ['expected a JSON object with a "patterns" object and an "exceptions" list']
    errors: list[str] = []
    patterns = registry["patterns"]
    for name, pattern in patterns.items():
        if not isinstance(pattern, dict) or pattern.get("reuse") not in DIAGRAM_REUSE:
            errors.append(f'pattern {name!r}: "reuse" must be one of {", ".join(DIAGRAM_REUSE)}')
            continue
        if not str(pattern.get("note") or "").strip():
            errors.append(f'pattern {name!r}: "note" is empty')
        primitive = str(pattern.get("primitive") or "")
        if pattern["reuse"] == "existing-primitive" and not primitive.startswith("mneme-diagram--"):
            errors.append(f'pattern {name!r}: name the primitive it redraws in "primitive" (mneme-diagram--...)')
    seen: set[tuple[str, str]] = set()
    for n, entry in enumerate(registry["exceptions"], 1):
        if not isinstance(entry, dict):
            errors.append(f"exception {n}: expected a JSON object")
            continue
        page, label, pattern = entry.get("page"), entry.get("label"), entry.get("pattern")
        where = f"exception {n} ({page}: {str(label)[:50]!r})"
        if not isinstance(page, str) or page not in slugs:
            errors.append(f"{where}: {page!r} is not an insight article")
        if not isinstance(label, str) or not label.strip():
            errors.append(f'{where}: "label" must be the diagram\'s aria-label')
        elif isinstance(page, str):
            key = (page, _norm_label(label))
            if key in seen:
                errors.append(f"{where}: duplicates an earlier entry")
            seen.add(key)
        if not isinstance(pattern, str) or pattern not in patterns:
            errors.append(f"{where}: unknown pattern {pattern!r}")
        if len(str(entry.get("rationale") or "").strip()) < MIN_RATIONALE:
            errors.append(
                f'{where}: "rationale" must say why no primitive fits (at least {MIN_RATIONALE} characters)'
            )
    return errors


def registered_diagram_labels(registry: object) -> dict[str, list[str]]:
    """Exception labels grouped by page, skipping malformed entries (which
    check_diagram_registry reports) so a bad registry cannot crash the run."""
    out: dict[str, list[str]] = {}
    entries = registry.get("exceptions") if isinstance(registry, dict) else None
    for entry in entries if isinstance(entries, list) else []:
        if isinstance(entry, dict) and isinstance(entry.get("page"), str) and isinstance(entry.get("label"), str):
            out.setdefault(entry["page"], []).append(entry["label"])
    return out


def main() -> int:
    if not HUB.exists():
        print(f"ERROR  Hub not found: {HUB}", file=sys.stderr)
        return 1
    if not SITEMAP.exists():
        print(f"ERROR  Sitemap not found: {SITEMAP}", file=sys.stderr)
        return 1

    slugs = article_slugs()
    sitemap_set = sitemap_slugs()
    hub_card_set = hub_card_slugs()
    hub_haspart_set = hub_haspart_slugs()

    try:
        diagram_registry = load_diagram_exceptions()
        registry_errors = check_diagram_registry(diagram_registry, set(slugs))
    except ValueError as exc:
        diagram_registry, registry_errors = {}, [str(exc)]
    diagram_labels = registered_diagram_labels(diagram_registry)

    all_errors: dict[str, list[str]] = {}
    for slug in slugs:
        errs = check_slug(slug, sitemap_set, hub_card_set, hub_haspart_set)
        page = INSIGHTS_DIR / slug / "index.html"
        if page.exists():
            page_html = page.read_text(encoding="utf-8")
            errs += check_toc(slug, page_html)
            errs += check_diagrams(slug, page_html, diagram_labels.get(slug, []))
        if errs:
            all_errors[slug] = errs

    total_errors = sum(len(v) for v in all_errors.values())

    # Non-blocking quality warnings: mesh depth + in-body funnel link.
    inbound = inbound_counts(slugs)
    warnings: dict[str, list[str]] = {}
    for slug in slugs:
        try:
            html = (INSIGHTS_DIR / slug / "index.html").read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        w = slug_warnings(slug, html, inbound.get(slug, 0))
        if w:
            warnings[slug] = w

    if warnings:
        nwarn = sum(len(v) for v in warnings.values())
        print(
            f"WARN  {len(warnings)}/{len(slugs)} insight articles have quality "
            f"warnings ({nwarn}); non-blocking (mesh / funnel guidance)."
        )
        for slug in sorted(warnings):
            print(f"  {slug}/")
            for msg in warnings[slug]:
                print(f"    - {msg}")
        print()

    if registry_errors:
        print(
            f"FAIL  docs/site/insight-diagram-exceptions.json has {len(registry_errors)} "
            f"error(s); see docs/site/insight-publishing-contract.md, check 11.",
            file=sys.stderr,
        )
        for msg in registry_errors:
            print(f"    - {msg}", file=sys.stderr)
        print(file=sys.stderr)

    if total_errors:
        print(
            f"FAIL  {len(all_errors)}/{len(slugs)} insight articles failed publishing "
            f"checks ({total_errors} error(s)). Each new insight requires explicit "
            f"registration; see docs/site/insight-publishing-contract.md.",
            file=sys.stderr,
        )
        print(file=sys.stderr)
        for slug in sorted(all_errors):
            print(f"  {slug}/", file=sys.stderr)
            for msg in all_errors[slug]:
                print(f"    - {msg}", file=sys.stderr)

    css_errors = (stylesheet_errors(INSIGHT_CSS.read_text(encoding="utf-8"))
                  if INSIGHT_CSS.exists() else [f"{INSIGHT_CSS_HREF} does not exist"])
    for msg in css_errors:
        print(f"FAIL  {msg}", file=sys.stderr)

    if total_errors or registry_errors or css_errors:
        return 1

    n_diagrams = sum(len(v) for v in diagram_labels.values())
    print(f"OK  {len(slugs)} insight articles fully registered.")
    print(
        f"OK  {n_diagrams} inline diagrams in article bodies, each a documented exception "
        f"in docs/site/insight-diagram-exceptions.json."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
