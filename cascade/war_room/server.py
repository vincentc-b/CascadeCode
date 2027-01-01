"""Loopback HTTP server for the War Room read and human-dispatch API.

Operator entry for War Room + watchdog is ``cascade up`` (see ``cascade.workspace.up``).
This module's ``__main__`` remains a read-only dev shortcut (HTTP only, no watchdog).

Ask-Boss enqueue (``POST /api/ask_boss_dispatch``): appends to queue dest ``boss``
with event type ``BossDispatchRequested``; does not call ``dispatch_*``.
"""

from __future__ import annotations

import gzip
import json
import logging
import mimetypes
import re
import select
import socket
import sys
import threading
import time
import urllib.parse
import uuid
from datetime import datetime, timezone
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import TYPE_CHECKING, Any, Callable, Mapping

from cascade.board_changes import board_changed
from cascade.agent.activation_readiness import (
    ActivationReadinessError,
    ActivationSelection,
    resolve_activation_selection,
)
from cascade.agent.discovery.inventory import get_provider_inventory
from cascade.board.errors import NotFound
from cascade.board.types import BoardIndex, MODEL_PREFERENCE_ROLES, WorkDoc
from cascade.workspace.doc_root import read_doc_resolved
from cascade.workspace.integration_worktree import merged_board, merged_board_snapshot
from cascade.workspace.launcher_protocol import ProtocolPrerequisite
from cascade.boss.epic_complete import EpicCompleteResult, confirm_epic_complete_result
from cascade.boss.graph import install_boss_consumer
from cascade.boss.merge import merge_task_branch
from cascade.boss.orphans import detect_orphans
from cascade.boss.rollup import on_task_merged
from cascade.boss.view import BossView, compute_boss_view
from cascade.epic.boot import install_epic_boot_hook
from cascade.epic.dependency_approvals import AuthenticatedHuman
from cascade.feature.boot import install_feature_boot_hook
from cascade.feature_attention import initialize_feature_attention, read_feature_attention
from cascade.task.boot import install_task_boot_hook
from cascade.epic.wiring import load_epic_tools
from cascade.feature.wiring import load_feature_tools
from cascade.task.wiring import install_task_wiring
from cascade.war_room.attachment import AttachmentState
from cascade.war_room.backlog_priority import (
    BacklogPriority,
    BacklogPriorityError,
    BacklogPriorityStorageError,
    read_backlog_priorities,
    reorder_backlog_features,
)
from cascade.war_room.backlog_epic_priority import (
    BacklogEpicPriority,
    BacklogEpicPriorityError,
    BacklogEpicPriorityStorageError,
    read_backlog_epic_priority,
    reorder_backlog_epics,
)
from cascade.war_room.serialize import (
    board_view_from_index,
    dispatch_result_to_dict,
    epic_review_snapshot_to_dict,
    event_to_dict,
    flight_report_to_dict,
    work_doc_to_dict,
)
from cascade.review import EpicReviewSnapshot
from cascade.workspace.flight import get_cached_flight_report
from cascade.war_room.amendment_routes import (
    amendment_get_path_exists,
    register_amendment_routes,
    try_handle_amendment_get,
    try_handle_amendment_post,
)
from cascade.war_room.brief_inventory_routes import (
    brief_inventory_api_path_exists,
    register_brief_inventory_routes,
)
from cascade.war_room.brief_edit_routes import register_brief_edit_routes
from cascade.war_room.provider_routes import (
    provider_api_path_exists,
    register_provider_routes,
    try_handle_provider_post,
)
from cascade.war_room.health_routes import register_health_routes
from cascade.war_room.feature_attention_routes import (
    attention_projection,
    register_feature_attention_routes,
)
from cascade.war_room.human_auth import (
    HumanIdentityVerifier,
    LocalHumanIdentityVerifier,
    SESSION_COOKIE,
    load_or_create_local_human_verifier,
)
from cascade.war_room.dependency_routes import (
    BOOTSTRAP_REVIEW_PATH,
    INSTALLATION_APPROVAL_PATH,
    PING_TEAM_PATH,
    register_dependency_routes,
)
from cascade.war_room.operator_requests import ANSWER_PATH, register_operator_request_routes
from cascade.war_room.review_routes import REVIEW_REPAIR_PATH, register_review_routes
from cascade.war_room.room_settings_routes import (
    register_room_settings_routes,
    room_settings_api_path_exists,
    try_handle_room_settings_get,
    try_handle_room_settings_post,
)
from cascade.war_room.sidecar_routes import (
    _parse_graph_id_from_chat_path,
    _parse_transcript_path,
    register_sidecar_routes,
)
from cascade.war_room.views import render_plan_page, render_war_room_page
from cascade.comments import section_slug
from cascade.comments.store import comment as post_comment
from cascade.comments.store import (
    CommentNotFound,
    CommentStoreError,
    NotARoot,
    ReopenNotAllowed,
    read_comments,
    reopen_comment,
    reply_comment,
    resolve_comment,
)
from cascade.war_room.serialize import comment_to_dict
from cascade.workspace.kickoff import deferred_kickoffs
from cascade.watchdog import activate_epic, append_event, dispatch_feature, dispatch_task
from cascade.watchdog.types import Event
from cascade.board.errors import BoardError, GitError
from cascade.workspace.errors import WorkspaceError
from cascade.workspace.c4_threads import (
    SemanticThreadAnchor,
    create_semantic_thread,
    read_semantic_threads,
)

_STATIC_DIR = Path(__file__).resolve().parent / "static"
_SKILLS_INVALID = object()
REQUEST_DEADLINE_S = 10.0
BOARD_READ_DEADLINE_S = 45.0
PLAN_PREVIEW_DEADLINE_S = 60.0
TEAM_ACTION_DEADLINE_S = 90.0
EPIC_CLOSE_DEADLINE_S = 60.0
APPROVAL_DEADLINE_S = 60.0
ACTIVATION_DEADLINE_S = 60.0
MAX_CONCURRENT_REQUESTS = 16
HTTP_HANDLER_JOIN_TIMEOUT_S = max(
    EPIC_CLOSE_DEADLINE_S, APPROVAL_DEADLINE_S, ACTIVATION_DEADLINE_S
) + 5.0
DRAIN_RETRY_AFTER_S = 5
_MUTATING_METHODS = frozenset({"POST", "PUT", "PATCH", "DELETE"})

_APPROVAL_POST_PATHS = frozenset(
    {
        "/api/approve_epic_plan",
        "/api/approve_feature",
        BOOTSTRAP_REVIEW_PATH,
        INSTALLATION_APPROVAL_PATH,
        PING_TEAM_PATH,
        REVIEW_REPAIR_PATH,
    }
)

if TYPE_CHECKING:
    from cascade.epic.dependency_runner import BoundedOperationExecutor


def _required_activation_string(body: dict[str, Any], field: str) -> str:
    value = body.get(field)
    if not isinstance(value, str) or not value.strip():
        raise ActivationReadinessError(
            "malformed_selection", "The activation selection is malformed"
        )
    return value.strip()


def _complete_activation_roles(
    value: object, *, allow_empty: bool = False
) -> dict[str, str]:
    required = set(MODEL_PREFERENCE_ROLES)
    if not isinstance(value, dict) or set(value) != required:
        roles = (
            tuple(role for role in MODEL_PREFERENCE_ROLES if role not in value)
            if isinstance(value, dict)
            else MODEL_PREFERENCE_ROLES
        )
        raise ActivationReadinessError(
            "malformed_selection",
            "The activation selection must include every canonical role",
            roles=roles,
        )
    if any(
        not isinstance(item, str) or (not allow_empty and not item.strip())
        for item in value.values()
    ):
        raise ActivationReadinessError(
            "malformed_selection", "The activation role values are malformed"
        )
    return {role: value[role].strip() for role in MODEL_PREFERENCE_ROLES}


def _activation_selection_to_dict(selection: ActivationSelection) -> dict[str, object]:
    return {
        "provider": selection.provider,
        "models": selection.models,
        "reasoning": selection.reasoning,
        "flex_mode": selection.flex_mode,
        "inventory_identity": selection.inventory_identity,
        "configuration_identity": selection.configuration_identity,
        "selection_fingerprint": selection.selection_fingerprint,
    }


def _feature_approval_refusal(
    feature_id: str,
    *,
    code: str,
    message: str,
    approval_state: str,
    affected_work_ids: tuple[str, ...] = (),
) -> dict[str, object]:
    """Build the additive typed refusal contract without changing HTTP policy."""

    return {
        "approval_result": "refused",
        "approval_state": approval_state,
        "approval_explanation": {"code": code, "message": message},
        "affected_work_ids": list(affected_work_ids or (feature_id,)),
        "execution_state": "unknown",
    }


def _feature_approval_refusal_code(exc: Exception) -> str:
    code = getattr(exc, "code", None)
    if isinstance(code, str) and code:
        return code
    if type(exc).__name__ == "ImpactDispositionError":
        return "corrective_plan_refused"
    if isinstance(exc, OSError):
        return "approval_persistence_failed"
    if isinstance(exc, WorkspaceError):
        return "review_context_refused"
    if isinstance(exc, BoardError):
        return "board_refused"
    return "approval_invalid"


def _boss_view_to_dict(view: BossView) -> dict[str, object]:
    return {
        "dispatchable_features": list(view.dispatchable_features),
        "dispatchable_tasks": list(view.dispatchable_tasks),
        "slots_free": view.slots_free,
        "failed_tasks": list(view.failed_tasks),
    }


def _backlog_priority_to_dict(priority: BacklogPriority) -> dict[str, object]:
    return {
        "feature_ids": list(priority.feature_ids),
        "token": priority.token,
    }


def _backlog_epic_priority_to_dict(priority: BacklogEpicPriority) -> dict[str, object]:
    return {"epic_ids": list(priority.epic_ids), "token": priority.token}


def _order_backlog_feature_rows(
    rows: list[dict[str, object]],
    priorities: dict[str, BacklogPriority],
) -> None:
    """Apply each Epic's order without disturbing inter-Epic row positions."""

    positions: dict[str, list[int]] = {}
    for index, row in enumerate(rows):
        parent = row.get("parent")
        if isinstance(parent, str) and parent in priorities:
            positions.setdefault(parent, []).append(index)
    for epic_id, indexes in positions.items():
        by_id = {rows[index].get("id"): rows[index] for index in indexes}
        ordered = [
            by_id[feature_id]
            for feature_id in priorities[epic_id].feature_ids
            if feature_id in by_id
        ]
        for index, row in zip(indexes, ordered):
            rows[index] = row


def _epic_complete_review_state(
    result: EpicCompleteResult,
) -> dict[str, Any] | None:
    """Project a Close result through the same canonical serializer as reads."""

    if result.close_stage is None:
        return None
    snapshot = EpicReviewSnapshot(
        stage=result.close_stage,
        review_url=result.review_url,
        source_branch=result.source_branch,
        target_branch=result.target_branch,
        forge_state=result.forge_state,
        blocker=result.blocker,
    )
    return epic_review_snapshot_to_dict(snapshot)


def assert_loopback_host(host: str) -> str:
    """Return `host` if it is a loopback bind address; otherwise raise ValueError."""

    if host.strip() != "127.0.0.1":
        raise ValueError(
            f"war room server must bind to loopback (127.0.0.1), not {host!r}"
        )
    return host


def _close_payload(epic_id: str, root: Path) -> dict[str, Any]:
    result = confirm_epic_complete_result(epic_id, "human", root=root)
    from cascade.review import epic_review_snapshot

    snapshot = epic_review_snapshot(epic_id, root=root) if result.review_url else None
    review_state = epic_review_snapshot_to_dict(snapshot) if snapshot else _epic_complete_review_state(result)
    if result.ok:
        payload: dict[str, Any] = {"ok": True, "epic_id": epic_id}
        if review_state is not None:
            payload.update(review_state)
        return payload
    from cascade.war_room.branch_sync import actionable_sync_failure_payload

    payload: dict[str, Any] = {
        "ok": False,
        "reason": result.reason or "close_failed",
        "epic_id": epic_id,
    }
    if result.blocker_ids:
        payload["blocker_ids"] = list(result.blocker_ids)
    if review_state is not None:
        payload.update(review_state)
    elif result.review_url:
        # Compatibility for older callers/results that predate close_stage.
        payload["review_url"] = result.review_url
    if result.reason == "open_human_comments":
        payload["plan_url"] = f"/plan/{epic_id}#plan-comments"
    sync_payload = actionable_sync_failure_payload(
        reason=result.reason,
        conflict_paths=result.conflict_paths,
        product_trunk=True,
    )
    for key in ("guidance", "conflict_paths", "merge_aborted"):
        if key in sync_payload:
            payload[key] = sync_payload[key]
    return payload


