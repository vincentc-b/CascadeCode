"""Process-local invalidations for the supervised project's board.

Writers never wait for readers or send lifecycle data. A full socket already
holds a wakeup. Revisions allow clients to skip an already rendered change.
"""
from contextlib import contextmanager
import socket
import threading

_lock = threading.Lock()
_listeners: set[socket.socket] = set()
_generation = 0


def generation() -> int:
    with _lock:
        return _generation


def board_changed() -> None:
    global _generation
    with _lock:
        _generation += 1
        for writer in _listeners:
            try:
                writer.send(b".")
            except OSError:
                pass  # Pending wakeup or disconnected listener.


@contextmanager
def subscribe():
    reader, writer = socket.socketpair()
    with reader, writer:
        writer.setblocking(False)
        with _lock:
            _listeners.add(writer)
        try:
            yield reader
        finally:
            with _lock:
                _listeners.remove(writer)
