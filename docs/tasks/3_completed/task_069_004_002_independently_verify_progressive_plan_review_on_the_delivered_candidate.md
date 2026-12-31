---
id: task_069_004_002
title: Independently verify progressive plan review on the delivered candidate
tier: task
status: completed
parent: feat_069_004
children: []
depends_on:
- task_069_004_003
owners:
- swe
skills:
- skills/ui-design/SKILL.md
- skills/design/SKILL.md
parent_rev: 13abde58196bd72ec0e675c496a0b727f8bce069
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
---
# Independently verify progressive plan review on the delivered candidate

## Parent Feature

[feat_069_004](../../features/2_active/feat_069_004.md)

## Depends on

- task_069_004_003

## Objective

Independently verify the integrated candidate delivered by task_069_004_001 against the full feat_069_004 acceptance requirements. Read its complete assignment and committed diff/evidence. Record the exact tested commit, reproduce the critical results, and identify material gaps. This is separate verification, not implementation self-review.

## Observable outcomes

- Run the delivered production-path scripted lifecycle browser regression and reproduce representative before/after cold/warm performance trials using equivalent fixtures with compression and declared concurrent activity. Inspect raw data and counter attribution, especially zero unselected design blob/line-diff/SVG work on initial load, metadata-only design inventory, immutable selection reuse and no per-view renderer lifecycle. Verify the baseline is a real pre-change revision; distinguish measured results, fixture limits and unmeasured metrics.
- Exercise actual Epic and Feature pages, cold direct comment anchors, refresh, forwarded access, active scripted team revision advance, held Markdown/C4 replies, obsolete replies released last, separate failure and retry, and fail-closed approval until current authoritative readiness. Observe request/response identities and server refusal, not only disabled buttons. Check no duplicate comments/actions or stale attached comparisons.
- Render 390x844 and 1440x900 in light and dark themes using real UI code and realistic long identifiers. Inspect pending/empty/error/retry/ready/newer-revision states, keyboard-only navigation, visible focus, readable status, useful hierarchy and retained plan/comment usability. Record screenshots and concrete findings. Explain the forwarding transport used and its limits; direct loopback alone is not forwarded-access proof.
- Independently trace actual C4 context → containers → components → native Code, Level up, deep-link reload and pinned source opening for representative affected components. Cover cascade-dashboard-code, cascade-war-room-http-code, cascade-diagram-review-code, cascade-architecture-browser-code, cascade-comparison-render-code and the delivered cascade-delivery-code test boundary. Verify source path/symbol/native kind and ownership. Exercise unchanged inputs, changed shared targets, added/removed views, stale/interrupted pair, conflict and explicit split-documentation published-review fallback. Use existing focused tests for stale renamed/deleted declarations and changed component ownership.
- Verify scheduler normal and failure/restart recovery using the same authorized snapshot pair, invalid/corrupt artifacts refused, bounded batch rendering and warm reuse; retain measured counts/timings without claiming universal performance. Actual browser/model rendering is required for navigation proof; source-only review and routed fixtures must be identified separately.

## Scope and architecture

Verification owns focused test corrections/additions when necessary to expose requirements and its own evidence artifacts. Do not repair predecessor product implementation. Route material product findings to feat_069_001 (document/readiness), feat_069_002 (Markdown), feat_069_003 (C4) through the owning Feature workflow. Record severity, impact, reproduction, candidate SHA, responsible owner and disposition. A skipped or failing required check is a gap, not a pass. Verify any later correction against its delivered revision.

Review root DESIGN.md, cascade/war_room/DESIGN.md, cascade/workspace/DESIGN.md and affected model/contract/view diffs against final source. Ensure stable single ownership, valid links, actual lifecycle/recovery coverage and no delivery-history prose. Run validate_c4_workspace and supported local render checks; inspect Code navigation and pinned source in the browser, including any new test symbol. Do not rewrite accepted snapshots or bypass revision-pinned publication.

## UI guidance and evidence

Use assigned skills/ui-design/SKILL.md, PRODUCT.md and cascade/war_room/UI-DESIGN.md for the existing Operate surface. Verify registered approved archive/engine inputs if available and apply scoped critique/audit guidance with real resolved visual context. If unavailable, retain refusal details and permitted direct source/browser fallback; no download/install is authorized and native guidance remains explicitly unverified.

Commit a concise independent report with exact revision, commands, raw-result links, screenshots, counter/timing definitions, reproduced results, limitations and finding dispositions. Distinguish predecessor evidence from newly reproduced evidence. Completion recommendation requires all material findings corrected and retested or explicitly accepted by the owning review process. Hand back once owned verification is done; do not poll for external repairs.

## Integrated candidate and evidence binding

Final acceptance must run on the exact integrated candidate containing all three predecessor deliveries after feat_069_003 completes and merges. Its PR #399 repair validation alone is not integration. Keep 85a3f8b9 as the planning reference only; preparation may proceed before final candidate availability.

Time readable plan and visible anchored #plan-comments independently from navigation start on Epic and Feature pages under declared concurrent activity; label forwarded timings separately. Record both Design commits and both C4 snapshot IDs across scripted advance, each retry and explicit refresh. Open representative native Code source on the displayed side, reload its deep link and use Level up. Correlate warm navigation with the scheduler ledger and measured process counts. Preserve the existing diagram reconciliation ownership and route material findings through the Feature workflow.

## Preliminary load-sensitivity finding to reproduce

Task 001 reported candidate `0b7ab031` sequential cold plan/comments of 668/890 ms for Epic and 620/753 ms for Feature. A separate stress run overlapping four repository builds/browser trials plus a cold renderer reached 10590/15359 ms for Feature. Independently reproduce ordinary concurrent team activity on the exact final integrated candidate; retain the stress profile separately and inspect the originating raw trials. Pin workload, resource conditions, cache state, fixture sizes and timing definitions. Do not treat sequential timings as ordinary-contention proof or the stress profile as representative without evidence. Route a reproduced material document/readiness finding to feat_069_001 through the Feature lead and record disposition.

Reported cold full-model plus selected C4 batch duration was 201–255 seconds, with zero additional warm submissions. Verify bounds and amortization against scheduler ledger and actual renderer process counts; distinguish total cold journey from individual operation deadlines. Route material C4 findings to feat_069_003 through the Feature lead. These reported observations are not independent acceptance evidence.

## Renderer operation bounds and evidence

Feature 003's dec_007, relayed by epic_069 in relay-c4-bounds-dec007-task002, clarifies that the default 180-second deadline applies to each renderer operation, not aggregate model/comparison, queue, polling or end-to-end time. On the final integrated candidate, pin effective settings and report each operation's execution time separately from queue/poll and end-to-end duration. Confirm the reported read-only defaults against that candidate: 1 active / 32 pending, 1536 MB memory, 2 CPUs, 256 PIDs and 512 MB tmpfs. Count logical admissions and actual renderer processes for cold and distinct warm selections; verify zero unselected SVG delivery and that Work/comments remain usable through scoped failure and same-pair retry. An operation exceeding its effective deadline or a renderer startup for each warm selection is material and requires owner disposition. Retain the preliminary 201–255-second aggregate cold cost explicitly; this clarification establishes neither acceptance nor a waiver of repair/publication or final integrated-candidate gates.

## Skills

- skills/ui-design/SKILL.md
- skills/design/SKILL.md
