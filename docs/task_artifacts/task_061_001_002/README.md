# Task journey instrumentation evidence

`short-clean-candidate.json` records a paired, alternating fixture comparison
with journey-stage persistence enabled and suppressed. It retains every raw wall
observation, the environment, command, invocation counts, base revision and an
implementation-diff fingerprint. The fixture isolates execution-ledger write
cost; it is not a complete Task delivery and cannot establish the Feature's 5%
full-journey overhead threshold. The independent candidate verification owns
that matched end-to-end claim. The concrete measurement blocker and durable
Feature handoff are recorded in
[`../task_061_001_007/short-clean-overhead-blocker.json`](../task_061_001_007/short-clean-overhead-blocker.json).

`architecture-validation.json` records the supported real-render browser
journey. It traverses context, containers and components into the native Task,
Agent, Watchdog and Dashboard Code views, exercises Level up and deep-link
restoration, opens pinned sources including `_task_render_receipt`, and verifies
that the warm traversal reuses the single rendered artifact.

Reproduce from the repository root:

```bash
python3 docs/task_artifacts/task_061_001_002/capture_short_clean_candidate.py
```
