"""Replay the existing browser acceptance function against the exact Git revision.

Only repository setup and representative node selection are adapted. All UI,
renderer, pinned-source, deep-link, and reuse assertions remain those of the
existing browser test. Run from the repository root with PYTHONPATH=$PWD.
"""

import inspect
import pathlib
import subprocess
import sys
import tempfile
import tests.war_room.test_architecture_browsing_browser_journey as journey
from cascade.workspace import validate_c4_workspace
from cascade.board.context import set_project_context
source = pathlib.Path.cwd()
revision = sys.argv[1] if len(sys.argv) > 1 else "b0cd009097018226a16053eb47dfc004e645ddcc"
with tempfile.TemporaryDirectory(prefix='task065003-architecture-') as temp:
    clone = pathlib.Path(temp) / 'repo'
    subprocess.run(['git','clone','--quiet','--shared','--no-checkout',str(source),str(clone)],check=True)
    subprocess.run(['git','-C',str(clone),'checkout','--quiet','--detach',revision],check=True)
    # Set local clone branch for the normal registered checkout discovery.
    subprocess.run(['git','-C',str(clone),'switch','-qc','main'],check=True)
    contract = validate_c4_workspace(clone / 'architecture' / journey.VERSIONED_MODEL.name)
    print(revision, len(contract.elements), len(contract.relationships), len(contract.views), flush=True)
    body = inspect.getsource(journey.test_mandatory_review_code_navigation_uses_actual_model_and_sources)
    body = body[body.index('def test_'):]
    start = body.index('    root = make_repo')
    end = body.index('    server, thread, base = _start(root)')
    body = body[:start] + '    root = tmp_path\n    revision = _git(root, "rev-parse", "HEAD")\n' + body[end:]
    start = body.index('        elif family == "repair-history":')
    end = body.index('        elif family == "repair-continuation":')
    body = body[:start] + '''        elif family == "repair-history":
            nodes = (
                ("task-team", "task", "task.completed-repair-delivery", "completed_repair_delivery"),
                ("feature-team", "feature", "feature.reconcile-delivery", "reconcile_feature_repair_delivery"),
                ("feature-team", "feature", "feature.delivered-history", "_prepare_delivered_repair"),
                ("boss", "boss", "boss.poll-feature-reviews", "poll_feature_reviews"),
                ("teams", "teams", "teams.required-source-paths", "_retains_required_source_paths"),
                ("teams", "teams", "teams.candidate-materialize", "materialize_exact_merge_candidate"),
                ("watchdog", "watchdog", "watchdog.open-source-observation", "_open_source_observation"),
            )
            war_room_nodes = ()
''' + body[end:]
    namespace = dict(vars(journey))
    exec(body, namespace)
    browser = journey.real_browser.__wrapped__()
    try:
        namespace['test_mandatory_review_code_navigation_uses_actual_model_and_sources'](clone, next(browser), 'repair-history')
    finally:
        browser.close()
        set_project_context(None)
