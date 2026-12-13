# Board design

Purpose: make Markdown work documents and directory columns canonical lifecycle state. Interfaces are `WorkDoc`/`WorkMeta`, parse/validate, board stores, moves, indexing, and hierarchical ID allocation. Owns `REQ-BOARD-001` (filesystem state is authoritative) and `DEC-BOARD-001` (folder/frontmatter mismatches fail closed).

Evidence: source and test references are linked from the provider-neutral preference and lifecycle sections below.

Known gaps: preference declarations are absent from the pinned Code contract and require exact-lineage reconstruction before publication.

Physical board inventory excludes generated `feat_*.diff.md` files directly under `docs/epics/2_active/_amendments/`. File-type and symlink checks still apply there.

Implementation: [types](types.py), [parser](parse.py), [schema validation](validate.py),
[store](store.py) and [ID allocation](work_ids.py). Verification is in
[board tests](../../tests/board/) and the
[physical publication safeguards](../../tests/test_review_publication_safeguards.py).

## Provider-neutral model preferences

`REQ-BOARD-PREFERENCE-001`: Board documents accept either provider-neutral
authoring preferences or the existing concrete selection fields without
synthesizing one representation from the other.

`WorkMeta.model_preferences` stores provider-neutral guidance for all five team
roles in canonical role order. Each role has a required `small`, `medium`, or
`large` size and may have `low`, `medium`, `high`, `xhigh`, `max`, or `ultra`
reasoning guidance.
`flex_preference` is a team-wide boolean and is valid only with a complete
preference map. Parsing rejects missing or additional roles, unsupported values,
and malformed entries before board persistence. The concrete `provider`,
`models`, `reasoning`, and `flex_mode` fields remain a separate accepted-selection
contract, so reading and rendering a legacy document does not implicitly migrate
it to preference authoring. This contract is implemented by
[`ModelPreference`](types.py),
[`parse_model_preferences`](parse.py), and deterministic
[`render_doc`](parse.py), with focused verification in
[`test_parse.py`](../../tests/board/test_parse.py) and
[`test_serde.py`](../../tests/board/test_serde.py).

`DEC-BOARD-PREFERENCE-001`: Keep preference parsing in the canonical board
codec and preserve concrete selection fields as an independent compatibility
contract. This lets every board consumer read both document generations while
leaving provider resolution outside backlog persistence.

In the integrated architecture, `cascade-board-code` links the actual
[`parse_model_preferences`](parse.py) and [`render_doc`](parse.py) symbols to the
Board component. Landscape, context, container, and component boundaries are
unchanged: this is an additional schema representation inside the existing
filesystem Board, not a new actor, runtime, or persistence boundary.

## Lifecycle mutation owner interface