class WarRoomHTTPServer(ThreadingHTTPServer):
    """HTTPServer scoped to a repo root. One request cannot block the rest."""

    daemon_threads = False
    allow_reuse_address = True
    request_queue_size = 64

    def __init__(
        self,
        server_address: tuple[str, int],
        RequestHandlerClass: type[BaseHTTPRequestHandler],
        *,
        root: Path,
        listen_socket: socket.socket | None = None,
        draining: threading.Event | None = None,
        authenticated_human: AuthenticatedHuman | None = None,
        human_identity_verifier: HumanIdentityVerifier | None = None,
        dependency_executor: BoundedOperationExecutor | None = None,
        health_audit_request: Callable[[], bool | None] | None = None,
        admission_gate: object | None = None,
    ) -> None:
        host, _port = server_address
        if listen_socket is None:
            assert_loopback_host(host)
        else:
            assert_loopback_host(listen_socket.getsockname()[0])
        self.root = Path(root).resolve()
        # Retained as a compatibility input, but deliberately never consulted
        # for authority. A process-wide identity is not request authentication.
        self.authenticated_human = authenticated_human
        self.human_identity_verifier = human_identity_verifier
        self.dependency_executor = dependency_executor
        self.health_audit_request = health_audit_request
        self.admission_gate = admission_gate
        self._listen_socket = listen_socket
        self.feature_attention = None
        self._work_enabled = False
        if admission_gate is None:
            self.enable_work()
        self.attachment = AttachmentState()
        self._request_slots = threading.BoundedSemaphore(MAX_CONCURRENT_REQUESTS)
        self._board_read_lock = threading.Lock()
        self._stream_slots = threading.BoundedSemaphore(4)
        self._stop_streams = threading.Event()
        self._close_lock = threading.Lock()
        self._active_close: dict[str, Any] | None = None
        self._close_jobs: dict[str, dict[str, Any]] = {}
        self._draining = draining if draining is not None else threading.Event()
        self._handler_threads: set[threading.Thread] = set()
        self._handler_threads_lock = threading.Lock()
        self._architecture_scheduler = None
        self._architecture_scheduler_lock = threading.Lock()
        super().__init__(server_address, RequestHandlerClass)

    def start_close(self, epic_id: str) -> dict[str, Any]:
        """Join repeat clicks and track the single worker through server drain."""
        with self._close_lock:
            if self._active_close:
                if self._active_close["epic_id"] == epic_id:
                    return self._active_close
                return {"ok": False, "reason": "close_busy", "busy_epic": self._active_close["epic_id"]}
            job = uuid.uuid4().hex
            receipt = {"running": True, "job": job, "epic_id": epic_id}
            worker = threading.Thread(target=self._run_close, args=(job, epic_id),
                                      name="war-room-close", daemon=False)
            with self._handler_threads_lock:
                if self.is_draining():
                    return {"ok": False, "reason": "updating"}
                self._handler_threads.add(worker)
                try:
                    worker.start()
                except RuntimeError:
                    self._handler_threads.discard(worker)
                    return {"ok": False, "reason": "close_worker_unavailable"}
            self._active_close = self._close_jobs[job] = receipt
            if len(self._close_jobs) > 16:
                del self._close_jobs[next(iter(self._close_jobs))]
            board_changed()
            return receipt

    def _run_close(self, job: str, epic_id: str) -> None:
        result = {"ok": False, "reason": "close_failed", "epic_id": epic_id}
        try:
            result = _close_payload(epic_id, self.root)
        except Exception:
            logging.exception("Epic close failed for %s", epic_id)
        finally:
            with self._close_lock:
                self._close_jobs[job] = result
                self._active_close = None
            board_changed()
            with self._handler_threads_lock:
                self._handler_threads.discard(threading.current_thread())

    def enable_work(self) -> None:
        """Initialize mutating startup/recovery wiring after worker admission."""

        if self._work_enabled:
            return
        # This is the only automatic reconciliation boundary. Board reads stay
        # pure, while a failed/corrupt ledger leaves the server live and exposes
        # an explicit unavailable state to attention consumers.
        self.feature_attention = initialize_feature_attention(self.root)
        install_epic_boot_hook(self.root)
        install_feature_boot_hook(self.root)
        install_task_boot_hook(self.root)
        install_task_wiring(self.root)
        install_boss_consumer(self.root)
        load_epic_tools()
        load_feature_tools()
        self._work_enabled = True

    def architecture_scheduler(self):
        """Return the one bounded browsing renderer owned by this server."""

        from cascade.workspace.c4_scheduler import C4RenderScheduler

        with self._architecture_scheduler_lock:
            if self._architecture_scheduler is None:
                self._architecture_scheduler = C4RenderScheduler(self.root)
            return self._architecture_scheduler

    def server_close(self) -> None:
        self._stop_streams.set()
        board_changed()
        with self._architecture_scheduler_lock:
            scheduler = self._architecture_scheduler
            self._architecture_scheduler = None
        if scheduler is not None:
            scheduler.close()
        super().server_close()

    def is_draining(self) -> bool:
        return self._draining.is_set()

    def snapshot_handler_threads(self) -> list[threading.Thread]:
        """Return a drain-start snapshot of live tracked handlers."""

        with self._handler_threads_lock:
            return [thread for thread in self._handler_threads if thread.is_alive()]

    def join_handler_threads(
        self,
        threads: list[threading.Thread],
        *,
        timeout: float = HTTP_HANDLER_JOIN_TIMEOUT_S,
    ) -> list[str]:
        """Wait for ``threads``; return names of threads still alive at the deadline."""

        deadline = time.monotonic() + timeout
        pending = list(threads)
        abandoned: list[str] = []
        while pending:
            pending = [t for t in pending if t.is_alive()]
            if not pending:
                return abandoned
            now = time.monotonic()
            if now >= deadline:
                for thread in pending:
                    abandoned.append(thread.name)
                    sys.stderr.write(
                        "war room drain: abandoning handler thread "
                        f"{thread.name!r} still alive after {timeout:.0f}s\n"
                    )
                    sys.stderr.flush()
                return abandoned
            for thread in pending:
                thread.join(timeout=min(1.0, max(0.0, deadline - now)))
        return abandoned

    def server_bind(self) -> None:
        if self._listen_socket is not None:
            self.socket = self._listen_socket
            self.server_address = self.socket.getsockname()
            host, port = self.server_address[:2]
            self.server_name = socket.getfqdn(host)
            self.server_port = port
            return
        super().server_bind()

    def process_request(self, request: socket.socket, client_address: tuple[str, int]) -> None:
        """Bound handler work so timed-out clients cannot create unlimited threads."""

        if not self._request_slots.acquire(blocking=False):
            body = b'{"error":"server busy"}'
            response = (
                b"HTTP/1.1 503 Service Unavailable\r\n"
                b"Content-Type: application/json; charset=utf-8\r\n"
                b"Cache-Control: no-store\r\n"
                b"Retry-After: 1\r\n"
                + f"Content-Length: {len(body)}\r\n".encode("ascii")
                + b"Connection: close\r\n\r\n"
                + body
            )
            try:
                request.sendall(response)
            except OSError:
                pass
            self.shutdown_request(request)
            return
        worker = threading.Thread(
            target=self._run_handler_thread,
            args=(request, client_address),
            name="war-room-handler",
            daemon=False,
        )
        with self._handler_threads_lock:
            self._handler_threads.add(worker)
        worker.start()

    def _run_handler_thread(
        self,
        request: socket.socket,
        client_address: tuple[str, int],
    ) -> None:
        current = threading.current_thread()
        try:
            try:
                self.finish_request(request, client_address)
            except Exception:
                self.handle_error(request, client_address)
            finally:
                self.shutdown_request(request)
        finally:
            self._request_slots.release()
            with self._handler_threads_lock:
                self._handler_threads.discard(current)


GetRoute = Callable[["WarRoomRequestHandler"], None]
PostRoute = Callable[["WarRoomRequestHandler", dict[str, Any]], None]


