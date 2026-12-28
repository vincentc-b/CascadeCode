---
id: feat_061_004
title: Integrate criterion-bound Task evidence and require independent Feature candidate acceptance
tier: feature
status: active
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
updated: '2026-12-28'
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
