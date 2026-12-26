# Cross-lineage gate equivalence: architecture proposal

This is a planning record. The owning designs describe current behavior;
implementation Tasks reconcile this proposal against delivered source.

## Decision inputs and owners

| Gate | Existing entry points | Comparison and refusal contract |
|---|---|---|
| Epic plan and role sign-off | [`canonical_plan_revision`](../../../../cascade/epic/planning_signoffs.py), [`current_valid_sign_offs`](../../../../cascade/epic/planning_signoffs.py), [`compute_epic_plan_readiness`](../../../../cascade/epic/plan_readiness.py) | Compare canonical plan material, role, dependency snapshot and architecture unit. Preserve the original sign-off identity only for equivalent material; changed material requires the affected role's new sign-off. Unreadable provenance refuses. |
| Feature approval | [`_revision`](../../../../cascade/feature/readiness_evidence.py), [`approval_evidence`](../../../../cascade/feature/readiness_evidence.py), [`write_approval_evidence`](../../../../cascade/feature/readiness_evidence.py) | Compare retained approved scope, dependency declarations, ownership and accepted selection. Keep the original timestamp and receipt through equivalent history rewrites. Changed scope or ownership requires renewed approval. |
| Architecture | [`validate_c4_workspace`](../../../../cascade/workspace/c4_source.py), [`require_planning_architecture`](../../../../cascade/workspace/architecture_review.py) | Validate local source contract and exact reviewed design/model material at the consuming gate; retain the review unit only if that material and owner are equivalent. An unavailable source or changed model waits for review. |
| Dispatch | [`dispatch_feature`](../../../../cascade/watchdog/dispatch.py), [`dispatch_task`](../../../../cascade/watchdog/dispatch.py), [`record_dispatch_attempt`](../../../../cascade/feature/readiness_evidence.py) | Recheck current owner, scope, approval, architecture, predecessor and provider evidence under the existing lifecycle lock. Rejoin the original reservation for equivalent inputs; changed or ambiguous evidence cannot start a second run. |
| Delivery and closeout | [`prepare_feature_publication`](../../../../cascade/feature/publication.py), [`validate_feature_publication`](../../../../cascade/feature/publication.py), [`record_exact_candidate_proof`](../../../../cascade/review.py) | Match exact delivered Task source/tree, review identity, accepted merge and current checks. A rewritten equivalent commit may reuse a receipt only when its provenance and inputs still match. Changed source/checks/target re-enter the affected review gate. |

The existing board documents, approval sidecar, architecture review units,
dispatch/action ledger, Git refs and review registry retain their ownership.
No new persistence store is proposed. Comparison is local to the gate that
consumes the evidence; SHA equality is sufficient only where exact source or
merge identity is itself the decision input.

## Execution and recovery

```mermaid
sequenceDiagram
    participant External as External Git change
    participant Gate as Consuming lifecycle gate
    participant Owner as Owning receipt/action
    participant Git as Workspace Git proof
    External->>Git: Pull, merge, rebase or cherry-pick
    Gate->>Owner: Read original decision identity and pinned inputs
    Gate->>Git: Resolve current refs, tree and owner checkout
    alt Equivalent inputs and current authority
        Git-->>Gate: Proven equivalence
        Gate->>Owner: Rejoin original receipt/action once
    else Changed material or ambiguous provenance
        Git-->>Gate: Changed or unavailable evidence
        Gate->>Owner: Persist affected wait and prerequisite
    end
    Note over Gate,Owner: Restart rereads physical and canonical evidence before continuation
```

The normal trace is a rewritten commit with the same approved plan material,
unchanged source tree and matching original review. The failure trace changes
acceptance or architecture while the SHA also moves: the affected gate holds,
identifies the owner and prerequisite, and restart does not duplicate a provider
call, review or write. A dirty operator checkout or active writer remains under
the existing Workspace admission fence.

## Diagram impact and delegated verification

| Level / key | Decision and owner | Verification |
|---|---|---|
| Landscape `cascade-landscape`, context `cascade-context` | Root/package unchanged. The same operator, Cascade, agents, Git and forge exchange evidence; no new actor or external dependency. | Follow an external merge into the current gate and original review observation. |
| Containers `cascade-containers` | Package/Workspace unchanged. Existing process, repository, JSON receipts and SQLite checkpoints remain the runtime and persistence boundaries. | Restart from saved action and physical refs without a new store. |
| Components `cascade-supervisor-components`, `cascade-team-components` | Existing Epic, Feature, Watchdog and Workspace ownership remains. Task owners update relationships if a comparison moves across those interfaces. | Trace caller/callee contracts and typed refusal for one normal and one changed-input case. |
| Code `cascade-epic-code` | Epic plan Task owns the plan resolver, role receipt comparison and new source anchors. Existing resolver is added to the baseline Code view now. | Validate declaration kinds, source contract and source opening; compare plan-equivalent and material-change cases. |
| Code `cascade-feature-code`, `cascade-workspace-code` | Approval/architecture Task owns Feature receipt and C4 review comparison anchors. | Validate exact source symbols and review-unit lineage through restart. |
| Code `cascade-watchdog-code`, `cascade-feature-code`, `cascade-workspace-code` | Dispatch/delivery Task owns reservation, Task receipt, publication and physical Git proof anchors. | Verify one continuation and no duplicate reservation, model call, review or write. |
| Supplementary behavior | Epic, Feature, Watchdog and Workspace designs own local normal and refusal/restart flows. | Reconcile diagrams and evidence against delivered code; inspect navigation context → container → component → Code, Level up, deep link and pinned source. |

The independent journey Task uses disposable real Git worktrees and production
dispatch, review and closeout, with deterministic agents/forge responses. It
exercises pulls, merges, rebases and cherry-picks plus changed scope,
acceptance, checks, source, architecture and ownership. It checks persisted
blocked reason, owner and next prerequisite, restoration, terminal board state,
and zero duplicate calls, reviews and writes after restart.

## Planning review

Reviewed [`cascade/DESIGN.md`](../../../../cascade/DESIGN.md),
[`cascade/epic/DESIGN.md`](../../../../cascade/epic/DESIGN.md),
[`cascade/feature/DESIGN.md`](../../../../cascade/feature/DESIGN.md),
[`cascade/watchdog/DESIGN.md`](../../../../cascade/watchdog/DESIGN.md),
[`cascade/workspace/DESIGN.md`](../../../../cascade/workspace/DESIGN.md),
the pinned [model](../../../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/model.dsl),
[views](../../../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl)
and [source contract](../../../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/workspace.contract.json).
The current designs cover the existing boundaries and recovery behavior; future
comparison behavior belongs to implementation work and is not claimed as
current design. The Epic design and native Code view gain the current plan
revision resolver. Other design and component views need no baseline change
because no current interface or actor moves. Task owners must update them if
their implementation changes those contracts.
