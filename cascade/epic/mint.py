"""Epic Team tools: mint backlog features and list child features."""

from __future__ import annotations

from datetime import date, datetime, timezone
from pathlib import Path

from cascade.board.errors import NotFound, SchemaError
from cascade.board.id_reservations import release_work_id
from cascade.board.paths import slugify
from cascade.board.store import allocate_id
from cascade.board.types import WorkDoc, WorkMeta
from cascade.epic.checkout import epic_checkout_root
from cascade.epic.guard import EpicToolDenied
from cascade.epic.registry import register_epic_tool
from cascade.epic.scoped_docs import epic_read_doc, epic_write_doc
from cascade.feature_attention import (
    AttentionTransaction,
    feature_attention_transaction,
)
from cascade.planning_action_dependencies import require_action_dependencies
from cascade.watchdog import append_event
from cascade.watchdog.types import Event
from cascade.workspace.integration_worktree import merged_board, merged_board_snapshot


def mint_feature(
    title: str,
    depends_on: list[str] | None = None,
    body_stub: str = "",
    *,
    epic_id: str,
    root: Path,
) -> str:
    """Create a backlog feature under this epic; does not dispatch or move columns."""

    repo = Path(root).resolve()
    from cascade.task.lifecycle_lock import task_lifecycle_lock

    with task_lifecycle_lock(root=repo):
        _require_epic(epic_id, repo)
        from cascade.scoped_change_holds import (
            ScopedChangeHoldError,
            require_no_scoped_change_hold,
        )

        try:
            require_no_scoped_change_hold(epic_id, "mint", root=repo)
        except ScopedChangeHoldError as exc:
            raise EpicToolDenied(str(exc)) from exc
        evidence = require_action_dependencies(epic_id, root=repo)
        from cascade.epic.dependency_evidence import compute_dependency_readiness

        dependency_readiness = compute_dependency_readiness(epic_id, root=repo)
        if not dependency_readiness.ready:
            details = ", ".join(
                f"{row.reason}:{row.dependency_id or 'manifest'}"
                for row in dependency_readiness.blockers
            )
            raise EpicToolDenied(f"dependencies_not_ready ({details})")
        assert evidence.board is not None
        with merged_board_snapshot(repo, evidence.board):
            with feature_attention_transaction(repo) as attention:
                return _mint_feature(
                    title,
                    depends_on=depends_on,
                    body_stub=body_stub,
                    epic_id=epic_id,
                    root=repo,
                    attention=attention,
                )


def _mint_feature(
    title: str,
    depends_on: list[str] | None = None,
    body_stub: str = "",
    *,
    epic_id: str,
    root: Path,
    attention: AttentionTransaction | None = None,
) -> str:
    repo = Path(root).resolve()
    deps = list(depends_on or [])
    board = merged_board(repo)
    for dep_id in deps:
        if dep_id not in board.by_id:
            raise EpicToolDenied(f"depends_on {dep_id} is not on the board")
        if board.by_id[dep_id].tier != "feature":
            raise EpicToolDenied(f"depends_on {dep_id} must be a feature")

    board = merged_board(repo)
    existing_id = _existing_child_feature_id(board, epic_id=epic_id, title=title)
    if existing_id is not None:
        return existing_id

    epic_doc = epic_read_doc(epic_id, epic_id=epic_id, root=repo)
    from cascade.work_backend import feature_backend_from_epic

    provider, models, model, reasoning = feature_backend_from_epic(epic_doc.meta)
    today = date.today()
    checkout = epic_checkout_root(epic_id, trunk=repo)

    feature_id: str | None = None
    for _attempt in range(8):
        board = merged_board(repo)
        candidate = allocate_id("feature", board, parent_id=epic_id)
        path = (
            checkout
            / "docs"
            / "features"
            / "1_backlog"
            / f"{candidate}_{slugify(title)}.md"
        )

        doc = WorkDoc(
            meta=WorkMeta(
                id=candidate,
                title=title,
                tier="feature",
                status="backlog",
                parent=epic_id,
                children=[],
                depends_on=deps,
                owners=["feature_lead", "feature_architect"],
                skills=[],
                parent_rev=None,
                created=today,
                updated=today,
                path=path,
                model=model,
                models=models,
                provider=provider,
                reasoning=reasoning,
                flex_mode=epic_doc.meta.flex_mode,
                accepted_selection=(
                    dict(epic_doc.meta.accepted_selection)
                    if epic_doc.meta.accepted_selection is not None
                    else None
                ),
            ),
            body=_feature_body(title=title, epic_id=epic_id, body_stub=body_stub),
            sha=None,
        )
        try:
            epic_write_doc(doc, epic_id=epic_id, root=repo)
            feature_id = candidate
            break
        except EpicToolDenied:
            release_work_id(candidate)
            raise
        except SchemaError as exc:
            release_work_id(candidate)
            if "id collision" not in str(exc):
                raise
    if feature_id is None:
        raise SchemaError("failed to allocate feature id after persistence retries")

    from cascade.provider_recovery_waiver import stamp_minted_descendant_waivers
    from cascade.watchdog.model_resolve import resolve_effective_selections

    stamp_minted_descendant_waivers(
        resolve_effective_selections(epic_doc, root=repo),
        resolve_effective_selections(doc, root=repo),
        role_mapping={
            "epic_manager": "feature_lead",
            "epic_architect": "feature_architect",
            "swe": "swe",
        },
        root=repo,
    )

    epic = epic_read_doc(epic_id, epic_id=epic_id, root=repo)
    if feature_id not in epic.meta.children:
        epic.meta.children.append(feature_id)
    epic.meta.updated = today
    epic.body = _append_feature_breakdown(epic.body, feature_id)
    epic_write_doc(epic, epic_id=epic_id, root=repo)

    if attention is not None:
        attention.record_feature_minted(feature_id, epic_id)

    append_event(
        epic_id,
        Event(
            type="FeatureMinted",
            ts=datetime.now(timezone.utc),
            payload={"feature_id": feature_id, "epic_id": epic_id},
            dest=epic_id,
        ),
        root=repo,
    )
    return feature_id


