---
id: epic_066
title: Keep Cascade moving through ordinary Git changes
tier: epic
status: completed
parent: null
children:
- feat_066_001
- feat_066_002
- feat_066_003
- feat_066_004
depends_on: []
owners:
- epic_manager
- epic_architect
skills: []
parent_rev: null
created: '2026-12-13'
updated: '2026-12-27'
provider: codex
flex_mode: false
models:
  epic_manager: gpt-6.2-astra
  epic_architect: gpt-6-sol
  feature_lead: gpt-6-sol
  feature_architect: gpt-6-sol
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
    feature_lead: gpt-6-sol
    feature_architect: gpt-6-sol
    swe: gpt-6.2-sol
  reasoning:
    epic_manager: medium
    epic_architect: high
    feature_lead: medium
    feature_architect: high
    swe: medium
  flex_mode: false
  document_revision: cfb3b14d6ae2476bb6a6d6247458fe32d0badf78
  inventory_identity: sha256:c73982fbaa93bfe5321683637f548701cc470d250d578a9aa82f6e653d3de6b2
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:7834c7b2662b98a241ffe467b57450bc268a4d6d30b32fb14139eb57f272a457
plan_approved_at: '2026-12-25T23:36:27.642531+00:00'
---
# Keep Cascade moving through ordinary Git changes

## Intent

Resume eligible work after equivalent history rewrites, diverged managed stacks and concurrent Epic merges. Preserve operator edits and route material conflicts to the responsible owner.

Keep the [verified fixes](../../epic_artifacts/epic_061_066_delivery_verification.md) for byte-identical plan restoration on the original lineage, missing-head recovery, predecessor preservation, unpublished review selection and active plan protection. The remaining work is to prove equivalence across lineages and make these paths converge together through production dispatch and review.

### Success criteria

1. **Recognize equivalent external changes.** Across planning, Task and Feature dispatch, integration and closeout, compare the inputs each decision depends on. Exercise external pulls, merges, rebases and cherry-picks on configured trunk and owned branches. Recognize already-landed work once. Retain original approval provenance through restart. Changed scope, acceptance criteria, checks, source, architecture or ownership must trigger the smallest necessary revalidation. Continue independent work.
2. **Recover lifecycle-only divergence automatically.** Reproduce the Epic 067 stack where activation relocates a document and advances an earlier predecessor while reviews remain open. Reconcile through guarded branch updates. Verify a covering base with both histories, correct tree, scope, branch identity, canonical documents, Task receipts and review identities. Keep all dependencies. For product divergence, conflicts, an active writer, dirty work or missing authority, expose the affected heads, accountable owner and next prerequisite. Resume once when verified.
3. **Carry four Features through publication.** Advance both predecessors after Feature 3 activates and integrate both new heads before Task delivery. Interrupt and retry production publication and closeout. Verify the normalized tree, both heads, exact Task deliverables, completed records and original review target even when CI is green. Feature 4 must start once on the current Feature 3 branch with all three dependencies and no extra branch update.
4. **Complete stacked target recovery under races.** Exercise retained and deleted predecessor branches while local closure lags. Advance the target between selection and publication. Require current forge acceptance, exact source and merge, verified local and remote ancestry and canonical completion. Publish once to the owning Epic when proven. Preserve existing PR identity through authorized native retargeting. Open, unmerged, wrong-target, unavailable or contradictory evidence must prevent unsafe publication. Never recreate a deleted predecessor or fabricate closure.
5. **Reconcile two live Epics.** Land one through verified managed review while the other has active descendant work. Reconcile affected bases after harmless movement, material changes and a later trunk advance. Route genuine conflicts to the owning team and verify clean and supported repair paths resume without operator edits. Preserve accepted work, active writers, staged, unstaged and untracked changes. Coordinate the shared journey with [Epic 070](epic_070_coordinate_concurrent_epics_and_reconcile_shared_project_cha.md).

### Required mock end-to-end regressions

Extend the [scripted delivery journey](../../../tests/lifecycle/test_approval_to_rollup_scenario.py) in the [Recovery contract](../../../.github/workflows/recovery-contract.yml) for each scenario above. Use disposable real Git worktrees, deterministic agents and forge responses, production dispatch, review and closeout. Inject missing and changed heads, conflicting edits, interrupted publication, a stale acceptance observation and an outside merge. Include a concurrent operator write during recovery.

