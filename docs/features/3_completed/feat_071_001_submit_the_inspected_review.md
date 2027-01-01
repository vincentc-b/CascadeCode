---
id: feat_071_001
title: Submit the inspected review
tier: feature
status: completed
parent: epic_071
children:
- task_071_001_001
depends_on: []
owners:
- feature_lead
- feature_architect
skills: []
parent_rev: 069997d23283386fce26b79d7f3144341fa08bbe
created: '2027-01-01'
updated: '2027-01-01'
provider: codex
flex_mode: false
models:
  feature_lead: gpt-6-astra
  feature_architect: gpt-6-sol
  swe: gpt-6.2-sol
reasoning:
  feature_lead: medium
  feature_architect: high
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
approved_at: '2027-01-01T02:42:14.645094+00:00'
---
# Submit the inspected review

## Parent Epic

epic_071

## Scope

An authenticated operator can submit the exact registered Feature or Epic review they inspected when the host and repository configuration can enforce the inspected destination and head. Return the actual target, host disposition, review link and any actionable limitation to the caller.

## Acceptance criteria

The Guard host submission Task owns the authenticated handler beside handle_post_review_recheck, GitHub and GitLab adapter capabilities beside tracking.merge_request_snapshot, and durable pending state per review generation. Preserve operator credentials, permitted merge method, checks, approvals and Cascade delivery prerequisites. Exercise head movement and a retarget during submission. Where destination safety cannot be guaranteed, return the reason and host link. Record an unresolved attempt before host I/O and coalesce concurrent submissions. Exercise policy refusal, queue admission, duplicate POST, interruption immediately after the durable write and a lost successful response. Observe before allowing another submission. Queue admission alone cannot confirm delivery.

## Host capability disposition

