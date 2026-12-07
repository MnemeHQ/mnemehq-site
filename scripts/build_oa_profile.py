#!/usr/bin/env python3
"""Render Open Architecture profile pages from approved bundles (MnemeHQ/mnemehq-site#389).

Each bundle is a directory holding exactly profile.json and manifest.json
(contract MnemeHQ/mneme#862, pinned in tests/open_architecture/contract/).
Every bundle must pass the full fail-closed gate in oa_profile_contract.py
before anything is rendered or written. Rendering is deterministic: no clock
reads, profile array order preserved, UTF-8 with LF newlines.

Two modes:

- Ad hoc (--bundle, --source-root): anchors are verified against an offline
  blob tree. An --out path inside site/ is always refused
  (output_inside_site_tree). Synthetic bundles render with base URL
  https://synthetic.invalid and robots "noindex, nofollow", so no fixture page
  can point at or be indexed under mnemehq.com.
- Published (--published data/open-architecture/published.json): renders the
  whole /open-architecture/ section (index, methodology and one page per
  allowlisted profile). Each bundle must be non-synthetic, listed in the
  allowlist with matching slug, version, snapshot, digests and approval
  reference, and carry a committed anchor verification record produced at
  publication time by scripts/verify_oa_profile_anchors.py. Only this mode may
  write inside site/, and only to site/open-architecture/, and only when every
  bundle passes. A synthetic bundle is refused there.

Usage:
  python scripts/build_oa_profile.py --bundle DIR [--bundle DIR ...] \\
      --source-root DIR (--out DIR | --check EXPECTED_DIR) [--allow-synthetic]
  python scripts/build_oa_profile.py --published FILE (--out DIR | --check EXPECTED_DIR)

Exit codes: 0 pass; 1 gate, guard or --check failure (sorted reason codes on
stderr, one "reason: <code>" line each); 2 usage error.
"""
from __future__ import annotations

import argparse
import html
import json
import os
import re
import shutil
import sys
import tempfile
import uuid
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parent))
import oa_profile_contract as contract  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
SITE_DIR = REPO / "site"
CHROME_PAGE = SITE_DIR / "docs" / "decision-model" / "index.html"
TEMPLATE_DIR = REPO / "templates" / "open-architecture"
PIN_FILE = REPO / "tests" / "open_architecture" / "contract" / "PIN.json"

PRODUCTION_BASE_URL = "https://mnemehq.com"
SYNTHETIC_BASE_URL = "https://synthetic.invalid"
SECTION_PATH = "open-architecture"
SECTION_OUT = SITE_DIR / SECTION_PATH
DATA_SUBDIR = ("data", "open-architecture")
CARD_NAME = "og-v2.png"
ASSET_RE = re.compile(r"og-v[0-9]+\.png")
RESERVED_SLUGS = frozenset({"methodology"})

METHODOLOGY_URL_PATH = f"/{SECTION_PATH}/methodology/"
AUDIT_URL_PATH = "/audit/"
# The site's published contact address (site/contact/index.html).
REVIEW_EMAIL = "theo@mnemehq.com"
ANALYTICS_SCRIPT = '  <script src="/assets/js/oa-analytics-v1.js" defer></script>\n'

# The visible disclaimer every published profile carries in its limitations.
DISCLAIMER = (
    "This profile describes selected architectural decisions recorded in the project's public "
    "repository at one specific revision. It does not establish whether those decisions are "
    "implemented or enforced in the codebase, and the interpretations have not been confirmed "
    "by the project's maintainers."
)

PUBLISHER = {
    "@type": "Organization",
    "name": "Mneme HQ",
    "url": f"{PRODUCTION_BASE_URL}/",
    "logo": {"@type": "ImageObject", "url": f"{PRODUCTION_BASE_URL}/logo-v3.png"},
}
# The site's established author convention for published pages (insights, docs, benchmark).
AUTHOR_NAME = "Theo Valmis"
AUTHOR_PATH = "/founder/"
AUTHOR = {"@type": "Person", "name": AUTHOR_NAME, "url": f"{PRODUCTION_BASE_URL}{AUTHOR_PATH}"}
SECTION_NAME = "Open Architecture"

# Publication dates are editorial facts recorded here, so rendering never reads
# the clock. A profile without an entry renders with no dates (seo_check warns).
SECTION_DATES = ("2026-12-07", "2026-12-07")  # (datePublished, dateModified)
PROFILE_DATES = {
    "adrkit@v1": ("2026-12-07", "2026-12-07"),
    "backstage@v1": ("2026-12-07", "2026-12-07"),
}

# "Related on Mneme": existing Mneme pages only. Descriptions describe those
# pages, never the profiled project.
RELATED_ON_MNEME = (
    ("/insights/how-ai-coding-agents-use-adrs/", "How AI coding agents use ADRs",
     "what agents do with decision records, and where reading them stops being enough."),
    ("/insights/are-your-adrs-enforceable/", "Your ADRs exist. But are they enforceable?",
     "why the number of recorded decisions is not the number a check can enforce."),
    ("/insights/from-decision-records-to-decision-governance/", "From decision records to decision governance",
     "one ADR followed from record to governed decision, stage by stage."),
    ("/concepts/decision-engineering/", "Decision Engineering",
     "the discipline of discovering, formalising, distributing, enforcing and verifying engineering decisions."),
    ("/integrations/adr-import/", "ADR import",
     "how Mneme imports an existing ADR corpus from your own repository."),
)

ALLOWLIST_VERSION = "oa-published/0.1"
ALLOWLIST_ENTRY_REQUIRED = frozenset({
    "slug", "profile_version", "snapshot_id", "snapshot_digest", "profile_sha256",
    "approval_ref", "bundle", "verification",
})
ALLOWLIST_ENTRY_OPTIONAL = frozenset({"meta_description"})
META_DESCRIPTION_MAX = 170

RECORD_VERSION = "oa-anchor-verification/0.1"
RECORD_READER = "git-objects-at-pin"
RECORD_KEYS = frozenset({
    "record_version", "snapshot_id", "profile_slug", "profile_version", "snapshot_digest",
    "profile_sha256", "profile_file_sha256", "manifest_file_sha256", "anchors", "sources",
    "reader", "reader_detail", "allow_synthetic", "site_contract_commit",
    "site_check_publishable", "core_commit", "core_check_publishable", "data_engine_commit",
    "run_date",
})
_SHA_RE = re.compile(r"[0-9a-f]{40}")

CHROME_MARKERS = (
    "  <title>",
    "</title>\n",
    '  <meta name="description"',
    "  <!-- Consent defaults -->",
    '  <link rel="icon"',
    "  <style>",
    "  </style>",
    "\n</head>",
    '<main id="main-content" tabindex="-1">',
    "</main>",
)

INTERPRETATION_LABELS = {
    "documented": "Documented in the cited source",
    "inferred": "Inferred from the cited source",
}
REVIEW_STATUS_LABELS = {
    "unreviewed": "Not reviewed",
    "mneme_reviewed": "Reviewed by Mneme",
    "maintainer_confirmed": "Confirmed by a maintainer",
    "maintainer_corrected": "Corrected by a maintainer",
    "disputed": "Disputed",
}
CONTROL_STATUS_LABELS = {
    "observed": "Observed",
    "candidate": "Candidate",
}

