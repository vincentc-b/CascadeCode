"""Durable, launcher-owned activation requests and replay receipts.

The journal is deliberately separate from ``supervisor_status.json``.  Status is
an expendable projection; this file is the serialized transition authority and
may only be changed by a holder of :class:`SupervisorLock`.
"""

from __future__ import annotations

import fcntl
import hashlib
import json
import os
import secrets
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal, NotRequired, TypedDict

from cascade.board.context import resolve_root
from cascade.workspace.launcher_protocol import ProtocolOffer, ProtocolPrerequisite
from cascade.workspace.lock import SupervisorLock
from cascade.workspace.runtime_identity import _read_process_start
from cascade.workspace.upgrade_candidate import PreparedCandidate, recheck_prepared_candidate

SCHEMA_VERSION = 1
MAX_JOURNAL_BYTES = 64 * 1024
MAX_RECEIPTS = 16
MAX_TERMINAL_IDENTITIES = 16
MAX_ACTIVATION_STARTS = 3
MAX_WORKING_RECIPE_BYTES = 256 * 1024
_FILENAME = "supervisor_transition.json"

TransitionStage = Literal[
    "prepared",
    "draining",
    "drained",
    "activating",
    "ready",
    "verified",
    "admission_acknowledged",
    "refused",
]

_STAGES = {
    "prepared",
    "draining",
    "drained",
    "activating",
    "ready",
    "verified",
    "admission_acknowledged",
    "refused",
}
_ALLOWED_STAGE_CHANGES: dict[str, set[str]] = {
    "prepared": {"draining", "refused"},
    "draining": {"drained", "refused"},
    "drained": {"activating", "refused"},
    "activating": {"activating", "ready", "refused"},
    "ready": {"activating", "verified", "refused"},
    # A verified receipt is not authority after its live processes disappear.
    # Explicit replay may spend another persisted start and reconstruct the
    # candidate pair before obtaining a new independent verdict.
    "verified": {"activating", "verified", "admission_acknowledged", "refused"},
    "admission_acknowledged": set(),
    "refused": set(),
}
_TERMINAL_STAGES = {"admission_acknowledged", "refused"}
_MISSING_AUTHORITY = object()


class WriterFence(TypedDict):
    boot_id: str
    process_start_identity: str
    launcher_incarnation: str
    exec_challenge: str
    generation: int
    pid: int
    lock_device: int
    lock_inode: int


class StageReceipt(TypedDict):
    sequence: int
    stage: TransitionStage
    request_id: str
    content_digest: str
    candidate_digest: str
    evidence_digest: str
    writer_fence: WriterFence
    process_identities: dict[str, str]
    recorded_at: str
    live_observations_valid: bool
    refusal_code: NotRequired[str]


class TerminalIdentity(TypedDict):
    request_id: str
    content_digest: str


class WorkingRecipe(TypedDict):
    reference: str
    content_digest: str
    authority_reference: str


class TransitionRecord(TypedDict):
    version: int
    request_id: str
    content_digest: str
    candidate_digest: str
    evidence_fingerprint: str
    candidate: PreparedCandidate
    authority_reference: str
    authority_digest: str
    stage: TransitionStage
    sequence: int
    receipts: list[StageReceipt]
    activation_starts: int
    terminal_identities: list[TerminalIdentity]
    last_working_recipe: WorkingRecipe | None
    writer_fence: WriterFence
    checksum: str


class TransitionProjection(TypedDict):
    version: int
    sequence: int
    request_id: str
    current_identity: str | None
    candidate_identity: str
    candidate_launcher_identity: str | None
    candidate_worker_identity: str
    candidate_capability_generation: str | None
    candidate_digest: str
    stage: TransitionStage
    compatibility: dict[str, object]
    remaining_activation_starts: int
    outage_state: str | None
    safe_next_step: str


class TransitionRefusal(ProtocolPrerequisite):
    """A stable, sanitized transition refusal."""


def transition_path(workspace_root: Path) -> Path:
    return Path(workspace_root).resolve() / ".cascade" / _FILENAME


def _refuse(code: str, message: str) -> TransitionRefusal:
    return TransitionRefusal(code, message)


def _canonical(value: object) -> bytes:
    try:
        return json.dumps(
            value,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
            allow_nan=False,
        ).encode("ascii")
    except (TypeError, ValueError, UnicodeEncodeError) as exc:
        raise _refuse("transition_corrupt", "transition content is not canonical JSON") from exc


