"""Exact durable reuse at the supervised Task validation boundary."""

from __future__ import annotations

import json
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

from cascade.board.store import read_doc
from cascade.task.git_tools import swe_commit, swe_run_tests
from cascade.task.worktree import clear_task_runs, create_task_worktree
from tests.support import add_doc, make_repo


@pytest.fixture(autouse=True)
def _runs(monkeypatch: pytest.MonkeyPatch) -> None:
    from cascade.task import git_tools

    installation = {"digest": "a" * 64}
    real_installed = git_tools._installed_import_identity
    real_runtime_paths_proved = git_tools._runtime_paths_proved
    monkeypatch.delenv("PYTHONPATH", raising=False)
    monkeypatch.setenv("PYTEST_DISABLE_PLUGIN_AUTOLOAD", "1")

    def installed(
        interpreter: Path, _worktree: Path, _import_roots: list[str],
    ) -> dict[str, object]:
        return {
            "version": 4,
            "interpreter": str(interpreter),
            "distributions": [{"name": "pytest", "version": "test"}],
            "module_files_sha256": installation["digest"],
            "file_count": 1,
            "byte_count": 1,
            "runtime_paths": [
                {"path": str(_worktree), "exists": True, "trusted": True},
            ],
            "stdlib": str(Path(sys.base_prefix) / "lib"),
            "baseline_files": [],
        }

    monkeypatch.setattr(git_tools, "_installed_import_identity", installed)
    monkeypatch.setattr(
        git_tools, "_runtime_paths_proved", lambda _report, _worktree, _source_sha: True,
    )
    monkeypatch.setattr(git_tools, "_test_installation", installation, raising=False)
    monkeypatch.setattr(
        git_tools, "_real_installed_import_identity", real_installed, raising=False,
    )
    monkeypatch.setattr(
        git_tools, "_real_runtime_paths_proved", real_runtime_paths_proved, raising=False,
    )
    clear_task_runs()
    yield
    clear_task_runs()


@pytest.fixture
def deliverable(tmp_path: Path):
    root = make_repo(tmp_path)
    (root / "README.md").write_text("root\n", encoding="utf-8")
    (root / ".gitignore").write_text("__pycache__/\n.pytest_cache/\n", encoding="utf-8")
    subprocess.run(["git", "add", "README.md", ".gitignore"], cwd=root, check=True)
    subprocess.run(["git", "commit", "-m", "init"], cwd=root, check=True)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="active")
    add_doc(
        root, id="feat_001", title="Feature", tier="feature", status="active",
        parent="epic_001",
    )
    add_doc(
        root, id="task_001", title="Task", tier="task", status="active",
        parent="feat_001",
    )
    run = create_task_worktree(
        "task_001", root=root,
        parent_rev=read_doc("task_001", root=root).meta.parent_rev,
        skills=[],
    )
    subprocess.run(["git", "branch", "feat/feat_001", run.base_sha], cwd=root, check=True)
    test = run.worktree / "test_reuse.py"
    test.write_text("def test_ok():\n    assert True\n", encoding="utf-8")
    swe_commit("deliverable", task_id="task_001", task_run=run, root=root)
    return root, run, ["python3", "-m", "pytest", "-q", "test_reuse.py"]


def _pytest_invocations(monkeypatch: pytest.MonkeyPatch):
    import cascade.task.git_tools as git_tools

    calls: list[tuple[str, ...]] = []
    real = subprocess.run

    def measured(args, *pos, **kwargs):
        if "pytest" in args:
            calls.append(tuple(args))
        return real(args, *pos, **kwargs)

    monkeypatch.setattr(git_tools.subprocess, "run", measured)
    return calls


