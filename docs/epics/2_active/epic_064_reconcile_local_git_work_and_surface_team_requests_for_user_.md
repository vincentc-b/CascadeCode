---
id: epic_064
title: Team recovery and operator decisions
tier: epic
status: blocked
parent: null
children:
- feat_064_001
- feat_064_002
- feat_064_003
depends_on: []
owners:
- epic_manager
- epic_architect
skills: []
parent_rev: null
created: '2026-12-11'
updated: '2026-12-13'
provider: codex
flex_mode: false
models:
  epic_manager: gpt-6.2-astra
  epic_architect: gpt-6-sol
  feature_lead: gpt-6.2-sol
  feature_architect: gpt-5.6-sol
  swe: gpt-6.2-sol
reasoning:
  epic_manager: medium
  epic_architect: high
  feature_lead: medium
  feature_architect: high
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
flex_preference: true
accepted_selection:
  schema: 1
  provider: codex
  models:
    epic_manager: gpt-6.2-astra
    epic_architect: gpt-6-sol
    feature_lead: gpt-6.2-sol
    feature_architect: gpt-5.6-sol
    swe: gpt-6.2-sol
  reasoning:
    epic_manager: medium
    epic_architect: high
    feature_lead: medium
    feature_architect: high
    swe: medium
  flex_mode: false
  document_revision: 74e7c383f27158146e749f2a83a9468c6eb05f7c
  inventory_identity: sha256:8799d902ee14ff7268829cc6a84b21755260fb0d857a2a690d49ebc613b6c5ee
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:925c6021f3572cef14a62ee0ea4cc59521cc48bf92bf6645855718edd1d9a38c
plan_approved_at: '2026-12-12T21:21:58.404451+00:00'
monitoring_blockers:
- child_id: feat_064_002
  reason: blocked_feature_has_no_safe_retry
  blocked_supervisor: true
---
# Team recovery and operator decisions

## Intent
Help Epic and Feature teams resume blocked delivery, resolve work they own, and get a clear decision from the operator when they need one. Extend Epic 063’s deterministic checks and accountable repair flow. A check identifies the outstanding obligation, the responsible team acts within its authority, and Cascade verifies the outcome before releasing the original lifecycle gate.

Three incidents define this scope. In Epic 056, the Architect signed the plan, but the idle Manager never completed sign-off and the operator could not approve it. In Epic 063, main was six commits ahead and six behind, with no net local committed change, a modified architecture registry, and two untracked amendments. Closeout required the operator to preserve and reconcile that work outside Cascade. In Epic 048, the operator redirected PR #251’s fix to Feature 001, but the superseded Feature 005 stayed dispatchable and cancellation feedback went to a retained backlog copy of the Epic. All three should have a supported recovery path.