def _digest(value: object) -> str:
    return hashlib.sha256(_canonical(value)).hexdigest()


def _is_sha256(value: object) -> bool:
    return (
        isinstance(value, str)
        and len(value) == 64
        and all(character in "0123456789abcdef" for character in value)
    )


def _checksum(record: dict[str, object]) -> str:
    return _digest({key: value for key, value in record.items() if key != "checksum"})


def _request_id(value: object) -> str:
    if not isinstance(value, str):
        raise _refuse("request_identity_conflict", "transition request ID is invalid")
    try:
        encoded = value.encode("ascii")
    except UnicodeEncodeError as exc:
        raise _refuse("request_identity_conflict", "transition request ID is invalid") from exc
    if not 1 <= len(encoded) <= 128:
        raise _refuse("request_identity_conflict", "transition request ID is invalid")
    return value


def _authority_reference(authority: object) -> tuple[str, str]:
    digest = _digest(authority)
    if isinstance(authority, str):
        reference = authority
    elif isinstance(authority, dict):
        reference = next(
            (
                str(authority[key])
                for key in ("authority_reference", "manifest_id", "receipt_id")
                if isinstance(authority.get(key), str) and authority[key]
            ),
            "",
        )
    else:
        reference = ""
    if not reference or len(reference.encode("utf-8")) > 1024:
        raise _refuse("deployment_authority_required", "activation authority reference is required")
    return reference, digest


def _candidate_evidence(candidate: PreparedCandidate) -> str:
    fields = {
        key: candidate.get(key)
        for key in (
            "kind",
            "candidate_digest",
            "source_revision",
            "source_digest",
            "environment_digest",
            "artifact_digest",
            "import_closure_digest",
            "executable_sha256",
            "configuration_digest",
            "workspace_root",
            "target_root",
            "tracking_root",
            "host",
            "port",
            "recipe_digest",
        )
    }
    return _digest(fields)


def _reread_working_recipe(recipe: WorkingRecipe | None) -> None:
    if recipe is None:
        return
    try:
        reference = Path(recipe["reference"]).resolve(strict=True)
        with reference.open("rb") as handle:
            content = handle.read(MAX_WORKING_RECIPE_BYTES + 1)
        authority = Path(recipe["authority_reference"]).resolve(strict=True)
    except OSError as exc:
        raise _refuse(
            "rollback_authority_required",
            "retained working recipe or recovery authority is unavailable",
        ) from exc
    if len(content) > MAX_WORKING_RECIPE_BYTES:
        raise _refuse("candidate_evidence_changed", "retained working recipe is oversized")
    if hashlib.sha256(content).hexdigest() != recipe["content_digest"]:
        raise _refuse("candidate_evidence_changed", "retained working recipe bytes changed")
    if not authority.is_file():
        raise _refuse("rollback_authority_required", "recovery authority is unavailable")


def _require_current_recovery_authority(recipe: WorkingRecipe, authority: object) -> None:
    try:
        raw = Path(recipe["authority_reference"]).read_bytes()
        if len(raw) > MAX_WORKING_RECIPE_BYTES:
            raise ValueError("oversized recovery authority")
        current = json.loads(raw)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        raise _refuse(
            "rollback_authority_required", "current recovery authority is unavailable"
        ) from exc
    if _digest(current) != _digest(authority):
        raise _refuse(
            "rollback_authority_required", "recovery authority changed before activation"
        )


def _parse_json(raw: bytes) -> dict[str, object]:
    if len(raw) > MAX_JOURNAL_BYTES:
        raise _refuse("transition_corrupt", "transition journal exceeds 64 KiB")

    def unique(pairs: list[tuple[str, object]]) -> dict[str, object]:
        result: dict[str, object] = {}
        for key, value in pairs:
            if key in result:
                raise _refuse("transition_corrupt", "transition journal has duplicate fields")
            result[key] = value
        return result

    try:
        value = json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=unique,
            parse_constant=lambda _value: (_ for _ in ()).throw(
                _refuse("transition_corrupt", "transition journal has a non-finite number")
            ),
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise _refuse("transition_corrupt", "transition journal is malformed") from exc
    if not isinstance(value, dict):
        raise _refuse("transition_corrupt", "transition journal must be an object")

    def check_depth(item: object, depth: int = 0) -> None:
        if depth > 16:
            raise _refuse("transition_corrupt", "transition journal nesting is too deep")
        if isinstance(item, dict):
            for child in item.values():
                check_depth(child, depth + 1)
        elif isinstance(item, list):
            for child in item:
                check_depth(child, depth + 1)

    check_depth(value)
    return value


