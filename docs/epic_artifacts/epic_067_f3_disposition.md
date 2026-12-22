# Independent approval and retry: source/test disposition

Epic Manager work record responding to the human monitor's 17:36 UTC request.
Inspected Epic checkout `38660d4b4e47e191cb92ffa0be90a7056b0cadff` and
runtime main `09d9ee00c75639f9e953c40383b2dc712b214cb7`; the four approval,
resume, HTTP and dependency-renderer files have no differences between them.
Read-only inspection of Task 002 tip `99b4c1d7` also found the response-order
gap below. This is not acceptance of its moving implementation branch.

## Disposition and authority

Keeping installation approval available while verification is pending does not
by itself bypass authority. Preserve independent eligibility and exact request
payloads. The examined server paths and focused tests support that disposition;
they do not prove every possible concurrent runtime interleaving safe.

| Concern | Observed contract and source |
|---|---|
| Human identity | `cascade/war_room/dependency_routes.py::_authenticated_human` verifies the request through the configured human verifier. Neither button grants identity. |
| Exact approval | `handle_installation_approval` requires manifest revision and complete binding for every selected entry, rejects duplicate dependency IDs, then calls `approve_dependency_installations`. Under `dependency_state_lock`, current revision and every binding are compared before appending any receipts. Binding includes dependency/version/source/digest/environment/install scope/destination/operation/cleanup. A stale batch grants no partial approval. |
| Approval identity | Approval has no client request ID or general POST deduplication guarantee. Each accepted submission appends independent receipt IDs. Preserve receipts; do not equate retry deduplication with approval deduplication. |
| Retry identity | `dependency_review_ui.js::requestId` stores one request identity per Epic/manifest revision in memory/session storage. Ambiguous transport failure retains it; acknowledged success retires it and a later explicit retry obtains a new identity. Retry carries approval references, not an approval grant. |
| Durable retry | `dependency_resume.py::_action_id` binds Epic and request ID to a durable action. Its metadata pins manifest/scope. Identical delivery reuses the action; stale scope is refused. `reclaim_running` is not enabled by these HTTP calls. |
| Execution concurrency | `resume_dependency_bootstrap` takes a per-Epic cross-process operation lock before inspection/setup/verification. A competing request waits briefly or is refused as already running. This lock is distinct from the metadata lock used to append approvals. Approval may be durably saved while continuation is busy. |
| Setup authority | `dependency_runner.py::run_dependency_operation` invokes `dependency_evidence.py::dispatch_dependency_mutation` for setup. Current binding, bootstrap scope and execution policy are rechecked at mutation dispatch. Stale supplied approval never reaches the setup executor in the exercised test. No claim of globally exactly-once setup is made. |
| Reconciliation | Installation approval is saved before automatic continuation. Failure of continuation is reported separately; it does not revoke or lose that approval. Accepted and refused responses include a fresh canonical dependency projection. Resume inspects current installations and reconciles unfinished attempts before considering another setup. |

## Concrete presentation defect and reachable owner

`dependency_review_ui.js::renderInto/runAction` unconditionally applies each
returned projection. Separate pending Approve and Retry requests can complete
out of order, or an old request can finish after a host rerender. Server
serialization does not serialize HTTP delivery or browser presentation.

A temporary Node reproduction reused the existing
`tests/war_room/dependency_review_ui_cases.mjs` DOM harness and projection. It
started Retry and Approve, held their mocked transport promises, resolved
Approve with manifest revision 5, then resolved the older Retry with revision 4.
The actual renderer called `onProjection` with **[5, 4]**, replacing newer state
with older state. Exit 0 confirms the defect reproduction, not correct behavior.
No live installation/approval/API call was made. This is synthetic transport
evidence of real renderer behavior, not a demonstrated server authorization flaw.

The reachable owner is **Feature 4's existing operator-panel Task 002**, already
assigned this renderer and F3. Its lead received the preliminary source findings
through message request `epic_067:f3-source-review-preliminary:38660d4b` (enqueued).
Address the defect through that existing owned implementation, normal delivery,
review and CI; no duplicate Task, runtime repair generation or separate competing
PR is warranted on this evidence. Task 005 independently verifies the result.
If the required repair exceeds assigned paths or changes server semantics, the
lead must route a specific scoped repair through normal ownership/review.

Required owner evidence before independent acceptance:

- Exercise both response orders, including success/refusal, equal manifest
  revision with changed approval/evidence, host rerender and detached host.
  Obsolete responses must not restore old controls, invoke stale projection
  callbacks, move focus or erase a later action's feedback.
- Reconcile authoritative status after overlapping operations without treating
  request-start order or manifest revision alone as an ordering of all evidence.
  Preserve separate saved-approval and verification-blocked acknowledgements.
