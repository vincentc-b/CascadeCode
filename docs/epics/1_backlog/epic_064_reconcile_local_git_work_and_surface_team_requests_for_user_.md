---
id: epic_064
title: Reconcile local Git work and surface team requests for user input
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
created: '2026-12-11'
updated: '2026-12-11'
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
# Reconcile local Git work and surface team requests for user input

## Intent

Let people commit and edit files with their usual Git tools while Cascade teams keep delivery moving. In Epic 063, local main was six commits ahead and six behind origin/main. The six local commits had no net tracked change against their common ancestor, and the checkout held a modified architecture registry and two untracked amendment files. Cascade correctly preserved unfamiliar work but stopped at an operator prerequisite. The meaningful next step was to preserve the local history and edits, reconcile the checkout, and continue closeout. A person had to do that Git work outside Cascade.

Extend Epic 063's periodic check and accountable repair flow. When local work obstructs an Epic or Feature, dispatch the owning team with the delivery objective and Git evidence. Let the team determine what the local work is trying to accomplish, preserve it, and carry out safe reconciliation. When the team's intended outcome conflicts with a plausible user intent or a consequential choice needs approval, ask the user a specific question in War Room and resume from the answer. Editing or committing outside Cascade is a supported workflow.

### Success criteria

1. A deterministic check detects actionable dirty or diverged checkout states in time to prepare an Epic review and to finish verified closeout. Observe the exact local and remote heads, merge base, index and working-tree state, the affected delivery branch and whether an operation is in progress. Persist a generation-bound request for the accountable Epic or Feature team with the blocked delivery objective and relevant evidence. Polling, ordinary local activity that does not block delivery, and unchanged waits spend no model tokens.

2. The owning team compares local history and net changes, staged and unstaged edits, untracked work, upstream changes and the Epic or Feature intent. It identifies already-delivered, cancelling, compatible, unrelated and conflicting changes. Preserve recoverable commit references and working bytes with their staged or unstaged state. Rehearse a resolution in isolation. When the objective is clear and reconciliation is within authority, validate and apply the safe resolution, including aligning the operator checkout once its work is accounted for. Carry compatible work forward through its appropriate review path and keep unrelated work recoverable and separate. Give the user a plain-language summary and a way to locate the preserved work. Uncertain provenance alone still permits the team to investigate and prepare a resolution.

3. When competing intentions would produce materially different outcomes or authorization is needed, ask a focused question. Show the affected work item and files or commits, the team's understanding of both intents, an inspectable diff, the decision and its consequences, and a recommended option when justified. Let the user choose an option or answer in their own words. The team advances independent work and waits on the specific unresolved decision.

4. Show a persistent, prominent **User input needed** flag on the affected Epic or Feature card and in its War Room detail view. Give it a clear **Review and respond** action that opens the pending request directly, including for an inactive team. The user can inspect the issue and reply in place. Submitting a reply persists it, wakes or resumes the owning team through its normal admission path, and shows whether the reply is queued or being acted on. Viewing the question is passive. Keep unanswered requests discoverable across refresh and restart, and keep the decision and outcome visible after resolution. Distinguish a user decision from a running repair, a CI wait or a normal review approval.

5. Bind the proposed reconciliation, user answer and checkout change to the exact evidence shown. Recheck the checkout and remote immediately before applying a change. If another edit or push changes the question, preserve the new work and refresh the request before applying any stale decision. Make retries and repeated responses idempotent. Independently verify preservation, the intended Git outcome and delivery gates before clearing the blocker and continuing review or closeout.

6. Prove the workflow with isolated real Git and War Room. Reproduce Epic 063's six-ahead, six-behind, net-zero local history with a dirty architecture registry and untracked amendments. The team preserves the history and files and restores delivery without shell commands from the user. Cover meaningful nonconflicting local work outside Cascade and a real intent conflict that the user resolves through **Review and respond**, with the team validating and continuing afterward. Cover staged and unstaged edits to the same path, concurrent edits or upstream movement, refresh and restart while waiting, stale and duplicate responses, and unchanged polls without provider turns. Verify that review and closure gates still apply. Update the owning DESIGN.md files, affected C4 views and architecture contracts.

## Macro-architecture

To be developed by the Epic Manager and Epic Architect after activation.

## Cross-module constraints

Build on Epics 062 and 063 and the existing Watchdog check, owner dispatch, Workspace reconciliation, review and War Room flows. Use a durable team input request that can be reused by other repair workflows. Keep operator-local work private until its destination and publication are authorized. Preserve recoverable originals and validate checkout changes against a fresh snapshot. Keep existing review, CI, architecture approval and closure gates in force. No force-push of shared branches or silent loss of operator work. This submission proposes scope for planning.

## Core dependencies

To be identified during epic planning.

## Feature breakdown

The Epic Team will create and sequence feature plans here.

## Open questions

- Which implementation risks should be resolved before the first feature starts?

## Decision log

- 2026-12-11 · Human · Brief approved through merge request review.

## Amendment log

_(none)_
