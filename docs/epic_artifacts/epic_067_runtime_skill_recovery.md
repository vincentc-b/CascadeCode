# Branch-local skill runtime recovery

## Operator closeout: unexecuted disposition and original-review reconciliation

The operator requested Epic closeout and guarded disposition of the two
never-admitted waiting repair requests. Fresh canonical action snapshots and
Feature event streams showed no matching authorization events, introductions,
reserved children, claims, budgets, execution results or validation receipts.
Both original generation-1 requests retained their immutable content; their
attempt outcomes were null. The supported disposition transaction independently
rechecks these absence proofs under its lifecycle fence.

- Feature 001 action `feature_repair:feat_067_001:a743d463ee254b8a4b79b892`
  returned `ok=true`, `phase=superseded_unexecuted` at 05:06:50 UTC.
  Evidence digest: `b9b9a3266be459ec438850403aeae049ccc2bda40c374554146d8d7e6b3add9d`.
  Admission, execution and verification remain false. Its next prerequisite
  is `reconcile_original_review_acceptance`.
- Feature 002 action `feature_repair:feat_067_002:4f8c4fc8ac25f3c62b561b09`
  returned the typed refusal `original_review_changed`, next prerequisite
  `restore_original_review_identity`. The persisted action remains
  `waiting/stale_target_head`; the refusal did not dispose it. Its immutable
  `target_ref=feat/feat_067_001` differs from the original PR's current registry
  `target_branch=epic/epic_067` after actual retargeting and merge. No stale
  target restoration, action rewrite or manual registry change is authorized.
  Supervisor/runtime ownership must provide a supported disposition that
  accounts for this accepted retargeting, or retain the precise refusal.

Fresh forge API and Git checks independently confirm:

