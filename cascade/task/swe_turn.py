"""SWE role turn against the active task worktree (feat_009 / task_047)."""

from __future__ import annotations

import asyncio
from contextlib import suppress
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, replace
from pathlib import Path
from cascade.agent import CursorAgentError, RoleResult, RoleTurn, run_role
from cascade.agent.errors import ProviderBudgetRefusedError, TurnCancelledForDrain
from cascade.task.swe_mcp import build_swe_custom_tools, build_swe_mcp_servers
from cascade.task.git_tools import (
    _assert_commit_paths_allowed,
    _changed_paths,
    is_deliverable_path,
    swe_commit,
)
from cascade.task.guard import TaskToolDenied
from cascade.task.worktree import TaskRun, get_task_run

RunRoleFn = Callable[[RoleTurn], Awaitable[RoleResult]]
OnAdmitted = Callable[[], None]


def augment_swe_prompt_with_skill_paths(
    task_id: str,
    prompt: str,
    *,
    root: Path,
) -> str:
    """Prepend ``skill_playbooks`` path list and bodies (same block as planning turns)."""

    from cascade.agent.graph_turn import prepend_role_skills
    from cascade.task.checkpoint import thread_config
    from cascade.task.graph import ensure_task_graph

    repo = Path(root).resolve()
    graph = ensure_task_graph(task_id, root=repo)
    values = graph.get_state(thread_config(task_id)).values or {}
    playbooks = values.get("skill_playbooks") or []
    if not playbooks:
        return prompt
    return prepend_role_skills(prompt, playbooks)


def augment_swe_prompt_with_work_context(task_id: str, prompt: str, *, root: Path) -> str:
    """Put the scoped Task and pinned Feature plans directly in the SWE prompt."""

    from cascade.task.io_tools import task_read_doc

    task = task_read_doc(task_id, task_id=task_id, root=root)
    sections = [
        "Execute the Task below now. Address the latest TaskChangesRequested feedback, "
        "if still applicable to the current plan. Read the whole assignment. A missing heading, "
        "placeholder or absent criterion ID alone does not prevent delivery. Ask the Feature "
        "team to clarify genuine ambiguity. Use swe_commit for revisions so they amend your single implementation "
        "commit. Implement the change in the worktree, run "
        "focused checks while editing, and leave a deliverable commit. Test the behavior "
        "required, including important failure modes. Let other correct implementations pass. "
        "Prefer controlled inputs and observable outcomes over sleeps and incidental details. "
        "Reserve wider checks for supervised validation. Omit cmd when configured or automatic "
        "checks cover the change. Otherwise select affected pytest cases, including indirect "
        "callers. Keep required suites intact. Reuse earlier findings to target the correction. "
        "Preserve and explain "
        "any failures, including baseline failures. Commit the completed implementation "
        "with swe_commit, then call swe_run_tests on the clean committed tree as your final "
        "validation step. A green result must include final_validation before you finish. "
        "Any subsequent edit, commit or merge invalidates that evidence: rerun the tool. "
        "You MUST call Cascade's "
        "swe_run_tests tool before finishing; tests run "
        "only through a native shell do not satisfy the supervised merge gate. Do not "
        "merely summarize the plan or report completion. In the final handoff, concisely "
        "state the tested change, validation outcome, and any relevant limitations so the "
        "Architect can review the delivered commit.",
        f"--- Task plan: {task.meta.id} ({task.meta.title}) ---\n{task.body}",
    ]
    if task.meta.parent:
        parent = task_read_doc(task.meta.parent, task_id=task_id, root=root)
        sections.append(
            f"--- Pinned Feature plan: {parent.meta.id} ({parent.meta.title}) ---\n{parent.body}"
        )
    from cascade.board.context import get_project_context
    from cascade.workspace.architecture_context import planning_context_prompt
    from cascade.workspace.types import ProjectContext

    project = get_project_context() or ProjectContext.colocated(root)
    sections.append(planning_context_prompt(project, task_id))
    sections.append(f"--- Lifecycle input ---\n{prompt}")
    return "\n\n".join(sections)

def default_swe_commit_message(task_id: str) -> str:
    """Deterministic commit message when the agent did not commit during the run."""

    return f"task/{task_id}: swe turn"


@dataclass(frozen=True)
class SweTurnResult:
    """Outcome of one SWE adapter turn (commit optional, failure flags for graph wiring)."""

    role_result: RoleResult | None = None
    commit_sha: str | None = None
    failed_closed: bool = False
    may_retry: bool = False
    failure_reason: str | None = None


def resolve_swe_task_run(task_id: str, *, root: Path | None = None) -> TaskRun:
    """Return the active task run or raise if no worktree is registered."""

    run = get_task_run(task_id)
    if run is None and root is not None:
        from cascade.task.worktree import attach_active_task_run
        run = attach_active_task_run(task_id, root=root)
    if run is None:
        raise RuntimeError(f"no active task run for {task_id!r}")
    return run


