# Insight publishing contract

Adding a new article under `site/insights/<slug>/index.html` is **not enough on its own**. The publishing pipeline does not auto-discover new articles. Each one requires explicit registration in four places. CI enforces this via `scripts/check_insights.py` (see `.github/workflows/check-insights.yml`).

## Information architecture (since the 2026-06 overhaul)

The Insights section has three kinds of index surface:

- **`/insights/`** — a **curated editorial homepage**: one manually selected featured article, six automatically synchronized latest articles, the topic-hub cards (seven hubs), a few foundational pieces, and a "View all insights" CTA. It is *not* required to card every article.
- **`/insights/all/`** — the **canonical full archive**. Every article has a card here, and the authoritative `CollectionPage.hasPart` (the complete list) lives here.
- **`/insights/topics/<hub>/`** — seven **topic hubs** (`architectural-governance`, `architectural-drift-prevention`, `architectural-intent`, `ai-coding-agents`, `agent-infrastructure`, `engineering-performance`, `software-migrations-modernization`; the directories under `site/insights/topics/` are authoritative), each with an intro, a cornerstone, and a curated supporting set.

A slug is "registered" if it is carded on **at least one approved index surface** — the archive or a topic hub. `check_insights.py` scans all surfaces and treats `all/` and `topics/` as index surfaces, never as article slugs.

## What the contract requires

For every `site/insights/<slug>/index.html`, the following must all be true:

**Registration**

1. **Sitemap entry** — a `<url><loc>https://mnemehq.com/insights/<slug>/</loc>...</url>` block in [`site/sitemap.xml`](../../site/sitemap.xml).
2. **Index card** — an `<a href="/insights/<slug>/" class="insight-card-link">...</a>` card on at least one approved index surface: the archive [`site/insights/all/index.html`](../../site/insights/all/index.html) or a topic hub under `site/insights/topics/<hub>/index.html`. (Featuring it on the curated homepage is optional.)
3. **Local OG image** — `og-v2.png` co-located in the article directory: `site/insights/<slug>/og-v2.png`.
4. **OG meta tags resolve** — both `<meta property="og:image">` and `<meta name="twitter:image">` in the article must point to a PNG file that actually exists under `site/`.
5. **At least one incoming internal link** — at least one other HTML file under `site/` must link to `/insights/<slug>/`. The index card from check (2) satisfies this; reciprocal links from related articles are recommended for SEO depth.

**Breadcrumb**

6. **Visible breadcrumb nav** — `<nav class="breadcrumb-nav">` block with exactly three `<li>` items: `Home` linking to `/`, `Insights` linking to `/insights/`, and the current page (no `<a>` or `aria-current="page"`).
7. **BreadcrumbList JSON-LD** — a `schema.org` `BreadcrumbList` entry whose `itemListElement` has 3 items at positions 1, 2, 3 with `item` URLs matching `https://mnemehq.com/`, `https://mnemehq.com/insights/`, and `https://mnemehq.com/insights/<slug>/`.

**Article schema**

8. **TechArticle/Article JSON-LD** — exactly one `schema.org` `TechArticle` (or `Article`) entry with `url` matching `https://mnemehq.com/insights/<slug>/` and a non-empty `headline`.

**Hub schema**

9. **CollectionPage hasPart entry** — the slug must appear in the `hasPart` array of a `CollectionPage` JSON-LD on the **archive** (`/insights/all/`) or homepage. The archive carries the authoritative full list. The visible card (check 2) and the `hasPart` entry are checked independently; both must be present.

**Content type**

