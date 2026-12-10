---
id: epic_063
title: Dispatch accountable agents on failed periodic system checks
tier: epic
status: active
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
updated: '2026-12-10'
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

## Macro-architecture

To be developed by the Epic Manager and Epic Architect after activation.

## Cross-module constraints
Build on Epics 035, 051 and 062, the existing Watchdog/automation review polling, review_health.py, tracking.py, repair/admission/queue/incident-budget/postcheck contracts and War Room projections. Coordinate with Epic 058 (unfinished lifecycle liveness) and Epic 050 (optional configurable project agents): system checks are deterministic supervisor work, not scheduled free-form agent conversations. Keep the existing optional expensive health audit separate from lightweight checks. Make the first implementation narrow and reuse existing check adapters; demonstrate the common failure-to-owner dispatch contract before adding new check families. No new independent scheduling or persistence authority, no automatic Git target rewrite/merge, no CI or human approval bypass, no arbitrary log-driven command execution, no unrestricted agent permissions or paid-turn retry storms. Preserve operator-local work and distinguish it from owned review branches. Filing this brief authorizes planning review only.
Team self-health must reuse the same check/admission/dispatch/postcheck contract, with Epic 058 as the lifecycle-liveness coordination point. Preserve the distinction between owned integration branches and personal operator checkout: known system-generated evidence should be persisted in its designated durable authority rather than silently dirtying main; mixed or uncertain provenance is never inferred to be system-owned. Any change to the verified closeout/trunk synchronization contract must be explicitly designed, reviewed and tested, not bypassed. Preserve all previously approved MR checks and acceptance criteria.

## Core dependencies

To be identified during epic planning.

## Feature breakdown
- feat_063_002
- feat_063_001

The Epic Team will create and sequence feature plans here.

## Open questions

- Which implementation risks should be resolved before the first feature starts?

## Decision log

- 2026-12-09 · Human · Brief approved through merge request review.

## Amendment log

_(none)_
