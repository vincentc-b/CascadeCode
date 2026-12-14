"""Capture and rehearse operator trunk changes in private local Git storage."""

from __future__ import annotations

import hashlib
import json
import os
import re
import stat
import subprocess
import tempfile
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator, Literal

from cascade.board.context import get_project_context
from cascade.board.errors import GitError, SchemaError
from cascade.workspace.branch_synchronization import OperatorTrunkInspection, inspect_operator_trunk
from cascade.workspace.errors import WorkspaceError
from cascade.workspace.integration_worktree import (
    integration_branch,
    integration_worktree_path,
    load_registry_readonly,
    locate_trunk,
)

_ORIGINAL = "refs/cascade/recovery/original"
_TARGET = "refs/cascade/recovery/target"
_INDEX = "refs/cascade/recovery/index"
_BUDGET = 256 * 1024 * 1024
_ENTRY_LIMIT = 50_000
_MERGE_BLOB_LIMIT = 8 * 1024 * 1024
_OPERATION_MARKERS = (
    "index.lock", "MERGE_HEAD", "MERGE_AUTOSTASH", "CHERRY_PICK_HEAD", "REVERT_HEAD",
    "REBASE_HEAD", "rebase-merge", "rebase-apply", "sequencer", "BISECT_START",
)
Entry = tuple[str, str]  # Git mode and object ID
Intent = Literal["already_delivered", "cancelling", "compatible", "unrelated", "conflicting"]


class CheckoutRecoveryHold(GitError):
    """An unproved prerequisite. Codes and recovery IDs are safe to display."""

    def __init__(self, code: str, capture_id: str | None = None):
        self.code = code
        self.capture_id = capture_id
        super().__init__(f"{code}" + (f" (local recovery {capture_id})" if capture_id else ""))


@dataclass(frozen=True)
class CheckoutCapture:
    capture_id: str
    repository: Path
    local_sha: str
    target_sha: str
    merge_base: str
    owner_id: str
    objective: str
    original_gate: str
    branch: str
    remote: str
    inspection_generation: str
    working_generation: str
    index_digest: str

    @property
    def recovery_ref(self) -> str:
        return _ORIGINAL


@dataclass(frozen=True)
class CheckoutRehearsal:
    capture: CheckoutCapture
    rehearsal_id: str
    scope_paths: tuple[str, ...] | None
    intents: tuple[tuple[str, Intent], ...]
    committed_tree: str | None
    index_tree: str | None
    working_tree: str | None
    working_modes: tuple[tuple[str, int], ...]
    prerequisite: str | None


def _git(
    root: Path, *args: str, data: bytes | None = None, index: Path | None = None,
    private: bool = False, stdin=None, stdout=subprocess.PIPE,
) -> bytes:
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    env.update(GIT_NO_REPLACE_OBJECTS="1", GIT_NO_LAZY_FETCH="1")
    if private:
        env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
    if index is not None:
        env["GIT_INDEX_FILE"] = str(index)
    result = subprocess.run(
        ["git", "--no-optional-locks", "-c", "core.hooksPath=/dev/null", *args],
        cwd=root, env=env, input=data, stdin=stdin, stdout=stdout,
        stderr=subprocess.PIPE, timeout=60,
    )
    if result.returncode:
        raise CheckoutRecoveryHold("git_evidence_unavailable")
    return result.stdout or b""


def _git_path(root: Path, name: str) -> Path:
    return root / os.fsdecode(_git(root, "rev-parse", "--git-path", name).rstrip(b"\n"))


def _oid(root: Path, *args: str, private: bool = False) -> str:
    value = _git(root, *args, private=private).strip().decode("ascii")
    if re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", value) is None:
        raise CheckoutRecoveryHold("ambiguous_history")
    return value


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _encode(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(",", ":")).encode("ascii")


def _require_path(path: str) -> tuple[str, ...]:
    parts = tuple(path.split("/"))
    if any(part.lower() in {"", ".", "..", ".git"} for part in parts) or "\0" in path:
        raise CheckoutRecoveryHold("unsupported_path")
    return parts


