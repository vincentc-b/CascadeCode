"""Durable, scoped runtime Flex waivers in the provider recovery ledger."""

from __future__ import annotations

import json
import os
import tempfile
from dataclasses import replace
from functools import lru_cache
from pathlib import Path
from typing import Mapping

from cascade.agent.capability_contract import EffectiveSelection, EffectiveSelectionBatch
from cascade.agent.flex_continuation_contract import (
    DescendantWaiverStamp,
    FlexWaiver,
    InventoryFreshnessAudit,
    WaiverCandidate,
    WaiverScopeMember,
    contract_projection,
    waiver_applies,
)
from cascade.board.context import resolve_root
from cascade.provider_recovery_ledger_lock import recovery_ledger_lock


def persist_flex_waiver(waiver: FlexWaiver, *, root: Path) -> FlexWaiver:
    """Atomically store one non-secret authorization without touching plans."""

    repo = resolve_root(root)
    row = contract_projection(waiver)
    with recovery_ledger_lock(repo):
        ledger = _read(repo)
        existing_rows = ledger.get("flex_waivers")
        rows = dict(existing_rows) if isinstance(existing_rows, dict) else {}
        previous = rows.get(waiver.waiver_id)
        if previous is not None and previous != row:
            raise ValueError("waiver_id already names different authorization")
        rows[waiver.waiver_id] = row
        ledger["flex_waivers"] = rows
        _write(repo, ledger)
    return waiver


def read_flex_waiver(waiver_id: str, *, root: Path) -> FlexWaiver | None:
    repo = resolve_root(root)
    with recovery_ledger_lock(repo):
        rows = _read(repo).get("flex_waivers")
        row = rows.get(waiver_id) if isinstance(rows, dict) else None
    return _decode_waiver(row)


@lru_cache(maxsize=2)
def _waiver_snapshot(path: Path, version: tuple[int, ...]) -> dict[str, object]:
    """Keep only the waiver data from this immutable ledger version."""
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict) or not payload.get("flex_waivers"):
        return {}
    return {key: payload.get(key) for key in (
        "flex_waivers", "flex_waiver_stamps", "flex_waiver_lineage", "continuation_receipts"
    )}


def apply_persisted_flex_waivers(
    batch: EffectiveSelectionBatch, *, root: Path
) -> EffectiveSelectionBatch:
    """Apply exactly one matching direct or normally stamped waiver per role."""

    if not any(isinstance(role, EffectiveSelection) and role.reviewed_flex_mode for role in batch.roles):
        return batch

    repo = resolve_root(root)
    with recovery_ledger_lock(repo):
        path = _path(repo)
        try:
            info = path.stat()
            ledger = _waiver_snapshot(path, (
                info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns,
            ))
        except (OSError, json.JSONDecodeError):
            return batch
    if not ledger:
        return batch
    waiver_rows = ledger.get("flex_waivers")
    if not isinstance(waiver_rows, dict):
        waiver_rows = {}
    waivers = tuple(
        waiver
        for row in waiver_rows.values()
        if (waiver := _decode_waiver(row)) is not None
    )
    stamps = ledger.get("flex_waiver_stamps")
    if not isinstance(stamps, dict):
        stamps = {}
    lineage_rows = ledger.get("flex_waiver_lineage")
    if not isinstance(lineage_rows, dict):
        lineage_rows = {}
    receipt_rows = ledger.get("continuation_receipts")
    if not isinstance(receipt_rows, dict):
        receipt_rows = {}
    roles = []
    for item in batch.roles:
        if not isinstance(item, EffectiveSelection) or not item.reviewed_flex_mode:
            roles.append(item)
            continue
        matches: list[tuple[FlexWaiver, str]] = []
        member_fingerprint = _member_fingerprint(item)
        stamp_row = stamps.get(_stamp_key(item.work_id, item.role))
        for waiver in waivers:
            stamp = _decode_stamp(stamp_row, waiver_id=waiver.waiver_id)
            candidate = WaiverCandidate(
                waiver_id=waiver.waiver_id,
                work_id=item.work_id,
                role=item.role,
                document_revision=item.document_revision,
                selection_member_fingerprint=member_fingerprint,
                stamp=stamp,
            )
            lineage_source = _lineage_source(
                item,
                waiver=waiver,
                rows=lineage_rows,
                receipts=receipt_rows,
            )
            if waiver_applies(waiver.scope, candidate) or lineage_source is not None:
                source = next(
                    member.work_id
                    for member in waiver.scope
                    if (
                        member.work_id == item.work_id
                        and member.role == item.role
                        and member.document_revision == item.document_revision
                        and member.selection_member_fingerprint == member_fingerprint
                    )
                    or (
                        stamp is not None
                        and stamp.source_work_id == member.work_id
                        and stamp.source_role == member.role
                        and stamp.source_document_revision == member.document_revision
                        and stamp.source_member_fingerprint
                        == member.selection_member_fingerprint
                    )
                    or (
                        member.work_id == lineage_source
                        and member.role == item.role
                    )
                )
                matches.append((waiver, source))
        # Ambiguous authorization fails closed instead of choosing by recency.
        if len(matches) != 1:
            roles.append(item)
            continue
        waiver, source_work_id = matches[0]
        roles.append(
            replace(
                item,
                effective_flex_mode=waiver.effective_flex,
                flex_waiver_id=waiver.waiver_id,
                flex_waiver_receipt_id=waiver.receipt_id,
                flex_waiver_source_work_id=source_work_id,
            )
        )
    return replace(batch, roles=tuple(roles))


