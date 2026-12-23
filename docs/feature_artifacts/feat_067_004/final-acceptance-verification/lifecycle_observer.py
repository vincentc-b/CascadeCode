"""Read-only observations during the two repaired original pytest nodes."""
from dataclasses import asdict, is_dataclass
import json
import os
from pathlib import Path
import subprocess

import pytest

OUT = Path(os.environ["TASK013_LIFECYCLE_OUT"])


def git(root, *args):
    return subprocess.check_output(["git", *args], cwd=root, text=True).strip()


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_call(item):
    if "test_lifecycle_approval_to_rollup_system_scenario" in item.nodeid:
        from cascade import review
        from cascade.watchdog import read_events
        scenario = item.funcargs["lifecycle_scenario"]
        root, ids = scenario.root, scenario.ids
        attempts = []
        original_accept = review._accept_current_review_generation
        original_gate = item.module._assert_rollup_blocked

        def accept(feature_id, record, snapshot, **kwargs):
            result = original_accept(feature_id, record, snapshot, **kwargs)
            attempts.append({"feature": feature_id, "operation": "accept",
                             "generation": record.get("current_generation"),
                             "snapshot": snapshot, "result": result})
            return result

        def blocked(scenario, feature_id, blocker):
            original_gate(scenario, feature_id, blocker)
            attempts.append({"feature": feature_id, "operation": "blocked",
                             "delivery": review.feature_delivery_view(feature_id, root=root)})

        with pytest.MonkeyPatch.context() as patch:
            patch.setattr(review, "_accept_current_review_generation", accept)
            patch.setattr(item.module, "_assert_rollup_blocked", blocked)
            yield
        rows = {}
        for feature in (ids.feature_gate, ids.feature_follow):
            record = review.review_record_for_feature(feature, root=root)
            merge = record["accepted_merge_sha"]
            source = record["accepted_source_head"]
            ancestry = {}
            for ref in (f"epic/{ids.epic}", "main"):
                # The Epic branch may be retired; record its actual availability.
                result = subprocess.run(["git", "rev-parse", "--verify", ref],
                                        cwd=root, capture_output=True, text=True)
                if result.returncode == 0:
                    ancestry[ref] = {
                        "head": result.stdout.strip(),
                        "merge_ancestor": subprocess.run(["git", "merge-base", "--is-ancestor", merge, ref], cwd=root).returncode == 0,
                        "source_ancestor": subprocess.run(["git", "merge-base", "--is-ancestor", source, ref], cwd=root).returncode == 0,
                    }
            rows[feature] = {"record": record, "ancestry": ancestry}
        epic = review.epic_review_snapshot(ids.epic, root=root)
        events = {}
        for work_id in (ids.epic, ids.feature_gate, ids.feature_follow,
                        ids.task_gate, ids.task_follow, "war_room"):
            events[work_id] = [asdict(e) if is_dataclass(e) else str(e)
                               for e in read_events(work_id, 0, root=root)[0]]
        (OUT / "rollup.json").write_text(json.dumps({
            "attempts": attempts, "features": rows, "epic": asdict(epic),
            "events": events, "main": git(root, "rev-parse", "main")
        }, default=str, indent=2)+"\n")
    elif "test_feature_and_task_dispatch_reject_before_transition" in item.nodeid:
        records = []
        with pytest.MonkeyPatch.context() as patch:
            for name in ("dispatch_feature", "dispatch_task"):
                original = getattr(item.module, name)

                def observed(work_id, by, *args, original=original, name=name, **kwargs):
                    result = original(work_id, by, *args, **kwargs)
                    records.append({"operation": name, "work_id": work_id, "by": by,
                                    "ok": result.ok, "reason": result.reason,
                                    "preflight": asdict(result.preflight) if result.preflight else None})
                    return result

                patch.setattr(item.module, name, observed)
            yield
        (OUT / "dispatch.json").write_text(json.dumps(records, default=str, indent=2)+"\n")
    else:
        yield