def _entries(data: bytes, *, tree: bool = False) -> dict[str, Entry]:
    entries = {}
    for row in data.split(b"\0")[:-1]:
        header, name = row.split(b"\t", 1)
        mode, second, third = header.decode("ascii").split()
        path = os.fsdecode(name)
        _require_path(path)
        if mode not in {"100644", "100755", "120000"} or (third != "0" and not tree):
            raise CheckoutRecoveryHold("unsupported_index_or_tree")
        entries[path] = (mode, third if tree else second)
    if len(entries) > _ENTRY_LIMIT:
        raise CheckoutRecoveryHold("capture_limit")
    return entries


def _tree(root: Path, revision: str, *, private: bool = False) -> dict[str, Entry]:
    return _entries(_git(root, "ls-tree", "-rz", revision, private=private), tree=True)


def _paths(data: bytes) -> set[str]:
    return {os.fsdecode(path) for path in data.split(b"\0")[:-1]}


def _read_file(directory: int, path: str, limit: int) -> tuple[int, bytes] | None:
    parts = _require_path(path)
    with ExitStack() as stack:
        for part in parts[:-1]:
            try:
                directory = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=directory)
            except (FileNotFoundError, NotADirectoryError):
                return None
            stack.callback(os.close, directory)
        name = parts[-1]
        try:
            before = os.stat(name, dir_fd=directory, follow_symlinks=False)
        except FileNotFoundError:
            return None
        if stat.S_ISDIR(before.st_mode):
            return None
        if stat.S_ISLNK(before.st_mode):
            data = os.fsencode(os.readlink(name, dir_fd=directory))
        elif stat.S_ISREG(before.st_mode):
            flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
            with os.fdopen(os.open(name, flags, dir_fd=directory), "rb") as stream:
                if os.fstat(stream.fileno()) != before:
                    raise CheckoutRecoveryHold("checkout_changed")
                data = stream.read(limit + 1)
        else:
            raise CheckoutRecoveryHold("unsupported_working_file")
        after = os.stat(name, dir_fd=directory, follow_symlinks=False)
        # Reading may legitimately change atime.
        if (before.st_ino, before.st_dev, before.st_ctime_ns, before.st_mtime_ns) != (
            after.st_ino, after.st_dev, after.st_ctime_ns, after.st_mtime_ns
        ):
            raise CheckoutRecoveryHold("checkout_changed")
        if len(data) > limit:
            raise CheckoutRecoveryHold("capture_limit")
        return before.st_mode, data


def _working(root: Path, paths: set[str], *, blobs: Path | None = None) -> dict:
    if len(paths) > _ENTRY_LIMIT:
        raise CheckoutRecoveryHold("capture_limit")
    result = {}
    remaining = _BUDGET
    directory = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        for path in sorted(paths):
            material = _read_file(directory, path, remaining)
            if material is None:
                result[path] = None
                continue
            mode, data = material
            if mode & (stat.S_ISUID | stat.S_ISGID | stat.S_ISVTX):
                raise CheckoutRecoveryHold("unsupported_working_file")
            remaining -= len(data)
            digest = _digest(data)
            result[path] = [mode, digest]
            if blobs is not None and not (blobs / digest).exists():
                (blobs / digest).write_bytes(data)
    finally:
        os.close(directory)
    return result


def _owner(root: Path, owner_id: str) -> dict:
    project = get_project_context()
    if project is not None and project.target.root != root:
        raise CheckoutRecoveryHold("wrong_product_checkout")
    matches = [entry for entry in load_registry_readonly(root) if entry.work_id == owner_id]
    if len(matches) != 1 or matches[0].kind not in {"epic", "feature"}:
        raise CheckoutRecoveryHold("registered_owner_unavailable")
    entry = matches[0]
    if (entry.branch != integration_branch(entry.kind, owner_id)
            or entry.path != integration_worktree_path(entry.kind, owner_id, trunk=root)
            or _git_path(entry.path, "objects").resolve() != _git_path(root, "objects").resolve()
            or _git(entry.path, "symbolic-ref", "HEAD").rstrip(b"\n")
            != os.fsencode(f"refs/heads/{entry.branch}")):
        raise CheckoutRecoveryHold("registered_owner_unavailable")
    tracking = root if project is None else project.tracking.root
    return {
        "id": owner_id, "tier": entry.kind, "branch": entry.branch,
        "checkout": str(entry.path), "registered_base": entry.base_sha,
        "product": str(root), "tracking": str(tracking),
        "product_key": project.target.repository_key if project else None,
        "tracking_key": project.tracking.repository_key if project else None,
        "git_dir": str(_git_path(root, ".").resolve()),
        "tracking_git_dir": str(_git_path(tracking, ".").resolve()),
    }


