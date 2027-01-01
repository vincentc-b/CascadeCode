"""Fresh dependency evidence at planning action boundaries."""

from __future__ import annotations

from http import HTTPStatus
from pathlib import Path
from types import SimpleNamespace

import pytest

from cascade.approvals import approve_epic_plan, approve_feature
from cascade.board.store import list_board, move_doc, read_doc
from cascade.epic.mint import mint_feature
from cascade.epic.plan_readiness import compute_epic_plan_readiness
from cascade.epic.planning_signoffs import (
    canonical_plan_revision,
    read_plan_sign_offs,
    sign_off_epic_plan,
)
from cascade.planning_action_dependencies import (
    DependencyActionRefused,
    evaluate_action_dependencies,
    require_feature_approval_dependencies,
)
from cascade.watchdog import dispatch_feature
from cascade.workspace.integration_worktree import (
    merged_board,
    merged_board_snapshot,
    save_registry,
)
from cascade.war_room.server import WarRoomRequestHandler
from tests.support import (
    SyntheticDependencyLifecycle,
    add_doc,
    declare_no_dependencies,
    make_repo,
    sign_off_both_planning_roles,
)


class _ApprovalHandler:
    def __init__(self, root: Path) -> None:
        self.server = SimpleNamespace(root=root)
        self.responses: list[tuple[HTTPStatus, dict[str, object]]] = []

    def _require_work_id(self, body: dict[str, object]) -> str | None:
        work_id = body.get("id")
        return work_id if isinstance(work_id, str) else None

    def _json_response(
        self, status: HTTPStatus, payload: dict[str, object]
    ) -> None:
        self.responses.append((status, payload))

    def _json_error(self, status: HTTPStatus, message: str) -> None:
        self._json_response(status, {"error": message})


@pytest.fixture(autouse=True)
def dependency_tests_skip_unrelated_provider_preflight(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "cascade.approvals._require_approval_selections", lambda *_args, **_kwargs: ()
    )
    monkeypatch.setattr(
        "cascade.lifecycle_review_gate.require_lifecycle_review_gate",
        lambda *_args, **_kwargs: None,
    )
    monkeypatch.setattr(
        "cascade.watchdog.dispatch._provider_preflight_refusal",
        lambda *_args, **_kwargs: None,
    )


def test_action_refresh_ignores_cached_and_request_scoped_board(tmp_path: Path) -> None:
    root = make_repo(tmp_path, git=False)
    add_doc(root, id="epic_001", title="Dependency", tier="epic")
    add_doc(
        root,
        id="epic_002",
        title="Owner",
        tier="epic",
        status="active",
        depends_on=["epic_001"],
    )
    stale = merged_board(root)
    move_doc("epic_001", "completed", root=root)

    with merged_board_snapshot(root, stale):
        assert merged_board(root) is stale
        assert evaluate_action_dependencies("epic_002", root=root).outcome == "satisfied"


def test_sign_off_refuses_unmet_dependency_without_writing_sidecar(tmp_path: Path) -> None:
    root = make_repo(tmp_path, git=False)
    add_doc(root, id="epic_001", title="Dependency", tier="epic")
    add_doc(
        root,
        id="epic_002",
        title="Owner",
        tier="epic",
        status="active",
        depends_on=["epic_001"],
    )
    declare_no_dependencies("epic_002", root=root)
    revision = canonical_plan_revision("epic_002", root=root)
    assert revision is not None

    with pytest.raises(DependencyActionRefused, match="dependency_unmet"):
        sign_off_epic_plan(
            "epic_002",
            "epic_manager",
            revision,
            root=root,
            actor="epic_manager",
        )

    assert read_plan_sign_offs("epic_002", root=root) == ()
    readiness = compute_epic_plan_readiness("epic_002", root=root)
    assert readiness is not None
    assert readiness.approve_disabled_reason == "dependency_unmet"
    assert readiness.approve_disabled_explanation != readiness.approve_disabled_reason
    assert readiness.dependency_status.outcome == "dependency_unmet"
    assert [(item.category, item.code) for item in readiness.blockers] == [
        ("dependency", "dependency_unmet"),
        ("plan_readiness", "missing_epic_manager_sign_off"),
        ("plan_readiness", "missing_epic_architect_sign_off"),
    ]


