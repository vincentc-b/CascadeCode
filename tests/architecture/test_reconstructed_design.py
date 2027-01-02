import json
from pathlib import Path

from cascade.board import parse_doc
from cascade.board.work_ids import parse_work_id_parts, validate_work_id_identity
from cascade.workspace.c4_source import C4WorkspaceContract, validate_c4_workspace
from tests.architecture.reconstruction_provenance import (
    captured_json,
    pinned_blob,
    report_artifacts,
)


ROOT = Path(__file__).resolve().parents[2]
TARGET_KEY = "target-9f61bc6d6f8ae8cb7d196c8b327650d5"
ARCHITECTURE = ROOT / "architecture" / TARGET_KEY


def test_every_python_directory_has_exact_design_ownership() -> None:
    index = json.loads((ROOT / "architecture/design-mappings.json").read_text())
    evidence = captured_json("reconstruction-evidence.json")
    mappings = index["designs"]
    python_directories = {
        path.parent.relative_to(ROOT).as_posix()
        for tree in (ROOT / "cascade", ROOT / "tests")
        for path in tree.rglob("*.py")
    }

    assert index["version"] == 1
    assert index["target_repository_key"] == TARGET_KEY
    assert python_directories <= mappings.keys()
    assert mappings["."]["design_owner_directory"] == "."
    assert mappings["cascade/recovery_progress"] == {
        "artifact_id": f"design:{TARGET_KEY}:cascade/recovery_progress",
        "code_directory": "cascade/recovery_progress",
        "design_owner_directory": "cascade/recovery_progress",
    }

    for code_directory, row in mappings.items():
        assert row["code_directory"] == code_directory
        owner = row["design_owner_directory"]
        expected = f"design:{TARGET_KEY}:{owner}"
        assert row["artifact_id"] == expected
        assert (ROOT / owner / "DESIGN.md").is_file()

    for excluded, parent in evidence["directory_coverage"]["excluded"].items():
        assert mappings[excluded]["design_owner_directory"] == parent
        assert parent == "." or Path(parent) in Path(excluded).parents


def test_leaf_designs_have_unique_owned_ids_and_pinned_evidence() -> None:
    evidence = captured_json("reconstruction-evidence.json")
    requirement_ids: set[str] = set()
    decision_ids: set[str] = set()

    for owner in evidence["directory_coverage"]["included"]:
        if owner == ".":
            continue
        # The historical reconstruction is pinned evidence, not a requirement
        # to retain delivery attribution in current design prose.
        text = pinned_blob(evidence["artifact_revision"], ROOT / owner / "DESIGN.md").decode()
        assert "Purpose:" in text
        assert "Interfaces" in text
        assert "Known gaps:" in text
        assert evidence["inventory"]["target_baseline"] in text
        assert evidence["inventory"]["sha256"] in text
        for token in text.replace("`", " ").split():
            clean = token.strip("(),.;:")
            if clean.startswith("REQ-"):
                assert clean not in requirement_ids
                requirement_ids.add(clean)
            if clean.startswith("DEC-"):
                assert clean not in decision_ids
                decision_ids.add(clean)


def assert_current_owner(contract: C4WorkspaceContract) -> None:
    assert set(contract.fragment_owners.values()) == {contract.owner}, "C4 fragment owner mismatch"
    tier = parse_work_id_parts(contract.owner).tier
    paths = list((ROOT / "docs" / f"{tier}s").glob(f"*/{contract.owner}_*.md"))
    assert len(paths) == 1, f"C4 owner must resolve to one work record: {contract.owner}"
    owner = parse_doc(paths[0]).meta
    assert owner.id == contract.owner and owner.tier == tier
    validate_work_id_identity(owner.id, tier=owner.tier, parent=owner.parent)
    if owner.parent is not None:
        parent_tier = parse_work_id_parts(owner.parent).tier
        parents = list((ROOT / "docs" / f"{parent_tier}s").glob(f"*/{owner.parent}_*.md"))
        assert len(parents) == 1, f"C4 owner's parent must resolve: {owner.parent}"
        parent = parse_doc(parents[0]).meta
        assert parent.id == owner.parent and owner.id in parent.children


def test_current_c4_contract_retains_required_base_views() -> None:
    contract = validate_c4_workspace(ARCHITECTURE)
    assert {
        "cascade-landscape",
        "cascade-context",
        "cascade-containers",
        "cascade-supervisor-components",
    } <= {view.key for view in contract.views}
    assert_current_owner(contract)
    # The original owner assertion described the contract at the commit that
    # introduced it. Preserve that historical assertion against its own bytes.
    historical = json.loads(pinned_blob(
        "097c6ec52b0989698d29fd01a1d9f96536993f18",
        ARCHITECTURE / "workspace.contract.json",
    ))
    assert historical["workspace"]["owner"] == "epic_064"
    assert {fragment["owner"] for fragment in historical["fragments"]} == {"epic_064"}
    assert len(contract.semantic_ids) == len(contract.elements) + len(contract.relationships)