def build_swe_role_turn(
    task_id: str,
    *,
    provider: str,
    model_id: str,
    prompt: str,
    root: Path,
    reasoning_level: str | None = None,
    flex_mode: bool | None = None,
) -> RoleTurn:
    """Assemble a ``RoleTurn`` with cwd set to the task worktree."""

    run = resolve_swe_task_run(task_id, root=root)
    from cascade.watchdog.config import provider_permission_mode

    permission_mode = provider_permission_mode(root, provider)  # type: ignore[arg-type]
    is_cursor = provider == "cursor"
    return RoleTurn(
        role="swe",
        provider=provider,  # type: ignore[arg-type]
        model_id=model_id,
        prompt=prompt,
        cwd=run.worktree.resolve(),
        tools=[] if is_cursor else build_swe_mcp_servers(task_id, root=root),
        custom_tools=(build_swe_custom_tools(task_id, root=root) if is_cursor else None),
        reasoning_level=reasoning_level,
        flex_mode=flex_mode,
        permission_mode=permission_mode,
    )


def worktree_diff_committable(
    task_id: str,
    task_run: TaskRun,
    *,
    root: Path,
) -> bool:
    """Return whether the current worktree diff may be committed on ``task/{id}``."""

    repo = Path(root).resolve()
    wt = task_run.worktree.resolve()
    if not _changed_paths(wt):
        return True
    try:
        _assert_commit_paths_allowed(task_id, wt, board_root=repo)
    except TaskToolDenied:
        return False
    return True


def _mandatory_child_turn(task_id: str, *, root: Path):
    """A reserved mandatory-check repair child spends its parent's allowance."""
    from cascade.agent.types import IncidentProviderTurn
    from cascade.board.store import read_doc
    from cascade.feature.repair import feature_repair_actions
    from cascade.task.execution import execution_view
    from cascade.review import review_record_for_feature
    from cascade.periodic_checks import current_failure_matches

    parent = read_doc(task_id, root=root).meta.parent
    repairs = feature_repair_actions(parent, root=root) if parent else []
    repair = next((row for row in repairs if row.get("reserved_task_id") == task_id
                   and (row.get("request_evidence") or {}).get("check_request")), None)
    if repair is None:
        return None
    if (repair.get("phase") not in {"parent_enabled", "delivery_pending"}
        or repair.get("generation") != max(row.get("generation", 0) for row in repairs)):
        raise ProviderBudgetRefusedError("owner_decision", "repair_generation_not_actionable")
    request = (repair.get("request_evidence") or {}).get("check_request")
    if not isinstance(request, dict):
        return None
    budget, claim = repair.get("incident_budget_id"), repair.get("claim_id")
    record = review_record_for_feature(parent, root=root) or {}
    if not budget or not claim or not current_failure_matches(record.get("periodic_check"), request["dedup_key"]):
        raise ProviderBudgetRefusedError("owner_decision", "refresh_current_mandatory_check")
    execution = execution_view(task_id, root=root) or {}
    operation = f"mandatory-repair:{repair['action_id']}:{task_id}:{execution.get('attempt', 1)}:{execution.get('validation_failures', 0)}"
    # A reviewed revision is new work even when the prior validation passed.
    # Replaying that same decision must still hit the original receipt.
    review = execution.get("task_review") or {}
    if review.get("decision") in {
        "request_changes", "focused_revision", "replan", "wait_for_correction",
    } and review.get("review_id"):
        operation += f":review:{review['review_id']}"
    return IncidentProviderTurn(budget, claim, operation, root)


