# Retained-owner execution and publication review

Feature plan `1bc2b220cd58a6b9f3311d7571147e25c59b3ca1` includes decision
`dec_017`. The architecture edit is `d7ee369b6`. Both revisions have the
same model and design bytes. The [publication request](architecture-publication.json)
pins the plan, design, complete DSL closure, contract and renderer inputs.

| Views | Design and source | Disposition and verification owner |
|---|---|---|
| cascade-landscape, cascade-context, cascade-containers | [Shared contracts](../../../cascade/DESIGN.md) | Operator, retained owners, provider and forge keep their roles. Both reservations share the existing supervisor, owned checkout and action ledger. No new process, repository or credential holder. |
| cascade-team-components, cascade-supervisor-components | [Agent](../../../cascade/agent/DESIGN.md), [Watchdog](../../../cascade/watchdog/DESIGN.md) | The existing role runtime, team registry, Watchdog and shared publication service carry the calls. Task 001 checks actual tool registration, caller role and checkout. Task 002 checks the credentialed service boundary. |
| cascade-feature-code, cascade-watchdog-code | [Feature](../../../cascade/feature/DESIGN.md#implementation-and-verifier-reservations), [dispatch](../../../cascade/watchdog/dispatch.py) | Added the existing function `_mint_task` between lock entry and reservation, updated its relationship and contract, and documented slot persistence, refusal and replay. Existing Watchdog nodes trace dispatch to approval and event authority. Task 001 reconciles the eventual authorization comparison and the role-exposed schema. |
| cascade-agent-code, cascade-epic-code, cascade-task-code | [Agent](../../../cascade/agent/DESIGN.md), [Epic](../../../cascade/epic/DESIGN.md), [Task](../../../cascade/task/DESIGN.md) | Existing provider adapter, scoped tier tools and Task execution/delivery entry points retain ownership. Task 001 checks the retained owner session and separate verifier through real role registration, including restart and lost authority. |
| cascade-teams-code, cascade-epic-code, cascade-feature-code | [Shared publisher](../../../cascade/team_review_recovery.py), [validation](../../../cascade/review_validation.py), [Epic wrapper](../../../cascade/epic/review_recovery.py), [Feature wrapper](../../../cascade/feature/review_recovery.py) | Task 002 traces the leased push and restart. The shared service checkpoints the conflict paths and source/target pair. A matching remote result after interruption requires fresh remote heads, matching review material and matching green receipt. The observation alone cannot satisfy independent acceptance. Task 003 checks both before-push refusal and after-push recovery on the integrated candidate. |

The [native views](../../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
and [source contract](../../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/workspace.contract.json)
retain the existing component owners and renderer limits. Each implementation Task
owns real source anchors and relationships for the behavior it delivers.

## Approval and reservation disposition

The [receipt reader](../../../cascade/feature/readiness_evidence.py) compares
the stored scope revision in scope mode and the complete document revision in
exact mode. A missing receipt or mismatched approval timestamp yields unknown.
The [repair fallback](../../../cascade/feature/repair.py) follows the current
action, original timestamp, exact child, event, owner and introduction. Its
ancestor and marker check allows later edits. It does not compare later material
with the saved approval digest. These source facts explain why the fallback
alone cannot establish unchanged accepted scope. The historical three journey
receipts still require the independent production replay specified in Task 003.

Task 001 must join authenticated pre-introduction material to the receipt in
its recorded mode, then account for the exact admitted lifecycle change when
checking current material. A changed material section, unavailable provenance,
stale generation, different child or lost authority must refuse dispatch.
Ordinary dispatch retains its existing receipt requirement. The backend
[guarded mint](../../../cascade/feature/mint.py) checks the implementation
merge, assigned skills and distinct verifier slot, while the
[MCP schema](../../../cascade/agent/mcp_wrappers.py) omits the repair selectors.
A direct backend call establishes only backend behavior.

## Verification boundary

The three existing Tasks cover authority (001), publication (002) and
independent integrated execution (003). Task 003 pins the delivered candidate
and original approval for the parent-request, mandatory-check and advanced-target
conflict journeys. Product acceptance also requires a current authorized
disposable original-source ref, actor and workflow policy for each distinct
production credential path. Planning performs no live push.

The source-contract and reconstruction suite passed all five checks. Static
inspection also resolved the guarded-mint node to the Python function in the
owning native view and checked the work-record source links. Four focused
`tests/feature/test_repair.py` cases passed (44 deselected, 7.24 s): distinct
verifier reservation, restart after authority append, refusal of an older
generation, and acceptance of a later marked edit by the introduction check.
The ordinary scope-change control in
`tests/war_room/test_feature_readiness_evidence.py` passed in 0.95 s.
The pinned renderer produced semantic workspace digest
`7d05048d24f3a6ccd426ed991f77b4493081bfd82e763ec454b1522bb8623c1f`
for closure `e33ec69849633867348e281fb8f540dcdb62f5f72f128201a2076ac53388a7c7`.

A Chromium check opened the new `_mint_task` node from system context through
the supervisor and Feature component, restored the selected node on reload,
opened the revision-pinned function, and used Level up to return to components.
The warm traversal took 49.64 s on this host and reused the single ready render
operation with one attempt. The broader repair-continuation browser case failed
on its first run in 188.54 s despite a ready render. HTTP deadline and 503
responses were observed during the separate successful focused traversal.

Cascade returned pending publication
`architecture-publication-4885b282c61484c00f1c8dcbfd7220fc526629edc79a7da5569495ff9ec5f6b7`
for reviewed tuple
`62c2aa8183baaee5c994154b29d77dd7c6b97c5d59429ba17681f62bcbb863f6`.
Replaying the identical request committed at `e5652e987` returned `ready`.
Cascade published review unit
`architecture-review-62c2aa8183baaee5c994154b29d77dd7c6b97c5d59429ba17681f62bcbb863f6`
with render operation
`c4-render-ee6b38dcd3aace26ef40c09d17a3129420883be9ff612305ffb422ce4994c622`.

The unmodified repair-continuation browser case passed on repeat in 257.05 s.
It reported a 110.56 s cold load and 142.40 s warm traversal across six
representative code nodes, with one ready render attempt for the journey.
The cause of the first failure has not been isolated.
