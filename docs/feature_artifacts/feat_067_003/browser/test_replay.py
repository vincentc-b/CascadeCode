"""Explicit evidence replay check for the approved local browser environment."""
import json
import os
from pathlib import Path
import subprocess
import sys


def test_war_room_browser_evidence_replay(tmp_path):
    recipe = Path(__file__).with_name("replay.py")
    output = tmp_path / "browser"
    result = subprocess.run(
        [sys.executable, str(recipe), str(output)],
        capture_output=True, text=True, timeout=120, cwd=recipe.parents[4],
        env={**os.environ, "PYTHONPATH": str(recipe.parents[4])},
    )
    assert result.returncode == 0, result.stdout + result.stderr
    evidence = json.loads((output / "browser.json").read_text())
    assert evidence["complete"]
    assert len(evidence["cases"]) == 14
    for case in evidence["cases"].values():
        assert not case["page_errors"]
        assert case["viewport"] in ([1440, 900], [390, 900])
        for state in case["snapshots"]:
            # Keep observations advisory, including any future overflow finding.
            assert state["accessibility"]
            assert state["observation"]["viewport"] == case["viewport"][0]
