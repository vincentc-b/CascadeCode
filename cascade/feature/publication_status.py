"""One current publication error per Feature, shared by the supervisor and board."""

from datetime import datetime, timezone
import json
from pathlib import Path

from cascade.board.errors import GitError
from cascade.board.gitutil import head_sha
from cascade.board.store import _atomic_write_text
from cascade.board_changes import board_changed
from cascade.watchdog.events import append_event
from cascade.watchdog.types import Event


def _path(root: Path, feature_id: str) -> Path:
    return root / ".cascade" / "publication-failures" / (feature_id + ".json")


def publication_failure(root: Path, feature_id: str) -> dict | None:
    try:
        value = json.loads(_path(root, feature_id).read_text())
        if (isinstance(value, dict) and isinstance(value.get("reason"), str)
                and isinstance(value.get("attempted_at"), str)
                and isinstance(value.get("attempts"), int) and value["attempts"] > 0):
            return value
    except (OSError, ValueError):
        pass
    return None


def _reason(error: Exception) -> str:
    # Git/forge stderr may contain URLs, credentials or untrusted remote text.
    from cascade.feature.publication import StackPublicationRefusal

    if isinstance(error, StackPublicationRefusal):
        if error.reason.startswith("invalid_completed_task_receipt"):
            return "An accepted Task has no matching merge record. Verify the delivered commit and its base."
        return "The accepted Task history changed. Verify the original deliveries and merge records."
    message = str(error).lower()
    if "unpublished predecessor" in message:
        return "Unpublished predecessor edits overlap this Feature or include other files. Reconcile the branches before retrying."
    if "predecessor" in message or "refresh_stack" in message:
        return "Could not verify the predecessor PR. Check its published branch and merge status."
    if "dirty" in message or "clean" in message or "tracked changes" in message:
        return "The Feature checkout has unsaved changes. Finish or commit them before publication."
    if "diverged" in message or "stale info" in message or "rejected" in message:
        return "The remote Feature branch changed. Reconcile the new commits before retrying."
    if "merge request" in message or "forge" in message or "mr poll" in message:
        return "Could not confirm the PR with the forge. Check repository access and the review target."
    if "task" in message:
        return "Could not build one commit per accepted Task. Check the integrated Task history."
    return "Could not publish the Feature PR. Check the supervisor log for the Git or forge error."


def publish_for_team(feature_id: str, root: Path, checkout: Path):
    """Report the first failure once. Let a changed source retry immediately."""
    from cascade.review import ensure_feature_review

    previous = publication_failure(root, feature_id)
    source = head_sha(checkout)
    path = _path(root, feature_id)
    try:
        review = ensure_feature_review(feature_id, root=root)
    except (GitError, OSError) as error:
        now = datetime.now(timezone.utc)
        reason = _reason(error)
        repeated = previous and previous.get("source") == source and previous["reason"] == reason
        attempts = previous["attempts"] + 1 if repeated else 1
        failure = dict(source=source, reason=reason, attempted_at=now.isoformat(), attempts=attempts)
        _atomic_write_text(path, json.dumps(failure))
        board_changed()
        if not repeated:
            append_event(feature_id, Event(
                type="FeaturePublicationFailed", ts=now, dest=feature_id,
                payload={**failure, "feature_id": feature_id,
                         "instruction": "Check the publication error. Preserve accepted Tasks. "
                                        "Cascade retries automatically after a fix or a delay."},
            ), root=root)
        raise
    if previous and review:
        path.unlink(missing_ok=True)
        board_changed()
    return review


def retry_deferred(root: Path, feature_id: str) -> bool:
    """Back off automatic scans only. Explicit publication remains available."""
    failure = publication_failure(root, feature_id)
    if not failure:
        return False
    from cascade.workspace.integration_worktree import get_integration_worktree

    try:
        elapsed = datetime.now(timezone.utc) - datetime.fromisoformat(failure["attempted_at"])
        delay = min(900, 30 * 2 ** min(5, failure["attempts"] - 1))
        if elapsed.total_seconds() >= delay:
            return False
        entry = get_integration_worktree(root, "feature", feature_id)
        return bool(entry and head_sha(entry.path) == failure["source"])
    except (KeyError, TypeError, ValueError, OSError, GitError):
        return False
