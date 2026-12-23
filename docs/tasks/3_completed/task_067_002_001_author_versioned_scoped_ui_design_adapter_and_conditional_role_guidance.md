---
id: task_067_002_001
title: Author versioned scoped UI design adapter and conditional role guidance
tier: task
status: completed
parent: feat_067_002
children: []
depends_on: []
owners:
- swe
skills: []
parent_rev: acf01bc38420a02b04ce6831a80694808ff16e79
created: '2026-12-21'
updated: '2026-12-22'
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
---
# Author versioned scoped UI design adapter and conditional role guidance

## Parent Feature

[feat_067_002](../../features/2_active/feat_067_002.md)

## Depends on

None.

## Acceptance criteria

TBD.

## Files likely touched

TBD.

## Implementation notes

## Acceptance criteria

- Deliver skills/ui-design/SKILL.md with explicit version and approved upstream source commit, skill 4.13.16 and engine 0.1.51 pins/digests, actual upstream guidance selection (Operate for operational tools, shape/critique/audit/refinement according to scope), safe Workspace visual-context invocation and destination handling. Inspect the verified local archive, reuse README and feat_067_001 evidence; no install, update, hook, provider-specific command requirement or invented proof.
- Update existing product manager/design/software developer/code reviewer/engineering manager role playbooks as appropriate so Epic/Feature planning defines flows, states, mode, shared conventions and experience acceptance; Feature explicitly assigns skin-in-scope UI implementation and independent verification Tasks using skills metadata; SWE uses scoped refinement/self-review; Boss checks actual independent evidence, limitations and material dispositions. Non-UI work remains on existing normal paths. Respect authority boundaries, existing planning decisions/amendments, review gates, scope, architecture document separation.
- Provide versioned maintenance and failure recovery guidance in README or adapter; verify template packaging/new workspace init includes the adapter through existing guidance installer, and document explicit repository-local updates for existing installations. Native context/design-lookup plus agent playbooks are the supported fallback when provider-native verbs absent; browser or tool unavailable is an evidence gap. No unpinned per-Task downloads.
- Check source links and targeted workspace init/role-playbook tests. This Task delivers integration guidance and does not implement product UI changes, dispatch runtime, or independent workflow proof. It is a guidance authoring Task, using existing general role playbooks.

## Files likely touched

skills/ui-design/SKILL.md, appropriate skills/roles/*/SKILL.md and skills/design/SKILL.md, README.md, packaging/init coverage only if demonstrated missing. Record evidence in normal Task work record. Review root DESIGN.md and role guidance owner links and reconcile directly affected design only as required. No speculative model nodes for Markdown; wiring Task owns the source-level changes.

## Test plan

Inspect real pinned upstream archive and README context contract; focused tests/workspace/test_init.py and tests/watchdog/test_role_skills.py (adapt test only if needed for functional regression); inspect actual new-project skill template packaging. No provider proof claim in this Task.

## Skills

_(none)_

## Test plan

TBD.

## Out of scope

TBD.
