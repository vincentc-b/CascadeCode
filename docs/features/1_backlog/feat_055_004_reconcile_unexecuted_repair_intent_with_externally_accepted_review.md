---
id: feat_055_004
title: Reconcile unexecuted repair intent with externally accepted review
tier: feature
status: backlog
parent: epic_055
children: []
depends_on:
- feat_055_001
- feat_055_002
- feat_055_003
owners:
- feature_lead
- feature_architect
skills: []
parent_rev: null
created: '2026-11-29'
updated: '2026-11-29'
provider: codex
flex_mode: false
models:
  feature_lead: gpt-6-sol
  feature_architect: gpt-6-sol
  swe: gpt-5.6-sol
reasoning:
  feature_lead: high
  feature_architect: high
  swe: medium
---
# Reconcile unexecuted repair intent with externally accepted review

## Parent Epic

epic_055

## Scope

# Reconcile unexecuted repair intent with externally accepted review

## Intent and scope

In reply to: cmt_001 on feat_055_003; delivered handoff crh_eaacf044f804209a1d41. Implement the smallest guarded lifecycle path that preserves an unadmitted repair request as superseded/unexecuted and independently reconciles the ORIGINAL externally merged review. It must unblock closure only when all acceptance gates actually pass. Original Feature/Task history, immutable repair generation and pins remain intact. Do not reopen accepted work, create a replacement PR for #291, edit ledgers by hand, infer execution from merge, or waive CI, architecture, approval or package acceptance. This corrective implementation receives its own ordinary review.

## Observed evidence and unresolved prerequisites

Fresh inspection: PR #291 merged as ce11e7c514bce8de318dd1c44d3a8ee28e85d26e from source 41c57759e295f9dbc18efe6d3c9df04caca3525f. Git identifies first parent 8b452657e0a3ec9265401223424c00032a8fc753 and tree 2bcdf271527f58f8f478afaff74d9b6c17d42f1b. API base cf270e4804f20e14e0a9129971dc941cf3fd51bd is not the actual first parent. Recovery contract run 46311707690 succeeded on source only; exact merge check-runs are empty. Action feature_repair:feat_055_003:c24a68e14c39f66ead250fe8 remains generation 1 waiting/stale_target_head, unadmitted/unexecuted/unverified, with absent authority/introduction evidence. Review registry generation 0 retains old evidence. Architecture unit architecture-review-73a0db2a3d956b51184bb2e74c317ca86414ab9a854e94162e38f20be1ba6f4c is staged, plan ec2a6b576ae7bb7246dfa7b08258c3785eb3ff3c, design 25ab34988b9d01a0ffffc6172b728070a0c8d5b3, with no accepted promotion or reconciliation receipt. These observations are planning evidence, not reusable mutation authority.

## Required interfaces and invariants

1. Feature lifecycle owns a supported explicit reconciliation operation, reached through the direct-parent/human-authorized adapter. Resolve canonical product/tracking roots and original Feature owner. Read external review evidence outside the lifecycle critical section; under the existing lifecycle/action and registry fences recheck owner, request/content digest, generation, original source/target pins and current review identity. Establish absent authority event, introduction commit/blob, reserved repair child, claim, incident budget, lease, queued execution authority and execution result. Missing or conflicting absence evidence refuses. Acknowledgement or an attempts counter alone is not execution. Refuse authority-bearing/admitted/executed requests and newer competing generations.
2. Persist a distinct terminal unexecuted disposition in the existing action store, with bounded evidence references and an explicit reason. Retain original action ID, generation, request/owner/pins and audit history. Never set admitted/executed/verified or relabel generation 0 as generation 1. Current-repair selection, delivery views and closeout must distinguish this historical intent from a verified executed repair. A disposition alone cannot establish review acceptance.
3. Reconcile the original review URL, forge and route against fresh source, accepted merge, actual first parent/tree and intended target reachability. Preserve prior observations and bind the reconciliation to an exact evidence digest. Require current policy and checks on the accepted merge under existing policy, retaining source Recovery CI separately; empty checks are not a green post-merge result. Reconcile a diverged owned Epic checkout only through the guarded exact-candidate/history workflow, preserving both histories. Stale owner/target/source/tree, foreign review, unknown policy, red/missing CI or physical-history refusal returns a typed next action without partial acceptance.
4. Restore approval provenance only from inspectable authentic historical events and exact approved revision; never invent approval timestamps or inherit old approval for new corrective code. Reconcile the staged architecture tuple through the existing revision-pinned publication/acceptance/promotion flow. Missing tuple, wrong revision, changed model/contract or stale acceptance remains pending; do not mutate accepted snapshots.
5. Watchdog independently postchecks disposition plus actual original-review acceptance and architecture evidence. Boss Feature/Epic completion and Workspace retirement consume that fresh result, including completed fast paths, instead of interpreting absence of a live repair as success. Preserve descendant docs, claims, queue cursors, incident reservations and review identity. Use existing ledgers and durable replay; no second scheduler or receipt store. After crash between disposition, registry reconciliation, architecture promotion and postcheck, resume only missing steps under current fences. Repeated identical requests coalesce; changed evidence forces fresh proof.

## Work slices and verification

