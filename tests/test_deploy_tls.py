#!/usr/bin/env python3
"""TLS guards for the cPanel deploy transport.

``scripts/deploy_site.py`` sends the cPanel API token as an Authorization header
and previously built an ``ssl`` context with ``check_hostname = False`` and
``CERT_NONE``, so that credential was offered to any certificate. It also
defaulted ``CPANEL_HOST`` to the bare IP ``152.89.79.37``, which no hostname
certificate can match.

These tests pin the fix. ``deploy_site.py`` runs the deploy at import time, so
only the pure helpers in ``deploy_verify`` are imported here, plus a source scan.
"""
import re
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))

from deploy_verify import DEFAULT_CPANEL_HOST, validated_cpanel_host


def test_default_host_is_a_hostname_not_an_ip():
    assert DEFAULT_CPANEL_HOST == "marco-nyc.krystalhosting.com"
    assert not re.fullmatch(r"[\d.]+", DEFAULT_CPANEL_HOST)


def test_accepts_a_hostname():
    assert validated_cpanel_host("marco-nyc.krystalhosting.com") == "marco-nyc.krystalhosting.com"


def test_empty_falls_back_to_the_default():
    assert validated_cpanel_host(None) == DEFAULT_CPANEL_HOST
    assert validated_cpanel_host("") == DEFAULT_CPANEL_HOST


@pytest.mark.parametrize("host", ["152.89.79.37", "8.8.8.8", "::1", "[2606:4700::1111]"])
def test_rejects_bare_ip_literals(host):
    with pytest.raises(ValueError) as exc:
        validated_cpanel_host(host)
    assert "IP address" in str(exc.value)


@pytest.mark.parametrize("host", ["https://marco-nyc.krystalhosting.com", "marco-nyc.krystalhosting.com:2083", "user@host"])
def test_rejects_urls_ports_and_userinfo(host):
    with pytest.raises(ValueError):
        validated_cpanel_host(host)


def _source() -> str:
    raw = (SCRIPTS / "deploy_site.py").read_text(encoding="utf-8", errors="replace")
    code = re.sub(r'"""(?:.|\n)*?"""', "", raw)
    code = re.sub(r"'''(?:.|\n)*?'''", "", code)
    code = re.sub(r"(?m)#[^\n]*", "", code)
    return code


def test_deploy_source_keeps_verification_on():
    assert "ssl.create_default_context()" in _source()


def test_deploy_source_contains_no_tls_bypass():
    code = _source()
    forbidden = [
        "CERT_NONE",
        "check_hostname = False",
        "check_hostname=False",
        "verify = False",
        "verify=False",
        "_create_unverified_context",
    ]
    found = [token for token in forbidden if token in code]
    assert not found, f"TLS bypass reintroduced: {found}"