def _storage(root: Path, *, create: bool = False) -> Path:
    common = Path(os.fsdecode(_git(root, "rev-parse", "--path-format=absolute", "--git-common-dir").rstrip(b"\n")))
    storage = common.resolve() / "cascade-checkout-recovery"
    if create:
        storage.mkdir(mode=0o700, exist_ok=True)
        _sync_directory(storage.parent)
    info = storage.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.geteuid() or info.st_mode & 0o077:
        raise CheckoutRecoveryHold("private_storage_unavailable")
    return storage


def _observe(root: Path, initial: OperatorTrunkInspection) -> OperatorTrunkInspection:
    observation = inspect_operator_trunk(
        root=root, target=initial.target, expected_remote_sha=initial.remote_sha,
        accepted_sha=initial.accepted_sha,
    )
    _require_eligible_inspection(observation)
    if observation.remote != initial.remote or observation.generation != initial.generation:
        raise CheckoutRecoveryHold("checkout_changed")
    return observation


def _require_eligible_inspection(observation: OperatorTrunkInspection) -> None:
    if observation.operations:
        raise CheckoutRecoveryHold("unsupported_git_operation")
    if observation.reason not in {None, "dirty_checkout", "diverged"}:
        raise CheckoutRecoveryHold(observation.reason)
    if (not observation.local_sha or not observation.remote_sha
            or observation.current_branch != observation.target):
        raise CheckoutRecoveryHold("inspection_unavailable")


def _require_no_git_operation(root: Path, *, index_token: Path | None = None) -> None:
    for marker in _OPERATION_MARKERS:
        path = _git_path(root, marker)
        if os.path.lexists(path):
            if marker == "index.lock" and index_token is not None and path.samefile(index_token):
                continue
            raise CheckoutRecoveryHold("unsupported_git_operation")


def _snapshot(
    root: Path, local: str, *, blobs: Path | None = None, index_token: Path | None = None,
) -> tuple[dict, bytes]:
    _require_no_git_operation(root, index_token=index_token)
    if (_git(root, "rev-parse", "--is-shallow-repository").strip() != b"false"
            or _git(root, "rev-parse", "--shared-index-path").strip()
            or _git(root, "ls-files", "--resolve-undo", "-z")
            or list(_git_path(root, "objects/pack").glob("*.promisor"))
            or _git(root, "for-each-ref", "refs/replace/").strip()
            or os.path.lexists(_git_path(root, "info/grafts"))):
        raise CheckoutRecoveryHold("unsupported_repository_state")
    index = _git_path(root, "index")
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
    with os.fdopen(os.open(index, flags), "rb") as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
            raise CheckoutRecoveryHold("unsupported_index_or_tree")
        index_bytes = stream.read(_BUDGET + 1)
    if len(index_bytes) > _BUDGET:
        raise CheckoutRecoveryHold("capture_limit")
    entries = _entries(_git(root, "ls-files", "--stage", "-z"))
    flags = _git(root, "ls-files", "-v", "-z").split(b"\0")[:-1]
    if any(not row.startswith(b"H ") for row in flags):
        raise CheckoutRecoveryHold("unsupported_index_flags")
    # Intent-to-add entries do not belong to the staged tree.
    diff = ("diff", "--cached", "--raw", "--no-abbrev", "--no-renames", "-z", local)
    if _git(root, *diff, "--ita-visible-in-index") != _git(root, *diff, "--ita-invisible-in-index"):
        raise CheckoutRecoveryHold("unsupported_index_flags")
    untracked = _paths(_git(root, "ls-files", "--others", "--exclude-standard", "-z"))
    working = _working(root, set(_tree(root, local)) | entries.keys() | untracked, blobs=blobs)
    if any(working[path] is None for path in untracked):
        raise CheckoutRecoveryHold("unsupported_untracked_directory")
    # Git's clean projection can differ from physical bytes (for example CRLF
    # conversion). Retain the bytes and bind the paths Git sees as unstaged.
    status = _git(root, "-c", "core.fsmonitor=false", "-c", "core.fileMode=true",
                  "status", "--porcelain=v1", "--no-renames", "--untracked-files=no", "-z")
    unstaged = {os.fsdecode(row[3:]) for row in status.split(b"\0")[:-1] if row[1:2] != b" "}
    return {
        "index_digest": _digest(index_bytes),
        "stage": {path: list(entry) for path, entry in entries.items()},
        "untracked": sorted(untracked), "unstaged": sorted(unstaged),
        "working": working, "working_generation": _digest(_encode(working)), "operations": [],
    }, index_bytes


