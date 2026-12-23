# Monitor follow-up: existing repairs and approval reconciliation

## Observed state and owner actions

Follow-up to the human's 16:33 UTC monitor report on 2026-12-22. Runtime main is
`09d9ee00c75639f9e953c40383b2dc712b214cb7`. Local Feature 1 is `f2422ae8`,
Feature 2 `5ed2233f`; both ancestry checks (Feature 1 into 2, Feature 2 into 3)
pass. Main is also an ancestor of Feature 1. The reviewed runtime/fixture fix is
therefore available locally; it does not change the old published CI result.

Direct-parent `recover_feature` replayed the **identical original request** for
each action, preserving its evidence, references and fingerprint:

| Original review | Existing action | Canonical replay result |
|---|---|---|
| [352](https://github.com/vincentc-b/CascadeCode/pull/352) | `feature_repair:feat_067_001:a743d463ee254b8a4b79b892` | generation 1, waiting, `stale_target_head`, next `refresh_review_observation` |
| [354](https://github.com/vincentc-b/CascadeCode/pull/354) | `feature_repair:feat_067_002:4f8c4fc8ac25f3c62b561b09` | generation 1, waiting, `stale_target_head`, next `refresh_review_observation` |

Both return replayed/requested/acknowledged true, admitted/executed/verified
false, wakeup_acknowledged false and owner_live false. Neither has a claim or
repair Task. No new action generation or request-content change was attempted.

Independent GitHub API reads confirm #352 OPEN at `2a3ad775 -> 13fa0905`,
Recovery contract SUCCESS ([job](https://github.com/vincentc-b/CascadeCode/actions/runs/50959882948/job/157319440505));
#354 OPEN at `3c22689a -> 2a3ad775`, Recovery contract FAILURE
([exact job](https://github.com/vincentc-b/CascadeCode/actions/runs/50959887367/job/157319453786)).
No current-local-head CI or passing republication is claimed.

The monitor reports fresh authenticated recheck failures: #352
`review_evidence_persistence_failed/evidence_unavailable`; #354 connection ended,
then `review_observation_in_progress/coalesced`. Read-only registry inspection
also finds #354's periodic observation `current_candidate_pair_unproven` and
prospective state `conflict_or_moving_target`. These are separate observations,
not inferred causes. No competing HTTP observation was started in this turn.

Deployed `cascade/feature/repair.py` still hardcodes the Epic review target and
parent checkout in the open-review admission gate. The earlier waiting-phase
pre/post-introduction defect remains in the existing handoff. Existing Epic 065
ownership through merged PR #355 must cover guarded observation persistence,
the actual stacked target, moving-head validation and same-action re-admission.
Do not create another brief or bypass review/CI. Feature 2 must inspect the
already-integrated fixture correction rather than blindly apply `8eeec470` again.

## Scope comparison and exact authorization boundary

[Full retained-scope diffs](epic_067_scope_receipt_deltas.md) compare each current
Feature to approved Epic revision `3aa688cb136a8cb9125f03fc5961884671b906cb`.
The historical scope digests reproduce all four original approval receipts.
Titles, dependencies, providers, models, reasoning and flex settings are unchanged.

- Feature 1: stale `a428666c`; concrete pilot surface, dependency pins, safety and
  architecture evidence elaborate the approved work; closeout is hash-retained.
- Feature 2: stale `08d824ad`; concrete runtime/provider proof and architecture
  details elaborate the skill integration contract; closeout is hash-retained.
- Feature 3: stale `5f163007`; intent/scope/acceptance are unchanged. Retained
  headings `Planned Task ownership` and `Architecture and validation` now contain
  the four disjoint Tasks and detailed Workspace verification contract.
- Feature 4: current; unchanged approved scope, still dependent on Feature 3.

No new Epic contract expansion or changed provider authorization was identified.
This assessment is not a replacement approval receipt. `_scope_body` retains
these headings, while `_feature_needs_approval` skips ordinary active/completed
Features. Authenticated `approve_feature` would therefore skip receipt renewal.
No direct ledger write, timestamp reset, rollback of accepted planning, digest-
forcing spec edit, or unauthenticated approval helper invocation was performed.

The documented completed-delivery route is
`approve_delivered_feature_revision` (Feature DESIGN, approval/readiness code).
It appends explicit operator acceptance while preserving the original receipt,
bound to the original approval commit, original review URL, full current document
revision, exact reviewed source and native two-parent delivery merge. That
concrete evidence bundle and explicit operator acceptance are required before
using it; the open reviews have not supplied accepted final delivery evidence
in this turn. It does not support active Feature 3. Runtime owner must provide
supported active-scope reconciliation/renewal, distinguishing nonmaterial
planning elaboration from a material choice requiring authenticated review.
No actionable new scope-approval request is ready yet.

## Routing, activation prerequisite and continued delivery

Updated message to Epic 065 (`epic067-1633-existing-runtime-owner-updated-gates`)
was rejected: `communication is scoped to direct parent or child`. It was not
delivered. The operator/supervisor must relay this evidence to Boss/the existing
runtime owner. GitHub confirmed the [update on original ownership PR #355](https://github.com/vincentc-b/CascadeCode/pull/355#issuecomment-7959169948).
It provides a visible handoff, not acknowledged runtime assignment or successful activation.

Read-only provider ledger has an active Epic 065 blocker: `cursor`,
`provider_not_authenticated`, with `claude-opus-5-5` for Epic roles,
`claude-sonnet-5-5` for Feature roles and `composer-2.5` for SWE. It lacks an
observation timestamp, so fresh supported availability/authentication preflight
is required. Operator must authenticate the selected provider or explicitly
review a supported provider/model selection change before activation. This
Epic cannot change another owner's selection or credentials. No installation
or configuration change is authorized by this record.

Owner handoffs were enqueued to Features 1/2 with current heads, original action
IDs and preserved guards. Feature 3 continuation was enqueued, explicitly
preserving the live Task 003 merge and Task 004 dependency execution. Subsequent
read-only Git observation found Feature 3 head `85831a63`, containing Task 003
merge `a8de7321`, Task 003 in completed and Task 004 in active with its original
UI skill and dependencies. This establishes integration and activation records,
not completed independent acceptance. Feature 4 remains backlog; its Feature
team owns Task minting after canonical prerequisite qualification. This Epic
must not mint duplicate Tasks or start Feature 4 early.

## Design review and validation

Reviewed Feature DESIGN approval contract, approval service, retained-scope
hashing, periodic closeout gate, direct-parent supervision and deployed repair
admission against these work records. This change only records evidence and
handoffs. Landscape/context, container boundaries, components, native Code
symbols, persistent state and execution flows are unchanged; no DESIGN/C4 edit
or render is required for this diff. Runtime implementation owners retain
design/model/source-contract and normal/failure/restart verification obligations.
Actual checks: read-only board/receipt and ledger inspection, historical scope
comparison, Git ancestry and delivery/status inspection, independent forge CI
reads and canonical same-action recovery replays. No implementation tests or
dependency setup were needed for these planning artifacts. `git diff --check`
is the focused pre-commit check. Original PRs, approvals and completed Task
deliveries remain preserved; repair admission and approval reconciliation are
still unresolved.

## Feature-owner scope and independent-proof continuation

The subsequent Feature 3 owner report pins completed Task 003 to merge
`a8de73212fc67268416d945713fef0e700756502` and active Task 004 to clean
Feature head `85831a63`. This Epic turn independently read the canonical
Feature plan: revision remains `a360d2cec7cfa14711e9eb9b7ca0bf35712f7fe3`,
status active, original approval timestamp unchanged. Direct-parent inspection
returned active with no incidents. Canonical children still show Features 1/2
completed and Feature 4 backlog. Task 004 running/first-attempt status and the
browser measurements remain Feature-owner reports, not independent acceptance
by this Epic team. No restart or interference with that execution is indicated.

Re-read `cascade/feature/readiness_evidence.py`, `cascade/approvals.py`,
`cascade/feature/DESIGN.md` and the Watchdog acceptance prerequisite. The
retained-scope comparison above still explains the Feature 3 receipt drift:
`Planned Task ownership` and `Architecture and validation` are not excluded
planning headings. Ordinary already-approved active Features are skipped by
`_feature_needs_approval`; no supported active-scope renewal operation is
exposed to this Epic role. Do not rename headings to manufacture digest equality.

The completed-delivery helper requires **both** the current and delivered
Feature documents to be completed. It verifies the original stored full/scope
digests and timestamp, the exact reviewed full revision, review URL, and a
native two-parent delivery merge whose second parent is the reviewed source.
It appends a receipt rather than replacing original approval evidence. These
are prerequisites to explicit operator acceptance, not authorization to mark
the active Feature completed or invoke the helper now. If the actual delivery
path refuses before those prerequisites exist, retain its exact refusal and
route supported active-scope renewal to the existing runtime owner. The known
acceptance code is `approval_evidence_stale`, next
`refresh_exact_revision_approval`; a fresh post-delivery refusal is not claimed.

Feature 3 should finish independent proof and report the actual delivery gate
with the exact validated delivery/source/merge and review references when
available. Keep F1–F7 advisory, with authority/retry semantics assigned to their
runtime owner rather than changed by evidence work. Feature 4's team owns Task
minting after canonical predecessor qualification. Original PR #352/#354 repair
actions, CI, approvals and the existing Epic 065/provider-preflight handoff
remain separate and unchanged; no new repair request is justified by this report.

Design review for this continuation covered the Feature approval contract and
the existing Workspace proof ownership in the current Feature plan. Task 004
still owns implementation-to-DESIGN/native Code reconciliation and actual
navigation verification. This evidence-only diff changes no actors, container
or component boundaries, Code symbols, persistence or behavior; no model,
DESIGN edit or render is needed. Focused verification is canonical plan/child
inspection, source-contract inspection of approval prerequisites, Git lifecycle
record inspection and `git diff --check`. No new approval, deployment, dependency
setup, product edit or completion is asserted.

## Independent-proof contract consumption handoff

Feature 3's subsequent message
`feat_067_003:feat_067_003:task004-contract-consumed-85831a63` reports
Task 004 running on original attempt 1 without incident or recovery action.
Its supervisor reports consumed execution contract
`42fe8384a1313b4912cffd144e3b180f7901a3a84ec7e1e9ff3cce3c6bdcbb37`
from Task revision `2ca68f2b`. Explicit UI skill assignment, all three
dependencies and independent failure/rerun, browser and native Code/source
navigation obligations remain intact. These are owner-reported execution
facts, not completed independent acceptance.

This Epic turn independently confirmed canonical Feature 3 active without
incidents, Features 1/2 completed and Feature 4 backlog with Feature 3 still
a prerequisite. Local Feature 3 ref remains `85831a63`; no new delivery is
claimed. GitHub API reads independently reconfirmed original reviews open:
#352 at `2a3ad775 -> 13fa0905`, Recovery contract success; #354 at
`3c22689a -> 2a3ad775`, Recovery contract failure. The job links above remain
the exact published CI evidence. Neither local fixture acceptance nor Task
progress establishes passing CI for a republished #354.

The current tool inventory exposes no active-scope approval renewal operation.
Re-reading `_feature_needs_approval` and the Feature DESIGN completed-delivery
contract confirms the previously recorded distinction. No concrete new human
authorization bundle is ready. Preserve both original repair actions and the
existing Epic 065/provider-preflight escalation; no new repair generation,
competing observation, approval mutation or Task restart was attempted.

Handoff: let the original Task 004 deliver through normal supervision. Feature
3 must report actual independent results and the actual subsequent acceptance
gate with pinned delivery/review references. Feature 4's team owns Task minting
when canonical predecessor qualification permits it. No early mint or merge
interference is authorized by this progress report.

Design review: the existing Feature approval contract and delegated Workspace
proof obligations remain accurate for this evidence-only update. Landscape,
context, container, component, native Code and behavioral views are unchanged
because this diff changes no implementation, interface, state or architecture
requirement. No DESIGN/model edit or render is needed. Verification comprised
canonical child/parent inspection, Git ref inspection, approval source/design
inspection, fresh GitHub CI reads and `git diff --check`.

## Independent proof integrated; late Feature planning handoff

The owner message `feat_067_003:feat_067_003:feat003-independent-proof-awaiting-merge-1c872128`
reported original Task 004 awaiting its parent-turn merge. This Epic turn's
canonical `list_children`, `read_doc(feat_067_003)` and direct-parent inspection
now show Feature 3 **completed**, with all four completed children named in
its closeout and no incidents. The current Feature revision is
`99fb7d8ce581860eef282a57bf38f578f62b337f`; its current history includes
independent proof integration `4fb37727`. The previously queued Task tip is
historical evidence, not the current integration identity.

Read the integrated `docs/feature_artifacts/feat_067_003/independent/REPORT.md`,
Workspace DESIGN diff and native model function declarations at that Feature
revision. The report records actual native and browser reproduction, explicit
single-context critique degradation, negative/interrupted/fresh-run evidence,
25-view rendering, five pinned Code/source journeys and warm render reuse.
It distinguishes synthetic UI transport, static detector limits, unexercised
states and the focused safeguard timeout/retry environment. These are delivered
Task results reviewed by the Epic; the Epic did not rerun those executions.
F1–F7/D1–D2 remain advisory inputs, with authority/retry semantics routed to
the runtime owner rather than implicitly authorized for UI alteration.

Canonical children now show all three core Features completed. Feature 4 is
still backlog, has no Tasks and retains its three declared dependencies.
Direct-parent inspection reports backlog without incidents. The read-only
dispatch projection `.cascade/feature_dispatch.json` has no Feature 4 entry.
Thus predecessor qualification is observed; Feature 4 startup is not claimed.
Ordinary dispatch belongs to the supervisor between parent turns. The exposed
`restore_feature_dispatch` recovery path requires an admitted Epic action;
no such recovery action was supplied by this event.

Both coordination messages were successfully enqueued:
`epic_067:epic_067:feat003-proof-integrated:99fb7d8c` requests exact closeout
review/source/delivery and actual approval prerequisites from Feature 3;
`epic_067:epic_067:feat004-core-qualified:99fb7d8c` hands qualified predecessors,
integrated artifacts, sole shared-style ownership, bounded component Tasks,
independent proof and full DESIGN/C4 acceptance to Feature 4. Its team owns
Task minting after normal admission. No new Task, restart or lifecycle write
was performed by the Epic.

Completion status alone does not prove scope-receipt reconciliation or a green
published review. The preserved PR #352/#354 generation-1 repair evidence,
runtime-owner handoff and original approval receipts remain separate; no new
CI observation or approval renewal is asserted here. No concrete human
authorization bundle is available from this event.

Design review: the delivered Workspace section describes current source-linked
entry points, atomic evidence, bounded processes and interruption/fresh-run
behavior without delivery attribution. Its native Code nodes identify actual
Function symbols and Workspace ownership. The report covers root, Task and War
Room boundaries and higher C4 levels with concrete unchanged reasons. This
Epic diff only records evidence and sequencing: no actor, runtime/container,
component, Code or behavioral contract changes, so no Epic DESIGN/model edit
or render is needed. Verification is canonical board/owner inspection, pinned
Git/report/design/model reads and `git diff --check`. Final publication and
approval receipts remain owner-reported prerequisites rather than inferred
from canonical completion.
