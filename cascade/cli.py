"""Cascade operator CLI."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from cascade.board.errors import BoardError
from cascade.cancellation import cancel_work_item
from cascade.probe.cli import register_probe_parser, run_probe_command
from cascade.workspace import WorkspaceError, init_workspace, up
from cascade.workspace.runtime_identity import create_runtime_authority
from cascade.workspace.launcher_protocol import ProtocolPrerequisite
from cascade.workspace.upgrade_candidate import prepare_candidate


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="cascade")
    subparsers = parser.add_subparsers(dest="command", required=True)

    init_parser = subparsers.add_parser("init", help="Scaffold board layout in a git repo")
    init_parser.add_argument(
        "--root",
        type=Path,
        default=None,
        help="Git workspace root (default: current directory)",
    )

    up_parser = subparsers.add_parser("up", help="Start War Room and watchdog on the product trunk")
    up_parser.add_argument(
        "--root",
        type=Path,
        default=None,
        help="Git workspace root (default: current directory)",
    )
    up_parser.add_argument("--host", default="127.0.0.1", help="Loopback bind address")
    up_parser.add_argument("--port", type=int, default=8765, help="HTTP port")
    up_parser.add_argument(
        "--runtime-authority",
        type=Path,
        default=None,
        help="Reviewed runtime authority manifest created by runtime-bootstrap",
    )
    up_parser.add_argument(
        "--runtime-authority-key",
        type=Path,
        default=None,
        help="Trust key provisioned by the authorized installation actor",
    )

    runtime_parser = subparsers.add_parser(
        "runtime-bootstrap",
        help="Bind a clean reviewed checkout to the installed Cascade runtime",
    )
    runtime_parser.add_argument("--reviewed-source", type=Path, required=True)
    runtime_parser.add_argument("--integrated-source", type=Path, required=True)
    runtime_parser.add_argument("--deployment-receipt", type=Path, required=True)
    runtime_parser.add_argument("--authority-key", type=Path, required=True)
    runtime_parser.add_argument("--output", type=Path, required=True)

    upgrade_parser = subparsers.add_parser("upgrade", help="Prepare exact upgrade candidates")
    upgrade_subparsers = upgrade_parser.add_subparsers(dest="upgrade_command", required=True)
    prepare_parser = upgrade_subparsers.add_parser(
        "prepare", help="Validate and describe an exact read-only candidate"
    )
    prepare_parser.add_argument("--root", type=Path, required=True)
    prepare_parser.add_argument("--request-id", required=True)
    prepare_parser.add_argument("--recipe", type=Path, required=True)
    activate_parser = upgrade_subparsers.add_parser(
        "activate", help="Deliver an exact prepared candidate to the running launcher"
    )
    activate_parser.add_argument("--root", type=Path, required=True)
    activate_parser.add_argument("--candidate", type=Path, required=True)
    activate_parser.add_argument("--authority", type=Path, required=True)
    resume_parser = upgrade_subparsers.add_parser(
        "resume", help="Explicitly resume one persisted supervisor transition"
    )
    resume_parser.add_argument("--root", type=Path, required=True)
    resume_parser.add_argument("--request-id", required=True)
    recover_parser = upgrade_subparsers.add_parser(
        "recover", help="Explicitly activate the retained verified working recipe"
    )
    recover_parser.add_argument("--root", type=Path, required=True)
    recover_parser.add_argument("--request-id", required=True)

    cancel_parser = subparsers.add_parser(
        "cancel", help="Cancel an epic, feature, or task"
    )
    cancel_parser.add_argument("work_id", help="Epic, feature, or task id")
    cancel_parser.add_argument(
        "--reason", required=True, help="Why the work is being cancelled"
    )
    cancel_parser.add_argument(
        "--discard-uncommitted",
        action="store_true",
        help="Confirm discard of uncommitted changes owned by this cancellation",
    )
    cancel_parser.add_argument(
        "--root",
        type=Path,
        default=None,
        help="Git workspace root (default: current directory)",
    )

    cancel_parser.add_argument("--supersession-id", help="Resume the exact admitted cancellation")

    from cascade.cancellation_feedback import CANCELLATION_DISPOSITIONS

    disposition_parser = subparsers.add_parser(
        "cancel-disposition", help="Answer an exact cancellation decision",
    )
    disposition_parser.add_argument("disposition", choices=CANCELLATION_DISPOSITIONS)
    disposition_parser.add_argument("--root", type=Path)
    for flag in ("action-id", "request-id", "generation", "evidence-ref"):
        disposition_parser.add_argument("--" + flag, required=True)

    register_probe_parser(subparsers)
    args = parser.parse_args(argv)

    if args.command == "init":
        try:
            init_workspace(args.root if args.root is not None else Path.cwd())
        except WorkspaceError as exc:
            print(str(exc), file=sys.stderr)
            raise SystemExit(1) from exc
        return

    if args.command == "up":
        try:
            up(
                args.root if args.root is not None else Path.cwd(),
                host=args.host,
                port=args.port,
                runtime_authority=args.runtime_authority,
                runtime_authority_key=args.runtime_authority_key,
            )
        except (WorkspaceError, ValueError) as exc:
            print(str(exc), file=sys.stderr)
            raise SystemExit(1) from exc
        return

    if args.command == "runtime-bootstrap":
        try:
            authority = create_runtime_authority(
                args.reviewed_source,
                integrated_source=args.integrated_source,
                deployment_receipt=args.deployment_receipt,
                authority_key=args.authority_key,
                output=args.output,
            )
        except WorkspaceError as exc:
            print(str(exc), file=sys.stderr)
            raise SystemExit(1) from exc
        print(authority["manifest_id"])
        return

    if args.command == "upgrade" and args.upgrade_command == "prepare":
        try:
            candidate = prepare_candidate(
                args.root, request_id=args.request_id, recipe_path=args.recipe
            )
        except (ProtocolPrerequisite, WorkspaceError) as exc:
            payload = {
                "version": 1,
                "ok": False,
                "prerequisite_code": getattr(exc, "code", "candidate_preparation_failed"),
                "message": getattr(exc, "safe_message", str(exc)),
            }
            print(json.dumps(payload, sort_keys=True, separators=(",", ":")))
            raise SystemExit(1) from exc
        print(json.dumps(candidate, sort_keys=True, separators=(",", ":")))
        return

    if args.command == "upgrade" and args.upgrade_command in {"activate", "resume", "recover"}:
        from cascade.workspace.transition_control import submit_launcher_transition

        try:
            if args.upgrade_command == "activate":
                candidate = json.loads(args.candidate.read_text(encoding="utf-8"))
                authority = json.loads(args.authority.read_text(encoding="utf-8"))
                request = {
                    "version": 1,
                    "action": "activate",
                    "prepared_candidate": candidate,
                    "authority": authority,
                    "authority_reference": str(args.authority.resolve()),
                }
            else:
                request = {
                    "version": 1,
                    "action": args.upgrade_command,
                    "request_id": args.request_id,
                }
            submit_launcher_transition(args.root, request)
        except (OSError, ValueError, json.JSONDecodeError, ProtocolPrerequisite) as exc:
            payload = {
                "version": 1,
                "ok": False,
                "prerequisite_code": getattr(
                    exc, "code", "transition_control_failed"
                ),
                "message": getattr(
                    exc,
                    "safe_message",
                    "transition control request is invalid or unavailable",
                ),
            }
            print(
                json.dumps(payload, sort_keys=True, separators=(",", ":")),
                file=sys.stderr,
            )
            raise SystemExit(1) from exc
        print(json.dumps({"accepted": True, "version": 1}, sort_keys=True))
        return

    if args.command == "probe":
        run_probe_command(args)
        return

    if args.command in {"cancel", "cancel-disposition"}:
        try:
            _run_cancellation_command(args)
        except (BoardError, WorkspaceError) as exc:
            print(str(exc), file=sys.stderr)
            raise SystemExit(1) from exc


def _run_cancellation_command(args: argparse.Namespace) -> None:
    from cascade.board.context import get_project_context, set_project_context
    from cascade.workspace.integration_worktree import locate_trunk
    from cascade.workspace.project_config import find_project_config, read_project_configuration
    from cascade.workspace.repository_resolver import prepare_tracking_repository
    from cascade.workspace.types import ProjectContext

    root = locate_trunk((args.root or Path.cwd()).resolve())
    previous = get_project_context()
    if previous is None:
        settings = read_project_configuration(find_project_config(root))
        if settings.tracking_repository is not None:
            tracking = prepare_tracking_repository(settings.tracking_repository, root / ".cascade")
            set_project_context(ProjectContext(
                ProjectContext.colocated(root).target, tracking,
                architecture_destination=settings.architecture_destination,
            ))
    try:
        if args.command == "cancel-disposition":
            import getpass

            from cascade.epic.dependency_approvals import AuthenticatedHuman
            from cascade.workspace.operator_decisions import submit_operator_answer

            if not args.action_id.startswith("cancellation:"):
                raise BoardError("provide the displayed cancellation decision")
            answer = submit_operator_answer(
                args.action_id, args.request_id, generation=args.generation,
                evidence_ref=args.evidence_ref, answer={"choice_id": args.disposition},
                authenticated_human=AuthenticatedHuman(f"local:{getpass.getuser()}"),
                root=root,
            )
            print(json.dumps(answer, sort_keys=True))
            if answer.get("outcome") != "disposition_applied":
                raise SystemExit(1)
            return
        result = cancel_work_item(
            args.work_id, args.reason, root=root,
            discard_uncommitted=args.discard_uncommitted,
            supersession_id=args.supersession_id,
        )
        if not result.complete:
            print(
                f"{result.work_id}: cancelling; cleanup failed at "
                f"{result.cleanup_step}: {result.cleanup_error}",
                file=sys.stderr,
            )
            raise SystemExit(1)
        state = "cancelled" if result.changed else "already cancelled"
        print(f"{result.work_id}: {state}")
        if result.feedback:
            print(json.dumps(result.feedback, sort_keys=True))
            if result.feedback["status"] != "recorded":
                raise SystemExit(1)
    finally:
        set_project_context(previous)


if __name__ == "__main__":
    main()