def test_readiness_and_sign_off_observe_dependency_completed_during_planning(
    tmp_path: Path,
) -> None:
    root = make_repo(tmp_path, git=False)
    add_doc(root, id="epic_001", title="Dependency", tier="epic")
    add_doc(
        root,
        id="epic_002",
        title="Owner",
        tier="epic",
        status="active",
        depends_on=["epic_001"],
    )
    add_doc(root, id="feat_002_001", title="Child", tier="feature", parent="epic_002")
    stale = merged_board(root)
    declare_no_dependencies("epic_002", root=root)
    revision = canonical_plan_revision("epic_002", root=root)
    assert revision is not None
    move_doc("epic_001", "completed", root=root)

    with merged_board_snapshot(root, stale):
        readiness = compute_epic_plan_readiness("epic_002", root=root, board=stale)
        assert readiness is not None
        assert readiness.approve_disabled_reason == "missing_epic_manager_sign_off"
        assert readiness.dependency_status.outcome == "satisfied"
        assert all(item.category != "dependency" for item in readiness.blockers)
        result = sign_off_epic_plan(
            "epic_002",
            "epic_manager",
            revision,
            root=root,
            actor="epic_manager",
        )

    assert result["newly_signed"] is True
    assert len(read_plan_sign_offs("epic_002", root=root)) == 1


def test_sign_off_writes_no_record_on_dependency_source_loss(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = make_repo(tmp_path, git=False)
    add_doc(root, id="epic_001", title="Owner", tier="epic", status="active")
    revision = canonical_plan_revision("epic_001", root=root)
    assert revision is not None
    stale = merged_board(root)

    def fail_refresh(root: Path) -> object:
        raise OSError("source disappeared")

    monkeypatch.setattr(
        "cascade.planning_action_dependencies.refresh_merged_board", fail_refresh
    )
    with merged_board_snapshot(root, stale):
        with pytest.raises(
            DependencyActionRefused, match="dependency_status_unavailable"
        ):
            sign_off_epic_plan(
                "epic_001",
                "epic_manager",
                revision,
                root=root,
                actor="epic_manager",
            )

    assert read_plan_sign_offs("epic_001", root=root) == ()


def test_synthetic_sign_off_succeeds_then_refuses_stale_success(
    synthetic_dependency_lifecycle: SyntheticDependencyLifecycle,
) -> None:
    scenario = synthetic_dependency_lifecycle
    root = scenario.root
    add_doc(root, id="feat_034_001", title="Child", tier="feature", parent=scenario.owner_id)
    revision = canonical_plan_revision(scenario.owner_id, root=root)
    assert revision is not None
    signed = sign_off_epic_plan(
        scenario.owner_id,
        "epic_architect",
        revision,
        root=root,
        actor="epic_architect",
    )
    assert signed["newly_signed"] is True

    stale = merged_board(root)
    # The fixture's registered stale copy is deliberately not a real worktree;
    # remove that read-only incident evidence before exercising a legal write.
    save_registry(root, [])
    move_doc(scenario.dependency_id, "backlog", root=root)

    with merged_board_snapshot(root, stale):
        with pytest.raises(DependencyActionRefused, match="dependency_unmet"):
            sign_off_epic_plan(
                scenario.owner_id,
                "epic_manager",
                revision,
                root=root,
                actor="epic_manager",
            )

    assert [item.role for item in read_plan_sign_offs(scenario.owner_id, root=root)] == [
        "epic_architect"
    ]


def test_feature_approval_policy_allows_known_incomplete_dependency(tmp_path: Path) -> None:
    root = make_repo(tmp_path, git=False)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="active")
    add_doc(
        root,
        id="feat_001",
        title="Dependency",
        tier="feature",
        parent="epic_001",
    )
    add_doc(
        root,
        id="feat_002",
        title="Owner",
        tier="feature",
        parent="epic_001",
        depends_on=["feat_001"],
    )
    evidence = require_feature_approval_dependencies("feat_002", root=root)

    assert evidence.outcome == "dependency_unmet"
    assert evidence.evaluation.unsatisfied_ids == ["feat_001"]


@pytest.mark.parametrize(
    ("dependency_status", "mutate", "reason"),
    [
        ("backlog", "missing", "dependency_not_found"),
        ("cancelled", None, "dependency_cancelled"),
        ("active", "column_mismatch", "dependency_status_column_mismatch"),
    ],
)
def test_feature_approval_refuses_unsafe_dependency_evidence(
    tmp_path: Path,
    dependency_status: str,
    mutate: str | None,
    reason: str,
) -> None:
    root = make_repo(tmp_path, git=False)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="active")
    dependency = add_doc(
        root,
        id="feat_001",
        title="Dependency",
        tier="feature",
        status=dependency_status,  # type: ignore[arg-type]
        parent="epic_001",
    )
    add_doc(
        root,
        id="feat_002",
        title="Owner",
        tier="feature",
        parent="epic_001",
        depends_on=["feat_001"],
    )
    if mutate == "missing":
        dependency.meta.path.unlink()
    elif mutate == "column_mismatch":
        raw = dependency.meta.path.read_text(encoding="utf-8")
        dependency.meta.path.write_text(
            raw.replace("status: active", "status: backlog"), encoding="utf-8"
        )

    with pytest.raises(DependencyActionRefused) as refused:
        approve_feature("feat_002", root=root)

    assert refused.value.reasons == (reason,)
    assert refused.value.affected_work_ids == ("feat_001",)
    assert read_doc("feat_002", root=root).meta.approved_at is None


