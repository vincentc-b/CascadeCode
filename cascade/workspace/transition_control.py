"""Bounded local control channel for launcher-owned supervisor transitions."""

from __future__ import annotations

import json
import hashlib
import os
import socket
import stat
import tempfile
from pathlib import Path
from typing import TYPE_CHECKING, cast

from cascade.workspace.launcher_protocol import ProtocolPrerequisite
from cascade.workspace.supervisor_transition import read_supervisor_transition
from cascade.workspace.upgrade_candidate import PreparedCandidate, prepare_candidate

if TYPE_CHECKING:
    from cascade.workspace.launcher import LauncherTransitionRequest

MAX_CONTROL_BYTES = 64 * 1024
MAX_REFUSAL_CODE_BYTES = 128
MAX_REFUSAL_MESSAGE_BYTES = 256
_SOCKET_NAME = "supervisor_transition.sock"


def transition_control_path(workspace_root: Path) -> Path:
    # sockaddr_un is limited to roughly 108 bytes on Linux, while managed
    # worktree paths can be much longer.  Bind a deterministic, per-user short
    # path and keep the canonical workspace identity in its digest.
    identity = hashlib.sha256(str(Path(workspace_root).resolve()).encode()).hexdigest()[:24]
    return Path(tempfile.gettempdir()) / f"cascade-{os.getuid()}-{identity}-{_SOCKET_NAME}"


def _canonical(value: object) -> bytes:
    try:
        payload = json.dumps(
            value, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False
        ).encode("ascii")
    except (TypeError, ValueError, UnicodeEncodeError) as exc:
        raise ProtocolPrerequisite("transition_corrupt", "transition control request is invalid") from exc
    if len(payload) > MAX_CONTROL_BYTES:
        raise ProtocolPrerequisite("transition_corrupt", "transition control request exceeds 64 KiB")
    return payload


def _decode(payload: bytes) -> object:
    def unique(pairs: list[tuple[str, object]]) -> dict[str, object]:
        value: dict[str, object] = {}
        for key, item in pairs:
            if key in value:
                raise ProtocolPrerequisite(
                    "transition_corrupt", "transition control request has duplicate fields"
                )
            value[key] = item
        return value

    try:
        value = json.loads(payload, object_pairs_hook=unique)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ProtocolPrerequisite(
            "transition_corrupt", "transition control request is malformed"
        ) from exc

    def check_depth(item: object, depth: int = 0) -> None:
        if depth > 16:
            raise ProtocolPrerequisite(
                "transition_corrupt", "transition control request exceeds depth 16"
            )
        if isinstance(item, dict):
            for nested in item.values():
                check_depth(nested, depth + 1)
        elif isinstance(item, list):
            for nested in item:
                check_depth(nested, depth + 1)

    check_depth(value)
    return value


def _refusal_response(exc: ProtocolPrerequisite) -> bytes:
    try:
        code = exc.code.encode("ascii")
    except UnicodeEncodeError:
        code = b""
    message = exc.safe_message.encode("utf-8", errors="replace")
    if not 1 <= len(code) <= MAX_REFUSAL_CODE_BYTES:
        code = b"transition_corrupt"
    if not 1 <= len(message) <= MAX_REFUSAL_MESSAGE_BYTES:
        message = b"transition control request was refused"
    return _canonical({
        "accepted": False,
        "prerequisite_code": code.decode("ascii"),
        "message": message.decode("utf-8"),
        "version": 1,
    })


