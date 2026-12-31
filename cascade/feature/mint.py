"""Feature Team tools: mint backlog tasks."""

from __future__ import annotations

import hashlib
import json
from datetime import date, datetime, timezone
from pathlib import Path

from cascade.board.errors import NotFound, SchemaError
from cascade.board.id_reservations import release_work_id
from cascade.board.paths import slugify
from cascade.board.parse import render_doc
from cascade.board.store import allocate_id, list_board, read_doc, write_doc
from cascade.board.types import WorkDoc, WorkId, WorkMeta
from cascade.feature.checkout import feature_checkout_root
from cascade.feature.guard import FeatureToolDenied, tool_guard
from cascade.feature.registry import register_feature_tool
from cascade.feature.scoped_docs import feature_read_doc, feature_write_doc
from cascade.planning_action_dependencies import require_action_dependencies
from cascade.watchdog import append_event, read_events
from cascade.watchdog.types import Event
from cascade.workspace.integration_worktree import merged_board, merged_board_snapshot


def mint_task(
    title: str,
    depends_on: list[str] | None = None,
    skills: list[str] | None = None,
    body_stub: str = "",
    repair_request_id: str | None = None,
    repair_verifier: bool = False,
    *,
    feature_id: str,
    root: Path,
    body: str | None = None,
) -> WorkId:
    """Create a backlog Task with Feature-authored Markdown.

    body_stub remains a compatible spelling for older planning clients.

    For an admitted open-review repair, repair_verifier reserves a separate
    skills-assigned verification Task dependent on the delivered repair Task.
    """

    if type(repair_verifier) is not bool or (repair_request_id is not None and not isinstance(repair_request_id, str)):
        raise FeatureToolDenied("invalid repair assignment arguments")
    trunk = Path(root).resolve()
    from cascade.task.lifecycle_lock import task_lifecycle_lock

    with task_lifecycle_lock(root=trunk):
        _require_feature(feature_id, trunk)
        evidence = require_action_dependencies(feature_id, root=trunk)
        assert evidence.board is not None
        with merged_board_snapshot(trunk, evidence.board):
            return _mint_task(
                title,
                depends_on=depends_on,
                skills=skills,
                body_stub=body if body is not None else body_stub,
                repair_request_id=repair_request_id,
                repair_verifier=repair_verifier,
                feature_id=feature_id,
                root=trunk,
            )


