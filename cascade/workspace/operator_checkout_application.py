"""Apply a privately rehearsed checkout on the original decision action."""

from __future__ import annotations

import ctypes
import fcntl
import json
import os
import select
import stat
import subprocess
import tempfile
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass
from pathlib import Path

from cascade.board.errors import GitError, SchemaError
from cascade.task.action_recovery import (
    ActionRecoveryUnavailable, _actions, _read_payload, _write_payload,
)
from cascade.task.lifecycle_lock import lifecycle_root, task_lifecycle_lock
from cascade.task.operator_decisions import current_request, decision_owner
from cascade.workspace.errors import WorkspaceError
from cascade.workspace.integration_worktree import locate_trunk
from cascade.watchdog.config import ConfigError

from .operator_checkout_recovery import (
    CheckoutRecoveryHold, _BUDGET, _ENTRY_LIMIT, _check_rehearsal_target, _copy_objects,
    _digest, _encode, _git, _git_path, _load, _oid, _owner, _path_collisions, _read_file,
    _require_no_git_operation, _require_path, _snapshot, _storage, _sync_directory, _tree,
    _working, rehearse_operator_checkout,
)

REVIEW_PREFLIGHT = "epic_review_preflight"
VERIFIED_CLOSEOUT = "epic_verified_closeout"
_APPLY_CHOICE = "apply_checkout_rehearsal"


@dataclass(frozen=True)
class CheckoutApplicationResult:
    status: str
    capture_id: str
    rehearsal_id: str
    prerequisite: str = ""

    @property
    def recovery_ref(self) -> str | None:
        if self.capture_id:
            return f"checkout:{self.capture_id}:{self.rehearsal_id}".rstrip(":")
        return None


def checkout_application_evidence(gate: str, capture_id: str, rehearsal_id: str) -> str:
    """Identity for the shared decision's presentation and exact local-apply choice."""
    return f"checkout:{gate}:{capture_id}:{rehearsal_id}"


