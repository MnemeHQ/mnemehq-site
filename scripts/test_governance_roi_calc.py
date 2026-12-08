"""Run the governance ROI calculator's JavaScript unit tests under pytest.

The calculation lives in site/tools/governance-roi-calculator/roi-calc-v1.js and
its tests in tests/tools/governance_roi_calc.test.js, written for Node's
built-in test runner (no npm dependencies). CI's "Audit release checks" job
already sets up Node and runs `python -m pytest -q scripts`, so this wrapper
runs them there. Locally: `node --test tests/tools/governance_roi_calc.test.js`.
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
TEST_FILE = REPO_ROOT / "tests" / "tools" / "governance_roi_calc.test.js"


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_governance_roi_calc_js() -> None:
    proc = subprocess.run(
        ["node", "--test", "--test-reporter=tap", str(TEST_FILE)],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=120,
    )
    assert proc.returncode == 0, proc.stdout[-4000:] + proc.stderr[-2000:]
