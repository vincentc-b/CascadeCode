---
id: feat_063_001
title: Dispatch and independently verify bounded repairs for mandatory review failures
tier: feature
status: completed
parent: epic_063
children:
- task_063_001_001
- task_063_001_002
- task_063_001_003
- task_063_001_004
depends_on: []
owners:
- feature_lead
- feature_architect
skills: []
parent_rev: 187587fc05a18f97c8c5ff02c2de8ad79971576f
created: '2026-12-10'
updated: '2026-12-11'
provider: codex
flex_mode: false
models:
  feature_lead: gpt-6.2-sol
  feature_architect: gpt-6.2-astra
  swe: gpt-6.2-sol
reasoning:
  feature_lead: medium
  feature_architect: medium
  swe: medium
accepted_selection:
  schema: 1
  provider: codex
  models:
    epic_manager: gpt-6.2-astra
    epic_architect: gpt-6-sol
    feature_lead: gpt-6.2-sol
    feature_architect: gpt-6.2-astra
    swe: gpt-6.2-sol
  reasoning:
    epic_manager: medium
    epic_architect: high
    feature_lead: medium
    feature_architect: medium
    swe: medium
  flex_mode: false
  document_revision: 49e1a910d6a4b834fb39ec2d7e0e521d194c5503
  inventory_identity: sha256:8799d902ee14ff7268829cc6a84b21755260fb0d857a2a690d49ebc613b6c5ee
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:8ab6185f16d19232991f8065172bf1e073a50590045b7c7f6199f40473c5bcf4
approved_at: '2026-12-11T06:53:56.822862+00:00'
---
# Dispatch and independently verify bounded repairs for mandatory review failures

## Parent Epic

epic_063 at 187587fc05a18f97c8c5ff02c2de8ad79971576f; implements success criteria 1–6 for open review checks and honors REQ-ROOT-CHECK-001 and DEC-ROOT-CHECK-001. Feature 002 supplies the team-self-health and trunk synchronization adapter (criteria 6–9); it consumes the same contract.

## Scope

In: existing supervisor review cadence, reviewed project mandatory CI policy, precise current-generation GitHub/GitLab observation, deterministic classification, bounded diagnostics, durable owner request through existing Epic and Feature paths, independent restoration postcheck, passive War Room display and explicit deterministic recheck. Preserve existing conflict/feedback, downstream review fence, candidate publication, merge/approval, post-merge CI and integration gates. No new scheduler, ledger, provider polling, dependency, automatic merge, force push, target rewrite or broad repair authority. Team self-health and product trunk sync changes are out of scope. Second adapter verification is owned by the dependent feature.

## Data structures

Use small typed observation/request boundaries (dataclasses or TypedDict with validated serialized representation). Implementations retain existing review registry and incident/repair stores as authorities. Define a reusable check observation contract: stable check_id (open_review.delivery), work_id/scope, accountable tier/work ID, observed_at, fresh_until, next_check_at, outcome (healthy | actionable_failure | passive_wait | unavailable), reason/prerequisite, bounded evidence reference, material generation, success predicate identifier. The last observation and timestamps are not repair authority and are excluded from the failure-generation digest. Review-specific evidence includes forge + MR identity, source/target refs and exact SHAs, review generation, effective policy provenance (project declaration/config identity, forge known-empty/known-required/unknown), mandatory name + producer + exact run/attempt identity, status, head or proven candidate pair binding, sanitized diagnostic excerpt/link. Normalize malformed, ambiguous, stale or incomplete evidence to unavailable or a specific passive prerequisite. Retain the existing health states for compatibility, with additive common outcome mapping; no parallel durable registry.

Policy: add a validated optional project mandatory check name list in reviewed trunk cascade.toml under automation (mandatory_review_checks); absent means empty project declaration, not implicit mandatory optional checks. Configure this repository explicitly with ["Recovery contract"]. Effective mandatory obligations are the union of known forge requirements and project requirements, retaining source provenance; unknown forge policy cannot prove success. Preserve qualified producer identities rather than silently collapsing ambiguous name collisions. A positively established current mandatory failure is actionable independently of approval; unknown policy/identity must not authorize ambiguous repair. A confirmed mandatory red is not masked by another missing/pending check when the failing obligation itself is unambiguous. Policy identity and run identity are material; observation time and diagnostic formatting are not.

