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

The [Recovery contract](.github/workflows/recovery-contract.yml) uses
[one test runner](tests/ci.py) with different scopes.

| Stage | Checks |
| --- | --- |
| Task | `swe_run_tests` selects changed and matching tests by default. Supply focused pytest arguments for indirect effects. A repository's explicit `validation.command` remains its default. |
| Feature PR | Compare the proposed merge with its target. Run affected tests, integration journeys for changed components and the two-Feature delivery scenario. Dispatch and review changes include their cross-module consumers. Controller changes also run the [Epic closure journeys](tests/lifecycle/README.md#automatic-epic-closure). |
| Epic PR or any PR into `main` | Run the complete pytest suite, including browser and diagram journeys. This includes a stacked PR retargeted to `main`. Epic PRs also verify the proposed board history. |
| Push to `main` | Check board parsing and completion rollup at the landed revision. Cascade verifies the merge and synchronizes the checkout separately. |

GitHub's [main ruleset](https://github.com/vincentc-b/CascadeCode/rules/30802914)
requires the GitHub Actions check named `Recovery contract` before merge.
The same name in `cascade.toml` tells Cascade which check to monitor.
Changing that file alone cannot enforce the merge rule on GitHub.

To reproduce the PR suite, use a full Git clone, Python 3.12, Node and Docker.
GitHub sets up Chromium and the pinned renderer for runs that need them.

```bash
python -m pip install -e '.[dev]' playwright
python -m playwright install --with-deps chromium
docker pull "$(python -c 'from cascade.workspace import STRUCTURIZR_IMAGE; print(STRUCTURIZR_IMAGE)')"
python -m tests.ci full
```

For a Feature, run `python -m tests.ci feature HEAD^1` on the proposed merge
or pass the branch's merge base instead of `HEAD^1` on a development branch.
Use `python -m tests.ci smoke` for the post-merge checks. The runner lists
skips and the 25 slowest cases. GitHub retains a redacted diagnostic tail
on failure. See [test isolation and historical fixtures](tests/lifecycle/README.md).

Run `python -m pytest -q tests/lifecycle/test_controller_journey.py` for
the isolated delivery, recovery and restart journeys. See [controller
transitions](tests/lifecycle/README.md#controller-transitions) to reproduce
a failing seed or expand the campaign.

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

With automation enabled, Cascade monitors open Feature PRs and wakes the owning
team on a confirmed mandatory check failure or merge conflict. When GitHub
reports a conflict and the live branches merge cleanly, Cascade validates
the merge and updates the existing PR source. If Git confirms conflicts with
one merge base, the Feature Lead resolves the files Git identifies and runs
focused checks. The Lead can update documentation and C4 throughout the merge
and declare additional implementation files with a reason if validation reveals
another issue. Cascade checks the merge parents, honors explicit implementation
limits and rejects undeclared code edits before pushing to the same PR.
Follow the Lead’s progress in the Feature room under Current recovery progress. If repair cannot start,
the Feature Lead gets one notice per conflicting pair of commits,
even after Task completion. The Lead checks the live branches and investigates
any disagreement between GitHub and a local merge. Set `mandatory_review_checks` in
`[automation]` to the list of check names the project requires. GitHub polling
scales with review count to conserve API quota. See the [Watchdog design](cascade/watchdog/DESIGN.md).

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
3. **Approve the Epic plan or individual Features.** Review requirements,
   dependencies, architecture and open questions. Ask the Epic team for changes
   in comments. **Approve plan** authorizes the included Features together.
   Individual approval leaves the other Features queued for a decision.
   Once an ordinary Feature starts, its team can revise the plan and run
   child Tasks under that approval. Review changes against the approved Epic
   plan in the Feature PR. No additional approval click is needed.
4. **Follow implementation.** With automation enabled, each eligible Feature
   team plans its Tasks. The [shared planning guide](skills/roles/feature_planning/SKILL.md)
   suggests how to describe outcomes and verification. Free-form Markdown
   works too. The team can clarify a Task between coding turns without
   replacing it. A Task agent implements and tests a change. The Feature
   Architect reviews the tested commit and accepts it or requests specific changes.
   Failed attempts go back to the team too. Set `task_review_rounds` under
   `[automation]` in `cascade.toml` to allow that many ordinary revisions
   (default two). At that limit the Architect can grant a validated Task
   one focused correction when the work is converging. An ordinary rejection
   at the limit creates one replacement. Zero skips all revisions. Pending
   dependents follow the replacement. If it still falls short, the team can
   replan that same Task with a different approach.
   The board groups queued and active reviews under **Feature review**.
   During implementation, expand **Attempt timing** to check how many
   sessions and supervised checks ran, including earlier failures.
   Compatible Codex sessions also show
   tool results and the age of the last result. A heartbeat only confirms
   that the worker is still checking in.
5. **Review delivery.** Once all Tasks land, the Feature Lead checks the
   combined result against the Feature criteria and Epic intent. The Lead can
   open a focused fix. Otherwise Cascade prepares the PR automatically.
   The Feature PR includes one deliverable commit per
   accepted Task and any necessary changes to its plan or requirements.
   With stacking enabled (the default), a dependent Feature can start while
   prerequisite PRs are open. If one branch contains all the work, the new PR
   targets that predecessor until it merges. For parallel PRs, Cascade combines
   their published commits with the Epic in a temporary checkout. The dependent
   PR targets the Epic and lists the inputs because its diff includes their
   changes until they land. Unpublished predecessor notes stay private.
   A conflict keeps the Feature queued and identifies the affected files.
   Turning stacking off restores the wait for prerequisite merges.
   Cascade checks for conflicts, review feedback and CI failures and sends them
   to the Feature team. Review the Epic's final PR into trunk.

Open the printed loopback URL directly or forward its port over SSH and open the forwarded address. Anyone with access to this listener can act as the local operator. Keep the port private. Review the displayed scope before approving setup. Loading the board grants no approval.

The highlighted bubble on each Epic and Feature shows its current stage.
An idle team can still be monitoring a PR. Expand **Details** for the full
path, blockers and evidence. **View plan** opens after Epic sign-off or
Feature Task planning. Use **Review scope** for an individual Feature before
approval. Review links appear when the team publishes its work for review.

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

Open the ordinary local War Room page directly or through an SSH local port
forward. In **Review dependencies**, inspect the manifest revision and each
exact installation binding, including cleanup. Select only the installations
you authorize and click **Approve selected installations** once. Check current
approvals and outstanding verification results before retrying. If the scope
changes, review the refreshed bindings and select again.

After a lifecycle action, the board requests the current state immediately.
An open, visible tab also receives events when the local worker records a
Task change, updates a Feature review or starts or finishes a team turn.
A change may take a board read to appear. While an Epic closes, watch its
elapsed time and final result. Repeated clicks join the same running close.

- **Validating** means repository checks are running. **Awaiting merge**
  means the worker has handed off delivery.
- **Awaiting Feature review** means the request is pending. **Under review**
  means the Feature Architect has started that review. **Reviewing integration**
  identifies the Feature Lead checking the combined changes. The clock shows elapsed
  review time. When Codex reports a recognized test command, **Running tests**
  shows elapsed test time instead. The review clock resumes after the last
  suite finishes. A decision moves the Task to integration or back to work.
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

### Replacing an unavailable model

If approval reports an unavailable model, check the work ID, role and model
in the error. A Feature can have working Lead and Architect models while its
SWE or an unfinished Task still uses a retired model.

Open **Change provider** on the backlog Feature or the blocked active item.
You can keep the provider and replace just the affected role's model.

For a queued Feature under an active Epic, **Use Epic settings** fills in
the Epic's saved provider, Feature Lead, Feature Architect, SWE, reasoning
and Flex choices when available. Review the values and select **Change
provider** to save, or **Cancel** to discard them. You can do this before
the first dispatch attempt. If another edit or dispatch intervenes, refresh
and reopen the card. If a Task is running, retry between turns.

| Where you make the change | What it affects |
|---|---|
| Epic | The Epic and defaults for future Features. Existing Features keep their selections. |
| Feature | Changing the SWE model, provider, reasoning or Flex updates all unfinished Tasks, **including Task overrides**. Changing only the Lead or Architect leaves Tasks alone. |
| Task | Only that Task, until a later Feature SWE change replaces its override. |

Completed and cancelled Tasks keep their history. Before the Feature starts,
a model change can require approval of the updated selection. Choose
**Check approval readiness** if shown, then **Approve feature** or **Retry
approval**. An active team keeps its original approval. The last failed attempt can
remain visible until the next launch checks the new settings.
See [how Cascade applies the change](cascade/DESIGN.md#provider-selection-recovery).

### Stacking Feature PRs

With stacking enabled, independent Feature teams can work at the same time.
Declared dependencies determine when work starts. When a Feature is ready for
review, Cascade integrates the most recently published Feature at the tip of
the Epic's stack and opens the new PR against that branch. Publication order
can differ from Feature numbering. Only published commits enter the stack.

If integration conflicts, the Feature Lead resolves the merge and runs focused
checks before Cascade opens the PR. Review and merge from the bottom of the
stack, starting with the PR against the Epic. Cascade tracks the forge's base
changes as earlier PRs merge. Disable stacking for serial execution and merge
gates.

### After merging a review

After a Feature merges, Cascade checks that the accepted change reached its
Epic, records completion and retires the Feature team. A stacked Feature can
still be waiting for its predecessor to reach the Epic.

When the Features are delivered, the Epic shows **Preparing PR**. Open the
implementation review as soon as the link appears. The Epic card shows CI
progress while you review. The Epic team handles failing integration checks
and can plan a follow-up Feature if needed. Merging a Feature into an Epic
with an open PR updates that PR and runs its checks. GitHub allows review
throughout and requires the full check before merging to `main`.

With automation enabled, merging the Epic PR is the last operator step.
Cascade watches the remote branches on each automation tick (15 seconds by
default). Once it verifies the merge and completed plan on the remote target,
the Epic moves to **Done**. Closing a PR without merging leaves the Epic open.
The board reports post-merge checks and local sync separately. Cascade tries
a safe fast-forward after recording delivery. It preserves local work if
the checkout is dirty or has diverged.

With automation enabled, **Pull main** refreshes a read-only remote backlog
snapshot and leaves the operator's branch alone. With automation disabled, it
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

### Merge and recheck a review

On a Feature or Epic card, compare the source revision and destination branch
and commit with the registered review. A stacked Feature may target another
Feature. On GitHub and GitLab, open the review and verify the destination
again before merging there. Cascade cannot guarantee that the destination
stays fixed throughout submission on either host.

Choose **Recheck now** on the same card after merging. This requests a fresh
observation. If permissions are missing, sign in as an operator. If the head
or target changed, inspect the refreshed card and host review. For a queued
or unknown result, inspect the host and recheck before considering another
submission. Reloading the board reads stored results without submitting again.

**Host merge confirmed** records the host outcome. Follow the Cascade step,
owner and next prerequisite for outstanding acceptance, integration into an
upstream branch, checks or cleanup. A successful simulated **Merge** exercises
the orchestration only. Both stock hosts require the host review.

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
to define the flow, states and experience acceptance from repository guidance.
Reading the guide requires no Impeccable download. Feature teams
assign the adapter through Task skills metadata to scoped UI implementation
and independent verification Tasks. Non-UI Tasks use the existing role
defaults. Installing repository guidance does not acquire Impeccable;
approved and verified local dependencies are required before tool use.

The product-side [PRODUCT.md](PRODUCT.md) and [War Room visual specification](cascade/war_room/UI-DESIGN.md)
carry product and visual guidance. Follow the [Workspace context contract](cascade/workspace/DESIGN.md#visual-context-ownership)
to use them with a tool that expects conventional filenames.

For work requiring upstream guidance or native checks, use the files in the
current dependency manifest. New Linux x86-64 declarations can use the
`ui_toolchain` paths under the product trunk's
`.cascade/tools/impeccable/4.13.16-0.1.51-linux-x86_64/`. Each Epic verifies
the pinned files independently. Missing files require explicit setup approval.
Keep shared files through Epic cleanup and preserve existing Epic-local bindings.
The following local Python usage assumes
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
Room pilot, set `AUDIT_OUTPUT` to an unused absolute evidence filename.
Use `--project-tools` for the shared files. For an existing Epic-local manifest,
replace that flag with `--archive "$AUDIT_DEPS/impeccable-source.tar.gz" --engine "$AUDIT_DEPS/impeccable"`
using its approved absolute directory. Both modes check the pins before use.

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
  --project-tools --output "$AUDIT_OUTPUT"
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
- If no model turn starts, check the War Room blocker and provider authentication.
  For a retired model, follow [Replacing an unavailable model](#replacing-an-unavailable-model).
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
