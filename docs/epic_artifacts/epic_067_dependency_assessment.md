# Dependency declaration assessment

Owner: Epic Manager. Scope: dependency/bootstrap assessment for epic_067;
this is not a general plan, architecture proposal, installation authorization,
or pilot acceptance report.

## Current-state addendum

The human supplied current dependency revalidation and instructed planning to
resume. Bootstrap revision 6 is ready. The authoritative status refresh reports
`outcome=satisfied`, no outstanding dependencies, fingerprint
`sha256:2ccfe238faa1ec6011f8e79a51a2996736c557563efb9c377583cecc1db691a0`.
Both exact Impeccable bindings now have current installation approvals and
successful digest/metadata or executable-version checks; all six entries are
ready. No dependency setup was performed in the resumed planning turn.

The informational package-review projection still reports
`acquisition_incomplete`; this does not establish repaired review acquisition
or complete package closure. It is not a current authoritative admission
blocker. The assessment below preserves earlier observations and handoff
history; missing-artifact and blocked-state statements below are historical.
See [planning inventory](epic_067_planning_inventory.md) for current scope and
remaining architecture publication work.

## Declaration and target

Canonical manifest revision 1 declares six prerequisites with every public
schema field, `none_required=false`, and empty feasibility requirement/reference
lists. The manifest is the authority for exact setup/check operations and scope.

The intended target is the local CascadeCode pilot: host `ip-172-31-37-14`,
Linux x86_64, repository `/home/ubuntu/dev/CascadeCode`, integration worktree
`.cascade/worktrees/epic_epic_067`, host sandbox, runtime
`/opt/conda/bin/python3.12`, container digest `not_applicable`. The initially
observed executor identifies the repository root worktree; canonical operations
subsequently report the owned integration checkout and match the target.
Other operating systems, architectures, providers and managed repositories
require their own resolved dependency context; this assessment does not prove
their support.

## Pinned upstream inputs

- [Impeccable source commit](https://github.com/pbakaus/impeccable/tree/cd6468b3fa292d0c1625ebf275e0221d14858b77)
  contains skill metadata version 4.13.16. The source archive SHA-256 is
  `58cc86f8f64848505fc71d90ed9f45df7e2b4d3cac10b3f7ff891d1d06d3ce73`.
  The archive was read and hashed in memory for inspection; it was not installed
  or extracted into an executable skill location.
- The pinned [ENGINE_VERSION](https://github.com/pbakaus/impeccable/blob/cd6468b3fa292d0c1625ebf275e0221d14858b77/ENGINE_VERSION)
  specifies 0.1.51. Its [checksums](https://github.com/pbakaus/impeccable/blob/cd6468b3fa292d0c1625ebf275e0221d14858b77/skill/scripts/engine-checksums.txt)
  and GitHub release asset metadata agree on Linux x86_64 executable SHA-256
  `0354725e3ddf16801514decb27d0a21d41c2451b524608065f07689cfa57c3d8`.
  Engine 0.1.55 is a separate release and was not substituted for the skill's
  required version. No engine was downloaded, installed or executed.
- A native engine is sufficient for the selected command path. The npm
  installer, upstream build toolchain, optional hooks, subscriptions, live
  overlay, and image-generation tooling are not required for this bootstrap.
  Node is retained for repository UI checks, not to run an unpinned `npx` command.

The source archive and executable destinations are confined to
`.cascade/dependencies/epic_067` in the owned integration checkout. Their
manifest setup operations verify pinned hashes before writing. Cleanup removes
only those exact artifacts. Approval does not authorize global provider setup,
hooks, automatic updates or product implementation.

## Actual verification

The manifest write automatically ran bounded existing-installation checks:

| Entry | Check | Canonical result |
|---|---|---|
| `dep_pytest` | Import and package version 9.0.3 | succeeded |
| `dep_playwright` | Import and package version 1.64.0 | succeeded |
| `dep_chromium` | Installed executable SHA-256 and real headless launch, version 156.0.8078.4 | succeeded |
| `dep_node` | Installed executable SHA-256 and version 20.20.2 | succeeded |
| `dep_impeccable_skill` | Pinned archive digest, skill metadata and ENGINE_VERSION | failed: artifact absent |
| `dep_impeccable_engine` | Pinned executable digest and version | failed: artifact absent |

Verification recipes assert expected results and therefore declare `success`.
Pytest and Playwright digests identify exact published wheels; their local
checks establish package import/version, not byte-for-byte installed wheel
provenance. Chromium and Node digests identify the existing executable files,
not downloaded distribution archives. The complete package closure remains
unproven as described below. Existing installations were not changed.

## Review evidence gap and recovery

Package review reports `state=incomplete`, `code=acquisition_incomplete`,
message `unsupported prerequisite source Re-author with matching target and
validated inputs.` This is independent of the successful local checks.

[`_prerequisites`](../../cascade/epic/dependency_review_acquisition.py) accepts
public Python index bindings only. The required upstream archive, engine,
Chromium and Node are outside that acquisition path. Repeating an unchanged
check or dropping real prerequisites would not establish closure evidence.
Route native/source review support or a supported explicit disposition to the
dependency-system owner/operator; product changes are outside this planning
turn's ownership. Retain the incomplete evidence until resolved.

Canonical bootstrap state is `dependency_blocked` / `awaiting_human_gate`.
The Dependencies UI must supply current human authority for the exact source
archive and engine setup entries if their installation is desired. Automatic
setup/recheck can then run through the existing contract. Independently resolve
the acquisition gap; a successful executable check alone does not make its
package review complete. Use the current manifest revision for any corrected
declaration. No additional installation authority is inferred from this record.

## Compatibility finding and documentation review

Static upstream inspection found that its skill setup, document command and
refinement guidance use `DESIGN.md` for visual context. The pinned resolver
sources include `crates/context/src/context_cli.rs` and `design_lookup.rs`.
An alternate visual path cannot be assumed to work from a prose instruction.
The pilot must prove resolved visual context and prevent architecture writes
before a compatibility approach is accepted. Rendered critique, audit and
detector results have not been produced in this turn.

Reviewed the design skill contract and the current root, Agent and War Room
design/navigation descriptions for ownership context. No DESIGN.md, model,
contract, source or UI change is proposed by this declaration-only artifact,
so no C4 view changes or render/navigation claims are made. The full proposed
C4 impact inventory, source-linked implementation coverage, normal and
failure/restart traces, and revision-pinned publication remain required in
the subsequent planning turn before sign-off. This record does not assert
that the existing architecture stack has passed that review.

The canonical epic spec records declaration results and recovery blockers;
decision `dec_001` records input selection. No children were minted and no
plan sign-off or architecture publication was attempted.