def test_source_refresh_failure_refuses_without_feature_approval(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = make_repo(tmp_path, git=False)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="active")
    add_doc(root, id="feat_001", title="Feature", tier="feature", parent="epic_001")

    def fail_refresh(root: Path) -> object:
        raise OSError("source disappeared")

    monkeypatch.setattr(
        "cascade.planning_action_dependencies.refresh_merged_board", fail_refresh
    )
    with pytest.raises(
        DependencyActionRefused, match="dependency_status_unavailable"
    ):
        approve_feature("feat_001", root=root)

    assert read_doc("feat_001", root=root).meta.approved_at is None


def test_epic_approval_checks_only_epic_dependencies_before_bulk_write(
    tmp_path: Path,
) -> None:
    root = make_repo(tmp_path, git=False)
    add_doc(
        root,
        id="epic_001",
        title="Prerequisite",
        tier="epic",
        status="completed",
    )
    add_doc(
        root,
        id="epic_002",
        title="Epic",
        tier="epic",
        status="active",
        depends_on=["epic_001"],
    )
    add_doc(root, id="feat_002_001", title="First", tier="feature", parent="epic_002")
    add_doc(
        root,
        id="feat_002_002",
        title="Second",
        tier="feature",
        parent="epic_002",
        depends_on=["feat_002_001"],
    )
    sign_off_both_planning_roles("epic_002", root=root)

    result = approve_epic_plan("epic_002", root=root)

    assert result["features"] == ["feat_002_001", "feat_002_002"]
    assert read_doc("feat_002_001", root=root).meta.approved_at is not None
    assert read_doc("feat_002_002", root=root).meta.approved_at is not None


def test_epic_dependency_regression_refuses_before_any_bulk_approval(
    tmp_path: Path,
) -> None:
    root = make_repo(tmp_path, git=False)
    add_doc(
        root,
        id="epic_001",
        title="Prerequisite",
        tier="epic",
        status="completed",
    )
    add_doc(
        root,
        id="epic_002",
        title="Epic",
        tier="epic",
        status="active",
        depends_on=["epic_001"],
    )
    add_doc(root, id="feat_002_001", title="First", tier="feature", parent="epic_002")
    add_doc(root, id="feat_002_002", title="Second", tier="feature", parent="epic_002")
    sign_off_both_planning_roles("epic_002", root=root)
    approve_feature("feat_002_001", root=root)
    existing_approval = read_doc("feat_002_001", root=root).meta.approved_at
    assert existing_approval is not None
    move_doc("epic_001", "backlog", root=root)

    with pytest.raises(DependencyActionRefused, match="dependency_unmet"):
        approve_epic_plan("epic_002", root=root)

    assert read_doc("feat_002_001", root=root).meta.approved_at == existing_approval
    assert read_doc("feat_002_002", root=root).meta.approved_at is None
    assert read_doc("epic_002", root=root).meta.plan_approved_at is None


def test_epic_approval_route_keeps_strict_dependency_refusal(tmp_path: Path) -> None:
    root = make_repo(tmp_path, git=False)
    add_doc(root, id="epic_001", title="Prerequisite", tier="epic")
    add_doc(
        root,
        id="epic_002",
        title="Epic",
        tier="epic",
        status="active",
        depends_on=["epic_001"],
    )
    add_doc(
        root,
        id="feat_001",
        title="First",
        tier="feature",
        parent="epic_002",
    )
    add_doc(
        root,
        id="feat_002",
        title="Second",
        tier="feature",
        parent="epic_002",
        depends_on=["feat_001"],
    )
    handler = _ApprovalHandler(root)

    WarRoomRequestHandler._handle_approve_epic_plan(handler, {"id": "epic_002"})  # type: ignore[arg-type]

    assert handler.responses == [
        (
            HTTPStatus.CONFLICT,
            {
                "ok": False,
                "code": "dependency_unmet",
                "reasons": ["dependency_incomplete"],
                "error": "dependency_unmet",
                "explanation": (
                    "One or more declared dependencies are not complete in "
                    "canonical lifecycle state."
                ),
            },
        ),
    ]
    assert read_doc("feat_001", root=root).meta.approved_at is None
    assert read_doc("feat_002", root=root).meta.approved_at is None
    assert read_doc("epic_002", root=root).meta.plan_approved_at is None