_RECORD_FIELDS = {
    "version",
    "request_id",
    "content_digest",
    "candidate_digest",
    "evidence_fingerprint",
    "candidate",
    "authority_reference",
    "authority_digest",
    "stage",
    "sequence",
    "receipts",
    "activation_starts",
    "terminal_identities",
    "last_working_recipe",
    "writer_fence",
    "checksum",
}

_FENCE_FIELDS = {
    "boot_id",
    "process_start_identity",
    "launcher_incarnation",
    "exec_challenge",
    "generation",
    "pid",
    "lock_device",
    "lock_inode",
}


def _valid_fence(value: object) -> bool:
    return (
        isinstance(value, dict)
        and set(value) == _FENCE_FIELDS
        and all(
            isinstance(value.get(key), str) and value[key]
            for key in (
                "boot_id",
                "process_start_identity",
                "launcher_incarnation",
                "exec_challenge",
            )
        )
        and all(
            isinstance(value.get(key), int) and not isinstance(value[key], bool)
            for key in ("generation", "pid", "lock_device", "lock_inode")
        )
        and value["generation"] >= 0
        and value["pid"] > 0
        and value["lock_device"] >= 0
        and value["lock_inode"] >= 0
        and len(value["launcher_incarnation"]) == 32
        and len(value["exec_challenge"]) == 32
        and all(
            character in "0123456789abcdef"
            for character in value["launcher_incarnation"] + value["exec_challenge"]
        )
    )