def stamp_minted_descendant_waivers(
    parent: EffectiveSelectionBatch,
    descendant: EffectiveSelectionBatch,
    *,
    role_mapping: Mapping[str, str],
    root: Path,
) -> tuple[DescendantWaiverStamp, ...]:
    """Carry a waiver only across a proven normal selection stamp."""

    repo = resolve_root(root)
    parent_roles = {item.role: item for item in parent.selections}
    descendant_roles = {item.role: item for item in descendant.selections}
    with recovery_ledger_lock(repo):
        existing_stamps = _read(repo).get("flex_waiver_stamps")
    inherited_stamps = existing_stamps if isinstance(existing_stamps, dict) else {}
    created: list[tuple[str, str, DescendantWaiverStamp]] = []
    for source_role, descendant_role in role_mapping.items():
        source = parent_roles.get(source_role)
        child = descendant_roles.get(descendant_role)
        if (
            source is None
            or child is None
            or source.flex_waiver_id is None
            or source.provider != child.provider
            or source.model_id != child.model_id
            or source.reasoning_level != child.reasoning_level
            or source.reviewed_flex_mode != child.reviewed_flex_mode
        ):
            continue
        source_stamp = _decode_stamp(
            inherited_stamps.get(_stamp_key(source.work_id, source.role)),
            waiver_id=source.flex_waiver_id,
        )
        if source.flex_waiver_source_work_id != source.work_id:
            if (
                source_stamp is None
                or source_stamp.descendant_work_id != source.work_id
                or source_stamp.descendant_role != source.role
                or source_stamp.descendant_document_revision != source.document_revision
                or source_stamp.descendant_member_fingerprint != _member_fingerprint(source)
            ):
                continue
            origin = (
                source_stamp.source_work_id,
                source_stamp.source_role,
                source_stamp.source_document_revision,
                source_stamp.source_member_fingerprint,
            )
        else:
            origin = (
                source.work_id,
                source.role,
                source.document_revision,
                _member_fingerprint(source),
            )
        stamp = DescendantWaiverStamp(
            waiver_id=source.flex_waiver_id,
            source_work_id=origin[0],
            source_role=origin[1],
            source_document_revision=origin[2],
            source_member_fingerprint=origin[3],
            descendant_work_id=child.work_id,
            descendant_role=child.role,
            descendant_document_revision=child.document_revision,
            descendant_member_fingerprint=_member_fingerprint(child),
        )
        created.append((child.work_id, child.role, stamp))
    if not created:
        return ()
    with recovery_ledger_lock(repo):
        ledger = _read(repo)
        existing_stamps = ledger.get("flex_waiver_stamps")
        stamps = dict(existing_stamps) if isinstance(existing_stamps, dict) else {}
        persisted: list[DescendantWaiverStamp] = []
        for work_id, role, stamp in created:
            key = _stamp_key(work_id, role)
            # A child minted under one lineage cannot be reassigned by a
            # later stamp attempt. A newly authorized action must use fresh
            # eligibility and cannot silently adopt an existing child.
            if key in stamps:
                continue
            stamps[key] = contract_projection(stamp)
            persisted.append(stamp)
        if not persisted:
            return ()
        ledger["flex_waiver_stamps"] = stamps
        _write(repo, ledger)
    return tuple(persisted)


