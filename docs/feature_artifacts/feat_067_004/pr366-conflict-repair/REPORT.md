# PR 366 pinned conflict repair

## Exact Git and owner disposition

Open review generation 2, action
`feature_repair:feat_067_004:3a4a93c06672bd6c9ae43521`. Read-only registry
inspection confirms PR 366, open, source `feat/feat_067_004`, target
`epic/epic_067`, matching both observed remote-tracking heads.

| Material | Revision |
|---|---|
| Published source | `7131f611403f8ef3b1e139aa18f82932308102dc` |
| Pinned target | `afb244a19a4a019bcc6f3f353d58898571ba2a1c` |
| Common ancestor | `8eadbeef38b260022a563020de995a6a879fc718` |
| Task admission HEAD | `fa7ca036ca4e010c9798f97ae6301ab0840ebaf5` |
| Disposable Task-shaped pre-report candidate | `75fabcd4a3745f8b06bc7d8f232c281966c0a2a6` |
| Candidate tree, before new evidence/report | `0592d559de6ced35b44d92eb638397db2dc91d17` |
| Actual prospective merged tree, before new evidence/report | `db793143d0ce6a92e79f33c1666ad26a94bf6178` |

Local Git 2.34.1, detached shared clone under /tmp, actual
`git merge --no-commit --no-ff <pinned target>` followed by
`git write-tree`. Initial merge of the admitted HEAD reproduced three
unmerged paths (JS and both Epic records). Repeated using a disposable
single commit atop the published source, applying the Task-shaped diff,
the ordinary merge completed without unmerged entries. The resulting
index and working tree were used for the native tests and browser checks.
No production, architecture, skill, test or Feature artifact path changed
between that candidate and the prospective merge. The six target-side
additions/changes are listed in [identities](evidence/identities.json):
five Epic handoff records and the active Epic plan containing newer
integration decisions. The recorded candidate predates this report and its
new evidence files, which avoids a self-referential tree hash. The final
deliverable and its disposable prospective merge are separately bound in
the supervised handoff.

Epic dec_016 (Feature handoff
`feat_067_004:feat067004-g2-dec016-pinned-artifact-handoff`) authorized
complete target blobs, and the guarded writer accepted both paths. The
base, source, target, candidate and merged blob IDs are listed in
[identities](evidence/identities.json). The Epic-owned resolutions are
exactly `417401c35c3a0e99849bb48928ceb20ef385d2ad` for planning inventory
and `0ca2d236b5e4607f97efbb7daa2035e003e277fc` for runtime skill recovery.
The source-to-target text diff is insertion-only (484 and 555 lines).
The repaired host is `cdbfd96baa8eca646796c8e8aeb0ffc81d10e6d0`.

The thirteen published normalized Task commits are ancestors of the
disposable candidate. For each original Task, the actual completed
queued-merge action, successful merge and validated deliverable ancestry
were read from the canonical ledger; receipt identities and record
SHA256 are in identities.json. All thirteen completed Task records and
all previous Feature evidence remain byte-identical; the 57 entries of
Task 013's evidence manifest were independently recomputed on the merged
tree. No rewrite of accepted history or review registry was performed.

## Implementation and review

The target added immediate Board scoped refresh to its original Epic
and Feature row-click handlers. The published source already includes
that read and flight behavior in the keyboard implementation, but its
deletion of the original handler block conflicted with the target's
insertions. Consolidate native button activation and pointer clicks by
delegating the click to the corresponding row's single handler. The
two tier-specific registrations are mutually exclusive. The nested
control guard accepts only the lens button from the action area and
isolates other buttons, links, inputs and disclosures. The shared local
preparation clears the old deferred projection and sets focus on the
native button before the existing tier toggle, render, scoped GET and
Epic flight refresh. No attach or action POST originates from lens
selection. This preserves the target's read behavior and the accepted
keyboard/focus/ARIA behavior. No duplicate click listener is attached
to the lens.