EXTRA_CSS = """
    .oa-status { list-style: none; margin: 1.25rem 0 0; padding: 0; display: flex; flex-wrap: wrap; gap: 0.5rem 1.25rem; font-family: 'DM Mono', monospace; font-size: 0.74rem; letter-spacing: 0.04em; color: var(--muted); }
    .oa-item { background: var(--surface); border: 1px solid var(--border); border-radius: 12px; padding: 1.3rem 1.5rem; margin: 1.25rem 0 0; }
    .oa-item h3 { font-family: 'Inter', sans-serif; font-size: 1rem; font-weight: 600; margin-bottom: 0.6rem; color: var(--text); }
    .oa-item h3 a { color: var(--text); text-decoration: none; }
    .oa-item h3 a:hover { color: var(--accent); }
    .oa-item p { font-size: 0.92rem; color: var(--muted); line-height: 1.75; margin-bottom: 0.8rem; }
    .oa-fields { display: grid; grid-template-columns: max-content 1fr; gap: 0.35rem 1rem; font-size: 0.86rem; margin: 0.4rem 0 0.8rem; }
    .oa-fields dt { font-family: 'DM Mono', monospace; font-size: 0.7rem; letter-spacing: 0.06em; text-transform: uppercase; color: var(--muted); padding-top: 0.15rem; }
    .oa-fields dd { color: var(--text); overflow-wrap: anywhere; }
    .oa-sub { font-family: 'DM Mono', monospace; font-size: 0.68rem; letter-spacing: 0.08em; text-transform: uppercase; color: var(--muted); margin: 0.8rem 0 0.3rem; }
    .oa-list { margin: 0.25rem 0 0 1.2rem; font-size: 0.9rem; color: var(--muted); line-height: 1.8; }
    .oa-list a, .oa-fields a, .prose-section li a { color: var(--accent); text-decoration: none; overflow-wrap: anywhere; }
    .oa-list a:hover, .oa-fields a:hover { text-decoration: underline; }
    .oa-label { font-family: 'DM Mono', monospace; font-size: 0.7rem; letter-spacing: 0.06em; text-transform: uppercase; color: var(--accent); }
    .oa-note { background: var(--surface); border: 1px solid var(--border); border-left: 3px solid var(--warn, #f6b94b); border-radius: 0 8px 8px 0; padding: 1.25rem 1.5rem; margin: 0 0 3rem; font-size: 0.92rem; color: var(--muted); line-height: 1.75; }
    .oa-note p + p { margin-top: 0.6rem; }
    .oa-note a, .cta-block-end p a { color: var(--accent); text-decoration: none; }
    .oa-note a:hover, .cta-block-end p a:hover { text-decoration: underline; }
    .oa-note strong { color: var(--text); font-weight: 600; }
    .hero p.oa-glance { font-size: 0.95rem; color: var(--muted); line-height: 1.75; max-width: 720px; margin-top: 1rem; }
    .hero p.byline { margin-top: 0.9rem; font-family: 'DM Mono', monospace; font-size: 0.74rem; letter-spacing: 0.04em; color: var(--muted); }
    .hero p.byline a { color: var(--muted); text-decoration: none; border-bottom: 1px dotted currentColor; }
    .oa-cite { font-family: 'DM Mono', monospace; font-size: 0.8rem; color: var(--text); background: var(--surface); border: 1px solid var(--border); border-radius: 8px; padding: 0.9rem 1.1rem; line-height: 1.7; overflow-wrap: anywhere; }
    .prose-section p a, .oa-note p a, .oa-related a { color: #8be0c8; text-decoration: none; border-bottom: 1px solid rgba(139,224,200,0.4); transition: border-color 0.15s; }
    .prose-section p a:hover, .oa-note p a:hover, .oa-related a:hover { border-bottom-color: #8be0c8; text-decoration: none; }
"""


class BuildError(Exception):
    """A build refusal carrying sorted reason codes."""

    def __init__(self, reasons: Any, details: Any = ()) -> None:
        self.reasons = tuple(sorted(set(reasons)))
        self.details = tuple(details)
        super().__init__(", ".join(self.reasons))


# -- Shared chrome -------------------------------------------------------------


def chrome_parts(page_html: str) -> dict[str, str]:
    """Slice the shared head, consent, style, nav and footer regions from a docs page.

    Pure: takes the page text, returns its regions. Uses the markers
    build_howto_page.py uses. A missing marker raises chrome_marker_missing.
    """
    missing = [m for m in CHROME_MARKERS if m not in page_html]
    if missing:
        raise BuildError(["chrome_marker_missing"], [f"missing marker {m!r}" for m in missing])
    title_at = page_html.index("  <title>")
    title_end = page_html.index("</title>\n", title_at) + len("</title>\n")
    description_at = page_html.index('  <meta name="description"', title_end)
    consent_at = page_html.index("  <!-- Consent defaults -->")
    icon_at = page_html.index('  <link rel="icon"', consent_at)
    icon_end = page_html.index("\n", icon_at) + 1
    style_at = page_html.index("  <style>")
    style_end = page_html.index("  </style>", style_at)
    head_close = page_html.index("\n</head>")
    main_at = page_html.index('<main id="main-content" tabindex="-1">', head_close)
    main_end = page_html.index("</main>", main_at)
    return {
        "head_start": page_html[:title_at],
        "head_links": page_html[title_end:description_at],
        "consent": page_html[consent_at:icon_at],
        "icon": page_html[icon_at:icon_end],
        "style": page_html[style_at:style_end],
        "body_start": page_html[head_close:main_at],
        "tail": page_html[main_end:],
    }


def load_chrome() -> dict[str, str]:
    try:
        text = CHROME_PAGE.read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise BuildError(["chrome_unavailable"], [str(exc)]) from None
    return chrome_parts(text.replace("\r\n", "\n"))


# -- Rendering -----------------------------------------------------------------


def e(value: Any) -> str:
    """Escape any bundle value for a text node or a quoted attribute."""
    return html.escape(str(value), quote=True)


def json_ld_block(data: Any) -> str:
    """JSON-LD that cannot close its <script> element or open markup."""
    body = json.dumps(data, ensure_ascii=True, indent=2)
    body = body.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    return '  <script type="application/ld+json">\n' + body + "\n  </script>\n"


def describe(summary: str, limit: int = 160) -> str:
    text = " ".join(summary.split())
    if len(text) <= limit:
        return text
    cut = text[: limit - 1]
    if " " in cut:
        cut = cut[: cut.rindex(" ")]
    return cut.rstrip(" ,.;:") + "…"


def page_base_url(manifest: dict[str, Any]) -> str:
    """Synthetic bundles never point at mnemehq.com."""
    return PRODUCTION_BASE_URL if manifest.get("synthetic") is False else SYNTHETIC_BASE_URL


def profile_h1(profile: dict[str, Any]) -> str:
    return f"{profile['project_name']} Architecture and Engineering Decisions"


def og_alt(profile: dict[str, Any]) -> str:
    return f"{profile_h1(profile)}: an exploratory, independent Open Architecture profile."


def maintainer_reviewed(profile: dict[str, Any]) -> bool:
    """True once any decision carries a maintainer review status."""
    return any(d["review_status"] in contract.MAINTAINER_REVIEW_STATUSES for d in profile["decisions"])


def review_mailto(manifest: dict[str, Any]) -> str:
    subject = f"Open Architecture review: {manifest['snapshot_id']}"
    return f"mailto:{REVIEW_EMAIL}?subject={quote(subject, safe='')}"


def _tree_url(repository: str, commit_sha: str) -> str:
    return f"https://github.com/{repository}/tree/{commit_sha}"


def _blob_url(repository: str, commit_sha: str, path: str) -> str:
    return f"https://github.com/{repository}/blob/{commit_sha}/{quote(path, safe='/', encoding='utf-8')}"


def _link(url: str, text: str) -> str:
    """A link to upstream source; every one reports oa_source_click."""
    return f'<a href="{e(url)}" rel="nofollow noopener" data-oa-event="oa_source_click">{e(text)}</a>'


