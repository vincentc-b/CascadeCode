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

### Additional current-owner assertion after keyboard repair

Feature message `feat_067_004:feat_067_004:006-merged-007-architecture-repin:15268d159`
reports Task 006 completed and merged at `f7cef9cba2c94bcdebf4d3b561479ff4e6fa86d4`.
Read-only Git confirms that merge is an ancestor of Feature candidate
`15268d159dac34fcaeb06a91b1a2e9668a28374c`. Canonical Feature plan remains
`816003ba0482b82961a550317169d8340c839eaa`; Epic supervisor inspection reports
Feature 4 active with no incidents. Task 007 remains the existing independent
verifier. The Feature owner reproduced planning gate refusal `artifact_changed`;
its authenticated Architect must renew publication against the actual current
artifacts and verify the gate before normal supervised 007 admission. No renewal
receipt or 007 startup is established by this handoff.

The additional failing check is
`tests/architecture/test_reconstructed_design.py::test_current_c4_contract_retains_required_base_views`.
It passes its required-view assertion, then fails at line 83 because the test
expects `contract.owner == "epic_064"`, while the current owner is
`feat_067_002`. Epic reproduction on `0ab455a66`:

```text
python -m pytest -q tests/architecture/test_reconstructed_design.py::test_current_c4_contract_retains_required_base_views --tb=short
1 failed in 0.79s (exit 1)
```

The test SHA256 is
`9c5ceefa3913827e07834c468c4270a495dbf597d0ee419d23ee7896d41e2c8b`
at baseline `99fb7d8c`, admitted repair base `44c75ff1`, Feature candidate
`15268d159` and Epic `0ab455a66`; all four contracts have owner `feat_067_002`.
The full Epic and Feature contracts differ in Code declarations, so the Epic
run is corroboration, not an exact-candidate rerun. Feature separately reports
the same single failure in 1.34s on `15268d159`. Baseline classification does
not establish the correct ownership invariant or waive the failure.

Added the assertion to the existing assigned maintainer route in
[issue #361](https://github.com/vincentc-b/CascadeCode/issues/361#issuecomment-7968617886).
Owner acknowledgment and disposition remain pending. Require a provenance-based
reviewed correction or an accountable disposition identifying the check, impact
and follow-up. Preserve fragment-owner consistency, required views, semantic-ID
integrity and invalid-owner failures. Do not obtain green tests by substituting
another delivery-specific literal or rewriting historical snapshots. In addition
to the original seven-case module, require all five cases in
`test_reconstructed_design.py` on the reviewed correction and again on the
integrated Feature candidate after accepted guarded sync, or accountable
per-check dispositions for remaining failures. The original three reconstruction
failures and export provenance question remain unresolved.

Reviewed Task 006 report, actual `war_room.js` selection/focus diff and War Room
DESIGN update. The design describes native lens toggles, local pressed state,
keyed restoration and heading fallback without delivery attribution. Root DESIGN
§§12.1–12.2 continues to own verification/provenance boundaries. Root DESIGN,
UI-DESIGN and C4 artifacts are unchanged from `8e9a962fe` to `15268d159`.
The report records current validation of 591 elements, 810 relationships and
25 views; that result is owner evidence, not an Epic rerun. Its level-by-level
rationale retains context actors, container persistence, component ownership and
the existing Dashboard focused-read/failure anchors; local `selectLens` remains
inside `buildRow`. Independent 007 must verify actual repaired interaction,
source links, normal/failure paths and navigation at its admitted revision.
The changed owning design bytes still require exact-artifact publication; an
unchanged model does not discharge that gate.

This turn changes only this planning handoff. No additional DESIGN/model edit
is needed for routing a test-invariant question: actors, runtime boundaries,
source symbols, persistence and recovery are unchanged by the handoff itself.
No independent render/navigation or keyboard acceptance is claimed. The separate
responsive PR #359, eleven priority API cases and four provider lifecycle errors
retain their existing owner paths and candidate-rerun requirements. No duplicate
repair, configuration, dispatch or approval bypass is authorized. Feature and
Epic acceptance remain pending. Return control for normal supervised delivery.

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

## Internal repair review and retained historical disposition

Operator authorization and Epic `dec_005` supersede the outside-owner wait
above. Feature `dec_011` assigns the correction to Task 009 and independent
integrated verification to Task 010. Issue #361 remains the evidence reference;
no inaccessible historical-owner acknowledgment is needed for this repair.

Epic Manager reviewed queued deliverable `fbacc809b3b195950896272c59af01c6d39c499c`,
including `reconstruction-repair/REPORT.md`, `provenance.tsv`, the Git-blob
helper and all three changed/added test modules. The diff from `bf8852a09`
contains only six test/evidence files. Historical exports, reports, model,
designs and production code are untouched.

Independently checked all five manifest input SHA256 values against Git blobs
at generation revision `01ad07aaf5f2895e3538aedfdb85b77dfb4e9357` and their
exact blob-ID/digest table entries in contemporaneous inventory
`199e82ae54873b8b2b083066360a5153c3b6d938`. All five matched. Original
four-view lineage `50b9c0f19` and captured 25-view generation `77ae79e82`
remain distinct. Tests check historical evidence at its recorded revision,
enforce current owner/fragment agreement and reciprocal board linkage, and
retain the original `epic_064` assertion against its historical contract.
Negative checks cover missing commits/blobs, wrong revisions/digests and
invalid, missing or disagreeing ownership. This review finds no need to widen
the authorized repair scope.

The historical `source_revision` labeling discrepancy remains an accountable
limitation, supported by the generation inventory rather than a digest-search
fallback. The historical acceptance report's 2,021 unresolved entries and
pending reconciliation/review state remain historical facts; passing these
tests does not accept that historical architecture. Task 010 and Feature
closeout must retain these distinctions in their dispositions. Do not rewrite
historical evidence or mark its blockers resolved.

Task 009 reports all 12 original cases passing, plus an earlier 168-case
extended run; its report distinguishes that run from final refinements and
the supervised final-validation receipt. These are Task-owner results, not
Epic reruns. Feature Lead reports validated delivery awaiting merge, 008 still
running, and no incident. Task 010 must verify all 27 original cases and
focused negatives on the candidate containing both accepted repairs,
including affected K1/responsive evidence. No merge, issue closure or Feature
acceptance is claimed here.

Reviewed root DESIGN §§12.1–12.2 and the Workspace/War Room C4 provenance,
closure and pinned-source contracts against the six-file diff. Context actors,
container persistence, component ownership and native Code declarations are
unchanged because the helpers are test-only Git readers. Existing
normal/failure/restart contracts are preserved; missing or corrupted evidence
fails rather than authorizing acceptance. No design/model edit or new render
is warranted for this planning acknowledgment. Validation: canonical Epic and
child reads, scoped Git diff/code review, five-input provenance check and
`git diff --check`. Return control for ordinary repair integration and
independent Task 010 delivery.