Board columns and frontmatter remain the lifecycle truth under `REQ-BOARD-001`,
but a merged board row is a read projection across several checkouts. Board-store
Lifecycle moves obtain their filesystem root through Workspace's
[`resolve_mutation_owner`](../workspace/integration_worktree.py); column rank and
historical completed copies cannot grant write authority. Missing or conflicting
registered ownership fails before a document move or write. The exact ownership
contract and typed refusal belong to
[`REQ-WORKSPACE-OWNER-001`](../workspace/DESIGN.md#work-ownership-and-retirement).

[`list_board`](store.py) rejects two parseable files with the same work ID in one
physical checkout, including stale backlog and completed copies. It does not
pick a winner or mutate files. The merged-board projection can combine
historical copies from distinct checkouts and intentionally omits malformed
drafts from ordinary reads.

[`scan_physical_board`](store.py) is the fail-closed candidate-tree interface for
`REQ-BOARD-001`. It recursively reads Markdown records beneath every physical
tier without following symlinks, aggregates malformed records and duplicate IDs,
then applies [`validate_physical_identity`](validate.py) to tier, filename,
status/column and immediate-parent identity. Every refusal includes the exact
physical path, and duplicate records remain unselected. The supplied root is the
complete evidence boundary: the scan never calls tracking-root resolution or a
merged-board projection. In a split-repository deployment the caller must supply
the applicable physical tracking checkout; an absent second root is unavailable
evidence rather than permission to infer, redirect, repair or delete records.
Terminal-history and cancellation-provenance comparison remains a separate
admission proof.

```mermaid
flowchart TD
    Candidate[Exact candidate root] --> Walk[Walk physical tier directories without following symlinks]
    Walk --> Parse[Parse every Markdown record]
    Parse --> Index[Build unique physical ID index]
    Index --> Identity[Check tier, filename, status/column and immediate parent]
    Identity -->|no defects| Admit[Return read-only BoardIndex]
    Walk -->|symlink or unreadable entry| Refuse[Report all defects with exact paths]
    Parse -->|malformed or duplicate| Refuse
    Identity -->|mismatch or missing parent| Refuse
    Refuse --> Retry[Caller preserves candidate and may retry only with new evidence]
    Retry --> Candidate
```

Schema parsing is visible in `cascade-board-code`; the calling publication
scan is owned by Teams in
[cascade-teams-code](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
and [the package publication contract](../DESIGN.md#publication-implementation-and-recovery).
The [model](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/model.dsl)
links Teams' `validate_publication_board` to the Board-owned physical scanner,
parser and identity validator. Neither projection ranking nor physical
validation grants lifecycle mutation authority.

## Safe frontmatter scan performance

Worktree board scans may read thousands of records during a cold War Room request. Identical YAML headers across checkouts share a bounded decoder cache of 2,048 entries. Headers over 16,384 characters bypass that cache. Each document still validates its own filename and receives independent mutable metadata.
Use the available libyaml `CSafeLoader`, falling back to Python `SafeLoader`, with
unchanged schema parsing and safe-constructor restrictions. No loader may construct
Python objects from a work document. The process caches parsed metadata for up to
32,768 document paths across registered worktrees, evicting the least recently used entry at capacity. Each
scan checks device, inode, size, modification time and change time before
reusing a copy. A changed document is parsed again on the next scan. Mutations
still validate current authoritative state. Tests exercise
both loaders, round trips and rejection of unsafe tags.

### Automated lifecycle writer boundary

`REQ-BOARD-OWNER-002` — For automated colocated delivery, the operator product
checkout is a read source, not the live lifecycle writer. This implements
[REQ-ROOT-CHECK-002](../../DESIGN.md#periodic-delivery-checks). Activation and
dispatch materialize the live document in its registered integration checkout;
Task documents belong to the parent Feature. Split projects continue to write
planning documents in the configured tracking checkout. Retained trunk copies
are not a competing lifecycle authority or proof of system provenance.

[`read_doc`](store.py) projects the live document on automated product reads;
`read_doc_in_worktree` and revision reads retain their explicit physical/pinned
meaning. [`write_doc`](store.py) resolves a projected live destination before
checking its revision and rejects stale writes to the retained operator copy.
[`move_doc`](store.py) uses the exact mutation-owner resolver. An explicit
manual/offline activation may still use its pointer workflow.

```mermaid
flowchart TD
    Brief[Committed brief or pinned snapshot] --> Admission[Human activation / dispatch gate]
    Admission --> Owner[Registered Epic or Feature / split tracking owner]
    Owner --> Live[Commit live lifecycle document]
    Live --> Projection[Merged board read]
    Brief --> Projection
    Projection -->|mutation| Resolve[Exact owner and branch]
    Resolve -->|proved| Live
    Resolve -->|missing, conflicting or dirty destination| Preserve[Retain bytes and refuse]
```

The [Board Code view](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
links the physical scan, read projection, write and lifecycle move symbols.
[Activation regression](../../tests/watchdog/test_activation_selection_transaction.py)
checks unchanged product HEAD, index and staged/unstaged operator bytes;
[Workspace ownership tests](../../tests/workspace/test_integration_worktrees.py)
cover exact owner refusal and split routing.

## Child cancellation and parent feedback

`REQ-BOARD-CANCEL-001`: A cancellation records its reason, timestamp and cleanup
checkpoint in the child's document before owned artifact teardown. Interrupted
cleanup retains a `cancelling` record with the failed step; retry resumes the
same cancellation identity. A terminal cancelled child attempts one direct-parent
feedback entry, and a repeated call retries interrupted recording. An existing
unresolved feedback entry keeps parent dispatch gated.

`DEC-BOARD-CANCEL-001`: Keep cancellation and disposition in the shared Board
lifecycle service. The child document supplies the teardown checkpoint and the
parent document supplies feedback; a separate team-local status store would
split the lifecycle authority. Workspace performs the Git teardown through its
registered ownership boundary. The process lock serializes local document
writes, while interrupted Git and document operations require a retry and an
independent check.

The native [Board Code view](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
(`cascade-board-code`) links [cancel_work_item](../cancellation.py),
[record_parent_cancellation_feedback](../cancellation_feedback.py) and
[choose_cancellation_disposition](../cancellation_feedback.py). Cancellation
persists `cancelling`, stages the record outside a worktree that may be removed,
asks [Workspace teardown](../workspace/integration_worktree.py) to remove only
registered artifacts, then persists `cancelled` and records parent feedback.
Feedback creation checks the direct parent tier and returns an existing entry
for the child. A repeated cancellation of an already cancelled child retries
feedback recording. Disposition writes the selected choice before routing
`cancel_parent` through the same cancellation service.

[Boss closeout](../boss/DESIGN.md#child-completion-evidence) consumes the
child checkpoint and parent feedback together. The parent feedback is durable
in the parent Markdown document. The child cleanup state is durable in the
child Markdown document.

```mermaid
stateDiagram-v2
    [*] --> Cancelling: persist reason and teardown step
    Cancelling --> Cancelling: record failure and resume cleanup
    Cancelling --> Cancelled: owned cleanup complete
    Cancelled --> FeedbackPending: create or recover parent feedback
    FeedbackPending --> Disposed: persist selected disposition
```

The feedback writer currently resolves the parent through
[read_doc](store.py); it follows the selected board projection and does not
independently prove that the selected copy is the canonical live parent. The
feedback and disposition paths need that additional owner proof, plus a guard
for missing feedback, before they can release a parent gate across retained
copies. [Cleanup tests](../../tests/test_cancellation_cleanup.py)
and [feedback tests](../../tests/test_cancellation_feedback.py) cover the
existing restart and disposition behavior; the canonical-copy scenario remains
an explicit verification gap.

### Direct-child supersession admission

`REQ-BOARD-SUPERSESSION-001` covers Epic-to-Feature and Feature-to-Task
supersession. Under the tracking-root lifecycle lock,
[`admit_child_supersession`](supersession.py) proves the writable parent
and child, checks the exact committed parent and child documents, and checks
for dispatch, checkpoint, execution and checkout evidence. A pristine
provisioned Task can qualify before dispatch. An active child or unproved,
live or dirty checkout requires reconciliation or separate authority.

Authority comes from an authenticated operator instruction or a current
accepted operator decision whose evidence reference covers the two IDs, the
parent plan revision, reason and any replacement or accepted delivery reference.
The replacement must be a distinct direct child at the named Git revision.
An accepted-delivery reference must also match verified integration into the
owning parent. Plan approvals continue to authorize their own lifecycle
actions independently.

Board atomically retains one admission per child in
`.cascade/supersession-admissions/` at the tracking root. Its content-derived
request ID binds both tiers and IDs, the document owner, exact revisions,
reason, authority and references. The typed result exposes admission, fence
and cleanup state independently. Consumers read the generation through
[`read_supersession_admission`](supersession.py). The
[Watchdog dispatch fence](../watchdog/DESIGN.md#direct-child-supersession-dispatch)
uses that reader while holding the same lock. An unreadable admission prevents
dispatch until reconciliation.

```mermaid
flowchart TD
    Request[Scoped request] --> Lock[Resolve direct owners under lifecycle lock]
    Lock --> Check{Exact authority and unstarted work?}
    Check -->|No| Refusal[Preserve work and report prerequisite]
    Check -->|Yes| Record[Persist the exact generation]
    Record --> Cancel[Enter checkpointed cancellation with that generation]
    Record --> Fence[Refuse subsequent dispatch]
    Cancel -->|interrupted| Retry[Rejoin matching admission and resume]
    Retry --> Cancel
```

The [Board Code view](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
(`cascade-board-code`) links admission, readback, typed outcome and
[`cancel_work_item`](../cancellation.py). The existing cancellation service
owns teardown and feedback. Admission supplies no implementation credit.
[Real Git tests](../../tests/board/test_child_supersession.py) exercise both tiers,
an interruption before teardown, concurrent direct dispatch and exact replay.
