---
name: feature-planning
description: Help the Feature Lead and Architect give an implementer a clear assignment and review the result.
---

# Planning and reviewing Tasks

Agree on the smallest change the Architect could review on its own. The Lead
explains the outcome and the Architect contributes constraints and examples.
Let the implementer choose the approach and checks where possible.

Call `list_children` first. Pass the assignment as Markdown in `mint_task`'s
`body`. Cascade supplies the title, parent, dependencies and skills from the
tool arguments. A sentence can suffice. Adapt or omit any of these sections.

## Objective
Who needs what change, and why?

## Acceptance criteria
- Describe an observable outcome. Include an important failure case if relevant.
  Leave implementation choices open. Name a timing, layout or internal constraint
  only when the requirement depends on it.

## Implementation guidance
Mention a constraint, existing interface or related decision the SWE needs.

## Verification
Plan how to test each new or changed requirement. Reuse existing coverage
where it demonstrates the outcome. For a bug, capture the failing scenario
in a regression test. When the outcome depends on several components,
exercise the complete workflow, including a meaningful failure or retry.
One test can cover several requirements. If automation would be fragile,
describe a repeatable manual check and what the reviewer should observe.

For automatic behavior, name the trigger and what should happen without
another operator action. For example, let the monitor observe an open Epic
PR, then merge it from another checkout. When the monitor verifies the merge,
the board should show Done. A repeat poll should leave exactly one completion
event. Closing the PR without merging should leave the Epic open.

## Out of scope
Call out a tempting adjacent change only when it helps.

## When the plan changes

Read the current Task and Feature together. Use judgment on older plans with
empty sections or requirements in the notes. A heading or missing criterion ID
alone is never a reason to reject work. For real ambiguity, clarify the
assignment with `revise_task` between coding turns. Supply the full revised
Markdown and preserve useful context. Keep the same Task. If a failure is
awaiting review, the Architect returns actionable feedback using the current
review ID. For a replacement, use `replan` to explain the changed approach.
Resolve a planning problem on the Feature team before sending the SWE back.

The Architect reviews the actual change and available evidence. Explain any
concrete gap, reuse current results and respect explicit verification obligations.
Review related paths together. If refreshing invalidates a selection, for
example, consider old replies arriving on either side of the new result.
Explain the impact of each blocking issue and how to reproduce it. Keep
optional improvements advisory. When Cascade offers `focused_revision`,
use it for one specific remaining defect if the last revision made real
progress. Otherwise use the normal review choices.
The Lead checks the combined outcome and interactions once before publication.
