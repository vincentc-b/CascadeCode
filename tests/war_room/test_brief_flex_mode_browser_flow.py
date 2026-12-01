"""Focused UI/system coverage for provider-neutral brief preferences."""

from __future__ import annotations

import os
import shutil
import subprocess
import threading
from pathlib import Path

import pytest

from cascade.agent.discovery.inventory import clear_provider_inventory_cache
from cascade.board.store import read_doc, reset_id_reservations
from cascade.war_room.server import serve
from tests.support import add_doc, make_repo
from tests.war_room.test_brief_full_stack_defaults_e2e import _create_brief_on_board
from tests.war_room.test_http_read import _free_port

_FLOW = Path(__file__).with_name("brief_flex_mode_browser_flow.mjs")


@pytest.fixture(autouse=True)
def _reset_state() -> None:
    clear_provider_inventory_cache()
    reset_id_reservations()
    yield
    clear_provider_inventory_cache()
    reset_id_reservations()


def test_neutral_preference_editor_persistence_and_submission(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    node = shutil.which("node")
    if not node:
        pytest.skip("node not on PATH")

    root = make_repo(tmp_path, git=True)
    add_doc(root, id="epic_001", title="Existing", tier="epic")
    monkeypatch.setattr(
        "cascade.briefs.get_provider_inventory",
        lambda **_kwargs: (_ for _ in ()).throw(AssertionError("provider discovery")),
    )
    monkeypatch.setattr("cascade.briefs.create_brief", _create_brief_on_board)

    port = _free_port()
    server = serve(root=root, host="127.0.0.1", port=port)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        result = subprocess.run(
            [node, str(_FLOW)],
            capture_output=True,
            text=True,
            check=False,
            env={**os.environ, "WAR_ROOM_BASE": f"http://127.0.0.1:{port}"},
        )
        assert result.returncode == 0, (result.stdout or "") + (result.stderr or "")
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)

    saved_path = next(
        (root / "docs" / "epics" / "1_backlog").glob("*_neutral_preference_system_test.md")
    )
    saved_id = saved_path.name.split("_neutral_preference", 1)[0]
    saved = read_doc(saved_id, root=root)
    assert saved.meta.provider is None
    assert saved.meta.models is None
    assert saved.meta.model_preferences is not None
    assert saved.meta.model_preferences["swe"].size == "small"
    assert saved.meta.model_preferences["swe"].reasoning == "ultra"
    assert saved.meta.flex_preference is False
