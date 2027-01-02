"""Real renderer and Chromium acceptance for commit-pinned branch browsing."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import socket
import subprocess
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from cascade.board.context import set_project_context
from cascade.war_room.architecture_routes import context_catalog
from cascade.war_room.server import serve
from cascade.workspace import (
    ArchitectureBaseline,
    ArchitectureModelBinding,
    ArchitectureReviewStore,
    ArchitectureReviewUnit,
    PinnedArchitectureArtifact,
    PinnedDocumentRef,
    ProjectContext,
    STRUCTURIZR_IMAGE,
    C4RenderSettings,
    create_architecture_artifact_ref,
    create_architecture_model_ref,
    resolve_design_ownership,
)
from cascade.workspace.integration_worktree import IntegrationWorktree, save_registry
from tests.support import make_repo


ROOT = Path(__file__).resolve().parents[2]
VERSIONED_MODEL = ROOT / "architecture" / "target-9f61bc6d6f8ae8cb7d196c8b327650d5"
JOURNEY_VIEWS = """systemContext cascade "cascade-context" {
    include *
    autoLayout lr
}

container cascade "cascade-containers" {
    include *
    autoLayout lr
}

component supervisor "cascade-supervisor-components" {
    include *
    autoLayout lr
}

component cli "cascade-cli-components" {
    include *
    autoLayout lr
}

custom "cascade-workspace-commands-code" {
    title "Workspace commands — Code"
    properties {
        "cascade.codeComponent" "element.component.workspace-commands"
    }
    include code_cli_protocol_compatibility code_cli_full_pair_adoption
    autoLayout lr
}

custom "cascade-agent-code" {
    title "Agent runtime — Code"
    properties {
        "cascade.codeComponent" "element.component.agent"
    }
    include code_agent_runner
    autoLayout lr
}

custom "cascade-teams-code" {
    title "Tier teams — Code"
    properties {
        "cascade.codeComponent" "element.component.teams"
    }
    include code_teams_candidate_validate
    autoLayout lr
}

custom "cascade-workspace-code" {
    title "Workspace — Code"
    properties {
        "cascade.codeComponent" "element.component.workspace"
    }
    include code_workspace_checkout_history
    autoLayout lr
}

custom "cascade-boss-code" {
    title "Boss — Code"
    properties {
        "cascade.codeComponent" "element.component.boss"
    }
    include code_boss_merged_epic
    autoLayout lr
}
"""
JOURNEY_MODEL = """operator = person "Operator" "Reviews branch architecture." {
    properties {
        "cascade.semanticId" "element.person.operator"
    }
}

cascade = softwareSystem "Cascade" "Coordinates artifact-driven delivery in a Git repository." {
    properties {
        "cascade.semanticId" "element.system.cascade"
    }

    war_room = container "War Room" "Presents pinned architecture." "Python HTTP" {
        properties {
            "cascade.semanticId" "element.container.war-room"
        }
    }
    cli = container "Operator CLI" "Starts the workspace." "Python CLI" {
        properties {
            "cascade.semanticId" "element.container.cli"
        }
        workspace_commands = component "Workspace commands" "Negotiates launcher and worker startup." "cascade.workspace" {
            properties {
                "cascade.semanticId" "element.component.workspace-commands"
            }
        }
    }
    supervisor = container "Service" "Coordinates delivery." "Python" {
        properties {
            "cascade.semanticId" "element.container.supervisor"
        }

        agent_component = component "Agent runtime" "Normalizes provider turns." "cascade.agent" {
            properties {
                "cascade.semanticId" "element.component.agent"
            }
        }
        team_component = component "Tier teams" "Validates exact review candidates." "cascade.review_validation" {
            properties {
                "cascade.semanticId" "element.component.teams"
            }
        }
        workspace_component = component "Workspace" "Owns checkout admission." "cascade.workspace" {
            properties {
                "cascade.semanticId" "element.component.workspace"
            }
        }
        boss_component = component "Boss" "Consumes guarded closeout evidence." "cascade.boss" {
            properties {
                "cascade.semanticId" "element.component.boss"
            }
        }
    }
}

code_agent_runner = element "run_role" "Function" "Dispatches a role turn through its selected provider." {
    properties {
        "cascade.semanticId" "element.code.agent.runner"
        "cascade.parent" "element.component.agent"
        "cascade.sourcePath" "cascade/agent/adapter.py"
        "cascade.sourceSymbol" "run_role"
    }
}

code_teams_candidate_validate = element "validate_exact_merge_candidate" "Function" "Freshly validate one exact merge result." {
    properties {
        "cascade.semanticId" "element.code.teams.candidate-validate"
        "cascade.parent" "element.component.teams"
        "cascade.sourcePath" "cascade/review_validation.py"
        "cascade.sourceSymbol" "validate_exact_merge_candidate"
    }
}

code_workspace_checkout_history = element "_prove_integration_checkout_history" "Function" "Fence one unregistered checkout to its base and canonical board history." {
    properties {
        "cascade.semanticId" "element.code.workspace.checkout-history"
        "cascade.parent" "element.component.workspace"
        "cascade.sourcePath" "cascade/workspace/integration_worktree.py"
        "cascade.sourceSymbol" "_prove_integration_checkout_history"
    }
}

code_boss_merged_epic = element "_complete_registered_epic" "Function" "Close the Epic on a verified merge of the registered review." {
    properties {
        "cascade.semanticId" "element.code.boss.merged-epic"
        "cascade.parent" "element.component.boss"
        "cascade.sourcePath" "cascade/boss/epic_complete.py"
        "cascade.sourceSymbol" "_complete_registered_epic"
    }
}

code_cli_protocol_compatibility = element "assess_protocol_compatibility" "Function" "Require a positive protocol intersection without granting admission." {
    properties {
        "cascade.semanticId" "element.code.cli.protocol-compatibility"
        "cascade.parent" "element.component.workspace-commands"
        "cascade.sourcePath" "cascade/workspace/launcher_protocol.py"
        "cascade.sourceSymbol" "assess_protocol_compatibility"
    }
}

code_cli_full_pair_adoption = element "adopt_full_pair_handoff" "Function" "Validate the post-exec descriptor handoff." {
    properties {
        "cascade.semanticId" "element.code.cli.full-pair-adoption"
        "cascade.parent" "element.component.workspace-commands"
        "cascade.sourcePath" "cascade/workspace/full_pair_activation.py"
        "cascade.sourceSymbol" "adopt_full_pair_handoff"
    }
}

