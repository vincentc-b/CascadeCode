# Feature 3 supervised owner recovery

The human requested normal direct-parent recovery of the two completed
predecessors' original open reviews to unblock `feat_067_003`. The approved
Epic contract and declared dependencies remain unchanged. Implementation,
candidate integration and review publication belong to the Feature teams.

## Independently observed state

- Canonical `read_doc(epic_067)` returned plan
  `3aa688cb136a8cb9125f03fc5961884671b906cb`. `list_children` and all three
  `supervise_child(inspect)` calls confirmed Features 1/2 completed and Feature
  3 backlog, with no reported child incidents.
- GitHub API returned original PR #352 open/clean, source
  `2a3ad775b306b937b01f192eeb1d9343e7e0d25f`, target
  `13fa09054d03bda3d1f65b8c7f86d1f94a567213`. Its registry generation 0 still
  pins source `147144e1b0dae17499e93e5219f528752c562e73`.
- GitHub API returned original PR #354 open/mergeable/unstable, source
  `3c22689aa8a42e75b5bfed547f2d826a57b6e323`, target
  `2a3ad775b306b937b01f192eeb1d9343e7e0d25f`, matching registry generation 0.
  The registry records failed **Recovery contract** at
  [the supplied CI job](https://github.com/vincentc-b/CascadeCode/actions/runs/50959887367/job/157319453786).
  Local Feature 2 head is `dedf080be0386f9e50287d7a27a9d6a4cf64eefb`.
  The two specific fixture failures are human-reported, not rerun by this Epic
  planning turn.
- Local Epic head at observation was
  `be6e3e199a06452c7f826a681e422a6dda205eab`.
- The actual Feature 3 dispatch ledger records
  `dispatch-00000000000000000927`, observed at
  `2026-12-22T04:06:52.766592+00:00`: refused `unsupported_topology`, with
  approval, board, dependencies, provider and review current; dispatch base
  unknown. Feature 3 has not started.
- Calling `restore_feature_dispatch(feature_id=feat_067_003)` returned
  **Epic recovery action is no longer admitted**. This call did not establish a
  new successful dispatch. The tool requires a matching currently projected
  parent recovery action; its refusal does not invalidate the ledger evidence.

## Concrete recovery actions

Both explicit requests used `recover_feature` with direct-parent authority,
the original review URL/refs, registry generation 0 and observed registry heads.
Evidence separately records actual local/forge head drift and the human's
bounded repair instruction. Approval references identify the existing receipt;
they do not claim to renew scope approval.

| Feature | Stable request ID | Repair action ID | Result |
|---|---|---|---|
| `feat_067_001` | `epic067-feature3-unblock-pr352-20261222` | `feature_repair:feat_067_001:a743d463ee254b8a4b79b892` | Generation 1, waiting, `stale_target_head`; next `refresh_review_observation` |
| `feat_067_002` | `epic067-feature3-unblock-pr354-20261222` | `feature_repair:feat_067_002:4f8c4fc8ac25f3c62b561b09` | Generation 1, waiting, `stale_target_head`; next `refresh_review_observation` |

Both requests were acknowledged but **not admitted, executed or verified**;
explicit repair wakeup acknowledgement was false. Preserve these receipts.

The Epic then sent detailed direct-child owner instructions, accepted as
enqueued under:

- `epic_067:feature3-unblock-pr352-owner-recovery-20261222`
- `epic_067:feature3-unblock-pr354-owner-recovery-20261222`

Each was followed by `supervise_child(action=recover)`. Both calls succeeded
and returned the completed child with no incidents. This is a supervised owner
handoff, not evidence of repair execution or successful publication.

## Next owned results and escalation boundary

Feature 1 owns supported observation/recovery of PR #352 head drift while
preserving its later documentation relocation. Feature 2 owns the missing
branch-local role-skill fixture repair, integration of the exact current
Feature 1 base with both histories and managed lifecycle documents intact,
focused conflict-recovery tests/publication safeguards, current architecture
evidence and gated republication of original PR #354. Neither owner may restart
successful Tasks, manufacture acceptance, rewrite lifecycle ledgers or bypass
CI/review gates. Both were asked to report action IDs, current candidate/base
heads and exact canonical refusals.

If normal owner observation/recovery cannot admit these current open reviews,
the runtime owner must provide the supported refresh/admission path for the
observed head drift and stacked review target. The current proven prerequisite
is `refresh_review_observation` for `stale_target_head`; a later route or
approval refusal must be observed rather than assumed. No human approval was
requested by either repair result, so none is escalated in this turn.

After validated child delivery, the supervisor integrates between parent turns.
The next Epic turn must inspect the owner results and verify Feature 3's actual
canonical dispatch; neither topology repair nor Feature 3 startup is claimed
here. End this planning turn so child delivery can proceed.

## Registered branch recovery and verified Feature 3 dispatch

The operator supplied isolated merge `af4967f5` and fixture correction
`8eeec4708b0acb092867ed7a1a30c568eaf4cac5`, and explicitly directed the Epic
owner to retry the existing branch-update action. The registered
`retry_integration_branch_update` call for
`feat_067_002:integration_branch_update` returned **completed**, attempt **1**,
with no failure classification. Its durable successful attempt completed at
`2026-12-22T04:16:04.633047+00:00` and records merge
`07a2747095a852a2011537739f87b222bc50648f`, `no_op=false`.

Git independently confirms that this canonical merge has parents
`dedf080be0386f9e50287d7a27a9d6a4cf64eefb` and
`2a3ad775b306b937b01f192eeb1d9343e7e0d25f`. Both ancestry checks pass and
`git diff --quiet dedf080b 07a27470` passes: the merge preserves both histories
and changes no tracked file bytes. The isolated operator merge was not pushed
or published as a Task deliverable.

**Feature 3 actually started.** The canonical dispatch attempt sidecar records
`dispatch-00000000000000000938` at
`2026-12-22T04:16:33.487981+00:00`, outcome `started`, no reason code or detail.
The dispatch registry binds `feat_067_003` to base `feat/feat_067_002` and
predecessor `feat_067_002`. Its branch exists, contains `07a27470`, and has
subsequent Feature/Task planning commits. The attempt records approval, board,
dependencies, provider and review as current; its `dispatch_base` observation
remains `unknown`, so no claim is made that every readiness projection has
settled. That projection does not erase the durable successful dispatch.

The Epic also invoked `supervise_child(recover)` for Feature 3. That client
wait was terminated after a prolonged no-result call; its return value is
unknown. Read-only queue inspection confirms its generation-keyed TeamMessage
was durably appended at `2026-12-22T04:16:35.034241+00:00` with identity
`epic_067:supervise:feat_067_003:4f53cda18c2baa0c`. A later inspect call also
did not return during the bounded client wait. Startup evidence above comes
from canonical sidecars and Git, not an assumed supervision response. No
duplicate recovery or successful Task restart was requested.

## Separate open-review repair input and remaining runtime prerequisite

The two original generation-1 review repair actions remain unchanged in the
canonical execution sidecar: phase `waiting`, blocker `stale_target_head`, next
action `refresh_review_observation`, no repair Task assigned:

- Feature 1: `feature_repair:feat_067_001:a743d463ee254b8a4b79b892`.
- Feature 2: `feature_repair:feat_067_002:4f8c4fc8ac25f3c62b561b09`.

The review registry still pins PR #352 source `147144e1` and PR #354 source
`3c22689a`; PR #354's recorded mandatory Recovery contract remains failed.
Neither review reconciliation nor green CI is claimed. Local Feature 1 has
advanced again through managed Feature 3 document relocation (`685a3b27` at
observation); any later review admission must inspect exact current heads
rather than treat the former head as permanently current. Preserve the
original receipts and reviews. Their supported observation/admission recovery
remains a distinct runtime-owner prerequisite, rather than a current Feature 3
dispatch blocker. No new human approval requirement was observed.

When normal admission permits Feature 2's repair Task, use only the four-line
fixture correction from `8eeec470` as its prepared input. In
`tests/test_late_repair_convergence.py::_completed_feature`, immediately after
`make_repo(tmp_path, role_skills=role_skills)`, it conditionally stages and
commits `skills` when `role_skills` is true. This makes branch-local playbooks
follow admitted child checkouts. The operator reports both exact previously
failing parametrizations passed (2 passed in 62.11 seconds); this Epic turn
inspected the diff but did not independently rerun those implementation tests.
The Feature owner must validate the repair and normal publication safeguards,
reconcile current architecture evidence as needed, and republish original
PR #354 through its existing gates. Preserve successful Tasks and managed
lifecycle documents; do not publish the isolated merge as implementation.

The attempted direct-child fixture-input message used stable request ID
`epic_067:feature3-branch-retry-fixture-input-20261222`. Its client wait was
terminated without a result, and subsequent queue inspection did not establish
that message's persistence. This committed section is the shared planning
handoff; message acknowledgement is not claimed. A later owner turn may retry
that same request identity rather than inventing a second repair action.

Reviewed `cascade/epic/DESIGN.md` Turn lifecycle and Immediate-child recovery,
`cascade/epic/branch_recovery.py::retry_integration_branch_update`,
`cascade/team_branch_recovery.py::retry_team_integration_branch_update`, and
`cascade/workspace/branch_synchronization.py::_update_integration_branch`.
The implemented completed-Feature recovery path, persisted owner decision,
attempt receipt and guarded merge explain the observed result. This closeout
changes only the owned work record: landscape/context actors, containers,
components, native Code symbols and behavioral contracts remain unchanged.
No architecture/model publication or design edit is required. Checks consist
of the registered recovery result, read-only canonical receipt/dispatch/queue
inspection, Git ancestry and tree equality, and `git diff --check`. Feature 3
owns execution; the review owners retain the separate CI/review repairs.

## Design review and validation

Reviewed [Epic immediate-child recovery](../../cascade/epic/DESIGN.md#immediate-child-recovery)
against `cascade/team_supervision.py`, `cascade/epic/recovery.py` and
`cascade/feature/repair.py`, including admission, persisted request identity,
owner wakeup and the distinction between acknowledgement and verification.
This change records observations and owner routing only. Landscape/context
actors, container persistence boundaries, component ownership and native Code
entry points are unchanged; no design/model edit or render is justified by
this documentation-only diff. Implementation owners must reconcile any actual
repair with their designs and architecture review.

Verification consists of canonical board/supervision/recovery results, forge
API reads, local Git head checks and read-only registry/dispatch inspection.
`git diff --check` passed before commit. No product implementation, dependency
installation, successful Task restart, approval mutation, plan sign-off or
independent CI rerun occurred.

## Independent-monitor escalation and existing runtime ownership

The human's 04:28 UTC monitor supplied new guarded observation failures:

| Original review | Operator-reported `/api/open-reviews/recheck` result |
|---|---|
| PR #352 | `review_evidence_persistence_failed` / `evidence_unavailable` |
| PR #354 | `current_candidate_pair_unproven` / `conflict_or_moving_target` |

These endpoint results are operator evidence; this Epic turn did not repeat
the mutating observation requests. Read-only canonical ledger inspection
independently confirms both original generation-1 actions remain `waiting`,
`stale_target_head` -> `refresh_review_observation`, without `claim_id`,
`task_id`, local-head pins or `target_head_after_introduction`:

- `feature_repair:feat_067_001:a743d463ee254b8a4b79b892`.
- `feature_repair:feat_067_002:4f8c4fc8ac25f3c62b561b09`.

GitHub API and registry reads independently confirm the distinct review pairs:

| Review | Registry source -> target | Forge source -> target | Mandatory Recovery contract |
|---|---|---|---|
| [PR #352](https://github.com/vincentc-b/CascadeCode/pull/352) | `147144e1` -> `13fa0905` | `2a3ad775` -> `13fa0905` | SUCCESS |
| [PR #354](https://github.com/vincentc-b/CascadeCode/pull/354) | `3c22689a` -> `2a3ad775` | `3c22689a` -> `2a3ad775` | FAILURE |

Both PRs remain open and mergeable; #354 is `unstable`. Its exact failed
[Recovery contract job](https://github.com/vincentc-b/CascadeCode/actions/runs/50959887367/job/157319453786)
is preserved. Local refs at this turn's observation are Feature 1 `685a3b27`,
Feature 2 `07a27470`, and Epic `cc38411c`. The monitor's earlier Epic head
`c9ee1373` is an earlier observation, not the current target. PR #354 targets
`feat/feat_067_001`; its actual local review target is `685a3b27`, not the Epic
checkout. Future admission must reobserve current exact refs and heads.

### Precise source findings for the runtime owner

Reviewed the local implementation in
[`cascade/feature/repair.py`](../../cascade/feature/repair.py):

- `_open_review_admission_gates` (around lines 1701–1741) requires
  `target_ref == integration_branch("epic", parent)` and uses the Epic's
  mutation checkout for target-head checks. That condition rejects the
  registered Feature-to-Feature target of an original stacked review.
- `_recheck_action` (around line 1820) also resolves the Epic mutation owner
  as target. Its pre-introduction branch includes only `prepared` and
  `authority_recorded`; `waiting` instead selects
  `target_head_after_introduction`, which is absent on both observed actions.
  A retry can therefore compare a real target head with an unset
  post-introduction head before introduction occurred.

These source findings establish defects needing scoped implementation and
regression proof; they do not independently establish the internal cause of
each operator-reported observation error. Runtime work must cover refresh
persistence as well as exact original-route resolution and pre/post-introduction
waiting/restart handling. Preserve moving-head, ancestry, approval, CI and
ownership guards. Re-admission must resume the existing requests and original
reviews, with no replacement actions or successful Task restarts.

### Existing assignment, routing receipt and next prerequisite

GitHub confirms [PR #355](https://github.com/vincentc-b/CascadeCode/pull/355)
is **merged**, commit `e53b90569881585ee36a0d242d92242db15ba6ea`.
It assigns stacked review admission, refreshed exact evidence, original-PR
repair/publication and failed fixture regression to **Epic 065**, and managed
document-relocation topology/recovery to **Epic 066**. This is a brief change,
not evidence that runtime fixes are deployed. No duplicate brief, Feature,
repair request or cross-team implementation was created here.

The Epic attempted the registered `message_team` route to `epic_065` with
request ID `epic067-runtime-review-admission-0428-20261222`, carrying the
defect, original action IDs, existing ownership and preservation requirements.
Cascade refused it with **`communication is scoped to direct parent or child`**.
No enqueue or Boss/runtime-owner receipt is claimed. The registered Epic tool
set has no Boss messaging route; `resume_owner` is bound to this Epic and does
not confer authority over another Epic.

**Required routing prerequisite:** the operator or supervisor must relay this
section to Boss/the existing Epic 065 owner through its authorized channel.
Boss/runtime ownership should continue the already-assigned scope via normal
implementation PR, review and focused regression tests, then supply the
deployed revision and supported observation/re-admission result for the exact
two actions. No new human scope or installation approval refusal was observed.
This routing limitation is not a request to broaden this planning team's
implementation authority or bypass a guard. If a later canonical operation
requires authenticated approval, report that exact receipt separately.

The `8eeec470` four-line fixture input is already durably enqueued according to
the operator and prior owner acknowledgement. It remains input to Feature 2's
admitted repair Task, with its own validation and original-PR republication;
neither isolated merge nor fixture commit was pushed by this Epic turn.

### Feature 3 continuation and closeout

Fresh `list_children` and `supervise_child(inspect)` confirm Features 1/2
completed and Feature 3 active, all with no reported incidents. Feature 3's
Architect reports **ready** review unit
`architecture-review-06982e339bf5a6f273bfd9955ea127715f268ca540b8cd9feeacbf4789a8694a`,
binding plan `a360d2ce` and proposal `46949e98`. This is owner-reported
publication evidence, not independent Task execution proof.

Continuation was successfully enqueued to Feature 3 under
`epic_067:epic067-feat003-ready-owner-handoff-20261222`. It preserves the four
disjoint contracts: 001 runner; 002 source baseline; 003 browser/critique/audit;
004 independent verification, design/native Code/source/navigation proof.
Normal supervisor dispatch follows publication readiness. No duplicate owner
recovery, publication attempt, Task mint or Task restart was requested. Actual
Task startup/delivery remains unverified by this Epic turn; Feature 4 retains
its declared dependencies.

Reviewed Epic immediate-child recovery DESIGN, `team_supervision.message_team`,
the bound `resume_owner` implementation and the repair functions above. This
owned work-record addition changes no architecture: landscape/context actors,
container/persistence boundaries, component ownership, native Code symbols and
behavioral interfaces remain the same. DESIGN/model edits and rendering are
unnecessary for this evidence-only diff; runtime implementation owners must
reconcile their actual changes with the owning designs and views. Validation
used canonical spec/child inspections, filtered read-only action/review
ledgers, Git refs, forge PR/check reads and source tracing. `git diff --check`
passed before commit. No implementation tests, dependency setup, approval
mutation, board-spec edit or new sign-off occurred.