def test_mint_allows_incomplete_child_predecessor_when_owner_is_ready(
    tmp_path: Path,
) -> None:
    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="active")
    add_doc(root, id="feat_001", title="First", tier="feature", parent="epic_001")

    declare_no_dependencies("epic_001", root=root)
    minted = mint_feature(
        "Second",
        depends_on=["feat_001"],
        epic_id="epic_001",
        root=root,
    )

    assert read_doc(minted, root=root).meta.depends_on == ["feat_001"]


def test_sequential_mint_bulk_approval_and_dependency_gated_dispatch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", title="Epic", tier="epic", status="active")
    monkeypatch.setattr("cascade.watchdog.dispatch.invoke_boot", lambda *_args: None)
    monkeypatch.setattr("cascade.watchdog.dispatch.has_git", lambda _root: False)
    monkeypatch.setattr("cascade.workspace.kickoff.kickoff_turn", lambda *_args: None)

    declare_no_dependencies("epic_001", root=root)
    first = mint_feature("First", epic_id="epic_001", root=root)
    second = mint_feature(
        "Second", depends_on=[first], epic_id="epic_001", root=root
    )
    third = mint_feature(
        "Third", depends_on=[second], epic_id="epic_001", root=root
    )
    sign_off_both_planning_roles("epic_001", root=root)

    approved = approve_epic_plan("epic_001", root=root)

    assert approved["features"] == [first, second, third]
    assert all(
        read_doc(feature_id, root=root).meta.approved_at is not None
        for feature_id in (first, second, third)
    )
    assert dispatch_feature(second, "boss", root=root).reason == "dependency_unmet"
    assert dispatch_feature(first, "boss", root=root).ok

    move_doc(first, "completed", root=root)
    assert dispatch_feature(second, "boss", root=root).ok
    assert dispatch_feature(third, "boss", root=root).reason == "dependency_unmet"

    move_doc(second, "completed", root=root)
    assert dispatch_feature(third, "boss", root=root).ok


def test_mint_refreshes_owner_after_cached_dependency_regresses(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", title="Prerequisite", tier="epic", status="completed")
    add_doc(
        root,
        id="epic_002",
        title="Owner",
        tier="epic",
        status="active",
        depends_on=["epic_001"],
    )
    stale = merged_board(root)
    move_doc("epic_001", "backlog", root=root)

    with merged_board_snapshot(root, stale):
        with pytest.raises(DependencyActionRefused, match="dependency_unmet"):
            mint_feature("Must not exist", epic_id="epic_002", root=root)

    assert set(list_board(root).by_id) == {"epic_001", "epic_002"}
    assert read_doc("epic_002", root=root).meta.children == []


def test_mint_refreshes_owner_after_dependency_completes(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", title="Prerequisite", tier="epic")
    add_doc(
        root,
        id="epic_002",
        title="Owner",
        tier="epic",
        status="active",
        depends_on=["epic_001"],
    )
    declare_no_dependencies("epic_002", root=root)
    stale = merged_board(root)
    move_doc("epic_001", "completed", root=root)

    with merged_board_snapshot(root, stale):
        minted = mint_feature("Freshly authorized", epic_id="epic_002", root=root)

    assert read_doc(minted, root=root).meta.parent == "epic_002"


def test_mint_refresh_failure_leaves_no_child_artifact(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = make_repo(tmp_path)
    add_doc(root, id="epic_001", title="Owner", tier="epic", status="active")

    def fail_refresh(root: Path) -> object:
        raise OSError("source unavailable")

    monkeypatch.setattr(
        "cascade.planning_action_dependencies.refresh_merged_board", fail_refresh
    )
    with pytest.raises(
        DependencyActionRefused, match="dependency_status_unavailable"
    ) as refused:
        mint_feature("Must not exist", epic_id="epic_001", root=root)

    assert refused.value.outcome == "dependency_status_unavailable"
    assert refused.value.reasons == ("dependency_source_unavailable",)
    assert refused.value.explanation != refused.value.outcome

    assert set(list_board(root).by_id) == {"epic_001"}
    assert read_doc("epic_001", root=root).meta.children == []