## API contracts

- Extend `cascade/tracking.py::merge_request_snapshot(root, mr, *, runner)` and existing policy/result normalization. Keep signatures/backward-compatible evidence keys; additive provenance and exact run binding, bounded transport. Verify source/target/ref/URL consistency and native retarget reconciliation before routing. For source-only or merge-result CI, prove what commit/pair the run actually tests; do not assume a result is for a new target merely by stamping its SHA. Explicit unknown for unsupported forge evidence. Preserve independent exact merged-candidate checks.
- `cascade/review_health.py::reconcile_open_review_health(root, *, owner_id=None)` stays the supervisor/check adapter entry; `automation.poll_reviews` remains the periodic host using configured cadence. Reuse persisted review evidence, generation admission and queue APIs. Failure request carries objective, exact obligation, evidence/diagnostic, owner path and allowed scope, dedup key and deterministic success predicate. Budget/admission/validation fence remains authoritative. No generic arbitrary-command/tool dispatcher. Read-only UI consumes persisted projections.
- Both owner routes reuse `resolution_actions`, `task/action_recovery`, `team_supervision.request_feature_review_repair`, and existing owned review publication paths, including Epic's existing conflict path. For failed CI on an Epic review extend the owned route without conflict-only assumptions, not a fabricated conflict. Keep one active writer and finite budget; recover missed enqueue with the original key. A failed/unavailable dispatch remains visible with a precise prerequisite.
- Extend independent current-review observation in `watchdog/incident_postcheck.py` and existing Epic resolution check path. Distinguish check restoration (fresh current green run on published original review, even with approval pending) from repair/delivery acceptance (existing candidate, merge, CI, intended target and owner claim gates). Record restoration under existing canonical evidence without claiming terminal delivery or marking a stale generation verified; independently recheck exact published pair and original mandatory obligation, including changed policy/target. Unchanged red, exhausted budget or unknown evidence remains unresolved with next prerequisite.
- War Room extends existing open-reviews projection and authenticated POST recheck, reusing scoped check path, admission and coalescing rather than a provider turn or audit run. GET/refresh makes no forge/Git/provider calls and never mutates health/incident state. Display effective policy/cadence from stored evidence or explicitly unavailable; retain review health and audit views.

## Logic flow

```mermaid
flowchart TD
  A[Existing supervisor poll or authorized recheck] --> B[Bounded policy and current review observation]
  B --> C{Identity and persistence gates}
  C -->|Unavailable| W[Persist prerequisite; no provider]
  C -->|Current| D{Classify}
  D -->|Healthy or passive wait| E[Persist projection; no new turn]
  D -->|Actionable| F[Stable obligation and material generation]
  F --> G[Claim or reuse existing finite repair action]
  G -->|Already admitted or waiting| H[Join or resume same durable request]
  G -->|New eligible action| I[Queue accountable Epic or Feature]
  I --> J[Owned tools and original review publication]
  H --> K[Independent recheck]
  J --> K
  K -->|Current check restored| L[Record restoration; retain delivery gates]
  K -->|Unchanged failure or unavailable| M[Retain evidence, backoff or escalate]
  K -->|New actionable generation| F
```

## Task breakdown

| Task | Purpose | Depends on |
|---|---|---|
| task_063_001_001 | Normalize project mandatory policy and authoritative current-run observations. | none |
| task_063_001_002 | Route bounded repair to Epic and Feature owners and independently verify restoration. | task_063_001_001 |
| task_063_001_003 | Expose passive stored review checks and authenticated deterministic recheck in War Room. | task_063_001_002 |
| task_063_001_004 | Prove integrated review journeys and reconcile source-linked architecture views. | task_063_001_003 |

## Diagram impact and design review

Reviewed the pinned root proposal, existing package/Watchdog/Epic/Feature/Task/War Room design boundaries, review poll, snapshot, dispatch and postcheck entry points, and integrated model view inventory. Root contract and epic component proposal already describe the participants and high-level route; implementation is not yet present. At planning commit 0fa75623, cascade/watchdog/DESIGN.md and cascade-watchdog-code link cascade/automation.py::poll_reviews to cascade/review_health.py::reconcile_open_review_health. Reviewed the configured cadence, restart of the in-memory timer, registry persistence failure and the existing admission gate against source. The synchronized DSL and source contract validate across 25 views. The implementation teams own further design updates. Task 004 owns final code-view reconciliation, browser navigation, pinned-source and recovery verification.