def _evidence_list(ids: list[str], evidence: dict[str, dict[str, Any]], indent: str) -> str:
    items = []
    for ev_id in ids:
        ev = evidence[ev_id]
        start, end = ev["start_line"], ev["end_line"]
        span = f"line {start}" if start == end else f"lines {start}–{end}"
        text = f"{ev['repository']}: {ev['path']}, {span}"
        items.append(f"{indent}  <li>{_link(contract.pinned_github_url(ev), text)}</li>\n")
    return f'{indent}<ul class="oa-list">\n' + "".join(items) + f"{indent}</ul>\n"


def _known(value: Any) -> str:
    return "Unknown" if value is None else e(value)


def _breadcrumb(crumbs: list[tuple[str, str | None]]) -> str:
    items = []
    for name, href in crumbs:
        if href is None:
            items.append(f'    <li aria-current="page">{e(name)}</li>\n')
        else:
            items.append(f'    <li><a href="{e(href)}">{e(name)}</a></li>\n')
    return (
        '<nav aria-label="Breadcrumb" class="breadcrumb-nav">\n  <ol class="breadcrumb">\n'
        + "".join(items)
        + "  </ol>\n</nav>\n\n"
    )


_MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August",
           "September", "October", "November", "December")


def human_date(iso: str) -> str:
    """2026-12-07 -> 7 December 2026 (no clock read)."""
    year, month, day = iso.split("-")
    return f"{int(day)} {_MONTHS[int(month) - 1]} {year}"


def profile_dates(manifest: dict[str, Any]) -> tuple[str, str] | None:
    """Recorded publication dates for a real snapshot; never for a synthetic one."""
    if page_base_url(manifest) != PRODUCTION_BASE_URL:
        return None
    return PROFILE_DATES.get(manifest["snapshot_id"])


def render_byline(dates: tuple[str, str] | None, indent: str = "  ") -> str:
    if dates is None:
        return ""
    published, modified = dates
    text = (
        f'{indent}<p class="byline">Published <time datetime="{e(published)}">{e(human_date(published))}</time>'
    )
    if modified != published:
        text += f' &middot; Updated <time datetime="{e(modified)}">{e(human_date(modified))}</time>'
    return text + f' &middot; By <a href="{AUTHOR_PATH}">{e(AUTHOR_NAME)}</a>, Mneme HQ</p>\n'


def _plural(n: int, word: str) -> str:
    return f"{n} {word}" if n == 1 else f"{n} {word}s"


def glance_text(profile: dict[str, Any], manifest: dict[str, Any]) -> str:
    """Answer-first summary derived only from profile fields: what, where, how many."""
    name = profile["project_name"]
    decisions = profile["decisions"]
    n = len(decisions)
    documented = sum(1 for d in decisions if d["interpretation"] == "documented")
    inferred = n - documented
    revs = " and ".join(f"{r['repository']} at commit {r['commit_sha'][:12]}" for r in profile["source_revisions"])
    repos = " and ".join(r["repository"] for r in profile["source_revisions"])
    if n == 1:
        split = ("It is documented in the cited source." if documented else "It is inferred from the cited source.")
    elif inferred == 0:
        split = f"All {n} are documented in the cited source; none is inferred."
    elif documented == 0:
        split = f"All {n} are inferred from the cited source; none is stated there directly."
    else:
        d_verb = "is" if documented == 1 else "are"
        i_verb = "is" if inferred == 1 else "are"
        split = (f"Of these, {documented} {d_verb} documented in the cited source and {inferred} {i_verb}"
                 " inferred from it.")
    return (
        f"This page summarises {_plural(n, 'decision')} recorded in the public repository {revs}"
        f" (snapshot {manifest['snapshot_id']}). {split} Every statement links to the source lines it rests on."
        f" Here, {name} means the GitHub repository {repos}, not any other project with a similar name."
    )


def render_related(siblings: list[tuple[str, str]], indent: str = "  ") -> str:
    """Links to the rest of the section and to existing Mneme pages."""
    out = [
        f'{indent}<nav class="prose-section oa-related" id="related" aria-labelledby="related-heading">\n',
        f'{indent}  <h2 id="related-heading">Related on Mneme</h2>\n',
        f'{indent}  <p class="oa-sub">Open Architecture</p>\n',
        f'{indent}  <ul class="oa-list">\n',
    ]
    for href, text in siblings:
        out.append(f'{indent}    <li><a href="{e(href)}">{e(text)}</a></li>\n')
    out.append(f'{indent}    <li><a href="/{SECTION_PATH}/">All Open Architecture profiles</a></li>\n')
    out.append(
        f'{indent}    <li><a href="{METHODOLOGY_URL_PATH}" data-oa-event="oa_methodology_click">'
        "Open Architecture methodology</a>: how profiles are made, checked and corrected</li>\n"
    )
    out.append(f"{indent}  </ul>\n")
    out.append(f'{indent}  <p class="oa-sub">Decision records and Mneme</p>\n{indent}  <ul class="oa-list">\n')
    for href, text, desc in RELATED_ON_MNEME:
        out.append(f'{indent}    <li><a href="{e(href)}">{e(text)}</a>: {e(desc)}</li>\n')
    out.append(f"{indent}  </ul>\n{indent}</nav>\n\n")
    return "".join(out)


