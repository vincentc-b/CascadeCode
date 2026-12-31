"""Epic tool registry (implementations registered by later tasks)."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from cascade.board.supersession import SupersessionOutcome

_tools: dict[str, Callable[..., object]] = {}


def register_epic_tool(name: str, fn: Callable[..., object]) -> None:
    _tools[name] = fn


def register_default_epic_tool(name: str, fn: Callable[..., object]) -> None:
    """Restore missing defaults without replacing already registered handlers."""
    _tools.setdefault(name, fn)


def epic_tools() -> dict[str, Callable[..., object]]:
    return dict(_tools)


def clear_epic_tools() -> None:
    _tools.clear()



def supersede_feature(
    child_id: str,
    parent_revision: str,
    reason: str,
    *,
    action_id: str | None = None,
    decision_ref: str | None = None,
    epic_id: str,
    root: Path,
    replacement_id: str | None = None,
    replacement_revision: str | None = None,
    accepted_delivery: str | None = None,
) -> SupersessionOutcome:
    """Apply the invoking Epic team's accepted direct-child decision."""
    from cascade.board.supersession import admit_child_supersession

    return admit_child_supersession(
        child_id, parent_revision, reason, parent_id=epic_id, parent_tier="epic", root=root,
        action_id=action_id, decision_ref=decision_ref, replacement_id=replacement_id,
        replacement_revision=replacement_revision, accepted_delivery=accepted_delivery,
    )
