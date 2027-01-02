# Workspace and architecture design

Purpose: resolve repository roles, manage integration worktrees, and enforce revision-pinned architecture/C4 review contracts. Interfaces are `ProjectContext`, ownership/artifact references, C4 closure/render/diff/review, integration worktrees, inventory, and receipts. Owns `REQ-WORKSPACE-001` (repository roles/destinations are explicit), `REQ-WORKSPACE-002` (reviewed artifacts are revision-bound), `REQ-WORKSPACE-RUNTIME-001` (loaded repair evidence binds reviewed, integrated, installed and executing identities), `DEC-WORKSPACE-001` (unreviewed proposals never become accepted lineage), and `DEC-WORKSPACE-RUNTIME-001` (bootstrap authority and worker attestation are separate fail-closed checks).

Evidence: source and test references are linked from the C4 closure, validation, reconstruction, review, source-inspection, and runtime-identity sections below.

Known gaps: the captured pinned export has four non-Code views rather than the 25-view contract, and publication remains blocked pending exact reconstruction.



## Epic checkout admission and provisioning

`REQ-WORKSPACE-ADMISSION-001`: The worktree creator pins the requested product
base and the applicable canonical physical board before preparation, registry
publication, or transcript ownership handoff. Colocated projects scan the exact
new checkout and compare it with the accepted base. Split projects independently
pin the product base and tracking `HEAD`, using the tracking checkout as the sole
board owner. Malformed, duplicate, reopened terminal, changed cancellation or
feedback history, unavailable ownership evidence, or movement of either pin
refuses admission.

