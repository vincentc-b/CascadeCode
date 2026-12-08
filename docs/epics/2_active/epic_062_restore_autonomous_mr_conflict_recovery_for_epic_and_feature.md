---
id: epic_062
title: Restore autonomous MR conflict recovery for Epic and Feature Teams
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
created: '2026-12-07'
updated: '2026-12-08'
provider: codex
flex_mode: false
models:
  epic_manager: gpt-6-sol
  epic_architect: gpt-6.1-sol
  feature_lead: gpt-6-sol
  feature_architect: gpt-6.2-astra
  swe: gpt-6.2-sol
reasoning:
  epic_manager: high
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
    epic_manager: gpt-6-sol
    epic_architect: gpt-6.1-sol
    feature_lead: gpt-6-sol
    feature_architect: gpt-6.2-astra
    swe: gpt-6.2-sol
  reasoning:
    epic_manager: high
    epic_architect: high
    feature_lead: medium
    feature_architect: medium
    swe: medium
  flex_mode: false
  document_revision: 96aaf0564fede34d026accd6d40ec363185c3ea7
  inventory_identity: sha256:8799d902ee14ff7268829cc6a84b21755260fb0d857a2a690d49ebc613b6c5ee
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:0ea20d1bb582e879ef5ac28d72311ff029d03f8c93eee5bbe1d5cf0cadb1f507
---
# Restore autonomous MR conflict recovery for Epic and Feature Teams

## Intent

Restore the existing Epic 035 mandate and protect it against regression during the Epic 051 review-repair evolution. Epic and Feature Teams own their open integration merge requests (MRs) until independently verified delivery. They must have agency to fetch current target/source refs, integrate target changes, resolve semantic conflicts, run relevant validation and publish the same owned source branch without operator shell intervention. Review polling and merge-conflict detection must be deterministic, not agentic, to conserve tokens. Investigation of commit 08fd7ad4 (task_051_003_002, 2026-11-27) found that production-normalized confirmed conflict observations enter cascade/review_health.py::_route_actionable_review_health, which rejects Epic owners with feature_repair_owner_missing; the existing two-tier conflict path is reached only for older unnormalized observations. This is a regression of an approved requirement, not a request for a new review architecture. Epic 059's separate post-merge operator checkout synchronization refusal is not evidence of an MR conflict and is not authority for teams to modify operator main.

### Success criteria

1. Reproduce the confirmed normalized-review routing regression before fixing it: an open Epic-owned MR targeting configured product trunk, with fresh exact source/target heads and confirmed merge conflict, must route once to its accountable Epic Team rather than feature_repair_owner_missing. Preserve the existing generation-bound Feature conflict/repair path for MRs targeting their owning Epic (including supported stacked-review routing). Use the existing action, owner and lifecycle contracts, not a parallel repair mechanism.
2. Use the existing deterministic supervisor review poll, lifecycle/target-movement checks and manual health nudge to observe both tiers without model calls. Detect actual conflicts and stale/changed head pairs, distinguish mergeable drift, pending checks, human review/approval, transient forge or unknown evidence, and persist a typed current outcome. Healthy, unchanged passive, pending and unavailable observations must incur no paid turns; unchanged actionable observations must rejoin the same bounded durable generation rather than wake another owner. Prove this independently of optional health-audit scheduling and without mutation or model calls on War Room GET/refresh.
3. Demonstrate each accountable team can operate its actual registered owned checkout: fetch exact source/target refs, rebase or otherwise safely integrate the target under existing policy, inspect and resolve relevant conflicts, run repository-required validation and update the original MR source with exact remote-head fencing. Recheck ownership, current review identity, source/target, cancellation, approval, clean/unrelated paths and single-writer authority at each mutation boundary; preserve accepted history and physical board validity. Never push or rewrite the target or operator trunk. No replacement PR or forced merge.
4. Preserve review identity, source/target pinning, approval, checks, durable action/repair generation and finite incident budgets across repeated observations, process restart, remote-head movement and concurrent requests. Verify the published result independently against the new exact source/target and required checks, then use existing verified integration/retirement gates; do not treat a queued turn, clean mergeability or accepted forge merge alone as successful resolution. Surface owning team, current MR, observed heads, conflict/repair status, and actionable next prerequisite in War Room, distinguishing passive waits and operator-only local-trunk sync failures.
5. Prove production-normalized forge paths for an Epic MR into configured trunk and Feature MR into owning Epic using isolated real Git repositories, scripted GitHub/GitLab transport where required, real ownership/admission and queue delivery, semantic conflict, validation, same-branch publication, fresh postcheck, and restart/deduplication. Include clean and unchanged polls with zero provider calls, pending/unknown checks, stale heads/lease refusal, failed validation, unavailable/dirty checkout, and concurrent owner admission. Confirm existing Feature CI/feedback repair behavior and normal Epic/Feature review gates remain intact. Update owning DESIGN.md and affected C4 model/views and validate the contracts against the implementation.

## Macro-architecture

To be developed by the Epic Manager and Epic Architect after activation.

## Cross-module constraints

Extend Epic 035 and Epic 051 implementations; reuse cascade/automation.py, review_health.py, tracking.py, resolution_actions.py, team_review_recovery.py, review_rebase.py, review_validation.py, the Feature repair contract, and existing lifecycle ownership, queue, metering and postcheck authorities. Preserve least privilege: owned source refs only, exact source lease for any history rewrite already permitted by policy, bounded validation and operator-local work preservation. Do not broaden ordinary planning scratch access, authorize unattended target writes, auto-approve or bypass CI, or retry ambiguous/outage evidence with paid turns. Keep optional health audit separate from deterministic open-review polling. Scope this brief to restoration and end-to-end regression proof of the existing mandate, not a redesign of the closeout or merge policy. Filing authorizes planning review only.

## Core dependencies

To be identified during epic planning.

## Feature breakdown

The Epic Team will create and sequence feature plans here.

## Open questions

- Which implementation risks should be resolved before the first feature starts?

## Decision log

- 2026-12-07 · Human · Brief approved through merge request review.

## Amendment log

_(none)_
