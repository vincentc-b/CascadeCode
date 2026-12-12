---
id: epic_063
title: Dispatch accountable agents on failed periodic system checks
tier: epic
status: completed
parent: null
children:
- feat_063_001
- feat_063_002
depends_on: []
owners:
- epic_manager
- epic_architect
skills: []
parent_rev: null
created: '2026-12-09'
updated: '2026-12-11'
provider: codex
flex_mode: false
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
model_preferences:
  epic_manager:
    size: large
    reasoning: high
  epic_architect:
    size: large
    reasoning: high
  feature_lead:
    size: medium
    reasoning: medium
  feature_architect:
    size: large
    reasoning: high
  swe:
    size: medium
    reasoning: medium
flex_preference: false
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
plan_approved_at: '2026-12-11T06:53:59.389817+00:00'
---
# Dispatch accountable agents on failed periodic system checks

## Intent
Make Cascade's maintenance and delivery supervision broadly applicable without spending model tokens on routine monitoring. The architectural pattern is: periodic deterministic system check → typed actionable failure → durable, scoped dispatch to the accountable agent/team with an explicit ask and useful error evidence → independent deterministic recheck. Healthy checks, passive waits and repeated unchanged observations do not start provider turns. Agents diagnose and fix real failures using their existing owned tools and permissions rather than requiring a special-purpose coded repair for every failure. Start with open Epic/Feature MR mergeability and CI health: PRs #320 and #321 had a failed Recovery contract check, but the forge reported an authoritative empty required-check policy on unprotected Epic integration branches; Cascade classified the review as approval_only_wait and did not wake the team. PR #321 also inherited the same stale test fixture after PR #320's correction had landed on its target. Epic 062 is already in review; preserve its existing conflict repair contract and make this a follow-up, not a rewrite of its scope.

Extend this same pattern to team self-health across the delivery lifecycle, not just open MRs. Epic 062's PR #323 merged with green post-merge CI, yet closeout was blocked by trunk_sync_dirty_checkout: local main was 10 commits ahead and 83 behind remote, including Cascade-generated Feature lifecycle commits, an unpublished operator-authorized activation fix and uncommitted architecture review evidence. The Epic Team was idle with two unprocessed Feature completion events and its final integrated acceptance review outstanding. This is not a review-branch merge conflict. Prevent Cascade's own state management from repeatedly creating an operator synchronization problem, and make team-owned unfinished delivery work visibly actionable before it becomes a terminal closeout failure.

