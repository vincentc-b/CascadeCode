"""Task boot wiring: worktree, skills, tools, and test-completion orchestration."""

from __future__ import annotations

from pathlib import Path

from cascade.board.errors import GitError
from cascade.board.gitutil import _run, head_sha
from cascade.board.store import read_doc
from cascade.task.boot import install_task_boot_hook, last_fail_closed_boot
from cascade.task.checkpoint import checkpoint_path
from cascade.task.failure import classify_error, fail_task, maybe_retry
from cascade.task.git_tools import register_task_git_tools
from cascade.task.io_tools import register_task_io_tools
from cascade.task.report import mark_awaiting_merge
from cascade.task.registry import register_task_tool, task_tools
from cascade.task.skills_context import apply_skill_playbooks
from cascade.watchdog.role_skills import load_role_skills_context
from cascade.watchdog.skills import SkillPathError
from cascade.task.worktree import (
    TaskRun,
    create_task_worktree,
    get_task_run,
    install_task_worktree_teardown_hook,
    worktree_path,
)
from cascade.watchdog.hooks import register_boot_hook

_wiring_root: Path | None = None
_infra_attempts: dict[str, int] = {}
_last_test_passed: dict[str, bool] = {}


def load_task_tools() -> None:
    """Register all task SWE tools idempotently."""

    from cascade.team_supervision import message_team

    register_task_tool("message_team", message_team)
    from cascade.architecture_context_tools import (
        read_task_architecture_amendments,
        read_task_historical_evidence,
    )

    register_task_tool("read_historical_evidence", read_task_historical_evidence)
    register_task_tool("read_architecture_amendments", read_task_architecture_amendments)
    expected = (
        "swe_read",
        "swe_write",
        "read_doc",
        "swe_run_tests",
        "swe_commit",
        "fail_task",
        "read_historical_evidence",
        "read_architecture_amendments",
    )
    if all(name in task_tools() for name in expected):
        return
    register_task_io_tools()
    register_task_git_tools()
    if "fail_task" not in task_tools():
        from cascade.task.failure import fail_task as fail_task_fn

        register_task_tool("fail_task", fail_task_fn)


def boot_task_wired(task_id: str) -> None:
    """Second task boot hook: worktree, skill playbooks, coding state."""

    if _wiring_root is None:
        raise RuntimeError("install_task_wiring(root) must run before boot_task_wired")
    root = _wiring_root

    if not checkpoint_path(task_id, root=root).exists():
        return

    try:
        task = read_doc(task_id, root=root)
    except Exception:
        return
    if task.meta.tier != "task":
        return

    stale = last_fail_closed_boot()
    if stale is not None and stale[0] == task_id and task.meta.status != "active":
        return

    if head_sha(root) is None:
        return

    skills = [str(p) for p in task.meta.skills]
    parent_rev = task.meta.parent_rev
    from cascade.workspace.integration_worktree import get_integration_worktree, integration_branch

    # Dispatch has already cut the Task from its Feature. Retain that base on boot.
    feature = (
        get_integration_worktree(root, "feature", task.meta.parent)
        if task.meta.parent else None
    )
    base_ref = integration_branch("feature", feature.work_id) if feature else None

    try:
        run = get_task_run(task_id)
        if (
            run is None
            or run.state != "booting"
            or run.worktree != worktree_path(task_id, root=root).resolve()
        ):
            run = create_task_worktree(
                task_id,
                root=root,
                parent_rev=parent_rev,
                skills=skills,
                base_ref=base_ref,
            )
    except GitError as exc:
        detail = str(exc).strip() or "worktree_creation_failed"
        fail_task(task_id, f"worktree_error: {detail}", root=root)
        return
    run.skills = skills
    if refresh_task_playbooks(run, root=root):
        run.state = "coding"


def refresh_task_playbooks(run: TaskRun, *, root: Path) -> bool:
    """Refresh guidance from the Task checkout, retaining the board-root checkpoint."""

    try:
        playbooks = load_role_skills_context(run.worktree, "swe", task_skills=run.skills)
    except SkillPathError as exc:
        detail = str(exc).strip() or "illegal_skill_path"
        fail_task(run.task_id, f"skill_path_error: {detail}", root=root)
        return False
    apply_skill_playbooks(run.task_id, playbooks, root=root)
    return True


