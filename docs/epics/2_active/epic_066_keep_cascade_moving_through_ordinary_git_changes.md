---
id: epic_066
title: Keep Cascade moving through ordinary Git changes
tier: epic
status: active
parent: null
children: []
depends_on: []
owners:
- epic_manager
- epic_architect
skills: []
parent_rev: null
created: '2026-12-13'
updated: '2026-12-25'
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

To be developed by the Epic Manager and Epic Architect after activation.

## Cross-module constraints

Build on Epic 064's operator checkout preservation and recovery and Epic 065's original PR publication and verification. Reuse existing Git inspection, ownership, reconciliation, review, and recovery paths. Keep human approvals, branch authority, required checks, and exact-head validation at actions that publish, merge, or mutate an operator checkout. Preserve operator bytes and use the existing decision flow when intent or write authority is ambiguous. Provide compatibility for active work and stored evidence. Update the owning design records and affected C4 views. This brief authorizes planning review.

## Core dependencies

To be identified during epic planning.

## Feature breakdown

The Epic Team will create and sequence feature plans here.

## Open questions

- Which implementation risks should be resolved before the first feature starts?

## Decision log

- 2026-12-13 · Human · Brief approved through merge request review.

## Amendment log

- 2026-12-25 · A restored byte-identical plan can retain planning evidence on its original lineage. Stack checks record missing or divergent heads. Publication retains the integrated predecessor base and verifies the advertised target. Branch updates protect the live Epic plan and concurrent edits. Automatic reconciliation of broader divergence and the complete concurrent Epic journey remain open. See [delivery verification](../../epic_artifacts/epic_061_066_delivery_verification.md) for tested scope, limits and remaining acceptance work.
- 2026-12-25 · Narrowed Git recovery work to cross-lineage equivalence, stack and concurrent Epic convergence. Required mock end-to-end regressions for failures and retries.
