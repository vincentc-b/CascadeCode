"""Measure cold and warm C4 fixture spans against a checked-out revision."""

from __future__ import annotations

import json
import time
from pathlib import Path
from tempfile import TemporaryDirectory

from cascade.workspace.c4_render import C4ArtifactRenderer, C4RenderSettings
from tests.workspace.test_c4_render import _closure


def main() -> None:
    with TemporaryDirectory(prefix="cascade-c4-baseline-") as directory:
        root = Path(directory)
        closure = _closure(root)
        renderer = C4ArtifactRenderer(root / "cache")
        settings = C4RenderSettings()

        started = time.perf_counter_ns()
        cold = renderer.submit(closure, settings).wait(
            timeout=settings.timeout_seconds + 5
        )
        cold_ms = (time.perf_counter_ns() - started) / 1_000_000

        started = time.perf_counter_ns()
        warm = renderer.submit(closure, settings).wait(timeout=5)
        warm_ms = (time.perf_counter_ns() - started) / 1_000_000

        if cold.status != "ready" or cold.cache_hit is not False:
            raise SystemExit(f"cold render did not produce a fresh ready artifact: {cold}")
        if warm.status != "ready" or warm.cache_hit is not True:
            raise SystemExit(f"warm render did not reuse the ready artifact: {warm}")

        print(
            json.dumps(
                {
                    "cold": {
                        "cache_hit": cold.cache_hit,
                        "elapsed_ms": round(cold_ms, 3),
                        "renderer_invocations": 1,
                        "status": cold.status,
                    },
                    "view_count": len(cold.view_keys),
                    "warm": {
                        "cache_hit": warm.cache_hit,
                        "elapsed_ms": round(warm_ms, 3),
                        "renderer_invocations": 0,
                        "status": warm.status,
                    },
                },
                sort_keys=True,
            )
        )


if __name__ == "__main__":
    main()