def _validate_record(value: dict[str, object]) -> TransitionRecord:
    if set(value) != _RECORD_FIELDS or value.get("version") != SCHEMA_VERSION:
        raise _refuse("transition_corrupt", "transition journal schema is unsupported")
    if value.get("checksum") != _checksum(value):
        raise _refuse("transition_corrupt", "transition journal checksum does not match")
    request_id = _request_id(value.get("request_id"))
    candidate = value.get("candidate")
    receipts = value.get("receipts")
    terminals = value.get("terminal_identities")
    stage = value.get("stage")
    sequence = value.get("sequence")
    starts = value.get("activation_starts")
    fence = value.get("writer_fence")
    working_recipe = value.get("last_working_recipe")
    if (
        not isinstance(candidate, dict)
        or not isinstance(receipts, list)
        or not 1 <= len(receipts) <= MAX_RECEIPTS
        or not isinstance(terminals, list)
        or len(terminals) > MAX_TERMINAL_IDENTITIES
        or stage not in _STAGES
        or not isinstance(sequence, int)
        or isinstance(sequence, bool)
        or not isinstance(starts, int)
        or isinstance(starts, bool)
        or not 0 <= starts <= MAX_ACTIVATION_STARTS
        or not _valid_fence(fence)
        or not isinstance(value.get("authority_reference"), str)
        or not value["authority_reference"]
        or not all(
            _is_sha256(value.get(key))
            for key in (
                "content_digest",
                "candidate_digest",
                "evidence_fingerprint",
                "authority_digest",
            )
        )
    ):
        raise _refuse("transition_corrupt", "transition journal fields are invalid")
    expected_sequence = 0
    previous_stage: str | None = None
    for receipt in receipts:
        required_receipt_fields = {
            "sequence", "stage", "request_id", "content_digest", "candidate_digest",
            "evidence_digest", "writer_fence", "process_identities", "recorded_at",
            "live_observations_valid",
        }
        if (
            not isinstance(receipt, dict)
            or not required_receipt_fields <= set(receipt)
            or set(receipt) - required_receipt_fields - {"refusal_code"}
        ):
            raise _refuse("transition_corrupt", "transition receipt is invalid")
        receipt_stage = receipt.get("stage")
        if (
            receipt.get("sequence") != expected_sequence
            or receipt.get("request_id") != request_id
            or receipt.get("content_digest") != value.get("content_digest")
            or receipt.get("candidate_digest") != value.get("candidate_digest")
            or receipt.get("evidence_digest") != value.get("evidence_fingerprint")
            or receipt_stage not in _STAGES
            or not _valid_fence(receipt.get("writer_fence"))
            or not isinstance(receipt.get("process_identities"), dict)
            or any(
                not isinstance(key, str)
                or not key
                or not isinstance(identity, str)
                or not identity
                for key, identity in receipt.get("process_identities", {}).items()
            )
            or not isinstance(receipt.get("recorded_at"), str)
            or not isinstance(receipt.get("live_observations_valid"), bool)
            or (
                "refusal_code" in receipt
                and (
                    not isinstance(receipt["refusal_code"], str)
                    or not receipt["refusal_code"]
                )
            )
        ):
            raise _refuse("transition_corrupt", "transition receipts are reordered or mixed")
        if previous_stage is None:
            if receipt_stage != "prepared":
                raise _refuse("transition_corrupt", "transition does not start prepared")
        elif str(receipt_stage) not in _ALLOWED_STAGE_CHANGES[previous_stage]:
            raise _refuse("transition_corrupt", "transition receipt order is invalid")
        previous_stage = str(receipt_stage)
        expected_sequence += 1
    if sequence != len(receipts) - 1 or stage != receipts[-1].get("stage"):
        raise _refuse("transition_corrupt", "transition stage does not match its receipts")
    terminal_ids: set[str] = set()
    for terminal in terminals:
        if not isinstance(terminal, dict) or set(terminal) != {"request_id", "content_digest"}:
            raise _refuse("transition_corrupt", "terminal transition identity is invalid")
        terminal_id = _request_id(terminal.get("request_id"))
        if terminal_id in terminal_ids or not _is_sha256(terminal.get("content_digest")):
            raise _refuse("transition_corrupt", "terminal transition identity is invalid")
        terminal_ids.add(terminal_id)
    if candidate.get("candidate_digest") != value.get("candidate_digest"):
        raise _refuse("transition_corrupt", "transition candidate evidence is mixed")
    if candidate.get("request_id") != request_id:
        raise _refuse("transition_corrupt", "transition candidate identity is mixed")
    if _candidate_evidence(candidate) != value.get("evidence_fingerprint"):
        raise _refuse("transition_corrupt", "transition candidate facts are mixed")
    if _digest({
        "candidate": candidate,
        "authority_digest": value.get("authority_digest"),
    }) != value.get("content_digest"):
        raise _refuse("transition_corrupt", "transition request content is mixed")
    if working_recipe is not None and (
        not isinstance(working_recipe, dict)
        or set(working_recipe) != {"reference", "content_digest", "authority_reference"}
        or not isinstance(working_recipe.get("reference"), str)
        or not working_recipe["reference"]
        or not _is_sha256(working_recipe.get("content_digest"))
        or not isinstance(working_recipe.get("authority_reference"), str)
        or not working_recipe["authority_reference"]
    ):
        raise _refuse("transition_corrupt", "working recipe evidence is invalid")
    return value  # type: ignore[return-value]


def read_supervisor_transition(workspace_root: Path) -> TransitionRecord | None:
    path = transition_path(workspace_root)
    try:
        raw = path.read_bytes()
    except FileNotFoundError:
        return None
    except OSError as exc:
        raise _refuse("transition_corrupt", "transition journal is unavailable") from exc
    return _validate_record(_parse_json(raw))