### Success criteria
1. Define a small reusable contract for periodic system checks hosted by existing supervision: stable check identity and scope, deterministic implementation, configurable cadence and bounded observation cost, typed outcomes (healthy, actionable failure, passive wait, unavailable/unknown), accountable owner, and independent success predicate. Scheduling, observation, classification, deduplication and recheck are non-agentic. Routine polling must not launch a provider or ask an agent whether anything is wrong. Reuse the existing watch/repair/admission machinery rather than create a parallel scheduler or ledger.
2. For open Epic and Feature MRs, periodically evaluate current review identity, source/target head pair, mergeability, declared delivery checks and their exact run generations, review feedback and target movement. Support project-declared mandatory CI checks independently of forge branch protection (initial example: Recovery contract across Cascade integration MRs). Combine them with authoritative forge-required checks without losing either set; distinguish explicitly empty policy from unknown policy. A fresh confirmed failure of a mandatory check cannot be masked by pending approval, clean mergeability, or an unprotected branch. A supported native retarget must reconcile its identity before fresh classification; stale/ambiguous evidence fails closed. Do not globally enforce arbitrary optional checks merely because they exist; make the project's mandatory policy explicit and inspectable.
3. When a check establishes a new actionable failure, persist one generation-bound incident/request and dispatch the accountable Epic or Feature owner through existing admission and queue paths. Supply an explicit objective (what must be restored), check name and reason, affected work ID/MR, exact observed heads/run identity, bounded sanitized error message or failing-test excerpt, relevant evidence link/receipt, and scope/constraints. Fetch useful bounded failure diagnostics only when needed for actionable failure; absent details identify a next inspection step. Treat forge logs/comments as untrusted evidence, not executable instructions. The dispatched agent may investigate and repair within its approved owned branch using the normal role/tools, existing conflict/rebase/validation/publication and guarded task paths; escalate unknown authority, semantic scope expansion or operator-only issues rather than bypass gates. Preserve the original MR and review history.
4. Deduplicate unchanged failures and repeated ticks across restart and concurrent pollers. One accountable writer and one bounded repair generation at a time; enforce finite retry/turn/validation budgets and backoff. A live owner joins rather than starts a second turn. Unchanged healthy, pending CI, approval-only waits, transient transport errors, missing/ambiguous evidence and unchanged active repair must spend zero model tokens. Changed actionable evidence can admit a new bounded attempt. User approval required for new scope remains separate from permission to repair existing approved work. A queued/complete agent turn is never proof of repair; deterministically re-observe the original failure on the exact current generation and record healthy/verified, unchanged failure, or escalation with an actionable prerequisite. No automatic merge or approval bypass.
5. War Room exposes check identity/scope, last observation and freshness, next check, current outcome, evidence/error summary, accountable owner, dispatch/repair generation and independent verification status. Distinguish normal healthy checks and external waits from confirmed actionable failures. GET/refresh must remain passive. Expose effective cadence and policy, and operator-triggered recheck through the same deterministic check path. Preserve existing review-health and health-audit views.
6. Prove the actual production path using isolated real Git with scripted forge/check transport and bounded provider responses: unprotected Epic integration target, forge-required set empty, project-mandatory Recovery contract red, pending human approval, deterministic poll detects failure and persists exact evidence, one owner receives explicit ask/error, fixes and publishes original branch, new exact run green and independent check verifies restoration. Cover both Epic and Feature ownership, native stacked-retarget and changed upstream target, a dependent MR inheriting a previously corrected failure, stale old-head green/red, optional failed checks, mandatory missing/pending, unknown forge policy, duplicate/concurrent ticks and restart between observation/admission/delivery, failed repair and budget exhaustion, and zero model calls on healthy/unchanged passive checks. Test another representative existing deterministic maintenance check through the same check/dispatch contract to demonstrate reuse without inventing a second repair architecture. Update owning DESIGN.md and affected C4 views; verify architecture and regression contracts.
7. Add team self-health checks to the common deterministic check contract for active and closing Epic/Feature owners. Detect clean versus dirty owned checkouts, source/target synchronization and delivery reconciliation, unconsumed durable queue events or incomplete owner handoffs, unverified merged reviews, and missing final acceptance/architecture evidence. Coordinate with Epic 058's planned lifecycle-liveness sweep and reuse its authority where available; do not wake live owners or teams legitimately awaiting human approval, dependency, provider or external checks. An actionable team-owned failure must dispatch the accountable owner with the exact outstanding obligation, observed evidence, error and allowed repair scope; verify independently that the obligation is satisfied. Teams must not have to spend model turns polling or rely on a human to notice their own stuck state.
8. Add an early deterministic product-trunk synchronization preflight, including before opening/finalizing an Epic implementation review and after accepted remote merge: observe local and remote heads/ancestry, tracked/staged/untracked changes, known Cascade-generated lifecycle/architecture artifacts, exact owner/provenance and current remote acceptance. Classify system-owned state drift separately from genuine operator work, mixed/unknown ownership, a wrong branch, or a real merge conflict. Investigate why normal Cascade operations create unpublished lifecycle commits and mutable architecture evidence in the operator checkout; correct persistence/workspace ownership so normal system-only activity cannot strand closeout. Prefer existing owned worktrees and durable authorities, with deterministic safe reconciliation where proven; the owning team receives a scoped ask for repair of its own artifacts/branches, not authority to rewrite operator main. If verified remote delivery and local operator synchronization are decoupled, expose both distinctly and preserve all accepted history, CI, board and deployment proof requirements. Genuine operator-only divergence must be surfaced early with exact heads, changed paths, ownership and a preservation/reconciliation prerequisite; never automatically discard, stash, rewrite, publish or resolve user work without explicit operator authorization.
9. Reproduce Epic 062's post-merge failure in isolated real Git: successful remote merge and green checks, completed Features, local-only Cascade lifecycle/evidence changes, unpublished operator fix, dirty architecture registry and an unfinished owner acceptance handoff. Prove the deterministic checks detect the conditions before closeout, distinguish system-owned from operator-owned or mixed changes, route only actionable team-owned work, preserve every commit and file, and complete normal verified closure for the system-only case without operator shell intervention. In the mixed/unknown case preserve all work and return one actionable operator prerequisite, then prove normal closure after explicit safe reconciliation. Cover clean but diverged local main, remote movement, true conflicts, concurrent operator edits, restart and unchanged ticks; no automatic target rewrite, unrelated pushes, approval bypass, duplicate paid turns or false terminal closure. Record the final outcome and ownership in War Room. Use this as the second representative check family in criterion 6, not a new scheduler.

