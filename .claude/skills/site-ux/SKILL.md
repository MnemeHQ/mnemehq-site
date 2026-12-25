---
name: site-ux
description: Use when designing, building or reviewing any visual or interactive piece of mnemehq.com (a new section, page layout, tool, calculator, checker, form, card grid, table, diagram or CTA block), when a request says "make it look good", "redesign", "improve the UX", or when the frontend-design skill is also loaded for this repository.
---

# mnemehq.com UX: extend the system, never invent one

mnemehq.com already has a design system: tokens in `site/assets/css/base.css`, a colour contract
in `docs/site/cta-system.md`, typography and diagram rules in `PUBLISHING.md`, and interaction
principles in `PUBLISHING.md`, "Interaction and UX design standards". New work reuses them. If
this file and those disagree, those win; fix this file.

## Relation to `frontend-design`

`frontend-design` (plugin skill, do not edit) asks for a bold, distinctive aesthetic direction.
On this site the direction is already chosen. Use it only for craft inside the system (spacing,
rhythm, restraint). These house rules override it:

| `frontend-design` tendency | House rule here |
|---|---|
| Pick a new palette, fonts, motif | Use the tokens and the three families below. No new hex values in page CSS except a documented beat surface. |
| Avoid "templated" numbered sections and eyebrow labels | Numbered section markers (`.layer-num` `01`, `02`... in DM Mono, sage) and uppercase DM Mono eyebrows (`.section-eyebrow`, `.hm-section-label`, `.tool-hero-tag`, `.audit-hero-tag`) are house style. Keep them. |
| Distinctive display type on headings | Instrument Serif on the hero `h1` and on long-form section heads as `base.css` sets them; never as a new display face. Subheads are Inter semibold. |
| Bold accent colour for emphasis | Colour is a role, not decoration (below). |
| Motion and scroll effects for delight | One restrained load sequence at most, and none under `prefers-reduced-motion: reduce`. |
| Illustrations and decorative SVG | Diagrams are evidence: reuse a primitive from `site/assets/css/diagrams-v2.css`. No ornament. |

## What to reuse

**Tokens** (`base.css` `:root`): `--bg #0c0c0d`, `--surface`, `--surface2`, `--border`,
`--border2`, `--text`, `--muted`, `--quiet`, `--accent` (sage), `--accent-dim`, `--teal`,
`--action` (coral), `--action-soft`, `--action-dim`. The site is dark-only.

**Colour roles** (`docs/site/cta-system.md` section 3): coral fill = the cluster's one primary
action; neutral outline = secondary; teal = tertiary link / technical path; sage = success,
evidence and status only, never a button.

**Typography** (`PUBLISHING.md`, Deploy and asset conventions): Inter body and UI, DM Mono for
code, labels, eyebrows and buttons, Instrument Serif as above.

**Components, and where to copy them from.** Only `base.css`, `integration-system-v2.css`,
`diagrams-v2.css` and `home-v2.css` are shared files. The `.tool-*`, `.result-*`, `.layer-*`,
`.audit-*` and `.pricing-*` rules live in each page's inline `<style>`: copy the rules with the
markup into the new page's `<style>`, unchanged, so every class still resolves.

| Need | Reference |
|---|---|
| Buttons, CTA band, end block, install module | `base.css`: `.cta-btn-primary`, `.cta-band`, `.cta-block-end`, `.install-module`; placement in `cta-system.md` section 4 |
| Interactive tool (input → result) | `site/tools/adr-checker/`: `.tool-form`, `.tool-error[role=alert]`, `.result-*`, focus to result title, `tool_*` events (it has no `aria-live` region yet; add one in new work) |
| Hub with grouped, numbered sections and status pills | `site/integrations/index.html`: `.layer`, `.layer-num`, `.int-card`, `.int-status`, `.status-key` |
| Detail page reading layout, callouts, proof-before-CTA | `site/assets/css/integration-system-v2.css` (Claude Code page is the reference) |
| Product/landing sections, screen previews | `site/audit/index.html`: `.audit-section`, `.screen-card`, `.works-grid` |
| Pricing cards, honest status labels, boundary table | `site/pricing/index.html`: `.pricing-card`, `.status-today` / `.status-direction`, `.table-wrap` |
| Homepage beats, verdict card, FAQ | `site/assets/css/home-v2.css` (homepage only; do not link it elsewhere) |
| Diagrams | `site/assets/css/diagrams-v2.css` primitives |
| Nav, footer, hamburger, breadcrumb, page switcher | `site/_snippets/`, synced by `scripts/sync_shared.py`; never hand-edit a page copy |

