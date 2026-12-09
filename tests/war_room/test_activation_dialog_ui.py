"""Activation dialog model labels and Flex capability regression cases."""

from pathlib import Path
import shutil
import subprocess

import pytest


def test_activation_dialog_ui_cases() -> None:
    node = shutil.which("node")
    if not node:
        pytest.skip("node not on PATH")
    cases = Path(__file__).with_name("activation_dialog_ui_cases.mjs")
    result = subprocess.run([node, str(cases)], capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
