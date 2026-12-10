"""Pure helpers for post-deploy verification.

No side effects and no network, so they are safe to import in unit tests (unlike
deploy_site.py, which runs the deploy at import time). The deploy script wires
these into its retry/HTTP loop.
"""
from __future__ import annotations

import re

# Cloudflare "Email Address Obfuscation" (Scrape Shield, on by default) rewrites
# every mailto: link and visible email in the SERVED html: the address becomes a
# /cdn-cgi/l/email-protection href and/or a <span class="__cf_email__"> token,
# plus an injected email-decode script. The uploaded file still has the raw
# address, so a byte-substring needle false-fails every page that lists an email
# (contact / founder / privacy / pilot ...) even though the deploy is fresh.
# Neutralize both representations to a common placeholder so the comparison
# ignores Cloudflare's rewriting. Applied to both sides (it runs inside norm()),
# so it can never mask a genuinely stale page.
_CF_EMAIL_SCRIPT = re.compile(rb'<script[^>]*/email-decode\.min\.js[^>]*>.*?</script>', re.I | re.S)
_CF_EMAIL_SPAN = re.compile(rb'<span[^>]*\bclass=["\']__cf_email__["\'][^>]*>.*?</span>', re.I | re.S)
_CF_EMAIL_HREF = re.compile(rb'href=["\']/cdn-cgi/l/email-protection[^"\']*["\']', re.I)
_MAILTO = re.compile(rb'mailto:[^"\'>\s]+', re.I)
_RAW_EMAIL = re.compile(rb'[\w.%+-]+@[\w.-]+\.[A-Za-z]{2,}')
# LiteSpeed inserts one blank line immediately after this marker on production.
# Scope the normalization to the exact boundary so whitespace in page content,
# scripts, <pre>, and <textarea> remains significant to freshness checks.
_LITESPEED_GTM_GAP = re.compile(
    rb'(<!-- End Google Tag Manager -->)[ \t]*\n(?:[ \t]*\n)+',
    re.I,
)
# Some templates receive the same blank-only insertion at the end of <head>
# instead. Whitespace directly before the closing tag is not page content.
_LITESPEED_HEAD_END_GAP = re.compile(
    rb'\n(?:[ \t]*\n)+(?=[ \t]*</head>)',
    re.I,
)
# Video-enabled templates can receive the insertion immediately before their
# shared stylesheet. Keep this exact so whitespace elsewhere remains strict.
_LITESPEED_VIDEO_CSS_GAP = re.compile(
    rb'\n(?:[ \t]*\n)+(?=[ \t]*<link rel="stylesheet" href="/assets/css/video\.css">)',
    re.I,
)


def _neutralize_email_obfuscation(b: bytes) -> bytes:
    b = _CF_EMAIL_SCRIPT.sub(b'', b)                 # Cloudflare email-decode script (served only)
    b = _CF_EMAIL_SPAN.sub(b'EMAIL', b)              # obfuscated visible token -> EMAIL
    b = _CF_EMAIL_HREF.sub(b'href="mailto:EMAIL"', b)  # obfuscated href -> canonical mailto
    b = _MAILTO.sub(b'mailto:EMAIL', b)              # raw mailto (uploaded side) -> canonical
    b = _RAW_EMAIL.sub(b'EMAIL', b)                  # any remaining raw address -> EMAIL
    return b


def norm(b: bytes) -> bytes:
    """Normalize newlines, known edge rewrites, and trailing whitespace.

    Lets us compare a local file against the served response without benign
    differences (CRLF vs LF, LiteSpeed's post-GTM gap, trailing spaces, or
    Cloudflare's serve-time email rewriting) registering as changes.
    """
    b = _neutralize_email_obfuscation(b)
    # Canonicalize first so mixed CR + CRLF sequences produced by legacy
    # templates are visible to the boundary-specific gap rules below.
    b = b.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    b = _LITESPEED_GTM_GAP.sub(rb'\1\n', b)
    b = _LITESPEED_HEAD_END_GAP.sub(b'\n', b)
    b = _LITESPEED_VIDEO_CSS_GAP.sub(b'\n', b)
    return b"\n".join(line.rstrip() for line in b.split(b"\n")).strip()


def content_needle(local_bytes: bytes) -> bytes:
    """The uploaded page content we expect to find in the live response.

    Everything up to ``</body>``. Cloudflare appends its analytics beacon just
    before ``</body>``, so we match this prefix as a substring rather than
    comparing the whole body byte-for-byte (which would false-fail on the
    injected beacon).
    """
    return norm(local_bytes).split(b"</body>")[0]


def classify(status, body: bytes, needle: bytes):
    """Classify one verification fetch of a CHANGED url.

    Returns ``(verdict, detail)`` where verdict is one of:
      - ``"ok"``   -- 200 and the uploaded content is present
      - ``"fail"`` -- page missing (404/410) or a "stale 200" (served content
                      does not contain what we uploaded; an optimistic upload
                      never landed). A real failure: it must block the marker.
      - ``"warn"`` -- transient (5xx or other non-200). The caller retries and,
                      if it never clears, tolerates it rather than failing the
                      deploy, because it is infra noise rather than a bad deploy.
    """
    if status in (404, 410):
        return "fail", f"HTTP {status} (page missing)"
    if status != 200:
        return "warn", f"HTTP {status}"
    if needle and needle in norm(body):
        return "ok", ""
    return "fail", "stale 200 (served content does not match uploaded file)"

# ---------------------------------------------------------------------------
# TLS endpoint validation
# ---------------------------------------------------------------------------
# deploy_site.py carries the cPanel API token as an Authorization header. That
# credential may only travel over a connection whose certificate and hostname
# are verified, so the endpoint must be a hostname — a bare IP can never match a
# hostname certificate, and could only "work" by disabling verification.

DEFAULT_CPANEL_HOST = "marco-nyc.krystalhosting.com"

_IPV4 = re.compile(r"^\d{1,3}(?:\.\d{1,3}){3}$")


def validated_cpanel_host(host, default=DEFAULT_CPANEL_HOST):
    """Return a certificate-verifiable cPanel hostname, or raise ValueError.

    Rejects an empty value, a bare IPv4/IPv6 literal, and anything carrying a
    scheme, port or path (those belong in CPANEL_PORT / the URL, and a stray
    value here silently changes what SNI is checked against).
    """
    value = (host or "").strip()
    if not value:
        value = default
    if not value:
        raise ValueError("a cPanel hostname is required")

    if "://" in value:
        raise ValueError(f"CPANEL_HOST must be a bare hostname, not a URL ({value})")
    if any(ch in value for ch in "/?#@"):
        raise ValueError(f"CPANEL_HOST must be a hostname only ({value})")

    # Identify an IP literal before the port check, so "::1" reports as an
    # address rather than as a suspicious colon.
    candidate = value.strip("[]")
    if _IPV4.match(candidate):
        raise ValueError(f"CPANEL_HOST must be a hostname, not an IP address ({value})")
    try:
        import ipaddress

        ipaddress.ip_address(candidate)
        raise ValueError(f"CPANEL_HOST must be a hostname, not an IP address ({value})")
    except ValueError as exc:
        if "must be a hostname" in str(exc):
            raise
        # Not an IP literal: a hostname so far.

    if ":" in value and not value.startswith("["):
        raise ValueError(f"CPANEL_HOST must not include a port ({value})")
    return value
