from __future__ import annotations

import pytest

from cascade.board.context import set_project_context
from cascade.board.store import reset_id_reservations
from cascade.epic.graph import clear_epic_graph_sessions
from cascade.feature.graph import clear_feature_graph_sessions
from cascade.recovery_progress.notifications import register_transition_publisher
from cascade.task.graph import clear_task_graph_sessions
from cascade.task.worktree import clear_task_runs
from cascade.watchdog.hooks import clear_hooks
from cascade.workspace.drain import reset_drain_for_tests
from cascade.workspace.kickoff import reset_kickoff_test_state, wait_for_background_kickoffs
from tests.support import (
    SyntheticDependencyLifecycle,
    make_synthetic_dependency_lifecycle,
)


@pytest.fixture
def synthetic_dependency_lifecycle(tmp_path) -> SyntheticDependencyLifecycle:
    """Canonical epic_036 completion with an unreadable stale active copy."""

    return make_synthetic_dependency_lifecycle(tmp_path)


@pytest.fixture(autouse=True)
def _drain_background_kickoffs():
    """Keep process-global worker and kickoff state inside each test."""

    clear_hooks()
    reset_drain_for_tests()
    reset_kickoff_test_state()
    reset_id_reservations()
    set_project_context(None)
    yield
    wait_for_background_kickoffs()
    register_transition_publisher(None)
    clear_hooks()
    reset_drain_for_tests()
    reset_kickoff_test_state()
    reset_id_reservations()
    clear_epic_graph_sessions()
    clear_feature_graph_sessions()
    clear_task_graph_sessions()
    clear_task_runs()
    set_project_context(None)


@pytest.fixture
def compatible_provider_cli(monkeypatch):
    """Pair synthetic inventories with CLI evidence independent of the host."""
    from cascade.agent.discovery.types import ProviderCompatibilityEvidence

    monkeypatch.setattr(
        "cascade.agent.selection_preflight.probe_provider_compatibility",
        lambda _provider: ProviderCompatibilityEvidence(True, True, True),
    )


@pytest.fixture
def make_dispatch_repo(monkeypatch):
    """Build a board with a configured team for tests that execute work."""
    from tests.support import configure_dispatch_provider, make_repo

    def build(tmp_path, **options):
        root = make_repo(tmp_path, **options)
        configure_dispatch_provider(monkeypatch, root)
        return root

    return build
