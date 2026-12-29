# Normalized review-limit replacement closeout evidence

## Implemented contract

Boss closeout and Feature publication now consume one pinned automatic
review-limit replacement proof without weakening operator cancellation. The
proof requires the cancelled Task's exact
`task-review:<replacement>` identity, terminal cleanup, limit-reaching review,
one subsequent replacement mint, replacement review evidence, the exact
two-parent `TaskMerged` receipt, physical completed replacement card, and pinned
Feature-owner history. That history may retain the reviewed merge itself or one
first-parent normalized Task commit whose stable patch identity equals the
reviewed merge's first-parent patch. A three-way virtual reverse must still
affect that pinned tree, allowing later evolution of delivered files while
rejecting an exact revert or a removal combined with unrelated work. A trailer
or completed card alone is not delivery evidence. Publication omits only the
cancelled original from expected Task commits and still publishes the completed
replacement. Absent, mismatched,
duplicated, removed, reverted, or forged delivery remains blocked.

## Architecture reconciliation

- Reviewed `cascade/boss/DESIGN.md`, `cascade/feature/DESIGN.md`, parent
  `cascade/DESIGN.md`, and the Board cancellation boundary against the final
  source. The shared lifecycle helper owns automatic replacement evidence;
  Board retains authenticated operator dispositions.
- Landscape and system context are unchanged because no actor, external system,
  provider, or trust boundary changed.
- Containers are unchanged because the proof uses the existing supervisor,
  append-only Feature events, and Git Feature-owner history without new runtime,
  persistence service, or isolation claim.
- Component boundaries are unchanged. Boss still owns Feature child completion,
  Feature owns publication selection, and both call the shared proof; mixed
  operator and automatic cancellations are evaluated independently.
- `cascade-boss-code` binds the shared Function
  `review_limit_replacement_satisfies_closeout` to
  `cascade/review_limit_replacement.py`. `cascade-feature-code` adds the actual
  `_completed_task_ids` entry point and its relationship to the same proof. The
  model, views, and source contract agree with the implemented symbols.
- The Boss closeout flow covers exact-merge and normalized completion, restart
  reread, and missing/reverted evidence. Static landscape, context, container,
  and component views remain accurate for this internal proof refinement.

## Verification

- `tests/boss/test_review_limit_replacement_closeout.py`: 19 real-Git cases pass,
  including exact merge, normalized first-parent publication, later evolution
  of a delivered path, unrelated later changes, exact-merge revert, combined
  normalized removal, restart, forged/mismatched/incomplete evidence, and mixed
  authenticated operator cancellation. The real `prepare_feature_publication`
  preflight succeeds for the valid Feature-shaped replacement and rejects
  missing/reverted delivery and forged mixed operator feedback.
- Focused Boss and Feature publication suite: 39 passed. C4 source-contract
  validation returned 27 views and its focused suite passed 196 tests.
- Live read-only probe against `/home/ubuntu/dev/CascadeCode` returned
  `replacement_proof=True` for `task_061_002_002` under `feat_061_002`.
  `_all_child_tasks_completed=False` remains expected until this Task completes.
- `git diff --check` passed with the focused suite. No review was published.

An exploratory run of the broader Board supersession file found two failures
that reproduce at the prior implementation commit: interrupted Feature-child
replay and an Epic replacement review fixture. They do not exercise the changed
Boss replacement proof and are outside this Task's scoped validation gate.

Final supervised validation is recorded by the Task gate after the deliverable
commit. No unresolved architecture or verification gap remains in the scoped
change.