Shared-asset changes follow `PUBLISHING.md`: a changed CSS or image ships under a new filename;
a `base.css` change bumps its `?v=` on every page. Every `class=` must resolve to a rule
(`seo_check.py` `style.classes`).

## Page surface system (backgrounds and section headers)

`site/assets/css/surface-v1.css` is the shared, opt-in layer that gives pages the line field, the
photo mark and numbered section headers. It is opt-in by classes on `<body>`; nothing changes on
a page that does not link it. `python scripts/check_surface.py` fails CI when a page in a tiered
section lacks it, so a new page must be classified, not forgotten.

**Tiers** (the table lives in `scripts/check_surface.py`; `--tiers` prints it):

| Tier | Sections | Body class | What it gets |
|---|---|---|---|
| Commercial | about, audit, demo, enterprise, for, founder, integrations, pilot, platforms, pricing, tools, use-cases, works-with | `surface` (+ `surface-doc` on article-layout integration/works-with pages) | Line field, hero photo mark, numbered headers and alternating bands on `.section-wrap` pages |
| Reference | architecture, benchmark, compare, concepts, docs, qa-glossary, roadmap, security, setup, standards, supported-languages, open-source-ai-coding-agent-governance | `surface surface-flat`, plus `surface-ref` where the headings should be numbered | Line field and numbered chips on section headings; no photo mark |
| Insights listing pages | `/insights/`, `/insights/all/`, `/insights/topics/*` | `surface surface-flat` | Line field behind the hero, as on the reference hubs; no photo mark, no chips |
| None | insights articles | no class, no link | Reading-first. Never add it |
| Homepage | `/` only | `home-v2 surface-home` | Its own file, `surface-home-v1.css` (it does not link `surface-v1.css`): numbered chips on the section labels and the line field in the closing band. No photo mark: it competed with the verdict card and read as too busy |
| Open Architecture | `/open-architecture/` (generated) | `surface surface-flat` | Line field, plus the section's own `surface-oa-v1.css` (numbered chips on the methodology cards only: decision cards carry their own numbers). Set in `build_oa_profile.py`, never in the generated pages |
| Own pass | contact, privacy | n/a | Not classified yet; do not opt in ad hoc |

**To opt a new page in:**

1. Link `/assets/css/surface-v1.css?v=<current>` after `base.css`, then the tier's group file
   (`surface-commercial-v1.css`, `surface-demo-v1.css` or `surface-reference-v1.css`) if a sibling
   page does. Copy the exact `?v=` strings from a sibling; do not invent them.
2. Set the body class from the tier table. Copy the sibling's class list, not a guess.
3. Commercial pages: pick a photo from `site/assets/images/photo-*.webp` and set it in the body
   style, `style="--mark-img:url('/assets/images/photo-whiteboard.webp')"`. Use a different photo
   from the sibling pages in the same section where you can. `--mark-pos` sets the crop (default
   `63% 50%`). With no image the mark falls back to the flat coral bars.
4. Long commercial pages (four or more `h2.section-title`): add `has-surface-toc` and link
   `surface-toc-v1.css` and `surface-toc-v1.js` for the sticky "On this page" bar. Add
   `surface-bookend` and a second photo, `--mark-img-2`, to mirror the mark in the closing band.
5. Run `python scripts/check_surface.py`, then look at the page at 1440, 1240 and 1100 px: the
   text must clear the mark, nothing scrolls sideways.

**Generated pages.** `build_howto_page.py`, `build_setup_page.py` and `build_oa_profile.py` take
the links and body class from `scripts/surface_assets.py`; change them there, not in a template
or a generated page, then rebuild. All three copy their chrome from `docs/decision-model` but
overwrite its surface links and `<body>` tag, so that page is an ordinary reference page and
needs no special handling. Changing OA's look changes `tests/open_architecture/expected/`: render
the fixture with `build_oa_profile.py --allow-synthetic` and copy it over.

**Changing the CSS.** Ship it under a new version:
`python scripts/bump_surface_version.py surface-v1.css <YYYYMMDD><letter>` rewrites every page,
template and `surface_assets.py` together. A single page on an old `?v=` fails the check.