def transition_projection(record: TransitionRecord) -> TransitionProjection:
    """Return the bounded, receipt-free status view of a canonical record."""

    compatibility = record["candidate"].get("compatibility")
    safe_compatibility = {
        key: compatibility[key]
        for key in (
            "decision",
            "prerequisite_code",
            "deployment_verified",
            "work_admitted",
        )
        if isinstance(compatibility, dict)
        and key in compatibility
        and isinstance(compatibility.get(key), (str, bool, type(None)))
    }
    stage = record["stage"]
    candidate_offer = record["candidate"].get("candidate_offer")
    candidate_launcher_identity = None
    candidate_capability_generation = None
    if isinstance(candidate_offer, dict):
        source_generation = candidate_offer.get("source_generation")
        protocol_generation = candidate_offer.get("protocol_generation")
        if isinstance(source_generation, str) and len(source_generation.encode("utf-8")) <= 512:
            candidate_launcher_identity = source_generation
        if isinstance(protocol_generation, str) and len(protocol_generation.encode("utf-8")) <= 512:
            candidate_capability_generation = protocol_generation
    if stage in _TERMINAL_STAGES:
        next_step = "none"
    elif record["activation_starts"] >= MAX_ACTIVATION_STARTS:
        next_step = "activation_budget_exhausted"
    else:
        next_step = f"resume_{stage}"
    return {
        "version": SCHEMA_VERSION,
        "sequence": record["sequence"],
        "request_id": record["request_id"],
        # A retained recipe digest is the only bounded current-generation
        # identity the journal can safely disclose.  Its path and authority
        # reference remain private transition evidence.
        "current_identity": (
            record["last_working_recipe"]["content_digest"]
            if record["last_working_recipe"] is not None
            else None
        ),
        "candidate_identity": record["candidate_digest"],
        "candidate_launcher_identity": candidate_launcher_identity,
        "candidate_worker_identity": record["candidate_digest"],
        "candidate_capability_generation": candidate_capability_generation,
        "candidate_digest": record["candidate_digest"],
        "stage": stage,
        "compatibility": safe_compatibility,
        "remaining_activation_starts": MAX_ACTIVATION_STARTS - record["activation_starts"],
        "outage_state": (
            "admission_closed"
            if stage in {"draining", "drained", "activating", "ready", "verified"}
            else None
        ),
        "safe_next_step": next_step,
    }


def read_supervisor_transition_projection(
    workspace_root: Path,
) -> TransitionProjection | None:
    """Read status without exposing receipts, fences, authority, or recipe data."""

    record = read_supervisor_transition(workspace_root)
    return transition_projection(record) if record is not None else None


