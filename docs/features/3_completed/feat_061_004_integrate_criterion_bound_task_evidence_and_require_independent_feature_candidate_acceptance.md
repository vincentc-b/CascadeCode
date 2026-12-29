---
id: feat_061_004
title: Integrate criterion-bound Task evidence and require independent Feature candidate acceptance
tier: feature
status: completed
parent: epic_061
children:
- task_061_004_001
- task_061_004_002
- task_061_004_003
- task_061_004_004
depends_on:
- feat_061_001
owners:
- feature_lead
- feature_architect
skills: []
parent_rev: 4687c8e3963e76de29bc3cdd8ded0a499fa428b9
created: '2026-12-27'
updated: '2026-12-29'
provider: codex
flex_mode: false
models:
  feature_lead: gpt-6.1-sol
  feature_architect: gpt-6.1-sol
  swe: gpt-6.1-sol
reasoning:
  feature_lead: high
  feature_architect: high
  swe: medium
accepted_selection:
  schema: 1
  provider: codex
  models:
    feature_lead: gpt-6.1-sol
    feature_architect: gpt-6.1-sol
    swe: gpt-6.1-sol
  reasoning:
    feature_lead: high
    feature_architect: high
    swe: medium
  flex_mode: false
  document_revision: 7fb970aeeb1fe73ea9c0dc7e534abf7f2857b120
  inventory_identity: sha256:46f4f3c62f2dd0edee602e94027326f2fb33e146bc379fd8b06ddc16086ffd06
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:4588cb33e5c83430d511094b9e382e593e2ef30e06edaa2875bcda1abce77d7f
approved_at: '2026-12-27T03:48:22.602684+00:00'
---
# Review Task outcomes and integrated Feature behavior

## Parent Epic

Epic 061, success criterion 4, revised on 2026-12-28. This plan supersedes prior requests for AC-PROOF IDs, criterion receipts, a second review service or new publication gates. Keep the existing children, dependencies and original review. Earlier titles and feedback describe the former approach.

## Scope

Give the Feature Architect useful implementation and test evidence. Let the Feature Lead assess the combined result once. The team may clarify its own plans. Preserve exact validation, branch ownership, existing publication safeguards, explicitly required verification, CI and human approval. Feature 005 owns independent performance verification.

## Acceptance

- The Architect can judge a validated change from the full assignment, diff and checks even when old notes contain placeholders. Explain gaps, reuse evidence and ask for concrete changes only where necessary.
- The Lead checks interactions on the actual combined diff before publication. A cross-Task regression goes back to its owner. Reuse existing review and repair paths, including the original PR #366 identity on replay.
- Keep stale or failed validation from authorizing delivery. Exercise the clean case and a correction using focused tests and real Git where useful. No Markdown gate, mandatory IDs, one-to-one test mappings or new acceptance records.

## Data structures

Reuse the existing Task action, validated source and base, review feedback and publication history. Keep evidence concise. One result can support several outcomes.

## API contracts

Use the existing supervised validation, Feature review, queued merge and review publication interfaces. The running supervisor already implements Architect review and Lead integration review. Product checkouts can predate those supervisor changes. Avoid duplicating those mechanisms in the product branch.

## Logic flow

The SWE hands off a tested commit. The Architect accepts it or requests a specific correction. The Lead reviews the integrated result. Cascade publishes through the existing flow. A changed validation pair uses normal revalidation.

## Architecture and verification plan

Review the existing Task, Feature and Boss delivery designs and the team, Task and Feature Code views. Reconcile affected descriptions and source links only for real changes. Keep the existing runtime boundaries. Reuse focused real-Git tests and deterministic agents or forge fixtures. Record any limitations.

## Task breakdown

- task_061_004_004
- task_061_004_002
- task_061_004_003
- task_061_004_001

004 replaces cancelled 001 and simplifies the Task handoff. 002 covers the Lead's integrated review. 003 verifies the combined journey and repair replay.

## Risks & upward questions

Surface concrete evidence gaps to the owning team. A legacy heading alone does not justify another coding turn or test run.

## Decision log

None yet.

- `dec_001` · 2026-12-28 · Feature Architect · **Scope**
  Chose Keep criterion evidence in the Task action ledger and independent candidate acceptance in the existing Feature review evidence store..
  Rationale: The two receipts prove different boundaries and have different writers. Reusing current ledgers preserves restart and exact-generation checks without a new service.
  Honors: Epic success criterion 4 and existing Task/Feature ownership boundaries..

