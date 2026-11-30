"""Check the runtime identity and playbooks shipped in a real Cascade wheel."""

from pathlib import Path
import shutil
import subprocess
import sys
from zipfile import ZipFile


def build_wheel(tmp_path: Path) -> Path:
    root = Path(__file__).resolve().parents[2]
    build = tmp_path / "source"
    build.mkdir()
    for filename in ("pyproject.toml", "setup.py"):
        shutil.copy2(root / filename, build)
    for directory in ("cascade", "skills"):
        shutil.copytree(root / directory, build / directory, ignore=shutil.ignore_patterns("__pycache__"))
    destination = tmp_path / "wheels"
    destination.mkdir()
    subprocess.run(
        [sys.executable, "-m", "pip", "wheel", "--no-deps", "--no-index",
         "--no-build-isolation", "--wheel-dir", str(destination), "."],
        cwd=build, check=True, capture_output=True, timeout=60,
    )
    wheel, = destination.glob("*.whl")
    return wheel


def test_wheel_matches_reviewed_python_and_playbook_bytes(tmp_path: Path) -> None:
    root = Path(__file__).resolve().parents[2]
    with ZipFile(build_wheel(tmp_path)) as archive:
        python_files = {name for name in archive.namelist() if name.startswith("cascade/") and name.endswith(".py")}
        reviewed = {path.relative_to(root).as_posix() for path in (root / "cascade").rglob("*.py")}
        assert python_files == reviewed
        for name in reviewed:
            assert archive.read(name) == (root / name).read_bytes()
        for path in (root / "skills").rglob("*.md"):
            name = "cascade/_skill_templates/" + path.relative_to(root / "skills").as_posix()
            assert archive.read(name) == path.read_bytes()