**Acceptance clarification for criteria 8–9 (provenance and legacy drift).** The positive system-only journey must run the real corrected lifecycle and architecture writers in an isolated Git repository while an Epic review is pending, demonstrate their exact operation/input and owning destinations (including persistence and restart), then prove that accepted remote merge, landed CI, physical board, architecture and exact local fast-forward/equal-head gates allow verified closure without operator shell actions. Normal automated operations must not create unpublished commits or dirty bytes in operator trunk. A local-only commit or dirty byte is system-owned only when an existing authoritative producing-operation receipt binds that exact commit/tree or file digest to its authorized destination; a read or migration receipt is not proof of the producer. No new mechanism is required to create or recognize synthetic system-owned trunk drift when corrected automated writers no longer produce it. Separately reproduce the historical failure shape with actual local-only lifecycle/evidence changes, unpublished operator fix, dirty architecture registry, accepted remote merge and unfinished handoff; where the historical producing receipts are unavailable, classify the local changes as unknown/mixed (not as proved system-only or operator-authored), show their exact heads/paths and the evidence limitation, preserve all commits/index/files, and require explicit safe reconciliation before independently verified closure. If genuine exact producing provenance is available, the existing safe owner reconciliation requirement continues to apply; do not infer it retroactively or grant new operator-checkout mutation/publication authority. All other criteria, including independent team-owner dispatch/postcheck, explicit operator reconciliation, real-Git races/conflicts/restart, War Room visibility and integrated C4/source verification, remain unchanged.
## Macro-architecture

The existing supervisor owns cadence, observation and recheck. Each adapter identifies its check, work scope, accountable owner, evidence generation, freshness, next eligible observation and success predicate. Persist the latest bounded observation via existing authorities. Separate the observation timestamp from the material failure identity so repeated ticks cannot replenish a budget. Bound work per pass and per evidence fetch. Unknown authority or stale evidence yields a named prerequisite; a passive wait records its reason and next check.

For reviews, extend `cascade/automation.py::poll_reviews` → `cascade/review_health.py::reconcile_open_review_health` → `cascade/tracking.py::merge_request_snapshot`. Read project mandatory names from reviewed project configuration, include Recovery contract for this repository, and evaluate their union with known forge requirements. Preserve policy provenance and distinguish unknown from known-empty. Reconcile native retargets before classification. Compare the MR, both heads, check producer and current run/attempt. A fresh mandatory red with proven identity takes precedence over approval wait. Missing runs or unknown policy cannot prove success. Fetch bounded, sanitized diagnostics on a new failure only.

