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
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import quote, urlencode

sys.path.insert(0, str(Path(__file__).resolve().parent))
import oa_profile_contract as contract  # noqa: E402
import surface_assets  # noqa: E402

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
RESERVED_SLUGS = frozenset({"methodology", "adr-examples"})

METHODOLOGY_URL_PATH = f"/{SECTION_PATH}/methodology/"
ADR_EXAMPLES_URL_PATH = f"/{SECTION_PATH}/adr-examples/"
AUDIT_URL_PATH = "/audit/"
# The site's published contact address (site/contact/index.html).
REVIEW_EMAIL = "theo@mnemehq.com"
# Public review intake (owner decision 2026-12-07): maintainers and users review
# profiles as GitHub issues in this repository, through prefilled issue forms.
REVIEW_REPO_URL = "https://github.com/MnemeHQ/open-architecture"
REVIEW_README_URL = f"{REVIEW_REPO_URL}#readme"
DECISION_REVIEW_FORM = f"{REVIEW_REPO_URL}/issues/new?template=decision-review.yml"
MISSING_DECISION_FORM = f"{REVIEW_REPO_URL}/issues/new?template=missing-decision.yml"
REVIEW_EFFORT_LINE = "Takes about two minutes per decision. A GitHub account is needed; reviews are public."
# Review links open the GitHub form in a new tab.
REVIEW_LINK_ATTRS = 'rel="noopener" target="_blank"'
NEW_TAB_NOTE = '<span class="oa-sr"> (opens in a new tab)</span>'
ANALYTICS_SCRIPT = '  <script src="/assets/js/oa-analytics-v2.js" defer></script>\n'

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
# Profiles are credited to the organisation, not a person (owner decision 2026-12-07):
# they describe other projects' decisions and invite maintainer review from Mneme HQ.
AUTHOR_NAME = "Mneme HQ"
AUTHOR_BYLINE = "Mneme HQ Open Architecture research"
AUTHOR_PATH = "/open-architecture/methodology/"
AUTHOR = {"@type": "Organization", "name": AUTHOR_NAME, "url": f"{PRODUCTION_BASE_URL}/"}
SECTION_NAME = "Open Architecture"

# Publication dates are editorial facts recorded here, so rendering never reads
# the clock. A profile without an entry renders with no dates (seo_check warns).
SECTION_DATES = ("2026-12-07", "2026-12-10")  # (datePublished, dateModified)
PROFILE_DATES = {
    "adrkit@v1": ("2026-12-07", "2026-12-10"),
    "backstage@v1": ("2026-12-07", "2026-12-10"),
    "counterfact@v1": ("2026-12-07", "2026-12-10"),
    "agentruntime@v1": ("2026-12-07", "2026-12-10"),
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
     "the discipline of discovering, formalising, distributing, enforcing and verifying the engineering decisions that AI coding agents must follow in agentic software development."),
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

# Page styles live in a versioned stylesheet, loaded only by these pages; the
# small script clamps long decision statements behind "Show more".
STYLESHEET_PATH = "/assets/css/open-architecture-v6.css"
STYLESHEET_LINK = f'  <link rel="stylesheet" href="{STYLESHEET_PATH}">\n'
PROFILE_SCRIPT = '  <script src="/assets/js/oa-profile-v3.js" defer></script>\n'

# The Open Architecture mark (brand kit v2, owner-approved 2026-12-08). The hero
# shows the white symbol, decorative beside the visible section name; the README
# badge is a stable versioned asset maintainers may link to. Both live outside
# SECTION_OUT, which the generator replaces wholesale.
OA_SYMBOL_PATH = "/assets/images/oa/oa-symbol-v1.svg"
OA_BADGE_PATH = "/assets/images/oa/oa-badge-v3.svg"
OA_MARK = f'  <img class="oa-mark" src="{OA_SYMBOL_PATH}" alt="" width="46" height="24">\n'
OA_BADGE_IMG = (f'<img src="{OA_BADGE_PATH}" alt="Open Architecture: View profile"'
                ' width="220" height="20">')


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


BODY_TAG_RE = re.compile(r"<body(?:\s[^>]*)?>")


def surface_chrome(chrome: dict[str, str]) -> dict[str, str]:
    """Give the borrowed chrome this section's own surface treatment.

    The chrome is copied from docs/decision-model, so the section's look must not depend on that
    page. Any surface stylesheet link it carries is dropped, the Open Architecture links
    (scripts/surface_assets.py) go right after base.css, and the <body> tag becomes the section's. Pure; a chrome without a base.css link or a <body> tag raises chrome_marker_missing.
    """
    lines = [ln for ln in chrome["head_links"].splitlines(keepends=True)
             if "/assets/css/surface" not in ln]
    at = next((i for i, ln in enumerate(lines) if "/assets/css/base.css" in ln), None)
    if at is None:
        raise BuildError(["chrome_marker_missing"], ["missing base.css link"])
    lines[at + 1:at + 1] = surface_assets.oa_links().splitlines(keepends=True)
    tag = f'<body class="{surface_assets.oa_body_class()}">'
    body_start, count = BODY_TAG_RE.subn(tag, chrome["body_start"], count=1)
    if count != 1:
        raise BuildError(["chrome_marker_missing"], ["missing <body> tag"])
    return {**chrome, "head_links": "".join(lines), "body_start": body_start}


