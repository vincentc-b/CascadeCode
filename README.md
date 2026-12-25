# CascadeCode

Cascade coordinates engineering work through **epics → features → tasks**.
Persistent planning teams maintain Markdown work records; task agents implement
bounded changes. A local War Room shows plans, architecture, execution, review,
and recovery. Git branches and your forge's reviews provide delivery boundaries.

## Prerequisites

- Python 3.12 or newer and Git, with your Git author name and email configured.
- A Git repository for the product, with a committed trunk branch (`main` is the
  simplest choice).
- One supported provider: Cursor through the installed Python SDK, or a `claude`
  or `codex` executable available on `PATH`. Install and authenticate your chosen
  provider separately; Cascade does not install provider CLIs.
- For the normal remote review workflow, a GitHub or GitLab remote and an
  authenticated `gh` or `glab` executable with access to that repository.
- For rendered C4 architecture reviews, Docker and the pinned Structurizr image
  described under [Architecture review](#architecture-review).

Cascade runs locally. Model requests use the selected provider. Credentials are
resolved from provider environment variables (`CURSOR_API_KEY`,
`ANTHROPIC_API_KEY`, or `OPENAI_API_KEY`), the user credential store, or supported
CLI sessions. Keep credentials out of the product repository and `cascade.toml`.

## Install Cascade

From a checkout of this repository, create a dedicated environment and install:

```bash
python3.12 -m venv ~/.venvs/cascade
source ~/.venvs/cascade/bin/activate
python -m pip install /absolute/path/to/CascadeCode
cascade --help
```

Keep that environment active when running Cascade. For development on Cascade
itself, use `python -m pip install -e '.[dev]'` from this checkout instead.

### Run the recovery contract locally

For a quick delivery check, run
`python -m pytest -q tests/lifecycle/test_approval_to_rollup_scenario.py`.
The [scripted two-Feature journey](tests/lifecycle/README.md) uses a disposable
Git repository, real validation and a simulated forge. It requires no provider
credentials. Each Task must fail a check, fix it and reach the temporary
main branch through automatic delivery.

The `Recovery contract` check exercises the real-repository owner journey,
cumulative incident budgets, provider admission, review publication and
independent postchecks. From a fresh checkout, reproduce the CI selection with
only the declared development dependencies:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
timeout --kill-after=10s 8m \
  python -m pytest -q \
    tests/test_late_repair_convergence.py \
    tests/task/test_incident_budget.py \
    tests/agent/test_provider_recovery_contract.py \
    tests/test_review_publication_safeguards.py \
    tests/test_review_recovery_journey.py \
    tests/test_review_health.py \
    tests/test_review_rebase.py \
    tests/test_resolution_actions.py \
    tests/watchdog/test_reservations.py \
    tests/watchdog/test_audit_investigation.py \
    tests/watchdog/test_parent_lifecycle_postcheck.py \
    tests/feature/test_publication.py::test_review_recovers_remote_creation_before_local_registry_write \
    tests/lifecycle/test_approval_to_rollup_scenario.py \
    tests/war_room/test_dispatch_routes.py::test_activate_epic_human_success \
    tests/war_room/test_dispatch_routes.py::test_interrupted_local_feature_close_retries_terminal_delivery \
    --tb=short
```

Exit status `124` means the local eight-minute command bound expired and is a
failure. CI keeps the job-level ten-minute limit and retains only a redacted,
bounded diagnostic tail when the selection fails. The late-repair fixture uses
production Task boot/skill wiring, real Git and validators, and actual worker
restart/postcheck; provider/forge transport and discovery evidence are scripted.
It requires no installed provider CLI. Its synthetic red/green source edit
changes byte length to avoid timestamp-based Python bytecode cache reuse on
fast runners. The gate runs on relevant PRs and on `main`; inspect the exact
merged revision's result rather than relying solely on the PR check.

## Initialize a product repository

For a new product:

```bash
mkdir my-product
cd my-product
git init -b main
cascade init
```

For an existing product, check out its trunk and run `cascade init` there. You can
also pass `--root /absolute/path/to/my-product` to `init` and `up`.

Initialization creates:

```text
cascade.toml                       Provider and automation settings
skills/design/SKILL.md              Design ownership and maintenance policy
skills/design/templates/DESIGN.md   Starting point for project designs
skills/roles/*/SKILL.md             Agent role playbooks
skills/ui-design/SKILL.md           Optional scoped UI design playbook
docs/epics/{1_backlog,2_active,3_completed}/
docs/features/{1_backlog,2_active,3_completed}/
docs/tasks/{1_backlog,2_active,3_completed}/
```

It also adds runtime ignore entries to `.gitignore`. It does not start agents,
create a remote, commit files, or write a placeholder project `DESIGN.md`.
Rerunning `cascade init` installs missing guidance while preserving existing
configuration, custom playbooks and templates. Existing files are not upgraded
automatically; review upstream guidance changes when upgrading Cascade.
For existing repositories, explicitly review the released UI adapter and
conditional role playbooks against local policy, merge the intended changes
into the repository's `skills/` tree, and commit them through normal review.
The bundled guidance installer fills missing files only.

Git does not track empty directories. Run `cascade init` after cloning a product
repository to recreate any empty board columns.

## Configure providers and commit the foundation

Edit the generated `cascade.toml`. Select a provider and real model IDs available
to your account for each tier. For example, replace the placeholders below:

```toml
task_parallelism = 4

[automation]
enabled = true
poll_seconds = 15
remote = "origin"

[providers]
default = "codex"

[providers.codex]
epic = "<available-model-id>"
feature = "<available-model-id>"
task = "<available-model-id>"
```

Blank settings in the generated file leave model selection open. Configure
all three tiers. New briefs record preferences. At Epic activation, the War
Room checks provider availability and lets you confirm team assignments.
Each later dispatch still checks the applicable selection.
Additional provider tables can remain in the configuration.

Write a short product README describing purpose and local development commands.
If a system already exists, document its current design using the installed
template and skill. For an empty repository, the first planning team can establish
design boundaries from the brief and maintain them as implementation proceeds.

Commit the foundation before starting work:

```bash
git add .gitignore cascade.toml skills README.md
git commit -m "Initialize product and Cascade guidance"
```

Include `DESIGN.md` and existing source files if you created or changed them.
For the normal forge workflow, create an empty remote repository, then connect it
and push (replace the URL):

```bash
git remote add origin <your-repository-url>
git push -u origin main
```

Use your actual trunk name for an existing repository. Cascade selects `main`
when present; otherwise it must be able to resolve a unique non-integration
trunk. Run the supervisor from that trunk, not an `epic/*`, `feat/*`, or `task/*`
branch.

## Start and deliver the first epic

```bash
cascade up
```

Open **http://127.0.0.1:8765**. Use `--port` to select another port.

1. **Create brief.** Describe the intended outcome, success criteria, constraints,
   and non-goals. Set role preferences for model size and reasoning, plus the
   team Flex preference. Brief submission opens a review targeting the product trunk.
2. **Merge the brief review and activate the team.** Wait for the backlog to
   update or select **Refresh briefs**. Select **Activate team** and confirm
   the provider, model and reasoning for the Epic Manager, Epic Architect,
   Feature Lead, Feature Architect and SWE, plus the team-wide Flex setting.
   Activation saves those assignments before the team starts. If availability
   changes, review the refreshed choices and confirm again.
3. **Review the plan.** The epic team develops its plan and feature breakdown.
   Review requirements, scope, dependencies, proposed architecture, and open
   questions. Ask for revisions through the team's comments. Select **Approve
   plan** when the plan is ready.
4. **Let teams execute.** With automation enabled, eligible features dispatch and
   feature teams create tasks. Task agents implement and test scoped changes.
   Monitor progress, provider blockers, and recovery state in the War Room.
5. **Review delivery.** Feature reviews target the owning epic branch; review
   feedback returns to the team for follow-up work. Review the epic's final
   implementation review into trunk and resolve outstanding closure checks.
   Approval of a plan is separate from approval of its delivered implementation.

The usual branch shape is `task/* → feat/* → epic/* → main`. Follow the review
links and readiness state shown by the War Room rather than moving work records
between directories by hand.

The Epic lanes are visible on load and the Feature lanes default to the active
Epics. Select an Epic to inspect its Features, including the backlog and completed items, then select
a Feature to load its Tasks. Expand **Dispatch summary**, **Open merge requests
and team delivery checks**, or **Providers** when those details are needed.
Health, current work and recent toasts continue updating independently. The
focused board uses compressed JSON when the browser accepts gzip, including
when accessing the loopback port over SSH forwarding. The
[War Room refresh design](cascade/war_room/DESIGN.md#refresh-latency-and-coherent-read-projections)
describes the request scope, deadlines and failure behavior.

### Following work in the War Room

After a lifecycle action, the board requests the current state immediately.
An open, visible tab also receives events when the local worker records a
Task change, updates a Feature review or starts or finishes a team turn.
A change may take a board read to appear. While an Epic closes, watch its
elapsed time and final result. Repeated clicks join the same running close.

- **Validating** means repository checks are running. **Awaiting merge**
  means the worker has handed off delivery.
- **Idle** identifies a wait for dispatch or an inactive local team.
  **No signal** means there is insufficient evidence of worker activity.
- **Blocked** shows the known obstacle. Use the suggested action or draft
  a request to the owning Feature team. Review the draft before sending.
- **Health audit** shows when the supervisor is accepting work without a
  recorded upgrade. Deployment verification is separate. A missing
  deployment record alone requires no action when local automation is ready.

Tabs reconnect after transport interruptions. A slower refresh covers
external edits, changes from other processes and missed notifications.
GitHub check and review discovery still runs on the existing schedule.
See [local progress and closeout](cascade/war_room/DESIGN.md#local-progress-and-long-running-closeout).

### After merging a review

A green source-branch check is not proof that the final merge result is green.
Check the required CI on the actual merged trunk revision. With automation
enabled, **Pull main** refreshes a read-only remote backlog snapshot; it does
not synchronize the operator's local Git branch. With automation disabled, it
uses the existing fast-forward-only trunk path. When you need the local code
checkout to match the remote trunk, inspect and synchronize it explicitly:

```bash
git branch --show-current
git status --short
git fetch origin main
git rev-list --left-right --count main...origin/main
```

On the checked-out `main`, use `git pull --ff-only origin main` when the incoming
changes can be fast-forwarded without overwriting local work. Substitute the
configured remote/trunk names as needed. If it refuses, preserve local changes
and resolve the divergence through the normal Git review/integration path; do
not reset or force-push. Verify both `git rev-parse main origin/main` values
match after synchronization. Review approval, branch synchronization, the
post-merge CI result, and the running supervisor revision are separate facts.

Epic closeout accepts a cancelled Feature only if cleanup is complete and the
canonical Epic records the exact resolved `continue_reduced_scope` disposition.
The cancelled document remains in `3_completed` with status `cancelled`;
this does not count as delivered implementation or waive other review gates.

Stop the foreground supervisor with Ctrl-C; restart with `cascade up` from the
same trunk. Durable work records and runtime state support continuation.
The editable-source update path can restart the worker under the existing
launcher. An authority-backed prepared candidate can replace either the worker
or the full pair without rebinding the configured listener:

```bash
cascade upgrade prepare --root /absolute/path/to/product \
  --request-id upgrade-123 --recipe /protected/candidate-recipe.json \
  > /protected/prepared-candidate.json
cascade upgrade activate --root /absolute/path/to/product \
  --candidate /protected/prepared-candidate.json \
  --authority /protected/runtime-authority.json
```

The four commands have separate authority prerequisites:

- `prepare` is read-only. It requires a bounded recipe naming the exact loopback
  endpoint, current configuration digest, executable, entry points and
  dependencies. A source candidate additionally requires a clean exact Git
  checkout. A package candidate requires an externally signed package receipt,
  its separately provisioned key, exact environment/import closure and an
  explicit activation target. Preparation validates those facts and writes no
  transition authority.
- `activate` requires the exact JSON emitted by `prepare` plus a separately
  supplied deployment-authority JSON file. The live launcher rechecks candidate
  bytes, roots, configuration and authority-dependent evidence before it creates
  the serialized transition. A recipe, candidate file, Task merge, healthy
  endpoint or local filesystem access is not deployment authority.
- `resume` requires the original request ID, the same live supervisor lock owner
  and an existing nonterminal journal whose exact candidate and retained
  authority evidence still recheck. It accepts no replacement candidate or new
  authority and never restores the consumed three-start budget.
- `recover` requires the failed request ID and a previously independently
  verified working recipe retained by that journal. Its referenced recovery
  authority file must still exist, remain bounded and decode to the exact
  retained authority digest; a package recipe must carry the explicit signed
  recovery target. Recovery rechecks those files, terminals the failed request
  and uses the same remaining start budget. It does not install, reset source,
  create authority or infer rollback permission.

After a charged activation failure, use `cascade upgrade resume --root
/absolute/path/to/product --request-id upgrade-123`. Use `cascade upgrade
recover --root /absolute/path/to/product --request-id upgrade-123` only when the
retained verified recipe and recovery authority satisfy the prerequisites above.

Check `/api/health` for `serving`, `automation.ready`, the four distinct
`admission` flags, and the bounded `operator_upgrade` projection; then check `/api/board`
for a successful board response. A ready listener or ordinary local startup is
host-observed but remains deployment-unverified and does not by itself attest a
reviewed runtime repair.
New workspaces enable automation. Setting `[automation].enabled = false` opts
into manual lifecycle controls; it does not configure providers or disable
independently configured health audits. Some delivery paths support local
operation without a forge; the brief-to-review walkthrough above requires one.

### Hand off a reviewed orchestration repair to the runtime

A Task commit, merged review, and running supervisor are separate facts. Use this
procedure when the supervisor itself needs a reviewed Cascade repair. It does not
authorize installation, change a product checkout, or deploy from a Task branch.

1. Record the accepted review URL and its exact source commit. In a separately
   prepared checkout of that reviewed commit, verify both the commit and a clean
   tree before changing the installed runtime:

   ```bash
   git -C /absolute/path/to/reviewed/CascadeCode rev-parse HEAD^{commit}
   git -C /absolute/path/to/reviewed/CascadeCode status --short
   ```

   Record that commit as the expected running revision. Leave the validated
   delivery and its recovery action queued until the post-restart check succeeds.
2. In the terminal that owns `cascade up`, press Ctrl-C once. This invokes the
   supervisor's bounded drain: new mutations are refused, live turns get their
   configured grace period, and remaining turns are cancelled with durable state
   preserved. Wait for the command to exit. A second interrupt escalates to a
   forced stop and should be used only when graceful drain cannot finish.
3. Only with separate installation authority, update the dedicated Cascade
   environment from the reviewed checkout using the installation procedure in
   [Install Cascade](#install-cascade). Do not edit site-packages, import private
   repair functions, hotpatch the old process, or change lifecycle/event files.
4. With the same environment active, create a runtime-authority manifest. This
   command refuses a dirty or stale reviewed checkout, an unknown integration
   commit, or installed Python bytes that differ from the reviewed source. It
   records evidence only; it does not install software or grant installation
   authority:

   The installation actor supplies a version-1 JSON receipt containing
   `accepted_review_url`, `authorized_actor`, `environment`, both absolute
   repository paths and exact revisions, and `installed_source_sha256`. Its
   `receipt_id` is SHA-256 of the canonical JSON body (sorted keys, compact
   separators); `signature` is HMAC-SHA256 of that same body plus `receipt_id`
   using the separately provisioned key (at least 32 bytes). Receipt issuance
   is deliberately outside Cascade and must follow the environment's approval
   and credential policy.

   ```bash
   cascade runtime-bootstrap \
     --reviewed-source /absolute/path/to/reviewed/CascadeCode \
     --integrated-source /absolute/path/to/guarded/integration-checkout \
     --deployment-receipt /protected/signed-deployment-receipt.json \
     --authority-key /protected/installation-authority.key \
     --output /protected/runtime-authority.json
   ```

   A non-editable installation may not live inside a Git checkout. In that case,
   the command binds its installed package bytes to the reviewed checkout rather
   than guessing a revision from the package path.
5. Start from the product trunk with that exact manifest:

   ```bash
   cascade up --root /absolute/path/to/product \
     --runtime-authority /protected/runtime-authority.json \
     --runtime-authority-key /protected/installation-authority.key
   ```

   Verify `curl -fsS http://127.0.0.1:8765/api/health` reports `serving` and that
   `runtime_identity.verified` is `true`. Record its reviewed and integrated
   revisions, signed deployment receipt, installed-source digest, loaded-module
   origins/digests, worker PID, host boot/process-start identity, capability
   generation and timestamp. Cascade revalidates the signed receipt, both clean
   exact checkouts, review ancestry and installed bytes before each spawn. The
   launcher independently reads `/proc`, the selected import root, module bytes
   and its own capability generation before setting `verified`; stale, mixed,
   wrong-root or changed evidence fails closed. Linux `/proc` is therefore a
   prerequisite for deployment proof.
   Starting without `--runtime-authority` remains supported for ordinary local
   operation but reports `runtime_authority_missing` and is not deployment proof.
   With automation enabled, wait for the normal review poll and record the War
   Room review-health outcome for the queued repair. If automation is disabled or
   the forge is unavailable, keep the delivery queued and record the postcheck as
   unperformed; do not manufacture success with an internal Python call.

If the old running code cannot admit the repair, the exact prerequisite is:
gracefully stop that old supervisor, obtain separate authority to install the
reviewed revision, obtain the installation actor's signed deployment receipt and
provisioned trust key, and restart it before retrying the canonical queued
operation. A local Task merge, caller-supplied SHA, unsigned receipt, or healthy
endpoint alone does not satisfy that prerequisite.

## Keep documentation useful

| Document | Purpose |
|---|---|
| `README.md` | Getting started, configuration, development, operation, and navigation. |
| Root `DESIGN.md` | Current system goals, shared contracts, architecture boundaries and durable rationale. |
| Child `DESIGN.md` | Current behavior, interfaces, state and decisions owned by a meaningful subsystem. |
| Epic / feature / task records | Delivery scope, IDs, dependencies, plans, revisions, decision history, test results and closeout. |

Design documents explain the system as it currently works. Use stable semantic
requirement and decision IDs such as `REQ-QUEUE-001`; give each one a single
owning design. Parent designs link to child detail instead of duplicating it.

Keep "introduced by epic …", delivery dates, progress logs and implementation
chronology in work records. For example, a design should say "Retries use a
durable checkpoint to avoid duplicate delivery"; the task record can explain
when and why that behavior was implemented. Domain/schema examples may contain
IDs when those IDs are necessary to explain the product itself.

Planners assign affected designs and diagram updates; implementers reconcile
them with actual code; reviewers check them before sign-off and closeout.
Closeout records list designs reviewed, verification, explicit gaps and justified
no-change decisions. These are agent review requirements, not an automatic
semantic lint gate. Read the [design skill](skills/design/SKILL.md) and
[template](skills/design/templates/DESIGN.md) for the complete contract.

## Visual context for UI work

For planned UI work, use the [versioned scoped UI adapter](skills/ui-design/SKILL.md)
to select upstream guidance and record experience acceptance. Feature teams
assign the adapter through Task skills metadata to scoped UI implementation
and independent verification Tasks. Non-UI Tasks use the existing role
defaults. Installing repository guidance does not acquire Impeccable;
approved and verified local dependencies are required before tool use.

The product-side [PRODUCT.md](PRODUCT.md) and [War Room visual specification](cascade/war_room/UI-DESIGN.md)
carry product and visual guidance. Follow the [Workspace context contract](cascade/workspace/DESIGN.md#visual-context-ownership)
to use them with a tool that expects conventional filenames.

Use the already approved Impeccable skill archive (4.13.16,
`cd6468b3fa292d0c1625ebf275e0221d14858b77`) and engine (0.1.51) from the
registered Epic dependency location. Verify the digests against the approved
dependency evidence before invocation. The following local Python usage assumes
the existing engine, an absolute verified engine path, and a resolved
ProjectContext. Use the actual project context for split tracking layouts.

```python
from pathlib import Path
from cascade.workspace.types import ProjectContext
from cascade.workspace.visual_context import resolve_visual_context, stage_visual_context

project = ProjectContext.colocated(Path.cwd())
context = resolve_visual_context(
    project, "cascade/war_room/templates/war_room.html",
    "cascade/war_room/UI-DESIGN.md",
)
with stage_visual_context(context, token_paths=[
    "cascade/war_room/static/war_room.css",
    "cascade/war_room/static/plan_viewer.css",
    "cascade/war_room/static/dependency_review.css",
]) as staged:
    print(staged.cwd, staged.target, staged.product_path, staged.design_path)
    # Invoke and verify the engine here while the private files exist.
```

Within the context manager, run the verified engine with `cwd=staged.cwd`,
a private HOME/config/cache, offline/no-telemetry/no-update flags
(`IMPECCABLE_OFFLINE=1`, `IMPECCABLE_NO_TELEMETRY=1`,
`IMPECCABLE_NO_UPDATE_CHECK=1`) and a bounded timeout (30 seconds for the
context and lookup commands). Use `context --target <staged.target> --command critique`
and `design-lookup --target <staged.target> overview --panel`.
Require successful exit, `RESOLVED_CONTEXT` with the staged cwd, target and
`targetExists=true`, explicit staged PRODUCT.md and DESIGN.md paths,
and visual markers and token lookup matching the selected sources. Compare
staged document bytes against the originals. The engine summarizes longer
documents, so inspect the full staged files for detailed guidance. Architecture
links in a visual document can produce a dead-path diagnostic because the
architecture files are intentionally outside scratch. Record the diagnostic;
do not follow automatic migrations or repair instructions in engine output.
Treat missing or mismatched context or unexpected diagnostics as a refusal. The stage has only copies of
the declared inputs; rendered review still needs the real scoped browser fixture.

Shape, critique, audit, init, document and polish are guidance playbooks in the pinned
archive. Use native context and design-lookup with agent playbooks when a
provider lacks native verbs. Apply Operate guidance to the existing interface
and assess real rendered states. Report unavailable tooling or browser access
as an evidence gap. Write any generated context or sidecar in the private stage.
The pinned engine's `design-sidecar stamp` command is unavailable; sidecar
generation/stamping remains unsupported. Review markdown candidates in scratch
and apply only authorized changes to the exact declared existing document:
call `validate_visual_destination(project, relative_path)` immediately before
the edit and check that it equals the selected context's product or visual path.
If source content changed during the review, reopen and review current inputs.
Keep candidate/destination hashes, resolved paths, source revision, command,
pins, rendered evidence and findings in the work record. The context manager
cleans up on exit. After interruption, discard old scratch and resolve anew.

Refresh the visual specification against actual source tokens and rendered
behavior when the visual system changes; retain product facts and label
inferences. Revalidate resolver behavior and preservation evidence before
adopting a new upstream version through the dependency approval process.
The [pilot evidence](docs/feature_artifacts/feat_067_001/pilot/REPORT.md)
documents the native command limitations and initial rendered assessment.
This local adapter is available for explicit use by cooperating callers.
The existing role boot, review and authorization workflow remains authoritative.

### Advisory static UI audit

The Workspace runner uses the pinned local archive and engine described in
[the UI adapter](skills/ui-design/SKILL.md). Supply the actual product and
tracking checkout roots, explicit scan scope, visual context, and a previously
unused JSON destination in an authorized work-artifact directory outside the declared scan scope. For the War
Room pilot, set `AUDIT_DEPS` to the approved absolute Epic dependency directory
and `AUDIT_OUTPUT` to an unused absolute evidence filename.

```sh
python -m cascade.workspace.ui_audit \
  --target-root "$PWD" --tracking-root "$PWD" \
  --surface cascade/war_room/templates/war_room.html \
  --visual-path cascade/war_room/UI-DESIGN.md \
  --token cascade/war_room/static/war_room.css \
  --token cascade/war_room/static/plan_viewer.css \
  --token cascade/war_room/static/dependency_review.css \
  --context-marker 'Cascade War Room' \
  --lookup-term=--panel --lookup-expected='--panel: #1a1d24' \
  --scan cascade/war_room/templates \
  --scan cascade/war_room/static \
  --exclude cascade/war_room/static/vendor \
  --archive "$AUDIT_DEPS/impeccable-source.tar.gz" \
  --engine "$AUDIT_DEPS/impeccable" --output "$AUDIT_OUTPUT"
```

For split repositories, supply the configured tracking root and
`--architecture-destination tracking` if architecture is owned there.
Choose a distinctive marker from the actual visual specification and a
source-derived expected lookup value (with a corresponding lookup term).
The runner verifies both pins, archive metadata, native version, staged
document hashes, resolved context and lookup before scanning. It uses
private scratch copies with relative asset paths, private HOME/config/cache
and offline flags.

Scope accepts explicit relative files or directories of HTML/HTM (including
server-rendered HTML templates), CSS and JavaScript. Vendor, generated,
build, dist, node_modules and hidden directories are excluded by name.
Declare other generated locations with repeatable `--exclude`. Unsupported
extensions, unsafe links, missing paths and unscanned inputs appear in the
inventory. The repository root is refused. The initial limits are 512
inventory entries, 128 selected source files, 512 KiB per source/context
file and 16 MiB each for total selected source bytes and total context input bytes. Each command is limited to 30
seconds, each attempt to a 180-second command budget with elapsed deadline
checks, and each stdout/stderr stream to 32 KiB. Local bounded file and
archive verification and atomic evidence writing incur additional filesystem
overhead. Commands stop on timeout or stream overflow.

An exit of 2 from the detector with valid JSON findings is an advisory
result. The runner's exit 0 means evidence is complete for the declared static
scope. Exit 1 means refusal, failure, interruption or a coverage gap. Inspect
each file's detector status, exclusions, findings and captured diagnostics.
Missing linked stylesheets can leave color and custom-property rules incomplete;
JavaScript DOM behavior and template rendering require actual browser and
agent critique/audit evidence. The native scanner has limited rule coverage
even for a successful empty list. The local Linux pilot makes no downstream
platform or accessibility conformance claim. Findings remain advisory and
existing delivery validation is governed by its existing configuration.

Each attempt records source revision, hashes, tool/skill identities, scope,
command arguments, duration, outputs and completeness. Choose a new output
filename for every attempt. Prior files are preserved and results are
published atomically. A forcibly killed process may leave no final artifact.
Interruption with SIGINT/SIGTERM during scanning records incomplete evidence.
Re-resolve inputs and rerun against the current checkout after a source change
or failed attempt. The runner checks current inventory, context hashes, pins
and revision before marking an attempt complete.

For a pin update, follow the UI adapter's dependency review and approval
procedure. Verify archive and executable digests, metadata and actual verbs.
Update the reviewed runner constants and adapter together, reproduce the
context checks in both repository layouts and rerun focused tests and browser
evidence. The runner does not acquire dependencies. The recorded package-review
acquisition limitation remains informational.

## Architecture review

Use C4 views for significant architecture and focused behavior diagrams for
flows or recovery. Maintain source links, requirement/decision ownership, and
verification alongside code. A successful render alone does not prove that the
model describes the implementation.

The renderer expects its pinned image to be available locally. From the active
Cascade environment, pull the image selected by the installed version:

```bash
python -c 'import subprocess; from cascade.workspace.c4_render import STRUCTURIZR_IMAGE; subprocess.run(["docker", "pull", STRUCTURIZR_IMAGE], check=True)'
```

The plan page has **Epic / feature / task**, **DESIGN.md changes**, and
**C4 diagrams** tabs. The plan tab initially shows the proposed plan, with an
optional comparison to the original brief; the design tab shows changed design
documents with their surrounding context.

C4 diagrams shows one combined diagram: red removals, green additions, amber edits, and
unchanged elements for context. Click a marked element to explore its deeper view.
Click a leaf element or relationship to inspect before/after details; use
**Semantic targets** to inspect expandable elements without navigating.
**Explore selected element** also opens a verified deeper view;
**Level up** returns to its parent. Zoom and pan survive background refreshes;
**Fit** resets the current view. A rewired relationship shows both its old red
connection and its new green connection.

**L1: System context** is the starting view. Click Cascade to open **L2: Containers**;
**Level up** stops at context. **Project landscape** remains an optional overview
in the selector, outside the normal drill-down path. Explicit saved view links
are preserved. Landscape and context can contain the same elements when
the landscape consists of one system and its immediate surroundings. The container
view expands Cascade into Operator CLI, War Room, Service and Repository artifacts.
Identical displayed graphs retain the same layout between views.

The comparison uses committed project/proposal revisions. **Refresh comparison**
reloads the page to obtain new pins; uncommitted architecture edits do not appear
until committed. A first comparison can show a rendering status while its
combined layout is prepared. Merge conflicts are reported explicitly and must
be reconciled before a fresh integration preview can be rendered.

The Architecture tab browses a selected branch at a pinned revision. Drill
through an application's components to see the Code view. Each code box shows
its declaration kind. Select a box to see the symbol and open its pinned source.
The [C4 guide](architecture/target-9f61bc6d6f8ae8cb7d196c8b327650d5/README.md#integrated-code-level)
explains the labels and maps the views to their source.
Published review and approval evidence remains separate from previews; do not
replace accepted snapshots to make a check pass. Interaction is described in the
[War Room design](cascade/war_room/DESIGN.md#single-diagram-architecture-differences);
model/source contracts and local rendering belong to the
[workspace design](cascade/workspace/DESIGN.md#derived-comparison-rendering).

## Separate tracking repositories

Start with colocated code and work records unless you need separate storage.
The product configuration can select a tracking repository using the top-level
`tracking_repository` setting (local path or Git remote). Optional
`[architecture].destination = "tracking"` also places architecture documentation
there; the default is `"target"`. Configure these before starting the supervisor.
The target remains the product code repository. See the
[repository configuration implementation](cascade/workspace/project_config.py)
and [workspace design](cascade/workspace/DESIGN.md) for routing details.

## Troubleshooting and development

- **Missing board or playbooks:** run `cascade init`, review the new files, and
  commit them so integration branches can use them.
- **No model turn starts:** check provider availability, authentication and tier
  model settings; inspect the War Room's specific blocker before retrying.
- **Trunk cannot be resolved:** make the initial commit and check out `main` or
  the repository's unambiguous product trunk.
- **Brief missing from backlog:** confirm its review is merged into the configured
  remote trunk, then refresh with **Pull main**.
- **Board unavailable: duplicate id:** the error names physical files in a
  checkout. Inspect both against the accepted review and canonical owner before
  reconciling the stale copy; preserve the terminal record, cancellation feedback
  and history. Correct the published source/target tree through normal Git
  integration, then synchronize any affected clean worktree. Do not change a
  document's status or delete an arbitrary duplicate just to make the board load.
- **503 after updating Cascade:** inspect `/api/health` and the local supervisor
  status. If the old launcher rejects the newer worker's readiness message,
  gracefully stop and restart the complete launcher from the updated, intended
  environment instead of repeating worker-only startup attempts. Confirm both
  health and board availability after restart.
- **Architecture rendering unavailable:** check Docker and the pinned local image;
  retain the reported verification gap until rendering succeeds.

For Cascade contributors, install the development extra and run relevant tests:

```bash
python -m pytest tests/workspace/test_init.py tests/watchdog/test_role_skills.py
```

[DESIGN.md](DESIGN.md) describes Cascade's own architecture. The `tests/` tree
contains unit, integration and browser checks; some suites require additional
tools or services. Run the checks relevant to the subsystem you change.