- `dec_002` · 2026-12-28 · Feature Architect · **Acceptance**
  Chose Use one independent Feature candidate review per exact material generation, with conditional Task review only for recorded risk or explicit requirement; retain explicitly required verifier Tasks..
  Rationale: This places combined behavior assessment after Task integration while avoiding duplicate routine review. Changes to source, target, receipts, policy or generation invalidate the acceptance.
  Honors: Epic success criterion 4, required CI and human approval, and original-review repair identity..

- 2026-12-28 · **Feature-owned review clarification**. Project direction supersedes dec_001 and dec_002 where they require new receipt or approval gates. Use existing technical and integrated review. Retain exact supervised validation and explicitly required verification.

## Integrated review and closeout

The Feature Lead reviewed the integrated tree at `f812d6a2624b57aba86aa38c5211c427a8f6e8b9`, including all Feature-owned product, test, design and C4 changes since the initial Feature plan. Tasks 004, 002 and 003 are canonically completed; 004 is the accepted successor of 001. The result satisfies the simplified assignment and amended Epic intent. No cross-Task correction is required.

The remaining runtime change adds concise tested-change, validation-outcome and limitation guidance to `augment_swe_prompt_with_work_context`. It retains the existing committed source/base and supervised validation instructions. The Feature README explains concrete interaction feedback and correction using existing review paths. Two existing real-Git scenarios now verify fresh-interpreter reuse of the original PR #366 repair reservation and idempotent completed publication without another push, replacement review or increased validator budget. No per-criterion proof machinery, new receipt schema or reviewer service remains in the Feature diff. Existing CI, human approval and explicitly required independent verification remain applicable.

Reused Architect acceptances for Task 004 review `513890015b5944c68de49af4d2e75893`, Task 002 review `b768fe3f8b3e4e19aa347cebd1702ce7` and Task 003 review `1237c466c9ee441d8e638b772b675486`. Task 003 final supervised validation passed 12 acceptance scenarios on `e166bc0055e6ede90f82207f084054fdc5212f05` against `86b2894d28e64068af801ab4fdeffbc3eded712b`. The combined result preserves that tested product tree. The [integrated review trace](../../task_artifacts/task_061_004_002_integrated_review.md) supplies clean, red/correction and stale-pair evidence; the [replay verification record](../../task_artifacts/task_061_004_003_review_replay.md) documents restart/duplicate behavior and limitations. No additional test run was warranted by the integrated diff.

The wider affected run reported 100 passes and three failures, reproduced on the pre-Task-003 revision: two Task status-projection assertions and one duplicate external-observation expectation. They remain unresolved and were already routed to Epic ownership. They are not claimed green or repaired by this Feature. The supervisor's canonical child-completion projection governs orchestration; older checkout-local closeout behavior does not justify another implementation Task. Performance assessment remains with Feature 005. No live forge update or release approval is claimed here.

Architecture reconciliation covered root, shared delivery, Task, Feature and Boss designs; the context, container and team component views; and `cascade-task-code`, `cascade-feature-code`, `cascade-teams-code` and `cascade-boss-code`. The model diff clarifies existing Feature responsibilities and Task handoff labels, retaining semantic identities, boundaries and source ownership. Task/Feature design additions describe existing exact-pair delivery and publication behavior; the other designs need no change because their interfaces and failure gates are unchanged. Traced normal delivery through `swe_run_tests`, `publication_task_receipts` and Feature publication, and failure/restart through moved-base revalidation and original-review replay. No production declaration is renamed or removed. The prompt prose change needs no new Code node. Existing mint/boot pinned-symbol gaps remain outside this change and are not declared resolved.

Final checks: `git diff --check` across the Feature change passed; reviewed documentation file links resolve; `validate_c4_workspace` passed on the current authored source contract. No accepted architecture snapshot or publication pointer was rewritten. Fresh rendering, interactive C4 navigation and pinned-source UI opening were not rerun for the label, guidance and test changes; those limitations remain explicit. The integration checkout was clean before this board-only closeout update. Cascade owns subsequent publication and monitoring through the existing safeguards.

## Closeout

Completed child work: `task_061_004_002` (Require independent acceptance of exact integrated Feature candidates), `task_061_004_003` (Verify integrated acceptance and original-review repair replay), `task_061_004_004` (Persist criterion-bound Task proof and gate canonical integration). Reconciled child cancellations: `task_061_004_001` (Persist criterion-bound Task proof and gate canonical integration).
