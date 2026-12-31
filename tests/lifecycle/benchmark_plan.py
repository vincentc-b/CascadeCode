"""Run in a fresh interpreter per product, tier and dataset. See README."""
import json
import os
import shutil
import subprocess
import threading
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from functools import wraps
from pathlib import Path
from time import perf_counter
from urllib.request import urlopen

from playwright.sync_api import TimeoutError, expect, sync_playwright

from cascade.board.store import read_doc, write_doc
from cascade.war_room import plan_comparison
from cascade.war_room.server import serve
from cascade.workspace import c4_render
from cascade.workspace.c4_render import C4ArtifactRenderer
from cascade.workspace.c4_scheduler import C4RenderScheduler
from tests.war_room.test_plan_comparison import (
    IntegrationWorktree, add_doc, commit, git, make_repo, save_registry,
)


def test_measure_plan(tmp_path, monkeypatch):
    revision = git(Path.cwd(), "rev-parse", "HEAD")
    tier = os.environ["PLAN_TIER"]
    work = "epic_999" if tier == "epic" else "feat_999"
    count = int(os.environ["PLAN_DESIGNS"])
    root = make_repo(tmp_path)
    for folder in ("cascade", "architecture", "tests"):
        shutil.copytree(Path(os.environ["PLAN_SOURCE"]) / folder, root / folder, dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    shutil.copy(Path(os.environ["PLAN_SOURCE"]) / "DESIGN.md", root)
    add_doc(root, id="epic_999", title="Lifecycle scope", tier="epic", status="active")
    add_doc(root, id="feat_999", title="Lifecycle scope", tier="feature", parent="epic_999", status="active")
    paths = [root / "samples" / str(i) / "DESIGN.md" for i in range(count)]
    for path in paths:
        path.parent.mkdir(parents=True)
        path.write_text("# Original\n" + "Reviewable requirement.\n" * 80)
    base = commit(root, "base")
    checkout = root / ".cascade/worktrees" / (tier + "_" + work)
    git(root, "worktree", "add", "-b", tier + "/" + work, str(checkout))
    save_registry(root, [IntegrationWorktree(tier, work, tier + "/" + work, checkout, base)])
    for path in paths:
        proposal = checkout / path.relative_to(root)
        proposal.write_text(proposal.read_text().replace("Original", "Proposed"))
    doc = read_doc(work, root=checkout)
    doc.body += "\n## Proposed scope\n"
    write_doc(doc, root=checkout)
    tip = commit(checkout, "proposal")
    counts = Counter(git=0, blobs=0, diffs=0, submits=0, admissions=0, docker=0)
    print(revision, work, count, base, tip, len(git(root, "ls-files").splitlines()), flush=True)

    launch = subprocess.Popen.__init__

    @wraps(launch)
    def observe(process, argv, *args, **kwargs):
        exe = argv[0] if isinstance(argv, (list, tuple)) else argv
        if Path(exe).name == "git":
            counts["git"] += 1
            if "cat-file" in argv and "blob" in argv and len(argv[-1]) == 40:
                counts["blobs"] += 1
            if "show" in argv and argv[-1].endswith("DESIGN.md"):
                counts["blobs"] += 1
            if "diff" in argv and "--no-index" in argv:
                counts["diffs"] += 1
        if Path(exe).name == "docker":
            counts["docker"] += 1

        return launch(process, argv, *args, **kwargs)

    monkeypatch.setattr(subprocess.Popen, "__init__", observe)

    origin = perf_counter()
    run_process = c4_render._run_process

    @wraps(run_process)
    def timed_process(command, deadline, cancelled):
        started = perf_counter()
        result = run_process(command, deadline, cancelled)
        print("renderer", command[:2], "start_ms", round((started - origin) * 1000),
              "execution_ms", round((perf_counter() - started) * 1000),
              "exit", result.returncode, flush=True)
        return result

    monkeypatch.setattr(c4_render, "_run_process", timed_process)

    def instrument(owner, name, key):
        original = getattr(owner, name)

        @wraps(original)
        def measured(*args, **kwargs):
            counts[key] += 1
            return original(*args, **kwargs)

        monkeypatch.setattr(owner, name, measured)

    instrument(C4ArtifactRenderer, "submit", "submits")
    ledgers = set()
    admit = C4RenderScheduler.admit

    @wraps(admit)
    def track_operation(scheduler, *args, **kwargs):
        counts["admissions"] += 1
        ledgers.add(scheduler.ledger_path)
        return admit(scheduler, *args, **kwargs)

    monkeypatch.setattr(C4RenderScheduler, "admit", track_operation)
    progressive = hasattr(plan_comparison, "design_inventory")
    if not progressive:
        instrument(plan_comparison, "compare_document", "diffs")

    with serve(root=root, port=0) as server, sync_playwright() as pw:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        url = f"http://127.0.0.1:{server.server_port}"
        browser = pw.chromium.launch()
        seed = browser.new_page()
        posted = seed.request.post(url + "/api/comment", data={
            "doc_id": work, "section": "general", "body": "Verify proposed scope",
            "doc_sha": read_doc(work, root=checkout).sha, "blocking": False,
        })
        assert posted.ok, posted.text()
        seed.close()
        workers = ThreadPoolExecutor(max_workers=1)
        responses = []
        def retain(response):
            if "/api/" in response.url:
                responses.append(response)

        def read_board():
            with urlopen(url + "/api/board", timeout=120) as response:
                return response.read()

        def record(stage):
            elapsed = round(1000 * (perf_counter() - start))
            sizes = []
            for response in list(responses):
                if "comments/" in response.url and stage not in ("cold", "warm"):
                    continue
                sizes.append([response.url.split("?")[0].split("/api/")[1], response.status,
                              response.request.sizes()["responseBodySize"], len(response.body())])
            print(stage, elapsed, dict(counts), sizes, flush=True)
            if stage.startswith("diagram"):
                for path in ledgers:
                    operations = json.loads(path.read_bytes())["operations"]
                    print("ledger", stage, [(key, row["status"], row["attempts"])
                                            for key, row in operations.items()], flush=True)
            responses.clear()
            return counts.copy()

        try:
            for trial in ("cold", "warm"):
                page = browser.new_page()
                page.set_default_timeout(120000)
                page.on("response", retain)
                responses.clear()
                for key in counts:
                    counts[key] = 0
                start = perf_counter()
                board = workers.submit(read_board)
                probe = """
                  window.paintTimes = {};
                  function measure() {
                    const plan = document.querySelector("#plan-body");
                    const anchor = document.querySelector("#plan-comments");
                    if (plan?.innerText.includes("Proposed scope") && plan.getClientRects().length)
                      window.paintTimes.plan ??= performance.now();
                    const thread = anchor?.querySelector(".plan-comment-body-text");
                    if (thread?.innerText.trim() === "Verify proposed scope" &&
                        thread.checkVisibility({visibilityProperty: true, opacityProperty: true})) {
                      window.paintTimes.region ??= performance.now();
                      const rect = thread.getBoundingClientRect();
                      if (rect.top >= 0 && rect.bottom <= innerHeight &&
                          rect.left >= 0 && rect.right <= innerWidth)
                        window.paintTimes.comments ??= performance.now();
                    }
                    if (!window.paintTimes.plan || !window.paintTimes.comments)
                      requestAnimationFrame(measure);
                  }
                  requestAnimationFrame(measure);
                """
                page.add_init_script(probe)
                with page.expect_response("**/api/comments/*") as comments:
                    page.goto(url + "/plan/" + work + "#plan-comments", wait_until="domcontentloaded")
                assert comments.value.ok
                target = "comments" if progressive else "region"
                try:
                    page.wait_for_function("key => window.paintTimes.plan && window.paintTimes[key]", arg=target)
                except TimeoutError:
                    print("missing observation", page.evaluate("window.paintTimes"), flush=True)
                    raise
                times = page.evaluate("window.paintTimes")
                times.setdefault("comments", "off-screen at rendered thread frame")
                print("navigation ms", times, flush=True)
                assert board.result()
                page.wait_for_load_state("load")
                if progressive:
                    assert not any("/design-" in r.url or r.url.endswith("/plan-preview")
                                   for r in responses)
                initial = record(trial)
                if progressive:
                    assert not any(initial[k] for k in ("blobs", "diffs", "submits"))
                start = perf_counter()
                page.locator('[data-review-tab="design"]').click()
                entry = page.locator('[data-design-path="samples/0/DESIGN.md"]')
                entry.wait_for(timeout=120000)
                inventory = record("inventory")
                assert inventory["blobs"] == initial["blobs"] and inventory["diffs"] == initial["diffs"]
                start = perf_counter()
                entry.click()
                expect(page.locator(".review-design-panel .review-diff-added code")).to_have_text("+# Proposed", timeout=30000)
                selection = record("selection")
                if progressive:
                    assert selection["blobs"] - inventory["blobs"] == (2 if trial == "cold" else 0)
                    assert selection["diffs"] - inventory["diffs"] == (1 if trial == "cold" else 0)
                if not os.getenv("PLAN_C4"):
                    page.close()
                    continue
                if not progressive:
                    start = perf_counter()
                    page.locator('[data-review-tab="c4"]').click()
                    page.locator(".paired-c4-view-select").wait_for(timeout=300000)
                    page.locator(".paired-c4-side svg, .paired-c4-side .paired-c4-empty").first.wait_for(timeout=300000)
                    record("legacy diagram")
                    page.close()
                    continue
                start = perf_counter()
                page.locator('[data-review-tab="c4"]').click()
                page.locator(".paired-c4-view-select").wait_for(timeout=300000)
                record("diagram inventory")
                start = perf_counter()
                page.locator(".paired-c4-side svg, .paired-c4-side .paired-c4-empty").first.wait_for(timeout=300000)
                picker = page.locator(".paired-c4-view-select")
                first = picker.input_value().split("\0")[0]
                print(trial, "default", first, flush=True)
                final = record("diagram")
                if trial == "warm":
                    with page.expect_response(lambda response: response.url.endswith("/plan-preview")
                                              and response.request.post_data_json["resource"] == "view") as detail:
                        picker.press("ArrowDown")
                    second = picker.input_value().split("\0")[0]
                    assert second != first
                    payload = detail.value.json()
                    assert payload["view_key"] == second
                    expect(page.locator(".paired-c4-revision").first).to_have_text(second)
                    page.locator(".paired-c4-side svg").first.wait_for()
                    after = record("diagram distinct")
                    print(first, second, payload["snapshot_ids"], after - final, flush=True)
                    for key in ("admissions", "docker", "submits"):
                        assert after[key] == final[key]
                assert final["submits"] <= (2 if trial == "cold" else 0)
                assert final["diffs"] == selection["diffs"]
                assert final["blobs"] == selection["blobs"]
                page.close()

            # Negative control outside the timed visits. Transfer completes,
            # but the application cannot consume the successful response yet.
            control = browser.new_page()
            control.add_init_script(probe + """
              const original = window.fetch;
              window.fetch = async (...args) => {
                const response = await original(...args);
                if (String(args[0]).includes("/api/comments/") && !window.threadReleased) {
                  await response.clone().text();
                  await new Promise(resolve => (window.releases ??= []).push(resolve));
                }
                return response;
              };
            """)
            control.goto(url + "/plan/" + work + "#plan-comments")
            control.wait_for_function("window.releases?.length && window.paintTimes.plan")
            assert control.evaluate("""async () => {
              await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
              return !paintTimes.comments && !paintTimes.region;
            }""")
            control.evaluate("window.threadReleased = true; window.releases.forEach(release => release())")
            control.wait_for_function("window.paintTimes.region")
            print("transfer control", control.evaluate("window.paintTimes"), flush=True)
            control.close()
        finally:
            workers.shutdown()
            browser.close()
            server.shutdown()
            thread.join()
