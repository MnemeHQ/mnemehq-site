"""The use-case hub links every use-case page once and keeps its anchors.

A collection with four or more pages also has a sub-hub at /use-cases/<collection>/ that
shows those pages as cards. Sub-hubs are indexes, not use-case pages.
"""
import json, re
from html import unescape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "site" / "use-cases"
HUB = (ROOT / "index.html").read_text(encoding="utf-8")
SUB_HUBS = ("ai-coding-workflows", "architecture-decisions", "platform-data-ui-standards",
            "security")
SLUGS = sorted(p.parent.name for p in ROOT.glob("*/index.html") if p.parent.name not in SUB_HUBS)
LINK_RE = re.compile(r'<a href="/use-cases/([a-z0-9-]+)/" class="collection-link">(.*?)</a>')
CARD_RE = re.compile(
    r'<a href="/use-cases/([a-z0-9-]+)/" class="case-card-link">.*?<h2>(.*?)</h2>\s*<p>(.*?)</p>', re.S)
BLOCKS = re.findall(r'<section class="case-card collection[^"]*".*?</section>', HUB, re.S)


def collection_page(html):
    nodes = [n for b in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)
             for n in (lambda d: d.get("@graph", [d]))(json.loads(b))]
    return next(n for n in nodes if n.get("@type") == "CollectionPage")


def listed(html):
    return {re.search(r"/use-cases/([a-z0-9-]+)/", i["url"])[1]: i
            for i in collection_page(html)["mainEntity"]["itemListElement"]}


def test_each_page_has_exactly_one_link():
    assert sorted(slug for slug, _ in LINK_RE.findall(HUB)) == SLUGS


def test_itemlist_lists_every_page():
    assert sorted(listed(HUB)) == SLUGS
    assert collection_page(HUB)["mainEntity"]["numberOfItems"] == len(SLUGS)


def test_itemlist_matches_the_links():
    assert {s: i["name"] for s, i in listed(HUB).items()} == {s: unescape(t) for s, t in LINK_RE.findall(HUB)}


def test_anchors():
    for anchor in ("use-cases", "benefits", "by-industry", "by-problem", "architecture-decisions",
                   "agentic-development", "security", "modernization", "platform-infrastructure"):
        assert f'id="{anchor}"' in HUB


def test_collections_of_four_or_more_link_to_a_sub_hub():
    linked = []
    for block in BLOCKS:
        more = re.findall(r'<a href="/use-cases/([a-z0-9-]+)/" class="collection-all">All ', block)
        assert bool(more) == (len(LINK_RE.findall(block)) >= 4), block[:120]
        linked += more
    assert sorted(linked) == sorted(SUB_HUBS)


def test_each_sub_hub_shows_the_pages_of_its_collection():
    hub_items = listed(HUB)
    for block in BLOCKS:
        more = re.search(r'<a href="/use-cases/([a-z0-9-]+)/" class="collection-all">', block)
        if not more:
            continue
        page = (ROOT / more[1] / "index.html").read_text(encoding="utf-8")
        cards = {s: (unescape(t), unescape(d)) for s, t, d in CARD_RE.findall(page)}
        assert list(cards) == [s for s, _ in LINK_RE.findall(block)]
        assert list(listed(page)) == list(cards)
        for slug, (title, desc) in cards.items():
            assert (title, desc) == (hub_items[slug]["name"], hub_items[slug]["description"])
            assert listed(page)[slug]["name"] == title


def test_collection_name_matches_the_hero_eyebrow():
    assert collection_page(HUB)["name"] == unescape(re.search(r'<div class="hero-tag">(.*?)</div>', HUB)[1])
