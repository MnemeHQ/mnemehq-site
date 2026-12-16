"""The use-case hub links every use-case page once and keeps its anchors."""
import json, re
from html import unescape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "site" / "use-cases"
HUB = (ROOT / "index.html").read_text(encoding="utf-8")
SLUGS = sorted(p.parent.name for p in ROOT.glob("*/index.html"))

def test_each_page_has_exactly_one_card():
    assert sorted(re.findall(r'<a href="/use-cases/([a-z0-9-]+)/" class="case-card-link"', HUB)) == SLUGS

def test_itemlist_lists_every_page():
    blocks = [json.loads(b) for b in re.findall(r'<script type="application/ld\+json">(.*?)</script>', HUB, re.S)]
    nodes = [n for b in blocks for n in b.get("@graph", [b])]
    page = next(n for n in nodes if n.get("@type") == "CollectionPage")
    assert sorted(set(re.findall(r"/use-cases/([a-z0-9-]+)/", json.dumps(page["mainEntity"])))) == SLUGS

def test_anchors():
    for anchor in ("use-cases", "benefits", "by-industry", "by-problem", "architecture-decisions",
                   "agentic-development", "security", "modernization", "platform-infrastructure"):
        assert f'id="{anchor}"' in HUB

def test_itemlist_matches_the_cards():
    nodes = [n for b in re.findall(r'<script type="application/ld\+json">(.*?)</script>', HUB, re.S)
             for n in (lambda d: d.get("@graph", [d]))(json.loads(b))]
    page = next(n for n in nodes if n.get("@type") == "CollectionPage")
    listed = {re.search(r"/use-cases/([a-z0-9-]+)/", i["url"])[1]: (i["name"], i["description"])
              for i in page["mainEntity"]["itemListElement"]}
    cards = {
        m[1]: (unescape(m[2]), unescape(m[3]))
        for m in re.finditer(r'<a href="/use-cases/([a-z0-9-]+)/" class="case-card-link">.*?<h4>(.*?)</h4>\s*<p>(.*?)</p>', HUB, re.S)
    }
    assert listed == cards

def test_collection_name_matches_the_hero_eyebrow():
    nodes = [n for b in re.findall(r'<script type="application/ld\+json">(.*?)</script>', HUB, re.S)
             for n in (lambda d: d.get("@graph", [d]))(json.loads(b))]
    page = next(n for n in nodes if n.get("@type") == "CollectionPage")
    assert page["name"] == unescape(re.search(r'<div class="hero-tag">(.*?)</div>', HUB)[1])
