#!/usr/bin/env python3
"""Render Open Architecture profile pages from approved bundles (MnemeHQ/mnemehq-site#389).

Each bundle is a directory holding exactly profile.json and manifest.json
(contract MnemeHQ/mneme#862, pinned in tests/open_architecture/contract/).
Every bundle must pass the full fail-closed gate in oa_profile_contract.py
before anything is rendered or written. Rendering is deterministic: no clock
reads, profile array order preserved, UTF-8 with LF newlines.

This PR is synthetic-only. An --out path inside site/ is refused
(output_inside_site_tree); the later publication-prep PR lifts that guard.
Synthetic bundles render with base URL https://synthetic.invalid and
robots "noindex, nofollow", so no fixture page can point at or be indexed
under mnemehq.com.

Usage:
  python scripts/build_oa_profile.py --bundle DIR [--bundle DIR ...] \\
      --source-root DIR (--out DIR | --check EXPECTED_DIR) [--allow-synthetic]

Exit codes: 0 pass; 1 gate, guard or --check failure (sorted reason codes on
stderr, one "reason: <code>" line each); 2 usage error.
"""
from __future__ import annotations

import argparse
import html
import json
import os
import shutil
import sys
import tempfile
import uuid
from pathlib import Path
from typing import Any
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parent))
import oa_profile_contract as contract  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
SITE_DIR = REPO / "site"
CHROME_PAGE = SITE_DIR / "docs" / "decision-model" / "index.html"

PRODUCTION_BASE_URL = "https://mnemehq.com"
SYNTHETIC_BASE_URL = "https://synthetic.invalid"
SECTION_PATH = "open-architecture"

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
    .oa-item p { font-size: 0.92rem; color: var(--muted); line-height: 1.75; margin-bottom: 0.8rem; }
    .oa-fields { display: grid; grid-template-columns: max-content 1fr; gap: 0.35rem 1rem; font-size: 0.86rem; margin: 0.4rem 0 0.8rem; }
    .oa-fields dt { font-family: 'DM Mono', monospace; font-size: 0.7rem; letter-spacing: 0.06em; text-transform: uppercase; color: var(--muted); padding-top: 0.15rem; }
    .oa-fields dd { color: var(--text); overflow-wrap: anywhere; }
    .oa-sub { font-family: 'DM Mono', monospace; font-size: 0.68rem; letter-spacing: 0.08em; text-transform: uppercase; color: var(--muted); margin: 0.8rem 0 0.3rem; }
    .oa-list { margin: 0.25rem 0 0 1.2rem; font-size: 0.9rem; color: var(--muted); line-height: 1.8; }
    .oa-list a, .oa-fields a, .prose-section li a { color: var(--accent); text-decoration: none; overflow-wrap: anywhere; }
    .oa-list a:hover, .oa-fields a:hover { text-decoration: underline; }
    .oa-label { font-family: 'DM Mono', monospace; font-size: 0.7rem; letter-spacing: 0.06em; text-transform: uppercase; color: var(--accent); }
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


def _tree_url(repository: str, commit_sha: str) -> str:
    return f"https://github.com/{repository}/tree/{commit_sha}"


def _blob_url(repository: str, commit_sha: str, path: str) -> str:
    return f"https://github.com/{repository}/blob/{commit_sha}/{quote(path, safe='/', encoding='utf-8')}"


def _link(url: str, text: str) -> str:
    return f'<a href="{e(url)}" rel="nofollow noopener">{e(text)}</a>'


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