def on_tests_finished(task_id: str, result: dict[str, object], *, root: Path) -> None:
    """Handle pytest (or swe_run_tests) outcome: merge-ready or fail/retry."""

    repo = Path(root).resolve()
    exit_code = result.get("exit_code")
    if exit_code == 0:
        run = get_task_run(task_id)
        if run is None:
            return
        # Final validation is meaningful only for an immutable deliverable.
        # A green run against a dirty tree (or before the task has committed a
        # deliverable) is useful feedback, but it cannot make delivery ready.
        evidence = result.get("final_validation")
        if not isinstance(evidence, dict) or not all(
            isinstance(evidence.get(key), str)
            for key in ("task_id", "deliverable_sha", "feature_base_sha")
        ):
            _last_test_passed[task_id] = False
            from cascade.task.execution import record_running_error

            record_running_error(task_id, "final_validation_required", root=repo)
            return
        # The queue action is the durable delivery boundary.  It must exist,
        # with the exact commits that were validated, before either local
        # state or the War Room says this Task is ready.
        _enqueue_validated_delivery(task_id, run, root=repo, evidence=evidence)
        mark_awaiting_merge(task_id, run, root=repo)
        _last_test_passed[task_id] = True
        from cascade.task.execution import (
            clear_validation_failures,
            mark_awaiting_merge as mark_execution_awaiting_merge,
        )

        mark_execution_awaiting_merge(task_id, root=repo)
        clear_validation_failures(task_id, root=repo)
        _infra_attempts.pop(task_id, None)
        return
    # A red test is feedback inside a still-live SWE turn.  The agent may fix
    # the issue and run the gate again; terminalize only when the turn ends
    # with this as the latest result.
    _last_test_passed[task_id] = False
    invalidate_validated_delivery(task_id, root=repo)
    from cascade.task.execution import record_running_error

    record_running_error(task_id, "tests_red", root=repo)


def enqueue_validated_delivery(task_id: str, *, root: Path) -> bool:
    """Replay a durable green validation only when its identity is still current."""

    run = get_task_run(task_id)
    if run is None:
        return False
    repo = Path(root).resolve()
    from cascade.task_rollup import (
        delivery_evidence_is_current,
        pending_task_merges,
        queued_delivery_evidence,
    )

    evidence = queued_delivery_evidence(task_id, root=repo)
    if evidence is None or not delivery_evidence_is_current(
        task_id, evidence, root=repo
    ):
        invalidate_validated_delivery(task_id, root=repo)
        return False
    if task_id not in pending_task_merges(repo):
        _enqueue_validated_delivery(task_id, run, root=repo, evidence=evidence)
    return True


def invalidate_validated_delivery(task_id: str, *, root: Path) -> None:
    """Withdraw a green handoff made stale by a red result or changed ref."""

    from cascade.task_rollup import invalidate_task_merge

    invalidate_task_merge(task_id, root=Path(root).resolve())
    run = get_task_run(task_id)
    if run is not None and run.state == "awaiting_merge":
        run.state = "coding"


def _enqueue_validated_delivery(
    task_id: str, run, *, root: Path, evidence: dict[str, str] | None = None
) -> dict[str, str]:
    """Persist final-validation identity and queue its matching merge.

    The Feature ref is read at final validation time, rather than reusing the
    worktree cut-point.  A later Feature advance therefore cannot silently
    reuse stale evidence.
    """

    deliverable_sha = _run(
        ["rev-parse", "--verify", f"{run.branch}^{{commit}}"], root
    ).stdout.strip()
    if not deliverable_sha:
        raise RuntimeError(f"cannot resolve deliverable commit for {task_id}")
    feature_base_sha = _current_feature_base(task_id, root=root)
    if not feature_base_sha:
        raise RuntimeError(f"cannot resolve feature base commit for {task_id}")
    current = {
        "task_id": task_id,
        "deliverable_sha": deliverable_sha,
        "feature_base_sha": feature_base_sha,
    }
    if evidence is not None:
        from cascade.task_rollup import delivery_evidence_is_current

        if evidence != current and not delivery_evidence_is_current(task_id, evidence, root=root):
            raise RuntimeError(f"stale final validation evidence for {task_id}")
        current = evidence
    from cascade.task_rollup import queue_task_merge

    queue_task_merge(task_id, root=root, delivery_evidence=current)
    return current


def _current_feature_base(task_id: str, *, root: Path) -> str | None:
    task = read_doc(task_id, root=root)
    if not task.meta.parent:
        return None
    from cascade.workspace.integration_worktree import integration_branch

    ref = integration_branch("feature", task.meta.parent)
    result = _run(["rev-parse", "--verify", f"{ref}^{{commit}}"], root, check=False)
    return result.stdout.strip() if result.returncode == 0 else None


def on_tool_error(task_id: str, exc: BaseException, *, root: Path) -> None:
    """Route tool/infra exceptions through classify / retry / fail_task."""

    _route_failure(task_id, exc, root=Path(root).resolve())


def route_swe_turn_failure(task_id: str, exc_or_result: object, *, root: Path) -> bool:
    """Classify a SWE turn failure; return True when another attempt is allowed."""

    return _route_failure(task_id, exc_or_result, root=Path(root).resolve())