def list_children(*, epic_id: str, root: Path) -> list[WorkMeta]:
    """Return feature-tier children of this epic in epic.children order."""

    repo = Path(root).resolve()
    epic = _require_epic(epic_id, repo)
    board = merged_board(repo)
    result: list[WorkMeta] = []
    for child_id in epic.meta.children:
        meta = board.by_id.get(child_id)
        if meta is None or meta.tier != "feature":
            continue
        result.append(meta)
    return result


def _existing_child_feature_id(board, *, epic_id: str, title: str) -> str | None:
    """Replay-safe lookup: same title under the same epic returns the existing id."""

    normalized = title.strip()
    for meta in board.by_id.values():
        if (
            meta.tier == "feature"
            and meta.parent == epic_id
            and meta.title == normalized
        ):
            return meta.id
    return None


def _require_epic(epic_id: str, root: Path) -> WorkDoc:
    try:
        epic = epic_read_doc(epic_id, epic_id=epic_id, root=root)
    except NotFound:
        raise EpicToolDenied(f"unknown work id {epic_id}") from None
    if epic.meta.tier != "epic":
        raise EpicToolDenied(f"{epic_id} is not an epic")
    return epic


def _feature_body(*, title: str, epic_id: str, body_stub: str) -> str:
    scope = body_stub.strip() if body_stub else "TBD."
    return f"""\
# {title}

## Parent Epic

{epic_id}

## Scope

{scope}

## Data structures

TBD.

## API contracts

TBD.

## Logic flow

```mermaid
flowchart TD
  A[Start] --> B[End]
```

## Architecture and verification plan

### Diagram impact inventory

_(Feature Architect records affected views, design owners and verification here.)_

## Task breakdown

_(empty — Feature Team mints tasks after dispatch)_

## Risks & upward questions

None.

## Decision log

None yet.
"""


def _append_feature_breakdown(body: str, feature_id: str) -> str:
    bullet = f"- {feature_id}"
    if any(line.strip() == bullet for line in body.splitlines()):
        return body
    marker = "## Feature breakdown"
    idx = body.find(marker)
    if idx < 0:
        return body.rstrip() + f"\n\n{marker}\n\n{bullet}\n"
    line_end = body.find("\n", idx)
    if line_end < 0:
        return body + f"\n{bullet}\n"
    return body[: line_end + 1] + bullet + "\n" + body[line_end + 1 :]


register_epic_tool("mint_feature", mint_feature)
register_epic_tool("list_children", list_children)