The target's focused read logic overlaps the published source's successful
feedback declaration and call. Keep reportBoardLoaded in the Board read
section and invoke it once after updating review membership for the
accepted scope, before returning the projection. Failure feedback,
deadline, Retry, same-scope sharing, queued fresh reads, rejection of
obsolete responses, cancellation lookup and independent optional reads
retain their established contracts. This arrangement yields a clean
ordinary three-way merge without merge drivers or history surgery.

## Browser and skill evidence

Scoped Operate surface for an engineering operator switching presentation
lenses while keeping the attached room and precise Context evidence.
Reviewed PRODUCT.md, UI-DESIGN.md, the production host/template/styles,
the assigned adapter 1.0.0, approved archive and native engine, and
archived Operate, craft-floor, hardening, polish, critique/rubric and audit
guidance. Actual Workspace staged byte match, engine context and
design-lookup invocation receipts are retained in [context.json](evidence/context.json).
Archive SHA256 58cc86f8f64848505fc71d90ed9f45df7e2b4d3cac10b3f7ff891d1d06d3ce73,
engine SHA256 0354725e3ddf16801514decb27d0a21d41c2451b524608065f07689cfa57c3d8,
upstream commit cd6468b3fa292d0c1625ebf275e0221d14858b77,
metadata 4.13.16, ENGINE_VERSION 0.1.51, executable 0.1.51+engine.
Private offline context resolved the exact staged HTML and explicit
product/visual documents; the expected panel value was #1a1d24. The
scratch architecture-link diagnostic is expected; the original links
resolve. Actual source hashes identify the tested prospective bytes.
The advisory bounded [audit](evidence/audit.json) completed both selected
files (JS and template), with zero findings/errors and no incomplete
coverage. Dynamic DOM remains outside static detector proof.

Single-context delegated self-review; the separately assigned independent
verification remains required. Visual assessment of actual Chromium
screens shows the inherited dense operational hierarchy, the restrained
accent on selected lenses, visible focus, distinguishable error feedback
and exact wrapped evidence. No visual direction or shared token changed.
Questions skipped: delegated Task with accepted brief. Scope is the existing
lens, Board feedback and Context; this assessment establishes neither
full accessibility conformance nor other browser/device/provider coverage.

Actual Chromium 156.0.8078.4 on the production HTML, JS and CSS via
the established synthetic HTTP fixture:

| Width × height | Native lens interactions | Geometry | Loading/error/empty and Epic flight |
|---|---|---|---|
| 1440 × 900 | six lanes, Tab/Enter/Space, pointer, attachment retained, nested disclosure, stale response, failed read, Retry and removal | 32px controls, 2px visible outline, page width 1440 | loading, HTTP 503, keyboard Retry/empty, heading focus, flight GET count 1→2 |
| 720 × 900 | same existing lens test function invoked at additional width | 32px controls, 2px outline, page width 720 | same states, flight GET 1→2 |
| 390 × 900 | same six lanes and failure/continuity scenarios | 32px controls, 2px outline, page width 390 | same states, flight GET 1→2 |

See [1440](evidence/observations-1440.json),
[720](evidence/observations-720.json), [390](evidence/observations-390.json),
[loading and flight](evidence/loading-flight.json) and selected screenshots
([desktop](evidence/feature-1440.png), [tablet](evidence/feature-720.png),
[narrow](evidence/feature-390.png), [failure](evidence/1440-error.png)).
The only POST in each lens run was the explicit initial attachment.
A real 50-second held-board browser read failed at 50.74s, recovered to
Board refreshed with heading focus on native Enter Retry and zero POST.
The [deadline log](evidence/deadline.log) retains the expected Playwright
route cancellation callback diagnostic on page teardown; assertions and
process exit succeeded.