def _parents(path: str) -> Iterator[str]:
    while "/" in path:
        path = path.rsplit("/", 1)[0]
        yield path


def _path_collisions(left: set[str], right: set[str]) -> set[str]:
    right_parents = {parent for path in right for parent in _parents(path)}
    return {
        path for path in (item.rstrip("/") for item in left)
        if path in right or path in right_parents or any(parent in right for parent in _parents(path))
    }


def _copy_objects(source: Path, repository: Path, objects: set[str]) -> None:
    # Pack explicitly named objects and their closure. No remote, alternates or
    # hardlinks survive in the recovery repository.
    with tempfile.TemporaryFile() as pack:
        _git(source, "pack-objects", "--stdout", "--revs", data="\n".join(sorted(objects)).encode() + b"\n",
             stdout=pack)
        pack.seek(0)
        _git(repository, "index-pack", "--stdin", private=True, stdin=pack)


def _sync_storage(path: Path) -> None:
    for directory, _, files in os.walk(path, topdown=False):
        for filename in files:
            with (Path(directory) / filename).open("rb") as stream:
                os.fsync(stream.fileno())
        _sync_directory(Path(directory))


def _sync_directory(path: Path) -> None:
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def capture_operator_checkout(
    *, root: Path, inspection: OperatorTrunkInspection, owner_id: str,
    objective: str, original_gate: str,
) -> CheckoutCapture:
    """Preserve one exact generation and prove restoration before admitting it."""
    root = locate_trunk(root)
    try:
        if re.fullmatch(r"(?:epic|feat)_[0-9]+(?:_[0-9]+)?", owner_id) is None:
            raise CheckoutRecoveryHold("registered_owner_unavailable")
        if any(not value.strip() or len(value) > 4096 for value in (objective, original_gate)):
            raise CheckoutRecoveryHold("ambiguous_objective")
        _require_eligible_inspection(inspection)
        owner = _owner(root, owner_id)
        _observe(root, inspection)
        local, target = inspection.local_sha, inspection.remote_sha
        assert local is not None and target is not None
        base = _oid(root, "merge-base", "--all", local, target)
        storage = _storage(root, create=True)
        with tempfile.TemporaryDirectory(prefix=".pending-", dir=storage) as temporary:
            pending = Path(temporary)
            repository = pending / "git"
            repository.mkdir()
            blobs = pending / "blobs"
            blobs.mkdir()
            state, index = _snapshot(root, local, blobs=blobs)
            manifest = {
                "version": 1, "owner": owner, "objective": objective, "original_gate": original_gate,
                "branch": inspection.target, "remote": inspection.remote, "local": local,
                "target": target, "accepted": inspection.accepted_sha, "base": base,
                "inspection_generation": inspection.generation,
                "remote_identity": _digest(_git(root, "remote", "get-url", inspection.remote)),
                "state": state,
            }
            content = _encode(manifest)
            capture_id = _digest(content)
            destination = storage / capture_id
            if not destination.exists():
                object_format = _git(root, "rev-parse", "--show-object-format").strip().decode("ascii")
                _git(repository, "init", "--bare", "--template=", f"--object-format={object_format}", private=True)
                _copy_objects(root, repository, {local, target, *(entry[1] for entry in state["stage"].values())})
                for ref, oid in ((_ORIGINAL, local), (_TARGET, target)):
                    _git(repository, "update-ref", ref, oid, private=True)
                (pending / "index").write_bytes(index)
                (pending / "manifest.json").write_bytes(content)
                with _reconstruct(pending, manifest) as checkout:
                    tree = _oid(checkout, "write-tree", private=True)
                    if _tree(repository, tree, private=True) != {
                        path: tuple(entry) for path, entry in state["stage"].items()
                    }:
                        raise CheckoutRecoveryHold("restore_unproved")
                    _git(repository, "update-ref", _INDEX, tree, private=True)
                _sync_storage(pending)
            if (_snapshot(root, local)[0] != state or _owner(root, owner_id) != owner
                    or _digest(_git(root, "remote", "get-url", inspection.remote)) != manifest["remote_identity"]
                    or _oid(root, "rev-parse", "HEAD") != local
                    or _git(root, "symbolic-ref", "HEAD").rstrip(b"\n") != os.fsencode(f"refs/heads/{inspection.target}")):
                raise CheckoutRecoveryHold("checkout_changed")
            _observe(root, inspection)
            _require_no_git_operation(root)
            if not destination.exists():
                try:
                    pending.rename(destination)
                except OSError:
                    if not destination.is_dir():
                        raise
                _sync_directory(storage)
            return open_checkout_capture(root=root, capture_id=capture_id)
    except (OSError, SchemaError, WorkspaceError, ValueError, AttributeError, TypeError, subprocess.SubprocessError) as exc:
        raise CheckoutRecoveryHold("capture_unavailable") from exc
    except GitError as exc:
        if isinstance(exc, CheckoutRecoveryHold):
            raise
        raise CheckoutRecoveryHold("capture_unavailable") from exc


