import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from check_setup_prompt import main, problems  # noqa: E402

DOCS = '<script type="text/plain" id="agent-setup-prompt">Set up "Mneme" & stop.</script>'
HOME = '<pre id="home-setup-prompt">\nSet up &quot;Mneme&quot; &amp; stop.\n</pre>'


def test_same_prompt_passes_across_html_encodings():
    assert problems(DOCS, HOME) == []


def test_changed_prompt_fails():
    assert len(problems(DOCS, HOME.replace("stop", "go"))) == 1


def test_missing_prompt_fails():
    assert len(problems("", "")) == 2


def test_published_pages_match():
    assert main() == 0
