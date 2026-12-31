# Board design

Purpose: make Markdown work documents and directory columns canonical lifecycle state. Interfaces are `WorkDoc`/`WorkMeta`, parse/validate, board stores, moves, indexing, and hierarchical ID allocation. Owns `REQ-BOARD-001` (filesystem state is authoritative) and `DEC-BOARD-001` (folder/frontmatter mismatches fail closed).

Evidence: source and test references are linked from the provider-neutral preference and lifecycle sections below.

Known gaps: preference declarations are absent from the pinned Code contract and require exact-lineage reconstruction before publication.

Physical board inventory excludes generated `feat_*.diff.md` files directly under `docs/epics/2_active/_amendments/`. File-type and symlink checks still apply there.

Implementation: [types](types.py), [parser](parse.py), [schema validation](validate.py),
[store](store.py) and [ID allocation](work_ids.py). Verification is in
[board tests](../../tests/board/) and the
[physical publication safeguards](../../tests/test_review_publication_safeguards.py).

## Task assignments

**REQ-BOARD-ASSIGNMENT-001**. [Validation](validate.py) checks Task metadata,
identity, placement and dependencies independently of Markdown headings.
Epic and Feature plans retain their section contracts.

**DEC-BOARD-ASSIGNMENT-001**. The board accepts free-form Task prose because
a section title cannot establish whether an assignment is actionable. The
[Feature team](../feature/DESIGN.md#writing-and-clarifying-assignments)
interprets intent. Explicit scope restrictions still apply through the
[Task guard](../task/guard.py). See [Task creation tests](../../tests/feature/test_mint.py).

## Board change notifications

[Invalidating the merged board](../workspace/integration_worktree.py) signals
[local subscribers](../board_changes.py) after dropping cached views. This
includes recovery after a failed commit. A notification means the previous
view may be stale. The [War Room](../war_room/DESIGN.md#local-progress-and-long-running-closeout)
re-reads canonical state before changing controls. [HTTP tests](../../tests/war_room/test_http_read.py)
cover multiple subscribers and bounded capacity.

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

For a scan-driven move, [move_doc](store.py) accepts `expected_path`.
Under the process lock it compares that path with the current document in
the resolved checkout before writing. A mismatch raises `SchemaError`
without a rename or commit. This covers both an inherited copy with the same
ID and a concurrent column change. See the [owner regression](../../tests/workspace/test_integration_worktrees.py).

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

`REQ-BOARD-EVIDENCE-001` — Live scans and pinned checkout proofs must
agree on which Markdown files represent cards. A proposal named after a
Feature must not create a duplicate card or mask a malformed one.

`DEC-BOARD-EVIDENCE-001` — The physical scanner and pinned closeout reader share
[`is_board_evidence`](parse.py). Prose Markdown directly under
`docs/epics/2_active/_planning` or `docs/features/2_active/_planning` and
Epic amendment diffs at
`docs/epics/2_active/_amendments/feat_*.diff.md` beginning with
`<!-- Amendment: ` are evidence. The pinned predecessor lookup
uses the same rule when a proposal name starts with a Feature ID. Frontmatter-bearing planning
files, unmarked amendment diffs, and nonregular entries still undergo validation.

```mermaid
flowchart TD
    Candidate[Exact candidate root] --> Walk[Walk physical tier directories without following symlinks]
    Walk -->|readable regular Markdown| Evidence{Reserved planning prose or marked amendment diff?}
    Evidence -->|yes| Skip[Exclude from card index]
    Evidence -->|no| Parse[Parse card]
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

For automated Git repositories, [read_doc](store.py) uses the projected
checkout so a retained operator copy cannot hide a live plan. Without a Git
repository, ordinary document reads stay on the physical board and require
no worktree lookup.

[introduced_at](gitutil.py) reads the newest addition or rename of a path
at HEAD by default. A caller with a verified original publication commit can
query the same path at that revision without switching the checkout.
[Dispatch authority](../watchdog/DESIGN.md#dispatch-authority-after-publication)
owns the decision to use the earlier timestamp.

## Safe frontmatter scan performance

Worktree board scans may read thousands of records during a cold War Room request. Identical YAML headers across checkouts share a bounded decoder cache of 2,048 entries. Headers over 16,384 characters bypass that cache. Each document still validates its own filename and receives independent mutable metadata.
Use the available libyaml `CSafeLoader`, falling back to Python `SafeLoader`, with
unchanged schema parsing and safe-constructor restrictions. No loader may construct
Python objects from a work document. The process caches parsed metadata for up to
32,768 document paths across registered worktrees, evicting the least recently used entry at capacity. Each
scan uses one `lstat` per file to exclude links and check device, inode, size, modification time and change time before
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
[`move_doc`](store.py) uses the exact mutation-owner resolver. Its explicit
physical-root mode is limited to synchronizing an intentional retained copy
after the authoritative owner has already completed the same lifecycle move;
the caller selects that copy from a physical board scan. Manual/offline
activation may still use its pointer workflow.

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

`REQ-BOARD-CANCEL-001`. The child document records the cancellation reason,
timestamp, any supersession request, and cleanup checkpoint. Feature-to-Task and
Epic-to-Feature cancellation resolve the direct child and the surviving parent
from the registered lifecycle owner while holding the tracking lifecycle lock.
A split repository stores the documents in tracking and resolves execution
artifacts in the product repository.

`DEC-BOARD-CANCEL-001`. Board owns cancellation and disposition. The child
document holds the cleanup checkpoint and the parent document holds the feedback.
Workspace owns registered Git teardown and the shared operator decision ledger.
The recorded request and checkpoint jointly identify a scoped teardown retry.
A refused dispatch can leave eligibility observations without starting an attempt.
Those observations alone do not prevent replacement of an unstarted child.
Historical lookups match the complete filename ID so hierarchical successors
cannot be confused with a legacy Task sharing their prefix.
A live Task execution lease preserves its checkout and branch. Refuse a changed
checkout, child generation, reason or parent lineage. An
interruption after terminal cleanup re-enters at feedback and leaves the
original cancellation time and reason intact. When teardown transfers an owning
parent checkout, the surviving documents retain the original branch tip in a
private Git history ref. It supplies provenance after the source checkout is
removed.

| Entry point | Contract |
|---|---|
| [cancel_work_item](../cancellation.py) | Persists the owned checkpoint, calls Workspace teardown and verifies the surviving terminal record. A feedback hold is separate from cleanup completion. |
| [read_canonical_lifecycle_doc](supersession.py) | Checks the registered physical destination, direct lineage, lifecycle column and committed bytes. |
| [record_parent_cancellation_feedback](../cancellation_feedback.py) | Rechecks terminal child identity and commits one parent entry. A retained source must have committed feedback and matching cleanup evidence. Keep its physical path and revision, and preserve the source record. Duplicate, divergent and unproved copies hold. |
| [choose_cancellation_disposition](../cancellation_feedback.py) | Applies the exact saved operator answer. The binding covers the parent plan, owner, cleanup, provenance and any scoped replacement. Identical replay keeps the original answer and time. |
| [cancellation_dispatch_gated](../cancellation_feedback.py) | Holds missing, incomplete and unproved records. Reduced scope requires matching disposition evidence. Replacement admits the bound child while unrelated dispatch waits for accepted delivery. Parent cancellation holds until independent proof. |

```mermaid
flowchart TD
    Identity[Resolve canonical child and request] --> Checkpoint[Persist cancelling checkpoint]
    Checkpoint --> Teardown[Resume owned cleanup]
    Teardown -->|interrupted or dirty| Checkpoint
    Teardown -->|complete| Terminal[Persist cancelled child]
    Terminal --> Feedback[Resolve surviving owner and reconcile feedback]
    Feedback -->|interrupted| Terminal
    Feedback -->|ambiguous or stale| Hold[Keep dispatch and closeout held]
    Feedback -->|proved| Decision[Publish the evidence-bound operator request]
    Decision -->|matching authenticated answer| Disposition[Commit one disposition]
    Disposition -->|cancel parent| Checkpoint
    Disposition -->|replace and replan| Proof[Require independent replacement acceptance]
```

The [Board Code view](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
`cascade-board-code` is reachable from the supervisor components. The [War Room
decision interface](../war_room/DESIGN.md#cancellation-evidence-and-answers)
presents the same evidence. [Boss closeout](../boss/DESIGN.md#child-completion-evidence)
consumes cleanup and disposition alongside independent delivery evidence.
[Real Git tests](../../tests/board/test_child_supersession.py) cover restart,
retained copies, split roots and owner refusal. [Feedback tests](../../tests/test_cancellation_feedback.py)
cover answer replay and pending disposition.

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
