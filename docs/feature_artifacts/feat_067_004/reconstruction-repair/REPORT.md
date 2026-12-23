# Historical reconstruction repair (issue #361)

## Reproduction and disposition

Starting candidate `e45f2e58243151b2bfc75477fc8ee37dd4f525f3`. The exact original command

```sh
python -m pytest -q tests/architecture/test_final_reconstruction_validation.py tests/architecture/test_reconstructed_design.py
```

returned 4 failed, 8 passed in 3.33s. The failed nodes were:

| Node | Observed failure | Correction |
|---|---|---|
| test_captured_pinned_exports_match_hashes_views_and_stable_model_ids | Current semantic IDs absent from captured 25-view export | Compare its IDs and view keys with the documented generation contract. |
| test_reconstruction_manifest_pins_inputs_and_every_exported_output | README current SHA256 297a72b6c5319af5904a45765507d936c59f1e0a38904c664d76afb86cf0ba76 differed from manifest 0ac0888615baff8afb964291cb091f31079ef2533c2652cbf07eff28d9b59cc2 | Read all five documented generation inputs from exact Git blobs. |
| test_acceptance_summary_pins_artifact_bytes_and_review_units | Current registry SHA256 74a38329bb3ffe78b317f3aa873f132e9eeab6337b79ac1e9177dbb63d984094 differed from report b4f85efb247af012d804400785df46f93fb5ba8913addb3bf17f81047e90a1da | Verify each report artifact at its declared revision, and read historical review entries from that registry. |
| test_current_c4_contract_retains_required_base_views | Expected epic_064; current feat_067_002 | Check the original owner against its pinned historical contract. Validate the live contract, fragment owner agreement, legal work ID and exact owner/parent work-record linkage. |

Final original command returned **12 passed in 5.80s** (seven final reconstruction and five reconstructed design cases, no skips or xfails). The added regression checks cover an absent commit, absent path, wrong existing revision, wrong SHA256, malformed owner, absent legal owner and mismatched fragment owner using real Git reads and temporary DSL copies.

## Provenance

All paths in [provenance.tsv](provenance.tsv) are repository-relative. The 83 rows record exact commit, path, Git blob ID, actual SHA256 and declared SHA256 where applicable. The following are the causal revision anchors.

| Role | Exact revision and evidence |
|---|---|
| Original reconstruction proposal | 50b9c0f19baed0c4ea3ace0a2fd0a17ba85d083a. Contract has 16 elements, 14 relationships, 4 views and owner task_034_007_002. The first historical review unit references the exact design, contract and three DSL blobs. |
| Original four-view capture | 79d58659a2837b593c6e5c2ceca1d73ee5e1e779. JSON SHA256 00fe63b83dd6a9da44bfe67667223b8beea9afe66a0ae6c419ad984a9cf962b0. This is the first Git commit adding the export, with the four keys of the proposal contract. The export path is absent at 50b9c0f1. |
| Refreshed accepted Epic pair | 24956e36977468f8cef6e3eb2ba8fcedafa54016, previous 2c5476fabf83a0b0eb996d3ad53b22fdf31321b9. F 24a6bb020a89dea96698ee28fdb4f589366f0f3c and G 79d58659a2837b593c6e5c2ceca1d73ee5e1e779 reachable; four exact accepted deltas. |
| Original final report | 60c3d8a76fd8d561b2f57feca370b7f1dc02cdc8, historical acceptance summary and registry pins. |
| Explicit generation source | 01ad07aaf5f2895e3538aedfdb85b77dfb4e9357, 390 elements, 493 relationships, 25 views, owner feat_055_004. |
| Contemporaneous source inventory | 199e82ae54873b8b2b083066360a5153c3b6d938, docs/task_artifacts/task_052_004_001_architecture_inventory.md. Identifies 01ad07aa as the generation baseline, lists all five exact input blob IDs and hashes, identifies the earlier four-view export as stale, and records expected 25-view semantic JSON SHA256 6cb46f4c41d2b9945a2fbb6bf36a50d0b83d805354986e17ceb056cf43ab1b88. All five inputs at the inventory commit match too. |
| Captured generation | 77ae79e82b628eb6a5c7c9ccc0df10de1ea6ca29, first integrated commit of the manifest, replaced 25-view export, updated report and evidence. The implementation commit 23446233d3fb0cf853e43e64d3392a789a1b8947 contains identical manifest, JSON, report and evidence bytes. |
| Manifest plan / ancestor | cb146d35765bc3fdb5a7cb7361bcaad191f431cf / c36b04d973a1935b6ea09a613c4eea3b893a497e. Both resolve as commits. |
| Historical base-view owner assertion | 097c6ec52b0989698d29fd01a1d9f96536993f18 introduced the epic_064 assertion and has the matching workspace/fragment owner in its own contract. |

The manifest lineage and report source_revision still identify 50b9c0f1. At that commit only workspace.dsl matches the manifest input digest. README.md, model.dsl, views.dsl and workspace.contract.json each fail the respective manifest digest, as shown explicitly in the TSV. The original inventory identifies the later source and its five blob IDs before the exports were captured. The manifest, report and reconstruction-evidence agree on the generation input digests, all 25 view keys and output digests. The evidence is reconcilable using that specific recorded baseline. There is a historical labeling deficiency in the source_revision field, retained for the owner. The tests require the original lineage and generation commits plus the inventory's exact blob/digest entries. No digest-search fallback is used.

