from __future__ import annotations

import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "docs/task_artifacts/task_061_001_001/scenario-manifest.json"
EXPECTED_SCENARIOS = {
    "short-clean",
    "large-suite",
    "cold-c4",
    "warm-c4",
    "stale-approval-refusal",
    "architecture-refusal",
    "blocked-merge",
    "review-repair",
    "queued-work-restart",
    "concurrent-contention",
}


def _manifest() -> dict[str, object]:
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def test_manifest_pins_reproducible_pair_identity_and_all_ten_scenarios() -> None:
    manifest = _manifest()
    assert manifest["schema_version"] == 1
    assert manifest["baseline_revision"] == "f3c6a1414ee9e85e0496914566f67f51ba10e255"
    assert manifest["candidate_revision"] is None
    assert manifest["provider"] == {
        "name": "codex",
        "model": "gpt-5.6-sol",
        "reasoning": "medium",
        "real_provider_latency_available": False,
    }
    environment = manifest["environment"]
    dependency_lines = "".join(f"{item}\n" for item in environment["dependencies"])
    assert environment["dependency_identity"] == (
        "sha256:" + hashlib.sha256(dependency_lines.encode()).hexdigest()
    )
    assert set(manifest["matching_fields"]) >= {
        "scenario_id",
        "input.fixture",
        "environment.os",
        "environment.python",
        "environment.dependency_identity",
        "provider.model",
        "provider.reasoning",
        "validation.command",
        "c4.renderer_identity",
        "cache_state",
        "contention",
    }

    scenarios = manifest["scenarios"]
    assert len(scenarios) == 10
    assert {scenario["scenario_id"] for scenario in scenarios} == EXPECTED_SCENARIOS
    for scenario in scenarios:
        assert (ROOT / scenario["input"]["fixture"]).is_file()
        assert scenario["validation"]["command"][:4] == ["python3", "-m", "pytest", "-q"]
        assert scenario["cache_state"]
        assert scenario["contention"]
        assert scenario["candidate"] == {"status": "pending", "raw_evidence": []}


def test_unknowns_overlap_and_unmatched_runs_cannot_masquerade_as_elapsed_data() -> None:
    manifest = _manifest()
    contract = manifest["observation_contract"]
    assert contract["qualities"] == ["measured", "estimated", "unknown"]
    assert contract["unknown_value"] is None
    assert "never sum" in contract["elapsed_rule"]
    assert set(contract["invocation_namespaces"]) == {
        "harness",
        "fixture_operations",
        "lifecycle",
    }
    assert contract["comparison_eligibility"] == {
        "required_status": "captured_full_delivery",
        "required_measurement_scope": "full_delivery",
        "matching_fields_must_agree": True,
        "excluded_scopes": [
            "fixture_only",
            "shared_fixture_only",
            "test_suite_only",
            "unknown",
        ],
    }
    assert contract["statistics"]["required"] == [
        "eligible_sample_size",
        "missing_data_count",
        "median_ms",
        "nearest_rank_p95_ms",
        "population_variance_ms2",
    ]

    statuses = set()
    for scenario in manifest["scenarios"]:
        baseline = scenario["baseline"]
        statuses.add(baseline["status"])
        assert baseline["wall_time_ms"] is None
        if baseline["status"] == "unmatched_historical_only":
            assert baseline["exclusion_reason"]
        for stage in baseline["stages"]:
            assert set(stage) == {"stage", "quality", "elapsed_ms", "source", "overlap_group"}
            assert stage["quality"] in contract["qualities"]
            if stage["quality"] == "unknown":
                assert stage["elapsed_ms"] is None
    assert statuses == {
        "captured_fixture_only",
        "not_captured",
        "unmatched_historical_only",
    }


