"""Run the decision flow through the local HTTP server and operator UI."""

from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

import pytest

from cascade.agent import adapter
from cascade.agent.types import RoleResult
from cascade.approvals import epic_plan_approved
from cascade.epic.planning_signoffs import sign_off_epic_plan
from cascade.task.action_recovery import _path, load_action, recovery_actions, update_recovery_record
from cascade.task.incident_budget import read_incident_budget
from cascade.task.operator_decisions import decision_generation
from cascade.watchdog import team_delivery
from cascade.watchdog.events import OPERATOR_ANSWER_EVENT, read_events
from cascade.war_room.operator_requests import ANSWER_PATH, REQUEST_PATH
from cascade.workspace import kickoff, operator_decisions
from tests.war_room.test_open_reviews_api import _get_json, _post_json
from tests.war_room.test_team_delivery_ui import AUTH, server_for
from tests.watchdog.test_epic_planning_recovery import CHILD, EPIC, _restart, epic  # noqa: F401
from tests.workspace.test_closeout_workspace import _git
from tests.workspace.test_operator_decisions import _publish, _scenario


def _query(request):
    return urlencode({key: request[key] for key in ("owner_id", "action_id", "request_id")})


def _answer(request, answer):
    return {
        key: request[key] for key in ("action_id", "request_id", "generation", "evidence_ref")
    } | {"answer": answer}


def _board_row(base, group, work_id):
    board = _get_json(base + "/api/board")[1]
    return next(row for rows in board[group].values() for row in rows if row["id"] == work_id)


def test_feature_request_refusals_and_saved_wait_survive_http_restart(tmp_path):
    root, entry, owner, role, generation = _scenario(tmp_path, tier="feature")
    request = _publish(root, owner, role, generation)["request"]
    _git(entry.path, "switch", "--detach")
    answer = _answer(request, {"text": "Keep the current milestone"})
    with server_for(root) as base:
        card = _board_row(base, "features", owner)
        detail = _get_json(base + "/api/doc/" + owner)[1]["meta"]
        assert card["operator_requests"] == detail["operator_requests"]
        assert card["operator_requests"][0]["request_id"] == request["request_id"]
        assert _get_json(base + REQUEST_PATH + "?" + _query(request))[1]["request"] == request
        assert _post_json(base + ANSWER_PATH, answer)[0] == 401
        assert _post_json(base + ANSWER_PATH, answer | {"principal": "local:forged"}, token=AUTH)[0] == 400
        assert _post_json(base + ANSWER_PATH, answer | {"answer": {"text": "x" * 65}}, token=AUTH) == (
            422, {"status": "invalid_answer"},
        )
        assert _post_json(base + ANSWER_PATH, answer | {"generation": "old"}, token=AUTH) == (
            409, {"status": "stale_evidence"},
        )
        assert _post_json(base + ANSWER_PATH, answer | {"evidence_ref": "plan-diff:old"}, token=AUTH) == (
            409, {"status": "stale_evidence"},
        )
        assert _post_json(base + ANSWER_PATH, answer | {"answer": {"text": "x" * 17000}}, token=AUTH)[0] == 413
        assert not _get_json(base + REQUEST_PATH + "?" + _query(request))[1]["saved"]
        assert not read_events(owner, 0, root=root)[0]
        code, saved = _post_json(base + ANSWER_PATH, answer, token=AUTH)
        assert code == 200 and saved["status"] == "unavailable_owner"
        assert saved["saved"] and not saved["queued"]

    with server_for(root) as base:
        durable = _get_json(base + REQUEST_PATH + "?" + _query(request))[1]
        assert durable["request"] == request
        assert durable["outcome"] == "waiting_for_delivery"
        assert durable["saved"] and not durable["queued"]
        assert durable["verification"] == "not_observed"
        assert "answer" not in durable
        assert _post_json(base + ANSWER_PATH, answer, token=AUTH) == (200, saved)
        assert _post_json(base + ANSWER_PATH, _answer(request, {"choice_id": "revise"}), token=AUTH) == (
            409, {"status": "conflicting_answer"},
        )
        action = update_recovery_record(
            request["action_id"], root=root, evidence={"display_material": "plan-diff:new"}
        )
        assert decision_generation(action) != generation
        assert _post_json(base + ANSWER_PATH, answer, token=AUTH)[0] == 409
        stored = _get_json(base + REQUEST_PATH + "?" + _query(request))[1]
        assert stored["saved"] and not stored["current"]
        assert not read_events(owner, 0, root=root)[0]
        assert not read_incident_budget(request["action_id"], root=root)["operations"]