The original acceptance summary retains staged reviews, 2,021 material unresolved entries, 78 historical missing receipts, missing_reconciliation, and all three blocker classes. Each of its four artifacts resolves to its declared revision and exact digest (inventory c645e6fdf8402c7d8a8dab6c88d8c7ada96e20c6, ledger/reconciliation 714c8a5156dd5ad8e81b1d4080510cb26d97a296, registry 8c047492a74ae3d48213d45e099516eefccf3b1a). All three listed review-unit IDs resolve in that pinned registry with matching status, owner, artifact revision, design and applicable model source/contract SHA256. The historical registry is an earlier generation of a living file. Review state is evaluated at the pinned registry generation.

Commands used for each provenance row (full values in TSV):

```sh
git rev-parse --verify '<revision>^{commit}'
git cat-file -t '<revision>:<repository_path>'
git rev-parse '<revision>:<repository_path>'
git cat-file blob '<revision>:<repository_path>' | sha256sum
git log --format='%H %s' -- <repository_path>
git diff --name-only e45f2e58243151b2bfc75477fc8ee37dd4f525f3 -- architecture cascade DESIGN.md
```

The last command returned no paths. Historical manifest, report, reconstruction evidence, all 51 outputs, ledger, reconciliation report, artifact registry and current model/design/source bytes are preserved. Tests verify captured JSON/report/evidence and output bytes against 77ae79e82; report artifacts against their own revisions; original source and export against their distinct commits. Current review registry bytes match the starting candidate.

## Design and native-view review

Reviewed root DESIGN.md §§12.1–12.2 and Implementation diagrams, cascade/workspace/DESIGN.md C4 code model/rendering contract (REQ-WORKSPACE-C4-001–004, DEC-WORKSPACE-C4-001–002), durable architecture publication reconciliation, and cascade/war_room/DESIGN.md Integrated C4 exploration and source inspection (REQ-WARROOM-C4-001–003, DEC-WARROOM-C4-001). Reviewed the exact candidate model, views and contract against those sections. Root ownership and evidence contract, Workspace closure/source IDs and review pins, and War Room verified semantic targets, source declaration and snapshot identity agree with the test-only repair. No change to design documents or native model is required by the diff.

| Level / view | Evidence and disposition |
|---|---|
| cascade-landscape / cascade-context | Existing operators, Cascade, Git and provider/service boundaries retained. Git reads in tests introduce no production actor. |
| cascade-containers | Same supervisor, War Room UI/HTTP, Git and renderer/cache boundaries. No production persistence, deployment or OS isolation changes. |
| cascade-supervisor-components / cascade-team-components / cascade-war-room-components | Workspace owns source closure and acceptance evidence, War Room owns authorized projection and source preview. Test helpers have no runtime callers. Existing views retain ownership. |
| cascade-workspace-code | Existing native materialize_c4_source_closure anchor resolves to cascade/workspace/c4_closure.py. validate_c4_workspace in c4_source.py enforces local closure, declaration, semantic/view and scope constraints. build_acceptance_summary in historical_reconciliation.py consumes pinned evidence and accounts for blockers without advancing acceptance. No changed declarations or collaborations. |
| cascade-war-room-http-code / cascade-architecture-browser-code / cascade-dashboard-code | Current create_snapshot, snapshot_projection, resource_bytes anchors and their owning native custom views remain; resource_bytes delegates to pinned resource lookup and _require_pinned_source_symbol refuses unavailable declarations in fetched bytes. JS navigation/preview symbols and component scope unchanged. |
| Supplementary behavior | Normal pinned read resolves exact commit/authorized blob, validates source and hashes, then compares view/semantic IDs. Missing/corrupt or stale declaration is refused; historical acceptance remains pending with original blockers. No runtime change to render cache, restart/resume, source identity or publication. |

Current `validate_c4_workspace` returned 591 elements, 810 relationships, 1,401 distinct semantic IDs, 25 views, owner feat_067_002, model.dsl and views.dsl owned by that same work. The owner resolves to its completed Feature plan and parent epic_067 with reciprocal child linkage. Existing mandatory-review source links continue to check all fifteen declarations and component scopes. Existing focused source/closure negatives exercise malformed IDs, changed owner/component, missing source anchors, invalid includes, and pinned-source failures. The independent [keyboard verification](../keyboard-lens-verification/REPORT.md) records the actual context → containers → War Room components → Dashboard Code route, Level up, deep link and pinned source; the current native model and product bytes are unchanged by this task. This task did not repeat interactive rendering or assert new navigation timing. Independent integrated verification remains assigned.

## Tests and closeout handoff

The focused extended command ran 168 cases, zero skips or xfails, in 61.18s:

```sh
python -m pytest -q tests/architecture/test_final_reconstruction_validation.py tests/architecture/test_reconstructed_design.py tests/architecture/test_reconstruction_provenance.py tests/workspace/test_c4_source.py tests/workspace/test_c4_closure.py tests/workspace/test_historical_reconciliation.py
```

That run preceded the final explicit four-view export assertion and disabling Git replacement-object reads. The final original twelve-case run includes both refinements. The supervised final clean-commit run will execute the extended command on the delivered revision. Its receipt is the exact final-validation evidence. git diff --check passed. The scoped test diff does not warrant changes to any design or publication.

Feature Lead / independent verification: issue #361's four failing comparisons have a verified repair. Retain the original historical pending acceptance state and the source_revision labeling discrepancy with the documented interpretation above. No historical artifacts or current contract ownership require rewriting. There is no newly identified production defect or irreconcilable blob provenance. Task 010 owns the integrated repeat.
