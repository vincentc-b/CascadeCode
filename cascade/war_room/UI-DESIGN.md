---
name: Cascade War Room
description: Compact operational evidence and decision surfaces
colors:
  board-bg: "#0f1115"
  board-panel: "#1a1d24"
  board-border: "#2a2f3a"
  board-text: "#e8eaed"
  board-muted: "#9aa0a6"
  board-accent: "#6ea8fe"
  dark-success: "#86efac"
  dark-warning: "#fbbf24"
  plan-light-text: "#1a1a1a"
  plan-light-muted: "#555"
  plan-light-border: "#ccc"
  plan-light-panel: "#f4f4f5"
  plan-dark-text: "#e8e8e8"
  plan-dark-muted: "#aaa"
  plan-dark-border: "#444"
  plan-dark-panel: "#2a2a2e"
  light-success: "#166534"
  light-warning: "#92400e"
  dark-error: "#ffb4a8"
  plan-light-error: "#b00020"
  plan-light-review-warning: "#8a4b00"
  plan-light-focus: "#1f6feb"
typography:
  panel-body:
    fontFamily: "system-ui, sans-serif"
    fontSize: "0.875rem"
    lineHeight: 1.5
  panel-heading:
    fontSize: "1rem"
  panel-badge:
    fontSize: "0.75rem"
    fontWeight: 700
  evidence:
    fontFamily: "ui-monospace, SFMono-Regular, Consolas, monospace"
rounded:
  panel: "6px"
  entry: "5px"
  output: "4px"
  badge: "999px"
spacing:
  panel-padding: "0.75rem"
  entry-padding: "0.65rem"
  control-gap: "0.5rem"
  control-min-height: "2rem"
components:
  dependency-panel:
    backgroundColor: "{colors.board-panel}"
    textColor: "{colors.board-text}"
    rounded: "{rounded.panel}"
    padding: "{spacing.panel-padding}"
---

# War Room visual system

## Overview

Mode: **Operate**. The incumbent interface is a dense operational workspace,
with restrained surfaces, clear status, native controls and precise technical
evidence. Preserve the existing identity and shared components. This
description is inferred from the current rendered board and plan viewer, with
the product intent in [PRODUCT.md](../../PRODUCT.md). Architecture and ownership
are governed by [War Room DESIGN.md](DESIGN.md) and
[REQ-ROOT-VISUAL-CONTEXT-001](../../DESIGN.md).

The tokens capture observed host styles and the shared dependency review panel.
The shared control height and focus tokens apply to board and plan controls,
including architecture navigation.

## Colors

The board uses a fixed dark palette. The plan viewer follows system light/dark
preference. Use text and semantic status labels alongside success and warning
colors. Blocked and ready panel borders use #b45309 and #15803d respectively.
Use host variables and the shared component fallbacks. Error and warning
copy on the plan uses theme-specific colors. Focus rings use the host accent
with a 2px outline and 2px offset. Sources:
`static/war_room.css`, `static/plan_viewer.css`, `static/dependency_review.css`.

## Typography

Use system sans for interface text and headings, with monospace for paths,
digests, revisions and output. The plan host uses its own system font stack
(`--plan-font`, `--plan-mono`). Maintain legibility while preserving useful
density. Wrap long evidence strings and keep copied identifiers exact.

## Layout

The board uses context, work and utilities columns with responsive adjustments.
The shared dependency panel wraps controls and headings. Fields use a two-column
label/value grid with a minimum 8.5rem label column and stack below 42rem.
Architecture selectors and navigation controls wrap within the available width.
Keep decision evidence, status and actions close enough to understand together.
Use disclosures for secondary detail, with essential approval facts accessible
at the decision. Verify the whole panel on desktop and narrow screens, including
long values and pending feedback.

## Elevation & Depth

Use quiet bordered surfaces and nested evidence groups. The dependency panel
uses a host background, thin borders and no decorative elevation. Reserve
emphasis for status and the active decision.

## Shapes

Compact rounded rectangles define the panel, entries and output; pill badges
carry short state labels. Native disclosure and checkbox affordances communicate
interaction. Ensure focus remains visible on both host schemes and allow usable
pointer targets with adequate spacing. Shared buttons and selects use a
2rem minimum height; dependency selections and disclosures use the same
minimum. Keep the provider dialog close control square and aligned with the
heading. Thread and inline compose groups use full borders with explicit
state or line labels. Respect reduced-motion preference for toggle and
comment affordance transitions.

## Components

- **Dependency review panel.** Shared `renderInto` implementation in
  `static/dependency_review_ui.js`; board and plan hosts display the same
  readiness, exact binding, package metadata, approval and verification facts.
- **Status badge and feedback.** Provide explicit ready, blocked, incomplete,
  pending, and error copy. Use the shared status colors and preserve live status
  announcements.
- **Evidence entry and disclosure.** Group related facts with semantic labels,
  allow native keyboard opening and closing, wrap long paths and URLs, and
  bound scrollable output.
- **Selection and action button.** Keep selection understandable, make approval
  and retry distinct intentional actions, and communicate pending/disabled
  states and resulting feedback. Review concurrent action semantics before
  changing them.

## Do's and Don'ts

Use existing host tokens and shared rendering. Keep exact evidence available,
preserve native keyboard and focus behavior, and inspect responsive populated,
unavailable, blocked and pending states. Avoid unnecessary ornament, color-only
status, obscured feedback or implicit authorization. Review target spacing, feedback placement, focus, long identifiers and
text enlargement across host schemes using rendered states.

## Live status and warnings

Keep the selected work and pointer gesture stable while a live update arrives.
When a board read is busy, use the existing live status line to explain the
wait, identify any retained rows as the last loaded board and announce the
retry delay. Keep manual retry accessible until the read succeeds.
Keep activation readiness expanded while the same Feature stays visible.
Keep expanded readiness details open for the same Feature across redraws.
Restore focus to its previously focused approval control when enabled again
only if focus fell back to the page body or board heading. Preserve any
selection the operator made while waiting.

Show a current scope approval separately from a wait for architecture
publication. Once an ordinary Feature starts, show its original decision
as read-only on the board and plan page. Direct review of later edits to
the Feature PR. If plan loading is slow, identify the work being loaded and keep
the loading status visible until the plan or its retry control is available.
Show the recorded activity, attempt, heartbeat and known obstacle near the Task.
Separate idle work from an unknown signal. Keep the action to draft a Feature
request explicit. Show elapsed time while closing and retain the result.

Use the supervisor warning area for blocked work, degraded service and active
or uncertain transitions. A healthy local start without an upgrade belongs in
**Health audit**. Explain deployment verification there without suggesting an
upgrade is required to work.

Keep **Attempt timing** secondary to current work and blockers. Use a native
disclosure with visible keyboard focus, wrapping text and explicit units.
Show the sample size beside the selected Feature's timing summary. Preserve
the open disclosure while a live update replaces a Task row.