@contextmanager
def operator_trunk_writer(root: Path):
    """Serialize Cascade trunk writers across processes, per Git common directory."""
    common = _git(root, "rev-parse", "--path-format=absolute", "--git-common-dir")
    lock = Path(os.fsdecode(common.rstrip(b"\n"))) / "cascade-operator-trunk.lock"
    fd = os.open(lock, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield
    finally:
        os.close(fd)


def _applications(action: dict) -> dict:
    return action.get("checkout_applications", {})


def _application_request(payload: dict, owner_id: str, gate: str, target: str | None):
    prefix = f"checkout:{gate}:"
    candidates = []
    pending = []
    for action in _actions(payload).values():
        if decision_owner(action) != owner_id:
            continue
        for row in action.get("operator_requests", {}).values():
            request = row["request"]
            ref = request["evidence_ref"]
            if not ref.startswith(prefix):
                continue
            capture_id, separator, rehearsal_id = ref[len(prefix):].partition(":")
            if not separator or any(
                len(value) != 64 or any(char not in "0123456789abcdef" for char in value)
                for value in (capture_id, rehearsal_id)
            ):
                continue
            intent = _applications(action).get(request["request_id"])
            # Once settled, the local receipt is historical for other targets
            # and no longer gives the answer authority to write.
            if intent and intent.get("state") in {"intent", "waiting"} and not row.get("checkout_stale"):
                pending.append((action, row, capture_id, rehearsal_id))
            if current_request(action, row) and (
                not intent or intent.get("state") != "applied" or intent.get("target") == target
            ):
                candidates.append((action, row, capture_id, rehearsal_id))
    if len(candidates) > 1 or len(pending) > 1:
        _, _, capture_id, rehearsal_id = (pending or candidates)[0]
        raise CheckoutRecoveryHold("ambiguous_checkout_authority", capture_id)
    if pending and candidates and pending[0][0]["action_id"] != candidates[0][0]["action_id"]:
        raise CheckoutRecoveryHold("unsettled_checkout_application", pending[0][2])
    return (candidates or pending or [None])[0]


def _remember(payload: dict, action: dict, row: dict, intent: dict, root: Path) -> None:
    # Keep application readback on the exact decision generation. Updating
    # descriptive action metadata would itself advance its incident generation.
    request_id = row["request"]["request_id"]
    records = action.setdefault("checkout_applications", {})
    if intent["state"] == "intent":
        gate_prefix = intent["evidence_ref"].rsplit(":", 2)[0] + ":"
        for previous_id, previous in records.items():
            if (previous_id != request_id and previous["evidence_ref"].startswith(gate_prefix)
                    and previous["state"] in {"intent", "waiting"}):
                previous.update(state="superseded", superseded_by=request_id)
    records[request_id] = intent.copy()
    payload["actions"][action["action_id"]] = action
    _write_payload(root, payload)
    _sync_directory(lifecycle_root(root) / ".cascade")


def _remove_own_index_lock(lock: Path, token: Path) -> None:
    if os.path.lexists(lock) and os.path.lexists(token):
        current, saved = lock.lstat(), token.lstat()
        if stat.S_ISREG(current.st_mode) and os.path.samestat(current, saved):
            lock.unlink()


@contextmanager
def _prepare_ref(root: Path, branch: str, before: str, after: str):
    """Git holds the ref and symbolic HEAD locks until commit or pipe EOF."""
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    env["GIT_NO_REPLACE_OBJECTS"] = "1"
    with subprocess.Popen(
        ["git", "-c", "core.hooksPath=/dev/null", "-c", "core.fsync=all",
         "update-ref", "-m", "Cascade operator checkout reconciliation", "--stdin"],
        cwd=root, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL, bufsize=0,
    ) as process:
        def command(data: bytes, reply: bytes) -> None:
            process.stdin.write(data)
            # The exact acknowledged lines are short and emitted by Git.
            received = b""
            while len(received) < len(reply):
                if not select.select([process.stdout], [], [], 10)[0]:
                    raise CheckoutRecoveryHold("git_ref_evidence_unavailable")
                chunk = os.read(process.stdout.fileno(), len(reply) - len(received))
                if not chunk:
                    raise CheckoutRecoveryHold("git_ref_busy_or_changed")
                received += chunk
            if received != reply:
                raise CheckoutRecoveryHold("git_ref_evidence_unavailable")

        try:
            command(b"start\n", b"start: ok\n")
            cmd = f"update refs/heads/{branch} {after} {before}\nprepare\n"
            command(os.fsencode(cmd), b"prepare: ok\n")
            yield lambda: command(b"commit\n", b"commit: ok\n")
        finally:
            process.stdin.close()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


def _fresh_checkout(root, manifest, paths, *, token=None):
    inspection = _check_rehearsal_target(root, manifest, paths, index_token=token)
    ref = os.fsencode(f"refs/heads/{manifest['branch']}")
    expected = os.fsencode(f"{manifest['target']}\t") + ref
    if _git(root, "ls-remote", "--exit-code", "--refs", manifest["remote"],
            os.fsdecode(ref)).rstrip(b"\n") != expected:
        raise CheckoutRecoveryHold("target_changed")
    head = _oid(root, "rev-parse", "HEAD")
    if head != inspection.local_sha or _git(root, "symbolic-ref", "HEAD").rstrip(b"\n") != ref:
        raise CheckoutRecoveryHold("checkout_changed")
    state, _ = _snapshot(root, head, index_token=token)
    if (_oid(root, "rev-parse", "HEAD") != head
            or _git(root, "symbolic-ref", "HEAD").rstrip(b"\n") != ref):
        raise CheckoutRecoveryHold("checkout_changed")
    return inspection, state


def _candidate_files(repository: Path, tree: dict, overrides: dict, destination: Path, before: dict) -> dict:
    expected = {}
    remaining = _BUDGET
    objects = "".join(oid + "\n" for _, oid in tree.values()).encode("ascii")
    sizes = _git(repository, "cat-file", "--batch-check", data=objects, private=True).splitlines()
    if len(sizes) != len(tree) or any(len(row.split()) != 3 for row in sizes):
        raise CheckoutRecoveryHold("rehearsal_unproved")
    if sum(int(row.split()[2]) for row in sizes) > remaining:
        raise CheckoutRecoveryHold("application_limit")
    with tempfile.TemporaryFile(dir=destination) as stream:
        _git(repository, "cat-file", "--batch", data=objects, private=True, stdout=stream)
        stream.seek(0)
        for path, (git_mode, oid) in tree.items():
            name, kind, length = stream.readline(128).split()
            size = int(length)
            if name != oid.encode("ascii") or kind != b"blob" or not 0 <= size <= remaining:
                raise CheckoutRecoveryHold("rehearsal_unproved")
            data = stream.read(size)
            if len(data) != size or stream.read(1) != b"\n":
                raise CheckoutRecoveryHold("rehearsal_unproved")
            remaining -= size
            symlink = git_mode == "120000"
            permissions = 0o777 if symlink else overrides.get(path, 0o755 if git_mode == "100755" else 0o644)
            mode = (stat.S_IFLNK if symlink else stat.S_IFREG) | permissions
            expected[path] = [mode, _digest(data)]
            if expected[path] == before.get(path):
                continue
            target = destination / _digest(os.fsencode(path))
            if symlink:
                target.symlink_to(os.fsdecode(data))
            else:
                with target.open("wb") as output:
                    os.fchmod(output.fileno(), permissions)
                    output.write(data)
                    output.flush()
                    os.fsync(output.fileno())
    return expected


@contextmanager
def _parent_fd(root: Path, path: str, *, create: bool = False):
    parts = _require_path(path)
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    with ExitStack() as stack:
        fd = os.open(root, flags)
        stack.callback(os.close, fd)
        for part in parts[:-1]:
            if create:
                try:
                    os.mkdir(part, dir_fd=fd)
                    os.fsync(fd)
                except FileExistsError:
                    pass
            fd = os.open(part, flags, dir_fd=fd)
            stack.callback(os.close, fd)
        yield fd, parts[-1]


def _rename(source_fd, source, destination_fd, destination, *, exchange=False):
    # RENAME_NOREPLACE protects a newly created editor path. RENAME_EXCHANGE
    # preserves the displaced inode even if an editor already has it open.
    rename = getattr(ctypes.CDLL(None, use_errno=True), "renameat2", None)
    if rename is None:
        raise CheckoutRecoveryHold("atomic_rename_unavailable")
    flag = 2 if exchange else 1
    if rename(source_fd, os.fsencode(source), destination_fd, os.fsencode(destination), flag):
        raise OSError(ctypes.get_errno(), "guarded checkout rename failed")
    os.fsync(source_fd)
    os.fsync(destination_fd)


def _material(fd, name):
    entry = _read_file(fd, name, _BUDGET)
    return [entry[0], _digest(entry[1])] if entry is not None else None


def _apply_files(root, directory, prepared, before, expected):
    """Replace only changed entries, retaining displaced bytes under the capture."""
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    with ExitStack() as stack:
        saved_fd = os.open(directory, flags)
        stack.callback(os.close, saved_fd)
        next_fd = os.open(prepared, flags)
        stack.callback(os.close, next_fd)
        for path in sorted(before.keys() | expected.keys()):
            old, new = before.get(path), expected.get(path)
            if old == new:
                continue
            key = _digest(os.fsencode(path))
            with _parent_fd(root, path, create=old is None) as (fd, name):
                if _material(fd, name) != old:
                    raise CheckoutRecoveryHold("checkout_changed")
                if old is None:
                    _rename(next_fd, key, fd, name)
                elif new is None:
                    _rename(fd, name, saved_fd, key)
                else:
                    # Move the prepared inode into durable escrow before the
                    # exchange so an interruption cannot orphan displaced work.
                    _rename(next_fd, key, saved_fd, key)
                    _rename(saved_fd, key, fd, name, exchange=True)
                if old is not None and _material(saved_fd, key) != old:
                    raise CheckoutRecoveryHold("concurrent_checkout_write")


def _matches_output(root, observed, state, target, stage, expected, paths, escrow, original):
    if observed.local_sha != target or state["stage"] != stage:
        return False
    if any(path not in expected and item is not None for path, item in state["working"].items()):
        return False
    if _working(root, paths) != {path: expected.get(path) for path in sorted(paths)}:
        return False
    displaced = {
        _digest(os.fsencode(path)): item for path, item in original.items()
        if item is not None and item != expected.get(path)
    }
    return set(os.listdir(escrow)) == displaced.keys() and _working(escrow, set(displaced)) == displaced


def _apply_authorized(root, capture_id, rehearsal_id, request, manifest, intent, remember):
    directory = _storage(root) / capture_id
    repository = directory / "git"
    recovery = directory / ("application-" + _digest(_encode([request["request_id"], rehearsal_id])))
    escrow = recovery / "displaced"
    token = recovery / "index-token"
    index = _git_path(root, "index")
    lock = index.with_name("index.lock")
    # Reclaim only the lock created by this exact application. The common
    # writer lock excludes a live Cascade application using this token.
    if intent:
        _remove_own_index_lock(lock, token)
    prefix = f"refs/cascade/recovery/rehearsal/{rehearsal_id}"
    # Resolve the hash-bound scope and prove the exact three trees again.
    raw = _git(repository, "cat-file", "blob", f"{prefix}/result", private=True)
    if _digest(raw) != rehearsal_id:
        raise CheckoutRecoveryHold("rehearsal_unproved")
    scope = json.loads(raw)["scope"]
    rehearsal = rehearse_operator_checkout(
        root=root, capture_id=capture_id, scope_paths=tuple(scope) if scope is not None else None,
    )
    if rehearsal.rehearsal_id != rehearsal_id or rehearsal.prerequisite:
        raise CheckoutRecoveryHold(rehearsal.prerequisite or "rehearsal_unproved")
    index_tree = rehearsal.index_tree
    working_tree = rehearsal.working_tree
    assert index_tree is not None and working_tree is not None
    original = manifest["state"]
    local, target = manifest["local"], manifest["target"]
    stage = {path: list(entry) for path, entry in _tree(repository, index_tree, private=True).items()}
    tree = _tree(repository, working_tree, private=True)
    before = original["working"]
    paths = before.keys() | tree.keys() | stage.keys()
    present = {path for path, item in before.items() if item is not None}
    if (len(paths) > _ENTRY_LIMIT or _path_collisions(present - tree.keys(), tree.keys() - present)):
        raise CheckoutRecoveryHold("unsupported_checkout_path_transition")
    recovery.mkdir(mode=0o700, exist_ok=True)
    escrow.mkdir(mode=0o700, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".apply-", dir=directory) as temporary:
        prepared = Path(temporary)
        expected = _candidate_files(repository, tree, dict(rehearsal.working_modes), prepared, before)
        if before.get(".cascade/worktrees.json") != expected.get(".cascade/worktrees.json"):
            raise CheckoutRecoveryHold("checkout_would_change_owner_registry")
        fresh, state = _fresh_checkout(root, manifest, set(tree))

        def exact_output():
            return _matches_output(root, fresh, state, target, stage, expected, paths, escrow, before)

        if intent and exact_output():
            return
        if (fresh.local_sha != local or fresh.generation != manifest["inspection_generation"]
                or state != original or os.listdir(escrow)
                or _oid(root, "merge-base", "--all", local, target) != manifest["base"]):
            raise CheckoutRecoveryHold("checkout_changed_or_partial")
        path_map = {
            _digest(os.fsencode(path)): path
            for path in sorted(before.keys() | expected.keys())
            if before.get(path) != expected.get(path)
        }
        with tempfile.NamedTemporaryFile(dir=recovery) as stream:
            stream.write(_encode(path_map))
            stream.flush()
            os.fsync(stream.fileno())
            # A retained map makes displaced editor bytes locatable even
            # when the writer stopped before the first result observation.
            mapping = recovery / "paths.json"
            if mapping.exists():
                if mapping.read_bytes() != _encode(path_map):
                    raise CheckoutRecoveryHold("application_path_map_changed")
            else:
                os.link(stream.name, mapping)
        # Import only the staged object graph. Working-only bytes and original
        # recovery refs stay in the private repository.
        _copy_objects(repository, root, {index_tree})
        scratch_index = recovery / "prepared-index"
        scratch_index.unlink(missing_ok=True)
        _git(root, "-c", "core.splitIndex=false", "-c", "core.fsync=all",
             "read-tree", index_tree, index=scratch_index)
        os.replace(scratch_index, token)
        with token.open("rb") as stream:
            os.fsync(stream.fileno())
        _sync_directory(prepared)
        _sync_directory(escrow)
        _sync_directory(recovery)
        _sync_directory(directory)
        remember("intent")
        os.link(token, lock)
        try:
            with _prepare_ref(root, manifest["branch"], local, target) as update_ref:
                fresh, state = _fresh_checkout(root, manifest, set(tree), token=token)
                if (fresh.local_sha != local or fresh.generation != manifest["inspection_generation"]
                        or state != original
                        or _oid(root, "merge-base", "--all", local, target) != manifest["base"]):
                    raise CheckoutRecoveryHold("checkout_changed_or_partial")
                _apply_files(root, escrow, prepared, before, expected)
                _require_no_git_operation(root, index_token=token)
                if _owner(root, manifest["owner"]["id"]) != manifest["owner"]:
                    raise CheckoutRecoveryHold("registered_owner_changed")
                if not os.path.samestat(lock.lstat(), token.lstat()):
                    raise CheckoutRecoveryHold("git_index_lock_changed")
                update_ref()
                os.replace(lock, index)
                _sync_directory(index.parent)
        finally:
            _remove_own_index_lock(lock, token)
        fresh, state = _fresh_checkout(root, manifest, set(tree))
        if not exact_output():
            raise CheckoutRecoveryHold("checkout_changed_or_partial")


def reconcile_operator_checkout(
    *, root: Path, owner_id: str, gate: str, target_sha: str | None,
    accepted_sha: str | None = None,
) -> CheckoutApplicationResult | None:
    """Join the original action and observe or apply its current exact authorization."""
    trunk = locate_trunk(root)
    capture_id = rehearsal_id = ""
    try:
        with task_lifecycle_lock(root=trunk):
            payload = _read_payload(trunk)
            selected = _application_request(payload, owner_id, gate, target_sha)
            if selected is None:
                return None
            action, row, capture_id, rehearsal_id = selected
            request = row["request"]
            intent = _applications(action).get(request["request_id"])

            def hold(code):
                return CheckoutApplicationResult(
                    "waiting", capture_id, rehearsal_id,
                    f"{code}. Retain local recovery {capture_id} and reconcile the exact checkout generation.",
                )

            if ("checkout_evidence" in request and row.get("checkout_replayed")
                    and (row.get("answer") or {}).get("choice_id") == "leave_checkout_in_place"):
                return hold("Operator chose to leave the checkout in place")
            if "checkout_evidence" in request and not row.get("answer"):
                return hold("Open Review and respond in War Room to choose a local outcome")
            if (not current_request(action, row) or not row.get("queued_at")
                    or ("checkout_evidence" in request and not row.get("checkout_replayed"))
                    or (row.get("answer") or {}).get("choice_id") != _APPLY_CHOICE):
                return hold("Await current authorization to apply the exact local rehearsal")
            if intent and intent["state"] == "waiting":
                return hold(intent["reason"])
            if intent and intent["state"] == "superseded":
                return hold("Use the successor checkout decision")
            if intent and intent["state"] == "applied":
                return CheckoutApplicationResult("applied", capture_id, rehearsal_id)
            with operator_trunk_writer(trunk):
                manifest = _load(_storage(trunk) / capture_id, capture_id)
                if (manifest["owner"]["id"] != owner_id or manifest["original_gate"] != gate
                        or manifest["target"] != target_sha or manifest["accepted"] != accepted_sha
                        or manifest["objective"] != request["objective"]):
                    return hold("Checkout authority has changed")
                if intent and intent["dispatch_id"] != row["dispatch_id"]:
                    return hold("Checkout answer identity has changed")

                def remember(state, reason=None):
                    _remember(payload, action, row, {
                        "state": state, "reason": reason, "target": manifest["target"],
                        "dispatch_id": row["dispatch_id"], "evidence_ref": request["evidence_ref"],
                    }, trunk)

                try:
                    _apply_authorized(trunk, capture_id, rehearsal_id, request, manifest, intent, remember)
                except (GitError, OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
                    code = exc.code if isinstance(exc, CheckoutRecoveryHold) else "checkout_application_unavailable"
                    remember("waiting", code)
                    return hold(code)
                remember("applied")
                return CheckoutApplicationResult("applied", capture_id, rehearsal_id)
    except CheckoutRecoveryHold as exc:
        return CheckoutApplicationResult("waiting", exc.capture_id or capture_id, rehearsal_id, str(exc))
    except (ActionRecoveryUnavailable, ConfigError, GitError, OSError, SchemaError, WorkspaceError,
            ValueError, KeyError, TypeError, AttributeError, subprocess.SubprocessError):
        return CheckoutApplicationResult(
            "waiting", capture_id, rehearsal_id,
            f"Checkout application evidence unavailable. Retain recovery {capture_id or 'records'} and recheck.",
        )