def test_complete_pass_reuses_across_calls_without_an_extra_invocation(
    deliverable, monkeypatch: pytest.MonkeyPatch,
) -> None:
    root, run, cmd = deliverable
    calls = _pytest_invocations(monkeypatch)

    cold_started = time.monotonic()
    cold = swe_run_tests(task_id="task_001", task_run=run, root=root, cmd=cmd)
    cold_seconds = time.monotonic() - cold_started
    warm_started = time.monotonic()
    warm = swe_run_tests(task_id="task_001", task_run=run, root=root, cmd=cmd)
    warm_seconds = time.monotonic() - warm_started

    assert warm == cold
    assert len(calls) == 1
    assert cold_seconds > 0 and warm_seconds >= 0
    print(
        f"validation reuse phases: cold={cold_seconds:.6f}s "
        f"warm={warm_seconds:.6f}s invocations={len(calls)}"
    )
    assert warm["final_validation"]["deliverable_sha"]
    record = json.loads(
        (root / ".cascade" / "executions.json").read_text(encoding="utf-8")
    )["executions"]["task_001"]
    receipt = record["validation_receipts"][-1]
    assert receipt["fingerprint"]
    assert receipt["identity"]["source"]["tree"]
    assert receipt["identity"]["runtime"]["executable_sha256"]
    assert receipt["identity"]["runtime"]["interpreter_sha256"]
    assert receipt["identity"]["runtime"]["import_identity"]["module_files_sha256"]
    assert receipt["status"] == "passed"


def test_real_supported_runtime_reuses_across_restart_with_one_invocation(
    deliverable, monkeypatch: pytest.MonkeyPatch,
) -> None:
    from cascade.task import git_tools

    root, run, cmd = deliverable
    monkeypatch.setattr(
        git_tools, "_installed_import_identity",
        git_tools._real_installed_import_identity,
    )
    observations: list[str] = []

    def prove(report: Path | None, worktree: Path, source_sha: str) -> bool:
        if report is not None and report.is_file():
            observations.append(report.read_text(encoding="utf-8"))
        return git_tools._real_runtime_paths_proved(report, worktree, source_sha)

    monkeypatch.setattr(git_tools, "_runtime_paths_proved", prove)
    calls = _pytest_invocations(monkeypatch)

    cold = swe_run_tests(task_id="task_001", task_run=run, root=root, cmd=cmd)
    warm = swe_run_tests(task_id="task_001", task_run=run, root=root, cmd=cmd)
    clear_task_runs()
    restarted = swe_run_tests(task_id="task_001", task_run=run, root=root, cmd=cmd)

    assert cold["exit_code"] == 0, cold
    assert len(calls) == 1, observations
    assert cold == warm == restarted


def test_each_material_identity_dimension_changes_the_fingerprint(
    deliverable, monkeypatch: pytest.MonkeyPatch,
) -> None:
    from cascade.task import git_tools

    root, run, cmd = deliverable
    source = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=run.worktree, text=True,
    ).strip()
    base_pair = {
        "task_id": "task_001", "deliverable_sha": source,
        "feature_base_sha": run.base_sha,
    }

    def fingerprint(**changes) -> str:
        pair = dict(base_pair)
        pair.update(changes.pop("pair", {}))
        material = git_tools._validation_identity(
            task_id=changes.pop("task_id", "task_001"), root=root,
            worktree=run.worktree,
            argv=changes.pop("argv", cmd), final_validation=pair,
            configured=changes.pop("configured", False),
        )
        assert material is not None and not changes
        return material[1]

    baseline = fingerprint()
    assert fingerprint(task_id="task_002") != baseline
    assert fingerprint(pair={"feature_base_sha": "f" * 40}) != baseline
    assert fingerprint(argv=[*cmd, "-x"]) != baseline
    assert fingerprint(configured=True) != baseline

    monkeypatch.setenv("PYTEST_ADDOPTS", "--maxfail=2")
    assert fingerprint() != baseline
    monkeypatch.delenv("PYTEST_ADDOPTS")

    (run.worktree / "requirements.txt").write_text("example==1\n", encoding="utf-8")
    assert fingerprint() != baseline
    (run.worktree / "requirements.txt").unlink()

    (root / "cascade.toml").write_text("[validation]\nreuse = false\n", encoding="utf-8")
    assert fingerprint() != baseline
    (root / "cascade.toml").unlink()

    alternate = root / "python-alternate"
    alternate.write_bytes(b"not the admitted interpreter")
    original_which = git_tools.shutil.which
    monkeypatch.setattr(git_tools.shutil, "which", lambda *_args, **_kwargs: str(alternate))
    assert fingerprint() != baseline
    monkeypatch.setattr(git_tools.shutil, "which", original_which)

    changed = run.worktree / "changed.py"
    changed.write_text("VALUE = 2\n", encoding="utf-8")
    subprocess.run(["git", "add", "changed.py"], cwd=run.worktree, check=True)
    subprocess.run(["git", "commit", "-m", "changed source"], cwd=run.worktree, check=True)
    changed_source = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=run.worktree, text=True,
    ).strip()
    assert fingerprint(pair={"deliverable_sha": changed_source}) != baseline