def render_body(profile: dict[str, Any], manifest: dict[str, Any],
                siblings: list[tuple[str, str]] | None = None) -> str:
    name = profile["project_name"]
    evidence = {ev["id"]: ev for ev in profile["evidence"]}
    base = page_base_url(manifest)
    url = f"{base}/{SECTION_PATH}/{profile['project_slug']}/"
    dates = profile_dates(manifest)
    out: list[str] = []

    out.append(_breadcrumb([("Home", "/"), ("Open Architecture", f"/{SECTION_PATH}/"), (name, None)]))
    out.append(
        '<section class="hero">\n'
        '  <div class="section-eyebrow">Open Architecture profile</div>\n'
        f"  <h1>{e(profile_h1(profile))}</h1>\n"
        f'  <p class="lede">{e(profile["summary"])}</p>\n'
        f'  <p class="oa-glance">{e(glance_text(profile, manifest))}</p>\n'
        '  <ul class="oa-status">\n'
        f"    <li>Independent research, not affiliated with {e(name)}</li>\n"
        "    <li>Independent validation: deferred</li>\n"
    )
    for rev in profile["source_revisions"]:
        out.append(f"    <li>Pinned revision: {e(rev['repository'])} at {e(rev['commit_sha'][:12])}</li>\n")
    out.append(
        f"    <li>Snapshot {e(manifest['snapshot_id'])}, profile version {e(manifest['profile_version'])}</li>\n"
        "  </ul>\n"
        + render_byline(dates)
        + "</section>\n\n"
        '<div class="wrap">\n\n'
    )

    # Disclaimer (from the profile's own limitations) and the methodology link.
    out.append('  <div class="oa-note" role="note" id="about-this-profile">\n')
    if DISCLAIMER in profile["limitations"]:
        out.append(f"    <p><strong>Read this first.</strong> {e(DISCLAIMER)}</p>\n")
    out.append(
        "    <p>Each statement below is a paraphrase linked to the exact source lines it rests on;"
        " the cited lines are the authority. How profiles are made, checked and corrected:"
        f' <a href="{METHODOLOGY_URL_PATH}" data-oa-event="oa_methodology_click">Open Architecture'
        " methodology</a>.</p>\n"
        "  </div>\n\n"
    )

    # Source.
    out.append('  <div class="prose-section" id="source">\n    <h2>Source</h2>\n')
    out.append(f"    <p>Upstream repository: {_link(profile['upstream_url'], profile['upstream_url'])}</p>\n")
    out.append('    <p class="oa-sub">Pinned source revisions</p>\n    <ul class="oa-list">\n')
    for rev in profile["source_revisions"]:
        repo, sha = rev["repository"], rev["commit_sha"]
        out.append(
            f"      <li>{_link(_tree_url(repo, sha), f'{repo} at {sha}')}"
            f" &middot; Licence: {e(rev['license'])}"
            f" ({_link(_blob_url(repo, sha, rev['license_ref']), rev['license_ref'])})</li>\n"
        )
    out.append("    </ul>\n")
    out.append(f"    <p>{e(manifest['license_attribution']['attribution_text'])}</p>\n")
    out.append("  </div>\n\n")

    # Decisions.
    out.append(f'  <div class="prose-section" id="decisions">\n    <h2>Selected decisions recorded in {e(name)}</h2>\n')
    out.append(
        f"    <p>{e(_plural(len(profile['decisions']), 'decision'))}, in profile order. Each one has a stable"
        " anchor, so a link can point at a single decision.</p>\n"
        '    <ol class="oa-list">\n'
    )
    out.extend(
        f'      <li><a href="#{e(dec["id"])}">{e(dec["title"])}</a></li>\n' for dec in profile["decisions"]
    )
    out.append("    </ol>\n")
    for dec in profile["decisions"]:
        out.append(f'    <div class="oa-item" id="{e(dec["id"])}">\n')
        out.append(f"      <h3>{e(dec['title'])}</h3>\n")
        out.append(f"      <p>{e(dec['statement'])}</p>\n")
        out.append('      <dl class="oa-fields">\n')
        out.append(f"        <dt>Rationale</dt><dd>{_known(dec['rationale'])}</dd>\n")
        out.append(f"        <dt>Scope</dt><dd>{_known(dec['scope'])}</dd>\n")
        out.append(f"        <dt>Lifecycle</dt><dd>{_known(dec['lifecycle'])}</dd>\n")
        out.append(
            f"        <dt>Interpretation</dt><dd>{e(INTERPRETATION_LABELS[dec['interpretation']])}</dd>\n"
        )
        out.append(
            f"        <dt>Review status</dt><dd>{e(REVIEW_STATUS_LABELS[dec['review_status']])}</dd>\n"
        )
        out.append("      </dl>\n")
        if dec["limitations"]:
            out.append('      <p class="oa-sub">Limitations</p>\n      <ul class="oa-list">\n')
            out.extend(f"        <li>{e(item)}</li>\n" for item in dec["limitations"])
            out.append("      </ul>\n")
        out.append('      <p class="oa-sub">Evidence</p>\n')
        out.append(_evidence_list(dec["evidence_ids"], evidence, "      "))
        out.append("    </div>\n")
    out.append("  </div>\n\n")

    # Components and relationships: the accessible text equivalent, stated edges only.
    components = profile["components"]
    relationships = profile["relationships"]
    if components:
        names = {c["id"]: c["name"] for c in components}
        out.append('  <div class="prose-section" id="components">\n    <h2>Components</h2>\n')
        out.append('    <ul class="oa-list">\n')
        for comp in components:
            out.append(
                f'      <li id="{e(comp["id"])}"><strong>{e(comp["name"])}</strong>: {e(comp["description"])}\n'
            )
            out.append(_evidence_list(comp["evidence_ids"], evidence, "        "))
            out.append("      </li>\n")
        out.append("    </ul>\n")
        if relationships:
            out.append('    <p class="oa-sub">Relationships</p>\n    <ul class="oa-list">\n')
            for rel in relationships:
                kind = rel["kind"].replace("_", " ")
                out.append(
                    f"      <li>{e(names[rel['from']])} <em>{e(kind)}</em> {e(names[rel['to']])}\n"
                )
                out.append(_evidence_list(rel["evidence_ids"], evidence, "        "))
                out.append("      </li>\n")
            out.append("    </ul>\n")
        out.append("  </div>\n\n")

    # Controls.
    controls = profile["controls"]
    if controls:
        out.append('  <div class="prose-section" id="controls">\n    <h2>Controls</h2>\n')
        out.append(
            "    <p>Observed controls are mechanisms the cited evidence shows at the pinned revision."
            " Candidate controls are suggested by the evidence and not confirmed."
            " Neither is enforcement proof.</p>\n"
        )
        out.append('    <ul class="oa-list">\n')
        for ctl in controls:
            label = CONTROL_STATUS_LABELS[ctl["status"]]
            out.append(
                f'      <li id="{e(ctl["id"])}"><span class="oa-label">{e(label)}, not enforcement proof</span>'
                f" {e(ctl['description'])}\n"
            )
            out.append(_evidence_list(ctl["evidence_ids"], evidence, "        "))
            out.append("      </li>\n")
        out.append("    </ul>\n  </div>\n\n")

    # Profile limitations.
    out.append('  <div class="prose-section" id="limitations">\n    <h2>Limitations</h2>\n')
    out.append('    <ul class="oa-list">\n')
    out.extend(f"      <li>{e(item)}</li>\n" for item in profile["limitations"])
    out.append("    </ul>\n")
    exclusions = manifest.get("exclusions") or []
    if exclusions:
        out.append('    <p class="oa-sub">Excluded from this profile</p>\n    <ul class="oa-list">\n')
        out.extend(f"      <li>{e(item)}</li>\n" for item in exclusions)
        out.append("    </ul>\n")
    out.append("  </div>\n\n")

    # Version metadata.
    out.append('  <div class="prose-section" id="snapshot">\n    <h2>Snapshot</h2>\n')
    out.append('    <dl class="oa-fields">\n')
    rows: list[tuple[str, Any]] = [
        ("Snapshot", manifest["snapshot_id"]),
        ("Profile version", manifest["profile_version"]),
        ("Snapshot digest", manifest["snapshot_digest"]),
    ]
    rows += [("Pinned revision", f"{r['repository']} at {r['commit_sha']}") for r in profile["source_revisions"]]
    rows += [
        ("Profile date", profile["reviewed_at"]),
        ("Methodology", profile["methodology_version"]),
        ("Independent validation", "Deferred"),
    ]
    for label, value in rows:
        out.append(f"      <dt>{e(label)}</dt><dd>{e(value)}</dd>\n")
    out.append("    </dl>\n")
    out.append(
        "    <p>A published snapshot is never edited in place. A correction is published as a new"
        " profile version with its own snapshot digest.</p>\n"
        "  </div>\n\n"
    )

    # How to cite: the snapshot is the citable unit; decisions have stable anchors.
    first = profile["decisions"][0]["id"]
    revs = "; ".join(f"{r['repository']} at {r['commit_sha']}" for r in profile["source_revisions"])
    published = f" Published {human_date(dates[0])}." if dates else ""
    citation = (
        f"Mneme HQ. {profile_h1(profile)}. Open Architecture profile, snapshot {manifest['snapshot_id']}"
        f" (profile version {manifest['profile_version']}, {manifest['snapshot_digest']}). Source: {revs}."
        f"{published} {url}"
    )
    out.append(
        '  <div class="prose-section" id="cite">\n    <h2>How to cite this profile</h2>\n'
        "    <p>Cite the snapshot, not the page alone: a later version gets a new snapshot id and digest,"
        " and this one stays as published.</p>\n"
        f'    <p class="oa-cite">{e(citation)}</p>\n'
        f"    <p>To cite one decision, add its anchor to the page address, for example"
        f" <code>{e(url)}#{e(first)}</code>. Quote the cited source lines, not the paraphrase,"
        " when the exact wording matters.</p>\n"
        "  </div>\n\n"
    )

    out.append(render_related(siblings or []))

    # Review and next-step CTAs: one end block, two destinations.
    not_asked = "" if maintainer_reviewed(profile) else " No review by the project has been recorded."
    out.append(
        '  <aside class="cta-block-end" id="review" aria-label="Corrections and next steps">\n'
        f"    <h3>Maintain {e(name)}, or want this for your own repository?</h3>\n"
        f"    <p>If you maintain {e(name)} and something here is wrong or missing, ask for a review"
        f" or a correction by email.{not_asked}</p>\n"
        "    <p>To see which decisions recorded in your own repository a deterministic check protects"
        " today, run the Architecture Audit on it.</p>\n"
        '    <div class="cta-row">\n'
        f'      <a href="{AUDIT_URL_PATH}" class="cta-btn-primary" data-cta-intent="audit"'
        ' data-cta-position="end" data-cta-component="end_block" data-oa-event="oa_audit_cta_click">'
        "Analyse your own repository</a>\n"
        f'      <a href="{e(review_mailto(manifest))}" class="cta-btn-outline"'
        ' data-oa-event="oa_maintainer_review_click">Request a review or correction</a>\n'
        "    </div>\n"
        "  </aside>\n\n"
        "</div>\n\n"
    )
    return "".join(out)


