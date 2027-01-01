---
id: epic_072
title: Prepare C4 comparisons before Epic plan sign-off
tier: epic
status: backlog
parent: null
children: []
depends_on: []
owners:
- epic_manager
- epic_architect
skills: []
parent_rev: null
created: '2027-01-01'
updated: '2027-01-01'
model_preferences:
  epic_manager:
    size: large
    reasoning: high
  epic_architect:
    size: large
    reasoning: high
  feature_lead:
    size: medium
    reasoning: medium
  feature_architect:
    size: large
    reasoning: high
  swe:
    size: medium
    reasoning: medium
flex_preference: true
---
# Prepare C4 comparisons before Epic plan sign-off

## Intent

When an Epic reaches the operator for review, the C4 comparison should already be ready to inspect. Prepare it during planning and keep browser loading on demand. The first reviewer should spend their time assessing the changes.

Epic 071 exposed the gap. Both team members signed the plan and the architecture proposal was published. Opening the C4 tab then started separate renders of the current project and the projected proposal. The list of 27 views appeared before the combined diagrams were ready. A third render finished nearly five minutes after the first one started. Even a later browser visit took about 29 seconds to display a changed view.

### Success criteria

1. **Prepare the comparison during planning.** Once a committed proposal is available, use the existing bounded scheduler to compare the integrated project with the project as it would look after applying that proposal. Prepare the semantic diff, view inventory and combined layouts needed to inspect the changes. Validate that the viewer can retrieve the results. Publishing the proposal alone is insufficient.
2. **Require reviewable evidence for sign-off.** Both Epic Manager and Epic Architect sign-off require a successful comparison for the plan under review or a verified no-diagram-change result. Enforce readiness on the server and in the War Room, including approval of individual Feature scopes from that plan. Pending, failed, missing or stale results cannot satisfy this check. Keep the draft and comments accessible throughout planning. Preserve the existing human approval step.
3. **Reuse work across revisions and restarts.** Bind evidence to the plan and the relevant inputs on both sides. Reuse validated artifacts when those inputs are unchanged, including across sign-off and evidence-only commits. If relevant inputs change before approval, prepare a fresh comparison and prevent outdated results from authorizing the new plan. Keep open comparisons pinned and offer an explicit refresh. Deduplicate concurrent requests and recover interrupted jobs.
4. **Keep the browser lightweight.** Load the inventory when C4 opens and fetch diagram detail only for the selected view. Preserve highlighting, drill-down, deep links and switching between changed and unchanged views. Once ready, opening the plan, selecting C4 and navigating diagrams must require no model compilation, semantic diff recomputation or layout jobs. Show one clear preparation or failure message with a recovery action. Distinguish a verified unchanged model from a pending comparison.
5. **Prove the complete journey.** Use a production-path browser test with a model comparable to Epic 071. Start with an empty cache and no viewer open, hold back the combined render, and verify that sign-off waits. Complete the job and show that a first-time reviewer can inspect changed and unchanged views with no additional compilation. Cover failure and retry, a changed baseline or proposal, a late result, restart and the no-change path. Measure time to the inventory and first visible diagram separately, report response sizes and job counts, and demonstrate that the first visit no longer incurs the observed delay.

## Macro-architecture

To be developed by the Epic Manager and Epic Architect after activation.

## Cross-module constraints

Build on Epic 069’s lazy delivery and the existing architecture publication, comparison and plan readiness paths. Reuse the current render limits and access checks. Keep expensive work off interactive requests and avoid sending all diagram payloads to the browser. Preserve existing approval roles and scope. This change concerns plan review readiness only.

## Core dependencies

To be identified during epic planning.

## Feature breakdown

The Epic Team will create and sequence feature plans here.

## Open questions

- Which implementation risks should be resolved before the first feature starts?

## Decision log

- 2027-01-01 · Human · Brief approved through merge request review.

## Amendment log

_(none)_