Check the blocked state in persisted evidence and War Room, including reason, owner and next step. Repeat unchanged sweeps across restart and concurrent retries. Assert zero duplicate model calls, reviews or writes. Restore the prerequisite through the supported path, then prove one continuation, correct ancestry, preserved user bytes and terminal board state. Ambiguous authority must remain blocked. Keep the clean journey passing in CI. Update the recovery design and affected C4 views with each behavior change.

## Macro-architecture

The [architecture proposal](_planning/epic_066_architecture_proposal.md) assigns equivalence checks to the gate that consumes each input. The existing Watchdog and team action ledger recheck canonical owners and persisted obligations; Workspace proves physical Git ancestry, trees, branch identity, checkout cleanliness and writer status; Feature publication preserves Task receipts and the original review; Boss independently verifies accepted source, merge, current checks and terminal records before closeout. A supported equivalent rewrite may reuse the original approval or action only when its decision inputs still match. Changed material re-enters the affected gate. An uncertain result remains blocked with affected heads, accountable owner and next prerequisite. No new runtime or persistence store is planned.

The diagram-impact inventory in the proposal covers landscape/context, containers, components, native Code views and normal and failure/restart flows. Each Feature owns exact source links, source-contract reconciliation and a mock end-to-end regression before delivery.

## Cross-module constraints

Build on Epic 064's operator checkout preservation and recovery and Epic 065's original PR publication and verification. Reuse existing Git inspection, ownership, reconciliation, review, and recovery paths. Keep human approvals, branch authority, required checks, and exact-head validation at actions that publish, merge, or mutate an operator checkout. Preserve operator bytes and use the existing decision flow when intent or write authority is ambiguous. Provide compatibility for active work and stored evidence. Update the owning design records and affected C4 views. This brief authorizes planning review.

## Core dependencies

The canonical dependency manifest revision 1 pins the existing Git 2.34.1, Python 3.12.8, pytest 9.0.3, PyYAML 6.0.3, LangGraph 1.2.14, langgraph-checkpoint-sqlite 3.1.1 and cursor-sdk 1.0.37 in the identified host environment. Bounded read-only checks passed; no installation was performed. Informational package review remains incomplete because native Ubuntu and Conda tools are outside its PyPI-wheel resolver. Feature execution must use the canonical dependency gates and must not infer installation authority from this plan.

## Feature breakdown
- feat_066_004
- feat_066_003
- feat_066_002
- feat_066_001

1. **[Cross-lineage equivalence](../../features/1_backlog/feat_066_001_prove_cross_lineage_equivalence_at_lifecycle_gates.md).** Compare plan, approval, dispatch, architecture and delivery decision inputs across pulls, merges, rebases and cherry-picks. Retain provenance through restart and invalidate only changed material. Deliver source-linked gate updates and an isolated system journey.
2. **[Managed-stack convergence](../../features/1_backlog/feat_066_002_reconcile_managed_stack_divergence_and_preserve_published_delivery.md).** Reconcile lifecycle-only divergence and unique covering bases; preserve all dependencies and both predecessor histories through Task delivery and Feature publication. Exercise the four-Feature journey, interruptions, active writers, dirty work and product conflicts.
3. **[Original stacked-review target recovery](../../features/1_backlog/feat_066_003_recover_original_stacked_review_targets_under_races.md).** Prove the original forge acceptance, exact source/merge, native target retargeting, local and remote ancestry and canonical completion under deleted refs and target races. Reuse the original PR and release once.
4. **[Concurrent Epic convergence](../../features/1_backlog/feat_066_004_converge_concurrent_epic_bases_after_accepted_merges.md).** Coordinate the Epic 070 shared journey: one accepted Epic merge while another has active descendants, then later trunk movement. Reconcile supported bases, protect operator bytes and ownership, and route material conflicts to the owning team.

Feature plans must mint implementation plus independent mock journey Tasks before dispatch. The stack Feature depends on equivalence, stacked-review recovery depends on stack convergence, and concurrent-Epic convergence depends on equivalence and stack convergence. Later Features may use earlier acceptance evidence, but each retains its own current-head gates.

## Open questions

None. The first Feature resolves equivalence proof boundaries before stack and concurrent-Epic work uses them.

## Decision log

- 2026-12-13 · Human · Brief approved through merge request review.