def load_chrome() -> dict[str, str]:
    try:
        text = CHROME_PAGE.read_bytes().decode("utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise BuildError(["chrome_unavailable"], [str(exc)]) from None
    return surface_chrome(chrome_parts(text.replace("\r\n", "\n")))


# -- Rendering -----------------------------------------------------------------


def e(value: Any) -> str:
    """Escape any bundle value for a text node or a quoted attribute."""
    return html.escape(str(value), quote=True)


class Raw(str):
    """Markup that is already escaped or fixed, so a partial slot inserts it as it is."""


PARTIAL_DIR = TEMPLATE_DIR / "profile"
_SLOT_RE = re.compile(r"\{\{([a-z0-9_]+)\}\}")
_PARTIAL_CACHE: dict[Path, str] = {}


def load_partial(name: str) -> str:
    path = PARTIAL_DIR / f"{name}.html"
    if path not in _PARTIAL_CACHE:
        try:
            text = path.read_bytes().decode("utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            raise BuildError(["template_unavailable"], [str(exc)]) from None
        if "\r" in text:
            raise BuildError(["template_invalid"], [f"profile/{name}.html: CR in a template (LF only)"])
        _PARTIAL_CACHE[path] = text
    return _PARTIAL_CACHE[path]


def partial_slots(name: str) -> set[str]:
    return set(_SLOT_RE.findall(load_partial(name)))


def render_partial(name: str, /, **values: Any) -> str:
    """Fill a profile partial. Every slot must get a value and every value must have a slot.

    A value is escaped with e() unless it is Raw, so no bundle text reaches a page unescaped. The fill is one
    pass over the template, so a value that looks like a slot is never expanded.
    """
    text = load_partial(name)
    slots = set(_SLOT_RE.findall(text))
    if slots != set(values):
        raise BuildError(["template_invalid"], [
            f"profile/{name}.html: slots {sorted(slots)} do not match values {sorted(values)}"])
    return _SLOT_RE.sub(lambda m: values[m.group(1)] if isinstance(values[m.group(1)], Raw)
                        else e(values[m.group(1)]), text)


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


def _form_url(form: str, params: list[tuple[str, str]]) -> str:
    """A GitHub issue-form URL with prefilled fields, every value percent-encoded."""
    return form + "&" + urlencode(params, quote_via=quote, safe="")


def decision_review_url(profile: dict[str, Any], manifest: dict[str, Any], dec_id: str) -> str:
    """The decision-review form prefilled with title, profile, snapshot and decision."""
    slug = profile["project_slug"]
    return _form_url(DECISION_REVIEW_FORM, [
        ("title", f"Review: {slug} {dec_id}"),
        ("profile", slug),
        ("snapshot", manifest["snapshot_id"]),
        ("decision", dec_id),
    ])


def page_review_url(profile: dict[str, Any], manifest: dict[str, Any]) -> str:
    """The decision-review form prefilled with the profile and snapshot only."""
    return _form_url(DECISION_REVIEW_FORM, [
        ("profile", profile["project_slug"]),
        ("snapshot", manifest["snapshot_id"]),
    ])


def missing_decision_url(profile: dict[str, Any]) -> str:
    """The missing-decision form prefilled with the profile."""
    return _form_url(MISSING_DECISION_FORM, [("profile", profile["project_slug"])])


def review_link(url: str, text: str, cls: str = "") -> str:
    """A GitHub review link: new tab, noopener, maintainer review click event."""
    class_attr = f' class="{cls}"' if cls else ""
    return (f'<a href="{e(url)}"{class_attr} {REVIEW_LINK_ATTRS}'
            f' data-oa-event="oa_maintainer_review_click">{e(text)}{NEW_TAB_NOTE}</a>')


def missing_decision_link(profile: dict[str, Any], text: str, cls: str = "") -> str:
    """A link to the missing-decision form, with its own click event."""
    class_attr = f' class="{cls}"' if cls else ""
    return (f'<a href="{e(missing_decision_url(profile))}"{class_attr} {REVIEW_LINK_ATTRS}'
            f' data-oa-event="oa_missing_decision_click">{e(text)}{NEW_TAB_NOTE}</a>')


def email_link(manifest: dict[str, Any], text: str = "or email us", href: str | None = None) -> str:
    """The email fallback for anyone without a GitHub account."""
    return (f'<a href="{e(href or review_mailto(manifest))}" class="oa-email-link"'
            f' data-oa-event="oa_maintainer_review_click">{e(text)}</a>')


def _tree_url(repository: str, commit_sha: str) -> str:
    return f"https://github.com/{repository}/tree/{commit_sha}"


def _blob_url(repository: str, commit_sha: str, path: str) -> str:
    return f"https://github.com/{repository}/blob/{commit_sha}/{quote(path, safe='/', encoding='utf-8')}"


def _link(url: str, text: str) -> str:
    """A link to upstream source; every one reports oa_source_click."""
    return (f'<a href="{e(url)}" rel="nofollow noopener" target="_blank" data-oa-event="oa_source_click">'
            f'{e(text)}{NEW_TAB_NOTE}</a>')


def _evidence_list(ids: list[str], evidence: dict[str, dict[str, Any]], indent: str) -> str:
    items = []
    for ev_id in ids:
        ev = evidence[ev_id]
        start, end = ev["start_line"], ev["end_line"]
        span = f"line {start}" if start == end else f"lines {start}–{end}"
        text = f"{ev['repository']}: {ev['path']}, {span}"
        items.append(f"{indent}  <li>{_link(contract.pinned_github_url(ev), text)}</li>\n")
    return f'{indent}<ul class="oa-list">\n' + "".join(items) + f"{indent}</ul>\n"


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
    return text + f' &middot; By <a href="{AUTHOR_PATH}" data-oa-event="oa_methodology_click">{e(AUTHOR_BYLINE)}</a></p>\n'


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
        f"This page summarises {_plural(n, 'decision')} read from the public repository {revs}"
        f" (snapshot {manifest['snapshot_id']}). {split} Every statement links to the source lines it rests on."
        f" Here, {name} means the GitHub repository {repos}, not any other project with a similar name."
    )


def _profile_link(href: str, text: str, css: str = "") -> str:
    """A link to another profile; reports oa_profile_click with the target's slug."""
    slug = href.split("#", 1)[0].strip("/").rsplit("/", 1)[-1]
    cls = f' class="{css}"' if css else ""
    return f'<a{cls} href="{e(href)}" data-oa-event="oa_profile_click" data-oa-target="{e(slug)}">{e(text)}</a>'


def render_related(siblings: list[tuple[str, str]]) -> str:
    """Links to the rest of the section and to existing Mneme pages."""
    return render_partial(
        "related",
        profile_links=Raw("".join(f'      <li>{_profile_link(href, text)}</li>\n' for href, text in siblings)),
        section_url=f"/{SECTION_PATH}/",
        methodology_url=METHODOLOGY_URL_PATH,
        mneme_links=Raw("".join(f'      <li><a href="{e(href)}" data-oa-event="oa_related_click">{e(text)}</a>: {e(desc)}</li>\n'
                                for href, text, desc in RELATED_ON_MNEME)),
    )


# -- Dashboard facts: exact counts read from the bundle, never ratings -----------

# Information bubbles: what a number or label means, and why it matters to a
# reviewer. Generic copy about this page; never a claim about the project.
TIPS = {
    "decisions": ("Decisions: how many of the project's recorded decisions this page covers."
                  " It is a selection, so check the project's own documents for anything missing."),
    "documented": ("Stated directly: the decision is written down in the project's own documents."
                   " Higher means less interpretation on our side."),
    "inferred": ("Inferred: our reading across the cited sources, not something they state in so many"
                 " words. Read the evidence before you rely on one of these."),
    "lifecycle": ("Lifecycle known: decisions whose status, such as accepted, is recorded."
                  " Where it is unknown, check the cited source before you treat the decision as current."),
    "maintainer": ("Maintainer reviewed: how many decisions the project's maintainers have confirmed."
                   " Reviews happen in public on GitHub. Until a maintainer confirms a decision,"
                   " treat it as our reading, not theirs."),
    "version": ("The exact version we read: every link on this page points to this commit."
                " The project may have changed since, so compare with the latest version before you act."),
    "repository": ("The public repository this page reads. We are independent and not affiliated"
                   " with the project."),
    "profile_date": ("The date we wrote this profile. It covers only the version we read; later changes"
                     " to the project are not covered. The byline shows the publication date, which can differ."),
    "validation": ("No independent reviewer has checked this page against the source yet."
                   " Treat it as a careful first reading."),
    "not_reviewed": ("Nobody from the project has reviewed this page yet. Until they do, it is our"
                     " reading of their documents, not theirs."),
    "projects": ("Projects: how many open-source projects have a published page so far."),
    "all_decisions": ("Decisions: the total across all published pages. Each page covers a selection,"
                      " not everything a project has recorded."),
    "all_maintainer": ("Maintainer reviewed: decisions confirmed by the projects' own maintainers."
                       " Reviews happen in public on GitHub. Until then, every page is our reading,"
                       " not theirs."),
}

def tip(tip_id: str, label: str, text: str) -> str:
    """An accessible information bubble: a button described by a tooltip.

    Shown on hover, keyboard focus and tap (CSS, plus oa-profile-v2.js for tap
    and Escape). The text stays in the DOM, so aria-describedby always resolves.
    """
    return (
        f'<span class="oa-tip"><button type="button" class="oa-tip-btn" aria-label="What {e(label)} means"'
        f' aria-describedby="{e(tip_id)}">i</button>'
        f'<span class="oa-tip-text" role="tooltip" id="{e(tip_id)}">{e(text)}</span></span>'
    )


def profile_facts(profile: dict[str, Any], manifest: dict[str, Any]) -> dict[str, int]:
    """Counts the dashboard shows. Every value is a count of bundle fields."""
    decisions = profile["decisions"]
    return {
        "decisions": len(decisions),
        "documented": sum(1 for d in decisions if d["interpretation"] == "documented"),
        "inferred": sum(1 for d in decisions if d["interpretation"] == "inferred"),
        "evidence": len(profile["evidence"]),
        "lifecycle_stated": sum(1 for d in decisions if d["lifecycle"] is not None),
        "rationale_stated": sum(1 for d in decisions if d["rationale"] is not None),
        "maintainer_reviewed": sum(
            1 for d in decisions if d["review_status"] in contract.MAINTAINER_REVIEW_STATUSES
        ),
        "exclusions": len(manifest.get("exclusions") or []),
    }


def _ring(n: int, d: int) -> str:
    """A fraction ring; the visible "n of d" text is its text equivalent."""
    dash = 0.0 if d == 0 else round(100 * n / d, 1)
    cls = "oa-ring oa-ring--zero" if n == 0 else "oa-ring"
    return (
        f'<span class="{cls}"><span class="oa-ring-text">{n}<small>of {d}</small></span>'
        '<svg viewBox="0 0 36 36" aria-hidden="true" focusable="false">'
        '<circle class="oa-ring-track" cx="18" cy="18" r="15.9155"/>'
        f'<circle class="oa-ring-fill" cx="18" cy="18" r="15.9155" stroke-dasharray="{dash:g} 100"/>'
        "</svg></span>"
    )


def _stat(label: str, value_html: str, tip_id: str, tip_text: str, indent: str, *, text: bool = False,
          caption: str | None = None) -> str:
    value_cls = "oa-stat-text" if text else "oa-stat-value"
    cap = f'<dd class="oa-stat-caption">{caption}</dd>' if caption else ""
    return (
        f'{indent}<div class="oa-stat"><dt>{e(label)} {tip(tip_id, label, tip_text)}</dt>'
        f'<dd class="{value_cls}">{value_html}</dd>{cap}</div>\n'
    )


def _decision_links(decisions: list[dict[str, Any]]) -> str:
    return ", ".join(f'<a href="#{e(d["id"])}">{e(d["title"])}</a>' for d in decisions)


def _stat_plain(label: str, value: str, caption: str, indent: str, modifier: str = "") -> str:
    """A stat with no information bubble: Tier 1 must read without hovering. An empty caption is omitted."""
    cls = f"oa-stat oa-stat--{modifier}" if modifier else "oa-stat"
    cap = f'<dd class="oa-stat-caption">{e(caption)}</dd>' if caption else ""
    return f'{indent}<div class="{cls}"><dt>{e(label)}</dt><dd class="oa-stat-value">{e(value)}</dd>{cap}</div>\n'


def coverage_of(presentation: dict[str, Any] | None) -> dict[str, Any] | None:
    cov = (presentation or {}).get("coverage")
    return cov if isinstance(cov, dict) else None


def inventory_of(presentation: dict[str, Any] | None) -> dict[str, str] | None:
    """For a project with nothing to count: a clause and a short caption, both written by hand."""
    inv = (presentation or {}).get("inventory")
    return inv if isinstance(inv, dict) else None


def render_tier1(profile: dict[str, Any], manifest: dict[str, Any], presentation: dict[str, Any] | None,
                 indent: str = "  ") -> str:
    """First view: four plain counts, a label and a number each. No prose, no buttons.

    Same four panels as the hub, for this one project. "Inferred" is the count of decisions that are our own reading count: zero is a
    result, so it is shown even then.
    """
    f = profile_facts(profile, manifest)
    i2, i3 = indent + "  ", indent + "    "
    return (
        f'{indent}<section class="oa-exec oa-tier1" id="summary" aria-labelledby="summary-heading">\n'
        f'{i2}<h2 class="oa-kicker" id="summary-heading">In short</h2>\n'
        f'{i2}<dl class="oa-stats oa-stats--facts">\n'
        + _stat_plain("Decisions", str(f["decisions"]), "", i3)
        + _stat_plain("Links to source lines", str(f["evidence"]), "", i3)
        + _stat_plain("With a stated reason", str(f["rationale_stated"]), "", i3)
        + _stat_plain("Inferred", str(f["inferred"]), "", i3, "inferred" if f["inferred"] else "")
        + f"{i2}</dl>\n"
        f"{indent}</section>\n\n"
    )


def irt_points(profile: dict[str, Any], manifest: dict[str, Any]) -> list[tuple[str, str]]:
    """Governance: intent, risk and accountability of the DECISIONS, as (label, line) pairs from bundle counts only.

    Accountability here is who decided or owns a decision, which profiles do not record. Whether maintainers
    have reviewed our profile is a property of the record, not of the decision, and lives in the Maintainers row.
    Profiles have no risk or owner fields, so those lines say what is missing without promising it.
    """
    f = profile_facts(profile, manifest)
    n, why = f["decisions"], f["rationale_stated"]
    if why == n:
        intent = f"We recorded a reason for all {n} decisions."
    elif why == 0:
        intent = f"We recorded no reason for any of the {n} decisions."
    else:
        intent = f"We recorded a reason for {why} of {n} decisions."
    return [
        ("Intent", intent),
        ("Risk", "Profiles do not capture a decision's consequences or risks."),
        ("Accountability", "Profiles do not record who decided or owns a decision."),
    ]


def basis_line(profile: dict[str, Any], manifest: dict[str, Any]) -> str:
    """Who made the profile: one short line. The independence and no-affiliation wording is required on every
    profile (open-architecture-generator.md). Whether the maintainers have confirmed anything is the
    Accountability line of the Intent / risk / accountability row; the other limits (documents only, pinned
    commit, independent validation deferred) live in Limitations and Snapshot."""
    return f"Mneme HQ did this work independently. {profile['project_name']} is not affiliated."


def render_tier2(profile: dict[str, Any], manifest: dict[str, Any], presentation: dict[str, Any] | None,
                 indent: str = "  ") -> str:
    """Second view: a short report block of facts, as label and value rows."""
    f = profile_facts(profile, manifest)
    n = f["decisions"]
    by_id = {d["id"]: d for d in profile["decisions"]}
    cov, inv = coverage_of(presentation), inventory_of(presentation)
    i2 = indent + "  "
    rows: list[tuple[str, str]] = []
    if cov:
        rows.append(("Read from", e(f"{cov['cited']} of {cov['total']} {cov['unit']}")))
    elif inv:
        rows.append(("Read from", e(inv["clause"].split(". ")[0].removeprefix("read from "))))
    pins = " ".join(
        _link(_tree_url(r["repository"], r["commit_sha"]), r["commit_sha"][:7]) for r in profile["source_revisions"]
    )
    rows.append(("Version read", f"Commit {pins}"))
    proposed = sum(1 for d in profile["decisions"] if d["lifecycle"] == "proposed")
    status = f"{f['lifecycle_stated']} of {n}"
    if proposed:
        status += f". {proposed} {'is a proposal' if proposed == 1 else 'are proposals'} the project has not adopted."
    rows.append(("Status stated", e(status)))
    picks = (presentation or {}).get("selected_findings") or []
    if picks:
        items = "".join(f'<li><a href="#{e(i)}">{e(by_id[i]["title"])}</a></li>' for i in picks)
        rows.append(("Examples", f'<ul class="oa-exec-actions" aria-label="Examples">{items}'
                                 "</ul>"
                                 f'<p class="oa-exec-note">{e(presentation["selection_note"])}</p>'))
    inferred = [d for d in profile["decisions"] if d["interpretation"] == "inferred"]
    if inferred:
        titles = ", ".join(f"\u201c<a href=\"#{e(d['id'])}\">{e(d['title'])}</a>\u201d" for d in inferred)
        rows.append(("Inferred", titles + e(" across several sources, not stated in the documents. Check the evidence first.")))
    irt = "".join(f"<li><strong>{e(k)}:</strong> {e(v)}</li>" for k, v in irt_points(profile, manifest))
    rows.append(("Governance", f'<ul class="oa-exec-actions">{irt}</ul>'))
    rows.append(("Basis", e(basis_line(profile, manifest))))
    confirmed = (f"{f['maintainer_reviewed']} of {n} decisions confirmed or corrected by the maintainers. "
                 if f["maintainer_reviewed"] else "")
    rows.append(("Maintainers",
                 f"{e(confirmed)}{review_link(page_review_url(profile, manifest), 'Confirm or correct this page', 'oa-act')} or "
                 f"{missing_decision_link(profile, 'suggest a missing decision', 'oa-act')} on GitHub. Reviews are public."))
    body = "".join(f"{i2}  <div><dt>{e(k)}</dt><dd>{v}</dd></div>\n" for k, v in rows)
    return (
        f'{indent}<section class="oa-exec oa-tier2" id="meaning" aria-labelledby="meaning-heading">\n'
        f'{i2}<h2 class="oa-kicker" id="meaning-heading">Scope and basis</h2>\n'
        f'{i2}<dl class="oa-exec-list">\n{body}{i2}</dl>\n{indent}</section>\n\n'
    )


def decision_mailto(manifest: dict[str, Any], dec_id: str) -> str:
    subject = f"Open Architecture review: {manifest['snapshot_id']} {dec_id}"
    return f"mailto:{REVIEW_EMAIL}?subject={quote(subject, safe='')}"


def _chip(text: str, modifier: str = "", bubble: str = "") -> str:
    cls = f"oa-chip oa-chip--{modifier}" if modifier else "oa-chip"
    return f'<li class="{cls}">{e(text)}{bubble}</li>'


# Source type: the kind of file a decision comes from, read from the paths it cites. Nothing is judged:
# a path either looks like a decision record, a principles document, a README or a guide, or it does not.
SOURCE_KIND_ORDER = ("adr", "principles", "readme", "guide", "document")
SOURCE_KIND_LABELS = {"adr": "ADR", "principles": "design principles", "readme": "README",
                      "guide": "guide", "document": "document"}


SOURCE_LEGEND = ("Source is the kind of file it comes from, such as an ADR (architecture decision record),"
                 " design principles, a README or a guide.")

# Scope is free text and null on most decisions. It is shown only on a profile where at least one decision
# records it; there, a decision without it says so quietly, so its absence is never read as "applies everywhere".
SCOPE_LABEL = "Applies to"
SCOPE_ABSENT = "not recorded"
SCOPE_LEGEND = ("Applies to is where the project says the decision holds, quoted or closely paraphrased from the"
                " cited lines; it is not something Mneme enforces.")


def profile_has_scope(profile: dict[str, Any]) -> bool:
    return any(dec["scope"] is not None for dec in profile["decisions"])


def source_kind(path: str) -> str:
    low = path.lower().replace("\\", "/")
    name = low.rsplit("/", 1)[-1]
    if re.search(r"(^|/)(adr|adrs|architecture-decisions?)/", low):
        return "adr"
    if "principles" in name:
        return "principles"
    if name.startswith("readme"):
        return "readme"
    if name.startswith("contributing") or "guide" in name:
        return "guide"
    return "document"


def source_label(paths: list[str]) -> str:
    """"ADR", "README + guide": the distinct kinds of file a decision cites, in a fixed order."""
    kinds = {source_kind(p) for p in paths}
    return " + ".join(SOURCE_KIND_LABELS[k] for k in SOURCE_KIND_ORDER if k in kinds)


def _natural(text: str) -> list[Any]:
    """Natural sort key: "adr9" before "adr10", "0006-x" before "0010-y". Strings sit at even positions and
    integers at odd ones, so two keys always compare."""
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", text.lower())]


def ordered_decisions(profile: dict[str, Any]) -> list[dict[str, Any]]:
    """Decisions in the order a reader meets them in the project's own documents: by the kind of file first
    (ADRs, then design principles, README, guides, other documents), then by the cited file's number or name,
    then by id. It is a presentation order computed from the cited paths, so it never changes a bundle or a
    digest, and it ranks nothing by importance."""
    paths = {ev["id"]: ev["path"] for ev in profile["evidence"]}
    rank = {kind: i for i, kind in enumerate(SOURCE_KIND_ORDER)}

    def key(dec: dict[str, Any]) -> tuple[Any, ...]:
        cited = sorted((rank[source_kind(paths[i])], _natural(paths[i])) for i in dec["evidence_ids"])
        return (cited[0] if cited else (len(rank), []), _natural(dec["id"]))

    return sorted(profile["decisions"], key=key)


def render_decision(index: int, dec: dict[str, Any], evidence: dict[str, dict[str, Any]],
                    manifest: dict[str, Any], profile: dict[str, Any], indent: str = "      ",
                    show_scope: bool = False) -> str:
    """One calm panel: title, two or three plain chips, statement and a list of folds, with a quiet review link top right.

    Facts live once: the chips carry interpretation, lifecycle, scope and review status. The
    labels are explained once above the list, so the panel has no information bubbles. The
    "Applies to" chip appears only when show_scope is set (some decision on the profile has a scope);
    a decision without one then shows a quiet "Applies to: not recorded".
    """
    dec_id = dec["id"]
    inferred = dec["interpretation"] == "inferred"
    ids = dec["evidence_ids"]
    lifecycle = dec["lifecycle"]
    chips = [
        _chip("Inferred", "inf") if inferred else _chip("Documented", "doc"),
        _chip(f"Source: {source_label([evidence[i]['path'] for i in ids])}"),
        _chip(f"Lifecycle: {lifecycle}" if lifecycle is not None else "Lifecycle: unknown",
              "" if lifecycle is not None else "quiet"),
    ]
    if show_scope:
        chips.append(_chip(f"{SCOPE_LABEL}: {dec['scope']}") if dec["scope"] is not None
                     else _chip(f"{SCOPE_LABEL}: {SCOPE_ABSENT}", "quiet"))
    if dec["review_status"] != "unreviewed":
        chips.append(_chip(REVIEW_STATUS_LABELS[dec["review_status"]], "ok"))
    i2 = indent + "  "
    out = [
        f'{indent}<article class="oa-dec{" oa-dec--inferred" if inferred else ""}" id="{e(dec_id)}"'
        f' aria-labelledby="{e(dec_id)}-title">\n',
        f'{i2}<header class="oa-dec-head">\n',
        f'{i2}  <span class="oa-dec-num" aria-hidden="true">{index:02d}</span>\n',
        f"{i2}  <div>\n",
        f'{i2}    <h3 id="{e(dec_id)}-title"><a href="#{e(dec_id)}">{e(dec["title"])}</a></h3>\n',
        f'{i2}    <ul class="oa-chips" aria-label="Decision facts">{"".join(chips)}</ul>\n',
        f"{i2}  </div>\n",
        f'{i2}  {review_link(decision_review_url(profile, manifest, dec_id), "Review this decision", "oa-review-link")}\n',
        f"{i2}</header>\n",
        f'{i2}<div class="oa-dec-body">\n',
        f'{i2}  <p class="oa-stmt" id="{e(dec_id)}-statement" data-oa-clamp>{e(dec["statement"])}</p>\n',
        f'{i2}  <div class="oa-folds">\n',
    ]
    if dec["rationale"] is not None:
        out.append(
            f'{i2}    <details class="oa-fold"><summary>Why</summary>'
            f'<div class="oa-fold-body"><p>{e(dec["rationale"])}</p></div></details>\n'
        )
    else:
        out.append(f'{i2}    <p class="oa-fold-unknown">Why is <span>unknown</span></p>\n')
    if dec["limitations"]:
        items = "".join(f"<li>{e(item)}</li>" for item in dec["limitations"])
        out.append(
            f'{i2}    <details class="oa-fold"><summary>Limits <span class="oa-count">'
            f'{len(dec["limitations"])}</span></summary><div class="oa-fold-body"><ul>{items}</ul></div>'
            "</details>\n"
        )
    latest = ""
    if ids:
        first = evidence[ids[0]]
        latest = (
            '<p class="oa-fold-latest">'
            + _link(_blob_url(first["repository"], "HEAD", first["path"]), "Check it still holds at the latest version")
            + "</p>"
        )
    out.append(
        f'{i2}    <details class="oa-fold"><summary>Evidence <span class="oa-count">{len(ids)}</span></summary>\n'
        f'{i2}      <div class="oa-fold-body">\n'
        + _evidence_list(ids, evidence, i2 + "        ")
        + f"{i2}        {latest}\n{i2}      </div>\n{i2}    </details>\n"
    )
    out.append(f"{i2}  </div>\n")
    out.append(f"{i2}</div>\n{indent}</article>\n")
    return "".join(out)


@dataclass(frozen=True)
class SectionContext:
    """What every profile section renderer reads. Built once per page, never mutated."""

    profile: dict[str, Any]
    manifest: dict[str, Any]
    siblings: list[tuple[str, str]]
    presentation: dict[str, Any] | None
    name: str
    evidence: dict[str, dict[str, Any]]
    url: str
    dates: tuple[str, str] | None


def section_context(profile: dict[str, Any], manifest: dict[str, Any],
                    siblings: list[tuple[str, str]] | None = None,
                    presentation: dict[str, Any] | None = None) -> SectionContext:
    base = page_base_url(manifest)
    return SectionContext(
        profile=profile,
        manifest=manifest,
        siblings=siblings or [],
        presentation=presentation,
        name=profile["project_name"],
        evidence={ev["id"]: ev for ev in profile["evidence"]},
        url=f"{base}/{SECTION_PATH}/{profile['project_slug']}/",
        dates=profile_dates(manifest),
    )


def _always(_ctx: SectionContext) -> bool:
    return True


@dataclass(frozen=True)
class Section:
    """One entry in the profile page's section table.

    `id` names the entry in the table and is unique. `anchor` is the DOM id the entry's output
    carries (None when it has none), so a test can tell a section is present. A leaf has a
    `render`; a container has `children` and the markup it opens and closes with. `applies`
    decides whether the entry appears at all: a section that does not apply, and everything
    inside it, renders nothing, with no placeholder wording.
    """

    id: str
    render: Callable[[SectionContext], str] | None = None
    applies: Callable[[SectionContext], bool] = _always
    anchor: str | None = None
    opening: str = ""
    closing: str = ""
    children: tuple["Section", ...] = ()


def render_breadcrumb(ctx: SectionContext) -> str:
    return _breadcrumb([("Home", "/"), ("Open Architecture", f"/{SECTION_PATH}/"), (ctx.name, None)])


def render_hero(ctx: SectionContext) -> str:
    profile = ctx.profile
    repos = "".join(
        f'<li class="oa-chip">{_link(f"https://github.com/{r["repository"]}", r["repository"])}'
        "</li>"
        for r in profile["source_revisions"]
    )
    return render_partial(
        "hero",
        oa_mark=Raw(OA_MARK),
        h1=profile_h1(profile),
        summary=(ctx.presentation or {}).get("standfirst") or profile["summary"],
        repos=Raw(repos),
        reviewed_at=profile["reviewed_at"],
        byline=Raw(render_byline(ctx.dates)),
    )


def render_summary(ctx: SectionContext) -> str:
    return render_tier1(ctx.profile, ctx.manifest, ctx.presentation)


def render_meaning(ctx: SectionContext) -> str:
    return render_tier2(ctx.profile, ctx.manifest, ctx.presentation)


def render_decisions(ctx: SectionContext) -> str:
    """Decisions: one scannable panel each, details folded away."""
    profile = ctx.profile
    decisions = ordered_decisions(profile)
    show_scope = profile_has_scope(profile)
    return render_partial(
        "decisions",
        name=ctx.name,
        count_text=_plural(len(decisions), "decision"),
        source_legend=Raw(SOURCE_LEGEND),
        scope_legend=Raw(f" {SCOPE_LEGEND}" if show_scope else ""),
        count=len(decisions),
        toc_items=Raw("".join(f'        <li><a href="#{e(dec["id"])}">{e(dec["title"])}</a></li>\n'
                              for dec in decisions)),
        panels=Raw("".join(render_decision(i, dec, ctx.evidence, ctx.manifest, profile, show_scope=show_scope)
                           for i, dec in enumerate(decisions, start=1))),
    )


def has_components(ctx: SectionContext) -> bool:
    return bool(ctx.profile["components"])


def render_components(ctx: SectionContext) -> str:
    """Components and relationships: the accessible text equivalent, stated edges only."""
    components = ctx.profile["components"]
    relationships = ctx.profile["relationships"]
    names = {c["id"]: c["name"] for c in components}
    items = "".join(
        f'      <li id="{e(comp["id"])}"><strong>{e(comp["name"])}</strong>: {e(comp["description"])}\n'
        + _evidence_list(comp["evidence_ids"], ctx.evidence, "        ")
        + "      </li>\n"
        for comp in components
    )
    rel_items = "".join(
        f"      <li>{e(names[rel['from']])} <em>{e(rel['kind'].replace('_', ' '))}</em> {e(names[rel['to']])}\n"
        + _evidence_list(rel["evidence_ids"], ctx.evidence, "        ")
        + "      </li>\n"
        for rel in relationships
    )
    return render_partial(
        "components",
        items=Raw(items),
        relationships=Raw(render_partial("components-relationships", items=Raw(rel_items)) if relationships else ""),
    )


def has_controls(ctx: SectionContext) -> bool:
    return bool(ctx.profile["controls"])


def has_explainer(ctx: SectionContext) -> bool:
    return bool((ctx.presentation or {}).get("explainer"))


def render_explainer(ctx: SectionContext) -> str:
    """A short plain-language overview built only from this profile's decisions, after the decision list. Each
    item is a bold lead-in on its own line (the .oa-steps list style) and links to the first
    decision it rests on and says how many it draws on; the wording lives in presentation.json (editorial,
    bound to the snapshot digest), so the bundle and its digest never change."""
    ex = ctx.presentation["explainer"]
    items = []
    for item in ex["items"]:
        ids = item["decision_ids"]
        count = _plural(len(ids), "decision")
        items.append(f'      <li><div><strong>{e(item["title"])}</strong>{e(item["body"])}'
                     f' <a href="#{e(ids[0])}">({count})</a></div></li>\n')
    return render_partial("explainer", heading=ex["heading"], note=ex["note"], items=Raw("".join(items)))


def render_controls(ctx: SectionContext) -> str:
    items = "".join(
        f'      <li id="{e(ctl["id"])}"><span class="oa-label">{e(CONTROL_STATUS_LABELS[ctl["status"]])},'
        f" not enforcement proof</span> {e(ctl['description'])}\n"
        + _evidence_list(ctl["evidence_ids"], ctx.evidence, "        ")
        + "      </li>\n"
        for ctl in ctx.profile["controls"]
    )
    return render_partial("controls", items=Raw(items))


def render_badge_section(ctx: SectionContext) -> str:
    return render_badge(ctx.url)


def render_about(ctx: SectionContext) -> str:
    """About: the answer-first summary and the methodology link."""
    return render_partial("about", glance=glance_text(ctx.profile, ctx.manifest),
                          methodology_url=METHODOLOGY_URL_PATH)


def render_limitations(ctx: SectionContext) -> str:
    exclusions = ctx.manifest.get("exclusions") or []
    excluded = (render_partial("limitations-excluded",
                               items=Raw("".join(f"      <li>{e(item)}</li>\n" for item in exclusions)))
                if exclusions else "")
    return render_partial(
        "limitations",
        items=Raw("".join(f"      <li>{e(item)}</li>\n" for item in ctx.profile["limitations"])),
        exclusions=Raw(excluded),
    )


def render_source(ctx: SectionContext) -> str:
    profile, manifest = ctx.profile, ctx.manifest
    revisions = "".join(
        f"      <li>{_link(_tree_url(rev['repository'], rev['commit_sha']), f'{rev["repository"]} at {rev["commit_sha"]}')}"
        f" &middot; Licence: {e(rev['license'])}"
        f" ({_link(_blob_url(rev['repository'], rev['commit_sha'], rev['license_ref']), rev['license_ref'])})</li>\n"
        for rev in profile["source_revisions"]
    )
    return render_partial(
        "source",
        upstream=Raw(_link(profile["upstream_url"], profile["upstream_url"])),
        revisions=Raw(revisions),
        attribution=manifest["license_attribution"]["attribution_text"],
    )


def render_snapshot(ctx: SectionContext) -> str:
    profile, manifest, presentation = ctx.profile, ctx.manifest, ctx.presentation
    rows: list[tuple[str, Any]] = [
        ("Snapshot", manifest["snapshot_id"]),
        ("Profile version", manifest["profile_version"]),
        ("Snapshot digest", manifest["snapshot_digest"]),
    ]
    rows += [("Pinned revision", f"{r['repository']} at {r['commit_sha']}") for r in profile["source_revisions"]]
    rows += [
        ("Profile date", profile["reviewed_at"]),
        ("Unique evidence links", len(profile["evidence"])),
        ("Licence", ", ".join(dict.fromkeys(r["license"] for r in profile["source_revisions"]))),
        ("Methodology", profile["methodology_version"]),
        ("Independent validation", "Deferred"),
    ]
    if coverage_of(presentation):
        rows.append(("Selection basis", coverage_of(presentation)["basis"]))
    # Identifiers (snapshot id, digest, pinned commit) are set in the mono face; the dd keeps no class
    # so its text and the tested "<dt>..</dt><dd>..</dd>" pairs are unchanged.
    mono = {"Snapshot", "Snapshot digest", "Pinned revision"}
    items = "".join(
        f'      <div class="{"oa-rec-row oa-rec-id" if label in mono else "oa-rec-row"}">'
        f"<dt>{e(label)}</dt><dd>{e(value)}</dd></div>\n"
        for label, value in rows
    )
    return render_partial("snapshot", rows=Raw(items))


def render_cite(ctx: SectionContext) -> str:
    """How to cite: the snapshot is the citable unit; decisions have stable anchors."""
    profile, manifest, url = ctx.profile, ctx.manifest, ctx.url
    first = profile["decisions"][0]["id"]
    revs = "; ".join(f"{r['repository']} at {r['commit_sha']}" for r in profile["source_revisions"])
    published = f" Published {human_date(ctx.dates[0])}." if ctx.dates else ""
    citation = (
        f"Mneme HQ. {profile_h1(profile)}. Open Architecture profile, snapshot {manifest['snapshot_id']}"
        f" (profile version {manifest['profile_version']}, {manifest['snapshot_digest']}). Source: {revs}."
        f"{published} {url}"
    )
    return render_partial("cite", citation=citation, example=f"{url}#{first}")


def render_related_section(ctx: SectionContext) -> str:
    return render_related(ctx.siblings)


def render_review(ctx: SectionContext) -> str:
    """Review and next-step CTAs: one end block, two destinations."""
    return render_partial(
        "review",
        name=ctx.name,
        email_link=Raw(email_link(ctx.manifest, "email us")),
        effort=REVIEW_EFFORT_LINE,
        audit_url=AUDIT_URL_PATH,
        review_link=Raw(review_link(page_review_url(ctx.profile, ctx.manifest), "Review this page on GitHub",
                                    "cta-btn-outline")),
    )


# The profile page body, in page order. Adding, removing or reordering a section is an edit to this
# table. Tier 1 (senior leaders) and tier 2 (heads of department) come first, then tier 3: one panel
# per decision, components and controls, the badge card, and one closed fold holding method, limits,
# source, snapshot and citation. oa-profile-v3.js opens the fold when a link or address points
# inside it. Related and the end block follow outside the fold.
PROFILE_SECTIONS: tuple[Section, ...] = (
    Section("page", opening='<div class="oa-page">\n', closing="</div>\n\n", children=(
        Section("breadcrumb", render_breadcrumb),
        Section("hero", render_hero),
        Section("wrap", opening='<div class="wrap">\n\n', closing="</div>\n", children=(
            Section("summary", render_summary, anchor="summary"),
            Section("meaning", render_meaning, anchor="meaning"),
            Section("decisions", render_decisions, anchor="decisions"),
            Section("explainer", render_explainer, applies=has_explainer, anchor="explainer"),
            Section("components", render_components, applies=has_components, anchor="components"),
            Section("controls", render_controls, applies=has_controls, anchor="controls"),
            Section("badge", render_badge_section, anchor="readme-badge"),
            Section(
                "method",
                anchor="method",
                opening=(
                    '  <details class="oa-fold oa-method" id="method">\n'
                    "    <summary>Method, limits and citation</summary>\n"
                    '    <div class="oa-method-body">\n'
                ),
                closing="    </div>\n  </details>\n\n",
                children=(
                    Section("about", render_about, anchor="about-this-profile"),
                    Section("limitations", render_limitations, anchor="limitations"),
                    # Source and snapshot are two label/value records on one shared label column
                    # (surface-oa-v1.css, "Profile footer").
                    Section("reference", opening='  <div class="oa-ref">\n', closing="  </div>\n\n", children=(
                        Section("source", render_source, anchor="source"),
                        Section("snapshot", render_snapshot, anchor="snapshot"),
                    )),
                    Section("cite", render_cite, anchor="cite"),
                ),
            ),
            Section("related", render_related_section, anchor="related"),
            Section("review", render_review, anchor="review"),
        )),
    )),
)


def iter_sections(sections: tuple[Section, ...] = PROFILE_SECTIONS) -> Iterator[Section]:
    """Every entry of the table, containers before their children, in page order."""
    for section in sections:
        yield section
        yield from iter_sections(section.children)


def render_sections(sections: tuple[Section, ...], ctx: SectionContext) -> str:
    out: list[str] = []
    for section in sections:
        if not section.applies(ctx):
            continue
        if section.render is not None:
            out.append(section.render(ctx))
        else:
            out.append(section.opening)
            out.append(render_sections(section.children, ctx))
            out.append(section.closing)
    return "".join(out)


def render_body(profile: dict[str, Any], manifest: dict[str, Any],
                siblings: list[tuple[str, str]] | None = None,
                presentation: dict[str, Any] | None = None) -> str:
    return render_sections(PROFILE_SECTIONS, section_context(profile, manifest, siblings, presentation))


def badge_markdown(url: str) -> str:
    return f"[![Open Architecture: View profile]({PRODUCTION_BASE_URL}{OA_BADGE_PATH})]({url})"


def badge_html(url: str) -> str:
    return (f'<a href="{url}"><img src="{PRODUCTION_BASE_URL}{OA_BADGE_PATH}"'
            ' alt="Open Architecture: View profile" height="20"></a>')


def render_badge(url: str) -> str:
    """The optional badge for a README or website: it links to this profile."""
    return render_partial("badge", badge_img=Raw(OA_BADGE_IMG), markdown=badge_markdown(url), html=badge_html(url))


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
        + STYLESHEET_LINK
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
            f'  <meta property="article:author" content="{e(PRODUCTION_BASE_URL + AUTHOR_PATH)}" />\n'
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
    head += chrome["consent"] + chrome["icon"] + ANALYTICS_SCRIPT + PROFILE_SCRIPT
    head += json_ld_block(graph) + chrome["style"] + "  </style>\n"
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


def render_page_v0(profile: dict[str, Any], manifest: dict[str, Any], chrome: dict[str, str],
                   meta_description: str | None = None,
                   siblings: list[tuple[str, str]] | None = None,
                   presentation: dict[str, Any] | None = None) -> str:
    """The full page for one gate-passed bundle that declares schema_version "oa-profile/0.1" (schema v0)."""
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
    return head + body_start + render_body(profile, manifest, siblings, presentation) + chrome["tail"]


# -- Section pages (published mode only) ---------------------------------------

SECTION_PAGES: dict[str, dict[str, Any]] = {
    "index.html": {
        "template": "index.html",
        "path": f"/{SECTION_PATH}/",
        "title": "Open Architecture Profiles of Open-Source Projects | Mneme HQ",
        "h1": "Open Architecture",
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
    "adr-examples/index.html": {
        "template": "adr-examples.html",
        "path": ADR_EXAMPLES_URL_PATH,
        "title": "ADR Examples from Real Open-Source Projects | Mneme HQ",
        "h1": "ADR examples from real open-source projects",
        "description": (
            "Real architecture decision records (ADRs) from adrkit, Backstage and Counterfact: what"
            " goes in each project's ADRs, and what each one decides, linked to the original file."
        ),
        "og_alt": "ADR examples: real architecture decision records from open-source projects, linked to source.",
        "crumbs": [("Home", "/"), ("Open Architecture", f"/{SECTION_PATH}/"), ("ADR examples", None)],
        "schema_type": "TechArticle",
        "dates": ("2026-12-17", "2026-12-17"),
    },
}
PROFILES_PLACEHOLDER = "<!-- oa:profiles -->"
SUMMARY_PLACEHOLDER = "<!-- oa:summary -->"
BYLINE_PLACEHOLDER = "<!-- oa:byline -->"


def load_template(name: str, h1: str) -> str:
    try:
        text = (TEMPLATE_DIR / name).read_bytes().decode("utf-8").replace("\r\n", "\n")
    except (OSError, UnicodeDecodeError) as exc:
        raise BuildError(["template_unavailable"], [str(exc)]) from None
    if f"<h1>{e(h1)}</h1>" not in text:
        raise BuildError(["template_invalid"], [f"{name}: missing <h1>{h1}</h1>"])
    return text


def card_facts(profile: dict[str, Any], manifest: dict[str, Any],
               presentation: dict[str, Any] | None) -> list[tuple[str, str]]:
    """The few facts a hub card reports, as (label, value) rows: decisions, what they were read from, and
    only when they apply, how many are our own reading and how many the maintainers confirmed."""
    f = profile_facts(profile, manifest)
    n, inf, rev = f["decisions"], f["inferred"], f["maintainer_reviewed"]
    cov, inv = coverage_of(presentation), inventory_of(presentation)
    rows = [("Decisions", str(n))]
    cols = (presentation or {}).get("collections")
    if cols:
        rows.append(("Collection", ", ".join(COLLECTIONS[c_] for c_ in cols)))
    if cov:
        unit = "decision records" if cov["unit"] == "ADRs" else cov["unit"]
        rows.append(("Read from", f"{cov['cited']} of {cov['total']} {unit}"))
    elif inv:
        rows.append(("Read from", inv["clause"].split(". ")[0].removeprefix("read from ")))
    if inf:
        rows.append(("Inferred", str(inf)))
    if rev:
        rows.append(("Confirmed", f"{rev} of {n}"))
    return rows


def render_profile_cards(bundles: list[tuple[dict[str, Any], dict[str, Any]]],
                         presentations: dict[str, dict[str, Any]] | None = None) -> str:
    """Index cards: project, a few report-style facts, a link. The detail lives on the profile page."""
    presentations = presentations or {}
    out = ['    <div class="oa-pcards">\n']
    for profile, manifest in bundles:
        slug = profile["project_slug"]
        href = f"/{SECTION_PATH}/{e(slug)}/"
        repos = ", ".join(rev["repository"] for rev in profile["source_revisions"])
        out.append(f'      <article class="oa-pcard" id="profile-{e(slug)}">\n')
        out.append(
            f'        <header><p class="oa-pcard-repo">{e(repos)}</p>\n'
            f'        <h3>{_profile_link(href, profile_h1(profile))}</h3></header>\n'
        )
        rows = card_facts(profile, manifest, presentations.get(slug))
        out.append('        <dl class="oa-pcard-facts">\n' + "".join(
            f'          <div><dt>{e(k)}</dt><dd>{e(v)}</dd></div>\n' for k, v in rows) + '        </dl>\n')
        out.append(
            f'        <p class="oa-pcard-foot">'
            f'{_profile_link(href + "#summary", "Open the " + profile["project_name"] + " profile", "oa-pcard-link")}</p>\n'
        )
        out.append("      </article>\n")
    out.append("    </div>\n")
    return "".join(out)


def render_programme_summary(bundles: list[tuple[dict[str, Any], dict[str, Any]]]) -> str:
    """Index first view (senior leaders): four plain counts. No buttons, no prose.

    The hero lede says what Open Architecture is; the methodology page and every profile page state the
    limits, the maintainer-review route and that the projects are unaffiliated.
    """
    projects = len(bundles)
    decisions = sum(len(p["decisions"]) for p, _ in bundles)
    facts = [profile_facts(p, m) for p, m in bundles]
    with_reason = sum(x["rationale_stated"] for x in facts)
    inferred = sum(x["inferred"] for x in facts)
    cited = sum(x["evidence"] for x in facts)
    i3 = "      "
    return (
        '  <section class="oa-exec oa-tier1" id="summary" aria-labelledby="summary-heading">\n'
        '    <h2 class="oa-kicker" id="summary-heading">In short</h2>\n'
        '    <dl class="oa-stats oa-stats--facts">\n'
        + _stat_plain("Projects", str(projects), "", i3)
        + _stat_plain("Decisions", str(decisions), "", i3)
        + _stat_plain("Links to source lines", str(cited), "", i3)
        + _stat_plain("With a stated reason", str(with_reason), "", i3)
        + _stat_plain("Inferred", str(inferred), "", i3, "inferred" if inferred else "")
        + "    </dl>\n"
        "  </section>\n"
    )


# -- ADR examples page -----------------------------------------------------------

ADR_EXAMPLES_PATH = REPO / "data" / "open-architecture" / "adr-examples.json"
ADR_EXAMPLES_VERSION = "oa-adr-examples/0.1"
ADR_EXAMPLES_PLACEHOLDER = "<!-- oa:adr-examples -->"
ADR_FORMATS_PLACEHOLDER = "<!-- oa:adr-formats -->"
ADR_EXAMPLES_SUMMARY_PLACEHOLDER = "<!-- oa:adr-examples-summary -->"
_GROUP_ID_RE = re.compile(r"[a-z][a-z0-9-]*")


def adr_example_eligible(dec: dict[str, Any], evidence: dict[str, dict[str, Any]]) -> bool:
    """A decision belongs on the ADR examples page when the project states it (not our inference) and
    every line it cites is in an ADR file. Design principles, READMEs and guides stay on the profiles."""
    ids = dec["evidence_ids"]
    return (dec["interpretation"] == "documented" and bool(ids)
            and all(source_kind(evidence[i]["path"]) == "adr" for i in ids))


@dataclass(frozen=True)
class AdrExample:
    profile: dict[str, Any]
    manifest: dict[str, Any]
    decision: dict[str, Any]
    evidence: dict[str, dict[str, Any]]


def load_adr_examples(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_bytes().decode("utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise BuildError(["adr_examples_unavailable"], [f"{path}: {exc}"]) from None
    return data


def resolve_adr_examples(data: dict[str, Any], bundles: list[tuple[dict[str, Any], dict[str, Any]]]
                         ) -> list[tuple[dict[str, Any], list[AdrExample]]]:
    """Check the editorial grouping against the bundles and return (group, examples) in page order.

    The grouping only places decisions; statements, lifecycle and evidence always come from the
    approved bundles. Every eligible decision must be placed exactly once, so a new profile with ADRs
    fails the build until a curator places its decisions, and nothing ineligible can be placed."""
    details: list[str] = []
    if not isinstance(data, dict) or data.get("examples_version") != ADR_EXAMPLES_VERSION:
        raise BuildError(["adr_examples_invalid"], [f"examples_version must be {ADR_EXAMPLES_VERSION!r}"])
    by_slug = {p["project_slug"]: (p, m, {ev["id"]: ev for ev in p["evidence"]}) for p, m in bundles}
    eligible = {
        (slug, dec["id"])
        for slug, (p, _, ev) in by_slug.items()
        for dec in p["decisions"] if adr_example_eligible(dec, ev)
    }
    placed: list[tuple[str, str]] = []
    groups_out: list[tuple[dict[str, Any], list[AdrExample]]] = []
    group_ids: set[str] = set()
    groups = data.get("groups")
    if not isinstance(groups, list) or not groups:
        raise BuildError(["adr_examples_invalid"], ["groups must be a non-empty list"])
    for g in groups:
        gid = g.get("id") if isinstance(g, dict) else None
        if not isinstance(gid, str) or not _GROUP_ID_RE.fullmatch(gid) or gid in group_ids:
            details.append(f"group id {gid!r} is missing, malformed or repeated")
            continue
        group_ids.add(gid)
        if not (isinstance(g.get("heading"), str) and g["heading"].strip()):
            details.append(f"{gid}: heading must be non-empty text")
        items = g.get("items")
        if not isinstance(items, list) or not items:
            details.append(f"{gid}: items must be a non-empty list")
            continue
        resolved: list[AdrExample] = []
        for item in items:
            if not (isinstance(item, list) and len(item) == 2 and all(isinstance(x, str) for x in item)):
                details.append(f"{gid}: item {item!r} must be [project_slug, decision_id]")
                continue
            slug, dec_id = item
            if slug not in by_slug:
                details.append(f"{gid}: {slug!r} is not a published profile")
                continue
            profile, manifest, evidence = by_slug[slug]
            dec = next((d for d in profile["decisions"] if d["id"] == dec_id), None)
            if dec is None:
                details.append(f"{gid}: {slug}/{dec_id} is not in the bundle")
                continue
            if (slug, dec_id) not in eligible:
                details.append(f"{gid}: {slug}/{dec_id} is inferred or cites something other than an ADR")
                continue
            placed.append((slug, dec_id))
            resolved.append(AdrExample(profile, manifest, dec, evidence))
        groups_out.append((g, resolved))
    projects = data.get("projects")
    for slug in sorted({s_ for s_, _ in placed}):
        info = projects.get(slug) if isinstance(projects, dict) else None
        if not (isinstance(info, dict) and all(isinstance(info.get(k), str) and info[k].strip()
                                               for k in ("sections", "status"))):
            details.append(f"projects.{slug}: sections and status must be non-empty text")
    repeated = sorted({k for k in placed if placed.count(k) > 1})
    details += [f"{s}/{d} is placed more than once" for s, d in repeated]
    details += [f"{s}/{d} is eligible but not placed in any group" for s, d in sorted(eligible - set(placed))]
    dec_ids = [d for _, d in placed]
    details += [f"decision id {d!r} appears in more than one profile; page anchors would collide"
                for d in sorted({d for d in dec_ids if dec_ids.count(d) > 1})]
    if details:
        raise BuildError(["adr_examples_invalid"], details)
    return groups_out


def render_adr_examples_summary(groups: list[tuple[dict[str, Any], list[AdrExample]]]) -> str:
    examples = [ex for _, exs in groups for ex in exs]
    projects = {ex.profile["project_slug"] for ex in examples}
    files = {(ex.profile["project_slug"], ex.evidence[i]["path"]) for ex in examples
             for i in ex.decision["evidence_ids"]}
    with_reason = sum(1 for ex in examples if ex.decision["rationale"] is not None)
    i3 = "      "
    return (
        '  <section class="oa-exec oa-tier1" id="summary" aria-labelledby="summary-heading">\n'
        '    <h2 class="oa-kicker" id="summary-heading">In short</h2>\n'
        '    <dl class="oa-stats oa-stats--facts">\n'
        + _stat_plain("Projects", str(len(projects)), "", i3)
        + _stat_plain("ADR files cited", str(len(files)), "", i3)
        + _stat_plain("Decisions", str(len(examples)), "", i3)
        + _stat_plain("Decisions that give a reason", str(with_reason), "", i3)
        + "    </dl>\n"
        "  </section>\n"
    )


def _adr_file_label(path: str) -> str:
    """"adr007", "0001", "000", "xxx": the record's number as the project writes it in the file name."""
    name = path.rsplit("/", 1)[-1]
    return re.split(r"[-_.]", name, maxsplit=1)[0]


def _adr_source_links(ex: AdrExample) -> str:
    """One link per distinct ADR file the decision cites, at the pinned commit."""
    files: list[tuple[str, str]] = []
    for ev_id in ex.decision["evidence_ids"]:
        ev = ex.evidence[ev_id]
        url = _blob_url(ev["repository"], ev["commit_sha"], ev["path"])
        if url not in (u for u, _ in files):
            files.append((url, _adr_file_label(ev["path"])))
    if len(files) == 1:
        return _link(files[0][0], "Read the ADR")
    return "Read the ADRs: " + ", ".join(_link(u, label) for u, label in files)


def render_adr_project_cards(groups: list[tuple[dict[str, Any], list[AdrExample]]],
                             projects: dict[str, dict[str, str]]) -> str:
    """One hub-style card per project: how many of its ADRs are here, and how its ADRs are written."""
    seen: dict[str, AdrExample] = {}
    files: dict[str, set[str]] = {}
    for _, exs in groups:
        for ex in exs:
            slug = ex.profile["project_slug"]
            seen.setdefault(slug, ex)
            files.setdefault(slug, set()).update(ex.evidence[i]["path"] for i in ex.decision["evidence_ids"])
    out = ['    <div class="oa-pcards">\n']
    for slug, ex in sorted(seen.items()):
        info = projects[slug]
        repo = ", ".join(rev["repository"] for rev in ex.profile["source_revisions"])
        rows = [("ADRs here", str(len(files[slug]))), ("Sections", info["sections"]), ("Status", info["status"])]
        out.append(f'      <article class="oa-pcard" id="format-{e(slug)}">\n')
        out.append(f'        <header><p class="oa-pcard-repo">{e(repo)}</p>\n'
                   f'        <h3>{e(ex.profile["project_name"])}</h3></header>\n')
        out.append('        <dl class="oa-pcard-facts">\n' + "".join(
            f'          <div><dt>{e(k)}</dt><dd>{e(v)}</dd></div>\n' for k, v in rows) + '        </dl>\n')
        href = f"/{SECTION_PATH}/{slug}/"
        out.append(f'        <p class="oa-pcard-foot">'
                   f'{_profile_link(href, "Open the " + ex.profile["project_name"] + " profile", "oa-pcard-link")}</p>\n')
        out.append("      </article>\n")
    out.append("    </div>\n")
    return "".join(out)


def render_adr_examples(groups: list[tuple[dict[str, Any], list[AdrExample]]]) -> str:
    """One short list per group: the decision's title, the project and a link to the ADR itself."""
    out = []
    for g, exs in groups:
        gid = g["id"]
        out.append(f'  <div class="prose-section" id="{e(gid)}">\n'
                   f'    <h3>{e(g["heading"])}</h3>\n'
                   f'    <ul class="oa-list">\n')
        for ex in exs:
            out.append(f'      <li><strong>{e(ex.decision["title"])}</strong> &middot; '
                       f'{e(ex.profile["project_name"])} &middot; {_adr_source_links(ex)}</li>\n')
        out.append("    </ul>\n  </div>\n\n")
    return "".join(out)


def render_section_pages(bundles: list[tuple[dict[str, Any], dict[str, Any]]],
                         chrome: dict[str, str],
                         presentations: dict[str, dict[str, Any]] | None = None,
                         adr_examples: dict[str, Any] | None = None) -> dict[str, str]:
    base = PRODUCTION_BASE_URL
    pages = {}
    if adr_examples is None:
        adr_examples = load_adr_examples(ADR_EXAMPLES_PATH)
    adr_groups = resolve_adr_examples(adr_examples, bundles)
    for rel, meta in SECTION_PAGES.items():
        body = load_template(meta["template"], meta["h1"])
        dates = meta.get("dates", SECTION_DATES)
        if rel == "adr-examples/index.html":
            for placeholder, html_ in (
                (ADR_EXAMPLES_SUMMARY_PLACEHOLDER, render_adr_examples_summary(adr_groups)),
                (ADR_FORMATS_PLACEHOLDER, render_adr_project_cards(adr_groups, adr_examples["projects"])),
                (ADR_EXAMPLES_PLACEHOLDER, render_adr_examples(adr_groups)),
            ):
                if body.count(placeholder) != 1:
                    raise BuildError(["template_invalid"], [f"{meta['template']}: needs one {placeholder}"])
                body = body.replace(placeholder, html_.rstrip("\n"))
        if rel == "index.html":
            if body.count(PROFILES_PLACEHOLDER) != 1:
                raise BuildError(["template_invalid"], [f"{meta['template']}: needs one {PROFILES_PLACEHOLDER}"])
            body = body.replace(PROFILES_PLACEHOLDER, render_profile_cards(bundles, presentations).rstrip("\n"))
            if body.count(SUMMARY_PLACEHOLDER) != 1:
                raise BuildError(["template_invalid"], [f"{meta['template']}: needs one {SUMMARY_PLACEHOLDER}"])
            body = body.replace(SUMMARY_PLACEHOLDER, render_programme_summary(bundles).rstrip("\n"))
        if BYLINE_PLACEHOLDER in body:
            if body.count(BYLINE_PLACEHOLDER) != 1:
                raise BuildError(["template_invalid"], [f"{meta['template']}: more than one {BYLINE_PLACEHOLDER}"])
            body = body.replace(BYLINE_PLACEHOLDER, render_byline(dates).rstrip("\n"))
        url = f"{base}{meta['path']}"
        crumbs_ld = [(name, href if href is not None else meta["path"]) for name, href in meta["crumbs"]]
        published, modified = dates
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
            for extra in ("adr-examples/index.html", "methodology/index.html"):
                items.append({
                    "@type": "ListItem",
                    "position": len(items) + 1,
                    "url": f"{base}{SECTION_PAGES[extra]['path']}",
                    "name": SECTION_PAGES[extra]["h1"],
                })
            page_node["mainEntity"] = {
                "@type": "ItemList",
                "name": "Open Architecture profiles, ADR examples and methodology",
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
            article_dates=dates if meta["schema_type"] == "TechArticle" else None,
        )
        body_start = chrome["body_start"] + '<main id="main-content" tabindex="-1">\n'
        pages[rel] = (head + body_start + '<div class="oa-page">\n' + _breadcrumb(meta["crumbs"])
                      + body.rstrip("\n") + "\n</div>\n\n" + chrome["tail"])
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


# One page renderer per profile schema_version. A bundle renders under the version it declares, so a
# later schema (MnemeHQ/mneme#866) and a re-cut of an older profile can be published beside v0: add the
# renderer here and one golden fixture per version (tests/open_architecture/expected, see the generator
# doc). The gate accepts the versions registered in oa_profile_contract.CONTRACTS (today only
# "oa-profile/0.1"), and a test keeps the two registries' keys equal. The hub's index and cards aggregate v0
# fields (profile_facts, card_facts) and need the same treatment when a second version exists.
PROFILE_RENDERERS: dict[str, Callable[..., str]] = {
    "oa-profile/0.1": render_page_v0,
}


def profile_renderer(profile: dict[str, Any]) -> Callable[..., str]:
    version = profile.get("schema_version")
    if not isinstance(version, str) or version not in PROFILE_RENDERERS:
        raise BuildError(["schema_version_unsupported"], [
            f"{profile.get('project_slug')}: no renderer for schema_version {version!r}"
            f" (have {sorted(PROFILE_RENDERERS)})"])
    return PROFILE_RENDERERS[version]


def render_page(profile: dict[str, Any], manifest: dict[str, Any], chrome: dict[str, str],
                meta_description: str | None = None,
                siblings: list[tuple[str, str]] | None = None,
                presentation: dict[str, Any] | None = None) -> str:
    """The full page for one gate-passed bundle, by the schema version it declares."""
    return profile_renderer(profile)(profile, manifest, chrome, meta_description, siblings, presentation)


def render_all(bundles: list[tuple[dict[str, Any], dict[str, Any]]],
               meta_descriptions: dict[str, str] | None = None,
               presentations: dict[str, dict[str, Any]] | None = None) -> dict[str, str]:
    chrome = load_chrome()
    meta_descriptions = meta_descriptions or {}
    presentations = presentations or {}
    links = [(f"/{SECTION_PATH}/{p['project_slug']}/", profile_h1(p)) for p, _ in bundles]
    return {
        f"{profile['project_slug']}/index.html": render_page(
            profile, manifest, chrome, meta_descriptions.get(profile["project_slug"]),
            [link for link in links if link[0] != f"/{SECTION_PATH}/{profile['project_slug']}/"],
            presentations.get(profile["project_slug"]),
        )
        for profile, manifest in bundles
    }


PRESENTATION_VERSION = "oa-presentation/0.1"
PRESENTATION_PATH = REPO / "data" / "open-architecture" / "presentation.json"
_PRESENTATION_KEYS = {"slug", "snapshot_digest", "curated_by", "selected_findings", "selection_note", "coverage",
                      "inventory", "collections", "standfirst", "explainer"}

# The line under a profile title. The approved bundle `summary` stays the source for the meta description and
# JSON-LD; `standfirst` (editorial, in presentation.json, bound to the snapshot digest) replaces it on the page
# when present, so the hero can be short without re-approving the bundle.
STANDFIRST_MAX_WORDS = 20

# A short plain-language overview of the profile (owner decision D2, 2026-12-17): two to five items, each a
# short title and a body of at most EXPLAINER_BODY_MAX_WORDS words, each resting on one or more of the
# profile's own decision ids. Editorial, in presentation.json, so no bundle or digest changes.
EXPLAINER_BODY_MAX_WORDS = 30
EXPLAINER_ITEMS = (2, 5)


def explainer_problems(ex: Any, known: set[str]) -> list[str]:
    """Why an explainer record is invalid; empty when it is valid."""
    if not (isinstance(ex, dict) and set(ex) == {"heading", "note", "items"}):
        return ["explainer needs exactly heading, note and items"]
    out = []
    for k in ("heading", "note"):
        if not (isinstance(ex[k], str) and ex[k] == ex[k].strip() and ex[k] and "\n" not in ex[k]):
            out.append(f"explainer {k} must be one non-empty line")
    items = ex["items"]
    lo, hi = EXPLAINER_ITEMS
    if not (isinstance(items, list) and lo <= len(items) <= hi):
        return out + [f"explainer needs {lo} to {hi} items"]
    for i, item in enumerate(items, start=1):
        if not (isinstance(item, dict) and set(item) == {"title", "body", "decision_ids"}):
            out.append(f"explainer item {i} needs exactly title, body and decision_ids")
            continue
        if not all(isinstance(item[k], str) and item[k].strip() and "\n" not in item[k] for k in ("title", "body")):
            out.append(f"explainer item {i}: title and body must be one non-empty line")
        elif len(item["body"].split()) > EXPLAINER_BODY_MAX_WORDS:
            out.append(f"explainer item {i}: body is over {EXPLAINER_BODY_MAX_WORDS} words")
        ids = item["decision_ids"]
        if not (isinstance(ids, list) and ids and len(set(ids)) == len(ids) and set(ids) <= known):
            out.append(f"explainer item {i}: decision_ids must be distinct ids of this profile's decisions")
    return out

# Curated groupings for the hub (profile level, never decision level). A collection is the problem domain a
# profile's decisions address, not the kind of project; a profile is in one or two. A new collection is added
# here first, so a profile can only name one that exists, and only when about five profiles are queued for it. Collection pages and hub filters wait until a collection has about five
# profiles; today the label is shown on the profile card only.
COLLECTIONS = {
    "developer-tooling": "Developer tooling",
    "ai-agents": "AI agents",
}


def load_presentation(path: Path, loaded: list[tuple[dict[str, Any], dict[str, Any], dict[str, Any]]]
                      ) -> dict[str, dict[str, Any]]:
    """Editorial presentation choices, kept outside the approved snapshot bundles.

    The file never changes a bundle or its digest. Each record is bound to one
    snapshot digest, so a new snapshot version drops its selection until a new
    record is written. Fails closed on any mismatch. A missing file is allowed:
    pages then render without selected findings or a coverage line.
    """
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise BuildError(["presentation_invalid"], [f"{path}: {exc}"]) from None
    if (not isinstance(data, dict) or data.get("presentation_version") != PRESENTATION_VERSION
            or not isinstance(data.get("profiles"), list)):
        raise BuildError(["presentation_invalid"], [f"{path}: unexpected structure or version"])
    digests = {entry["slug"]: (profile, manifest["snapshot_digest"]) for profile, manifest, entry in loaded}
    out: dict[str, dict[str, Any]] = {}
    details: list[str] = []
    for rec in data["profiles"]:
        slug = rec.get("slug") if isinstance(rec, dict) else None
        where = f"{path.name}:{slug}"
        if not isinstance(rec, dict) or not set(rec) <= _PRESENTATION_KEYS or slug not in digests or slug in out:
            details.append(f"{where}: unknown, duplicate or malformed record")
            continue
        profile, digest = digests[slug]
        if rec.get("snapshot_digest") != digest:
            details.append(f"{where}: snapshot_digest does not match the published snapshot")
            continue
        ids = rec.get("selected_findings", [])
        known = {d["id"] for d in profile["decisions"]}
        if ids and (not 3 <= len(ids) <= 5 or len(set(ids)) != len(ids) or not set(ids) <= known
                    or not rec.get("selection_note") or not rec.get("curated_by")):
            details.append(f"{where}: selected_findings must be 3 to 5 distinct decision ids with a note and curator")
            continue
        sf = rec.get("standfirst")
        if sf is not None and not (
            isinstance(sf, str) and sf == sf.strip() and "\n" not in sf and 1 <= len(sf.split()) <= STANDFIRST_MAX_WORDS
        ):
            details.append(f"{where}: standfirst must be one line of 1 to {STANDFIRST_MAX_WORDS} words")
            continue
        ex = rec.get("explainer")
        if ex is not None:
            problems = explainer_problems(ex, known)
            if problems:
                details.extend(f"{where}: {p_}" for p_ in problems)
                continue
        cols = rec.get("collections")
        if cols is not None and not (
            isinstance(cols, list) and 1 <= len(cols) <= 2 and len(set(cols)) == len(cols)
            and all(isinstance(c_, str) and c_ in COLLECTIONS for c_ in cols)
        ):
            details.append(f"{where}: collections must be one or two distinct names from {sorted(COLLECTIONS)}")
            continue
        cov, inv = rec.get("coverage"), rec.get("inventory")
        if cov is not None and not (
            isinstance(cov, dict) and set(cov) == {"total", "cited", "unit", "noun", "basis"}
            and all(isinstance(cov[k], int) and not isinstance(cov[k], bool) for k in ("total", "cited"))
            and 0 < cov["cited"] <= cov["total"]
            and all(isinstance(cov[k], str) and cov[k] for k in ("unit", "noun", "basis"))
        ):
            details.append(f"{where}: coverage needs total, cited (0 < cited <= total), unit, noun and basis")
            continue
        if inv is not None and (cov is not None or not (
            isinstance(inv, dict) and set(inv) == {"clause", "caption"}
            and all(isinstance(v, str) and v for v in inv.values())
        )):
            details.append(f"{where}: inventory needs a clause and a caption, and excludes coverage")
            continue
        out[slug] = rec
    if details:
        raise BuildError(["presentation_invalid"], details)
    return out


def render_published(loaded: list[tuple[dict[str, Any], dict[str, Any], dict[str, Any]]],
                     presentation_path: Path | None = None) -> dict[str, str]:
    bundles = [(p, m) for p, m, _ in loaded]
    metas = {e_["slug"]: e_["meta_description"] for _, _, e_ in loaded if "meta_description" in e_}
    presentations = load_presentation(presentation_path or PRESENTATION_PATH, loaded)
    pages = render_all(bundles, metas, presentations)
    pages.update(render_section_pages(bundles, load_chrome(), presentations))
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
