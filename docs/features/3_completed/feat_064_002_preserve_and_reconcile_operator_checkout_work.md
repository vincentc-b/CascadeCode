---
id: feat_064_002
title: Preserve and reconcile operator checkout work
tier: feature
status: completed
parent: epic_064
children:
- task_064_002_001
- task_064_002_002
- task_064_002_003
- task_064_002_004
depends_on:
- feat_064_001
owners:
- feature_lead
- feature_architect
skills: []
parent_rev: 855e3afd57d4ce9d87764abc2aa5094caed34f1a
created: '2026-12-12'
updated: '2026-12-13'
provider: codex
flex_mode: false
models:
  feature_lead: gpt-6.2-sol
  feature_architect: gpt-5.6-sol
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
approved_at: '2026-12-12T21:21:55.249164+00:00'
---
# Preserve and reconcile operator checkout work

## Parent Epic

epic_064

## Scope

Deliver Epic criteria 5–6. Use the current checkout evidence before Epic review and during verified closeout. Preserve operator-local commits, staging and working bytes, rehearse the resolution privately, and reconcile compatible or cancelling changes under scoped authority. Use the accepted operator-decision flow for unclear intent or missing authority. Boss independently rechecks the original gate. Publication requires independent authorization and the normal review route. Never force-push shared branches.

## Data structures

- Bind one recovery generation to the registered Epic or Feature owner, objective and original gate, product and tracking identities, configured branch and remote, fresh local and remote heads, merge base, operation markers, and exact index and working material. The bounded display summary can omit paths. Full preservation evidence must account for all affected material before application.
- Keep recovery refs, index and tracked/untracked bytes, modes and absence markers, verified reconstruction and a rehearsal result in private Workspace storage. Classify net local changes against the merge base and current target as already delivered, cancelling, compatible, unrelated or conflicting. Keep provenance and recovery locations. Use typed waits for ambiguous intent, scope or unsupported material.
- Bind the desired local result and any accepted answer to the same capture and rehearsal. Retain an intent and observed outcome on the original durable action. Preservation, permission to publish, and independently verified delivery are separate facts.

## API contracts

- Workspace extends the existing `inspect_operator_trunk` entry and supplies private capture, restore proof and rehearsal operations. Capture returns an exact recoverable identity or a typed refusal; it does not mutate the operator checkout. Restore proof compares commits, stage entries, working and untracked bytes and modes.
- The accountable owner uses a fenced application operation backed by the original action. Refresh target and checkout immediately before changing branch, index or files. Use Git locking and guarded writes where applicable and preserve concurrent material on any ambiguous outcome. Keep a compatible proposal in an appropriate review only with separate publication authority. Keep unrelated material recoverable. Before replay, compare to both admitted input and rehearsed output. Only exact observed output can settle a missing result receipt. Partial, changed or unavailable state retains the originals and requires fresh reconciliation.
- `preflight_epic_review_trunk` and `_merged_epic_review_landed` retain the existing approval, route, merge-SHA CI, physical board and exact target checks. Use `synchronize_operator_trunk` and fresh inspection to verify local sync after authorized reconciliation. A pre-review success permits the original publication flow to re-evaluate. Verified closeout still requires Boss to prove the accepted merge independently.
- Reuse `publish_operator_request`, `submit_operator_answer`, exact GET and authenticated answer POST. Bind displayed safe diff evidence, objective, alternatives and consequences to the original request and checkout generation. Revalidate material at answer admission and owner application. Replay one accepted answer through the same queue identity. Refresh through a new generation on drift. Show authorized recovery locations and independent gate status without exposing private Git bytes or secrets in passive reads.

## Logic flow

```mermaid
flowchart TD
    Gate[Original review or closeout gate] --> Inspect[Pin checkout, target and owner]
    Inspect --> Capture[Preserve originals and prove reconstruction]
    Capture -->|Incomplete or unsupported| Wait[Retain state and report prerequisite]
    Capture --> Rehearse[Compare intent and rehearse privately]
    Rehearse -->|Ambiguous or needs authority| Answer[Persist generation-bound request and answer]
    Rehearse -->|Already authorized| Fence[Persist intent and recheck exact material]
    Answer --> Fence
    Fence -->|Changed| Wait
    Fence -->|Matches| Apply[Apply authorized local result]
    Apply --> Observe[Observe preservation and resulting checkout]
    Restart[Restart after intent or application] --> Observe
    Observe -->|Exact start and current authority| Fence
    Observe -->|Partial or changed| Wait
    Observe -->|Exact result| Postcheck[Boss independently rechecks original delivery gate]
```