- `dec_001` · 2026-12-25 · Epic Architect · **Macro-architecture**
  Chose Prove cross-lineage equivalence at each consuming lifecycle gate and retain original approval, action and review identities..
  Rationale: A single Git ancestry check cannot establish plan scope, Task deliverables, architecture lineage or accepted merge checks. Existing gate owners and durable receipts can compare their own decision inputs without introducing another authority store.
  Honors: The epic success criteria for equivalent external changes, exact-head publication, restart, preserved operator bytes and smallest necessary revalidation..

- `dec_002` · 2026-12-25 · Epic Architect · **Feature breakdown**
  Chose Sequence managed-stack convergence after equivalence, stacked-review recovery after stack convergence, and concurrent-Epic convergence after equivalence and stack convergence..
  Rationale: The stack and concurrent-Epic cases need a common equivalence rule; stacked target recovery needs settled stack receipts. Concurrent-Epic work can progress without waiting for review-retarget implementation.
  Honors: The four-Feature production journey, independent concurrent-Epic work and one-current-head publication gates..

- `dec_003` · 2026-12-26 · Epic Manager · **Concurrent Epic verification handoff**
  Chose Carry tests/lifecycle/test_operator_trunk_closure_journey.py at d6884d274 into the shared Epic 070 journey. Keep Epic 066 delivery sign-off pending evidence of simultaneous branch retries, independent model-call counts and peer-specific War Room blocker reporting..
  Rationale: Feature 004 Task 003 reports passing peer integration, a real conflict and owner replay on that candidate. Those results establish the starting fixture. The three outstanding observations still require independent evidence. Epic 070 is in backlog and the Feature cannot message it directly.
  Honors: Epic 066 success criterion 5 and the required mock end-to-end regressions. Task 003 retains its independent verification closeout. Epic 066 owns coordination with the Epic 070 planning owner..

- `dec_004` · 2026-12-26 · Epic Manager · **Feature 004 delivery evidence**
  Chose Use Feature closeout 9f6586175265fb18fcd53a6eb54f98807a02e92f for integrated candidate 779603337c7209adca73f3e1b58e3c5d77f03c34 in the dec_003 handoff to Epic 070. Hold Epic delivery sign-off pending independent evidence or an approved disposition for outstanding acceptance checks..
  Rationale: The C4 source contract passed for 27 views and the diff check passed. The focused run stopped after 22 passes. The browser run completed zero cases. Explore, Level up, deep-link restoration and opening pinned source still need verification. The shared journey still lacks simultaneous branch retries, independent model-call counts and a peer-specific War Room blocker with reason, owner and next prerequisite.
  Honors: Feature 004 owns candidate verification. Epic 066 retains onward coordination with Epic 070 and the delivery gate under dec_003..

- `dec_005` · 2026-12-26 · Epic Manager · **Concurrent Epic material-change verification**
  Chose Include a material product change that Git can merge cleanly in Feature 004’s independent shared-journey recheck and the Epic 070 handoff under dec_003 and dec_004..
  Rationale: At 779603337, test_epic_base_preserves_descendant_and_requires_product_review asserts product_divergence and stable Epic and child heads at the Workspace boundary. The reported managed-review journey exercises a textual conflict. End-to-end routing of a cleanly mergeable material change still needs evidence.
  Honors: Epic success criterion 5. Feature 004 owns the candidate evidence. Epic 066 retains delivery sign-off pending verified evidence or approved disposition and owns onward coordination with Epic 070..

- `dec_006` · 2026-12-26 · Epic Architect · **Feature 004 architecture evidence and lifecycle gate**
  Chose Keep Epic 066 delivery sign-off pending. Preserve Feature 004 candidate 779603337 and restore the canonical Feature lifecycle before dispatching its scoped independent recheck..
  Rationale: The Epic board currently projects feat_066_004 as backlog with no children, while its clean Feature checkout records three completed Tasks and a refused mint_task for the recheck. Candidate 779603337 has source-linked Workspace behavior in cascade/workspace/DESIGN.md and the native Workspace Code view, but the focused suite stopped after 22 passes and the browser check completed zero cases. The shared journey lacks simultaneous retry and independent duplicate counts, a peer-specific War Room blocker, and a cleanly mergeable material-change path. The current root, Workspace, Watchdog and Boss design boundaries and landscape, context, container and component views remain accurate for the reported test-only recheck; no Epic-owned design or C4 edit is indicated.
  Honors: Epic 066 concurrent-Epic and mock journey success criteria; decisions dec_003 through dec_005; Feature 004 independent verification and architecture navigation requirements..