[Checkout admission](integration_worktree.py) scans a clean checkout at
the exact pinned base once. A divergent checkout or separate tracking root
requires comparison with the accepted history. On interrupted activation the
latest board is checked before advancing the clean checkout. A pinned commit
reachable only through a remote-tracking ref can be fetched by its exact ID
from the local repository. Automated Epic preparation retains inherited work.
Refusal detaches only the not-yet-admitted checkout. A branch that existed before
the attempt is preserved; a branch minted by the refused attempt is removed only
while it still equals the approved base. A previous unregistered checkout or
branch discovered before provisioning is preserved rather than force-removed.
For an interrupted
activation, `resume_unstarted_epic_worktree` verifies canonical identity, an
unlocked and clean checkout and ancestor-only history against the latest approved
base; it fast-forwards and refreshes the registry without rewriting history.
Watchdog separately proves absent activation evidence and current admission gates.
See [Epic preparation](../epic/DESIGN.md#initial-activation-checkout-preparation)
and [Watchdog provisioning](../watchdog/DESIGN.md#interrupted-epic-provisioning).


## Remote trunk inspection and synchronization

`REQ-WORKSPACE-SYNC-001`: Remote-trunk inspection and operator synchronization
use a freshly fetched configured target plus its exact physical terminal and
cancellation history. A remote-tracking ref alone is never evidence. Split
projects bind product history and canonical tracking-board ownership separately.
Ordinary fast-forward requires a clean operator checkout on the configured
trunk. Mixed material requires the exact local application contract below.
Refusals before application preserve the branch, index, files and registrations
and return both heads, owner and a reconciliation prerequisite.

Under `REQ-WORKSPACE-001` and `REQ-WORKSPACE-SYNC-001`,
[`create_verified_trunk_workspace`](closeout.py) resolves the configured product
trunk, fetches its remote ref and creates a private detached Git worktree at the
resolved commit. Before returning it, `VerifiedTrunkWorkspace.verify_history`
refetches, scans the applicable physical board, and refetches again to fence the
proof. Boss can
then compare that same target with a pinned accepted first parent; any target
movement requires a fresh checkout and proof. Split projects use canonical
tracking evidence without treating a product checkout as the document owner.
`VerifiedTrunkWorkspace` owns only its temporary directory and Git registration.
Context-manager cleanup removes those resources; it does not change the operator
checkout's branch, index or files. Fetch, target mismatch, board/history refusal
and worktree creation failures raise `GitError` without admitting a workspace.
This proof establishes board-history retention, not accepted-merge CI.

[`inspect_operator_trunk`](branch_synchronization.py) returns
`OperatorTrunkInspection` under [REQ-ROOT-CHECK-002](../../DESIGN.md#periodic-delivery-checks):
the configured branch and remote, checked-out branch and head, freshly fetched
head, local-only and remote-only commit counts, changed path/status pairs (20
rows, with omitted count), in-progress Git operations, and an optional accepted
merge reference, which must identify an exact commit reachable from the freshly
fetched target. The material generation hashes the heads, remote identity,
status, staged identities and bounded changed-file bytes. Inspection uses no
optional index locks; it may refresh remote-tracking refs but neither stages
nor changes operator files or branch. Unavailable or oversized evidence
refuses. Clean equal or ancestor heads are admissible; wrong target, branch,
conflict, local-only history or unknown working changes require reconciliation.
The automatic writers in [lifecycle and mutable architecture evidence destinations](#lifecycle-and-mutable-architecture-evidence-destinations)
do not write product trunk. Their exact committed inputs and the architecture
baseline migration receipt establish input/destination evidence, not authorship
of a legacy trunk change. In the absence of an exact producing-operation receipt
for a local change, ownership is unknown; do not infer ownership from a path,
author or message. The operator retains all such work and uses ordinary reviewed
integration to preserve needed commits before retrying; there is no automatic
trunk reset or push.

[`synchronize_operator_trunk`](branch_synchronization.py) returns a bounded
`OperatorTrunkSyncResult` with local and fetched SHAs, proof fingerprint, sync
result, owner and prerequisite. On success, the local SHA is the observed
**final** HEAD (including after a fast-forward).
The fetched target can advance after merge as long as it contains the accepted commit. On refusal,
the local SHA identifies the observed checkout. Staged, unstaged or untracked
changes and divergence hold ordinary synchronization. Wrong branch,
unavailable history and moved target or owner also hold synchronization. After a
second fetch and physical proof it merges the proven commit object with
`--ff-only --no-autostash --no-overwrite-ignore`; ignored local files that
would become tracked are preserved, and local Git autostash preferences cannot
authorize stashing. Ordinary synchronization never resets, force-pushes or resolves conflicts. Equal heads and
a restart after an already-applied fast-forward are idempotent. The compatibility
[`fast_forward_trunk`](../tracking.py) adapter returns the proven remote SHA or
raises `GitError` with the reconciliation prerequisite. These interfaces do not
establish exact merged-revision CI and do not own a second receipt store.
[Boss closeout](../boss/DESIGN.md#epic-remote-acceptance) records the forge
merge before maintenance. A refused sync keeps the local checkout for a later
sweep. Worktree deletion separately requires local ancestry, clean ownership
and the terminal descendant proof.

Epic checkout creation and interrupted clean-checkout resume fetch a configured
product remote when one exists and require the approved base to equal that fresh
head before and after physical-history admission. Local-only repositories retain
their existing pinned-base flow. Preparation, transcript handoff and registry
publication occur only after these fences.

```mermaid
flowchart TD
    Target[Configured product trunk] --> Fetch[Fetch remote and resolve exact commit]
    Fetch -->|inspection| Detached[Private detached worktree]
    Detached --> History{Physical board and pinned history current?}
    History -->|PR preparation| Publish[Restore unrelated specs and publish Epic source]
    Publish --> Cleanup[Remove only private worktree]
    History -->|invalid| Stop[Retry after remote history repair]
    Publish -->|registered PR merged| Done[Boss records Epic completion]
    Done --> Inspect[Inspect local heads, paths and provenance]
    Inspect -->|unknown / mixed / conflict| Refuse
    Inspect -->|clean equal or ancestor| SyncProof[Fetch and prove physical board]
    SyncProof --> Branch{Clean configured branch and ancestor head?}
    Branch -->|yes| Fence[Refetch and re-prove]
    Fence --> FF[Equal head or exact-SHA fast-forward only]
    FF --> Final[Reinspect exact head and board]
    Final -->|unchanged proof| Receipt[Return independent sync receipt]
    Final -->|changed| Refuse
    Refuse -->|operator reconciles and retries| Inspect
    Branch -->|no| Refuse[Structured preview; preserve operator work]
    Fence -->|moved or unavailable| Refuse
    FF -->|Git refusal| Refuse
```

These functions are source-linked in `cascade-workspace-code` in the
[model](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/model.dsl) and
[views](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl).
[Boss](../boss/DESIGN.md#epic-remote-acceptance) owns acceptance decisions.
[Closeout workspace tests](../../tests/workspace/test_closeout_workspace.py)
exercise detached inspection and preservation of the operator checkout.

## Worker lifecycle and runtime identity

`REQ-WORKSPACE-RUNTIME-001`: A reviewed runtime repair is current only when an
accepted source revision, its guarded integrated target, an authenticated
installation receipt and installed-source digest, and the executing worker's
independently inspected process and import closure all agree. The process proof
includes PID, host boot and process-start identities, module origins and
digests, and the capability generation. Missing, dirty, stale, mixed-root or
conflicting evidence remains unverified and cannot close a recovery incident.

`DEC-WORKSPACE-RUNTIME-001`: Keep installation authority, worker self-report and
host verification as separate fail-closed boundaries, using the existing
supervision/health receipt and recovery stores. A broken recovery adapter is
bootstrapped only through the separately authorized drain, install and restart
path. This prevents the adapter under repair, a healthy endpoint, or a
caller-supplied revision from attesting its own deployment, while avoiding a
second runtime or recovery ledger.

`REQ-WORKSPACE-PROTOCOL-001`: Launcher/worker startup uses versioned descriptor
and readiness envelopes bounded to 64 KiB and one absolute startup deadline.
The launcher captures its protocol offer, import root and source generation
before watching mutable source. Worker-only compatibility requires a positive
intersection of startup, readiness, health and descriptor schema versions, the
worker protocol range, required capabilities and protocol generation. Malformed,
oversized, unsupported or unknown critical fields return stable sanitized
prerequisites; deterministic incompatibility is attempted once rather than as a
worker crash retry. An unknown boot offer requires a full launcher restart.

`REQ-WORKSPACE-UPGRADE-001`: `cascade upgrade prepare` reads at most 256 KiB,
binds canonical workspace, target and tracking roots, approved configuration,
host/port, exact executable and either a clean Git source revision or an already
prepared externally authorized package environment. Syntax, entry imports,
declared dependencies and the protocol offer are checked in a separate process
with no inherited listener or lock and a 30-second deadline. Preparation never
installs, copies, drains, activates or grants work admission. Activation owners
must call `recheck_prepared_candidate` against the exact bytes and configuration.
A `worker_only` classification requires a live health observation of the
host-observed serving pair; an unavailable offer yields a full-restart
prerequisite and a later activation rechecks the observed launcher generation.

`REQ-WORKSPACE-WORKER-ADMISSION-001`: Every worker generation starts with a process-local
closed gate. Its bounded request binds request and candidate identities, PID,
process-start identity and worker generation. The launcher emits one short-lived
acknowledgement only after host inspection, bound to its boot source generation.
Missing, refused, expired, replayed or mismatched input keeps the gate closed.
HTTP mutation, startup reconciliation, graph recovery, audit recovery and
Watchdog start only after admission; health and board reads remain available.
A status file never restores admission after restart.

```mermaid
flowchart LR
    Recipe[Bounded source or package recipe] --> Evidence{Exact evidence current?}
    Evidence -->|no| Refuse[Typed prerequisite; serving pair untouched]
    Evidence -->|yes| Preflight[Separate process: syntax, imports, dependencies, offer]
    Preflight -->|failure or timeout| Refuse
    Preflight --> Prepared[PreparedCandidate: exact bytes, roots, config and authority]
    Prepared --> Recheck[Successor calls exact activation recheck]
    Recheck -->|moved or dirty| Refuse
    Recheck --> Future[Coordinated activation owner]
```

`DEC-WORKSPACE-PROTOCOL-001`: Keep envelope encoding, strict parsing and
compatibility assessment in the stdlib-only
[`launcher_protocol`](launcher_protocol.py) module shared by launcher and worker.
The inherited descriptor envelope binds listener, bidirectional control and lock descriptor
numbers, the lock token, workspace, optional authority manifest reference and
the launcher's boot offer. Compatibility is a transport decision: it never marks
deployment verified or admits work. The separate acknowledgement may open the
exact host-observed local generation while deployment remains unverified.

The [package index](../DESIGN.md#architecture-navigation) and authoritative
[model](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/model.dsl)
connect `cascade-cli-components` → `cascade-workspace-commands-code`.
`element.component.workspace-commands` owns launcher/worker lifecycle code;
`cascade-workspace-code` owns repository identity and retained worktrees.
These are collaborating implementation responsibilities, not extra deployments.

| Source entry | Current behavior |
|---|---|
| [up](up.py), [SupervisorLock](lock.py) | Acquire the workspace flock and bind the listener before entering the launcher loop. The worker inherits the same open lock description and retains it until exit, preventing another supervisor from taking ownership while an orphan worker drains. |
| [run_launcher_loop / activate_launcher_transition](launcher.py), [LauncherTransitionServer](transition_control.py) | Capture the boot offer and retained-observer source digest before watching mutable source, own the listen socket, spawn workers with a bounded descriptor envelope and Python safe-path mode, and accept a bounded exact request or explicit resume over the launcher-owned local Unix control socket before routing it through the durable transition API. Resume opens only a regular retained authority file without following its final symlink, reads at most the control-input bound, and supplies the signed authority plus the lock owner's measured launcher offer; a missing, oversized, unsafe or changed authority refuses without drain. Invalid request identity and missing recovery authority return a bounded typed prerequisite on the same exchange without reaching activation or disturbing the serving pair. A preflight refusal leaves the serving worker intact; a post-drain failure remains closed for explicit resume. Safe-path mode prevents an unreviewed `cascade/` in the product root from shadowing the reviewed import root. |
| [run_worker](worker.py) | Validate inherited descriptor/workspace/authority bindings, require positive compatibility before starting HTTP, then start watchdog and recovery lanes; exit for stop, update or crash. |
| [prepare_candidate / recheck_prepared_candidate](upgrade_candidate.py) | Produce the exact source/package candidate contract in a bounded read-only preflight and recheck its roots, configuration, executable and bytes for a future activation owner. Before journal publication, worker-only compatibility comes from live host-observed health; after publication or during explicit replay, the lock-owning launcher supplies its measured boot offer because public health deliberately clears host-verification claims for an incomplete transition. A package recipe may carry the receipt's distinct recovery target; explicit recovery reauthenticates both its activation and recovery targets. |
| [SupervisorTransitionWriter / recover_supervisor_transition](supervisor_transition.py) | Serialize one exact prepared activation request under `SupervisorLock`, atomically publish and read back the checksummed 64 KiB journal, persist ordered stage receipts and activation charges, and adopt it only through explicit evidence-rechecking resume. Explicit recovery re-reads the retained recipe and authority, terminals the failed request, and starts the recovery candidate without resetting the consumed budget. |
| [activate_worker_only](worker_activation.py) | Recheck positive live compatibility before disruption, persist drain intent, prove the old process group exited, charge the start, spawn on the retained lock/listener, and admit only after host and retained-observer verification are durably recorded. The admitted result carries the exact request, journal sequence/writer generation, exec challenge, launcher/worker PID/start/boot, source and protocol/capability tuple consumed by supervisor status. |
| [activate_full_pair / adopt_full_pair_handoff / complete_full_pair_activation](full_pair_activation.py) | Require the retained observer to match the launcher's boot-time source digest before drain, then drain and charge an incompatible replacement before PID-preserving exec. Retain only the exact lock/listener/observer allowlist, revalidate the digest while adopting those descriptions under a fresh challenge, and keep the successor worker gated through readiness, independent pair inspection, verified persistence and acknowledgement. The successor publishes its admitted pair tuple before serving as the current status owner. A resume of an acknowledged transition returns request_already_completed at the control socket before touching the journal. On operator stop the successor drains and reaps the admitted worker group before releasing the listener and lock. An exec syscall failure stays in the old image with admission closed; explicit replay of `drained`, `activating`, `ready`, or `verified` spends another persisted start and reconstructs live proof. |
| [verify_external_package_receipt](runtime_identity.py) | Authenticate an external prepared-environment receipt, exact package/import bytes, reviewed/integrated Git lineage and distinct activation/recovery targets without creating credentials or installing or copying content. |
| [run_retained_observer / observe_runtime_pair](upgrade_observer.py) | Run a digest-pinned, 64 KiB/30-second one-use observer process with closed inherited descriptors; for full-pair exec, bind the fresh exec challenge to independently re-read launcher and worker `/proc` identities, executable, import roots and reported closure bytes. |
| [observe_worker_activation](upgrade_observer.py) | For worker-only reload, bind a fresh one-use observer nonce, the retained launcher's measured boot offer, exact live argv digest and `PYTHONPATH` import root, current source/process facts, and the new worker generation and import closure. The retained launcher does not need a transition marker, but a same-PID exec or changed import environment invalidates renewal. |
| [build_protocol_offer / assess_protocol_compatibility](launcher_protocol.py) | Measure import/source identity and require supported schema, range, capability and protocol-generation intersections. Results explicitly leave deployment verification and work admission false. |
| [parse_descriptor_envelope / parse_readiness_envelope](launcher_protocol.py) | Strictly decode duplicate-free UTF-8 JSON under the shared size/depth bounds and reject missing or unknown critical fields with typed safe prerequisites. |
| [parse_admission_ack](launcher_protocol.py), [AdmissionGate](admission.py) | Validate one current-owner acknowledgement and open only the exact process-local generation. |
| [drain_and_shutdown](worker.py) | Stop admitting work, join handlers and wait for/cancel live agent turns before shutdown. |
| [create_runtime_authority](runtime_identity.py) | Authenticate an installation actor's signed receipt, then bind its accepted review and guarded integration lineage to two clean exact checkouts and installed Python bytes. It does not issue approval or install software. |
| [validate_runtime_authority](runtime_identity.py) | Reauthenticate the manifest and reject moved, dirty, stale, unintegrated or byte-mismatched evidence before each spawn. |
| [loaded_runtime_identity](runtime_identity.py) | Report the importing worker's repair/delivery/postcheck module origins and digests, PID/start identity, executable, workspace and capability generation without self-asserting verification. |
| [verify_loaded_runtime_identity](runtime_identity.py) | Independently inspect the live child through Linux `/proc`, re-read module/package bytes and compare the launcher generation, returning `current`, `pending` or `refused`; only `current` sets `verified`. |
| [verify_current_loaded_runtime_identity](runtime_identity.py) | Reinspect a launcher-verified receipt before incident closeout, including the live PID/start identity, import root, module bytes, clean reviewed/integrated checkouts, ancestry and capability generation. |
| [_worker_supervisor_status](worker.py) | Publish lifecycle state and the worker receipt through the existing health projection. Missing authority is explicitly unverified. |
| [read_supervisor_status / write_supervisor_status](supervisor_status.py) | Read the existing bounded JSON status or atomically replace it after flushing file contents. Both launcher and worker publish status. After verified activation it may carry one expendable pair observation tied to the journal fence; the journal remains the serialized transition authority. |

```mermaid
stateDiagram-v2
    [*] --> Starting: launcher spawns worker
    Starting --> Observed: readiness and host verification
    Observed --> Running: exact owner acknowledgement
    Observed --> Degraded: refusal, EOF, timeout or mismatch
    Starting --> Backoff: startup failure
    Backoff --> Starting: bounded retry
    Backoff --> Degraded: startup allowance exhausted
    Running --> Draining: update or stop
    Running --> Draining: crash or launcher lost
    Draining --> Starting: update / supervised restart
    Draining --> [*]: stop
```

The launcher retains process supervision while a worker restarts. The
editable-source fingerprint update path replaces the worker process, not the
in-memory launcher. A compatible candidate may therefore replace only the
worker; a protocol-changing candidate or a launcher without a measured boot
offer requires stopping and restarting the full launcher. The worker performs
the first compatibility check before HTTP startup, and the launcher independently
recomputes it from the returned candidate offer. The health summary exposes the
bounded decision and prerequisite without exposing descriptor tokens or raw
input. Ordinary authority-free local startup remains available; compatibility
does not turn its `runtime_authority_missing` receipt into deployment proof.

The worker starts read-only HTTP with a closed gate, sends readiness and its
admission request, and starts mutating startup and background lanes only after
accepting the current launcher's exact acknowledgement. Status replacement is a
projection and cannot reopen the gate. The transition writer and worker-only
coordinator provide durable replay and bounded drain for compatible reloads;
ordinary startup does not initiate a transition. `cascade upgrade activate` and
`cascade upgrade resume` use a mode-0600, 64 KiB local Unix control exchange to
route an exact new request or explicit resume of the same persisted candidate
through the lock-owning launcher to worker-only or full-pair activation. The
socket is a transient ingress and never advances or duplicates the journal. Resume retries
that candidate after rechecking the retained working recipe and its authority.
`cascade upgrade recover` is the separate rollback entry point: it re-reads the
exact retained recipe and current authority, prepares that recovery target,
terminals the failed request and carries the already consumed starts into the
recovery request before any new spawn or exec.
Control-channel refusal responses contain only the stable prerequisite code and
safe message. The CLI emits that closed versioned object and does not copy raw
request bytes, authority or recipe references, or exception paths into output.

Ordinary startup host inspection verifies the worker. During worker-only
activation, the retained observer also inspects the live launcher against its
measured boot offer before admission and pins its live argv digest and
`PYTHONPATH` import root. Linux PID/boot/start identity alone survives an
in-place exec, so subsequent observations must retain those exec facts as well
as the measured launcher source.
After either activation mode acknowledges the exact worker, the launcher status
publisher records the observer-backed request, candidate, journal sequence and
writer generation with the launcher incarnation/exec challenge and both process
identities. Health can join that expendable observation to the current journal
and process-local admission gate; a missing, stale or changed tuple remains
unavailable and cannot be reconstructed from a terminal journal stage.
While the admitted pair remains live, the launcher calls
[`refresh_upgrade_process_observation`](worker_activation.py) about every three
seconds. Each refresh rereads the unchanged terminal transition fence and runs a
new descriptor-isolated observer process over both live process identities,
launcher argv/import environment and source, and worker import-closure bytes
before replacing the expendable status tuple. A failed refresh retains only the
prior timestamp, which expires after ten seconds; it does not change admission,
advance the journal or convert a saved receipt into current evidence. A worker
exit clears the tuple before any replacement spawn.
The source runtime authority binds reviewed/integrated Git checkouts and
installed Cascade Python source bytes. The separate schema-3 package receipt
binds an already present exact environment, artifact and import closure to clean
reviewed/integrated lineage plus distinct explicit activation and recovery
targets; it performs no installation. A recovery caller must present the target
named by current signed evidence rather than promote a saved recipe into
authority.

Durable queues, graph checkpoints, action claims and registered worktrees belong to their existing
owners; restart does not reset delivery or grant authority. Drain cancellation
uses the [Agent registry](../agent/DESIGN.md#state-failure-and-isolation).
[kickoff_graph_queue_event](kickoff.py) compares the durable queue byte cursor
with the graph checkpoint and schedules only pending delivery.
[graph_turn_owner_is_live](kickoff.py) detects the process-local serialized owner;
the Feature review-repair adapter defers to that owner instead of launching a
competing turn. Admission remains in `executions.json`, the stable event remains
in the existing queue, and restart delivery reuses the same checkpoint path—no
repair scheduler or wakeup store is introduced. A scheduled job acknowledges
delivery intent only; `_run_queue_delivery_locked` advances the cursor and the
Feature graph owns subsequent execution.
The operator first obtains a signed deployment receipt and trust key from the
separate installation authority. `runtime-bootstrap` authenticates that receipt,
requires exact clean accepted-review and guarded-integration checkouts, proves
review ancestry, and matches receipt, checkout and installed bytes. `cascade up`
reauthenticates the manifest before every spawn and passes only its immutable
snapshot to the worker. The worker imports and reports the registered repair,
delivery, publication, postcheck and capability callables. The launcher reads
the live PID's Linux boot/start identity, executable and selected `PYTHONPATH`
root, re-reads every reported module and independently computes the capability
generation before it sets `verified`. A restart clears the old receipt and
requires a new process-local observation.
The worker starts with Python safe-path mode, so a product checkout that contains
the adapter being repaired cannot outrank the reviewed source selected by the
launcher. The independent Watchdog postcheck reopens the process and source facts;
a stale status file or dead prior worker cannot close the incident.
The versioned receipt names the accepted review URL, authorized actor,
environment, repository identities/revisions and installed source digest. Its
HMAC trust key is an external credential: possessing it is deployment-receipt
authority, so Cascade neither creates nor recovers it.

```mermaid
sequenceDiagram
    actor Operator
    participant Bootstrap as runtime-bootstrap
    participant Launcher
    participant Worker
    participant Health as /api/health
    Operator->>Bootstrap: signed install receipt + trust key + exact checkouts
    Bootstrap->>Bootstrap: authenticate; prove clean lineage and installed digest
    Operator->>Launcher: up --runtime-authority manifest + trust key
    Launcher->>Launcher: reauthenticate receipt binding before spawn
    Launcher->>Launcher: capture boot offer + import/source generation
    Launcher->>Worker: versioned descriptor + immutable authority snapshot
    Worker->>Worker: validate descriptors and positive offer intersection
    Worker->>Worker: import registered callables and report origins/digests
    Worker-->>Launcher: versioned readiness + candidate offer + process-local report
    Launcher->>Launcher: independently recompute compatibility
    Launcher->>Launcher: inspect /proc, import root, bytes and capability generation
    Launcher-->>Worker: expiring request/candidate/worker/launcher-bound acknowledgement
    Worker->>Worker: open process-local gate; enable startup and background work
    Launcher-->>Health: publish compatibility, serving status and receipt
```

Ordinary local startup without a manifest remains available and is host-observed,
but its receipt is
`runtime_authority_missing` and cannot prove deployment. Invalid supplied
authority or Linux process evidence prevents verified startup. These facts do not waive review acceptance,
integration, pending delivery or product postchecks, and the manifest is not an
installation credential. The worker and launcher share an OS process tree and
environment; the evidence does not claim container or credential isolation.

Verification references: [candidate preparation and package evidence](../../tests/workspace/test_upgrade_candidate.py),
[bounded protocol and admission](../../tests/workspace/test_launcher_protocol.py),
[real refused worker admission](../../tests/workspace/test_worker_admission_process.py),
[startup recovery](../../tests/workspace/test_worker_startup_recovery.py), and
[real-process runtime identity and admission](../../tests/workspace/test_runtime_identity.py).
The [worker activation matrix](../../tests/workspace/test_worker_activation.py)
activates a package fixture built from a source copy and synthetic signed evidence.
It exercises the retained listener, runtime identity, observer verdict and admission
sequence. Successful activation from an externally installed distribution requires
separate deployment evidence. The distribution-content test builds the wheel and compares every shipped Cascade Python path and byte with the reviewed source tree. It also checks the packaged playbooks.
[The public upgrade journey](../../tests/workspace/test_upgrade_success_journey.py)
drives source preparation and worker-only and full-pair activation through the
CLI with real processes, observes the closed gate through read-only health and
board requests, and checks exact post-activation process generations. A second journey installs a freshly built wheel into a disposable environment, submits a full-pair activation with test-signed receipts, interrupts it before drain by withholding the old observer, restores the observer and resumes the same request, checks both live executables and source digests, verifies the completed-request response to resume, and checks clean shutdown. External release acceptance requires the installation actor’s signed receipts and an independent review.

### Coordinated activation journal

`REQ-WORKSPACE-ACTIVATION-001`: One process holding `SupervisorLock` owns a
versioned, bounded transition for an exact prepared candidate. The durable
record binds request/candidate identity, workspace and repository roots,
configuration, lock inode, a random launcher incarnation, transition and
launcher generations, a fixed three-start budget shared by activation and
authorized recovery, at most sixteen ordered stage receipts, sixteen terminal
request identities and one retained independently verified working recipe.
Same-directory file and directory `fsync`, atomic
replacement and exact readback precede each external effect. Unknown, corrupt,
oversized, stale or conflicting evidence refuses; health/status projection
cannot advance the record or open admission.

[`request_supervisor_transition`](supervisor_transition.py) rechecks the complete
prepared candidate before publishing `prepared`. The request ID is 1–128
ASCII bytes; its canonical candidate/authority content digest makes
same-content calls idempotent and rejects reuse with different content. A new
request cannot replace an unresolved transition, and terminal identities are
never evicted to make room. [`resume_supervisor_transition`](supervisor_transition.py)
is the only restart adoption interface: it boundedly reopens the retained signed
authority, requires its canonical digest and reconstructed request content digest
to match the journal, and rechecks candidate evidence against the lock owner's measured launcher
offer, installs a fresh lock/process/incarnation/exec-generation fence and invalidates
all saved live observations without advancing the saved stage. Public health is
not used as launcher compatibility evidence after journal publication because it
correctly fails host observation closed until the new pair is verified. Status reads and daemon
startup do not resume a transition. `charge_activation_start` commits each of
three starts before a later spawn or exec; a repeat request or writer restart
cannot replenish the budget. `read_supervisor_transition_projection` exposes
only the request and candidate digest, the retained working-recipe content digest
when one exists, stage, compatibility, remaining starts, outage state and a safe
next step. Recipe paths, receipts, fences and authority evidence stay internal to
the canonical journal. A malformed, unsupported or missing active journal makes
the health projection explicitly unavailable and clears saved host/deployment
verification claims without changing the evidence. An ordinary local start with
no transition can retain its independently supported process verification. The
cross-cutting
[activation lifecycle matrix](../../tests/workspace/test_activation_lifecycle_matrix.py)
interrupts a real writer process at every nonterminal persisted stage and proves
split roots, listener configuration and canonical queue/cursor, SQLite checkpoint,
execution, review claim and incident-budget reservation identities survive explicit
adoption. The public success and refusal journeys reuse the same state fixture
across real launcher and worker transitions and compare the target Git tree.

```mermaid
stateDiagram-v2
    [*] --> Prepared: exact request persisted and read back
    Prepared --> Draining: drain intent persisted
    Draining --> Drained: live worker exit inspected
    Drained --> Activating: start charged before spawn or exec
    Activating --> Ready: bounded readiness inspected
    Ready --> Verified: independent live inspection persisted
    Verified --> AdmissionAcknowledged: exact acknowledgement completed
    Prepared --> Refused: typed preflight refusal
    Draining --> Refused: stale or mixed evidence
    Activating --> Refused: failed start or exhausted budget
    Refused --> [*]
    AdmissionAcknowledged --> [*]
```

The journal and both activation transports share the explicit replay boundary.
The launcher loop is the integration owner: `up` passes its held
`SupervisorLock`, and its bounded local control server can deliver one exact
prepared request without another supervisor, network listener or journal writer. The
launcher persists or explicitly resumes that request before selecting the
worker-only coordinator or full-pair exec from fresh compatibility evidence.
Neither a failed exec nor a successor death starts an unjournaled daemon:
`exec_failed` is recorded as another `activating` receipt in the old image, while
a dead successor leaves the charged `activating` stage for
`resume_supervisor_transition`. Resume rechecks candidate and retained-recipe
evidence, invalidates live observations, reconciles the current live group for
`prepared`, `draining`, `drained`, `activating`, `ready`, or `verified`, and
preserves the remaining budget. Any post-drain reconstruction is charged before
spawn or exec; a saved verified receipt never authorizes a new acknowledgement.
Recovery is not an implicit replay branch: the explicit control action must find
an unchanged retained recipe and parse the current authority file, and package
preparation validates the receipt's distinct recovery target rather than its
activation target.

`REQ-WORKSPACE-ACTIVATION-002`: [`activate_worker_only`](worker_activation.py)
retains the current launcher, lock and listener after a fresh positive
compatibility observation. It persists drain intent before signalling the old
worker, whose existing HTTP joins, live-turn cancellation and five-second grace
run inside a turn-drain window capped at 300 seconds. The launcher proves the
old process group exited, persists `drained`, charges one of three starts, and
only then spawns the exact candidate on the retained descriptors. Full-pair
activation first requires the retained observer bytes to match the digest measured
by the launcher before it watched mutable source; changed or unavailable bytes
refuse while the serving worker remains admitted. It executes a private fsynced
copy of those bytes, then drains the old worker and performs a
PID-preserving `execve` from the lock-holding launcher, retaining only the
allowlisted lock, War Room listener and verifier-control file descriptions. The
new image validates their inode, socket address, listening state,
workspace/configuration and owner fence before use.
PID, boot and process-start identity do not prove an
exec generation; a fresh exec nonce and a verifier running from the retained
working recipe independently inspect the live launcher and worker bytes,
import closures and capability generations. The launcher consumes the bound
verdict before admitting the worker.

`REQ-WORKSPACE-ACTIVATION-003`: Readiness, independently verified pair
completion, worker admission and later Watchdog product/incident postchecks are
distinct gates. The worker-only coordinator matches readiness to the persisted
request, candidate digest, process identity and fresh generation, independently
re-reads the retained launcher against its measured boot offer and the gated
worker against its spawn generation and closure in a digest-pinned observer
process. Each inspection has a new one-use nonce; the coordinator persists
`verified` and obtains another inspection before acknowledgement. Only a fresh acknowledgement bound to the exact request,
candidate, owner/transition/exec and verified pair generations may open the
process-local worker gate. Watchdog postcheck cannot substitute for pair
verification or retroactively attest admission. Restart inspects live facts at
every persisted stage and never infers success or replenishes starts from
elapsed time. Activating the retained recipe uses the remaining shared start
budget and requires unchanged bytes plus current external signed recovery
authority for that exact transition; Cascade does not issue the authority,
install packages or reset source.

`DEC-WORKSPACE-ACTIVATION-001`: Preserve the existing supervisor as the only
lifecycle owner and use in-place exec for full-pair replacement. This keeps the
same open flock and listening socket across the code-generation boundary, so a
second supervisor or same-port handoff race is unnecessary. Keep the transition
record separate from status while bounding it to 64 KiB, sixteen ordered
receipts and sixteen retained terminal request identities, plus one current
transition and last-working recipe; queue/checkpoint, work claim, review, incident and
installation authority remain with their existing owners.

The versioned schema fixes exact size/time bounds, persisted stage replay and
authority prerequisites. `cascade-workspace-commands-code` contains the real
transition writer, worker-only and full-pair coordinators, descriptor adoption,
request/resume entry points, package-authority and retained-observer functions
alongside protocol, candidate, lock/listener, drain, admission and worker-
inspection code. `cascade-workspace-code` remains the unchanged queue/checkpoint
and repository-lifecycle owner.

## Graph invocation and transcript handoff

### Queue eligibility and restart

For active Features, [queue delivery](kickoff.py) advances the cursor across
all classified receipts, even when [role selection](../feature/graph.py)
needs no provider. Explicit instructions and retained repair delivery keep
their existing routes. See the [review decision](../feature/DESIGN.md#approval-evidence-and-readiness).

`REQ-WORKSPACE-QUEUE-001`: Recovery preserves the original queue, graph and
admitted action identities across restart. An idle historical Feature under a
physically completed Epic needs current delivery work before recovery opens
its checkpoint. The absence of a queue also permits the ordinary queue poll
to bypass checkpoint access. Persisted recovery actions and eligible
interrupted turns remain resumable through the owning graph.

[deliver_planning_handoffs](kickoff.py) consumes coalesced hints per repository
and Epic after role execution. The Watchdog event tick checks these even when
the queue cursor has caught up. Disabled automation and live writers defer
the check. The durable [Epic checkpoint](../epic/DESIGN.md#periodic-delivery-handoff)
supports recovery if the process loses a hint. Only the existing owner
inquiry can authorize a role turn.

[deliver_queue_kickoffs](kickoff.py) selects active teams and teams named by
pending durable recovery actions when their nonempty queue is ahead of its
saved cursor. It checks queue sizes first and batches retained-delivery
projection only for those queue owners. [`_queue_is_ahead`](kickoff.py) returns
false for an empty or absent queue before opening the graph; a nonempty queue
whose size differs from its cursor remains eligible, including a recreated
shorter queue. A completed Feature whose shared delivery projection is
nonterminal retains its original review and graph identity when it has queued
input.

For an active Feature whose queue is caught up, the sweep checks for
[unresolved Task reviews](../feature/DESIGN.md).
A live owner, interrupted turn or unanswered staged input keeps priority.
Once idle, the Feature can receive one reminder through normal queue delivery.

`REQ-WORKSPACE-PLANNING-RESUME-001` — Restart must resume an interrupted
first planning turn even if its queue input was consumed. Completed turns
must stay complete across repeated startup.

**REQ-WORKSPACE-TASK-RESUME-001**. A restored Task must run its interrupted
assignment once. A new request for changes must still reach the implementer.

**DEC-WORKSPACE-TASK-RESUME-001**. When [queue delivery](kickoff.py) resumes
a pending SWE checkpoint under the graph lock, the same delivery consumes
`TaskResumeRequested` without staging another turn. It advances the cursor
through those bytes and stages other instructions normally. Without a pending
checkpoint, the notice can start recovery. The [interruption test](../../tests/workspace/test_kickoff.py)
uses the real persisted graph and a scripted SWE.

**DEC-WORKSPACE-TASK-HANDOFF-001**. [deliver_validated_tasks](kickoff.py)
runs after the Task graph saves its final checkpoint and during watchdog
startup. A pending coding node still owns its worktree, so delivery from
inside that node would defer its own work. With automation enabled, the
supervisor retries the existing guarded delivery for the owning Feature
and wakes its queue. [Delivery tests](../../tests/task/test_post_validation_edits.py)
verify a single review request for the tested commit before the next poll.

`DEC-WORKSPACE-PLANNING-RESUME-001` — [resume_inflight_graphs](kickoff.py) applies the same eligibility boundary to
interrupted turns, unread events and unanswered staged input. The first Epic
Manager or Feature Lead can checkpoint a tool result after consuming the
initial event and before any role reply exists. A pending first role node
with that tool result and the original human or event input resumes under
the graph lock, even at queue EOF. Tool output alone supplies no authority.
The [restart journey](../../tests/workspace/test_feat_017_restart_convergence.py)
checks that a second startup produces no duplicate turns. A completed-path
Feature with nonterminal review evidence and a physically completed Epic
parent skips checkpoint inspection when no pending recovery names it, the
delivery is nonactionable and its queue is empty. The active parent, a nonempty
queue, an actionable delivery or pending recovery preserves the established
restart path. A generic queued message advances its checkpoint cursor; repair
authority and role invocation still require the existing admitted input and
ownership gates.

`DEC-WORKSPACE-QUEUE-001`: Use the cheap durable queue-size observation and
parent lifecycle evidence before compiling or opening a graph. Batch
[`_retained_feature_deliveries`](kickoff.py) against the merged board snapshot;
legacy unverified review records remain visible in delivery projections while
idle retired teams avoid retaining SQLite connections and graph instances.
The locked delivery path independently rechecks its owning Feature.

[_schedule_queue_delivery](kickoff.py) coalesces process-local jobs.
[_run_queue_delivery_locked](kickoff.py) rechecks eligibility under the graph
lock before resuming checkpointed work or staging new input. Queue offsets and
staged messages persist in the graph checkpoint; scheduling entries and locks
are process-local. Restart reconstructs eligible jobs from durable inputs.

```mermaid
flowchart LR
    Scan[Ordinary queue scan] --> Queue{Nonempty queue?}
    Queue -->|no| Retain[Leave checkpoint unopened]
    Queue -->|yes| Eligible{Active, pending recovery or retained Feature?}
    Startup[Startup resume] --> Historical{Idle completed Feature under completed Epic?}
    Historical -->|yes, no recovery or queued work| Retain
    Historical -->|eligible resume candidate| Eligible
    Eligible -->|no| Retain
    Eligible -->|yes and actionable input| Schedule[Coalesced graph worker]
    Eligible -->|retained Feature with unread input| Schedule
    Schedule --> Recheck[Recheck eligibility under graph lock]
    Recheck -->|retained Feature with generic traffic| Cursor[Advance cursor without a role turn]
    Recheck -->|FeatureReviewConflict| Lead[Stage the conflict for the retained Lead]
    Lead --> Resume
    Recheck -->|active input, admitted repair or interrupted turn| Resume[Resume checkpoint or persist classified queue input]
    Resume --> Invoke[Invoke owning graph and advance durable cursor]
```

For a completed Feature awaiting review, the worker stages a
[conflict notice](../feature/DESIGN.md#owned-review-conflict-resolution)
even when no repair writer is active. It consumes unrelated events in the
same batch without passing them to the Lead. A retry can resume unanswered
conflict input from the checkpoint.

These entry points appear in `cascade-workspace-code`, reached through the
[supervisor component view](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl).
The [completed-recovery kickoff tests](../../tests/workspace/test_completed_recovery_kickoff.py)
exercise empty queues, retired historical Features, explicit completed-team
recovery and completed-team refusal. The [restart convergence tests](../../tests/workspace/test_feat_017_restart_convergence.py)
verify interrupted and staged role input resumes once. Shared authority remains
owned by [the package recovery contract](../DESIGN.md#delivery-and-review-boundaries).

### Invocation evidence

`REQ-WORKSPACE-TURN-EVIDENCE-001`: Process-local graph ownership and persisted
graph state have different lifetimes. Neither a saved next node nor pending
queue work proves that an action executor is running.

`DEC-WORKSPACE-TURN-EVIDENCE-001`: [kickoff.py](kickoff.py) serializes graph
turns with process-local locks and queues. `graph_turn_owner_is_live` observes
admitted turns, unfinished queue work and held graph locks. The existing
[lifecycle gate](../epic/lifecycle_gate.py) counts admitted turns even when
a caller on the owning thread can reacquire its reentrant graph lock. This
keeps Feature closeout pending until the Lead exits. These signals protect
the graph owner.

For verified installation approvals, [submit_dependency_planning](kickoff.py)
returns `retry_required` when drain refuses admission and `queued` on background acceptance. Direct dispatch reports `submitted` only with a receipt. Under the graph lock, `_run_kickoff` skips an
existing handoff receipt and writes one only when `_kickoff_turn` succeeds.
Drain or process loss before pickup leaves the [Epic controller](../epic/dependency_resume.py)
free to retry on approval replay. The action-scoped file under
`.cascade/dependency_operation_locks` survives restart. Losing the worker
after acceptance but before writing the file can replay the same message ID.

```mermaid
flowchart TD
    A[Epic requests planning] --> B{Dispatcher admits work?}
    B -->|Drain| R[Retry required]
    B -->|Queued| C[Worker takes lifecycle and graph locks]
    C --> D{Receipt present?}
    D -->|Yes| E[Skip duplicate]
    D -->|No| F[Attempt graph handoff]
    F -->|Accepted| G[Touch receipt]
    F -->|Declined| H[Leave request replayable]
    R -->|Operator retries| A
    H -->|Replay| A
```

Follow `cascade-epic-code` and `cascade-workspace-code` in the
[workspace views](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl).

Attempt-specific liveness still requires execution evidence. After lifecycle admission and graph-lock
acquisition, `_run_kickoff` brackets the actual graph call with
[begin/end live observations](../recovery_progress/live.py). An action-bound
invocation token names the worker runtime generation, PID, boot and process-start
identity, graph, action generation, attempt and claim. A queued job has no such
token. Matching registered tokens may be refreshed for at most 30 seconds at a
time and never beyond claim expiry; exit, observed process death, changed process
identity, or worker restart removes live support. Inaccessible process identity
is unknown rather than live. `_invoke_role_turn` reads the message count,
invokes the graph, then forwards the new message slice, persisted checkpoint
configuration and starting message ordinal to
[append_planning_turn_to_chat](../war_room/planning_transcript.py).
Checkpoint state survives restart while the local lock and queue evidence do not.
Epic and Feature role messages carry a durable ID before checkpoint commit. An
interruption after that commit but before chat append leaves the same role-reply
source identity for explicit writer
[transcript sync](../war_room/DESIGN.md#recovery-summaries-and-planning-transcripts);
the sync performs no provider turn.
Creating an Epic or Feature integration worktree resolves the current room before
registry publication, then calls
[move_transcript_room](../war_room/chat_store.py) to copy committed history and
publish the new registry owner within the transcript's tracking-root graph fence.
The room incarnation changes, so readers cannot continue an earlier ownership
generation as if it were the same immutable history.
Terminal Epic and Feature retirement performs the inverse operation: after
delivery proof and cleanliness checks, the fenced room move invokes checkout
removal and registry retirement as its owner switch, then publishes the
surviving parent/trunk room with another incarnation. The transcript store
journals the copy and fixed target incarnation before that callback. If the
process dies after checkout removal, a repeated retirement observes the missing
registry owner, verifies routing and the copied destination against the retained
journal, and calls
[resume_transcript_room_move](../war_room/chat_store.py) to finish the index
transition without recreating the checkout.
Committed recovery receipts use the same document ownership resolution: Task
identity is lifted to its owning Feature while Feature and Epic identity retain
their rooms. Multiple resolved owners, missing plans and unsafe work IDs remain
pending. Split product/tracking roots follow the registered document worktree,
while the graph fence remains anchored at the canonical tracking runtime root.

Before a Task graph turn on a coding or testing run, [kickoff](kickoff.py) refreshes
playbooks using the [Task checkpoint contract](../task/DESIGN.md#scoped-playbooks-at-boot).
The existing graph lock serializes the refresh and turn. A refused refresh
returns before graph invocation.

The [model](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/model.dsl)
and [views](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
place the invocation and live-observation functions in `cascade-workspace-code`, below
`cascade-supervisor-components`. The handoff sequence is owned by the linked
War Room design; the broader graph lifecycle is owned by
[the package design](../DESIGN.md#team-execution).
Verification: [live observation tests](../../tests/workspace/test_live_observations.py),
[kickoff tests](../../tests/workspace/test_kickoff.py), and
[transcript tests](../../tests/war_room/test_planning_transcript.py).

## Repository initialization and guidance

`REQ-WORKSPACE-INIT-001`: Initialization in a Git repository creates board columns,
default configuration, runtime ignore entries, and missing role/design playbooks
and the design template under `skills/`. Existing configuration and guidance
remain unchanged, including repository customizations. Repeating initialization
restores missing guidance files. No project design is invented from placeholders.

`DEC-WORKSPACE-INIT-001`: The repository's Markdown playbooks form a data-only namespace package without a Python initializer. The `skills/` tree is packaged as
`cascade._skill_templates`, giving installed distributions and source checkouts
the same authoring guidance without a separately maintained copy. Exclusive file
creation preserves existing files. Agents read the installed repository copies,
so guidance changes follow normal repository review and version control.

Implementation: [initialization](init.py) and [package mapping](../../setup.py).
Verification: [initialization tests](../../tests/workspace/test_init.py) exercise
fresh role-context loading, customization preservation and missing-file repair.
Documentation ownership and semantic review requirements belong to the
[design skill](../../skills/design/SKILL.md).

## C4 code model and rendering contract

- `REQ-WORKSPACE-C4-001`: A code view is a native Structurizr custom view whose
  `cascade.codeComponent` names an existing component semantic ID. Custom code
  elements declare `cascade.parent`, a confined repository-relative
  `cascade.sourcePath`, and a qualified `cascade.sourceSymbol`. Stable IDs and
  the versioned source contract bind model elements, relationships and views.
  Explicit native Code includes must name code elements owned by that view’s component.
  Source paths and scope metadata are validated before use; numeric renderer IDs
  never substitute for semantic identity.
- `REQ-WORKSPACE-C4-002`: Rendering validates the pinned source closure, exports
  semantic/static artifacts, and captures all SVGs and semantic bindings in one
  bounded browser session. Sanitization, exact hit-target bindings, artifact
  hashes and provenance remain mandatory. Cache identity includes the source
  closure, pinned image, binding-adapter format and bytes, artifact schema and
  render settings. A terminal ready row is published only after complete source
  and output byte verification. At most eight process-local results then retain
  bounded filesystem evidence for the exact ledger row, pinned source and
  artifact trees. The terminal ledger keeps the evidence version, row identity,
  entry count and digest of that verified filesystem inventory. On restart, the
  scheduler rebuilds the complete inventory and may trust an exact durable
  evidence match without rehashing source or output contents; it does not trust
  artifact labels alone. Unchanged reads likewise recheck kernel-maintained file
  identity, size, mode and change timestamps without rescanning file contents.
  Missing, extra, malformed, changed or symlinked source or output invalidates
  the evidence and requires complete byte and semantic verification; invalid
  output is a typed failure and cannot publish partial success. Missing or
  mismatched durable evidence on restart also performs that complete check. The
  default total render deadline remains 180 seconds; batching does not relax
  resource or cancellation bounds.
- `REQ-WORKSPACE-C4-003`: Completed snapshots remain readable across renderer
  upgrades using their original persisted identity inputs and source provenance.
  Supported schema-3 and schema-4 artifacts retain their historical identity and
  manifest formats, but require their original complete manifest and output.
  Schema-3 reads reconstruct the pre-versioned image input from the durable
  artifact digest, then prove it against both the operation identity and manifest.
  Tampered identity, provenance or output fails. A pending operation whose
  renderer identity changed fails with refresh guidance instead of publishing
  new renderer output under an old identity.
- `REQ-WORKSPACE-C4-004`: Resolving an already-selected checkout inspects only
  that checkout's Git state, while retaining registered identity and branch
  checks. Full catalog discovery can inspect all registered checkouts. Cached
  SVG validation is reused only for identical bytes, view key and bindings;
  files are reread so changed or missing content is detected.

`DEC-WORKSPACE-C4-001`: Code diagrams use Structurizr custom elements/views rather
than inventing deployable containers for functions and types. The HTTP projection
maps validated code views to the fourth-level navigation contract. Each code
element uses the native metadata field for its source declaration kind. The
[C4 guide](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/README.md#integrated-code-level)
defines the labels and their corresponding declarations. Supplementary
sequence diagrams in owning designs explain behavior without replacing the code
view.

`DEC-WORKSPACE-C4-002`: One trusted binding adapter produces both SVG and binding
metadata for every view, avoiding per-view Java/browser startup and a redundant
stock SVG export. Artifact schema 5 binds the adapter format and digest into both
the cache key and manifest. New admissions use current renderer identity inputs;
completed reads use pinned inputs, allowing upgrades without silently changing
historical evidence.

```mermaid
sequenceDiagram
    participant Consumer
    participant Scheduler as C4RenderScheduler
    participant Renderer as C4ArtifactRenderer
    Consumer->>Scheduler: admit exact closure/settings
    alt identical pending or running identity
        Scheduler-->>Consumer: same durable operation
    else completed identity
        Scheduler->>Scheduler: rebuild complete filesystem inventory
        alt exact durable evidence match
            Scheduler->>Scheduler: retain bounded process-local evidence
            Scheduler-->>Consumer: persisted terminal operation
        else missing or changed evidence
            Scheduler->>Renderer: verify pinned source, manifest and output bytes read-only
            alt complete exact artifact
                Renderer-->>Scheduler: rehydrated ready/empty artifact
                Scheduler->>Scheduler: retain bounded process-local evidence
                Scheduler-->>Consumer: persisted terminal operation
            else corrupt or missing artifact
                Renderer-->>Scheduler: invalid_artifact failure
                Scheduler-->>Consumer: typed non-ready operation
            end
        end
    else new identity
        Scheduler->>Renderer: render verified source snapshot
        Renderer->>Renderer: key closure/image/adapter/schema/settings
        alt cache directory exists
            Renderer->>Renderer: verify provenance, inventory, hashes, bindings and SVG
            Renderer-->>Scheduler: ready/empty cache hit
        else corrupt or symlinked cache
            Renderer-->>Scheduler: invalid_artifact failure
        else cache miss
            Renderer->>Renderer: bounded offline render and atomic publish
            Renderer-->>Scheduler: ready/empty artifact
        end
    end
```

Implementation: [source contract](c4_source.py), [renderer](c4_render.py),
[trusted adapter](RendererBindingAdapter.java), [binding validation](c4_bindings.py),
[scheduler](c4_scheduler.py), [semantic projection](c4_review.py), and
[checkout resolution](architecture_browsing.py). The scheduler checks expired
render leases when it claims work. An abandoned render gets one automatic recovery
attempt. A second interruption releases the slot and leaves the operation
available for an explicit retry. After a terminal render receipt is durable, the
scheduler notifies the Task execution ledger outside its lock. Scheduler startup
replays at most 64 durable pending Task notifications oldest-first and clears
each marker after idempotent reconciliation, so a process interruption cannot
strand attempt-fenced render evidence or make restart work unbounded. Read-only
artifact and board projections do not perform this recovery. Before a terminal
render becomes ready or empty, the scheduler completely rehydrates the artifact
and captures bounded process-local evidence while polls continue to observe the
responsive running state. Later reads reuse that result only while the exact
ledger verification inputs and the complete pinned-source and artifact
inventories retain their file identity, size, mode and change timestamps.
An unchanged restart rebuilds the complete filesystem inventory and accepts its
exact match to the terminal row's durable evidence without rehashing file
contents. Changed evidence or a restart without that exact match requires full
source hashes, manifest, artifact hashes, bindings, SVG and semantic/static
output verification. The
scheduler returns a typed non-ready result when any input is missing or no longer
verifies. Concurrent first readers serialize behind one verification; evidence,
validated source contracts and failures are retained for at most eight operations
and 20,000 filesystem entries. Schema-3 and schema-4
artifacts retain their historical cache-key and manifest shape across renderer
upgrades. The schema-3 ledger artifact supplies its historical image digest, but
the operation identity and manifest must independently agree before reuse. Both
historical schemas receive the same complete output verification as current
schema-5 artifacts. New schema-5 artifacts additionally bind the adapter format
and bytes into both the cache identity and manifest.

Verification: [source validation](../../tests/workspace/test_c4_source.py),
[real renderer and cache](../../tests/workspace/test_c4_render.py),
[bindings](../../tests/workspace/test_c4_bindings.py),
[semantic code metadata](../../tests/workspace/test_c4_review.py),
[upgrade/tamper handling](../../tests/workspace/test_c4_scheduler.py),
[restart corruption refusal](../../tests/workspace/test_architecture_snapshots.py), and
[selected-checkout isolation](../../tests/workspace/test_architecture_browsing.py).

## Work ownership and retirement

[Checkout retirement](integration_worktree.py) requires a reconciled cancelled
descendant and its matching parent decision in both the owning checkout and the
surviving destination. It preserves cancelled status and uses delivery provenance
checks for completed descendants. If the surviving cancellation or feedback is
missing, retirement waits for integration and rechecks the persisted records on
retry. An automatic review replacement uses the [shared replacement
proof](../review_limit_replacement.py) in both checkouts. The destination must
retain the same handoff and completed successor. For an integrated Feature,
the accepted PR source supplies the first-parent Task history when its merge
is an ancestor of the destination. The proof still checks the cards and
retained delivery at the destination revision.

[Watchdog](../watchdog/events.py) can prune the Feature queue before the
Epic checkout retires. When no events remain, cleanup checks the retired
Feature's current direct review receipt and verified merge ancestry in both
checkouts. The accepted publication must identify a unique replacement
commit and omit the cancelled Task. Both Task cards must match the accepted
source, and every file changed by the replacement outside the lifecycle
directories must match its published commit, including deletions. A later
edit to one of those files leaves the checkout in place for inspection.
A partial event history still has to pass the full review checks. The
[retirement test](../../tests/boss/test_review_limit_replacement_closeout.py)
also removes the delivered file after merge and verifies that cleanup stops.
The [Boss closeout contract](../boss/DESIGN.md#child-completion-evidence)
owns the disposition rule. `cascade-workspace-code` links the physical reader and
retirement proof to the Board proof. The [real review journey](../../tests/lifecycle/test_operator_trunk_closure_journey.py)
checks exact descendant survival through checkout removal.


`REQ-WORKSPACE-OWNER-001`: Lifecycle writes resolve exactly one owner from the
work ID, tier and parent lineage, canonical tracking-repository role, registered
checkout identity and expected branch. Epic and Feature registrations own their
documents; a Task document is owned by its registered parent Feature checkout.
Returned graphs are an admitted reconstruction owner. Remote backlog snapshots
are read-only. Missing, conflicting, detached or changed ownership raises an
actionable `MutationOwnerError`; a sibling historical copy never authorizes a
write. Document reads may still project registered checkouts, returned graphs,
backlog snapshots and historical copies.

**REQ-WORKSPACE-OWNER-003**. The board, dispatch and Watchdog must agree
on the current Feature plan. A snapshot carried by another Feature cannot
reopen a completed predecessor, conceal its reactivation or occupy the Epic's
active slot while an approved sibling waits.

**DEC-WORKSPACE-OWNER-003**. [Select the Feature plan](integration_worktree.py)
by checkout first and column second. Prefer its own Feature checkout, then
the parent Epic, then trunk, then inherited copies. A published commit can
predate a local completion move. The reverse happens when a team resumes
work on a completed Feature. Choosing a column globally fails in one of
these two cases. Take the Feature approval timestamp from the same document
as the status and plan. An inherited backlog copy can carry an earlier
approval. Both board scans use this selection, independent of scan order.
The [approval integration test](../../tests/test_approval_dispatch_integration.py)
covers a sibling snapshot, a revised pre-launch approval and automatic Task
dispatch. No extra Git or forge lookup is needed.

`DEC-WORKSPACE-OWNER-001`: Keep `merged_board` and `_meta_preference` as read
projections. A Task checkout can inherit active copies of sibling Tasks.
Rank those snapshots below the Feature owner's backlog card so a watchdog
reversion stays visible. The [stale dispatch test](../../tests/watchdog/test_watchdog.py)
checks this with two Task checkouts. Lifecycle mutation uses `resolve_mutation_owner`, not column rank or
generic worktree-path bonuses. An owned review conflict uses this same registered-owner
proof before merge and before source publication; its clean branch and
checkpointed semantic paths are checked by [Teams](../DESIGN.md#review-publication-safeguards).

`REQ-WORKSPACE-HISTORY-001`: A rejected terminal-history comparison names the
canonical mutation owner for every affected work ID before it offers a repair.
[`preview_terminal_history_repair`](integration_worktree.py) is read-only: it
delegates to `resolve_mutation_owner`, returns owner paths and the prerequisite
to materialize and validate a new exact candidate, and never deletes, moves, or
selects a physical record. Missing split-root, registry, branch, or lineage
evidence remains unavailable. A projection-ranked copy cannot supply authority.

`REQ-WORKSPACE-MERGE-001`: Task, Feature and Epic lifecycle integration accepts
only a freshly materialized exact source/target result whose physical board is
valid and whose pinned target history is retained. The gate re-reads both refs,
merges the proven source object, compares the real index tree with the proven
tree before committing, and refuses target or source movement with a new-proof
prerequisite. Duplicate copies, missing terminal descendants and changed
cancellation feedback remain typed refusals with affected IDs, evidence paths
and canonical-owner action. Refusal does not mutate the target checkout.
The lifecycle preflight reads only the existing registration and checkout; a
missing checkout requires the separate owner-authorized repair path rather than
being recreated before proof. The accepting boundary binds the canonical
product/tracking owner before proof and re-resolves it immediately before Git
mutation, so owner or tracking-revision movement requires a fresh candidate.

`DEC-WORKSPACE-MERGE-001`: Keep exact lifecycle admission in
[`merge_exact_lifecycle_candidate`](branch_synchronization.py), after the
existing activity, branch, inflight-turn, dirty-worktree and source-worktree
preflight. Reuse the Teams-owned private candidate and history proof rather than
persisting a merge receipt or selecting a board copy. A managed Epic activation
pointer may prefer the verified live source document only for that single exact
conflict; unrelated conflicts remain refused.

### REQ-WORKSPACE-STACK-001

[reconcile_managed_stack](branch_synchronization.py) in cascade-workspace-code
enforces [Teams coverage](../DESIGN.md#unpublished-stacked-review-selection)
for a single selected predecessor
under the process and lifecycle locks. A unique common base bounds the incoming
lifecycle diff. The selected predecessor can advance while the dependent
retains product work. Review identities and dispatch state are read-only.
The candidate guard compares the live parent and declared dependencies with
the initial observation before checking review identities and physical records.
Refusal detail includes the dependency heads observed during coverage proof.
Retry resolves live refs and registered checkouts again. An integrated source
is acknowledged without another commit.

```mermaid
flowchart TD
    A[Observe selected stack and reviews] --> B{Unique coverage and lifecycle diff?}
    B -->|Yes| C[Materialize exact merge and prove terminal history]
    C --> D{Canonical board, dependencies, idle owners and stable heads?}
    D -->|Yes| E[Compare staged tree and commit both parents]
    B -->|No| F[Report owner and prerequisite]
    D -->|No| F
    F --> A
```

[Real Git synchronization tests](../../tests/workspace/test_branch_synchronization.py)
exercise refusal, retry and replay.

### REQ-WORKSPACE-STACK-002

Physical proof for an accepted stacked review uses the registered checkout
when present and exact Git commit objects and fetched remote heads when a
predecessor ref has been deleted. The source commit, accepted merge commit,
observed target and intended Epic head are separate inputs; reachability is
checked in the relevant repository before a caller may release delivery.
Missing objects, an unavailable remote or changed head produce a retryable
prerequisite. [`get_integration_worktree`](integration_worktree.py) identifies a
registered local checkout but does not itself prove forge acceptance or create
a replacement branch.

`DEC-WORKSPACE-STACK-002`: Reuse the integration registry and Git object store
as the physical authorities. The caller owns the generation and forge fences;
Workspace does not acquire a review status ledger. The
[native Workspace Code view](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
links the registry lookup and [stack_objects_current](branch_synchronization.py).
With origin configured, a successful advertisement must agree with the forge
head for a retained branch. An empty predecessor advertisement permits exact commit reads
by SHA. The Epic ref must still be advertised. Git replacement objects are disabled throughout this check.

```mermaid
flowchart LR
    Snapshot --> Remote{Origin agrees or ref deleted?}
    Remote -->|yes| Objects[Read or fetch exact commits]
    Objects --> Proof[Check source to merge to observed head]
    Remote -->|no or unavailable| Wait[Refresh observation]
    Objects -->|missing| Wait
    Wait --> Snapshot
```

[Stack tests](../../tests/workspace/test_branch_synchronization.py)
and [stacked recovery tests](../../tests/test_stacked_review_recovery.py) are
the inspectable verification references.

`REQ-WORKSPACE-RETIRE-001`: Checkout retirement preserves the branch until Epic cleanup and refuses a
noncanonical, dirty, locked or currently occupied checkout. Merge ancestry or an
explicit forge merge confirmation gates removal. Before removal, Workspace walks
the registered parent's declared and reverse-linked descendant closure. Feature
retirement first requires the shared delivery phase to be `verified_integrated`,
`terminal_cancelled`, or `terminal_closed`; open, unknown, closed-unmerged, stale,
or locally unsynchronized review evidence refuses before descendant persistence.
When that delivery used an externally advanced original review, retirement first
invokes the same independent Watchdog postcheck and requires fresh merge-object,
exact-SHA CI, approval, architecture and target evidence. A saved terminal phase
or `superseded_unexecuted` disposition cannot replace that proof.
A published Feature has one normalized commit per Task. If normalization makes
the original Task branch unreachable and the parent queue has retired, Workspace
revalidates that publication range from the closed review. The published head
must reach the accepted source, the accepted source must be the native merge's
second parent, and the target must contain that merge.

Epic retirement additionally refuses any current unverified child repair, even
if both terminal documents and forge merge evidence already exist. The same
Boss child-repair gate protects Epic publication. A retirement refusal leaves the merged Epic closed.
Every required descendant must then be canonically terminal and have Task merge
or Feature completion/review provenance. The exact parent owner is the only
persistence destination: absent terminal descendants are committed there and
re-read before removal, while nonterminal, conflicting, ambiguous, unmerged, or
unresolved-review state returns a reason and owner action without changing the
branch, checkout, or registry. Repeated proof after an interrupted commit reuses
the terminal rows already present and never creates a second registry or ledger.
The transcript move journals its destination before checkout removal. Successful
retirement then verifies the path, Git worktree registration and registry entry
are all absent while retaining the branch; replay with an absent registry owner
resumes the existing transcript journal and does not recreate the checkout.

The integrated `cascade-workspace-code` view belongs to
`element.component.workspace` in the [model](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/model.dsl).
Navigate from `cascade-context` through `cascade-containers` and
`cascade-supervisor-components` to Workspace → Code in the
[views](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl).
The model and [source contract](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/workspace.contract.json)
are authoritative; renders are revision-bound derived artifacts.
Pinned implementation-design discovery uses the target-owned
[design mapping](../../architecture/design-mappings.json); distinct child
subsystems, including [Recovery progress](../recovery_progress/DESIGN.md), retain
their own design artifact and owner rather than inheriting the package document.

| Entry point | Inputs, output and state |
|---|---|
| [resolve_doc_worktree](doc_root.py) | Work ID and board → registered checkout; Tasks follow their Feature parent. Missing work raises `NotFound`. |
| [resolve_mutation_owner / doc_filesystem_root](integration_worktree.py) | Work identity, parent lineage, repository role, registry path and branch → one writable owner or actionable `MutationOwnerError`. |
| [preview_terminal_history_repair](integration_worktree.py) | Rejected work IDs → canonical owner paths and a new-candidate prerequisite; performs no mutation and grants no approval. |
| [create_integration_worktree / _prove_integration_checkout_history](integration_worktree.py) | Exact product base plus canonical physical board → a prepared registration, or a typed `CheckoutHistoryRefused` before preparation/registry publication with attempt-owned cleanup only. Task dispatch can report the specific refusal while unrelated Git errors propagate. |
| [VerifiedTrunkWorkspace.verify_history](closeout.py) | Fetched product revision plus canonical board and pinned accepted revision → a target-fenced proof fingerprint or disposable-workspace refusal. |
| [read_closeout_board](closeout.py) | Reads required Markdown records from canonical Epic, Feature and Task document directories at one explicit Git revision. Excludes work-named artifacts outside those directories and recognizes reserved planning evidence and marked amendment diffs using Board's shared evidence classifier. Refuses duplicate, nonregular or invalid lifecycle paths without routing to a different checkout. |
| [merged_board / _meta_preference](integration_worktree.py) | Scan trunk and the Epic and Feature owners once per projection. Task branches retain execution snapshots only. Historical copies there cannot recreate active assignments. Keep Feature approvals with the selected plan. Rank Feature plans by checkout before column. Resolve mutation ownership independently. |
| [preflight_lifecycle_merge_target](branch_synchronization.py) | Source/target work IDs and branches → read-only synchronization check or typed refusal, including `not_active` and `checkout_missing`; repair remains a separate authorized action. |
| [merge_exact_lifecycle_candidate](branch_synchronization.py) | Exact source/target refs → private physical scan and accepted-history proof → fenced matching-tree commit or actionable refusal. |
| [prove_terminal_retirement / TerminalRetirementProof](integration_worktree.py) | Registered parent, fresh external acceptance when applicable, shared Feature delivery phase, exact destination, descendant closure, Git/event/review evidence → canonical terminal readback or an actionable refusal. |
| [terminal_doc_persisted_outside_worktree](integration_worktree.py) | Compatibility Boolean backed by the same descendant-aware proof. |
| [retire_integration_worktree](integration_worktree.py) | Registered identity and merge evidence → removal Boolean after checkout, Git registration and registry absence are observed; refusal preserves registry and checkout. |

```mermaid
flowchart TD
    ID[Work ID + tier + parent] --> Owner[Exact mutation-owner resolver]
    History[Rejected pinned history proof] --> Preview[Read-only repair preview]
    Preview --> Owner
    Owner --> Registry[Canonical tracking role + registered path and branch]
    ID --> Projection[Merged board read projection]
    Registry --> Fresh{External acceptance current, if required?}
    Fresh -->|no| Retain
    Fresh -->|yes| Delivery{Shared Feature delivery terminal?}
    Delivery -->|no| Retain
    Delivery -->|yes or non-Feature| Terminal[Enumerate terminal descendant closure]
    Terminal --> Evidence{Descendant delivery and completion evidence current?}
    Evidence -->|no| Retain
    Evidence -->|yes| Persist[Commit absent records to exact parent owner]
    Persist --> Readback{Canonical readback complete?}
    Readback -->|no or interrupted| Retain
    Readback -->|yes| Gates[Canonical path, merge evidence, clean, unlocked, unoccupied]
    Gates -->|pass| Remove[Transfer discussions and retire checkout, keeping branch until Epic closure]
    Remove --> Observe{Path, Git registration and registry absent?}
    Observe -->|no| Retain
    Observe -->|yes| Done[Surviving transcript owner is canonical]
    Gates -->|refusal| Retain[Retain checkout for recovery]
```

Registry JSON persists under `.cascade/`. Git records branch tips and Markdown
holds lifecycle state. Delivery actions and reviews remain the existing provenance
stores; the retirement proof derives from them and does not persist another state
machine. Restart reconstructs the board from surviving roots and repeats canonical
readback, so a commit made before interruption is reused.

```mermaid
sequenceDiagram
    participant Caller as Publication or admission caller
    participant History as Terminal-history proof
    participant Board as Physical board scanner
    participant Owner as Mutation-owner resolver
    Caller->>History: Exact candidate + pinned accepted revision
    History->>Board: Scan candidate and accepted checkouts independently
    alt retained terminal and cancellation history matches
        History-->>Caller: Revision-bound proof fingerprint
    else split-root or owner evidence unavailable
        History-->>Caller: evidence_unavailable with IDs, paths and revisions
        Caller->>Owner: Preview each affected canonical repair path
        Owner-->>Caller: Owner prerequisite or ownership refusal
    else history mismatch
        History->>Owner: Preview canonical owner paths
        History-->>Caller: Typed refusal; preserve both trees
    end
    Note over Caller,History: Target movement or any repair requires a newly materialized candidate and a fresh proof
```

Lifecycle integration follows the same restart rule: a refusal or changed ref
returns to exact materialization. No green scan or proof is cached across target
revisions, and no cleanup is inferred from lifecycle-column preference.

Registry cleanup follows successful worktree removal; missing-path cleanup checks
Git's worktree registration. This is repository ownership enforcement, not an OS
sandbox.

Verification: [worktree tests](../../tests/workspace/test_integration_worktrees.py),
[document resolution](../../tests/war_room/test_resolve_worktree.py), and
[branch synchronization](../../tests/workspace/test_branch_synchronization.py).
The caller's closeout boundary is owned by [Boss](../boss/DESIGN.md#delivery-and-closeout).


## Local branches after Epic closure

[Branch cleanup](epic_cleanup.py) runs after the Epic closes. The completed
board on trunk supplies the exact Epic, Feature and Task relationships,
including legacy IDs. Only terminal descendants and Cascade's generated
brief, edit, cancellation and closeout names for that Epic are eligible.
Operator branches and remote refs stay untouched.

A published Feature can replace original Task commits. After closure,
Workspace can release a clean, registered Task checkout even when the old
tip is absent from the published history. A live lease, changed checkout,
lock or different branch prevents that handoff. Remaining registered
branches, symbolic refs and branches checked out elsewhere stay in place.

One local Git transaction saves each original tip at
`refs/cascade/closed/<branch>/<sha>` and removes the matching local head.
A changed tip aborts the transaction. After the move, Workspace removes
upstream settings for retired names and leaves custom branch sections
intact. Use `git for-each-ref refs/cascade/closed`
to inspect recovery points and `git branch <name> <recovery-ref>` to recover
a tip. [Workspace tests](../../tests/workspace/test_epic_cleanup.py) cover
scope, rewritten history, concurrent updates and safe replay.

## Server-resolved preview snapshots

`REQ-WORKSPACE-C4-005`: A trusted server-resolved architecture selection can pin
code, mapping and documentation revisions independently of the checkout's later
HEAD. Creating that snapshot preserves the same descriptor identity, source
validation, rendering bounds and persisted failure behavior as normal context
selection; it does not change the checkout or accepted review lineage.

`DEC-WORKSPACE-C4-003`: `ArchitectureSnapshotStore.create` resolves a context and
then delegates to `create_selection`. The latter is an internal authority boundary,
not an API for arbitrary client revisions. HTTP callers must authorize selections
before invoking it. The War Room uses this entry point for immutable project
projection commits and binds preview pairs to server-generated association
evidence; preview policy is owned by the
[War Room comparison design](../war_room/DESIGN.md#committed-planning-comparisons-and-project-previews).

Verification: [snapshot tests](../../tests/workspace/test_architecture_snapshots.py)
cover a server-selected base remaining pinned after HEAD advances, distinct
snapshot identities and an unchanged checkout HEAD. Existing snapshot and scheduler
validation applies to these selections as well.


## Derived comparison rendering

`REQ-WORKSPACE-C4-006`: A comparison graph is derived only from the authorized,
pinned current/proposed semantic projections. It retains removed elements and
relationships, merges reviewed renames, and renders both old and new connections
when relationship endpoints change. Distinct displayed graphs have independent
derived identity mappings so changes in another scope cannot overwrite their
labels or connections. Views with identical
semantic identities, labels, types, descriptions and connection endpoints reuse
one layout, preventing arbitrary dependency reordering between levels. Their
navigation, diff states and before/after metadata remain specific to each view.
Missing endpoint evidence and ambiguous derived identities fail explicitly.

`DEC-WORKSPACE-C4-004`: [c4_comparison.py](c4_comparison.py) materializes a temporary
Structurizr custom-view source closure and submits it to the existing durable
[C4RenderScheduler](c4_scheduler.py). This projection flattens conflicting
containment into labeled graph elements; original parent and source metadata stay
in the comparison details. It does not modify authored C4 source, accepted
snapshots, publications, or Git refs. The source digest includes both snapshot
identities; scheduler persistence, cache validation, resource limits and native
SVG binding checks remain in force. Derived bound IDs map back to the original
per-view targets only after validated artifact loading. Internal label
suffixes satisfy Structurizr's global name/relationship uniqueness constraints;
only those generated suffixes are removed from the bound SVG before delivery,
retaining the original rendered labels. Color and interaction are applied by the
shared viewer.

`REQ-WORKSPACE-C4-007`: Combined rendering is bounded to 100 views, 5,000 target
occurrences and 2 MiB of generated source. A response permits at most 4 MiB per
SVG and 16 MiB of combined SVG text. Exceeding a bound is an explicit error, never
a truncated comparison. Pending or failed renders never become a ready graph.
Polling reuses the same render identity and pinned inputs.


`REQ-WORKSPACE-C4-008` — Inventory and selected-view reads must share the
authorized current and projected snapshot pair. Compare the committed entry
point, full include closure and contract under the resolved mapping. Equal
inputs can reuse a verified semantic inventory with matching renderer settings
and source provenance. Rebind source links to the authorized side revision.
Unresolved mappings, absent models and incomplete artifacts require explicit
states. Changed inputs require [compute_c4_semantic_diff](c4_diff.py) across
both complete semantic indexes. A change to a shared element or relationship
can affect every view containing it. Return view keys, levels, side presence
and change status before returning target detail or layout bytes.

[comparison_targets and attach_comparison](c4_comparison.py) bind the selected
overlay to the view key, both snapshot IDs and verified render identity.
[comparison_batch](c4_comparison.py) retains bindings for up to eight batches
by ledger, owner, pinned pair and renderer settings. A cold miss reconstructs
the bounded source and recovers its operation by content identity. A warm hit
uses only the selected member’s bindings and rechecks the scheduler result.
Verified empty exports contribute zero views and retain their semantic status.
Explicit retry of a failed verification checks the durable row under the queue
lock. [C4ArtifactRenderer.prepare_retry](c4_render.py) moves invalid output aside
before rendering from the retained closure. Valid cache entries remain reusable. Inventory and
navigation must avoid starting a renderer per selection or transferring
unselected SVGs. [C4RenderScheduler](c4_scheduler.py) owns durable operations,
leases and verified artifacts. On restart, retry the same authorized pair,
reattach to pending work or reuse validated results. A missing or invalid
artifact cannot supply a partial overlay. The [War Room sequence](../war_room/DESIGN.md#single-diagram-architecture-differences)
owns panel retry and explicit refresh when the project advances.

[preview_fingerprint](architecture_snapshots.py) includes repository/mapping identity, the committed model,
contract and transitive local view/include inputs, renderer settings and adapter
identity. Equality is a reuse hint, never an authorization decision. Different
code revisions may share architecture content; source inspection still resolves
the authorized side revision. Changed inputs are classified from complete
semantic indexes, not from filenames. [The semantic index](c4_diff.py) retains
up to four verified workspace byte strings with their semantic IDs and view sets.
Every read checks the pinned digest before reuse. Revision-specific associations,
source links and rename decisions are resolved per pair. Inventory and selected
detail can be rebuilt from the validated snapshots; the scheduler ledger remains the owner of
render progress and recovery. When the queue is full, the snapshot ledger retains
the rejected descriptor without an operation. Explicit retry on the authorized
pair calls [ArchitectureSnapshotStore.retry_admission](architecture_snapshots.py)
to rebuild the pinned closure and verify its render identity and fingerprint.
Bounded admission precedes attaching the operation to the original snapshot
under the ledger lock. Repeating admission after interruption reuses the scheduler
identity even when the branch has advanced.

The first selected overlay may admit a bounded multi-view layout batch; later
selections reuse that operation and bind only the selected verified SVG through
[comparison_svg](c4_comparison.py). Batch
construction is separate from response assembly: inventory reads neither attach
combined layouts nor deliver per-target metadata. The existing view, target,
source and SVG limits apply before caching and before response delivery. An
invalid artifact is refused and retried through the same scheduler identity;
no selection creates an independent renderer process lifecycle.

Verification: [comparison tests](../../tests/workspace/test_c4_comparison.py)
cover semantic union, reviewed renames, endpoint rewiring, native rendering,
verified SVG delivery and scheduler/cache reuse. The authored
`cascade-comparison-render-code` view links the graph builder, source closure and
scheduler to their actual source functions.

### Durable architecture publication reconciliation

Authenticated planning publication persists the pinned intent and exact affected
work hold before starting bounded rendering. The existing watchdog maintenance
pass replays up to four pending or unreleased terminal publication operations per
pass in fair order, even if their originating role has exited or the service
restarted. The [reconciler](architecture_publication.py) reads the atomically
replaced review store outside the lifecycle lock to find retained holds.
The snapshot only nominates candidates. Discovery rechecks the operation
under the lifecycle lock and only releases a matching hold. A concurrent
publication remains eligible on the next pass. Per-operation OS locks
serialize agent discovery and supervisor replay during rendering. Terminal success,
failure and supersession are persisted before the matching hold is released;
a restart repairs an interrupted release, without clearing a successor's hold
or authorizing an unreviewed architecture tuple. Board polling remains read-only.

### Retained Feature queue discovery cost

Startup and ordinary queue discovery batch completed-Feature delivery projections
through one read-only board/registry scan per pass rather than rescanning every
registered checkout for each completed Feature. Multi-row delivery also selects
the current live repair generations from one atomic recovery-ledger read; board
serialization reuses its already-selected board snapshot. This is advisory selection only;
the locked delivery path independently rechecks the exact owner before any turn.

Architecture review checks every file in a proposed C4 closure against the proposing work’s registered checkout. The contract still verifies the declared owner of each fragment. This keeps a retained checkout for an earlier fragment author from being mistaken for the branch under review.

[Planning publication](architecture_publication.py) uses the design reference's
`owning_work` to distinguish a local proposal from an amendment addressed to
an ancestor. The design's module directory alone cannot select an Epic.
`REQ-WORKSPACE-AMENDMENT-001` — A mixed-owner amendment must identify
the conflicting path before it can hold approval or consume render capacity.

`DEC-WORKSPACE-AMENDMENT-001` — For amendments, [require_authoring_owner](architecture_authoring.py) checks the
design, contract and every proposed source against the amendment owner before
creating a publication operation, holding approval or scheduling a render.
Authoring rechecks ownership when staging. A mismatch identifies the expected
owner, conflicting path and recorded owner so the Architect can correct the
request in the same turn. Local reviews retain [contract-bound fragment
ownership](c4_closure.py). Existing publication history stays unchanged.
[Publication tests](../../tests/workspace/test_architecture_publication.py)
exercise both routes and verify that early refusal leaves no hold.

Projects set `architecture.require_planning_evidence` in the target project
configuration to require an owner-published proposal at Epic role sign-off and
before Feature Task execution. The gate checks the exact plan revision, pinned
design and model bytes, current baseline, and completed semantic C4 comparison.
A proposal carries a C4 change or a reason to keep the model. It separately
includes a committed owning design edit or a `design_no_change_reason`. This
reason participates in the review tuple when present. The gate reads the
existing review store and leaves human approval and lineage promotion to their
existing boundaries.

During Feature execution, the original planning proposal remains admissible
when its plan is unchanged and every subsequent architecture file change on
the Feature's first-parent history comes from a recorded merge of a completed
child Task. The current working bytes must match the committed delivery. This
also applies when the original review tuple has been marked stale by those
deliveries. Review, approval and closeout continue to validate their own exact
architecture evidence.

Concurrent renders for the same snapshot publish a single cache directory. A second publisher verifies and serves the winning manifest when the destination already contains the finished export.

Pinned C4 review verifies the renderer settings stored with the binding. A whole-second timeout serialized as an integer or a float is accepted only when one representation reproduces the exact recorded render identity. Remaining settings, closure bytes and semantic digest are checked.

Feature retirement preserves comment threads alongside the transcript. Epic retirement also transfers its child Feature transcripts and comment histories to the surviving checkout before removing the registry entry. Matching histories replay idempotently. Colliding comment IDs retain their original source records in the tracking archive and receive distinct destination IDs with replies attached to their original thread.

Historical architecture replay reads the accepted generation for each exact review unit, including earlier generations on an Epic branch. Reconciliation records a design cited by both parent and child once under the child’s leaf designs.

[Terminal retirement proof](integration_worktree.py) rechecks Feature repairs
and descendant delivery before removing a checkout. For an Epic with verified
remote delivery, local HEAD must contain the accepted merge. A dirty, missing
or behind checkout can defer removal while the Epic remains Done. Older Epic
receipts without a landed source still require a fresh review, physical board
proof and synchronized operator trunk.

### Epic approval transition proof

The [Watchdog planning postcheck](../watchdog/DESIGN.md#periodic-team-delivery-observation)
can supply the canonical approved Epic path to
[`require_planning_architecture`](architecture_review.py) while checking the
original proposal. [`_verify_epic_approval_transition`](architecture_review.py)
requires a single plan-touching commit with one parent and one changed regular
file at the owning active plan path. The parent still matches the pinned plan
and its path history. Replaying canonical document serialization with the
approval timestamp and Board update date must reproduce the committed bytes.
The current committed and working document must still match that approval.
The design, model, baseline and C4 impact checks continue against current
architecture evidence. This read path has no approval or dispatch authority.
`cascade-workspace-code` links the verifier to the architecture gate.


### Delayed mandatory review queue delivery

A reserved repair Task shares the Feature's incident allowance. While its
parent owns a live turn, dispatch and queue delivery leave the child's
input unread for the next watchdog sweep. The same input then starts the
SWE with the original budget. This wait issues no model call or review.

The [locked queue delivery](kickoff.py) preserves an unread mandatory owner
authority event when its current persisted failure has the same material
generation but is no longer fresh. This is a read-only freshness fence, not
new admission or queue authority. A later authoritative observation of the
same failure lets normal cursor delivery consume the original event; changed
material remains subject to the existing owner-generation checks. Agent and
Task recheck freshness immediately before constructing the metered provider
turn (see [Agent](../agent/DESIGN.md#mandatory-review-owner-turns)).
The [Workspace Code view](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
links `_run_queue_delivery_locked` to `_mandatory_queue_refresh_pending`.
Verification: [Feature recovery journey](../../tests/test_late_repair_convergence.py).

### Lifecycle and mutable architecture evidence destinations

`REQ-WORKSPACE-OWNER-002` — Preserve product-trunk commits and working/index
bytes during automated lifecycle operations. Under
[REQ-ROOT-CHECK-002](../../DESIGN.md#periodic-delivery-checks), system provenance
requires an exact operation, destination and matching commit/tree or content
digest; file names, author, message and directory are not ownership evidence.
Historical pointer and relocation commits are not retrospectively classified.
The [Board writer contract](../board/DESIGN.md#automated-lifecycle-writer-boundary)
owns the document-store interface.

| Writer | Authority and destination |
|---|---|
| [activate_epic_on_worktree](../epic/activation.py) | Human admitted brief revision → registered Epic worktree, or split tracking document. Automated activation does not commit a trunk pointer. |
| [_activate_epic / _relocate_active / _place_task_active](../watchdog/dispatch.py) | Exact admission and selected branch → integration owner; Task parent pin and active status belong to Feature. Retain operator copies rather than committing their deletion. |
| [resolve_mutation_owner](integration_worktree.py) | Canonical registry identity, path, branch and parent → one document mutation owner. |
| [_complete_epic_trunk_pointer](../boss/epic_complete.py) | Manual, colocated pointer completion only. Automated remote closeout records delivery before local synchronization. |
| [ArchitectureReviewStore](architecture_review.py) | Target workspace runtime authority `.cascade/architecture-review-units.json`; review tuples, decisions, gate policy, accepted lineage and promotion journal persist together, independent of architecture source destination. |
| [ReconciliationReceiptStore](reconciliation.py) | Authorized exact implementation-to-architecture receipts append to target runtime `.cascade/reconciliation-receipts.json`, even when planning/designs live in tracking. |
| [Epic impact baseline](../epic/impact_decisions.py) | Reads the same review store, including exact accepted-lineage identity, not a separate working-file registry. |

`REQ-WORKSPACE-REVIEW-READ-001` — A display lookup must observe a
replaced review ledger during the request. Approval and mutation checks
must remain independent of display reads.

`DEC-WORKSPACE-REVIEW-READ-001` — For a War Room review read, [ArchitectureReviewStore](architecture_review.py)
can reuse one decoded runtime ledger on that request's store instance.
Lookup methods recheck device, inode, size, modification and change timestamps.
Replacement invalidates the snapshot even when size is unchanged. Missing
runtime state falls back to the normal legacy provenance checks. Writers
load a private tree and approval gates use independent stores. No projection
snapshot is shared across requests or used as a durable approval.
[Review store tests](../../tests/workspace/test_architecture_review.py)
check a single decode for unchanged reads and reload on replacement.

`DEC-WORKSPACE-OWNER-002` — Keep mutable review and reconciliation evidence in the existing
target runtime directory, alongside the publication receipts. The tracked
`architecture/review-units.json` and `architecture/reconciliation-receipts.json`
remain inspectable historical evidence.
If no runtime registry exists, the store permits a read-only baseline from
matching committed legacy bytes; the first ordinary mutation records source
repository, revision, path, digest, initialization operation and destination in
the same registry. A dirty, staged, deleted or untracked legacy file refuses
initialization; no legacy bytes are removed or rewritten. Restart reads the
runtime registry, not a changing working file. Acceptance, promotion and
publication still require the existing exact tuple and pinned artifact gates.

```mermaid
flowchart TD
    Read[Read or mutate review / receipt state] --> Exists{Runtime store exists?}
    Exists -->|yes| Runtime[Read runtime store]
    Exists -->|no| Legacy{Legacy bytes available and exact committed match?}
    Legacy -->|absent| Empty[Empty store]
    Legacy -->|exact match| Baseline[Read pinned state and bind provenance]
    Legacy -->|unproved| Block[Preserve legacy evidence and refuse]
    Runtime --> Gate[Existing review / acceptance / reconciliation gate]
    Empty --> Gate
    Baseline --> Gate
    Gate -->|ordinary authorized mutation| Atomic[Atomic runtime store replacement]
    Atomic --> Runtime
```

The [Workspace Code view](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
links `automated_product_checkout`, `resolve_mutation_owner`,
`ArchitectureReviewStore`, `ReconciliationReceiptStore`,
`record_reconciliation_receipt` and `validate_reconciliation_closeout`; the [source contract](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/workspace.contract.json)
binds their identities. The same actors, container and process boundaries
remain in place: the registry resides in the existing local workspace, not a
new service or isolation boundary.
[Review store regressions](../../tests/workspace/test_architecture_review.py)
cover the baseline, restart, preserved dirty legacy bytes, and unchanged
review gates.

### Revision-bound reconciliation receipt authority

`REQ-WORKSPACE-RECONCILIATION-001` — The authorized
[record_reconciliation_receipt](reconciliation.py) writer validates the exact
implementation, inspected designs, lineage, baseline, affected C4 views and
promotion holds under the existing lifecycle lock. Its
[ReconciliationReceiptStore](reconciliation.py) retains earlier and stale
receipts in order and atomically appends a distinct receipt. Identical replay
is idempotent; the first authorized append (including a replay of a committed
receipt) initializes the runtime store. Explicitly injected paths do not
consult a second store or perform default legacy initialization.

Before initialization, an exact regular committed legacy blob must agree
with the target index and worktree bytes. Absent legacy evidence means an
empty store; malformed, untracked (including ignored), conflicting, dirty,
staged or missing committed bytes refuse without altering the source or index.
Passive reads do not initialize. The first write rechecks the baseline and
retains its source repository, path, commit, SHA-256 digest, operation and
runtime destination. This is read/initialization provenance, not proof of
ownership of historical operator-trunk changes. Once initialized, runtime
state is authoritative across restart regardless of later legacy changes.

| Consumer | Evidence boundary |
|---|---|
| [validate_reconciliation_closeout](reconciliation.py), [lifecycle gate](../lifecycle_review_gate.py) | For Epic closeout under rollout, require the current implementation receipt, accepted baseline and promotion gates. Task integration and Feature PRs use Feature review. |
| [Architecture context](architecture_context.py) (`_target_commit_evidence`) | Live receipt-bound commits that remain reachable; unreadable evidence is unavailable. |
| [Architecture browsing](architecture_browsing.py) (`_read_receipt_state`) | Same live receipts for revision associations with pinned review units; not a second authority. |
| [Watchdog postcheck](../watchdog/incident_postcheck.py) (`record_team_delivery_restoration`) | Independently invokes the validator for the original owed head; restoration does not establish delivery acceptance. |
| [Historical inventory](historical_inventory.py) (`_receipt_commit_map`) | Reads `architecture/reconciliation-receipts.json` from the requested committed historical revision only; runtime append cannot change pinned inventory evidence. |

The native [Workspace Code view](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
(`cascade-workspace-code`) binds the store, authorized writer, validator, live
context and browsing readers, and separate pinned historical reader. The
Watchdog Code postcheck invokes the same validator. Verification:
[receipt persistence and refusal](../../tests/workspace/test_reconciliation_receipts.py),
[historical inventory](../../tests/workspace/test_historical_inventory.py),
[team postcheck](../../tests/watchdog/test_team_delivery_receipt_journey.py)
and [current-policy Epic closure](../../tests/lifecycle/test_operator_trunk_closure_journey.py).

## Revision-pinned prompt context

[Architecture context](architecture_context.py) inventories the latest owned
review artifacts and pinned ancestor references for a planning or SWE turn.
The initial prompt carries artifact identity, owner, repository, path, exact
revision and a read-only Git command for the pinned content. Agents retrieve
relevant sections on demand. Full design, contract and model bodies are
available through the existing repository reads and full context reader;
prompt assembly does not load those bodies. Colocated and split repository
references resolve against the correct target or tracking repository. The
existing scope and historical evidence rules continue to govern artifact access.
Verification: [pinned context and read commands](../../tests/workspace/test_architecture_context.py).

## Periodic delivery queue fence

[The existing graph delivery writer](kickoff.py) calls
[filter_team_delivery_events](../watchdog/team_delivery.py) before staging a
team-delivery recovery inquiry. An ordinary batch takes precedence; a sole
inquiry is revalidated under the lifecycle fence against its original material
and unspent budget. An Epic planning inquiry carries a single accountable role.
The [Epic graph](../epic/graph.py) applies that role fence before provider
preflight. A staged inquiry can resume from the existing checkpoint after
Watchdog revalidates the original scope and clock evidence. The byte cursor
remains the durable consumption authority:
ordinary input advances the full batch once, without replay. A suppressed
inquiry can be re-admitted by the [Watchdog adapter](../watchdog/DESIGN.md#periodic-team-delivery-observation)
only after the original obligation is independently checked; an unread copy
or pending graph checkpoint joins existing delivery. Restart reopens the same
cursor and claim, not the ordinary input. [validate_reconciliation_closeout](reconciliation.py)
validates the exact owed implementation revision and applicable architecture
evidence; advancing the queue offset cannot substitute for this proof. These
entry points are included in `cascade-workspace-code`. The
[Watchdog adapter](../watchdog/DESIGN.md#periodic-team-delivery-observation)
retains unproved obligations after interruption.

### Operator checkout evidence

The inspection generation includes staged object identities and hashes of changed
working bytes. Its twenty displayed paths are a preview. The detached history
workspace contains the fetched target. Private preservation has its own full
readback contract.

`REQ-WORKSPACE-CHECKOUT-RECOVERY-001` requires an exact registered Epic or Feature,
objective and original gate. [Capture](operator_checkout_recovery.py) rechecks
`inspect_operator_trunk` against the configured branch and remote, then binds
product and tracking identities, both heads, their unique merge base, operation
markers, the raw index and stage entries, and a digest of the physical working
inventory. The inventory covers the union of committed, staged and non-ignored
untracked paths, with explicit absences, file modes and symlink bytes. Unsupported
Git operations, index states, missing data, or changed observations hold recovery.
Capture is bounded to 50,000 entries and 256 MiB of physical file data. Git
commands for private evidence have 60-second per-command deadlines.

`DEC-WORKSPACE-CHECKOUT-RECOVERY-001` keeps a mode-0700 local capture under the
product Git common directory at `cascade-checkout-recovery/<capture-id>`.
The operator-facing identity is the capture ID and the
`refs/cascade/recovery/original` ref in that capture's `git` repository. This ref
retains the original local history. Separate refs retain the exact target and
staged tree. The bare repository owns an independent object pack, and the
capture directory stores the raw index, content-addressed physical bytes and
checksummed manifest. A detached private worktree rebuilds the index and files
and compares stage entries, bytes, modes and absences before atomic admission.
Only completed captures are addressed by their manifest digest. Restart
reopens that digest and repeats verification. An interrupted copy leaves only
private temporary evidence. Fetch may refresh Git target metadata. The
operator's branch, index and worktree are read-only during capture and rehearsal.

`REQ-WORKSPACE-CHECKOUT-RECOVERY-002` binds rehearsal to a verified capture and
the exact configured remote target. The accountable caller supplies the paths
within the objective. For those paths the rehearsal compares merge-base,
committed, staged and physical working material against the fetched tree.
It identifies already delivered and cancelling changes and uses Git's
three-way file merge for overlapping regular-text edits. Divergent additions,
deletions, binary edits, symlink edits and file/directory collisions can require
a decision. Scope outside the objective remains recoverable as unrelated
material. Missing scope, ambiguous layering, ignored-file collisions and
target drift hold the candidate. The private receipt records path classifications
and, when proved, three candidate tree IDs and working mode overrides. The
capture and rehearsal identities carry evidence into a later independently
authorized application.

```mermaid
flowchart TD
    Observation[Fresh trunk inspection and registered owner] --> Capture[Copy index, objects and working bytes]
    Capture --> Restore[Rebuild and compare in a detached private worktree]
    Restore -->|Exact and current| Saved[Admit local capture and recovery ref]
    Capture -->|Interrupted| Hold[Retain operator checkout and hold]
    Restore -->|Mismatch or drift| Hold
    Saved -->|Restart or rehearsal| Reopen[Verify saved refs and reconstruct again]
    Reopen -->|Proved| Replay[Replay scoped intent on exact target]
    Reopen -->|Missing or corrupt| Hold
    Replay -->|Drift or ambiguity| Hold
    Replay -->|Proved| Result[Record private candidate trees and classifications]
```

The [Workspace Code view](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
links capture, reconstruction, reopen and rehearsal to the inspection entry
point. Its model pins the source declarations for exploration. The
[real Git recovery scenarios](../../tests/workspace/test_operator_checkout_recovery.py)
exercise diverged cancelling history, distinct index and working bytes,
isolated restore, restart, interruption, drift and scoped replay.

[Epic PR preparation](../review.py) uses the verified detached remote
workspace independently of the local checkout and its recovery state. The [registered review controller](../boss/epic_complete.py)
records remote completion before attempting a safe local fast-forward.
Local checkout preservation can defer worktree retirement while the delivered
Epic stays closed. See [Boss remote acceptance](../boss/DESIGN.md#epic-remote-acceptance)
for the gate and [operator decision delivery](#operator-decision-delivery)
for the scoped request and restart contract.

```mermaid
flowchart TD
    Inspect[Inspect configured branch, local bytes and fetched head] --> Eligible{Clean and on target lineage?}
    Eligible -->|No or unknown| Hold[Return both heads and the preservation prerequisite]
    Eligible -->|Yes| Proof[Verify physical history in detached checkout]
    Proof --> Fence[Inspect again and compare generations]
    Fence -->|Moved| Hold
    Fence -->|Same| Apply[Fast-forward if needed]
    Apply --> Verify[Read final local head, fetched target and physical proof]
    Verify -->|Mismatch| Hold
    Verify -->|Match| Receipt[Return observed sync result to Boss]
```

Follow `cascade-workspace-code` from the Service component view to
[inspect_operator_trunk and synchronize_operator_trunk](branch_synchronization.py)
and [_fetch_target and VerifiedTrunkWorkspace.verify_history](closeout.py).
A retry starts with fresh inspection even after a process stops following the
fast-forward. The [real Git closeout journey](../../tests/lifecycle/test_operator_trunk_closure_journey.py)
exercises this interface through accepted-review closeout.

### Authorized checkout application

`REQ-WORKSPACE-CHECKOUT-RECOVERY-003`: [reconcile_operator_checkout and
_apply_authorized](operator_checkout_application.py) consume the current queued
local-apply answer on the original action. The exact evidence reference binds
the gate, capture and rehearsal. The writer also checks the registered owner,
objective, configured branch and remote, fetched target and any accepted merge.
The action retains intent and observed outcome under its decision request ID
without changing the incident generation or creating another action.

The admitted result places the configured branch at the fetched target and
installs the rehearsed stage entries and physical working inventory. The
committed replay tree remains available privately alongside the original local
history. Compatible material remains staged, unstaged or untracked on the
operator checkout as specified by the rehearsal. Unrelated material outside
that scope stays recoverable through the capture. The private result and
original refs have no publication authority. The
[shared review contract](../DESIGN.md#delivery-and-review-boundaries) governs
any proposed correction.

The lifecycle lock serializes action updates at the tracking root. A
product Git common-directory lock serializes Cascade trunk writers. Under
that lock the writer reopens the capture and replays the exact private
rehearsal. It takes the Git index lock and prepares a compare-and-set ref
transaction before rechecking the raw index, stage entries, physical bytes
and modes, operation markers, owner, merge base and remote target. Guarded
directory-relative renames refuse destination collisions and retain displaced
inodes inside the capture directory so concurrent writes to an open file
remain recoverable. The private `application-*/paths.json` map identifies
their paths under the corresponding `displaced` directory. The writer
compares the displaced bytes and modes as well
as the live index and working bytes. This requires same-filesystem atomic
rename support. Unsupported file/directory replacements, lock contention,
unavailable proof and partial writes retain an actionable recovery reference.
The Git locks fence cooperating Git writers. Editor writes remain possible
between observations, and an editor can keep writing to an already displaced
inode in private storage.

```mermaid
flowchart TD
    Start[Current action and exact local answer] --> Open[Reopen capture and repeat private rehearsal]
    Open --> Compare{Fresh checkout and displaced bytes}
    Compare -->|Exact captured start| Intent[Persist intent and take Git locks]
    Intent --> Fence{Current owner target and input material}
    Fence -->|Exact| Apply[Guard file writes and install ref and index]
    Apply --> Compare
    Compare -->|Exact rehearsed output with intent| Observed[Record local application once]
    Compare -->|Changed partial or unproved| Wait[Keep capture and displaced bytes for a new decision]
    Fence -->|Changed| Wait
    Observed --> Postcheck[Boss rechecks original gate]
```

Restart compares the current checkout to the captured input and the exact
rehearsed output. An intent with matching output can settle once without
another write. An exact start can retry under current authority. Ambiguous
state keeps the recovery locations and leaves the gate waiting.
Explore Workspace from `cascade-supervisor-components` into
`cascade-workspace-code` for the writer and restart entry points in the
[native views](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl).
The [real Git application tests](../../tests/workspace/test_operator_checkout_application.py)
exercise cancellation, compatible layers, target and checkout drift, restart
before the receipt and independent closeout.

## Operator decision delivery

`REQ-WORKSPACE-OPERATOR-001` routes a scoped Epic or Feature decision through
the exact registered owner and its normal checkpoint. The planning dispatcher
supplies owner and role to [publish_operator_request](operator_decisions.py).
The service proves canonical document lineage and the live registered branch.
The request waits on its action while independent queue input remains eligible.
The periodic owner check continues postchecks and preserves the existing allowance
while the decision controls replay.
The [Task ledger](../task/DESIGN.md#operator-decision-ledger) owns request and
answer persistence. War Room can import the bounded passive reader
`read_operator_decisions` from the Workspace decision module.

`DEC-WORKSPACE-OPERATOR-001` uses the product graph queue and tracking action
ledger in split projects. The [War Room answer handler](../war_room/operator_requests.py) passes the
[local operator attribution](../war_room/DESIGN.md#local-operator-authority) from the listener boundary to [submit_operator_answer](operator_decisions.py). The submitted
action, request, generation and displayed evidence reference bind the answer.
Submission and [replay_operator_answers](operator_decisions.py) reconcile the
same event under the lifecycle lock. A saved answer with an unavailable owner
waits. A surviving append is joined by exact dispatch identity and payload.

```mermaid
sequenceDiagram
    participant Owner as Scoped planning role
    participant Ledger as Task action ledger
    participant Human as Local operator
    participant Queue as Workspace owner queue
    participant Graph as Owner graph and provider meter
    Owner->>Ledger: Publish bounded generation and evidence
    Human->>Ledger: Compare displayed identity and save first answer
    Note over Ledger,Queue: Startup or identical submission recovers an interrupted delivery
    Ledger->>Queue: Append or rejoin stable event
    Queue->>Ledger: Save queue acknowledgement
    Queue->>Graph: Stage exact input and advance checkpoint cursor
    Graph->>Ledger: Recheck owner, generation and original budget
    opt Epic planning obligation
        Graph->>Ledger: Check original admission and observation clock high-water mark
    end
```

[kickoff_graph_queue_event and resume_inflight_graphs](kickoff.py) use the
ordinary queue-ahead and interrupted-checkpoint paths. Operator answer events
stage individually, so the exact answer remains the input of its scoped turn.
[operator_answer_turn](operator_decisions.py) rechecks current authority and uses
the dispatch identity as the provider operation identity.
[`operator_team_evidence_current`](../watchdog/team_delivery.py) re-observes the
original obligation. For Epic planning it requires the current clock to be at
or beyond both the original observation's admission time and the persisted
observation high-water mark. Clock rollback refuses the provider turn and
retains the saved answer, queue receipt and original allowance. The incident meter
refuses replay of an existing reservation. A settled provider receipt remains
delivery evidence. The owner rechecks the displayed material before acting and
the independent Watchdog postcheck evaluates restoration.

### Checkout generation handoff

[Checkout decision reconciliation](operator_checkout_decision.py) is the
handoff from the [checkout recovery contract](#authorized-checkout-application)
to the shared operator request. Earlier checkout decisions retain their owner action.
Automatic Epic closeout can fast-forward a clean checkout. A merge never
authorizes moving operator edits. Only replay of an explicit operator choice
can apply the rehearsed change at the bound target and record its receipt.
Earlier preflight decisions remain available for replay until publication.
New PRs require no checkout decision. The first request requires a rehearsed intent
conflict. Workspace preserves and proves the original checkout before asking
the operator to keep it in place or retain its work in private recovery and
align local trunk. The request binds the gate and registered owner, current
checkout generation, capture, classified rehearsal, and exact local
application rehearsal. Closeout additionally binds the recorded review
generation, route, accepted merge and target. A summary of path changes
carries layer and intent metadata and omits private file contents and
local-only names. Missing evidence leaves the gate waiting.

The [answer verifier](operator_checkout_decision.py) compares the saved binding
with fresh Git, index and working-byte evidence before the first answer is
saved. The guarded writer rechecks those inputs again before effects.
Drift supersedes the request. An authenticated admission refusal can refresh
its presentation without applying it. The original gate can also publish fresh
evidence on the same action. An identical admitted answer retains its
original event and historical result. The owner queue consumes the exact
checkout event before advancing its checkpoint cursor and resumes the
original gate deterministically. Crash recovery rejoins the saved answer
or append, and the writer settles an interrupted mutation only on exact
output readback.

```mermaid
sequenceDiagram
    participant Gate as Explicit checkout recovery
    participant Workspace
    participant Ledger as Original action and owner queue
    Gate->>Workspace: Inspect obstructed operator trunk
    Workspace->>Ledger: Bind captured originals and private rehearsal
    alt Current authenticated answer
        Workspace->>Ledger: Save answer and rejoin one event
        Note over Workspace,Ledger: Restart finds the same answer or event
        Ledger->>Gate: Resume original gate for registered owner
        Gate->>Workspace: Recheck and apply the chosen local result
        Gate->>Ledger: Record independent gate readback
    else Checkout or target changed
        Workspace->>Ledger: Mark stale and retain recovery
        Gate->>Workspace: Observe fresh input for a successor decision
    end
```

`cascade-workspace-code` reaches the binding, verifier, replay and gate receipt
declarations in [operator_checkout_decision.py](operator_checkout_decision.py).
The [War Room decision contract](../war_room/DESIGN.md#stored-observation-and-operator-submission)
owns presentation. The [Boss acceptance contract](../boss/DESIGN.md#epic-remote-acceptance)
owns independent closeout. The [real-Git checkout journey](../../tests/workspace/test_operator_checkout_application.py)
exercises the normal gates and changed-input and interrupted-queue paths.

The [native views](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
connect Workspace and the Task ledger in the Service component and Code views.
[Decision replay scenarios](../../tests/workspace/test_operator_decisions.py)
exercise the action ledger, queue, checkpoint and metering boundaries.
The [canonical Epic planning scenario](../../tests/watchdog/test_epic_planning_recovery.py)
exercises the original Watchdog action with current and rolled-back clocks.


### Cancellation commands and operator delivery

The [Workspace Commands Code view](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
`cascade-workspace-commands-code` links [main and its cancellation dispatcher](../cli.py).
`cascade cancel` resolves the configured product and tracking roles and runs the
[Board lifecycle](../board/DESIGN.md#child-cancellation-and-parent-feedback).
`--supersession-id` resumes a displayed admission only with its matching reason.
`cascade cancel-disposition` submits the action ID, request ID, generation and
evidence reference through the [shared operator answer service](operator_decisions.py)
using the local operator identity.

Workspace records the same authenticated answer used by War Room. A cancellation
choice applies through Board as a deterministic operation. The existing ledger
retains its application receipt, and startup replays a saved answer whose
application was interrupted. A stale owner or conflicting response keeps the
record for inspection and leaves the lifecycle hold in effect.

## Visual context ownership

`REQ-WORKSPACE-VISUAL-001` — Visual review takes an explicit product checkout,
surface and visual specification. The product owns its visual inputs even when
the tracking repository owns its architecture. This implements the
[REQ-ROOT-VISUAL-CONTEXT-001](../../DESIGN.md#2-goals).
[ProjectContext.design_path](types.py) locates the architecture destination used
by [resolve_design_ownership](architecture.py). Visual resolution uses
ProjectContext's repository roots and reserves architecture filenames and paths,
so it does not need to resolve or mutate the architecture mappings.

`DEC-WORKSPACE-VISUAL-001` — A tool requiring conventional filenames receives
copies in a private directory. This keeps generated documentation away from
mapped architecture files. Only explicit existing product-side PRODUCT.md and
UI-DESIGN.md destinations are eligible for an authorized edit. A fresh run
resolves current inputs again.

The [Workspace Code view](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
(`cascade-workspace-code`) links the implemented
[visual context interface](visual_context.py).

| Interface | Contract |
|---|---|
| `resolve_visual_context` | ProjectContext, product-relative surface file and explicit UI-DESIGN.md path → VisualContext containing absolute, checked paths; PRODUCT.md is at the target root. |
| `stage_visual_context` | VisualContext and optional explicit token paths → context manager yielding StagedVisualContext (private cwd, relative target and conventional document paths). Sources are reopened, copied without links, and scratch is removed at exit. Token files beneath the visual document directory retain both product-relative and document-relative paths. |
| `validate_visual_destination` | ProjectContext and explicit product-relative existing document path → checked absolute edit destination. Cooperating callers recheck their selected destination before an authorized edit. |
| `VisualContextError` | Refusal for missing, ambiguous, aliased, conflicting or unsupported inputs and destinations. |

Colocated target ownership and distinct, disjoint target/tracking roots are
supported. The adapter rejects traversal, absolute paths, case-ambiguous
components, symlink and hard-link aliases, architecture names and reserved
metadata paths. It stages one regular surface file and explicitly supplied
token files. Other source files, dependencies and runtime assets require their
own scoped evidence. The caller verifies tool-resolved paths, target existence
and context content before using output. Architecture links in copied visual
text can be unresolved in scratch; callers retain the original links and
inspect full staged text when the engine emits a summary. Generation writes conventional files
and any sidecars in scratch; applying reviewed text requires existing
repository authorization and a fresh destination check.

```mermaid
flowchart LR
  Inputs[ProjectContext and explicit paths] --> Check{Unique and confined?}
  Check -->|yes| Stage[Reopen and copy selected files into private cwd]
  Stage --> Verify{Tool selected intended files?}
  Verify -->|yes| Review[Review candidate and recheck selected destination]
  Verify -->|no| Stop[Refuse and discard staged output]
  Check -->|no| Stop
  Review --> Cleanup[Remove private copies]
  Stop --> Cleanup
  Cleanup -->|new operation| Inputs
```

An exception exits the context manager and removes scratch. Abrupt process
termination can leave temporary files; they have no authority and later runs
create a fresh directory. No persistent runtime state is needed. This is a
cooperating-code path and ownership boundary. Unrestricted shell access or
concurrent hostile filesystem mutation requires separate isolation.

[Visual context tests](../../tests/workspace/test_visual_context.py) exercise
colocated and mapped tracking layouts, resolution refusals, generation candidate
application, cleanup, restart and optional pinned engine context and lookup.
The [local usage guide](../../README.md#visual-context-for-ui-work) describes
verification and maintenance.

## Advisory UI verification

`REQ-WORKSPACE-UI-AUDIT-001` — Scoped UI verification binds the admitted
product checkout and source identities, selected visual context, approved tool
identity, declared source coverage, command outcomes and findings to each
work evidence artifact. Missing or mismatched inputs, unsupported sources,
command failures, exceeded bounds and interrupted runs remain observable.

`DEC-WORKSPACE-UI-AUDIT-001` — Advisory analysis runs on demand with the
explicit visual context interface above. It uses private copies of scoped
sources, bounded local tool processes and existing work artifacts. The
Workspace component owns this tooling because source selection and context
identity are checkout responsibilities. The existing Task callers supply
scope and review evidence through their ordinary playbooks and lifecycle.
The browser fixture uses actual UI sources and representative synthetic data;
qualitative critique and technical audit use the approved guidance. A static
pattern scan covers only the rules and inputs it can analyze. Findings are
advisory; delivery validation and approval retain their existing contracts.

`DEC-WORKSPACE-UI-AUDIT-002` — Planning and the audit CLI share one versioned
directory under the product trunk so sibling worktrees can use the same
files. The [Epic declaration](../epic/DESIGN.md#software-dependency-verification-and-bootstrap)
offers these paths for the matching guide on Linux x86-64. Existing Epic-local
manifests use explicit paths. Discovery and auditing never install software.

```mermaid
flowchart TD
  A[Admitted project and scope] --> P{Tool selection}
  P -->|Explicit pair| B[Resolve context and inventory scoped sources]
  P -->|Project tools| T[Resolve versioned paths from product trunk]
  T -->|Symlink| Stop[Refuse invocation]
  T -->|Valid paths| B
  B --> C[Stage fresh copies and verify dependency pins and context]
  C --> D[Analyze each selected file with bounded processes]
  D --> E[Recheck source, context, revision and dependency identities]
  B -->|refused| F[Record incomplete evidence]
  C -->|failed| F
  D -->|interrupted or limited| F
  E -->|changed| F
  E -->|current| G[Atomically publish advisory evidence]
  F --> G
  G --> H[Review alongside rendered evidence and guidance]
  G -->|fresh rerun| A
```

The [runner module](ui_audit.py) supplies the following entry points in the
[Workspace Code view](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
(`cascade-workspace-code`).

| Interface | Contract |
|---|---|
| `planning_tool_paths` | Suggests shared paths only when the local guide contains the matching adapter version and both expected digests. |
| `project_tool_paths` | Resolves the versioned archive and engine paths and rejects symlinks. |
| `main` | Accepts either `--project-tools` or both `--archive` and `--engine`, alongside the project roots, scope, visual context and fresh output path. Conflicting selections fail before scanning. SIGTERM interrupts the audit. Exit 0 denotes complete evidence and exit 1 incomplete evidence. |
| `run_ui_audit` | ProjectContext plus explicit inputs → advisory JSON evidence. Calls visual context resolution and staging, verifies approved digests/metadata/version, checks native context and lookup, scans per file and rechecks identities before publishing. |
| `select_sources` | Declared paths → sorted source rows with selected digests, exclusions, unsupported types and refusal reasons. Regular HTML, HTM, CSS and JS files are supported. Inventory, aliases, file counts and sizes are bounded. |
| `run_bounded_command` | Explicit argv, cwd, private environment and limits → outcome, exit, elapsed time and bounded streams. Uses Python subprocess and selectors, terminating the process group on failure. |

The process budget is 30 seconds per command, 180 seconds per audit attempt
and 32 KiB per stream. A source inventory can explicitly exclude vendor,
generated and hidden directories. Exit 2 with valid native findings is a
completed scan; missing output, failed invocations or linked stylesheet
diagnostics leave coverage incomplete. The artifact records its own run ID,
source revision, input and dependency hashes, coverage, command outcomes
and findings. A fresh rerun uses a distinct output destination and leaves
earlier evidence intact. An interrupted invocation can publish an incomplete
artifact; abrupt termination may leave scratch, which has no evidence
authority. The visual context manager removes copies on ordinary or
exceptional exit. The runner has no persistent runtime state.

[Runner scenarios](../../tests/workspace/test_ui_audit.py) exercise bounded
commands, source selection, approved native findings, incomplete evidence,
interruption, cleanup and fresh reruns. [Source contract tests](../../tests/workspace/test_c4_source.py)
and the [browser journey](../../tests/war_room/test_architecture_browsing_browser_journey.py)
exercise ownership, pinned source declaration validation and Code navigation.
The [local usage guide](../../README.md#advisory-static-ui-audit) defines
the reproducible invocation and evidence interpretation.

## Late Epic planning notes

**REQ-WORKSPACE-PLANNING-RETIREMENT**. After [verified closure](../boss/epic_complete.py),
[retire_integration_worktree](integration_worktree.py) can preserve an unmerged
tail on the original Epic branch. The accepted two-parent merge must be reachable
on trunk. Its second parent must lead directly to the checkout tip through a
linear history changing only `docs/epics/2_active/_planning/<epic_id>_*.md`.
Every commit is checked with rename detection disabled. Branch and checkout
tips are rechecked before removal. The clean checkout, descendant proof, locks
and discussion transfer remain mandatory. Other divergence requires recovery.
The [Git retirement tests](../../tests/workspace/test_integration_worktrees.py)
cover preserved notes, unrelated changes and dirty checkouts.

## Live team activity

[Kickoff](kickoff.py) signals the [process-local board channel](../board_changes.py)
when it enqueues or finishes work and enters or exits a model turn.
`live_graph_owners` reads the existing lock and queue state. An open
[War Room](../war_room/DESIGN.md#local-progress-and-long-running-closeout)
uses that evidence to distinguish team activity from a saved checkpoint.
The signal never starts a turn or grants dispatch authority.

## Equivalent planning snapshots

**REQ-WORKSPACE-PLAN-RESTORE-001** permits an Epic or Feature planning check to reuse
the original pinned document when a later commit restores exactly the same
bytes. The latest commit touching that path in the registered owner checkout
must be the supplied revision. Both commits must remain readable. The working document
and index must agree with the checked commit. A changed body, approval field,
symlink or missing pin requires a fresh check.
For independent histories, `_verify_current_blob` checks the owning HEAD,
index and working bytes against each pinned design, contract and model source.
The original review unit remains the restart reference.

**DEC-WORKSPACE-PLAN-RESTORE-001** limits the exception to the planning gate
in [architecture_review.py](architecture_review.py). It compares the whole
document digest so a transient status change cannot hide a change to scope.
Artifact validation, child delivery proof, baseline and design checks remain
independent. The review store retains the original revision and any stale
status. This permission cannot approve a new review tuple or an Epic plan.

## Preserving plans during branch updates

**REQ-WORKSPACE-SYNC-PLAN-001** keeps a live Epic plan in its owning
checkout when an otherwise clean trunk merge would install the generated
operator pointer over it. [Branch synchronization](branch_synchronization.py)
stages Epic merges before commit, checks the exact branch, owner, generated
body and staged path, and restores the original plan from the pre-merge
commit. Unexpected pointer content stops the update. The existing conflict
and dirty checkout checks still apply. An active copy on another branch
cannot reopen a completed integration owner for an ordinary lifecycle merge.

**DEC-WORKSPACE-SYNC-PLAN-001** prevents a fast-forward from silently replacing
the plan. A clean Git merge alone does not distinguish an operator pointer
from planning content. For dependent Feature updates, verify the unpublished
target before synchronization. Inspection remains local in Git workspaces.

The [SWE session context](in_flight_turn_watchdog.py) uses a monotonic start
token on the existing in-flight binding. An exiting session can finalize only
its own timing. This token provides no evidence of useful worker progress.

An aborted merge must leave the checkout free of merge state. If another
writer advances HEAD during the abort, return `target_changed` and ask the
owner to verify the new head. A failed recovery has no authority to reset
another writer's commit, index or files.

For an Epic whose base advances after another Epic reaches trunk,
[`_update_integration_branch`](branch_synchronization.py) reads the current
configured base and registered checkout without recreating a missing Epic owner.
[`_inspect_epic_advance`](branch_synchronization.py) compares the incoming head
with the unique merge base. Only board Markdown paths with work IDs qualify for
automatic staging. Product changes require owner integration even when disjoint.
A private Git merge candidate reports conflicts without touching the checkout. [`_epic_refusal`](branch_synchronization.py)
identifies both refs and commits, the owning Epic and the retry prerequisite.
The original recovery action retains this observation across restart.
The updater checks writer state, index, tracked and untracked bytes and both
heads again before merging the observed commit.
[`_preserve_live_epic`](branch_synchronization.py) retains the owning plan when
the incoming tree contains its exact generated pointer;
[`_prune_stale_completed_epic_pointers`](branch_synchronization.py) removes a
stale pointer only when the incoming base contains that Epic's completed
document. Dirty checkouts, in-flight writers and other conflicts stop the
update. The [team retry entry](../team_branch_recovery.py) reuses the original
action and reobserves the refs on retry. This path uses Git commits and the
registered checkout as its durable state; restart does not rely on an in-memory
merge attempt. The native `cascade-workspace-code` view links the branch update
and live-plan guard; the [model](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/model.dsl)
and [source contract](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/workspace.contract.json)
identify their declarations.

```mermaid
flowchart TD
    A[Read current Epic base and registered checkout] --> B{Clean and idle?}
    B -->|no| W[Retain bytes and report owner prerequisite]
    B -->|yes| P{Lifecycle paths only?}
    P -->|no| R[Report heads and product review or conflict paths]
    R --> G
    P -->|yes| C[Recheck owner and stage pinned merge]
    C --> D{Exact generated pointer only?}
    D -->|yes| E[Retain owning plan and commit merge]
    D -->|other conflict| F[Abort and report conflict paths]
    F --> G[Owner repairs and retries original action]
    G --> A
```

## Delivery replay

[same_delivery_commit](branch_synchronization.py) uses Git without replacement
objects to verify full commit IDs and compare trees, Task trailers and ordered parents for ordinary and
two-parent delivery commits. [delivery_evidence_is_current](../task_rollup.py)
requires the original Feature target and a clean Task checkout. Restart reads
the queued receipt again. Missing objects or changed content require renewed
validation. See `cascade-workspace-code`.

```mermaid
flowchart LR
    Retry --> Heads{Clean and target current?}
    Heads -->|yes| Proof{Exact source or equivalent tree and parents?}
    Proof -->|yes| Queue[Reuse original queued receipt]
    Heads -->|no| Wait[Resolve checkout or refresh validation]
    Proof -->|no| Wait
```
