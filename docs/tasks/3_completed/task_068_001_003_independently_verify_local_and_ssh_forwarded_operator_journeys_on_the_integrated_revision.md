---
id: task_068_001_003
title: Independently verify local and SSH-forwarded operator journeys on the integrated revision
tier: task
status: completed
parent: feat_068_001
children: []
depends_on:
- task_068_001_002
owners:
- swe
skills:
- skills/ui-design/SKILL.md
parent_rev: a0d479f445d8638e497a1f0428e04a07f3b48dd4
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
    feature_lead: gpt-6.2-sol
    feature_architect: gpt-6.2-astra
    swe: gpt-6.2-sol
  reasoning:
    epic_manager: medium
    epic_architect: high
    feature_lead: high
    feature_architect: medium
    swe: medium
  flex_mode: false
  document_revision: b93d74668353cbdbe4b93ac9c72ded91beaa5964
  inventory_identity: sha256:46f4f3c62f2dd0edee602e94027326f2fb33e146bc379fd8b06ddc16086ffd06
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:25c76bd1fde381099d2120844bb90f4bbf1df58e8c2c2c6ba7e8baf0af6ab5bf
---
# Independently verify local and SSH-forwarded operator journeys on the integrated revision

## Parent Feature

[feat_068_001](../../features/2_active/feat_068_001.md)

## Depends on

- task_068_001_002

## Objective
Act as independent verifier using skills/ui-design/SKILL.md on the exact combined candidate. Record SHA, fixtures, commands, rendered captures and findings in the work record. Route defects to owners for correction and recheck material findings on the repaired candidate. Use isolated deterministic setup targets.

## Production journeys
Start before the click in fresh Chromium through ordinary loopback and SSH forwarding. With two missing installations select one and verify only its journal entry, bounded setup and check, a visible second blocker and paused planning. With one missing, observe one explicit approval, durable local attribution, setup, successful verification, panel refresh and actual planning turn without a ping or retry. Verify no consent on reads. Verify the Epic’s browser-origin boundary on the same fixture. An unrelated browser origin must be unable to record consent or start setup, while the ordinary War Room origin can approve the displayed selection. Exercise stale/incomplete refusal, duplicate and lost response, failed verification, restart, historical records and residual browser state. Check feasibility review, retry, answers, repair/recheck, audit and attention from ordinary controls. Inspect agent denials, ownership, listener limits and service credential regressions.

Review keyboard, focus, pending/success/error feedback and clipping at 1280 and 390 CSS px. Record severity, user impact and disposition. Validate C4 contract and bounded rendering, navigate context through containers and components to HTTP, dashboard and Epic Code, open pinned sources, reload deep links and Level up. Check stale/deleted symbols and wrong ownership in scratch, measure warm reuse and report gaps. Reconcile README and owning designs against normal and recovery traces.

## Skills

- skills/ui-design/SKILL.md