- `dec_007` · 2026-12-26 · Epic Architect · **Feature 004 lifecycle recovery**
  Chose Keep delivery sign-off pending and route the lifecycle mismatch to the supervisor for a current recovery action..
  Rationale: Feature 004 recorded its recheck at 50972a5d2 against candidate 779603337. Parent inspection returned backlog and no incidents. Guarded recover_feature returned pending_feature_result with durable_result=false. restore_feature_dispatch refused the action as no longer admitted. The supervisor must reconcile the canonical Feature state and three merged Task records while preserving the candidate and approvals before the Feature Lead retries mint_task.
  Honors: dec_003 through dec_006 and the independent verification requirement..

- `dec_008` · 2026-12-26 · Epic Manager · **Feature 004 pinned render evidence**
  Chose Accept the Feature Architect’s reported pinned-render result as static architecture evidence for candidate 779603337. Retain the delivery hold and supervisor routing under dec_007..
  Rationale: Closeout 2410bdba48e16f0b82c1ad084b2a678ba4dd7df9 reports validation of 27 views and one passing local pinned-render test in 129.22 seconds. Browser navigation and the independent concurrent recovery checks in dec_004 through dec_006 remain open. Parent inspection still returns backlog with no incidents.
  Honors: Preserve the three merged Tasks and candidate. Supervisor reconciliation must enable Feature-owned independent verification before Epic delivery sign-off. Carry the remaining checks in the Epic 070 handoff under dec_003..

- `dec_009` · 2026-12-26 · Epic Architect · **Feature 004 independent verification**
  Chose Close the lifecycle escalation in dec_007 and dec_008. Use ordinary supervisor dispatch for task_066_004_004 and retain the Epic delivery sign-off hold pending independent results..
  Rationale: The canonical Feature record is active, lists four Tasks and records Tasks 001–003 as completed. The verifier is assigned to integrated candidate 779603337c7209adca73f3e1b58e3c5d77f03c34.
  Honors: Feature 004 owns the concurrent retry counts, peer blocker evidence, material-change recovery, C4 browser navigation and design reconciliation. Epic 066 retains onward coordination with Epic 070 under dec_003..

- `dec_010` · 2026-12-26 · Epic Manager · **Peer recovery visibility before delivery sign-off**
  Chose Keep Epic delivery sign-off on hold for the peer War Room correction under Feature 004 dec_005. Task 004 owns the pinned observation, Task 005 owns the correction and Task 006 independently checks the API and rendered peer row on the corrected revision after refresh and restart..
  Rationale: At 779603337 the managed journey persisted epic_002:integration_branch_update with product_divergence requiring owner action, while GET /api/board returned recovery_incident: null for epic_002. The approved Epic already requires the affected peer's reason, owner and next prerequisite in persisted evidence and War Room. The Feature owns tracing immutable recovery-progress publication through board projection.
  Honors: Existing Epic acceptance and dec_003 onward coordination with Epic 070. Feature 004 retains concurrent retry counts, preservation, one owner continuation and C4 navigation evidence. Feature 003 retains its original-review Recovery contract gate..

- `dec_011` · 2026-12-26 · Epic Architect · **Peer recovery projection architecture**
  Chose Keep the approved Epic architecture and delivery sign-off hold. Feature 004 owns the peer recovery projection correction and independent rendered recheck; no Epic-owned design or C4 amendment is indicated by the pinned failure..
  Rationale: At candidate 779603337, the peer's integration_branch_update persisted product_divergence awaiting owner action, while its board recovery_incident was null. The current package, recovery-progress, Watchdog and War Room designs already require committed receipts to publish immutable work-addressed progress and require board and room to use the same selected safe entry. The Feature correction must trace the peer work-ID alias from authoritative receipt through publisher, bounded reader, board serialization and UI before changing the owning layer. Context, landscape and containers retain the same actors, runtime and stores. Component ownership remains Watchdog producer and War Room presentation unless the traced cause changes it; reconcile affected native cascade-watchdog-code and cascade-dashboard-code nodes and source contract only for changed symbols. Independently verify refresh and restart, reason, owner and next prerequisite, and preserve pending/unavailable semantics. Browser navigation remains an open acceptance check.
  Honors: Epic 066 success criterion 5 and required mock end-to-end regressions; manager decision dec_010; Feature 004 Tasks 005 and 006, alongside the still-open Task 004 retry and C4 browser evidence..

