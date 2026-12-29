"""Capture paired fixture-only overhead for the bounded Task journey writers."""

from __future__ import annotations

import hashlib
import json
import os
import platform
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

import cascade.task.execution as execution
from tests.support import make_repo


SAMPLES = 20


def _run(instrumented: bool, sample: int) -> float:
    with tempfile.TemporaryDirectory(prefix=f"cascade-short-{sample}-") as directory:
        root = make_repo(Path(directory), git=False)
        attempt = execution.mark_queued("task_short", root=root)
        started = time.perf_counter_ns()
        if instrumented:
            execution.mark_running("task_short", root=root)
            execution.record_tool_observations(
                "task_short", root=root,
                expected_attempt=attempt["attempt"],
                expected_attempt_id=attempt["attempt_id"],
                tool_elapsed_seconds=0.001,
                persistence_elapsed_seconds=0.0001,
            )
            execution.mark_awaiting_merge("task_short", root=root)
            execution.mark_terminal("task_short", "succeeded", root=root)
        else:
            append = execution._append_record_stage
            execution._append_record_stage = lambda *_args, **_kwargs: None
            try:
                execution.mark_running("task_short", root=root)
                execution.mark_awaiting_merge("task_short", root=root)
                execution.mark_terminal("task_short", "succeeded", root=root)
            finally:
                execution._append_record_stage = append
        return (time.perf_counter_ns() - started) / 1_000_000


def main() -> None:
    raw = {"instrumentation_off_ms": [], "instrumentation_on_ms": []}
    for sample in range(SAMPLES):
        order = (False, True) if sample % 2 == 0 else (True, False)
        for instrumented in order:
            key = "instrumentation_on_ms" if instrumented else "instrumentation_off_ms"
            raw[key].append(round(_run(instrumented, sample), 6))
    off = statistics.median(raw["instrumentation_off_ms"])
    on = statistics.median(raw["instrumentation_on_ms"])
    diff = subprocess.run(
        ["git", "diff", "--binary", "HEAD", "--", "cascade", "tests", "architecture"],
        cwd=ROOT, check=True, capture_output=True,
    ).stdout
    payload = {
        "schema_version": 1,
        "measurement_scope": "fixture_only",
        "candidate_base_revision": subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, check=True,
            capture_output=True, text=True,
        ).stdout.strip(),
        "candidate_implementation_diff_sha256": hashlib.sha256(diff).hexdigest(),
        "command": ["python3", "docs/task_artifacts/task_061_001_002/capture_short_clean_candidate.py"],
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "cpu_count": os.cpu_count(),
        },
        "invocations": {
            "paired_samples": SAMPLES,
            "instrumentation_on": SAMPLES,
            "instrumentation_off": SAMPLES,
            "provider": 0,
            "renderer": 0,
            "merge": 0,
        },
        "raw_observations": raw,
        "median_ms": {"instrumentation_off": off, "instrumentation_on": on},
        "median_fixture_overhead_percent": ((on - off) / off * 100) if off else None,
        "limitations": (
            "Paired local lifecycle fixture only. It isolates bounded execution-ledger "
            "writers and does not establish complete Task delivery overhead, provider or "
            "forge latency, or the Feature's 5% full-journey threshold."
        ),
    }
    print(json.dumps(payload, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
