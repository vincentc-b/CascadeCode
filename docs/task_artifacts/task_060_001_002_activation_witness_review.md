# Installed-package activation witness review

This is the sanitized independent review record for the externally installed
Cascade package journey. Receipt-dependent and live execution did not begin:
the protected current authority references and the operator-owned isolated
execution/cleanup handoff required by the Task were not supplied. This record
does not accept the package, infer activation from health, or substitute source
or synthetic-fixture coverage for an external-package run.

## Receipt-dependent execution gate

The predecessor handoff was reread at
`docs/epic_artifacts/task_060_001_001_readiness_handoff.md`. No later handoff
artifact was present, and no authority-like Epic 60 environment reference was
declared. Secret values were neither requested nor opened. The following inputs
remain absent:

1. protected references to the current signed schema-3 package receipt and its
   verification key;
2. the receipt's exact activation target and distinct retained recovery target;
3. protected evidence binding accepted PR #303, the clean reviewed and
   integrated checkouts, and the installed bytes through the existing verifier;
4. accepted PR #304 evidence and exact corrected source, artifact, installed
   bytes, and executed identity if corrected-build behavior is to be claimed;
5. exact loopback-only workspace, target/tracking roots, host, port,
   listener/control path, owned PIDs, and process boundary;
6. literal public `cascade upgrade prepare`, `activate`, `resume`, refusal, and
   recovery commands with their non-secret authority references;
7. the interruption injection point and the operator-authorized recovery route;
8. the cleanup owner, exact cleanup command/path, retained-evidence destination,
   and PID/listener/flock release checks; and
9. an independent reviewer authorized to inspect the protected raw evidence,
   followed by Epic 55 Manager acceptance and Epic 60 Manager recording.

Without those inputs there is no authorized target on which to run the public
control commands and no authorized cleanup route if a bounded exchange or drain
fails. Starting a listener, manufacturing authority, or exercising a source-only
fixture would violate the execution gate. All dependent execution therefore
stopped before `prepare`.

## Independently rechecked software evidence

The exact permitted command was rerun from this Task checkout:

```text
timeout 30s /tmp/cascade-epic55-distribution.OtOQh5ND/venv/bin/python -I -B docs/epic_artifacts/epic_060_verify_dependencies.py
```

It exited `0` and printed `epic_060_existing_prerequisites_verified`. The pinned
inventory was not regenerated or edited.

| Material | Current observation | Drift |
|---|---|---|
| Dependency inventory | SHA-256 `7aa4da8f40ba9594e1be82f7f1429af574d417321b82376ad3675dadf1e599c6` | none |
| Original wheel | SHA-256 `13fdd9ebf14dc2f59853258e6d80e03872c2af6adc30a002adb5bba7028cc236` | none |
| Venv interpreter | SHA-256 `0fb93d1b94684f3524d4aff036cd377e0dc060a1847efd65b5e2a4885b14d612` | none |
| Installed Cascade | 343 Python files; all 374 wheel entries match; source fingerprint `85efa9c0540737f199cec02ddafc92492a9f09f03dbfaf975b06fdabfe931cba` | none reported by exact checker |
| Resolved closure | Cascade plus the predecessor's 42 pinned dependencies, all non-`.pyc` bytes matching | none reported by exact checker |
| Import selection | Venv `site-packages` Cascade precedes and is selected over the visible `/opt/conda` Cascade distribution | none reported by exact checker |

The venv continues to reuse all 42 dependencies from `/opt/conda`. That is
inherited host-package reuse, not OS, process, or credential isolation.

The original-wheel reviewed checkout remained clean at
`f0411d5865d5465b06ebee6488c87b7289d5d228`; the integrated checkout remained
clean and detached at `6c7daf24d045f155671ee97fdcbd2fb4af5e8e71`. Git confirmed the former is an
ancestor of the latter, whose subject is `Merge pull request #303 from
vincentc-b/fix/epic55-installed-wheel-identity`. These are local lineage facts,
not authenticated package authority. They apply only to the original wheel.
No PR #304 corrected source/artifact/executed identity was supplied or cited.

## Witness matrix

`unknown` means the required protected or live evidence was unavailable. It is
not a failure of the product behavior and must not be promoted to `passed` from
an operator claim, saved health projection, source test, or synthetic receipt.

