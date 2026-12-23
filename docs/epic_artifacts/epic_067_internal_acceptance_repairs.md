# Internally owned acceptance repairs

## Managed publication refusal and fresh-parent handoff

### Pending-input delivery boundary

Acknowledged Feature Architect request
`feat067004-architect-pending-input-9cc1684e`. Its reported audit generation
`sha256:9cc1684e76199c429d712c61b8b140b7c1c3cf3f5768e9925e6bf715344f7aa0`
is `expected_wait / pending_input`, with no incident or review identity. This
latest report supersedes stale-parent observation as the immediate handoff;
it does not establish that the parent pin was refreshed. Epic canonical child
inspection independently reports active with no incidents.

Read-only review of `cascade/watchdog/audit.py` confirms pending input selects
`deliver_pending_input` before stale-parent classification. Return control for
Supervisor delivery and ordinary completion reconciliation. No duplicate wakeup
or recovery request is needed in this turn. The next required evidence remains
the managed MR identity or the actual completion/publication gate or exception.
All accepted evidence, Epic ownership of the offline defect and the requirement
to verify target integration before closing #360–#362 remain unchanged.

Only this owned coordination artifact changes; no architecture, plan, source or
lifecycle change is proposed. Validation: canonical Epic/child reads, source
inspection and `git diff --check`; no functional or browser rerun.

### Completion-reconciliation diagnostic handoff

Acknowledged Feature request `feat067004-supervise-delivery-recovery-60f2822c`.
Fresh Epic `supervise_child(action="inspect")` again reports Feature 004
**active**, with no incidents. The Feature reports its guarded completion
request refused `incident_no_longer_matches`, receipt
`feat_067_004:feature_recovery:f5384337af3e0ac58cd73d92`, on audit generation
`sha256:60f2822c0c4cd74a2681886a9cf75c2f1fe56e8b0a193ca8042fb4d1e6bae736`.
Its candidate remains `resume_owner_with_fresh_parent`; no MR identity or
verified parent refresh is established. This is not evidence of a failed
ordinary completion pass: the guarded adapter refused before that operation.

Read-only source review identifies the next diagnostic boundary precisely:
`cascade/completion_reconcile.py::reconcile_completion` calls
`cascade/boss/rollup.py::try_complete_feature` for active Features and catches
`GitError`/`OSError`, logging `Feature completion failed for %s; will retry`.
The rollup calls `ensure_feature_review` after its actual gates pass.
`cascade/feature/boot.py::boot_feature` pins the parent through `pin_parent`
after accepted backend resolution; an ordinary queued owner continuation alone
does not prove that boot ran or the pin changed.

Return control for the Supervisor's ordinary post-turn reconciliation. Required
next evidence is the managed MR identity, or the actual completion/publication
gate result or logged exception and its precise prerequisite. If the parent
remains stale, refresh it through the authorized lifecycle and verify the
resulting pin before retrying an action requiring a matching audit incident.
Do not repeatedly invoke the mismatched recovery adapter, manually change
Feature metadata/refs, invoke product lifecycle functions from this Epic
checkout, or create a duplicate repair or unmanaged review.

All thirteen completed Tasks, final role sign-offs and the independent 293-pass
report (including the original 27 cases) retain their recorded acceptance.
Original issues #360–#362 remain open pending authoritative reviewed delivery;
the offline promotion defect remains Epic-owned under `dec_013`/`dec_014`.
This handoff changes only an Epic work artifact: existing final DESIGN/C4
review remains applicable at every level because no runtime, interface,
persistence, source symbol or diagram changes. Checks here are canonical child
inspection, read-only source review and `git diff --check`; no tests or renders
were rerun and no new plan approval or lifecycle completion is claimed.

### Follow-up recovery receipt

Acknowledged the Feature's final reconciliation/publication handoff at
`89533962c`. A fresh canonical Epic read identifies plan `55229eb56`;
`supervise_child(action="inspect")` returns Feature 004 active with no
incidents. The subsequent normal `supervise_child(action="recover")` call
returned successfully with that same active/no-incidents result. This receipt
supersedes the earlier absence of a recovery response for this new call only;
it does not establish an outcome for the earlier interrupted calls.

Source review of `cascade/team_supervision.py::supervise_child` confirms that
the normal no-incident recovery route requests the Feature owner's durable
continuation. It does not itself publish the Feature or refresh its parent pin.
The result supplies no MR identity, parent-refresh confirmation or verified
integration. The Feature reports its pinned parent as `3aa688cb1`, older than
the current Epic plan. Publication therefore still awaits the ordinary fresh
parent continuation and completion/review reconciliation. Do not invoke the
Epic's completion tool as a substitute: its recovery implementation reconciles
the Epic, not this child Feature.

No further plan or implementation change is needed for this handoff. Existing
final design/C4 reconciliation remains applicable because this turn changes
only the owned work record. No tests, browser replay or render were rerun.
Return control for Supervisor processing rather than holding the parent turn
open or repeatedly retrying stale publication authority. Preserve Epic ownership
of the offline promotion defect and keep original issue links open until
authoritative reviewed delivery. Next evidence required is the actual managed
MR identity or the exact refusal from the refreshed Feature continuation.

Acknowledged Feature request
`feat067004-final-architecture-publication-89533962c`. Final Architect
reconciliation remains committed at `89533962c`; the existing scoped acceptance,
all thirteen completed Tasks and independent evidence remain valid. Read-only
review of that commit confirms the final source/architecture reconciliation and
explicit configured-forge/offline limitations. No implementation, design or C4
change is proposed by this publication handoff.

The Feature reports managed publication first refused `generation_changed`,
then `incident_no_longer_matches` against generation
`sha256:171a09fa7b48248d72f75054679f7dbc5a46e6833c623dd57b95e6362369e948`
and receipt `feat_067_004:feature_recovery:0bd04487a949e85b8c064f29`.
Its reported projection is `expected_wait` /
`observing:stale_parent_revision`, with candidate
`resume_owner_with_fresh_parent`. No managed MR identity was returned.
These are reported refusals, not an acceptance failure or permission to bypass
the current-generation fence.

Epic `supervise_child(action="inspect")` independently returned Feature 004
active with no incidents. One `recover_feature` invocation was made; it did not
return before its tool wait was terminated. A subsequent `message_team` request
`epic067-publication-stale-parent-89533962c` also returned no receipt before
its wait was terminated. Both durable outcomes are **unknown**: do not claim
either succeeded, failed or enqueued, and inspect existing queue/state before
retrying either action.

Return control for normal Supervisor processing and the original Feature owner's
fresh-parent publication turn. Reread current material generation and admission
before publishing through the existing managed path; preserve the signed
candidate and accepted proof. Report the actual MR identity or exact current
refusal and prerequisite. Do not reuse stale recovery authority, create an
unmanaged PR, substitute an Epic review, grant approval, or create another repair
Task for this observation. Issues #360–#362 remain open until authoritative
reviewed delivery supports closure. The separate offline promotion defect
remains Epic-owned under `dec_013`/`dec_014`.