def test_console_script_identity_resolves_its_shebang_interpreter(tmp_path: Path) -> None:
    from cascade.task.git_tools import _effective_python_interpreter

    launcher = tmp_path / "pytest"
    launcher.write_text(f"#!{sys.executable}\n", encoding="utf-8")

    assert _effective_python_interpreter(launcher) == Path(sys.executable).resolve()


def test_environment_a_b_a_cycle_reuses_only_the_exact_prior_identity(
    deliverable, monkeypatch: pytest.MonkeyPatch,
) -> None:
    root, run, cmd = deliverable
    calls = _pytest_invocations(monkeypatch)
    monkeypatch.setenv("PYTEST_ADDOPTS", "")
    swe_run_tests(task_id="task_001", task_run=run, root=root, cmd=cmd)
    monkeypatch.setenv("PYTEST_ADDOPTS", "--strict-markers")
    swe_run_tests(task_id="task_001", task_run=run, root=root, cmd=cmd)
    monkeypatch.setenv("PYTEST_ADDOPTS", "")
    swe_run_tests(task_id="task_001", task_run=run, root=root, cmd=cmd)
    assert len(calls) == 2


def test_installed_import_change_invalidates_then_exact_warm_call_reuses(
    deliverable, monkeypatch: pytest.MonkeyPatch,
) -> None:
    from cascade.task import git_tools

    root, run, cmd = deliverable
    calls = _pytest_invocations(monkeypatch)
    installation = git_tools._test_installation

    swe_run_tests(task_id="task_001", task_run=run, root=root, cmd=cmd)
    installation["digest"] = "b" * 64
    changed = swe_run_tests(task_id="task_001", task_run=run, root=root, cmd=cmd)
    warm = swe_run_tests(task_id="task_001", task_run=run, root=root, cmd=cmd)

    assert warm == changed
    assert len(calls) == 2


