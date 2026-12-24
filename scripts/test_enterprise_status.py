import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from enterprise_status import CONFIG, problems, set_status


@pytest.fixture
def root(tmp_path):
    (tmp_path / "scripts").mkdir()
    (tmp_path / "site").mkdir()
    (tmp_path / "site/a.html").write_bytes(b"<p>Enterprise is in planning.</p>\r\n")
    (tmp_path / "site/b.html").write_bytes(b"<p>Nothing here.</p>\n")
    (tmp_path / CONFIG).write_text(json.dumps(
        {"status": "in planning", "retired": ["built or sold"], "files": ["site/a.html"]}))
    return tmp_path


def config(root):
    return json.loads((root / CONFIG).read_text())


def test_ok(root):
    assert problems(root, config(root)) == []


def test_missing_and_retired_phrases_fail(root):
    (root / "site/a.html").write_text("Enterprise is ready.")
    (root / "site/b.html").write_text("Not built or sold.")
    assert len(problems(root, config(root))) == 2


def test_set_updates_pages_and_keeps_newlines(root):
    assert set_status(root, "in preview") == ["site/a.html"]
    assert (root / "site/a.html").read_bytes() == b"<p>Enterprise is in preview.</p>\r\n"
    assert config(root)["retired"] == ["built or sold", "in planning"]
    assert problems(root, config(root)) == []


@pytest.mark.parametrize("bad", ["", "in planning", "<b>x</b>"])
def test_set_rejects_bad_phrases(root, bad):
    with pytest.raises(ValueError):
        set_status(root, bad)