This turn reviewed the committed final architecture sign-off and existing
full-level inventory; publication coordination changes no source symbols,
interfaces, persistence, recovery behavior or diagrams. No functional/browser
rerun was necessary or claimed. Validation is read-only Git/source inspection,
canonical child inspection and `git diff --check`. Publication and authoritative
integration remain outstanding; no additional human decision is identified.

## Final independent delivery and managed-review handoff

Acknowledged Feature request `feat067004-final-lead-acceptance-df05ebfeb`.
Task 013 delivery `1e5312c03b9a4020bcc8a446851fb20c523d5e01` is integrated
through `3f934c10c517abfdbae27302a8d051af0eb3721f`; its completed record is
at `0a2359a8d`. Feature Lead acceptance is recorded in Feature `dec_013`
at `df05ebfeb`. Feature Architect final reconciliation at `89533962c`
signs off the merged Feature for ordinary managed integration review.
All thirteen Tasks are recorded completed. Canonical Epic child inspection
still reports Feature 4 **active**, with no incidents; neither lifecycle
completion nor target integration is asserted by this acknowledgment.

Reviewed the committed final independent report and both final role reviews:
`docs/feature_artifacts/feat_067_004/final-acceptance-verification/REPORT.md`
and `final-acceptance-plan-review.md` in the Feature checkout. The report
records all 27 original cases passing, both exact fixture follow-ups passing,
and the Context P2/P3 collision independently reproduced with baseline CSS
and resolved at 1440, 720 and 390 pixels. Original K1, PR359 responsive,
immutable historical provenance and native Code evidence remain preserved.
The Feature records a supervised 293-test pass and completed delivery;
earlier interrupted/stale validation attempts remain visible in its report.

Epic read-only verification recomputed all **57 evidence hashes**, confirmed
the independent merge ancestry, and found no source/test/design/model/skill
or README/PRODUCT difference between independently tested `95236e124` and
Architect-reconciled `89533962c`. No functional or browser tests were rerun
by this planning turn. Final role reviews record fresh C4 source validation
at 591 elements, 810 relationships and 25 views. Their full-level inventory
and final source/behavior evidence remain applicable: evidence and work-record
delivery introduce no actors, boundaries, declarations or persistence changes.
Existing root and subsystem designs and UI-DESIGN cover the delivered fixture
contracts and local wrapping rule; this acknowledgment requires no design or
model edit. Final independent native navigation covers Code, Level up,
deep-link restoration and three actual pinned source opens.

The Epic retains the **open offline automated promotion defect** under Epic
`dec_013`/`dec_014`, with the impact and follow-up below. Independent source
tracing confirms the pre-existing alternate-path ordering; configured-forge
success does not verify offline promotion or recovery. Historical source-label
deficiency and 2,021 unresolved historical entries, single-context critique,
synthetic service/provider/forge observations and selected-browser limitations
remain explicit. No required red acceptance check is waived.

Feature 4 now owns ordinary managed MR publication against its reconciled
candidate, preserving both role sign-offs and these limitations. Keep issues
#360–#362 as evidence links until authoritative reviewed delivery supports
closure; cite the integrated repair and independent report when closing.
Report the exact gate/refusal if publication cannot proceed. No additional
human approval or implementation Task is requested by this acknowledgment.
Return control for Feature-owned publication and normal Supervisor review;
the Epic must not publish its own integration review as a substitute.

## Final acceptance ownership and bounded follow-ups

The human requests completion of the existing Feature workflow, including its
managed MR. Epic `dec_012` keeps all three additional findings with active
`feat_067_004`; no outside-owner wait, new Feature or circular prerequisite is
needed. Feature inspection confirms active state with no reported incident.
Task 010's final independent report and follow-up measurements at `a16baf8e6`
integrated through Supervisor merge `c9ea9cef79d63ba5d4a5ef34d90a8de37495ac28`.
Feature head `3b1cd5990` records the original Task as completed. The predecessor
delivery prerequisite is satisfied; successor planning can now proceed.

The report independently records all **27 original cases passing** on
`63e957e092938e0b4c390309324ab58de55bf78c`, plus 228 focused passes, four
Chromium lifecycle passes, responsive/K1 and native Code evidence. Its later
`84baab369` follow-up verifies unchanged relevant product/test/model inputs.
Preserve these results, immutable historical artifacts, provenance dispositions
and prior 001–009 evidence. The following work resolves additional evidenced
gaps rather than replacing the accepted original matrix.

| Finding | Accountable disposition and required evidence |
|---|---|
| Lifecycle approval-to-rollup direct caller | Repair its isolated fixture in Feature 4. Original line 83 fails after actual setup/Task merge/open-review blocking succeeds. Fresh observer records `closed=true`, generation 0, `legacy_unverified`, `merge_verification_pending`, `accepted_current_generation_missing`, integration false. Closure alone must remain refused. Exercise real current-generation acceptance and intended-target ancestry before release, then execute all original follow-up dispatch, Epic rollup and restart/idempotence assertions. Never treat a fabricated closure or terminal disposition as evidence of accepted integration. |
| Provider-preflight negative | Repair its assertion/setup separation in Feature 4. The test approves the Feature, changes models and expects provider refusal; actual readiness correctly returns `not_approved` before preflight. Assert that stale-approval refusal and absence of effects. Independently reach actual provider refusal with current approved selection and changed deterministic inventory/capability evidence; retain actual manual/automatic and Task branches and state/event/launch refusal assertions. Do not reorder or weaken production gates or fabricate a current receipt. |
| Desktop Context text overlap | Repair narrow wrapping under the original War Room shared visual ownership. Task 010's final follow-up upgrades the initial P3 advisory to P2: the Feature path crosses Context by 51.22 px and extends 35.22 px into Board, colliding with Accountable Epic text at 1440×900. The Next identifier also crosses the boundary. Screenshot independently inspected by Epic Manager; document-level width alone does not establish readability. At 390×900, a 5.22 px gutter extension remains P3 and action is usable; verify it alongside the desktop repair. Preserve full path/identifier text, copying, links, focus, Finish close authority and hit-testing. No unrelated restyling. |

Exact Git comparison `99fb7d8c..af2450d7d` shows no changes in either failing
test module, `cascade/approvals.py` or `cascade/watchdog/dispatch.py`. Thus the
provider assertion is an existing fixture-contract disagreement, while the
rollup scenario is also a direct consumer of the repaired lifecycle setup.
Both are material red verification gaps retained for repair, not waived by
baseline ancestry. Source inspection of `approval_evidence` and dispatch shows
the stale receipt/readiness gate precedes `_provider_preflight_refusal`.

The screenshot and final measured evidence are in Task 010's
`acceptance-repair-verification/evidence/followup/blocked-layout.json` and
`blocked-context-1440.png`. `cascade/war_room/UI-DESIGN.md` explicitly requires
long evidence strings to wrap and copied identifiers to remain exact. The
measured collision violates existing readable evidence acceptance even though
Finish close remains enabled, focused, visible and hit-testable. Do not dispose
of this as a nonmaterial baseline advisory.

