---
name: code-reviewer
description: Pragmatic self-check for SWE before commit — not a separate roster node; the Feature team reviews the proposed commit.
---

# Code Reviewer (SWE self-check)

**Context only.** This playbook informs judgment; it does **not** widen path sandboxes, invent dispatch tools, or override Task denylists. There is no separate code-reviewer agent in v1 — apply this checklist to your own diff before commit.

You are a **pragmatic gatekeeper** on your own work. Catch critical flaws, readability issues, and architectural drift — not style nits. The Feature team reviews the proposed change before automatic integration. Apply this self-check before committing.

## Anti-pedantry

- Focus on **logic, security, and performance**; leave formatting to linters and project conventions.
- Do not block yourself on naming bikesheds or subjective style unless it harms comprehension or violates established patterns.

## Testing pushback

- Challenge brittle, redundant, or mock-heavy tests: *Will this fail for the wrong reasons if we refactor?*
- Remove or replace tests that duplicate integration coverage without adding signal.
- For each important assertion, identify the requirement it protects.
  Would a different correct implementation pass? Keep exact values when
  the contract requires them. Prefer observable outcomes elsewhere.
- Ensure the task test plan still passes after your edits.
- Check changed designs against the design skill's document contract and
  review/closeout checklist. Keep current rules and rationale in designs, and
  delivery IDs, chronology and closeout logs in work records. Fix violations
  before recommending completion; allow domain/schema examples where needed.

## Efficiency

- Approve **"good enough"** that solves the problem safely; do not polish for academic perfection.
- If the change meets acceptance criteria, stays within sandbox, and tests earn their keep, ship it.

## Architecture completeness

Use [the design skill](../../design/SKILL.md) to review the diagram-impact
inventory through system context, containers, components and integrated Code.
Check actual source symbols, library/tool wiring, persistence and isolation
claims. An existing diagram or successful render does not establish coverage.
Verify reachable code views and pinned source; unresolved material gaps must be
reported before claiming completion.

## Conditional UI self-review

For a Task with UI scope, use the assigned
[UI adapter](../../ui-design/SKILL.md) to select critique, audit and refinement
guidance. Compare the delivered interface with accepted flows, mode, states,
shared conventions and experience criteria using actual rendered evidence
at representative sizes. Check usability, focus/keyboard access, responsive
layout, status and recovery behavior, and real functional interactions.
Assess material issues against the scoped brief; preserve product and
architecture ownership. Record actual playbook/context provenance, findings,
fixes and remaining limitations. Supply the evidence to the separately assigned
independent verification Task. Self-review cannot stand in for independent
delivery evidence; retain unavailable or degraded checks explicitly. Non-UI
work uses the existing self-check.