operator_uses_war_room = operator -> war_room "Uses" {
    properties {
        "cascade.semanticId" "relationship.operator-uses-war-room"
    }
}
war_room_calls_supervisor = war_room -> supervisor "Invokes" {
    properties {
        "cascade.semanticId" "relationship.war-room-calls-supervisor"
    }
}
teams_use_agent = team_component -> agent_component "Runs an approved validator" {
    properties {
        "cascade.semanticId" "relationship.teams-use-agent"
    }
}
"""


def _git(root: Path, *args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=root, text=True).strip()


def _commit(root: Path, message: str) -> str:
    subprocess.run(["git", "add", "."], cwd=root, check=True)
    subprocess.run(["git", "commit", "-qm", message], cwd=root, check=True)
    return _git(root, "rev-parse", "HEAD")


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _start(root: Path):
    server = serve(root=root, port=_free_port())
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, thread, f"http://127.0.0.1:{server.server_port}"


def _stop(server, thread: threading.Thread) -> None:  # type: ignore[no-untyped-def]
    server.shutdown()
    server.server_close()
    thread.join(timeout=5)


def _request_json(url: str, payload: dict[str, object] | None = None):
    request = urllib.request.Request(
        url,
        data=(json.dumps(payload).encode() if payload is not None else None),
        headers=({"Content-Type": "application/json"} if payload is not None else {}),
        method=("POST" if payload is not None else "GET"),
    )
    try:
        with urllib.request.urlopen(request) as response:
            return response.status, json.loads(response.read())
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read())


def _install_model(root: Path, *, system_name: str | None = None) -> ProjectContext:
    project = ProjectContext.colocated(root)
    resolve_design_ownership(project, ".")
    shutil.copytree(VERSIONED_MODEL, project.editable_architecture_root)
    _limit_model_views(project.editable_architecture_root)
    source = root / "cascade" / "agent" / "adapter.py"
    source.parent.mkdir(parents=True, exist_ok=True)
    source.write_text(
        "def run_role():\n    \"\"\"Dispatch a provider role turn.\"\"\"\n",
        encoding="utf-8",
    )
    validator = root / "cascade" / "review_validation.py"
    validator.write_text(
        "def validate_exact_merge_candidate():\n"
        "    \"\"\"Freshly validate one exact merge result.\"\"\"\n",
        encoding="utf-8",
    )
    integration = root / "cascade" / "workspace" / "integration_worktree.py"
    integration.parent.mkdir(parents=True, exist_ok=True)
    integration.write_text(
        "def _prove_integration_checkout_history():\n"
        "    \"\"\"Fence one unregistered checkout.\"\"\"\n",
        encoding="utf-8",
    )
    epic_complete = root / "cascade" / "boss" / "epic_complete.py"
    epic_complete.parent.mkdir(parents=True, exist_ok=True)
    epic_complete.write_text(
        "def _complete_registered_epic():\n"
        "    \"\"\"Return the reviewed remote doc.\"\"\"\n",
        encoding="utf-8",
    )
    launcher_protocol = root / "cascade" / "workspace" / "launcher_protocol.py"
    launcher_protocol.write_text(
        "def assess_protocol_compatibility():\n"
        "    \"\"\"Require positive protocol compatibility.\"\"\"\n",
        encoding="utf-8",
    )
    full_pair = root / "cascade" / "workspace" / "full_pair_activation.py"
    full_pair.write_text(
        "def adopt_full_pair_handoff():\n"
        "    \"\"\"Validate the post-exec descriptor handoff.\"\"\"\n",
        encoding="utf-8",
    )
    if system_name is not None:
        model = project.editable_architecture_root / "model.dsl"
        model.write_text(
            model.read_text(encoding="utf-8").replace(
                'cascade = softwareSystem "Cascade"',
                f'cascade = softwareSystem "{system_name}"',
            ),
            encoding="utf-8",
        )
    return project


def _limit_model_views(architecture: Path) -> None:
    """Keep the proof bounded to the semantic model and views it browses."""

    architecture.joinpath("model.dsl").write_text(JOURNEY_MODEL, encoding="utf-8")
    architecture.joinpath("views.dsl").write_text(JOURNEY_VIEWS, encoding="utf-8")
    contract_path = architecture / "workspace.contract.json"
    contract = json.loads(contract_path.read_text(encoding="utf-8"))
    semantic_ids = {
        "element.person.operator",
        "element.system.cascade",
        "element.container.war-room",
        "element.container.supervisor",
        "element.container.cli",
        "element.component.agent",
        "element.component.teams",
        "element.component.workspace",
        "element.component.boss",
        "element.component.workspace-commands",
        "element.code.agent.runner",
        "element.code.teams.candidate-validate",
        "element.code.workspace.checkout-history",
        "element.code.boss.merged-epic",
        "element.code.cli.protocol-compatibility",
        "element.code.cli.full-pair-adoption",
    }
    relationship_ids = {
        "relationship.operator-uses-war-room",
        "relationship.war-room-calls-supervisor",
        "relationship.teams-use-agent",
    }
    contract["elements"] = [
        element
        for element in contract["elements"]
        if element["semantic_id"] in semantic_ids
    ]
    contract["relationships"] = [
        relationship
        for relationship in contract["relationships"]
        if relationship["semantic_id"] in relationship_ids
    ]
    contract["views"] = [
        view
        for view in contract["views"]
        if view["key"]
        in {
            "cascade-context",
            "cascade-containers",
            "cascade-supervisor-components",
            "cascade-cli-components",
            "cascade-agent-code",
            "cascade-teams-code",
            "cascade-workspace-code",
            "cascade-boss-code",
            "cascade-workspace-commands-code",
        }
    ]
    contract_path.write_text(
        json.dumps(contract, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )


def _add_worktree(root: Path, work_id: str, base: str) -> Path:
    worktree = root / ".cascade" / "worktrees" / f"feat_{work_id}"
    worktree.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["git", "worktree", "add", "-qb", f"feat/{work_id}", str(worktree), base],
        cwd=root,
        check=True,
    )
    return worktree


def _record_context_review(
    store_project: ProjectContext, branch: Path, revision: str
) -> ArchitectureReviewUnit:
    """Attach reviewed citations to the exact branch snapshot used by Chromium."""

    project = ProjectContext.colocated(branch)
    contract = create_architecture_model_ref(
        project, ".", "workspace.contract.json", owning_work="feat_branch"
    )
    sources = tuple(
        create_architecture_model_ref(
            project, ".", name, owning_work="feat_branch"
        )
        for name in ("workspace.dsl", "model.dsl", "views.dsl")
    )
    binding = ArchitectureModelBinding(
        PinnedArchitectureArtifact(
            contract, _digest(branch / contract.repository_path)
        ),
        tuple(
            PinnedArchitectureArtifact(
                source, _digest(branch / source.repository_path)
            )
            for source in sources
        ),
        "1" * 64,
        "2" * 64,
        (),
        "3" * 64,
        "4" * 64,
    )
    plan_path = Path("FEATURE.md")
    design = create_architecture_artifact_ref(
        project, ".", owning_work="feat_branch"
    )
    unit = ArchitectureReviewUnit(
        "feat_branch",
        "feature_architect",
        project.target_repository_key,
        Path("."),
        Path("."),
        store_project.target.repository_key,
        "epic:epic_browser",
        project.target_repository_key,
        "target",
        Path("."),
        None,
        ArchitectureBaseline.empty(),
        None,
        None,
        1,
        "reviewed",
        PinnedDocumentRef(
            store_project.target.repository_key,
            "target",
            plan_path,
            revision,
            _digest(branch / plan_path),
        ),
        PinnedArchitectureArtifact(design, _digest(branch / design.repository_path)),
        binding,
        ("REQ-BRANCH-CONTEXT",),
        ("DEC-BRANCH-PIN",),
        ("cascade-context", "cascade-containers"),
        ("feat_branch",),
        "diagram_change",
        "The branch snapshot carries its exact reviewed documentation context.",
    )
    ArchitectureReviewStore(store_project).save(unit)
    return unit


def _record_split_review(
    project: ProjectContext, code_revision: str, documentation_revision: str
) -> tuple[ArchitectureReviewUnit, str]:
    """Record the real durable code/docs association consumed by browsing."""

    docs = project.architecture_repository.root
    contract = create_architecture_model_ref(
        project, ".", "workspace.contract.json", owning_work="feat_split"
    )
    sources = tuple(
        create_architecture_model_ref(project, ".", name, owning_work="feat_split")
        for name in ("workspace.dsl", "model.dsl", "views.dsl")
    )
    binding = ArchitectureModelBinding(
        PinnedArchitectureArtifact(contract, _digest(docs / contract.repository_path)),
        tuple(
            PinnedArchitectureArtifact(source, _digest(docs / source.repository_path))
            for source in sources
        ),
        "1" * 64,
        "2" * 64,
        (),
        "3" * 64,
        "4" * 64,
    )
    plan_path = Path("FEATURE.md")
    design = create_architecture_artifact_ref(project, ".", owning_work="feat_split")
    unit = ArchitectureReviewUnit(
        "feat_split",
        "feature_architect",
        project.target_repository_key,
        Path("."),
        Path("."),
        project.target.repository_key,
        "epic:epic_split",
        project.architecture_repository.repository_key,
        "tracking",
        Path("."),
        None,
        ArchitectureBaseline.empty(),
        None,
        None,
        1,
        "reviewed",
        PinnedDocumentRef(
            project.architecture_repository.repository_key,
            "tracking",
            plan_path,
            documentation_revision,
            _digest(docs / plan_path),
        ),
        PinnedArchitectureArtifact(design, _digest(docs / design.repository_path)),
        binding,
        ("REQ-SPLIT-PIN",),
        ("DEC-SPLIT-ASSOCIATION",),
        ("cascade-context",),
        ("feat_split",),
        "diagram_change",
        "The accepted lineage binds distinct code and documentation commits.",
    )
    store = ArchitectureReviewStore(project)
    store.save(unit)
    accepted = store.accept(
        unit.review_unit_id,
        accepted_code_head=code_revision,
        accepted_documentation_head=documentation_revision,
        expected_generation=None,
    )
    return unit, accepted.pointer_id


def _evidence_dir() -> Path | None:
    value = os.environ.get("CASCADE_BRANCH_BROWSER_EVIDENCE_DIR")
    if not value:
        return None
    destination = Path(value).resolve()
    destination.mkdir(parents=True, exist_ok=True)
    return destination


def _capture(page, name: str) -> None:  # type: ignore[no-untyped-def]
    destination = _evidence_dir()
    if destination is not None:
        page.screenshot(path=destination / name, full_page=True)


def _record_evidence(name: str, payload: dict[str, object]) -> None:
    destination = _evidence_dir()
    if destination is not None:
        (destination / name).write_text(
            json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )


def _wait_for_snapshot(page, *, timeout: int = 240_000) -> None:  # type: ignore[no-untyped-def]
    page.locator("#architecture-ready:not([hidden])").wait_for(timeout=timeout)
    page.locator("#architecture-viewer .semantic-c4-svg").wait_for(timeout=20_000)


def _select_context(page, label: str) -> None:  # type: ignore[no-untyped-def]
    select = page.locator("#architecture-context")
    options = select.locator("option")
    index = next(
        i for i, value in enumerate(options.all_text_contents()) if label in value
    )
    value = options.nth(index).get_attribute("value")
    assert value
    select.select_option(value=value)


@pytest.fixture(scope="module")
def real_browser():
    playwright = pytest.importorskip("playwright.sync_api")
    if shutil.which("docker") is None:
        pytest.skip("Docker is required for the real Structurizr journey")
    inspected = subprocess.run(
        ["docker", "image", "inspect", STRUCTURIZR_IMAGE],
        capture_output=True,
        text=True,
    )
    if inspected.returncode:
        pytest.skip("the pinned Structurizr image is unavailable")
    with playwright.sync_playwright() as runtime:
        try:
            browser = runtime.chromium.launch(headless=True)
        except playwright.Error as exc:
            pytest.skip(f"Chromium is unavailable: {exc}")
        try:
            yield browser
        finally:
            browser.close()


def test_branch_architecture_is_pinned_navigable_and_refreshes_whole_snapshot(
    tmp_path: Path, real_browser,
) -> None:
    root = make_repo(tmp_path)
    root.joinpath(".gitignore").write_text(".cascade/\n", encoding="utf-8")
    root.joinpath("FEATURE.md").write_text(
        "# Branch architecture\n\n"
        "- `REQ-BRANCH-CONTEXT` — Keep architecture context pinned.\n"
        "- `DEC-BRANCH-PIN` — Never substitute tracking HEAD.\n",
        encoding="utf-8",
    )
    root.joinpath("DESIGN.md").write_text(
        "# Browser architecture design\n",
        encoding="utf-8",
    )
    main_project = _install_model(root)
    main_revision = _commit(root, "main architecture")

    branch = _add_worktree(root, "feat_branch", main_revision)
    branch_model = ProjectContext.colocated(branch).editable_architecture_root / "model.dsl"
    branch_model.write_text(
        branch_model.read_text(encoding="utf-8").replace(
            'softwareSystem "Cascade"', 'softwareSystem "Branch Atlas"', 1
        ),
        encoding="utf-8",
    )
    branch.joinpath("FEATURE.md").write_text(
        "# Branch architecture\n\n"
        "- `REQ-BRANCH-CONTEXT` — Open context from this branch revision.\n"
        "- `DEC-BRANCH-PIN` — Never substitute tracking HEAD.\n",
        encoding="utf-8",
    )
    branch_revision = _commit(branch, "different branch architecture")
    branch_review = _record_context_review(main_project, branch, branch_revision)

    detached = _add_worktree(root, "feat_detached", main_revision)
    subprocess.run(["git", "checkout", "--detach", main_revision], cwd=detached, check=True)
    detached_model = ProjectContext.colocated(detached).editable_architecture_root / "model.dsl"
    detached_model.write_text(
        detached_model.read_text(encoding="utf-8").replace(
            'softwareSystem "Cascade"', 'softwareSystem "DIRTY SECRET"', 1
        ),
        encoding="utf-8",
    )

    missing = _add_worktree(root, "feat_missing", main_revision)
    shutil.rmtree(ProjectContext.colocated(missing).editable_architecture_root)
    missing_revision = _commit(missing, "remove branch architecture")

    broken = _add_worktree(root, "feat_broken", main_revision)
    broken_model = ProjectContext.colocated(broken).editable_architecture_root / "model.dsl"
    broken_model.write_text(
        broken_model.read_text(encoding="utf-8") + "\nthis is not structurizr dsl !!!\n",
        encoding="utf-8",
    )
    broken_revision = _commit(broken, "broken branch architecture")

    save_registry(root, [
        IntegrationWorktree("feature", "feat_branch", "feat/feat_branch", branch, main_revision),
        IntegrationWorktree("feature", "feat_detached", "feat/feat_detached", detached, main_revision),
        IntegrationWorktree("feature", "feat_missing", "feat/feat_missing", missing, main_revision),
        IntegrationWorktree("feature", "feat_broken", "feat/feat_broken", broken, main_revision),
    ])

    server, thread, base = _start(root)
    try:
        page = real_browser.new_page(viewport={"width": 1440, "height": 1000})
        page.goto(base + "/?tab=architecture", wait_until="domcontentloaded")
        _wait_for_snapshot(page)
        main_snapshot = re.search(r"snapshot=([^&]+)", page.url)
        assert main_snapshot
        main_snapshot_id = main_snapshot.group(1)

        # The session checkout is the default and all provenance is readable.
        assert page.locator("#architecture-context").input_value()
        provenance = page.locator("#architecture-provenance-list").inner_text()
        assert "Session target" in provenance
        assert "main" in provenance
        assert main_revision in provenance
        source_links = page.locator("#architecture-source-list a")
        assert source_links.count() >= 4
        source_url = source_links.filter(has_text="model.dsl").get_attribute("href")
        assert source_url
        with urllib.request.urlopen(base + source_url) as response:
            assert b'softwareSystem "Cascade"' in response.read()

        view = page.locator("#architecture-view")
        labels = view.locator("option").all_text_contents()
        context_index = next(i for i, value in enumerate(labels) if "cascade-context" in value)
        view.select_option(index=context_index)
        cascade = page.locator('[aria-label="element element.system.cascade"]')
        cascade.click()
        assert "cascade-containers" in view.input_value()
        supervisor = page.locator('[aria-label="element element.container.supervisor"]')
        supervisor.click()
        assert "cascade-supervisor-components" in view.input_value()
        agent = page.locator('[aria-label="element element.component.agent"]')
        agent.click()
        assert "cascade-agent-code" in view.input_value()

        # The Code target restores from a deep link and opens source from the
        # exact pinned revision rather than the mutable checkout.
        runner = page.locator('[aria-label="element element.code.agent.runner"]')
        runner.click()
        assert "run_role" in page.locator("#architecture-target-detail").inner_text()
        deep_link = page.url
        assert "snapshot=architecture-snapshot-" in deep_link
        assert "view=cascade-agent-code" in deep_link
        assert "target=element.code.agent.runner" in deep_link
        page.reload(wait_until="domcontentloaded")
        _wait_for_snapshot(page, timeout=30_000)
        assert page.locator(
            '[aria-label="element element.code.agent.runner"]'
        ).get_attribute("aria-pressed") == "true"
        page.locator("#architecture-target-detail button", has_text="Open pinned source").click()
        source_preview = page.locator("#architecture-document-preview-body")
        source_preview.filter(has_text="Dispatch a provider role turn").wait_for()
        assert "def run_role" in source_preview.inner_text()

        # The exact-candidate Code node is independently restorable and its
        # source binding resolves at the same pinned revision.
        teams_link = deep_link.replace(
            "view=cascade-agent-code", "view=cascade-teams-code"
        ).replace(
            "target=element.code.agent.runner",
            "target=element.code.teams.candidate-validate",
        )
        page.goto(teams_link, wait_until="domcontentloaded")
        _wait_for_snapshot(page, timeout=30_000)
        assert "cascade-teams-code" in view.input_value()
        assert page.locator(
            '[aria-label="element element.code.teams.candidate-validate"]'
        ).get_attribute("aria-pressed") == "true"
        page.locator("#architecture-target-detail button", has_text="Open pinned source").click()
        source_preview.filter(has_text="freshly validate one exact merge result").wait_for()
        assert "def validate_exact_merge_candidate" in source_preview.inner_text()

        # Checkout and closeout admission nodes are reachable at Code level,
        # restorable by semantic deep link, and open their pinned declarations.
        workspace_link = teams_link.replace(
            "view=cascade-teams-code", "view=cascade-workspace-code"
        ).replace(
            "target=element.code.teams.candidate-validate",
            "target=element.code.workspace.checkout-history",
        )
        page.goto(workspace_link, wait_until="domcontentloaded")
        _wait_for_snapshot(page, timeout=30_000)
        assert page.locator(
            '[aria-label="element element.code.workspace.checkout-history"]'
        ).get_attribute("aria-pressed") == "true"
        page.locator("#architecture-target-detail button", has_text="Open pinned source").click()
        source_preview.filter(has_text="Fence one unregistered checkout").wait_for()
        assert "def _prove_integration_checkout_history" in source_preview.inner_text()

        boss_link = workspace_link.replace(
            "view=cascade-workspace-code", "view=cascade-boss-code"
        ).replace(
            "target=element.code.workspace.checkout-history",
            "target=element.code.boss.merged-epic",
        )
        page.goto(boss_link, wait_until="domcontentloaded")
        _wait_for_snapshot(page, timeout=30_000)
        assert page.locator(
            '[aria-label="element element.code.boss.merged-epic"]'
        ).get_attribute("aria-pressed") == "true"
        page.locator("#architecture-target-detail button", has_text="Open pinned source").click()
        source_preview.filter(has_text="reviewed remote doc").wait_for()
        assert "def _complete_registered_epic" in source_preview.inner_text()

        # The fenced full-pair adoption node is reachable through the Operator
        # CLI component, deep-link restorable, and source-bound.
        protocol_link = boss_link.replace(
            "view=cascade-boss-code", "view=cascade-workspace-commands-code"
        ).replace(
            "target=element.code.boss.merged-epic",
            "target=element.code.cli.full-pair-adoption",
        )
        page.goto(protocol_link, wait_until="domcontentloaded")
        _wait_for_snapshot(page, timeout=30_000)
        assert page.locator(
            '[aria-label="element element.code.cli.full-pair-adoption"]'
        ).get_attribute("aria-pressed") == "true"
        page.locator("#architecture-target-detail button", has_text="Open pinned source").click()
        source_preview.filter(has_text="post-exec descriptor").wait_for()
        assert "def adopt_full_pair_handoff" in source_preview.inner_text()

        # Level up traverses Code → Components → Containers → Context.
        page.locator("#architecture-back").click()
        assert "components" in view.input_value()
        page.locator("#architecture-back").click()
        assert "cascade-containers" in view.input_value()
        relationship = page.locator(
            '[aria-label="relationship relationship.operator-uses-war-room"]'
        )
        relationship.click()
        details = page.locator("#architecture-target-detail").inner_text()
        assert "Relationship" in details and "→" in details
        page.locator("#architecture-back").click()
        assert "cascade-context" in view.input_value()

        # The real shared viewer retains fit, zoom, and pan controls.
        svg = page.locator("#architecture-viewer .semantic-c4-svg")
        fitted = svg.get_attribute("viewBox")
        page.locator("#architecture-viewer button", has_text="Zoom in").click()
        assert svg.get_attribute("viewBox") != fitted
        page.locator("#architecture-viewer button", has_text="Fit").click()
        assert svg.get_attribute("viewBox") == fitted
        page.evaluate(
            """() => {
              const svg = document.querySelector('#architecture-viewer svg');
              svg.dispatchEvent(new PointerEvent('pointerdown', {bubbles: true,
                button: 0, pointerId: 7, clientX: 5, clientY: 5}));
              svg.dispatchEvent(new PointerEvent('pointermove', {bubbles: true,
                button: 0, pointerId: 7, clientX: 45, clientY: 25}));
              svg.dispatchEvent(new PointerEvent('pointerup', {bubbles: true,
                button: 0, pointerId: 7, clientX: 45, clientY: 25}));
            }"""
        )
        assert svg.get_attribute("viewBox") != fitted
        page.locator("#architecture-viewer button", has_text="Fit").click()

        # A distinct known branch stays responsive while its real render runs.
        _select_context(page, "feat_branch")
        page.locator("#war-room-board-tab").click()
        assert page.locator("#war-room-board-panel").is_visible()
        page.locator("#war-room-architecture-tab").click()
        page.wait_for_function(
            "revision => document.querySelector('#architecture-provenance-list').textContent.includes(revision)",
            arg=branch_revision,
            timeout=240_000,
        )
        _wait_for_snapshot(page)
        branch_snapshot = re.search(r"snapshot=([^&]+)", page.url)
        assert branch_snapshot
        status, branch_payload = _request_json(
            base + f"/api/architecture/snapshots/{branch_snapshot.group(1)}"
        )
        assert status == 200
        assert branch_payload["associated_review"]["review_unit_id"] == (
            branch_review.review_unit_id
        )
        assert "Branch Atlas" in page.locator(
            '[aria-label="element element.system.cascade"]'
        ).get_attribute("aria-description")
        _capture(page, "branch-browsing.png")

        # The Architecture tab resolves the same two reviewed documents for
        # both cited views, and opens source/full Markdown only on demand.
        view = page.locator("#architecture-view")
        context_index = next(
            index
            for index, label in enumerate(view.locator("option").all_text_contents())
            if "cascade-context" in label
        )
        view.select_option(index=context_index)
        requirement = page.locator(
            ".architecture-context-row", has_text="REQ-BRANCH-CONTEXT"
        )
        requirement.wait_for()
        assert page.locator(
            ".architecture-context-row", has_text="DEC-BRANCH-PIN"
        ).count() == 1
        assert branch_revision in requirement.inner_text()
        requirement.locator("button", has_text="Open source section").click()
        page.locator(
            "#architecture-document-preview-body",
            has_text="Open context from this branch revision",
        ).wait_for()
        requirement.locator("button", has_text="Open full document").click()
        preview = page.locator("#architecture-document-preview-body")
        preview.filter(has_text="Never substitute tracking HEAD").wait_for()
        assert "Branch architecture" in preview.inner_text()

        container_index = next(
            index
            for index, label in enumerate(view.locator("option").all_text_contents())
            if "cascade-containers" in label
        )
        view.select_option(index=container_index)
        page.locator(
            ".architecture-context-row", has_text="REQ-BRANCH-CONTEXT"
        ).wait_for()
        assert page.locator(
            ".architecture-context-row", has_text="DEC-BRANCH-PIN"
        ).count() == 1
        code_index = next(
            index
            for index, label in enumerate(view.locator("option").all_text_contents())
            if "cascade-agent-code" in label
        )
        view.select_option(index=code_index)
        runner = page.locator('[aria-label="element element.code.agent.runner"]')
        runner.click()
        page.locator(
            "#architecture-documentation-content",
            has_text="Unmapped target",
        ).wait_for()
        documentation_text = page.locator(
            "#architecture-documentation-content"
        ).inner_text()
        assert "Ownership context only" in documentation_text
        explicit_group = page.locator(".architecture-context-group").filter(
            has=page.locator("h4", has_text="Explicit target links")
        )
        assert "REQ-BRANCH-CONTEXT" not in explicit_group.inner_text()
        assert "REQ-BRANCH-CONTEXT" not in documentation_text

        pinned_snapshot = re.search(r"snapshot=([^&]+)", page.url)
        assert pinned_snapshot
        old_snapshot_id = pinned_snapshot.group(1)
        old_source_url = page.locator(
            "#architecture-source-list a", has_text="model.dsl"
        ).get_attribute("href")
        assert old_source_url

        # Board refreshes do not admit more rendering work for an open snapshot.
        ledger_path = root / ".cascade" / "c4-render-operations.json"
        operation_count = len(json.loads(ledger_path.read_text())["operations"])
        page.evaluate(
            """async () => { for (let i = 0; i < 3; i += 1) {
              const response = await fetch('/api/board'); if (!response.ok) throw Error(response.status);
            }}"""
        )
        assert len(json.loads(ledger_path.read_text())["operations"]) == operation_count

        branch_model.write_text(
            branch_model.read_text(encoding="utf-8").replace(
                "Coordinates artifact-driven delivery", "Coordinates refreshed delivery"
            ),
            encoding="utf-8",
        )
        refreshed_revision = _commit(branch, "advance branch head")
        status, head = _request_json(
            base + f"/api/architecture/snapshots/{old_snapshot_id}/status"
        )
        assert status == 200
        assert head["schema_version"] == 1
        assert head["snapshot_id"] == old_snapshot_id
        assert head["state"] == "changed"
        assert head["changed"] is True
        assert head["pinned_revision"] == branch_revision
        assert head["current_revision"] == refreshed_revision
        assert branch_revision in page.locator("#architecture-provenance-list").inner_text()
        with urllib.request.urlopen(base + old_source_url) as response:
            assert b"Coordinates artifact-driven delivery" in response.read()
        page.locator("#architecture-update-indicator").wait_for(timeout=20_000)
        for width in (390, 768, 1440):
            page.set_viewport_size({"width": width, "height": 1000})
            page.locator("#architecture-refresh-snapshot").focus()
            assert page.locator("#architecture-refresh-snapshot").evaluate(
                "element => document.activeElement === element"
            )
            _capture(page, f"stale-pin-{width}.png")
        page.locator("#architecture-refresh-snapshot").click()
        page.wait_for_function(
            "revision => document.querySelector('#architecture-provenance-list').textContent.includes(revision)",
            arg=refreshed_revision,
            timeout=240_000,
        )
        _wait_for_snapshot(page)
        assert old_snapshot_id not in page.url
        # The SVG and the debounced documentation lookup finish independently.
        page.locator("#architecture-documentation-content", has_text=refreshed_revision).wait_for()
        assert page.locator(
            ".architecture-context-row", has_text="REQ-BRANCH-CONTEXT"
        ).count() == 0
        page.locator("#architecture-documentation-content").filter(
            has_text=refreshed_revision
        ).wait_for(timeout=20_000)

        # Detached/dirty metadata is honest and dirty model bytes never leak.
        _select_context(page, "feat_detached")
        page.wait_for_function(
            "() => document.querySelector('#architecture-provenance-list').textContent.includes('Detached HEAD')",
            timeout=30_000,
        )
        _wait_for_snapshot(page)
        detached_provenance = page.locator("#architecture-provenance-list").inner_text()
        assert "Detached HEAD" in detached_provenance
        assert "Dirty (uncommitted edits excluded)" in detached_provenance
        detached_source = page.locator(
            "#architecture-source-list a", has_text="model.dsl"
        ).get_attribute("href")
        assert detached_source
        with urllib.request.urlopen(base + detached_source) as response:
            body = response.read()
        assert b'DIRTY SECRET' not in body
        assert b'softwareSystem "Cascade"' in body
        _capture(page, "detached-dirty.png")

        # Missing content and a genuine renderer failure remain explicit.
        _select_context(page, "feat_missing")
        page.locator("#architecture-status").filter(
            has_text="No versioned architecture model"
        ).wait_for(timeout=10_000)
        assert missing_revision in page.locator("#architecture-provenance-list").inner_text()
        for width in (390, 768, 1440):
            page.set_viewport_size({"width": width, "height": 1000})
            page.locator("#architecture-context").focus()
            assert page.locator("#architecture-context").evaluate(
                "element => document.activeElement === element"
            )
            _capture(page, f"missing-model-{width}.png")

        _select_context(page, "feat_broken")
        page.locator("#architecture-status").filter(
            has_text="could not be rendered"
        ).wait_for(timeout=240_000)
        assert broken_revision in page.locator("#architecture-provenance-list").inner_text()
        assert page.locator("#war-room-architecture-tab").is_enabled()
        for width in (390, 768, 1440):
            page.set_viewport_size({"width": width, "height": 1000})
            page.locator("#war-room-architecture-tab").focus()
            assert page.locator("#war-room-architecture-tab").evaluate(
                "element => document.activeElement === element"
            )
            _capture(page, f"render-failed-{width}.png")
        _record_evidence(
            "colocated-revisions.json",
            {
                "main_revision": main_revision,
                "branch_revision": branch_revision,
                "refreshed_branch_revision": refreshed_revision,
                "detached_revision": main_revision,
                "missing_model_revision": missing_revision,
                "broken_model_revision": broken_revision,
                "branch_review_unit_id": branch_review.review_unit_id,
                "initial_branch_snapshot_id": old_snapshot_id,
                "structurizr_image": STRUCTURIZR_IMAGE,
                "renderer_settings": C4RenderSettings().cache_payload(),
            },
        )

        # A derived artifact corrupted after successful display must leave the
        # ready state on the next real browser read; it is never shown stale.
        snapshot_rows = json.loads(
            (root / ".cascade/architecture-browsing-snapshots.json").read_text()
        )["snapshots"]
        operation_id = snapshot_rows[main_snapshot_id]["render_operation_id"]
        render_rows = json.loads(
            (root / ".cascade/c4-render-operations.json").read_text()
        )["operations"]
        artifact_directory = Path(
            render_rows[operation_id]["artifact"]["artifact_directory"]
        )
        (artifact_directory / "manifest.json").unlink()
        _select_context(page, "Session target")
        page.locator("#architecture-status").filter(
            has_text="could not be rendered"
        ).wait_for(timeout=20_000)
        assert page.locator("#architecture-ready").is_hidden()
        for width in (390, 768, 1440):
            page.set_viewport_size({"width": width, "height": 1000})
            page.locator("#architecture-context").focus()
            assert page.locator("#architecture-context").evaluate(
                "element => document.activeElement === element"
            )
            _capture(page, f"corrupt-artifact-{width}.png")

        # Snapshot/resource identifiers are the authorization boundary.
        forged = old_snapshot_id[:-1] + ("0" if old_snapshot_id[-1] != "0" else "1")
        assert _request_json(base + f"/api/architecture/snapshots/{forged}")[0] == 404
        forged_resource = old_source_url.rsplit("/", 1)[0] + "/not-authorized"
        try:
            urllib.request.urlopen(base + forged_resource)
        except urllib.error.HTTPError as exc:
            assert exc.code == 404
        else:
            raise AssertionError("forged architecture resource was readable")
        page.close()
    finally:
        _stop(server, thread)
        # Keep the global renderer cache assertion tied to the configured root.
        assert main_project.target.root == root


def test_split_repository_requires_and_applies_an_explicit_documentation_ref(
    tmp_path: Path, real_browser,
) -> None:
    target = make_repo(tmp_path / "target")
    tracking = make_repo(tmp_path / "tracking")
    target.joinpath(".gitignore").write_text(".cascade/\n", encoding="utf-8")
    project = ProjectContext.split(
        target, tracking, architecture_destination="tracking"
    )
    resolve_design_ownership(project, ".")
    target.joinpath("code.txt").write_text("accepted code\n", encoding="utf-8")
    code_revision = _commit(target, "code and architecture mapping")
    shutil.copytree(VERSIONED_MODEL, project.editable_architecture_root)
    _limit_model_views(project.editable_architecture_root)
    tracking.joinpath("FEATURE.md").write_text(
        "# Split architecture\n\n"
        "- `REQ-SPLIT-PIN` — Bind code to reviewed documentation.\n"
        "- `DEC-SPLIT-ASSOCIATION` — Never infer tracking HEAD.\n",
        encoding="utf-8",
    )
    project.design_path().parent.mkdir(parents=True, exist_ok=True)
    project.design_path().write_text("# Split architecture design\n", encoding="utf-8")
    documentation_revision = _commit(tracking, "split architecture model")
    review, accepted_pointer_id = _record_split_review(
        project, code_revision, documentation_revision
    )
    set_project_context(project)
    try:
        exact = context_catalog(target)["contexts"][0]
        assert exact["documentation_revision"] == documentation_revision
        assert exact["association"] == {
            "provenance": "accepted_lineage",
            "evidence_id": accepted_pointer_id,
        }
        server, thread, base = _start(target)
        try:
            page = real_browser.new_page(viewport={"width": 1200, "height": 900})
            page.goto(base + "/?tab=architecture", wait_until="domcontentloaded")
            _wait_for_snapshot(page)
            exact_provenance = page.locator("#architecture-provenance-list").inner_text()
            assert code_revision in exact_provenance
            assert documentation_revision in exact_provenance
            assert "accepted_lineage" in exact_provenance
            assert accepted_pointer_id in exact_provenance
            assert "Cascade" in page.locator(
                '[aria-label="element element.system.cascade"]'
            ).get_attribute("aria-description")
            _capture(page, "split-exact-association.png")

            # A real code HEAD update has no recorded association. A fresh
            # route load must not infer the distinct tracking HEAD.
            target.joinpath("code.txt").write_text(
                "accepted code\nunassociated code update\n", encoding="utf-8"
            )
            unassociated_code_revision = _commit(target, "unassociated code head")
            assert unassociated_code_revision != code_revision
            assert _git(tracking, "rev-parse", "HEAD") == documentation_revision
            page.goto(base + "/?tab=architecture", wait_until="domcontentloaded")
            choice = page.locator("#architecture-documentation-choice")
            choice.wait_for(timeout=10_000)
            assert "tracking HEAD will not be guessed" in page.locator(
                "#architecture-status"
            ).inner_text()
            _capture(page, "split-absent-association.png")
            refs = page.locator("#architecture-documentation-ref")
            assert documentation_revision in " ".join(
                refs.locator("option").all_text_contents()
            )
            refs.select_option(index=1)
            selected_ref = refs.input_value()
            assert selected_ref.startswith("documentation-")
            page.locator("#architecture-use-documentation-ref").click()
            _wait_for_snapshot(page)
            provenance = page.locator("#architecture-provenance-list").inner_text()
            assert unassociated_code_revision in provenance
            assert documentation_revision in provenance
            assert "user_selected" in provenance
            assert selected_ref in provenance
            _capture(page, "split-explicit-selection.png")
            _record_evidence(
                "split-revisions.json",
                {
                    "associated_code_revision": code_revision,
                    "unassociated_code_revision": unassociated_code_revision,
                    "documentation_revision": documentation_revision,
                    "review_unit_id": review.review_unit_id,
                    "accepted_pointer_id": accepted_pointer_id,
                    "selected_documentation_ref_id": selected_ref,
                    "structurizr_image": STRUCTURIZR_IMAGE,
                    "renderer_settings": C4RenderSettings().cache_payload(),
                },
            )
            page.close()
        finally:
            _stop(server, thread)
    finally:
        set_project_context(None)


@pytest.fixture(scope="module")
def navigation_site(tmp_path_factory, real_browser):
    """Render one immutable revision for all read-only navigation cases."""
    root = make_repo(tmp_path_factory.mktemp("navigation"))
    project = ProjectContext.colocated(root)
    resolve_design_ownership(project, ".")
    project.editable_architecture_root.mkdir(parents=True, exist_ok=True)
    for name in ("workspace.dsl", "workspace.contract.json", "model.dsl", "views.dsl"):
        shutil.copy2(VERSIONED_MODEL / name, project.editable_architecture_root / name)
    actual = VERSIONED_MODEL.parents[1]
    shutil.copytree(actual / "cascade", root / "cascade",
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    (root / "tests/war_room").mkdir(parents=True, exist_ok=True)
    shutil.copy2(actual / "tests/war_room/test_open_reviews_api.py", root / "tests/war_room")
    (root / "tests/lifecycle").mkdir(parents=True, exist_ok=True)
    for name in ("conftest.py", "test_approval_to_rollup_scenario.py", "test_delivery_capture.py"):
        shutil.copy2(actual / "tests/lifecycle" / name, root / "tests/lifecycle" / name)
    shutil.copy2(actual / "DESIGN.md", root / "DESIGN.md")
    revision = _commit(root, "source-linked review check architecture")
    server, thread, base = _start(root)
    try:
        page = real_browser.new_page(viewport={"width": 1440, "height": 1000})
        started = time.monotonic()
        page.goto(base + "/?tab=architecture", wait_until="domcontentloaded")
        page.locator("#architecture-status").filter(
            has_text="Rendering this pinned architecture snapshot"
        ).wait_for(timeout=20_000)
        for width in (390, 768, 1440):
            page.set_viewport_size({"width": width, "height": 1000})
            page.locator("#architecture-context").focus()
            assert page.locator("#architecture-context").evaluate(
                "element => document.activeElement === element"
            )
            _capture(page, f"validation-reuse-pending-{width}.png")
        _wait_for_snapshot(page)
        cold = time.monotonic() - started
        page.close()
        operations = json.loads((root / ".cascade/c4-render-operations.json").read_text())["operations"]
        assert len(operations) == 1
        operation, = operations.values()
        assert operation["attempts"] == 1 and operation["status"] == "ready", operation
        from tests.workspace.test_c4_render import _assert_cascade_view_coverage

        semantic = Path(operation["artifact"]["semantic_workspace"])
        _assert_cascade_view_coverage(semantic)
        assert operation["settings"] == C4RenderSettings().cache_payload()
        yield base, revision, cold, operation
        # A new browser context must reuse the same render even on reload.
        final = json.loads((root / ".cascade/c4-render-operations.json").read_text())["operations"]
        assert final.keys() == operations.keys()
        assert next(iter(final.values()))["attempts"] == 1
    finally:
        _stop(server, thread)


@pytest.mark.parametrize("family", [
    "stack-recovery", "managed-stack", "review-obligation", "progressive-plan", "review-publication", "mandatory-review", "team-delivery", "planning-recovery", "operator-decision", "checkout-recovery", "supersession", "cancellation-feedback", "child-closeout", "visual-context", "scoped-skills", "ui-audit", "task-correction",
    "war-room-refresh", "delivery-performance", "validation-reuse", "lifecycle-delivery", "original-review", "repair-continuation", "repair-history", "retained-repair-authority",
])
def test_mandatory_review_code_navigation_uses_actual_model_and_sources(
    navigation_site, real_browser, family,
) -> None:
    """Each case starts in an independent Chromium context on the pinned site."""
    base, revision, cold, operation = navigation_site
    semantic = Path(operation["artifact"]["semantic_workspace"])
    page = real_browser.new_page(viewport={"width": 1440, "height": 1000})
    try:
        page.goto(base + "/?tab=architecture", wait_until="domcontentloaded")
        _wait_for_snapshot(page)
        view = page.locator("#architecture-view")
        context = next(i for i, label in enumerate(view.locator("option").all_text_contents())
                       if "cascade-context" in label)
        view.select_option(index=context)
        def target(semantic_id):
            return page.locator(f'[aria-label="element {semantic_id}"]')

        current_container = None

        def inspect(component, code_view, semantic_id, symbol, container, *, leave):
            nonlocal current_container
            if container != current_container:
                view.select_option(index=context)
                target("element.system.cascade").click()
                assert "cascade-containers" in view.input_value()
                target(container).click()
                assert "components" in view.input_value()
                current_container = container
            if code_view not in view.input_value():
                target(component).click()
            if code_view == "cascade-comparison-render-code":
                # The Workspace component opens its general Code view first.
                assert "cascade-workspace-code" in view.input_value()
                view.select_option(index=next(
                    i for i, label in enumerate(view.locator("option").all_text_contents())
                    if code_view in label
                ))
            assert code_view in view.input_value()
            target(semantic_id).click()
            assert symbol in page.locator("#architecture-target-detail").inner_text()
            if family in {"stack-recovery", "managed-stack", "validation-reuse", "lifecycle-delivery", "visual-context", "scoped-skills", "ui-audit", "task-correction", "original-review", "repair-continuation", "repair-history", "retained-repair-authority", "progressive-plan", "review-publication"} or component in {"element.component.agent", "element.component.watchdog"} or semantic_id in {
                "element.code.http.handle-post-review-merge",
                "element.code.http.review-recheck", "element.code.dashboard.card",
                "element.code.http.operator-request", "element.code.dashboard.operator-detail",
                "element.code.epic.role-receives-input", "element.code.board.supersession",
                "element.code.epic.current-signoffs", "element.code.workspace.epic-approval-transition",
                "element.code.feature.receipt-read", "element.code.workspace.current-blob",
                "element.code.workspace.receipt-store", "element.code.workspace.record-receipt",
                "element.code.workspace.checkout-capture", "element.code.workspace.checkout-rehearse",
                "element.code.workspace.checkout-apply", "element.code.boss.epic-refresh",
                "element.code.workspace.checkout-answer-fence", "element.code.dashboard.checkout-decision",
                "element.code.board.feedback", "element.code.cli.cancellation",
                "element.code.boss.epic-review-children", "element.code.workspace.physical-closeout-board",
                "element.code.http.operator-answer", "element.code.dashboard.cancellation-ui",
                "element.code.dashboard.board-gate", "element.code.workspace.queue-ahead",
                "element.code.delivery.feature-recovery", "element.code.http.json-response",
                "element.code.dashboard.review-obligation", "element.code.dashboard.review-detail",
            }:
                link = page.url
                page.reload(wait_until="domcontentloaded")
                _wait_for_snapshot(page, timeout=30_000)
                assert page.url == link
                assert target(semantic_id).get_attribute("aria-pressed") == "true"
            page.locator("#architecture-target-detail button", has_text="Open pinned source").click()
            preview = page.locator("#architecture-document-preview-body")
            preview.filter(has_text=symbol).wait_for()
            assert symbol in preview.inner_text()
            assert revision in page.locator("#architecture-provenance-list").inner_text()
            if family in {"visual-context", "scoped-skills", "ui-audit", "task-correction", "progressive-plan", "review-publication"}:
                _capture(page, f"{symbol}-pinned-source.png")
            page.locator("#architecture-document-preview-close").click()
            if leave:
                page.locator("#architecture-back").click()
                assert "components" in view.input_value()

        warm = time.monotonic()
        cli_nodes = ()
        delivery_nodes = ()
        if family == "stack-recovery":
            nodes = (
                ("teams", "teams", "teams.review-target", "review_target_branch"),
                ("boss", "boss", "boss.stacked-acceptance", "_reconcile_stacked_acceptance"),
                ("watchdog", "watchdog", "watchdog.review-health", "reconcile_open_review_health"),
                ("workspace", "workspace", "workspace.stack-objects", "stack_objects_current"),
            )
            war_room_nodes = ()
        elif family == "managed-stack":
            nodes = (
                ("teams", "teams", "teams.dispatch", "plan_feature_dispatch"),
                ("teams", "teams", "teams.combine-stack", "_combine_stack_heads"),
                ("teams", "teams", "teams.review-target", "review_target_branch"),
                ("teams", "teams", "teams.native-retarget", "reconcile_stacked_native_retargeting"),
                ("workspace", "workspace", "workspace.stack-objects", "stack_objects_current"),
                ("workspace", "workspace", "workspace.stack", "reconcile_managed_stack"),
                ("workspace", "workspace", "workspace.epic-advance", "_inspect_epic_advance"),
                ("workspace", "workspace", "workspace.lifecycle-merge", "merge_exact_lifecycle_candidate"),
                ("task-team", "task", "task.stack-evidence", "publication_task_receipts"),
                ("feature-team", "feature", "feature.stack-evidence", "stack_publication_evidence"),
                ("watchdog", "watchdog", "watchdog.team-observe", "_observe"),
            )
            war_room_nodes = ()
        elif family == "lifecycle-delivery":
            nodes = war_room_nodes = ()
            delivery_nodes = (
                ("delivery-scenario", "delivery", "delivery.feature-recovery", "test_feature_card_recovery"),
                ("delivery-scenario", "delivery", "delivery.recheck", "test_external_epic_recheck_from_card"),
                ("delivery-scenario", "delivery", "delivery.fixture", "lifecycle_scenario"),
                ("delivery-scenario", "delivery", "delivery.swe", "_scripted_swe"),
                ("delivery-scenario", "delivery", "delivery.capture", "capture_delivery"),
            )
        elif family == "ui-audit":
            nodes = (
                ("epic-team", "epic", "epic.review-context", "authoring_context"),
                ("epic-team", "epic", "epic.setup-policy", "_require_policy_allows"),
                ("workspace", "workspace", "workspace.plan-tools", "planning_tool_paths"),
                ("workspace", "workspace", "workspace.project-tools", "project_tool_paths"),
                ("workspace", "workspace", "workspace.ui-audit-main", "main"),
                ("workspace", "workspace", "workspace.ui-audit-run", "run_ui_audit"),
                ("workspace", "workspace", "workspace.ui-audit-select", "select_sources"),
                ("workspace", "workspace", "workspace.ui-audit-bounded", "run_bounded_command"),
                ("workspace", "workspace", "workspace.visual-stage-function", "stage_visual_context"),
            )
            war_room_nodes = ()
        elif family == "visual-context":
            nodes = (
                ("workspace", "workspace", "workspace.visual-resolve", "resolve_visual_context"),
                ("workspace", "workspace", "workspace.visual-stage-function", "stage_visual_context"),
                ("workspace", "workspace", "workspace.visual-destination", "validate_visual_destination"),
            )
            war_room_nodes = ()
        elif family == "scoped-skills":
            nodes = (
                ("feature-team", "feature", "feature.validate-skills", "_validate_skills"),
                ("feature-team", "feature", "feature.revise-task", "revise_task"),
                ("task-team", "task", "task.swe-role", "_swe_role_content"),
                ("task-team", "task", "task.assignment", "augment_swe_prompt_with_work_context"),
                ("agent", "agent", "agent.review-catalog", "mcp_tool_catalog"),
                ("agent", "agent", "agent.backlog-selection", "configure_backlog_feature_command"),
                ("agent", "agent", "agent.apply-selection", "apply_provider_selection"),
                ("agent", "agent", "agent.selection-change", "recover_active_item_provider_command"),
                ("agent", "agent", "agent.selection-recovery", "recover_active_item_provider"),
                ("agent", "agent", "agent.affected-tasks", "affected_feature_tasks"),
                ("watchdog", "watchdog", "watchdog.dispatch-task", "_dispatch_task"),
                ("task-team", "task", "task.restore-runs", "restore_active_task_runs"),
                ("teams", "teams", "teams.skills", "load_role_skills_context"),
                ("workspace", "workspace", "workspace.invoke", "_invoke_role_turn"),
            )
            war_room_nodes = ()
        elif family == "delivery-performance":
            nodes = (
                ("watchdog", "watchdog", "watchdog.dispatch", "dispatch_task"),
                ("watchdog", "watchdog", "watchdog.stack-base", "_covering_predecessor"),
                ("teams", "teams", "teams.unpublished-target", "_verified_unpublished_target"),
                ("agent", "agent", "agent.provider-stage", "settle_provider_stage"),
                (
                    "task-team", "task", "task.journey-observation-setting",
                    "journey_observations_enabled",
                ),
                ("task-team", "task", "task.stage-observation", "record_stage_observation"),
                ("task-team", "task", "task.render-receipt", "_task_render_receipt"),
                ("task-team", "task", "task.reconcile-render-observation", "_reconcile_render_observation"),
                ("task-team", "task", "task.reconcile-render-completion", "reconcile_render_completion"),
                ("feature-team", "feature", "feature.turn-events", "feature_turn_events"),
                ("feature-team", "feature", "feature.first-role", "_first_feature_role"),
                ("feature-team", "feature", "feature.after-lead", "_after_feature_lead"),
                ("agent", "agent", "agent.register", "register_turn"),
                ("agent", "agent", "agent.events", "_read_events"),
                ("task-team", "task", "task.deliverable-history", "_deliverable_commits"),
            )
            war_room_nodes = (
                ("dashboard", "dashboard", "dashboard.review-activity", "appendReviewActivity"),
                ("dashboard", "dashboard", "dashboard.attempt-timing", "appendTaskTiming"),
                ("dashboard", "dashboard", "dashboard.attempt-evidence-load", "loadAttemptEvidence"),
                ("dashboard", "dashboard", "dashboard.attempt-evidence-render", "renderAttemptEvidence"),
                ("dashboard", "dashboard", "dashboard.cohort", "renderTaskCohort"),
                ("dashboard", "dashboard", "dashboard.attempt-projection", "project_attempt_evidence"),
                ("dashboard", "dashboard", "dashboard.cohort-projection", "task_cohort_projection"),
                ("dashboard", "dashboard", "dashboard.attempt-detail", "attempt_evidence_detail"),
                ("war-room-http", "war-room-http", "http.attempt-evidence", "_handle_task_attempt_evidence"),
            )
        elif family == "validation-reuse":
            nodes = (
                ("task-team", "task", "task.validation", "swe_run_tests"),
                ("task-team", "task", "task.validation-identity", "_validation_identity"),
                ("task-team", "task", "task.validation-admission", "admit_validation_operation"),
                ("task-team", "task", "task.validation-settlement", "settle_validation_operation"),
                ("workspace", "workspace", "code-review-scheduler", "C4RenderScheduler"),
                ("workspace", "workspace", "code-review-renderer", "C4ArtifactRenderer"),
            )
            war_room_nodes = ()
        elif family == "war-room-refresh":
            nodes = (
                ("workspace", "workspace", "workspace.queue-ahead", "_queue_is_ahead"),
                ("workspace", "workspace", "workspace.retained-features", "_retained_feature_deliveries"),
                ("workspace", "workspace", "workspace.resume", "resume_inflight_graphs"),
            )
            war_room_nodes = (
                ("dashboard", "dashboard", "dashboard.card", "buildRow"),
                ("war-room-http", "war-room-http", "http.review-recheck", "handle_post_review_recheck"),
                ("war-room-http", "war-room-http", "http.json-response", "_json_response_with_headers"),
                ("dashboard", "dashboard", "dashboard.bootstrap", "bootstrapWarRoom"),
                ("dashboard", "dashboard", "dashboard.scope-query", "boardScopeQuery"),
                ("dashboard", "dashboard", "dashboard.board-gate", "_handle_board"),
                ("dashboard", "dashboard", "dashboard.changes", "checkLocalChanges"),
                ("dashboard", "dashboard", "dashboard.stream", "_handle_board_events"),
                ("dashboard", "dashboard", "dashboard.notify", "board_changed"),
                ("dashboard", "dashboard", "dashboard.revision", "board_revision"),
                ("dashboard", "dashboard", "dashboard.close-worker", "start_close"),
                ("dashboard", "dashboard", "dashboard.board-columns", "board_view_from_index"),
            )
        elif family == "child-closeout":
            nodes = (
                ("watchdog", "watchdog", "watchdog.poll-reviews", "poll_reviews"),
                ("watchdog", "watchdog", "watchdog.wake-selected-review", "wake_selected_review"),
                ("boss", "boss", "boss.completion-sweep", "reconcile_completion"),
                ("boss", "boss", "boss.finish-epic", "_finish_epic_completion_result"),
                ("boss", "boss", "boss.merged-epic", "_complete_registered_epic"),
                ("workspace", "workspace", "workspace.pinned-trunk", "create_pinned_trunk_workspace"),
                ("boss", "boss", "boss.finish-retirement", "_finish_epic_retirement"),
                ("boss", "boss", "boss.emit-epic", "_emit_epic_completed"),
                ("boss", "boss", "boss.epic-child-gate", "_epic_close_blocker"),
                ("boss", "boss", "boss.epic-review-children", "_incomplete_epic_review_children"),
                ("boss", "boss", "boss.feature-child-gate", "_all_child_tasks_completed"),
                ("boss", "boss", "boss.review-replacement-proof", "review_limit_replacement_satisfies_closeout"),
                ("watchdog", "watchdog", "watchdog.team-observe", "_observe"),
                ("workspace", "workspace", "workspace.physical-closeout-board", "read_closeout_board"),
                ("workspace", "workspace", "workspace.descendant-proof", "prove_terminal_retirement"),
                ("feature-team", "feature", "feature.publication-retirements", "prepare_feature_publication"),
                ("feature-team", "feature", "feature.publication-tail", "_build_publication_tail"),
                ("watchdog", "watchdog", "watchdog.revert", "_try_revert"),
                ("watchdog", "watchdog", "watchdog.prune", "prune_completed_work_queues"),
                ("workspace", "workspace", "workspace.select", "_meta_preference"),
                ("feature-team", "feature", "feature.inherited-notes", "_exclude_predecessor_notes"),
                ("feature-team", "feature", "feature.adopt", "adopt_feature_publication"),
                ("board", "board", "board.cancellation-closeout", "cancellation_satisfies_closeout"),
            )
            war_room_nodes = ()
        elif family == "cancellation-feedback":
            nodes = (
                ("board", "board", "board.cancel", "cancel_work_item"),
                ("board", "board", "board.feedback", "record_parent_cancellation_feedback"),
                ("board", "board", "board.disposition", "choose_cancellation_disposition"),
            )
            cli_nodes = (
                ("workspace-commands", "workspace-commands", "cli.cancellation", "_run_cancellation_command"),
            )
            war_room_nodes = (
                ("war-room-http", "war-room-http", "http.operator-answer", "handle_post_operator_answer"),
                ("dashboard", "dashboard", "dashboard.cancellation", "project_cancellation_feedback"),
                ("dashboard", "dashboard", "dashboard.cancellation-ui", "appendCancellationEvidence"),
            )
        elif family == "repair-history":
            nodes = (
                ("feature-team", "feature", "feature.delivered-history", "_prepare_delivered_repair"),
                ("teams", "teams", "teams.required-source-paths", "_retains_required_source_paths"),
                ("teams", "teams", "teams.candidate-materialize", "materialize_exact_merge_candidate"),
            )
            war_room_nodes = ()
        elif family == "retained-repair-authority":
            nodes = (
                ("agent", "agent", "agent.owner-directive", "_append_planning_tool_directive"),
                ("epic-team", "epic", "epic.supervise", "supervise_child"),
                ("watchdog", "watchdog", "watchdog.repair-task-authority", "repair_task_authorized"),
                ("feature-team", "feature", "feature.open-review-scope", "open_review_scope_authorized"),
                ("feature-team", "feature", "feature.bounded-session", "bounded_owner_turn_material"),
                ("feature-team", "feature", "feature.verifier-candidate", "repair_verifier_candidate"),
                ("task-team", "task", "task.completed-repair-delivery", "completed_repair_delivery"),
            )
            war_room_nodes = ()
        elif family == "task-correction":
            nodes = (
                ("agent", "agent", "agent.owner-directive", "_append_planning_tool_directive"),
                ("feature-team", "feature", "feature.review-task", "review_task"),
                ("feature-team", "feature", "feature.correction-pending", "correction_pending"),
                ("task-team", "task", "task.delivery-revalidation", "_request_delivery_revalidation"),
                ("boss", "boss", "boss.retry", "retry_pending_task_merges"),
            )
            war_room_nodes = (
                ("dashboard", "dashboard", "dashboard.attempt-projection", "project_attempt_evidence"),
                ("dashboard", "dashboard", "dashboard.task-status", "taskExecutionStatus"),
            )
        elif family == "repair-continuation":
            nodes = (
                ("task-team", "task", "task.completed-repair-delivery", "completed_repair_delivery"),
                ("task-team", "task", "task.resume-queued-merge", "_resume_queued_merge"),
                ("feature-team", "feature", "feature.late-original-delivery", "late_original_delivery_base"),
                ("feature-team", "feature", "feature.reconcile-delivery", "reconcile_feature_repair_delivery"),
                ("boss", "boss", "boss.current-obligation", "current_feature_obligation"),
                ("boss", "boss", "boss.repair-postcheck-gate", "_current_open_review_postcheck_matches"),
                ("boss", "boss", "boss.poll-feature-reviews", "poll_feature_reviews"),
            )
            war_room_nodes = ()
        elif family == "original-review":
            nodes = (
                ("watchdog", "watchdog", "watchdog.open-source-observation", "_open_source_observation"),
                ("teams", "teams", "teams.registered-review-checkouts", "registered_review_checkouts"),
                ("teams", "teams", "teams.clean-review-pins", "clean_review_pins"),
                ("teams", "teams", "teams.coordination-descendant", "coordination_descendant"),
                ("teams", "teams", "teams.merge-material", "inspect_owned_merge"),
                ("teams", "teams", "teams.owned-resolution", "resolve_owned_review_conflict"),
                ("feature-team", "feature", "feature.mandatory-gates", "_open_review_admission_gates"),
                ("feature-team", "feature", "feature.repair-classification", "classify_open_review_repair"),
                ("epic-team", "epic", "epic.supervise", "supervise_child"),
            )
            war_room_nodes = ()
        elif family == "progressive-plan":
            nodes = (
                ("workspace", "comparison-render", "code-review-batch", "comparison_batch"),
            )
            delivery_nodes = (
                ("delivery-scenario", "delivery", "delivery.browser", "test_progressive_plan_during_delivery"),
            )
            war_room_nodes = (
                ("architecture-browser", "architecture-browser", "code-preview-projection", "_snapshot_projection"),
                ("dashboard", "dashboard", "dashboard.plan-bootstrap", "bootstrapPlanViewer"),
                ("war-room-http", "war-room-http", "code-http-plan-resource",
                 "_handle_plan_resource"),
                ("dashboard", "dashboard", "dashboard.code-dashboard-design", "mountDesignBrowser"),
                ("diagram-review", "diagram-review", "code-review-brief", "brief_comparison"),
                ("diagram-review", "diagram-review", "review-git-pair", "comparison_context"),
                ("diagram-review", "diagram-review", "code-review-documents", "plan_comparison"),
                ("diagram-review", "diagram-review", "review-selected-text", "compare_document"),
                ("diagram-review", "diagram-review", "code-review-inventory", "design_inventory"),
                ("diagram-review", "diagram-review", "code-review-authority", "_authorized_inventory"),
                ("diagram-review", "diagram-review", "code-review-selection", "design_comparison"),
                ("diagram-review", "diagram-review", "code-review-cache", "_selected_text"),
            )
        elif family == "review-publication":
            nodes = (
                ("epic-team", "epic", "epic.owned-resolution", "publish_review_resolution"),
                ("feature-team", "feature", "feature.mechanical-repair", "continue_mechanical_review_repair"),
                ("feature-team", "feature", "feature.owned-resolution", "publish_review_resolution"),
                ("teams", "teams", "teams.owned-resolution", "resolve_owned_review_conflict"),
                ("teams", "teams", "teams.leased-source", "publish_leased_review_source"),
                ("teams", "teams", "teams.publish-candidate", "_publish_candidate"),
                ("teams", "teams", "teams.publication-reconcile", "reconcile_review_publication"),
            )
            war_room_nodes = ()
        elif family == "review-obligation":
            nodes = ()
            war_room_nodes = (
                ("dashboard", "dashboard", "dashboard.review-obligation", "recoveryObligation"),
                ("dashboard", "dashboard", "dashboard.review-detail", "appendAccountableReviewState"),
            )
        elif family == "mandatory-review":
            nodes = (
                ("watchdog", "watchdog", "watchdog.submit-guarded-merge", "submit_guarded_merge"),
                ("watchdog", "watchdog", "watchdog.conditional-merge-adapter", "conditional_merge_adapter"),
                ("watchdog", "watchdog", "watchdog.persist-merge-attempt", "persist_merge_attempt"),
                ("watchdog", "watchdog", "watchdog.request-review-merge", "request_review_merge"),
                ("watchdog", "watchdog", "watchdog.epic-repair-current", "epic_repair_current"),
                ("watchdog", "watchdog", "watchdog.mandatory-route", "_route_epic_mandatory"),
                ("agent", "agent", "agent.mandatory-owner", "_mandatory_repair_turn"),
                ("task-team", "task", "task.mandatory-child", "_mandatory_child_turn"),
                ("epic-team", "epic", "epic.resolution-admit", "admit_resolution_action"),
                ("feature-team", "feature", "feature.mandatory-gates", "_open_review_admission_gates"),
                ("workspace", "workspace", "workspace.mandatory-queue-refresh", "_mandatory_queue_refresh_pending"),
                ("teams", "teams", "teams.epic-check-receipt", "record_epic_check_publication"),
            )
            war_room_nodes = (
                ("war-room-http", "war-room-http", "http.handle-post-review-merge", "handle_post_review_merge"),
                ("war-room-http", "war-room-http", "http.review-recheck", "handle_post_review_recheck"),
                ("dashboard", "dashboard", "dashboard.periodic-ui", "appendPeriodicCheck"),
            )
        elif family == "supersession":
            nodes = (
                ("epic-team", "epic", "epic.supersede-feature", "supersede_feature"),
                ("feature-team", "feature", "feature.supersede-task", "supersede_task"),
                ("task-team", "task", "task.execution-view", "execution_view"),
                ("board", "board", "board.supersession", "admit_child_supersession"),
                ("watchdog", "watchdog", "watchdog.feature-retirement-dispatch", "dispatch_feature"),
                ("watchdog", "watchdog", "watchdog.dispatch", "dispatch_task"),
            )
            war_room_nodes = ()
        elif family == "planning-recovery":
            nodes = (
                ("watchdog", "watchdog", "watchdog.team-admit", "reconcile_owner_delivery"),
                ("watchdog", "watchdog", "watchdog.team-postcheck", "record_team_delivery_restoration"),
                ("watchdog", "watchdog", "watchdog.approved-epic-planning", "_observe_approved_epic_planning"),
                ("epic-team", "epic", "epic.role-receives-input", "_role_receives_input"),
                ("epic-team", "epic", "epic.current-signoffs", "current_valid_sign_offs"),
                ("feature-team", "feature", "feature.receipt-read", "approval_evidence"),
                ("feature-team", "feature", "feature.approval-revision", "_revision"),
                ("workspace", "workspace", "workspace.planning-architecture", "require_planning_architecture"),
                ("workspace", "workspace", "workspace.current-blob", "_verify_current_blob"),
                ("workspace", "workspace", "workspace.epic-approval-transition", "_verify_epic_approval_transition"),
            )
            war_room_nodes = ()
        elif family == "checkout-recovery":
            nodes = (
                ("workspace", "workspace", "workspace.inspect-trunk", "inspect_operator_trunk"),
                ("workspace", "workspace", "workspace.checkout-capture", "capture_operator_checkout"),
                ("workspace", "workspace", "workspace.checkout-reconstruct", "reconstruct_operator_checkout"),
                ("workspace", "workspace", "workspace.checkout-reopen", "open_checkout_capture"),
                ("workspace", "workspace", "workspace.checkout-rehearse", "rehearse_operator_checkout"),
                ("workspace", "workspace", "workspace.checkout-reconcile", "reconcile_operator_checkout"),
                ("workspace", "workspace", "workspace.checkout-apply", "_apply_authorized"),
                ("boss", "boss", "boss.trunk-preflight", "preflight_epic_review_trunk"),
                ("boss", "boss", "boss.epic-refresh", "refresh_epic_review_snapshot"),
            )
            war_room_nodes = ()
        elif family == "operator-decision":
            nodes = (
                ("workspace", "workspace", "workspace.operator-publish", "publish_operator_request"),
                ("workspace", "workspace", "workspace.operator-submit", "submit_operator_answer"),
                ("workspace", "workspace", "workspace.checkout-decision", "reconcile_checkout_decision"),
                ("workspace", "workspace", "workspace.checkout-answer-fence", "verify_checkout_decision"),
                ("workspace", "workspace", "workspace.checkout-answer-replay", "replay_checkout_decision"),
                ("workspace", "workspace", "workspace.checkout-gate-receipt", "record_checkout_gate"),
            )
            war_room_nodes = (
                ("war-room-http", "war-room-http", "http.operator-request", "handle_get_operator_request"),
                ("war-room-http", "war-room-http", "http.operator-answer", "handle_post_operator_answer"),
                ("war-room-http", "war-room-http", "http.review-recheck", "handle_post_review_recheck"),
                ("dashboard", "dashboard", "dashboard.team-checks", "team_delivery_views"),
                ("dashboard", "dashboard", "dashboard.team-check-ui", "renderTeamCheckCard"),
                ("dashboard", "dashboard", "dashboard.operator-card", "appendDecisionLinks"),
                ("dashboard", "dashboard", "dashboard.operator-verification", "operator_request_verification"),
                ("dashboard", "dashboard", "dashboard.operator-detail", "mountOperatorDecision"),
                ("dashboard", "dashboard", "dashboard.operator-form", "renderOperatorRequest"),
                ("dashboard", "dashboard", "dashboard.checkout-decision", "renderCheckoutDecision"),
            )
        else:
            nodes = (
                ("watchdog", "watchdog", "watchdog.team-admit", "reconcile_owner_delivery"),
                ("workspace", "workspace", "workspace.inspect-trunk", "inspect_operator_trunk"),
                ("workspace", "workspace", "workspace.team-filter", "filter_team_delivery_events"),
                ("workspace", "workspace", "workspace.receipt-store", "ReconciliationReceiptStore"),
                ("workspace", "workspace", "workspace.record-receipt", "record_reconciliation_receipt"),
                ("workspace", "workspace", "workspace.reconciliation-receipt", "validate_reconciliation_closeout"),
                ("workspace", "workspace", "workspace.historical-receipts", "_receipt_commit_map"),
                ("workspace", "workspace", "workspace.receipt-context", "_target_commit_evidence"),
                ("workspace", "workspace", "workspace.receipt-browse", "_read_receipt_state"),
                ("board", "board", "board.write", "write_doc"),
                ("epic-team", "epic", "epic.activate-owner", "activate_epic_on_worktree"),
            )
            war_room_nodes = (
                ("war-room-http", "war-room-http", "http.team-recheck", "recheck_team_delivery"),
                ("dashboard", "dashboard", "dashboard.team-checks", "team_delivery_views"),
            )
        for container, representatives in (
            ("supervisor", nodes), ("war-room", war_room_nodes), ("cli", cli_nodes), ("delivery-tests", delivery_nodes),
        ):
            for i, (component, code_view, code_suffix, symbol) in enumerate(representatives):
                # Inspect consecutive nodes in the same native view without
                # repeatedly reopening its graph. Level up after the group.
                leave = i + 1 == len(representatives) or representatives[i + 1][0] != component
                inspect("element.component." + component, "cascade-" + code_view + "-code",
                        "element.code." + code_suffix, symbol, "element.container." + container,
                        leave=leave)
        if family == "validation-reuse":
            assert "cascade-supervisor-components" in view.input_value()
            page.locator("#architecture-back").click()
            assert "cascade-containers" in view.input_value()
            page.locator("#architecture-back").click()
            assert "cascade-context" in view.input_value()
        if family == "operator-decision":
            workspace = json.loads(semantic.read_text())
            cascade = next(system for system in workspace["model"]["softwareSystems"]
                           if system["properties"]["cascade.semanticId"] == "element.system.cascade")
            war_room = next(container for container in cascade["containers"]
                            if container["properties"]["cascade.semanticId"] == "element.container.war-room")
            handoff = next(rel["id"] for component in war_room["components"]
                           for rel in component.get("relationships", [])
                           if rel.get("properties", {}).get("cascade.semanticId") == "relationship.operator-answer")
            components = next(view for view in workspace["views"]["componentViews"]
                              if view["key"] == "cascade-war-room-components")
            assert handoff in {rel["id"] for rel in components["relationships"]}
        if family == "validation-reuse":
            # Exercise the actual rendered ready surface at every accepted
            # responsive width and prove keyboard focus remains visible on a
            # native navigation control.
            for width in (390, 768, 1440):
                page.set_viewport_size({"width": width, "height": 1000})
                page.locator("#architecture-ready:not([hidden])").wait_for()
                page.locator("#architecture-context").focus()
                assert page.locator("#architecture-context").evaluate(
                    "element => document.activeElement === element"
                )
                assert page.locator("#architecture-ready").bounding_box()["width"] <= width
                _capture(page, f"validation-reuse-ready-{width}.png")
        # Record measured navigation, not a universal latency claim.
        elapsed = time.monotonic() - warm
        if family in {"validation-reuse", "visual-context", "scoped-skills", "ui-audit", "task-correction", "progressive-plan", "review-publication"}:
            _record_evidence(f"{family}-navigation.json", {
                "revision": revision,
                "cold_seconds": cold,
                "warm_seconds": elapsed,
                "settings": operation["settings"],
                "attempts": operation["attempts"],
                "structurizr_image": STRUCTURIZR_IMAGE,
                "symbols": [node[3] for node in (*nodes, *war_room_nodes)],
            })
        print(f"{family} architecture {revision}: shared cold={cold:.2f}s warm traversal={elapsed:.2f}s")
    finally:
        page.close()
