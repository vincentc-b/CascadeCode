import hashlib
import json
import re
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

from cascade.workspace import build_acceptance_summary
from tests.architecture.reconstruction_provenance import (
    CAPTURE_REVISION,
    LINEAGE_REVISION,
    captured_json,
    generation_inputs,
    pinned_blob,
    report_artifacts,
)


ROOT = Path(__file__).resolve().parents[2]
TARGET_KEY = "target-9f61bc6d6f8ae8cb7d196c8b327650d5"
ARCHITECTURE = ROOT / "architecture" / TARGET_KEY


def _load(name: str) -> dict:
    return captured_json(name)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_final_delta_refreshes_the_exact_accepted_epic_pair() -> None:
    report = _load("final-validation-report.json")
    start = report["baseline_pair"]["previous_accepted_target"]
    end = report["baseline_pair"]["target_revision"]
    actual = subprocess.check_output(
        ["git", "rev-list", "--reverse", f"{start}..{end}"], cwd=ROOT, text=True
    ).splitlines()

    assert [row["revision"] for row in report["accepted_deltas_after_reconciliation"]] == actual
    assert report["baseline_pair"]["target_revision"] == report["baseline_pair"][
        "tracking_revision"
    ]
    assert report["coverage_accounting"]["refreshed_accepted_delta_covered"] == len(actual) == 4
    assert report["baseline_pair"]["corrective_feature_reachable"] is False


def test_f_and_g_are_reachable_from_the_refreshed_accepted_epic() -> None:
    report = _load("final-validation-report.json")
    baseline = report["baseline_pair"]

    assert baseline["feature_f_reachable"] is True
    assert baseline["feature_g_reachable"] is True
    for key in ("feature_f_implementation_revision", "feature_g_implementation_revision"):
        assert subprocess.run(
            ["git", "merge-base", "--is-ancestor", baseline[key], baseline["target_revision"]],
            cwd=ROOT,
        ).returncode == 0


def test_captured_pinned_exports_match_hashes_views_and_stable_model_ids() -> None:
    report = _load("final-validation-report.json")
    validation = report["structurizr_validation"]
    output = ARCHITECTURE / "final-validation"
    workspace = json.loads((output / validation["json"]["path"].split("/", 1)[1]).read_text())
    contract = json.loads(generation_inputs()["workspace.contract.json"])
    assert validation["source_revision"] == LINEAGE_REVISION

    assert validation["status"] == "passed"
    assert _sha256(output / "json/workspace.json") == validation["json"]["sha256"]
    for filename, expected in validation["svg_sha256"].items():
        path = output / "svg" / filename
        assert _sha256(path) == expected
        ET.parse(path)

    exported_views = {
        view["key"]
        for collection in (
            "systemLandscapeViews",
            "systemContextViews",
            "containerViews",
            "componentViews",
            "customViews",
        )
        for view in workspace["views"].get(collection, [])
    }
    assert exported_views == set(validation["view_keys"])
    assert exported_views == {view["key"] for view in contract["views"]}

    semantic_ids: set[str] = set()

    def collect(value: object) -> None:
        if isinstance(value, dict):
            semantic_id = value.get("properties", {}).get("cascade.semanticId")
            if semantic_id:
                semantic_ids.add(semantic_id)
            for child in value.values():
                collect(child)
        elif isinstance(value, list):
            for child in value:
                collect(child)

    collect(workspace["model"])
    contract_ids = {
        row["semantic_id"]
        for collection in ("elements", "relationships")
        for row in contract[collection]
    }
    assert contract_ids <= semantic_ids


def test_reconstruction_manifest_pins_inputs_and_every_exported_output() -> None:
    manifest = _load("final-validation/manifest.json")
    output = ARCHITECTURE / "final-validation"

    assert manifest["lineage"]["artifact_revision"] == (
        "50b9c0f19baed0c4ea3ace0a2fd0a17ba85d083a"
    )
    assert {row["path"] for row in manifest["inputs"]} == {
        "README.md",
        "workspace.dsl",
        "model.dsl",
        "views.dsl",
        "workspace.contract.json",
    }
    assert generation_inputs().keys() == {row["path"] for row in manifest["inputs"]}
    report = _load("final-validation-report.json")["structurizr_validation"]
    reconstruction = _load("reconstruction-evidence.json")["task_052_004_002_reconstruction"]
    assert report["inputs"] == reconstruction["inputs"] == manifest["inputs"]
    assert report["view_keys"] == reconstruction["view_keys"] == manifest["view_keys"]
    assert reconstruction["lineage"] == manifest["lineage"]
    assert reconstruction["outputs"] == manifest["output_sha256"]

    # The earlier accepted four-view export was captured by the original
    # reconstruction validation, after the source proposal's lineage revision.
    original = json.loads(pinned_blob(
        "79d58659a2837b593c6e5c2ceca1d73ee5e1e779",
        output / "json/workspace.json",
        "00fe63b83dd6a9da44bfe67667223b8beea9afe66a0ae6c419ad984a9cf962b0",
    ))
    original_contract = json.loads(pinned_blob(LINEAGE_REVISION, ARCHITECTURE / "workspace.contract.json"))
    assert {
        view["key"]
        for collection in ("systemLandscapeViews", "systemContextViews", "containerViews", "componentViews")
        for view in original["views"].get(collection, [])
    } == {view["key"] for view in original_contract["views"]}

    exported = {
        path.relative_to(output).as_posix()
        for directory in (output / "json", output / "svg")
        for path in directory.iterdir()
        if path.is_file()
    }
    assert set(manifest["output_sha256"]) == exported
    for relative_path, expected in manifest["output_sha256"].items():
        path = output / relative_path
        assert _sha256(path) == expected
        assert path.read_bytes() == pinned_blob(CAPTURE_REVISION, path, expected)