10. **One canonical content type** — the article's eyebrow (`<a class="eyebrow-tag">`, linking to `/insights/research/` for Research and Report Response, otherwise to the archive filtered to the public type), its `article:section` meta, every card that links to it (archive, homepage, topic hubs), and the archive filter's `TYPE_LABELS` in `site/assets/js/insights-catalog-v3.js` all carry the same label, and it is one of:

    | Label | Public type in the archive filter | Use when the article's primary object is |
    |---|---|---|
    | `Analysis` | Analysis | a named external development: a launch, product, company move, incident or metric, or a named law or person the article applies |
    | `Research` | Research & reports | an academic paper, empirical study, benchmark or experiment |
    | `Report Response` | Research & reports | a named industry report, survey, whitepaper or decision brief |
    | `Guide` | Guides | a task the reader wants to do |
    | `Concept` | Concepts & reference | a concept or term the article defines and explains |
    | `Perspective` | Perspective | Mneme's own argument or viewpoint; it may cite studies or reports, but none of them is the article's primary object |
    | `Comparison` | Product & comparison | a comparison between approaches or tools |
    | `Integration` | Product & comparison | using Mneme with a specific tool |

    Classify by the article's **primary object**, not by what it cites: an article that references a paper or report is not a Research or Report Response article unless that paper or report is what the article is about.

    **Analysis or Perspective (rule of 2026-10-14):** Analysis needs a named external anchor in the title or lede. Without one, Mneme's own argument is Perspective, however analytical its tone. The "X is not governance" series is Perspective. An article that argues a distinction ("why X fails", "X is not Y") is Perspective, not Concept; Concept is for an article whose job is to define a term. The 2026-10-14 blind audit that set this rule is recorded in `docs/site/insight-type-audit.md`.

    Content type is not topic: topics and collections are assigned separately (topic hubs, archive sections). `scripts/new_article.py --type <label>` writes both page fields.

    Research and Report Response articles are also carded on `/insights/research/` (and nothing else is). `scripts/check_insight_types.py` (CI) enforces **consistency only**: one canonical label, identical in all four places. It cannot judge whether the label fits the article. That is a manual editorial review at publication and whenever an article's framing changes.

**Diagrams**

11. **A diagram reuses a primitive or is a documented exception** — an inline `<svg>` in the article body is a diagram unless it is a decorative icon marked `aria-hidden="true"`. A diagram either uses one of the canonical primitives in [`site/assets/css/diagrams-v2.css`](../../site/assets/css/diagrams-v2.css), which are HTML and CSS and contain no `<svg>`, or has an entry in [`docs/site/insight-diagram-exceptions.json`](insight-diagram-exceptions.json) keyed by the page slug and the diagram's exact `aria-label`, with a pattern and a rationale. `scripts/check_insights.py` (CI) fails on an unregistered or unlabelled diagram, on two diagrams sharing a label, on an exception that matches no diagram on its page, and on primitive markup without the stylesheet. The registry holds the 45 diagrams published before the rule (2026-11-13), each classified by reuse potential and ranked for consolidation. Shrink it as diagrams move to primitives; add to it only when no primitive fits.

**Article layout**

12. **The prose has its wrapper** — the article text sits in `<div class="article-body">`, which carries all paragraph, heading and list styling, and `<article>` and `<main>` close before the site footer. `scripts/new_article.py` adds both. For a page built another way, run `python scripts/wrap_article_body.py --write`.
13. **The current shared stylesheet is linked** — `site/assets/css/insight-editorial-v3.css` makes wide tables and code blocks scroll on phones; do not add per-page rules for that. A table too wide for the desktop column still needs `<div class="table-scroll">` around it; no check catches that. `python scripts/link_insight_editorial.py --write` links it and upgrades older versions.

## How to register a new insight

After writing `site/insights/<slug>/index.html`, do the following before opening the PR:

### 1. OG image

Add a record under `insights/<slug>/` in [`site/og/cards.yaml`](../../site/og/cards.yaml) (family
derives from the path, so `insights/` resolves to `editorial` automatically). Then render:

```bash
python scripts/render_og.py --strict --out site
```

Copy budgets the manifest resolver and voice lint enforce: headline target is 4-7 words, 8-10 words
warns, over 10 is a hard failure. Editorial cards carry a headline and no secondary copy at all. An
article without a manifest record fails `scripts/check_og_coverage.py` (CI), not silently falls
back to a generic card.

### 2. Sitemap

Append a `<url>` block to `site/sitemap.xml`:

```xml
<url>
  <loc>https://mnemehq.com/insights/<slug>/</loc>
  <changefreq>monthly</changefreq>
  <priority>0.8</priority>
</url>
```

### 3. Index card(s) and `hasPart`

