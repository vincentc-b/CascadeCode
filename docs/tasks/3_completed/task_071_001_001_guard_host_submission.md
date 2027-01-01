---
id: task_071_001_001
title: Guard host submission
tier: task
status: completed
parent: feat_071_001
children: []
depends_on: []
owners:
- swe
skills:
- skills/design/SKILL.md
parent_rev: 26e7864c4adbee491c52321a45c2d00a81fa986a
created: '2027-01-01'
updated: '2027-01-01'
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
    epic_manager: gpt-6.2-astra
    epic_architect: gpt-6.2-astra
    feature_lead: gpt-6-astra
    feature_architect: gpt-6-sol
    swe: gpt-6.2-sol
  reasoning:
    epic_manager: medium
    epic_architect: high
    feature_lead: medium
    feature_architect: high
    swe: medium
  flex_mode: false
  document_revision: a6f9883f139d1c5906050710a08651d6da332d79
  inventory_identity: sha256:46f4f3c62f2dd0edee602e94027326f2fb33e146bc379fd8b06ddc16086ffd06
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:7420458aecc01e5efa48f3eef71334e96db3e7ce5d80c3953fb68ef6459f3d3d
---
# Guard host submission

## Parent Feature

[feat_071_001](../../features/2_active/feat_071_001.md)

## Depends on

None.

## Objective
Implement the authenticated backend operation for an operator to submit exactly the registered Feature or Epic review and destination they inspected. Own the handler, GitHub/GitLab adapter capability contracts, durable attempt state, result projection and native Code links together. Follow the parent Feature and shared REQ-REVIEW-MERGE-001 / DEC-REVIEW-MERGE-001 in cascade/DESIGN.md.

## Observable outcomes
- Add the Merge POST beside handle_post_review_recheck in cascade/war_room/review_routes.py. Accept an owner and inspected token; authenticate through the existing human verifier. Resolve repository, review, host route and credentials server-side. Reject unauthorized or malformed requests without host submission.
- Bind the inspected generation to registered owner, repository, review number, source head, target ref and target head. Compare fresh authoritative facts and current Cascade delivery eligibility before admission. Return changed facts for fresh inspection on mismatch, including stacked Feature targets.
- Add submission capabilities beside cascade/tracking.py:merge_request_snapshot for both GitHub and GitLab. Preserve permitted merge method, checks, approvals and operator credential boundaries. Only submit when host/repository configuration can enforce both inspected head and destination throughout the operation. A fresh preflight alone does not protect a retarget race. Unsupported configurations return a bounded actionable reason and host review link.
- Persist an unresolved attempt against the exact generation before host I/O. Coalesce simultaneous or repeated requests and perform host I/O outside the lifecycle lock. Persist latest authoritative disposition and review link across requests and restart; do not overwrite peer registry changes or newer generations.
- Observe an existing unresolved attempt before considering any subsequent submission. Recheck, refresh and service restart must not resubmit. Cover interruption after persistence but before I/O and loss of a successful host response. Do not infer that no submission occurred from an ambiguous result.
- Return bounded changed, unsupported, refused, queued, uncertain or confirmed disposition with actual target, reason and host link; expose no credentials or raw provider diagnostics. Queue admission alone never confirms delivery.
- Supply confirmed observations through the existing controller boundary and document the result interface for the following reconciliation and card Features. Immediate controller wakeup implementation belongs to the reconciliation Feature; retain existing closeout gates.

## Feature decision: stock host capability

For the stock GitHub and GitLab adapters in this delivery, accept `unsupported` with the actual target, a specific destination-protection limitation and the host review link. No production-supported submission path is established. The documented [GitHub merge endpoints](https://docs.github.com/en/rest/pulls/pulls#merge-a-pull-request) and [GitLab merge endpoint](https://docs.gitlab.com/api/merge_requests/#merge-a-merge-request) expose a source-head precondition but no expected target ref and tip pair. Do not weaken the inspected-generation invariant or add a transactional host integration to satisfy a successful-path test.

Verify the production adapter selection through authenticated HTTP for both hosts, including a retarget after preflight: return unsupported without a host mutation. Supported submission, queue, concurrency and lost-response scenarios remain required orchestration coverage using explicitly identified simulated capabilities; they are not evidence of production host support. External merge observation and controller handoff remain available under the existing contracts.

This clarifies the approved unsupported fallback and the Epic cross-module constraint; it does not authorize a new host integration or remove architecture verification obligations. Reconcile the delivered designs and Code links to describe the actual production limitation. The existing landscape/context, containers and component owners remain unchanged because no new system, persistence boundary or authority is added. Existing native Code view and behavior obligations remain assigned to task_071_001_001.


## Verification
Drive real authenticated HTTP routes against controlled GitHub and GitLab adapters and durable registry state. Assert actual submission counts and persisted/returned identity for normal supported submission, unauthorized request, stale head, target-head change, retarget between preflight and submission, unsupported destination protection, policy refusal, queued admission, concurrent duplicate POSTs, interruption immediately after durable write, and lost successful response followed by observation/restart. Use synchronization events and scripted response order rather than sleeps. Demonstrate a safe refusal where a host cannot guarantee destination protection; do not claim a supported successful path without enforceable semantics.
Reuse tests/war_room/test_open_reviews_api.py and tests/feature/test_review_registry_races.py where useful, and affected tracking/review tests. Exercise Feature and Epic owners and a stacked target. Verify Recheck remains observation-only and queued/uncertain outcomes do not close delivery. Record exact candidate revision, commands, results and remaining limitations.

## Architecture and documentation
Own implementation reconciliation of cascade/DESIGN.md, cascade/war_room/DESIGN.md and affected architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5 model, views and source contract. Add the real Merge handler to cascade-war-room-http-code and actual adapter/admission/attempt-persistence entry points to cascade-watchdog-code under their correct component owners. Starting anchors are handle_post_review_recheck, merge_request_snapshot, review_recheck_token and the existing registry lock/update functions in cascade/review.py; names for new symbols are implementation choices.
Use native custom Code views with cascade.codeComponent, cascade.parent, cascade.sourcePath and cascade.sourceSymbol, and accurate native declaration kinds. Keep source contract and model synchronized. Explain durable attempt ownership, fresh admission, unlocked host I/O, observation and restart in the owning design; link parent/component/code views and source.
Validate source contracts and supported local rendering. Verify context → container → component → Code, Level up, deep-link restoration and representative pinned source links. Check stale renamed/deleted symbols and ownership links; confirm warm navigation reuses artifacts and retains render bounds. Record measured evidence and any unavailable checks. Review landscape/context/container and component views against the actual diff; unchanged levels need scope-specific reasons. Do not rewrite accepted snapshots or bypass revision-pinned publication.
Reconcile the parent diagram inventory and review documentation for duplicated requirements or delivery-history attribution before closeout.

## Out of scope
Card markup, styling and interaction implementation; immediate reconciliation scheduling owned by the following Feature; dependency installation/upgrades; administrative policy bypass, force merges, and a new generic job/retry framework. This is backend-only, so no skin work or UI-design skill assignment is required.

## Skills

- skills/design/SKILL.md
