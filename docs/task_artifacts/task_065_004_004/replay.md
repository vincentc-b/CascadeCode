# Replay notes

Use a fresh detached checkout per input. Retain Python 3.12.8, Git, pytest, installed Chromium and the pinned renderer. Keep all forge refs local to disposable fixtures. Timings include contention and process setup where reported by pytest. Run the bounded selection separately from load-sensitive diagnostics.

## Admission profiler

Recovered parent handoff verbatim below. The original load is unknown. Save as stage065.py outside the checkout in a new private directory. Substitute an isolated output filename for /tmp/stages065 before running. Use PYTHONPATH pointing first at the private directory then the checkout. Run pytest -p stage065 -q tests/test_late_repair_convergence.py -k watchdog_owner --tb=short. The hook profiles only the current thread. A true return does not mean the returned record admitted the operation.

```python
import sys,time
def pytest_runtest_call(item):
    starts={}
    def profile(f,event,arg):
        name=f.f_code.co_name
        if name in ('project_audit_observation','dispatch_audit_recovery','_bounded_admission','_incident_contract','_bind_original_incident','claim','_execute_reservation','try_complete_feature','reconcile_feature_review_completions'):
            if event=='call': starts[f]=time.monotonic()
            elif event=='return' and f in starts:
                with open('/tmp/stages065','a') as out: print(item.name,name,round(time.monotonic()-starts.pop(f),3),bool(arg),file=out)
    sys.setprofile(profile)
def pytest_runtest_teardown(item):
    sys.setprofile(None)

```

## Recovery selections

Run the shell selection from the repository root. Change to the baseline checkout before each comparison. Each invocation gets a fresh pytest temporary directory.

```bash
timeout -k 10s 8m python -m pytest -q $(awk '/^ +tests\//{print $1}' .github/workflows/recovery-contract.yml) --tb=short
python -m pytest -q tests/test_late_repair_convergence.py -k 'parent_requested or watchdog_owner or bounded_feature' --tb=short --durations=0
python -m pytest -q tests/test_review_health.py tests/test_review_rebase.py tests/feature/test_publication_upgrade.py tests/feature/test_repair.py -k 'normalized_epic or gitlab_feature or exact_receipt or legacy_single or registered_repair_classification or mint_mcp' --tb=short --durations=0
python -m pytest -q tests/architecture/test_reconstructed_design.py tests/test_tracking_find.py tests/war_room/test_open_reviews_api.py tests/boss/test_epic_complete.py --tb=short
python -m pytest -q tests/test_review_rebase.py tests/feature/test_publication.py tests/watchdog/test_audit_admission_cleanup.py tests/workspace/test_c4_source.py -k 'published or publishes or recovery_ or preflight or recovery or target_race or timeout or stale_source or changed_component_owner or rename_continuity or mixed_checkpoint or ancestry_order or interruptions or ipc or remote_creation' --tb=short --durations=5
python -m pytest -q tests/test_review_rebase.py tests/feature/test_publication.py tests/watchdog/test_audit_admission_cleanup.py tests/feature/test_repair.py tests/workspace/test_c4_source.py -k 'recovery_workflow or recovery_resumes or scoped_validation or clean_owned or target_race or timeout or stale_source or changed_component_owner or rename_continuity or mixed_checkpoint or ancestry_order or interruptions or ipc or remote_creation or authorized or introduction_marker or refuses_missing_approval or source_after_checks' --tb=short --durations=5
python -m pytest -q tests/war_room/test_ui_render.py -k 'open_review_repair_journey or periodic_review_recheck_in_real_browser' --tb=short
python -m pytest -q tests/war_room/test_operator_request_journey.py tests/war_room/test_resolve_worktree.py tests/watchdog/test_audit_investigation.py tests/watchdog/test_reservations.py --tb=short
```

## Negative control

At the Feature 003 verifier pin, write a temporary copy of tests/test_review_health.py. Insert exactly one line at the original line 1253 immediately after setting the fresh run to 18 and before reconciliation.

```python
        material["conclusion"] = "skipped"
```

Run PYTHONPATH=. python -m pytest -q '/tmp/test_negative4.py::test_normalized_epic_conflict_routes_once[True-False]' --tb=short against that checkout. Passing this old assertion demonstrates the defect. On the candidate run the unmodified same node which asserts the opposite for skipped and requires fresh completed success for restoration.

## Component selection

