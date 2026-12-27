# Architecture planning review

## Pinned proposal

- Plan and design revision: `e179f39731b9426048655eae073a6b7a8e48493c`.
- Owning design: [root DESIGN.md](../../DESIGN.md#delivery-evidence-boundaries), with `REQ-ROOT-DELIVERY-001` and `DEC-ROOT-DELIVERY-001`.
- Architecture publication: `architecture-publication-6e56c319955ef4962a85e4c86cc8665cce348d3f5815e24e4dcf4fb2705b1515`, `no_diagram_change`; review unit `architecture-review-cd50a5964d68bfa5d8c97b474bf55306bd3a98c8deb31d253083943dd2a51339`.

## Review and disposition

Reviewed the root design and [shared design](../../cascade/DESIGN.md), plus [Task](../../cascade/task/DESIGN.md), [Agent](../../cascade/agent/DESIGN.md), [Watchdog](../../cascade/watchdog/DESIGN.md), [Feature](../../cascade/feature/DESIGN.md), [Workspace](../../cascade/workspace/DESIGN.md) and [War Room](../../cascade/war_room/DESIGN.md). The root design now owns the cross-module evidence boundary and links current entry points and a normal/refusal/restart sequence. Child designs already own their current local behavior; their future implementation details are assigned to Feature and Task plans and are not claimed as current architecture.

Reviewed the [model](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/model.dsl), [views](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/views.dsl) and [source contract](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/workspace.contract.json). The landscape and context retain the operator, provider, forge and renderer; containers retain the supervisor, War Room and repository boundaries; component views retain admission, team, review and display ownership; native Code views already bind the current symbols. The plan adds no deployed boundary, component collaborator or implemented declaration. Model and source contract therefore stay at their committed revision. Feature implementation must reconcile each level, add real source-linked Code nodes and update changed relationships before delivery.

Normal trace: Watchdog [`_dispatch_task`](../../cascade/watchdog/dispatch.py) admits work, Task [execution evidence](../../cascade/task/execution.py) and [validation](../../cascade/task/git_tools.py) bind its delivery, Feature [`prepare_feature_publication`](../../cascade/feature/publication.py) checks integrated history, and [review validation](../../cascade/review_validation.py) materializes an exact candidate. [War Room projection](../../cascade/war_room/serialize.py) reads canonical records. Refusal/restart trace: [`_record_task_planning_wait`](../../cascade/watchdog/dispatch.py) persists admission refusal, the Task action and execution ledgers retain identity, and the supervisor rechecks current authority before the original action resumes. These are source traces of current behavior, not verification of the proposed improvements.

## Checks and remaining evidence

- `validate_c4_workspace()` passed for all 27 current views.
- All 18 local links in the new root design section resolved; `git diff --check` passed.
- The first real Chromium case in `test_mandatory_review_code_navigation_uses_actual_model_and_sources` passed, exercising context, container, component, native Code, Level up and pinned source on the authored model. The command's remaining parameterized cases were interrupted after that pass; no full browser suite result is claimed.
- Implementation owners still owe exact new Code symbols and declaration kinds, normal/failure/restart tests, source-contract and local render checks, browser navigation and warm-cache measurements. The integrated performance comparison, independent Feature acceptance and supported real run remain release evidence, not planning verification.

## Manager review

Reviewed plan revision `e179f39731b9426048655eae073a6b7a8e48493c`, the committed root design change `5b25aa84d60168f3dce80789619b6445e486856c`, the publication identity above and the architect sign-off receipt. The planning approval question about manager review is satisfied by this review and the separate manager sign-off; human plan approval remains separate.

Reviewed the root delivery section and affected shared, Task, Agent, Watchdog, Feature, Workspace and War Room design interfaces. Traced admission and persisted refusal generation in `_dispatch_task` / `_record_task_planning_wait`, Task ledger ownership, clean-checkout and completed-child publication gates in `prepare_feature_publication`, and exact source/target refusal in `materialize_exact_merge_candidate`. The designs distinguish durable ledgers and queue replay from transient execution and read-only presentation. No additional design edit is needed for this review: the root addition states current cross-module boundaries, and child owners retain their local requirements rather than duplicating them.

Reviewed landscape/context, container, component and native Code coverage against the proposed scope. Existing actors, persistence boundaries and current collaborators remain; unimplemented receipt/reuse entry points must acquire real Code bindings in their owning Feature Tasks. The plan inventory identifies affected views, source entry points, owners and verification. Detailed Task names and new symbols are a Feature planning obligation before dispatch, not a claim that those Tasks already exist.

Manager checks: `validate_c4_workspace()` passed; all 18 local path links in the added design section resolved; the changed prose contains no delivery-ID attribution or historical narration; `git diff --check` passed. This review inspected the recorded single Chromium navigation pass and interrupted-suite limitation; it did not rerun or claim the remaining cases. No architecture amendments were pending in the board tool response.

Scope and evidence disposition: retain all five sequenced Features, the ten-pair comparison and existing performance thresholds, independent integrated acceptance and real-run prerequisites. Package closure remains incomplete despite twelve passing installed-dependency checks. Consulted `skills/ui-design/SKILL.md`; approved pinned visual inputs remain unverified, so no upstream shape or rendered UI review is claimed. Feature 001 must resolve that limitation and assign the adapter in persisted implementation and independent-verification Task metadata. These implementation and release obligations are explicit and do not assert completed product verification at planning sign-off.
