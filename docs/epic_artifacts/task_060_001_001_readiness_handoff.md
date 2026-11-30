# Installed-package readiness handoff

This is a sanitized, read-only evidence record for the dependent live verification
task. It proves the pinned software declaration only. It does not accept the
package, authenticate deployment authority, start a service, or authorize an
installation or runtime change.

## Installed bundle

The exact command was:

```text
/tmp/cascade-epic55-distribution.OtOQh5ND/venv/bin/python -I -B docs/epic_artifacts/epic_060_verify_dependencies.py
```

It exited `0` and printed `epic_060_existing_prerequisites_verified`. The checker
recomputed its complete observation and compared it byte-for-byte with
`docs/epic_artifacts/epic_060_dependency_inventory.json`; the inventory was not
rewritten. Its SHA-256 remains
`7aa4da8f40ba9594e1be82f7f1429af574d417321b82376ad3675dadf1e599c6`.

| Material | Measured identity |
|---|---|
| Wheel | `/tmp/cascade-epic55-distribution.OtOQh5ND/reviewed-artifacts/cascade-0.0.1-py3-none-any.whl`; SHA-256 `13fdd9ebf14dc2f59853258e6d80e03872c2af6adc30a002adb5bba7028cc236` |
| Interpreter | `/tmp/cascade-epic55-distribution.OtOQh5ND/venv/bin/python`; Python 3.12.8; SHA-256 `0fb93d1b94684f3524d4aff036cd377e0dc060a1847efd65b5e2a4885b14d612` |
| Venv configuration | SHA-256 `8a6109f2244b6190ebda90645ef58cb2e46968617113ac313d76c0f7392fbddc` |
| Installed Cascade | 343 Python files; source fingerprint `85efa9c0540737f199cec02ddafc92492a9f09f03dbfaf975b06fdabfe931cba`; all 374 Cascade wheel entries matched installed bytes |
| Selected distribution | Cascade 0.0.1 at `/tmp/cascade-epic55-distribution.OtOQh5ND/venv/lib/python3.12/site-packages` |
| Selected imports | `cascade/__init__.py` and `cascade/workspace/worker.py` under the selected venv site-packages root |
| Visible inventory | 344 distribution records; two visible Cascade 0.0.1 distributions |
| Runtime closure | Cascade plus 42 resolved dependencies; every non-`.pyc` installed file hash matched the pinned inventory |
| Git dependency | `/usr/bin/git`, Git 2.34.1; SHA-256 `07997209f4513fdee3e1eb151b1c37d56cfe37f9915d331ec37d688c6b9d3ce9` |

The venv site-packages directory precedes `/opt/conda/lib/python3.12/site-packages`
on the isolated interpreter's `sys.path`. Therefore metadata selection and actual
Cascade imports use the venv copy. The second visible Cascade distribution is the
host `/opt/conda` copy and is not selected. The venv was created with inherited
host packages: all 42 resolved dependencies below are selected from `/opt/conda`.
This is dependency reuse, not OS, process, or credential isolation.

| Resolved dependency | Version |
|---|---:|
| aiosqlite | 0.22.1 |
| annotated-types | 0.7.0 |
| anyio | 4.11.0 |
| certifi | 2024.12.14 |
| charset-normalizer | 3.4.1 |
| cursor-sdk | 1.0.37 |
| distro | 1.9.0 |
| h11 | 0.16.0 |
| httpcore | 1.0.9 |
| httpcore2 | 2.13.1 |
| httpx | 0.28.1 |
| httpx2 | 2.13.1 |
| idna | 3.20 |
| jsonpatch | 1.33 |
| jsonpointer | 3.0.0 |
| langchain-core | 1.6.9 |
| langchain-protocol | 0.0.19 |
| langgraph | 1.2.14 |
| langgraph-checkpoint | 4.2.0 |
| langgraph-checkpoint-sqlite | 3.1.1 |
| langgraph-prebuilt | 1.1.0 |
| langgraph-sdk | 0.4.6 |
| langsmith | 0.14.7 |
| orjson | 3.13.0 |
| ormsgpack | 1.12.2 |
| packaging | 24.2 |
| pydantic | 2.12.3 |
| pydantic-core | 2.41.4 |
| pyyaml | 6.0.3 |
| requests | 2.32.3 |
| requests-toolbelt | 1.0.0 |
| sniffio | 1.3.1 |
| sqlite-vec | 0.1.9 |
| tenacity | 9.2.1 |
| truststore | 0.10.0 |
| typing-extensions | 4.15.0 |
| typing-inspection | 0.4.2 |
| urllib3 | 2.3.0 |
| uuid-utils | 0.17.1 |
| websockets | 16.1.1 |
| xxhash | 4.0.1 |
| zstandard | 0.23.0 |

