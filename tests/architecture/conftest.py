"""Make the original pre-squash reconstruction references readable in a clean clone."""

import os
from pathlib import Path
import subprocess

import pytest


@pytest.fixture(scope="module", autouse=True)
def archived_reconstruction_objects(tmp_path_factory):
    # The original commits and path trees have no refs on the forge. Their tested
    # file contents are already in main. Never install partial history in .git.
    objects = tmp_path_factory.mktemp("reconstruction")
    pack = Path(__file__).parent / "fixtures" / "reconstruction.pack"
    with pack.open("rb") as source:
        subprocess.run(
            ["git", "index-pack", "--stdin"],
            cwd=pack.parent, env={**os.environ, "GIT_OBJECT_DIRECTORY": str(objects)},
            stdin=source, check=True, capture_output=True,
        )
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("GIT_ALTERNATE_OBJECT_DIRECTORIES", str(objects), prepend=os.pathsep)
        yield