Every insight has **one primary topic**: a hub under `site/insights/topics/<hub>/`, passed to `scripts/new_article.py --topic <hub>`, which writes the eyebrow topic link and the breadcrumb (Home › Insights › topic › article, visible and JSON-LD). Add a card to **`site/insights/all/index.html`** (the archive) in the `cards-section` whose `id` is that hub, **and** to the hub page itself (`site/insights/topics/<hub>/index.html`, card plus its `hasPart` entry). Other hubs may also list the article as a secondary topic. `scripts/check_insights.py` (CI) enforces that the eyebrow, breadcrumb, hub card and archive section agree. The 2026-10-14 assignment of all existing articles is recorded in `docs/site/insight-primary-topics.md`. Mirror the structure of neighboring cards: eyebrow tag, read time, `<h3>` title, summary `<p>`, and the `read-pill` footer. The curated homepage's six Latest cards are derived from the archive; only its single Featured card is selected manually.

**Also append a matching entry to the `hasPart` array** in the `CollectionPage` JSON-LD of `site/insights/all/index.html`. The visible card and the `hasPart` entry are checked independently — both are required.

After adding the archive card, synchronize its derived publication date from the article's canonical `article:published_time` metadata:

```bash
python scripts/sync_insights_catalog.py
```

The catalogue uses `data-published` for newest/oldest sorting and a synchronized static `<time datetime>` element for the visible date, including the no-JavaScript fallback. The same command copies the six newest archive cards into the homepage between its `sync:latest` markers and rebuilds the homepage `CollectionPage.hasPart` list from Featured, Latest, and Start here. Archive order is the deterministic tie-breaker for articles published on the same date. Do not maintain these derived surfaces by hand.

When archive membership, card copy, schema, or catalogue UI changes materially, update the archive `CollectionPage.dateModified` and its `site/sitemap.xml` `<lastmod>` to the same truthful ISO date. Do not bump them for a routine or no-op date synchronization.

```json
{"@type": "Article", "name": "Your Title", "url": "https://mnemehq.com/insights/<slug>/"}
```

### 4. Breadcrumb and article schema

Every article must include:

- A visible `<nav class="breadcrumb-nav">` block with three items: `Home -> Insights -> article`.
- A `BreadcrumbList` JSON-LD entry in `<head>` whose `itemListElement` mirrors the visible breadcrumb.
- A `TechArticle` (or `Article`) JSON-LD entry in `<head>` with `url` matching the article's canonical URL and a non-empty `headline`.

The existing article template under any recent `site/insights/<slug>/index.html` (for example, [`why-context-alone-doesnt-prevent-architectural-drift`](../../site/insights/why-context-alone-doesnt-prevent-architectural-drift/index.html)) is the canonical reference — copy its `<head>` JSON-LD and breadcrumb-nav block and substitute slug + title + headline.

### 5. Internal links