def _load(directory: Path, capture_id: str) -> dict:
    if not stat.S_ISDIR(directory.lstat().st_mode):
        raise CheckoutRecoveryHold("capture_incomplete", capture_id)
    with (directory / "manifest.json").open("rb") as stream:
        content = stream.read(_BUDGET + 1)
    if _digest(content) != capture_id:
        raise CheckoutRecoveryHold("capture_incomplete", capture_id)
    manifest = json.loads(content)
    if manifest["version"] != 1:
        raise CheckoutRecoveryHold("capture_incomplete", capture_id)
    return manifest


@contextmanager
def _reconstruct(directory: Path, manifest: dict) -> Iterator[Path]:
    repository = directory / "git"
    state = manifest["state"]
    present = {name for name, item in state["working"].items() if item is not None}
    if any(parent in present for name in present for parent in _parents(name)):
        raise CheckoutRecoveryHold("restore_unproved")
    index = (directory / "index").read_bytes()
    if _digest(index) != state["index_digest"]:
        raise CheckoutRecoveryHold("restore_unproved")
    with tempfile.TemporaryDirectory(prefix=".restore-", dir=directory.parent) as temporary:
        checkout = Path(temporary) / "checkout"
        _git(repository, "worktree", "add", "--detach", "--no-checkout", str(checkout), manifest["local"], private=True)
        try:
            for name, item in state["working"].items():
                _require_path(name)
                if item is None:
                    continue
                mode, digest = item
                path = checkout / name
                path.parent.mkdir(parents=True, exist_ok=True)
                data = (directory / "blobs" / digest).read_bytes()
                if stat.S_ISLNK(mode):
                    path.symlink_to(os.fsdecode(data))
                else:
                    path.write_bytes(data)
                    path.chmod(stat.S_IMODE(mode))
            index_path = Path(os.fsdecode(_git(checkout, "rev-parse", "--path-format=absolute",
                                               "--git-path", "index", private=True).rstrip(b"\n")))
            index_path.write_bytes(index)
            observed_stage = _entries(_git(checkout, "ls-files", "--stage", "-z", private=True))
            if (_oid(checkout, "rev-parse", "HEAD", private=True) != manifest["local"]
                    or {path: list(entry) for path, entry in observed_stage.items()} != state["stage"]
                    or index_path.read_bytes() != index
                    or _working(checkout, set(state["working"])) != state["working"]):
                raise CheckoutRecoveryHold("restore_unproved")
            # A staged deletion may leave a replacement classified as ignored in
            # the original checkout. The private checkout has no external rules.
            unknown = _paths(_git(checkout, "ls-files", "--others", "-z", private=True))
            physical_untracked = {
                path for path, item in state["working"].items()
                if item is not None and path not in observed_stage
            }
            if unknown != physical_untracked or not set(state["untracked"]) <= unknown:
                raise CheckoutRecoveryHold("restore_unproved")
            yield checkout
        finally:
            _git(repository, "worktree", "remove", "--force", str(checkout), private=True)


