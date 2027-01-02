"""Drive a disposable controller from the Git host, clock and local War Room."""
from __future__ import annotations

import json
import subprocess
from types import SimpleNamespace

from cascade import automation, review, review_health, tracking
from cascade.task.action_recovery import recovery_actions
from cascade.watchdog.events import prune_completed_work_queues, read_events
from cascade.workspace.integration_worktree import integration_worktree_path
from tests.lifecycle.scenario import start_lifecycle_war_room
from tests.test_tracking_find import _github_evidence_runner
from tests.war_room.test_open_reviews_api import _post_json


def git(root, *args):
    return subprocess.check_output(["git", *args], cwd=root, text=True).strip()


class Controller:
    """The host owns the bare repository. Each merge happens in a separate clone."""

    def __init__(self, scenario, patch):
        self.scenario = scenario
        self.root, self.epic = scenario.root, scenario.ids.epic
        self.source = f"epic/{self.epic}"
        self.checkout = integration_worktree_path("epic", self.epic, trunk=self.root)
        self.remote = self.root.parent / "host.git"
        self.peer = self.root.parent / "peer"
        self.patch = patch
        self.now = 1000
        self.reviews = {}
        self.merged = {}
        self.conflict = False
        self.run = 1
        self.conclusion = None
        self.trace = []
        patch.setenv("GIT_ALLOW_PROTOCOL", "file")
        patch.setenv("PYTEST_DISABLE_PLUGIN_AUTOLOAD", "1")
        git(self.root, "init", "--bare", "-b", "main", str(self.remote))
        git(self.root, "remote", "add", "origin", str(self.remote))
        git(self.root, "push", "origin", "main")
        git(self.root, "clone", str(self.remote), str(self.peer))
        git(self.peer, "config", "user.name", "Scripted host")
        git(self.peer, "config", "user.email", "host@example.test")
        patch.setattr(automation, "time", SimpleNamespace(monotonic=lambda: self.now))
        for module in (review, review_health, tracking):
            patch.setattr(module, "detect_forge", lambda *a, **kw: "github")
        patch.setattr(review, "forge_ready", lambda *a, **kw: True)
        patch.setattr(review, "find_merge_request", lambda *a, source_branch, **kw: self.reviews.get(source_branch))
        patch.setattr(review, "create_merge_request", self.create)
        for module in (review, review_health):
            patch.setattr(module, "merge_request_snapshot", self.snapshot)

    def create(self, *args, source_branch, target_branch, **kwargs):
        assert source_branch not in self.reviews
        number = str(len(self.reviews) + 1)
        mr = tracking.MergeRequest(f"https://github.com/example/project/pull/{number}",
                                   number, "github", source_branch, target_branch, False)
        self.reviews[source_branch] = mr
        return mr

    def head(self, branch):
        return git(self.remote, "rev-parse", "refs/heads/" + branch)

    def snapshot(self, root, observed, **kwargs):
        mr = self.reviews[observed.source_branch]
        assert mr.url == observed.url
        if mr.url in self.merged:
            return self.merged[mr.url].copy()
        source, target = self.head(mr.source_branch), self.head(mr.target_branch)
        checks = [{"id": self.run, "head_sha": source, "name": "Recovery contract",
                   "status": "completed" if self.conclusion else "in_progress",
                   "conclusion": self.conclusion, "pull_requests": [{
                       "url": f"https://api.github.com/repos/example/project/pulls/{mr.number}",
                       "number": int(mr.number), "head": {"ref": mr.source_branch, "sha": source},
                       "base": {"ref": mr.target_branch, "sha": target}}]}]
        if kwargs.get("duplicate"):
            checks.append(dict(checks[0], id=999, app={"id": 99}, status="completed", conclusion="success"))
        transport = _github_evidence_runner(mr, policy={"contexts": []}, checks=checks,
                                            source_sha=source, target_sha=target)

        def runner(args, cwd):
            result = transport(args, cwd)
            if self.conflict and args[:3] == ["gh", "pr", "view"]:
                payload = json.loads(result.stdout)
                payload.update(mergeable="CONFLICTING", mergeStateStatus="DIRTY")
                result.stdout = json.dumps(payload)
            return result

        return tracking.merge_request_snapshot(root, mr, runner=runner)

    def advance_target(self, path="peer.txt"):
        self.trace.append(("advance", path))
        git(self.peer, "switch", "main")
        (self.peer / path).write_text(f"peer {len(self.trace)}\n")
        git(self.peer, "add", path)
        git(self.peer, "commit", "-m", "Concurrent Epic")
        git(self.peer, "push", "origin", "main")
        return self.head("main")

    def advance_source(self):
        """A separate source writer commits through the host clone."""
        self.trace.append("external source write")
        git(self.peer, "fetch", "origin")
        git(self.peer, "switch", "-C", self.source, "origin/" + self.source)
        (self.peer / "reviewer.txt").write_text("independent change")
        git(self.peer, "add", "reviewer.txt")
        git(self.peer, "commit", "-m", "Respond to review")
        git(self.peer, "push", "origin", self.source)
        return self.head(self.source)

    def merge_review(self, branch):
        mr = self.reviews[branch]
        source, target = self.head(branch), mr.target_branch
        git(self.peer, "fetch", "origin")
        git(self.peer, "switch", "-C", target, "origin/" + target)
        git(self.peer, "merge", "-s", "recursive", "-Xno-renames", "--no-ff", "-m", "Host acceptance", source)
        git(self.peer, "push", "origin", target)
        merge = self.head(target)
        self.merged[mr.url] = dict(
            url=mr.url, state="merged", source_branch=branch, target_branch=target,
            source_revision=source, target_revision=merge, merge_sha=merge,
            accepted_merge_identity=dict(available=True, review_url=mr.url, source_branch=branch,
                target_branch=target, source_revision=source, observed_target_head=merge, merge_sha=merge),
        )
        return merge

    def check(self, conclusion):
        self.trace.append(("check", conclusion))
        self.run += 1
        self.conclusion = conclusion

    def poll(self):
        self.trace.append("poll")
        self.now += 3600
        automation.poll_reviews(self.root)
        assert len(self.owners()) <= 1, self.trace

    def recheck(self):
        self.trace.append("recheck")
        record = review.review_record_for_feature(self.epic, root=self.root)
        server = start_lifecycle_war_room(self.scenario)
        try:
            url = next(server).base_url + "/api/open-reviews/recheck"
            status, result = _post_json(url, {"work_id": self.epic,
                                             "recheck_token": review.review_recheck_token(record)})
            assert status == 200, result
            return result
        finally:
            server.close()

    def owners(self):
        return [a for a in recovery_actions(root=self.root)
                if a.get("action_kind") == "review_rebase" and a["recovery_state"] != "completed"
                and a["recovery"]["owning_team"]["work_id"] == self.epic]

    def requests(self):
        return [e.payload for e in read_events(self.epic, 0, root=self.root)[0]
                if e.type == "BranchActionRecoveryRequested"]

    def restart(self):
        self.trace.append("restart")
        automation.reset_automation_memory()

    def prune(self):
        return prune_completed_work_queues(root=self.root)

    def until(self, predicate, limit=4):
        for _ in range(limit):
            if predicate():
                return
            self.poll()
        assert predicate(), self.trace

    def interrupt_publication(self, action_id):
        """Exit the actual claimant after Git succeeds and before local acknowledgement."""
        import multiprocessing
        import os
        from cascade.epic.review_recovery import publish_review_resolution

        def publish():
            push = tracking.publish_leased_review_source

            def interrupted(*args, **kwargs):
                assert not push(*args, **kwargs)
                os._exit(71)

            tracking.publish_leased_review_source = interrupted
            raise AssertionError(publish_review_resolution(action_id, epic_id=self.epic, root=self.root))

        self.trace.append("interrupt push")
        child = multiprocessing.get_context("fork").Process(target=publish)
        child.start()
        child.join(90)
        if child.is_alive():
            child.kill()
            child.join()
        assert child.exitcode == 71, self.trace
        self.restart()