## Task breakdown
- task_064_002_004

- task_064_002_001
- task_064_002_002
- task_064_002_003

1. **Private preservation and rehearsal** owns Workspace capture and independent reconstruction with a private rehearsal and typed comparison outcome. The real-Git fixture has six local and six remote commits, zero net local committed change against the merge base, two untracked amendments and distinct staged and unstaged bytes for the same file. Verify every original commit remains reachable through the private ref and reconstruct the original index, tracked working bytes and untracked paths, bytes and modes before any operator-checkout mutation.
2. **Checkout application and Boss postcheck** consumes the capture and rehearsal and owns authorized writes, restart settlement and independent readback through the existing review and closeout entry points. Depends on preservation and rehearsal. Verify the compatible result, a concurrent change and restart after application but before the receipt. Compare the fresh checkout to the admitted start and rehearsed result, settle an exact already-applied result once, and retain originals and ambiguous work for a fresh decision.
3. **Decision-bound conflict journey** joins the accepted request/answer flow to checkout evidence and the rechecked local outcome, and exercises the full real-Git and War Room journey. Depends on checkout application and Boss postcheck. Reuse the predecessor Feature’s durable request and answer on the original action. Present the relevant diff, then exercise stale and duplicate answers, upstream movement and fresh checkout evidence at apply.

## Architecture and verification