def _read_bounded_json(path: Path, *, unavailable_code: str, unavailable_message: str) -> object:
    """Read one regular JSON authority without following a replaced final path."""

    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    try:
        descriptor = os.open(path, flags)
        try:
            metadata = os.fstat(descriptor)
            if not stat.S_ISREG(metadata.st_mode) or metadata.st_size > MAX_CONTROL_BYTES:
                raise OSError("authority is not a bounded regular file")
            chunks: list[bytes] = []
            remaining = MAX_CONTROL_BYTES + 1
            while remaining:
                chunk = os.read(descriptor, remaining)
                if not chunk:
                    break
                chunks.append(chunk)
                remaining -= len(chunk)
            payload = b"".join(chunks)
            if len(payload) > MAX_CONTROL_BYTES:
                raise OSError("authority exceeds 64 KiB")
        finally:
            os.close(descriptor)
        return json.loads(payload)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        raise ProtocolPrerequisite(unavailable_code, unavailable_message) from exc


class LauncherTransitionServer:
    """One nonblocking Unix socket owned by the lock-holding launcher."""

    def __init__(self, workspace_root: Path) -> None:
        self.workspace_root = Path(workspace_root).resolve()
        self.path = transition_control_path(self.workspace_root)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        try:
            existing = self.path.lstat()
        except FileNotFoundError:
            pass
        else:
            if not stat.S_ISSOCK(existing.st_mode) or existing.st_uid != os.getuid():
                raise ProtocolPrerequisite(
                    "transition_stale_owner", "transition control path is not a stale owner socket"
                )
            self.path.unlink()
        self.socket = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        try:
            self.socket.bind(str(self.path))
            os.chmod(self.path, 0o600)
            self.socket.listen(4)
            self.socket.setblocking(False)
        except BaseException:
            self.socket.close()
            self.path.unlink(missing_ok=True)
            raise

    def _request(self, value: object) -> "LauncherTransitionRequest":
        if not isinstance(value, dict) or value.get("version") != 1:
            raise ProtocolPrerequisite(
                "transition_corrupt", "transition control request is invalid"
            )
        action = value.get("action")
        from cascade.workspace.launcher import LauncherTransitionRequest

        if action == "activate" and set(value) == {
            "version", "action", "prepared_candidate", "authority", "authority_reference"
        }:
            candidate = value["prepared_candidate"]
            if not isinstance(candidate, dict):
                raise ProtocolPrerequisite(
                    "transition_corrupt", "prepared transition candidate is invalid"
                )
            authority_reference = value["authority_reference"]
            if not isinstance(authority_reference, str) or not authority_reference:
                raise ProtocolPrerequisite(
                    "deployment_authority_required", "candidate authority reference is invalid"
                )
            authority_path = Path(authority_reference)
            on_disk_authority = _read_bounded_json(
                authority_path,
                unavailable_code="deployment_authority_required",
                unavailable_message="candidate authority is unavailable",
            )
            if on_disk_authority != value["authority"]:
                raise ProtocolPrerequisite(
                    "deployment_authority_required", "candidate authority changed before delivery"
                )
            return LauncherTransitionRequest(
                cast(PreparedCandidate, candidate),
                authority=value["authority"],
                authority_reference=Path(authority_reference).resolve(),
            )
        if action == "resume" and set(value) == {"version", "action", "request_id"}:
            record = read_supervisor_transition(self.workspace_root)
            if record is None or record["request_id"] != value["request_id"]:
                raise ProtocolPrerequisite(
                    "request_identity_conflict", "persisted transition request is unavailable"
                )
            if record["stage"] == "admission_acknowledged":
                raise ProtocolPrerequisite(
                    "request_already_completed", "the activation request is already complete"
                )
            authority_path = Path(record["authority_reference"])
            authority = _read_bounded_json(
                authority_path,
                unavailable_code="deployment_authority_required",
                unavailable_message="current signed activation authority is required",
            )
            return LauncherTransitionRequest(
                record["candidate"],
                authority=authority,
                authority_reference=authority_path.resolve(),
                resume=True,
            )
        if action == "recover" and set(value) == {"version", "action", "request_id"}:
            record = read_supervisor_transition(self.workspace_root)
            if record is None or record["request_id"] != value["request_id"]:
                raise ProtocolPrerequisite(
                    "request_identity_conflict", "persisted transition request is unavailable"
                )
            recipe = record["last_working_recipe"]
            if recipe is None:
                raise ProtocolPrerequisite(
                    "rollback_authority_required", "no verified working recipe is retained"
                )
            authority = _read_bounded_json(
                Path(recipe["authority_reference"]),
                unavailable_code="rollback_authority_required",
                unavailable_message="current recovery authority is unavailable",
            )
            recovery_id = "recovery-" + hashlib.sha256(
                record["request_id"].encode("ascii")
            ).hexdigest()[:24]
            candidate = prepare_candidate(
                self.workspace_root,
                request_id=recovery_id,
                recipe_path=Path(recipe["reference"]),
                recovery=True,
            )
            return LauncherTransitionRequest(
                candidate,
                authority=authority,
                recovery_from_request_id=record["request_id"],
                authority_reference=Path(recipe["authority_reference"]).resolve(),
            )
        raise ProtocolPrerequisite(
            "transition_corrupt", "transition control action is invalid"
        )

    def poll(self) -> "LauncherTransitionRequest | None":
        try:
            connection, _ = self.socket.accept()
        except BlockingIOError:
            return None
        with connection:
            connection.settimeout(5.0)
            try:
                chunks: list[bytes] = []
                total = 0
                while True:
                    chunk = connection.recv(min(65536, MAX_CONTROL_BYTES + 1 - total))
                    if not chunk:
                        break
                    chunks.append(chunk)
                    total += len(chunk)
                    if total > MAX_CONTROL_BYTES:
                        raise ProtocolPrerequisite(
                            "transition_corrupt",
                            "transition control request exceeds 64 KiB",
                        )
                request = self._request(_decode(b"".join(chunks)))
            except ProtocolPrerequisite as exc:
                connection.sendall(_refusal_response(exc))
                return None
            connection.sendall(b'{"accepted":true,"version":1}')
            return request

    def close(self) -> None:
        self.socket.close()
        self.path.unlink(missing_ok=True)


