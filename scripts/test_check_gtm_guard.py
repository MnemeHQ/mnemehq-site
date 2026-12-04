from check_gtm_guard import GUARD, check_text, fix_text, main

IIFE = (
    "(function(w,d,s,l,i){w[l]=w[l]||[];var j=d.createElement(s);"
    "j.src='https://www.googletagmanager.com/gtm.js?id='+i;})"
    "(window,document,'script','dataLayer','GTM-TEST');"
)
BARE = f"<head>\n  <script>{IIFE}</script>\n</head>\n"
GUARDED = f"<head>\n  <script>{GUARD}{IIFE}</script>\n</head>\n"
NOSCRIPT = '<noscript><iframe src="https://www.googletagmanager.com/ns.html?id=GTM-TEST"></iframe></noscript>'


def test_guarded_loader_passes():
    assert check_text(GUARDED + NOSCRIPT) == (0, 0)


def test_bare_loader_fails():
    assert check_text(BARE) == (1, 0)


def test_fix_inserts_guard_once_and_is_idempotent():
    fixed = fix_text(BARE)
    assert fixed == GUARDED
    assert fix_text(fixed) == fixed


def test_unrecognised_gtm_reference_is_reported():
    odd = "<script>var u='https://www.googletagmanager.com/gtm.js?id=X';</script>"
    assert check_text(odd) == (0, 1)


def test_cli_fix_preserves_line_endings(tmp_path):
    page = tmp_path / "index.html"
    page.write_bytes(BARE.replace("\n", "\r\n").encode("utf-8"))
    assert main([str(page)]) == 1
    assert main(["--fix", str(page)]) == 0
    assert page.read_bytes() == GUARDED.replace("\n", "\r\n").encode("utf-8")
    assert main([str(page)]) == 0
