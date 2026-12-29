---
id: task_061_005_005
title: Restore bounded Recovery contract CI for the integrated Feature review
tier: task
status: cancelled
parent: feat_061_005
children: []
depends_on: []
owners:
- swe
skills:
- skills/design/SKILL.md
parent_rev: a99f12b58384b78e75d41d5de20dfc19af69df9a
created: '2026-12-28'
updated: '2026-12-28'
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
    feature_lead: gpt-6-sol
    feature_architect: gpt-6-sol
    swe: gpt-6.2-sol
  reasoning:
    feature_lead: high
    feature_architect: high
    swe: medium
  flex_mode: false
  document_revision: 09f26c1fd096527894be05b88786750d27b1a6f3
  inventory_identity: sha256:46f4f3c62f2dd0edee602e94027326f2fb33e146bc379fd8b06ddc16086ffd06
  configuration_identity: sha256:599f87618310685e2113a8a01cdad110705345bf97b175ace1c0f9bf9100f964
  selection_fingerprint: sha256:e46ec081e39073befd2cd31c27ea2cba642731fdba2a62e40258252129543110
cancellation_reason: 'Feature requested replacement by task_061_005_006. This round has no deliverable or validation evidence: Cascade reports mandatory_repair_budget:operation_identity_replayed and delivery_invalidated_revalidation_pending. The existing Task branch is clean at d50d95089, but the 12-minute Recovery contract change still has only a timed-out partial selection and no completed affected selection or publication-safeguard result. For the replacement of this same Task, preserve PR #394 and its target/review generation, obtain a fresh admitted repair operation rather than replaying the failed identity, measure the full selected command (including normal and failure/restart paths) and job headroom, run publication safeguards, and submit exact revision/results. If the admitted operation remains unavailable, report that blocker without claiming the check is repaired.'
cancelled_at: '2026-12-28T23:28:13.943964+00:00'
cancellation_request_id: task-review:task_061_005_006
cancellation_step: complete
---
# Restore bounded Recovery contract CI for the integrated Feature review

## Parent Feature

[feat_061_005](../../features/2_active/feat_061_005.md)

## Depends on

None.

# Restore the Recovery contract check on the original Feature 005 review

## Context
PR #394 (feat/feat_061_005 → epic/epic_061) has a failed mandatory Recovery contract run: GitHub run 52401223804, job 162089900276, at source 78f4fe4d220f38770deecd960ad76a6a7730a4ee and target f4b6a449f7984e6ce5d79c2a1c7d3f20099f250d. The step ran the full selected pytest command in .github/workflows/recovery-contract.yml, reached 85% and then 29 more tests, and exited 124 at its 8-minute command timeout. No assertion failure was printed. The workflow selects additional recovery cases from this Feature.

## Assignment
Investigate the exact combined candidate and determine which selected test or setup costs account for the timeout. Make the smallest owned correction to .github/workflows/recovery-contract.yml and/or Feature 005 lifecycle tests that restores the mandatory check without dropping a required scenario, masking failures, changing authorization/review semantics, or weakening the required check policy. A bounded timeout adjustment is acceptable only with measured runtime evidence and enough job headroom; prefer removing redundant work if supported by evidence. Preserve all Task 002 acceptance cases and the original PR #394 review identity and target. Do not alter product runtime owned by predecessor Features; route such findings to the Feature Lead.

## Evidence and verification
Record the failing producer/run/attempt, the selected test count, the specific change and rationale, and a focused local execution of the affected selection including at least one normal and failure/restart path. Run the publication safeguards and relevant workflow/static checks. Report exact source revision and any remaining limits. Keep the integration checkout clean for delivery. C4/design impact: this is CI/test execution scope; review the existing delivery Code binding and root design for changed entry points, update only if an implementation symbol or relationship actually changes.

## Skills

- skills/design/SKILL.md