Production Context lifecycle probe (same prior layout_probe plugin and
real fixture server, unchanged original Node action assertions) passed
in 53.04s. Across 17 pending, restarted-pending, blocked, empty, stress and
resize cases, 34 evidence roots had zero out-of-root text fragments, no
local scrollWidth excess and document width equal to viewport.
[Pending](evidence/1-pending.json), [restart](evidence/2-pending.json),
[blocked](evidence/3-blocked_finish.json); actual images
[1440](evidence/3-blocked_finish-1440-actual.png),
[720](evidence/3-blocked_finish-720-actual.png),
[390](evidence/3-blocked_finish-390-actual.png). The native keyboard
Finish close and exact evidence copy remained accessible. No live forge
or unconfigured provider execution, physical touch, screen-reader or
cross-browser coverage established. The earlier independent coverage
and informational acquisition-review limitation remain inspectable.

## Architecture closeout

Reviewed root DESIGN.md, War Room DESIGN.md (REQ-WARROOM-REFRESH-001/002,
DEC-WARROOM-REFRESH-002, REQ-WARROOM-PRESENTATION-001 and
DEC-WARROOM-PRESENTATION-001), UI-DESIGN.md, the native model, view and
workspace contract, and actual declarations/owners. Existing presentation,
read/failure/retry and focus diagrams describe the candidate:

| Level | Review result |
|---|---|
| Landscape/context | same operators, Cascade, Git, forge and provider boundaries |
| Containers | same browser/HTTP, canonical service, Git/checkpoint persistence and renderer; no new persisted UI state or isolation claim |
| Components | Dashboard retains local lens and projection feedback; HTTP retains canonical GET and explicit action authority |
| Code | existing Dashboard native view retains loadBoardView, refreshBoard, reportBoardLoaded, reportBoardLoadFailure, scope and polling relationships. buildRow remains the local owner of row activation and renderBoard restores focus by identity. The internal shared preparation has no public or significant architectural interface. Both runtime code_feature_checkpoint_proof and code_feature_validate_skills are in the unchanged model, view and contract with real Function anchors. |
| Behavior | same focused read→accepted scope→render/feedback; failure retains last good Board and Retry, obsolete projections are discarded, cancellation and flight reads retain their independent behavior. |

Native source validation on the exact prospective bytes passed
592 elements, 811 relationships and 25 views, including six Dashboard
anchors and nine source/owner refusal checks. See [source.json](evidence/source.json).
Model, design, UI-DESIGN, templates and tests all merge to the current
published source bytes; no owning design edit or native Code/view
change is needed. Prior accepted actual context-to-Code/Level up/deep-link
and pinned-source navigation evidence is retained. Native navigation was
not rerendered in this scoped repair because declaration kinds, linked
symbols, relationships, view keys and ownership are unchanged; the
independent verification will assess the delivered revision. No snapshot,
render bound or publication safeguard was changed.

## Test results and delivery gate

The initial prospective merge execution used the eight requested modules
plus test_ui_render for nearby Board loading and refresh races. It completed
237 passing tests and 10 failures (269.20s), all in Feature publication
after test_ui_render installed a stale task boot hook. The failures
pointed to task boot's prior temporary team-obligation repository and
missing SWE model rather than this repair. The exact first failed node
passed alone (9.85s), and all 17 tests of the complete Feature publication
module passed separately (59.35s). Logs
[initial](evidence/focused-initial.log) and
[publication](evidence/publication-isolated.log) preserve the refusal and
rerun; trailing traceback whitespace was normalized for Git hygiene. The final supervised command executes publication first, before
the module that sets process-local boot hooks, preserving every original
test and assertion. No skip, xfail, fixture edit or weakened gate was used.
The Context lifecycle node and 720 lens replay above passed separately
on the prospective merge. JS syntax, Git diff whitespace and exact
three-way merge checks passed. The supervised clean committed-tree
validation receipt is the final Task gate, separate from these local
measurements. The published repair head's managed CI and the distinct
independent verification are the subsequent owning-team gates.

Evidence checksums are in [sha256.json](evidence/sha256.json).
