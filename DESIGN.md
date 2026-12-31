# CascadeCode Design

A 3-tier, artifact-driven multi-agent engineering system.

CascadeCode organizes work the way a mature engineering organization does: **Epic (Strategic) → Feature (Tactical) → Task (Execution)**. Planning agents never share a chat room. They negotiate through markdown artifacts and narrow LangGraph queues. Coding agents never see the strategy debate — they receive a sealed task spec, commit one bounded change to the Feature branch, and disappear.

This keeps architecture from collapsing into implementation detail, and it keeps ephemeral SWE agents from building against a flawed interface.

---

## 1. Problem

Single-agent coding loops fail in two opposite ways:

1. **Too high.** The agent debates architecture while you need a kernel written.
2. **Too low.** The agent starts writing code against an interface that is still wrong.

A flat todo list cannot express this. A single chat window cannot isolate it. CascadeCode treats the filesystem as a Kanban board and each tier as a separately scoped LangGraph subgraph with its own lifetime, tools, and context window.

---

## 2. Goals

- `REQ-ROOT-001` — **Hierarchy over chatter.** Epic, Feature, and Task are first-class work objects with parent/child links, not tags on a flat ticket.
- `REQ-ROOT-002` — **Filesystem is the board.** Moving a `.md` file is a state transition. Agents and the UI both watch directories.
- `REQ-ROOT-003` — **Artifact-driven messaging.** Tiers do not share transcripts. They communicate through document diffs and typed queue messages.
- `REQ-ROOT-004` — **Human is mobile across persisting teams.** Default home is the Epic War Room, but the operator can drop into any live Epic or Feature team, comment on that team's design, and read why decisions were locked. Task teams stay ephemeral.
- `REQ-ROOT-005` — **Decisions outlive the chat.** Every persisting team keeps an append-only decision log on its `.md`. Dropping in later still answers "why," even if the transcript is gone.
- `REQ-ROOT-006` — **Context isolation.** Agents only load the documents and messages required for their tier. The human may attach to several graphs; those graphs still cannot see each other.
- `REQ-ROOT-007` — **Upward negotiation.** A Feature may not silently violate Epic constraints. It must propose an amendment and wait.
- `REQ-ROOT-008` — **Approval boundaries, automatic execution.** The human approves a brief by merging its MR, activates the resulting backlog epic, and reviews feature MRs. The watchdog automatically starts eligible Feature and Task teams between those boundaries.
- `REQ-ROOT-009` — **Forge-backed review.** The runtime stays local, while GitHub or GitLab holds brief approvals, draft feature reviews, and reviewer discussion. Cascade uses the operator's authenticated `gh` or `glab` session.

