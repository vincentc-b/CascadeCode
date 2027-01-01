---
id: feat_071_003
title: Operate and verify the review from the cards
tier: feature
status: completed
parent: epic_071
children:
- task_071_003_001
- task_071_003_002
depends_on:
- feat_071_001
- feat_071_002
owners:
- feature_lead
- feature_architect
skills: []
parent_rev: 0c3c3201bc0dbfe5bc99365ee68bb509a75620d8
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
approved_at: '2027-01-01T02:42:20.245248+00:00'
---
# Operate and verify the review from the cards

## Parent Epic

epic_071

## Scope

On a Feature or Epic card an operator can inspect the registered review and actual destination as last inspected. Stock GitHub and GitLab require the host fallback: explain why Cascade cannot guarantee the inspected destination branch and commit during submission, link to the registered review for current host state, and keep Recheck now available after an external merge. Offer in-card Merge only when guarded submission capability permits. Show host confirmation while Cascade closeout is still pending. Show the current step and blocker owner even if the full board refresh is delayed.

## Acceptance criteria

Assign Show merge and closeout on cards and a separate Independently verify the operator journey Task. Mint both with skills: ["skills/ui-design/SKILL.md"], verify persisted metadata and mirrored Skills sections, and sequence verification against the delivered implementation revision. Use Operate guidance, PRODUCT.md, cascade/war_room/UI-DESIGN.md and existing row controls and tokens. Keep long stacked targets readable and changed destinations available for inspection. Announce queued, unknown, blocked, changed, merged and closeout states in text. Preserve keyboard focus and recheck access during updates and prevent stale responses from regressing confirmed outcomes. Update operator guidance.

Both stock adapters (GitHub and GitLab) require the host fallback under Epic decision dec_002. On both card tiers show the actual destination, explain that Cascade cannot guarantee the inspected destination throughout host submission, and expose the registered host review link. Keep Recheck now available after merging there. Show host confirmation while closeout remains pending. Treat simulator-only submission success as orchestration evidence in operator guidance and closeout; stock adapter refusal evidence remains owned by feat_071_001.

### Surface brief
- Audience/job: engineering operators inspecting and completing registered Feature and Epic reviews from existing War Room cards; mode Operate.
- Flow: inspect actual head/destination and host link; submit only with capability or follow the host fallback; recheck; distinguish host confirmation from Cascade progress and blocker owner.
- Conventions/ownership: reuse PRODUCT.md, cascade/war_room/UI-DESIGN.md and existing war_room.js/war_room.css row controls and tokens. Implementation owns scoped card/projection refinements, not a visual-system redesign.
- States/content: missing review, loading, unsupported, permission refusal, changed target/head, queued, uncertain, confirmed with pending closeout, delivered; include long stacked branch names and URLs. Inspect 1280px and 390px representative viewports, both system preferences, text enlargement and keyboard focus. The board retains its documented fixed dark palette.
- Experience evidence: destination and fallback reason readable together, registered link and recheck keyboard reachable, current step and owner understandable without color, focus preserved across updates, durable outcomes restored after navigation/reload.

## Data structures

Each row consumes its registered review identity and generation, displayed head and destination, capability and review link. Render host disposition separately from Cascade's step and blocker owner. Bind transient request and focus state to the current row. Restore durable outcomes from the server on reload.

## API contracts

Merge sends the inspected token to the authenticated action. Recheck now requests an observation for that review. Apply an action response only to its matching row and generation. Reconcile late board responses with newer observed progress. A changed destination requires inspection before submission, and an unresolved submission keeps the host link and recheck available.

## Logic flow

```mermaid
flowchart TD
  A[Open Feature or Epic card] --> B[Inspect linked review and actual target]
  B --> C{Guarded submission available?}
  C -->|No: stock GitHub and GitLab| S[Show last inspected destination and guard limitation]
  S --> L[Open registered host review for current state and merge there]
  L --> R[Recheck now]
  C -->|Yes| M[Merge with inspected token]
  M --> D{Action result}
  R --> D
  D -->|Changed| B
  D -->|Blocked, queued or uncertain| E[Show reason, host link and recheck]
  D -->|Confirmed| F[Show merged and current closeout step]
  F --> G[Show delivery or remaining blocker]
  H[Return to card or reload] --> A
```

