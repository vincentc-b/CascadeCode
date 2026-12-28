# Integrated validation and C4 reuse verification

## Candidate and scope

The prerequisite candidate was Feature integration revision
`813701e33790ea692ef18b4669a9c4d91840524a`. Accepted Task 006 delivery
`c56b1d6925802cfd877e459bc909d72d1cbd3bfd` is its ancestor. The final Task
revision and clean-tree validation pair are recorded by the supervised Task
receipt because a commit cannot contain its own object ID.

This Task changes verification tests and evidence only. It does not change the
Workspace scheduler, renderer, ready-read implementation, or War Room product
source. Required CI, review validation, Feature acceptance, and Epic acceptance
remain separate authorities.

## Focused integration and measurement evidence

Environment: Linux x86-64, Python 3.12.8, pytest 9.0.3, Playwright 1.64.0,
Node 20.20.2, local Docker, immutable Structurizr image
`structurizr/structurizr@sha256:c89b54231c42da90484e6bf4e398f36a40123cb4b12c9d5f09c27eef3dc9644c`,
default renderer settings (`cpus=2`, `memory=1536m`, `pids_limit=256`,
`timeout_seconds=180`, `tmpfs_size=512m`), and no network acquisition.

The focused cold/warm command was:

```text
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -q -s tests/task/test_validation_reuse.py::test_complete_pass_reuses_across_calls_without_an_extra_invocation tests/workspace/test_c4_scheduler.py::test_scheduler_deduplicates_exact_identity_and_persists_verified_result tests/workspace/test_architecture_snapshots.py::test_snapshot_pins_committed_bytes_and_reuses_render_after_restart tests/workspace/test_architecture_snapshots.py::test_split_snapshot_pins_exact_documentation_association --durations=10
```

Result: 4 passed in 13.82 seconds. One validation pair measured 2.987095 seconds
cold and 0.445186 seconds warm with one physical validator invocation. One C4
fake-renderer pair measured 0.026872 seconds for cold admission, duplicate join,
and settlement, then 0.001338 seconds for restart reuse with one renderer
invocation. These are one-pair local samples, not the Epic-wide ten-pair result.
The split-snapshot fixture uses the previously reviewed 15-second bounded wait;
the observed calls completed in 6.73 and 2.87 seconds.

The real full-model corruption/restart command was:

```text
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -q -s tests/workspace/test_architecture_snapshots.py::test_restart_refuses_corrupt_real_render_for_browsing_and_publication --durations=5
```

Result: 1 passed in 95.21 seconds. The first ready read measured 0.018755
seconds; five repeated reads measured 0.017932–0.018375 seconds; the unchanged
restart read measured 0.023940 seconds. All are below the War Room's 10-second
handler deadline. The artifact set contained 8,411,163 bytes. One renderer
submission and one complete verification served the ready and restart reads;
removing durable verification evidence forced a second complete verification.
Deleting `manifest.json` then produced `invalid_artifact` for browsing and
publication, with no ready hit. The test wall time includes the real render and
repository fixture; current CPU and RSS samples were not collected and are not
estimated.

The wider focused selection retained from the earlier verification covers each
validation identity input, A-B-A environment changes, mandatory-fresh policy,
red/interrupted/partial results, concurrent join and orphan restart. Workspace
tests cover closure/provenance/image/adapter/schema/settings changes, concurrent
browsing/comparison/publication join, restart, malformed/missing artifacts and
exact pinned resources. The final supervised command is the authoritative
clean-tree result.

## UI adapter and real rendered evidence

Surface: existing War Room architecture exploration and paired comparison.
Audience/job: an engineering operator opens revision-pinned architecture,
drills from context to native Code, compares evidence, and understands non-ready
states. Mode: Operate. No visual redesign or product-source edit was warranted.

Loaded input identities:

- `skills/ui-design/SKILL.md` adapter 1.0.0:
  `dbd184f3ff571db7bdf9990aea2776a1e5f5d4ced8f7d7e9594aaee38115b4d3`
- `PRODUCT.md`: `a640fbfd359b4c2acb4126ab287977b8a41353cb2417a8d71284ac7737dc3c76`
- `cascade/war_room/UI-DESIGN.md`:
  `83c0d85de8015374665163d828c84c0e3ae8857a3c17c9b299d2d474fc1e5ac6`
- `templates/war_room.html`:
  `c14829821c610f81da1de25837804709ef80d578fca17ce1a95317cbb83ce32c`
- `static/architecture_tab.js`:
  `974dc326d35c70511b397e89fb588174d3aa8a88ccfb2268a5d2f3521c839320`
- `static/architecture_tab.css`:
  `c0a57069244476286557ecb3b9211f618268669dcb215e282855421bde265339`
