"""Full-stack brief defaults: discovery, create, reload, downstream (task_006_002_004)."""

from __future__ import annotations

import subprocess
import threading
from http import HTTPStatus
from pathlib import Path

import pytest

import cascade.epic.mint  # noqa: F401
import cascade.feature.mint  # noqa: F401
from cascade.agent.discovery.inventory import clear_provider_inventory_cache
from cascade.board.store import read_doc, reset_id_reservations
from cascade.briefs import _next_epic_id, _slug, build_brief_doc, validate_brief
from cascade.epic.mint import mint_feature
from cascade.feature.mint import mint_task
from cascade.tracking import MergeRequest
from cascade.watchdog.model_resolve import resolve_backend
from cascade.war_room.server import serve
from tests.support import add_doc, make_repo, write_default_models
from tests.war_room.test_brief_defaults_api import (
    _get,
    _patch_inventory,
    _post,
    _post_expect_error,
)
from tests.war_room.test_http_read import _free_port


@pytest.fixture(autouse=True)
def _clear_inventory_cache() -> None:
    clear_provider_inventory_cache()
    yield
    clear_provider_inventory_cache()


@pytest.fixture(autouse=True)
def _reset_ids() -> None:
    reset_id_reservations()
    yield
    reset_id_reservations()


@pytest.fixture
def brief_defaults_e2e_server(tmp_path: Path):
    root = make_repo(tmp_path, git=True)
    (root / "README.md").write_text("board\n", encoding="utf-8")
    subprocess.run(["git", "add", "README.md"], cwd=root, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-m", "init"], cwd=root, check=True, capture_output=True)
    add_doc(root, id="epic_001", title="Root epic", tier="epic")
    add_doc(root, id="feat_001", title="Beta", tier="feature", parent="epic_001", status="backlog")
    add_doc(root, id="task_001", title="Alpha", tier="task", parent="feat_001", status="active")
    port = _free_port()
    server = serve(root=root, host="127.0.0.1", port=port)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{port}"
    try:
        yield base, root, server
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def _preferences() -> dict[str, dict[str, str]]:
    return {
        "epic_manager": {"size": "large", "reasoning": "high"},
        "epic_architect": {"size": "large", "reasoning": "high"},
        "feature_lead": {"size": "medium"},
        "feature_architect": {"size": "large", "reasoning": "xhigh"},
        "swe": {"size": "medium", "reasoning": "medium"},
    }


def _brief_payload(**overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "title": "Full stack defaults",
        "intent": "Prove provider-neutral brief defaults.",
        "success_criteria": "Preferences persist without concrete provider IDs.",
        "constraints": "",
        "model_preferences": _preferences(),
        "flex_preference": True,
    }
    payload.update(overrides)
    return payload


def _create_brief_on_board(root: Path, raw: dict[str, object]) -> tuple[str, MergeRequest]:
    from cascade.board.parse import render_doc

    request = validate_brief(raw, root=root)
    epic_id = _next_epic_id(root)
    path = root / "docs" / "epics" / "1_backlog" / f"{epic_id}_{_slug(request.title)}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_doc(build_brief_doc(request, epic_id, path)), encoding="utf-8")
    branch = f"cascade/brief/{epic_id}"
    return epic_id, MergeRequest(
        url=f"https://example.test/pull/{epic_id}",
        number="1",
        forge="github",
        source_branch=branch,
        target_branch="main",
        draft=True,
    )


def test_full_stack_neutral_brief_create_reject_and_reload(
    brief_defaults_e2e_server,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    base, root, _server = brief_defaults_e2e_server
    monkeypatch.setattr(
        "cascade.briefs.get_provider_inventory",
        lambda **_kwargs: (_ for _ in ()).throw(AssertionError("provider discovery")),
    )
    monkeypatch.setattr("cascade.briefs.create_brief", _create_brief_on_board)

    status, template = _get(f"{base}/api/brief/template")
    assert status == HTTPStatus.OK
    assert template["model_preferences"]["swe"]["size"] == "medium"
    assert "provider" not in template
    assert "models" not in template

    malformed = _preferences()
    malformed["swe"] = {"size": "retired"}
    status, body = _post_expect_error(
        f"{base}/api/briefs", _brief_payload(model_preferences=malformed)
    )
    assert status == HTTPStatus.BAD_REQUEST
    assert "model_preferences.swe.size" in body["error"]

    status, created = _post(f"{base}/api/briefs", _brief_payload())
    assert status == HTTPStatus.CREATED
    epic_id = created["epic_id"]

    status, reloaded = _get(f"{base}/api/brief/template?epic_id={epic_id}")
    assert status == HTTPStatus.OK
    saved = reloaded["saved"]
    assert saved["model_preferences"] == _preferences()
    assert saved["flex_preference"] is True
    assert saved["legacy"] is False

    epic = read_doc(epic_id, root=root)
    assert epic.meta.provider is None
    assert epic.meta.models is None
    assert epic.meta.model_preferences is not None
    assert epic.meta.model_preferences["swe"].size == "medium"


@pytest.mark.parametrize("requested_flex", [False, True])
def test_brief_flex_preference_round_trips_through_http_persistence(
    brief_defaults_e2e_server,
    monkeypatch: pytest.MonkeyPatch,
    requested_flex: bool,
) -> None:
    base, root, _server = brief_defaults_e2e_server
    monkeypatch.setattr("cascade.briefs.create_brief", _create_brief_on_board)

    status, created = _post(
        f"{base}/api/briefs",
        _brief_payload(flex_preference=requested_flex),
    )

    assert status == HTTPStatus.CREATED
    assert read_doc(created["epic_id"], root=root).meta.flex_preference is requested_flex


def test_legacy_brief_without_preferences_remains_unmigrated(
    brief_defaults_e2e_server,
) -> None:
    _base, root, _server = brief_defaults_e2e_server
    epic = read_doc("epic_001", root=root)
    assert epic.meta.flex_mode is None
    assert epic.meta.model_preferences is None
    assert epic.meta.flex_preference is None