@contextmanager
def reconstruct_operator_checkout(*, root: Path, capture_id: str) -> Iterator[tuple[CheckoutCapture, Path]]:
    """Yield the verified original bytes in an isolated, disposable checkout."""
    if re.fullmatch(r"[0-9a-f]{64}", capture_id) is None:
        raise CheckoutRecoveryHold("capture_incomplete")
    try:
        directory = _storage(locate_trunk(root)) / capture_id
        manifest = _load(directory, capture_id)
        repository = directory / "git"
        if (_oid(repository, "rev-parse", _ORIGINAL, private=True) != manifest["local"]
                or _oid(repository, "rev-parse", _TARGET, private=True) != manifest["target"]
                or _oid(repository, "merge-base", "--all", _ORIGINAL, _TARGET, private=True) != manifest["base"]
                or _tree(repository, _INDEX, private=True) != {
                    path: tuple(entry) for path, entry in manifest["state"]["stage"].items()
                }):
            raise CheckoutRecoveryHold("restore_unproved")
        _git(repository, "fsck", "--no-reflogs", "--no-dangling", private=True)
        capture = CheckoutCapture(
            capture_id=capture_id, repository=repository, local_sha=manifest["local"],
            target_sha=manifest["target"], merge_base=manifest["base"], owner_id=manifest["owner"]["id"],
            objective=manifest["objective"], original_gate=manifest["original_gate"],
            branch=manifest["branch"], remote=manifest["remote"],
            inspection_generation=manifest["inspection_generation"],
            working_generation=manifest["state"]["working_generation"],
            index_digest=manifest["state"]["index_digest"],
        )
        with _reconstruct(directory, manifest) as checkout:
            yield capture, checkout
    except CheckoutRecoveryHold as exc:
        raise CheckoutRecoveryHold(exc.code, capture_id) from exc
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        raise CheckoutRecoveryHold("capture_incomplete", capture_id) from exc


def open_checkout_capture(*, root: Path, capture_id: str) -> CheckoutCapture:
    """Reopen a completed capture and verify its independent reconstruction."""
    with reconstruct_operator_checkout(root=root, capture_id=capture_id) as (capture, _):
        return capture


def _blob_id(repository: Path, data: bytes) -> str:
    return _git(repository, "-c", "core.fsync=all", "hash-object", "-w", "--stdin",
                data=data, private=True).strip().decode("ascii")


def _write_tree(repository: Path, index: Path, entries: dict[str, Entry]) -> str:
    index.unlink(missing_ok=True)
    _git(repository, "read-tree", "--empty", private=True, index=index)
    records = b"".join(
        f"{mode} {oid}\t".encode("ascii") + os.fsencode(path) + b"\0"
        for path, (mode, oid) in entries.items()
    )
    _git(repository, "update-index", "-z", "--index-info", data=records, private=True, index=index)
    result = _git(repository, "-c", "core.fsync=all", "write-tree", private=True,
                  index=index).strip().decode("ascii")
    if _tree(repository, result, private=True) != entries:
        raise CheckoutRecoveryHold("rehearsal_unproved")
    return result


def _replay_entry(
    repository: Path, scratch: Path, before: Entry | None, after: Entry | None, onto: Entry | None,
) -> Entry | None:
    if before == after or onto == after:
        return onto
    if onto == before:
        return after
    if not (before and after and onto) or any(entry[0] == "120000" for entry in (before, after, onto)):
        raise CheckoutRecoveryHold("conflicting_intent")
    mode = onto[0] if before[0] == after[0] else after[0]
    if after[1] == onto[1] or before[1] == after[1]:
        return mode, onto[1]
    if before[1] == onto[1]:
        return mode, after[1]
    files = [scratch / name for name in ("target", "base", "local")]
    for file, entry in zip(files, (onto, before, after)):
        size = int(_git(repository, "cat-file", "-s", entry[1], private=True))
        if size > _MERGE_BLOB_LIMIT:
            raise CheckoutRecoveryHold("conflicting_intent")
        data = _git(repository, "cat-file", "blob", entry[1], private=True)
        if len(data) != size or b"\0" in data:
            raise CheckoutRecoveryHold("conflicting_intent")
        file.write_bytes(data)
    try:
        merged = _git(repository, "merge-file", "-p", *(str(file) for file in files), private=True)
    except CheckoutRecoveryHold as exc:
        raise CheckoutRecoveryHold("conflicting_intent") from exc
    return mode, _blob_id(repository, merged)


