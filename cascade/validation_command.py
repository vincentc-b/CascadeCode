"""Repository-owned argv for supervised validation; never interpreted by a shell."""

from pathlib import Path
import tomllib

_DEFAULT_COMMAND = ("python3", "-m", "pytest", "-q")
_REVIEW_SAFETY_TESTS = (
    "tests/test_review_rebase.py",
    "tests/test_review_publication_safeguards.py",
)


def configured_validation_command(root: Path) -> tuple[str, ...] | None:
    path = Path(root) / "cascade.toml"
    config = tomllib.loads(path.read_text()) if path.is_file() else {}
    validation = config.get("validation", {})
    if "command" not in validation:
        return None
    command = validation["command"]
    if (
        not isinstance(command, list)
        or not command
        or not all(isinstance(x, str) and x.strip() for x in command)
    ):
        raise ValueError("validation.command must be a nonempty argv array")
    return tuple(command)


def validation_command(root: Path) -> tuple[str, ...]:
    return configured_validation_command(root) or _DEFAULT_COMMAND


def affected_tests(worktree: Path, changed_paths: tuple[str, ...]) -> tuple[str, ...]:
    """Collect changed pytest files and conventional tests for changed modules."""

    root = worktree.resolve()
    selected: set[str] = set()
    for changed in changed_paths:
        path = Path(changed)
        if path.is_absolute() or ".." in path.parts:
            continue
        # Static viewer assets share their public behavior with the owning
        # module. For example, war_room/static/plan_viewer.js has pytest
        # coverage in tests/war_room/test_plan_viewer.py.
        if path.parent.name == "static" and path.suffix in {".js", ".css"}:
            path = path.parent.parent / path.name
        elif path.suffix != ".py":
            continue
        if path.suffix == ".py" and (path.name.startswith("test_") or path.name.endswith("_test.py")):
            candidates = [path]
        else:
            module = path.relative_to("src") if path.parts[0] == "src" else path
            candidates = []
            for name in (f"test_{path.stem}.py", f"{path.stem}_test.py"):
                candidates.extend((
                    Path(name), Path("tests", name),
                    Path("tests", module.parent, name),
                    Path("tests", *module.parts[1:-1], name),
                ))
        for candidate in candidates:
            file = root / candidate
            if file.is_file() and file.resolve() == file:
                name = candidate.as_posix()
                if "::" not in name:
                    selected.add(f"./{name}" if name.startswith(("@", "-")) else name)
    return tuple(sorted(selected))


def review_validation_command(
    root: Path,
    worktree: Path,
    changed_paths: tuple[str, ...],
    *,
    configured_command: tuple[str, ...] | None = None,
) -> tuple[str, ...]:
    """Select affected tests for review publication without changing task checks."""

    configured = configured_command or validation_command(root)
    path = Path(root) / "cascade.toml"
    config = tomllib.loads(path.read_text()) if path.is_file() else {}
    if "command" in config.get("validation", {}) or configured != _DEFAULT_COMMAND:
        return configured

    tests_root = (worktree / "tests").resolve()
    selected: set[str] = set()

    def add_test(candidate: str) -> None:
        test = worktree / candidate
        if (
            test.is_file()
            and not test.is_symlink()
            and test.resolve().is_relative_to(tests_root)
        ):
            selected.add(candidate)

    for candidate in _REVIEW_SAFETY_TESTS:
        add_test(candidate)
    for changed in changed_paths:
        parts = Path(changed).parts
        if not parts or ".." in parts or not changed.endswith(".py"):
            continue
        if parts[0] == "tests":
            add_test(changed)
        elif parts[0] == "cascade" and len(parts) >= 2:
            stem = Path(changed).stem
            add_test(f"tests/test_{stem}.py")
            if len(parts) >= 3:
                add_test(f"tests/{parts[1]}/test_{stem}.py")
    return (*configured, *sorted(selected)) if selected else configured