| Level / views | Owning design and starting anchors | Assigned impact |
|---|---|---|
| cascade-landscape, cascade-context, cascade-containers | Root DESIGN.md; existing supervisor, forge, operator, board | No proposed new runtime/deployment/store; final Task checks actual diff and records concrete reason or reconciles changes. |
| cascade-supervisor-components, cascade-watchdog-code | cascade/watchdog/DESIGN.md; automation.poll_reviews, review_health.reconcile_open_review_health, tracking.merge_request_snapshot, incident_postcheck.reconcile_open_review_repair | Tasks 1–2 document observation classification, bounded scheduling, durable evidence, resume/recheck. Final Task updates real symbol nodes, relationships and source contract. |
| cascade-team-components, cascade-epic-code, cascade-feature-code, cascade-teams-code, cascade-task-code | cascade/DESIGN.md, cascade/epic/DESIGN.md, cascade/feature/DESIGN.md, cascade/task/DESIGN.md; resolution_actions.admit_resolution_action, team_supervision.request_feature_review_repair, task/incident_budget.reserve_incident_operation, owned publish routes | Task 2 records both owner routes, admission/queue, budget and failure/restart flows; final Task reconciles all affected code nodes and ownership. No new team or authority. |
| cascade-war-room-components, cascade-war-room-http-code, cascade-dashboard-code | cascade/war_room/DESIGN.md; review.list_open_reviews, review_routes.handle_get_open_reviews and authenticated recheck, open_reviews_pane.js | Task 3 documents passive evidence and explicit action, final Task updates integrated source links/views. |
| cascade-board-code, cascade-workspace-code, cascade-boss-code | board/workspace/Boss designs and existing delivery gates | No proposed lifecycle/persistence-owner or trunk synchronization change; final Task checks no gate relaxation, examines any actual diff and routes gaps. Feature 002 owns changes to sync and unfinished handoff. |
| cascade-agent-code | cascade/agent/DESIGN.md; graph_turn._mandatory_repair_turn and existing provider metering | Task 002 added metered owning-team execution; Task 004 reconciles actual Agent and Task Code nodes, source contract, freshness refusal, resume, and pinned-source navigation. |
| Supplementary behavior | Watchdog, teams, War Room designs | Tasks 1–3 add focused normal/interrupted flow with evidence and owner state, source links and stable local requirement IDs referring to root IDs. Final Task traces normal and failure/resume against implementation. |

Final verification requires actual source-contract validation, pinned local renderer, native context→container→component→Code and Level up, deep-link restoration, representative pinned source opening; stale/renamed symbols and changed ownership refusal, warm artifact reuse and render bounds. Record view keys, design paths, exact source symbols, actual measured verification and unresolved gaps in work record, not design history. No implementation claims in planning; no accepted snapshot rewrite.

### Task 002 delivery review (merge de3e7a11)

Reviewed the committed package, Agent, Epic, Feature, Task and Watchdog designs (`cascade/DESIGN.md`, `cascade/agent/DESIGN.md`, `cascade/epic/DESIGN.md`, `cascade/feature/DESIGN.md`, `cascade/task/DESIGN.md`, `cascade/watchdog/DESIGN.md`) against the diff from 5dc3730f. The source-linked typed request, Epic/Feature routes, persisted allowance and independent check restoration preserve the original review and separate passing CI from delivery acceptance. Existing deployment/context/container boundaries are unchanged (existing registry, action store, role runner and provider transport; no added runtime or store). The Epic scripted journey exercises owned publication and fresh run restoration; the Feature scenario still synthesizes a delivery receipt, so neither substitutes for Task 004's full production-path proof. The actual diff also introduces Agent metering and reserved-child entry points; Task 004 now explicitly owns their Code view reconciliation and a regression for expired but digest-identical evidence at delayed provider admission. Both launch helpers currently check material digest without checking freshness expiry. Correct this only through the delegated Task, without resetting the claim or budget. The queued Task 004 revision is 9f660e03. No Epic contract change is needed.