- `REQ-ROOT-010` — **Inspectable implementation architecture.** The pinned Structurizr validator checks the integrated workspace, including declaration order for relationships across components. Operators can follow authored system, container and component views into integrated Structurizr code views, then inspect source from the same pinned revision. Navigation and source behavior are owned by [War Room](cascade/war_room/DESIGN.md#integrated-c4-exploration-and-source-inspection); model, rendering and identity guarantees are owned by [Workspace](cascade/workspace/DESIGN.md#c4-code-model-and-rendering-contract).

- `REQ-ROOT-VISUAL-CONTEXT-001` — Visual guidance for an interface has an explicit product-side owner and input path. Architecture requirements and decisions retain their mapped design owners in colocated and separate tracking layouts. Changes to architecture documents follow the revision-pinned proposal and approval flow.
- `DEC-ROOT-VISUAL-CONTEXT-001` — Reserve hierarchical `DESIGN.md` files for architecture. An interface's visual specification links to its owning design. A tool that infers context from a conventional filename can otherwise read or replace the wrong document. UI review evidence belongs in revision-bound work records. [Task playbook lifecycle](cascade/task/DESIGN.md#scoped-playbooks-at-boot)

- `REQ-ROOT-011` — **Inspectable committed proposals.** Operators must be able to read the selected plan and reach its comment threads while a comparison is pending or unavailable. They can compare plans and changed designs by module against the registered planning base, and inspect a single diagram of current project architecture and the proposed additions, removals and edits. Previews preserve committed evidence and local viewing position across refreshes; publication, approval and accepted lineage remain separate. Detailed requirements and decisions belong to [War Room](cascade/war_room/DESIGN.md#committed-planning-comparisons-and-project-previews) and [Workspace](cascade/workspace/DESIGN.md#server-resolved-preview-snapshots).

Non-goals for v1:

- Multi-user auth / hosted SaaS / any remote UI
- Hosted agent runtimes or cloud checkpointers
- Automatic merging of feature MRs without normal repository review/merge policy
- Cross-repo orchestration (one `cascade up` supervises a single git root; see §9.4)

---

## 2.1 Product workflow

The War Room begins with **Create brief**, not a pre-existing board card. The
form captures intent, success criteria, constraints, an exact five-role map of
provider-neutral model size and optional reasoning preferences, and one
team-wide Flex preference. Bounded defaults prefill the form without provider
discovery. Existing concrete provider/model briefs remain editable through a
separate compatibility path and are not silently converted.

Submitting a brief creates `cascade/brief/epic_NNN`, commits the new backlog Epic document, pushes that brief branch, and opens a GitHub PR or GitLab MR with `cascade/brief/epic_NNN` as the source and `main` as the target (the resolved product trunk). The response contains the review URL. The brief does not appear in the local backlog until that change is merged.

When automation is enabled, `cascade up` polls the configured remote product trunk every `automation.poll_seconds` (default 15 seconds), fetches through normal Git operations, and atomically refreshes a read-only backlog snapshot under `.cascade/backlog_snapshot` without checking out, merging, or resetting the operator trunk. The War Room **Pull main** button uses the same refresh path. Newly merged remote briefs appear in the supervisor board from that snapshot; epic activation cuts integration branches from the fetched revision recorded in snapshot provenance. Refresh failure retains the last valid snapshot. This path never pushes `main`, `master`, a Feature branch, or any other branch. When automation is disabled, **Pull main** keeps the prior behavior: fetch plus fast-forward on the checked-out product trunk only, refusing a non-trunk checkout or non-fast-forward update.

```mermaid
flowchart LR
  FORM[Create brief] --> BRANCH[brief branch + commit]
  BRANCH --> MR[Brief MR]
  MR -->|human merges| POLL[War Room pulls trunk]
  POLL --> BACKLOG[Epic backlog]
  BACKLOG -->|human activates| EPIC[Epic Team plans]
  EPIC -->|human approves plan| FEATURES[Features dispatched in dependency order]
  FEATURES --> TASKS[Tasks planned and automatically dispatched]
  TASKS --> COMMITS[Task commits merged to feature branch]
  COMMITS --> DRAFT[Draft feature MR]
  DRAFT -->|review comment| TEAM[Feature Team + fixer tasks]
  TEAM --> DRAFT
  DRAFT -->|current acceptance and intended Epic integration proved| CLOSE[Feature closes; Epic continues]
```

At activation the operator confirms a provider, role-specific models and
reasoning, and a team Flex setting. The [activation transaction](cascade/watchdog/dispatch.py)
validates and saves those choices before work starts. [War Room](cascade/war_room/DESIGN.md#local-progress-and-long-running-closeout)
requests fresh state after lifecycle actions and listens for local worker
changes. The board distinguishes active checks, blocked delivery and idle work.
Upgrade verification and permission to work are separate supervisor facts.
A healthy local launch without an upgrade requires no operator action.

After activation the Epic Team starts planning immediately. Its Feature documents remain queued until the human selects **Approve plan** on the active Epic. The Epic document records `plan_approved_at`; each included Feature records `approved_at` and a matching receipt in the tracking repository’s `.cascade/feature_approvals.json`. A human may separately approve reviewed Feature scope while a known, legally incomplete predecessor keeps execution waiting; unknown, cancelled, missing, or structurally invalid dependency evidence refuses before either durable approval fact is written. Approval triggers the existing dependency-ordered reconciliation path. Execution still requires current approval evidence and all dispatch gates. See [approval authority](cascade/DESIGN.md#feature-approval-authority) and [approval evidence](cascade/feature/DESIGN.md#approval-evidence-and-readiness).

### Software dependency review and approval

`REQ-ROOT-DEPENDENCY-001` — **Review new software requirements before plan approval.** The default dependency overview presents only newly required direct and transitive packages relative to the pinned, resolved requirements of the target project, including replacements at a different selected version or distribution. Each review item identifies the exact release, package licences, associated datasets and their licensing/provenance when known, and available source, integrity and security evidence. Unknown or unassessed evidence is explicit; the overview is not a legal or security clearance. Unchanged baseline packages are omitted. A confirmed empty delta (or explicit no-dependency declaration) with no outstanding action has no dependency package panel; incomplete or stale evidence and unresolved prerequisites remain visible and actionable.

The overview is informational, not installation authority. Read-only verification of existing installations needs no installation approval. Before setup mutation, the human must separately authorize the exact applicable canonical binding, including version, source, integrity, target environment, scope, destination, operation and cleanup; those details must be inspectable before consent. Plan approval remains a separate human decision subject to the existing declaration and readiness gates. A displayed package row, absent panel, or plan approval does not authorize installation or waive a failed check.

The [Epic software dependency contract](cascade/epic/DESIGN.md#software-dependency-verification-and-bootstrap) owns verified dependency evidence and setup authority; its [resolved review companion](cascade/epic/DESIGN.md#resolved-dependency-review-evidence) retains the pinned baseline and proposed closure independently of installation; the [War Room dependency contract](cascade/war_room/DESIGN.md#software-dependency-retry) owns presentation and action delivery. When an Epic planning role finishes with an outstanding software dependency declaration, the War Room preserves its explanation and points the operator to Dependencies. Provider failures produce a separate, bounded diagnostic.

Verification locations: [Epic dependency tests](tests/epic/) and [War Room dependency review and action tests](tests/war_room/test_dependency_review_ui.py) / [HTTP actions](tests/war_room/test_dependency_actions_api.py). Delivery evidence must establish the resolved delta, metadata, empty/incomplete presentation and exact approval boundary together.

### Feature delivery and automation

#### Delivery evidence boundaries

`REQ-ROOT-DELIVERY-001` — Task admission, committed validation, integration,
Feature review and publication each require evidence for their own boundary.
An execution timer, a blocked admission record, a rendered architecture artifact
or a War Room summary does not grant the next boundary's authority. A resumed
operation checks its current owner, source and target revisions, policy and
required acceptance evidence before advancing. The [shared delivery contract](cascade/DESIGN.md#delivery-and-review-boundaries)
owns review interfaces; [Task](cascade/task/DESIGN.md#durable-delivery-collaborators),
[Watchdog](cascade/watchdog/DESIGN.md#task-planning-evidence-recovery),
[Feature](cascade/feature/DESIGN.md#delegated-task-delivery-ownership) and
[Workspace](cascade/workspace/DESIGN.md#c4-code-model-and-rendering-contract)
own their local evidence and failure gates.

`DEC-ROOT-DELIVERY-001` — Keep execution and recovery receipts in the existing
repository-owned ledgers and checkpoints. The supervisor remains the admission
and restart owner; the War Room reads canonical projections. This gives one
authoritative path for replay while retaining the existing Git, forge and local
renderer boundaries. The [landscape, context, container, supervisor and team views](architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
show those boundaries. Their focused `cascade-watchdog-code`,
`cascade-task-code`, `cascade-feature-code`, `cascade-workspace-code` and
`cascade-dashboard-code` views link to the implementation entry points.

```mermaid
sequenceDiagram
    participant W as Watchdog
    participant T as Task execution ledger
    participant F as Feature integration
    participant R as Review and forge
    participant U as War Room
    W->>T: Check current admission; record a refusal or queue work
    T->>T: Bind validation to committed source and base
    T->>F: Hand off a validated delivery action
    F->>R: Prepare candidate and request review
    R-->>F: Return exact review and check evidence
    U->>T: Read execution and refusal projection
    U->>F: Read delivery and review projection
    Note over W,R: Restart replays persisted actions and rechecks authority
```

The current admission entry point is
[`_dispatch_task`](cascade/watchdog/dispatch.py); it records a distinct
pre-dispatch refusal through
[`_record_task_planning_wait`](cascade/watchdog/dispatch.py).
[`execution_view`](cascade/task/execution.py) reads the Task ledger and
[`prepare_feature_publication`](cascade/feature/publication.py) checks the
Feature checkout and completed Task history. The review path uses
[`materialize_exact_merge_candidate`](cascade/review_validation.py) for an
observed source and target pair. [War Room board projection](cascade/war_room/serialize.py)
consumes those records for operator inspection. A missing approval, changed
revision, dirty checkout, incomplete validation or interrupted operation
remains a recorded wait or refusal until its owning path supplies current
evidence; displaying it does not retry the operation.

The test-only [delivery component](architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
uses the [disposable lifecycle fixture](tests/lifecycle/conftest.py) and
[scripted journey](tests/lifecycle/test_approval_to_rollup_scenario.py).
The fixture seeds local Git repositories and board state; the scripted SWE
commits and validates through production Task tools, while the review helper
observes a simulated forge merge and the scenario checks production rollup.
Git refs, board documents, execution ledgers and review records provide the
persistent evidence. A restarted reconciliation rereads those stores and must
not dispatch or complete the same work twice. Refusal checks leave the current
owner and revision pins intact until the relevant prerequisite is current.
The [capture helper](tests/lifecycle/test_delivery_capture.py) records direct wall
intervals and stage provenance. Missing authorization leaves delivery times unknown.
Scripted controls stay excluded even when their ledger assertions pass. The helper checks caller-supplied values against manifest pins.
Callers verify observation provenance and compare the two sides.
The component's native `cascade-delivery-code` view binds these test entry
points to their source declarations; the test fixture grants no production
approval or independent review authority.

Verification locations: [dispatch](tests/watchdog/test_dispatch.py),
[execution ledger](tests/task/test_execution.py),
[Feature publication](tests/feature/test_publication.py),
[exact review safeguards](tests/test_review_publication_safeguards.py),
[C4 rendering](tests/workspace/test_c4_render.py) and the
[scripted delivery journey](tests/lifecycle/test_approval_to_rollup_scenario.py).
These tests cover their current boundaries; a changed reuse or acceptance rule
needs its own exact-input and failure/restart evidence before delivery.

Feature completion first pushes the target `epic/{epic_id}` branch and source
`feat/{feature_id}` branch, then opens a draft MR from `feat/{feature_id}` to
`epic/{epic_id}` when the configured forge CLI is available. It does not push
`main`. The watchdog polls tracked MRs. New review comments become
`MergeRequestComment` events for the persistent Feature Team, including the MR
URL and comment identity. The team evaluates the comment against the whole
Feature plan, mints fixer Tasks when code must change, and can answer through
`reply_merge_request_comment`. Exact current-generation review acceptance and
independent integration proof on the intended Epic branch release the Feature
closeout gate and inform the Epic Team.

A completed-path Feature can still have an open review, so its Feature ID,
original review, checkout, branch, queue and checkpoint remain registered.
On the next successful forge poll and board refresh, a Feature staged in
Completed appears there when its review has merged into the Epic target. The
board can show “Merged · verification pending” even when the forge reports a
different source head from the one recorded at publication. Open reviews,
reviews closed without merge, and merges awaiting upstream integration keep
the staged Feature in Active. Only verified delivery releases dependent work.
When the source advanced outside Cascade, the original generation and pins stay
immutable while a bounded append-only observation records the actual merged
source, merge/first-parent/tree identities and reachability evidence. This is
neither repair execution nor accepted delivery. A never-authorized repair can
be retained as `superseded_unexecuted` only through the parent/human lifecycle
fence; that disposition emits no authority and keeps admission, execution and
verification false.
Ordinary and startup queue delivery use the same read-only delivery projection:
idle polls and generic messages advance the durable cursor without a role turn,
while an admitted repair or interrupted checkpoint resumes the same graph under
its existing writer lock. Current review health checks route failed required
checks, actionable feedback and confirmed conflicts through the same admitted
repair owner, but first persist a bounded normalized observation in the canonical
review registry. A native stacked-review retarget to its accountable Epic
refreshes the current open target against the same observed source and review
generation. Conflict repair keeps the observed remote pair separate from pinned
clean local owner heads, accepting local descendants without discarding owner
commits. A changed observation can replace an unadmitted stale wait, not an
authorized writer or claimed budget. A failed persistence step remains an evidence-unavailable wait
and cannot enqueue repair; browser and delivery reads use the persisted observation
without polling the forge. Passive Board, Feature-room and open-review reads share
one projection that preserves exact bounded check identities and generations,
caps detail at twenty sorted rows with an omitted count, and turns malformed,
oversized or legacy evidence into an unavailable refresh prerequisite. Those
reads do not rewrite the registry or action ledger. A green source check and a merged review do not
establish the later target integration's CI or the operator checkout's sync
state. A scoped repair can publish before it is verified, but only through the
exact candidate gate and an atomic publication receipt naming the repair action
and generation. Neither a merged PR nor a completed board document releases
Feature or Epic closeout and retirement while that repair remains unverified.
Without a
recognized/authenticated forge CLI, Cascade retains the local merge path for
offline workspaces.

Configuration:

```toml
[automation]
enabled = true
poll_seconds = 15
remote = "origin"

[automation.health_audit]
enabled = true
interval = "30m"
```

`cascade init` enables automation for new workspaces. Existing workspaces without an `[automation]` table retain their manual lifecycle until they opt in. Setting `automation.enabled = false` restores manual dispatch and task-merge controls for recovery or debugging.

Health audits are enabled by default, including in existing manual workspaces, and
`automation.health_audit.enabled` controls them independently of
`automation.enabled`. The interval is a positive integer plus `s`, `m`, `h`, or
`d`, bounded from `1m` through `24h` inclusive. This audit schedule is also
independent of the legacy `[supervisor_health].sweep_seconds` direct-report sweep.
Both paths may observe the same unhealthy work, but repair converges through the
existing generation-aware incident reservations and claims rather than starting
duplicate recovery.

### 2.2 Health audit operations

#### Audit projection contract

`REQ-ROOT-AUDIT-001` — Supervisor-produced evidence and dashboard reads have
separate responsibilities. This root design owns their shared contract; local
behavior belongs to the [Watchdog design](cascade/watchdog/DESIGN.md) and
[War Room design](cascade/war_room/DESIGN.md).

The existing audit lane owns bounded reassessment and atomically publishes
versioned current-incident, coverage and history projections. The War Room GET
path reads bounded projection/index pages without lifecycle, Git or provider
probes and without mutating audit state. Snapshot epochs bind pagination;
missing, corrupt, incompatible or expired evidence is explicitly pending or
unknown. An empty verified-incident list with incomplete coverage must not
claim health. Raw recovery ledgers and stable source references are retained.

`REQ-ROOT-AUDIT-002` — Persist fair rotation across restarts, coalesce work/root observations, and
reserve at least one in four admitted checks for historical unresolved work
when both candidate pools are nonempty. Advance past timed-out candidates.
Initial ceilings are 100 candidates and 60 seconds per pass, with at most two
seconds per candidate. Freshness expires after two configured audit intervals
plus one pass allowance. Dashboard pages default to 50 rows, cap at 100, and
read at most 1 MiB of source bytes with at most 256 KiB serialized responses.
Verification must demonstrate enforcement, safe large-record references,
and representative 10,000-attempt performance evidence.

`REQ-ROOT-AUDIT-003` — Current incidents and resolution require fresh authoritative evidence for the
relevant generation and obligation, including publication after work completes.
Cached projections never authorize recovery. Legacy rows lacking unambiguous
modern incident identity remain historical/unverifiable with provenance;
reported fixes and acknowledgements remain follow-up evidence. Existing
repair, investigation, manual admission and human approval gates still apply.

`DEC-ROOT-AUDIT-001` — The audit lane owns reassessment; War Room consumes
derived local evidence. Keeping these responsibilities within the existing
Watchdog and War Room components avoids a second scheduler or recovery owner.
The [container and supervisor component views](architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
describe this boundary; the [model source](architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/model.dsl)
is authoritative.

Verification locations: [audit tests](tests/watchdog/) cover production and
authority; [War Room tests](tests/war_room/) cover consumption. These locations
alone do not establish conformance to `REQ-ROOT-AUDIT-001` through
`REQ-ROOT-AUDIT-003`: bounded producer/consumer integration, large-ledger
performance and live behavior require inspectable evidence at the tested revision.

The health audit is a supervisor safety net, not another lifecycle owner. It
observes canonical board and recovery state, proves a concrete incident, and
then hands an exact-generation request to an existing owner operation. It does
not infer work from its cursor or from the passage of time.

#### Periodic delivery checks

`REQ-ROOT-CHECK-001` — A periodic delivery check must classify fresh evidence
as healthy, actionable failure, passive wait or unavailable. For open reviews,
the obligations include both project-declared mandatory checks and known forge
requirements. An explicitly empty forge policy leaves project requirements in
force. A current mandatory failure requires action even while approval is
pending. An unknown policy or a stale run cannot establish success.

`DEC-ROOT-CHECK-001` — Use deterministic observation and independent recheck for
both review failures and unfinished team handoffs. A confirmed failure warrants
one durable request to the accountable owner for the material evidence generation.
The request must identify the obligation, evidence, permitted repair and success
predicate. Repeated polls and restart must reuse its claim and finite budget.
This keeps routine checks free of provider turns and lets the supervisor verify
the outcome even when an owner stops after publishing a partial repair.
[Watchdog](cascade/watchdog/DESIGN.md) owns observation and recheck. The
[team handoff](cascade/DESIGN.md#team-execution) owns scoped delivery.

`REQ-ROOT-CHECK-002` — Before Epic review publication or finalization, and again
after remote merge, synchronization checks must distinguish proven system-owned
changes from operator, mixed or unknown work. A blocked checkout must preserve
commits and files and identify the observed heads, affected paths and action
needed from the owner. Remote acceptance and local synchronization require
separate evidence before closeout. See [Workspace synchronization](cascade/workspace/DESIGN.md#remote-trunk-inspection-and-synchronization)
and [Boss closeout](cascade/boss/DESIGN.md).

Verification requires tracing a mandatory failure through owner dispatch to a
fresh passing run on the original review, and tracing an accepted remote merge
with mixed local changes through preservation and explicit reconciliation.
The [review recovery scenarios](tests/test_review_recovery_journey.py) and
[Boss tests](tests/boss/) cover the adjoining review and closeout paths.

#### Configuration

`[automation.health_audit]` accepts these keys:

| Key | Type and default | Bounds and effect |
|---|---|---|
| `enabled` | Boolean, `true` | Controls periodic audit admission only. It is independent of `automation.enabled` and `[supervisor_health].sweep_seconds`. |
| `interval` | Duration string, `"30m"` | One positive whole-number value followed immediately by `s`, `m`, `h`, or `d`; the converted value must be from 60 through 86,400 seconds inclusive. |

Examples of valid intervals are `"60s"`, `"15m"`, `"2h"`, and `"1d"`.
Values such as `"30"`, `"1.5h"`, `"0m"`, `"-5m"`, `"59s"`, and `"25h"`
are rejected with an audit configuration error. An invalid audit setting keeps
the periodic audit unavailable but does not bring down unrelated supervisor
delivery.
Set `enabled = false` to stop scheduled passes; authenticated manual passes
remain available.

#### Lane, coverage, and pass bounds

The supervisor starts one health-audit lane per canonical product workspace,
separate from fetch polling, review polling, the ordinary watchdog/maintenance
chain, and model execution. A cross-process workspace claim prevents overlapping
passes. Duplicate manual requests, concurrent scheduled admission, and parent
recovery converge on that same claim and the same incident reservations.
Restart restores the next deadline from the receipt, admits at most one overdue
pass, and then schedules with a monotonic clock. A manual pass does not move the
periodic deadline.

Each pass fairly rotates among Task, Feature, and Epic candidates and covers:

- every nonterminal work item;
- completed work whose document update date is in the current seven-day window;
- older completed work still named by an unresolved action, review,
  reconciliation, cleanup, or registered-worktree reference.

The selection cursor is opaque and only provides fair continuation. A pass may
inspect at most 100 work items and may spend at most 60 seconds across selection,
observation, and coordination. Git, subprocess, and network I/O on this path are
bounded by the remaining pass time and support cancellation. A partial page
that finishes within the bounds is a completed pass and advances the cursor;
a failed, cancelled, busy, or timed-out pass does not falsely advance the last
completed time. Long recovery or model work is handed to existing supervised
workers after audit and lifecycle locks have been released.

#### Authority, retry, and escalation

Observation alone grants no mutation authority. The `health_auditor` role has
an incident-scoped allowlist of existing lifecycle operations, not the tools of
an owning Task, Feature, or Epic team. Before a repair is accepted, Cascade
requires the expected tier and failure class, accountable owner, required
evidence, reachable action/worktree and durable result path. It then re-reads
canonical state under the lifecycle lock and binds the request to the exact
authoritative generation and a finite claim token.

The auditor cannot bypass approval, review/comment, dependency, credential,
permission, installation, destructive-Git, force-push, or semantic-decision
gates. It cannot broaden a repair beyond the registered capability. A missing
or denied capability fails closed: the incident remains visible with its owner,
evidence, reason, and precise resume action, and is automatically reconsidered
later. Operators should satisfy the named gate or restore the named capability,
not edit the audit receipt or force a lifecycle transition.

Retries are generation-aware. Success suppresses another attempt only for the
same authoritative generation. A claimed, failed, timed-out, or unavailable
attempt remains subject to its finite attempt bound and claim/reassessment
cooldown; it becomes eligible again only after that deadline. Changed canonical
evidence produces a new generation and a fresh evaluation. If the displayed
resume action requires a human decision or the attempt bound is exhausted,
escalate to the concrete accountable owner shown in the War Room. An incident
must show a delivered request, acknowledgement, or result; “investigating” by
itself is not a recovery state.

#### Healthy-run silence

In an already healthy workspace, the only durable audit write is the atomic,
compact receipt and continuation cursor at
`.cascade/health_audit/receipt.json`. The entire `.cascade/` runtime directory is
Git-ignored, and this receipt is outside board and queue inputs. It records only
the last completed time, next scheduled time, interval, duration, aggregate
counts, and opaque next cursor. The receipt cannot dispatch, merge, retry, or
otherwise trigger work.

Consequently, a healthy pass performs **no** lifecycle mutation or document
timestamp rewrite, starts no model turn, emits no event, toast, chat message, or
notification, makes no Git change, and makes no success-only external API call.
It does not rewrite a Task, Feature, or Epic merely to say that it was checked.
Incident reservations/results and `.cascade/health_audit/failure.json` are
unhealthy-run evidence, not healthy receipts.

#### Manual run and troubleshooting

Use **Run health audit now** in the War Room to request an authenticated manual
pass. The response is either admitted or coalesced with an already pending or
running pass. This control works when periodic audits are disabled, does not
change their configured interval or next deadline, and does not bypass any
repair gate.

For diagnosis, compare the War Room's last/next timestamps and active incidents
with `.cascade/health_audit/receipt.json`. If the last completed time does not
advance, inspect `.cascade/health_audit/failure.json`: its `code`, `message`,
candidate/cursor context, `retry_seconds`, and `next_action` distinguish bounded
I/O or unavailable evidence from another pass failure. If there is no failure
record, another process may hold the workspace claim or the request may have
coalesced with an in-flight pass. Check `cascade.toml` first for an invalid or
disabled setting.
Then follow the incident's exact resume action, confirm the accountable owner
and human gates, and request one manual pass. Do not delete recovery ledgers,
edit the opaque cursor, repeatedly click the control, or restart unrelated
delivery to defeat a cooldown; the supervisor coalesces requests and
automatically re-evaluates eligible generations.

---

## 3. The 3-Tier Directory Structure

```
/docs
├── /epics       # strategic: macro-architecture, cross-module constraints
│   ├── /1_backlog
│   ├── /2_active
│   └── /3_completed
├── /features    # tactical: data structures, API contracts, logic flow
│   ├── /1_backlog
│   ├── /2_active
│   └── /3_completed
└── /tasks       # execution: one bounded commit-sized unit of work
    ├── /1_backlog
    ├── /2_active
    └── /3_completed
```

Directory membership **is** status. Agents must not invent a parallel status store that can drift from the board. In-document frontmatter carries metadata (parent links, readiness, owners); the folder carries lifecycle.

| Folder | Meaning |
|---|---|
| `1_backlog` | Accepted as work, not yet staffed |
| `2_active` | A team is live against this document |
| `3_completed` | Done; children complete (Epic/Feature) or commit merged to its Feature branch (Task) |

A fourth *logical* state, **ready to plan**, lives in frontmatter (`status: ready_to_plan`) while the file remains in `1_backlog`. Moving to `2_active` is what boots the team. Who may flip those bits is restricted (see §5.0).

```
backlog ──(authorized principal marks ready_to_plan)──► ready to plan
              │
              └──(watchdog boots team, mv to 2_active)──► active
                                                            │
               amendment / blocked ──► still in 2_active, status: blocked
                                                            │
                    all children done / local branch merged ──► 3_completed
```

---

## 4. Document Contract

Every work object is a single Markdown file with YAML frontmatter. Filenames are stable IDs.

```
epic_001_core_pipeline.md
feat_001_usd_lod_schema.md
task_001_splat_partition_node.md
```

IDs are allocated by the creating tier (Epic Team mints feature IDs; Feature Team mints task IDs). Never rename an ID; retitle in frontmatter instead.

### 4.1 Shared frontmatter

```yaml
---
id: feat_001
title: OpenUSD LoD spatial partitioning schema
tier: feature                  # epic | feature | task
status: ready_to_plan          # backlog | ready_to_plan | active | blocked | completed
parent: epic_001               # required for feature + task
children: []                   # filled as children are minted
depends_on: []                 # sibling IDs that must be completed before dispatch
owners: [feature_lead, feature_architect]
skills: []                     # tasks: additive SKILL.md paths; empty = SWE + role defaults
parent_rev: null               # git SHA of the parent doc last read (feature + task)
created: 2026-10-09
updated: 2026-10-09
---
```

`depends_on` is required to be listed in both frontmatter and the body's breakdown section. The watchdog will not dispatch a Feature or Task whose dependencies are not all in `3_completed`. Cycles are illegal and fail validation.

`skills` is a list of **in-repo paths** to `SKILL.md` files (Cursor-style playbooks). It is meaningful on Tasks. Empty Task `skills` means the general SWE agent plus default in-repo role philosophy playbooks (frugal engineering, software developer, code reviewer); listed paths are additive specialization on top of those defaults. There is no `stack` enum — a path is the playbook, a label is not. Feature Team may fill `skills` when minting. Human or Boss may add, replace, or clear the list at dispatch; that list is merged with SWE role defaults at boot. A path that is missing or outside the repo fails dispatch (no silent skip).

### 4.2 Epic body (strategic)

An Epic defines **constraints**, not implementations.

Required sections:

1. **Intent** — why this exists, success criteria
2. **Macro-architecture** — module boundaries, pipeline stages
3. **Cross-module constraints** — build system, languages, ABI, memory layout, compatibility
4. **Core dependencies** — mandated tooling (e.g. Bazel, C++/CUDA)
5. **Feature breakdown** — list of child feature IDs (mirrors `children`) and any `depends_on` edges between them
6. **Open questions** — unresolved strategic calls
7. **Decision log** — append-only: choice, rationale, author, date, constraints considered
8. **Amendment log** — accepted/rejected Feature proposals (also mirrored as decision entries)

Epics do **not** contain function signatures, file-level task lists, or test names.

### 4.3 Feature body (tactical)

A Feature is a sealed contract for one domain, derived from its parent Epic.

Required sections:

1. **Parent Epic** — link + the constraints this feature must honor
2. **Scope** — in / out
3. **Data structures** — exact types, layouts, ownership
4. **API contracts** — signatures, error models, versioning
5. **Logic flow** — sequence / state diagrams in mermaid
6. **Task breakdown** — child task IDs, one-sentence purpose, and `depends_on` edges
7. **Risks & upward questions** — items that may require `propose_epic_amendment`
8. **Decision log** — append-only: choice, rationale, author, date, parent Epic constraints honored

Features do **not** contain the implementation of those APIs.

### 4.4 Task body (execution)

A Task is one Merge Request.

Required sections:

1. **Parent Feature** — link (and, transitively, the Epic) plus `parent_rev` git SHA
2. **Depends on** — task IDs that must merge before this one may be dispatched
3. **Acceptance criteria** — testable, reviewable on the local branch
4. **Files likely touched**
5. **Implementation notes** — only what the SWE agent needs
6. **Skills** — same paths as frontmatter `skills` (may be empty)
7. **Test plan**
8. **Out of scope** — explicit, to stop drive-by refactors

The Task agent may read the parent Feature for types and APIs. It may **not** read sibling tasks, Feature comment threads, or the Epic amendment debate. Tasks have no durable team chat; they are not a drop-in target.

### 4.5 Repository design documents

`DESIGN.md` files describe durable code architecture; Epic, Feature, and Task documents retain delivery history. The repository design workflow and copy-ready format live in [`skills/design/SKILL.md`](skills/design/SKILL.md) and [`skills/design/templates/DESIGN.md`](skills/design/templates/DESIGN.md).

Each requirement and decision has one owning design and a stable identifier. A parent owns system goals, cross-cutting constraints, shared contracts, and interfaces between children. A meaningful child directory owns its distinct behavior, state, interfaces, and decisions; the parent links to and summarizes that child without copying its owned detail. Moving ownership updates references in the same change.

This root document owns system goals, cross-cutting constraints and interfaces between repository boundaries. The [package design](cascade/DESIGN.md) and its linked child designs own production behavior under `cascade/`. This root covers executable verification under `tests/`, role and workflow guidance under `skills/` (including the trivial `skills/design/templates/` directory), and work-record infrastructure under `docs/` where no child design claims a distinct boundary. Generated or runtime-only paths such as `cascade.egg-info/`, `__pycache__/`, and `.cascade/` do not own designs and are covered by this root. Each child `DESIGN.md` owns only the boundary and identifiers it explicitly claims.

The diagrams in [Product workflow](#21-product-workflow), [The 3-Tier Directory Structure](#3-the-3-tier-directory-structure), [Agent Lifecycles](#5-agent-lifecycles), [LangGraph Topology](#6-langgraph-topology), and [Workspace supervisor](#94-workspace-supervisor) are the current architecture views. The repository-owned C4 source, semantic identity rules, derived artifact schema, provenance boundary, failure states, and downstream review/viewer contracts live under [`architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/`](architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/README.md). Rendered exports remain hash-verified derived artifacts rather than an authority; consumers must retain the source-diff fallback whenever verified interaction is unavailable.

---

The supervisor implementation views include `cascade-workspace-code`,
`cascade-boss-code`, and `cascade-watchdog-code`. They explain document ownership,
Task delivery, closeout and admitted recovery. Follow the
[package boundary](cascade/DESIGN.md#delivery-and-review-boundaries) to their owning
designs, normal flows and current recovery limits. The team Code views also link
the scoped recovery adapters and durable Task action collaborators.

## 5. Agent Lifecycles

Each tier is a LangGraph subgraph with its own checkpointer namespace. Subgraphs do not inherit transcripts.

### 5.0 Authority and automation boundaries

Planning teams write specs and never move their own children. The human starts an Epic and approves its Feature plan; after that, the deterministic watchdog/Boss issues legal Feature and Task start events automatically.

| Action | Human | Boss | Epic Team | Feature Team |
|---|---|---|---|---|
| Epic → `ready_to_plan` / `2_active` | yes | no | no | no |
| Feature → `ready_to_plan` / `2_active` | optional override | automatic watchdog | no | no |
| Task → `2_active` (dispatch) | optional retry | automatic watchdog | no | no |
| Mint Feature into `1_backlog` | yes | no | yes | no |
| Mint Task into `1_backlog` | yes | no | no | yes |

Planning teams still cannot move their own children into `2_active`. They mint complete plans into backlog. The watchdog is the single transition authority: after an epic is activated, it dispatches the next dependency-ready Feature, then dispatches that Feature's ready Tasks up to `task_parallelism`. Only one Feature plan per Epic runs at once so its output and questions can be incorporated into the Epic context before the next plan starts.

Human dispatch routes remain recovery controls for blocked work. They are not part of the normal flow.

### 5.0.1 The Boss

A single long-lived workspace agent. Not a planner. Not a coder.

| | |
|---|---|
| **Lifecycle** | As long as the local app is running. |
| **Reads** | Board status, dependency edges, parallelism slot count, human orders. |
| **Does not read** | Planning transcripts, Task implementation chats, Epic amendment debate. |
| **Role** | Continuously dispatch dependency-ready Feature planning and Task execution after epic activation; apply the parallelism cap and stop at human review boundaries. |
| **Output** | `FeatureReadyToPlan` / `TaskDispatched` events. Never `.md` body text. |

The Boss honors `depends_on` and the parallelism cap. It cannot override a missing human Epic activation. It cannot merge code.

### 5.1 Tier 1 — Epic Team (Strategic Hub)

| | |
|---|---|
| **Lifecycle** | Long-lived. Alive for as long as the Epic file is in `/docs/epics/2_active/`. |
| **Roster** | Epic Manager, Epic Architect. Human operator is a first-class participant. |
| **Reads** | The Epic `.md`, its decision log, its comment threads, child Feature titles/status, amendment diffs. |
| **Does not read** | Task bodies, Feature planning transcripts, Feature comment threads, PR diffs. |
| **Role** | Macro-architecture, cross-module constraints, core dependencies. |
| **Output** | Feature `.md` files dropped into `/docs/features/1_backlog/`. Decision-log entries whenever a constraint is locked or an amendment is resolved. |

The Epic Manager mints Feature files into `/docs/features/1_backlog/`. The watchdog starts them sequentially as dependencies allow. The Epic Architect owns constraint text. The human is a first-class participant in this graph, is the only principal who may activate the Epic, and may leave section-anchored comments on the Epic doc.

### 5.2 Tier 2 — Feature Team (Tactical Sub-Hub)

| | |
|---|---|
| **Lifecycle** | Booted when a Feature is `ready_to_plan` (then moved to `2_active`). Completed-source staging can retain an idle, wakeable team while delivery is nonterminal. The War Room Feature Merged section keeps that work inspectable independently of the plan folder; merged Features with pending closeout or live turns retain team access (see [War Room design](cascade/war_room/DESIGN.md)). Retirement requires the [shared delivery proof](cascade/DESIGN.md#delivery-and-review-boundaries) and descendant cleanup gates. |
| **Roster** | Feature Lead, Feature Architect. |
| **Reads** | Parent Epic at `parent_rev` (git SHA) plus that commit's decision log, own Feature doc, own decision log, own comment threads, own Task list. |
| **Does not read** | Other Features' planning transcripts or comments, Task implementation chats, unrelated Epics, the Epic War Room transcript. |
| **Role** | Scope the feature, lock data structures / APIs / logic flow, decompose into tasks, reply to human comments on this Feature. |
| **Output** | Task `.md` files in `/docs/tasks/1_backlog/` (the watchdog moves eligible tasks to `2_active`). Decision-log entries whenever an API, type, or flow is locked. |

If the Feature Architect discovers that the Epic's constraints cannot support a required design (e.g. a spatial acceleration hierarchy that violates a mandated memory layout), they **do not write code and they do not silently edit the Epic**. They call `propose_epic_amendment` (see §7).

The planning-tool catalog exposes the amendment ID and an explicit accept, reject or revise decision. The workspace stores the proposal sidecar centrally. Acceptance updates the parent Epic and the requesting Feature in their respective owning checkouts.

Epic approval is recorded in the owning checkout so a backlog copy cannot create a competing change when the completed plan reaches trunk. The Epic publishes its completion event after verified integration and worktree retirement. If its checkout has already retired, verification reads the plan at the accepted review’s source commit. A stale forge refresh cannot reopen verified work. On this repository’s Epic pull requests, CI checks the proposed merge tree against the exact base board before review sign-off. Final reconciliation verifies the actual landed commit, its required CI, and trunk synchronization. The amendment diff is a review artifact. Physical board validation excludes the amendment store’s generated diff files when publishing an Epic close review.

While an amendment is pending, the Feature subgraph enters `status: blocked` and stops minting tasks. Its active Tasks retain their queued merge and retry budget until the amendment is resolved.

The human may attach to this graph at any time it is persisting (see §10). Attachment does not pause the team unless the human's comment or chat explicitly asks them to wait.

### 5.3 Tier 3 — Task Team (Ephemeral Execution)

| | |
|---|---|
| **Lifecycle** | Ephemeral. The watchdog starts a team as soon as its plan and dependencies are ready. The graph ends when its commit is automatically merged to the Feature branch (or the task blocks). |
| **Roster** | One specialized SWE agent (routing is an open discussion — §15). |
| **Reads** | The Task `.md` and the linked parent Feature `.md` at `parent_rev`. |
| **Does not read** | Epic body, other Features, other Tasks, War Room chat. |
| **Role** | Work in the task integration worktree (`.cascade/worktrees/task_{id}` on branch `task/{task_id}`). Implement, test, commit there. |
| **Output** | Local commits on `task/{task_id}`. A successful turn automatically runs `merge_task_branch` into `feat/{parent_feature_id}`; the operator `--root` checkout stays on the product trunk. On success the Task `.md` moves to `3_completed`. |

Task agents have no amendment, comment, or dispatch tools. If a Task fails, the failure event automatically starts a Feature Team turn. That supervisor owns recovery: it inspects the child in the context of the whole Feature, uses `revise_task` when the plan is wrong, and uses `retry_task` to send its own blocked child back through the normal dispatch gates. A pre-execution stale parent pin is refreshed and retried deterministically by the watchdog. Ordinary successful Tasks need no manual merge or dispatch step.

---

## 6. LangGraph Topology

```
                    ┌──────────────────────────────────┐
                    │  Workspace (local)               │
                    │  Human + Boss                    │
                    │  dispatch authority              │
                    └─────────────┬────────────────────┘
                                  │ activate epic (human only)
                                  ▼
                    ┌──────────────────────────────────┐
                    │  Epic graph (War Room)           │
                    │  Human + Epic Team               │
                    │  checkpointer: epic_{id}         │
                    └─────────────┬────────────────────┘
                                  │ mint feature (backlog only)
                                  │ Feature ready_to_plan = human | boss
                                  ▼
                    ┌──────────────────────────────────┐
                    │  Feature subgraph                │
                    │  Feature Lead + Architect        │
                    │  checkpointer: feat_{id}         │
                    └─────────────┬────────────────────┘
                                  │ mint task (backlog only)
                                  │ Task dispatch = human | boss
                                  ▼
                    ┌──────────────────────────────────┐
                    │  Task subgraph (watchdog)        │
                    │  SWE agent                       │
                    │  checkpointer: task_{id}         │
                    └──────────────────────────────────┘
```

Rules:

1. **One subgraph per work object**, not per tier. Two active Features are two isolated graphs.
2. **No shared message list** across tiers. Cross-tier events are typed messages on a queue (see §8).
3. **Filesystem is the durable store** for plans. Plan edits are **git commits** on the local repo. Feature/Task graphs pin `parent_rev` to the SHA they last read. The LangGraph checkpointer is only for in-flight agent state and may be dropped; the committed `.md` remains.
4. **Human messages enter the graph the operator is attached to.** Default attachment is the Epic graph. Attaching to a Feature graph delivers messages only to that Feature team. The human may be attached to several persisting graphs at once; agents in those graphs still cannot see each other's transcripts. Task graphs do not accept drop-in chat.
5. **Minting feeds the supervisor.** A child in `1_backlog` starts when its dependencies, parent lifecycle, review gates, and capacity allow. An Epic still requires explicit human activation.

### 6.1 Spawning trigger (happy path)

1. Human marks the Epic `ready_to_plan`. Watchdog moves it to `/docs/epics/2_active/` and boots the Epic graph.
2. Epic Manager writes `feat_001_usd_schema.md` into `/docs/features/1_backlog/` (with `depends_on` if any).
3. Human reviews the Epic plan and selects **Approve plan**. Watchdog selects the next dependency-ready Feature for this Epic, moves it to `2_active`, boots `feat_001`, and informs the Epic Team.
4. Feature Team reads the parent Epic at `parent_rev`, drafts structures/APIs, writes Task files into `/docs/tasks/1_backlog/` with `depends_on`. Stops.
5. Watchdog dispatches each Task whose dependencies are complete without exceeding the parallelism cap.
6. Watchdog boots that Task subgraph. SWE agent commits on `task/{task_id}`.
7. Cascade merges the successful Task branch locally. Task → `3_completed`. When all children complete, it opens a draft Feature MR. Review comments return to the Feature Team; merging that MR completes the Feature. When all Features complete, the Epic Team proposes close and the human confirms.

---

## 7. Upward Negotiation — `propose_epic_amendment`

Feature Teams cannot patch Epic constraints in place. Amendments are a protocol.

### 7.1 Tool signature

```text
propose_epic_amendment(
    target_file: "epic_001_core_pipeline.md",
    section: "Memory Layout",
    proposed_text: "...",
    rationale: "..."
)
```

Effects:

1. Feature subgraph sets `status: blocked` and stops task generation.
2. A unified diff is written to `/docs/epics/2_active/_amendments/feat_001_memory_layout.diff.md` (sidecar, not a board column).
3. A `AmendmentProposed` message is pushed onto the Epic graph's queue.
4. The local chat UI shows a War Room alert:

   > Feature Team 1 requests an amendment to the **Memory Layout** section. [Review Diff]

### 7.2 Resolution

The human and Epic Architect review the diff in the War Room.

| Decision | Effect |
|---|---|
| **Accept** | Epic `.md` is updated and **committed**. An entry is appended to the Epic's **Amendment log**. `AmendmentApproved` (with the new git SHA) is queued to the Feature graph. Feature updates `parent_rev`, `status` returns to `active`, and the Feature Team re-reads that commit. |
| **Reject** | Epic unchanged. `AmendmentRejected` + reason queued to Feature. Feature must redesign within existing constraints or escalate a narrower amendment. |
| **Revise** | Epic Architect edits the proposal; Feature is asked to acknowledge the counter-proposal before unblocking. |

No Feature graph may leave `blocked` without one of these messages.

---

## 8. Artifact-Driven Messaging

Tiers communicate in two channels only:

1. **Documents** — the current truth (Epic / Feature / Task `.md`).
2. **Typed queue messages** — short, structured events. Never raw chat logs.

```text
FeatureMinted          { feature_id, epic_id }
FeatureReadyToPlan     { feature_id, by }                 # by = human | boss
FeatureBlocked         { feature_id, reason }
AmendmentProposed      { feature_id, epic_id, section, diff_path }
AmendmentApproved      { feature_id, epic_id, epic_rev }  # epic_rev = git SHA
AmendmentRejected      { feature_id, epic_id, reason }
HumanAttached          { graph_id, tier }
HumanDetached          { graph_id, tier }
CommentPosted          { doc_id, section, comment_id, author }
CommentReplied         { doc_id, comment_id, author }
CommentResolved        { doc_id, comment_id, resolution }
DecisionRecorded       { doc_id, decision_id, section }
TasksMinted            { feature_id, task_ids[] }
TaskDispatched         { task_id, feature_id, by, skills }  # by = human | boss; skills = effective paths
TaskActivated          { task_id, feature_id }
TaskMerged             { task_id, branch, merge_sha }
TaskFailed             { task_id, reason }
FeatureCompleted       { feature_id }
EpicCompleted          { epic_id }
```

Queue messages are the only thing that crosses a subgraph boundary. They are stored as ignored runtime JSONL under `/docs/_queue/{dest_graph_id}.jsonl`. Agents load new events at their next turn; they do not subscribe to another team's tokens. Work-graph queues remain in place while work is active or blocked because their dispatch event is authorization evidence; the watchdog removes them after the work reaches `3_completed` (after a Feature review closes, when review is enabled). The Boss queue persists its acknowledgement under `.cascade/` and removes a fully consumed file, preventing stale dispatch replay after restart. The `war_room` queue is retained because browser toast cursors are not durable acknowledgements.

This is what keeps context windows isolated:

- Epic Team thinks about **macro constraints**.
- Feature Team thinks about **one API and its task breakdown**.
- Task agents think about **one bounded implementation change**.

---

## 9. Watchdog

A single process watches the board directories (fs events or a short poll).

| Event | Action |
|---|---|
| Human marks Epic `ready_to_plan` | `mv` to `2_active`, start Epic graph. Boss cannot do this. |
| Epic plan approved and an eligible Feature is in backlog | If `depends_on` are completed and no sibling Feature is active: `mv` to `2_active`, start Feature subgraph |
| Eligible Task appears in backlog | If `depends_on` completed **and** `# status=active Tasks in 2_active < parallelism`: `mv` to `2_active`, start Task subgraph |
| `TaskFailed` | Set status `blocked` (stay in `2_active`), preserve its worktree for diagnosis, and enqueue the failure to the Feature Team. The next watchdog tick starts a Feature Team recovery turn. A pre-execution `stale_parent_rev` is reconciled and re-dispatched deterministically; other failures remain blocked until the Feature Team revises/retries or replaces the child. `blocked` does not consume a slot. |
| Successful Task turn (task → `feat/{parent}`) | Run `merge_task_branch`, `mv` Task to `3_completed`, enqueue `TaskMerged` |
| All child Tasks of a Feature completed | Open/update draft Feature MR; poll review comments and merge state |
| Feature MR merged | Complete Feature locally and enqueue `FeatureCompleted` to its Epic |
| All child Features of an Epic completed | War Room prompt: close the Epic? |
| Feature calls `propose_epic_amendment` | Sidecar diff + War Room alert + Epic queue event |
| Illegal `mv` into a child `2_active` by a planning team | Reject, log, toast |

The watchdog is not an LLM. It is a deterministic supervisor. It is also the enforcement point for dispatch authority, dependencies, and the parallelism cap.

### 9.1 Parallelism and dependencies

Workspace config (local file, e.g. `cascade.toml`):

```toml
task_parallelism = 4
```

Default is **4** concurrent Task subgraphs against the repo. Configurable. The watchdog counts Tasks in `/docs/tasks/2_active/` whose status is `active`. `blocked` (failed, awaiting a retry) does not count. Work beyond the cap stays in backlog and starts on a later tick.

Dependencies live on the plan, not in the watchdog's head:

- Feature and Task frontmatter: `depends_on: [id, …]`
- Repeated in the body's breakdown / Depends-on section
- A node is dispatchable only when every listed ID is in `3_completed`
- The Boss may sequence work; it may not invent edges that are not on the `.md`

Lifecycle dependency readiness does not establish delivery. Integration-required
execution also consumes the [shared Feature delivery contract](cascade/DESIGN.md#delivery-and-review-boundaries).
The [Watchdog dependency gate](cascade/watchdog/DESIGN.md#feature-delivery-dependency-gate)
and Boss candidate projection require current intended-target evidence; explicit
stacked Feature dispatch retains its separate predecessor-base policy. Queued
Tasks in declared same-Epic dependent Features retain upstream review generations
through the [Task delivery fence](cascade/task/DESIGN.md#durable-delivery-collaborators),
which rechecks ownership and route before waiting and spends no retry attempt on
unchanged upstream evidence.

### 9.2 Git as the revision store

No integer `rev` field. Plan edits are ordinary local commits.

- Creating or updating an Epic/Feature/Task `.md` is committed (`docs: update feat_001 …`).
- Accepting an amendment commits the Epic; `AmendmentApproved.epic_rev` is that SHA.
- Feature and Task files store `parent_rev` as the SHA they last read.
- If the parent moved and `parent_rev` is stale, the Feature re-reads it. Before Task execution, the supervisor refreshes the Task pin and fast-forwards an untouched Task branch; a conflict or already-modified child fails closed for Feature Team recovery.

### 9.3 Failure policy

| Kind | Action |
|---|---|
| Infra/tool flake in a **live** Task subgraph | Retry up to **2** times, then `TaskFailed` |
| Test failure or bad spec | Fail closed immediately → `TaskFailed` |
| Finished turn with no deliverable commit | Fail closed as `no_task_changes`; never merge an empty lifecycle-only branch |
| Scoped verification | `swe_run_tests` accepts guarded pytest argv so the Task follows its test plan instead of forcing the entire repository suite |
| Recoverable SWE tool error | Deny the attempted action and return the error to the agent for correction within the turn; final delivery/test gates still fail closed |
| `TaskFailed` | Graph torn down. Doc stays in `2_active` with `status: blocked`. Toast Feature room + War Room. Slot freed (`blocked` not counted). |
| Stale parent before execution | Supervisor refreshes the Task's `parent_rev`, fast-forwards its untouched branch to the current Feature tip, and re-dispatches it. |
| Other failures | `TaskFailed` automatically authorizes a Feature Team turn. The supervisor diagnoses the failed child holistically, then revises and retries it or replaces the plan. The deterministic watchdog does not blindly loop unchanged implementation work. |

### 9.4 Workspace supervisor

The [workspace design](cascade/workspace/DESIGN.md) owns repository and architecture contracts. The [agent design](cascade/agent/DESIGN.md) owns provider execution and capability boundaries. This section describes the operator contract.

Operator configuration, adoption, and recovery for optional split planning
storage are documented in
[`docs/tracking_repositories.md`](docs/tracking_repositories.md). When configured,
the target remains the source/runtime repository while versioned planning
artifacts are routed to the tracking repository; omission preserves the
colocated behavior described below.

Cascade is a Python tool pointed at a **workspace** — one git repo root. Dogfood is when the tool checkout and the workspace are the same directory; a foreign repo passes `--root` to the other checkout.

| Lives in the tool | Lives in the workspace |
|---|---|
| `cascade` package, War Room static assets | `docs/` board, plans, comments, queues |
| | `cascade.toml` (optional; read from the **trunk** checkout only) |
| | `.cascade/` checkpointers, worktrees, locks (gitignored) |
| | in-repo `SKILL.md` paths, stacked integration branches |

Filesystem membership is the board. The supervisor **merged board** view reads the trunk `docs/` tree plus each registered integration worktree; there is no second status store.

**CLI**

```text
cascade init [--root PATH]     # default PATH = cwd
cascade up   [--root PATH] [--host 127.0.0.1] [--port 8765]
```

- **`init`** — requires a git repo. Creates missing `docs/{epics,features,tasks}/{1_backlog,2_active,3_completed}`, writes `cascade.toml` only when absent (`task_parallelism = 4`; automation enabled with a 15-second `origin` poll; `[providers]` with `default = "cursor"` and per-provider `epic` / `feature` / `task` keys **blank** so boot fails closed until filled), appends `.cascade/` to `.gitignore` when missing. Does not start agents, activate epics, or overwrite existing plans.
- **`up`** — requires board layout and a git repo. The checkout at `--root` must be the **product trunk**; refuses `epic/*`, `feat/*`, or `task/*`. Binds War Room on loopback (`127.0.0.1` by default) and the watchdog to the same root, takes `.cascade/supervisor.lock` (a second `up` on that root refuses), and runs `resume_legally_active_graphs` (repair missing worktrees, continue interrupted turns only) before normal watchdog ticks dispatch newly eligible work. It does not check out integration branches in `--root`. Entry point is `cascade up`, not a standalone War Room process alone.

**Product trunk** — `resolve_product_trunk`: `main` when that branch exists; otherwise the unique local branch that is not `epic/*`, `feat/*`, or `task/*` and is an ancestor of every other non-integration branch. If ambiguous, `up` and activation refuse.

**Stacked branches and worktrees**

```text
{product trunk}          # e.g. main
  └── epic/{id}          # epic integration line
        └── feat/{id}    # feature line
              └── task/{id}
```

Registry: `.cascade/worktrees.json`. Paths: `.cascade/worktrees/epic_{id}`, `.cascade/worktrees/feat_{id}`, `.cascade/worktrees/task_{id}`. Each team's live board is that worktree's `docs/` tree, not the operator checkout.

[Epic activation](cascade/epic/activation.py) gives the live plan a single owner. In a colocated project, automated activation takes the reviewed snapshot or the committed brief at the integration branch base and writes the active plan in the registered Epic worktree. The operator checkout retains its brief and any local edits. Manual activation from a colocated trunk brief replaces that brief with a pointer naming the integration branch and worktree. In both colocated paths, plan edits, minted Features and amendments commit in the Epic worktree. In a split project, the tracking repository owns the planning documents and the product revision supplies the integration branch base.

**Credentials and models**

- **Backends (local only).** Three provider backends, one child process per authorized model turn: **`cursor`** (in-process Python `cursor-sdk`), **`claude`** and **`codex`** (local CLI subprocesses when the binary is on `PATH`; Cascade does not install them). No remote agent runtime, cloud VMs, or hosted vendor threads — see §2 non-goals.
- **Credential resolution** (one resolver per provider; first match wins): process environment (`CURSOR_API_KEY`, `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`) → user-level `~/.cascade/credentials` (mode `0600`, written by the War Room **Providers** pane) → existing CLI login session for Claude/Codex only (`~/.claude/.credentials.json`, `~/.codex/auth.json`). Cursor v1 has no CLI-session source. The adapter never reads workspace paths, `cascade.toml`, plans, dotenv, `.netrc`, or Cursor `setting_sources`; tokens are never logged.
- **Never store secrets in:** the repo, trunk `cascade.toml`, plan markdown, dotenv, `.netrc`, or anything under the workspace root.
- **War Room Providers** (loopback only): per-provider status (installed / authenticated / source), paste token or forget (user-store entry only). GET status never echoes secret values.
- **Model guidance and ids:** new backlog briefs store an exact five-role
  `model_preferences` map with bounded provider-neutral size and optional
  reasoning guidance, plus team-wide Flex. These preferences do not select a
  provider or executable model. Concrete model ids remain activation/runtime
  inputs from per-provider tables in trunk `cascade.toml` `[providers]` and from
  legacy document frontmatter `provider`, `model`, and `models`, which stays
  readable and editable without conversion. A legacy sole `[models]` table is
  treated as the **cursor** table when `[providers]` is absent; both tables in
  one file is invalid. Blank `init` templates never become `auto`; a feature
  does not inherit its epic's provider or model. Resolution failure toasts and
  **does not** call the model.
- One supervisor process shares the same resolver outcomes for every role in that workspace (not one global key — env/user-store/CLI may differ per provider).

**Kickoff — boot vs model turn**

**Boot** attaches a graph (models, checkpointer, role context). **A roster model call runs only through `kickoff_turn`** (`model_turn_authorized` gate).

| Edge | What runs |
|---|---|
| `activate_epic` | Epic worktree + boot + opening turn (after brief on trunk) |
| `dispatch_feature` / `dispatch_task` | Cut branch/worktree + boot + opening / implementation turn |
| Human chat or comment on live epic/feature | One turn of that team |
| Queue event the graph must answer | One turn after ingest |
| `up` resume | **Recreate missing worktrees and active TaskRun records**; reopen eligible interrupted graphs and queue owners, preserving idle retired Feature checkpoints unopened under the [Workspace restart contract](cascade/workspace/DESIGN.md#queue-eligibility-and-restart) |

Cursor SWE turns receive guarded in-process custom tools because the Cursor bridge does not reliably expose stdio MCP. CLI providers use the equivalent out-of-process SWE MCP server; before dispatching a tool it reconstructs the scoped active `TaskRun` from the worktree registry. Both paths operate on the same Task branch as the watchdog. A failed Task keeps its worktree for supervisor diagnosis and retry; successful merge teardown removes it after the graph invocation has finished checkpointing, including when the merge runs in a LangGraph worker thread.

`cascade up` and the compatibility command `python -m cascade.war_room` both start the combined War Room HTTP server and watchdog. There is no passive UI entry point that can leave an active board without its supervisor. The HTTP server binds before graph recovery begins, so the War Room remains reachable while a resumed agent turn is running.

| `dispatch_task` on `blocked` task | New implementation turn (new order) |

These do **not** directly start a model turn: the mint tool call itself; War Room open/refresh, Attach, View plan; watchdog poll with no new queue or newly eligible work; task-targeted chat (tasks have no room). A minted child may become eligible on the same or next watchdog tick.

**War Room lifecycle feedback.** Activate team and Approve plan immediately show
pending state and suppress duplicate submissions across background refreshes.
A durable acknowledgement is shown independently of optional panels; canonical
board reads determine the final lane and approval state without a page reload.
The browser projects the selected Epic/Feature scope and loads utility details
on demand. The HTTP boundary serializes expensive board computations and
negotiates compressed JSON for remote browser sessions. Global attention and
recovery notifications remain visible across scopes. See the
[War Room refresh design](cascade/war_room/DESIGN.md#refresh-latency-and-coherent-read-projections)
for `REQ-WARROOM-REFRESH-001` and `REQ-WARROOM-REFRESH-002`.
New Epic checkouts are prepared before board registration; a human may resume
a provably unstarted checkout through the same activation action without
discarding committed or uncommitted work. See [Watchdog provisioning](cascade/watchdog/DESIGN.md#interrupted-epic-provisioning).

**War Room reads — `resolve_doc_worktree`**

Does not create worktrees. Attach on backlog feature is refused (`dispatch the feature to open its room`). Missing epic/feature directories are repaired on attach or `up` without a new dispatch.

For colocated projects, the [document resolver](cascade/workspace/doc_root.py) follows the merged board and worktree registry. In split projects, planning reads use the configured tracking repository.

| Work object | Colocated read location |
|---|---|
| Backlog Epic before activation | Reviewed backlog snapshot when the merged board selects it, otherwise the trunk brief |
| Active Epic | Registered Epic worktree, whether the operator checkout retains the brief or contains a pointer |
| Feature with registered `feat/{id}` worktree | Feature worktree |
| Backlog / undispatched feature | Parent epic worktree (View plan reads minted spec there) |
| Task spec | Parent feature worktree |

**Flight report** — `flight_report` / `GET /api/flight`: for each in-flight integration entry (`2_active` on merged board), `git diff --name-only` from `base_sha` to branch tip. Overlaps are **path intersections** (feature–feature; feature vs epic commits after feature cut). Overlap toasts are informational. No model call; no merge, rebase, or dispatch block.

**Integration and review targets** (git operations run in integration worktrees; operator `--root` stays on trunk):

| Action | Target |
|---|---|
| Automatic `merge_task_branch` after a green Task turn | `task/{id}` → `feat/{parent}` |
| Draft Feature MR after all Tasks complete | push `epic/{parent}` and `feat/{id}`; MR `feat/{id}` → `epic/{parent}` |
| Offline `merge_feature_branch` fallback | `feat/{id}` → `epic/{parent}` |
| `promote_epic_to_trunk` (human epic complete) | `epic/{id}` → product trunk |

---

## 10. Human Interaction

The human is not locked to the Epic graph. Persisting teams (Epic, Feature) are rooms you can enter. Plans are documents you can annotate. The "why" lives on the document so you can arrive late and still reconstruct the call.

Task teams are not rooms. They are jobs. You inspect their commits through the Feature diff and draft MR, not the SWE agent's inner monologue.

### 10.1 Surfaces

| Surface | What it is | You use it to |
|---|---|---|
| **War Room (Epic chat)** | Default home. Human + Epic Manager + Epic Architect. | Shape constraints, mint Features, resolve amendments, close the Epic. |
| **Feature room** | Live chat of one Feature Team, after you attach. | Question an API, push a redesign, hear the Architect justify a type. |
| **Design comments** | Threads anchored to a section of an Epic or Feature `.md`. | Leave review notes that persist after you detach, and that the owning team must answer. |
| **Decision log** | Append-only section on every Epic/Feature `.md`. | Understand why a decision was locked without replaying the transcript. |
| **Board** | The `/docs` columns. | Activate an Epic, approve its plan, see automatic child progress and recovery, and watch rollup. |
| **Amendment pane** | Split diff of an Epic section. | Accept / Reject / Revise a Feature proposal. |
| **Stacked branches** | `task/{id}` on its worktree; automatic Task merges land in `feat/{id}`; the draft Feature MR targets `epic/{id}`; Epic promotion targets trunk. | Review Feature diffs and MR discussion while the operator checkout stays on trunk. |

The War Room still shows the board and toasts (amendments, new comments on the Epic, blocked Features, failed Tasks, merged MRs). Feature rooms show that Feature's doc, comments, decision log, and child Tasks.

### 10.2 Drop-in

Any **persisting** team can be attached:

1. You open a Feature (or another Epic) from the board.
2. The UI attaches you to that subgraph and emits `HumanAttached`.
3. You receive a **briefing pack**, not a raw token dump:
   - current `.md`
   - its decision log
   - open comment threads
   - parent Epic constraints (when attaching to a Feature)
   - last N team messages, if the graph is still live
4. Your subsequent chat messages enter **only that graph**.
5. Detach emits `HumanDetached`. The team keeps working. Your comments and their decision log remain on disk.

You may stay attached to the Epic War Room and one or more Feature rooms at the same time. Each room is a separate transcript. Agents never receive another team's transcript via your attachment.

Drop-in is how you get the *conversation*. The decision log is how you get the *reasoning* after the conversation is gone. Feature graphs are archived when the Feature completes; the `.md` (including the decision log) and comment sidecar are kept.

### 10.3 Comments on designs

Comments are first-class artifacts, not chat. They survive detach, graph archive, and UI refresh.

Storage: one sidecar per doc, not inline in the plan (keeps the contract readable):

```
/docs/_comments/{doc_id}.jsonl
```

Each line:

```json
{
  "id": "cmt_014",
  "doc_id": "feat_001",
  "section": "API contracts",
  "anchor": "SplatPartitionNode::insert",
  "author": "human",
  "body": "This insert signature cannot express a failed occupancy write.",
  "parent": null,
  "state": "open",
  "blocking": false,
  "created": "2026-10-09T18:04:00Z"
}
```

Effects of `comment(target_file, section, body, blocking=false)`:

1. Append to the sidecar. `blocking` defaults to false. Only the human may set `blocking: true`.
2. Enqueue `CommentPosted` to the **owning** team's graph only (Feature comments → that Feature team; Epic comments → Epic team).
3. Toast in the War Room if you are not currently in that room.
4. Owning team must reply in-thread or patch the doc and `CommentResolved`.
5. If `blocking` is true and the thread is still open, `mint_task` on that Feature refuses. Dispatch of already-minted Tasks is unchanged.

Unresolved human comments (blocking or not) also block Feature/Epic completion.

The human can comment without attaching to the live room. Attach is optional; comment is the async path.

### 10.4 Decision log (the durable "why")

Agents must write a decision entry when they **lock** something: a constraint, an API, a type, a flow, or an amendment resolution. Scratch debate stays in the checkpointer and may be dropped.

```markdown
## Decision log

- `dec_012` · 2026-10-09 · Feature Architect · **API contracts**
  Chose `insert(Node*, Splat) -> Result<Handle, OccupancyError>` over a void write.
  Rationale: the parent Epic's memory-layout constraint implies occupancy can fail.
  Honors: `epic_001` § Memory Layout.
  In reply to: `cmt_014`.
```

When you drop into a team you were not part of, you read this section first. That is the designed answer to "why did they decide that?" — not a replay of every tool call.

### 10.5 What stays hidden

Not visible unless you explicitly inspect:

- Feature subgraph traces (tool calls, hidden reasoning)
- Task agent traces / terminal
- Raw generated-code diffs (the local branch diff is preferred)

Inspect exists for debugging. It is not the interaction model.

The War Room and checkpointers remain local. GitHub/GitLab stores review state and discussion; the repository and Markdown plans remain the product source of truth.

---

## 11. Tool Inventory (v1)

### Human (workspace)

- `activate_epic` — the only way an Epic leaves backlog
- `dispatch_feature` / `dispatch_task` — recovery overrides; normal child progression is automatic after Epic plan approval
- `attach` / `detach` — join or leave an Epic or Feature graph
- `comment` — section-anchored note; optional `blocking` (human-only; pauses `mint_task`)
- `read_doc` — briefing pack for the attached team
- `merge_task_branch` — recovery override for `task/{task_id}` → `feat/{parent}`; successful Task turns call it automatically
- Epic close / promote — `promote_epic_to_trunk` merges `epic/{id}` into the product trunk

### Boss

- `dispatch_feature` / `dispatch_task` — same gates as the human (deps + cap). Cannot `activate_epic`.
- `list_board` — status + `depends_on` + free parallelism slots
- no `write_doc`, no mint, no merge, no amendment tools

### Epic Team

- `read_doc` / `write_doc` — scoped to the active Epic and its Feature backlog
- `mint_feature` — create a Feature `.md` in `/docs/features/1_backlog/` only
- `resolve_amendment` — accept / reject / revise (commits the Epic)
- `record_decision` — append to the Epic decision log
- `reply_comment` / `resolve_comment` — Epic-doc threads only
- `list_children` — Feature status rollup
- **no** `dispatch_*`, **no** `set_feature_ready`, **no** `activate_epic`

### Feature Team

- `read_doc` — parent Epic at `parent_rev` + own Feature + own Tasks + own comments
- `write_doc` — own Feature only
- `mint_task` — create a Task `.md` in `/docs/tasks/1_backlog/` only
- `propose_epic_amendment` — §7
- `record_decision` — append to the Feature decision log
- `reply_comment` / `resolve_comment` — this Feature's threads only
- `reply_merge_request_comment` — answer the tracked feature MR after assessing the review holistically
- `revise_task` / `retry_task` — repair and restart this Feature's own blocked child after diagnosing `TaskFailed`
- `list_children` — Task status rollup
- **no** general `dispatch_*`; retry is limited to an owned blocked child

### Task Team

- guarded `swe_read` / `swe_write` — scoped file access in the active `task/{task_id}` worktree
- guarded `swe_run_tests` / `swe_commit` / `fail_task` — verify, commit, or block the active Task
- `read_doc` — own Task + parent Feature at `parent_rev` (read-only; no comment sidecar, no Epic)
- skill playbooks listed on the Task (in-repo `SKILL.md` paths), loaded at boot
- no write access to `/docs/epics` or `/docs/features`
- no amendment, comment, drop-in, or dispatch tools

Cursor receives these as in-process `cursor-sdk` custom tools. CLI providers receive the same registry through the stdio MCP server, which reconstructs the active `TaskRun` in its own process before dispatch.

A path sandbox enforces the above. Prompting alone is not sufficient.

---

## 12. Completion Rules

| Object | Completes when |
|---|---|
| Task | `task/{id}` is merged into `feat/{parent}` (tests green) and the file is in `3_completed` |
| Feature | Child delivery and governing comment gates pass, the Feature Architect records closeout, and current-generation acceptance plus independent intended-Epic integration proof satisfy the [shared delivery contract](cascade/DESIGN.md#delivery-and-review-boundaries). Review-disabled delivery requires local integration proof. Completed-source staging alone is nonterminal. |
| Epic | Every `children` Feature is completed, **no open human comment threads**, and the human confirms in the War Room |

Orphans are illegal: a Feature without `parent`, a Task whose Feature is completed, a completed Epic with an active child. The watchdog flags these; it does not auto-repair strategy.

### 12.1 Verification Evidence

Executable evidence lives under [`tests/`](tests/) and is organized by the production boundary it exercises. The board, lifecycle, Task, Feature, Epic, watchdog, workspace, and War Room suites verify the corresponding contracts described above. A delivery record supplies the exact tested revision and result; this design links the durable evidence location rather than copying transient test output or claiming that a historical run proves the current checkout.

#### Scripted Feature delivery

The [system scenario](tests/lifecycle/test_approval_to_rollup_scenario.py)
checks whether an approved Epic can reach the operator's main branch with both
changes intact. A completed board card alone cannot prove delivery. The
[runbook](tests/lifecycle/README.md) describes local execution and cleanup.

| Requirement | Observable evidence |
|---|---|
| REQ-LIFECYCLE-001 — Release only eligible work | Activation dispatches the first Task once. The loopback board keeps the dependent Feature in backlog until the first Feature integrates. Reconciliation releases its Task once. |
| REQ-LIFECYCLE-002 — Deliver only tested work | For each Task, a failing assertion leaves no queued merge or delivery evidence. The corrected run identifies the tested commit and Feature base. Production `advance_work` consumes the queue and the execution succeeds. |
| REQ-LIFECYCLE-003 — Keep review and integration independent | A closed flag, an old generation or mismatched source evidence cannot announce completion. Even after staging a completed Feature, require current acceptance and fresh proof on the intended Epic branch before emitting `FeatureCompleted`. |
| REQ-LIFECYCLE-004 — Verify the delivered tree and operator view | Local main and origin/main resolve to the same commit. `gate.txt` and `follow.txt` contain the respective Task IDs. `GET /api/board` shows all five records completed and none active. |
| REQ-LIFECYCLE-005 — Recover without duplicate effects | Clear automation memory and replay reconciliation. Dispatch and completion counts stay at one. In the separate local delivery case, interrupt the Feature handoff, observe no premature completion and verify a single completion after retry. |
| REQ-LIFECYCLE-006 — Finish internal planning | The [paired role journey](tests/watchdog/test_epic_planning_recovery.py) blocks the Manager on architecture publication. A new Architect receipt releases exactly one Manager inquiry, including on restart. Reusing an existing receipt leaves the idle threshold intact. Human approval and child dispatch remain separate. |
| REQ-LIFECYCLE-007 — Retry interrupted stacked publication | After Task delivery rewrites a dependent Feature's history, an unavailable predecessor review must leave the Feature active. Retry must open one review against the advertised predecessor without repeating dispatch or pushing predecessor changes. |
| REQ-LIFECYCLE-008 — Preserve inherited approval during planning | A dependent Feature must proceed without a second approval when its team adds a recognized diagram inventory. Its Task must dispatch exactly once across publication retries. |
| REQ-LIFECYCLE-009 — Keep the current plan usable during review | [Browser scenario](tests/lifecycle/test_approval_to_rollup_scenario.py) `test_progressive_plan_during_delivery` checks the committed plan, comments, approval refusal and independent comparison retries on the loopback server. |

The browser uses the same disposable scenario and HTTP fixture as the delivery
test. Chromium loads production assets. A scripted preview supplies Git-bound
diagram data at the HTTP handler’s comparison boundary because the sandbox
contains no architecture model. The [delivery Code view](architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
links the HTTP fixture to the browser test. The browser owns transient requests.
The [Workspace scheduler](cascade/workspace/DESIGN.md) owns durable render recovery.

```mermaid
sequenceDiagram
    participant Team
    participant Browser
    participant Server as War Room
    Browser->>Server: Read committed plan, comments and comparison pins
    Server-->>Browser: Return selected Markdown and diagram
    Browser->>Browser: Hold both replies before panel updates
    Browser->>Server: Select another view and file on the original page
    Server-->>Browser: Return the second selections
    Team->>Team: Commit the revised design and register its C4 snapshot pair
    Browser->>Server: Refresh Design and reselect the revised file
    Browser->>Server: Compare latest C4 revisions
    Browser->>Browser: Verify current Markdown, Design commits and C4 snapshot IDs
    Browser->>Browser: Release obsolete replies last into the same mounted panels
    Browser->>Browser: Verify current Markdown and C4 revision survive
    Team->>Team: Commit plan and design together, then register the new pair
    Browser->>Server: Reload at the comments anchor and verify current readiness
    Server-->>Browser: Refuse approval without current evidence
    Browser->>Server: Post one comment and retry each interrupted selection
    Server-->>Browser: Return current comparisons
    Browser->>Browser: Check current scope, pins and single thread
```

**Design choices**

- **DEC-LIFECYCLE-001** uses two serial Features, each with a Task that writes a tiny file and its test. A single
  Feature could pass while dependency release was broken. Deliberately failing
  the same check before fixing each file exposes skipped validation and proves
  that a failed attempt can recover.
- **DEC-LIFECYCLE-002** scripts the approved plan, agent decisions and forge
  observations in [disposable fixtures](tests/lifecycle/scenario.py). The
  scripted SWE calls the production write, commit and test tools in real Git
  worktrees. A reviewer clone and local bare remote exercise branch movement
  without model calls or forge credentials. Controlled observations make stale
  evidence repeatable. Production [review rules](cascade/DESIGN.md#delivery-and-review-boundaries)
  still determine whether work advances.
- **DEC-LIFECYCLE-003** drives automation passes explicitly so each intermediate
  state can be asserted without timing sleeps. The [HTTP route tests](tests/war_room/test_dispatch_routes.py)
  separately check activation with model selection and interrupted local
  delivery. This leaves browser clicks, live GitHub checks, provider behavior,
  scheduler timing and a full process restart outside the scenario.
- **DEC-LIFECYCLE-004** exercises [stacked publication retry](tests/lifecycle/test_approval_to_rollup_scenario.py)
  with two scripted deliveries, a local bare remote and controlled forge responses.
  The scenario moves the Git commit clock beyond dispatch tolerance, checks invalid
  history pins, clears automation memory and runs the active-path scan. It also
  introduces and reverts an unrelated predecessor edit to verify that exact
  lifecycle changes are the only allowed difference.
- **DEC-LIFECYCLE-005** uses the same [scripted retry scenario](tests/lifecycle/test_approval_to_rollup_scenario.py)
  to capture the dependent Feature's current approval evidence, add a standalone
  `Diagram impact inventory and design review` section and compare the evidence
  before dispatch. Checking equality catches a replacement approval that a
  status check alone could miss. The scenario counts dispatches before and
  after retry. The [Feature design](cascade/feature/DESIGN.md#approval-evidence-and-readiness)
  defines which sections qualify.

```mermaid
sequenceDiagram
    participant T as pytest
    participant A as Cascade automation
    participant G as Disposable Git
    participant F as Scripted forge
    participant W as Loopback War Room
    T->>A: Activate approved plan
    T->>W: Check dependent Feature is waiting
    loop Gate Feature then dependent Feature
        T->>G: Commit incorrect file and run failing check
        T->>A: Verify queue stays empty
        T->>G: Correct file and rerun check
        T->>A: Verify queued commit and advance work
        A->>G: Merge tested Task into Feature
        T->>F: Supply incomplete or stale evidence
        T->>A: Verify completion is withheld
        T->>F: Supply accepted merge and matching checks
        T->>G: Make integrated Epic target observable
        T->>A: Reconcile completion and release eligible work
    end
    F->>G: Merge Epic through reviewer clone
    T->>G: Compare main refs and both files
    T->>W: Verify five completed records
    T->>A: Reset memory and replay without duplicate events
```

The [Recovery contract](.github/workflows/recovery-contract.yml) runs the
scenario and both route checks on pull requests and pushes to `main` and
`epic/**`. The eight-minute test budget and ten-minute job limit turn a stalled
run into a failure. A passing run establishes the scripted path for that
revision only.

The [C4 model](architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/model.dsl)
keeps the system context unchanged. In the [container view](architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl),
**Delivery verification (test only)** represents the pytest process. Follow
**Scripted Feature delivery** to inspect the fixtures, orchestration, scripted
SWE, review checks and forge adapter at the selected revision. The sequence
above explains ordering and replay across these static views.

### 12.2 Design ownership and revision evidence

The target-owned [design mapping](architecture/design-mappings.json) assigns every
meaningful code directory to one editing owner; test and discovery subdirectories
inherit a covering parent. Stable C4 element, relationship and view IDs live in the
configured architecture directory and are independent of exporter IDs or layout.
Architecture changes remain proposals until their exact bytes and revision pass
the owning review path. Accepted lineage and derived artifacts retain their pinned
provenance; missing records or ambiguous source evidence cannot establish acceptance.
Delivery records own reconstruction reports, review status and verification history.

---

## 13. Worked Example

Epic: *Re-architect the core pipeline into modular libraries.*

1. You create a `cascade/brief/epic_001` branch and MR targeting `main`, merge it, select **Pull main** (or wait for polling), and activate its backlog card. Pull main fetches the merged brief and never pushes a branch. Epic Team writes the Epic (Bazel + C++/CUDA, memory-layout rule) and mints `feat_001_usd_lod_schema.md` into the Feature backlog.
2. You review and approve the Epic plan. The watchdog starts the next dependency-ready Feature. Its Architect reads the Epic at `parent_rev`, designs the OpenUSD LoD schema, and realizes the Epic's memory layout cannot host the acceleration hierarchy they need.
3. Feature Team calls `propose_epic_amendment(target_file="epic_001_core_pipeline.md", section="Memory Layout", ...)`.
4. War Room alert: review diff. Human + Epic Architect accept. Epic file is committed. Queue: `AmendmentApproved` with the new SHA.
5. Feature Team unblocks, updates `parent_rev`, locks APIs, records `dec_012`. You drop into the Feature room and comment on **API contracts**.
6. Feature Architect replies, revises the signature, resolves `cmt_014`, and mints `task_001_splat_partition_node.md` (and any `depends_on`) into the Task backlog. Stops.
7. The watchdog dispatches `task_001` once dependencies are done and a parallelism slot is free. The SWE agent implements, tests, and commits on `task/task_001`; Cascade merges it into `feat/feat_001` and marks the Task completed.
8. When all Tasks finish, Cascade pushes `epic/epic_001` and `feat/feat_001`, then opens a draft MR from the Feature branch to the Epic branch. Review comments return to the Feature Team, which mints and dispatches fixer Tasks as needed and replies on the MR. Merging the MR completes the Feature and lets the Epic proceed to its next Feature.

At no point did the SWE agent see the memory-layout debate, and at no point did the Epic Architect see CUDA kernel drafts.

---

## 14. Suggested Implementation Order

1. **Board + schemas** — create `/docs/{epics,features,tasks}/{1_backlog,2_active,3_completed}` and a Markdown/frontmatter validator.
2. **Watchdog** — directory watcher that emits the typed events in §8.
3. **Epic graph + War Room** — human chat, `mint_feature`, board view.
4. **Feature graph** — boot on `ready_to_plan`, `mint_task`, `propose_epic_amendment`, `record_decision`.
5. **Drop-in + comments** — attach/detach, briefing pack, section-anchored comment sidecars, resolve-before-complete.
6. **Amendment pane** — diff review, resolve tool, downward queue message.
7. **Task graph + local branch** — ephemeral SWE agent, automatic task-to-feature merge → `3_completed`.
8. **Forge review + rollup completion** — brief MR creation, trunk polling, draft Feature MRs, review-comment delivery, and Feature/Epic closeout gates.

---

## 15. Locked decisions and remaining discussion

### Locked

| ID | Topic | Decision | Rationale |
|---|---|---|---|
| `DEC-ROOT-001` | Epic activation | **Human only.** The Boss cannot mark an Epic `ready_to_plan`. | Starting strategic work is an explicit product-ownership boundary. |
| `DEC-ROOT-002` | Feature planning start | **Automatic after Epic plan approval.** Watchdog starts one dependency-ready Feature per Epic at a time. | Approval fixes the strategic contract; serialized feature planning limits conflicting tactical decisions. |
| `DEC-ROOT-003` | Task dispatch | **Automatic after planning.** Watchdog starts dependency-ready Tasks with current Feature planning evidence and scope approval or exact repair-child authority up to the parallelism cap. | Sealed task contracts need no additional human scheduling gate. Material scope changes require explicit Feature approval renewal. |
| `DEC-ROOT-004` | Parallelism | Configurable (`task_parallelism`, default **4**). Watchdog enforces. | A bounded workspace limit permits concurrency without unbounded local resource use. |
| `DEC-ROOT-005` | Dependencies | Declared on the `.md` (`depends_on` in frontmatter and body). Dispatch is illegal until they are `3_completed`. | Keeping dependency evidence with the work artifact makes dispatch reproducible and reviewable. |
| `DEC-ROOT-006` | Doc versioning | **Git commits.** Children pin `parent_rev` to a SHA. No integer rev counter. | Git already supplies immutable content revisions and avoids a second version authority. |
| `DEC-ROOT-007` | Deployment | **Local runtime with forge review.** Local UI/checkpointers plus GitHub (`gh`) or GitLab (`glab`) for brief and feature MRs. | Local execution preserves workspace control while existing forge review supplies durable approval and discussion. |
| `DEC-ROOT-008` | Comment severity | Default **non-blocking**. Human may mark `blocking`, which pauses `mint_task` only. Agents cannot set it. Open human threads still gate completion. | Discussion should continue delivery by default, while only the human can impose an early planning stop. |
| `DEC-ROOT-009` | Task specialization | **No enum.** Optional in-repo `SKILL.md` paths on the Task. Empty = general SWE agent with role-default playbooks, including design authoring/review. Human/Boss may override the list at dispatch. Missing/out-of-repo paths fail dispatch. No classifier. | Repository playbooks are inspectable and extensible without a parallel specialization taxonomy. |
| `DEC-ROOT-010` | Failure policy | Live-run infra flakes retry **2** times. A pre-execution stale parent pin is refreshed and retried automatically. Spec/test misses fail closed and automatically wake the Feature Team, which can revise and retry its own blocked child; the blocked Task does **not** count toward the cap. | Bounded retries absorb transient failures, while specification failures return to the contract owner instead of looping execution. |

All DESIGN.md §15 questions are locked.


## Review publication recovery contract

Conflict recovery preserves completed lifecycle documents, validates unique board
identities before repository checks, and bounds validation before any remote push.
The watchdog converts proven-dead publication-process claims into owner recovery
requests without blindly replaying Git. The detailed requirements, timeout setting,
legacy-owner limitations and evidence rules are maintained in
[`cascade/DESIGN.md`](cascade/DESIGN.md#review-publication-safeguards), with durable
attempt ownership in [`cascade/task/DESIGN.md`](cascade/task/DESIGN.md).


## Implementation diagrams

Follow [package architecture navigation](cascade/DESIGN.md#architecture-navigation)
for subsystem designs and the [team execution diagrams](cascade/DESIGN.md#team-execution).
The C4 `cascade-team-components` view distinguishes Epic, Feature, and Task graphs;
their owning designs link the implementation modules and explain persistence and
recovery.

Completed Feature plans can receive explicit, revision-bound delivery approval from the operator. The Feature approval store retains the original dispatch receipt and records the delivered revision separately.

During active Feature delivery, a stale architecture prerequisite produces a durable Task dispatch refusal and one refresh request to the owning Feature team for the observed evidence generation. Explicit scope approval renewal retains the original approval history and plan commit. The supervisor resumes eligible Tasks when both prerequisites are current.

External merge recovery verifies Git history and exact-merge checks. Where the forge requires approval it verifies the approved source. An explicitly unprotected target can use the recorded operator decision for the exact delivery. A published Feature architecture must also have its reviewed tuple accepted at that merge.

Terminal checkout retirement carries child Feature conversations and comment threads forward to the surviving owner. The accepted Git branches remain available for inspection.
