# Repair-preserving Feature publication preparation

## Implementation evidence

Integration input `5dde5649a`; pinned Feature plan
`e8b84be63eb2bdc802481c8c71be899fb60ac64b`. The supervised final-validation
receipt binds the committed delivery to its Feature base.

The production open-review journey reproduced the reported failure using an
independently advanced Epic head with a conflicting product file and an
unrelated Epic file. The approved repair Task merged that Epic head, resolved
the conflict, ran the supervised Task validator, and delivered before review
recovery. Before the fix, the first review preparation flattened the merge and
the exact-candidate inspection refused `candidate_conflict`.

Scoped Task-shaped review preparation now retains the delivered Git history.
The existing original-review source, current introduction event and approval,
completed Task receipt(s), current physical board and published Task set must
agree. Any post-delivery product modification refuses preparation. The
publication history and required source record paths join the exact candidate
identity; the candidate check compares the source and result blobs for those
paths. The existing bounded owner receipt continues to use its exact committed
resolution and the same history/validation gate. The validator material also
binds the effective policy digest and scoped owner policy file, and changed
tracked candidate bytes cannot produce a green receipt.

The real-Git journey checks source/target ancestry, exact delivered tree,
active Feature record, original and repair Task set, unrelated Epic bytes,
interrupted publication, concurrent sweeps, original review identity and
independent postcheck. The ordinary history path still folds completed
deliverables in ancestry order. It checks the prospective normalized history
before updating refs, and a Git ref transaction binds the original local
source, normalized source and exact remote checkpoint. Replay requires all
three pins and still checks queue-merge provenance. An ambiguous successful
merge receipt, substituted normalized commit, unreceipted trailer, existing
review or changed remote checkpoint refuses rewriting.

### Mixed-checkpoint handoff

Read-only Git checks on the supplied objects prove
`8eadbeef38b260022a563020de995a6a879fc718` is an ancestor of
`14318458212eb265f3a2997b27320a142115a2cc`, which is an ancestor of
`89533962c`. Historical commit `68d985e79aa7` is present. Git log across
the registered range shows repeated ordinary trailers (four each for
task_067_004_001 and task_067_004_002, two for task_067_004_003).
The handoff's thirteen accepted receipts and signed history were retained
in place; this task did not revalidate their live signatures or operate on
the incident worktree. The independent fixture exercises real Git with
Epic-only history, repeated trailers, actual queued merge evidence,
exact tree and lease, retry and managed-review publication to an isolated
bare repository. It does not reproduce all thirteen historical receipts.

## Architecture review

Reviewed the shared `cascade/DESIGN.md` delivery safeguards and
`cascade/feature/DESIGN.md` publication and repair recovery against the
pinned Feature and Epic designs, and the Task delivery/Boss closeout interfaces.
The Feature retains ownership of REQ-FEATURE-REPAIR-HISTORY-001; the shared
review safeguard owns exact material, board history and validation. The
Task receipt and Boss review ownership and the independent Watchdog obligation
retain their existing contracts.

| Views | Implementation reconciliation |
| --- | --- |
| cascade-landscape, cascade-context, cascade-containers | Existing operator, forge, supervisor, Git and ledger boundaries still describe execution. Ref persistence stays in the repository; budget and stage receipts stay in the ledger. |
| cascade-supervisor-components, cascade-team-components | Existing Task delivery, Feature preparation, shared Teams checks and Boss coordination describe the same collaborators. |
| cascade-feature-code | `prepare_feature_publication`, `_build_publication_tail`, `_is_ordinary_checkpoint` and new Function `_prepare_delivered_repair` in cascade/feature/publication.py. The new native node joins existing completed-repair delivery and receipt matcher. |
| cascade-teams-code | `materialize_exact_merge_candidate`, `prove_accepted_terminal_history`, `inspect_exact_validation_material`, `validate_exact_merge_candidate`, `match_review_validation_receipt` and new Function `_retains_required_source_paths` in cascade/review_validation.py. The inspection and execution nodes both call the source record check. |
| cascade-boss-code, cascade-task-code | Existing review-to-publication and review-to-scoped-candidate relationships remain accurate. Review now supplies the prepared history, with existing Task delivery receipts and review generation. No new lifecycle entry point. |
| Feature behavior | Delivery/owner stage → exact history → candidate proof → existing original review; stale/red material holds the same action. Restart reconstructs the same Task delivery and exact material or refuses. |

Model, views and contract reconciled together. Source contract validation
reported 612 elements, 844 relationships, 25 views. The actual browser
journey on fixture revision `50f56180fc6ddb7d1d2aeb6401b23612295f8002`
rendered the authored model and traversed Context → Container → Component
→ Code for `_prepare_delivered_repair`, `_retains_required_source_paths`
and `materialize_exact_merge_candidate`. Each pinned source opened,
deep links restored, and Level up returned to components. One ready render
operation, one attempt and standard render settings were asserted. Measured
cold load 114.79 s, warm traversal 92.22 s (concurrent test workload;
some HTTP requests hit the server deadline and the browser recovered).
The source snapshot was a temporary fixture commit with the authored model,
not a replacement of a published architecture snapshot. Changed ownership
and renamed/deleted new Function anchors passed all six focused controls.

## Checks

Pre-commit focused regression command
`pytest -q tests/feature/test_publication.py tests/test_late_repair_convergence.py -k 'publication or advanced-target-conflict or parent-request or periodic-mandatory' --tb=short`
passed 20 tests (12 deselected) after the initial repair-history fix.
`pytest -q tests/feature/test_publication.py -k 'mixed_checkpoint or receipted or force_pushes' --tb=short`
passed five tests (13 deselected) after adding Epic-only checkpoint history
and real managed-review transport.
`pytest -q -s tests/war_room/test_architecture_browsing_browser_journey.py -k repair-history --tb=short`
passed one test (16 deselected, 213.28 s).
`pytest -q tests/workspace/test_c4_source.py -k 'delivered_history or required_source_paths or delivered_repair' --tb=short`
passed six tests (165 deselected).
Git diff whitespace checks passed. The final supervised test result is the
authoritative deliverable evidence; the Task worktree is committed before that
run. Independent integrated-candidate acceptance and any separately authorized
live forge retry remain with the successor Task and owner.

`pytest -q tests/test_review_publication_safeguards.py::test_exact_material_inspection_precedes_admission_and_binds_complete_identity tests/test_review_publication_safeguards.py::test_exact_candidate_real_git_red_then_equal_size_same_second_green tests/feature/test_repair.py::test_scoped_publication_proof_is_bounded_and_replayed tests/test_late_repair_convergence.py -k 'exact_material_inspection_precedes or exact_candidate_real_git or scoped_publication_proof or advanced-target-conflict' --tb=short`
passed four tests (14 deselected, 116.17 s) after the material and source-history
safeguards, including the conflict journey's dirty and post-delivery edit
refusals.
