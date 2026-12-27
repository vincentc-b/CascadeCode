# Matched delivery scenario baseline

This directory is the Task-owned handoff for the delivery measurement protocol.
[`scenario-manifest.json`](scenario-manifest.json) pins the baseline revision,
execution environment, comparison rules, ten scenario pairs, and the evidence
available before instrumentation work begins.

## Reproduce

Use a detached checkout of the pinned revision and the environment recorded in
the manifest. The retained representative runs cover a short clean fixture, a
shared refusal/recovery fixture, and paired cold/warm C4 fixture spans. Reproduce
the first two with the commands recorded in their evidence files. Reproduce C4
with:

```bash
baseline_dir=$(mktemp -d)
git clone --quiet --no-local --no-checkout /path/to/CascadeCode "$baseline_dir"
git -C "$baseline_dir" checkout --quiet --detach f3c6a1414ee9e85e0496914566f67f51ba10e255
(cd "$baseline_dir" && PYTHONPATH="$baseline_dir" \
  python3 /path/to/task-artifact/capture_c4_baseline.py)
```

The scenario evidence is retained under [`evidence/`](evidence/). These are
explicitly labelled test-fixture process or render spans. They do not measure a
complete Task delivery. Complete journey elapsed time and provider/forge latency
remain unknown. The Git history benchmark is an aggregate summary because its
individual samples were not retained; it remains supplemental and excluded from
the ten cohorts and all end-to-end claims.

Verify the protocol with:

```bash
python3 -m pytest -q tests/task/test_delivery_scenario_manifest.py
```

## Handoff rules

- Later Tasks fill `candidate_revision` and append raw run references; they do
  not rewrite the pinned baseline identity or scenario inputs.
- A pair is comparable only when every field named by `matching_fields` agrees,
  including OS, Python, provider reasoning and C4 renderer identity. Both sides
  must also be captured full-delivery observations; fixture, shared, historical,
  incomplete, and unknown observations are categorically ineligible.
- `validation.command` is the intended full-journey validation. A captured
  fixture's `baseline.observation.command` is the exact evidence command and is
  kept separate because options such as `--durations=1` and the C4 probe differ.
- Invocation counts distinguish the observation `harness`, operations internal
  to a fixture, and per-scenario delivery `lifecycle`. Shared fixture counts are
  labelled shared, and unavailable per-scenario counts remain `null`.
- Unknown and absent values remain `null`; they are never converted to zero.
- Overlapping spans retain an overlap group and are never summed into elapsed
  time. Estimated spans remain labelled estimated.
- Incomplete, historical-only, or mismatched runs remain visible but are
  excluded from cohort statistics. Cohorts report eligible and missing counts,
  median, nearest-rank p95, and population variance.

No `DESIGN.md` update is required: this artifact records a delivery protocol and
observations without changing runtime boundaries, interfaces, persistence, or
C4 source symbols.

