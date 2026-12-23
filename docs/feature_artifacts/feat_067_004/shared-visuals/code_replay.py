"""Exercise the actual authored War Room Code views with the bounded pinned renderer."""
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile
import time

from playwright.sync_api import sync_playwright
from cascade.workspace import ProjectContext, resolve_design_ownership, C4RenderSettings, STRUCTURIZR_IMAGE
from tests.war_room.test_architecture_browsing_browser_journey import (
    VERSIONED_MODEL, ROOT, make_repo, _commit, _start, _stop, _wait_for_snapshot,
)

output = Path(sys.argv[1])
output.mkdir(parents=True)
files = ("workspace.dsl", "workspace.contract.json", "model.dsl", "views.dsl")
hashes = {name: hashlib.sha256((VERSIONED_MODEL / name).read_bytes()).hexdigest() for name in files}
evidence = {"model_sha256": hashes, "nodes": [], "screenshots": {}}

with tempfile.TemporaryDirectory(prefix="shared-c4-") as directory:
    root = make_repo(Path(directory))
    project = ProjectContext.colocated(root)
    resolve_design_ownership(project, ".")
    project.editable_architecture_root.mkdir(parents=True, exist_ok=True)
    for name in files:
        shutil.copy2(VERSIONED_MODEL / name, project.editable_architecture_root / name)
    shutil.copytree(ROOT / "cascade", root / "cascade", ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    revision = _commit(root, "source-linked War Room presentation fixture")
    evidence["fixture_revision"] = revision
    server, thread, base = _start(root)
    try:
        with sync_playwright() as runtime:
            browser = runtime.chromium.launch()
            page = browser.new_page(viewport={"width": 1440, "height": 900})
            start = time.monotonic()
            page.goto(base + "/?tab=architecture", wait_until="domcontentloaded")
            _wait_for_snapshot(page)
            evidence["cold_seconds"] = time.monotonic() - start
            warm = time.monotonic()
            view = page.locator("#architecture-view")
            context = next(i for i, label in enumerate(view.locator("option").all_text_contents()) if "cascade-context" in label)
            view.select_option(index=context)

            def target(semantic):
                return page.locator(f'[aria-label="element {semantic}"]')

            target("element.system.cascade").click()
            assert "cascade-containers" in view.input_value()
            target("element.container.war-room").click()
            assert "cascade-war-room-components" in view.input_value()
            for component, code_view, nodes in (
                ("dashboard", "dashboard", (("dashboard.dependency-reconcile", "reconcile"), ("dashboard.dependency-read", "readProjection"), ("dashboard.plan-dependency-mount", "initDependencyReviewChrome"))),
                ("architecture-browser", "architecture-browser", (("architecture-browser.snapshot-load", "loadSnapshot"), ("architecture-browser.document-open", "openDocumentResource"))),
                ("diagram-review", "diagram-review", (("code-review-pair", "initPairedC4Review"),)),
                ("war-room-http", "war-room-http", (("http.dependency-ping", "handle_ping_team"),)),
            ):
                target("element.component." + component).click()
                assert f"cascade-{code_view}-code" in view.input_value()
                for semantic, symbol in nodes:
                    node = target("element.code." + semantic)
                    node.click()
                    assert symbol in page.locator("#architecture-target-detail").inner_text()
                    if not evidence["nodes"]:
                        link = page.url
                        page.reload(wait_until="domcontentloaded")
                        _wait_for_snapshot(page, timeout=30_000)
                        assert page.url == link and node.get_attribute("aria-pressed") == "true"
                    page.locator("#architecture-target-detail button", has_text="Open pinned source").click()
                    preview = page.locator("#architecture-document-preview-body")
                    preview.filter(has_text=symbol).wait_for()
                    assert revision in page.locator("#architecture-provenance-list").inner_text()
                    file = output / f"{symbol}.png"
                    page.screenshot(path=file)
                    evidence["screenshots"][file.name] = hashlib.sha256(file.read_bytes()).hexdigest()
                    evidence["nodes"].append({"symbol": symbol, "semantic": semantic, "view": view.input_value()})
                    page.locator("#architecture-document-preview-close").click()
                page.locator("#architecture-back").click()
                assert "cascade-war-room-components" in view.input_value()
            evidence["warm_seconds"] = time.monotonic() - warm
            operations = json.loads((root / ".cascade/c4-render-operations.json").read_text())["operations"]
            operation, = operations.values()
            assert operation["attempts"] == 1 and operation["status"] == "ready"
            assert operation["settings"] == C4RenderSettings().cache_payload()
            evidence.update(attempts=operation["attempts"], settings=operation["settings"], image=STRUCTURIZR_IMAGE)
            browser.close()
    finally:
        _stop(server, thread)
(output / "browser.json").write_text(json.dumps(evidence, indent=2) + "\n")