For the stock GitHub and GitLab adapters in this delivery, accept `unsupported` with the actual target, a specific destination-protection limitation and the host review link. No production-supported submission path is established. The documented [GitHub merge endpoints](https://docs.github.com/en/rest/pulls/pulls#merge-a-pull-request) and [GitLab merge endpoint](https://docs.gitlab.com/api/merge_requests/#merge-a-merge-request) expose a source-head precondition but no expected target ref and tip pair. Do not weaken the inspected-generation invariant or add a transactional host integration to satisfy a successful-path test.

Verify the production adapter selection through authenticated HTTP for both hosts, including a retarget after preflight: return unsupported without a host mutation. Supported submission, queue, concurrency and lost-response scenarios remain required orchestration coverage using explicitly identified simulated capabilities; they are not evidence of production host support. External merge observation and controller handoff remain available under the existing contracts.

This clarifies the approved unsupported fallback and the Epic cross-module constraint; it does not authorize a new host integration or remove architecture verification obligations. Reconcile the delivered designs and Code links to describe the actual production limitation. The existing landscape/context, containers and component owners remain unchanged because no new system, persistence boundary or authority is added. Existing native Code view and behavior obligations remain assigned to task_071_001_001.

## Data structures

Store the registered owner, repository, review number, source head, target ref and target head with the generation the operator inspected. Before calling the host, persist the attempt against that generation. Keep the latest authoritative disposition and review link available across requests and restart.

## API contracts

An authenticated Merge POST takes the owner and inspected review token. The service resolves credentials and route server-side, compares a fresh snapshot, and checks current delivery eligibility. A mismatch returns refreshed review facts for inspection. A supported adapter submits with enforceable head and destination protection. Return a bounded disposition, reason and host link for changed, unsupported, refused, queued, uncertain or confirmed outcomes. Recheck only observes. Pass confirmed observations to the controller contract.

## Logic flow

```mermaid
flowchart TD
  A[Inspect and submit] --> B{Current and enforceable?}
  B -->|No| C[Return reason and current review]
  B -->|Yes| D[Claim durable attempt]
  D -->|New claim| E[Submit once outside lifecycle lock]
  D -->|Existing claim or restart| F[Observe registered review]
  E -->|Queued or response lost| F
  E -->|Confirmed| G[Publish confirmed observation]
  F -->|Confirmed| G
  F -->|Still unresolved| H[Keep recheck available]
```

## Architecture and verification plan

### Diagram impact inventory

| Level / views | Owner and planned impact | Verification |
|---|---|---|
| Landscape and context: `cascade-landscape`, `cascade-context` | Existing operator, Git host and Cascade responsibilities remain; no new external system. | Feature Architect checks the submission boundary against the Epic proposal. |
| Containers: `cascade-containers` | Existing War Room, supervisor and repository persistence remain; no new deployment or queue service. | Trace HTTP admission through existing registry and host adapter. |
| Components: `cascade-war-room-components`, `cascade-supervisor-components` | HTTP owns authentication; existing review subsystem owns admission and persistence; host adapter owns submission facts. | Check relationships against actual delivered modules and component ownership. |
| Code: `cascade-war-room-http-code`, `cascade-watchdog-code` | task_071_001_001 adds real Merge handler, admission/attempt persistence and host submission symbols beside `handle_post_review_recheck`, `review_recheck_token`, registry update helpers and `merge_request_snapshot`. | Synchronize model/source contract, validate declaration kinds and source links, render locally and verify Explore to Code, Level up, deep links and pinned source opening. |
| Behavior: shared review design | task_071_001_001 reconciles durable claim → unlocked host I/O → observation and restart, preserving controller closeout ownership. | Authenticated HTTP tests with controlled adapter response order, durable state and submission counts; normal submission and crash/lost-response recovery. |

Reconcile cascade-war-room-http-code and cascade-watchdog-code with real handler, adapter and registry symbols. Verify source links and trace normal submission and restart against scripted adapters. Use the shared REQ-REVIEW-MERGE-001 contract and the Epic diagram inventory. The card Feature consumes these results.

The Epic proposal covers the landscape, context and container boundaries. This Feature uses the existing operator, Git host, service and review registry. Verify component responsibilities and source links against the delivered revision and reconcile the shared [review design](../../../cascade/DESIGN.md#operator-merge-and-delivery-confirmation) and [card design](../../../cascade/war_room/DESIGN.md#review-actions-and-closeout-feedback) with the implementation.

### Planning review evidence

Reviewed `cascade/DESIGN.md` and `cascade/war_room/DESIGN.md` against `review_routes.py`, `tracking.py`, `review.py`, `model.dsl`, `views.dsl` and the source contract. `REQ-REVIEW-MERGE-001` and `DEC-REVIEW-MERGE-001` own the durable attempt and host-versus-closeout boundary; the War Room design owns authentication, projection and card interaction. The shared flow already states claim before I/O, observation after an ambiguous response, and restart without resubmission. No DESIGN.md edit is needed for this planning revision; the Task owns reconciliation with its real symbols.

Full-stack decision: `cascade-landscape` and `cascade-context` already show the operator, Cascade and Git forge. `cascade-containers` already separates War Room, Service and Git-backed repository artifacts. `cascade-war-room-components` and `cascade-supervisor-components` already assign HTTP identity and review supervision. Existing `cascade-war-room-http-code` reaches `handle_post_review_recheck`; `cascade-watchdog-code` reaches `review_recheck_token` and `merge_request_snapshot`. The Task will add its actual Merge handler, adapter and durable attempt entry points to these native views and their source contract, keeping the existing component owners. The owning design's sequence covers normal submission, uncertain response and restart. No model source changes are proposed at planning time because the runtime and component boundaries remain the same; implementation code-node changes are required in the Task delivery.

Checked the view keys, semantic owners and source symbols in the committed model and the cited source declarations. Local source-contract validation, render, browser navigation and measured warm-path checks remain Task delivery obligations. Final design and diagram reconciliation will review the implemented diff before closeout.

## Task breakdown

- task_071_001_001 — Guard host submission; no Task dependencies.

**Guard host submission** owns the handler, both adapter contracts, registry persistence and their native Code links. Drive authenticated requests against scripted GitHub and GitLab responses. Check host submission counts, persisted identity and returned facts across concurrent requests and restart. Deliver the result contract to the card team.

## Risks & upward questions

Some host configurations may lack a safe conditional merge. Expose that limitation and retain the host review link.

## Decision log

None yet.

- `dec_001` · 2027-01-01 · Feature Architect · **Task boundary**
  Chose Keep guarded host submission in one backend Task, task_071_001_001..
  Rationale: Admission, host capabilities and durable attempt state share the same concurrency and restart invariant. One assignment permits complete HTTP-to-registry verification. Card UI and immediate controller reconciliation remain in their owning Features.
  Honors: Approved Feature scope and REQ-REVIEW-MERGE-001; no expansion of UI or dependency scope..

- `dec_002` · 2027-01-01 · Feature Lead · **Epic submission handoff**
  Chose Retain the approved plan and task_071_001_001 without revision; the Epic handoff is already explicit in its observable outcomes and verification..
  Rationale: Read the full active Task, Feature plan at 3c31fe514c5139aa51f2c78f636deb56ffb6c153, and cascade/DESIGN.md#operator-merge-and-delivery-confirmation. The Task explicitly exercises retarget between preflight and submission, safe refusal with reason and host link when destination protection cannot be enforced, and lost successful response recovery through observation of the exact persisted review generation. Confirmed observations cross the existing controller boundary; immediate wakeup remains owned by feat_071_002. No new requirement or architecture boundary is introduced, so no DESIGN.md or C4 change is required for this handoff. Native Code links, rendering/navigation and implementation verification remain delivery obligations, not completed evidence. The integration checkout is clean; implementation is active and no child delivery is available for review.
  Honors: Epic request epic_071:epic071-architect-submission-handoff; REQ-REVIEW-MERGE-001 and DEC-REVIEW-MERGE-001; existing Task ownership and approved scope..

- `dec_003` · 2027-01-01 · Feature Lead · **Stock host capability**
  Chose Accept the documented unsupported fallback for both stock adapters; no production submission capability is claimed or required without enforceable inspected destination protection. Retain the same Task and all remaining verification obligations..
  Rationale: In reply to task_071_001_001:task_071_001_001-destination-decision and review e5d1b1d815124e0aa26d2e3996a86318. Read the full Task, Feature and Epic, and shared merge design. Verified current GitHub merge (including asynchronous) and GitLab merge parameter documentation: source-head checks do not supply an expected destination ref/tip pair. Epic Cross-module constraints and Feature breakdown already permit host action where safe submission is unavailable. Revised Feature and Task clarify production refusal evidence versus simulated orchestration evidence; this supersedes the demand for a production happy path, not the safety invariant or remaining review findings. No new architecture boundary is proposed: shared DESIGN.md already specifies host fallback; Task retains final production-limitation prose, native Code links, rendering/navigation and revision-pinned evidence. No implementation or live host tests run in this planning turn.
  Honors: REQ-REVIEW-MERGE-001, DEC-REVIEW-MERGE-001, approved Epic unsupported fallback, Task implementation ownership and unchanged dependency scope..

- `dec_004` · 2027-01-01 · Feature Lead · **Final integration review**
  Chose The integrated Feature satisfies the approved scope and is ready for automatic closeout and PR publication; no additional Task is needed..
  Rationale: Reviewed the full Feature and completed Task, integrated diff a4a65fbb...9121d0aee, and Architect acceptance at 99b70bb. Merge d16b01ff6 preserves the accepted cascade, architecture and tests trees exactly (git diff 99b70bb HEAD -- cascade architecture tests is empty); checkout was clean. Authentication, server-resolved route, inspected generation admission, durable claim, coalescing and observation-only recovery remain within one Task. Production GitHub/GitLab return unsupported with preflight target, reason and review link; supported mutation scenarios are explicitly simulated. Confirmed observations retain controller acceptance ownership; immediate scheduling and card UI remain in their following Features. Relied on Architect evidence: 14 guarded HTTP cases, C4 source validation and Code browser navigation at 971c497, followed by the passing pre-dispatch durable-claim restart regression and acceptance at 99b70bb. No new tests run because integration changes no accepted implementation and exposes no additional interaction gap. Reviewed cascade/DESIGN.md and cascade/war_room/DESIGN.md against final source, native model/views and source contract changes: HTTP and watchdog Code views contain the real entry points; shared design describes persistence, unlocked I/O, recovery and stock-host limitation without delivery-history attribution. Landscape/context/container/component boundaries are unchanged because this uses the existing operator, forge, HTTP service, registry and controller owners. No further design/model edits required; no unresolved integration gap found. No live production submission support is claimed.
  Honors: Approved Feature plan and dec_003; REQ-REVIEW-MERGE-001 and DEC-REVIEW-MERGE-001; Architect Task acceptance; delegated implementation ownership and automatic publication workflow..

## Closeout

Completed child work: `task_071_001_001` (Guard host submission).