def _member_fingerprint(selection: EffectiveSelection) -> str:
    from cascade.watchdog.model_resolve import selection_member_fingerprint

    return selection_member_fingerprint(selection)


def _lineage_source(
    selection: EffectiveSelection,
    *,
    waiver: FlexWaiver,
    rows: Mapping[str, object],
    receipts: Mapping[str, object],
) -> str | None:
    """Match only a persisted post-transition identity for this pending claim."""

    receipt = receipts.get(waiver.receipt_id)
    if not isinstance(receipt, dict) or receipt.get("state") not in (
        "handoff_pending",
        "ambiguous",
        "completed",
    ):
        return None
    handoff_id = receipt.get("handoff_id")
    row = rows.get(f"{waiver.receipt_id}:{handoff_id}")
    if (
        not isinstance(row, dict)
        or row.get("waiver_id") != waiver.waiver_id
        or row.get("handoff_id") != handoff_id
    ):
        return None
    after = row.get("after")
    roles = after.get("roles") if isinstance(after, dict) else None
    if not isinstance(roles, list):
        return None
    fingerprint = _member_fingerprint(selection)
    matched = next(
        (
            member
            for member in roles
            if isinstance(member, dict)
            and member.get("role") == selection.role
            and member.get("provider") == selection.provider
            and member.get("model_id") == selection.model_id
            and member.get("reasoning_level") == selection.reasoning_level
            and member.get("requested_flex") == selection.reviewed_flex_mode
            and member.get("document_revision") == selection.document_revision
            and member.get("member_fingerprint") == fingerprint
        ),
        None,
    )
    if matched is None:
        return None
    return str(row.get("work_id")) if row.get("work_id") else None


def _decode_waiver(row: object) -> FlexWaiver | None:
    if not isinstance(row, dict):
        return None
    try:
        freshness = InventoryFreshnessAudit(**row["inventory_freshness"])
        scope = tuple(WaiverScopeMember(**member) for member in row["scope"])
        return FlexWaiver(
            waiver_id=row["waiver_id"],
            receipt_id=row["receipt_id"],
            scope=scope,
            authorized_subject=row["authorized_subject"],
            authorized_at=row["authorized_at"],
            inventory_freshness=freshness,
            requested_flex=row.get("requested_flex", True),
            effective_flex=row.get("effective_flex", False),
        )
    except (KeyError, TypeError, ValueError):
        return None


def _decode_stamp(row: object, *, waiver_id: str) -> DescendantWaiverStamp | None:
    if not isinstance(row, dict) or row.get("waiver_id") != waiver_id:
        return None
    try:
        return DescendantWaiverStamp(**row)
    except (TypeError, ValueError):
        return None


def _stamp_key(work_id: str, role: str) -> str:
    return f"{work_id}:{role}"


def _path(root: Path) -> Path:
    return root / ".cascade" / "provider_recoveries.json"


def _read(root: Path) -> dict[str, object]:
    path = _path(root)
    try:
        payload = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    except (OSError, json.JSONDecodeError):
        return {"version": 2}
    if not isinstance(payload, dict):
        return {"version": 2}
    return {**payload, "version": 2}


def _write(root: Path, payload: Mapping[str, object]) -> None:
    path = _path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(dict(payload), handle, indent=2, sort_keys=True)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        Path(name).replace(path)
    finally:
        Path(name).unlink(missing_ok=True)


__all__ = [
    "apply_persisted_flex_waivers",
    "persist_flex_waiver",
    "read_flex_waiver",
    "stamp_minted_descendant_waivers",
]
