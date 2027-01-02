# Agent runtime design

Purpose: normalize provider discovery, credentials, model selection, role turns, incident metering, and MCP transport. Interfaces are `run_role`/`RoleTurn`, capability preflight, planning sandboxes, and MCP wrappers used by tier graphs. Owns `REQ-AGENT-001` (bounded provider-neutral turns), `DEC-AGENT-001` (capabilities are checked before launch), `REQ-AGENT-RECOVERY-001` (incident-related provider work consumes its original allowance before launch), and `DEC-AGENT-RECOVERY-001` (the shared adapter boundary reserves and settles Task-owned operation receipts).

Evidence: source and test references are linked from the implementation, navigation, state, failure, and isolation sections below.

Known gaps: activation-selection declarations are absent from the pinned Code contract and require exact-lineage reconstruction before publication.

Backlog `model_preferences` are authoring guidance, not executable provider
selections. The Agent boundary continues to accept only resolved concrete
provider/model settings through `RoleTurn`; authoring, persistence, and any
preference resolution remains read-only until selection admission succeeds. A
brief read or edit cannot launch provider discovery or a role turn.

## Coding session activity

**DEC-AGENT-ACTIVITY-001**. When the local CLI advertises JSON events, the
[Codex adapter](codex_cli.py) reads completed tool items during SWE turns.
It keeps a count and the latest timestamp for [Task monitoring](../task/DESIGN.md#validation-activity)
and returns the final agent message. Plain planning turns and older CLI versions keep
the text path. Architect Task reviews and Lead integration reviews also use JSON
when available. The Task MCP server has a 15-minute call deadline so
long validation can return its result within the provider turn. The
[CLI test](../../tests/agent/test_claude_codex_cli.py) checks a large result
and a final message through a subprocess pipe.

## Feature review context

[Planning turns](graph_turn.py) supply both Feature roles with the running
supervisor's replacement and delivery status. The Architect also receives any
pending review IDs missing from recent messages. The [review tool](mcp_wrappers.py)
appears in the Architect’s catalog. The Architect groups material findings
in one response, can replan a replacement and can name an unfinished
sibling with `wait_for_correction` to defer verification until integration.
When revisions differ, inspect the diff and reuse evidence that still covers
the requirements. Explain which results need a fresh check and why.
See [Feature review](../feature/DESIGN.md#approval-evidence-and-readiness).

**REQ-AGENT-REVIEW-ACTIVITY-001**. Attribute live review activity only to
the pending Task review that triggered the Architect invocation or the
integrated Feature that triggered the Lead invocation.
Other requests supplied as prompt context remain pending. No command,
argument, output or model text may enter the progress snapshot.

**DEC-AGENT-REVIEW-ACTIVITY-001**. [The planning runner](planning_turn.py)
carries the Task review ID or integration Feature ID on [RoleTurn](types.py). [register_turn](turn_registry.py)
records the UTC start on the existing live turn. The [Codex reader](codex_cli.py)
matches test invocations in command start events and tracks their item IDs
until completion. Overlapping suites share one interval. Providers without
command events expose review time alone. The registry drops the observation
on return, failure, cancellation or process exit. This avoids stale activity
after restart and avoids a write to the Task ledger for each tool event.

See `cascade-agent-code` in the [native views](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl),
the [review handoff scenario](../../tests/lifecycle/test_approval_to_rollup_scenario.py)
and the [live browser scenario](../../tests/war_room/test_ui_render.py).

## Activation inventory and mapping

`REQ-AGENT-MODEL-001`: Activation uses explicit provider/role/size mappings and
a fresh normalized inventory to produce one complete provider selection. Model
size, reasoning, and Flex evidence are explicit fields; model names are never
interpreted as capability evidence.

`DEC-AGENT-MODEL-001`: [`resolve_activation_selection`](activation_readiness.py)
maps every role preference through
[`ModelsTable.size_roles`](../watchdog/config.py), stamps stable
[`inventory_identity`](activation_readiness.py) and
[`configuration_identity`](activation_readiness.py) values, and delegates the
candidate to [`admit_work_selection`](selection_admission.py). Missing mappings,
unavailable providers, incomplete legacy replacements, stale identities, and
capability mismatches return credential-free
[`ActivationReadinessError`](activation_readiness.py) values. No mapping fallback
or persistence occurs at this boundary.

`REQ-AGENT-MODEL-002`: A confirmable selection carries its source document
revision and a canonical fingerprint over provider, complete role models,
reasoning, and team Flex. [`activation_selection_fingerprint`](activation_readiness.py)
uses only these concrete, non-secret values. The Watchdog recomputes it before
persistence, so a malformed handoff cannot authorize activation.

```mermaid
sequenceDiagram
    participant Activation
    participant Inventory as Fresh provider inventory
    participant Mapping as Configured role/size mapping
    participant Admission as Selection admission
    Activation->>Inventory: Read normalized model/capability evidence
    Activation->>Mapping: Resolve every required role
    alt stale identity, missing role, or unavailable provider
        Mapping-->>Activation: Typed readiness refusal
    else complete one-provider candidate
        Mapping->>Admission: Concrete models, reasoning and team Flex
        alt capability mismatch
            Admission-->>Activation: Typed admission refusal
        else supported
            Admission-->>Activation: Confirmable selection and identities
        end
    end
```

Normal verification is covered by
[`test_maps_every_role_deterministically_and_admits_capabilities`](../../tests/agent/test_activation_readiness.py).
Missing mappings, stale inventory, capability mismatch, and explicit legacy
replacement are covered by the adjacent focused cases. Configuration parsing is
covered by
[`test_provider_size_role_mapping_is_explicit_and_strict`](../../tests/watchdog/test_config.py).
The accepted-selection transaction cases are in
[`test_activation_selection_transaction.py`](../../tests/watchdog/test_activation_selection_transaction.py).

`REQ-AGENT-MODEL-003`: After admission, the versioned `accepted_selection`
record is runtime authority. [`resolve_accepted_backend`](../watchdog/model_resolve.py)
verifies its concrete fingerprint, inventory/configuration identities, and the
mirrored provider, role models, reasoning, and team Flex before returning a
backend. Preference-bearing documents without the record and any drift fail
closed before graph seeding or provider launch. Documents predating preference
admission retain the explicit legacy resolver for compatibility.
The integrated [accepted-selection lifecycle scenario](../../tests/watchdog/test_accepted_selection_lifecycle.py)
exercises activation persistence, unchanged descendant handoff, all three boot
consumers, restart replay, and readiness-fingerprint refusal without launching a
provider turn. Execution preflight reads the resolved canonical live work
document rather than a retained historical trunk backlog copy; stale launch
pins still fail closed. Inventory identity binds normalized capabilities rather
than the refresh timestamp; freshness is checked separately at admission.

[Execution preflight](execution_preflight.py) checks the full role selection
during active work. For a completed Feature the [selection check](selection_preflight.py)
covers the retained Lead and Architect. A retired SWE default cannot block
open PR review. A fresh successful check of both planning roles clears an
older execution blocker that included that default. Stored failed actions
retain their recovery scope. Reopening the Feature restores the full check
before Task dispatch. [Provider tests](../../tests/agent/test_execution_preflight.py)
cover the transition and rejection of unavailable planning models.

## Implementation and navigation

The [package component index](../DESIGN.md#architecture-navigation) connects
`cascade-context` → `cascade-containers` → `cascade-supervisor-components` →
`cascade-agent-code`, owned by `element.component.agent`. The authoritative
[model](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/model.dsl)
and [views](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
contain real implementation declarations; the sequence below supplements them.

| Entry point | Responsibility and boundary |
|---|---|
| [run_planning_role_turn](graph_turn.py) | Resolve checkpointed role/provider/model selections, recheck capability and call the tier runner. Tier graphs own checkpoints. |
| [_run_sandbox_turn](planning_turn.py) / [PlanningSandbox](planning_sandbox.py) | Use the assigned team checkout, construct scoped tools and collect tool effects; clean up per-turn scratch files. |
| [dispatch_planning_tool](mcp_wrappers.py) | Dispatch through the role catalog and owning tier's guard. A tool result establishes only that operation's outcome. |
| [RoleTurn / RoleResult](types.py) | Carry launch settings, canonical incident-turn identity and validated direct/manual/periodic/audit/briefing/provider-switch/parent/replacement-action route, text/status, tool effects, recovery report and normalized physical invocation receipt. |
| [ProviderInvocationReceipt](types.py) | Preserve provider/model/invocation ID; independently qualified input, output and cached-input usage; cancellation/output bounds; and outcome. Cached input is evidence within input usage, never an added token total. |
| [admit_provider_turn / settle_provider_turn](provider_metering.py) | Reserve a paid turn and worst-case model runtime immediately before dispatch, then charge measured runtime and settle each usage dimension on the same operation. |
| [run_role](adapter.py) | Suppress terminal reconciled launches, check installation/credentials, register a live turn, enforce incident admission and dispatch Cursor, Claude, Codex or the test provider. |
| [run_codex_role](codex_cli.py) / [run_subprocess_turn](cli_common.py) | Check CLI tool-host support, pass per-turn MCP settings and execute the CLI. Unsupported tool hosting fails before the repair turn. |
| [register_turn / cancel_live_turns](turn_registry.py) | Track in-process task/PID identities and request cancellation during worker drain. This registry is not a durable incident ledger. |
| [report_provider_recovery](recovery_contract.py) | Preserve action/checkpoint identity in the provider result. A completed provider turn does not establish the original incident's postcondition. |

```mermaid
sequenceDiagram
    participant Graph as Tier graph / durable checkpoint
    participant Planning as Planning runner / scoped tools
    participant Adapter as run_role
    participant Provider as Provider transport
    participant Owner as Owning tool adapter / durable action
    Graph->>Planning: Authorized role inputs and recovery evidence
    Planning->>Adapter: RoleTurn
    alt Reconciled terminal recovery
        Adapter-->>Planning: No-launch result
    else Eligible turn
        Adapter->>Adapter: Provider and credential checks; register live turn
        Adapter->>Owner: Reserve original incident + claim + invocation operation
        Owner-->>Adapter: Permit or typed refusal
        Adapter->>Provider: Launch with scoped tool configuration
        Provider->>Owner: Production tool request
        Owner-->>Provider: Guarded result or precise refusal
        Provider-->>Adapter: Text and process status
        Adapter->>Owner: Settle normalized invocation evidence exactly once
        Adapter-->>Planning: RoleResult with recovery identity and invocation receipt
    end
    Planning-->>Graph: Result and tool effects; remove scratch
```

## State, failure and isolation

`DEC-AGENT-001` keeps capability checks ahead of provider launch so an unavailable
tool host cannot silently substitute an unguarded workflow. Planning and SWE
callers retain their separate tier catalogs and guards. `PlanningSandbox` selects
a working directory and temporary files; it does not create OS isolation.
Provider permission mode controls provider-level restrictions, and `yolo`
explicitly disables optional provider sandboxing. MCP guards cannot constrain
arbitrary provider shell access. A C4 component is not a security sandbox.

### Delegated implementation ownership

`REQ-AGENT-DELEGATION-001`: Planning role prompts distinguish checkout access
from implementation ownership. An Epic or Feature team may author its assigned
planning artifacts, inspect committed child changes and run review checks. It
routes corrections to delegated work through child recovery or a fixer Task
and preserves competing local edits. The Feature Lead owns reconciliation of
an authenticated PR conflict. For that turn the repair directive supplies the
exact commits and permitted paths, asks the Lead to validate the result and
commit the merge, and leaves publication to Cascade. In default permission
mode Codex receives workspace write access for this turn. Ordinary planning
permissions are unchanged. Only a conflict repair turn receives `report_repair_progress`, both before
opening a stacked PR and while repairing an existing review.
Cascade supplies the Feature and action identity. The Lead may update docs and C4
freely, name further implementation files with a reason, run focused checks and
report unresolved blockers. The controller checks the merge before publication.
For a `FeatureReviewConflict` notice, the [planning directive](graph_turn.py)
asks the Lead to verify the live PR, reproduce the merge in isolation and
handle the result through the existing review workflow. The notice supplies
diagnostic evidence without granting a write or publication action.
This is a coordination rule; it does not claim OS-level enforcement against
arbitrary provider shell access. The independent merge cleanliness gate remains
authoritative. See [Feature delivery ownership](../feature/DESIGN.md#delegated-task-delivery-ownership).

Verification: [role prompt regressions](../../tests/watchdog/test_role_skills.py).

### Scoped skill and tool delivery

[run_planning_role_turn](graph_turn.py) resolves role-default playbooks and
formats their paths and text into the role prompt using the admitted planning
checkout selected by [planning_skill_root](../watchdog/role_skills.py). [mcp_tool_catalog and
build_planning_custom_tools](mcp_wrappers.py) expose planning schemas through
the MCP and Cursor transports respectively, including the optional `skills`
string array and Markdown `body` for `mint_task`. `body_stub` remains a legacy
alias. Both Feature roles can use `revise_task(task_id, body)` for a full
[assignment update](../feature/DESIGN.md#writing-and-clarifying-assignments).
Only the Architect is offered `review_task`. At a positive revision limit the
Architect can use [one focused correction](../feature/task_review.py) when a
validated original is converging. Role prompts keep this option and the
requirement to test observable behavior available on older product branches.
The SWE selects affected checks, including indirect callers, and can omit
the command for configured validation or changed and matching tests.

**REQ-AGENT-MCP-001**. The tool catalog and its handlers must come from the
same controller, including when the product contains an older Cascade checkout.
[Planning and SWE tool servers](mcp_project_context.py) use the running Python
interpreter in safe-path mode and explicitly supply the controller import root.
The product remains the working directory. The server removes its import path
from the environment before running product commands so tests exercise the
Task checkout. The [restart preflight](../workspace/update_preflight.py) uses
the same import precedence. The [subprocess tests](../../tests/agent/test_mcp_project_context.py)
place a conflicting package in the product and run both tool servers. See the [transport tests](../../tests/agent/test_mcp_stdio_transport.py).

The optional `repair_request_id` and
`repair_verifier` arguments apply to repairs. The authenticated Feature Lead or Feature Architect
may supply these repair arguments; the dispatcher binds the invoking Feature
and repository and rejects caller authority overrides. `publish_review_resolution`
requires a role of the invoking Epic or Feature tier and accepts only the action
identity and optional authorized paths. The implementation and
verification reservation checks remain in the [Feature owner](../feature/DESIGN.md#delivered-repair-and-publication-recovery).
Their guarded dispatch uses the owning tier tool. The ordinary Epic and Feature
CLI turns use their registered checkout as cwd and receive an MCP configuration
built from the current tier registry. The default Codex adapter provides
explicit workspace-write for SWE turns. Planning turns retain the provider's
default sandbox policy or the configured explicit yolo mode. Provider credential
resolution and tool-host support are separate from the supervisor's forge access;
review mutation authority follows the shared review recovery boundary. A playbook is prompt context; tool authority
remains governed by the tier catalog and existing guards. The
`cascade-agent-code` view identifies these transport entry points.
See [Watchdog skill resolution](../watchdog/DESIGN.md#architecture-authoring-skill-delivery),
[Task prompt delivery](../task/DESIGN.md#scoped-playbooks-at-boot), and
[provider transport tests](../../tests/agent/test_mcp_stdio_transport.py).

### Planning authority

[Planning prompts](graph_turn.py) direct the active Feature team to update
its plan when implementation reveals a necessary change. Explain differences
from the approved Epic plan in the Feature PR. Shared Epic constraints remain
with the Epic owner.
The [publication tool](mcp_wrappers.py) explains that the design reference
selects the proposal owner. Use the planning work ID for a local review and
retain the declared C4 fragment owners. A design owned by an ancestor selects
a separate amendment path. The [Workspace gate](../workspace/architecture_publication.py)
enforces the distinction before rendering.

### Bounded turn input

**REQ-AGENT-JOURNEY-001**. A physical provider dispatch made inside an active
SWE Task session is timed locally by
[`begin_provider_stage` / `settle_provider_stage`](provider_metering.py). The
opening capture contains only Task ID, attempt number, opaque attempt identity,
repository root and monotonic start. Settlement delegates to the Task-owned
bounded writer, so a sessionless planning turn creates no Task evidence and a
late completion cannot attach to a replacement attempt. The provider-turn row
shares the SWE-session overlap group; transport wait rows can therefore refine
observable outside-tool time without being double counted with the enclosing
turn or session.

The Task-owned
[`journey_observations_enabled`](../task/execution.py) measurement setting is
checked before provider-stage capture. Disabled observation therefore avoids
the monotonic timing capture while the provider dispatch, invocation receipt,
incident-budget admission and settlement, failure handling, and Task attempt
remain unchanged.

**DEC-AGENT-JOURNEY-001**. Provider timing is attribution evidence, not provider
authority, billing evidence or authorization. Existing invocation receipts and
incident-budget settlement remain authoritative for paid turns, known tokens,
failure class and conservative interrupted use. Prompt text, model output and
credentials never enter journey observations. The native
[`cascade-agent-code`](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
view connects provider settlement to the Task observation boundary.

The [role prompt builder](graph_turn.py) includes the most recent contiguous
transcript within a 128,000-character history budget. Earlier messages remain
available in work records. Planning and SWE turns include a revision-pinned
architecture inventory with on-demand reads, as described by the
[Workspace context contract](../workspace/DESIGN.md#revision-pinned-prompt-context).
The [Codex launcher](codex_cli.py) refuses input over the provider's observed
1,048,576-character limit before starting the CLI and reports the input size.
Provider input refusal is distinct from an implementation or validation failure.
Verification: [transcript bounds](../../tests/agent/test_message_history.py)
and [Codex launch checks](../../tests/agent/test_claude_codex_cli.py).

The CLI helper uses a 3,600-second default timeout and kills/reaps the direct
process on timeout. The live registry cancels its asyncio task and signals its
recorded PID on drain. These mechanisms do not establish a hard bound on all
descendant processes or remote provider spending. For an active recovery turn,
`IncidentProviderTurn` is mandatory: the adapter reserves one paid turn and a
finite model-runtime bound under the original incident before dispatch. A replay,
competing operation, provider switch, exhausted allowance or ambiguous claim is
refused without invoking the provider. For a completed invocation, charge one turn and the locally measured model
seconds even if the CLI omits token counts. Missing token usage retains its
own reservation. An interrupted or unknown invocation retains at least its
reservation and requires reconciliation. Measured overruns remain visible. A synchronous production tool may reserve one explicitly linked
child receipt under the same claim while the provider receipt is live; unrelated
or further nested operations wait. Review validator
process-group cleanup is a separate
[publication contract](../DESIGN.md#review-publication-safeguards).
An adapter/tool-host failure proven to precede provider start releases the paid
turn and model-runtime reservation and records `provider_started=false`; an
unclassified exception is treated as unknown in-flight work, not as a free turn.
The canonical turn records its validated launch route on the durable operation
receipt. Route changes remain attribution only: they do not alter the original
incident, claim, operation identity, policy version, or remaining allowance.

Cursor SDK token fields are recorded as known evidence. The current Claude and
Codex text transports and the deterministic test transport do not expose token
counts, so their input, output and cached-input values remain `unavailable`; the
ledger still charges the paid turn and runtime and never derives a bill or token
total from text length. An output limit is recorded only when the caller supplied
an enforceable bound. Local transport cancellation is named as such and does not
claim that a remote provider stopped billing.

Tier graph checkpoints and the [Task action ledger](../task/DESIGN.md) retain
recovery identity across restart. Live-turn entries and scratch effects are not
restart authority. Recovery callers reconcile durable action/effect evidence
before launching again; a lost response does not justify replaying a mutation.
Missing credentials, failed capability checks and tool refusals remain failures
or named prerequisites. Independent incident verification belongs to the
[Watchdog](../watchdog/DESIGN.md#recovery-admission-and-active-path-authority).

Verification references: [provider recovery and metering](../../tests/agent/test_provider_recovery_contract.py),
[CLI transport](../../tests/agent/test_claude_codex_cli.py),
[planning scope](../../tests/agent/test_planning_sandbox.py), and
[worker drain](../../tests/workspace/test_feat_018_002_drain_integration.py).

## Cold MCP startup and repository context

Planning and task MCP entry points must initialize in a fresh Python process,
without depending on the supervisor's import order. The repository-context
bridge imports board/workspace dependencies inside its functions: eager package
initialization can traverse workspace, watchdog, task tools, and return to the
partially initialized bridge before its exports exist. Lazy imports keep planning
and audit entry points independent of package initialization order.

This import boundary does not change trusted configuration, split target/tracking
repository authority, architecture destination, or tool permissions. Startup
coverage must exercise actual stdio subprocesses, including initialization and
tool discovery, plus split-repository tool calls; in-process imports alone can
hide the cycle. After fixing an initialization failure, resume the existing team
through its durable queue rather than approving or authoring its plan externally.

The owned Epic manifest authoring tool accepts an optional closed review request in both Cursor custom tools and CLI MCP catalogs. [mcp_tool_catalog and dispatch_planning_tool](mcp_wrappers.py) preserve the same role and scope checks; [authoring_context](../epic/dependency_declaration.py) describes automatic evidence acquisition, limitations and re-authoring. Acquisition is performed by the [Epic authoring service](../epic/dependency_manifest_authoring.py) before verification, not by the model or a board read. It grants no setup authority. The `cascade-agent-code` view links both schema
entry points and the guarded dispatch collaborator to Epic-owned authoring.

A successful Epic role invocation with a missing dependency manifest returns `planning_blocked`. The graph publishes the role’s explanation and keeps dependency-gated planning actions pending. Provider execution errors use their separate diagnostic path.


### Mandatory review owner turns

For a persisted mandatory-review repair, [`_mandatory_repair_turn`](graph_turn.py)
joins the current owner action and its Task-owned budget before passing a
bounded `IncidentProviderTurn` to the normal planning runner. The current
[serializable failure observation](../periodic_checks.py) must be actionable and
within its freshness window, even when the material generation matches the
queued request. [Epic admission](../review_health.py) can refresh the base
or failing run on the original PR under the same source, obligations and
producer. The role sees the new target while the existing claim and
allowance stay in force. Queue payload identity and role distinguish the
operation. Provider metering refuses replay.
The structured check request is evidence, not an executable instruction or
new tool grant. A reserved repair child uses the
[Task budget boundary](../task/DESIGN.md#interrupted-review-publication-attempts);
the existing provider adapter and scoped tool guards remain authoritative.

For admitted Epic check repairs, [the role prompt](graph_turn.py) assigns
the Epic team responsibility for fixing delivered code and tests, committing
the correction and checking the publication result. This scoped instruction
applies only to the repair turn. A reminder uses a distinct metered operation
under the same incident. The runner checks again for a pending human decision
before starting it.

The [native Code view](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
`cascade-agent-code` links the owner admission helper to the existing
[provider metering](provider_metering.py) gate. Verification uses the actual
provider adapter with scripted transport in [review health](../../tests/test_review_health.py)
and [Feature recovery](../../tests/test_late_repair_convergence.py).