def clear_swe_turn_success(task_id: str) -> None:
    """Clear infra retry counter after a successful SWE turn."""

    _infra_attempts.pop(task_id, None)


def load_task_wiring(root: Path) -> None:
    """Register wired boot hook, tools, and worktree teardown (idempotent)."""

    global _wiring_root
    repo = Path(root).resolve()
    _wiring_root = repo

    install_task_boot_hook(repo)

    from cascade.watchdog.hooks import _boot

    if not any(fn is boot_task_wired for fn in _boot["task"]):
        register_boot_hook("task", boot_task_wired)

    load_task_tools()
    install_task_worktree_teardown_hook(repo)
    _install_task_graph_teardown_hook(repo)


def install_task_wiring(root: Path) -> None:
    """Alias for ``load_task_wiring`` (server / watchdog install entrypoint)."""

    load_task_wiring(root)


def restore_active_task_runs(root: Path) -> list[tuple[str, str]]:
    """Rebuild process-local TaskRun records after a supervisor restart."""

    repo = Path(root).resolve()
    from cascade.workspace.integration_worktree import integration_branch, merged_board
    from cascade.task.execution import execution_lease_is_live, execution_view
    from cascade.task_rollup import pending_task_merges

    restored: list[tuple[str, str]] = []
    awaiting_merge = pending_task_merges(repo)
    for task_id, meta in sorted(merged_board(repo).by_id.items()):
        if (
            meta.tier != "task"
            or meta.status != "active"
            or meta.path.parent.name != "2_active"
            or not meta.parent
            or get_task_run(task_id) is not None
            or task_id in awaiting_merge
        ):
            continue
        execution = execution_view(task_id, root=repo)
        if execution is not None and execution.get("phase") in {
            "repair_blocked",
            "reviewing",
            "awaiting_merge",
            "merge_blocked",
        }:
            # A finished SWE turn needs merge reconciliation, not another model
            # turn after restart.
            continue
        # Another live supervisor worker still owns this turn.  Do not create a
        # second TaskRun or append a duplicate resume event.  Dead-owner and
        # stale-heartbeat leases are reclaimed below.
        if execution_lease_is_live(task_id, root=repo):
            continue
        run = create_task_worktree(
            task_id,
            root=repo,
            parent_rev=meta.parent_rev,
            skills=[str(path) for path in meta.skills],
            base_ref=integration_branch("feature", meta.parent),
        )
        if not refresh_task_playbooks(run, root=repo):
            continue
        run.state = "coding"
        restored.append((task_id, meta.parent))
    return restored


def clear_task_wiring_state() -> None:
    """Reset wiring module state (tests only)."""

    global _wiring_root
    _wiring_root = None
    _infra_attempts.clear()
    _last_test_passed.clear()


def last_test_passed(task_id: str) -> bool | None:
    return _last_test_passed.get(task_id)


def begin_validation_turn(task_id: str) -> None:
    """Forget the prior turn's in-memory test result; durable failure count remains."""

    _last_test_passed.pop(task_id, None)


def get_infra_attempt(task_id: str) -> int:
    return _infra_attempts.get(task_id, 0)


def set_infra_attempt(task_id: str, attempt: int | None) -> None:
    if attempt is None:
        _infra_attempts.pop(task_id, None)
    else:
        _infra_attempts[task_id] = attempt


def _route_failure(task_id: str, exc_or_result: object, *, root: Path) -> bool:
    kind = classify_error(exc_or_result)
    attempt = _infra_attempts.get(task_id, 0)
    if maybe_retry(task_id, kind, attempt, root=root):
        _infra_attempts[task_id] = attempt + 1
        return True
    reason = _failure_reason(kind, exc_or_result)
    fail_task(task_id, reason, root=root)
    _infra_attempts.pop(task_id, None)
    return False


def _install_task_graph_teardown_hook(root: Path) -> None:
    from cascade.watchdog.hooks import _teardown, register_teardown_hook

    if not any(fn is _teardown_task_graph for fn in _teardown["task"]):
        register_teardown_hook("task", _teardown_task_graph)


def _teardown_task_graph(work_id: str) -> None:
    if _wiring_root is None:
        return
    from cascade.task.graph import drop_task_graph

    drop_task_graph(work_id, root=_wiring_root)


def _failure_reason(kind: str, exc_or_result: object) -> str:
    from cascade.task.guard import TaskToolDenied

    if isinstance(exc_or_result, TaskToolDenied):
        return "task_scope_denied"
    if isinstance(exc_or_result, dict) and exc_or_result.get("exit_code") not in (
        None,
        0,
    ):
        return "tests_red"
    if getattr(exc_or_result, "status", None) == "error":
        if "input_too_large" in getattr(exc_or_result, "text", ""):
            return "provider_input_too_large"
        return "swe_run_error"
    if kind == "infra":
        return "infra_error"
    return "spec_error"
