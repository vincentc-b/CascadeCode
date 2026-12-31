---
id: task_069_004_001
title: Measure progressive plan performance and add scripted lifecycle browser acceptance
tier: task
status: cancelled
parent: feat_069_004
children: []
depends_on: []
owners:
- swe
skills:
- skills/ui-design/SKILL.md
- skills/design/SKILL.md
parent_rev: b884c3476aa28561633be18415349a0c58051d08
created: '2026-12-31'
updated: '2026-12-31'
provider: codex
flex_mode: false
models:
  swe: gpt-6.2-sol
reasoning:
  swe: medium
accepted_selection:
  schema: 1
  provider: codex
  models:
    epic_manager: gpt-6-sol
    epic_architect: gpt-6.2-astra
    feature_lead: gpt-6-astra
    feature_architect: gpt-6.2-astra
    swe: gpt-6.2-sol
  reasoning:
    epic_manager: high
    epic_architect: high
    feature_lead: medium
    feature_architect: high
    swe: medium
  flex_mode: false
  document_revision: 7a2584893f96dbdae7c80c9e92e929fa317961d4
  inventory_identity: sha256:46f4f3c62f2dd0edee602e94027326f2fb33e146bc379fd8b06ddc16086ffd06
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:2cc8538e9ffc3bb6dd064f0874a566633da1fc14fcf24b0a5408448d1c5740ef
cancellation_reason: 'Feature requested replacement by task_069_004_003. The focused resubmission points to the same f9f78486a. The corrected seeded-thread clock, live-panel stale-reply test and lifecycle diagram are satisfactory. One required deliverable remains: matched integrated benchmark evidence. Reproduce the gap with `git show f9f78486a:docs/task_artifacts/task_069_004_001/README.md` under Integration boundary and compare controls.log. The matched candidate was 0b7ab031 with the old clock. The corrected controls at e7a0d961 omitted C4. These trials cannot establish how quickly an operator can read the plan and anchored thread or what renderer work the delivered build incurs. Retain the existing fixture and evidence in the replacement for this Task. After Feature 003 merges, the Epic supplies the exact merged SHA and the supervisor refreshes the Task parent, follow tests/lifecycle/README.md with the corrected probe, identical PLAN_SOURCE and PLAN_C4=1 on baseline f85d9dfa and the supplied SHA. Run matched cold and warm Epic and Feature trials under documented ordinary concurrent activity. Commit the raw stage measurements, independent navigation-to-visible plan/thread timings, selected and unselected work counts, and per-operation renderer execution times and process counts separated from queue/poll and end-to-end latency. Record any missed targets, timeouts or unavailable measurements explicitly. Resubmit with the revision-pinned evidence. Task 002 retains independent verification.'
cancelled_at: '2026-12-31T04:27:16.905491+00:00'
cancellation_request_id: task-review:task_069_004_003
cancellation_step: complete
---
# Measure progressive plan performance and add scripted lifecycle browser acceptance

## Parent Feature

[feat_069_004](../../features/2_active/feat_069_004.md)

## Depends on

None.

## Objective

Close the integrated performance and scripted-browser evidence gap in feat_069_004, using the delivered predecessor product unchanged. Read the full owning Feature and parent acceptance contract. Own test fixtures, focused CI invocation, reproducible benchmark/evidence artifacts and their design/model reconciliation; do not patch predecessor-owned production source.

## Observable outcomes

- Pin baseline and candidate revisions and equivalent isolated production-path Epic/Feature fixtures, including comparable repository/worktree/model size and a large tree with many changed designs. Preserve gzip on both sides and declare cache/reset policy, dataset, timing origins and ordinary concurrent board/team activity. Use disposable repositories/checkouts; do not edit trunk or another team's checkout.
- Record raw repeated cold/warm measurements for visible plan/comments, tree inventory, selected Markdown and C4 latency, wire/decoded bytes, design blob reads, line-diff computations, Git subprocess counts and renderer operations/subprocesses. Report the two-second local visibility target and existing ten-second initial deadline honestly. Missing metrics are unknown, not zero.
- Assert zero unselected design blob/diff/SVG work on initial load and no eager full-tree payload; metadata discovery does not read design blobs; repeated selection reuses immutable data and C4 uses existing bounded batch operations.
- Extend tests/lifecycle's scripted team delivery with a real browser against the actual War Room HTTP server and production JS/CSS, executed by the relevant CI workflow. Advance a committed plan revision while Markdown/C4 responses are held; release stale responses last. Separately fail and retry both. Plan/comments remain usable; failure remains scoped; old results do not replace current identities; approval fails closed until current readiness; retries duplicate neither threads nor actions. Preserve lifecycle cleanup/replay assertions. Controlled browser response delays/failures are permitted, but do not replace lifecycle or HTTP behavior with a static mock page.
- Reuse existing browser, Git, semantic and scheduler coverage. Add only missing high-value cases, with deterministic events rather than machine-speed sleeps. Run focused new/affected tests and the relevant lifecycle regression.

## Architecture and documentation ownership

Use the Feature diagram inventory. Root DESIGN.md owns scripted-delivery architecture; tests/lifecycle/README.md owns running the tests. Existing product War Room/Workspace designs require no change for instrumentation alone. Reconcile evidence references and actual flow when delivered. Existing cascade-delivery-components and cascade-delivery-code identify lifecycle_scenario, lifecycle_war_room and test_lifecycle_approval_to_rollup_system_scenario. If adding a significant browser orchestration entry point, synchronize model.dsl, views.dsl and workspace.contract.json under architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5 with its real source symbol, native declaration kind, cascade.parent and cascade.codeComponent ownership. Keep existing source links and navigation intact; validate source contract, perform supported local rendering and retain exact revision evidence. No fictional symbols or delivery-history narration in DESIGN.md.

Trace normal execution and late-response/failure/restart behavior. Existing scheduler ledger remains recovery owner. Report actual limits and isolation; tests do not establish a new runtime sandbox. Do not overwrite accepted snapshots or bypass publication safeguards.

## UI and handoff

Apply persisted UI adapter to existing Operate plan/review surface using PRODUCT.md and cascade/war_room/UI-DESIGN.md and current tokens. Preserve existing experience. Recheck registered approved UI inputs; if unavailable, record attempted lookup and permitted source/browser fallback, without acquisition. Report whether native context guidance actually ran.

Commit reproducible commands/fixture and concise results in owned task artifacts; bind all observations to the candidate and baseline. List material findings with reproduction, severity and responsible predecessor Feature. Route product repairs through Feature lead rather than implementing them. Hand off the delivered commit, commands, screenshots/logs, missing evidence and any findings for a separate independent Task. Do not label self-review as independent acceptance.

## Skills

- skills/ui-design/SKILL.md
- skills/design/SKILL.md