class WarRoomRequestHandler(BaseHTTPRequestHandler):
    """GET/POST router. ``register_*_route`` adds paths for later tasks."""

    server: WarRoomHTTPServer
    # HTTP/1.1 so Expect: 100-continue is answered. Browsers withhold a large
    # POST body (a pasted API token) until they see 100 Continue. HTTP/1.0
    # never sends that, the 10s deadline then closes the socket, and fetch
    # rejects with "Failed to fetch".
    protocol_version = "HTTP/1.1"
    timeout = REQUEST_DEADLINE_S
    _extra_get_routes: dict[str, GetRoute] = {}
    _extra_post_routes: dict[str, PostRoute] = {}

    def log_message(self, format: str, *args: Any) -> None:
        sys.stderr.write(
            "%s [%s] %s\n" % (self.log_date_time_string(), self.address_string(), format % args)
        )
        sys.stderr.flush()

    def handle_expect_100(self) -> bool:
        """Send 100 Continue without the final-response ``Connection: close``.

        ``end_headers`` forces that close so the browser does not idle on
        keep-alive. Applying it to the interim 100 response tells the client
        to drop the socket before the token body is sent.
        """

        self.send_response_only(HTTPStatus.CONTINUE)
        BaseHTTPRequestHandler.end_headers(self)
        return True

    def handle_one_request(self) -> None:
        try:
            self.raw_requestline = self.rfile.readline(65537)
            if len(self.raw_requestline) > 65536:
                self.requestline = ""
                self.request_version = ""
                self.command = ""
                self.path = ""
                self.send_error(HTTPStatus.REQUEST_URI_TOO_LONG)
                return
            if not self.raw_requestline:
                self.close_connection = True
                return
            if not self.parse_request():
                return
            if (
                self.server.is_draining()
                and self.command in _MUTATING_METHODS
            ):
                self._respond_updating()
                return
            mname = "do_" + self.command
            if not hasattr(self, mname):
                self.send_error(
                    HTTPStatus.NOT_IMPLEMENTED,
                    "Unsupported method (%r)" % self.command,
                )
                return
            method = getattr(self, mname)
            method()
            self.wfile.flush()
        except TimeoutError as exc:
            self.log_error("Request timed out: %r", exc)
            self.close_connection = True

    def _respond_updating(self) -> None:
        body = b'{"error":"updating"}'
        self.send_response(HTTPStatus.SERVICE_UNAVAILABLE)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Retry-After", str(DRAIN_RETRY_AFTER_S))
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def handle(self) -> None:
        """Serve one connection, enforcing the deadline for its lifecycle route."""

        started = time.monotonic()
        finished = threading.Event()

        def interrupt() -> None:
            if finished.wait(REQUEST_DEADLINE_S):
                return
            path = getattr(self, "path", "").split("?", 1)[0]
            if getattr(self, "_streaming", False):
                return  # Admitted streams have bounded slots and socket write timeouts.
            deadline = REQUEST_DEADLINE_S
            if getattr(self, "command", "") == "GET" and (
                path == "/api/board" or path.startswith(("/api/doc/", "/api/plan/", "/plan/"))
            ):
                deadline = BOARD_READ_DEADLINE_S
            elif getattr(self, "command", "") == "GET" and path in {"/api/boss_view", "/api/open-reviews"}:
                deadline = 85.0
            elif getattr(self, "command", "") == "POST":
                if path == "/api/confirm_epic_complete":
                    deadline = EPIC_CLOSE_DEADLINE_S
                elif path == "/api/architecture/plan-preview":
                    deadline = PLAN_PREVIEW_DEADLINE_S
                elif path == "/api/activate_epic":
                    deadline = ACTIVATION_DEADLINE_S
                elif path in {
                    "/api/attach", "/api/detach", "/api/retry_task",
                    "/api/open-reviews/recheck", "/api/open-reviews/repair", "/api/open-reviews/resume",
                } or path.startswith("/api/chat/"):
                    deadline = TEAM_ACTION_DEADLINE_S
                elif path in _APPROVAL_POST_PATHS:
                    deadline = APPROVAL_DEADLINE_S
            if deadline > REQUEST_DEADLINE_S and finished.wait(
                deadline - REQUEST_DEADLINE_S
            ):
                return
            self.log_error(
                "deadline exceeded after %.1fs; closing connection",
                deadline,
            )
            try:
                self.connection.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass

        watchdog = threading.Thread(target=interrupt, name="war-room-deadline", daemon=True)
        watchdog.start()
        try:
            super().handle()
        finally:
            finished.set()
            self.log_message(
                "done %s %s %.3fs",
                getattr(self, "command", "-"),
                getattr(self, "path", "-"),
                time.monotonic() - started,
            )

    def do_GET(self) -> None:
        path = self.path.split("?", 1)[0]
        if path.startswith("/api/architecture/"):
            self._handle_architecture_get(path)
            return
        if path in self._exact_get_routes():
            self._exact_get_routes()[path](self)
            return
        transcript_path = _parse_transcript_path(path)
        if transcript_path is not None:
            from cascade.war_room.sidecar_routes import handle_get_transcript

            handle_get_transcript(self, *transcript_path)
            return
        chat_id = _parse_graph_id_from_chat_path(path)
        if chat_id is not None:
            from cascade.war_room.sidecar_routes import handle_get_chat

            handle_get_chat(self, chat_id)
            return
        if path.startswith("/api/doc/"):
            work_id = path.removeprefix("/api/doc/").strip("/")
            if not work_id or "/" in work_id:
                self._json_error(HTTPStatus.NOT_FOUND, "not found")
                return
            if "?" in self.path:
                if urllib.parse.urlsplit(self.path).query != "view=content":
                    self._json_error(HTTPStatus.BAD_REQUEST, "invalid document view")
                    return
                self._handle_plan_resource(work_id, "content")
            else:
                self._handle_doc(work_id)
            return
        if path.startswith("/api/plan/"):
            match = re.fullmatch(r"/api/plan/([^/]+)/(review-state|brief-comparison|design-inventory|design-comparison)", path)
            if not match:
                self._json_error(HTTPStatus.NOT_FOUND, "not found")
                return
            self._handle_plan_resource(*match.groups())
            return
        if path.startswith("/api/comments/"):
            doc_id = path.removeprefix("/api/comments/").strip("/")
            if not doc_id or "/" in doc_id:
                self._json_error(HTTPStatus.NOT_FOUND, "not found")
                return
            self._handle_comments_list(doc_id)
            return
        if path.startswith("/plan/"):
            work_id = path.removeprefix("/plan/").strip("/")
            if not work_id or "/" in work_id:
                self._serve_plan_not_found()
                return
            self._serve_plan_page(work_id)
            return
        if try_handle_amendment_get(self):
            return
        if try_handle_room_settings_get(self):
            return
        if path in ("/", "/war-room"):
            self._serve_war_room_html()
            return
        if path.startswith("/static/"):
            self._serve_static(path.removeprefix("/static/"))
            return
        self._json_error(HTTPStatus.NOT_FOUND, "not found")

    def do_POST(self) -> None:
        # Model turns outlive REQUEST_DEADLINE_S; run them off the request thread.
        with deferred_kickoffs():
            self._do_post()

    def _do_post(self) -> None:
        path = self.path.split("?", 1)[0]
        gate = self.server.admission_gate
        if gate is not None and path != "/api/local_human_session":
            try:
                gate.require()
            except ProtocolPrerequisite as exc:
                code = exc.code
                self._json_response(
                    HTTPStatus.SERVICE_UNAVAILABLE,
                    {"error": "work_admission_required", "prerequisite_code": code},
                )
                return
        chat_id = _parse_graph_id_from_chat_path(path)
        if chat_id is not None:
            body = self._read_json_object()
            if body is None:
                return
            from cascade.war_room.sidecar_routes import handle_post_chat

            handle_post_chat(self, chat_id, body)
            return
        body = self._read_json_object(
            allow_empty=path == "/api/health/audit",
            max_bytes=16 * 1024 if path == ANSWER_PATH else None,
        )
        if body is None:
            return
        if path == "/api/architecture/snapshots":
            self._handle_architecture_snapshot_post(body)
            return
        if path == "/api/local_human_session":
            self._establish_local_human_session(body)
            return
        if try_handle_amendment_post(self, body):
            return
        if try_handle_provider_post(self, body):
            return
        if try_handle_room_settings_post(self, body):
            return
        routes = self._exact_post_routes()
        if path not in routes:
            if self._path_exists_for_get(path):
                self._method_not_allowed()
            else:
                self._json_error(HTTPStatus.NOT_FOUND, "not found")
            return
        routes[path](self, body)

    def _establish_local_human_session(self, body: dict[str, Any]) -> None:
        verifier = self.server.human_identity_verifier
        if not isinstance(verifier, LocalHumanIdentityVerifier) or not verifier.accepts_token(
            body.get("token")
        ):
            self._json_error(HTTPStatus.UNAUTHORIZED, "invalid local human session")
            return
        payload = b'{"ok":true}'
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header(
            "Set-Cookie",
            f"{SESSION_COOKIE}={verifier.token}; Path=/; HttpOnly; SameSite=Strict",
        )
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def do_PUT(self) -> None:
        self._method_not_allowed()

    def do_DELETE(self) -> None:
        self._method_not_allowed()

    def do_PATCH(self) -> None:
        self._method_not_allowed()

    @classmethod
    def _exact_get_routes(cls) -> dict[str, GetRoute]:
        routes = {
            "/api/board-events": lambda h: h._handle_board_events(),
            "/api/local-changes": lambda h: h._handle_local_changes(),
            "/api/board": lambda h: h._handle_board(),
            "/api/task-attempt-evidence": lambda h: h._handle_task_attempt_evidence(),
            "/api/recovery/progress": lambda h: h._handle_recovery_progress(),
            "/api/brief/template": lambda h: h._handle_brief_template(),
            "/api/boss_view": lambda h: h._handle_boss_view(),
            "/api/orphans": lambda h: h._handle_orphans(),
            "/api/flight": lambda h: h._handle_flight(),
        }
        routes.update(cls._extra_get_routes)
        return routes

    @classmethod
    def register_get_route(cls, path: str, handler: GetRoute) -> None:
        """Register a GET handler for an exact path (for task_010+)."""

        cls._extra_get_routes[path] = handler

    @classmethod
    def _exact_post_routes(cls) -> dict[str, PostRoute]:
        routes: dict[str, PostRoute] = {
            "/api/activate_epic": lambda h, b: h._handle_activate_epic(b),
            "/api/dispatch_feature": lambda h, b: h._handle_dispatch_feature(b),
            "/api/dispatch_task": lambda h, b: h._handle_dispatch_task(b),
            "/api/retry_task": lambda h, b: h._handle_retry_task(b),
            "/api/merge_task_branch": lambda h, b: h._handle_merge_task_branch(b),
            "/api/update_integration_branch": lambda h, b: h._handle_update_integration_branch(
                b
            ),
            "/api/ask_boss_dispatch": lambda h, b: h._handle_ask_boss_dispatch(b),
            "/api/confirm_epic_complete": lambda h, b: h._handle_confirm_epic_complete(b),
            "/api/return_epic_to_backlog": lambda h, b: h._handle_return_epic_to_backlog(b),
            "/api/boss_drain": lambda h, b: h._handle_boss_drain(b),
            "/api/comment": lambda h, b: h._handle_comment(b),
            "/api/comment/resolve": lambda h, b: h._handle_comment_resolve(b),
            "/api/comment/reopen": lambda h, b: h._handle_comment_reopen(b),
            "/api/briefs": lambda h, b: h._handle_create_brief(b),
            "/api/sync/pull": lambda h, b: h._handle_sync_pull(b),
            "/api/approve_epic_plan": lambda h, b: h._handle_approve_epic_plan(b),
            "/api/sign_off_epic_plan": lambda h, b: h._handle_sign_off_epic_plan(b),
            "/api/approve_feature": lambda h, b: h._handle_approve_feature(b),
            "/api/architecture/plan-preview": lambda h, b: h._handle_plan_preview(b),
            "/api/reorder_backlog_features": lambda h, b: h._handle_reorder_backlog_features(b),
            "/api/reorder_backlog_epics": lambda h, b: h._handle_reorder_backlog_epics(b),
        }
        routes.update(cls._extra_post_routes)
        return routes

    @classmethod
    def register_post_route(cls, path: str, handler: PostRoute) -> None:
        """Register a POST handler for an exact path (for task_010+)."""

        cls._extra_post_routes[path] = handler

    def _handle_activate_epic(self, body: dict[str, Any]) -> None:
        work_id = self._require_work_id(body, key="work_id")
        if work_id is None:
            return
        try:
            document_revision = _required_activation_string(body, "document_revision")
            inventory_identity = _required_activation_string(body, "inventory_identity")
            configuration_identity = _required_activation_string(
                body, "configuration_identity"
            )
            provider = _required_activation_string(body, "provider")
            models = _complete_activation_roles(body.get("models"))
            reasoning = {
                role: level for role, level in _complete_activation_roles(
                    body.get("reasoning"), allow_empty=True
                ).items() if level
            }
            flex_mode = body.get("flex_mode")
            if not isinstance(flex_mode, bool):
                raise ActivationReadinessError(
                    "malformed_selection", "The activation selection is malformed"
                )
            from cascade.workspace.backlog_snapshot import bind_snapshot_revision

            doc = bind_snapshot_revision(
                read_doc_resolved(work_id, root=self.server.root), trunk=self.server.root
            )
            selection = resolve_activation_selection(
                doc,
                root=self.server.root,
                inventory=get_provider_inventory(),
                provider=provider,
                expected_document_revision=document_revision,
                expected_inventory_identity=inventory_identity,
                expected_configuration_identity=configuration_identity,
                legacy_replacement_models=models,
                legacy_replacement_reasoning=reasoning,
                legacy_replacement_flex_mode=flex_mode,
                selected_models=models,
                selected_reasoning=reasoning,
                selected_flex_mode=flex_mode,
            )
            result = activate_epic(
                work_id,
                "human",
                root=self.server.root,
                accepted_selection=selection,
                expected_document_revision=document_revision,
            )
        except ActivationReadinessError as exc:
            self._json_response(
                HTTPStatus.CONFLICT,
                {"ok": False, "refusal": exc.to_dict()},
            )
            return
        except (BoardError, WorkspaceError, OSError) as exc:
            self._json_error(HTTPStatus.CONFLICT, str(exc))
            return
        payload = dispatch_result_to_dict(result)
        payload["selection"] = _activation_selection_to_dict(selection)
        self._json_response(HTTPStatus.OK, payload)

    def _handle_brief_template(self) -> None:
        from cascade.briefs import brief_template

        try:
            payload = brief_template(
                self.server.root,
                request_path=self.path,
            )
        except (ValueError, OSError) as exc:
            self._json_error(HTTPStatus.BAD_REQUEST, str(exc))
            return
        self._json_response(HTTPStatus.OK, payload)

    def _handle_recovery_progress(self) -> None:
        from cascade.war_room.recovery_progress import (
            RecoveryProgressRequestError,
            RecoveryProgressRevisionChanged,
            read_recovery_progress,
        )

        try:
            query = urllib.parse.parse_qs(
                urllib.parse.urlsplit(self.path).query,
                keep_blank_values=True,
                strict_parsing=True,
            )
        except ValueError as exc:
            self._json_response(
                HTTPStatus.BAD_REQUEST,
                {"error": {"code": "invalid_request", "message": str(exc)}},
            )
            return
        if any(key not in {"work_id", "cursor", "limit"} for key in query):
            self._json_response(
                HTTPStatus.BAD_REQUEST,
                {
                    "error": {
                        "code": "invalid_request",
                        "message": "unknown recovery progress parameter",
                    }
                },
            )
            return
        if (
            len(query.get("work_id", [])) != 1
            or len(query.get("cursor", [])) > 1
            or len(query.get("limit", [])) > 1
        ):
            self._json_response(
                HTTPStatus.BAD_REQUEST,
                {
                    "error": {
                        "code": "invalid_request",
                        "message": "work_id must occur exactly once",
                    }
                },
            )
            return
        work_id = query["work_id"][0]
        cursor = query.get("cursor", [None])[0]
        try:
            limit = int(query.get("limit", ["50"])[0])
            payload = read_recovery_progress(
                self.server.root,
                work_id,
                cursor=cursor,
                limit=limit,
            )
        except (RecoveryProgressRequestError, ValueError) as exc:
            self._json_response(
                HTTPStatus.BAD_REQUEST,
                {"error": {"code": "invalid_request", "message": str(exc)}},
            )
            return
        except RecoveryProgressRevisionChanged as exc:
            self._json_response(HTTPStatus.CONFLICT, exc.to_dict())
            return
        self._json_response(HTTPStatus.OK, payload)

    def _handle_create_brief(self, body: dict[str, Any]) -> None:
        from cascade.briefs import create_brief

        try:
            epic_id, mr = create_brief(self.server.root, body)
        except (ValueError, GitError, OSError) as exc:
            self._json_error(HTTPStatus.BAD_REQUEST, str(exc))
            return
        self._json_response(
            HTTPStatus.CREATED,
            {
                "ok": True,
                "epic_id": epic_id,
                "merge_request_url": mr.url,
                "provider": mr.forge,
            },
        )

    def _handle_sync_pull(self, body: dict[str, Any]) -> None:
        from cascade.automation import sync_briefs

        try:
            payload = sync_briefs(self.server.root, force=True)
        except (ValueError, BoardError, WorkspaceError, OSError) as exc:
            self._json_error(HTTPStatus.CONFLICT, str(exc))
            return
        self._json_response(HTTPStatus.OK, payload)

    def _handle_approve_epic_plan(self, body: dict[str, Any]) -> None:
        epic_id = self._require_work_id(body)
        if epic_id is None:
            return
        from cascade.approvals import ApprovalSelectionError, approve_epic_plan
        from cascade.workspace.architecture_review import ReviewApprovalContext
        from cascade.epic.planning_signoffs import PlanSignOffError
        from cascade.planning_action_dependencies import DependencyActionRefused

        try:
            context = ReviewApprovalContext.from_dict(body["review_context"]) \
                if "review_context" in body else None
            payload = approve_epic_plan(
                epic_id, root=self.server.root, review_context=context
            )
        except ApprovalSelectionError as exc:
            self._json_response(HTTPStatus.CONFLICT, exc.to_dict())
            return
        except DependencyActionRefused as exc:
            self._json_response(
                HTTPStatus.CONFLICT,
                {
                    "ok": False,
                    "code": exc.outcome,
                    "reasons": list(exc.reasons),
                    "error": str(exc),
                    "explanation": exc.explanation,
                },
            )
            return
        except PlanSignOffError as exc:
            self._json_error(HTTPStatus.CONFLICT, str(exc))
            return
        except (ValueError, BoardError, WorkspaceError, OSError) as exc:
            self._json_error(HTTPStatus.CONFLICT, str(exc))
            return
        board_changed()
        self._json_response(HTTPStatus.OK, payload)

    def _handle_sign_off_epic_plan(self, body: dict[str, Any]) -> None:
        from cascade.epic.planning_signoffs import (
            InvalidPlanningRole,
            PlanSignOffError,
            sign_off_epic_plan,
        )

        epic_id = self._require_work_id(body)
        if epic_id is None:
            return
        role = body.get("role")
        plan_revision = body.get("plan_revision")
        if not isinstance(role, str) or not role.strip():
            self._json_error(HTTPStatus.BAD_REQUEST, "missing role")
            return
        if not isinstance(plan_revision, str) or not plan_revision.strip():
            self._json_error(HTTPStatus.BAD_REQUEST, "missing plan_revision")
            return
        try:
            payload = sign_off_epic_plan(
                epic_id,
                role.strip(),  # type: ignore[arg-type]
                plan_revision.strip(),
                root=self.server.root,
                actor="human",
            )
        except InvalidPlanningRole as exc:
            self._json_error(HTTPStatus.FORBIDDEN, str(exc))
            return
        except PlanSignOffError as exc:
            self._json_error(HTTPStatus.CONFLICT, str(exc))
            return
        except (ValueError, BoardError, OSError) as exc:
            self._json_error(HTTPStatus.CONFLICT, str(exc))
            return
        board_changed()
        self._json_response(HTTPStatus.OK, payload)

    def _handle_approve_feature(self, body: dict[str, Any]) -> None:
        feature_id = self._require_work_id(body)
        if feature_id is None:
            return
        from cascade.approvals import (
            ApprovalSelectionError,
            approve_feature,
            canonical_feature_approval_state,
        )
        from cascade.workspace.architecture_review import ReviewApprovalContext
        from cascade.planning_action_dependencies import DependencyActionRefused

        try:
            context = ReviewApprovalContext.from_dict(body["review_context"]) \
                if "review_context" in body else None
            payload = approve_feature(
                feature_id, root=self.server.root, review_context=context,
            )
        except ApprovalSelectionError as exc:
            payload = exc.to_dict()
            payload.update(
                _feature_approval_refusal(
                    feature_id,
                    code=str(payload.get("code") or "provider_preflight_refused"),
                    message=str(payload.get("message") or exc),
                    affected_work_ids=tuple(
                        item.result.work_id for item in exc.failures if item.result.work_id
                    ),
                    approval_state=canonical_feature_approval_state(
                        feature_id, root=self.server.root
                    ),
                )
            )
            self._json_response(HTTPStatus.CONFLICT, payload)
            return
        except DependencyActionRefused as exc:
            self._json_response(
                HTTPStatus.CONFLICT,
                {
                    "ok": False,
                    "code": exc.outcome,
                    "reasons": list(exc.reasons),
                    "error": str(exc),
                    "explanation": exc.explanation,
                    **_feature_approval_refusal(
                        feature_id,
                        code=exc.outcome,
                        message=exc.explanation,
                        affected_work_ids=exc.affected_work_ids,
                        approval_state=canonical_feature_approval_state(
                            feature_id, root=self.server.root
                        ),
                    ),
                },
            )
            return
        except (ValueError, BoardError, WorkspaceError, OSError) as exc:
            code = _feature_approval_refusal_code(exc)
            self._json_response(
                HTTPStatus.CONFLICT,
                {
                    "error": str(exc),
                    **_feature_approval_refusal(
                        feature_id,
                        code=code,
                        message=str(exc),
                        affected_work_ids=tuple(
                            getattr(exc, "affected_work_ids", ())
                        ),
                        approval_state=canonical_feature_approval_state(
                            feature_id, root=self.server.root
                        ),
                    ),
                },
            )
            return
        board_changed()
        self._json_response(HTTPStatus.OK, payload)

    def _handle_dispatch_feature(self, body: dict[str, Any]) -> None:
        work_id = self._require_work_id(body)
        if work_id is None:
            return
        result = dispatch_feature(work_id, "human", root=self.server.root)
        self._json_response(HTTPStatus.OK, dispatch_result_to_dict(result))

    def _handle_dispatch_task(self, body: dict[str, Any]) -> None:
        work_id = self._require_work_id(body)
        if work_id is None:
            return
        skills = self._parse_optional_skills(body)
        if skills is _SKILLS_INVALID:
            return
        result = dispatch_task(work_id, "human", skills=skills, root=self.server.root)
        self._json_response(HTTPStatus.OK, dispatch_result_to_dict(result))

    def _handle_retry_task(self, body: dict[str, Any]) -> None:
        """Resume only the retryable terminal action named by the task row."""

        task_id = self._require_work_id(body)
        if task_id is None:
            return
        try:
            task = read_doc_resolved(task_id, root=self.server.root)
        except NotFound:
            self._json_error(HTTPStatus.NOT_FOUND, f"not found: {task_id}")
            return
        if task.meta.tier != "task" or not task.meta.parent:
            self._json_error(HTTPStatus.BAD_REQUEST, "retry is supported only for child tasks")
            return

        from cascade.feature.recovery import retry_task

        result = retry_task(task_id, feature_id=task.meta.parent, root=self.server.root)
        self._json_response(HTTPStatus.OK, result)

    def _handle_update_integration_branch(self, body: dict[str, Any]) -> None:
        from cascade.war_room.branch_sync import (
            branch_sync_update_to_dict,
            run_branch_sync_update,
            sync_failure_http_status,
        )

        work_id = self._require_work_id(body)
        if work_id is None:
            return
        result = run_branch_sync_update(work_id, root=self.server.root)
        payload = branch_sync_update_to_dict(result, work_id=work_id)
        if result.ok:
            self._json_response(HTTPStatus.OK, payload)
            return
        self._json_response(sync_failure_http_status(result.reason), payload)

    def _handle_merge_task_branch(self, body: dict[str, Any]) -> None:
        from cascade.war_room.branch_sync import (
            lifecycle_merge_failure_payload,
            sync_failure_http_status,
        )

        task_id = self._require_work_id(body)
        if task_id is None:
            return
        from cascade.watchdog.config import read_automation_config

        if read_automation_config(self.server.root).enabled:
            self._json_response(HTTPStatus.CONFLICT, {
                "ok": False, "reason": "automatic_task_delivery",
                "message": "The controller merges validated Tasks after Feature Architect acceptance.",
            })
            return
        result = merge_task_branch(task_id, root=self.server.root)
        if not result.ok:
            status = sync_failure_http_status(result.reason)
            payload = lifecycle_merge_failure_payload(
                reason=result.reason,
                conflict_paths=result.conflict_paths,
                branch=result.branch,
                task_id=task_id,
                refusal_kind=result.refusal_kind,
                detail=result.detail or None,
                owner_action=result.owner_action or None,
                affected_ids=(list(result.affected_ids) if result.affected_ids else None),
                evidence_paths=(
                    list(result.evidence_paths) if result.evidence_paths else None
                ),
            )
            self._json_response(status, payload)
            return
        on_task_merged(task_id, root=self.server.root)
        self._json_response(
            HTTPStatus.OK,
            {
                "ok": True,
                "merge_sha": result.merge_sha,
                "branch": result.branch,
                "task_id": task_id,
            },
        )

    def _handle_confirm_epic_complete(self, body: dict[str, Any]) -> None:
        epic_id = self._require_work_id(body)
        if epic_id is None:
            return
        if body.get("background") is True:
            result = self.server.start_close(epic_id)
            self._json_response(HTTPStatus.ACCEPTED if result.get("running") else HTTPStatus.OK, result)
            return
        self._json_response(HTTPStatus.OK, _close_payload(epic_id, self.server.root))

    def _handle_board_events(self) -> None:
        """Send invalidations only. Subscribers still read the canonical board."""
        from cascade.board_changes import subscribe
        from cascade.war_room.local_changes import board_revision

        server = self.server
        if server.is_draining() or not server._stream_slots.acquire(blocking=False):
            self._json_error(HTTPStatus.SERVICE_UNAVAILABLE, "Live updates busy")
            return
        try:
            with subscribe() as changes:
                self._streaming = True
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Cache-Control", "no-store")
                self.send_header("X-Accel-Buffering", "no")
                self.end_headers()
                send_hint = True
                while not server.is_draining() and not server._stop_streams.is_set():
                    if send_hint:
                        with server._close_lock:
                            active = server._active_close
                        hint = {"revision": board_revision(server.root), "close": active}
                        self.wfile.write(f"data: {json.dumps(hint)}\n\n".encode())
                    else:
                        self.wfile.write(b": keepalive\n\n")
                    self.wfile.flush()
                    ready, _, _ = select.select([changes, self.connection], [], [], 3)
                    if self.connection in ready:
                        return
                    send_hint = changes in ready
                    if send_hint:
                        changes.recv(65536)
        except OSError:
            pass  # Disconnected tab or expired socket write.
        finally:
            server._stream_slots.release()

    def _handle_local_changes(self) -> None:
        from cascade.war_room.local_changes import board_revision

        query = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
        job = query.get("close", [None])[0]
        with self.server._close_lock:
            if job:
                result = self.server._close_jobs.get(job, {"ok": False, "reason": "close_status_expired"})
            else:
                result = {"close": self.server._active_close}
        self._json_response(HTTPStatus.OK, {**result, "revision": board_revision(self.server.root)})

    def _handle_return_epic_to_backlog(self, body: dict[str, Any]) -> None:
        """Return the complete preserved Epic graph through the human command."""

        epic_id = self._require_work_id(body, key="epic_id")
        if epic_id is None:
            return
        request_id = body.get("request_id")
        if not isinstance(request_id, str) or not request_id.strip():
            self._json_error(HTTPStatus.BAD_REQUEST, "missing request_id")
            return
        from cascade.epic.return_command import return_epic_to_backlog

        result = return_epic_to_backlog(
            epic_id, request_id.strip(), actor="human", root=self.server.root
        )
        self._json_response(HTTPStatus.OK, result.to_dict())

    def _handle_boss_drain(self, body: dict[str, Any]) -> None:
        feature_id = body.get("feature_id")
        if not isinstance(feature_id, str) or not feature_id.strip():
            self._json_error(HTTPStatus.BAD_REQUEST, "missing feature_id")
            return
        feature_id = feature_id.strip()
        event = Event(
            type="BossDrainRequested",
            ts=datetime.now(timezone.utc),
            payload={"feature_id": feature_id, "by": "human"},
            dest="boss",
        )
        append_event("boss", event, root=self.server.root)
        self._json_response(
            HTTPStatus.ACCEPTED,
            {"ok": True, "event": event_to_dict(event)},
        )

    def _handle_boss_view(self) -> None:
        from cascade.board.store import board_scan_snapshot

        with board_scan_snapshot():
            board = merged_board(self.server.root)
            with merged_board_snapshot(self.server.root, board):
                view = compute_boss_view(root=self.server.root)
        self._json_response(HTTPStatus.OK, _boss_view_to_dict(view))

    def _handle_orphans(self) -> None:
        records = detect_orphans(root=self.server.root)
        payload = [
            {"kind": record.kind, "work_id": record.work_id, "message": record.message}
            for record in records
        ]
        self._json_response(HTTPStatus.OK, {"orphans": payload})

    def _handle_flight(self) -> None:
        report = get_cached_flight_report(root=self.server.root)
        self._json_response(
            HTTPStatus.OK,
            flight_report_to_dict(report, root=self.server.root),
        )

    def _handle_comment(self, body: dict[str, Any]) -> None:
        doc_id = body.get("doc_id")
        if not isinstance(doc_id, str) or not doc_id.strip():
            self._json_error(HTTPStatus.BAD_REQUEST, "missing doc_id")
            return
        text = body.get("body")
        if not isinstance(text, str) or not text.strip():
            self._json_error(HTTPStatus.BAD_REQUEST, "missing body")
            return
        parent = body.get("parent")
        if parent is not None:
            if not isinstance(parent, str) or not parent.strip():
                self._json_error(HTTPStatus.BAD_REQUEST, "invalid parent")
                return
            try:
                self._authorize_semantic_thread_operation(doc_id.strip(), parent.strip())
                comment_id = reply_comment(
                    doc_id.strip(),
                    parent.strip(),
                    text,
                    author="human",
                    root=self.server.root,
                )
            except CommentNotFound:
                self._json_error(HTTPStatus.NOT_FOUND, "parent not found")
                return
            except WorkspaceError as exc:
                self._json_error(HTTPStatus.CONFLICT, str(exc))
                return
            except CommentStoreError as exc:
                self._json_error(HTTPStatus.BAD_REQUEST, str(exc))
                return
            self._json_response(
                HTTPStatus.ACCEPTED,
                {"ok": True, "comment_id": comment_id},
            )
            return

        semantic_anchor_raw = body.get("semantic_anchor")
        semantic_anchor: SemanticThreadAnchor | None = None
        if semantic_anchor_raw is not None:
            try:
                semantic_anchor = SemanticThreadAnchor.from_dict(semantic_anchor_raw)
            except (TypeError, WorkspaceError) as exc:
                self._json_error(HTTPStatus.BAD_REQUEST, str(exc))
                return
            # Semantic roots are a separate, typed namespace.  In particular,
            # they must never be interpreted as markdown headings or line
            # annotations by the existing plan-comment renderer.
            body["section"] = "semantic-review"
            for field in ("anchor", "line_start", "line_end", "doc_sha", "blocks"):
                if body.get(field) not in (None, []):
                    self._json_error(
                        HTTPStatus.BAD_REQUEST,
                        "semantic comments cannot carry document anchors",
                    )
                    return

        section_raw = body.get("section")
        if not isinstance(section_raw, str) or not section_raw.strip():
            self._json_error(HTTPStatus.BAD_REQUEST, "missing section")
            return
        section = section_slug(section_raw)
        if not section:
            self._json_error(HTTPStatus.BAD_REQUEST, "missing section")
            return
        anchor = body.get("anchor")
        if anchor is not None and not isinstance(anchor, str):
            self._json_error(HTTPStatus.BAD_REQUEST, "invalid anchor")
            return
        blocking = body.get("blocking", False)
        if not isinstance(blocking, bool):
            self._json_error(HTTPStatus.BAD_REQUEST, "invalid blocking")
            return
        line_start = body.get("line_start")
        if line_start is not None and (type(line_start) is not int or line_start < 1):
            self._json_error(HTTPStatus.BAD_REQUEST, "invalid line_start")
            return
        line_end = body.get("line_end")
        if line_end is not None and (type(line_end) is not int or line_end < 1):
            self._json_error(HTTPStatus.BAD_REQUEST, "invalid line_end")
            return
        if line_start is not None and line_end is not None and line_end < line_start:
            self._json_error(HTTPStatus.BAD_REQUEST, "line_end before line_start")
            return
        doc_sha = body.get("doc_sha")
        if doc_sha is not None and not isinstance(doc_sha, str):
            self._json_error(HTTPStatus.BAD_REQUEST, "invalid doc_sha")
            return
        blocks_raw = body.get("blocks")
        blocks: list[str] | None = None
        if blocks_raw is not None:
            if not isinstance(blocks_raw, list) or any(
                not isinstance(item, str) for item in blocks_raw
            ):
                self._json_error(HTTPStatus.BAD_REQUEST, "invalid blocks")
                return
            blocks = list(blocks_raw)
        try:
            if semantic_anchor is not None:
                payload = self._semantic_review_context(doc_id.strip())
                comment_id = create_semantic_thread(
                    payload,
                    semantic_anchor,
                    text,
                    blocking,
                    owner=payload.authorized_owner,
                    author="human",
                    root=self.server.root,
                )
            else:
                comment_id = post_comment(
                    doc_id.strip(),
                    section,
                    text,
                    anchor=anchor,
                    blocking=blocking,
                    line_start=line_start,
                    line_end=line_end,
                    doc_sha=doc_sha,
                    blocks=blocks,
                    semantic_anchor=None,
                    author="human",
                    root=self.server.root,
                    is_attached=self.server.attachment.is_attached,
                )
        except CommentStoreError as exc:
            self._json_error(HTTPStatus.BAD_REQUEST, str(exc))
            return
        except WorkspaceError as exc:
            self._json_error(HTTPStatus.CONFLICT, str(exc))
            return
        self._json_response(
            HTTPStatus.ACCEPTED,
            {"ok": True, "comment_id": comment_id},
        )

    def _handle_comment_resolve(self, body: dict[str, Any]) -> None:
        doc_id = body.get("doc_id")
        if not isinstance(doc_id, str) or not doc_id.strip():
            self._json_error(HTTPStatus.BAD_REQUEST, "missing doc_id")
            return
        comment_id = body.get("comment_id")
        if not isinstance(comment_id, str) or not comment_id.strip():
            self._json_error(HTTPStatus.BAD_REQUEST, "missing comment_id")
            return
        try:
            self._authorize_semantic_thread_operation(
                doc_id.strip(), comment_id.strip()
            )
            resolve_comment(
                doc_id.strip(),
                comment_id.strip(),
                author="human",
                root=self.server.root,
            )
        except CommentNotFound:
            self._json_error(HTTPStatus.NOT_FOUND, "comment not found")
            return
        except NotARoot:
            self._json_error(HTTPStatus.BAD_REQUEST, "NotARoot")
            return
        except CommentStoreError as exc:
            self._json_error(HTTPStatus.BAD_REQUEST, str(exc))
            return
        except WorkspaceError as exc:
            self._json_error(HTTPStatus.CONFLICT, str(exc))
            return
        self._json_response(
            HTTPStatus.ACCEPTED,
            {"ok": True, "comment_id": comment_id.strip()},
        )

    def _handle_comment_reopen(self, body: dict[str, Any]) -> None:
        doc_id = body.get("doc_id")
        comment_id = body.get("comment_id")
        if not isinstance(doc_id, str) or not doc_id.strip():
            self._json_error(HTTPStatus.BAD_REQUEST, "missing doc_id")
            return
        if not isinstance(comment_id, str) or not comment_id.strip():
            self._json_error(HTTPStatus.BAD_REQUEST, "missing comment_id")
            return
        try:
            self._authorize_semantic_thread_operation(doc_id.strip(), comment_id.strip())
            reopen_comment(
                doc_id.strip(), comment_id.strip(), author="human", root=self.server.root
            )
        except CommentNotFound:
            self._json_error(HTTPStatus.NOT_FOUND, "comment not found")
            return
        except (NotARoot, ReopenNotAllowed) as exc:
            self._json_error(HTTPStatus.BAD_REQUEST, str(exc))
            return
        except CommentStoreError as exc:
            self._json_error(HTTPStatus.BAD_REQUEST, str(exc))
            return
        except WorkspaceError as exc:
            self._json_error(HTTPStatus.CONFLICT, str(exc))
            return
        self._json_response(
            HTTPStatus.ACCEPTED,
            {"ok": True, "comment_id": comment_id.strip()},
        )

    def _handle_comments_list(self, doc_id: str) -> None:
        try:
            doc = read_doc_resolved(doc_id, root=self.server.root)
        except NotFound:
            self._json_error(HTTPStatus.NOT_FOUND, f"not found: {doc_id}")
            return
        if doc.meta.tier not in ("epic", "feature"):
            self._json_error(
                HTTPStatus.BAD_REQUEST,
                "comments are supported for epic and feature plans only",
            )
            return
        rows = read_comments(doc_id, root=self.server.root)
        freshness: dict[str, tuple[str, str | None]] = {}
        if any(row.semantic_anchor is not None for row in rows):
            try:
                payload = self._semantic_review_context(doc_id)
                freshness = {
                    thread.id: (thread.freshness, thread.outdated_reason)
                    for thread in read_semantic_threads(
                        payload, owner=payload.authorized_owner, root=self.server.root
                    )
                }
                semantic_root_ids = {
                    row.id for row in rows
                    if row.parent is None and row.semantic_anchor is not None
                }
                if semantic_root_ids != set(freshness):
                    raise WorkspaceError("stored semantic review anchor is invalid")
            except WorkspaceError as exc:
                self._json_error(HTTPStatus.CONFLICT, str(exc))
                return
        projected = []
        for row in rows:
            value = comment_to_dict(row)
            if row.id in freshness:
                value["freshness"], value["outdated_reason"] = freshness[row.id]
            projected.append(value)
        self._json_response(
            HTTPStatus.OK,
            {"doc_id": doc_id, "comments": projected},
        )

    def _semantic_review_context(self, doc_id: str):
        from cascade.war_room.architecture_routes import resolve_review_context

        payload = resolve_review_context(self.server.root, doc_id)
        if payload.owner_work_id != doc_id or not payload.review_unit_id:
            raise WorkspaceError("semantic review context is not active for this work")
        return payload

    def _authorize_semantic_thread_operation(
        self, doc_id: str, comment_id: str
    ) -> None:
        """Apply review ownership to replies and lifecycle changes when semantic."""

        rows = read_comments(doc_id, root=self.server.root)
        by_id = {row.id: row for row in rows}
        row = by_id.get(comment_id)
        if row is None:
            raise CommentNotFound(comment_id)
        seen: set[str] = set()
        while row.parent is not None:
            if row.id in seen:
                raise WorkspaceError("semantic review thread ancestry is invalid")
            seen.add(row.id)
            parent = by_id.get(row.parent)
            if parent is None:
                raise WorkspaceError("semantic review thread parent is missing")
            row = parent
        if row.semantic_anchor is None:
            return
        payload = self._semantic_review_context(doc_id)
        threads = read_semantic_threads(
            payload, owner=payload.authorized_owner, root=self.server.root
        )
        if not any(thread.id == row.id for thread in threads):
            raise WorkspaceError("semantic review thread anchor is invalid")

    def _handle_ask_boss_dispatch(self, body: dict[str, Any]) -> None:
        kind = body.get("kind")
        if kind not in ("feature", "task"):
            self._json_error(HTTPStatus.BAD_REQUEST, "invalid kind")
            return
        work_id = self._require_work_id(body)
        if work_id is None:
            return
        event = Event(
            type="BossDispatchRequested",
            ts=datetime.now(timezone.utc),
            payload={"kind": kind, "id": work_id, "by": "human"},
            dest="boss",
        )
        append_event("boss", event, root=self.server.root)
        self._json_response(
            HTTPStatus.ACCEPTED,
            {"ok": True, "event": event_to_dict(event)},
        )

    def _read_json_object(
        self, *, allow_empty: bool = False, max_bytes: int | None = None
    ) -> dict[str, Any] | None:
        try:
            length = int(self.headers.get("Content-Length", "0") or "0")
        except ValueError:
            length = 0
        if max_bytes is not None and not 0 <= length <= max_bytes:
            self._json_response(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, {"status": "invalid_request"})
            return None
        raw = self.rfile.read(length) if length else b""
        if not raw and allow_empty:
            return {}
        if not raw:
            self._json_error(HTTPStatus.BAD_REQUEST, "invalid json")
            return None
        try:
            parsed = json.loads(raw.decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError, RecursionError):
            self._json_error(HTTPStatus.BAD_REQUEST, "invalid json")
            return None
        if not isinstance(parsed, dict):
            self._json_error(HTTPStatus.BAD_REQUEST, "invalid json")
            return None
        return parsed

    def _require_work_id(self, body: dict[str, Any], *, key: str = "id") -> str | None:
        if key not in body or body[key] is None:
            self._json_error(HTTPStatus.BAD_REQUEST, "missing id")
            return None
        work_id = body[key]
        if not isinstance(work_id, str) or not work_id.strip():
            self._json_error(HTTPStatus.BAD_REQUEST, "missing id")
            return None
        return work_id.strip()

    def _parse_optional_skills(self, body: dict[str, Any]) -> list[Path] | None | object:
        if "skills" not in body or body["skills"] is None:
            return None
        raw = body["skills"]
        if not isinstance(raw, list):
            self._json_error(HTTPStatus.BAD_REQUEST, "invalid skills")
            return _SKILLS_INVALID
        paths: list[Path] = []
        for item in raw:
            if not isinstance(item, str) or not item.strip():
                self._json_error(HTTPStatus.BAD_REQUEST, "invalid skills")
                return _SKILLS_INVALID
            paths.append(Path(item.strip()))
        return paths

    def _handle_board(self) -> None:
        # The connection deadline cannot interrupt Python projection work.
        # Keep a timed-out board read from being multiplied by browser retries
        # or other tabs while its computation is still running.
        # Allow a nearly finished projection to release the slot before
        # rejecting a competing read (for example after a page navigation).
        if not self.server._board_read_lock.acquire(timeout=min(0.5, REQUEST_DEADLINE_S / 2)):
            self._json_response_with_headers(
                HTTPStatus.SERVICE_UNAVAILABLE,
                {"error": "Board refresh already in progress"},
                headers={"Retry-After": "3"},
            )
            return
        try:
            # A disconnected client cannot cancel a projection waiting behind
            # an active writer. Probe admission without holding locks across I/O.
            from cascade.board.lock import ProjectionBusy, bounded_projection
            from cascade.task.lifecycle_lock import task_lifecycle_read_lock

            try:
                with bounded_projection(0.5):
                    with task_lifecycle_read_lock(root=self.server.root):
                        pass
                    self._build_board_response()
            except ProjectionBusy:
                self._json_response_with_headers(
                    HTTPStatus.SERVICE_UNAVAILABLE,
                    {"error": "The board is updating. It will refresh automatically."},
                    headers={"Retry-After": "3"},
                )
        finally:
            self.server._board_read_lock.release()

    def _handle_task_attempt_evidence(self) -> None:
        """Return one bounded attempt selected by its immutable identity."""

        query = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
        task_id = query.get("task_id", [None])[0]
        attempt_id = query.get("attempt_id", [None])[0]
        raw_attempt = query.get("attempt", [None])[0]
        if (
            not isinstance(task_id, str)
            or re.fullmatch(r"task_[A-Za-z0-9_]+", task_id) is None
            or not isinstance(attempt_id, str)
            or re.fullmatch(r"[A-Za-z0-9_.:-]{1,128}", attempt_id) is None
        ):
            self._json_error(HTTPStatus.BAD_REQUEST, "invalid attempt selector")
            return
        try:
            attempt = int(raw_attempt)
            if attempt < 1:
                raise ValueError
        except (TypeError, ValueError):
            self._json_error(HTTPStatus.BAD_REQUEST, "invalid attempt selector")
            return
        from cascade.war_room.serialize import attempt_evidence_detail

        self._json_response(
            HTTPStatus.OK,
            attempt_evidence_detail(
                task_id, attempt, attempt_id, root=self.server.root
            ),
        )

    def _build_board_response(self) -> None:
        try:
            try:
                payload = self._board_payload(fresh=False)
            except FileNotFoundError:
                # A card may move between the merged scan and evidence reads.
                # Discard both request snapshots and bypass the short-lived cache.
                payload = self._board_payload(fresh=True)
        except (BoardError, BacklogPriorityStorageError, BacklogEpicPriorityStorageError, OSError) as exc:
            self._json_error(HTTPStatus.SERVICE_UNAVAILABLE, f"Board unavailable: {exc}")
            return
        self._json_response(HTTPStatus.OK, payload)

    def _board_payload(self, *, fresh: bool) -> dict:
        from cascade.board.store import board_scan_snapshot
        from cascade.workspace.integration_worktree import refresh_merged_board
        query = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
        focused = query.get("view") == ["focused"]
        from cascade.war_room.local_changes import board_revision
        revision = board_revision(self.server.root) if focused else None
        with board_scan_snapshot():
            board = (refresh_merged_board if fresh else merged_board)(self.server.root)
            with merged_board_snapshot(self.server.root, board):
                payload = board_view_from_index(
                    board, root=self.server.root, focused=focused,
                    epic_id=query.get("epic", [None])[0],
                    feature_id=query.get("feature", [None])[0],
                    room_feature_id=query.get("room_feature", [None])[0],
                )
                if revision:
                    payload["local_revision"] = revision
                priorities = read_backlog_priorities(board, root=self.server.root)
                payload["backlog_feature_priorities"] = {
                    epic_id: _backlog_priority_to_dict(priority)
                    for epic_id, priority in priorities.items()
                }
                _order_backlog_feature_rows(
                    payload["features"]["1_backlog"], priorities
                )
                epic_priority = read_backlog_epic_priority(board, root=self.server.root)
                payload["backlog_epic_priority"] = _backlog_epic_priority_to_dict(epic_priority)
                payload["feature_attention"] = attention_projection(
                    read_feature_attention(self.server.root), board
                )
                verifier = self.server.human_identity_verifier
                payload["feature_attention"]["can_acknowledge"] = bool(
                    verifier and verifier.verify_request(
                        method=self.command, path=self.path.split("?", 1)[0],
                        headers=self.headers, client_address=self.client_address,
                    )
                )
                epic_rows = payload["epics"]["1_backlog"]
                by_id = {row["id"]: row for row in epic_rows}
                ranked_ids = set(epic_priority.epic_ids)
                payload["epics"]["1_backlog"] = [
                    by_id[epic_id] for epic_id in epic_priority.epic_ids if epic_id in by_id
                ] + [row for row in epic_rows if row["id"] not in ranked_ids]
        return payload

    def _handle_reorder_backlog_features(self, body: dict[str, Any]) -> None:
        epic_id = body.get("epic_id")
        feature_ids = body.get("feature_ids")
        expected_token = body.get("expected_token")
        if not isinstance(epic_id, str) or not epic_id.strip():
            self._json_error(HTTPStatus.BAD_REQUEST, "missing epic_id")
            return
        if not isinstance(feature_ids, list) or any(
            not isinstance(feature_id, str) or not feature_id.strip()
            for feature_id in feature_ids
        ):
            self._json_error(HTTPStatus.BAD_REQUEST, "invalid feature_ids")
            return
        if not isinstance(expected_token, str) or not expected_token:
            self._json_error(HTTPStatus.BAD_REQUEST, "missing expected_token")
            return
        if not feature_ids:
            self._json_response(
                HTTPStatus.UNPROCESSABLE_ENTITY,
                {
                    "ok": False,
                    "code": "membership_mismatch",
                    "error": "feature_ids must contain the current backlog peers",
                },
            )
            return
        try:
            priority = reorder_backlog_features(
                epic_id.strip(),
                feature_ids,
                expected_token=expected_token,
                root=self.server.root,
            )
        except BacklogPriorityError as exc:
            if exc.code == "stale_priority" and exc.current is not None:
                self._json_response(
                    HTTPStatus.CONFLICT,
                    {
                        "ok": False,
                        "code": exc.code,
                        "error": str(exc),
                        "epic_id": exc.current.epic_id,
                        **_backlog_priority_to_dict(exc.current),
                    },
                )
                return
            self._json_response(
                HTTPStatus.UNPROCESSABLE_ENTITY,
                {"ok": False, "code": exc.code, "error": str(exc)},
            )
            return
        except (BoardError, BacklogPriorityStorageError, OSError) as exc:
            self._json_error(HTTPStatus.SERVICE_UNAVAILABLE, str(exc))
            return
        self._json_response(
            HTTPStatus.OK,
            {
                "ok": True,
                "epic_id": priority.epic_id,
                **_backlog_priority_to_dict(priority),
            },
        )

    def _handle_reorder_backlog_epics(self, body: dict[str, Any]) -> None:
        epic_ids = body.get("epic_ids")
        expected_token = body.get("expected_token")
        if not isinstance(epic_ids, list) or any(
            not isinstance(epic_id, str) or not epic_id.strip() for epic_id in epic_ids
        ):
            self._json_error(HTTPStatus.BAD_REQUEST, "invalid epic_ids")
            return
        if not isinstance(expected_token, str) or not expected_token:
            self._json_error(HTTPStatus.BAD_REQUEST, "missing expected_token")
            return
        try:
            priority = reorder_backlog_epics(
                epic_ids, expected_token=expected_token, root=self.server.root
            )
        except BacklogEpicPriorityError as exc:
            if exc.code == "stale_priority" and exc.current is not None:
                self._json_response(
                    HTTPStatus.CONFLICT,
                    {"ok": False, "code": exc.code, "error": str(exc),
                     **_backlog_epic_priority_to_dict(exc.current)},
                )
                return
            self._json_response(
                HTTPStatus.UNPROCESSABLE_ENTITY,
                {"ok": False, "code": exc.code, "error": str(exc)},
            )
            return
        except (BoardError, BacklogEpicPriorityStorageError, OSError) as exc:
            self._json_error(HTTPStatus.SERVICE_UNAVAILABLE, str(exc))
            return
        self._json_response(
            HTTPStatus.OK,
            {"ok": True, **_backlog_epic_priority_to_dict(priority)},
        )

    def _handle_design_resource(self, work_id, resource, query, board):
        from cascade.war_room.plan_comparison import design_inventory, design_comparison
        from cascade.workspace.errors import WorkspaceError

        sha = query["document_sha"][0]
        token = query.get("comparison_id", [None])[0]
        entry = query.get("entry_id", [None])[0]
        try:
            with merged_board_snapshot(self.server.root, board):
                if resource == "design-inventory":
                    return design_inventory(self.server.root, work_id, sha, token)
                return design_comparison(self.server.root, work_id, sha, token, entry, unified="format" in query)
        except (ValueError, OSError, OverflowError, BoardError, WorkspaceError):
            return {"state": "unavailable", "comparison_id": token, "entry_id": entry,
                    "message": "Design comparison unavailable. Refresh the inventory."}

    def _handle_plan_resource(self, work_id: str, resource: str) -> None:
        from cascade.board.store import board_scan_snapshot
        from cascade.board.errors import GitError, SchemaError
        from cascade.board.gitutil import read_blob
        from cascade.board.parse import parse_text
        from cascade.board.paths import infer_repo_root
        from cascade.war_room.serialize import plan_content_to_dict
        from cascade.workspace.integration_worktree import merged_board_readonly

        root = self.server.root
        if resource != "content":
            query = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query, keep_blank_values=True)
            revisions = query.get("document_sha", [])
            expected = {"document_sha"}
            if resource == "design-comparison":
                expected.update(("comparison_id", "entry_id"))
                if query.get("format") == ["unified"]:
                    expected.add("format")
            elif resource == "design-inventory" and "comparison_id" in query:
                expected.add("comparison_id")
            if set(query) != expected or any(len(values) != 1 for values in query.values()):
                self._json_error(HTTPStatus.BAD_REQUEST, "Unexpected plan parameters")
                return
            formats = {"comparison_id": r"[0-9a-f]{40}\.[0-9a-f]{64}", "entry_id": r"[0-9a-f]{64}"}
            if any(key in query and not re.fullmatch(pattern, query[key][0])
                   for key, pattern in formats.items()):
                self._json_error(HTTPStatus.BAD_REQUEST, "Invalid comparison identity")
                return
            if not re.fullmatch(r"[0-9a-f]{40}", revisions[0]):
                self._json_error(HTTPStatus.BAD_REQUEST, "expected one document_sha")
                return

        def stale(sha: str | None) -> None:
            self._json_response(HTTPStatus.CONFLICT, {
                "state": "stale", "work_id": work_id, "document_sha": sha,
            })

        def committed_document(live: WorkDoc) -> WorkDoc | None:
            # Use the resolved checkout and exact path, including relocated specs.
            path = live.meta.path
            repo = infer_repo_root(path)
            if repo is None or not live.sha:
                return None
            try:
                text = read_blob(repo, live.sha, path.resolve().relative_to(repo).as_posix())
                pinned = parse_text(text, path)
            except (GitError, SchemaError, ValueError):
                return None
            pinned.sha = live.sha
            return pinned if pinned.meta.id == work_id else None

        try:
            with board_scan_snapshot():
                board = merged_board_readonly(root)
                with merged_board_snapshot(root, board):
                    doc = read_doc_resolved(work_id, root=root)
        except NotFound:
            self._json_error(HTTPStatus.NOT_FOUND, f"not found: {work_id}")
            return
        committed = committed_document(doc) if resource in ("content", "review-state") else None
        if resource == "content":
            if doc.sha and committed is None:
                stale(doc.sha)
                return
            self._json_response(HTTPStatus.OK, plan_content_to_dict(committed or doc))
            return
        if doc.sha != revisions[0] or (resource == "review-state" and doc != committed):
            stale(doc.sha)
            return
        if resource.startswith("design-"):
            payload = self._handle_design_resource(work_id, resource, query, board)
        elif resource == "brief-comparison":
            from cascade.war_room.plan_comparison import brief_comparison

            payload = brief_comparison(root, work_id)
        else:
            with board_scan_snapshot(), merged_board_snapshot(root, board):
                payload = self._review_state(doc, board)
        # Resolve again outside the projection snapshot, including column moves.
        try:
            with board_scan_snapshot(), merged_board_snapshot(root, merged_board_readonly(root)):
                current = read_doc_resolved(work_id, root=root)
        except NotFound:
            stale(None)
            return
        if current != doc:
            stale(current.sha)
            return
        if resource.startswith("design-") and payload["state"] == "stale":
            stale(payload["document_sha"])
            return
        self._json_response(HTTPStatus.OK, {
            "work_id": work_id, "document_sha": doc.sha, **payload,
        })

    def _handle_doc(self, work_id: str) -> None:
        # Like the board route, keep all read-only projections on one request
        # snapshot. A plan load must not re-scan every registered checkout
        # for every metadata, dependency and architecture look-up.
        from cascade.board.store import board_scan_snapshot

        with board_scan_snapshot():
            board = merged_board(self.server.root)
            with merged_board_snapshot(self.server.root, board):
                self._handle_doc_with_snapshot(work_id, board)

    def _handle_doc_with_snapshot(self, work_id: str, board: BoardIndex) -> None:
        try:
            doc = read_doc_resolved(work_id, root=self.server.root)
        except NotFound:
            self._json_error(HTTPStatus.NOT_FOUND, f"not found: {work_id}")
            return
        from cascade.war_room.plan_comparison import plan_comparison

        payload = self._review_state(doc, board)
        payload.update(body=doc.body, sha=doc.sha, comparison=plan_comparison(self.server.root, work_id))
        self._json_response(HTTPStatus.OK, payload)

    def _review_state(self, doc: WorkDoc, board: BoardIndex) -> dict:
        work_id = doc.meta.id
        payload = {"meta": work_doc_to_dict(doc, root=self.server.root, board_snapshot=board)["meta"]}

        from cascade.war_room.team_checks import work_delivery_views

        payload["meta"].update(work_delivery_views(self.server.root, [doc.meta]).get(work_id, {}))
        meta = doc.meta
        if meta.tier in {"epic", "feature"}:
            from cascade.war_room.architecture_routes import review_envelope

            payload["paired_review"] = review_envelope(
                self.server.root, work_id, meta.tier
            )
        elif meta.tier == "task":
            payload["paired_review"] = {
                "state": "missing_review", "owner_work_id": work_id,
                "approval_context": None, "views": [],
                "summary": "Committed task branch preview; no separate architecture approval.",
            }
        if (
            meta.tier == "epic"
            and meta.plan_approved_at is None
            and meta.path.parent.name == "2_active"
        ):
            # The metadata already includes the request-local readiness
            # projection. Keep the top-level compatibility field identical.
            readiness = payload["meta"].get("plan_readiness")
            if readiness is not None:
                payload["plan_readiness"] = readiness
        elif meta.tier == "feature" and meta.status == "active" and meta.approved_at is not None:
            from cascade.war_room.serialize import active_feature_readiness

            payload["feature_readiness"] = active_feature_readiness(
                meta, root=self.server.root, board=board
            )
        elif meta.tier == "feature" and meta.path.parent.name == "1_backlog":
            # Keep the plan page on the exact projection used by GET /api/board.
            # This preserves receipt-backed approval and typed prerequisite
            # evidence without introducing a second readiness interpretation.
            board_view = board_view_from_index(
                board, root=self.server.root, focused=True, epic_id=meta.parent,
                room_feature_id=meta.id,
            )
            for column in ("1_backlog", "2_active", "3_completed"):
                row = next(
                    (
                        item
                        for item in board_view["features"][column]
                        if item.get("id") == meta.id
                    ),
                    None,
                )
                if row is not None:
                    if isinstance(row.get("readiness"), dict):
                        payload["feature_readiness"] = row["readiness"]
                    break
        return payload

    def _handle_architecture_get(self, path: str) -> None:
        from cascade.war_room.architecture_routes import (
            ArchitectureHTTPError,
            MAX_METADATA_BYTES,
            artifact_bytes,
            context_catalog,
            resource_bytes,
            review_documentation_projection,
            review_projection,
            snapshot_documentation_projection,
            snapshot_head_status,
            snapshot_projection,
        )

        if len(self.path.encode("utf-8")) > MAX_METADATA_BYTES:
            self._json_error(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, "request exceeds 256 KiB")
            return
        try:
            if path == "/api/architecture/contexts":
                if urllib.parse.urlsplit(self.path).query:
                    raise ArchitectureHTTPError(
                        400, "architecture contexts do not accept query parameters"
                    )
                self._json_response(HTTPStatus.OK, context_catalog(self.server.root))
                return
            if path.startswith("/api/architecture/snapshots/"):
                suffix = path.removeprefix("/api/architecture/snapshots/").strip("/")
                parts = suffix.split("/")
                if len(parts) == 2 and parts[1] == "context":
                    query = urllib.parse.parse_qs(
                        urllib.parse.urlsplit(self.path).query,
                        keep_blank_values=True,
                        max_num_fields=8,
                    )
                    allowed = {"view", "level", "kind", "target"}
                    if (
                        set(query) - allowed
                        or any(len(values) != 1 for values in query.values())
                        or not query.get("view", [""])[0]
                        or not query.get("level", [""])[0]
                    ):
                        raise ArchitectureHTTPError(
                            400, "invalid snapshot documentation query"
                        )
                    self._json_response(
                        HTTPStatus.OK,
                        snapshot_documentation_projection(
                            self.server.root,
                            parts[0],
                            view_key=query["view"][0],
                            level=query["level"][0],
                            selection_kind=query.get("kind", ["view"])[0],
                            semantic_target=query.get("target", [None])[0],
                            scheduler=self.server.architecture_scheduler(),
                        ),
                    )
                    return
                if len(parts) == 2 and parts[1] in {"status", "head", "head-status"}:
                    if urllib.parse.urlsplit(self.path).query:
                        raise ArchitectureHTTPError(
                            400, "snapshot status does not accept query parameters"
                        )
                    self._json_response(
                        HTTPStatus.OK,
                        snapshot_head_status(
                            self.server.root,
                            parts[0],
                            scheduler=self.server.architecture_scheduler(),
                        ),
                    )
                    return
                if len(parts) != 1 or not parts[0]:
                    raise ArchitectureHTTPError(404, "architecture snapshot not found")
                query = urllib.parse.parse_qs(
                    urllib.parse.urlsplit(self.path).query,
                    keep_blank_values=True,
                    max_num_fields=12,
                )
                allowed = {"cursor", "limit", "view", "level", "target", "semantic_target"}
                if set(query) - allowed or any(len(values) != 1 for values in query.values()):
                    raise ArchitectureHTTPError(400, "invalid snapshot query parameter")
                if "target" in query and "semantic_target" in query:
                    raise ArchitectureHTTPError(400, "duplicate semantic target")
                try:
                    cursor = int(query.get("cursor", ["0"])[0])
                    limit = int(query.get("limit", ["25"])[0])
                except (ValueError, IndexError) as exc:
                    raise ArchitectureHTTPError(400, "invalid snapshot pagination") from exc
                status, payload = snapshot_projection(
                    self.server.root,
                    parts[0],
                    cursor=cursor,
                    limit=limit,
                    view_key=query.get("view", [None])[0],
                    level=query.get("level", [None])[0],
                    semantic_target=(
                        query.get("semantic_target", query.get("target", [None]))[0]
                    ),
                    scheduler=self.server.architecture_scheduler(),
                )
                self._json_response(HTTPStatus(status), payload)
                return
            if path.startswith("/api/architecture/reviews/"):
                suffix = path.removeprefix("/api/architecture/reviews/").strip("/")
                parts = suffix.split("/")
                if len(parts) == 2 and parts[1] == "context":
                    query = urllib.parse.parse_qs(
                        urllib.parse.urlsplit(self.path).query,
                        keep_blank_values=True,
                        max_num_fields=10,
                    )
                    allowed = {"side", "view", "level", "kind", "target"}
                    if (
                        set(query) - allowed
                        or any(len(values) != 1 for values in query.values())
                        or not query.get("side", [""])[0]
                        or not query.get("view", [""])[0]
                        or not query.get("level", [""])[0]
                    ):
                        raise ArchitectureHTTPError(
                            400, "invalid review documentation query"
                        )
                    self._json_response(
                        HTTPStatus.OK,
                        review_documentation_projection(
                            self.server.root,
                            parts[0],
                            side=query["side"][0],
                            view_key=query["view"][0],
                            level=query["level"][0],
                            selection_kind=query.get("kind", ["view"])[0],
                            semantic_target=query.get("target", [None])[0],
                        ),
                    )
                    return
                work_id = suffix
                if not work_id or "/" in work_id:
                    raise ArchitectureHTTPError(404, "architecture review not found")
                query = urllib.parse.parse_qs(
                    urllib.parse.urlsplit(self.path).query,
                    keep_blank_values=True,
                    max_num_fields=8,
                )
                if set(query) - {"cursor", "limit"}:
                    raise ArchitectureHTTPError(400, "unknown review query parameter")
                try:
                    cursor = int(query.get("cursor", ["0"])[0])
                    limit = int(query.get("limit", ["25"])[0])
                except (ValueError, IndexError) as exc:
                    raise ArchitectureHTTPError(400, "invalid review pagination") from exc
                self._json_response(
                    HTTPStatus.OK,
                    review_projection(self.server.root, work_id, cursor=cursor, limit=limit),
                )
                return
            for prefix, loader in (
                ("/api/architecture/artifacts/", artifact_bytes),
                ("/api/architecture/resources/", resource_bytes),
            ):
                if not path.startswith(prefix):
                    continue
                parts = path.removeprefix(prefix).strip("/").split("/")
                if len(parts) != 2 or not all(parts):
                    raise ArchitectureHTTPError(404, "architecture resource not found")
                loaded = loader(
                    self.server.root,
                    parts[0],
                    parts[1],
                    scheduler=(
                        self.server.architecture_scheduler()
                        if parts[0].startswith("architecture-snapshot-") else None
                    ),
                )
                if loader is artifact_bytes:
                    body, etag = loaded
                    content_type = "image/svg+xml; charset=utf-8"
                else:
                    body, content_type, etag = loaded
                if self.headers.get("If-None-Match") == etag:
                    self.send_response(HTTPStatus.NOT_MODIFIED)
                    self.send_header("ETag", etag)
                    self.send_header("Cache-Control", "private, max-age=31536000, immutable")
                    self.end_headers()
                    return
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", content_type)
                self.send_header("Cache-Control", "private, max-age=31536000, immutable")
                self.send_header("ETag", etag)
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            raise ArchitectureHTTPError(404, "architecture resource not found")
        except ArchitectureHTTPError as exc:
            self._json_error(HTTPStatus(exc.status), str(exc))
        except (OSError, ValueError, WorkspaceError) as exc:
            self._json_error(HTTPStatus.SERVICE_UNAVAILABLE, str(exc))

    def _handle_plan_preview(self, body: dict[str, Any]) -> None:
        from cascade.war_room.plan_comparison import (
            PreviewSelectionError, ProjectProjectionConflict, draft_diagrams,
        )
        from cascade.workspace.c4_scheduler import C4RenderAdmissionError

        resource = body.get("resource", "legacy")
        allowed = {"work_id", "snapshot_ids", "resource"}
        if resource in ("inventory", "view"):
            allowed.add("retry")
            if not isinstance(body.get("retry", False), bool):
                self._json_error(HTTPStatus.BAD_REQUEST, "Invalid retry flag")
                return
            if body.get("retry") and not body.get("snapshot_ids"):
                self._json_error(HTTPStatus.BAD_REQUEST, "Retry requires pinned snapshots")
                return
        if resource == "view":
            allowed.update(("view_key", "level"))
            if not all(isinstance(body.get(k), str) and body[k].strip()
                       for k in ("view_key", "level")) or not body.get("snapshot_ids"):
                self._json_error(HTTPStatus.BAD_REQUEST, "Selection requires both snapshots, key and level")
                return
        elif resource == "publication":
            allowed.remove("snapshot_ids")
        elif resource != "inventory" and "resource" in body:
            self._json_error(HTTPStatus.BAD_REQUEST, "Invalid preview resource")
            return
        if set(body) - allowed or not isinstance(body.get("work_id"), str) or not body["work_id"].strip():
            self._json_error(HTTPStatus.BAD_REQUEST, "A work_id is required")
            return
        snapshots = body.get("snapshot_ids")
        if snapshots is not None and (
            not isinstance(snapshots, dict) or set(snapshots) != {"current", "proposed"}
            or any(not isinstance(v, str) or not v.strip() for v in snapshots.values())
        ):
            self._json_error(HTTPStatus.BAD_REQUEST, "Invalid preview snapshot identities")
            return
        try:
            from cascade.board.store import board_scan_snapshot

            # Snapshot creation pins Git revisions independently. Reuse board
            # lookups only for the surrounding read-only planning projection.
            with board_scan_snapshot():
                board = merged_board(self.server.root)
                with merged_board_snapshot(self.server.root, board):
                    payload = draft_diagrams(
                        self.server.root, body["work_id"], scheduler=self.server.architecture_scheduler(),
                        snapshot_ids=snapshots, resource=resource,
                        view_key=body.get("view_key"), level=body.get("level"),
                        retry=body.get("retry", False),
                    )
            self._json_response(HTTPStatus.OK, payload)
        except PreviewSelectionError as exc:
            self._json_error(HTTPStatus.BAD_REQUEST, str(exc))
        except ProjectProjectionConflict as exc:
            self._json_error(HTTPStatus.CONFLICT, str(exc))
        except (OSError, ValueError, WorkspaceError, NotFound, KeyError, C4RenderAdmissionError) as exc:
            self._json_error(HTTPStatus.SERVICE_UNAVAILABLE, str(exc))

    def _handle_architecture_snapshot_post(self, body: dict[str, Any]) -> None:
        from cascade.war_room.architecture_routes import (
            ArchitectureHTTPError,
            create_snapshot,
        )

        if urllib.parse.urlsplit(self.path).query:
            self._json_error(HTTPStatus.BAD_REQUEST, "snapshot creation does not accept queries")
            return
        try:
            status, payload = create_snapshot(
                self.server.root,
                body,
                scheduler=self.server.architecture_scheduler(),
            )
            if status == HTTPStatus.TOO_MANY_REQUESTS:
                encoded = json.dumps(payload, separators=(",", ":")).encode("utf-8")
                self.send_response(HTTPStatus.TOO_MANY_REQUESTS)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Retry-After", "2")
                self.send_header("Content-Length", str(len(encoded)))
                self.end_headers()
                self.wfile.write(encoded)
                return
            self._json_response(HTTPStatus(status), payload)
        except ArchitectureHTTPError as exc:
            self._json_error(HTTPStatus(exc.status), str(exc))
        except (OSError, ValueError, WorkspaceError) as exc:
            self._json_error(HTTPStatus.SERVICE_UNAVAILABLE, str(exc))

    def end_headers(self) -> None:
        """Finish the response and tell the browser not to wait on this connection."""

        self.close_connection = True
        if getattr(self, "request_version", "HTTP/0.9") != "HTTP/0.9":
            buffered = getattr(self, "_headers_buffer", None) or []
            if not any(line.lower().startswith(b"connection:") for line in buffered):
                self.send_header("Connection", "close")
        super().end_headers()

    def _send_html(self, status: HTTPStatus, html: str) -> None:
        body = html.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _serve_war_room_html(self) -> None:
        self._send_html(HTTPStatus.OK, render_war_room_page(root=self.server.root))

    def _serve_plan_not_found(self) -> None:
        html = (
            "<!DOCTYPE html><html lang=\"en\"><head>"
            "<meta charset=\"utf-8\" /><title>Plan not found</title></head><body>"
            "<p>Plan not found.</p>"
            "<p><a href=\"/war-room\">Back to War Room</a></p>"
            "</body></html>"
        )
        self._send_html(HTTPStatus.NOT_FOUND, html)

    def _serve_plan_page(self, work_id: str) -> None:
        try:
            read_doc_resolved(work_id, root=self.server.root)
        except NotFound:
            self._serve_plan_not_found()
            return
        self._send_html(HTTPStatus.OK, render_plan_page(work_id))

    def _serve_static(self, rel: str) -> None:
        safe = Path(rel)
        if safe.is_absolute() or ".." in safe.parts:
            self._json_error(HTTPStatus.NOT_FOUND, "not found")
            return
        static_root = _STATIC_DIR.resolve()
        file_path = (static_root / safe).resolve()
        try:
            file_path.relative_to(static_root)
        except ValueError:
            self._json_error(HTTPStatus.NOT_FOUND, "not found")
            return
        if not file_path.is_file():
            self._json_error(HTTPStatus.NOT_FOUND, "not found")
            return
        content_type, _ = mimetypes.guess_type(str(file_path))
        body = file_path.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type or "application/octet-stream")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _json_response(self, status: HTTPStatus, payload: Any) -> None:
        self._json_response_with_headers(status, payload)

    def _json_response_with_headers(
        self,
        status: HTTPStatus,
        payload: Any,
        *,
        headers: Mapping[str, str] | None = None,
    ) -> None:
        body = json.dumps(payload, separators=(",", ":")).encode("utf-8")
        # SSH-forwarded boards contain highly repetitive JSON. Respect the
        # browser's encoding negotiation and keep small responses inexpensive.
        accepts_gzip = any(
            encoding.strip().lower() == "gzip"
            for encoding in self.headers.get("Accept-Encoding", "").split(",")
        )
        compressed = len(body) >= 4096 and accepts_gzip
        if compressed:
            body = gzip.compress(body, compresslevel=1)
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Vary", "Accept-Encoding")
        if compressed:
            self.send_header("Content-Encoding", "gzip")
        for name, value in (headers or {}).items():
            self.send_header(name, value)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _json_error(self, status: HTTPStatus, message: str) -> None:
        self._json_response(status, {"error": message})

    def _path_exists_for_get(self, path: str) -> bool:
        if path in self._exact_get_routes():
            return True
        if _parse_transcript_path(path) is not None:
            return True
        if _parse_graph_id_from_chat_path(path) is not None:
            return True
        if path.startswith("/api/doc/"):
            work_id = path.removeprefix("/api/doc/").strip("/")
            return bool(work_id and "/" not in work_id)
        if path.startswith("/api/architecture/"):
            return True
        if path.startswith("/api/comments/"):
            doc_id = path.removeprefix("/api/comments/").strip("/")
            return bool(doc_id and "/" not in doc_id)
        if path in ("/", "/war-room"):
            return True
        if path.startswith("/plan/"):
            work_id = path.removeprefix("/plan/").strip("/")
            return bool(work_id and "/" not in work_id)
        if path.startswith("/static/"):
            rel = path.removeprefix("/static/")
            safe = Path(rel)
            if safe.is_absolute() or ".." in safe.parts:
                return False
            static_root = _STATIC_DIR.resolve()
            file_path = (static_root / safe).resolve()
            try:
                file_path.relative_to(static_root)
            except ValueError:
                return False
            return file_path.is_file()
        if amendment_get_path_exists(path, root=self.server.root):
            return True
        if provider_api_path_exists(path):
            return True
        if brief_inventory_api_path_exists(path):
            return True
        if room_settings_api_path_exists(path):
            return True
        return False

    def _method_not_allowed(self) -> None:
        self._json_error(HTTPStatus.METHOD_NOT_ALLOWED, "method not allowed")


