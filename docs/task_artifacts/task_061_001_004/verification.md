# War Room Task timing UI verification

## Scope and guidance

- Surface: `cascade/war_room/templates/war_room.html`; audience: engineering
  operators selecting a Feature cohort, locating a slow stage and inspecting an
  attempt's reason, owner and next action; mode: Operate.
- Assigned adapter: `skills/ui-design/SKILL.md`, version 1.0.0, SHA-256
  `dbd184f3ff571db7bdf9990aea2776a1e5f5d4ced8f7d7e9594aaee38115b4d3`.
  The implementation started from repository revision
  `6db30326d9ed56d6a787cdb75a80bfc438ee29a9`.
- Applied the adapter's Operate guidance, the complete product contract and the
  complete War Room visual contract directly. The approved upstream Impeccable
  4.13.16 archive and 0.1.51 engine were absent from the registered
  `/home/ubuntu/dev/CascadeCode/.cascade/worktrees/epic_epic_067/.cascade/dependencies/epic_067/`
  location. No installation or download was attempted. Consequently native
  `context`, `design-lookup`, advisory detector output and the archived
  `craft-floor`, critique, audit and polish reference text are unavailable and
  are not claimed as evidence.
- The implementation preserves `PRODUCT.md` at SHA-256
  `a640fbfd359b4c2acb4126ab287977b8a41353cb2417a8d71284ac7737dc3c76`
  and `cascade/war_room/UI-DESIGN.md` at SHA-256
  `83c0d85de8015374665163d828c84c0e3ae8857a3c17c9b299d2d474fc1e5ac6`.
  It reuses the existing panel, border, accent, muted-text, focus and spacing
  tokens.

## Resolved visual context

`ProjectContext.colocated` resolved the target and tracking repository to this
Task checkout. `resolve_visual_context` selected `PRODUCT.md`,
`cascade/war_room/UI-DESIGN.md` and
`cascade/war_room/templates/war_room.html`. `stage_visual_context` used
`cascade/war_room/static/war_room.css` as the declared token source. The staged
product (2,972 bytes), visual document (7,342 bytes) and surface (30,908 bytes)
matched their selected source bytes exactly. The scratch context was removed by
the context manager. Native resolved-context output remains unavailable for the
pin limitation above.

## Rendered and interaction evidence

The real Chromium fixture in
`tests/war_room/test_ui_render.py::test_live_task_progress_in_real_browser`
rendered production HTML, CSS and JavaScript with representative synthetic
ledger data. It verified:

- 1440, 768 and 390 pixel widths with no horizontal overflow in the Task card
  or cohort panel;
- initial loading copy, an empty selected Feature, a matched cohort with sample,
  missing/incomplete/unmatched counts, median, nearest-rank p95 and variance;
- measured and estimated stage quality, unknown in-flight duration and explicit
  overlap/non-addition labels;
- current, retried and historical attempts; native disclosure keyboard opening,
  focusable evidence actions and retained disclosure/evidence after live board
  replacement;
- lazy available detail containing reason, owner and next action, plus explicit
  stale-identity and endpoint-error states; and
- live validation, awaiting-merge, blocked/recovery feedback and the existing
  board event refresh path without a page reload.

No provider, forge or production data was used. The browser run is SWE
self-review evidence, not the separately assigned independent verification.

## Architecture and checks

- `validate_c4_workspace` validated 712 elements, 991 relationships and 27
  views after adding `loadAttemptEvidence` and `renderAttemptEvidence` to
  `cascade-dashboard-code` and its source contract.
- The real `delivery-performance` architecture browser journey passed. It
  traversed context, containers, components and Code, opened pinned source for
  the timing, cohort, projection, detail, HTTP and new evidence UI symbols,
  restored deep links, returned Level up and reused one render operation with
  one attempt. Measured cold snapshot time was 102.47 seconds and measured warm
  traversal time was 102.71 seconds; these are run evidence, not latency
  promises.
- Focused projection, browser and source-contract validation passed 209 tests.
  The supervised clean-tree validation receipt is produced after the delivery
  commit and is therefore not duplicated here.

Landscape/context, container and component boundaries are unchanged: the UI
still reads the existing batched board projection and optional read-only HTTP
detail endpoint. The Dashboard Code view, source contract and War Room design
changed because the browser now owns explicit lazy loading, cached evidence
state and reason/owner/next-action presentation.

## Changes-requested regression verification

The held-response Chromium path now replaces the Task row through a real live
board refresh while attempt detail is pending. It verifies visible loading and
`aria-busy`, exact immutable-attempt focus, one detail request, and settlement
of the available reason/owner/next-action response into the replacement row
without another refresh. Existing stale and HTTP error detail assertions remain
in the same rendered journey. The focused browser test passed locally; the
supervised clean-tree result is recorded by the delivery validation receipt.

The correction changes only browser state continuity and its owning design
text. Landscape/context, containers, components and the integrated Dashboard
Code view remain accurate because no runtime boundary, collaboration, source
entry point or declaration kind changed; the keyed DOM state is an internal
detail of the already modeled `loadAttemptEvidence` and `renderBoard` paths.
