# Task 4 branch review

Reviewed `task/task_055_003_004` at `d1163573` against the integrated Feature branch. The branch adds canonical queue, checkpoint, execution, action-claim and incident-reservation comparisons to the split-root public upgrade journeys. Its closeout keeps successful activation from an externally prepared package open; no package material or signed authority is identified.

## Corrections requested before integration

1. `LauncherTransitionServer._request` reads the retained activation authority with `read_bytes()` and only then checks `MAX_CONTROL_BYTES`. The new resume read must enforce its byte bound before loading the file. Its design currently claims bounded reopening.
2. `SupervisorTransitionWriter.adopt_for_resume` does not compare the reopened authority with the journal's saved `authority_digest` or request `content_digest`. A different valid signed authority at the retained path can reach adoption. Refuse that mismatch before adopting or draining and test it through the public resume path.

Both findings were sent to the Task owner in `feat_055_003:task4-resume-authority-review-20261129`. No Task 4 implementation or architecture acceptance is claimed.

## Design and diagram impact reviewed

The branch changes the Workspace control and transition implementation and `cascade/workspace/DESIGN.md`. Context, container, component and War Room Code boundaries appear unchanged because the branch adds no actor, listener, store, HTTP field or browser entry point. The existing `cascade-workspace-commands-code` symbols remain the relevant Code view; its source and source-contract validation are Task 4's final gate. Root, package, Watchdog and War Room designs require final reconciliation against the corrected integrated diff. The branch closeout reports pinned rendering and navigation, but those results do not close the two resume gates above. No accepted architecture snapshot was changed in the reviewed diff.

`git diff --check feat/feat_055_003...task/task_055_003_004` passed. The external package-success row remains a material Feature acceptance gap pending the named prepared environment, current signed authority, and exact activation and recovery targets.