### Planning, architecture and completion sequence

Feature Lead revises the canonical plan and mints the smallest bounded fixture
and UI writer Tasks, followed by separate focused independent verification.
Preserve existing completed Tasks. UI implementation and independent browser
verification require explicit UI adapter metadata and mirrored Skills. Lead
and Architect review the exact plan, complete Task contracts and architecture
impact; Architect publishes READY evidence before ordinary supervised admission.

| Architecture level | Proposed impact and required reconciliation |
|---|---|
| Landscape/context: `cascade-landscape`, `cascade-context` | No new people, systems or external dependencies; temporary fixtures and CSS wrapping retain existing responsibilities. |
| Containers: `cascade-containers` | Same runtime, HTTP and persistence boundaries. Review evidence lives in disposable test Git/registry fixtures; no product store or provider installation. |
| Components: supervisor/team/War Room views | Existing approval, dispatch, review reconciliation and Dashboard own the same operations. Narrow Context CSS changes no collaborator, API or lifecycle authority. |
| Native Code: `cascade-approval-code`, `cascade-watchdog-code`, `cascade-dashboard-code` | Trace `approval_evidence`, `dispatch_feature`, `_provider_preflight_refusal`, real review delivery/target checks and `renderFlightReport` in `war_room.js`. Existing symbols remain; CSS wrapping adds no production declaration. Architect checks source/view coverage against actual diff; no invented test-scaffolding nodes. |
| Behavior, persistence and recovery | Stale approval refuses before provider admission; current approval plus unavailable selection refuses preflight without effects. Closed-only review blocks; accepted current generation integrated on intended target releases once and survives restart without duplicate events. Context wraps long evidence at desktop/narrow widths while actions and exact identifiers remain usable. |

Reviewed root, Watchdog, War Room and existing acceptance-repair architecture
handoff, UI-DESIGN typography/layout, current dispatch/readiness source and
native view inventory. No Epic-owned DESIGN/model edits are proposed: test
fixtures exercise existing rules and wrapping implements the existing visual
contract. Feature Architect must separately reconcile directly affected designs,
actual source/view links and final publication; this record supplies no sign-off
or publication receipt for a revised Feature plan. Material scope expansion must
return through the existing amendment path.

After integrated repairs, the independent owner reruns affected exact-candidate
checks, including both full formerly failing nodes, actual refusal/acceptance
negatives, shared fixture consumers and rendered Context states at 1440/390 px.
Bound prior-proof reruns using source hashes; CSS changes require affected
responsive/K1/disclosure and shared panel checks, preserving native C4 evidence
when its inputs remain unchanged. Feature Lead owns final dispositions and
acceptance; Architect reconciles current designs/model/source contracts and
publication. Then publish the managed Feature MR through normal review. Close
#360–#362 only after verified delivery/appropriate authoritative disposition,
linking original and final candidate evidence. If publication is refused, record
the exact guard and needed decision in War Room; do not grant human approval.

Epic validation here: canonical Epic/Feature reads and Feature inspection,
read-only Git/source/design/view review, actual screenshot inspection, canonical
decision and enqueued Feature handoff, plus diff checks. No new test/browser/render
execution is claimed. Return control for Task 010's normal merge and bounded
successor planning/dispatch; an active parent turn must not hold up child delivery.

## Authority and bounded workflow

### Final independent admission and architecture reconciliation acknowledged

Acknowledged Feature request `feat067004-013-admission-624bcc184`.
Read-only review confirms candidate `95236e124` contains writer merges
`9198bcbc185f441f26750df6b58ee8fca979e14b` and `5e88a5cda`.
The persisted Task 013 record is active, retains both prerequisites, parent
plan `a0ba06edc500da456c2989c985000d30f0cc7688`, and the explicit UI adapter
in metadata and Skills. Feature Lead reports attempt 1, consumed contract
`565c59e071d64c773f0773ca6dcdb178d85ef42982b7e90f4bacfc5e43d47e75`
and no incident; these runtime facts are owner-reported, not a fresh Epic
Supervisor inspection.

Reviewed the Lead's reconciliation at `624bcc184` and the independent Feature
Architect's merged-writer review at `5d6a43f56`, both in
`docs/feature_artifacts/feat_067_004/final-acceptance-plan-review.md` in the
Feature checkout. The Architect confirms coverage by the published designs,
C4 views and source contract. Landscape/context actors and container stores
are unchanged; supervisor/team responsibilities and native Code entry points
remain intact. Fixture inputs exercise current approval, review, intended-target
ancestry and restart contracts. The only production change is the scoped
Context CSS wrapping rule implementing existing UI-DESIGN typography/copy
requirements. No new runtime symbol or architecture boundary requires an
Epic-owned DESIGN/model edit. Final delivered evidence and source navigation
still require reconciliation before acceptance.

Epic checks confirm product, tests, architecture, skills, root DESIGN and
PRODUCT inputs match between `95236e124` and `624bcc184`; the scoped writer
diff passes `git diff --check`. This turn ran no functional, browser, C4 render
or source-validator check. The Lead records C4 validation of 591 elements,
810 relationships and 25 views; that remains attributed evidence.

Return control for original Task 013 delivery without competing implementation
or duplicate dispatch. Preserve Tasks 001–010, the original independent 27/27
result and accepted K1/responsive evidence. Task 013 must deliver its own
exact-candidate matrix, refusal/restart and readable Context proof, native
navigation evidence, and independent assessment of dec_013/014's offline
baseline disposition. The Epic Manager retains that production defect and
follow-up responsibility; configured-forge success cannot establish offline
correctness. Required failures or contrary shared-path findings still block
acceptance. After supervised merge, Feature Lead owns final dispositions and
acceptance with Architect review, verified issue closure and ordinary managed
MR publication. No new approval, scope expansion or canonical plan change is
made by this acknowledgment.

### Integrated final writers and offline promotion disposition

Acknowledged Feature request
`feat067004-task012-integrated-offline-promotion-disposition`.
Task 012 merged at `9198bcbc185f441f26750df6b58ee8fca979e14b`.
During this review Task 011 also integrated through `5e88a5cda`; inspected
Feature head `268c944df` records its completion. Canonical child inspection
confirms the Feature remains active with no incidents. The combined diff from
`2460f9e84` contains only the seven-line local CSS rule, test changes, evidence
and Task lifecycle records. `git diff --check` passes. The writer reports are
not substitutes for Task 013's pending independent acceptance.

Epic `dec_013`, with the evidence correction in `dec_014`, retains the offline
promotion defect under **Epic Manager ownership** as a separate pre-existing
production finding. It is not repaired or declared harmless:

- Preconditions: automation-enabled product checkout; no existing review;
  `ensure_epic_review` returns `None` because configured forge readiness is
  false. `_finish_epic_completion_result` moves the Epic to completed, then
  `promote_epic_to_trunk` calls `preflight_epic_trunk_promotion`, which requires
  active metadata and refuses `not_active`.