def test_assignment_aliased_dependency_change_never_reuses_stale_green(
    deliverable, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    from cascade.task import git_tools

    root, run, cmd = deliverable
    site = tmp_path / "site"
    package = site / "testonly_dep"
    metadata = site / "testonly_dep-1.0.dist-info"
    package.mkdir(parents=True)
    metadata.mkdir()
    dependency = package / "__init__.py"
    dependency.write_text("VALUE = 1\n", encoding="utf-8")
    (metadata / "METADATA").write_text(
        "Metadata-Version: 2.1\nName: testonly-dep\nVersion: 1.0\n",
        encoding="utf-8",
    )
    (metadata / "top_level.txt").write_text("testonly_dep\n", encoding="utf-8")
    (metadata / "RECORD").write_text(
        "testonly_dep/__init__.py,,\n"
        "testonly_dep-1.0.dist-info/METADATA,,\n"
        "testonly_dep-1.0.dist-info/top_level.txt,,\n"
        "testonly_dep-1.0.dist-info/RECORD,,\n",
        encoding="utf-8",
    )
    test = run.worktree / "test_reuse.py"
    test.write_text(
        "import sys\n"
        "from importlib import import_module\n"
        f"sys.path.insert(0, {str(site)!r})\n"
        "load = import_module\n\n"
        "def test_ok():\n"
        "    dependency = load('testonly_dep')\n"
        "    assert dependency.VALUE > 0\n",
        encoding="utf-8",
    )
    swe_commit("bind test-only dependency", task_id="task_001", task_run=run, root=root)
    monkeypatch.setattr(
        git_tools, "_installed_import_identity",
        git_tools._real_installed_import_identity,
    )
    monkeypatch.setattr(
        git_tools, "_runtime_paths_proved", git_tools._real_runtime_paths_proved,
    )
    calls = _pytest_invocations(monkeypatch)

    cold = swe_run_tests(task_id="task_001", task_run=run, root=root, cmd=cmd)
    dependency.write_text("VALUE = 2\n", encoding="utf-8")
    changed = swe_run_tests(task_id="task_001", task_run=run, root=root, cmd=cmd)
    clear_task_runs()  # The receipt must remain authoritative after process-local state is gone.
    dependency.write_text("VALUE = 3\n", encoding="utf-8")
    warm_after_restart = swe_run_tests(
        task_id="task_001", task_run=run, root=root, cmd=cmd,
    )

    assert cold["exit_code"] == changed["exit_code"] == 0, (cold, changed)
    assert warm_after_restart["exit_code"] == 0
    assert len(calls) == 3
    assert warm_after_restart["final_validation"] == changed["final_validation"]
    record = json.loads(
        (root / ".cascade" / "executions.json").read_text(encoding="utf-8")
    )["executions"]["task_001"]
    assert [row["status"] for row in record["validation_receipts"]] == [
        "ineligible", "ineligible", "ineligible",
    ]


def test_ignored_worktree_import_never_authorizes_green_reuse(
    deliverable, monkeypatch: pytest.MonkeyPatch,
) -> None:
    from cascade.task import git_tools

    root, run, cmd = deliverable
    ignored = run.worktree / "ignored_dep.py"
    (run.worktree / ".gitignore").write_text(
        "__pycache__/\n.pytest_cache/\nignored_dep.py\n", encoding="utf-8",
    )
    (run.worktree / "test_reuse.py").write_text(
        "import ignored_dep\n\n"
        "def test_ok():\n"
        "    assert ignored_dep.VALUE > 0\n",
        encoding="utf-8",
    )
    swe_commit(
        "exercise ignored import", task_id="task_001", task_run=run, root=root,
    )
    ignored.write_text("VALUE = 1\n", encoding="utf-8")
    monkeypatch.setattr(
        git_tools, "_runtime_paths_proved", git_tools._real_runtime_paths_proved,
    )
    calls = _pytest_invocations(monkeypatch)

    cold = swe_run_tests(task_id="task_001", task_run=run, root=root, cmd=cmd)
    repeated = swe_run_tests(task_id="task_001", task_run=run, root=root, cmd=cmd)
    clear_task_runs()
    ignored.write_text("VALUE = 0\n", encoding="utf-8")
    restarted = swe_run_tests(task_id="task_001", task_run=run, root=root, cmd=cmd)

    assert cold["exit_code"] == repeated["exit_code"] == 0
    assert restarted["exit_code"] == 1
    assert len(calls) == 3
    record = json.loads(
        (root / ".cascade" / "executions.json").read_text(encoding="utf-8")
    )["executions"]["task_001"]
    assert [row["status"] for row in record["validation_receipts"]] == [
        "ineligible", "ineligible", "failed",
    ]


def test_child_process_import_never_authorizes_green_reuse(
    deliverable, monkeypatch: pytest.MonkeyPatch,
) -> None:
    from cascade.task import git_tools

    root, run, cmd = deliverable
    ignored = run.worktree / "ignored_dep.py"
    (run.worktree / ".gitignore").write_text(
        "__pycache__/\n.pytest_cache/\nignored_dep.py\n", encoding="utf-8",
    )
    (run.worktree / "test_reuse.py").write_text(
        "import subprocess\n"
        "import sys\n\n"
        "def test_ok():\n"
        "    subprocess.run(\n"
        "        [sys.executable, '-c', "
        "'import ignored_dep; assert ignored_dep.VALUE > 0'],\n"
        "        check=True,\n"
        "    )\n",
        encoding="utf-8",
    )
    swe_commit(
        "exercise ignored child import", task_id="task_001", task_run=run, root=root,
    )
    ignored.write_text("VALUE = 1\n", encoding="utf-8")
    monkeypatch.setattr(
        git_tools, "_runtime_paths_proved", git_tools._real_runtime_paths_proved,
    )
    calls = _pytest_invocations(monkeypatch)

    cold = swe_run_tests(task_id="task_001", task_run=run, root=root, cmd=cmd)
    repeated = swe_run_tests(task_id="task_001", task_run=run, root=root, cmd=cmd)
    clear_task_runs()
    ignored.write_text("VALUE = 0\n", encoding="utf-8")
    restarted = swe_run_tests(task_id="task_001", task_run=run, root=root, cmd=cmd)

    assert cold["exit_code"] == repeated["exit_code"] == 0
    assert restarted["exit_code"] == 1
    assert len(calls) == 3
    record = json.loads(
        (root / ".cascade" / "executions.json").read_text(encoding="utf-8")
    )["executions"]["task_001"]
    assert [row["status"] for row in record["validation_receipts"]] == [
        "ineligible", "ineligible", "failed",
    ]


def test_runpy_ignored_script_never_authorizes_green_reuse(
    deliverable, monkeypatch: pytest.MonkeyPatch,
) -> None:
    from cascade.task import git_tools

    root, run, cmd = deliverable
    ignored = run.worktree / "ignored_dep.py"
    (run.worktree / ".gitignore").write_text(
        "__pycache__/\n.pytest_cache/\nignored_dep.py\n", encoding="utf-8",
    )
    (run.worktree / "test_reuse.py").write_text(
        "import runpy\n\n"
        "def test_ok():\n"
        "    assert runpy.run_path('ignored_dep.py')['VALUE'] > 0\n",
        encoding="utf-8",
    )
    swe_commit(
        "exercise ignored runpy script", task_id="task_001", task_run=run, root=root,
    )
    ignored.write_text("VALUE = 1\n", encoding="utf-8")
    monkeypatch.setattr(
        git_tools, "_runtime_paths_proved", git_tools._real_runtime_paths_proved,
    )
    calls = _pytest_invocations(monkeypatch)

    cold = swe_run_tests(task_id="task_001", task_run=run, root=root, cmd=cmd)
    repeated = swe_run_tests(task_id="task_001", task_run=run, root=root, cmd=cmd)
    clear_task_runs()
    ignored.write_text("VALUE = 0\n", encoding="utf-8")
    restarted = swe_run_tests(task_id="task_001", task_run=run, root=root, cmd=cmd)
    direct = subprocess.run(cmd, cwd=run.worktree, capture_output=True, text=True)

    assert cold["exit_code"] == repeated["exit_code"] == 0
    assert restarted["exit_code"] == direct.returncode == 1
    assert len(calls) == 4  # Three supervised physical runs plus the direct comparison.
    record = json.loads(
        (root / ".cascade" / "executions.json").read_text(encoding="utf-8")
    )["executions"]["task_001"]
    assert [row["status"] for row in record["validation_receipts"]] == [
        "ineligible", "ineligible", "failed",
    ]


def test_ignored_data_read_never_authorizes_green_reuse(
    deliverable, monkeypatch: pytest.MonkeyPatch,
) -> None:
    from cascade.task import git_tools

    root, run, cmd = deliverable
    ignored = run.worktree / "ignored_data.json"
    (run.worktree / ".gitignore").write_text(
        "__pycache__/\n.pytest_cache/\nignored_data.json\n", encoding="utf-8",
    )
    (run.worktree / "test_reuse.py").write_text(
        "import json\n"
        "from pathlib import Path\n\n"
        "def test_ok():\n"
        "    data = json.loads(Path('ignored_data.json').read_text())\n"
        "    assert data['value'] > 0\n",
        encoding="utf-8",
    )
    swe_commit(
        "exercise ignored data input", task_id="task_001", task_run=run, root=root,
    )
    ignored.write_text('{"value": 1}\n', encoding="utf-8")
    monkeypatch.setattr(
        git_tools, "_runtime_paths_proved", git_tools._real_runtime_paths_proved,
    )
    calls = _pytest_invocations(monkeypatch)

    cold = swe_run_tests(task_id="task_001", task_run=run, root=root, cmd=cmd)
    repeated = swe_run_tests(task_id="task_001", task_run=run, root=root, cmd=cmd)
    clear_task_runs()
    ignored.write_text('{"value": 0}\n', encoding="utf-8")
    restarted = swe_run_tests(task_id="task_001", task_run=run, root=root, cmd=cmd)
    direct = subprocess.run(cmd, cwd=run.worktree, capture_output=True, text=True)

    assert cold["exit_code"] == repeated["exit_code"] == 0
    assert restarted["exit_code"] == direct.returncode == 1
    assert len(calls) == 4  # Three supervised physical runs plus the direct comparison.
    record = json.loads(
        (root / ".cascade" / "executions.json").read_text(encoding="utf-8")
    )["executions"]["task_001"]
    assert [row["status"] for row in record["validation_receipts"]] == [
        "ineligible", "ineligible", "failed",
    ]


def test_mismatched_green_receipt_pair_is_not_reused(
    deliverable, monkeypatch: pytest.MonkeyPatch,
) -> None:
    root, run, cmd = deliverable
    calls = _pytest_invocations(monkeypatch)
    first = swe_run_tests(task_id="task_001", task_run=run, root=root, cmd=cmd)
    ledger = root / ".cascade" / "executions.json"
    payload = json.loads(ledger.read_text(encoding="utf-8"))
    receipt = payload["executions"]["task_001"]["validation_receipts"][-1]
    receipt["result"]["final_validation"]["deliverable_sha"] = "0" * 40
    ledger.write_text(json.dumps(payload), encoding="utf-8")

    repaired = swe_run_tests(task_id="task_001", task_run=run, root=root, cmd=cmd)

    assert repaired["exit_code"] == first["exit_code"] == 0
    assert repaired["final_validation"] == first["final_validation"]
    assert len(calls) == 2


def test_policy_marked_mandatory_fresh_command_always_executes(
    deliverable, monkeypatch: pytest.MonkeyPatch,
) -> None:
    root, run, cmd = deliverable
    (root / "cascade.toml").write_text(
        "[validation]\nmandatory_fresh = true\n", encoding="utf-8",
    )
    calls = _pytest_invocations(monkeypatch)
    first = swe_run_tests(task_id="task_001", task_run=run, root=root, cmd=cmd)
    second = swe_run_tests(task_id="task_001", task_run=run, root=root, cmd=cmd)
    assert first["exit_code"] == second["exit_code"] == 0
    assert len(calls) == 2


def test_red_and_interrupted_operations_never_become_reusable(
    deliverable, monkeypatch: pytest.MonkeyPatch,
) -> None:
    import cascade.task.git_tools as git_tools

    root, run, cmd = deliverable
    real = subprocess.run
    outcomes = iter((1, KeyboardInterrupt(), 0))
    calls = 0

    def controlled(args, *pos, **kwargs):
        nonlocal calls
        if "pytest" not in args:
            return real(args, *pos, **kwargs)
        calls += 1
        outcome = next(outcomes)
        if isinstance(outcome, BaseException):
            raise outcome
        return subprocess.CompletedProcess(args, outcome, "", "red" if outcome else "")

    monkeypatch.setattr(git_tools.subprocess, "run", controlled)
    assert swe_run_tests(task_id="task_001", task_run=run, root=root, cmd=cmd)["exit_code"] == 1
    with pytest.raises(KeyboardInterrupt):
        swe_run_tests(task_id="task_001", task_run=run, root=root, cmd=cmd)
    assert swe_run_tests(task_id="task_001", task_run=run, root=root, cmd=cmd)["exit_code"] == 0
    assert calls == 3


def test_simultaneous_exact_calls_join_one_physical_invocation(
    deliverable, monkeypatch: pytest.MonkeyPatch,
) -> None:
    import cascade.task.git_tools as git_tools

    root, run, cmd = deliverable
    real = subprocess.run
    count = 0
    entered = threading.Event()

    def slow(args, *pos, **kwargs):
        nonlocal count
        if "pytest" not in args:
            return real(args, *pos, **kwargs)
        count += 1
        entered.set()
        time.sleep(0.2)
        return subprocess.CompletedProcess(args, 0, "green", "")

    monkeypatch.setattr(git_tools.subprocess, "run", slow)
    results: list[dict[str, object]] = []
    first = threading.Thread(
        target=lambda: results.append(
            swe_run_tests(task_id="task_001", task_run=run, root=root, cmd=cmd)
        )
    )
    second = threading.Thread(
        target=lambda: results.append(
            swe_run_tests(task_id="task_001", task_run=run, root=root, cmd=cmd)
        )
    )
    first.start()
    assert entered.wait(5)
    second.start()
    first.join(5)
    second.join(5)
    assert len(results) == 2
    assert results[0] == results[1]
    assert count == 1


def test_restart_marks_an_orphan_interrupted_and_rearms_within_policy(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    from cascade.task import execution

    root = make_repo(tmp_path)
    identity = {"version": 1, "task_id": "task_001", "material": "exact"}
    state, first = execution.admit_validation_operation(
        "task_001", root=root, fingerprint="a" * 64, identity=identity,
    )
    assert state == "run"
    monkeypatch.setattr(execution, "_pid_is_alive", lambda _pid: False)

    state, second = execution.admit_validation_operation(
        "task_001", root=root, fingerprint="a" * 64, identity=identity,
    )

    assert state == "run"
    assert second["operation_id"] != first["operation_id"]
    receipts = json.loads(
        (root / ".cascade" / "executions.json").read_text(encoding="utf-8")
    )["executions"]["task_001"]["validation_receipts"]
    assert [row["status"] for row in receipts] == ["interrupted", "running"]