| Original review | Actual source | Accepted merge |
|---|---|---|
| [PR #352](https://github.com/vincentc-b/CascadeCode/pull/352) | `0e79b2faedc49af6e8e5186ea31e56d9a4ae7903` | `8c943ef54c43784d2a9c9b852599fb488cfd88f3` |
| [PR #354](https://github.com/vincentc-b/CascadeCode/pull/354) | `2313c05a321d49cb688df9a8ffcaa89dbac4f9a5` | `9d486e66b9e141b5951763b855e39907bfd47c21` |
| [PR #357](https://github.com/vincentc-b/CascadeCode/pull/357) | `b1217487de6909e994f893ef45d4f1be3a2dfcd5` | `85dbb1ace5a3a89af4d8a64b3c37fab7737759e3` |

All three target `epic/epic_067`; each merge's exact second parent is its
actual source, and each merge is an ancestor of synchronized local/remote
Epic head `590838b4b1bf5958cb5d78c1cc299d45c7e3d7e0`. The exact sources and
merges all have completed/successful `Recovery contract` results. Canonical
registries still report generation 0, `closed=false`,
`accepted_merge_sha=null`, and `reconciliation_status=pending`, despite their
forge-acceptance evidence. These checks preserve actual accepted history;
they do not substitute for canonical original-review finalization.

The following immediate-child handoffs are confirmed enqueued:
`epic_067:epic067-closeout-pr352-original-reconciliation-20261223`,
`epic_067:epic067-closeout-pr354-unexecuted-disposition-refusal-20261223`, and
`epic_067:epic067-closeout-pr357-original-reconciliation-20261223`.
Supported `recover_feature` calls for all three returned completed child
status and `pending_feature_result`, with `durable_result=false`. These are
coordination results, not review acceptance or confirmed Supervisor execution.
The Feature 002 handoff includes the exact retargeting refusal and requests
the accountable Supervisor/runtime route rather than another repair request.

Supported `reconcile_completion_rollup` returned `ok=false`,
`reason=child_repair_verification_pending`, `blocker_ids=[feat_067_002]`,
generation `sha256:4541ba9c1d6405a9a8d04e3beef28ea8019f1ea57467e1b8b8847563e997f7bc`,
with no review URL or durable completion. This supersedes the earlier
two-child repair blocker. Feature 004 generation 2 is independently read back
as `verified`; its original review is closed/accepted at `adbf14b33`.
Independent post-merge UI acceptance under `dec_016` remains a separate
unresolved requirement. No new repair Task, generation, open-review verifier,
duplicate publication, issue closure or acceptance waiver occurred. Original
review receipts, Task evidence and accepted merges remain preserved.

Design closeout: reviewed the disposition transaction and direct-parent
adapter against `cascade/feature/DESIGN.md` (never-authorized disposition),
`cascade/epic/DESIGN.md` (direct-child recovery), the current root and War Room
design contracts, and normal/refusal paths through `team_supervision.py`,
`feature/repair.py`, `review.py` and `boss/epic_complete.py`. This change only
records guarded lifecycle receipts and routing in an owned work artifact.
Landscape/context actors and responsibility boundaries, container persistence
and communication, component interfaces, native Code symbols/navigation and
normal/failure/resume flows are unchanged. Therefore no DESIGN/model/source
contract edit, architecture render or browser run is required for this diff.
The retarget-aware runtime gap and independent UI-verifier gap remain explicit
and owner-routed. Verification: exact guarded MCP receipts, canonical ledger
and event readbacks, forge/source/merge CI, Git parents/ancestry, acknowledged
handoffs, supported closeout refusal and `git diff --check`.

## Canonical Feature completion and acknowledged accepted-review follow-up

The `FeatureCompleted` event is corroborated by fresh supported
`supervise_child(inspect)`: Feature 004 is **completed**. Its publication
validation incident is completed/succeeded at source `af5cb10a8` and proof
tree `0d4200595`. The local completed Feature record is present in Epic head
`de7fe807e0417768da1c1b699ba3e37954f8a38b`; remote Epic readback matches.
Earlier backlog and delivery-pending owner reports do not establish the
current lifecycle state. No Task requeue or recovery retry is required by
this readback, and no fresh repair-ledger terminal receipt is claimed.

Fresh forge API checks confirm original PR #366 is merged to `epic/epic_067`
at `adbf14b3327ee1f0d7a6f39fde639a5f7da97168`, with source
`af5cb10a83f523a38939438aa027ed342780966a`. Both exact revisions have a
completed/successful `Recovery contract`. Git confirms accepted-merge ancestry
and no subsequent differences in product, architecture, tests or Feature 004
evidence. The remaining changed paths are the Epic plan/recovery record and
the completed Feature lifecycle document. These checks establish integration
and lifecycle completion, not independent UI acceptance under `dec_016`.

Reviewed PR #371 at merge `a11b6caabce1085e5c81cf06f3177552a82b852d`:
`cascade/feature/mint.py` reserves a separate skills-assigned verifier for an
admitted open-review repair. `repair.py::_open_review_admission_gates` rejects
closed/accepted reviews with `review_is_not_open` and
`use_accepted_review_followup`. This is source evidence, not a newly attempted
admission or a confirmed runtime refusal. No post-merge verifier authority is
established by that open-review implementation.

Owner follow-up
`epic_067:epic067-feature-completed-postmerge-verifier-disposition-0500` is
**confirmed enqueued** to Feature 004. It requests the supported accepted-review
verification/acceptance disposition against exact merge `adbf14b33` and tree
`0d4200595`, or the precise supported-route refusal and accountable
Supervisor/runtime-owner escalation. It expressly prohibits minting an
open-review Task to probe admission. The verifier must be independent, carry
`skills/ui-design/SKILL.md` in metadata and mirrored Skills, and record actual
admission, rendered findings and dispositions. This acknowledged follow-up
does not establish the outcome of the earlier unacknowledged request.

Preserve the actual human merge, all fourteen Task receipts, 80 evidence
hashes and historical verification results. Issues #360–#362 remain open
pending the owning acceptance disposition. No new Feature, Task, publication,
runtime activation or acceptance waiver occurred here. Current immediate-family
message tools do not provide a direct Supervisor recipient; the acknowledged
Feature handoff is the available owner route, not Supervisor acknowledgment.

Design closeout: reviewed the Feature and Task ownership/receipt interfaces,
War Room focused-board refresh and failure contracts, and PR #371 admission
source. This work-record update changes no context actors, container/state
boundaries, component interfaces, native Code anchors or normal/failure/resume
flows. Existing owning designs and C4 levels therefore need no edits or
render. Verification comprises supported child inspection, exact forge/check
readbacks, Git ancestry and scoped byte comparison, routing acknowledgment and
`git diff --check`; no new browser review or test-suite run is claimed.

## Accepted human merge, owner synchronization and post-merge verification disposition

This readback supersedes the open/conflicting PR and pending-check statements
in the historical sections below. GitHub independently confirms the repository
owner merged [PR #366](https://github.com/vincentc-b/CascadeCode/pull/366) at
04:49:26 UTC. Accepted merge
`adbf14b3327ee1f0d7a6f39fde639a5f7da97168` has exact target/source parents
`afb244a19a4a019bcc6f3f353d58898571ba2a1c` and
`af5cb10a83f523a38939438aa027ed342780966a`, and proof tree
`0d420059532c0fe8aa33c87d2070247128a54d38`.
Both the [source Recovery contract run](https://github.com/vincentc-b/CascadeCode/actions/runs/51250305474)
and [accepted-merge run](https://github.com/vincentc-b/CascadeCode/actions/runs/51250423944)
are completed with success at those exact revisions. These are forge readbacks,
not a new Epic test run or independent UI-verification receipt.

Owner synchronization: clean local Epic head `8c1b92a659e9e9bdd9ae61a50c9553eee005a607`
contains the accepted merge and retains the local planning records. Git proves
the only differences from the accepted merge are the owned recovery artifact
and Epic plan. After a successful dry run, a normal non-forced fast-forward
push advanced `epic/epic_067` from `adbf14b33` to `8c1b92a65`; independent
`ls-remote` and local HEAD readbacks matched exactly. This record is also to be
committed and synchronized through the same non-forced owner path. No product
changes, accepted-history rewrite, Feature publication or new review occurred.

The monitor reports registry generation 2 has accepted the exact proof, with
closeout blocked by `intended_target_not_integrated` while local head differed
from the observed remote target. Local source inspection of
`incident_postcheck._intended_target_contains` confirms that its default path
requires exact local/observed-target equality before testing merge ancestry.
Synchronization removes that observed head mismatch; only a fresh supported
Supervisor postcheck can establish that the lifecycle blocker has cleared.
Do not infer canonical completion from ancestry or this push alone.

Post-merge acceptance disposition: retain `dec_016`'s separate independent UI
verification requirement on the actual accepted merge. The human owner merge
is preserved as an actual forge event, not a waiver or a newly supplied human
approval. PR #371 is independently confirmed merged at `a11b6caa`; its loaded
runtime status is operator-reported. Its source adds a distinct verifier
reservation to the admitted open-review route. That source review establishes
neither post-merge admission nor authority to create a new open-review Task
after the merge. Feature 004/Supervisor must establish the supported post-merge
verification lane against `adbf14b33` and its proof tree, assign an independent
verifier with `skills/ui-design/SKILL.md` in metadata and mirrored Skills, and
record its actual admission, findings and acceptance disposition. If the
available route refuses this merged review, return its exact refusal and route
the post-merge assignment/authority gap to Supervisor/operator. No new Feature,
open-review Task, duplicate repair, self-review substitution or acceptance
waiver is authorized by this handoff. Issues #360–#362 remain open pending
accountable verification and closeout.

Supported `supervise_child(inspect)` returned Feature 004 active and a
successful generation-2 publication-validation action at exact source
`af5cb10a8`, proof tree `0d4200595`. The supported `recover_feature` request
and Feature handoff request
`epic067-pr366-actual-merge-postmerge-verification-0453` did not return an
acknowledgment; their client waits were stopped. Their outcomes are unknown,
not confirmed refusal, recovery, delivery or wakeup. Do not duplicate an
unknown in-flight operation; the stable handoff request identifies this
attempt for supported readback. This record supplies the owner disposition
without claiming that a message was enqueued.

Preserve Task 014's completed delivery, all fourteen Task receipts, all 57
original and 23 repair evidence hashes, historical 293/27 acceptance and the
reported superseding 254/254 Task result. No Task requeue, runtime activation,
issue closure, lifecycle/ref-file edit or republishing of merged PR #366 was
performed. Dependency/bootstrap readiness remains separate from UI acceptance.

Design closeout: reviewed the Feature delegated-delivery ownership and Task
durable-delivery collaborators in `cascade/feature/DESIGN.md` and
`cascade/task/DESIGN.md`, the Epic direct-child recovery interface, native
verifier reservation changes in reviewed PR #371, and the exact-target
postcheck. This owned work-record/synchronization change adds no actor,
container, persistence boundary, component interface or Code source anchor;
existing context, container, component and Code views and normal/failure/resume
flows remain applicable. No architecture render or independent browser review
is claimed. Checks: forge merge and exact CI readbacks, Git parents/tree,
ancestry and owned-path diff, normal fast-forward dry run/push/readback,
supported direct-child inspection and `git diff --check`.

## Latest owner handoff and revision-specific review checks

Feature handoff `feat067004-g2-machine-delivery-pending-after-canonical-014`
reports the existing generation 2 action still at `delivery_pending`, with
`merge_original_task_delivery` next, while supported Task inspection reports
completed/already delivered on attempt 1. Epic Git readback again confirms
merge `eb480bac2` has validated tree `66755f79f101ab9c04c378ae6d481b257e127328`
and parents `b2a9e3d7e` / `ccc94f41c`; clean Feature head `01ba9f3a2` changes
only the completion record. Reconcile the original action against that receipt;
do not requeue or restart the completed Task. The reported 254/254 result
continues to supersede 247/247 on the same pair; no Epic rerun is claimed.

Epic supported direct-child inspection reports Feature 004 active with no
incidents. A read-only `inspect_feature_repair` call waited for the lifecycle
read lock and was interrupted without a receipt. Consequently the latest
generation projection above is Feature-reported, not a fresh Epic inspection.
No lifecycle recovery call or lock bypass was attempted in this follow-up.

Fresh forge readback confirms PR #366 remains open/non-draft/conflicting at
`7131f611403f8ef3b1e139aa18f82932308102dc`, targeting `epic/epic_067` at
`afb244a19a4a019bcc6f3f353d58898571ba2a1c`, with zero check runs.
PR #368's current head is `285dfb94fe131fa8698454f80f58594bf6ea67f8`;
its [Recovery contract job](https://github.com/vincentc-b/CascadeCode/actions/runs/51248696344/job/158302475443)
is **IN_PROGRESS**. The green result on its earlier head below is historical,
not evidence for this revision or independent verifier admission.

Feature acknowledgment `epic_067:epic067-g2-completed-delivery-verifier-0440-readback`
is confirmed enqueued. Supervisor owns post-delivery action reconciliation;
Supervisor/operator owns the separately admitted independent UI-verifier lane
with persisted adapter metadata and mirrored Skills against the delivered
prospective candidate, or an acknowledged reviewed runtime remedy through the
existing Epic 065 brief. No such admission is established. Preserve PR #366,
all accepted receipts and 80 hashes, exact-head Recovery contract, human review
and verified intended-target integration requirements. Issues #360–#362 remain
open; no publication or runtime activation occurred here.

Design closeout: reviewed `cascade/epic/DESIGN.md` immediate-child recovery,
`cascade/feature/DESIGN.md` reservation ownership, `cascade/task/DESIGN.md`
validation/delivery receipts and `cascade/feature/repair.py` read-lock boundary.
This owned work-record update changes no actors or context responsibilities,
container communication/persistence, component interfaces, native Code source
anchors, or normal/failure/restart flows; each C4 level and owning design remains
applicable without edits. No implementation or independent UI acceptance is
claimed. Checks: supported child inspection, Git parents/tree and lifecycle-only
diff, clean Feature checkout, forge revision/check readbacks, `git diff --check`.

## Completed Task delivery and remaining independent-verifier dependency

Follow-up owner handoff
`feat067004-task014-canonical-completed-prospective-merge-readback` confirms
both supported Task inspection and recovery status report `completed`,
`task_completed`, attempt 1, `delivery_wait=null`, and incident
`already_delivered` (`task_067_004_014:delivery:1:d1d26a496d65d4d0e9ab4cc8`).
The Feature independently reproduced the Task-shaped prospective merge tree
`795526fd840e990e031b1d83c3bf742b1c22f8da` against pinned `afb244a19`;
this remains owner verification, not Epic independent UI acceptance.
Fresh Epic read-only `inspect_feature_repair` confirms action
`feature_repair:feat_067_004:3a4a93c06672bd6c9ae43521`, generation 2,
still reports `delivery_pending` / `merge_original_task_delivery`, no blocker,
`verification_pending=true`, `verified=false`. Git parents/trees and forge
readback below remain unchanged. Reconcile the completed receipt through
the existing Supervisor action; do not requeue the completed Task. The prior
unacknowledged recovery call is not repeated. No independent verifier
admission or repaired-head CI receipt was established in this follow-up.

Feature 004 handoffs `feat067004-task014-merged-exact-prospective-verifier-disposition`
and `feat067004-task014-merged-eb480bac2-repair-verifier-handoff` establish the
requested owner reconciliation after the monitor observation: supported Task
inspection reports attempt 1 completed/already delivered, with the current
validated pair `ccc94f41cfaa1af11b2de8bf047b191897a009c7` /
`b2a9e3d7e236b5a35d1f6ca8e0dd0b8babafe18e`. The owner reports a superseding
**254/254** supervised result in 236.82 seconds on that pair. Retain the earlier
247/247 result and initial failures as historical evidence; do not sum them or
claim that the Epic reran the tests. This receipt supersedes the unknown Task
delivery status in the prior readback below. No re-enqueue or Task restart is
requested for this completed delivery.

Independent Epic Git inspection confirms merge `eb480bac2` has the exact
validated tree `66755f79f101ab9c04c378ae6d481b257e127328` and the two parents
above. Feature head `01ba9f3a2df9966bc94dbf441de97300938e3604`, tree
`b4edc6fee47c671986410c9b565d53a9e32d3b50`, differs only in the Task completion
record. All 57 historical and 23 repair evidence hashes were independently
recomputed from candidate Git blobs; both exact `dec_016` artifact blobs match.
Feature 004 also reports clean prospective merge tree
`0d420059532c0fe8aa33c87d2070247128a54d38` against pinned target `afb244a19`,
differing from the earlier Task rehearsal only in the completion record.
That prospective merge is owner-reported, not an Epic-reproduced merge or the
actual published head. Fresh Epic `supervise_child(inspect)` reports Feature 004
active with no incidents.

The Feature's exact repair inspection still reports generation 2
`delivery_pending`, next action `merge_original_task_delivery`, despite Task
completion. Supervisor/Feature 004 own reconciliation of that same action and
completed child; this stale projection is not authority to duplicate its
immutable reservation. Separate independent UI verification remains required
against the actual prospective merged candidate, with
`skills/ui-design/SKILL.md` persisted in metadata and mirrored Skills. No such
admission receipt is available to this Epic turn.

The existing [Epic 065 verifier-admission brief, PR #368](https://github.com/vincentc-b/CascadeCode/pull/368)
is OPEN at `9271cc65f7cc89e8a2d8a0792f8e45dd122916ee`, targeting `main`.
Its `Recovery contract` passed. Its body explicitly covers this distinct
single-reservation/independent-verifier gap and names end-to-end assignment,
candidate evidence, restart, skill loading and repair routing acceptance.
This is a planning brief, not an implemented runtime remedy or admitted
verifier. Supervisor/operator must route the existing brief to its Epic 065
owner and return the supported assignment receipt, or the reviewed runtime
delivery and activation prerequisite needed to make that assignment possible.
Do not create a competing repair reservation or substitute implementation
self-review for independent verification.

Fresh forge readback still shows original PR #366 OPEN/non-draft/unmerged,
source `7131f611403f8ef3b1e139aa18f82932308102dc`, target `epic/epic_067`
at `afb244a19a4a019bcc6f3f353d58898571ba2a1c`, conflicting, with no check
result. Preserve its identity, remote lease, original 13 receipts, signed
acceptance and human review gate. Independent verifier admission, exact repaired
head `Recovery contract`, human review and verified intended-target integration
remain pending. Issues #360–#362 stay open. No publication, runtime activation,
Task mutation or additional recovery call occurred in this turn.

Design closeout: reviewed Feature delivery ownership/generation-bound repair,
Task delivery ownership and Epic recovery boundaries against
`cascade/feature/DESIGN.md`, `cascade/task/DESIGN.md`,
`cascade/epic/DESIGN.md`, `cascade/feature/repair.py` and
`cascade/epic/recovery.py`. This work-record-only update changes no landscape
actors, context responsibility, container runtime/data boundaries, component
interfaces, native Code anchors or behavioral/restart flows; each level retains
its existing model and owning design. Implementation reconciliation and native
navigation evidence remain with Task 014 and its independent verifier.
Verification was supported direct-child inspection, exact Git parents/trees,
80 evidence hashes, authorized artifact blobs, forge/check readbacks and
`git diff --check`; no new UI test or independent experience pass is claimed.

## Current delivery readback after the operator queue observation

The human's 04:16 UTC observation supersedes the historical queued-delivery
receipt below. An empty queue and a live original execution required fresh
owner reconciliation, not replay of that receipt or another writer. This Epic
turn attempted supported `supervise_child(inspect)` for Task 014 and received
`recovery is scoped to a direct child`. Supported inspection of Feature 004
returns `active` with no incidents. The Task's current machine recovery and
validation receipts therefore remain for its Feature owner to establish.

Read-only Git inspection now establishes a later event: merge
`eb480bac2b782124786de7b92618f951ded8800f`, timestamped 04:23:09 UTC,
has exact parents `b2a9e3d7e236b5a35d1f6ca8e0dd0b8babafe18e` and
`ccc94f41cfaa1af11b2de8bf047b191897a009c7`. Its tree is exactly the
validated candidate tree `66755f79f101ab9c04c378ae6d481b257e127328`.
The clean Feature checkout is at subsequent commit
`01ba9f3a2df9966bc94dbf441de97300938e3604`; its only difference from the
candidate is the Task completion record. This verifies Git integration into
the Feature after the monitor observation, not canonical recovery closure,
independent UI acceptance or delivery into the Epic. The reported 247/247
result remains owner-reported; no test rerun was performed here.

Feature reconciliation request
`epic_067:epic067-task014-current-delivery-receipt-0425` was confirmed
enqueued. It asks for supported inspection of the original Task, current
validation/queue/merge receipts, and original-execution revalidation or
re-enqueue only if current recovery requires it. A subsequent supported
Feature `supervise_child(recover)` call did not return an acknowledgment
within this turn's bounded wait; its waiting orchestration was stopped.
Its execution/wakeup outcome is unknown. Do not duplicate that call or infer
admission from the enqueued coordination message. No manual queue, lifecycle,
ref or Task-worktree change was made.

Fresh forge API readback confirms original PR #366 is open, non-draft and
unmerged, with source `7131f611403f8ef3b1e139aa18f82932308102dc`, intended
target `epic/epic_067` at `afb244a19a4a019bcc6f3f353d58898571ba2a1c`,
`mergeable=false` / `dirty`, and no reported checks. The integrated repair
has not reached that PR. Feature 004 and Supervisor own canonical delivery
reconciliation and the existing guarded publication workflow. Preserve the
original PR and human review gate. Separate independent UI verifier admission
with persisted adapter metadata/mirror against the exact delivered prospective
merge remains outstanding; the operator's green PR #368 report alone does
not establish assignment. Exact published-head `Recovery contract`, human
review and verified Epic integration remain required. Original Task receipts,
historical acceptance and all 80 evidence hashes remain retained; issues
#360–#362 stay open pending verified integration.

Design closeout: reviewed `cascade/task/DESIGN.md` delivery collaborators,
`cascade/feature/DESIGN.md` delegated delivery ownership, and
`cascade/task/supervisor_recovery.py` completion/queue receipt precedence.
An empty queue alone cannot distinguish successful completion from invalidated
delivery. This work-record-only update changes no actors, runtime/data
boundaries, component interfaces, native Code anchors, execution flows,
persistence or recovery behavior, so no C4 level or owning design requires an
edit. Task 014 and its independent verifier retain implemented-diff and native
navigation reconciliation. Verification: supported child inspection/refusal,
exact Git parents/trees and clean Feature checkout, candidate-to-Feature
whitespace check, forge readback and owned artifact `git diff --check`.

## Task 014 fresh validated delivery reported after revalidation

Feature handoff `feat067004-task014-ccc94f41-final-validated-queued`
supersedes the revalidation-pending observation below. Its fresh supported
Task inspection reports attempt 1 `awaiting_merge`,
`validated_delivery_already_queued`, delivery `current=true/queued=true`,
at `ccc94f41cfaa1af11b2de8bf047b191897a009c7` against Feature base
`b2a9e3d7e236b5a35d1f6ca8e0dd0b8babafe18e`. Feature 004 reports final
supervised **247/247 passing**, 203.89 seconds, without skips or xfails;
publication ran first to avoid the previously reproduced stale UI boot hook.
This is the Feature owner's final validation report, not an independently
reproduced Epic test run. The committed repair report retains the initial
237-pass/10-failure run and isolated publication rerun; it does not contain
the final 247-pass log. Feature 004 must retain the exact final Supervisor
receipt/log reference during delivery reconciliation.

Fresh Epic `supervise_child(inspect)` returns Feature 004 active with no
incidents. Independent read-only Git checks confirm candidate tree
`66755f79f101ab9c04c378ae6d481b257e127328`, the exact `dec_016` inventory
blob `417401c35c3a0e99849bb48928ceb20ef385d2ad` and recovery blob
`0ca2d236b5e4607f97efbb7daa2035e003e277fc`, all **57 historical** and
**23 repair** evidence hashes, and a clean candidate diff whitespace check.
These checks establish artifact identity and retention, not Task integration
or independent UI acceptance.

Feature 004 reports a clean disposable prospective merge against pinned
target `afb244a19`, tree `795526fd840e990e031b1d83c3bf742b1c22f8da`,
with no product/model/test/evidence difference from the validated candidate
and six target Epic record differences only. That prospective tree remains
Task/Feature-attested pending ordinary integration readback. Supervisor owns
delivery of the existing queued child and fresh merge/review-state checks;
Feature 004 owns candidate and final test-receipt reconciliation. No rerun,
new repair generation or duplicate implementation is requested.

The separate independent verifier lane remains unestablished. Supervisor/
operator must provide supported admission against the actual delivered
prospective merge revision, with `skills/ui-design/SKILL.md` in metadata and
mirrored Skills, or return the acknowledged runtime-owner disposition for
the recorded single-child assignment limitation. SWE self-review and the
Watchdog postcheck do not establish that independent assignment. Preserve
original PR #366, target `epic/epic_067`, all 13 original Task receipts,
historical 293/27 acceptance and all evidence. Independent verification,
exact published-head `Recovery contract`, human review and authoritative
intended-target integration remain acceptance gates; issues #360–#362 stay
open. No publication, runtime activation or lifecycle mutation is performed
by this planning turn.

Design closeout: reviewed `cascade/feature/DESIGN.md` delegated delivery and
repair ownership and `cascade/task/DESIGN.md` delivery collaborators, along
with `cascade/task/supervisor_recovery.py` queued-receipt invalidation. This
owned work-record update changes no landscape/context actors, container or
data boundaries, component responsibilities, native Code symbols or flows,
persistence or restart semantics. No owning design or C4/model edit is
warranted; Task 014 retains implementation reconciliation and the independent
verifier must assess its actual delivered revision. Checks: supported child
inspection, exact Git identities, 80 evidence hashes, candidate and owned
artifact `git diff --check`. No new product test or rendered review claimed.

## Task 014 queued receipt superseded by revalidation

Feature handoff `feat067004-task014-revalidation-pending-architect` supersedes
`feat067004-task014-validated-delivery-ccc94f41`. The latest owner report is
attempt 1 running, action `none`, decision `unsafe`, incident
`delivery_invalidated_revalidation_pending`; the safe next step is to yield
for the original execution. The earlier queued deliverable
`ccc94f41cfaa1af11b2de8bf047b191897a009c7` is not current delivery proof.
The owner reports its clean Feature head remains `b2a9e3d7e`.

Fresh Epic `supervise_child(inspect)` confirms Feature 004 is active with no
incidents. Direct Task spec access returns `content_access_denied`, so this
turn does not independently establish Task execution or integration state.
Read-only Git verifies implementation `bf20b2caa2a1bda408d28f64c93140af39ea095d`,
tree `face8da23a15d44c99171c7106261aa3107a2645`, and both exact `dec_016`
artifact blobs: inventory `417401c35c3a0e99849bb48928ceb20ef385d2ad` and
recovery `0ca2d236b5e4607f97efbb7daa2035e003e277fc`.
These identities do not establish validated delivery or candidate acceptance.

Source review of `cascade/task/supervisor_recovery.py` confirms that a historical
`validated_delivery_already_queued` result becomes
`delivery_invalidated_revalidation_pending` when the Task is absent from
`pending_task_merges`. The reason alone does not identify why it left the queue.
Do not reuse that historical receipt as a fresh merge authorization. Supervisor
owns original execution/revalidation and ordinary delivery; Feature 004 owns
the final candidate/source/tree, prospective merge and final test-receipt
reconciliation. The prior Task-attested prospective tree and reported test runs
remain unaccepted pending that evidence.

The separate independent verifier admission gap below remains open. Supervisor/
operator must supply supported assignment with UI skill metadata and mirror
against the delivered candidate, or an acknowledged runtime-owner remedy.
Preserve the original PR #366, target `epic/epic_067`, all 13 original receipts,
57 historical hashes and sign-offs. Exact-head `Recovery contract`, independent
verification, human review and verified intended-target integration remain
required; issues #360–#362 remain open. No duplicate Task or recovery request,
publication, runtime action or lifecycle mutation was performed.

Feature acknowledgment was confirmed enqueued as
`epic_067:epic067-task014-revalidation-supersedes-queued-ccc94f41`.
This is a receipt for the coordination handoff, not Task consumption.

Design closeout: reviewed `cascade/task/DESIGN.md` durable delivery collaborators
and `cascade/feature/DESIGN.md` delegated delivery/owned review boundaries
against the recovery source. This record changes no people/systems, runtime or
data boundaries, component responsibilities, code symbols, persistence or
restart behavior; no C4 level or owning design needs an edit. Task 014 retains
implemented-diff reconciliation. Checks: supported child inspection, scoped-read
refusal, exact Git identities, source/design review and `git diff --check`.
No new product test or independent UI result is claimed.

## Separate verifier admission gap confirmed

Subsequent Feature Lead handoff
`feat067004-task014-admission-dec016-handoff-receipt` reports Task 014
`running/in_progress`, attempt 1, contract `260e37f3` consumed, and no incident.
It reports the UI skill present in metadata and mirrored Skills, and the exact
`dec_016` artifact disposition enqueued to the running Task under
`feat_067_004:feat067004-task014-dec016-pinned-target-disposition`.
This supersedes the earlier attempt-count-zero observation below. These are
Feature-owned Task observations; fresh supported Epic
`supervise_child(inspect)` independently confirms only that Feature 004 is
active with no incidents. No delivered candidate or independent verifier
admission is established by this handoff. The existing Supervisor/operator
assignment request remains outstanding; no duplicate reservation, recovery
generation or implementation work is requested.

Feature handoff `feat067004-g2-dec016-delivery-independent-lane-blocker`
confirms the corrected `dec_016` artifact disposition was enqueued to Task 014.
Its reported projection remains generation 2, `delivery_pending`, reserved
child `task_067_004_014`; its attempt-count-zero observation is not proof of
execution. Fresh supported Epic `supervise_child(inspect)` returns Feature 004
active with no incidents. Direct `read_doc(task_067_004_014)` returned
`content_access_denied`; this turn does not assert fresh Task execution state
from that refusal or from canonical dependency completion.

Independent source inspection confirms the assignment gap:

- `cascade/feature/mint.py::_mint_repair_action` requires `repair_request_id`
  while the active repair marker exists. The existing reservation branch in
  `_mint_task` rejects a changed specification rather than allocating a second
  child.
- `cascade/feature/repair.py::reserve_repair_child` persists one immutable
  Task/spec/request-digest reservation. Reusing the generation for a verifier
  would fail with `reserved repair child specification changed`.
- `mark_feature_repair_verified` requires the corrected checked source, required
  check observations, accepted merge SHA and target head. This is an integrated
  Watchdog postcheck, not pre-acceptance UI Task assignment.
- The exposed Epic tools contain no verifier-assignment or Task-mint boundary;
  `recover_feature` delegates existing Feature recovery and does not itself
  supply another child slot. No supported separate lane was established here.

Epic Manager retains coordination under `dec_016`. Supervisor/operator must
provide an actual supported independent verifier admission with
`skills/ui-design/SKILL.md` metadata and mirrored Skills, bound to Task 014's
delivered prospective merge revision. If the incumbent cannot admit it, the
Supervisor/operator must route this exact reservation limitation to an
authorized runtime owner for a reviewed assignment remedy and return owner
acknowledgment/review identity. No runtime owner has acknowledged this distinct
assignment gap in the evidence available to this turn. The completed mixed-
checkpoint publication repair does not establish that admission capability.
Do not remove the marker, invent another repair generation, duplicate the
reserved child, or substitute SWE self-review/Watchdog postcheck for the verifier.

Task 014's admitted implementation may continue. Its candidate still requires
affected keyboard/Board/loading/retry checks, focused publication safeguards,
57-hash retention and source-linked C4 reconciliation; independent verification,
exact-head `Recovery contract` and the original PR #366 human review gate remain
required before acceptance. Preserve target `epic/epic_067`, all original
receipts and signed evidence. Issues #360–#362 remain pending verified integration.

Design closeout: reviewed the Feature/Epic design ownership and recovery
interfaces against the inspected mint/repair/recovery functions. This owned
handoff changes no actors, runtime/data boundaries, components, source symbols
or execution/restart behavior at any C4 level; no design/model edit is warranted.
Task 014 retains reconciliation ownership for its implemented diff. Validation
was supported child inspection, scoped-read refusal, source/tool-boundary review
and `git diff --check`; no new product test or independent UI pass is claimed.

## Task 014 active and exact artifact disposition relayed

Epic `dec_016`, committed at `111ae31f26fc67794be59393940bc4ab34fd96be`,
answers the Feature's final Task contract handoff `260e37f3` without another
scope decision. Supported `supervise_child(inspect)` confirms Feature 004 is
active with no reported incidents. The mirrored Task record is now in
`docs/tasks/2_active/`, with `status: active`, dependency Task 013 and
`skills/ui-design/SKILL.md` in both metadata and its Skills section. This
establishes admission beyond the earlier backlog report; it does not establish
implementation delivery or passing verification.

For generation 2 action
`feature_repair:feat_067_004:3a4a93c06672bd6c9ae43521`, the exact artifact
outcomes from pinned target `afb244a19a4a019bcc6f3f353d58898571ba2a1c`
remain:

| Artifact | Authorized Git blob |
|---|---|
| `docs/epic_artifacts/epic_067_planning_inventory.md` | `417401c35c3a0e99849bb48928ceb20ef385d2ad` |
| `docs/epic_artifacts/epic_067_runtime_skill_recovery.md` | `0ca2d236b5e4607f97efbb7daa2035e003e277fc` |

Fresh byte/line comparison against source
`7131f611403f8ef3b1e139aa18f82932308102dc` reconfirms that the inventory
retains all 918 source lines and appends 484; the recovery record retains all
317 source lines with 555 inserted after its first line. Both blob identities
match Git. The inventory identity contains `bb489`, correcting the reported
`bb289` typo. Epic retains semantic ownership. Task 014 may carry these exact
outcomes through its guarded scope; this permission cannot bypass an actual
Task guard or replace newer records in the Epic checkout.

`message_team` confirmed **enqueued** for
`epic_067:epic067-dec016-task014-exact-disposition-260e37f3`, asking the Feature
owner to pass this disposition to Task 014 and continue normal delivery.
Enqueue acknowledgment does not establish consumption by the Task.

Independent verification remains a separate admission prerequisite after
delivery of the exact integrated candidate. Source review confirms
`cascade/feature/mint.py::_mint_repair_action` requires a repair request while
the marker exists, and `cascade/feature/repair.py::reserve_repair_child` rejects
a second identity or changed reservation. The Epic tool inventory supplies
neither Task minting nor independent-verifier assignment. The Supervisor must
provide the supported separate verifier Task/assignment with UI skill metadata
and mirror, or return the exact admission blocker. Do not duplicate the repair
reservation, remove its marker, or substitute implementation self-review for
that Task. This limitation does not block Task 014's admitted implementation.

Preserve PR #366, target `epic/epic_067`, all 13 original receipts, 57 evidence
hashes, signed acceptance and the human review gate. Candidate-specific
affected-path checks, publication safeguards, architecture reconciliation,
independent UI verification and exact-head `Recovery contract` remain required.
Issues #360–#362 await verified integration. No product, branch/ref, runtime,
review publication or lifecycle changes were made by this turn.

This owned work-record update changes no requirement, interface, execution or
persistence behavior at any C4 level. The existing design/model impact inventory
and Task 014's source-linked reconciliation duties remain applicable; no model
edit or render is warranted for this handoff. Verification was child inspection,
Task metadata/contract and reservation-source review, exact Git blob/full-line
retention checks and `git diff --check`. No product test result is claimed.

## Refreshed conflict repair admitted and owner awakened

The operator's attached instruction is implemented through the existing guarded
disposition and `recover_feature` boundaries. Generation 1,
`feature_repair:feat_067_004:ebed7d914a80e29b7d11cd77`, is now
`superseded_unexecuted`. The disposition rechecked its exact content and absence
of authority, introduction, Task reservation and execution; evidence digest
`389e70b026dd82fcd65f8a0779cfdc53e2972dbc35a8541d3785785167a2d5bb`
preserves the original failed request rather than rewriting it.

Fresh forge and `ls-remote` observations confirmed the original open, unmerged,
conflicting [PR #366](https://github.com/vincentc-b/CascadeCode/pull/366):

| Pin | Exact revision |
|---|---|
| Remote source `feat/feat_067_004` | `7131f611403f8ef3b1e139aa18f82932308102dc` |
| Remote target `epic/epic_067` | `afb244a19a4a019bcc6f3f353d58898571ba2a1c` |
| Clean local Feature source | `1acaf5514d8ce632a040e781382bc8cc35a55d9a` |
| Clean local Epic target | `7678ddfab29735cdb72b9ac566914770d04dcc61` |

Both remote revisions are ancestors of their respective clean local pins.
Request `epic067-pr366-merge-conflict-local-pins-f67a3bafc3cc20d35a7d`
uses exact reason `merge_conflict` and supplies both local pins in
`evidence.review_health.observation`. No coordination edit or commit occurred
between this observation and actual admission.

Durable readback confirms action
**`feature_repair:feat_067_004:3a4a93c06672bd6c9ae43521`**, generation **2**,
phase **`parent_enabled`**, blocker **null**, next action **`mint_reserved_task`**.
Its authority event is
`feature_repair:feat_067_004:3a4a93c06672bd6c9ae43521:g2`; introduction commit
`88e39b2b4bc6f65d0b2673f54fce4d21d9395455` reopens the Feature through the
supported lifecycle. The authorization event ends at queue byte **120552**.
The Feature checkpoint at `2026-12-23T03:43:58.330922+00:00`, and the subsequent
checkpoint at `03:45:27.845463+00:00`, record cursor **120552**, with
`branch:to:feature_lead`. This proves admission and owner input delivery, beyond
mere request acknowledgment. At that readback no Task was yet reserved.
The `recover_feature` call had not returned its final scheduling receipt because
its owner continuation remained in progress; its durable admission and consumed
event are independently established. Do not resubmit it or wait in the parent
turn for child implementation.

Feature 004 owns the bounded conflict repair and separate independent candidate
verification under this admitted generation. Preserve the existing 13 Task
receipts, signed acceptance and immutable evidence, Task006/007 keyboard and
loading/retry/status behavior, target-side changes, both native Code includes,
and complete Epic planning/recovery records. Reconcile affected designs, model,
templates and tests against the resolved diff; run focused affected-path checks,
publication safeguards and independent UI verification on the actual candidate.
Observe its exact-head `Recovery contract` result and retain the original PR,
intended Epic target and human review gate. Admission is not repair delivery,
CI success or integration. Issues #360–#362 remain open pending verified delivery;
the separately owned offline promotion defect is unchanged.

This closeout updates only the owned recovery record. No requirements,
implementation, interfaces or architecture levels change, so the existing
DESIGN/C4 impact inventory and candidate reconciliation obligations remain with
their owners; no diagram edit or product-test rerun is warranted for this
receipt. Verification covers guarded disposition, live forge/ref observations,
clean-checkout ancestry, durable action/authority and read-only checkpoint
delivery evidence, plus `git diff --check`.

## Guarded conflict repair admission receipt

The latest Feature handoff is acknowledged. Independent forge readback still
finds PR #366 open and conflicting at source
`7131f611403f8ef3b1e139aa18f82932308102dc`, remote target
`afb244a19a4a019bcc6f3f353d58898571ba2a1c`, intended branch
`epic/epic_067`; the check rollup is absent. Supported child inspection reports
Feature 004 completed with no incidents. Read-only `feature_repair_actions`
returned no existing repair action before this request: the earlier enqueued
handoffs were not an implementation admission receipt.

Epic Manager submitted the bounded open-review repair through `recover_feature`,
using request `epic067-pr366-conflict-7131f6114-afb244a19`. Cascade acknowledged
action **`feature_repair:feat_067_004:ebed7d914a80e29b7d11cd77`**, generation
**1**, phase **waiting**, blocker **`stale_target_head`**, next prerequisite
**`refresh_review_observation`**. Admission, execution, wakeup and verification
are all false. Feature status remains completed. This is a concrete repair
request receipt, not a delivered repair or permission to change refs manually.

At request time the clean local Epic head was `55844b42b`, distinct from the
remote target above. Source inspection of `cascade/feature/repair.py` confirms
the admission gate compares the current owning target checkout against the
request's recorded local target (falling back to the observed target). The
Supervisor must refresh both remote review heads and local owner revisions,
then reconcile this waiting action through the supported workflow. This
coordination commit also advances the local target; do not reuse an old local
observation or create competing repair writers. Report the admitted action and
exact candidate or the next precise refusal.

Feature 004 owns scoped War Room conflict resolution and independent candidate
verification; Epic owns the semantics of the two conflicting Epic artifacts.
Preserve their complete planning inventory and recovery/ownership records.
Retain Task006/007 keyboard behavior, loading/retry/status behavior, full
identifiers and actions, existing acceptance receipts and immutable evidence,
target-side changes, and both native Code includes. Reconcile shared designs,
model/contract, templates and tests against the actual resolution. Run focused
affected-path checks, independent UI checks and publication safeguards; require
the exact repaired-head `Recovery contract` result before claiming readiness.
Keep the same PR and intended Epic target. PR #357's accepted-generation
finalization remains with Feature 003/Supervisor; never resurrect its branch or
invent its closure receipt. Issues #360–#362 await verified integration.

This turn changes only the owned handoff, with no spec, source, design or model
changes. The existing architecture review remains applicable; candidate-level
reconciliation/navigation evidence stays with its assigned owners. Verification
was read-only forge/registry/child inspection, admission-gate source trace and
`git diff --check`; no product tests were rerun for this coordination-only edit.

## Manager readback of published review and current delivery blockers

Feature 004's ordinary completion is recorded at `1acaf5514d8ce632a040e781382bc8cc35a55d9a`.
Independent Git inspection shows its only change from synchronized `a3f27ae6d`
is the Feature record's move to completed and status update. This local lifecycle
commit is distinct from the managed publication source; do not manually push it
or reinterpret that distinction as changed product acceptance.

Independent GitHub API and canonical registry reads confirm generation-0
[PR #366](https://github.com/vincentc-b/CascadeCode/pull/366) is open, not draft,
unmerged, and targets **`epic/epic_067`**. Published source
`7131f611403f8ef3b1e139aa18f82932308102dc` and synchronized `a3f27ae6d`
share exact tree `b9bc00bb0ae382ef41c409ebb78d2b2bb8ddadf6`; its last 13
commits each carry one distinct Task identity, covering all 13 Tasks. The
deleted `feat/feat_067_003` remote remains absent. Existing 57 evidence hashes,
293 scoped passes and original 27 cases retain their recorded revision and
Feature-owner verification attribution; no new test execution is claimed.

The new actionable review blocker is **merge conflict**, not unpublished
review or stale-parent recovery. At registry observation
`2026-12-23T03:33:36.634908+00:00`, review evidence revision 1 reports
`review_health=conflict_or_moving_target`, reason `merge_conflict`, against
target `afb244a19a4a019bcc6f3f353d58898571ba2a1c`. Independent forge read
agrees: `mergeable=false`, `mergeable_state=dirty` at that source/target pair.
The project requires `Recovery contract`; the exact-head check-runs API returns
no checks and the registry has no result. Neither CI success nor merge readiness
is established. Feature 004/Supervisor owns the ordinary guarded review repair,
source reconciliation and required check observation. Preserve receipts,
accepted evidence and both C4 nodes; run focused affected-path and publication
safeguard checks after any conflict resolution. Report the managed repair
receipt and exact updated source/target, or the actual refusal. Do not open a
duplicate review or push local lifecycle history manually.

PR #357 remains genuinely merged at `85dbb1ace` into this Epic, while its
canonical generation-0 record still has `closed=false`,
`accepted_merge_sha=null`, `reconciliation_status=pending`. Supervisor/Feature
003 retains accepted-generation finalization or exact postcheck/refusal reporting.
The Feature's historical replay report `reconciliation_receipt_missing` is
retained as a reported gap, not a fabricated receipt. Publication has already
occurred; activation order and loaded-runtime identity/health remain unproven
by these reads and require operator/runtime-owner evidence. Native checkpoint
Code navigation proof remains outstanding with its existing owner.

This follow-up changes only the coordination record. Root and Feature DESIGN
and model reconciliation remain covered by the reviews below; no source,
interface, state model or C4 level changes here warrant another diagram edit
or repeated tests. Epic offline promotion ownership under `dec_013`/`dec_014`
is unchanged. Issues #360–#362 and Epic acceptance await authoritative intended
target integration. No runtime activation, review mutation, branch repair,
issue closure or spec change was performed in this turn.

## Managed Feature review published to the Epic

GitHub and the generation-0 review registry identify [PR #366](https://github.com/vincentc-b/CascadeCode/pull/366) as open for review against `epic/epic_067`. The forge head `7131f611403f8ef3b1e139aa18f82932308102dc` has the exact synchronized candidate tree `b9bc00bb0ae382ef41c409ebb78d2b2bb8ddadf6`. Its last 13 commits carry 13 distinct Task identities. The deleted Feature 003 remote branch remains absent.

At publication readback PR #357 still has generation 0, `closed=false`, `accepted_merge_sha=null` and pending reconciliation. Supervisor/Feature 003 retains that handoff. This readback establishes the actual publication target and tree. Live activation order and loaded-runtime health require separate operator evidence. Issues #360–#362 await verified target integration.

## Manager verification of the remaining finalization prerequisite

The Feature continuation is acknowledged without reopening implementation.
Fresh `supervise_child(action="inspect", child_id="feat_067_003")` returns
`status=completed`, `incidents=[]`. The separate canonical review record still
has generation 0, evidence revision 9, `closed=false`,
`accepted_merge_sha=null`, `reconciliation_status=pending`; its post-merge CI
is green. Accepted source `b1217487de6909e994f893ef45d4f1be3a2dfcd5` is the
second parent of merge `85dbb1ace5a3a89af4d8a64b3c37fab7737759e3`, reachable
from both this Epic and the actual remote Epic tip
`7c3023a4d948ac8e9ef29663b61e15b9f5e4b702`. No matching child incident is
available for guarded recovery. Supervisor/Feature 003 owns ordinary accepted
generation finalization or the exact failed postcheck; lifecycle completion is
already established and must not be replaced with an invented review receipt.

Remote readback confirms `feat/feat_067_003` remains absent and Feature 004's
checkpoint remains `14318458212eb265f3a2997b27320a142115a2cc`. Feature 004's
stored selection is `epic/epic_067`, predecessor null, with no review registry
identity. Its clean local head and tree remain `a3f27ae6d` / `b9bc00bb0` with
the exact signed-head/reviewed-trunk parents documented below. These checks
establish the intended target; they grant no publication or activation authority.

The existing owner handoff requires the final predecessor receipt, both Feature
roles' reconciliation of the incoming reviewed changes, runtime-owner native
C4 navigation evidence and authorized activation with loaded identity/health/
admission proof before ordinary managed publication. All accepted evidence stays
bound to its original revision. No unchanged-incumbent publication retry,
runtime activation, implementation edit or issue closure was performed.

This receipt-only follow-up changes no requirements, source or architecture.
The owning design/model review and explicit navigation gap below remain current;
no new design proposal or test run is warranted. Verification used canonical
child inspection, review/dispatch readback, exact Git parents and ancestry,
remote refs, unchanged Epic plan and clean checkout.

## Manager reconciliation of the Feature continuation

Feature 004's handoff `feat067004-pr364-integrated-predecessor-closed-a3f27ae6`
confirms its canonical dependency projection now finds all three predecessors
completed. Independent Epic inspection agrees: all three records exist in
`docs/features/3_completed/`. This satisfies the lifecycle dependency, but does
not establish PR #357's separate review-reconciliation receipt.

Fresh read-only registry inspection still finds generation 0 for PR #357 with
`closed=false`, `accepted_merge_sha=null`, `reconciliation_status=pending`,
evidence revision 9 and last observation `2026-12-23T02:56:10.979220+00:00`.
Its accepted merge identity remains `85dbb1ace5a3a89af4d8a64b3c37fab7737759e3`,
source `b1217487de6909e994f893ef45d4f1be3a2dfcd5`, target `epic/epic_067`.
Git independently confirms that source is the merge's second parent and the
merge is an ancestor of this Epic. The supported historical-evidence read also
returns the actual linked PR #357. No closed record was invented or rewritten.
Supervisor/Feature 003 must finish the accepted-generation reconciliation or
report the exact postcheck/closeout refusal; canonical dependency completion
alone must not be reported as that receipt.

Feature 004's stored dispatch selection independently reads
`base_branch=epic/epic_067`, `predecessor_id=null`; `reviews.json` has no Feature
004 identity. `review_target_branch` returns that stored Epic target without a
predecessor refresh. Recheck immediately before authorized activation and
managed publication. Do not recreate `feat/feat_067_003`.

Read-only Feature checkout inspection is clean at
`a3f27ae6d22c5f6edadbdb88717dce26559c66a8`, tree
`b9bc00bb0ae382ef41c409ebb78d2b2bb8ddadf6`, with exact parents signed
`89533962c5bd2136ca8706512eac30ef3ca14964` and reviewed trunk merge
`893cf99aa29a9be6878c9a6488bccba3f7095520`. The seven-path diff matches the
incoming publication repair, tests, owning Feature design, three C4 files and
Epic 070 record. Feature owners report all 57 evidence hashes unchanged and
combined C4 validation 592/811/25; those results are attributed to their
inspection, not a new Epic test run. Preserve all 13 receipts, both sign-offs,
293 accepted checks and the original 27-case result at their verified revision.
The incoming merge does not retrospectively make those tests runs on the new
tree. Final source/acceptance reconciliation remains with both Feature roles.

This handoff changes no requirements or architecture. Existing root and Feature
design/model reviews above cover the incoming runtime change; no additional
DESIGN/model edits are needed for this receipt-only clarification. Native
navigation/pinned-source/Level-up/restoration proof for the new checkpoint node
remains with the runtime owner/independent Architect. Authorized deployment
actor must supply supported activation and loaded-runtime identity, health and
admission proof. No activation or publication is performed here. Issue links
#360–#362 remain open until verified intended-target integration; the offline
promotion defect retains separate Epic ownership under `dec_013`/`dec_014`.

Verification in this turn: exact merge parents/tree, seven-path scoped diff,
canonical review and dispatch readback, historical-evidence tool read, clean
Feature checkout and Epic `git diff --check`. No implementation or test bytes
changed, so the already-recorded 180-test synchronization check was not repeated.

## Architect readback of the unpublished review target

The canonical dispatch file now records `features.feat_067_004.base_branch`
as `epic/epic_067` and `predecessor_id` as null. For this stored selection,
`cascade/stacked_dispatch.py::review_target_branch` returns the Epic branch.
The review registry still has no Feature 004 entry. Feature 004 source
`a3f27ae6d` contains signed `89533962c` and reviewed trunk `893cf99aa` as
its two parents. The Epic sync at `2dda106ed` includes that same trunk and
both Code view nodes.

PR #357's source `b1217487d` is the second parent of `85dbb1ace`, which is
in the Epic branch. The canonical review registry still records generation 0
as pending with `closed=false` and a null accepted merge SHA. The dispatch
readback establishes the intended target selection only. The Supervisor owns
finalization against that exact merge under the existing Feature 003 handoff.
Feature 004's owners retain source and evidence reconciliation for its synced
head. Verify the canonical receipt and recheck the selection before authorized
runtime activation and managed publication.

## Acknowledged Epic branch update and publication target barrier

The operator explicitly authorized synchronization with reviewed trunk merge
`893cf99aa29a9be6878c9a6488bccba3f7095520`. The Epic Manager completed that
merge in this owned checkout as `2dda106ed`. The only conflict was the
`cascade-feature-code` include list in `views.dsl`: retain both
`code_feature_checkpoint_proof` and `code_feature_validate_skills`, alongside
the existing publication node. All other changes are the actual incoming
reviewed source, tests, owning design, model/contract and Epic 070 plan record.
No delegated implementation was independently rewritten.

The original durable action `epic_067:integration_branch_update` first refused
`busy` on attempt 1 during this live Epic turn. After the owned merge and clean
checkout, `retry_integration_branch_update` acknowledged the integrated base
and returned **completed**, attempt 2, no failure classification. This is a
completed branch-update receipt, not a runtime activation or publication.

### Architecture and preservation checks

The combined Epic source contract validates **574 elements, 787 relationships
and 25 views**. Comparison with pre-sync Epic head `4a1e18b9a` proves that no
existing element, relationship or view identity was removed; exactly the
checkpoint-proof element and its caller relationship were added. The operator's
592/811/25 result belongs to Feature 004's larger, still-unmerged model at
`a3f27ae6d`, not this Epic source. The Epic plan is byte-identical to its pre-sync
revision. Existing Epic model and plan records are preserved.

Post-conflict verification on merged `2dda106ed`:
`/opt/conda/bin/python3.12 -m pytest -q tests/feature/test_publication.py tests/test_review_publication_safeguards.py tests/workspace/test_c4_source.py`
completed with **180 passed in 132.76 seconds**. This covers the integrated
publication behavior, adjacent review safeguards and combined model source
contract. `git diff --check` passed and `git rev-list --count HEAD..main` returned
0. These local checks are not a new forge CI or deployment receipt.

Reviewed root `DESIGN.md`, the incoming `cascade/feature/DESIGN.md` addition,
Feature publication implementation and the model/contract/view diff. The
Feature design describes actual checkpoint proof, completed merge-action
persistence, exact recovery lease and retry/refusal behavior without delivery
attribution. The new Function source anchor resolves to
`cascade/feature/publication.py::_is_ordinary_checkpoint` and is reachable in the
native `cascade-feature-code` view with the existing skill-validation node.
Landscape/context, containers and component ownership retain the already
reviewed actors, processes, stores and authority boundaries; this synchronization
does not introduce another architectural change. Root and other owning designs
need no additional edits because the incoming Feature design owns this local
rule. Native rendered navigation, pinned source opening, Level up and restored
deep links remain the explicit runtime-owner/Feature Architect evidence gap;
source validation alone does not close it.

### Accepted predecessor evidence and required ordering

Read-only canonical inspection still finds PR #357 generation 0 with
`closed=false`, `accepted_merge_sha=null` and `reconciliation_status=pending`.
Its actual accepted identity remains source
`b1217487de6909e994f893ef45d4f1be3a2dfcd5`, merge
`85dbb1ace5a3a89af4d8a64b3c37fab7737759e3`, target `epic/epic_067`, green
post-merge CI and external-source observation digest
`05e00a55c499cfdd5bc545b539bf884e93d4413cd676d7b137f6323820676991`.
Git verifies the accepted source as the merge's second parent and the merge as
an ancestor of the updated Epic. Feature 003 is canonically completed; its
Supervisor inspection reports no incident. Neither fact substitutes for the
missing review reconciliation receipt.

Feature 004 has no managed review identity and its stored dispatch selection
still names `feat/feat_067_003` / predecessor `feat_067_003`. The intended target
is **`epic/epic_067`**. Normal Supervisor
`reconcile_feature_review_completions` must finalize the actual accepted PR #357
generation, including the external-source repair postcheck and target closeout.
Then the ordinary unpublished `review_target_branch` refresh must be read back
as `base_branch=epic/epic_067`, `predecessor_id=None`. This verified target
selection is required **before reviewed-runtime activation and publication**,
as requested by the operator. A real postcheck or closeout refusal must be
reported verbatim with its evidence; do not synthesize closure or recreate the
deleted predecessor branch.

Both scoped handoffs were confirmed enqueued:

- Feature 003: `epic_067:epic067-pr357-canonical-finalization-after-trunk-sync-20261223`.
- Feature 004: `epic_067:epic067-f004-target-barrier-and-reviewed-sync-20261223`.

Feature 004's owners also retain reconciliation of its operator-authorized
incoming trunk merge at `a3f27ae6d` against signed `89533962c` before review.
Preserve all 13 exact Task receipts, both sign-offs, 57 evidence hashes, 293
accepted checks and the original 27-case green result. The earlier disposable
normalization rehearsal proves its signed tree; it is not proof for a changed
publication source. Other active teams own synchronization of their checkouts;
the operator reports main and Epic 065 synchronized and Feature 004 merged with
the exact reviewed trunk. This Epic turn did not mutate another team's checkout.

Supported activation still requires authentic deployment authority, exact
reviewed candidate/environment binding and loaded-runtime identity, health and
admission proof. No activation, Feature publication, lifecycle closure, remote
branch recreation or issue closure was performed. Issues #360–#362 await
authoritative intended-target delivery. The offline promotion defect remains
separately Epic-owned under `dec_013`/`dec_014`.

## Exact runtime candidate review and intended publication target

Epic Manager independently reviewed [runtime PR #364](https://github.com/vincentc-b/CascadeCode/pull/364)
at exact head `74ce3b0c0d32587bf3c28cc61534cce5e514df18` against `dec_015`.
The operator supplied this isolated candidate for read-only review; this is
concrete runtime delivery evidence beyond the earlier Epic 065 ownership relay.
GitHub now confirms it merged into `main` at
`893cf99aa29a9be6878c9a6488bccba3f7095520` on 2026-12-23 at 03:10:04 UTC.
The exact-head Recovery contract check completed successfully. Neither merge
nor this review establishes authorized activation or the live loaded revision.

### Functional review disposition

No material source-level concern was found in the scoped change. The new
`_is_ordinary_checkpoint` requires each tagged commit to have exactly one owned
Task identity, ancestry into its exact validated deliverable, and a completed
queued Task merge action with a successful attempt naming the correct Task
branch and owning Feature target. The validated base and source must be
ancestors of the receipted merge, and that merge must be reachable from the
checkpoint. Tagged mixed history with an existing managed review is refused.
The caller still requires the registered base and remote-checkpoint ancestry,
then retains the exact remote SHA as recovery ref and push lease. Existing
complete-publication validation, immutable receipt resolution, normalized retry,
divergence refusal and final-tree construction remain in place. An untagged
checkpoint retains the incumbent handling; this review does not claim a new
classification guarantee for that unchanged case.

Independent checks load the exact candidate from a disposable archive, without
editing the repair branch, Feature checkout, refs, registry or live runtime:

- On actual Feature 004 history, the read-only checkpoint proof returns true
  for remote `14318458212eb265f3a2997b27320a142115a2cc`, registered base
  `8eadbeef38b260022a563020de995a6a879fc718` and all 13 completed Task IDs.
  Exact deliverable resolution succeeds for all 13, including Task 013
  `1e5312c03b9a4020bcc8a446851fb20c523d5e01`.
- Signed Feature head remains
  `89533962c5bd2136ca8706512eac30ef3ca14964`, with tree
  `4e77f9b4c96da9f1e290feed081da46dfa6c264f`. No normalization or publication
  was run against the live Feature. The operator's disposable full 13-Task
  normalization/tree/lease/retry rehearsal remains separately attributed.
- `tests/feature/test_publication.py` and
  `tests/test_review_publication_safeguards.py`: **48 passed in 102.43 seconds**
  on the exact final candidate, including its final negative additions.
- `tests/workspace/test_c4_source.py`: **98 passed in 16.44 seconds**.
  Local workspace source-contract validation: **552 elements, 755 relationships,
  25 views**. Exact candidate `git diff --check` passed.

The new regressions exercise repeated ordinary Task trailers with real queued
merge receipts, identical normalized tree and exact lease, retry, moved remote,
unreceipted additional tag and existing-review refusal. The retained malformed
partial-publication negative still exercises the fail-closed boundary. These
checks establish the bounded repair, not general permission to rewrite history.

### Architecture review and remaining evidence boundary

Reviewed the exact `cascade/feature/DESIGN.md`, publication implementation,
model, views and source contract, together with the owning Feature publication,
Boss completion/review and stacked-dispatch interfaces. Landscape/context and
containers are unchanged because the repair adds no actor, external service,
process, data store or authority. Component ownership remains Feature Team;
publication reads existing review and Task-action persistence. The existing
`cascade-feature-code` view includes the new source-linked Function node and
its relationship from `prepare_feature_publication`, with matching semantic IDs
and owning component. The owning design describes classification, refusal,
recovery-ref persistence and restart reuse without delivery attribution.
Normal classification and partial refusal were traced against code; recorded
lease reuse and moved-remote refusal cover the recovery branch in tests.

This turn did not render C4 or replay native browser navigation to the new node,
Level up, deep-link restoration and pinned source opening. Source-contract
success is not that UI evidence. The runtime owner/independent Architect retains
that explicit verification gap before claiming full architecture reconciliation;
this Epic review accepts the bounded functional repair and does not assert full
architecture or live-runtime release completion. No owning Epic design/model
edit is warranted by this review-only handoff.

### Intended Epic target and canonical predecessor reconciliation

The intended original Feature 004 managed-review target is **`epic/epic_067`**.
Independent forge inspection confirms [PR #357](https://github.com/vincentc-b/CascadeCode/pull/357)
merged into that branch at
`85dbb1ace5a3a89af4d8a64b3c37fab7737759e3`, accepting source
`b1217487de6909e994f893ef45d4f1be3a2dfcd5` as its second parent.
The merge is an ancestor of this owned Epic head. Live `ls-remote` confirms
Epic target tip `7c3023a4d948ac8e9ef29663b61e15b9f5e4b702`, no remote
`feat/feat_067_003`, and unchanged Feature 004 checkpoint `143184582...`.

Canonical review evidence for Feature 003 already records that exact accepted
merge/source/target tuple, generation 0, external-source observation digest
`05e00a55c499cfdd5bc545b539bf884e93d4413cd676d7b137f6323820676991`,
and green post-merge CI against the observed Epic head. However, it still has
`closed=false`, `accepted_merge_sha=null` and `reconciliation_status=pending`.
The historical-evidence adapter reports `reconciliation_receipt_missing`;
supervised child inspection reports Feature 003 completed without an incident.
These facts establish accepted merge evidence, not completed reconciliation.

The unpublished Feature 004 dispatch selection still names Feature 003 as
predecessor and `feat/feat_067_003` as base. Source inspection establishes the
normal route: Supervisor `reconcile_feature_review_completions` must reconcile
the current accepted generation through `_finalize_merged_review_record`, its
external-source repair postcheck and actual target closeout. Once that succeeds,
`review_target_branch` can refresh the unlinked Feature choice to the Epic.
Its current `_predecessor_review_merged` predicate requires canonical closure;
forge merge alone does not presently refresh this selection. Route the exact
accepted tuple to Feature 003 and Supervisor, and the pending target prerequisite
to Feature 004. Report any real postcheck/closeout refusal rather than inventing
a closed record, editing dispatch JSON, recreating the deleted predecessor or
manually pushing either branch. The registered publication base and remote
lease above are separate from this intended target and remain unchanged.

### Epic Architect exact-head review and Feature source drift

I accept the bounded checkpoint classification in PR #364 at `74ce3b0c0`.
The merge into main at `893cf99aa` has the identical Git tree. I traced the
ancestor admission, completed merge-action proof, exact recovery-ref retry and
lease through the publication code and checked the new function and caller edge
in the Feature Code view. The Manager's test results and the native navigation
evidence gap above retain their stated scope.

A fresh read of the local Feature ref found a separate publication prerequisite.
`feat/feat_067_004` now resolves to `a3f27ae6d22c5f6edadbdb88717dce26559c66a8`,
tree `b9bc00bb0ae382ef41c409ebb78d2b2bb8ddadf6`. Its diff from signed
`89533962c` includes publication code, tests, design, C4 and an Epic record.
The signed commit and its evidence remain in history. The disposable rehearsal
established tree equality for the signed commit only. Feature 004's owners must
reconcile the actual proposed source and acceptance evidence before publication.
The remote Feature lease still reads `143184582`. PR #357's accepted source is
the second parent of `85dbb1ace`, which is reachable from this Epic checkout.
The intended target and canonical reconciliation route above still apply.

### Release and publication handoff

The operator/runtime owner must establish authorized supported activation of
the reviewed exact candidate (or a reviewed merge revision containing it),
environment/configuration binding and loaded-runtime identity, health and
admission. The outstanding architecture-navigation evidence must be explicitly
reconciled. Ordinary Feature publication remains paused until that prerequisite
and canonical predecessor reconciliation are satisfied. No unchanged-incumbent
publication retry, runtime activation, Feature implementation or issue closure
was performed here. Preserve all 13 receipts, both sign-offs, 57 evidence hashes,
293 accepted checks and original 27-case green evidence. Issues #360–#362 await
authoritative intended-target integration; the offline promotion defect remains
separately owned under `dec_013`/`dec_014`.

## Feature review publication exception — accountable runtime repair

Epic decision `dec_015` records the human's 01:32 UTC runtime repair instruction.
This supersedes stale-parent-only diagnosis as the actionable publication
blocker; it does not invalidate Feature acceptance or historical evidence.
Epic Manager retains coordination. The operator's 03:00 UTC relay identifies
Epic 065 Manager and Architect, under existing `feat_065_002`, as the
acknowledged runtime implementation/review owner. Delivery and authorized
activation remain prerequisites; the relay is not a runtime PR or deployment
receipt.

### Acknowledged runtime owner and approval dependency

The human operator's 03:00 UTC monitor relay on 2026-12-23 reports Epic 065
Manager and Architect accepted the mixed-checkpoint reproduction at 02:37 UTC,
recorded in commits `b6aaefd54` and `842dd1c88` and their owned artifact
`docs/epics/2_active/_planning/epic_065_mixed_checkpoint_handoff.md`.
This is the requested operator relay after direct Epic-to-Epic messages were
refused. These are operator-attested acknowledgments, not independently read
Epic 065 records in this scoped checkout. They establish the implementation
and review ownership requested by `dec_015`, superseding the earlier unassigned
routing state below. No plan amendment or additional Feature 004 implementation
is requested.

The ordinary delivery lane has these exact prerequisites, in order:

1. Human approval of canonical Epic 065 plan
   `0fefa7d1f2569ca143cfbc0248f9f7e87603cd70`.
2. Delivery of `feat_065_001`.
3. `feat_065_002` planning approval and normal Task admission for the existing
   runtime-owner scope.
4. A reviewed green runtime candidate satisfying the provenance, final-tree,
   remote-lease, partial-publication refusal and retry contract below, including
   independent architecture reconciliation.
5. Authorized supported activation and proof that the live Supervisor loaded
   the exact reviewed revision and is healthy with admission established.
6. Ordinary Supervisor completion of the original Feature 004 managed review,
   followed by authoritative intended-target integration before issue closure.

No runtime PR identity, completed candidate, activation receipt or loaded-fix
proof exists in this relay. The deployment actor/authority must be established
through that lane before activation; Epic 065 ownership does not itself confer
deployment authority. Bootstrap revision 6 `ready`, current dependency evidence
and the satisfied Epic 067 dependency projection are separate from the pending
Epic 065 approval/runtime prerequisite. They do not authorize publication retry
on the unchanged incumbent.

Preserve signed Feature 004 head
`89533962c5bd2136ca8706512eac30ef3ca14964`, all 13 exact child receipts, both
final sign-offs, 57 evidence hashes, 293 passing checks and the original 27-case
green result. The operator reports PRs #352/#354/#357 merged green into
`epic/epic_067` and still no Feature 004 PR. That forge state is relay evidence,
not a new forge check in this turn. Issues #360–#362 remain open pending verified
delivery; the separate offline promotion defect stays under `dec_013`/`dec_014`.
Await the genuine approval and runtime prerequisites without another unchanged
publication retry, duplicate assignment request or Feature implementation.

This update changes only the owned recovery handoff. Reviewed the existing
runtime-owner architecture impact inventory: no source, interface, state,
execution/restart behavior, design requirement or diagram changes follow from
an ownership relay, so DESIGN/C4 remain unchanged. Implementation-level design,
native Code and failure/retry verification remain assigned to the runtime
owner's ordinary planning/review lane. Validation: canonical Epic read, review
of the operator relay and existing recovery contract, scoped diff review and
`git diff --check`; no implementation, render or activation check is claimed.

### Confirmed failure and bounded ownership

The operator reports supervisor PID 93868 ordinary completion exceptions at
01:29:15 and 01:31:52 UTC on 2026-12-23:
`reconcile_completion -> try_complete_feature -> ensure_feature_review ->
prepare_feature_publication -> validate_feature_publication ->
normalized_task_commit_id`. A read-only call to the validator on the exact
remote/base below independently reproduces:
`GitError: feature publication commit 68d985e79aa7 needs exactly one Cascade-Task trailer`.
This is the real completion failure, not a refusal from a recovery adapter.

| Evidence | Confirmed value |
|---|---|
| Local tracking ref | `origin/feat/feat_067_004` = `14318458212eb265f3a2997b27320a142115a2cc`; actual forge equality is operator-reported |
| Signed Feature tip | `89533962c`; remote checkpoint is its ancestor; current Feature ref matches it |
| Registered base | `8eadbeef38b260022a563020de995a6a879fc718` (operator registry observation; used for independent validation) |
| Failing historical commit | `68d985e79aa7279cd4a89d6b59a27afb05f2253d`; only this Epic recovery artifact changes, with no Task trailer |
| Repeated ordinary Task provenance | `b83cda90b` and `b50f4b0c5` each carry `Cascade-Task: task_067_004_002` |

Owned and incumbent trunk source inspection confirms
[prepare_feature_publication](../../cascade/feature/publication.py) re-raises
the validation exception whenever `_range_task_trailers` finds any trailer,
before checking ancestry or the saved recovery ref. The latter retry path
therefore cannot recover this mixed checkpoint range either. No existing
guarded recovery was established that proves this range is an unpublished
checkpoint while preserving partial-publication rejection. Do not delete the
guard, manipulate refs, amend historical commits or fabricate a recovery ref.

All 13 child receipts, signed acceptance, the 293-check independent report and
original 27-case green result remain accepted. Feature 004 must not implement
this runtime repair in its completed Task scope. Issues #360–#362 remain open
until authoritative target delivery. The distinct offline promotion defect
retains Epic ownership under `dec_013`/`dec_014`.

### Runtime owner implementation and review contract

1. Produce the smallest reviewed runtime PR against incumbent source. Positively
   distinguish ordinary ancestor checkpoint history using authoritative Task
   receipt/provenance and publication/review-generation evidence. Ancestry,
   absence of a local registry entry, repeated trailers or a commit title alone
   must not authorize rewriting partial or previously published history.
   Missing, contradictory or unavailable required evidence fails closed.
2. Preserve exact Task deliverable resolution, unique normalized Task commits,
   final tree, signed/evidence bytes, immutable original history and registered
   base. Preserve remote-tip lease, divergence refusal and retry identity.
   Do not edit historical receipts to fit publication or bypass validation.
3. Add focused regression for mixed ordinary checkpoint/lifecycle history with
   repeated Task trailers and exact receipts; assert final tree, Task set and
   exact remote lease. Preserve the existing malformed-partial negative and add
   genuinely partial/published-generation rejection, ambiguous provenance,
   divergence, remote movement/lease rejection and interrupted normalization
   retry coverage. Exercise the ordinary completion-to-managed-review route.
   Run `tests/feature/test_publication.py` and applicable
   `tests/test_review_publication_safeguards.py` checks on the reviewed candidate;
   fix attributable failures through review without weakening assertions.
4. Independent reviewer reconciles the actual diff, refusal contracts and
   architecture before delivery. Preserve accepted snapshots and revision-pinned
   publication. Record exact candidate, tests, limits and recovery evidence.

### Architecture impact inventory for the runtime owner

This is a repair proposal handoff, not an approved implementation design.
Reviewed relevant source/test branches and Feature/Cascade/Boss design and
model/view anchors. This planning-only record changes no architecture. The
runtime owner and its architect must commit the actual design/model proposal
and obtain required role sign-offs/publication before implementation admission.

| Level / owner | Proposed impact and required verification |
|---|---|
| Landscape/context and containers | Existing actors, forge, runtime, Git and persistence boundaries suffice if the patch only classifies publication history. Confirm no additional authority/store/process is introduced. |
| Components: `cascade-supervisor-components`, `cascade-team-components` | Feature publication, review and Boss completion collaborate as today; trace actual classification inputs and authority boundaries against the final diff. |
| Native Code: `cascade-feature-code`, `cascade-teams-code`, `cascade-boss-code` | Reconcile `prepare_feature_publication`, `validate_feature_publication`, `_range_task_trailers`, `_task_deliverable_commit`, `ensure_feature_review` and `try_complete_feature`. Add native source-linked nodes for new significant helpers to their actual owning component, with matching contract and declaration kinds; current mint/retirement nodes do not alone explain publication classification. |
| Owning designs | Reconcile `cascade/feature/DESIGN.md`, `cascade/DESIGN.md#review-publication-safeguards`, and affected Boss completion interfaces. Explain exact classification evidence, failure gates, Git/recovery-ref persistence, leased push and restart behavior without delivery history. |
| Behavioral/navigation proof | Trace ordinary mixed checkpoint normalization and partial-history refusal, then crash/retry before leased push and moved-remote refusal. Validate model/source contract, supported rendering, context-to-Code navigation, pinned source opening, Level up and deep-link restoration; report actual limitations. |

### Routing receipt and deployment prerequisite

`message_team` request
`epic067-publication-mixed-checkpoint-runtime-owner-20261223` to `boss`
returned **`not found: boss`**. This is an undelivered request, not an accepted
assignment or reviewed PR. Operator/Supervisor must route this contract to the
authorized runtime implementation/review owner and bind a deployment actor.
No accessible Boss route or runtime implementation work item was supplied to
this Epic tool scope. No new Feature, human approval or dispatch is asserted.

Deployment requires the reviewed/accepted exact candidate, normal CI, clean
source or attested package, configuration/environment binding, bounded recipe
and separately supplied deployment authority under the
[README upgrade contract](../../README.md). Use supported
`cascade upgrade prepare` and authority-backed `cascade upgrade activate`;
loaded runtime identity and health/admission must establish the running fix.
The instruction to coordinate repair is not a deployment receipt or authority
file. No installation, activation or worker restart occurred in this turn.

After verified deployment, ordinary Supervisor completion must publish the
original Feature managed review using all 13 exact receipts and the conserved
tree. Record the review identity or actual new exception; verify intended-target
integration before original issue closure. Do not run more stale-parent-only
loops or invent an executable incident to substitute for ordinary completion.

Planning checks: exact read-only validator reproduction, Git ancestry/ref and
historical paths/trailers, incumbent source comparison, source/test/design/view
inspection and `git diff --check`. No candidate implementation tests, C4 render
or deployment proof are claimed. Product, tests, DESIGN and model are unchanged.

### Subsequent queue observations and confirmed routing limit

Feature reports `feat067004-fresh-publication-gates-89533962c` and
`feat067004-architect-queue-102645` describe passing closeout prerequisites and
queue/audit observations. They do not supersede the operator's live ordinary
completion exception or the independently reproduced validator failure above.
The latest Epic `supervise_child(inspect)` reports Feature 004 active without
an exposed incident; this does not establish successful publication.

Read-only inspection of `cascade/team_supervision.py::message_team` confirms
that recipients must be existing WorkDocs with a direct parent/child relation.
This Epic has no parent and cannot use that adapter to assign a Boss/runtime
owner. The earlier `not found: boss` receipt remains an undelivered route.
Implementation and independent review are still unassigned; Epic Manager
retains coordination. Supervisor/operator must bind those owners and the
deployment actor to the bounded contract above. This is an assignment and
deployment prerequisite, not a request to repeat the already-authorized repair
decision. No new dispatch or runtime activation is asserted.

The corrective Feature handoff
`epic_067:epic067-confirmed-publication-exception-controls-20261223` returned
`status=enqueued`. It directs the Feature to preserve accepted receipts and
sign-offs, avoid stale-parent-only retries, and await reviewed runtime delivery
and supported activation before ordinary completion retries. It does not
request another Feature repair or rewrite any historical evidence.

This follow-up changes only the owned recovery record. No design requirement,
source declaration, interface, persistence, execution or recovery behavior
changes, so the existing runtime-owner architecture inventory remains a
proposal with its verification still required. No DESIGN/C4 changes or repeated
implementation checks are warranted by the routing evidence. Validation is
canonical Epic/child inspection, source inspection of publication and messaging
boundaries, and `git diff --check`. Managed review identity and intended-target
integration remain unverified; issues #360–#362 remain open.

### Operator escalation: assignment prerequisite

This subsection retains the 02:02 UTC routing state. The acknowledged-owner
section above supersedes its unassigned implementation/review status.

Feature request `feat067004-operator0202-runtime-owner-binding` reports the
operator's Boss chat returned `403 not attached` and attachment returned `404`.
Those are operator-reported routing failures, not owner acknowledgments.
They supplement the confirmed Epic `not found: boss` receipt. Source inspection
again confirms that `message_team` accepts only direct parent/child WorkDocs;
the Epic tools expose no Boss attachment or runtime-owner assignment operation.
No supported existing recovery has been demonstrated for the mixed history.

| Responsibility | Accountable state at 02:02 UTC | Required concrete handoff |
|---|---|---|
| Coordination | Epic Manager, `dec_015` | Retain this contract and preserve Feature acceptance until runtime delivery. |
| Runtime implementation | Unassigned | Supervisor/operator binds an accessible runtime work item and acknowledged implementer; record its normal PR identity and exact candidate. |
| Independent review | Unassigned | Bind an acknowledged reviewer for the provenance/lease/partial-publication regressions and architecture reconciliation. |
| Deployment | Unassigned | Bind the authorized activation actor and exact environment/configuration, reviewed revision or attested package, bounded recipe and authentic deployment authority. |

This is a request for an executable assignment route, not renewed approval of
the repair. No runtime PR, reviewer acceptance, activation authority or loaded
fix is established. Bootstrap `ready` and satisfied Epic dependencies do not
satisfy any of these runtime deployment requirements. The first publication
retry requires the reviewed passing candidate and supported activation with
loaded identity, health and admission proof; it must then report the original
managed review identity or a new exact completion exception.

This update records the additional routing evidence only. Product, tests,
DESIGN, C4, Task receipts and final evidence are unchanged. The existing
full-level architecture inventory and runtime regression contract remain with
the future implementation/review owners; no implementation, render, deployment
or completed publication is claimed. Validation: canonical Epic read, routing
and publication source inspection, and `git diff --check`. No stale-parent
recovery, Feature repair, ref mutation or repeated completion retry was made.

## Follow-up — browser evidence running, independent proof pending

Owner report
`feat_067_003:feat_067_003:runner-merged-focused-check-40496478`
confirms Tasks 001/002 completed, Task 003 running on its original first
attempt without incident or recovery action, and Task 004 backlog behind
001/002/003. The owner reports six focused runner tests passing in 20.99
seconds with `python -m pytest -q tests/workspace/test_ui_audit.py`, plus
a clean `git diff --check 21f2aff4..HEAD` on the Feature checkout. These
are owner-reported checks, not independent acceptance by this Epic turn.

Fresh canonical Epic read, child listing and supervised Feature inspection
confirm Feature 3 active without incidents and Feature 4 still backlog.
Read-only Git checks independently confirm Feature head
`404964783dcebd7d040be4b769cb3895dfe61594` contains runner merge `23655f84`
and baseline merge `c0a42665`. No further startup recovery is indicated.

The Feature owner retains browser/critique/audit evidence in Task 003 and
independent actual-runner reproduction, missing/failed/bounded/interrupted
and fresh-rerun scenarios in Task 004. Task 004 also owns reconciliation of
the Workspace DESIGN, native `cascade-workspace-code` declarations and source
contract, plus navigation, Level up, deep links, pinned source and warm reuse.
Do not substitute the focused tests or proposal render for that proof. Feature 4
remains sequenced after usable completed verification; no scope or dependency
change is needed. Separate original PR repair evidence remains preserved;
this inspection does not establish re-admission or passing CI for those PRs.

This turn changes only this owned evidence record. Reviewed the existing
recovery handoff and root/Task design anchors for visual-context ownership
and scoped-playbook persistence. No requirements, runtime/data boundaries,
components, source symbols or behavior change here: DESIGN/C4 edits and
rendering would add no architecture information. Implemented runner/design
reconciliation remains pending with its named Task owner. Validation is
canonical parent inspection, Git ancestry/diff scope and `git diff --check`;
no repeated implementation tests, installation, lifecycle mutation, new repair
action, restart or approval request is needed. Return control for normal
supervised child execution and integration.

## Current outcome — baseline and runner integrated

Owner message
`feat_067_003:feat_067_003:baseline-integrated-c0a42665-runner-queued-617e03f2`
reports Task 002 completed on its original first attempt, merged through
`c0a42665cd72463db20ce55a6f5c81fd3d98f199`, and Task 001 validated delivery
`617e03f28e1043aa366a5e0d3fd5e15938e748f6` queued against `0ee4480f`.

Subsequent read-only Git inspection finds Feature branch head `40496478`.
`git merge-base --is-ancestor` succeeds for baseline delivery `5303afbf`,
baseline merge `c0a42665`, runner delivery `617e03f2` and runner implementation
`3a82ffad`. Runner integration is merge `23655f84`. This establishes both
histories are integrated; it does not establish independent acceptance or
completion of the remaining Tasks. Baseline merge changes only
`source-baseline/REPORT.md`, `native.json` and `replay.py`.

Fresh canonical Epic read, child listing and `supervise_child(inspect)` confirm
Feature 3 active without incidents, Features 1/2 completed and Feature 4
backlog. Feature 3 owns Task 003 browser/critique/audit evidence and Task 004
independent reproduction, failure/fresh-rerun proof, DESIGN/native Code/source
contract reconciliation and navigation verification. Normal supervision should
continue on the original Task identities and declared dependencies. No restart,
duplicate publication, recovery action or scope amendment is indicated.

Separate PR #352/#354 repair receipts and fixture handoff remain preserved;
this inspection does not establish that their admission or CI failures cleared.
The earlier Architect checkpoint report remains evidence of persisted skill
content; process-restart recovery and the original dispatch ID remain unverified
here. No new human approval prerequisite was observed.

This change records lifecycle evidence only. It changes no architecture
requirements, interfaces, source declarations, execution flow or persistence,
so no DESIGN/C4 edit or render is required. Implemented design/model review
remains the named independent proof Task's responsibility. Validation comprises
canonical parent inspection, Git ancestry and merge-path inspection, and
`git diff --check`. No implementation tests or browser checks were rerun, and
no board contract or lifecycle state was edited.

## Earlier outcome — first deliveries await supervisor integration

Feature 3's owner report
`feat_067_003:feat003-first-attempt-deliveries-awaiting-merge-21f2aff4`
records original Tasks 001/002 on attempt 1, `phase=awaiting_merge`,
`action=none`, and `delivery_wait=parent_turn_boundary`:

| Task | Owner-reported delivery | Integration status |
|---|---|---|
| 001 — runner | Branch tip `6531c9e2`, implementation `3a82ffad`; consumed contract `9cfe69f6`; no incident | Merge queued; not independently confirmed integrated |
| 002 — source baseline | Validated queued deliverable `5303afbfe6db1f2a653dd98ef0e0e26be1d0fa4d`, base `21f2aff4ae9f3cb019fc73c5b4d63c2262220655`; checkpoint present and clean Task checkout | `already_delivered` / `validated_delivery_already_queued`; not independently confirmed integrated |

The owner reports baseline evidence `e7b5a029`: 25 owned files and two vendor
files identified, seven individually sampled, two preexisting side-tab warnings,
native phase 2.95 seconds, and explicit unsupported/failed semantics and JS/DOM
coverage limits. These are reported findings, not independent acceptance proof.
The Feature owner has enqueued the scope/evidence handoff to Tasks 001/003/004.

Fresh Epic canonical spec, direct-child listing and supervised inspection confirm
Feature 3 active with no incidents, Features 1/2 completed and Feature 4 backlog.
This Epic inspection does not expose grandchildren's queued merge receipts.
The supervisor owns integration between parent turns; Feature 3 owns subsequent
browser/critique/audit work and independent verification in dependency order.
Feature 4 still requires completed usable verification. No recovery or restart
is indicated for these reported successful first attempts.

The earlier Epic Architect report separately records nine parent-linked Task 001
checkpoints, eight containing the assigned UI playbook text matching `a360d2ce`.
That inspection was not repeated here. Process-restart recovery remains untested;
the original dispatch ID remains unavailable in the supported owner inspection.
The separate PR #352/#354 repair actions and fixture handoff retain their earlier
evidence; this delivery report does not establish their resolution.

Only this owned work record changes. Its lifecycle evidence changes no system
context, container, component, native Code symbol, design requirement or execution
interface, so DESIGN/model edits and rendering are unnecessary. Implemented
runner/design/source-contract/navigation reconciliation remains Task 004's
acceptance work. Validation is canonical Epic/child inspection and
`git diff --check`; no implementation tests or browser checks were rerun.
No board contract, approval, dependency, repair action or Task identity changes.

## Earlier outcome — original Tasks running

Feature 3's owner report
`feat_067_003:feat_067_003:first-task-activation:21f2aff4` confirms canonical
activation of original `task_067_003_001` and `task_067_003_002`: both active,
`phase=running`, `attempt_count=1`, owner `1159595`, `incident=null`,
`action=none`. Both retain explicit `skills/ui-design/SKILL.md`, parent revision
`a360d2ce` and the existing ready architecture unit
`architecture-review-06982e339bf5a6f273bfd9955ea127715f268ca540b8cd9feeacbf4789a8694a`.
The owner reports a clean Feature activation head `21f2aff4`. Tasks 003/004
remain backlog behind their declared dependencies. This supersedes the earlier
backlog/startup status below; those sections preserve the recovery evidence.

Fresh Epic `list_children` and `supervise_child(inspect)` confirm Feature 3 is
active with no incidents, Features 1/2 completed and Feature 4 backlog. Direct
`read_doc` of Tasks 001/002 returned `content_access_denied`; this Epic does not
independently claim inspection of their bodies or internal runtime state.

The owned integration checkout now contains merge `09d9ee00` (PR #356,
branch-local skill bootstrap) through integration head `33128b34`. Source
inspection confirms `_dispatch_task` validates at `feat_wt.path`,
`refresh_task_playbooks` loads at `run.worktree`, restore uses that refresh,
and corrective invocation checks refresh before execution. The merge includes
architecture/design reconciliation and regression test files. This source
inspection is neither a rerun of those tests nor an activation receipt.

The original Task 001 startup requirement now has Feature-owner evidence of
actual activation and running first attempt. Original dispatch ID, admitted
checkout revision, loaded playbook payload, runtime deployment identity and
checkpoint continuity remain unverified by this Epic. The Feature owner retains
execution and independent proof responsibility; obtain remaining evidence in
normal delivery without restarting successful Tasks or duplicating recovery.
No activation approval is requested on the basis of this report.

This follow-up changes only the owned recovery record. DESIGN/model edits are
unnecessary for recording observed lifecycle progress; runtime architecture
acceptance remains with the reviewed correction and Feature proof owners.
No board contract, dependency, repair generation, approval, original PR or Task
identity was changed. The distinct PR #352/#354 admission failures and fixture
handoff remain recorded below; startup does not establish their resolution.
Focused verification: source anchors and merge inspected; `git diff --check`.

## Request and verified prerequisite

The human requested a narrow authorized backport or supported deployment of
delivered correction `219f424effd8d18a839f9b89258544d245680b2d`, followed by
verification of original `task_067_003_001` dispatch. Implementation belongs to
the runtime owner; this Epic planning checkout cannot modify trunk or another
team's worktree. No implementation, activation or Task restart occurred here.

Read-only inspection on 2026-12-22 confirms trunk HEAD
`df1743d5a9730e408aca02c43d8994d73de0b361` and the incumbent dispatch/boot
lookup against trunk. Calling incumbent `effective_skill_paths` with explicit
`skills/ui-design/SKILL.md` raises `SkillPathError` at trunk and returns the
same relative path at Feature 3's checkout. This is a path-validation
reproduction, not an actual dispatch attempt or proof that all other gates pass.

Live `/api/health` on loopback port 34448 reports automation ready,
`admission.deployment_verified=false`, and `operator_upgrade` unavailable with
`reason=no_transition` and `safe_next_step=prepare_candidate`. `/api/board`
timed out after 15 seconds. Supervised Feature inspection reports active with
no incidents. The actual Task 001 record remains in `1_backlog` with status
`backlog` and its explicit UI skill assignment; no startup is confirmed.

Feature Architect reports ready review unit
`architecture-review-06982e339bf5a6f273bfd9955ea127715f268ca540b8cd9feeacbf4789a8694a`
for plan `a360d2cec7cfa14711e9eb9b7ca0bf35712f7fe3` and proposal
`46949e989af2356f2f9b828a4e2a2268658434ee`. Preserve this publication and the
four disjoint Task contracts and explicit skill assignments.

## Proposed minimum runtime recovery for owner review

Use the delivered correction as source, not a blind cherry-pick of the entire
Feature or its planning records. Runtime owner must produce a clean reviewed
candidate against current runtime source, with its own normal PR/CI gates.

| Source in delivered correction | Required behavior |
|---|---|
| `cascade/watchdog/dispatch.py::_dispatch_task` | Validate explicit paths at admitted `feat_wt.path`, retain assignment and lifecycle guards; expose skill-path refusal. |
| `cascade/task/wiring.py::boot_task_wired` | Retain dispatch-created Task run/Feature base; load guidance from the Task checkout. |
| `cascade/task/wiring.py::refresh_task_playbooks`, `restore_active_task_runs` | Refresh validated playbooks on restore; fail visibly for missing, escaping or unreadable paths. |
| `cascade/workspace/kickoff.py::_invoke_role_turn` | Refresh before coding/testing corrective invocation; refuse execution when refresh fails. |
| `cascade/task/skills_context.py::load_skills_context`, `apply_skill_playbooks` | Normalize read errors to SkillPathError; retain parent identity and board-root checkpoint, messages and queue cursor. |
| `cascade/watchdog/skills.py::effective_skill_paths` | Preserve relative-path and symlink confinement, filesystem error handling and stable deduplication. |

The larger delivered change also contains planning-role root selection and
skill-mint transport exposure. The runtime owner must assess import and test
dependencies before choosing the minimum backport; those broader interfaces
are not automatically part of this urgent Task startup correction.

Required verification includes delivered
`tests/workspace/test_integration_worktrees.py::test_branch_local_skill_boot_and_restart`
(`updated`, `missing`, `invalid_utf8`, `escape`), active-run restoration, blocked
refresh/corrective execution, unchanged checkpoint fields and confinement.
That delivered regression also exercises `planning_skill_root`; a narrower
candidate must retain equivalent checks without asserting an omitted interface
exists. Run applicable Task wiring/dispatch and publication safeguards, and
fix isolated fixtures through reviewed work. No tests of a new candidate were
run here because this team did not create an implementation candidate.

## Architecture impact and deployment acceptance

Runtime owner must reconcile `cascade/watchdog/DESIGN.md`,
`cascade/task/DESIGN.md`, `cascade/workspace/DESIGN.md` and the model/contract
against the actual backport. Affected native views: `cascade-watchdog-code`,
`cascade-task-code`, `cascade-workspace-code`. Include real source anchors for
dispatch, boot, refresh, restore and corrective invocation. Verify normal
dispatch and failure/restart flow, context-to-Code navigation, pinned source,
Level up and restoration. Landscape/context and container boundaries need no
change if the candidate retains existing actors, processes and checkpoint
store. Component ownership likewise stays unchanged if only checkout selection
and playbook refresh change; verify those conditions against the candidate.

[README upgrade contract](../../README.md) requires a clean exact
source candidate (or independently attested package), bounded recipe and
separately supplied deployment-authority evidence. Use supported
`cascade upgrade prepare` then authority-backed `cascade upgrade activate`.
The runtime owner/operator must supply the accepted review, exact candidate
revision, configuration/environment binding and deployment authority; this
planning team has no supplied candidate/authority file and cannot issue one.
Human review/merge and installation-actor activation are required only as the
normal selected candidate workflow demands. No new dependency approval is
needed for the declared ready environment. Current live health is not a
deployment receipt.

After activation, verify loaded runtime identity and health/admission plus
board availability. Then let the normal supervisor dispatch the original
Task 001; capture its actual attempt/event ID, admitted Feature/Task base,
loaded UI playbook from Task checkout and board-root checkpoint continuity.
If refused, return the exact gate and evidence. Do not remove metadata, copy
an untracked playbook into trunk, bypass architecture/review/CI/deployment
guards, fabricate success or restart successful Tasks.

## Routing and separate review repair

`message_team` to Boss under request
`epic067-branch-local-runtime-backport-20261222` returned `not found: boss`.
Request `epic067-runtime-skill-deployment-owner-20261222` to Epic 065 returned
`communication is scoped to direct parent or child`. Neither is a delivered
Boss/runtime-owner request. Operator/supervisor must route this scoped handoff
to the authorized runtime/deployment owner; no new brief or repair action was
created. An original-PR comment is an additional visible handoff, not owner
acknowledgment or admission.

GitHub confirmed the scoped handoff on the
[original PR #354](https://github.com/vincentc-b/CascadeCode/pull/354#issuecomment-7937396492).
Runtime-owner acknowledgment, reviewed candidate and activation remain pending.

Feature 3 continuation was successfully enqueued as
`epic_067:epic067-feat003-runtime-skill-prerequisite-20261222`. It requests
startup evidence after supported deployment and preserves all four contracts.

The distinct original repair actions remain preserved:

- PR #352: `feature_repair:feat_067_001:a743d463ee254b8a4b79b892`.
- PR #354: `feature_repair:feat_067_002:4f8c4fc8ac25f3c62b561b09`.

Prior exact observation/admission failures remain in
[the existing recovery record](epic_067_feature3_recovery.md). This turn did not
mutate their generations, claims, approvals, Task deliveries or registry heads.
GitHub confirms PR #354 remains OPEN targeting `feat/feat_067_001`, with failed
[Recovery contract job](https://github.com/vincentc-b/CascadeCode/actions/runs/50959887367/job/157319453786).
Fixture commit `8eeec470` remains queued input to the admitted Feature 2 repair
Task, not a runtime deployment receipt. Runtime admission defects assigned by
merged PR #355 remain separate from this skill lookup/deployment prerequisite.

## Planning closeout

### Follow-up inspection after Feature-owned prerequisite confirmation

Fresh supported `supervise_child(inspect)` confirms Feature 3 remains active
with no reported incidents. The Feature's latest report still has all four
Tasks in backlog, with zero attempts for 001/002; this parent inspection does
not establish a Task start. Architecture publication remains ready at the
receipt above and needs no duplicate publication or recovery request.

Live health still reports worker PID `90643`,
`runtime_identity.reason=runtime_authority_missing`,
`admission.deployment_verified=false`, and upgrade
`reason=no_transition` / `safe_next_step=prepare_candidate`. These fields
provide no evidence of activation of the delivered correction. GitHub inspection
of original PR #354 still shows Recovery contract `FAILURE`; its only returned
comment is the existing handoff, with no runtime-owner acknowledgment.

The outstanding action remains operator/supervisor routing of that handoff to
the runtime/deployment owner, followed by the reviewed candidate and supported
authority-backed activation. No concrete activation approval can be requested
before that candidate and authority prerequisite are supplied. Existing routing
refusals are preserved above; no duplicate messages, repair requests, Task
restarts, spec edits or runtime changes were made in this follow-up.

Reviewed incumbent/delivered dispatch, Task wiring, skills context, corrective
kickoff, README deployment contract and runtime authority/candidate schemas;
checked design/view anchors. This diff only adds an owned recovery work record:
no current architecture/design/model changes or render are required. Proposed
runtime edits and their required architecture verification remain with the
runtime owner. No board-spec change, sign-off, installation, candidate test or
deployment is claimed. `git diff --check` is the focused artifact check.