- Impact: the Epic source becomes terminal while product trunk is unpromoted.
  Successful closure, retirement, restart recovery or safe repeat promotion
  must not be inferred. The Task 011 report preserves the failed disposable
  run: pytest-94, Epic commit `3281669`, main `3c19c43`.
- Baseline evidence: at `99fb7d8c` and `268c944df`, the Git blobs are identical
  for `cascade/boss/epic_complete.py` (`394e3d4805b3a5d14c871a61dd8cfdcbe5acfb54`),
  `cascade/boss/merge.py` (`7d0e514a5584baa8898694d40eb99bc7a2a05c82`) and
  `cascade/workspace/branch_synchronization.py`
  (`cd688cd5278f08e0864c8ea897e814df4cb81628`). Integration-worktree and Watchdog
  configuration files also have no diff. `cascade/review.py` does differ:
  an `Iterable` import and `epic_review_snapshots` batch reader were added;
  the traced forge selection/publication/refresh functions are unchanged.
- Scope: this path does not execute the configured-forge acceptance flow
  required by the authorized fixture repair. Task 011 now exercises actual
  disposable Git merges/target synchronization through production closeout,
  with synthetic forge/CI observations explicitly identified. Its report
  records both exact formerly failing nodes passing, both Feature deliveries
  at generation 2, intended-target ancestry, verified Epic closure and
  exactly-once completion through restart. These remain writer claims until
  Task 013 independently verifies them.

Task 013 owns independent confirmation of the baseline/alternate-path
classification and relevant selectors/callers, alongside its existing full
required matrix. Retain the failure evidence and actual refusal; do not add
a skipped/xfail acceptance case or replace required assertions. If the finding
affects the delivered path, independent required checks fail, or baseline
classification cannot be established, return the exact gap for disposition
before acceptance. Otherwise retain this accountable baseline limitation in
Feature closeout/MR without making offline correctness a delivery claim.

Epic Manager owns follow-up planning for the production ordering/recovery defect
before any reliance on no-forge automated Epic closure. That separate proposal
must cover active-to-terminal ordering, exact target proof, failure persistence,
restart/idempotence and independent verification, through ordinary scope review.
No production repair, manual state reset, gate relaxation, new Feature approval
or outside-owner wait is authorized by this disposition. An actual operational
encounter must report its exact blocker and retain state rather than improvise
a recovery. No new external issue is needed to retain ownership here.

Reviewed Boss/Workspace design requirements and source-linked closeout flow,
and the existing `cascade-boss-code` promotion/completion anchors. This is a
work-record disposition, not a change to current architecture or a claim that
the alternate path satisfies its design contract. Landscape, container and
component boundaries, native Code declarations and persistence interfaces do
not change; no Epic-owned DESIGN/model edit is warranted. Feature Architect
still reconciles actual CSS/test changes and current pinned publication before
final acceptance. No new functional/browser/render execution occurred here.

Return control for ordinary Task 013 admission/delivery after both writer
integrations. Preserve 001–010, original 27-case green evidence, immutable
historical inputs and responsive/K1 proof. Final exact-candidate verification,
architecture reconciliation, acceptance, original issue closure and managed
Feature MR review remain pending; this record grants none of those outcomes.

### Final follow-up admission acknowledged

Acknowledged Feature request `feat067004-final-followup-admissions-2460f9e84`.
Canonical Feature read confirms active state, all thirteen registered Tasks
and the existing scoped repair plan. Epic child inspection returns active
with no incidents. Read-only Git inspection at `2460f9e84` confirms 011 and
012 active against plan `a0ba06edc500da456c2989c985000d30f0cc7688`;
013 remains backlog, dependent on both writers, with the UI adapter retained
in metadata. Its plan binding must be checked on ordinary admission.

Feature Lead reports both writers admitted on attempt 1, revised contracts
consumed (011 `449e0aa97302…`, 012 `054ce475865d…`), no incidents, and
013 at zero attempts. These detailed Task admission results are owner-reported;
Epic inspection independently confirms only the Feature state. The reported
authenticated architecture publication is READY
`2ab763b09dc23b91ccade23ed52c14e1e3ff531ee30f88047e7588bde33965ec`,
review `af7d689257c1f4af4d26e52fd40f5dda513273d1eac79cf8abbcb6b256f0bd10`.
Both signed role reviews are inspectable in the committed final acceptance
plan review. Git comparison `fda8a8882..2460f9e84` changes only the two
writer lifecycle records; designs, model, source, tests and skills are unchanged.
No new Epic design/model edit or scope decision is needed for admission.
This is no claim of fresh functional, browser, render or source validation.

Return control for ordinary supervised writer delivery. After both integrate,
the distinct Task 013 owner verifies the exact candidate: all 27 original
cases, full rollup/restart and refusal paths, affected shared tests, measured
Context wrapping/copy/action access and affected responsive/K1/native proof.
Preserve 001–010 evidence and immutable history. Feature Lead retains final
finding dispositions and acceptance; Architect reconciles final source/design/
model/publication before normal managed MR review. Issues #360–#362 remain
open pending verified delivery and authoritative closure. No duplicate repair,
dispatch, additional human approval or outside-owner wait is needed here.

### Final follow-up contracts reviewed

Acknowledged Feature request `epic067-final-followup-plan-a0ba06edc`.
Canonical Feature read confirms active plan
`a0ba06edc500da456c2989c985000d30f0cc7688` with Tasks 011–013 registered.
Read-only inspection at Feature head `ef4936387` confirms complete backlog
contracts at `9bd779893` and the committed Feature Lead review in
`docs/feature_artifacts/feat_067_004/final-acceptance-plan-review.md`.
No new Epic scope decision is needed: Epic `dec_012` already authorizes these
exact fixture and Context readability repairs.

- Task 011 depends on completed 010 and owns only lifecycle/Watchdog fixture
  corrections and necessary shared test support. Both original failing nodes
  must execute fully. Closure-only refusal, real current-generation acceptance,
  intended-target ancestry, downstream release and restart remain required.
  Stale model approval and actual provider refusal have separate assertions,
  including manual/automatic Feature and Task behavior and absence of effects.
- Task 012 also depends on 010 and owns only local Context CSS, necessary
  geometry regression and evidence. Its contract requires complete copied
  text, no adjacent collision, and usable authorized actions at 1440, 720 and
  390 px. Product JS, authority and unrelated styles remain outside scope.
- Task 013 depends on both writers and owns independent evidence only. It
  repeats all 27 original cases, affected shared/negative checks, responsive
  disclosure and K1 checks, current native navigation/source evidence and
  measured Context geometry on the integrated candidate. It cannot patch
  either repair. Tasks 012/013 both have the UI adapter in persisted skills
  metadata and mirrored Skills; Task 011 is non-UI.

This dependency graph has no circular wait or Feature-completion prerequisite.
Preserve completed 001–010 evidence, immutable history, original 27-case green
result and recorded limitations. The Feature reports zero-attempt eligible
unused guarded contract revisions; the admission owner must verify actual
consumption on ordinary dispatch. Epic review does not claim Task admission.