def test_representative_pinned_fixture_runs_retain_raw_evidence_without_claiming_journeys() -> None:
    manifest = _manifest()
    scenarios = {scenario["scenario_id"]: scenario for scenario in manifest["scenarios"]}
    captured = {
        "short-clean",
        "cold-c4",
        "warm-c4",
        "stale-approval-refusal",
        "architecture-refusal",
    }

    for scenario_id in captured:
        baseline = scenarios[scenario_id]["baseline"]
        assert baseline["status"] == "captured_fixture_only"
        assert baseline["exclusion_reason"]
        assert baseline["observation"]["role"] in {
            "fixture_harness",
            "renderer_probe",
        }
        assert baseline["observation"]["measurement_scope"] in {
            "fixture_only",
            "shared_fixture_only",
        }
        assert baseline["observation"]["measurement_scope"] != "full_delivery"
        assert set(baseline["invocations"]) == {
            "harness",
            "fixture_operations",
            "lifecycle",
        }
        assert baseline["invocations"]["lifecycle"]["validation"] == 0
        assert any(stage["quality"] == "measured" for stage in baseline["stages"])
        assert any(
            stage["stage"] == "complete_delivery"
            and stage["quality"] == "unknown"
            and stage["elapsed_ms"] is None
            for stage in baseline["stages"]
        )
        for evidence in baseline["raw_evidence"]:
            contents = (ROOT / evidence).read_text(encoding="utf-8")
            assert manifest["baseline_revision"] in contents
            assert "input=" in contents
            assert "command=" in contents
            assert "command_role=" in contents
            assert "intended_full_journey_validation_command=" in contents
            assert "invocations=" in contents
            assert "complete Task delivery elapsed unknown" in contents or (
                "complete delivery journey elapsed unknown" in contents
            )

    assert scenarios["stale-approval-refusal"]["baseline"]["refusal_reason"] == (
        "feature_approval_stale"
    )
    assert scenarios["architecture-refusal"]["baseline"]["refusal_reason"] == (
        "architecture_proposal_stale"
    )
    short = scenarios["short-clean"]
    assert "--durations=1" not in short["validation"]["command"]
    assert "--durations=1" in short["baseline"]["observation"]["command"]
    for scenario_id in {"stale-approval-refusal", "architecture-refusal"}:
        baseline = scenarios[scenario_id]["baseline"]
        assert baseline["observation"]["shared_evidence"] is True
        assert baseline["invocations"]["harness"] == {"pytest": 1}
        assert baseline["invocations"]["fixture_operations"]["dispatch"] == {
            "count": 6,
            "evidence_scope": "shared_across_both_refusal_scenarios_and_recovery",
        }
        assert baseline["invocations"]["lifecycle"] == {
            "dispatch": None,
            "provider": 0,
            "validation": 0,
            "renderer": 0,
            "merge": 0,
        }
    refusal_evidence = (
        ROOT
        / "docs/task_artifacts/task_061_001_001/evidence/refusal-recovery-fixture.txt"
    ).read_text(encoding="utf-8")
    assert "fixture_operations.dispatch:6" in refusal_evidence
    assert "architecture_proposal_stale (2 refusals)" in refusal_evidence
    assert "feature_approval_stale (1 refusal)" in refusal_evidence
    assert "task_checkout_history_refused (1 refusal)" in refusal_evidence
    assert "successful dispatch (1)" in refusal_evidence
    assert "subsequent rejected dispatch (1, reason not asserted by fixture)" in refusal_evidence
    assert "checkout_failed" not in refusal_evidence
    cold = scenarios["cold-c4"]["baseline"]
    warm = scenarios["warm-c4"]["baseline"]
    expected_probe_command = ["python3", "<task-artifact>/capture_c4_baseline.py"]
    assert cold["observation"]["command"] == expected_probe_command
    assert warm["observation"]["command"] == expected_probe_command
    assert cold["observation"]["command"] != scenarios["cold-c4"]["validation"]["command"]
    assert warm["observation"]["command"] != scenarios["warm-c4"]["validation"]["command"]
    assert cold["invocations"]["fixture_operations"]["renderer"]["count"] == 1
    assert warm["invocations"]["fixture_operations"]["renderer"]["count"] == 0
    assert cold["invocations"]["lifecycle"]["renderer"] == 0
    assert warm["invocations"]["lifecycle"]["renderer"] == 0
    assert cold["raw_evidence"] == warm["raw_evidence"]

    for scenario in manifest["scenarios"]:
        if scenario["baseline"]["status"] == "not_captured":
            assert scenario["baseline"]["observation"] is None
            assert set(scenario["baseline"]["invocations"]["lifecycle"].values()) == {
                None
            }


def test_supplemental_summary_is_pinned_but_not_mislabelled_as_raw_evidence() -> None:
    manifest = _manifest()
    observation, = manifest["supplemental_observations"]
    assert observation["revision"] == manifest["baseline_revision"]
    assert observation["quality"] == "aggregate_summary"
    assert observation["samples_per_method"] == 20
    assert len(observation["rows"]) == 8
    assert {row["invocations"] for row in observation["rows"]} >= {1, 2, 6, 11, 21}
    assert "raw_evidence" not in observation
    summary = ROOT / observation["summary_evidence"]
    assert summary.is_file()
    assert "individual samples were not retained" in summary.read_text(encoding="utf-8")
    assert "excluded from all ten journey cohorts" in observation["limitations"].lower()
    assert "25% end-to-end delivery improvement" in manifest["claims_not_established"]
    assert "real provider latency" in manifest["claims_not_established"]

