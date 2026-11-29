# Task 055.002.003 closeout evidence

## Delivered boundary

- `verify_external_package_receipt` now accepts only schema-3 signed package
  evidence. It binds exact interpreter, entry point, installed-file and import
  closure bytes, artifact and dependencies, clean reviewed/integrated Git
  lineage, and distinct activation and recovery targets. Activation and recovery
  callers must name the matching target. The function performs no installation,
  extraction, copy, credential issuance, source reset or rollback.
- `run_retained_observer` starts a separate digest-checked retained copy with
  closed inherited descriptors, a 64 KiB exchange and 30-second deadline.
  `observe_runtime_pair` binds one nonce and fresh exec challenge to launcher and
  worker reports, then independently re-reads `/proc` process-start identity,
  executable, argv and import root plus every reported closure file. PID/start
  identity without the live argv challenge refuses. Dead/stale processes,
  changed bytes and mixed roots refuse. Each replay launches a new observer and
  performs a new live inspection.
- Package preparation is still deployment-unverified; later transition owners
  must recheck the prepared candidate and consume current authority plus a fresh
  observer verdict before admission. Ordinary local startup remains unchanged.

## Architecture reconciliation

| Level / view | Result |
|---|---|
| `cascade-context` | Unchanged. The operator/external installation-authority trust boundary already exists; no actor or external dependency changed. |
| `cascade-containers` | Unchanged. The short-lived observer is an implementation process inside the existing supervisor responsibility, not a separately deployed service or an OS-isolation claim. No persistent store was added. |
| `cascade-cli-components`, `cascade-supervisor-components` | Existing Workspace command/supervisor ownership remains accurate. The observer has no listener, lock, journal or admission interface and does not create another lifecycle owner. |
| `cascade-workspace-commands-code` | Added real Function nodes for `run_retained_observer` and `observe_runtime_pair`, their real call relationship, and updated package-authority semantics. Source paths, symbols, parent metadata and declaration kinds were validated. |
| `cascade-watchdog-code` | Unchanged with an explicit design reason: no Watchdog symbol or postcheck interface changed. A pair verdict cannot close an incident/product obligation. |
| `cascade-workspace-code` | Unchanged. Queue, checkpoint, worktree and repository-lifecycle consumers were not modified. |

Owning designs reviewed and reconciled: `cascade/workspace/DESIGN.md` and
`cascade/watchdog/DESIGN.md`. The documents state current behavior, preserve the
remaining transition proposal as a proposal, contain no delivery attribution,
and link to current source. The model, view and source contract were updated
together.

## Verification

- Final pre-commit authority, observer, existing real-process runtime identity
  and source-contract suites: 26 passed in 104.86 seconds. This includes a real
  full package prepare/recheck, dead-process replay refusal, old-exec challenge
  refusal, mixed roots, changed retained bytes and dirty lineage.
- Source contract: `validate_c4_workspace` completed successfully for the pinned
  architecture directory. JSON validation, `git diff --check`, declaration-kind
  inspection and Ruff checks were also run.
- Pinned bounded render and cache validation:
  `test_real_pinned_renderer_publishes_one_validated_handoff_and_cache` passed in
  74.77 seconds (78.76 seconds measured wall time; 155196 KiB maximum RSS).
- Browser navigation:
  `test_architecture_browsing_browser_journey.py` passed 2 tests in 256.32
  seconds, exercising Context → Containers → Components → Code, Level up,
  semantic deep-link restoration and opening pinned source, including the
  Workspace commands Code route.
- Normal trace: signed package authority → exact byte/lineage check → package
  prepare/recheck → retained observer → independent launcher inspection →
  independent worker inspection → current live-fact digest.
- Refusal trace: missing/mismatched target, dirty lineage, changed package or
  retained bytes, stale/dead process, missing live exec challenge, or mixed
  import root raises a typed boundary error and produces no current verdict.

## Remaining feature-owned work

This task deliberately does not invent the not-yet-implemented transition
journal or activation API. Tasks 004 and 005 must wire the delivered authority
and observer functions into worker-only and full-launcher activation, persist a
verified receipt before admission, and enforce the shared attempt/recovery
contract. Task 006 owns the final complete lifecycle matrix. No deployment was
performed.