Persist the failure and claim the existing repair generation before queue delivery. Resume an interrupted enqueue using the same idempotency key; join an active owner. The ask names the objective, allowed worktree, failing obligation and exact evidence. Carry existing admission, finite budgets and backoff through validation/publication. The postcheck rereads the original MR and fresh check generations or the outstanding team obligation. Retain failure, verification or escalation independently of agent completion.

For team health, inspect canonical queue cursors, owner/admission state, review acceptance and architecture receipts. Consult the existing liveness authority when present. Before publication/finalization and after remote acceptance, capture branch, local/remote heads, ancestry, index, worktree and untracked changes. Tie system provenance to a producing operation and owned destination. Trace lifecycle and architecture writers and move misplaced system writes to their designated authority. Revalidate observations before any permitted reconciliation. Unknown provenance, mixed work or concurrent edits require one preservation prerequisite with exact heads and paths. Preserve the existing closure gate until independently verified local synchronization and delivery evidence satisfy it.

### Diagram impact and verification ownership

The planning proposal updates three existing relationships in `cascade-supervisor-components` and `cascade-team-components`. Watchdog routes confirmed failures to the accountable team and independently verifies the original review for the repair generation. Boss requires remote integration and local trunk synchronization before retirement. The existing participants, storage and runtime boundaries cover these responsibilities. The source contract validated all 25 views and the pinned Structurizr static export succeeded. The feature teams own the integrated Code views and execution evidence below.

| Views | Design and source anchors | Required verification |
|---|---|---|
| `cascade-landscape`, `cascade-context`, `cascade-containers` | Root DESIGN.md. Existing operator, forge, local supervisor, teams and board cover both flows. | Both features check these boundaries against the final diff. Document any change in responsibility or storage destination. |
| `cascade-supervisor-components`, `cascade-watchdog-code`, `cascade-team-components`, `cascade-epic-code`, `cascade-feature-code` | cascade/watchdog/DESIGN.md, cascade/epic/DESIGN.md and cascade/feature/DESIGN.md. Start at the review poll above and cascade/watchdog/incident_postcheck.py::reconcile_open_review_repair. | First feature models observation, admission, dispatch and recheck. Second adds handoff and restart transitions in the same views. Trace both owner routes and failure recovery. |
| `cascade-board-code`, `cascade-workspace-code` | cascade/board/DESIGN.md and cascade/workspace/DESIGN.md. Trace lifecycle persistence and cascade/workspace/architecture_review.py::ArchitectureReviewStore to actual callers, alongside cascade/tracking.py::fast_forward_trunk. | Second feature identifies each writer, documents authoritative destinations, persistence and recovery, and proves preservation with real Git. |
| `cascade-teams-code`, `cascade-task-code` | cascade/DESIGN.md and cascade/task/DESIGN.md. Trace cascade/team_supervision.py::request_feature_review_repair and cascade/task/incident_budget.py::reserve_incident_operation. | First feature verifies the existing owner handoff, bounded operation admission and restart path; second verifies reuse for team obligations. Keep Team and Task code nodes under their existing components. |
| `cascade-boss-code` | cascade/boss/DESIGN.md. Trace cascade/boss/epic_complete.py::epic_ready_to_close and its synchronization and final-acceptance callers. | Second feature verifies remote acceptance, child handoff, local synchronization and independent closeout proof without weakening the existing gate. |
| `cascade-war-room-components`, `cascade-war-room-http-code`, `cascade-dashboard-code` | cascade/war_room/DESIGN.md. Trace stored observation to passive HTTP projection, dashboard and explicit operator recheck. | First feature owns common display and operator action. Second adds team obligations, verified remote delivery and local sync status. Count poll, dispatch and provider calls on GET/refresh. |