def _mint_task(
    title: str,
    depends_on: list[str] | None = None,
    skills: list[str] | None = None,
    body_stub: str = "",
    repair_request_id: str | None = None,
    repair_verifier: bool = False,
    *,
    feature_id: str,
    root: Path,
    replacing: WorkDoc | None = None,
) -> WorkId:
    trunk = Path(root).resolve()
    checkout = feature_checkout_root(feature_id, trunk=trunk)
    feature = _require_feature(feature_id, trunk)
    _refuse_blocked_feature(feature)
    repair_action = _mint_repair_action(
        feature, repair_request_id=repair_request_id, root=trunk
    )
    from cascade.comments.gate import refusal_if_blocked

    if blocked := refusal_if_blocked(feature_id, root=trunk):
        raise FeatureToolDenied(blocked)
    from cascade.scoped_change_holds import (
        ScopedChangeHoldError,
        require_no_scoped_change_hold,
    )

    try:
        require_no_scoped_change_hold(feature_id, "mint", root=trunk)
    except ScopedChangeHoldError as exc:
        raise FeatureToolDenied(str(exc)) from exc

    deps = list(depends_on or [])
    from cascade.watchdog.role_skills import planning_skill_root

    skill_paths = (
        _validate_skills(list(skills), planning_skill_root(trunk, feature_id))
        if skills else []
    )

    board = list_board(checkout)
    for dep_id in deps:
        if dep_id not in board.by_id:
            raise FeatureToolDenied(f"depends_on {dep_id} is not on the board")
        dep = board.by_id[dep_id]
        if dep.tier != "task":
            raise FeatureToolDenied(f"depends_on {dep_id} must be a task")
        if dep.parent != feature_id:
            raise FeatureToolDenied(f"depends_on {dep_id} is not owned by {feature_id}")

    if repair_verifier:
        primary_id = repair_action.get("reserved_task_id") if repair_action else None
        primary = board.by_id.get(primary_id)
        if (
            not repair_action
            or repair_action.get("repair_route") != "open_review"
            or not repair_action.get("final_validation")
            or primary_id not in deps
            or primary is None
            or primary.status != "completed"
            or primary.path.parent.name != "3_completed"
            or not skill_paths
        ):
            raise FeatureToolDenied(
                "repair verifier requires an admitted open review, its validated "
                "completed repair Task as a dependency, and assigned skills"
            )
        events, _ = read_events(feature_id, 0, root=trunk)
        if not any(
            event.type == "TaskMerged" and event.payload.get("task_id") == primary_id
            for event in events
        ):
            raise FeatureToolDenied("repair verifier requires the original Task merge receipt")
        from cascade.feature.repair import repair_verifier_candidate

        if not repair_verifier_candidate(repair_action, root=trunk):
            raise FeatureToolDenied("repair verifier requires the exact delivered implementation candidate")

    reservation = "reserved_verifier" if repair_verifier else "reserved"
    today = date.today()
    parent_rev = feature.sha
    from cascade.board.store import read_doc as read_board_doc
    from cascade.work_backend import task_backend_from_feature

    epic_doc = None
    if feature.meta.parent:
        try:
            epic_doc = read_board_doc(feature.meta.parent, root=trunk)
        except NotFound:
            epic_doc = None
    provider, models, reasoning = task_backend_from_feature(
        feature.meta,
        epic=epic_doc.meta if epic_doc is not None else None,
    )
    request_digest = hashlib.sha256(
        json.dumps(
            {
                "title": title,
                "depends_on": deps,
                "skills": [path.as_posix() for path in skill_paths],
                "body_stub": body_stub,
            },
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
    ).hexdigest()
    reserved_id = (
        str(repair_action.get(f"{reservation}_task_id") or "") if repair_action else ""
    )
    if replacing and reserved_id == replacing.meta.id:
        reserved_id = ""
    task_id: WorkId | None = reserved_id or None
    doc: WorkDoc | None = None
    attempts = 1 if reserved_id else 8
    for _attempt in range(attempts):
        candidate = task_id or allocate_id(
            "task", merged_board(trunk), parent_id=feature_id
        )
        path = (
            checkout
            / "docs"
            / "tasks"
            / "1_backlog"
            / f"{candidate}_{slugify(title)}.md"
        )
        if not tool_guard(path, "write", feature_id=feature_id, root=trunk):
            release_work_id(candidate)
            raise FeatureToolDenied(f"write denied for {path}")

        existing = list_board(checkout).by_id.get(candidate)
        if existing is not None:
            if existing.tier != "task" or existing.parent != feature_id:
                raise FeatureToolDenied(
                    f"reserved repair child {candidate} is conflicting"
                )
            doc = read_doc(candidate, root=checkout)
            digest = hashlib.sha256(render_doc(doc).encode("utf-8")).hexdigest()
            if (
                repair_action is None
                or digest != repair_action.get(f"{reservation}_task_spec_digest")
                or request_digest != repair_action.get(f"{reservation}_mint_request_digest")
            ):
                raise FeatureToolDenied("reserved repair child specification changed")
            task_id = candidate
            break

        doc = WorkDoc(
            meta=WorkMeta(
                id=candidate,
                title=title,
                tier="task",
                status="backlog",
                parent=feature_id,
                children=[],
                depends_on=deps,
                owners=["swe"],
                skills=skill_paths,
                parent_rev=parent_rev,
                created=today,
                updated=today,
                path=path,
                provider=provider,  # type: ignore[arg-type]
                models=models,
                reasoning=reasoning,
                flex_mode=(
                    feature.meta.flex_mode
                    if feature.meta.flex_mode is not None
                    else epic_doc.meta.flex_mode
                    if epic_doc is not None
                    else None
                ),
                accepted_selection=(
                    dict(feature.meta.accepted_selection)
                    if feature.meta.accepted_selection is not None
                    else dict(epic_doc.meta.accepted_selection)
                    if epic_doc is not None
                    and epic_doc.meta.accepted_selection is not None
                    else None
                ),
            ),
            body=_task_body(
                title=title,
                feature_id=feature_id,
                depends_on=deps,
                skills=skill_paths,
                body_stub=body_stub,
            ),
            sha=None,
        )
        if replacing:
            doc.body = (
                replacing.body.rstrip() + f"\n\n## Feature feedback on {replacing.meta.id}\n\n"
                + body_stub.strip() + "\n"
            )
        spec_digest = hashlib.sha256(render_doc(doc).encode("utf-8")).hexdigest()
        if repair_action is not None:
            from cascade.feature.repair import FeatureRepairError, reserve_repair_child

            try:
                repair_action = reserve_repair_child(
                    str(repair_action["action_id"]),
                    task_id=candidate,
                    spec_digest=spec_digest,
                    request_digest=request_digest,
                    verifier=repair_verifier,
                    replacing=replacing.meta.id if replacing else None,
                    root=trunk,
                )
            except FeatureRepairError as exc:
                if not reserved_id:
                    release_work_id(candidate)
                raise FeatureToolDenied(str(exc)) from exc
        try:
            write_doc(doc, root=checkout)
            task_id = candidate
            break
        except SchemaError as exc:
            if repair_action is not None:
                raise
            release_work_id(candidate)
            if "id collision" not in str(exc):
                raise
    if task_id is None:
        raise SchemaError("failed to allocate task id after persistence retries")
    assert doc is not None

    from cascade.provider_recovery_waiver import stamp_minted_descendant_waivers
    from cascade.watchdog.model_resolve import resolve_effective_selections

    stamp_minted_descendant_waivers(
        resolve_effective_selections(feature, root=trunk),
        resolve_effective_selections(doc, root=trunk),
        role_mapping={"swe": "swe"},
        root=trunk,
    )

    feature = feature_read_doc(feature_id, feature_id=feature_id, root=trunk)
    if task_id not in feature.meta.children:
        feature.meta.children.append(task_id)
    feature.meta.updated = today
    feature.body = _append_task_breakdown(feature.body, task_id)
    feature_write_doc(feature, feature_id=feature_id, root=trunk)

    if repair_action is not None:
        from cascade.feature.repair import mark_repair_child_persisted

        mark_repair_child_persisted(
            str(repair_action["action_id"]), verifier=repair_verifier, root=trunk
        )

    events, _ = read_events(feature_id, 0, root=trunk)
    if not any(
        event.type == "TasksMinted" and task_id in event.payload.get("task_ids", [])
        for event in events
    ):
        append_event(
            feature_id,
            Event(
                type="TasksMinted",
                ts=datetime.now(timezone.utc),
                payload={"feature_id": feature_id, "task_ids": [task_id]},
                dest=feature_id,
            ),
            root=trunk,
        )
    return task_id


def _require_feature(feature_id: str, root: Path) -> WorkDoc:
    try:
        checkout = feature_checkout_root(feature_id, trunk=root)
        feature = read_doc(feature_id, root=checkout)
    except NotFound:
        raise FeatureToolDenied(f"unknown work id {feature_id}") from None
    if feature.meta.tier != "feature":
        raise FeatureToolDenied(f"{feature_id} is not a feature")
    if not tool_guard(feature.meta.path, "read", feature_id=feature_id, root=root):
        raise FeatureToolDenied(f"read denied for feature {feature_id}")
    return feature


def _refuse_blocked_feature(feature: WorkDoc) -> None:
    if feature.meta.status == "blocked":
        raise FeatureToolDenied(
            f"mint_task refused: feature {feature.meta.id} is blocked awaiting amendment resolution"
        )


def _mint_repair_action(
    feature: WorkDoc, *, repair_request_id: str | None, root: Path
) -> dict[str, object] | None:
    """Require the admitted route when the active Feature is a repair generation."""

    marker_present = "<!-- cascade-feature-repair:" in feature.body
    if feature.meta.status != "active":
        raise FeatureToolDenied(
            f"mint_task refused: feature {feature.meta.id} is not active"
        )
    if not marker_present and repair_request_id is None:
        return None
    if repair_request_id is None:
        raise FeatureToolDenied(
            "mint_task refused: current repair generation requires repair_request_id"
        )
    from cascade.feature.repair import FeatureRepairError, repair_action_for_mint

    try:
        return repair_action_for_mint(feature.meta.id, repair_request_id, root=root)
    except FeatureRepairError as exc:
        raise FeatureToolDenied(str(exc)) from exc


def _validate_skills(skills: list[str], root: Path) -> list[Path]:
    repo = root.resolve()
    validated: list[Path] = []
    for skill in skills:
        path = Path(skill)
        if path.is_absolute() or any(part == ".." for part in path.parts):
            raise FeatureToolDenied(f"skill path is not inside the repo: {skill}")
        if not path.parts or any(part in {"", "."} for part in path.parts):
            raise FeatureToolDenied(f"skill path is not inside the repo: {skill}")
        resolved = (repo / path).resolve()
        try:
            inside = resolved.is_relative_to(repo)
        except AttributeError:
            inside = str(resolved).startswith(str(repo))
        if not inside:
            raise FeatureToolDenied(f"skill path is not inside the repo: {skill}")
        if path not in validated:
            validated.append(path)
    return validated


def _task_body(
    *,
    title: str,
    feature_id: str,
    depends_on: list[str],
    skills: list[Path],
    body_stub: str,
) -> str:
    sections = [
        f"# {title}",
        f"## Parent Feature\n\n[{feature_id}](../../features/2_active/{feature_id}.md)",
        _depends_on_section(depends_on),
        body_stub.strip(),
        _skills_section(skills),
    ]
    return "\n\n".join(filter(None, sections)) + "\n"


def _depends_on_section(depends_on: list[str]) -> str:
    lines = ["## Depends on", ""]
    if not depends_on:
        lines.append("None.")
    else:
        for dep_id in depends_on:
            lines.append(f"- {dep_id}")
    return "\n".join(lines)


def _skills_section(skills: list[Path]) -> str:
    lines = ["## Skills", ""]
    if not skills:
        lines.append("_(none)_")
    else:
        for skill in skills:
            lines.append(f"- {skill.as_posix()}")
    return "\n".join(lines)


def _append_task_breakdown(body: str, task_id: str) -> str:
    bullet = f"- {task_id}"
    if any(line.strip() == bullet for line in body.splitlines()):
        return body
    marker = "## Task breakdown"
    idx = body.find(marker)
    if idx < 0:
        return body.rstrip() + f"\n\n{marker}\n\n{bullet}\n"
    line_end = body.find("\n", idx)
    if line_end < 0:
        return body + f"\n{bullet}\n"
    return body[: line_end + 1] + bullet + "\n" + body[line_end + 1 :]


register_feature_tool("mint_task", mint_task)