- `static/plan_viewer.js`:
  `858b2867542e2c2acc8fd7e66e1acb17c59c56c0d5f6baf42a89773d3100df32`
- `static/war_room.css`:
  `1fb4591624fe1a5356e6d58a9e8f80228c50942a0c349888040cd0c8e7a03ec3`
- `static/plan_viewer.css`:
  `0cbcbc6ebfceda9798a70873dc26dc9137d1ea25ff15f47736710533bb67fa36`

The approved Impeccable archive and engine were absent from the registered
Epic-local dependency location. Native context and lookup were refused, and no
other Epic's dependency was substituted. The fallback used the full checked-in
product, visual, CSS, JavaScript, model, and interaction sources directly. This
is a tooling evidence gap, not native critique or audit execution.

The affected-Code browser command was:

```text
CASCADE_BRANCH_BROWSER_EVIDENCE_DIR=<private-output> PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -q 'tests/war_room/test_architecture_browsing_browser_journey.py::test_mandatory_review_code_navigation_uses_actual_model_and_sources[validation-reuse]' --durations=5
```

Result: 1 passed in 143.97 seconds. The real full model rendered once in 98.86
seconds. Chromium followed context → containers → supervisor components →
`cascade-task-code` and `cascade-workspace-code`, selected `swe_run_tests`,
`_validation_identity`, `admit_validation_operation`,
`settle_validation_operation`, `C4RenderScheduler`, and `C4ArtifactRenderer`,
reloaded each semantic deep link, opened each exact pinned declaration, and
used Level up back to context. The one render operation remained ready with one
attempt. Pending and ready states retained keyboard focus and were captured at
390, 768, and 1440 px. The navigation JSON digest was
`92f1a23030d91de73e18fbf1f4c41b4bc8c114d720ec14dd653332a97ffe78f6`.

The state browser command was:

```text
CASCADE_BRANCH_BROWSER_EVIDENCE_DIR=<private-output> PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -q tests/war_room/test_architecture_browsing_browser_journey.py::test_branch_architecture_is_pinned_navigable_and_refreshes_whole_snapshot --durations=5
```

Result: 1 passed in 136.55 seconds. Real Chromium exercised ready navigation,
deep-link restoration, pinned-source opening, Level up, zoom/fit/pan, a pending
branch render, explicit missing-model (empty), genuine renderer failure,
advanced-HEAD stale pin, and a manifest-corruption failure. Missing, failed,
stale, and corrupt states were captured with real keyboard focus at 390, 768,
and 1440 px. Corruption hid `#architecture-ready`; no stale graph remained
visible. The exact synthetic fixture revisions/settings are in a JSON artifact
with digest `0a69110ffacbfbf8a08d4715c27a9b86e04ca6fec459918d57892017fcd74318`.
Screenshots are reproducibly emitted only to the caller-selected private
evidence directory so generated binary output is not made architectural source.

Visual disposition: no material issue. At 390 px long revisions and source
paths wrap, controls remain reachable, status is conveyed in text, and focus is
visible. The stale state exposes an explicit refresh action; empty, failed, and
corrupt states do not expose a ready graph. A medium-severity fixture-only race
was found after snapshot refresh: the test read documentation before the async
panel populated. The fixture now waits for the exact refreshed revision. No
product behavior changed.

## Architecture and behavior conclusion

Reviewed `DESIGN.md`, `cascade/DESIGN.md`, `cascade/task/DESIGN.md`,
`cascade/workspace/DESIGN.md`, `cascade/war_room/DESIGN.md`, and the model,
views, and source contract under
`architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/` against the integrated diff.
Source-contract validation and the real local render found no stale symbols,
disconnected native Code views, or mismatched owner/source declarations.

Landscape/context needs no change because no actor, external system, or trust
boundary changed. Containers need no change because no runtime, persistence, or
isolation boundary changed. Components need no change because Task validation
and Workspace C4 rendering retain their existing owners. Code views already
name the implemented validation and scheduler/renderer symbols and were reached
through the actual UI. The Task and Workspace owning designs already describe
normal reuse and failed/interrupted/corrupt restart behavior. This verification
change adds tests, measurements, and synchronization only, so no DESIGN.md or
C4 model change is warranted.

Normal traces: exact validation admission → one physical pass → atomic
settlement → zero-invocation warm reuse; exact C4 admission → one render →
verified durable ready read → bounded restart reuse. Failure traces:
interrupted/non-green validation remains non-reusable; missing durable evidence
forces full verification; changed or deleted artifact bytes become a typed
non-ready result. No Epic-wide ten-pair claim or independent final acceptance is
made by this Task.