class SupervisorTransitionWriter:
    """The sole journal writer, tied to a held ``SupervisorLock``."""

    def __init__(
        self,
        workspace_root: Path,
        lock: SupervisorLock,
        *,
        launcher_incarnation: str | None = None,
        exec_challenge: str | None = None,
        generation: int = 0,
    ) -> None:
        self.workspace_root = Path(workspace_root).resolve()
        self.lock = lock
        if not lock.held:
            raise _refuse("transition_stale_owner", "supervisor lock is not held")
        if lock.path.parent.parent.resolve() != self.workspace_root:
            raise _refuse("transition_stale_owner", "supervisor lock belongs to another workspace")
        lock_fd = lock.fileno()
        try:
            fcntl.fcntl(lock_fd, fcntl.F_GETFD)
            stat = os.fstat(lock_fd)
            path_stat = lock.path.stat()
        except OSError as exc:
            raise _refuse("transition_stale_owner", "supervisor lock identity is unavailable") from exc
        if (stat.st_dev, stat.st_ino) != (path_stat.st_dev, path_stat.st_ino):
            raise _refuse("transition_stale_owner", "supervisor lock identity changed")
        boot_id, start_id = _read_process_start(os.getpid())
        incarnation = launcher_incarnation or secrets.token_hex(16)
        challenge = exec_challenge or secrets.token_hex(16)
        if (
            generation < 0
            or len(incarnation) != 32
            or len(challenge) != 32
            or any(
                character not in "0123456789abcdef"
                for character in incarnation + challenge
            )
        ):
            raise _refuse("transition_stale_owner", "launcher generation fence is invalid")
        self.fence: WriterFence = {
            "boot_id": boot_id,
            "process_start_identity": start_id,
            "launcher_incarnation": incarnation,
            "exec_challenge": challenge,
            "generation": generation,
            "pid": os.getpid(),
            "lock_device": stat.st_dev,
            "lock_inode": stat.st_ino,
        }

    def _assert_current(self) -> None:
        if not self.lock.held:
            raise _refuse("transition_stale_owner", "supervisor transition owner is stale")
        stat = os.fstat(self.lock.fileno())
        if (stat.st_dev, stat.st_ino) != (
            self.fence["lock_device"], self.fence["lock_inode"]
        ):
            raise _refuse("transition_stale_owner", "supervisor lock identity changed")
        boot_id, start_id = _read_process_start(os.getpid())
        if boot_id != self.fence["boot_id"] or start_id != self.fence["process_start_identity"]:
            raise _refuse("transition_stale_owner", "supervisor process identity changed")

    def _write(self, record: TransitionRecord) -> TransitionRecord:
        self._assert_current()
        body: dict[str, object] = dict(record)
        body["checksum"] = _checksum(body)
        payload = _canonical(body) + b"\n"
        if len(payload) > MAX_JOURNAL_BYTES:
            raise _refuse("transition_corrupt", "transition journal exceeds 64 KiB")
        path = transition_path(self.workspace_root)
        path.parent.mkdir(parents=True, exist_ok=True)
        temp_name: str | None = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="wb", dir=path.parent, prefix=f".{path.name}.", suffix=".tmp", delete=False
            ) as handle:
                temp_name = handle.name
                handle.write(payload)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temp_name, path)
            temp_name = None
            directory_fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(directory_fd)
            finally:
                os.close(directory_fd)
        finally:
            if temp_name is not None:
                Path(temp_name).unlink(missing_ok=True)
        readback = read_supervisor_transition(self.workspace_root)
        if readback is None or readback["checksum"] != body["checksum"]:
            raise _refuse("transition_corrupt", "transition journal readback failed")
        return readback

    def _receipt(
        self,
        record: TransitionRecord,
        stage: TransitionStage,
        *,
        process_identities: dict[str, str] | None = None,
        refusal_code: str | None = None,
    ) -> StageReceipt:
        receipt: StageReceipt = {
            "sequence": record["sequence"] + 1,
            "stage": stage,
            "request_id": record["request_id"],
            "content_digest": record["content_digest"],
            "candidate_digest": record["candidate_digest"],
            "evidence_digest": record["evidence_fingerprint"],
            "writer_fence": self.fence,
            "process_identities": process_identities or {},
            "recorded_at": datetime.now(timezone.utc).isoformat(),
            "live_observations_valid": False,
        }
        if refusal_code is not None:
            receipt["refusal_code"] = refusal_code
        return receipt

    def request(
        self,
        request_id: str,
        candidate: PreparedCandidate,
        authority: object,
        *,
        authority_reference: str | Path | None = None,
    ) -> TransitionRecord:
        self._assert_current()
        identity = _request_id(request_id)
        if candidate.get("request_id") != identity:
            raise _refuse("request_identity_conflict", "candidate request identity differs")
        retained_reference, authority_digest = _authority_reference(authority)
        if authority_reference is not None:
            retained_reference = str(Path(authority_reference).resolve())
            if len(retained_reference.encode("utf-8")) > 1024:
                raise _refuse(
                    "deployment_authority_required",
                    "activation authority reference is required",
                )
        content_digest = _digest({
            "candidate": candidate,
            "authority_digest": authority_digest,
        })
        existing = read_supervisor_transition(self.workspace_root)
        if existing is not None:
            for terminal in existing["terminal_identities"]:
                if terminal["request_id"] == identity:
                    if terminal["content_digest"] != content_digest:
                        raise _refuse("request_identity_conflict", "request ID was used for different content")
                    return existing
            if existing["request_id"] == identity:
                if existing["content_digest"] != content_digest:
                    raise _refuse("request_identity_conflict", "request ID was used for different content")
                if existing["writer_fence"] == self.fence:
                    return existing
                recheck_prepared_candidate(existing["candidate"])
                if _candidate_evidence(existing["candidate"]) != existing["evidence_fingerprint"]:
                    raise _refuse("candidate_evidence_changed", "prepared candidate evidence changed")
                existing["writer_fence"] = self.fence
                for receipt in existing["receipts"]:
                    receipt["live_observations_valid"] = False
                return self._write(existing)
            if existing["stage"] not in _TERMINAL_STAGES:
                raise _refuse("transition_in_progress", "another transition is in progress")
            if len(existing["terminal_identities"]) >= MAX_TERMINAL_IDENTITIES:
                raise _refuse("transition_history_full", "transition identity history is full")
            terminals = [
                *existing["terminal_identities"],
                {"request_id": existing["request_id"], "content_digest": existing["content_digest"]},
            ]
            last_working = existing["last_working_recipe"]
        else:
            terminals = []
            last_working = None

        # Re-read exact source/configuration/authority-dependent candidate facts before
        # publishing the request.  Refusal occurs before any journal or lifecycle effect.
        recheck_prepared_candidate(candidate)
        candidate_digest = candidate.get("candidate_digest")
        if not _is_sha256(candidate_digest):
            raise _refuse("candidate_evidence_changed", "prepared candidate digest is invalid")
        evidence = _candidate_evidence(candidate)
        initial: TransitionRecord = {
            "version": SCHEMA_VERSION,
            "request_id": identity,
            "content_digest": content_digest,
            "candidate_digest": candidate_digest,
            "evidence_fingerprint": evidence,
            "candidate": candidate,
            "authority_reference": retained_reference,
            "authority_digest": authority_digest,
            "stage": "prepared",
            "sequence": -1,
            "receipts": [],
            "activation_starts": 0,
            "terminal_identities": terminals,
            "last_working_recipe": last_working,
            "writer_fence": self.fence,
            "checksum": "",
        }
        receipt = self._receipt(initial, "prepared")
        initial["receipts"] = [receipt]
        initial["sequence"] = 0
        return self._write(initial)

    def adopt_for_resume(
        self,
        request_id: str,
        *,
        authority: object = _MISSING_AUTHORITY,
        current_launcher_offer: ProtocolOffer | None = None,
    ) -> TransitionRecord:
        self._assert_current()
        record = read_supervisor_transition(self.workspace_root)
        if record is None:
            raise _refuse("transition_corrupt", "no persisted transition exists")
        if record["request_id"] != _request_id(request_id):
            raise _refuse("request_identity_conflict", "resume request identity differs")
        if authority is not _MISSING_AUTHORITY:
            _, authority_digest = _authority_reference(authority)
            content_digest = _digest({
                "candidate": record["candidate"],
                "authority_digest": authority_digest,
            })
            if (
                authority_digest != record["authority_digest"]
                or content_digest != record["content_digest"]
            ):
                raise _refuse(
                    "deployment_authority_required",
                    "signed activation authority changed",
                )
        recheck_prepared_candidate(
            record["candidate"], current_launcher_offer=current_launcher_offer
        )
        if _candidate_evidence(record["candidate"]) != record["evidence_fingerprint"]:
            raise _refuse("candidate_evidence_changed", "prepared candidate evidence changed")
        _reread_working_recipe(record["last_working_recipe"])
        # A saved observation is never authority after restart.  Adopting the journal
        # changes only its owner fence; stage-specific callers must freshly inspect
        # listener/process facts before appending their next receipt.
        record["writer_fence"] = self.fence
        for receipt in record["receipts"]:
            receipt["live_observations_valid"] = False
        return self._write(record)

    def persist_stage(
        self,
        stage: TransitionStage,
        *,
        process_identities: dict[str, str] | None = None,
        refusal_code: str | None = None,
    ) -> TransitionRecord:
        if stage not in _STAGES:
            raise _refuse("transition_corrupt", "transition stage is invalid")
        record = read_supervisor_transition(self.workspace_root)
        if record is None:
            raise _refuse("transition_corrupt", "no persisted transition exists")
        if record["writer_fence"] != self.fence:
            raise _refuse("transition_stale_owner", "transition belongs to another writer generation")
        if len(record["receipts"]) >= MAX_RECEIPTS:
            raise _refuse("transition_corrupt", "transition receipt history is full")
        if stage not in _ALLOWED_STAGE_CHANGES[record["stage"]]:
            raise _refuse("transition_corrupt", "transition stage change is invalid")
        if (stage == "refused") != (refusal_code is not None):
            raise _refuse("transition_corrupt", "transition refusal evidence is invalid")
        if process_identities is not None and any(
            not isinstance(key, str)
            or not key
            or not isinstance(value, str)
            or not value
            for key, value in process_identities.items()
        ):
            raise _refuse("transition_corrupt", "transition process identity is invalid")
        receipt = self._receipt(
            record, stage, process_identities=process_identities, refusal_code=refusal_code
        )
        record["receipts"].append(receipt)
        record["sequence"] = receipt["sequence"]
        record["stage"] = stage
        return self._write(record)

    def charge_activation_start(self) -> TransitionRecord:
        """Persist one start before a spawn, exec, or recovery attempt."""

        record = read_supervisor_transition(self.workspace_root)
        if record is None:
            raise _refuse("transition_corrupt", "no persisted transition exists")
        if record["writer_fence"] != self.fence:
            raise _refuse("transition_stale_owner", "transition belongs to another writer generation")
        if record["stage"] not in {"drained", "activating", "ready", "verified"}:
            raise _refuse("transition_corrupt", "activation cannot be charged at this stage")
        if record["activation_starts"] >= MAX_ACTIVATION_STARTS:
            raise _refuse("activation_budget_exhausted", "activation start budget is exhausted")
        record["activation_starts"] += 1
        return self._write(record)

    def retain_working_recipe(
        self, *, reference: str, content_digest: str, authority_reference: str
    ) -> TransitionRecord:
        record = read_supervisor_transition(self.workspace_root)
        if record is None:
            raise _refuse("transition_corrupt", "no persisted transition exists")
        if record["writer_fence"] != self.fence:
            raise _refuse("transition_stale_owner", "transition belongs to another writer generation")
        if record["stage"] not in {"verified", "admission_acknowledged"}:
            raise _refuse("transition_corrupt", "working recipe is not independently verified")
        if not reference or not authority_reference or not _is_sha256(content_digest):
            raise _refuse("transition_corrupt", "working recipe evidence is invalid")
        _reread_working_recipe({
            "reference": reference,
            "content_digest": content_digest,
            "authority_reference": authority_reference,
        })
        record["last_working_recipe"] = {
            "reference": reference,
            "content_digest": content_digest,
            "authority_reference": authority_reference,
        }
        return self._write(record)

    def begin_authorized_recovery(
        self,
        source_request_id: str,
        candidate: PreparedCandidate,
        authority: object,
    ) -> TransitionRecord:
        """Replace a failed request with its exact retained working recipe.

        The old transition is made terminal, while its consumed start count is
        copied into the recovery transition.  Recovery therefore cannot reset
        the shared three-start budget.
        """

        source = self.adopt_for_resume(source_request_id)
        recipe = source["last_working_recipe"]
        if recipe is None:
            raise _refuse("rollback_authority_required", "no verified working recipe is retained")
        _reread_working_recipe(recipe)
        _require_current_recovery_authority(recipe, authority)
        if (
            candidate.get("recipe_reference") != str(Path(recipe["reference"]).resolve())
            or candidate.get("recipe_digest") != recipe["content_digest"]
        ):
            raise _refuse("candidate_evidence_changed", "recovery candidate differs from retained recipe")
        consumed = source["activation_starts"]
        if source["stage"] not in _TERMINAL_STAGES:
            self.persist_stage("refused", refusal_code="authorized_recovery_requested")
        recovered = self.request(candidate["request_id"], candidate, authority)
        recovered["activation_starts"] = consumed
        return self._write(recovered)