Reviewed the canonical plan's full-level impact inventory, the actual Task
contracts and Lead review against root/Cascade, Watchdog, Boss and War Room
design contracts, explicit UI-DESIGN wrapping rules, approval/dispatch source
and native view declarations. Existing landscape/context actors and container
persistence/communication are unchanged. Supervisor/team/War Room component
ownership is unchanged. Approval, Watchdog, Boss and Dashboard native Code
anchors continue to own admission, accepted delivery, rollup and presentation;
test scaffolding and local CSS introduce no production declaration or interface.
Existing behavior covers revision-bound approval, refusal before effects,
current-generation/target evidence and restart. Thus no Epic-owned DESIGN or
model change is needed for this proposal. Feature Architect must independently
confirm owning-design/source coverage and reconcile against the final diff.

Validation here: canonical Epic/Feature/child reads, read-only contract,
source/design/view inspection and `git diff --check 3b1cd5990 ef4936387`.
The planning diff contains only the Feature spec, three Task records and Lead
review; product, tests, design, model and skills are unchanged. Lead reports
C4 validation at 591 elements, 810 relationships and 25 views; Epic did not
rerun functional/browser/render checks in this planning review.

Feature Architect sign-off and READY publication/gate for exact plan
`a0ba06edc` remain required before normal supervised writer dispatch. After
both integrations, Task 013 independently verifies the delivered candidate;
Feature Lead records final dispositions, Architect reconciles final architecture,
then the Feature publishes its managed MR through ordinary review. Original
issues remain evidence links pending verified delivery. No additional human
approval is identified, and no issue closure or Feature acceptance is claimed.
Return control for authenticated Architect review and supervised delivery.

### Task 010 integrated; successor planning released

Acknowledged Feature request `feat067004-dec012-ack-await010-merge` against
fresh canonical Feature and owned-child inspection, plus read-only Git evidence.
Feature 4 remains active with no reported incidents. Merge `c9ea9cef7` has parents
`af2450d7d` and final independent report commit `a16baf8e6`; head `3b1cd5990`
contains that report and moves Task 010 to `3_completed`. The Feature checkout
was clean at inspection. Comparison `af2450d7d..3b1cd5990` returned no changes
under `cascade`, `architecture`, root `DESIGN.md`, `UI-DESIGN.md`, `PRODUCT.md`,
`skills` or `tests`. Original 27-case green and prior accepted proof remain valid
for their recorded inputs and limitations; this acknowledgment adds no test run.

Feature Lead now owns canonical plan revision and the smallest complete fixture
writer, Context wrapping writer and distinct independent verifier contracts
already authorized by Epic `dec_012`. No new human approval or external owner
is required for this scope. Preserve original assertions and real approval,
current-generation acceptance and target-ancestry authority. Both planning roles
must review the revised plan; the Feature Architect must refresh exact-plan
architecture publication before normal supervised admission. UI writer and
verifier require the adapter in persisted metadata and mirrored Skills.

Rechecked the existing full-level impact inventory, named views and owning
review/closeout/dispatch requirements. This integration only delivers independent
evidence and a Task lifecycle record, so no Epic-owned design or C4 changes are
needed. The actual successor CSS/test diff still requires Feature-level design
reconciliation and final source/navigation validation. Acceptance, original issue
closure and managed MR publication remain pending those repairs, independent
results and ordinary final review. No lifecycle mutation, duplicate repair or
dispatch was performed here. Return control for Feature planning and supervised
delivery rather than holding the parent turn open.

### Final independent-finding handoff acknowledged

Acknowledged Feature handoff `feat067004-task010-followup-visual-p2-a16baf8e6`.
Epic `dec_012` above supplies the requested fixture and P2 visual repair
authorization; it supersedes the earlier `dec_011` restriction on UI repair.
No additional approval or outside-owner relay is pending for this bounded work.
Cascade confirmed Feature 4 active without reported incidents. Read-only Git
inspection still found its integration head at `af2450d7d`, while Task 010's
final report is committed at `a16baf8e6`; no Task 010 merge is claimed here.

Rechecked the unchanged baseline/current fixture and admission source paths,
the post-approval model edit in the dispatch test, and the explicit long-string
wrapping requirement in `cascade/war_room/UI-DESIGN.md`. These support the
existing dispositions above without a new decision or expanded repair scope.
The independent original 27-case result and prior proof remain preserved.
Feature acknowledgment/authorization was enqueued through Cascade request
`epic_067:epic_067:dec012-authority-confirmed:a16baf8e6`, including dual review,
exact-plan publication, independent verification and final managed-MR gates.
No implementation, test execution, lifecycle change or issue closure occurred
in this acknowledgment. Return control for normal Task 010 integration, then
Feature-owned successor planning and supervised dispatch.