def serve(
    *,
    root: Path,
    host: str = "127.0.0.1",
    port: int = 8765,
    handler_class: type[WarRoomRequestHandler] = WarRoomRequestHandler,
    listen_socket: socket.socket | None = None,
    draining: threading.Event | None = None,
    authenticated_human: AuthenticatedHuman | None = None,
    human_identity_verifier: HumanIdentityVerifier | None = None,
    dependency_executor: BoundedOperationExecutor | None = None,
    health_audit_request: Callable[[], bool | None] | None = None,
    admission_gate: object | None = None,
) -> WarRoomHTTPServer:
    """Create and return a configured server (caller runs serve_forever or thread).

    When ``listen_socket`` is set, the server accepts on that fd (launcher-owned
    bind) instead of opening a new socket.
    """

    if listen_socket is None:
        assert_loopback_host(host)
        address: tuple[str, int] = (host, port)
    else:
        bound_host, bound_port = listen_socket.getsockname()[:2]
        address = (bound_host, bound_port)
    return WarRoomHTTPServer(
        address,
        handler_class,
        root=root,
        listen_socket=listen_socket,
        draining=draining,
        authenticated_human=authenticated_human,
        human_identity_verifier=human_identity_verifier,
        dependency_executor=dependency_executor,
        health_audit_request=health_audit_request,
        admission_gate=admission_gate,
    )


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description="Cascade War Room (read API)")
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    root = args.root.resolve()
    verifier = load_or_create_local_human_verifier(root)
    from cascade.epic.local_dependency_executor import LocalBoundedDependencyExecutor

    server = serve(
        root=root,
        host=args.host,
        port=args.port,
        human_identity_verifier=verifier,
        dependency_executor=LocalBoundedDependencyExecutor(root),
    )
    print(
        f"War Room http://{args.host}:{args.port}/#human_token={verifier.token} "
        f"(root={server.root})"
    )
    server.serve_forever()

register_sidecar_routes(WarRoomRequestHandler)
register_amendment_routes(WarRoomRequestHandler)
register_brief_inventory_routes(WarRoomRequestHandler)
register_brief_edit_routes(WarRoomRequestHandler)
register_provider_routes(WarRoomRequestHandler)
register_review_routes(WarRoomRequestHandler)
register_operator_request_routes(WarRoomRequestHandler)
register_room_settings_routes(WarRoomRequestHandler)
register_health_routes(WarRoomRequestHandler)
register_dependency_routes(WarRoomRequestHandler)
register_feature_attention_routes(WarRoomRequestHandler)

if __name__ == "__main__":
    main()