The hub card from step 3 already satisfies the "at least one incoming internal link" requirement. For SEO depth, also add reciprocal cross-links from thematically related insights (the article's own `related-essays` panel links outward; the reciprocal inward links are the high-value pairing).

### 6. Diagrams

Reuse a canonical primitive before drawing a new diagram. The four primitives (governance propagation, enforcement checkpoints, provenance chain, architectural drift cascade) live in `site/assets/css/diagrams-v2.css`. Each is embedded on its concept page (`/concepts/governance-propagation/`, `/concepts/governance-before-generation/`, `/concepts/enforcement-provenance/`, `/concepts/architectural-drift/`), and the markup contract is in [`docs/contributing/diagram-conventions.md`](https://github.com/MnemeHQ/mneme/blob/main/docs/contributing/diagram-conventions.md) in the core repo. A page that uses one links the stylesheet in its `<head>`:

```html
<link rel="stylesheet" href="/assets/css/diagrams-v2.css">
```

When no primitive fits, draw an inline `<svg role="img" aria-label="...">` and add an entry to `docs/site/insight-diagram-exceptions.json`:

```json
{
  "page": "<slug>",
  "label": "<the svg's aria-label, exactly>",
  "pattern": "<a key under the registry's patterns, such as bespoke>",
  "rationale": "<what it shows, and why no primitive fits>"
}
```

If the drawing repeats one of the registry's patterns, use that pattern: its cluster is queued for a shared primitive. A scheduled article is composed on `main` from its own directory only (the `publish-insight` skill, Stage 5), so its exception must reach `main` in a separate docs PR before the publish date. A decorative icon in the body needs `aria-hidden="true"` and no entry.

## When to publish (editorial rules)

The archive is large. Growth now comes from authority and consolidation, not raw card count. Publish a new article only when it does **at least one** of:

1. Targets a distinct commercial or category-defining query (not a near-duplicate of an existing page's intent).
2. Adds new evidence to an existing Mneme thesis.
3. Creates a credible entry point from a major report, vendor, paper, or industry development.
4. Supports a cornerstone page through internal linking.

Do **not** publish another article merely because a new company announcement can be reframed as "this also needs governance."

Before scoping a new article, run `python scripts/find_overlap.py "<title>" --keywords "<kw1>,<kw2>"` to find existing pages competing for the same query, and record the verdict in the scope brief (see the `publish-insight` skill).

Before the final write-up, every draft passes the comprehension and slop filter in that skill: a `stop-slop` score of at least 35/50, `python scripts/lint_prose.py <draft>` with zero errors, and a cold read by a reviewer who has seen only the draft. The same filter, and the claim audit, apply to every other content type too; see [Pre-merge review gates](../../PUBLISHING.md#pre-merge-review-gates-all-content) in PUBLISHING.md.

Editorial pattern for every piece:

- **News → Problem → Governance.** Never "Company X launched Y"; always "Y exposes governance challenge Z." Lead with the recognizable entity for SEO, pivot to the governance interpretation.
- **Start from the pain, not the category.** Readers search the problem, then discover the category.
- **Target engineering leaders** (CTO, VP Eng, Head of Platform, staff/principal), not individual developers. The buyer is organizational.
- **Consolidate competing intent.** When several essays compete for the same query (the "memory" family, the "review" family), give them a cornerstone parent and sharpen each one's primary keyword so they stop cannibalizing each other.
- **Answer five questions:** what changed, why it matters, what breaks, what teams should do, how governance helps. If a draft can't answer all five, it's commentary, not strategic content.
- **House voice / brand:** concrete and declarative; never the word "bottleneck"; no em dashes as connective tissue; domain is always `mnemehq.com`. See the `publish-insight` skill ([`.claude/skills/publish-insight/SKILL.md`](../../.claude/skills/publish-insight/SKILL.md)) for the full procedure, from ChatGPT scope chat to deployed article.

## Running the check locally

```bash
python scripts/sync_insights_catalog.py --check
python scripts/check_insights.py
```

Exit code is `0` if every article is fully registered, `1` if any check fails. Error messages name the failing slug and condition, e.g.:

```
  my-new-article/
    - Missing sitemap entry for site/insights/my-new-article/
    - Missing og-v2.png for site/insights/my-new-article/
    - Missing breadcrumb nav block in my-new-article: expected <nav class="breadcrumb-nav"> with Home -> Insights -> article
    - BreadcrumbList JSON-LD missing from my-new-article
    - TechArticle/Article JSON-LD missing from my-new-article: add a schema.org TechArticle entry with url and headline
    - Missing hub CollectionPage hasPart entry for my-new-article: add {"@type": "Article", "name": "<title>", "url": "https://mnemehq.com/insights/my-new-article/"} to the hasPart array in site/insights/index.html
    - No incoming internal links found for my-new-article
    - Unregistered inline diagram in my-new-article: 'Old review model against the new one'. Reuse a primitive from site/assets/css/diagrams-v2.css, or document the exception in docs/site/insight-diagram-exceptions.json (docs/site/insight-publishing-contract.md, check 11)
```

## CI behavior

`.github/workflows/check-insights.yml` runs `check_insights.py` on every PR that touches any of:

- `site/insights/**`
- `site/insights/index.html`
- `site/sitemap.xml`
- `scripts/**`
- `docs/site/insight-diagram-exceptions.json`

A failing check blocks the PR.

## What the publishing scripts do not do

- They do **not** auto-discover new articles.
- They do **not** auto-create OG templates from article HTML.
- They do **not** auto-insert sitemap entries.
- They do **not** auto-insert insights hub cards.
- They do **not** auto-insert reciprocal cross-links.

The deploy workflow (`.github/workflows/deploy-site.yml`) only uploads changed files via the cPanel API and purges the Cloudflare cache. It performs no content generation.

If automation for any of the above is desired in the future, it should be implemented as an additional script invoked from CI on a separate workflow — not bolted onto deploy.
