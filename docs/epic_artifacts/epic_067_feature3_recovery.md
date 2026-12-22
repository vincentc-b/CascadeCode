# Feature 3 supervised owner recovery

The human requested normal direct-parent recovery of the two completed
predecessors' original open reviews to unblock `feat_067_003`. The approved
Epic contract and declared dependencies remain unchanged. Implementation,
candidate integration and review publication belong to the Feature teams.

## Independently observed state

- Canonical `read_doc(epic_067)` returned plan
  `3aa688cb136a8cb9125f03fc5961884671b906cb`. `list_children` and all three
  `supervise_child(inspect)` calls confirmed Features 1/2 completed and Feature
  3 backlog, with no reported child incidents.
- GitHub API returned original PR #352 open/clean, source
  `2a3ad775b306b937b01f192eeb1d9343e7e0d25f`, target
  `13fa09054d03bda3d1f65b8c7f86d1f94a567213`. Its registry generation 0 still
  pins source `147144e1b0dae17499e93e5219f528752c562e73`.
- GitHub API returned original PR #354 open/mergeable/unstable, source
  `3c22689aa8a42e75b5bfed547f2d826a57b6e323`, target
  `2a3ad775b306b937b01f192eeb1d9343e7e0d25f`, matching registry generation 0.
  The registry records failed **Recovery contract** at
  [the supplied CI job](https://github.com/vincentc-b/CascadeCode/actions/runs/50959887367/job/157319453786).
  Local Feature 2 head is `dedf080be0386f9e50287d7a27a9d6a4cf64eefb`.
  The two specific fixture failures are human-reported, not rerun by this Epic
  planning turn.
- Local Epic head at observation was
  `be6e3e199a06452c7f826a681e422a6dda205eab`.
- The actual Feature 3 dispatch ledger records
  `dispatch-00000000000000000927`, observed at
  `2026-12-22T04:06:52.766592+00:00`: refused `unsupported_topology`, with
  approval, board, dependencies, provider and review current; dispatch base
  unknown. Feature 3 has not started.
- Calling `restore_feature_dispatch(feature_id=feat_067_003)` returned
  **Epic recovery action is no longer admitted**. This call did not establish a
  new successful dispatch. The tool requires a matching currently projected
  parent recovery action; its refusal does not invalidate the ledger evidence.

## Concrete recovery actions

Both explicit requests used `recover_feature` with direct-parent authority,
the original review URL/refs, registry generation 0 and observed registry heads.
Evidence separately records actual local/forge head drift and the human's
bounded repair instruction. Approval references identify the existing receipt;
they do not claim to renew scope approval.

| Feature | Stable request ID | Repair action ID | Result |
|---|---|---|---|
| `feat_067_001` | `epic067-feature3-unblock-pr352-20261222` | `feature_repair:feat_067_001:a743d463ee254b8a4b79b892` | Generation 1, waiting, `stale_target_head`; next `refresh_review_observation` |
| `feat_067_002` | `epic067-feature3-unblock-pr354-20261222` | `feature_repair:feat_067_002:4f8c4fc8ac25f3c62b561b09` | Generation 1, waiting, `stale_target_head`; next `refresh_review_observation` |

Both requests were acknowledged but **not admitted, executed or verified**;
explicit repair wakeup acknowledgement was false. Preserve these receipts.

The Epic then sent detailed direct-child owner instructions, accepted as
enqueued under:

- `epic_067:feature3-unblock-pr352-owner-recovery-20261222`
- `epic_067:feature3-unblock-pr354-owner-recovery-20261222`

Each was followed by `supervise_child(action=recover)`. Both calls succeeded
and returned the completed child with no incidents. This is a supervised owner
handoff, not evidence of repair execution or successful publication.

## Next owned results and escalation boundary

Feature 1 owns supported observation/recovery of PR #352 head drift while
preserving its later documentation relocation. Feature 2 owns the missing
branch-local role-skill fixture repair, integration of the exact current
Feature 1 base with both histories and managed lifecycle documents intact,
focused conflict-recovery tests/publication safeguards, current architecture
evidence and gated republication of original PR #354. Neither owner may restart
successful Tasks, manufacture acceptance, rewrite lifecycle ledgers or bypass
CI/review gates. Both were asked to report action IDs, current candidate/base
heads and exact canonical refusals.

If normal owner observation/recovery cannot admit these current open reviews,
the runtime owner must provide the supported refresh/admission path for the
observed head drift and stacked review target. The current proven prerequisite
is `refresh_review_observation` for `stale_target_head`; a later route or
approval refusal must be observed rather than assumed. No human approval was
requested by either repair result, so none is escalated in this turn.

After validated child delivery, the supervisor integrates between parent turns.
The next Epic turn must inspect the owner results and verify Feature 3's actual
canonical dispatch; neither topology repair nor Feature 3 startup is claimed
here. End this planning turn so child delivery can proceed.

## Design review and validation

Reviewed [Epic immediate-child recovery](../../cascade/epic/DESIGN.md#immediate-child-recovery)
against `cascade/team_supervision.py`, `cascade/epic/recovery.py` and
`cascade/feature/repair.py`, including admission, persisted request identity,
owner wakeup and the distinction between acknowledgement and verification.
This change records observations and owner routing only. Landscape/context
actors, container persistence boundaries, component ownership and native Code
entry points are unchanged; no design/model edit or render is justified by
this documentation-only diff. Implementation owners must reconcile any actual
repair with their designs and architecture review.

Verification consists of canonical board/supervision/recovery results, forge
API reads, local Git head checks and read-only registry/dispatch inspection.
`git diff --check` passed before commit. No product implementation, dependency
installation, successful Task restart, approval mutation, plan sign-off or
independent CI rerun occurred.