async def run_swe_turn(
    task_id: str,
    *,
    provider: str,
    model_id: str,
    prompt: str,
    root: Path,
    reasoning_level: str | None = None,
    flex_mode: bool | None = None,
    flex_waiver_id: str | None = None,
    flex_waiver_receipt_id: str | None = None,
    commit_message: str | None = None,
    run_role_fn: RunRoleFn | None = None,
    on_admitted: OnAdmitted | None = None,
) -> SweTurnResult:
    """Run one SWE Cursor turn in the task worktree; gate paths and commit when allowed."""

    from cascade.task.execution import mark_repair_blocked
    from cascade.task.wiring import clear_swe_turn_success, route_swe_turn_failure

    repo = Path(root).resolve()
    run = resolve_swe_task_run(task_id, root=root)
    from cascade.task.action_recovery import acknowledge_team_recovery
    acknowledge_team_recovery(task_id, root=repo)
    # An injected runner is a local test seam, not a provider process.  Keep
    # unit tests deterministic; all production turns use ``run_role`` and
    # therefore pass through the fresh check immediately before invocation.
    if run_role_fn is None:
        from cascade.agent.execution_preflight import ProviderSelection, recheck_provider_capability

        preflight = recheck_provider_capability(
            task_id,
            tier="task",
            selections=(
                ProviderSelection(
                    role="swe",
                    provider=provider,
                    model_id=model_id,
                    reasoning_level=reasoning_level,
                    flex_mode=flex_mode,
                    flex_waiver_id=flex_waiver_id,
                    flex_waiver_receipt_id=flex_waiver_receipt_id,
                ),
            ),
            root=repo,
        )
        if not preflight.supported:
            reason = next(
                (
                    check.result.reason
                    for check in preflight.checks
                    if not check.result.supported
                ),
                "provider_unavailable",
            )
            return SweTurnResult(
                failed_closed=preflight.classification == "deterministic",
                may_retry=preflight.classification == "transient",
                failure_reason=f"provider_blocked:{reason}",
            )
    if on_admitted is not None:
        on_admitted()
    full_prompt = augment_swe_prompt_with_work_context(task_id, prompt, root=repo)
    full_prompt = augment_swe_prompt_with_skill_paths(task_id, full_prompt, root=repo)
    turn = build_swe_role_turn(
        task_id,
        provider=provider,
        model_id=model_id,
        prompt=full_prompt,
        root=repo,
        reasoning_level=reasoning_level,
        flex_mode=flex_mode,
    )
    if run_role_fn is None:
        try:
            incident_turn = _mandatory_child_turn(task_id, root=repo)
        except ProviderBudgetRefusedError as exc:
            mark_repair_blocked(task_id, exc.reason, root=repo)
            return SweTurnResult(failed_closed=True, failure_reason=exc.reason)
        if incident_turn is not None:
            turn = replace(turn, incident_turn=incident_turn)
    invoke = run_role_fn or run_role

    from cascade.task.execution import heartbeat

    async def keep_lease_alive() -> None:
        while True:
            await asyncio.sleep(15)
            heartbeat(task_id, root=repo, activity=activity)

    lease_heartbeat = asyncio.create_task(keep_lease_alive())
    from cascade.workspace.in_flight_turn_watchdog import swe_task_turn_context

    try:
        with swe_task_turn_context(
            task_id,
            provider=provider,
            model_id=model_id,
            root=repo,
            reasoning_level=reasoning_level,
            flex_mode=flex_mode,
        ) as activity:
            role_result = await invoke(turn)
    except TurnCancelledForDrain:
        raise
    except ProviderBudgetRefusedError as exc:
        mark_repair_blocked(task_id, exc.reason, root=repo)
        return SweTurnResult(failed_closed=True, failure_reason=exc.reason)
    except CursorAgentError as exc:
        may_retry = route_swe_turn_failure(task_id, exc, root=repo)
        return SweTurnResult(
            failed_closed=not may_retry,
            may_retry=may_retry,
            failure_reason=str(exc.message),
        )
    finally:
        lease_heartbeat.cancel()
        with suppress(asyncio.CancelledError):
            await lease_heartbeat
        heartbeat(task_id, root=repo)

    if role_result.status == "error":
        route_swe_turn_failure(task_id, role_result, root=repo)
        return SweTurnResult(
            role_result=role_result,
            failed_closed=True,
            failure_reason="swe_run_error",
        )

    wt = run.worktree.resolve()
    if _changed_paths(wt) and not worktree_diff_committable(task_id, run, root=repo):
        from cascade.task.failure import fail_task

        fail_task(task_id, "forbidden_commit_paths", root=repo)
        clear_swe_turn_success(task_id)
        return SweTurnResult(
            role_result=role_result,
            failed_closed=True,
            failure_reason="forbidden_commit_paths",
        )

    commit_sha: str | None = None
    if _changed_paths(wt):
        message = (commit_message or default_swe_commit_message(task_id)).strip()
        if message:
            commit_sha = swe_commit(
                message,
                task_id=task_id,
                task_run=run,
                root=repo,
            )

    clear_swe_turn_success(task_id)
    return SweTurnResult(role_result=role_result, commit_sha=commit_sha)


def has_deliverable_commit(run: TaskRun) -> bool:
    """Require a Task to change something beyond board lifecycle artifacts."""

    import subprocess

    result = subprocess.run(
        ["git", "diff", "--name-only", f"{run.base_sha}..HEAD"],
        cwd=run.worktree,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    if result.returncode != 0:
        return False
    return any(is_deliverable_path(path) for path in result.stdout.splitlines())


def run_swe_turn_sync(
    task_id: str,
    *,
    provider: str,
    model_id: str,
    prompt: str,
    root: Path,
    reasoning_level: str | None = None,
    commit_message: str | None = None,
    run_role_fn: RunRoleFn | None = None,
) -> SweTurnResult:
    """Synchronous wrapper for graph nodes and tests."""

    import asyncio

    return asyncio.run(
        run_swe_turn(
            task_id,
            provider=provider,
            model_id=model_id,
            prompt=prompt,
            root=root,
            reasoning_level=reasoning_level,
            commit_message=commit_message,
            run_role_fn=run_role_fn,
        )
    )
