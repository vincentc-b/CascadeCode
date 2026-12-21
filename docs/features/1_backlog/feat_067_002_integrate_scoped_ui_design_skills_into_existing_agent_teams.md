---
id: feat_067_002
title: Integrate scoped UI design skills into existing agent teams
tier: feature
status: backlog
parent: epic_067
children: []
depends_on:
- feat_067_001
owners:
- feature_lead
- feature_architect
skills: []
parent_rev: null
created: '2026-12-21'
updated: '2026-12-21'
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
    epic_architect: gpt-6.2-astra
    feature_lead: gpt-6.2-sol
    feature_architect: gpt-6.2-astra
    swe: gpt-6.2-sol
  reasoning:
    epic_manager: high
    epic_architect: medium
    feature_lead: medium
    feature_architect: medium
    swe: medium
  flex_mode: false
  document_revision: 19927cccee3db76b8a47edb5361e3645138a8cd3
  inventory_identity: sha256:c73982fbaa93bfe5321683637f548701cc470d250d578a9aa82f6e653d3de6b2
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:6d09391492b92743be1046da0675561ea4725ef4b2edf6cbb73508ffe2011007
approved_at: '2026-12-21T22:23:33.009636+00:00'
---
# Integrate scoped UI design skills into existing agent teams

## Parent Epic

epic_067

## Scope

## Intent
Make the proven Impeccable workflow available through existing Cascade skill assignment and supported provider paths. Own success criterion 2 and the reusable workflow portion of criterion 5.

## Scope
Deliver a versioned repository adapter (provisionally skills/ui-design/SKILL.md), role guidance and UI Task skill assignment using the accepted context contract from feat_067_001. Scope runtime edits to gaps demonstrated by the existing skill path; prefer guidance and existing loaders over a new dispatch mechanism.

## Planned Task ownership
- T-role-guidance: Epic/Feature planning, SWE refinement/self-review and Boss closeout guidance; conditional UI applicability and independent verification requirements.
- T-skill-wiring: explicit Task assignment and provider-neutral execution/context integration, including newly minted and independent verification Tasks.
- T-provider-proof: independent real workflow verification on configured providers and observable fallback on unsupported capabilities.

## Acceptance criteria
1. UI plans define user flows, experience acceptance, mode (Operate for operational tools), shared visual conventions and evidence; relevant Tasks explicitly receive the skill. Non-UI Tasks retain normal behavior.
2. Exercise real planning -> Task minting -> SWE skill loading -> self-review -> independent verification -> Boss closeout. Retain exact revision, skill version, provider and evidence references.
3. Cover the configured provider paths and distinguish actual executions from static checks. Missing native commands use the documented supported adapter; absent browser/optional tooling produces an explicit evidence gap, not a passed check.
4. Skill loading retains repository-relative path validation, deduplication, authority and ownership boundaries. A playbook cannot grant new write, setup or publication authority.
5. Persist assignment through existing frontmatter and checkpoint mechanisms. Demonstrate restart/resume retains correct scoped skills/context and fails visibly for missing/stale paths.
6. T-provider-proof owns reconciliation and source/navigation evidence for changed native Code nodes, including renamed/deleted symbols. Feature Architect names exact source anchors, view keys and owning designs before Feature sign-off.
7. Document supported maintenance, updating pins and failure recovery. No new role, subscription, global hook, provider-specific requirement or unpinned per-Task downloads.

## Architecture and verification
Inspect cascade/watchdog/role_skills.py::resolve_effective_skills/load_role_skills_context, cascade/watchdog/skills.py::effective_skill_paths, cascade/task/skills_context.py::load_skills_context/apply_skill_playbooks, cascade/feature/mint.py and cascade/agent/graph_turn.py. Owners: Watchdog, Task, Agent and Feature designs, with root/cascade summaries only for shared contracts. Expected affected views: cascade-watchdog-code, cascade-task-code, cascade-agent-code, cascade-feature-code and cascade-team-components. Verify meaningful integration behavior with focused existing skill/dispatch/provider tests and actual workflow evidence; avoid redundant mocked tests.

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