def _working_entries(directory: Path, state: dict) -> dict[str, Entry]:
    repository = directory / "git"
    object_format = _git(repository, "rev-parse", "--show-object-format", private=True).strip().decode("ascii")
    entries = {}
    for path, item in state["working"].items():
        if item is None:
            continue
        mode, digest = item
        git_mode = "120000" if stat.S_ISLNK(mode) else "100755" if mode & stat.S_IXUSR else "100644"
        data = (directory / "blobs" / digest).read_bytes()
        if _digest(data) != digest:
            raise CheckoutRecoveryHold("restore_unproved")
        git_digest = hashlib.new(object_format, f"blob {len(data)}\0".encode("ascii"))
        git_digest.update(data)
        oid = git_digest.hexdigest()
        if path not in state["stage"] or oid != state["stage"][path][1]:
            _blob_id(repository, data)
        entries[path] = (git_mode, oid)
    return entries


def _committed_paths(repository: Path, local: str, base: str) -> set[str]:
    commits = _git(repository, "rev-list", f"--max-count={_ENTRY_LIMIT + 1}", f"{base}..{local}", private=True)
    if commits.count(b"\n") > _ENTRY_LIMIT:
        raise CheckoutRecoveryHold("capture_limit")
    return _paths(_git(repository, "diff-tree", "--stdin", "-r", "-m", "-z", "--name-only",
                       "--no-commit-id", "--no-renames", data=commits, private=True))


def _rehearse_trees(
    directory: Path, manifest: dict, scope: tuple[str, ...] | None, scratch: Path,
) -> tuple[tuple[tuple[str, Intent], ...], tuple[str, ...], tuple[tuple[str, int], ...], str | None]:
    repository = directory / "git"
    base = _tree(repository, manifest["base"], private=True)
    local = _tree(repository, manifest["local"], private=True)
    target = _tree(repository, manifest["target"], private=True)
    stage = {path: tuple(entry) for path, entry in manifest["state"]["stage"].items()}
    working = _working_entries(directory, manifest["state"])
    history = _committed_paths(repository, manifest["local"], manifest["base"])
    candidates = [target.copy(), target.copy(), target.copy()]
    intents = []
    working_modes = []
    ambiguous = False
    state = manifest["state"]
    unstaged = set(state["unstaged"])
    paths = sorted(base.keys() | local.keys() | stage.keys() | working.keys() | history)
    scoped = set(scope or ())
    for path in paths:
        original = [tree.get(path) for tree in (base, local, stage, working)]
        remote = target.get(path)
        if len(set(original)) == 1 and path not in history:
            continue
        if scope is not None and path not in scoped:
            intents.append((path, "unrelated"))
            continue
        if (original[2] and original[3] and original[2][1] != original[3][1]
                and path not in unstaged):
            # A raw mismatch hidden by Git could be a checkout conversion or
            # stat-cache ambiguity. Neither proves a deliberate edit.
            ambiguous = True
        if original[-1] == original[0]:
            if original[2] != original[3]:
                ambiguous = True
            intents.append((path, "cancelling"))
            continue
        if original[-1] == remote and all(value in {original[0], remote} for value in original):
            if original[1] == remote and original[2] != original[3]:
                ambiguous = True
            intents.append((path, "already_delivered"))
            continue
        onto = remote
        replayed = []
        try:
            for before, after in zip(original, original[1:]):
                onto = _replay_entry(repository, scratch, before, after, onto)
                replayed.append(onto)
        except CheckoutRecoveryHold as exc:
            if exc.code != "conflicting_intent":
                raise
            intents.append((path, "conflicting"))
            continue
        for tree, entry in zip(candidates, replayed):
            if entry is None:
                tree.pop(path, None)
            else:
                tree[path] = entry
        item = state["working"][path] if path in state["working"] else None
        if item is not None and onto and onto[0] == original[3][0] and onto[0] != "120000":
            working_modes.append((path, stat.S_IMODE(item[0])))
        intents.append((path, "compatible"))

    # Path-by-path replay can produce an impossible tree across a file/directory
    # transition. Check every layer before writing any result tree.
    conflicts = {
        item
        for tree in candidates
        for path in tree
        for parent in _parents(path)
        if parent in tree
        for item in (parent, path)
    }
    intents = tuple(
        (path, "conflicting" if path in conflicts else kind) for path, kind in intents
    )
    if conflicts or any(kind == "conflicting" for _, kind in intents):
        return intents, (), (), "conflicting_intent"
    if scope is None:
        return intents, (), (), "objective_scope_required"
    if ambiguous or scoped.difference(path for path, _ in intents):
        return intents, (), (), "ambiguous_intent"
    trees = tuple(_write_tree(repository, scratch / "index", tree) for tree in candidates)
    return intents, trees, tuple(working_modes), None


