# Supervisor transition journal closeout

This work record captures implementation and review evidence. The current
architecture contract remains owned by `cascade/workspace/DESIGN.md` and the
revision-pinned C4 source.

## Delivered boundary

- `cascade/workspace/supervisor_transition.py` provides the schema-1,
  checksummed `.cascade/supervisor_transition.json` journal. One writer tied to
  the existing `SupervisorLock` persists a complete prepared request, exact
  content/candidate/evidence digests, owner and exec-generation fence, up to 16
  stage receipts, 16 terminal request identities, one retained working recipe
  reference and the non-resetting three-start charge.
- Publication writes and `fsync`s a same-directory temporary file, atomically
  replaces the journal, `fsync`s the directory and validates exact readback
  before returning. The 64 KiB limit applies to the complete canonical record.
- Duplicate exact requests rejoin. Changed content under a reused ID, an
  unresolved competitor, a full terminal table, stale lock/process ownership,
  unknown fields, reordered/mixed receipts, invalid stage changes and corrupt
  checksums fail closed with typed safe codes.
- `request_supervisor_transition` and explicit
  `resume_supervisor_transition` are the supported public mutation boundaries.
  Resume rechecks the prepared candidate, installs a fresh fence and invalidates
  saved live observations without advancing the stage. Status reads never
  resume. Public request, resume and read projections omit receipts, fences,
  authority and recipe evidence.
- Start charges are accepted only after the persisted drain stages and survive
  process exit, repeat request and explicit restart adoption. This Task does not
  spawn, drain or exec a process; those callers must invoke the journal methods
  before their later irreversible effect.

## Design and diagram impact review

Reviewed `cascade/workspace/DESIGN.md`, the pinned `model.dsl`, `views.dsl` and
`workspace.contract.json`, plus `up.py`, `lock.py`, `supervisor_status.py`,
`upgrade_candidate.py`, `launcher.py`, `worker.py` and the queue/checkpoint
consumers in `kickoff.py` against the final diff.

| Level / view | Reconciliation |
|---|---|
| `cascade-context` | Unchanged: no person, external system or installation-authority interaction changed. |
| `cascade-containers` | Unchanged: the existing supervisor writes repository runtime state; no deployment or OS-isolation boundary was added. |
| `cascade-cli-components`, `cascade-supervisor-components` | Unchanged: lifecycle remains in the existing Workspace Commands/supervisor responsibility and Watchdog remains a later read-only postcheck owner. |
| `cascade-workspace-commands-code` | Added real Class/Function nodes for `SupervisorTransitionWriter`, request, explicit resume and receipt-free projection, with source/parent/kind metadata and real call relationships. |
| `cascade-workspace-code`, `cascade-watchdog-code` | Unchanged: queue cursors/checkpoints, Task/review/action claims and incident postchecks have no source or ownership changes in this diff. |
| Supplementary behavior | Workspace design now records current journal/replay behavior and the stage/retry state diagram; activation/verifier/exec behavior remains explicitly proposed. |

Normal trace: exact candidate recheck → lock-bound `prepared` publication and
readback → persisted drain stages → persisted start charge → later activation
caller. Failure/restart trace: conflicting or corrupt evidence refuses before
an effect; a process exit leaves its charge durable; explicit resume rechecks
candidate facts, adopts a fresh fence, invalidates old observations and retains
the saved stage and remaining budget.

The design prose contains current rules and rationale rather than delivery
chronology. Requirement and decision ownership remains uniquely in Workspace;
links and modeled source symbols resolve. No accepted snapshot or generated
final-validation artifact was rewritten.

## Verification

- Source contract validation: 358 elements, 456 relationships and 25 views.
- Focused journal, candidate, protocol, source-contract and documentation suite:
  46 passed in 48.86 seconds.
- Expanded supervisor/startup/status validation: 65 passed in 44.31 seconds.
- Real-process journal coverage includes concurrent same/conflicting IDs and a
  process exiting immediately after a persisted start charge, followed by
  explicit resume with the same budget.
- Receipt-bound coverage fills the ordered history through valid replay stages,
  retains exactly 16 entries and refuses a seventeenth append without changing
  the durable record.
- The receipt-bound correction plus source-contract validation passed 24 focused
  tests; Ruff and `git diff --check` remained clean.
- Real pinned renderer/cache check passed. The combined renderer/browser command
  ran for 291.23 seconds. Its browser journey completed context → container →
  component → Code, Level up, deep-link restoration and pinned-source checks,
  then failed at a later unrelated branch-refresh documentation-revision
  assertion. This is recorded as a validation limitation rather than evidence
  against the journal or its Code bindings.
- Ruff and `git diff --check` passed. The final clean committed-tree supervised
  test evidence is supplied by the Task delivery gate.

These timings are local measurements, not latency guarantees.

## Remaining feature work

Independent launcher/worker and authority proof, live drain/spawn, admission
acknowledgement, full-pair in-place exec, retained-recipe recovery and the final
real-process lifecycle matrix belong to the dependent Tasks. Until those paths
invoke this writer, the journal grants no deployment authority and performs no
live activation.