def test_final_report_names_every_pending_and_material_gap() -> None:
    report = _load("final-validation-report.json")
    ledger = json.loads(report_artifacts(report)["replay-ledger.json"])

    assert report["clean_closeout"] is False
    assert report["outcome"] == "acceptance_pending_with_material_mismatch"
    assert {row["status"] for row in report["architecture_reviews"]} == {"staged"}
    assert all(row["accepted_revision_id"] is None for row in report["architecture_reviews"])
    assert ledger["coverage_accounting"]["material_unresolved"] == 2021
    assert report["coverage_accounting"]["material_unresolved"] == 2021
    assert {gate["code"] for gate in report["receipt_validations"]} == {
        "missing_reconciliation"
    }
    assert report["historical_missing_receipts"][0]["count"] == 78
    assert {row["outcome"] for row in report["blockers"]} == {
        "acceptance_pending", "missing_evidence", "material_mismatch"
    }
    assert all(row["owner"] and row["prerequisite"] for row in report["blockers"])

    expected_artifacts = {
        row["name"]: {"revision": row["revision"], "sha256": row["sha256"]}
        for row in report["artifact_revisions"]
    }
    verified = build_acceptance_summary(
        owner_work_id=report["owner_work_id"],
        baseline_pair=report["baseline_pair"],
        expected_target_revision=report["inspected_revisions"]["accepted_epic_target"],
        expected_tracking_revision=report["inspected_revisions"]["accepted_epic_tracking"],
        artifacts=report["artifact_revisions"],
        required_artifacts=(
            "historical-evidence-inventory.json",
            "replay-ledger.json",
            "reconciliation-report.json",
            "architecture/review-units.json",
        ),
        expected_artifacts=expected_artifacts,
        architecture_reviews=report["architecture_reviews"],
        receipt_validations=report["receipt_validations"],
        coverage_accounting=report["coverage_accounting"],
        accepted_deltas=report["accepted_deltas_after_reconciliation"],
        historical_missing_receipts=report["historical_missing_receipts"],
    )
    assert verified["clean_closeout"] is False
    assert {row["outcome"] for row in verified["blockers"]} == {
        "acceptance_pending", "missing_evidence", "material_mismatch"
    }


def test_design_heading_references_and_declared_leaf_sections_resolve() -> None:
    evidence = _load("reconstruction-evidence.json")
    root_text = (ROOT / "DESIGN.md").read_text()
    numeric_headings = {
        match.group(1) for match in re.finditer(r"^##+\s+(\d+(?:\.\d+)*)\b", root_text, re.M)
    }
    referenced = set(re.findall(r"§(\d+(?:\.\d+)*)", root_text))

    assert referenced <= numeric_headings
    for owner in evidence["directory_coverage"]["included"]:
        if owner == ".":
            continue
        text = (ROOT / owner / "DESIGN.md").read_text()
        assert "Purpose:" in text
        assert "Evidence:" in text
        assert "Known gaps:" in text


def test_acceptance_summary_pins_artifact_bytes_and_review_units() -> None:
    report = _load("final-validation-report.json")
    artifacts = report_artifacts(report)
    store = json.loads(artifacts["architecture/review-units.json"])
    for review in report["architecture_reviews"]:
        stored = store["review_units"][review["review_unit_id"]]
        assert stored["status"] == review["status"]
        assert stored["owner_work_id"] == review["owner"]
        assert stored["design"]["reference"]["revision"] == review["artifact_revision"]
        model = stored["proposed_model"]
        references = [stored["design"]]
        if model is not None:
            references.extend([model["contract"], *model["sources"]])
        for artifact in references:
            reference = artifact["reference"]
            assert reference["revision"] == review["artifact_revision"]
            pinned_blob(
                reference["revision"], ROOT / reference["repository_path"],
                artifact["content_digest"],
            )