- Preserve exact approval payload, independent eligibility and server authority.
  Preserve uncertain retry identity; confirmed subsequent retry gets a fresh ID.
  Request cleanup must target the submitted key/identity and must not retire a
  newer in-flight request after a rerender or overlapping completion.
- Repeat focused server and renderer checks on delivered bytes. Capture browser
  pending/refusal/success/focus evidence through the existing independent proof.

## Verification and design review

Executed from the pinned Epic checkout, without installing dependencies:

```sh
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest -q tests/war_room/test_dependency_actions_api.py tests/war_room/test_dependency_review_ui.py tests/epic/test_dependency_resume.py tests/epic/test_dependency_multiprocess_serialization.py tests/epic/test_dependency_approvals.py tests/epic/test_dependency_operation_authority.py
```

**49 passed in 28.89s.** Coverage includes authenticated HTTP, exact approval,
stale binding/refusal, duplicate/concurrent retry, stale supplied authority,
cross-process manifest/approval serialization, restart reconciliation and
different request execution serialization. Existing green tests did not cover
the reproduced reverse-response case. No live concurrency/load experiment or
new independent browser acceptance was performed.

Reviewed `cascade/epic/DESIGN.md` software verification/bootstrap and
`cascade/war_room/DESIGN.md` software dependency retry against the source above.
Their authority, persistence/restart and retry-identity contracts remain
applicable. This planning-only disposition changes no current architecture.
Root requirements and context remain unchanged: same human, service and external
systems. Container boundaries and persistence are unchanged. Component ownership
remains Dashboard/HTTP/Epic. Existing native `cascade-dashboard-code`,
`cascade-war-room-http-code` and `cascade-epic-code` views cover renderer,
handlers, resume/runner and their collaborators. No model edit or render is
needed for this source review. The eventual renderer repair's lifecycle flow,
new symbols and source links remain Task 004's design/model reconciliation and
Task 005's independent navigation/source-contract responsibility. This record
does not claim their architecture verification completed.

No human authorization or runtime activation is required for this disposition
or an owned presentation fix preserving the existing authority contract. Earlier
review repairs and stale approval reconciliation remain with their existing
owners and were not changed.

## Feature-owner acknowledgment and acceptance handoff

Feature 4 acknowledged this disposition through request
`feat_067_004:feat067004-f3-disposition-relayed-dec005`. Its owner reports that
board decision `dec_005` records the client reconciliation scope and retained
server authority, independent eligibility and exact payloads. The owner directly
checked the existing Task 002 and Task 005 contracts and enqueued the repair
and independent verification requirements to those original owners. This is
acknowledged assignment, not evidence of an implemented or accepted repair.

Fresh Epic-scope `supervise_child(inspect)` confirms Feature 4 active with no
reported incidents; `list_children` retains all five original Task identities
and all three completed Feature predecessors. Task-level execution status is
reported by the Feature owner: 001–003 active, 004–005 dependency-sequenced in
backlog. The Epic inspection does not independently expose their attempts.

Normal delivery remains the next step. Task 002 must supply the response-order,
external-render/detached-host, stale-refusal and retry-identity regression
evidence above. Task 004 reconciles the actual implementation with its owning
design and native Code source contract; Task 005 independently verifies the
integrated candidate. Neither repair acceptance nor new architecture validation
is claimed by this acknowledgment. The prior source-review design impact
assessment remains applicable because this change records coordination only.

No additional scope approval, dependency setup, runtime activation or duplicate
repair is required for the acknowledged presentation fix. Earlier review repair
and stale approval work retain their existing owners. Return control for normal
supervised implementation and delivery.

## Final disposition confirmed in canonical Feature plan

Read-only `read_doc(feat_067_004)` at `afbf99e513f6092f5f71a52aeed0251ffd3a9971`
confirms decision `dec_006` and revised API/risk sections incorporate the final
source/test disposition at `1f79a11c`. The plan distinguishes approval receipts
from retry deduplication and explicitly requires same-revision evidence,
reverse success/refusal completion, host lifetime, canonical reconciliation and
submitted-identity cleanup checks. This confirms persisted requirements rather
than relying only on the owner's message reporting write `6a7e74c5`.

The owner reports full handoffs enqueued to original Tasks 002, 004 and 005.
Fresh Epic supervision confirms Feature 4 active with no reported incidents.
No candidate repair evidence was reviewed in this turn; implementation and
independent acceptance remain pending with those owners. No new tests were run
because this change records a verified plan acknowledgment only. The design
impact review above remains applicable: no source, interface, authority,
persistence, design or model changes result from this acknowledgment.

Return control for normal supervised delivery. No additional human authority,
dependency setup, runtime activation or duplicate repair is needed. Existing
review repairs and stale approval reconciliation remain with their owners.