| Level and view keys | Owner and implementation anchors | Verification |
|---|---|---|
| Landscape and system context, `cascade-landscape`, `cascade-context` | Root [DESIGN.md](../../../DESIGN.md). Same operator, forge and Cascade. Recovery keeps the same publication boundary and introduces no external system. | Trace local recovery and an authorized review through the existing actors. |
| Containers, `cascade-containers` | [Cascade design](../../../cascade/DESIGN.md). Existing Service, repository checkout, and War Room serve recovery. Private evidence and action records use existing local authority with no new process or service. | Trace passive HTTP reads and authenticated submission to the existing owner queue and private product-checkout boundary. |
| Components, `cascade-supervisor-components`, `cascade-team-components`, `cascade-war-room-components` | The existing Boss-to-Workspace relationship carries inspection, preservation and independent verification. Workspace-to-Task ledger and War Room HTTP-to-Service already carry exact decision and answer routing. Owners refine these relationships when the new interface is concrete. CLI has no new reconciliation command. | Trace caller, owner and proof consumers at pre-review, at closeout and after a refused answer. Check links to owning designs. |
| Code, `cascade-workspace-code` | **Private preservation and rehearsal** in [Workspace](../../../cascade/workspace/DESIGN.md#operator-checkout-evidence). Use `inspect_operator_trunk` and existing private Git worktree patterns, then add real capture, reconstruction and rehearsal declarations. | Validate real Git reconstruction and normal/failure flows. Check Explore, Level up, deep-link restoration and pinned source. |
| Code, `cascade-workspace-code`, `cascade-boss-code`, `cascade-teams-code` | **Checkout application and Boss postcheck** in [Boss](../../../cascade/boss/DESIGN.md#epic-remote-acceptance), [Workspace](../../../cascade/workspace/DESIGN.md#remote-trunk-inspection-and-synchronization) and the [package review boundary](../../../cascade/DESIGN.md#delivery-and-review-boundaries). Anchor `preflight_epic_review_trunk`, `synchronize_operator_trunk`, `_merged_epic_review_landed` and the existing review authority. Add the actual guarded writer/resume and postcheck symbols. Extend Teams Code only if the Task changes a shared review collaborator. | Prove commit/tree/index/working readback and distinct pre-review and closeout identities. Exercise a stop between mutation and receipt, pending independent publication authority, and concurrent movement. Check native navigation and pinned source. |
| Code, `cascade-workspace-code`, `cascade-war-room-http-code`, `cascade-dashboard-code` | **Decision-bound conflict journey** in [War Room](../../../cascade/war_room/DESIGN.md#stored-observation-and-operator-submission) and [Workspace](../../../cascade/workspace/DESIGN.md#operator-decision-delivery). Anchor `publish_operator_request`, `submit_operator_answer`, `handle_get_operator_request`, `handle_post_operator_answer` and `operator_request_verification`. Model the concrete checkout generation verifier and outcome projection. | Compare passive read, current authenticated answer, stale and duplicate answers, restart, preservation and Boss gate readback. Check native navigation and pinned source. |
| Behavior | Each Task owns its lifecycle diagram. Workspace traces evidence, private recovery and crash replay. Boss traces independent review/closeout release. War Room traces answer admission and the owner handoff. | Trace one normal path and one failure or restart against the implemented code. |

The corrected planning architecture revision is `f968c9ce1dd63a8b945132bccf152598e93e830e`. The Feature proposal reuses the Epic-owned `code_boss_preflight_to_inspection` and `code_boss_landed_to_operator_sync` relationships and their existing contract entries. The model, views and source contract have no Feature delta after removing the duplicate additions. The proposal updates the Workspace and Boss designs to cross-link the existing inspection, synchronization and independent closure proof. Review included the root, Cascade package, Workspace, Boss and War Room designs. The War Room design already covers exact decision reads and authenticated submission. The [model](../../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/model.dsl), [views](../../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl) and [source contract](../../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/workspace.contract.json) pin the existing navigation. The Task acceptance criteria require native Code nodes for the new implementation. Route any changes to Epic-owned C4 inputs through an architecture amendment bound to the exact Feature plan and committed proposal.

The corrected proposal passed 45 source-contract tests and two architecture navigation UI tests. The contract has one relationship for each of the two affected endpoint pairs. The local Structurizr run produced all 25 bound SVGs from source and contract files matching the corrected proposal byte for byte. The focused design links and heading anchors resolve, and `git diff --check` passed. The earlier operator-decision Chromium journey passed on the initial proposal. The broader repeat on the corrected source was stopped after render verification and supplies no additional browser result. Exact browser navigation for new capture, writer and decision declarations remains Task acceptance evidence.

The original branch synchronization, operator trunk closeout and War Room request baseline had 12 passes. Thirteen cases stopped during fixture Epic activation with `provider_preflight_blocked`. The revised Task criteria require real-Git restart and concurrent-write evidence and warm-navigation measurements on the implemented views.

## Risks & upward questions

Checkout capture and apply cannot assume other Git or editor writers cooperate. Verify exact bytes around mutations and hold with a recovery reference when observation is incomplete. Retain in-progress Git evidence and leave unsupported operations for scoped operator resolution. Existing dependency verification is ready. The informational package review remains incomplete for unsupported host-tool acquisition sources.

## Decision log

- `dec_001` · 2026-12-13 · Feature Lead · **Architecture and verification**
  Chose Use three ordered Tasks and keep checkout recovery private and bound to the original action. Extend the existing Workspace, Boss and War Room paths..
  Rationale: Workspace must prove it can reconstruct the original state before an owner can apply a candidate. The conflict journey can then exercise the same fenced writer and independent Boss gate without a parallel decision flow or publication path.
  Honors: Epic criteria 5–6. The planning model links existing review gate readers to Workspace at 9b62d1300561e733818a045ebf3216071a5b9808. The planned Task owners will reconcile native Code views and durable designs against their implemented entry points..

- `dec_002` · 2026-12-13 · Feature Lead · **Architecture and verification**
  Chose Reuse the Epic-owned Boss preflight and landed-review relationships. Retain the Workspace and Boss design links. Require source-linked native Code views for new implementation in the three existing Tasks..
  Rationale: The existing model already connects both Boss callers to their Workspace entry points. The corrected proposal has no Feature C4 source delta. Workspace and Boss document the current call paths, including preflight refusal and the independent closeout gate. War Room already documents passive reads and authenticated answers. Task criteria specify exact reconstruction, concurrent-write and restart cases and require pinned navigation evidence. Future changes to Epic-owned model inputs require an architecture amendment.
  Honors: Epic criteria 5–6 and the Epic Architect’s duplicate-edge finding. Corrected planning architecture f968c9ce1dd63a8b945132bccf152598e93e830e. The previous pending publication belongs to the older plan and proposal. The Feature Architect must publish the corrected plan and proposal as a new exact tuple..

## Closeout

Completed child work: `task_064_002_001` (Private preservation and rehearsal), `task_064_002_002` (Checkout application and Boss postcheck), `task_064_002_003` (Decision-bound conflict journey).

<!-- cascade-feature-repair: action_id=feature_repair:feat_064_002:b399c4658f2def920e6ee4e5 generation=1 -->