def render_head(
    chrome: dict[str, str],
    *,
    title: str,
    og_title: str,
    description: str,
    url: str,
    synthetic: bool,
    image_alt: str | None,
    extra_meta: list[tuple[str, str]],
    graph: dict[str, Any],
    article_dates: tuple[str, str] | None = None,
) -> str:
    """Head with canonical, Open Graph, Twitter and JSON-LD; images only for real pages.

    article_dates marks a real, dated article: og:type article, article:* times,
    author meta. Synthetic pages never carry them.
    """
    robots = "noindex, nofollow" if synthetic else "index, follow"
    with_image = image_alt is not None and not synthetic
    article = article_dates is not None and not synthetic
    head = (
        chrome["head_start"]
        + f"  <title>{e(title)}</title>\n"
        + chrome["head_links"]
        + f'  <meta name="description" content="{e(description)}" />\n'
        + f'  <meta name="robots" content="{robots}" />\n'
        + '  <meta name="theme-color" content="#0c0c0d" />\n'
        + (f'  <meta name="author" content="{e(AUTHOR_NAME)}" />\n' if article else "")
        + "".join(f'  <meta name="{e(k)}" content="{e(v)}" />\n' for k, v in extra_meta)
        + f'  <link rel="canonical" href="{e(url)}" />\n'
        + f'  <meta property="og:type" content="{"article" if article else "website"}" />\n'
        + '  <meta property="og:site_name" content="Mneme HQ" />\n'
        + f'  <meta property="og:title" content="{e(og_title)}" />\n'
        + f'  <meta property="og:description" content="{e(description)}" />\n'
        + f'  <meta property="og:url" content="{e(url)}" />\n'
    )
    if article:
        published, modified = article_dates  # type: ignore[misc]
        head += (
            f'  <meta property="article:published_time" content="{e(published)}" />\n'
            f'  <meta property="article:modified_time" content="{e(modified)}" />\n'
            f'  <meta property="article:author" content="{e(AUTHOR["url"])}" />\n'
            f'  <meta property="article:section" content="{e(SECTION_NAME)}" />\n'
        )
    if with_image:
        image = f"{url}{CARD_NAME}"
        head += (
            f'  <meta property="og:image" content="{e(image)}" />\n'
            '  <meta property="og:image:width" content="1200" />\n'
            '  <meta property="og:image:height" content="630" />\n'
            f'  <meta property="og:image:alt" content="{e(image_alt)}" />\n'
            '  <meta name="twitter:card" content="summary_large_image" />\n'
        )
    else:
        head += '  <meta name="twitter:card" content="summary" />\n'
    head += (
        f'  <meta name="twitter:title" content="{e(og_title)}" />\n'
        + f'  <meta name="twitter:description" content="{e(description)}" />\n'
    )
    if with_image:
        head += (
            f'  <meta name="twitter:image" content="{e(url)}{CARD_NAME}" />\n'
            f'  <meta name="twitter:image:alt" content="{e(image_alt)}" />\n'
        )
    head += chrome["consent"] + chrome["icon"] + ANALYTICS_SCRIPT
    head += json_ld_block(graph) + chrome["style"] + EXTRA_CSS + "  </style>\n"
    return head


def _breadcrumb_ld(base: str, url: str, crumbs: list[tuple[str, str]]) -> dict[str, Any]:
    return {
        "@type": "BreadcrumbList",
        "@id": f"{url}#breadcrumb",
        "itemListElement": [
            {"@type": "ListItem", "position": i, "name": name, "item": f"{base}{path}"}
            for i, (name, path) in enumerate(crumbs, start=1)
        ],
    }


SPDX_LICENSE_URL = "https://spdx.org/licenses/{}.html"


def _source_revision_ld(profile: dict[str, Any]) -> list[dict[str, Any]]:
    """The pinned upstream revisions the profile is based on, from validated fields only."""
    nodes = []
    for rev in profile["source_revisions"]:
        repo, sha = rev["repository"], rev["commit_sha"]
        nodes.append({
            "@type": "SoftwareSourceCode",
            "@id": _tree_url(repo, sha),
            "name": f"{repo} at {sha}",
            "url": _tree_url(repo, sha),
            "codeRepository": f"https://github.com/{repo}",
            "version": sha,
            "license": SPDX_LICENSE_URL.format(quote(rev["license"], safe="")),
        })
    return nodes


def render_page(profile: dict[str, Any], manifest: dict[str, Any], chrome: dict[str, str],
                meta_description: str | None = None,
                siblings: list[tuple[str, str]] | None = None) -> str:
    """The full page for one gate-passed bundle."""
    slug = profile["project_slug"]
    base = page_base_url(manifest)
    synthetic = base == SYNTHETIC_BASE_URL
    url = f"{base}/{SECTION_PATH}/{slug}/"
    h1 = profile_h1(profile)
    description = meta_description or describe(profile["summary"])
    dates = profile_dates(manifest)
    article: dict[str, Any] = {
        "@type": "TechArticle",
        "@id": f"{url}#article",
        "url": url,
        "headline": h1,
        "name": h1,
        "description": description,
        "inLanguage": "en",
        "mainEntityOfPage": {"@type": "WebPage", "@id": url},
        "isPartOf": {"@type": "CollectionPage", "@id": f"{base}/{SECTION_PATH}/#webpage"},
        "articleSection": SECTION_NAME,
        "version": str(manifest["profile_version"]),
        "identifier": manifest["snapshot_id"],
    }
    if dates is not None:
        article["datePublished"], article["dateModified"] = dates
    if not synthetic:
        article["author"] = AUTHOR
        article["publisher"] = PUBLISHER
        article["image"] = f"{url}{CARD_NAME}"
    article["about"] = {
        "@type": "SoftwareSourceCode",
        "name": profile["project_name"],
        "codeRepository": profile["upstream_url"],
    }
    article["isBasedOn"] = _source_revision_ld(profile)
    graph = {
        "@context": "https://schema.org",
        "@graph": [
            article,
            _breadcrumb_ld(base, url, [
                ("Home", "/"),
                ("Open Architecture", f"/{SECTION_PATH}/"),
                (profile["project_name"], f"/{SECTION_PATH}/{slug}/"),
            ]),
        ],
    }
    head = render_head(
        chrome,
        title=f"{h1} | Mneme HQ",
        og_title=h1,
        description=description,
        url=url,
        synthetic=synthetic,
        image_alt=og_alt(profile),
        extra_meta=[
            ("mneme:oa-project", slug),
            ("mneme:oa-profile-version", str(manifest["profile_version"])),
        ],
        graph=graph,
        article_dates=dates,
    )
    body_start = chrome["body_start"] + '<main id="main-content" tabindex="-1">\n'
    return head + body_start + render_body(profile, manifest, siblings) + chrome["tail"]


# -- Section pages (published mode only) ---------------------------------------