**Traps already hit:**

- A body class that equals a component class (`surface-toc`) styles the whole body; the opt-in is
  `has-surface-toc`.
- The TOC bar is a `div role="navigation"`, because `base.css` styles any `body > nav` as the top bar.
- Integration pages already render sections as cards (`integration-system-v2.css`): use
  `surface-doc` (numbered chip, no bands) there.
- Article-layout pages hide the hero mark under a header band: `surface-flat` hides it, and
  `main:has(> .article-wrap)::before` carries the mark at `z-index: 1`.
- Browsers cache HTML and CSS hard. When checking a change locally, reload with the cache bypassed
  and trust a bumped `?v=`, not a plain refresh.
- Measure text against the mark with `Range.getClientRects()`, not element boxes, which overlap by design.
- Do not edit `surface-v1.css` for one page: add the rule to the section's group file.

## Checklist for interactive pieces

Build each item; do not leave it for review to find.

1. **Flow:** one primary action per cluster, a visible path input → result → next step.
2. **Selection state:** chosen options look chosen (not by colour alone) and use
   `aria-pressed`, `aria-checked` or `aria-selected` as fits the control.
3. **Live result:** results render into a region with `aria-live="polite"` (errors use
   `role="alert"`), and progress is shown while waiting.
4. **Focus:** after submit, move focus to the result heading (`tabindex="-1"`); on error, back
   to the field. Visible focus ring on every control; logical tab order.
5. **Error and empty states:** say what happened and what to do, in plain words. Empty input
   gets its own message, not a failed request.
6. **No-JS fallback:** the page still explains the tool and links to the static alternative
   (docs page, Audit, install).
7. **375px:** no horizontal scroll, targets at least 44px, inputs readable without zoom.
8. **Dark and light OS settings:** the site is dark-only, so check native controls,
   autofill and scrollbars do not render light-on-light when the OS is in light mode
   (`color-scheme: dark` where needed).
9. **`prefers-reduced-motion`:** no animation or smooth scroll under `reduce`.
10. **Analytics:** events and parameters exactly per `docs/site/gtm-tagging-requirements.md`
    (canonical `cta_click`, `code_copy`, or a documented tool event set like section 11),
    dev-host suppression, never user content in a parameter. Links and buttons use `cta_click`
    through `site/_snippets/cta-analytics.js`. A widget that needs its own events gets a new
    contract section in that file (modelled on section 11), with the GTM container change
    listed as pending.

## UX rubric (/50)

Score in the in-app browser (`mcp__Claude_Browser__*`) from the local preview
(`preview_start` with name `site`, from `.claude/launch.json`, port 8765), at desktop,
`resize_window` mobile (375px) and with `colorScheme` dark and light. Each criterion 1-5.
**Pass: 40 or more, and no criterion below 3.** Record the table in the PR body.

| # | Criterion | 5 looks like |
|---|---|---|
| 1 | 5-second clarity | A cold visitor can say what the page is and what to do next |
| 2 | Flow and feedback | Every action has a visible, prompt response; progress shown |
| 3 | Information scent | Labels and links predict where they lead |
| 4 | Site consistency | Only house tokens, components and roles; looks like its siblings |
| 5 | Hierarchy and readability | One focal point, one dominant action, measure under ~75ch |
| 6 | Accessibility | Keyboard-complete, ARIA live/roles right, contrast AA, focus visible |
| 7 | Mobile | Works at 375px with no loss of function |
| 8 | Resilience and performance | Error, empty and no-JS states handled; no layout shift; no new heavy asset |
| 9 | Honesty about status and limits | Status labels and limits match the shipped product (`claim-audit`) |
| 10 | Path to next step | The next step fits the visitor's intent (`cta-system.md` placement) |

Have a fresh agent, not the builder, do the scoring when the piece is new.

## Common mistakes

- Adding a new accent colour or font "for this one section".
- A sage button, or two coral buttons in one cluster.
- Removing eyebrows or section numbers because another skill called them generic.
- A result that appears without an `aria-live` region or focus move, so screen readers miss it.
- Copying `home-v2.css` patterns onto other pages instead of the `base.css` equivalents.
- Editing nav or footer markup in a page instead of `site/_snippets/` + `sync_shared.py`.
- A new page in a tiered section with no `surface` class or `surface-v1.css` link, or a hand-typed `?v=` that differs from its siblings.
