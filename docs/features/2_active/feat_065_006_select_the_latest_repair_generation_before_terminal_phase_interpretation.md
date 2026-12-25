---
id: feat_065_006
title: Select the latest repair generation before terminal-phase interpretation
tier: feature
status: active
parent: epic_065
children: []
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

## Scope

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

TBD.

## API contracts

TBD.

## Logic flow

```mermaid
flowchart TD
  A[Start] --> B[End]
```

## Task breakdown

_(empty — Feature Team mints tasks after dispatch)_

## Risks & upward questions

None.

## Decision log

None yet.