- `dec_012` · 2026-12-26 · Epic Architect · **Task 005 queued architecture review**
  Chose Retain the approved Epic architecture and delivery sign-off hold. Feature 004 owns final reconciliation of the queued peer-blocker correction and independent Task 006 verification after supervisor merge; no Epic-owned design or C4 amendment is indicated..
  Rationale: Reviewed candidate 31290bad against the current Epic plan, cascade/DESIGN.md, recovery_progress and War Room designs, and the native C4 stack. The diff changes publisher derivation, replay and original-wait refresh plus owning designs and journey assertions. Landscape/context actors, runtime and stores, and Watchdog-to-Dashboard component boundaries stay the same. Existing Code nodes link drain_recovery_progress, publish_committed_transition, _derive_entry and board_recovery_projection to real declarations. The new _upsert retry refresh is source-linked in the producer design; the Feature Architect must decide after merge whether this significant step also needs a native Watchdog Code node and verify navigation. Candidate diff --check passed. The reported 27-view contract result is Feature-owned; rendered peer-row, refresh/restart and browser navigation evidence are still pending.
  Honors: Epic success criterion 5 and mock recovery journey, decisions dec_010 and dec_011, Feature 004 Tasks 005 and 006, Feature 003 original-review Recovery contract gate, and the Epic 070 receipt handoff..

- `dec_013` · 2026-12-26 · Epic Manager · **Independent peer-row verification and UI dependency disposition**
  Chose Accept the independent Chromium observations for the scoped peer-row behavior and the reported low-severity mobile density finding. Retain the missing Impeccable archive and native-engine review as an explicit coverage limitation. Keep exact merge source-preview acceptance open with the Feature Architect..
  Rationale: Task 006 receipt 95d4437d and Feature closeout d14ae13d show matching persisted/API/rendered blocker details at 390 and 1440 pixels after reload and HTTP restart, followed by one continuation after repair. The correction changes the recovery publisher and existing row data. Epic 066 manifest revision 1 covers seven host tools only. The Impeccable 4.13.16 and 0.1.51 bindings belong to Epic 067; cross-Epic messaging was refused by the parent/child scope. The documented UI adapter permits bounded manual evidence and requires disclosure of absent native checks. This disposition neither certifies those checks nor grants setup authority. The browser navigation fixture pins its own commit. The admitted service must show the affected source at d100f458b9621fb4c734e002f552528b482898ec.
  Honors: Feature 004 decision dec_012, independent Task 006 supervised delivery, Epic success criterion 5, and Feature 003 original-review Recovery contract..

- `dec_014` · 2026-12-27 · Epic Manager · **Feature 004 integration review**
  Chose Accept the Feature 004 closeout evidence for normal supervised integration..
  Rationale: Feature closeout 9d6268314 records all six Tasks completed and verification merge df9ceef63 against product merge d100f458b. Persisted peer action, board API and Chromium agreed after HTTP restart and owner repair. Overlapping retries produced one continuation and zero duplicate calls, reviews or monitored Git writes, preserving peer, child and operator bytes. The architecture owner verified pinned source at d100f458b. The integrated receipt exists and the closeout diff check passed. Native Impeccable audit and full supervisor reboot remain unverified.
  Honors: Epic dec_010 through dec_013, Feature 004 dec_014, Feature 003 mandatory Recovery contract on original review 387, and Epic 070 handoff under dec_003..
## Amendment log

- 2026-12-25 · A restored byte-identical plan can retain planning evidence on its original lineage. Stack checks record missing or divergent heads. Publication retains the integrated predecessor base and verifies the advertised target. Branch updates protect the live Epic plan and concurrent edits. Automatic reconciliation of broader divergence and the complete concurrent Epic journey remain open. See [delivery verification](../../epic_artifacts/epic_061_066_delivery_verification.md) for tested scope, limits and remaining acceptance work.
- 2026-12-25 · Narrowed Git recovery work to cross-lineage equivalence, stack and concurrent Epic convergence. Required mock end-to-end regressions for failures and retries.
