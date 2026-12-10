"""MD008-I: the self-contained demo journey runner must succeed end-to-end."""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_demo_run_journey_transcript():
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "demo_run.py")],
        capture_output=True,
        text=True,
        timeout=180,
        cwd=ROOT,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    out = result.stdout
    assert "SYNTHETIC DEMO JOURNEY" in out
    assert "DEMO JOURNEY COMPLETE" in out
    assert "AVAILABILITY_UNKNOWN" in out
    assert "synthetic_demo=True" in out