## Protected operator handoff

No receipt, key, or secret content was opened or copied into this record. Local
Git evidence confirms the supplied lineage for the **original wheel**:

- reviewed checkout `/tmp/cascade-epic55-wheel-fix` is clean at
  `f0411d5865d5465b06ebee6488c87b7289d5d228`;
- integrated checkout `/tmp/cascade-epic60-integration-base` is clean and detached
  at `6c7daf24d045f155671ee97fdcbd2fb4af5e8e71`;
- the reviewed revision is an ancestor of that integration revision; and
- the integration commit subject records the merge of PR #303.

These PR #303 identities apply only to the original wheel measured above. They
must not be used to attest corrected behavior attributed to PR #304. No exact
PR #304 corrected source revision, corrected artifact identity, or executed
runtime identity was supplied to this task. Those identities must be verified
separately and joined through the existing verifier before any corrected-build
claim is accepted. This local lineage evidence does not replace the protected
authority binding.

The reported withheld-observer rehearsal is classified only as an interruption
at the pre-drain `prepared` stage with zero starts consumed. It does not prove a
post-drain restart, preservation of a consumed start budget, or recovery through
the retained target. The live task needs separate evidence for those scenarios.
The following inputs are absent from the Task and Feature records and remain
acceptance gates for the live task:

1. protected references to the current signed schema-3 package receipt and its
   verification key (references only, never their contents);
2. the receipt's exact permitted activation target and a distinct current
   retained recovery target;
3. protected confirmation binding accepted PR #303, the clean reviewed checkout,
   the exact clean integrated checkout, and the installed bytes to that receipt;
4. if corrected behavior is cited, accepted PR #304 evidence plus exact corrected
   source, artifact, installed-byte, and executed identities, kept distinct from
   the original wheel lineage;
5. exact loopback-only non-production workspace, target and tracking roots, host,
   port, listener/control path, and owned PID/process boundary;
6. the operator's complete literal public `cascade upgrade prepare`, `activate`,
   explicit `resume`, refusal/interruption, and authorized recovery commands,
   including exact arguments and authority references;
7. separate post-drain interruption/resume and explicit retained-target recovery
   evidence, including consumed-start preservation and fresh pair verification;
8. the cleanup owner and exact authorized cleanup path, plus the retained-evidence
   destination and the checks for all owned PIDs, listener, and flock release; and
9. confirmation that the externally owned venv, wheel, reviewed/integrated
   checkouts, protected authority material, transition evidence, and sanitized
   witness evidence are retained rather than cleaned up.

Receipt-dependent or live execution must not begin until these inputs are
concrete and the existing verifier authenticates their current byte and lineage
bindings. The live task must retain the existing 30-second preflight/observer and
control-exchange bounds, 300-second drain cap, and 600-second whole-scenario cap.

## Architecture reconciliation

Reviewed paths were `DESIGN.md`, `cascade/DESIGN.md`,
`cascade/workspace/DESIGN.md`, `cascade/watchdog/DESIGN.md`, and the pinned
`model.dsl`, `views.dsl`, and `workspace.contract.json` under
`architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/`.