Use the shared clone and checkout setup of ../task_065_002_003_browser.py with the exact candidate argument. Retain the browser test body from the server start onwards, choose review-obligation and print component, view.input_value() and target(component).count() immediately before target(component).click(). The unmodified wait for readiness precedes this diagnostic. Repeat for mandatory-review. Count a click only after observing its Code view, pinned source and return to the owning view.

## Selective retries and owner controls

```bash
python -m pytest -q tests/test_late_repair_convergence.py -k watchdog_owner --tb=short --durations=0
python -m pytest -q tests/test_late_repair_convergence.py -k 'independent-verifier or bounded_feature' --tb=short --durations=0
python -m pytest -q tests/test_late_repair_convergence.py tests/feature/test_repair.py tests/watchdog/test_dispatch.py -k 'current_heads or prepared_repair or stacked_recovery or exact_repair_approval or task_boot_uses or review_repair_mint or replay_is_idempotent' --durations=0 --tb=short
python -m pytest -q tests/watchdog/test_audit_admission_cleanup.py::test_live_parent_refunds_accepted_claim_when_accept_ipc_is_lost tests/watchdog/test_reservations.py::test_restart_reclaims_parent_crash_before_handoff_and_executes_once tests/test_review_rebase.py::test_changed_remote_source_after_checks_stops_before_lease_push tests/test_review_rebase.py::test_end_to_end_clean_owned_rebase_records_evidence_and_updates_only_review_source tests/test_review_rebase.py::test_recovery_blocks_a_remote_target_race_without_publication tests/test_review_publication_safeguards.py::test_review_validation_respects_explicit_repository_command --tb=short --durations=0
python -m pytest -q tests/watchdog/test_parent_lifecycle_postcheck.py tests/test_review_publication_safeguards.py tests/test_review_recovery_journey.py tests/test_review_health.py tests/watchdog/test_dispatch.py -k 'postcheck or claims or timed_out_recovery or mandatory or typed_wait or generation or material_repair_identity or exact_candidate or unaccepted_history or mechanical_feature or admitted_at_dispatch' --tb=short --durations=5
PYTHONPATH=. python docs/task_artifacts/task_065_004_004/render.py /tmp/new-review-evidence
```

For the request test repeat the browser node at each width. Override only Browser.new_page viewport to 390×900 and 1280×900 and trace whether each navigation includes the operator route. Leave the response handlers, session authentication, keyboard, history and wait assertions in the test intact. The review card alone uses the synthetic observation and decision fields with real CSS and scripts. Synthetic Enter observations intercept navigation to record the destination without contacting the forge.

## Environment and fallback evidence

Use Python's regular module search for the checked-out revision. A second working tree must run from its own root. Resolve the exact negative node using a file outside the source directory with PYTHONPATH set to the negative worktree. For the original provider serializer compare completed skipped and completed success at each pin with this local probe.

```python
from cascade.tracking import _github_check_results

for conclusion in ("skipped", "success"):
    run = {
        "name": "Recovery contract",
        "id": 57,
        "app": {"id": 42},
        "head_sha": "a" * 40,
        "status": "completed",
        "conclusion": conclusion,
    }
    checks = _github_check_results(
        {"check_runs": [run]}, {"statuses": []},
        source_head="a" * 40, target_head="b" * 40, current=True,
    )
    row = checks["checks"]["Recovery contract"]
    print(conclusion, row["status"], row.get("actual_pass", "absent"))
```

For staging use the admitted checkout as cwd. This read-only fragment checks the explicit source bytes and exits the private context. A native engine run still requires an admitted artifact.

```python
from pathlib import Path
from cascade.workspace.types import ProjectContext
from cascade.workspace.visual_context import resolve_visual_context, stage_visual_context

project = ProjectContext.colocated(Path.cwd())
context = resolve_visual_context(
    project, "cascade/war_room/static/open_reviews_pane.js", "cascade/war_room/UI-DESIGN.md"
)
with stage_visual_context(context, token_paths=["cascade/war_room/static/war_room.css"]) as staged:
    assert context.product_path.read_bytes() == staged.product_path.read_bytes()
    assert context.visual_path.read_bytes() == staged.design_path.read_bytes()
    assert context.surface.read_bytes() == staged.target.read_bytes()
```

## Assignment and dispatch controls

```bash
python -m pytest -q tests/test_late_repair_convergence.py tests/feature/test_repair.py tests/watchdog/test_dispatch.py -k 'current_heads or prepared_repair or stacked_recovery or exact_repair_approval or task_boot_uses or review_repair_mint or replay_is_idempotent' --durations=0 --tb=short
```