def render_body(profile: dict[str, Any], manifest: dict[str, Any]) -> str:
    name = profile["project_name"]
    evidence = {ev["id"]: ev for ev in profile["evidence"]}
    out: list[str] = []

    out.append(
        '<nav aria-label="Breadcrumb" class="breadcrumb-nav">\n  <ol class="breadcrumb">\n'
        '    <li><a href="/">Home</a></li>\n'
        f'    <li><a href="/{SECTION_PATH}/">Open Architecture</a></li>\n'
        f'    <li aria-current="page">{e(name)}</li>\n'
        "  </ol>\n</nav>\n\n"
    )
    out.append(
        '<section class="hero">\n'
        '  <div class="section-eyebrow">Open Architecture profile</div>\n'
        f"  <h1>{e(name)} Architecture and Engineering Decisions</h1>\n"
        f'  <p class="lede">{e(profile["summary"])}</p>\n'
        '  <ul class="oa-status">\n'
        f"    <li>Independent research, not affiliated with {e(name)}</li>\n"
        "    <li>Independent validation: deferred</li>\n"
        "  </ul>\n"
        "</section>\n\n"
        '<div class="wrap">\n\n'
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
    out.append('  <div class="prose-section" id="decisions">\n    <h2>Decisions</h2>\n')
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
    out.append("    </ul>\n  </div>\n\n")

    # Version metadata.
    out.append('  <div class="prose-section" id="snapshot">\n    <h2>Snapshot</h2>\n')
    out.append('    <dl class="oa-fields">\n')
    for label, value in (
        ("Snapshot", manifest["snapshot_id"]),
        ("Profile version", manifest["profile_version"]),
        ("Snapshot digest", manifest["snapshot_digest"]),
        ("Reviewed", profile["reviewed_at"]),
        ("Methodology", profile["methodology_version"]),
    ):
        out.append(f"      <dt>{e(label)}</dt><dd>{e(value)}</dd>\n")
    out.append("    </dl>\n  </div>\n\n</div>\n\n")
    return "".join(out)


def render_page(profile: dict[str, Any], manifest: dict[str, Any], chrome: dict[str, str]) -> str:
    """The full page for one gate-passed bundle."""
    slug = profile["project_slug"]
    base = page_base_url(manifest)
    synthetic = base == SYNTHETIC_BASE_URL
    url = f"{base}/{SECTION_PATH}/{slug}/"
    h1 = f"{profile['project_name']} Architecture and Engineering Decisions"
    description = describe(profile["summary"])
    robots = "noindex, nofollow" if synthetic else "index, follow"

    head = (
        chrome["head_start"]
        + f"  <title>{e(h1)} &mdash; Mneme HQ</title>\n"
        + chrome["head_links"]
        + f'  <meta name="description" content="{e(description)}" />\n'
        + f'  <meta name="robots" content="{robots}" />\n'
        + '  <meta name="theme-color" content="#0c0c0d" />\n'
        + f'  <link rel="canonical" href="{e(url)}" />\n'
        + '  <meta property="og:type" content="website" />\n'
        + '  <meta property="og:site_name" content="Mneme HQ" />\n'
        + f'  <meta property="og:title" content="{e(h1)}" />\n'
        + f'  <meta property="og:description" content="{e(description)}" />\n'
        + f'  <meta property="og:url" content="{e(url)}" />\n'
        + '  <meta name="twitter:card" content="summary" />\n'
        + f'  <meta name="twitter:title" content="{e(h1)}" />\n'
        + f'  <meta name="twitter:description" content="{e(description)}" />\n'
        + chrome["consent"]
        + chrome["icon"]
    )
    graph = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "WebPage",
                "@id": f"{url}#webpage",
                "url": url,
                "name": h1,
                "description": description,
                "inLanguage": "en",
                "breadcrumb": {"@id": f"{url}#breadcrumb"},
            },
            {
                "@type": "BreadcrumbList",
                "@id": f"{url}#breadcrumb",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{base}/"},
                    {"@type": "ListItem", "position": 2, "name": "Open Architecture",
                     "item": f"{base}/{SECTION_PATH}/"},
                    {"@type": "ListItem", "position": 3, "name": profile["project_name"], "item": url},
                ],
            },
        ],
    }
    head += json_ld_block(graph) + chrome["style"] + EXTRA_CSS + "  </style>\n"
    body_start = chrome["body_start"] + '<main id="main-content" tabindex="-1">\n'
    return head + body_start + render_body(profile, manifest) + chrome["tail"]


