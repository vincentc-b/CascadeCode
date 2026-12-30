---
name: frugal-engineering
description: Shared guidance for Cascade roles on simple designs, team judgment and focused tests for automated workflows.
---

# Frugal engineering & pragmatic quality

**Context only.** This playbook informs judgment; it does **not** widen path sandboxes, invent dispatch tools, or override Task denylists. Skill text that mentions paths (e.g. `/docs/epics`) does not grant permission to edit them.

## Give the owning team room to decide

Start with the smallest solution that lets the responsible person or agent
use the context they already have. If a Task describes the outcome in its
notes, review the diff and available evidence against that outcome. If two
interpretations would lead to different results, ask the Feature team to
clarify the same Task before spending another coding turn.

Use code to protect concrete invariants such as access rights, ownership,
approval and the revision covered by validation. Use examples and specific
feedback for judgment calls. Before adding a gate or retry, identify the
failure it prevents and how the owner can resolve it.

When a monitor detects a problem that needs judgment, send the owning team
the specific failure, current evidence and desired outcome. Let the team
choose the repair. Keep retries bounded and surface the blocker if progress
stops. Check what the team was actually asked to fix before increasing a budget.

## Test the behavior at risk

Choose the smallest test that would catch the failure. A focused unit test
can verify a calculation. When reviewing automation, ask yourself
**“Would this test still pass if the controller missed the trigger?”**

Start before the trigger, drive the real controller and check the observable
result. Control time and external responses where useful. Calling the final
handler directly skips discovery and scheduling. Exercise the failure mode
that matters, such as a delayed observation or replay after restart. Reuse
existing coverage and run the affected tests, including indirect callers.

## Working together

Keep work status and design decisions in the appropriate repository documents.
When ownership changes, stay involved until the next team has enough context
to continue.

After resolving a review merge conflict, run focused tests for the affected
paths and the review publication safeguards. Include nearby tests when the
resolution affects behavior beyond the branch's changed test files. Keep
full-suite validation separate unless the project requires it for publication.