def request_supervisor_transition(
    request_id: str,
    prepared_candidate: PreparedCandidate,
    authority: object,
    *,
    lock: SupervisorLock | None = None,
    authority_reference: str | Path | None = None,
) -> TransitionProjection:
    """Persist or rejoin one exact activation request under ``SupervisorLock``."""

    root = Path(prepared_candidate["workspace_root"])
    owned_lock = lock is None
    active_lock = lock or SupervisorLock(root)
    if owned_lock:
        active_lock.acquire(blocking=False)
    try:
        record = SupervisorTransitionWriter(root, active_lock).request(
            request_id,
            prepared_candidate,
            authority,
            authority_reference=authority_reference,
        )
        return transition_projection(record)
    finally:
        if owned_lock:
            active_lock.release()


def resume_supervisor_transition(
    request_id: str,
    *,
    authority: object,
    workspace_root: Path | None = None,
    lock: SupervisorLock | None = None,
    current_launcher_offer: ProtocolOffer | None = None,
) -> TransitionProjection:
    """Explicitly adopt a persisted request after exact evidence reinspection."""

    root = resolve_root(workspace_root)
    owned_lock = lock is None
    active_lock = lock or SupervisorLock(root)
    if owned_lock:
        active_lock.acquire(blocking=False)
    try:
        record = SupervisorTransitionWriter(root, active_lock).adopt_for_resume(
            request_id,
            authority=authority,
            current_launcher_offer=current_launcher_offer,
        )
        return transition_projection(record)
    finally:
        if owned_lock:
            active_lock.release()


def recover_supervisor_transition(
    source_request_id: str,
    prepared_candidate: PreparedCandidate,
    authority: object,
    *,
    lock: SupervisorLock | None = None,
) -> TransitionProjection:
    """Start an explicit retained-recipe recovery without resetting budget."""

    root = Path(prepared_candidate["workspace_root"])
    owned_lock = lock is None
    active_lock = lock or SupervisorLock(root)
    if owned_lock:
        active_lock.acquire(blocking=False)
    try:
        record = SupervisorTransitionWriter(root, active_lock).begin_authorized_recovery(
            source_request_id, prepared_candidate, authority
        )
        return transition_projection(record)
    finally:
        if owned_lock:
            active_lock.release()
