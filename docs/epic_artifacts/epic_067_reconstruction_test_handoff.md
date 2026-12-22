# Historical reconstruction verification: owner disposition required

## Reproduction and scope

Feature 4 reports Task 005 awaiting merge on its original first attempt, with
no incident. Its reported broader reconstruction result is 295 passed, two
skipped, one deselected and three failed. That broader run was not repeated by
the Epic Manager. Normal delivery of its evidence must proceed; delivery is
not Feature acceptance. Preserve Task 005 → keyboard repair 006 → independent
verification 007, revised contracts, explicit UI skills and original receipts.

On Epic checkout `2c7a0c062ec7b95c189179f961eb27b1105031be`, ran:

```text
python -m pytest -q tests/architecture/test_final_reconstruction_validation.py --tb=short
3 failed, 4 passed in 1.31s (exit 1)
```

The failing checks are:

| Check | Observed comparison and failure |
|---|---|
| `test_captured_pinned_exports_match_hashes_views_and_stable_model_ids` | Historical export semantic IDs do not contain all IDs from the current contract (line 100). |
| `test_reconstruction_manifest_pins_inputs_and_every_exported_output` | Historical manifest hashes are compared with mutable checkout inputs (line 118); first current failure is architecture README hash. |
| `test_acceptance_summary_pins_artifact_bytes_and_review_units` | Current `architecture/review-units.json` differs from the report's pinned hash (line 207). |

Read-only `git show` and SHA-256 comparisons at qualified baseline `99fb7d8c`
confirm that `model.dsl`, `views.dsl`, `workspace.contract.json` and
`architecture/review-units.json` already differ from their historical recorded
hashes. The test module is byte-identical between that baseline and this Epic
checkout. Baseline README and workspace entry-point hashes match their manifest;
the current README additionally differs. This establishes a pre-existing
revision-mixing problem, without claiming every current mismatch was present
at baseline or that every mismatch is acceptable.

The historical [report](../../architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/final-validation-report.json)
names `task_034_008_003` as owner and retains
`acceptance_pending_with_material_mismatch`, staged architecture reviews and
missing reconciliation. A current render or source-contract pass does not
change that historical acceptance state.

## Owner routing and acceptance contract

Attempted Cascade `message_team` to historical owning Epic `epic_034`, request
`epic_067:historical-reconstruction-owner:2c7a0c062`. Cascade refused:
**`communication is scoped to direct parent or child`**. Historical attribution
does not establish a reachable active owner. The operator/supervisor must relay
this handoff to a reachable architecture/reconstruction test maintainer and
return an accountable owner and normal scoped repair PR or explicit disposition.
No owner acknowledgment, repair, acceptance or exemption is established here.

The owning maintainer must distinguish historical immutable verification from
current workspace validation. Inspect each report/manifest's declared provenance
and verify the corresponding Git revision and path, including source inputs,
exported semantic IDs, output hashes and review-unit state. Missing or incorrect
pins remain failures. Use a scoped reviewed test repair where appropriate;
do not refresh historical hashes from HEAD, overwrite accepted exports, alter
review statuses or bypass acceptance to obtain green tests. Preserve tests for
actual corrupted or missing evidence and report any newly exposed failure.

Require the entire seven-case module to pass on the reviewed correction and
the actual Feature candidate after accepted guarded sync, or obtain an explicit
accountable disposition naming each remaining check, impact and follow-up.
Record source, reviewed/accepted merge and integrated revisions and exact
commands/results. A baseline classification does not discharge acceptance.
Feature owners coordinate any affected rerun through the existing scoped
verification workflow; this handoff mints no Task, repair generation or PR.

Feature 4 disposition was enqueued as
`epic_067:epic_067:historical-reconstruction-disposition:2c7a0c062`.
Its independent source-contract, render, navigation and pinned-source evidence
remains separately required and must not be replaced by this historical result.

## Other retained gaps

- [Priority API fixture repair](epic_067_priority_api_fixture_handoff.md): all
  eleven functional cases must run on the reviewed owner correction and again
  on the synced Feature candidate. Issue #360 retains the existing owner route;
  no duplicate provider fixture change or runtime approval weakening.
- [Responsive test correction](epic_067_lazy_board_test_handoff.md): retain PR
  #359's separate acceptance/guarded-sync conditions and production-script
  lazy-fetch, keyboard, reachable Refresh and expanded geometry proof. This
  turn did not refresh forge status or accept/sync that PR.
- Keyboard lens repair and independent verification remain Tasks 006/007.
  F3 response ordering, same-revision approval reconciliation, full inventory,
  Plan/Board and configured-provider evidence retain their owning acceptance.

## Design review and closeout

Reviewed root `DESIGN.md` §§12.1–12.2, workspace design ownership/known gaps,
the architecture README's revision-bound closure/render contract, native view
inventory, and the test/report/manifest provenance. Only this planning artifact
changes. No DESIGN/model update is warranted: landscape/context people and
systems, container persistence/communication, component ownership and native
Code source anchors are unchanged. The revision mismatch concerns evidence
selection, not a new production execution, persistence or recovery path.
The proposed owner repair must preserve failure on missing/changed evidence;
it grants no new runtime or publication authority. No rendering, navigation
verification or current-model completeness claim is made for this work record.

Validation: seven-case focused reproduction, baseline hash comparisons,
test-byte comparison, canonical Epic read, supervisor inspection (Feature 4
active, no incidents), and work-record diff check. Owner assignment, reviewed
repair/disposition and exact-candidate rerun remain unresolved. Feature and Epic
acceptance remain pending. Return control for normal child integration.

## Maintainer relay and revision check

[Issue #361](https://github.com/vincentc-b/CascadeCode/issues/361) routes the
three failures to repository maintainer `vincentc-b` for architecture test
triage. Acknowledgment and reviewed disposition remain pending.

Read-only Git blob comparisons confirm all four report artifact digests at
their individual revisions, including review units at `8c047492a`.
At the manifest's lineage artifact revision `50b9c0f19`, only
`workspace.dsl` matches its recorded input digest. The architecture README,
model, views and contract differ at the same paths. The owner must establish
which source bytes produced the export and what the lineage pin represents
before changing the comparisons. Commit `77ae79e82` updated the manifest and
test together. The seven-case rerun and candidate acceptance remain open.