| Gate | Verdict | Exact evidence or missing prerequisite |
|---|---|---|
| Software-ready | passed | Exact checker output and hashes above; predecessor handoff contains the full installed-byte, import-origin, duplicate-distribution, and 42-dependency inventory |
| Authority-valid | unknown | No protected receipt/key references, distinct activation/recovery targets, or verifier result joining the current authority to PR #303 and installed bytes |
| Transport-ready | unknown | No exact isolated roots, loopback host/port, listener/control path, owned PID boundary, or cleanup handoff |
| Pair-verified | unknown / not run | No authorized live pair; therefore no independent PID/boot/start reread, fresh exec/observer nonce, executable/import-root/closure comparison, or listener/flock continuity proof |
| Admitted | unknown / not run | No verified-persistence fence or exact fresh acknowledgement; health alone was not used |
| Recovery-verified | unknown / not run | The earlier withheld-observer rehearsal proves only a pre-drain `prepared` interruption with zero starts; no post-drain replay, consumed-budget preservation, current recovery authority, retained-target recovery, or fresh pair evidence was supplied |
| Cleanup-confirmed | unknown / not run | No scenario processes were started by this Task and no operator-owned cleanup route or declared PID/listener/flock set was supplied for independent inspection |
| Protected-evidence review | unknown / not run | No protected evidence location or authorized independent reviewer was supplied |
| Epic 55 Manager acceptance | unknown / not requested as acceptance | The matrix is gated before live evidence; the owning Feature must route it when the missing evidence is available |
| Epic 60 Manager recording | unknown / pending | Requires the Epic 55 decision and remaining-gap record |

No public `prepare`, `activate`, `resume`, or `recover` command was executed. No
request/candidate/authority digest, transition/launcher/exec fence, live nonce,
stage transition, remaining-start value, or admission result exists for this
Task to report. This distinction prevents source-fixture or original-wheel
lineage facts from being presented as an external-package activation result.

If a later authorized observation is scheduled, preflight, observer, and each
public control exchange remain capped at 30 seconds, drain at 300 seconds, and
the complete scenario at 600 seconds. A timeout must stop at the observed stage
and use only the handed-off cleanup/recovery route. The external venv, wheel,
authority, reviewed/integrated checkouts, and evidence must be preserved.

## Architecture reconciliation

Reviewed paths were `DESIGN.md`, `cascade/DESIGN.md`,
`cascade/workspace/DESIGN.md`, `cascade/watchdog/DESIGN.md`, and the pinned
`model.dsl`, `views.dsl`, and `workspace.contract.json` below
`architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/`. The Task diff adds
only this evidence record; it changes no operator implementation, product
source, model, contract, design, test, runtime topology, persistent state, or
isolation boundary.

| Level / view | Reconciled result |
|---|---|
| `cascade-landscape`, `cascade-context` | Unchanged: a fail-closed evidence record adds no actor, authority, external system, or responsibility boundary. |
| `cascade-containers` | Unchanged: no launcher, worker, listener, durable store, or communication boundary changed; the inherited venv dependencies are not a container. |
| `cascade-cli-components` | Unchanged: the existing public prepare/activate/resume interfaces were not changed or invoked. |
| `cascade-supervisor-components` | Unchanged: launcher, worker, transition writer, observer, admission, Workspace, and Watchdog ownership did not change. |
| `cascade-workspace-commands-code` | Unchanged: existing source-linked `verify_external_package_receipt`, `prepare_candidate`, `recheck_prepared_candidate`, `resume_supervisor_transition`, `activate_full_pair`, `observe_runtime_pair`, and admission nodes still describe the unmodified implementation. |
| `cascade-workspace-code` | Unchanged: no queue, checkpoint, worktree, scheduler, or retained state was added or changed. |
| `cascade-watchdog-code` | Unchanged: no product/incident postcheck or Watchdog source symbol changed, and no saved health projection was treated as pair proof. |
| Workspace behavior diagrams | Unchanged: the existing normal path keeps admission closed through receipt/preflight, persisted transition, fresh pair inspection, verified persistence, and acknowledgement; the failure path requires explicit resume/recovery with current authority and fresh evidence. This Task stopped before entering either live path. |

`validate_c4_workspace` passed for 380 elements, 487 relationships, 25 views,
and 867 semantic IDs. The scoped base-view test passed. Source metadata for the
cited lifecycle symbols remains present in the native Code view and source
contract. The predecessor verified all 344 local links in the same four designs;
none of those files or their targets changed in this Task diff.

No render/navigation or warm-artifact measurement was rerun because there is no
operator or architecture diff to reconcile. Consequently this review makes no
new UI-navigation, deep-link, pinned-source, or performance claim. If a later
operator diff changes a boundary, its owner must synchronize the designs,
model, contract, real source symbols, and supported pinned render, then verify
context-to-Code navigation, Level up, deep-link restoration, representative
pinned source, stale symbols/ownership, and measured warm reuse.

## Review recommendation

Package acceptance remains **unverified**. The owning Feature should obtain the
missing protected authority and isolated execution/cleanup handoff, arrange the
independent protected-evidence review, and route the completed matrix to the
Epic 55 Manager. The Epic 60 Manager can record that decision and any remaining
gaps only after those gates pass. This Task's current evidence supports software
readiness and a precise fail-closed handoff, not activation, recovery, cleanup,
or package acceptance.