def test_browser_recovers_lost_answer_then_waits_for_explicit_plan_approval(epic, monkeypatch):
    playwright = pytest.importorskip("playwright.sync_api")
    root, checkout, _, unit, revision, end = epic
    now = datetime.now(timezone.utc) - timedelta(minutes=2)
    assert team_delivery.reconcile_owner_delivery(
        root, EPIC, clock=lambda: now - timedelta(seconds=team_delivery.LIFECYCLE_INACTIVITY_SECONDS)
    )["reason"] == "planning_inactivity_threshold_pending"
    admitted = team_delivery.reconcile_owner_delivery(root, EPIC, clock=lambda: now)
    action, = recovery_actions(root=root)
    action_id = action["action_id"]
    request = operator_decisions.publish_operator_request(
        action_id, owner_id=EPIC, role="epic_manager", generation=decision_generation(action),
        presentation={
            "objective": "Review the exact plan scope",
            "affected_ids": [EPIC, CHILD],
            "evidence_ref": admitted["evidence_ref"],
            "decision": "Proceed with the displayed scope?",
            "choices": [{"id": "keep", "label": "Keep scope", "consequence": "Review for sign-off"}],
            "text_limit": 64,
            "recommendation": {"choice_id": "keep", "rationale": "This scope matches the objective"},
        },
        root=root,
    )["request"]
    _restart(root)
    calls = []

    async def transport(turn, **kwargs):
        assert (turn.cwd, turn.role, turn.incident_turn.incident_id) == (checkout, "epic_manager", action_id)
        calls.append(turn.incident_turn.operation_id)
        sign_off_epic_plan(EPIC, turn.role, revision, root=root, actor=turn.role)
        return RoleResult(text="Reviewed the authenticated decision.", status="finished")

    monkeypatch.setattr(adapter, "_dispatch_role", transport)
    answer = _answer(request, {"choice_id": "keep"})
    with server_for(root) as base, playwright.sync_playwright() as runtime:
        try:
            browser = runtime.chromium.launch(headless=True)
        except playwright.Error as exc:
            pytest.skip(f"Chromium is unavailable: {exc}")
        try:
            page = browser.new_page()
            authorized = page.request.post(base + "/api/local_human_session", data={"token": AUTH})
            assert authorized.ok
            before = _path(root).read_bytes()
            events_before = read_events(EPIC, end, root=root)
            row = _board_row(base, "epics", EPIC)
            affected = _board_row(base, "features", CHILD)
            detail = _get_json(base + "/api/doc/" + EPIC)[1]["meta"]
            assert row["operator_requests"] == detail["operator_requests"] == affected["operator_requests"]
            assert row["periodic_check"] == detail["periodic_check"]
            assert not kickoff.graph_turn_owner_is_live(EPIC)

            page.goto(base, wait_until="domcontentloaded")
            card = page.locator('.board-row[data-id="' + EPIC + '"]')
            card.locator(".board-card-details > summary").click()
            link = card.get_by_role("link", name="Review and respond")
            playwright.expect(link).to_be_visible(timeout=30_000)
            playwright.expect(card).to_contain_text("User input needed")
            playwright.expect(card).to_contain_text("Last meaningful progress")
            link.focus()
            page.keyboard.press("Enter")
            panel = page.locator("#operator-decision")
            playwright.expect(panel.get_by_role("heading", name="Operator decision")).to_be_focused()
            playwright.expect(panel).to_contain_text(request["evidence_ref"])
            playwright.expect(panel).to_contain_text("Review for sign-off")
            playwright.expect(panel).to_contain_text("This scope matches the objective")
            playwright.expect(page.get_by_role("button", name="Approve plan")).to_be_disabled()
            page.reload(wait_until="domcontentloaded")
            playwright.expect(panel).to_contain_text(request["decision"])
            assert _path(root).read_bytes() == before
            assert read_events(EPIC, end, root=root) == events_before
            assert not calls

            request_url = page.url
            page.go_back(wait_until="domcontentloaded")
            pane = page.locator("#open-reviews-pane")
            if not pane.evaluate("node => node.open"):
                pane.locator(":scope > summary").click()
            team_card = page.locator('[data-team-check-id="' + EPIC + '"]')
            check = team_card.get_by_role("button", name="Recheck now")
            playwright.expect(check).to_be_visible()
            check.focus()
            with page.expect_response(lambda response: response.url.endswith("/api/open-reviews/recheck")) as reply:
                page.keyboard.press("Enter")
            assert reply.value.json()["reason"] == "operator_decision_pending"
            playwright.expect(team_card.get_by_role("status")).to_contain_text("operator_decision_pending")
            page.goto(request_url, wait_until="domcontentloaded")
            assert read_events(EPIC, end, root=root) == events_before
            assert not operator_decisions.read_operator_decisions(root=root, owner_id=EPIC)[0]["saved"]
            assert not read_incident_budget(action_id, root=root)["operations"]

            def drop_response(route):
                response = route.fetch()
                assert response.ok and response.json()["queued"]
                route.abort()

            page.route("**" + ANSWER_PATH, drop_response, times=1)
            choice = panel.get_by_label("Choice")
            choice.focus()
            page.keyboard.press("End")
            playwright.expect(choice).to_have_value("keep")
            submit = panel.get_by_role("button", name="Submit answer")
            submit.focus()
            page.keyboard.press("Enter")
            playwright.expect(panel).to_contain_text("Saved answer recovered.")
            assert kickoff.wait_for_background_kickoffs()
            saved, = operator_decisions.read_operator_decisions(root=root, owner_id=EPIC)
            assert saved["answer"] == {"choice_id": "keep", "principal": "local:operator"}
            assert calls == [saved["dispatch_id"]]
            events, offset = read_events(EPIC, end, root=root)
            assert [event.type for event in events] == ["BranchActionRecoveryRequested", OPERATOR_ANSWER_EVENT]
            assert _post_json(base + ANSWER_PATH, answer, token=AUTH)[1]["queued"]
            assert kickoff.wait_for_background_kickoffs()
            assert read_events(EPIC, end, root=root) == (events, offset)
            assert list(read_incident_budget(action_id, root=root)["operations"]) == calls
            request_api = base + REQUEST_PATH + "?" + _query(request)
            settled = _get_json(request_api)[1]
            assert settled["saved"] and settled["queued"]
            assert settled["provider_outcome"] == "success"
            assert settled["verification"] != "restored"
            page.reload(wait_until="domcontentloaded")
            request_panel = panel.get_by_role("heading", name="Operator decision").locator("..")
            playwright.expect(request_panel).to_contain_text("owner turn success")
            playwright.expect(request_panel).not_to_contain_text("independently verified")
            observed = team_delivery.reconcile_owner_delivery(root, EPIC)
            assert observed["reason"] == "human_plan_approval_pending"
            receipt = load_action(action_id, root=root)["check_restoration"]
            assert receipt["verified"] and not receipt["delivery_verified"]
            verified = _get_json(request_api)[1]
            assert verified == settled | {"status": "stale_evidence", "current": False, "verification": "restored"}
            row = _board_row(base, "epics", EPIC)["operator_requests"][0]
            assert row["verification"] == "restored" and row["provider_outcome"] == "success"
            detail = _get_json(base + "/api/doc/" + EPIC)[1]["meta"]
            affected = _board_row(base, "features", CHILD)
            assert detail["operator_requests"] == affected["operator_requests"] == [row]
            assert not read_events(CHILD, 0, root=root)[0]

            page.reload(wait_until="domcontentloaded")
            playwright.expect(request_panel).to_contain_text("Answer saved · queued · owner turn success")
            playwright.expect(request_panel).to_contain_text("Original obligation independently verified")
            approval = page.get_by_role("button", name="Approve plan", exact=True)
            playwright.expect(approval).to_be_enabled()
            plan = _get_json(base + "/api/doc/" + EPIC)[1]
            manager = plan["plan_readiness"]["sign_offs"]["epic_manager"]
            assert manager["plan_revision"] == revision
            assert manager["architecture_review_unit_id"] == unit.review_unit_id
            assert not epic_plan_approved(EPIC, root=root)
            approval.focus()
            page.keyboard.press("Enter")
            playwright.expect(page.get_by_role("button", name="Approved", exact=True)).to_be_visible()
            assert epic_plan_approved(EPIC, root=root)
        finally:
            browser.close()