SECTION_PAGES: dict[str, dict[str, Any]] = {
    "index.html": {
        "template": "index.html",
        "path": f"/{SECTION_PATH}/",
        "title": "Open Architecture Profiles of Open-Source ADRs | Mneme HQ",
        "h1": "Open Architecture profiles",
        "description": (
            "Exploratory, independent profiles of the architecture decisions open-source projects"
            " record in their repositories, pinned to one commit and linked to evidence."
        ),
        "og_alt": "Open Architecture: exploratory, independent profiles of decisions open-source projects record.",
        "crumbs": [("Home", "/"), ("Open Architecture", None)],
        "schema_type": "CollectionPage",
    },
    "methodology/index.html": {
        "template": "methodology.html",
        "path": METHODOLOGY_URL_PATH,
        "title": "Open Architecture Profile Methodology | Mneme HQ",
        "h1": "Open Architecture methodology",
        "description": (
            "How Mneme HQ builds Open Architecture profiles: data used, evidence rules, documented"
            " and inferred decisions, snapshots, corrections and limitations."
        ),
        "og_alt": "Open Architecture methodology: data, evidence, snapshots, corrections and limitations.",
        "crumbs": [("Home", "/"), ("Open Architecture", f"/{SECTION_PATH}/"), ("Methodology", None)],
        "schema_type": "TechArticle",
    },
}
PROFILES_PLACEHOLDER = "<!-- oa:profiles -->"
BYLINE_PLACEHOLDER = "<!-- oa:byline -->"


def load_template(name: str, h1: str) -> str:
    try:
        text = (TEMPLATE_DIR / name).read_bytes().decode("utf-8").replace("\r\n", "\n")
    except (OSError, UnicodeDecodeError) as exc:
        raise BuildError(["template_unavailable"], [str(exc)]) from None
    if f"<h1>{e(h1)}</h1>" not in text:
        raise BuildError(["template_invalid"], [f"{name}: missing <h1>{h1}</h1>"])
    return text


def render_profile_cards(bundles: list[tuple[dict[str, Any], dict[str, Any]]]) -> str:
    out = []
    for profile, manifest in bundles:
        slug = profile["project_slug"]
        out.append(f'    <div class="oa-item" id="profile-{e(slug)}">\n')
        out.append(f'      <h3><a href="/{SECTION_PATH}/{e(slug)}/">{e(profile_h1(profile))}</a></h3>\n')
        out.append(f"      <p>{e(profile['summary'])}</p>\n")
        out.append('      <dl class="oa-fields">\n')
        rows = [("Repository", rev["repository"]) for rev in profile["source_revisions"]]
        rows += [("Pinned revision", rev["commit_sha"]) for rev in profile["source_revisions"]]
        rows += [
            ("Decisions", str(len(profile["decisions"]))),
            ("Snapshot", f"{manifest['snapshot_id']} (profile version {manifest['profile_version']})"),
            ("Profile date", profile["reviewed_at"]),
            ("Status", "Exploratory. Independent validation: deferred."
             + ("" if maintainer_reviewed(profile) else " Not reviewed by the project.")),
        ]
        out.extend(f"        <dt>{e(k)}</dt><dd>{e(v)}</dd>\n" for k, v in rows)
        out.append("      </dl>\n    </div>\n")
    return "".join(out)


def render_section_pages(bundles: list[tuple[dict[str, Any], dict[str, Any]]],
                         chrome: dict[str, str]) -> dict[str, str]:
    base = PRODUCTION_BASE_URL
    pages = {}
    for rel, meta in SECTION_PAGES.items():
        body = load_template(meta["template"], meta["h1"])
        if rel == "index.html":
            if body.count(PROFILES_PLACEHOLDER) != 1:
                raise BuildError(["template_invalid"], [f"{meta['template']}: needs one {PROFILES_PLACEHOLDER}"])
            body = body.replace(PROFILES_PLACEHOLDER, render_profile_cards(bundles).rstrip("\n"))
        if BYLINE_PLACEHOLDER in body:
            if body.count(BYLINE_PLACEHOLDER) != 1:
                raise BuildError(["template_invalid"], [f"{meta['template']}: more than one {BYLINE_PLACEHOLDER}"])
            body = body.replace(BYLINE_PLACEHOLDER, render_byline(SECTION_DATES).rstrip("\n"))
        url = f"{base}{meta['path']}"
        crumbs_ld = [(name, href if href is not None else meta["path"]) for name, href in meta["crumbs"]]
        published, modified = SECTION_DATES
        if meta["schema_type"] == "TechArticle":
            page_node: dict[str, Any] = {
                "@type": "TechArticle",
                "@id": f"{url}#article",
                "url": url,
                "headline": meta["h1"],
                "name": meta["h1"],
                "description": meta["description"],
                "inLanguage": "en",
                "mainEntityOfPage": {"@type": "WebPage", "@id": url},
                "isPartOf": {"@type": "CollectionPage", "@id": f"{base}/{SECTION_PATH}/#webpage"},
                "articleSection": SECTION_NAME,
                "datePublished": published,
                "dateModified": modified,
                "author": AUTHOR,
                "publisher": PUBLISHER,
                "image": f"{url}{CARD_NAME}",
            }
        else:
            page_node = {
                "@type": meta["schema_type"],
                "@id": f"{url}#webpage",
                "url": url,
                "name": meta["h1"],
                "description": meta["description"],
                "inLanguage": "en",
                "breadcrumb": {"@id": f"{url}#breadcrumb"},
                "datePublished": published,
                "dateModified": modified,
                "publisher": PUBLISHER,
            }
        if rel == "index.html":
            items = [
                {
                    "@type": "ListItem",
                    "position": i,
                    "url": f"{base}/{SECTION_PATH}/{p['project_slug']}/",
                    "name": profile_h1(p),
                }
                for i, (p, _) in enumerate(bundles, start=1)
            ]
            items.append({
                "@type": "ListItem",
                "position": len(items) + 1,
                "url": f"{base}{METHODOLOGY_URL_PATH}",
                "name": SECTION_PAGES["methodology/index.html"]["h1"],
            })
            page_node["mainEntity"] = {
                "@type": "ItemList",
                "name": "Open Architecture profiles and methodology",
                "numberOfItems": len(items),
                "itemListElement": items,
            }
        graph = {"@context": "https://schema.org", "@graph": [page_node, _breadcrumb_ld(base, url, crumbs_ld)]}
        head = render_head(
            chrome,
            title=meta["title"],
            og_title=meta["h1"],
            description=meta["description"],
            url=url,
            synthetic=False,
            image_alt=meta["og_alt"],
            extra_meta=[],
            graph=graph,
            article_dates=SECTION_DATES if meta["schema_type"] == "TechArticle" else None,
        )
        body_start = chrome["body_start"] + '<main id="main-content" tabindex="-1">\n'
        pages[rel] = head + body_start + _breadcrumb(meta["crumbs"]) + body.rstrip("\n") + "\n\n" + chrome["tail"]
    return pages


# -- Gate, guards and output ---------------------------------------------------


def _inside(path: Path, parent: Path) -> bool:
    a = os.path.normcase(str(path.resolve()))
    b = os.path.normcase(str(parent.resolve()))
    return a == b or a.startswith(b.rstrip(os.sep) + os.sep)


def _same(path: Path, other: Path) -> bool:
    return os.path.normcase(str(path.resolve())) == os.path.normcase(str(other.resolve()))


def load_bundles(bundle_dirs: list[str], source_root: str, allow_synthetic: bool
                 ) -> list[tuple[dict[str, Any], dict[str, Any]]]:
    """Gate every bundle; return (profile, manifest) pairs only if all pass."""
    reader = contract.directory_source_reader(source_root)
    reasons: set[str] = set()
    details: list[str] = []
    loaded: list[tuple[dict[str, Any], dict[str, Any]]] = []
    for bundle in bundle_dirs:
        codes = contract.check_publishable(bundle, source_reader=reader, allow_synthetic=allow_synthetic)
        if codes:
            reasons.update(codes)
            details.append(f"{bundle}: {', '.join(codes)}")
            continue
        root = Path(bundle)
        loaded.append((
            contract.load_json_file(root / "profile.json"),
            contract.load_json_file(root / "manifest.json"),
        ))
    if reasons:
        raise BuildError(reasons, details)
    _check_slugs(loaded)
    return loaded