Feature Lead owns detailed Tasks in this order:
- Implement the owner-fenced unexecuted disposition and supported parent adapter, bounded schema/projection and idempotent persistence; update Feature and affected Epic/package ownership designs and Code views.
- Implement original-review/approval/architecture reconciliation and independent Watchdog/Boss/Workspace gates, including exact lifecycle synchronization where needed. Keep actual acceptance and superseded intent separate throughout public projections.
- Prove normal external-merge reconciliation and crash/restart at every persisted boundary through the supported interface in isolated Git repositories, both colocated and split roots. Cover duplicate and concurrent calls; changed owner/pins/merge tree; newer generation; authority/event/child/claim/budget/lease present; stale or missing CI/policy; wrong architecture tuple; absent approval; dirty/divergent target; terminal-history loss; and failed promotion/postcheck. Assert refusal preserves inputs and replay does not emit authority, execute a repair, duplicate events or rewrite old evidence. Extend tests/feature/test_repair.py, tests/watchdog/test_parent_lifecycle_postcheck.py and relevant Boss/review/Workspace integration suites economically. Do not duplicate full integration coverage with mock-only unit tests. Record exact revisions, commands, finite timeouts and results.
- Perform the supported operational reconciliation only after the reviewed corrective capability is available through authorized runtime ownership; independently verify the original action disposition, original accepted review, architecture promotion, delivery/closeout and descendant retention. Source CI or local tests do not substitute for accepted-merge CI. Report an exact prerequisite if the current runtime or approval cannot admit it.

## Design and diagram-impact inventory

Architecture owner: Feature Architect; implementation owners: corresponding Task SWE. Review root DESIGN.md and cascade/DESIGN.md plus affected child designs against actual code before plan sign-off and completion. Existing requirements include REQ-FEATURE-REPAIR-002, REQ-WATCHDOG-REPAIR-POSTCHECK-001, REQ-BOSS-CLOSEOUT-001 and Workspace ownership/history/retirement contracts; link them rather than duplicating ownership.

| Level / views | Owning design and source anchors | Required change and proof |
|---|---|---|
| Context: cascade-landscape, cascade-context | Root/package designs; operator and forge boundaries | Confirm same actors and authority; concrete unchanged reason if no boundary changes. |
| Containers: cascade-containers | Package/workspace designs; existing supervisor and action/review stores | Show same persistence and runtime ownership; no new service or isolation claim. |
| Components: cascade-supervisor-components, cascade-team-components | Feature/Epic/Watchdog/Boss/workspace designs | Reconcile parent admission, Feature disposition, review acceptance, architecture publication, independent verification and retirement relationships. |
| Code: cascade-feature-code, cascade-epic-code | feature/repair.py inspect/admit/current-generation functions; team_supervision.request_feature_review_repair; epic/change_dispositions.py | Add actual disposition/reconciliation entry points and callers once implemented; retain original request identity. |
| Code: cascade-watchdog-code, cascade-boss-code | watchdog/incident_postcheck.reconcile_open_review_repair; boss/rollup.current_feature_obligation and try_complete_feature | Show separate unexecuted disposition and accepted-review verification gates, failure and restart wiring. |
| Code: cascade-workspace-code, cascade-diagram-review-code | workspace/integration_worktree retirement/owner functions; branch_synchronization.merge_exact_lifecycle_candidate; existing architecture publication owner | Reconcile exact target/history proof and pinned promotion with real implementation symbols; no accepted snapshot rewrite. |
| Behavior | Feature, Watchdog, Boss and Workspace designs; review.py record_feature_review_evidence / delivery projection | Sequence normal disposition to acceptance/postcheck and interruption at each durable step; explain state owner, restart and typed refusal. |

Synchronize model.dsl, views.dsl and workspace.contract.json under architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5. Native Code views require correct cascade.codeComponent, cascade.parent/sourcePath/sourceSymbol and source declaration kind. Validate source contract, pinned bounded render, actual context → container → component → Code navigation, Level up, deep-link restoration and representative pinned source. Test stale/renamed/deleted symbols and owner changes; measure warm artifact reuse without new per-view startup or weakened bounds. Current designs must describe implemented behavior without delivery history. A proposal-only plan need not pretend these interfaces already exist. Final closeout must enumerate actual changed views/designs, verification and remaining gaps.

## Package acceptance remains in scope

The human explicitly retains successful externally prepared package activation. The earlier deferral proposal is not accepted or pursued. Epic Manager owns obtaining the responsible external installation actor and exact prepared environment/root, interpreter/entry, artifact/digest, installed-byte/import closure and dependency inventory, accepted reviewed/integrated bindings, protected current signed package receipt/trust-key references, and permitted activation/recovery targets. Existing dependency verification authorizes no installation, copying, extraction or credential issuance. Package acceptance must run public prepare/activate/resume using real processes in an isolated workspace/listener with bounded cleanup and fresh independent launcher/worker proof for the same transition/exec generation. Synthetic fixtures and RECORD/version metadata do not pass this row. Carry the open prerequisite into Task and Epic closeout; a repaired lifecycle record must not close the Epic while package success remains unverified.

## Approval and closeout

This is proposed corrective work. Exact-plan Epic Manager and Epic Architect sign-offs plus the separate supported human corrective-feature approval are required before execution. Preserve cmt_001 open for human resolution. Do not claim Epic completion until this corrective work and every original acceptance gate, including package success, pass.

### Corrective-work authorization

- Epic impact decision: `eid_1a2c6e4cc2c0d0fe7f79`
- Originating thread: `cmt_001` on `feat_055_003`
- Held/affected work: `feat_055_003`
- Accepted-work dependencies: `feat_055_001`, `feat_055_002`, `feat_055_003`
- Approval: this plan requires revision-bound Epic Manager and Epic Architect sign-offs plus a new human feature approval; prior Epic approval does not apply.

## Data structures

TBD.

## API contracts

TBD.

## Logic flow

```mermaid
flowchart TD
  A[Start] --> B[End]
```

## Task breakdown

_(empty — Feature Team mints tasks after dispatch)_

## Risks & upward questions

None.

## Decision log

None yet.