def submit_launcher_transition(workspace_root: Path, request: dict[str, object]) -> None:
    """Deliver one exact request to the running launcher; completion is journaled."""

    payload = _canonical(request)
    client = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    try:
        client.settimeout(30.0)
        client.connect(str(transition_control_path(workspace_root)))
        client.sendall(payload)
        client.shutdown(socket.SHUT_WR)
        response = client.recv(1024)
    except (OSError, TimeoutError) as exc:
        raise ProtocolPrerequisite(
            "transition_stale_owner", "running launcher transition control is unavailable"
        ) from exc
    finally:
        client.close()
    try:
        result = _decode(response)
    except ProtocolPrerequisite as exc:
        raise ProtocolPrerequisite(
            "transition_stale_owner", "launcher returned an invalid transition response"
        ) from exc
    if not isinstance(result, dict) or result.get("version") != 1:
        raise ProtocolPrerequisite(
            "transition_stale_owner", "launcher returned an invalid transition response"
        )
    if result.get("accepted") is True and set(result) == {"accepted", "version"}:
        return
    if (
        result.get("accepted") is False
        and set(result) == {"accepted", "prerequisite_code", "message", "version"}
        and isinstance(result.get("prerequisite_code"), str)
        and isinstance(result.get("message"), str)
        and 1 <= len(result["prerequisite_code"].encode("ascii", errors="ignore"))
        <= MAX_REFUSAL_CODE_BYTES
        and result["prerequisite_code"].isascii()
        and 1 <= len(result["message"].encode("utf-8"))
        <= MAX_REFUSAL_MESSAGE_BYTES
    ):
        raise ProtocolPrerequisite(
            result["prerequisite_code"], result["message"]  # type: ignore[arg-type]
        )
    raise ProtocolPrerequisite(
        "transition_stale_owner", "launcher refused transition control"
    )


__all__ = [
    "LauncherTransitionServer", "submit_launcher_transition", "transition_control_path"
]