def _check_rehearsal_target(
    root: Path, manifest: dict, working_paths: set[str], *, index_token: Path | None = None,
) -> OperatorTrunkInspection:
    if _owner(root, manifest["owner"]["id"]) != manifest["owner"]:
        raise CheckoutRecoveryHold("registered_owner_changed")
    observation = inspect_operator_trunk(
        root=root, target=manifest["branch"], expected_remote_sha=manifest["target"],
        accepted_sha=manifest["accepted"],
    )
    _require_eligible_inspection(observation)
    _require_no_git_operation(root, index_token=index_token)
    if (observation.remote != manifest["remote"]
            or _digest(_git(root, "remote", "get-url", observation.remote)) != manifest["remote_identity"]):
        raise CheckoutRecoveryHold("target_changed")
    ignored = _paths(_git(root, "ls-files", "--others", "--ignored", "--exclude-standard", "-z"))
    if _path_collisions(ignored, working_paths):
        raise CheckoutRecoveryHold("ignored_target_collision")
    return observation


def rehearse_operator_checkout(
    *, root: Path, capture_id: str, scope_paths: tuple[str, ...] | None = None,
) -> CheckoutRehearsal:
    """Classify intent and derive three exact candidate trees with private Git."""
    root = locate_trunk(root)
    capture = open_checkout_capture(root=root, capture_id=capture_id)
    directory = capture.repository.parent
    try:
        scope = None if scope_paths is None else tuple(sorted(set(scope_paths)))
        for path in scope or ():
            _require_path(path)
        manifest = _load(directory, capture_id)
        target_paths = set(_tree(capture.repository, manifest["target"], private=True))
        _check_rehearsal_target(root, manifest, target_paths)
        with tempfile.TemporaryDirectory(prefix=".rehearse-", dir=directory.parent) as temporary:
            intents, trees, working_modes, prerequisite = _rehearse_trees(directory, manifest, scope, Path(temporary))
        candidate_paths = set(_tree(capture.repository, trees[-1], private=True)) if trees else set()
        _check_rehearsal_target(root, manifest, target_paths | candidate_paths)
        committed, index, working = trees or (None, None, None)
        result_bytes = _encode({
            "capture": capture_id, "scope": scope, "intents": intents,
            "trees": trees, "working_modes": working_modes, "prerequisite": prerequisite,
        })
        receipt = _blob_id(capture.repository, result_bytes)
        rehearsal_id = _digest(result_bytes)
        prefix = f"refs/cascade/recovery/rehearsal/{rehearsal_id}"
        refs = [(f"{prefix}/result", receipt)]
        if trees:
            refs.extend((f"{prefix}/{name}", tree) for name, tree in zip(("committed", "index", "working"), trees))
        transaction = "".join(f"update {ref} {oid}\n" for ref, oid in refs).encode("ascii")
        _git(capture.repository, "-c", "core.fsync=all", "update-ref", "--stdin", data=transaction, private=True)
        return CheckoutRehearsal(
            capture, rehearsal_id, scope, intents, committed, index, working, working_modes, prerequisite,
        )
    except CheckoutRecoveryHold as exc:
        raise CheckoutRecoveryHold(exc.code, capture_id) from exc
    except (GitError, OSError, SchemaError, WorkspaceError, ValueError, AttributeError, TypeError,
            subprocess.SubprocessError) as exc:
        raise CheckoutRecoveryHold("rehearsal_unavailable", capture_id) from exc