## Architecture and verification plan

### Diagram impact inventory
| Level / view keys | Owning design and source anchors | Required change and owner | Verification |
| --- | --- | --- | --- |
| Landscape / cascade-landscape; context / cascade-context | DESIGN.md; cascade/DESIGN.md | Unchanged: the same operator, Cascade and Git host participate; no external actor or integration is added. Implementation reconciles final diff. | Trace host fallback and confirmed observation across existing boundaries. |
| Containers / cascade-containers | cascade/DESIGN.md | Unchanged: browser, service, repository registry and test-only delivery fixture remain in existing runtime/data boundaries. No new persistence or service. | Check reload uses registered observation, not a browser delivery store. |
| Components / cascade-war-room-components | cascade/war_room/DESIGN.md | Existing dashboard/HTTP owners retained; implementation reconciles card-to-route responsibilities. | Trace card action, authenticated route and projection in normal and unsupported cases. |
| Native Code / cascade-dashboard-code | cascade/war_room/DESIGN.md; static/war_room.js buildRow; cascade/review.py feature_review_views, _epic_recovery_projection | Implementation adds or reconciles significant action/reconciliation helpers and relationships in model.dsl and workspace.contract.json; preserve component ownership and true declaration kinds. | Source-contract validation; pinned source opening; stale generation/board response test. |
| Native Code / cascade-war-room-http-code | cascade/war_room/DESIGN.md; review_routes.py handle_post_review_merge, handle_post_review_recheck | Planning proposal clarifies existing merge route disposition/fallback description. Implementation reconciles any projection changes, retaining authenticated route contracts. | Follow inspected token through route; unknown/unsupported response retains observation. |
| Components / cascade-delivery-components; Code / cascade-delivery-code | DESIGN.md scripted delivery boundary; existing test fixture anchors | Independent verification owns reconciliation of new significant scripted journey entry points with native Code nodes and source contract, using the existing test-only boundary. | Real browser/routes/controller scenario with polling held back, persisted effects and replay; simulator limitations explicit. |
| Supplementary behavior | cascade/war_room/DESIGN.md review-actions-and-closeout-feedback; cascade/DESIGN.md operator-merge-and-delivery-confirmation | Planning adds card fallback/observation flow and transient-state ownership. Implementation reconciles it against delivered code. Shared review design needs no planning edit: it already documents stock refusal, persisted pending attempts, scoped wakeup and recovery. | Trace normal host merge → recheck → pending closeout and lost/late response → reload without resubmission. |

Independent verification follows context → containers → components → native Code, Level up, deep-link restoration and representative pinned sources. Exercise stale renamed/deleted symbols or ownership using isolated fixtures; record warm artifact reuse and process/render bounds with measurements. Do not alter accepted snapshots or bypass revision-pinned publication. Rendering alone is not navigation evidence.

### Independent evidence
Drive the real browser, routes and controller with a scripted host and local repository, keeping scheduled polling held back. Cover a stacked Feature, last Feature and Epic, external merge, changed revision/target, policy refusal, queue admission, lost successful response and delayed board refresh. Check events and persisted effects without fixed sleeps or live merges. Verify desktop and narrow layouts, both system color preferences, keyboard activation, navigation away and back, reload and recovery. Record the tested revision, rendered evidence and dispositions for material findings.

