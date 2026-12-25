---
id: feat_065_006
title: Select the latest repair generation before terminal-phase interpretation
tier: feature
status: completed
parent: epic_065
children:
- task_065_006_001
- task_065_006_002
depends_on:
- feat_065_002
- feat_065_005
owners:
- feature_lead
- feature_architect
skills: []
parent_rev: 2c2353d518196b1ed90c965484051360061cc423
created: '2026-12-24'
updated: '2026-12-25'
provider: codex
flex_mode: false
models:
  feature_lead: gpt-6.2-sol
  feature_architect: gpt-6.2-astra
  swe: gpt-6.2-sol
reasoning:
  feature_lead: medium
  feature_architect: medium
  swe: medium
accepted_selection:
  schema: 1
  provider: codex
  models:
    epic_manager: gpt-6.1-sol
    epic_architect: gpt-5.6-sol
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
  document_revision: 21ac4fb3b4e01608fc6c4eecb7b958b85328e29b
  inventory_identity: sha256:c73982fbaa93bfe5321683637f548701cc470d250d578a9aa82f6e653d3de6b2
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:a385e3bcffac5cc46af78abd531b15d66f0475686b40466d89ded4f8823a014c
approved_at: '2026-12-25T01:28:44.886310+00:00'
---
# Select the latest repair generation before terminal-phase interpretation

## Parent Epic

epic_065

## Objective

Correct Boss closeout selection so the greatest durable open-review repair generation is selected before its phase is interpreted. A terminal `superseded_unexecuted` generation must remain authoritative history and must not allow an older waiting generation to reappear as the current obligation.

## Scope

- Correct `cascade/boss/rollup.py::_current_open_review_postcheck_matches`.
- Correct `cascade/boss/rollup.py::current_feature_obligation`.
- Prefer one shared, side-effect-free latest-generation projection if that is the smallest maintainable implementation; do not widen repair authority or mutate the action ledger.
- Add focused regression coverage for a waiting generation 1 followed by terminal `superseded_unexecuted` generation 2, with the original review independently proven.
- Obtain separate independent verification on the exact integrated commit/tree before Epic closeout is retried.

## Acceptance

1. Both Boss selectors choose the greatest repair generation before classifying its phase; terminal generation 2 cannot resurrect generation 1.
2. `superseded_unexecuted` remains non-admitted, non-executed and non-verified and grants no queue, publication, delivery or acceptance authority.
3. With an exact `accepted_original_review_proven` receipt, the postcheck path consumes original-review evidence rather than requiring a repair-generation receipt.
4. Missing or stale original-review approval, wrong URL/route/source/target, absent merge ancestry, missing or failed exact merge-SHA checks, changed generation, missing completion event, or unmatched independent receipt still fail closed.
5. Focused Boss/Watchdog tests cover normal closure, mixed-generation restart/replay and refusal cases. The exact candidate is independently rerun and pinned by commit/tree.
6. Epic publication is retried only after integration and independent evidence; all existing UI/native-navigation, live-GitHub, human-review, accepted-CI, provenance/current-authority, F1-F5 and recovery-authorization gates remain intact.

## Architecture impact inventory

- Landscape/system context: unchanged; no actor or external-system responsibility changes.
- Containers: unchanged; Boss, Watchdog, Feature action ledger and review registry retain their runtime/data boundaries.
- Components: unchanged; Boss consumes Watchdog and Feature repair projections through existing interfaces.
- Code: affected native view `cascade-boss-code`; existing nodes `current_feature_obligation` and `_current_open_review_postcheck_matches` already point to the exact source symbols. `cascade-feature-code` and `cascade-watchdog-code` remain interface references unless implementation changes there.
- Supplementary behavior: `cascade/boss/DESIGN.md`, `cascade/feature/DESIGN.md` and `cascade/watchdog/DESIGN.md` already state that the greatest/current generation is authoritative and that `superseded_unexecuted` falls back to independently proving the original review. No design or model edit is planned unless the implementation reveals a contract change.
- Verification: validate source contracts; run focused Boss rollup and Watchdog postcheck tests; trace accepted original-review closure and missing/stale evidence refusal; independently verify exact commit/tree and confirm Explore-to-Code/source anchors remain current if model bytes change.

## Sequencing

Implementation Task first, independent read-only verification Task second. Do not reopen or edit completed Features or mutate production from the Epic integration checkout.

## Data structures

Read feature_repair_actions by Feature within the lifecycle fence. Compare numeric generation across all relevant rows, retaining action_id, repair_route and phase together. Keep review registry pins, delivery view, independent Watchdog receipt and completion event separate. No ledger writes or new fields.

## API contracts

Keep both signatures and bool/CurrentFeatureObligation outputs. The postcheck scopes to open_review. Preserve other delivery routes in the obligation projection. A terminal disposition removes execution work only. Preserve verified repair identity checks and the existing no-repair path. Only fresh independent original proof can support original closure. Preserve completion-event recovery without treating a missing event as completed.

## Logic flow

1. Capture baseline commit, tree, loaded module path and observed results. Postcheck filters superseded rows before max. Obligation already excludes older waiting rows but filters other phases across history. Document which symptom reproduces in each selector.
2. Select maximum before testing eligibility. An active latest action retains its own gates. After generation 2 supersedes, refuse generation 1 with repair_generation_superseded and require accepted_original_review_proven for original closure. Exercise ordinary verified repair and original success.
3. Reopen durable state and replay stale callbacks in both input orders. Refuse mismatched proof before effects. Check idempotent completion and unchanged action history.

## Task breakdown
- task_065_006_002
- task_065_006_001

1. Implementation owner corrects both projections in place and adds focused regression tests.
2. Independent verifier depends on integrated implementation and records exact candidate evidence. Any candidate change invalidates that evidence.

## Architecture review

Under dec_049 propose no_diagram_change. Reviewed cascade/DESIGN.md and cascade/{boss,feature,watchdog}/DESIGN.md against architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/{workspace,model,views}.dsl. cascade-landscape and cascade-context retain actors and external review responsibility. cascade-containers retains repository persistence and service execution. cascade-team-components retains Boss consumption of Feature actions and Watchdog receipts. cascade-boss-code retains code_boss_obligation and code_boss_repair_postcheck_gate as functions in cascade/boss/rollup.py. Feature and Watchdog Code views keep the same producer contracts. Boss DESIGN already specifies fresh original evidence after supersession and restart fencing. Existing Feature disposition and Watchdog proof flows cover replay. Implementation owner reconciles any new or moved symbols with native views, source contract and owning designs before delivery. Independent verifier checks links, component ownership, source validation, supported render and Explore through Code, Level up, deep link and pinned source, recording gaps. Architecture publication belongs to Feature Architect before dispatch.

## Risks & upward questions

A stale runtime can disagree with the checkout. Report exact source and evidence to the Epic before recovery. Keep all Epic holds in force.

## Decision log

None yet.

- `dec_001` · 2026-12-25 · Feature Lead · **Architecture impact inventory**
  Chose no_diagram_change for the in-place Boss selector correction.
  Rationale: Both native Function nodes resolve to existing rollup entry points. Ordering ledger reads before phase checks implements the documented restart contract with identical actors, stores, interfaces and receipt owners. Boss DESIGN already requires fresh original proof after supersession.
  Honors: epic_065 dec_049.

## Closeout

Completed child work: `task_065_006_001` (Select the latest durable generation in both Boss closeout paths), `task_065_006_002` (Independently verify Boss closeout on the exact integrated Feature commit and tree).