Each Feature Lead must put its rows into implementation Task acceptance, including source-linked symbols, matching DSL and source contract, owning design IDs and normal/failure sequence diagrams. For the second feature, include the accepted-remote-merge and mixed-ownership refusal flows through Boss and Workspace, with restart behavior and the original closeout gate checked on both sides. Verify context → container → component → Code, Level up, deep-link restoration and pinned source, including stale symbols and changed ownership. Record local render, warm artifact reuse and render bounds. Capture actual results and any gaps in closeout. The root [periodic delivery check contract](../../../DESIGN.md#periodic-delivery-checks) owns REQ-ROOT-CHECK-001, DEC-ROOT-CHECK-001 and REQ-ROOT-CHECK-002. The first feature must verify mandatory review policy and generation-bound owner dispatch against the first two IDs. The second must verify that same dispatch decision for unfinished handoffs and the synchronization requirement for both system-only and mixed checkouts. Link local design changes back to these IDs. Planning review compared the root proposal with cascade/DESIGN.md and the Watchdog, Workspace and Boss designs and checked the linked evidence locations. The proposal uses the existing supervisor, team and Git boundaries. Concrete adapter symbols, recovery flows and runtime evidence remain due from the feature teams under the inventory above.

## Cross-module constraints
Build on Epics 035, 051 and 062, the existing Watchdog/automation review polling, review_health.py, tracking.py, repair/admission/queue/incident-budget/postcheck contracts and War Room projections. Coordinate with Epic 058 (unfinished lifecycle liveness) and Epic 050 (optional configurable project agents): system checks are deterministic supervisor work, not scheduled free-form agent conversations. Keep the existing optional expensive health audit separate from lightweight checks. Make the first implementation narrow and reuse existing check adapters; demonstrate the common failure-to-owner dispatch contract before adding new check families. No new independent scheduling or persistence authority, no automatic Git target rewrite/merge, no CI or human approval bypass, no arbitrary log-driven command execution, no unrestricted agent permissions or paid-turn retry storms. Preserve operator-local work and distinguish it from owned review branches. Filing this brief authorizes planning review only.
Team self-health must reuse the same check/admission/dispatch/postcheck contract, with Epic 058 as the lifecycle-liveness coordination point. Preserve the distinction between owned integration branches and personal operator checkout: known system-generated evidence should be persisted in its designated durable authority rather than silently dirtying main; mixed or uncertain provenance is never inferred to be system-owned. Any change to the verified closeout/trunk synchronization contract must be explicitly designed, reviewed and tested, not bypassed. Preserve all previously approved MR checks and acceptance criteria.

## Core dependencies

Manifest revision 1 targets local verification in the owned checkout. Runtime and test tooling are already installed. Cascade reports ready with zero dependency blockers. Its Python package-closure review is incomplete because the manifest also identifies host executables, a browser and the pinned renderer image. Preserve this evidence gap. No install is requested. Real forge and provider services are represented by scripted transports for acceptance. Use the existing conflict repair contract. Epic 058 is in backlog: reconcile overlapping lifecycle detection and reuse any landed owner before delivery; this plan does not require that epic to ship first.

## Feature breakdown

1. feat_063_001 delivers the common contract through review health, both owner routes, independent verification and War Room (criteria 1–6). Prove the red Recovery contract on an unprotected target with pending approval through repair, original-branch publication and a fresh green run. Exercise the full identity, policy, restart, concurrency and budget matrix from criterion 6.
2. feat_063_002 depends on feat_063_001 and supplies the second adapter and the closeout proof (criteria 6–9). Reproduce mixed ownership and a pending team handoff, prove zero lost commits/files, close the system-only case without operator intervention, and demonstrate mixed-case closure after explicit reconciliation.

## Epic integration review

Both child Features are marked complete. Their merges are present on the Epic branch at `b0e4403b` and `a31b7062`. Root design correction `9499c16a` reconciles §9.4 and the read-location table with `activate_epic_on_worktree`, `resolve_doc_worktree`, and the Board, Workspace, Epic and Watchdog designs. Automated colocated activation retains the operator brief, manual activation from a trunk brief writes a pointer, and split planning writes belong to tracking.

The correction changes only the operator-facing description. The landscape and context retain the same operator and systems. The containers and components retain their existing runtime and storage responsibilities. Board and Workspace Code views already identify the integrated activation and read owners. The [final writer and navigation evidence](../../task_artifacts/task_063_002_007_closeout.md) records pinned-source browser traversal, Level up, deep-link restoration and warm artifact reuse on the tested model.

At Epic revision `9499c16a`, 33 checks passed across `tests/watchdog/test_activation_selection_transaction.py`, `tests/lifecycle/test_operator_trunk_closure_journey.py`, `tests/watchdog/test_team_delivery_receipt_journey.py` and `tests/workspace/test_c4_source.py`. Another 17 passed across the failed-check generation reuse scenario in `tests/test_review_health.py` and `tests/watchdog/test_parent_lifecycle_postcheck.py`. These cover real-Git clean and mixed checkout journeys, restart, and independent recheck. Exact Epic review acceptance, landed CI and local trunk synchronization remain live closeout gates.

## Open questions

The first feature must establish authoritative check/run identity for each supported forge before enabling dispatch. Where evidence is insufficient, expose the missing prerequisite. The second must trace actual lifecycle/evidence writers before selecting their corrected destinations. Any proposed relaxation of closeout proof or expansion of operator authority requires separate review.

## Decision log

- 2026-12-09 · Human · Brief approved through merge request review.

- `dec_001` · 2026-12-10 · Epic Manager · **Feature sequencing and closure authority**
  Chose Deliver the review-health contract first, then apply it to team self-health. Retain existing remote acceptance and local synchronization requirements for closure.
  Rationale: A second real adapter tests reuse. Repairing persistence at its source permits system-only closure while preserving mixed operator work and its explicit reconciliation prerequisite.
  Honors: Criteria 1–9, existing conflict repair, operator ownership and approval boundaries.

- `dec_002` · 2026-12-11 · Epic Manager · **Macro-architecture**
  Chose Give the shared periodic delivery check requirements and owner-dispatch decision one home in root DESIGN.md. In reply to: cmt_001..
  Rationale: Project policy can require repair on an unprotected branch, and a successful remote merge can leave a local synchronization obligation. Both cross subsystem boundaries and must be reviewable before implementation.
  Honors: REQ-ROOT-CHECK-001, DEC-ROOT-CHECK-001 and REQ-ROOT-CHECK-002. Feature teams own local implementation contracts and verification..

- `dec_003` · 2026-12-11 · Epic Architect · **Diagram impact and verification ownership**
  Chose Show owner dispatch, independent review verification and the two closeout proofs in the epic component proposal. In reply to: cmt_003..
  Rationale: These relationships can be reviewed before implementation using existing components. Code views need source symbols at the revision that implements each feature.
  Honors: REQ-ROOT-CHECK-001, DEC-ROOT-CHECK-001 and REQ-ROOT-CHECK-002.

- `dec_004` · 2026-12-11 · Epic Manager · **Intent**
  Chose Accept amd_002. Verify normal closure using the actual automated writers. Classify historical changes as system-owned only when the producing operation binds the exact content to its authorized destination..
  Rationale: A matching path or migration record cannot establish who wrote local changes. The historical mixed-work case must preserve commits, index and files until explicit reconciliation, followed by independent verification.
  Honors: Epic criteria 8–9 and REQ-ROOT-CHECK-002..
## Amendment log

_(none)_

- `amd_002` · 2026-12-11 · **accepted** · feat_063_002 · **Intent**
  Corrected writers must demonstrate clean operator trunk and verified closure through real Git operations and restart. Historical drift without an exact producing receipt stays unknown or mixed and requires preservation and explicit reconciliation. Proven ownership retains scoped repair and independent recheck. This clarifies the evidence for criteria 8–9 and preserves all delivery gates.