def _check_slugs(loaded: list[tuple[dict[str, Any], dict[str, Any]]]) -> None:
    slugs = [profile["project_slug"] for profile, _ in loaded]
    duplicates = sorted({s for s in slugs if slugs.count(s) > 1})
    if duplicates:
        raise BuildError(["duplicate_slug"], [f"duplicate project_slug {s!r}" for s in duplicates])


# -- Anchor verification records -----------------------------------------------


def pin_commit() -> str:
    """The Core commit the site's contract port is pinned to."""
    return json.loads(PIN_FILE.read_bytes())["commit"]


def anchor_set_digest(profile: dict[str, Any]) -> str:
    """Digest of every anchor a profile cites, independent of evidence order."""
    rows = sorted(
        [ev["id"], ev["repository"], ev["commit_sha"], ev["path"], ev["start_line"], ev["end_line"],
         ev["content_sha256"]]
        for ev in profile["evidence"]
    )
    return contract.sha256_digest(contract.canonical_json(rows))


def derived_record_fields(profile: dict[str, Any], manifest: dict[str, Any], bundle_dir: Path
                          ) -> dict[str, Any]:
    """Record fields that follow from the committed bundle alone (CI recomputes these)."""
    pairs = sorted({(ev["repository"], ev["commit_sha"]) for ev in profile["evidence"]})
    return {
        "record_version": RECORD_VERSION,
        "snapshot_id": manifest["snapshot_id"],
        "profile_slug": manifest["profile_slug"],
        "profile_version": manifest["profile_version"],
        "snapshot_digest": manifest["snapshot_digest"],
        "profile_sha256": manifest["profile_sha256"],
        "profile_file_sha256": contract.sha256_digest((bundle_dir / "profile.json").read_bytes()),
        "manifest_file_sha256": contract.sha256_digest((bundle_dir / "manifest.json").read_bytes()),
        "anchors": {"count": len(profile["evidence"]), "digest": anchor_set_digest(profile)},
        "sources": [{"repository": r, "commit_sha": c} for r, c in pairs],
        "reader": RECORD_READER,
        "allow_synthetic": False,
        "site_contract_commit": pin_commit(),
    }


def record_reasons(record_path: Path, profile: dict[str, Any], manifest: dict[str, Any],
                   bundle_dir: Path) -> set[str]:
    """Reason codes for a committed verification record that does not vouch for this bundle."""
    if not record_path.is_file():
        return {"verification_record_missing"}
    try:
        record = contract.load_json_file(record_path)
    except contract.PublicationContractError:
        return {"verification_record_invalid"}
    if not isinstance(record, dict) or set(record) != RECORD_KEYS:
        return {"verification_record_invalid"}
    reasons: set[str] = set()
    for key, value in derived_record_fields(profile, manifest, bundle_dir).items():
        if record[key] != value:
            reasons.add("verification_record_mismatch")
    if record["core_commit"] != record["site_contract_commit"]:
        reasons.add("verification_record_mismatch")
    for key in ("core_commit", "data_engine_commit"):
        if not (isinstance(record[key], str) and _SHA_RE.fullmatch(record[key])):
            reasons.add("verification_record_invalid")
    if not (isinstance(record["reader_detail"], str) and record["reader_detail"].strip()):
        reasons.add("verification_record_invalid")
    try:
        date.fromisoformat(record["run_date"])
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", record["run_date"]):
            raise ValueError
    except (TypeError, ValueError):
        reasons.add("verification_record_invalid")
    if record["site_check_publishable"] != [] or record["core_check_publishable"] != []:
        reasons.add("verification_record_failed")
    return reasons


# -- Published allowlist -------------------------------------------------------


def _repo_path(root: Path, value: Any) -> Path | None:
    """A repo-relative POSIX path that stays inside data/open-architecture/, else None."""
    if not (isinstance(value, str) and value and "\\" not in value and not value.startswith("/")):
        return None
    if any(part in ("", ".", "..") for part in value.split("/")):
        return None
    path = root.joinpath(*value.split("/"))
    return path if _inside(path, root.joinpath(*DATA_SUBDIR)) else None


def load_published(allowlist: Path, *, root: Path | None = None
                   ) -> list[tuple[dict[str, Any], dict[str, Any], dict[str, Any]]]:
    """Gate every allowlisted bundle; return (profile, manifest, entry) triples only if all pass.

    Anchors are not re-read here (CI cannot reach the upstream clones). The
    gate must pass with anchor_verification_unavailable as its only code, and
    a committed record must vouch for exactly this bundle's anchors and digests.
    """
    root = REPO if root is None else root
    try:
        data = contract.load_json_file(allowlist)
    except (contract.PublicationContractError, OSError) as exc:
        raise BuildError(["allowlist_invalid"], [f"{allowlist}: {exc}"]) from None
    entries = data.get("profiles") if isinstance(data, dict) else None
    if (
        not isinstance(data, dict)
        or set(data) != {"allowlist_version", "publication_policy_ref", "profiles"}
        or data["allowlist_version"] != ALLOWLIST_VERSION
        or not (isinstance(data["publication_policy_ref"], str) and data["publication_policy_ref"])
        or not (isinstance(entries, list) and entries)
    ):
        raise BuildError(["allowlist_invalid"], [f"{allowlist}: not an {ALLOWLIST_VERSION} allowlist"])

    reasons: set[str] = set()
    details: list[str] = []
    loaded: list[tuple[dict[str, Any], dict[str, Any], dict[str, Any]]] = []
    for index, entry in enumerate(entries):
        where = f"{allowlist} profiles[{index}]"
        if not isinstance(entry, dict) or not (
            ALLOWLIST_ENTRY_REQUIRED <= set(entry) <= ALLOWLIST_ENTRY_REQUIRED | ALLOWLIST_ENTRY_OPTIONAL
        ):
            reasons.add("allowlist_invalid")
            details.append(f"{where}: wrong keys")
            continue
        bundle_dir = _repo_path(root, entry["bundle"])
        record_path = _repo_path(root, entry["verification"])
        meta = entry.get("meta_description")
        if bundle_dir is None or record_path is None or (
            meta is not None and not (isinstance(meta, str) and 0 < len(meta) <= META_DESCRIPTION_MAX)
        ):
            reasons.add("allowlist_invalid")
            details.append(f"{where}: bad bundle, verification or meta_description value")
            continue
        codes = set(contract.check_publishable(bundle_dir, source_reader=None, allow_synthetic=False))
        codes.discard("anchor_verification_unavailable")
        if codes:
            reasons.update(codes)
            details.append(f"{where}: {', '.join(sorted(codes))}")
            continue
        profile = contract.load_json_file(bundle_dir / "profile.json")
        manifest = contract.load_json_file(bundle_dir / "manifest.json")
        approval = manifest["approval"]
        expected = {
            "slug": manifest["profile_slug"],
            "profile_version": manifest["profile_version"],
            "snapshot_id": manifest["snapshot_id"],
            "snapshot_digest": manifest["snapshot_digest"],
            "profile_sha256": manifest["profile_sha256"],
            "approval_ref": approval["approval_ref"],
        }
        mismatched = sorted(k for k, v in expected.items() if entry[k] != v)
        if mismatched or manifest["synthetic"] is not False:
            reasons.add("allowlist_mismatch")
            details.append(f"{where}: allowlist differs from the bundle on {mismatched or ['synthetic']}")
        if entry["slug"] in RESERVED_SLUGS:
            reasons.add("reserved_slug")
            details.append(f"{where}: slug {entry['slug']!r} is reserved")
        if DISCLAIMER not in profile["limitations"]:
            reasons.add("disclaimer_missing")
            details.append(f"{where}: limitations lack the visible disclaimer")
        record_codes = record_reasons(record_path, profile, manifest, bundle_dir)
        if record_codes:
            reasons.update(record_codes)
            details.append(f"{where}: {', '.join(sorted(record_codes))}")
        loaded.append((profile, manifest, entry))
    if reasons:
        raise BuildError(reasons, details)
    _check_slugs([(p, m) for p, m, _ in loaded])
    return loaded