This brief carries forward the scope of [Epic 058](https://github.com/vincentc-b/CascadeCode/pull/280) and [Epic 053](https://github.com/vincentc-b/CascadeCode/pull/257), alongside Epic 064’s local Git reconciliation and War Room decision flow.

### Success criteria
**Recover stalled handoffs and surface operator decisions**

1. Extend the existing supervisor with a bounded, deterministic lifecycle-progress check. Default to a 15-minute cadence and a 30-minute inactivity threshold, both inspectable. Measure durable progress such as role completion, current sign-off, queue acknowledgement, lifecycle receipt, or delivery progress. Preserve evidence across restarts and clock changes. Classify unfinished internal planning, child handoff, rollup and closeout separately from live work, unread queue delivery, unknown activity, and legitimate waits on the user, dependencies, providers, setup, approvals, or external reviews and CI. Start with Epic owners and make the evidence reusable for Features.
2. At the threshold, revalidate the exact obligation and use the existing accountable owner dispatch to resume the team with an explicit ask and useful evidence. Preserve role identity, checkout and checkpoint. Admit one bounded request per unchanged generation, with restart-safe deduplication, one writer, finite retry budgets and backoff. Independently verify restoration. Failed or ambiguous recovery leaves an actionable reason. Healthy checks, refresh, ordinary local activity and unchanged waits spend zero model tokens. War Room shows classification, last meaningful progress and age, outstanding role or blocker, last action and result, and next check.
3. Add a durable **User input needed** flag to the affected Epic or Feature card and detail view. **Review and respond** opens the exact request even for an inactive team. Show the objective, owner, affected work, relevant evidence or diff, decision, consequences, and a recommendation where justified. Accept a choice or a free-text answer. Viewing is passive. Submitting persists the decision, queues or resumes the owner once through normal admission, and shows that state. Keep the request and outcome across refresh and restart. Bind answers to the evidence shown and issue a fresh question when subsequent changes invalidate the answer. Teams advance independent work while waiting.
4. Reproduce Epic 056 with a drained queue, Architect sign-off, missing Manager sign-off, and unapproved Features. Advance an injected clock through the cadence and threshold. Verify one nudge, the Manager’s own sign-off on the exact current revision, and an enabled Approve plan action. Feature dispatch still requires explicit human approval. Cover legitimate waits, live turns, unknown activity, changed revision, concurrent and duplicate checks, restart during delivery, and unsuccessful nudges without repeated paid turns.

**Reconcile local Git work blocking delivery**

5. Check for actionable dirty or diverged states before Epic review and at verified closeout. Bind the request to the affected Epic or Feature, delivery objective, local and remote heads, merge base, staged, unstaged and untracked state, and any Git operation in progress. Local work outside Cascade is supported. The owner compares intent and net changes, identifies already-delivered, cancelling, compatible, unrelated and conflicting work, preserves recoverable refs and working bytes with staging state, and rehearses the resolution in isolation. Within its authority, validate and apply the safe resolution, including aligning the operator checkout once its work is accounted for. Route compatible work through its appropriate review, keep unrelated work recoverable, and show the user what was preserved and where.
6. When intent conflicts or authority is needed, ask through **Review and respond** with the relevant diff and alternatives. Fence any action to the exact answer and checkout evidence. Recheck heads and working bytes immediately before applying, preserve changes that arrive concurrently, and verify preservation, Git outcome and delivery gates independently. Reproduce Epic 063’s six-ahead, six-behind case with real Git, then exercise substantive compatible work and an intent conflict resolved in War Room. Cover mixed staged and unstaged edits, upstream movement, restart, stale or duplicate responses, and ordinary resolution without operator shell work.

**Retire superseded child work and reconcile parent feedback**

7. Give Epic teams a scoped tool for their Features and Feature teams a scoped tool for their Tasks. Start with directly owned backlog or unstarted children whose scope an accepted decision or explicit operator instruction demonstrably supersedes. Bind admission to the parent and child IDs, exact canonical plan revision, reason, authority and relevant accepted delivery or replacement evidence. Refuse sibling, foreign, completed or stale requests. Preserve active or dirty work pending any additional authorization. Guard dispatch against an admitted supersession and preserve approvals, plans, dependencies and parent linkage.
8. Use the existing cancellation lifecycle and checkpointed teardown. Resolve the authoritative parent and child under the lifecycle lock at each write. Reconcile legacy feedback from retained copies with provenance intact. Show the owner, reason, request, cleanup and disposition in War Room and the team's tool result. Apply `continue_reduced_scope`, `replace_replan` and `cancel_parent` under existing authority, requesting a decision through the shared UI when needed. Verify canonical feedback and any required accepted replacement before releasing rollup or dispatch gates. A superseded child remains in history and cancellation supplies no implementation credit.
9. Reproduce Epic 048 with a superseded approved backlog Feature, a retained backlog parent copy, and a canonical active parent. Confirm that the scoped tool prevents duplicate dispatch and that cancellation, cleanup and matching disposition persist across restart on the canonical plan. For closeout, prove the merged board and the Epic review’s child copies accept the exact cleanup-complete cancellation with resolved reduced-scope feedback. Absent, unresolved, stale or mismatched feedback and unfinished replacement or parent cancellation remain blocked. Cover the Feature-to-Task analogue, the operator CLI, split target/tracking roots, stale duplicate or retired owners, interruption between teardown and feedback, concurrent dispatch/closeout, and live or dirty child preservation.

## Macro-architecture

Watchdog observes durable obligations on its existing periodic lane. An inactive obligation is identified by owner, role, checkout, revision, and the evidence that makes the work due. A persisted observation, bounded admission and independent postcheck distinguish an outstanding request, an acknowledged delivery and restored progress. An uncertain clock or missing activity evidence defers admission. A live owner and a pending operator request can coexist with unrelated eligible work.

War Room projects the current request and evidence from durable state. A submission carries the request generation and answer. The owner consumes the accepted answer through normal queue admission. An interrupted submission resumes from the persisted answer and queue identity. A changed generation requires a fresh decision. Boss evaluates the original delivery gate from authoritative evidence after each repair.

Workspace owns private Git evidence, recovery refs, index and working bytes, rehearsal and final checkout fences. Team tools bind supersession to direct ownership and accepted scope. Cancellation and disposition resolve the canonical document under the lifecycle lock on each write. The merged board and the review child copies must independently support closure.

### Diagram impact and verification ownership

| Views | Owning designs and entry points | Required review |
|---|---|---|
| `cascade-landscape`, `cascade-context`, `cascade-containers` | Root DESIGN.md. Operator, Cascade, repository, forge, supervisor and War Room retain their existing boundaries. | Trace all three journeys within existing processes and persistent stores. |
| `cascade-supervisor-components`, `cascade-team-components`, `cascade-war-room-components`, `cascade-cli-components` | Watchdog observes, Workspace admits and resumes, team tools act, Boss verifies, War Room accepts answers, CLI shares cancellation. | Trace both authority and result propagation. Preserve separation between viewing and mutation. |
| `cascade-watchdog-code`, `cascade-workspace-code`, `cascade-epic-code`, `cascade-dashboard-code`, `cascade-war-room-http-code` | Feature 001 owns handoff observation, request persistence, admission, HTTP and dashboard. Anchor at `reconcile_team_delivery`, `compute_epic_plan_readiness`, `resume_inflight_graphs` and `record_team_delivery_restoration`. | Inject time, interrupt delivery, restore the exact sign-off and navigate from the request to its evidence. |
| `cascade-workspace-code`, `cascade-boss-code`, `cascade-teams-code` | Feature 002 owns reconciliation from `preflight_epic_review_trunk` and `synchronize_operator_trunk` through private preservation and independent verification. | Compare refs, index, worktree bytes and gate receipts before and after a crash or concurrent change. |
| `cascade-board-code`, `cascade-epic-code`, `cascade-feature-code`, `cascade-task-code`, `cascade-watchdog-code`, `cascade-boss-code`, `cascade-workspace-commands-code`, `cascade-war-room-http-code` | Feature 003 owns direct-child admission, dispatch exclusion and canonical feedback at `cancel_work_item`, `record_parent_cancellation_feedback` and `choose_cancellation_disposition`. | Verify both tiers, operator CLI and restart between cleanup and feedback. Trace merged and review-copy rollup refusals. |

### Architecture assignment and acceptance

The landscape and context keep the operator, forge and repository as the same external actors. The containers remain the existing supervisor, service, War Room, CLI and local persistent stores; none of the three Features adds a process or separately deployed store. Component views retain those owners but must show the new request, Git reconciliation and child supersession collaborators when implementation makes their interfaces concrete. The listed native Code views gain only real source declarations in their owning components. Focused behavior diagrams belong with the affected designs and must trace both normal delivery and interruption or restart.

- **Feature 001:** The Feature Lead assigns lifecycle observation and postcheck to a Task owning [Watchdog](../../../cascade/watchdog/DESIGN.md), [Epic](../../../cascade/epic/DESIGN.md) and `cascade-watchdog-code`/`cascade-epic-code`; decision persistence and owner replay to a Task owning [Workspace](../../../cascade/workspace/DESIGN.md) and `cascade-workspace-code`; and request HTTP plus dashboard to a Task owning [War Room](../../../cascade/war_room/DESIGN.md) and `cascade-war-room-http-code`/`cascade-dashboard-code`. Existing anchors are `reconcile_team_delivery`, `compute_epic_plan_readiness`, `resume_inflight_graphs` and `record_team_delivery_restoration`. Acceptance must show one exact-revision Manager sign-off after a drained-queue wake, no paid turn for unknown or legitimate waits, one durable request across concurrent checks and restart, passive viewing, stale-answer refusal and independent gate restoration.
- **Feature 002:** The Feature Lead assigns private preservation and isolated rehearsal to a Task owning [Workspace](../../../cascade/workspace/DESIGN.md) and `cascade-workspace-code`; checkout application and review postcheck to a Task owning [Boss](../../../cascade/boss/DESIGN.md), the package [review boundary](../../../cascade/DESIGN.md) and `cascade-boss-code`/`cascade-teams-code`; and conflict decisions to a Task owning [War Room](../../../cascade/war_room/DESIGN.md). Existing entry points are `preflight_epic_review_trunk` in `cascade/review.py` and `synchronize_operator_trunk` in `cascade/workspace/branch_synchronization.py`. Acceptance must compare HEAD, merge base, refs, index and working bytes before and after a crash or concurrent change, show the preserved originals, reject a stale answer and independently recheck the delivery gate.
- **Feature 003:** The Feature Lead assigns scoped direct-child admission and dispatch exclusion to a Task owning [Epic](../../../cascade/epic/DESIGN.md), [Feature](../../../cascade/feature/DESIGN.md), [Task](../../../cascade/task/DESIGN.md) and their native Code views; canonical cancellation, operator CLI and disposition to a Task owning [Board](../../../cascade/board/DESIGN.md), `cascade-board-code`, `cascade-workspace-commands-code` and [War Room](../../../cascade/war_room/DESIGN.md) with `cascade-war-room-http-code`; and merged-board plus review-copy closeout to a Task owning [Boss](../../../cascade/boss/DESIGN.md), [Watchdog](../../../cascade/watchdog/DESIGN.md) and their native Code views. Existing anchors are `cancel_work_item`, `record_parent_cancellation_feedback` and `choose_cancellation_disposition`. Acceptance must prove the live parent selected under the lifecycle lock, no dispatch after admitted supersession, retained-copy reconciliation with provenance, checkpointed retry, Feature-to-Task parity and independent refusal of missing or mismatched feedback in both merged and review-copy evidence.

Each Task must reconcile the owning DESIGN.md and native Code view against implemented symbols, validate the source contract, navigate context → container → component → Code, Level up, restore a deep link and open pinned source. It must check renamed symbols and component ownership, verify a normal and a failure or restart flow, and record bounded warm-navigation timing. New symbols remain planned entry points until the Task commits their implementation.

Each Feature Lead assigns the named work packages below to implementation Tasks. Each Task updates its owning DESIGN.md and native Code views against actual symbols, validates the source contract, follows Explore and Level up, restores a deep link and opens pinned source. Check stale symbols, component ownership and bounded warm navigation. Record revision, checks, timing and any remaining gaps in the work record.

### Architecture review record

Reviewed root `DESIGN.md`, `cascade/DESIGN.md`, `cascade/board/DESIGN.md`, and the affected Watchdog, Workspace, Epic, Feature, Task, Boss and War Room designs against the current source and the `model.dsl`, `views.dsl` and source contract. The Board design now owns the existing cancellation checkpoint, feedback and disposition detail; the package design links that owner. The three source-linked Board Code nodes remain attached to the Board component. The C4 source contract names this epic as owner of the pinned workspace and fragments for publication. Landscape and context actors, container runtime and persistence boundaries, and component ownership remain unchanged for this proposal; the Code view change exposes existing cancellation functions. New handoff, operator decision, Git reconciliation and supersession symbols belong to the named Feature Tasks when implemented. No accepted snapshot was rewritten.

Verification on the planning checkout: source-contract validation passed for all 25 views; all 15 new planning source/design links resolved; `git diff --check` passed. The focused authored-model browser journey passed the context → container → component → Code path, Level up, deep-link restoration and pinned source opening for representative nodes (1 passed, 3 deselected). Existing cleanup and feedback tests had 8 passes and 5 provider-preflight-blocked cases in the earlier planning check. The current feedback lookup can select a retained parent copy and a missing feedback entry does not itself gate dispatch; Feature 003 must close both gaps and verify the merged board and review copies before completion. The future Feature Tasks own exact new code nodes and warm-navigation measurements; this planning review does not claim those implementations exist.

### Review of the proposed interfaces

In reply to: cmt_001. Compare architecture commit `b5756ca1693285f70daffccf274c809af0d62a52` with the epic branch base. The [component model](../../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/model.dsl) labels the five proposed handoffs explicitly. The [native Code views](../../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl) locate their existing readers and writers. Feature Tasks add source nodes for new declarations when those declarations exist.

**Role recovery and operator answers (Feature 001).** The current delivery observer returns `approval_pending` before it inspects child handoffs. For an unapproved Epic the proposed classifier first asks the Epic readiness owner whether a specific role owes work or only the operator can act. Persist the last meaningful progress and its source, exact role and plan, original action, and next check. A drained queue plus elapsed time alone cannot select a role. The independent postcheck reads the role receipt for the same plan and architecture unit. A changed plan retires the stale request and requires a fresh observation.

```mermaid
flowchart TD
    Observe[Read progress, role receipts and owner state] --> Due{Evidence current and internal work overdue?}
    Due -->|No or uncertain| Wait[Record wait and next check]
    Due -->|Yes| Queue[Join one durable owner inquiry]
    Queue --> Owner[Resume exact checkpoint under graph lock]
    Owner -->|Needs user authority| Ask[Persist request and evidence generation]
    Ask --> Show[War Room card and detail read the same request]
    Show --> Answer[Authenticate and compare displayed generation]
    Answer -->|Stale| Refresh[Retain old answer history and request fresh evidence]
    Answer -->|Current| Save[Persist choice or text and stable queue identity]
    Save --> Owner
    Owner --> Verify[Read original gate and role receipt]
```

Task **Durable operator request and owner replay** owns the join across the Task action ledger and Workspace queue. Include `cascade-task-code` alongside `cascade-workspace-code`. An identical submission after a lost acknowledgement must recover its saved result. A conflicting answer or changed evidence must preserve both the original action and its allowance. Task **War Room request presentation and submission** verifies the passive read, explicit answer, stale reply and restart with the team inactive. A recheck token authorizes observation only.

**Operator checkout (Feature 002).** Current trunk inspection hashes the index entries and working bytes into a generation and limits the displayed path list. Those inputs detect drift but cannot recover lost files. Task **Private preservation and rehearsal** must prove a local recovery ref for original commits and a separately recoverable index, tracked working state and untracked bytes with paths and modes. Verify reconstruction in a private checkout before changing the operator checkout. A failed or incomplete capture leaves it untouched. In the six-ahead/six-behind case compare trees against the merge base, preserve both amendments, and show where they can be recovered even if the committed net change is empty.

```mermaid
flowchart LR
    Inspect[Pin heads, base, index, working state and operation] --> Save[Preserve and prove originals locally]
    Save --> Try[Rehearse on private candidate]
    Try -->|Conflict or authority needed| Ask[Review diff and persist exact decision]
    Ask --> Fence[Recheck evidence and scope]
    Try -->|Compatible and authorized| Fence
    Fence -->|Drift| Hold[Keep originals and refresh proposal]
    Fence -->|Match| Apply[Apply reviewed local result]
    Apply --> Verify[Read back preservation, Git result and Boss gate]
```

Task **Checkout application and Boss postcheck** must inject a stop after application and before the result receipt. On restart compare the observed result to both the admitted starting state and intended result before any retry. A partial or concurrently edited checkout stays preserved pending a fresh decision. Record local preservation, publication authority and verified delivery as separate outcomes.

**Direct-child retirement (Feature 003).** The dispatch feedback predicate reads only entries already on the selected parent. The Epic closeout predicate `_child_feature_satisfies_closeout` independently requires a unique reduced-scope disposition matching parent, reason and cancellation time as well as terminal cleanup. Task **Direct-child admission and dispatch fence** serializes supersession against dispatch for both tiers. Task **Canonical cancellation feedback** re-proves the surviving parent at every write and repairs the interrupted interval after terminal child cleanup. Task **Review-copy and merged-board closeout** tests each physical review copy as well as the merged projection, including mismatched feedback, duplicate retained parents and outstanding replacement. A disposition recorded on a stale copy must never suffice for either gate.

The new [package design](../../../cascade/DESIGN.md#from-a-stalled-team-to-an-operator-decision) connects the [War Room read and submission boundary](../../../cascade/war_room/DESIGN.md#stored-observation-and-operator-submission), [Workspace checkout evidence](../../../cascade/workspace/DESIGN.md#operator-checkout-evidence) and [Board lifecycle](../../../cascade/board/DESIGN.md#child-cancellation-and-parent-feedback). Landscape and context reuse the same operator and external systems. At container level, requests and preservation evidence live in the existing repository and the existing War Room calls the Service. At component level, the proposal makes the authority transfers visible across Watchdog, Workspace, War Room, Task, Board and the two planning teams. The Code additions locate the role readiness reader, sign-off writer, decision and resolution writers, target fetch and dispatch feedback gate. The existing Boss, Teams, Watchdog, Dashboard and HTTP Code views supply their callers. The CLI continues to call the shared cancellation lifecycle.

## Cross-module constraints
Use Epic 063’s existing periodic checks, owner recovery, action records, queue and independent postchecks. Extend the current Watchdog, Boss, Workspace and War Room paths. Keep the lightweight handoff check independently configurable from the optional health audit. Reuse the parent ownership and cancellation feedback authorities for Epic-to-Feature and Feature-to-Task actions, including existing recovery, budget and revision-bound sign-off rules. Keep authorization for Git publication, changes to approved scope, and parent dispositions explicit. Preserve the current human approval, architecture, review, CI and final closeout gates. Keep operator-local work private until publication is authorized, preserve recoverable originals and never force-push a shared branch.

Sequence the work as stalled handoff recovery plus the shared decision flow, local Git reconciliation, then parent cancellation. Each slice needs real Git and normal lifecycle acceptance coverage with focused War Room API or browser checks. Reuse existing scheduling, action and cancellation stores. Update the owning DESIGN.md files and affected C4 views with the implementation. This brief authorizes planning review.

## Core dependencies

Manifest revision 1 verifies Git, Python, Docker, the pinned Structurizr image, pytest and the four existing runtime packages on the local check host. Pinned package-closure acquisition reports unsupported prerequisite sources for host tools. All nine installation checks succeeded. The acceptance scenarios use local repositories and the existing development stack.

## Feature breakdown
- feat_064_003
- feat_064_002
- feat_064_001

1. **feat_064_001 — Resume stalled planning and collect operator decisions.** Criteria 1–4. Work packages: lifecycle observation and postcheck, durable operator request and owner replay, War Room request presentation and submission.
2. **feat_064_002 — Preserve and reconcile operator checkout work.** Depends on feat_064_001. Criteria 5–6. Work packages: private preservation and rehearsal, checkout application and Boss postcheck, decision-bound conflict journey.
3. **feat_064_003 — Retire superseded children and verify parent feedback.** Depends on feat_064_002. Criteria 7–9. Work packages: direct-child admission and dispatch fence, canonical cancellation feedback, review-copy and merged-board closeout.

## Open questions

Before admitting any paid turn, Feature 001 must demonstrate that two observers and a restarted writer converge on one obligation and one request. Treat ambiguous activity or clock movement as an inspectable wait. Feature 002 must prove exact index and working-byte recovery before applying checkout changes. Feature 003 must prove canonical parent selection and dispatch exclusion before allowing teardown.

## Decision log

- 2026-12-11 · Human · Brief approved through merge request review.

- `dec_001` · 2026-12-12 · Epic Architect · **Macro-architecture**
  Chose Use the existing owner queue and independent lifecycle postchecks for all three recovery paths. Keep checkout preservation local and bind operator authority to the evidence displayed..
  Rationale: An acknowledged wake, a saved answer or a completed teardown alone cannot establish that the original delivery obligation is restored. Feature acceptance must exercise restart and recheck the gate from its authoritative inputs.
  Honors: Criteria 1–9. Planning evidence at 5818f6e87271ce31a03ba3c457d1848acddd4d80 covers cascade/DESIGN.md and the Board Code view in model.dsl, views.dsl and workspace.contract.json. Source-contract validation passed for 25 views. Focused cleanup and feedback tests had 8 passes and 5 provider_preflight_blocked failures. Feature 003 owns exercising those paths with a working provider fixture. Epic Architect to review the handoff/decision and Git boundaries, reconcile the complete proposal and publish the exact plan revision before sign-off..

- `dec_002` · 2026-12-12 · Epic Manager · **Macro-architecture**
  Chose In reply to: cmt_001. Publish the three recovery paths as one proposal with five explicit component handoffs and six additional native Code anchors. Keep operator answers on the original action and reserve Git recovery bytes for the private Workspace owner..
  Rationale: The existing observer treats missing plan approval as a wait, the recheck route only observes, the checkout fingerprint cannot restore staged and working bytes, and the dispatch gate only inspects recorded feedback. The revised plan identifies the writer, recovery point and independent gate for each case.
  Honors: Criteria 1–9. Reviewed cascade/{DESIGN.md,board/DESIGN.md,workspace/DESIGN.md,war_room/DESIGN.md}, Epic readiness/sign-off, Task decision storage, Watchdog observation/dispatch and Boss cancellation closeout. Architecture b5756ca1693285f70daffccf274c809af0d62a52 validates all 25 views, all six new declarations and 21 changed Markdown link targets. A temporary selection of the repository's real Chromium journey opened pinned source for all six new nodes, exercised Level up and deep-link restoration, and reused a single render. Cold 98.00 s and warm traversal of the selected nodes 89.46 s on the check host. Focused baseline: 35 passed, 3 failed in tests/epic/test_plan_readiness.py (two missing agent configuration, one approval POST returned HTTP 409). Feature 001 owns exercising those approval paths with a configured fixture; Feature 003 retains the five prior provider-preflight-blocked cancellation paths. Epic Architect must republish the new plan and architecture tuple for human review..
## Amendment log

_(none)_