The Epic proposal covers the landscape, context and container boundaries. This Feature uses the existing operator, Git host, service and review registry. Verify component responsibilities and source links against the delivered revision and reconcile the shared [review design](../../../cascade/DESIGN.md#operator-merge-and-delivery-confirmation) and [card design](../../../cascade/war_room/DESIGN.md#review-actions-and-closeout-feedback) with the implementation.

### Planning review and limitations
Reviewed the scoped sections of cascade/DESIGN.md, cascade/war_room/DESIGN.md, the architecture README, model.dsl and views.dsl against review.py, review_routes.py and buildRow. The existing registry owns durable attempts/observations; card state is transient. The committed proposal must be reconciled against implementation before completion. Final render/navigation and browser evidence belong to the sequenced independent Task, not this source-only planning review.

Applied skills/ui-design/SKILL.md 1.0.0 and the pinned archive's full SKILL.md, shape.md and operate.md, reusing the approved brief without another discovery round. Verified archive/engine SHA-256 and engine 0.1.51+engine. Resolved and byte-compared staged PRODUCT.md and explicit UI-DESIGN.md for war_room.js using ProjectContext.colocated in this checkout. Native context --command shape and design-lookup overview --panel exited 0 in private offline scratch with 30-second limits. RESOLVED_CONTEXT matched the staged root, existing target and explicit documents; --panel resolved to #1a1d24. The design-md-dead-path diagnostic is the expected architecture-link limitation in the selected-file scratch context; original architecture files remain untouched by staging. No native critique/audit or rendered validation is claimed.

## Task breakdown
- task_071_003_002
- task_071_003_001

1. **Show merge and closeout on cards** integrates both backend Features, updates the existing row controls, projections, status announcements and operator guidance, and delivers a candidate revision.
2. **Independently verify the operator journey** depends on that candidate. Drive the browser, HTTP routes and controller using scripted host outcomes. Record the candidate SHA, rendered evidence, observed events and a disposition for each material finding. The Feature team assigns the scoped UI skill to both Tasks at mint time.

## Risks & upward questions

Hold an older board response before the external merge. Activate Recheck now and wait until the selected card visibly shows host confirmation alongside pending Cascade closeout; then release the older response and verify both facts survive on that card. The registry remains the durable state owner.

## Decision log

None yet.

- `dec_001` · 2027-01-01 · Feature Architect · **Scope**
  Chose Carry Epic dec_002 host fallback into both card implementation and independent verification assignments..
  Rationale: Both stock adapters lack destination protection during submission. Cards must expose actual destination, reason, registered host link and recheck after external merge, and distinguish confirmed host state from pending closeout. Simulator success establishes orchestration only; backend refusal evidence stays with feat_071_001.
  Honors: Epic dec_002; REQ-WARROOM-MERGE-001; REQ-REVIEW-MERGE-001.

- `dec_003` · 2027-01-01 · Feature Architect · **Architecture and verification plan**
  Chose Commit the card observation/fallback proposal at a961e29ec; assign final Code reconciliation to task_071_003_001 and independent journey/navigation evidence to task_071_003_002..
  Rationale: Reviewed scoped cascade/DESIGN.md and cascade/war_room/DESIGN.md plus existing model/views/source anchors. Added card transient-state ownership and fallback/reload flow; clarified native HTTP Code description. C4 source-contract validation and git diff --check passed. Landscape/context unchanged because actors stay the same; containers unchanged because existing service/registry/test boundaries suffice. Shared cascade/DESIGN.md needs no planning change because it already explains persisted attempts, stock refusal, scoped wakeup and recovery. Actual render/navigation and browser evidence remain assigned to delivered-candidate verification, not claimed complete.
  Honors: Design skill implementation-depth contract; Feature diagram impact inventory; REQ-WARROOM-MERGE-001; DEC-REVIEW-MERGE-001.

- `dec_004` · 2027-01-01 · Feature Lead · **Scope**
  Chose Align Scope and Logic flow with Epic dec_002 capability branching and require the precise delayed-board sequence on the delivered candidate..
  Rationale: Saved Feature Scope/Logic now distinguish stock-host fallback from capability-permitted submission. Revised independent verification Task requires Recheck confirmation and pending closeout to be visible together before releasing the stale response. Both Tasks retain persisted UI skill metadata and mirrored Skills sections; verifier depends on implementation and records candidate SHA. Implementation Task already covers backend integration, host fallback, pending closeout and stale responses, but its attempted clarification was refused because live execution owns it; convey the clarification through the existing team workflow and revise between coding turns if needed. Reviewed cascade/war_room/DESIGN.md fallback flow and registry ownership: existing committed proposal already expresses this capability branch, so no design/model change is required for this wording clarification. Existing full-stack inventory remains applicable; final source/navigation/browser evidence remains delegated.
  Honors: Epic dec_002; REQ-WARROOM-MERGE-001; existing two-Task scope and child ownership..

- `dec_005` · 2027-01-01 · Feature Lead · **Verification findings**
  Chose Accept the immediate closed-unmerged Recheck response ambiguity as a limited feedback issue, conditional on independent evidence that the subsequent card projection identifies closure, retains the registered host link, and produces zero delivery/completion events. Keep restart/recovery and cross-row/generation isolation verification in the existing Task scope..
  Rationale: Task 002 reports candidate 6ba10d96f returns HTTP 200 waiting/review_observation_unavailable for a scripted closed review and then persists observed_review_state=closed without completion. Source inspection confirms review_routes.handle_post_review_recheck uses that generic fallback when reconciliation returns no outcome, while war_room.js has an explicit closed_unmerged presentation and owner recovery instruction. The generic immediate response alone neither claims success nor authorizes delivery; its short-lived ambiguity is acceptable if the card recovers the specific state. Persistent misleading state, missing host access, or any false completion remains blocking. Reuse existing focused checks for restart and row isolation when they exercise the required behavior against the delivered revision; browser reload alone does not prove server restart, and a same-row stale board check alone does not prove cross-row isolation. Reviewed cascade/war_room/DESIGN.md review-actions-and-closeout-feedback: registry ownership, transient row state and recovery already cover this disposition, so no design/model changes or new views are warranted. This is a finding disposition and evidence clarification, not a requirement waiver or a claim that unrun checks passed.
  Honors: Task 002 Observable acceptance and Independent verification scope; REQ-WARROOM-MERGE-001; approved two-Task scope; delegated implementation ownership..

- `dec_006` · 2027-01-01 · Feature Lead · **Final integration review**
  Chose Accept the integrated Feature at 524cb5d03 for automatic closeout and PR publication; retain the approved scope and dec_005 disposition..
  Rationale: Both children are canonically completed with scoped UI skills in metadata and mirrored Skills sections. Reviewed both complete Task briefs, Feature criteria, combined diff, README guidance and independent closeout docs/task_artifacts/task_071_003_002/closeout.md. The integrated cascade runtime is byte-identical to implementation candidate 6ba10d96f89b00ad463936903e639bac2aa2d8f5; changes after accepted verifier 41389361ce975b7f4466eb15ddcf9d855f1ee48c are Task status only. Reused Architect acceptance and recorded 49 card/API checks, recovery process replacement and HTTP restart, stale-board confirmation/pending-closeout sequence, cross-row/generation isolation, Feature stacked/final/closed outcomes and two real rendered architecture navigation families. Stock GitHub/GitLab fallback and scripted-only submission limits agree with operator guidance. dec_005 condition is met by explicit subsequent closure, retained host link and zero completion. Reviewed root DESIGN.md, cascade/DESIGN.md, cascade/war_room/DESIGN.md and model/views/source contract: card helper/projection and test-only journey nodes have matching owners and source anchors; normal host-recheck and failure/reload flows preserve registry ownership. Landscape/context/container boundaries remain unchanged because actors, service, registry and test boundary are unchanged. No further design edit required. git diff --check passed and checkout was clean. No new tests run: accepted evidence covers interactions and no runtime change or uncovered material risk justifies repetition. Retain disclosed limits: scripted host/local repository evidence is not live adapter certification; full daemon kill during dispatch, full-page zoom, screen-reader output, quantitative contrast and advisory detector are not claimed. Existing render timing measurements are local observations, not latency guarantees.
  Honors: Epic dec_002; Feature acceptance criteria and diagram impact inventory; REQ-WARROOM-MERGE-001; accepted Task 001 and Task 002 reviews..

## Closeout

Completed child work: `task_071_003_001` (Show merge and closeout on cards), `task_071_003_002` (Independently verify the operator journey).