Focused review at de3e7a11 (product tree unchanged during the check): 103 passed, 1 failed in 131.20s across `tests/test_review_health.py`, `tests/test_review_publication_safeguards.py`, `tests/test_review_recovery_journey.py`, `tests/watchdog/test_parent_lifecycle_postcheck.py`, `tests/task/test_incident_budget.py`, and `tests/task/test_swe_turn.py`. The failure `test_failed_fresh_check_does_not_mark_task_running` raises TypeError because its mock accepts no `root=` keyword; the precise call and mock are unchanged at 5dc3730f (source comparison, not a pre-merge test rerun). `git diff --check` passed. Full integrated evidence, current rendered architecture and navigation, and the expiry regression remain pending; Task 003 is active.

## Risks & upward questions

- GitHub/GitLab evidence may not prove all producer, head-pair or run identities; refuse unsafe/ambiguous dispatch and surface exact missing evidence, do not invent policy or treat an older green as current. Tests use existing scripted transport and isolated real Git.
- Existing Epic route is conflict-specific; generalize only already-authorized scoped review repair. If an Epic contract expansion or new permission is required, return to Epic for amendment.
- Existing Feature postcheck waits for merge acceptance: restoration is separately recorded without weakening that proof.
- Canonical dependency/bootstrap evidence is ready; package closure review incomplete for mixed host executables/browser/renderer sources. No setup/install or upgrade is authorized or needed.
- Preserve existing upstream repair fences and the dependent self-health feature's ability to consume common outcome/request interfaces.

## Decision log

- `dec_001` · 2026-12-11 · Feature Lead · **Data structures**
  Chose Represent project and forge mandatory policy separately, union known obligations, and bind classification to exact review/pair and producer/run identity. Use the existing automation cadence and persisted registry; map existing health states into the four common outcomes..
  Rationale: An empty protection policy cannot suppress the project's mandatory checks; ambiguous or stale evidence cannot authorize dispatch or health. This avoids another scheduler or ledger and leaves the self-health adapter a small reusable contract.
  Honors: epic_063 criteria 1–2, REQ-ROOT-CHECK-001 and DEC-ROOT-CHECK-001.

- `dec_002` · 2026-12-11 · Feature Lead · **API contracts**
  Chose Use existing Epic/Feature admission and queue, durable repair budgets and publication, recording check restoration separately from final delivery acceptance..
  Rationale: A fresh green run can establish that the reported check was repaired while approval is still pending; it cannot prove merge, integration, approval or closeout. Unchanged polls and restarts reuse the same generation.
  Honors: epic_063 criteria 3–6 and DEC-ROOT-CHECK-001.

- `dec_003` · 2026-12-11 · Feature Architect · **Diagram impact and design review**
  Chose Expose the existing periodic poll entry point and its reconciliation call in cascade-watchdog-code..
  Rationale: The cadence gate is part of the repair entry path and has different restart behavior from the persistent review registry. Linking both functions makes that boundary inspectable.
  Honors: REQ-ROOT-CHECK-001 and DEC-ROOT-CHECK-001.

- `dec_004` · 2026-12-11 · Feature Lead · **Diagram impact and design review**
  Chose Keep the delayed-admission freshness correction and the actual Agent Code boundary in the existing final integration Task (004); do not add a parallel fixer or expand repair authority..
  Rationale: Task 002's changed execution helpers check the same material digest but do not check observation expiry at delayed owner/reserved-child launch. Task 004 already owns the production-path test and concrete acceptance-gap fixes; its revised criteria cover freshness, replay and metering and reconcile cascade-agent-code with Task/Watchdog/team Code views.
  Honors: epic_063 criteria 1–6, REQ-ROOT-CHECK-001 and DEC-ROOT-CHECK-001..

## Closeout

Completed child work: `task_063_001_001` (Normalize project mandatory review policy and authoritative current-run observations), `task_063_001_002` (Route bounded mandatory-check repair to Epic and Feature owners and independently verify restoration), `task_063_001_003` (Expose stored periodic review checks and authenticated deterministic recheck in War Room), `task_063_001_004` (Prove integrated review-check repair journeys and reconcile source-linked architecture views).