| Level / view | Result and specific unchanged reason |
|---|---|
| Landscape: `cascade-landscape` | Unchanged. This record adds no person, external system, trust authority, or responsibility boundary; the external installation actor and operator remain existing evidence providers. |
| Context: `cascade-context` | Unchanged. Read-only measurement neither grants receipt authority nor changes Cascade's system boundary. |
| Containers: `cascade-containers` | Unchanged. No launcher, worker, listener, durable store, or deployment boundary changed; the inherited `/opt/conda` dependencies are host packages, not a new isolated container. |
| Components: `cascade-cli-components` | Unchanged. The dependent task will exercise existing public prepare/activate/resume commands; this task adds no CLI interface or command owner. |
| Components: `cascade-supervisor-components` | Unchanged. Launcher, worker, transition writer, observer, admission gate, Workspace, and Watchdog responsibilities are untouched. |
| Code: `cascade-workspace-commands-code` | Unchanged. Existing source-linked `verify_external_package_receipt`, `prepare_candidate`, `recheck_prepared_candidate`, `SupervisorTransitionWriter`, `resume_supervisor_transition`, `activate_full_pair`, `observe_runtime_pair`, and admission symbols already own the measured flow. No source symbol or relationship changed. |
| Code: `cascade-workspace-code` | Unchanged. This audit creates no queue, checkpoint, scheduler, worktree, or recovery-ledger behavior and does not modify repository lifecycle ownership. |
| Code: `cascade-watchdog-code` | Unchanged. Independent measurement does not replace Watchdog's current product/incident postcheck or admission responsibilities and adds no Watchdog symbol. |
| Workspace behavior diagrams | Unchanged. The receipt/preflight diagram already keeps preparation non-authoritative; the activation state diagram persists intent and charges starts before effects; the normal sequence opens admission only after host observation; the failure path requires explicit resume with rechecked authority and fresh observation. This task exercises none of those transitions. |

`validate_c4_workspace` passed with 380 elements, 487 relationships, 25 views,
and 867 semantic IDs. All 344 local file links across the four reviewed designs
resolved. The reviewed Code nodes retain confined source paths, real source
symbols, component ownership, and declaration kinds for the receipt, preparation,
transition, observer, admission, Workspace, and Watchdog boundaries.

No design, model, source contract, render, snapshot, or product source was changed.
No browser/render navigation or warm-artifact performance claim was made because
there is no operator implementation diff in this task. The dependent live task
must reconcile the final operator diff and route any changed boundary to its
implementation owner, including synchronized design/model/contract/source and
context-to-Code, Level up, deep-link, pinned-source, stale-symbol/ownership, and
warm-reuse verification.

A broader pre-existing reconstruction check remains red:
`tests/architecture/test_reconstructed_design.py::test_leaf_designs_have_unique_owned_ids_and_pinned_evidence`
expects historical baseline `d932f48764cc0ceb2f4810cdd4487bef0c9ef084` in
`cascade/DESIGN.md`. The current source contract and scoped C4 tests pass. This
audit does not rewrite an accepted design or snapshot to mask that unrelated
historical reconciliation gap.

## Readiness matrix and recommendation

| Gate | Current result | Evidence or prerequisite |
|---|---|---|
| Software-ready | passed | Exact checker, pinned inventory digest, installed-byte and 42-dependency comparison above |
| Authority-valid | unknown / gated | Protected current receipt/key references and exact activation/recovery targets absent |
| Transport-ready | unknown / gated | Exact isolated roots, loopback listener/control path, port and process ownership absent |
| Pair-verified | not run | Requires the operator-owned live pair and fresh independent observation |
| Admitted | not run | Requires verified persistence and exact current acknowledgement |
| Recovery-verified | unknown / gated | The reported rehearsal stopped pre-drain at `prepared` with zero starts; separate post-drain, consumed-budget and retained-target recovery evidence is required |
| Cleanup-confirmed | not run | Requires operator-owned cleanup plus independent PID/listener/flock checks |

Recommendation: hand this record to the dependent live verification task as its
software baseline. Stop before receipt-dependent or live work until the protected
handoff is complete. Package acceptance remains unverified and belongs to the
Epic 55 Manager after independent raw-evidence review.
