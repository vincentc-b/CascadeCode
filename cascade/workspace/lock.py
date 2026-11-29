"""One supervisor process per workspace root (file lock under ``.cascade/``)."""

from __future__ import annotations

import fcntl
import os
import stat
from pathlib import Path
from typing import TextIO

from cascade.board.context import resolve_root
from cascade.workspace.errors import WorkspaceError

_LOCK_NAME = "supervisor.lock"


class SupervisorLock:
    """Exclusive flock on ``.cascade/supervisor.lock``. Released on ``release()`` or context exit."""

    def __init__(self, root: Path) -> None:
        self._root = resolve_root(root)
        self._path = self._root / ".cascade" / _LOCK_NAME
        self._handle = None
        self._owner_pid: int | None = None

    @property
    def path(self) -> Path:
        return self._path

    @property
    def held(self) -> bool:
        """Whether this object still owns an open locked file description."""

        return self._handle is not None and self._owner_pid == os.getpid()

    def acquire(self, *, blocking: bool = True) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        handle = self._path.open("a+", encoding="utf-8")
        flags = fcntl.LOCK_EX
        if not blocking:
            flags |= fcntl.LOCK_NB
        try:
            fcntl.flock(handle.fileno(), flags)
        except BlockingIOError as exc:
            handle.close()
            raise WorkspaceError(
                f"supervisor already running for workspace {self._root} "
                f"(lock {self._path}); stop the other cascade up process first"
            ) from exc
        handle.seek(0)
        handle.truncate()
        handle.write(f"pid={__import__('os').getpid()}\n")
        handle.flush()
        self._handle = handle
        self._owner_pid = os.getpid()

    @classmethod
    def adopt_inherited(
        cls,
        root: Path,
        fd: int,
        *,
        expected_device: int,
        expected_inode: int,
    ) -> SupervisorLock:
        """Adopt the exact locked open description received across ``execve``.

        This deliberately does not open the lock path or call ``flock``.  The
        descriptor and its on-disk name must identify the same regular file as
        the pre-exec fence; otherwise the successor refuses the handoff.
        """

        lock = cls(root)
        try:
            descriptor = os.fstat(fd)
            named = lock.path.stat()
            fcntl.fcntl(fd, fcntl.F_GETFD)
        except OSError as exc:
            raise WorkspaceError("inherited supervisor lock is unavailable") from exc
        identity = (descriptor.st_dev, descriptor.st_ino)
        if (
            not stat.S_ISREG(descriptor.st_mode)
            or identity != (expected_device, expected_inode)
            or identity != (named.st_dev, named.st_ino)
        ):
            raise WorkspaceError("inherited supervisor lock identity changed")
        try:
            handle: TextIO = os.fdopen(fd, "a+", encoding="utf-8", closefd=True)
        except OSError as exc:
            raise WorkspaceError("inherited supervisor lock cannot be adopted") from exc
        lock._handle = handle
        lock._owner_pid = os.getpid()
        os.set_inheritable(fd, False)
        return lock

    def fileno(self) -> int:
        if self._handle is None:
            raise RuntimeError("SupervisorLock is not held")
        return self._handle.fileno()

    def release(self) -> None:
        if self._handle is None:
            return
        self._handle.close()
        self._handle = None
        self._owner_pid = None

    def __enter__(self) -> SupervisorLock:
        self.acquire()
        return self

    def __exit__(self, *_exc: object) -> None:
        self.release()