def test_cancellation_decision_http_reads_are_passive_and_answers_are_exact(tmp_path):
    from cascade.board.gitutil import head_sha
    from cascade.board.store import read_doc_in_worktree
    from cascade.board.supersession import admit_child_supersession
    from cascade.task.operator_decisions import read_operator_decisions
    from tests.board.test_child_supersession import OPERATOR, REASON, _scenario as cancellation_scenario

    root, owner, parent, child = cancellation_scenario(tmp_path, "epic")
    retired = admit_child_supersession(
        child.meta.id, parent.sha, REASON, parent_id=parent.meta.id, parent_tier="epic",
        root=root, authenticated_human=OPERATOR,
    )
    request, = [row["request"] for row in read_operator_decisions(root=root, owner_id=parent.meta.id)]
    before = head_sha(owner), _path(root).read_bytes()
    with server_for(root) as base:
        row = _board_row(base, "features", child.meta.id)
        assert row["cancellation"]["owner_path"] == str(owner)
        assert row["cancellation"]["request_id"] == retired["request_id"]
        assert row["cancellation"]["cleanup_step"] == "complete"
        detail = _get_json(base + REQUEST_PATH + "?" + _query(request))[1]
        assert detail["request"]["cancellation_evidence"]["reason"] == REASON
        assert (head_sha(owner), _path(root).read_bytes()) == before
        body = _answer(request, {"choice_id": "continue_reduced_scope"})
        assert _post_json(base + ANSWER_PATH, body)[0] == 401
        assert _post_json(base + ANSWER_PATH, body | {"generation": "different"}, token=AUTH)[0] == 409
        code, applied = _post_json(base + ANSWER_PATH, body, token=AUTH)
        assert code == 200 and applied["outcome"] == "disposition_applied"
        assert _post_json(base + ANSWER_PATH, body, token=AUTH) == (200, applied)
        assert _post_json(base + ANSWER_PATH, _answer(request, {"choice_id": "replace_replan"}), token=AUTH)[0] == 409
    assert not read_doc_in_worktree(parent.meta.id, root).meta.cancellation_feedback
    assert read_doc_in_worktree(parent.meta.id, owner).meta.cancellation_feedback[0].decision_ref == request["request_id"]