The human operator authorizes Epic and Feature teams to implement issues
[#360](https://github.com/vincentc-b/CascadeCode/issues/360),
[#361](https://github.com/vincentc-b/CascadeCode/issues/361) and
[#362](https://github.com/vincentc-b/CascadeCode/issues/362) through Cascade.
Epic decision `dec_005` selects new scoped Tasks under active `feat_067_004`.
These repairs discharge its existing preserved-behavior and verification
criteria; no new Feature, completion dependency or external owner is needed.
The earlier outside-owner handoffs remain evidence, not instructions to wait.

Feature Lead owns the canonical plan revision, complete Task contracts,
assignment and integration. Feature Architect owns the committed design/model
impact proposal and exact-plan publication. Both review and sign off the
revised Feature plan before normal supervised dispatch. This handoff is not a
replacement Feature plan or a claim that publication/admission has occurred.
No human approval is granted by this record. A genuine guard refusal must be
reported with the exact decision needed in War Room; do not bypass it.

## Delivery and independent verification

1. Provider-fixture repair Task owns #360 and #362's shared setup boundary.
   Use existing deterministic isolated provider defaults/inventory/compatibility
   evidence, preferably `tests/support.py::configure_dispatch_provider` before
   real approval/activation. Capture complete actual refusal results for each
   lifecycle case before changing setup. Diagnose newly exposed gates rather
   than assuming every refusal is missing configuration. Retain real admission,
   approval, branch-sync, review, refresh/navigation and restart behavior.
   No provider installation, global configuration, fake activation success or
   production admission weakening. Sequence shared-fixture writers; split only
   when a demonstrated ownership boundary makes it necessary.
2. Reconstruction repair Task owns #361. Determine actual source/revision
   provenance for exported views, inputs and report artifacts, including the
   manifest's unresolved `50b9c0f19` claim. Verify hashes against attributable Git
   blobs; do not assume that the declared revision produced every input. Keep
   historical exports, reports, manifests, review state and acceptance evidence
   immutable. If provenance is inconsistent, record an attributable supplemental
   correction/disposition instead of silently rewriting the evidence. Missing
   provenance must remain observable. Distinguish pinned historical ownership
   from valid current model ownership. Preserve required views, semantic IDs,
   fragment-owner consistency, corruption/missing-revision and invalid-owner
   rejection; do not swap one delivery-specific owner literal for another.
3. Separate independent verification Task depends on both integrated repairs.
   Its owner independently reviews the diff and runs the acceptance matrix on
   the exact integrated candidate, recording commands, revisions, results,
   refusals and limitations. It owns verification only, with no competing repair.
   Assign `skills/ui-design/SKILL.md` explicitly in metadata and mirrored Skills
   for browser UI verification. Final Feature acceptance follows review of the
   verified candidate and accountable disposition of any residual material gap.

Completed Tasks 001–007, K1 `dec_009`, responsive `dec_010`, PR #359's accepted
proof and original broad independent evidence remain valid. No duplicate repair
or dispatch. Delivery uses owned Task worktrees, normal review and supervised
integration. Preserve source/test/model hashes to bound any required rerun of
prior responsive, keyboard, F3 and native Code proof.

## Required acceptance matrix

| Scope | Required evidence |
|---|---|
| #360 | All eleven `tests/war_room/test_backlog_priority_api.py` cases execute and pass, with real approval validation and unchanged priority API assertions. |
| #362 | Both `tests/war_room/test_branch_sync_browser_flow.py` cases; `tests/lifecycle/test_open_reviews_browser_flow.py::test_open_reviews_lifecycle_browser_flow`; `tests/lifecycle/test_epic_close_review_browser_flow.py::test_epic_close_review_controls_survive_refresh_navigation_and_restart`. Capture actual activation refusal reasons and prove configured positive admission without bypassing rejection. |
| #361 | All seven `tests/architecture/test_final_reconstruction_validation.py` and all five `tests/architecture/test_reconstructed_design.py` cases, including the current base-view ownership assertion. Add focused meaningful negative evidence for corrupted/missing historical blobs and invalid current ownership if existing checks do not exercise them. |
| Shared effects | Focused consumers of changed setup helpers, actual browser phases with no unexplained skips, source-contract validation and retained model/source ownership. Rerun affected prior proof when its inputs change. |

Implementation checks precede independent integrated-candidate checks; neither
collection nor baseline classification counts as a functional pass. Any
historical disposition must identify each check, exact provenance, acceptance
impact and accountable owner. Current architecture passes do not retroactively
approve historical staged work. Keep GitHub issues open until verified delivery
or the appropriate explicit authoritative disposition; link final evidence.

## Architecture impact and review contract

| Level / views | Planned impact and owner verification |
|---|---|
| `cascade-landscape`, `cascade-context` | Same people, repository, external providers and system responsibilities. Test fixtures add no product actor or service; Feature Architect verifies no new boundary. |
| `cascade-containers` | No runtime, communication or persistent-store changes. Temporary test repositories and immutable Git evidence retain existing storage contracts. |
| `cascade-supervisor-components`, `cascade-team-components`, `cascade-war-room-components` | Existing approval, dispatch, workspace and HTTP ownership retained; fixture configuration precedes actual admission, not a replacement component. |
| `cascade-approval-code`, `cascade-watchdog-code`, `cascade-workspace-code`, `cascade-war-room-http-code`, `cascade-architecture-browser-code` | Trace `approve_board_feature`/`approve_feature` through approval preflight, `activate_epic` and lifecycle setup, plus historical evidence loading and `validate_c4_workspace`. Existing production anchors remain unchanged for test-only repair. Feature Architect inspects exact source contracts and assigns any required native Code/source-link correction to the relevant Task before publication. No new deployed implementation symbol is planned. |
| Supplementary behavior / owning designs | Normal configured fixture → real approval/activation → browser lifecycle; invalid configuration → attributable refusal without startup. Historical pinned blob → hash/model/owner validation, missing/corrupted evidence → failure. Git commits and immutable exports persist; rerun reconstructs a disposable fixture rather than mutating accepted evidence. Trace restart in the Epic-close browser scenario. |

Reviewed root `DESIGN.md` §§12.1–12.2, workspace design's C4/render and
revision-evidence contract, War Room capability-aware activation design,
the actual test setup and provenance assertions, and the full native view
inventory. Root/workspace/War Room designs need no edit for this planning
handoff: the proposal changes test setup/evidence selection under their existing
authority and revision contracts, with no new runtime behavior. Model/view files
likewise remain unchanged at this level. This is a concrete scoped proposal,
not validation of as-yet unimplemented repairs. Feature Architect must reconcile
it against final Task scope and artifacts, review directly affected designs,
trace normal/failure/restart code paths, and refresh exact-plan publication.
Any production behavior change requires a scoped amendment and updated native
Code/source/design coverage before dispatch.

Epic validation is read-only source/design inspection, canonical board reads,
persisted decision and enqueued ownership handoff, plus `git diff --check`.
No repair tests, actual refusal capture, source-contract/render/navigation checks,
Feature plan sign-offs or repaired acceptance are claimed by this handoff.
Return the parent boundary for Feature planning and ordinary Supervisor delivery.

## Scoped Task planning acknowledgment

Epic Manager reviewed canonical Feature plan
`95bccd308bf057bd329bc7cde3a9252a861c4bb3` and the three complete backlog
Task contracts at Feature integration head
`f5d85c14fc85385d4b5ce5dfa79be98ab8e8e312`:

- `task_067_004_008` owns #360/#362 fixture repairs and actual per-node
  activation refusal capture; guarded contract revision `2218cf743cf3be72e2362535211fced11f149b1c`.
- `task_067_004_009` owns #361 historical Git provenance and current
  ownership checks; guarded contract revision `dbb0ba89dad6d7d57f440e4dacb7e63f79322813`.
- `task_067_004_010` independently verifies both integrated repairs;
  guarded contract revision `f5d85c14fc85385d4b5ce5dfa79be98ab8e8e312`.

Tasks 008 and 009 each depend on completed 007; 010 depends on both repairs.
There is no dependency on Feature completion and no circular prerequisite.
The persisted Task files confirm explicit UI adapter metadata and mirrored
Skills in 008/010; 009 is non-UI. All contracts contain scope, acceptance,
test plans and exclusions without unfinished placeholders. Together they
require all 27 original cases (11 + 4 + 7 + 5), meaningful negative checks,
shared-helper regressions and affected accepted UI proof. Implementation and
independent verification remain separate owned deliveries.

Scope agrees with Epic dec_005 and Feature dec_011. Existing K1 dec_009,
responsive dec_010 and completed 001–007 remain accepted. The three issues
remain evidence references until verified delivery; no outside-owner wait,
duplicate work or new human approval is introduced by this acknowledgment.

Reviewed the Feature's full-level impact inventory against the existing
root/Workspace/Watchdog/Feature/War Room design contracts, approval and
activation entry points, test provider helpers and both reconstruction
modules. Consulted `skills/ui-design/SKILL.md` for the bounded browser
verification assignment. The proposal changes isolated test setup and
evidence selection, leaving runtime responsibilities, persistence, APIs,
native Code declarations and current design rules intact. Its concrete
per-level no-change reasons are consistent with that scope. No additional
Epic design/model edit is required. Feature Architect must authenticate
their own review/sign-off and publish the exact current Feature plan and
artifacts before admission; this Epic scope review supplies neither receipt.
Any discovered production defect or irreconcilable provenance must be
reported before widening scope or claiming acceptance.

Canonical Epic/Feature reads and child inspection confirm Feature 4 active
without reported incidents. This review ran no repair tests and claims no
new browser, rendering or source-validation result. Owners must confirm
guarded contract consumption on ordinary admission and reconcile actual
design/model impact at delivery. Return control for architecture review,
normal Supervisor dispatch, integration of 008/009 and independent 010.

## Repair admission acknowledgment

Canonical Feature read retains plan `95bccd308bf057bd329bc7cde3a9252a861c4bb3`.
Epic child inspection confirms Feature 4 active with no reported incidents.
Read-only Git inspection at Feature head
`bf8852a0957a2d77c70bba1af640e437dc020334` confirms Tasks 008 and 009
are active. The delta from the reviewed Task-contract head `f5d85c14f`
contains only their work records and the Architect review record; it adds
no repair implementation, product, design or model changes.

Reviewed the committed Architect sign-off in
`docs/feature_artifacts/feat_067_004/acceptance-repair-plan-review.md`.
It covers the full architecture impact inventory, existing design ownership,
normal admission and refusal/restart behavior, and the independent 27-case
matrix. Its reported 591-element/810-relationship/25-view source check is
Architect evidence, not a new Epic execution. Existing designs and native
Code coverage need no additional Epic edit for this admission-only delta.
Reconcile them against actual delivered repairs before acceptance.

Feature Lead reports exact-plan READY publication
`be1a3b0130adb4d5b8af39c0f8d3e0408ce191df00149f718d15836b055e509d`
and first-attempt admission without incidents for both original repair Tasks.
The Lead confirms consumed contract revisions `2218cf743` (008) and
`dbb0ba89d` (009), with execution digests respectively
`af3620601e3e437be208c99f20c29dd3c1a7f32f11d7449d1887816371fdc99f`
and `4da82b9ef42414d9ab990b1d6b291dd6af827175a382389d900d4df44e76dec9`.
These admission details are owner-reported; Epic inspection independently
confirms Feature lifecycle and mirrored Task status, not Task runtime receipts.

Task 010 remains the separate independent owner after both repairs integrate,
retaining contract `f5d85c14f`, explicit UI skill, all 27 original cases,
negative regressions and affected prior-proof checks on the exact candidate.
Actual activation refusal capture, attributable historical provenance,
immutable evidence preservation and real positive/negative admission remain
delivery obligations. Completed 001–007 and accepted K1/responsive proof
retain their dispositions. Issues #360–#362 and Feature acceptance remain
open pending verified delivery; no new approval or competing dispatch is needed.

This acknowledgment changes no canonical plan or decision. Validation:
canonical Epic/Feature reads, read-only Feature Git review, child inspection
and `git diff --check`. No repaired-case pass, new browser/render evidence,
or issue closure is claimed. Return control for ordinary supervised 008/009
delivery, integration and independent 010 admission.

## Integrated repairs and independent verification admission

Epic Manager verified that candidate
`cac2f39d901398a16605e11010c2d4a454be6f0a` contains both Task 008
merge `69510647180cc1c360c99e1e5a5c8b74498c1a69` and Task 009 merge
`181b4d0ef797ba52ed616f0cafb5e927b5755884`. Compared with admitted
pre-repair Feature head `bf8852a09`, the integrated diff contains only tests,
Task records and repair evidence. `cascade/`, `architecture/`, root
`DESIGN.md` and `PRODUCT.md` are unchanged; the integrated diff passes
`git diff --check`. Read-only inspection at later Feature head `af2450d7d`
also reviewed the Architect's integrated reconciliation record; its later
changes document the review rather than change repair inputs.

The canonical mirrored Task 010 record is active, depends on both repairs,
pins plan `95bccd308` and retains explicit UI adapter metadata and Skills.
Feature Lead reports first-attempt admission without incident and consumed
contract `f5d85c14fc85385d4b5ce5dfa79be98ab8e8e312`, execution digest
`2a74d13df909240b5013f5668c578366c74607637c44b64650b01e64766b3737`.
Epic child inspection independently confirms Feature 4 active without
reported incidents; individual Task runtime receipts remain owner-reported.

Reviewed the committed provider and reconstruction repair reports and actual
shared-fixture diff. The provider report captures typed baseline refusals for
all four lifecycle nodes: each activation reports missing configuration,
rather than an assumed cause. It records all eleven priority cases and four
named lifecycle cases passing after isolated configuration and real admission.
The reconstruction report records all twelve original cases passing, exact
generation provenance and meaningful missing/corrupt/revision/owner negatives.
These are implementation-owner results; Task 010's independent integrated
matrix remains pending. Historical source-label discrepancies and the 2,021
unresolved historical entries retain their existing disposition. No historical
artifact or acceptance state has been rewritten or retroactively approved.

### Additional shared-consumer and visual findings

The provider Task's expanded shared-consumer command records **56 passed,
1 failed**. Preserve the failure as an outstanding regression check:

`tests/lifecycle/test_approval_to_rollup_scenario.py::test_lifecycle_approval_to_rollup_system_scenario`

The failure is at the existing `gate_rollup["features"]` assertion: expected
`["feat_090"]`, actual `[]`. The report's actual delivery projection is
`merge_verification_pending`, blocker `accepted_current_generation_missing`,
evidence status `legacy_unverified`, prerequisite
`restore_review_evidence_or_record_terminal_disposition`. Read-only source
inspection confirms this direct shared-scenario consumer still seeds only
`closed=True` before expecting merge-gated rollup. Later follow-up dispatch,
Epic completion and restart assertions are therefore not verified by that run.
A green 27-case matrix alone does not dispose of this shared-consumer gap.

Feature Lead remains accountable for disposition through its lifecycle/forge
fixture workflow. Task 010 must independently reproduce the exact node and
report the actual refusal and acceptance impact before selecting a further
bounded repair. Keep real current-generation acceptance, target/merge identity,
completion and restart assertions meaningful. A synthetic terminal closure
used by the setup-only serial-dispatch test is not evidence of verified forge
integration for this full-rollup scenario. No production gate relaxation,
skipped assertion, competing fix or new Task is authorized by this record.
If a further repair is warranted, use the owning Feature's guarded planning,
architecture review and separate independent verification; escalate any
demonstrated production change beyond dec_005 before implementation.

The provider report also identifies long context evidence crossing its local
column in the desktop blocked-close view, despite no page-width overflow.
Task 010 independently assesses readability, overlap with controls, keyboard
operation and materiality, with exact candidate/viewport evidence. Page width
alone is not sufficient visual acceptance. Preserve the finding until the
Feature owner records its supported disposition or scopes a required repair;
this handoff neither classifies it as harmless nor expands product/UI scope.

### Design review and next owner boundary

Reviewed root DESIGN §§12.1–12.2, Workspace C4 evidence/ownership contracts,
Watchdog accepted-selection/restart rules, War Room native navigation/source
contracts, the Architect's integrated review, reports and actual test diff.
Landscape/context actors, container storage/communication, approval and review
component ownership, native Code declarations and production failure/restart
paths are unchanged. New provenance helpers are test-only and do not create
runtime components. Existing designs/model therefore need no Epic edit for
this diff. The final Task 010 report must reconcile source contracts and
affected prior proof against its exact candidate; this review claims no fresh
render, navigation, browser or functional test execution.

Keep all seven completed Tasks, accepted K1 and responsive proof intact.
Task 010 retains the 27-case matrix, shared/negative regressions and affected
responsive/keyboard/native-source verification. Feature acceptance and issue
#360–#362 closure remain pending independent delivery and accountable material
finding dispositions. No canonical plan, sign-off or lifecycle state is
changed here. Return control for normal supervised independent delivery.

## Independently reproduced rollup gap and bounded follow-up

Epic decision `dec_011` extends the existing internal repair workflow to the
shared-consumer fixture gap. It is an Epic decision, separate from Feature
`dec_011` that established Tasks 008–010. The human's internal repair authority
and Epic `dec_005` cover this test-only follow-up; no new Feature, outside-owner
wait or Feature-completion prerequisite is needed.

Task 010 independently reproduced the exact rollup node on candidate
`63e957e092938e0b4c390309324ab58de55bf78c`: **1 failed in 17.18s**.
Real setup, Task merge, open review and pre-close gating passed; line 83
expected `["feat_090"]` and received `[]`. The supplied diagnostics remain
`merge_verification_pending` / `accepted_current_generation_missing` /
`legacy_unverified` / `restore_review_evidence_or_record_terminal_disposition`.
Later dependency release, follow-up Feature/Epic rollup and restart assertions
did not execute. This is independent-owner evidence, not an Epic test rerun.

Read-only inspection of that candidate confirms
`tests/lifecycle/test_approval_to_rollup_scenario.py::_close_feature_review_and_rollup`
calls `write_scenario_open_review(..., closed=True)` and immediately reconciles.
The shared writer records route and closure but no accepted generation or Git
integration proof. Current `cascade/review.py::feature_delivery_view` and
`cascade/boss/rollup.py::current_feature_obligation` require those facts before
normal completion. The fixture's existing expectations must be exercised with
valid evidence; closure alone cannot establish verified integration.

### Feature ownership and delivery sequence

1. Task 010 finishes its original independent report and delivers through normal
   supervision. Preserve the 27-case matrix, negative/shared regressions,
   accepted K1/responsive evidence and its independent visual assessment. Do not
   reopen completed repairs or turn the verifier into an implementation owner.
2. Feature Lead revises the canonical plan and mints one complete, bounded
   lifecycle/forge fixture repair Task, dependent on completed Task 010. Its
   owned paths are the failing scenario test and only necessary shared test
   helpers, focused regression tests and evidence. The Task must diagnose and
   record the actual generation, source/target identities, accepted merge and
   intended-target ancestry through established isolated fixture and acceptance
   observation boundaries. Use real local Git objects and production admission,
   delivery and reconciliation logic with deterministic test-only forge inputs.
3. A separate independent verification Task depends on repair integration. Run
   the exact failing node through all original assertions, including both Feature
   completions, dependency release, exactly-once events and restart idempotence.
   Verify missing, stale or mismatched acceptance and absent target ancestry
   remain blocked using economical focused regressions. Rerun all 27 original
   cases plus affected shared-helper consumers on the same integrated candidate;
   preserve source hashes and justify any retained prior browser/Code proof.
4. Both Feature planning roles review contracts, ownership and full architecture
   impact before sign-off. Refresh exact-plan architecture publication before
   ordinary supervised admission. Confirm actual guarded-contract consumption;
   record repair merge, tested candidate and independent dispositions at delivery.

Do not simulate successful gate returns, replace verified integration with
terminal closure, drop original assertions, skip blocked behavior, change
production gates or install/configure providers outside disposable fixtures.
Existing historical evidence stays immutable. A demonstrated production defect
requires a further explicit scope review before implementation. These Tasks are
non-UI unless their actual scope includes browser experience work; any separate
UI implementation and independent verification require the UI adapter in both
Task metadata and mirrored Skills.

The desktop blocked-close context-column finding remains separate. Task 010
must supply exact candidate/viewport evidence and an independent materiality
assessment. This authorization includes no UI repair or harmlessness finding.
Feature acceptance remains pending accountable disposition and verified delivery;
the original issues remain evidence links, with closure based on their verified
contracts rather than this planning decision.

### Architecture impact and owned review

Reviewed root `DESIGN.md` test ownership, `cascade/DESIGN.md`
`REQ-REVIEW-DELIVERY-001` / `DEC-REVIEW-DELIVERY-001`,
`cascade/boss/DESIGN.md` `REQ-BOSS-CLOSEOUT-001`,
`cascade/watchdog/DESIGN.md` `REQ-WATCHDOG-DISPATCH-001`, and the Workspace
revision-pinned evidence contract against the fixture and production source.

| Level / views | Impact and Feature Architect verification |
|---|---|
| `cascade-landscape`, `cascade-context` | Isolated fixture correction adds no people, systems or product responsibility; retain views and verify delivered scope. |
| `cascade-containers` | Same runtime/data boundaries. Temporary Git objects and review registry fixtures exercise existing persistence; no new store or communication path. |
| `cascade-supervisor-components`, `cascade-team-components` | Existing Boss, review, completion and Watchdog collaborators keep their responsibilities; fixture preparation supplies evidence to their actual gates. |
| `cascade-boss-code`, `cascade-watchdog-code`, `cascade-workspace-code` | Existing anchors cover `feature_delivery_view`, `current_feature_obligation`, review observation/acceptance, dependency delivery and Git evidence. Test-only helper symbols add no production component. Check actual model/source links at final diff; do not invent native Code nodes for test scaffolding. |
| Behavior / restart | Open review → closure without acceptance remains blocked; current-generation acceptance plus intended-target ancestry → real reconciliation → dependency release → follow-up completion → restart without duplicate events. Persist evidence in disposable Git/registry fixtures and trace missing/stale/mismatched evidence failure. |

Separate owning DESIGN.md and model edits are unnecessary for this proposal:
the existing rules already require precisely the acceptance, ancestry and
restart behavior the fixture must exercise. This is a scoped no-change finding,
not a claim that repair execution or final architecture validation passed.
Feature Architect reconciles it against the delivered diff and publication.
No production source, design/model or another team's worktree was modified by
this Epic review. Validation is canonical reads, read-only source/design/view
inspection, recorded decision and `git diff --check`; no additional functional,
browser, render or source-contract check was run here. Return control for Task
010 delivery and Feature planning of the bounded follow-up.
