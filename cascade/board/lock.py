"""Process lock shared by board commits and the watchdog.

Re-entrant so write_doc, move_doc, and commit_paths can nest inside dispatch.
Boot hooks run only after the caller releases this lock.
"""

from __future__ import annotations

import fcntl
import threading
import time
from contextlib import contextmanager
from contextvars import ContextVar

process_lock = threading.RLock()


class ProjectionBusy(Exception):
    """A board read could not acquire a shared resource promptly."""


_projection_wait = ContextVar[float | None]("projection_wait", default=None)


@contextmanager
def bounded_projection(wait: float):
    """Limit each lock acquisition in this read, including nested helpers."""
    token = _projection_wait.set(wait)
    try:
        yield
    finally:
        _projection_wait.reset(token)


@contextmanager
def projection_lock(lock=process_lock):
    wait = _projection_wait.get()
    if wait is None:
        with lock:
            yield
        return
    if not lock.acquire(timeout=wait):
        raise ProjectionBusy
    try:
        yield
    finally:
        lock.release()


def projection_deadline(deadline: float | None = None) -> float | None:
    wait = _projection_wait.get()
    if wait is None:
        return deadline
    limit = time.monotonic() + wait
    return limit if deadline is None else min(deadline, limit)


def lock_timeout(message: str) -> Exception:
    if _projection_wait.get() is not None:
        return ProjectionBusy(message)
    return TimeoutError(message)


def acquire_file_lock(fd: int, mode: int, deadline: float | None = None) -> None:
    deadline = projection_deadline(deadline)
    if deadline is None:
        fcntl.flock(fd, mode)
        return
    while True:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise lock_timeout("file lock deadline is exhausted")
        try:
            fcntl.flock(fd, mode | fcntl.LOCK_NB)
            return
        except BlockingIOError:
            time.sleep(min(0.005, remaining))