def render_all(bundles: list[tuple[dict[str, Any], dict[str, Any]]],
               meta_descriptions: dict[str, str] | None = None) -> dict[str, str]:
    chrome = load_chrome()
    meta_descriptions = meta_descriptions or {}
    links = [(f"/{SECTION_PATH}/{p['project_slug']}/", profile_h1(p)) for p, _ in bundles]
    return {
        f"{profile['project_slug']}/index.html": render_page(
            profile, manifest, chrome, meta_descriptions.get(profile["project_slug"]),
            [link for link in links if link[0] != f"/{SECTION_PATH}/{profile['project_slug']}/"],
        )
        for profile, manifest in bundles
    }


def render_published(loaded: list[tuple[dict[str, Any], dict[str, Any], dict[str, Any]]]) -> dict[str, str]:
    bundles = [(p, m) for p, m, _ in loaded]
    metas = {e_["slug"]: e_["meta_description"] for _, _, e_ in loaded if "meta_description" in e_}
    pages = render_all(bundles, metas)
    pages.update(render_section_pages(bundles, load_chrome()))
    return pages


def _owned_dir(directory: Path, allow_assets: bool) -> bool:
    children = list(directory.iterdir())
    if any(child.is_symlink() or not child.is_file() for child in children):
        return False
    names = {child.name for child in children}
    if "index.html" not in names:
        return False
    extra = names - {"index.html"}
    return not extra or (allow_assets and all(ASSET_RE.fullmatch(n) for n in extra))


def check_output_dir(out: Path, *, published: bool = False) -> None:
    """Refuse site/ (published mode may write only site/open-architecture/) and foreign files.

    Published output may also hold the section index.html and rendered OG
    cards (og-vN.png), which a rebuild carries over.
    """
    if _inside(out, SITE_DIR) and not (published and _same(out, SECTION_OUT)):
        raise BuildError(["output_inside_site_tree"], [f"{out} resolves inside {SITE_DIR}"])
    if out.exists():
        if not out.is_dir() or out.is_symlink():
            raise BuildError(["output_not_generator_owned"], [f"{out} is not a plain directory"])
        for entry in out.iterdir():
            if published and entry.is_file() and not entry.is_symlink() and (
                entry.name == "index.html" or ASSET_RE.fullmatch(entry.name)
            ):
                continue
            if not (entry.is_dir() and not entry.is_symlink() and _owned_dir(entry, published)):
                raise BuildError(
                    ["output_not_generator_owned"],
                    [f"{entry} is not generator output; refusing to replace {out}"],
                )


def write_atomic(pages: dict[str, str], out: Path, *, keep_assets: bool = False) -> None:
    """Stage every page in a sibling temp dir, then swap it in; never a partial tree.

    With keep_assets, og-vN.png cards beside a page that is still rendered are
    carried into the new tree.
    """
    out = out.resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=".oa-build-", dir=out.parent))
    old = out.parent / f".oa-old-{uuid.uuid4().hex}"
    try:
        for rel, text in sorted(pages.items()):
            target = staging / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            with open(target, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text)
            if keep_assets and (out / rel).parent.is_dir():
                for asset in sorted((out / rel).parent.iterdir()):
                    if asset.is_file() and not asset.is_symlink() and ASSET_RE.fullmatch(asset.name):
                        shutil.copy2(asset, target.parent / asset.name)
        if out.exists():
            os.rename(out, old)
        try:
            os.rename(staging, out)
        except OSError:
            if old.exists() and not out.exists():
                os.rename(old, out)
            raise
    finally:
        shutil.rmtree(staging, ignore_errors=True)
        shutil.rmtree(old, ignore_errors=True)


def compare_expected(pages: dict[str, str], expected: Path, *, html_only: bool = False) -> list[str]:
    """Reason codes for any byte difference between rendered pages and EXPECTED_DIR."""
    reasons: set[str] = set()
    if not expected.is_dir():
        return ["check_expected_missing"]
    actual = {
        p.relative_to(expected).as_posix()
        for p in expected.rglob("*")
        if p.is_file() and not (html_only and p.suffix != ".html")
    }
    for rel, text in pages.items():
        target = expected / rel
        if rel not in actual:
            reasons.add("check_expected_missing")
        elif target.read_bytes() != text.encode("utf-8"):
            reasons.add("check_mismatch")
    if actual - set(pages):
        reasons.add("check_unexpected_file")
    return sorted(reasons)


def _fail(reasons: Any, details: Any = ()) -> int:
    print("build_oa_profile: FAIL", file=sys.stderr)
    for detail in details:
        print(f"detail: {detail}", file=sys.stderr)
    for code in sorted(set(reasons)):
        print(f"reason: {code}", file=sys.stderr)
    return 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--bundle", action="append", metavar="DIR",
                        help="bundle directory (profile.json + manifest.json); repeatable")
    parser.add_argument("--source-root", metavar="DIR",
                        help="offline blob root <owner>/<repo>/<sha>/<path>; no network fetch")
    parser.add_argument("--published", metavar="FILE",
                        help="render the /open-architecture/ section from this allowlist "
                             "(data/open-architecture/published.json)")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--out", metavar="DIR", help="write pages here (replaced wholesale)")
    mode.add_argument("--check", metavar="EXPECTED_DIR",
                      help="render in memory and fail on any byte difference from EXPECTED_DIR")
    parser.add_argument("--allow-synthetic", action="store_true",
                        help="accept synthetic: true bundles (fixtures only; never with --published)")
    args = parser.parse_args(argv)
    published = args.published is not None
    if published:
        if args.bundle or args.source_root is not None or args.allow_synthetic:
            parser.error("--published cannot be combined with --bundle, --source-root or --allow-synthetic")
    elif not args.bundle or args.source_root is None:
        parser.error("--bundle and --source-root are required unless --published is given")

    # Every guard runs and reports before anything is rendered or written.
    reasons: set[str] = set()
    details: list[str] = []
    out = Path(args.out) if args.out is not None else None
    if out is not None:
        try:
            check_output_dir(out, published=published)
        except BuildError as exc:
            reasons.update(exc.reasons)
            details.extend(exc.details)
    try:
        if published:
            loaded = load_published(Path(args.published), root=REPO)
        else:
            bundles = load_bundles(args.bundle, args.source_root, args.allow_synthetic)
    except BuildError as exc:
        reasons.update(exc.reasons)
        details.extend(exc.details)
        # The site-tree guard is lifted only when every allowlisted bundle passes.
        if published and out is not None and _inside(out, SITE_DIR):
            reasons.add("output_inside_site_tree")
    if reasons:
        return _fail(reasons, details)
    try:
        pages = render_published(loaded) if published else render_all(bundles)
    except BuildError as exc:
        return _fail(exc.reasons, exc.details)

    if args.check is not None:
        reasons = compare_expected(pages, Path(args.check), html_only=published)
        if reasons:
            return _fail(reasons, [f"rendered output differs from {args.check}"])
        print(f"build_oa_profile: OK ({len(pages)} page(s) match {args.check})")
        return 0

    try:
        write_atomic(pages, out, keep_assets=published)
    except OSError as exc:
        return _fail(["output_write_failed"], [str(exc)])
    print(f"build_oa_profile: wrote {len(pages)} page(s) to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