def test_staged_evidence_pins_the_historical_design_and_model_bytes() -> None:
    evidence = captured_json("reconstruction-evidence.json")
    report = captured_json("final-validation-report.json")
    artifacts = report_artifacts(report)
    inventory = json.loads(artifacts["historical-evidence-inventory.json"])
    assert inventory["baseline_pair"]["g_artifact_sha256"] == evidence["inventory"]["sha256"]
    assert evidence["target_repository_key"] == TARGET_KEY
    revision = evidence["artifact_revision"]

    proposal = evidence["proposal"]
    assert proposal["accepted"] is False
    assert proposal["status"] == "staged_pending_review"
    unit_id, = proposal["review_unit_ids"]
    registry = json.loads(artifacts["architecture/review-units.json"])
    unit = registry["review_units"][unit_id]
    assert unit["status"] == "staged"
    assert unit["owner_work_id"] == proposal["owner_work_id"]
    historical_contract = json.loads(pinned_blob(revision, ARCHITECTURE / "workspace.contract.json"))
    assert historical_contract["workspace"]["owner"] == unit["owner_work_id"]
    assert {row["owner"] for row in historical_contract["fragments"]} == {unit["owner_work_id"]}
    model = unit["proposed_model"]
    for artifact in (unit["design"], model["contract"], *model["sources"]):
        reference = artifact["reference"]
        assert reference["revision"] == revision
        pinned_blob(revision, ROOT / reference["repository_path"], artifact["content_digest"])


def test_mandatory_review_code_nodes_resolve_to_owning_views() -> None:
    """Verify the newly linked recovery declarations against real checkout source."""
    import ast
    import re

    model = (ARCHITECTURE / "model.dsl").read_text()
    views = (ARCHITECTURE / "views.dsl").read_text()
    linked = {
        "code_teams_publish_candidate": ("teams", "Function", "_publish_candidate"),
        "code_watchdog_epic_repair_current": ("watchdog", "Function", "epic_repair_current"),
        "code_watchdog_mandatory_request": ("watchdog", "Function", "_mandatory_request"),
        "code_watchdog_mandatory_type": ("watchdog", "TypedDict", "MandatoryReviewRequest"),
        "code_watchdog_mandatory_route": ("watchdog", "Function", "_route_epic_mandatory"),
        "code_watchdog_idle_reminder": ("watchdog", "Function", "_remind_idle_epic_owner"),
        "code_epic_message_team": ("epic", "Function", "message_team"),
        "code_epic_require_feature_recipient": ("epic", "Function", "_require_feature_recipient"),
        "code_teams_registered_review_id": ("teams", "Function", "registered_review_id"),
        "code_task_current_operator_request": ("task", "Function", "has_current_operator_request"),
        "code_task_observed_publication": ("task", "Function", "record_observed_review_publication"),
        "code_watchdog_effective_policy": ("watchdog", "Function", "_effective_review_policy"),
        "code_watchdog_epic_check_publication": ("watchdog", "Function", "reconcile_epic_check_publication"),
        "code_watchdog_check_restoration": ("watchdog", "Function", "record_mandatory_check_restoration"),
        "code_watchdog_github_check_results": ("watchdog", "Function", "_github_check_results"),
        "code_watchdog_gitlab_evidence": ("watchdog", "Function", "_add_gitlab_review_evidence"),
        "code_watchdog_review_evidence_record": ("watchdog", "Function", "record_feature_review_evidence"),
        "code_watchdog_repair_postcheck": ("watchdog", "Function", "reconcile_open_review_repair"),
        "code_boss_repair_postcheck_gate": ("boss", "Function", "_current_open_review_postcheck_matches"),
        "code_boss_exact_result": ("boss", "Function", "matching_exact_result_receipt"),
        "code_feature_verifier_candidate": ("feature", "Function", "repair_verifier_candidate"),
        "code_watchdog_fresh_failure": ("watchdog", "Function", "current_failure_matches"),
        "code_agent_mandatory_owner": ("agent", "Function", "_mandatory_repair_turn"),
        "code_task_mandatory_child": ("task", "Function", "_mandatory_child_turn"),
        "code_feature_mandatory_gates": ("feature", "Function", "_open_review_admission_gates"),
        "code_teams_epic_check_receipt": ("teams", "Function", "record_epic_check_publication"),
        "code_http_review_recheck": ("war-room-http", "Function", "handle_post_review_recheck"),
        "code_dashboard_periodic_check": ("dashboard", "Function", "_periodic_review_projection"),
        "code_dashboard_periodic_ui": ("dashboard", "Function", "appendPeriodicCheck"),
        "code_workspace_mandatory_queue_refresh": ("workspace", "Function", "_mandatory_queue_refresh_pending"),
    }
    for identifier, (view, kind, symbol) in linked.items():
        declaration = re.search(rf"^{identifier} = element (.*?)\n}}", model, re.M | re.S)
        assert declaration is not None, identifier
        block = declaration.group(1)
        assert f'"{kind}"' in block.splitlines()[0]
        assert f'"cascade.sourceSymbol" "{symbol}"' in block
        source_path = re.search(r'"cascade.sourcePath" "([^"]+)"', block).group(1)
        parent = re.search(r'"cascade.parent" "([^"]+)"', block).group(1)
        code_view = re.search(rf'^custom "cascade-{view}-code" \{{(.*?)\n}}', views, re.M | re.S).group(1)
        assert f'"cascade.codeComponent" "{parent}"' in code_view
        assert re.search(rf'\b{identifier}\b', code_view)
        path = ROOT / source_path
        assert path.is_file()
        if path.suffix == ".py":
            symbols = {node.name: node for node in ast.parse(path.read_text()).body
                       if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))}
            declaration = symbols.get(symbol)
            if kind == "Function":
                assert isinstance(declaration, (ast.FunctionDef, ast.AsyncFunctionDef))
            else:
                assert isinstance(declaration, ast.ClassDef)
                assert any(isinstance(base, ast.Name) and base.id == "CheckRequest"
                           for base in declaration.bases)
                assert "class CheckRequest(TypedDict)" in path.read_text()
        else:
            assert re.search(rf"\bfunction {symbol}\s*\(", path.read_text())
