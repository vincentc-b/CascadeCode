"""Capture excluded attempts and attributable delivery measurements separately."""
import hashlib
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "docs/task_artifacts/task_061_001_001/scenario-manifest.json"
OUTPUT = ROOT / "docs/task_artifacts/task_061_005_001/baseline.json"


def capture_delivery(manifest, scenario, *, side, pair_id, source_revision,
                     target_revision, observed, start_ns, end_ns, stages,
                     counts, result, measurement_scope, exclusion_reason, missing):
    """Keep requested pins distinct from observations. Pair matching is downstream."""
    if side not in ("baseline", "candidate") or not pair_id:
        raise ValueError("missing comparison identity")
    if side == "baseline" and source_revision != manifest["baseline_revision"]:
        raise ValueError("wrong baseline")
    for stage in stages:
        if stage["quality"] not in manifest["observation_contract"]["qualities"]:
            raise ValueError("invalid stage provenance")
        if (stage["quality"] == "unknown") != (stage["elapsed_ms"] is None):
            raise ValueError("unknown stages require null duration")
        for key in manifest["observation_contract"]["required_stage_fields"]:
            if key not in stage:
                raise ValueError(key)
    pins = {key: manifest[key] for key in ("environment", "provider", "c4")}
    pins.update(scenario)

    def read_pin(data, field):
        for part in field.split("."):
            data = data.get(part) if isinstance(data, dict) else None
        return data

    matched = all(
        read_pin(observed, field) is not None
        and read_pin(observed, field) == read_pin(pins, field)
        for field in manifest["matching_fields"]
    )
    complete = (
        measurement_scope == "full_delivery" and result == "passed"
        and source_revision and target_revision and stages
        and start_ns is not None and end_ns is not None and end_ns >= start_ns
        and matched and observed.get("shared_evidence") is False
        and all(type(counts.get(key)) is int and counts[key] >= 0 for key in
                ("dispatch", "provider", "validation", "renderer", "merge",
                 "retries", "merge_attempts", "test_calls", "agent_turns"))
        and not missing
    )
    if not complete and not exclusion_reason:
        raise ValueError("incomplete record requires an exclusion reason")
    elapsed = None if start_ns is None or end_ns is None else (end_ns - start_ns) / 1e6
    return {
        "scenario_id": scenario["scenario_id"], "input": scenario["input"],
        "side": side, "pair_id": pair_id, "source_revision": source_revision,
        "target_revision": target_revision, "observed": observed,
        "measurement_scope": measurement_scope, "result": result,
        "start_ns": start_ns, "end_ns": end_ns, "wall_time_ms": elapsed,
        "stages": stages, "invocations": {"lifecycle": counts},
        "status": "captured_full_delivery" if complete else "incomplete",
        "comparison_eligible": bool(complete and not exclusion_reason),
        "missing": missing, "exclusion_reason": exclusion_reason,
    }


def test_baseline_records():
    manifest = json.loads(MANIFEST.read_text())
    evidence = json.loads(OUTPUT.read_text())
    assert evidence["manifest_sha256"] == hashlib.sha256(MANIFEST.read_bytes()).hexdigest()
    assert len(evidence["traces"]) == 2
    scenarios = manifest["scenarios"]
    assert len(scenarios) == len(evidence["records"]) == 10
    for scenario, record in zip(scenarios, evidence["records"]):
        assert record["missing"] and record["exclusion_reason"]
        assert record["comparison_eligible"] is False
        assert record["wall_time_ms"] is None
        assert record == capture_delivery(
            manifest, scenario, counts=record["invocations"]["lifecycle"],
            **{key: record[key] for key in (
                "side", "pair_id", "source_revision", "target_revision", "observed",
                "start_ns", "end_ns", "stages", "result", "measurement_scope",
                "exclusion_reason", "missing")}
        )
    control = evidence["restart_control"]
    assert control["source_revision"] == manifest["baseline_revision"]
    assert control["comparison_eligible"] is False and control["exclusion_reason"]
    blocked, scanned, published, repeated = control["snapshots"]
    assert scanned == dict(blocked, step="after_memory_reset_and_scan")
    assert blocked["status"] == "active" and not blocked["remote"] and not blocked["review"]
    assert blocked["requests"] == 1 and published["requests"] == 2
    assert published == repeated and published["status"] == "completed"
    assert published["review"]["source_head"] == blocked["normalized"]
    assert published["remote"] == "feat/feat_091"
    assert published["dispatches"] == blocked["dispatches"] == 1
    clean, refused = evidence["traces"]
    assert clean["reviews"]["epic_090"]["closed"]
    assert refused["reviews"]["feat_090"]["accepted_merge_identity"]
    assert not refused["reviews"]["feat_090"]["closed"]
    for trace in evidence["traces"]:
        assert trace["executions"] and trace["reviews"]
        assert trace["source_revision"] == manifest["baseline_revision"]


def test_capture_requires_observed_input_and_exclusive_run():
    manifest = json.loads(MANIFEST.read_text())
    scenario = manifest["scenarios"][0]
    observed = {key: manifest[key] for key in ("provider", "environment", "c4")}
    observed.update({key: scenario[key] for key in
                     ("scenario_id", "input", "validation", "cache_state", "contention")})
    observed["shared_evidence"] = False
    record = json.loads(OUTPUT.read_text())["records"][0]
    args = dict(side="candidate", pair_id=record["pair_id"], source_revision="a" * 40,
                target_revision="b" * 40, observed=observed, start_ns=0, end_ns=2000000,
                stages=[dict(record["stages"][0], quality="measured", elapsed_ms=2,
                             source="delivery clock")],
                counts=dict.fromkeys(record["invocations"]["lifecycle"], 1),
                result="passed", measurement_scope="full_delivery",
                exclusion_reason=None, missing=[])
    captured = capture_delivery(manifest, scenario, **args)
    assert captured["comparison_eligible"] and captured["wall_time_ms"] == 2
    with pytest.raises(ValueError, match="exclusion reason"):
        capture_delivery(manifest, scenario, **dict(args, measurement_scope="fixture_only"))
    for changes in ({"shared_evidence": True}, {"input": {}}, {"contention": "shared"}):
        with pytest.raises(ValueError, match="exclusion reason"):
            capture_delivery(manifest, scenario, **{**args, "observed": {**observed, **changes}})