# -- Gate, guards and output ---------------------------------------------------


def _inside(path: Path, parent: Path) -> bool:
    a = os.path.normcase(str(path.resolve()))
    b = os.path.normcase(str(parent.resolve()))
    return a == b or a.startswith(b.rstrip(os.sep) + os.sep)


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
    slugs = [profile["project_slug"] for profile, _ in loaded]
    duplicates = sorted({s for s in slugs if slugs.count(s) > 1})
    if duplicates:
        raise BuildError(["duplicate_slug"], [f"duplicate project_slug {s!r}" for s in duplicates])
    return loaded


def render_all(bundles: list[tuple[dict[str, Any], dict[str, Any]]]) -> dict[str, str]:
    chrome = load_chrome()
    return {
        f"{profile['project_slug']}/index.html": render_page(profile, manifest, chrome)
        for profile, manifest in bundles
    }


def check_output_dir(out: Path) -> None:
    if _inside(out, SITE_DIR):
        raise BuildError(["output_inside_site_tree"], [f"{out} resolves inside {SITE_DIR}"])
    if out.exists():
        if not out.is_dir() or out.is_symlink():
            raise BuildError(["output_not_generator_owned"], [f"{out} is not a plain directory"])
        for entry in out.iterdir():
            ok = (
                entry.is_dir()
                and not entry.is_symlink()
                and {child.name for child in entry.iterdir()} == {"index.html"}
            )
            if not ok:
                raise BuildError(
                    ["output_not_generator_owned"],
                    [f"{entry} is not generator output; refusing to replace {out}"],
                )


def write_atomic(pages: dict[str, str], out: Path) -> None:
    """Stage every page in a sibling temp dir, then swap it in; never a partial tree."""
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


def compare_expected(pages: dict[str, str], expected: Path) -> list[str]:
    """Reason codes for any byte difference between rendered pages and EXPECTED_DIR."""
    reasons: set[str] = set()
    if not expected.is_dir():
        return ["check_expected_missing"]
    actual = {
        p.relative_to(expected).as_posix()
        for p in expected.rglob("*")
        if p.is_file()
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
    parser.add_argument("--bundle", action="append", required=True, metavar="DIR",
                        help="bundle directory (profile.json + manifest.json); repeatable")
    parser.add_argument("--source-root", required=True, metavar="DIR",
                        help="offline blob root <owner>/<repo>/<sha>/<path>; no network fetch")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--out", metavar="DIR", help="write <slug>/index.html pages here (replaced wholesale)")
    mode.add_argument("--check", metavar="EXPECTED_DIR",
                      help="render in memory and fail on any byte difference from EXPECTED_DIR")
    parser.add_argument("--allow-synthetic", action="store_true",
                        help="accept synthetic: true bundles (fixtures only)")
    args = parser.parse_args(argv)

    # Every guard runs and reports before anything is rendered or written.
    reasons: set[str] = set()
    details: list[str] = []
    bundles: list[tuple[dict[str, Any], dict[str, Any]]] = []
    if args.out is not None:
        try:
            check_output_dir(Path(args.out))
        except BuildError as exc:
            reasons.update(exc.reasons)
            details.extend(exc.details)
    try:
        bundles = load_bundles(args.bundle, args.source_root, args.allow_synthetic)
    except BuildError as exc:
        reasons.update(exc.reasons)
        details.extend(exc.details)
    if reasons:
        return _fail(reasons, details)
    try:
        pages = render_all(bundles)
    except BuildError as exc:
        return _fail(exc.reasons, exc.details)

    if args.check is not None:
        reasons = compare_expected(pages, Path(args.check))
        if reasons:
            return _fail(reasons, [f"rendered output differs from {args.check}"])
        print(f"build_oa_profile: OK ({len(pages)} page(s) match {args.check})")
        return 0

    try:
        write_atomic(pages, Path(args.out))
    except OSError as exc:
        return _fail(["output_write_failed"], [str(exc)])
    print(f"build_oa_profile: wrote {len(pages)} page(s) to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
