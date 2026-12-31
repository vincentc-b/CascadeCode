---
id: epic_071
title: Merge Feature and Epic reviews from the War Room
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
created: '2026-12-31'
updated: '2026-12-31'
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
# Merge Feature and Epic reviews from the War Room

## Intent

Let an operator merge a reviewed pull request or merge request from its Feature or Epic card and see what happens next without waiting for a scheduled poll. Keep merging on the Git host equally viable.

When [Feature 69.4](https://github.com/vincentc-b/CascadeCode/pull/401) merged at 17:04:28 UTC on December 31, Cascade recorded completion 63 seconds later. The next successful board refresh came another 52 seconds later. The operator needed to know whether the merge succeeded and whether Cascade had started preparing the [Epic review](https://github.com/vincentc-b/CascadeCode/pull/402). Show these two outcomes independently, even while the board is busy.

### Success criteria

1. **Merge the review the operator inspected.** On Feature and Epic cards, show the linked review, its actual target branch and the actions **Merge** and **Recheck now**. Make the destination clear before the operator commits, especially for a stacked Feature targeting another Feature. If the review, head or target changed, refresh the card and let the operator inspect the change before proceeding.
2. **Respect the Git host’s decision.** Use the operator’s existing access and the repository’s merge policy. Preserve required checks, approvals, branch protections and Cascade’s existing delivery requirements. Explain a blocked merge and link to the review. Distinguish a queued merge from a confirmed one. A closed, unmerged review never counts as delivery.
3. **Act on confirmation immediately.** A successful merge wakes the existing controller for that review without waiting for its polling interval. Show confirmation and closeout progress even if a board refresh is delayed. Feature completion wakes eligible dependents, rechecks affected stacked reviews and starts Epic PR preparation when the last Feature lands. An Epic merge triggers normal automatic closeout. Show any remaining blocker and its owner.
4. **Recover through the same path.** Recheck now reads the selected review from the host and triggers the same follow-up for an external merge. Keep sparse background checks for external changes, queued merges, missed responses and restarts. A timeout after submission calls for checking the outcome before offering another merge. Repeated clicks, notifications and recovery must leave one merge and one set of follow-up actions.
5. **Prove the operator journey.** Exercise the real War Room and controller with scripted Git host responses. Demonstrate a stacked Feature, the last Feature, and an Epic progressing with scheduled polling held back. Cover a changed head or target, blocked and queued outcomes, an external merge, and recovery after a lost response. Verify visible progress and downstream effects using events and state, without fixed sleeps or live merges.

## Macro-architecture

To be developed by the Epic Manager and Epic Architect after activation.

## Cross-module constraints

Keep local installation unchanged. Reuse the existing Git host adapters, operator permissions, review recheck, controller reconciliation and board event stream. Keep host-specific behavior in the adapters. Support GitHub and GitLab where the configured adapter can safely submit a merge. When direct merging is unavailable, explain why and retain the host link and recheck wherever supported.

Treat the Git host as the authority for merge status. Keep a single closeout path and the current background request budget. Avoid new approval rounds, broad rescans, or a second merge workflow. Preserve the normal browser-to-host review path.

Webhook delivery can later wake the same controller for long-running installations. Webhook setup, inbound networking, new Git host integrations such as Bitbucket, and general board performance work are outside this Epic. Update operator guidance, affected DESIGN.md files and C4 views as the behavior ships.

## Core dependencies

To be identified during epic planning.

## Feature breakdown

The Epic Team will create and sequence feature plans here.

## Open questions

- Which merge methods and queue states can each configured adapter support safely with the operator’s existing credentials?

## Decision log

- 2026-12-31 · Brief proposed for review. Webhooks remain optional future work to keep local setup simple.

## Amendment log

_(none)_
