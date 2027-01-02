"""Existing forge reviews are reused when an epic close is retried."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

import cascade.tracking as tracking


def test_installed_github_cli_supports_snapshot_json_fields(tmp_path: Path) -> None:
    """Ask the real CLI to enumerate fields without contacting GitHub."""

    gh = shutil.which("gh")
    if gh is None:
        pytest.skip(
            "gh is not installed; external installation is not part of this test"
        )
    env = {
        **os.environ,
        "GH_CONFIG_DIR": str(tmp_path / "gh-config"),
        "GH_TOKEN": "local-contract-probe",
    }
    result = subprocess.run(
        [gh, "pr", "view", "--json"],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode != 0
    fields = set(result.stderr.split())
    assert {
        "state",
        "isDraft",
        "comments",
        "reviews",
        "url",
        "headRefName",
        "baseRefName",
        "commits",
        "body",
        "mergeCommit",
        "mergeable",
        "mergeStateStatus",
        "reviewDecision",
    } <= fields


def test_find_merge_request_reuses_matching_open_review(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(tracking, "detect_forge", lambda _root: "github")
    rows = [
        {
            "url": "https://github.example/pull/1",
            "number": 1,
            "baseRefName": "other",
            "isDraft": False,
            "state": "OPEN",
        },
        {
            "url": "https://github.example/pull/2",
            "number": 2,
            "baseRefName": "main",
            "isDraft": False,
            "state": "CLOSED",
        },
        {
            "url": "https://github.example/pull/merged",
            "number": 8,
            "baseRefName": "main",
            "isDraft": False,
            "state": "MERGED",
        },
        {
            "url": "https://github.example/pull/3",
            "number": 3,
            "baseRefName": "main",
            "isDraft": True,
            "state": "OPEN",
        },
    ]

    def runner(args: list[str], root: Path) -> subprocess.CompletedProcess[str]:
        assert root == tmp_path
        assert args[:6] == ["gh", "pr", "list", "--state", "all", "--head"]
        return subprocess.CompletedProcess(args, 0, json.dumps(rows), "")

    mr = tracking.find_merge_request(
        tmp_path, source_branch="epic/epic_001", target_branch="main", runner=runner
    )
    assert mr is not None
    assert mr.url == "https://github.example/pull/3"
    assert mr.number == "3"
    assert mr.draft is True


@pytest.mark.parametrize("bounded", [False, True, "unavailable", "changed"])
def test_github_snapshot_uses_supported_query_and_exact_source_revision(
    tmp_path: Path, bounded: bool | str,
) -> None:
    mr = tracking.MergeRequest(
        url="https://github.com/example/project/pull/7",
        number="7",
        forge="github",
        source_branch="epic/epic_001",
        target_branch="main",
        draft=False,
    )
    sha = "a" * 40
    source_sha = "b" * 40
    previous_sha = "c" * 40

    def runner(args: list[str], root: Path) -> subprocess.CompletedProcess[str]:
        assert root == tmp_path
        if args[:3] == ["gh", "pr", "view"]:
            assert args == [
                "gh",
                "pr",
                "view",
                mr.url,
                "--json",
                (
                    "state,isDraft,comments,reviews,url,headRefName,baseRefName,commits,body,"
                    "mergeCommit,mergeable,mergeStateStatus"
                    ",reviewDecision"
                ),
            ]
            return subprocess.CompletedProcess(
                args,
                0,
                json.dumps(
                    {
                        "state": "MERGED",
                        "isDraft": False,
                        "url": mr.url,
                        "headRefName": "epic/epic_001",
                        "baseRefName": "main",
                        "mergeCommit": {"oid": sha},
                        "commits": ([{"oid": previous_sha}] * 100 if bounded else [
                            {
                                "authoredDate": "2026-11-24T10:00:00Z",
                                "authors": [],
                                "committedDate": "2026-11-24T10:00:00Z",
                                "messageBody": "",
                                "messageHeadline": "First commit",
                                "oid": previous_sha,
                            },
                            {
                                "authoredDate": "2026-11-24T10:01:00Z",
                                "authors": [],
                                "committedDate": "2026-11-24T10:01:00Z",
                                "messageBody": "",
                                "messageHeadline": "PR head commit",
                                "oid": source_sha,
                            },
                        ]),
                        "body": "Review description",
                        "mergeable": "MERGEABLE",
                        "mergeStateStatus": "CLEAN",
                        "comments": [{"id": "comment-1", "body": "Looks good"}],
                        "reviews": [{"id": "review-1", "body": "Approved"}],
                    }
                ),
                "",
            )
        if args[-1] == "repos/example/project/pulls/7":
            assert bounded
            if bounded == "unavailable":
                return subprocess.CompletedProcess(args, 1, "", "unavailable")
            return subprocess.CompletedProcess(args, 0, json.dumps({
                "head": {"ref": mr.source_branch, "sha": source_sha},
                "base": {"ref": mr.target_branch},
                "merged": True, "merge_commit_sha": previous_sha if bounded == "changed" else sha,
            }), "")
        if args[-1] == "repos/example/project/branches/main":
            return subprocess.CompletedProcess(
                args, 0, json.dumps({"commit": {"sha": "d" * 40}}), ""
            )
        if args[-1].endswith("/protection/required_status_checks"):
            return subprocess.CompletedProcess(args, 1, "", "Branch is not protected")
        if args[-1].endswith("/check-runs"):
            return subprocess.CompletedProcess(
                args, 0, json.dumps({"check_runs": []}), ""
            )
        if args[-1].endswith("/status"):
            return subprocess.CompletedProcess(
                args, 0, json.dumps({"statuses": []}), ""
            )
        return subprocess.CompletedProcess(args, 0, "[]", "")

    if bounded in {"unavailable", "changed"}:
        with pytest.raises(tracking.GitError, match="GitHub PR head unavailable"):
            tracking.merge_request_snapshot(tmp_path, mr, runner=runner)
        return
    snapshot = tracking.merge_request_snapshot(tmp_path, mr, runner=runner)
    assert snapshot["state"] == "merged"
    assert snapshot["merge_sha"] == sha
    assert snapshot["mergeability"] == "mergeable"
    assert snapshot["description"] == "Review description"
    assert snapshot["source_revision"] == source_sha
    assert snapshot["source_branch"] == "epic/epic_001"
    assert snapshot["target_revision"] == "d" * 40
    assert snapshot["accepted_merge_identity"] == {
        "available": True,
        "review_url": mr.url,
        "source_branch": mr.source_branch,
        "target_branch": mr.target_branch,
        "source_revision": source_sha,
        "merge_sha": sha,
        "observed_target_head": "d" * 40,
    }
    assert snapshot["required_check_policy"]["confirmed_empty"] is True
    assert snapshot["review_identity"]["url"] == mr.url
    assert [row["id"] for row in snapshot["comments"]] == ["comment-1", "review-1"]


@pytest.mark.parametrize(
    "commits",
    [None, [], {}, ["not-an-object"], [{}], [{"oid": ""}], [{"oid": 7}]],
)
def test_github_snapshot_refuses_missing_or_malformed_commits(
    tmp_path: Path,
    commits: object,
) -> None:
    mr = tracking.MergeRequest(
        url="https://github.com/example/project/pull/9",
        number="9",
        forge="github",
        source_branch="feat/feat_001",
        target_branch="epic/epic_001",
        draft=False,
    )

    def runner(args: list[str], root: Path) -> subprocess.CompletedProcess[str]:
        if args[:3] == ["gh", "pr", "view"]:
            return subprocess.CompletedProcess(
                args,
                0,
                json.dumps(
                    {
                        "state": "OPEN",
                        "isDraft": False,
                        "url": mr.url,
                        "headRefName": mr.source_branch,
                        "baseRefName": mr.target_branch,
                        "commits": commits,
                        "body": "",
                        "mergeCommit": None,
                        "mergeable": "MERGEABLE",
                        "mergeStateStatus": "CLEAN",
                        "comments": [],
                        "reviews": [],
                    }
                ),
                "",
            )
        return subprocess.CompletedProcess(args, 0, "[]", "")

    with pytest.raises(tracking.GitError, match="invalid GitHub commits JSON"):
        tracking.merge_request_snapshot(tmp_path, mr, runner=runner)


def test_review_snapshot_exposes_conflicting_mergeability(tmp_path: Path) -> None:
    mr = tracking.MergeRequest(
        url="https://github.com/example/project/pull/8",
        number="8",
        forge="github",
        source_branch="epic/epic_038",
        target_branch="main",
        draft=False,
    )

    def runner(args: list[str], root: Path) -> subprocess.CompletedProcess[str]:
        if args[:3] == ["gh", "pr", "view"]:
            return subprocess.CompletedProcess(
                args,
                0,
                json.dumps(
                    {
                        "state": "OPEN",
                        "url": mr.url,
                        "headRefName": "epic/epic_038",
                        "baseRefName": "main",
                        "mergeCommit": None,
                        "mergeable": "CONFLICTING",
                        "mergeStateStatus": "DIRTY",
                        "commits": [{"oid": "d" * 40}],
                        "comments": [],
                        "reviews": [],
                    }
                ),
                "",
            )
        if args[-1].endswith("/pulls/8"):
            payload = {"state": "open", "html_url": mr.url,
                       "head": {"sha": "d" * 40, "ref": mr.source_branch},
                       "base": {"sha": "b" * 40, "ref": mr.target_branch}}
        elif args[-1].endswith("/branches/main"):
            payload = {"commit": {"sha": "b" * 40}}
        else:
            payload = []
        return subprocess.CompletedProcess(args, 0, json.dumps(payload), "")

    snapshot = tracking.merge_request_snapshot(tmp_path, mr, runner=runner)
    assert snapshot["state"] == "open"
    assert snapshot["mergeability"] == "conflicting"


def test_merged_snapshot_marks_missing_actual_merge_sha_unavailable(
    tmp_path: Path,
) -> None:
    mr = tracking.MergeRequest(
        url="https://github.com/example/project/pull/18",
        number="18",
        forge="github",
        source_branch="feat/feat_001",
        target_branch="epic/epic_001",
        draft=False,
    )

    def runner(args: list[str], root: Path) -> subprocess.CompletedProcess[str]:
        if args[:3] == ["gh", "pr", "view"]:
            return subprocess.CompletedProcess(
                args,
                0,
                json.dumps(
                    {
                        "state": "MERGED",
                        "url": mr.url,
                        "headRefName": mr.source_branch,
                        "baseRefName": mr.target_branch,
                        "mergeCommit": None,
                        "commits": [{"oid": "a" * 40}],
                        "mergeable": "UNKNOWN",
                        "mergeStateStatus": "UNKNOWN",
                        "comments": [],
                        "reviews": [],
                    }
                ),
                "",
            )
        endpoint = args[-1]
        if endpoint.endswith(f"/branches/{mr.target_branch}"):
            return subprocess.CompletedProcess(
                args, 0, json.dumps({"commit": {"sha": "b" * 40}}), ""
            )
        return subprocess.CompletedProcess(args, 1, "", "unavailable")

    snapshot = tracking.merge_request_snapshot(tmp_path, mr, runner=runner)

    assert snapshot["accepted_merge_identity"] == {
        "available": False,
        "reason": "accepted_merge_sha_unavailable",
    }


def test_review_snapshot_distinguishes_missing_review(tmp_path: Path) -> None:
    mr = tracking.MergeRequest(
        url="https://github.com/example/project/pull/404",
        number="404",
        forge="github",
        source_branch="epic/epic_001",
        target_branch="main",
        draft=False,
    )

    def runner(args: list[str], root: Path) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(args, 1, "", "HTTP 404: Not Found")

    with pytest.raises(tracking.ReviewNotFound):
        tracking.merge_request_snapshot(tmp_path, mr, runner=runner)


def test_gitlab_snapshot_preserves_existing_fields_and_adds_evidence(
    tmp_path: Path,
) -> None:
    mr = tracking.MergeRequest(
        url="https://gitlab.example/group/project/-/merge_requests/4",
        number="4",
        forge="gitlab",
        source_branch="feat/feat_001",
        target_branch="epic/epic_001",
        draft=False,
    )
    source_sha = "e" * 40
    target_sha = "d" * 40

    def runner(args: list[str], root: Path) -> subprocess.CompletedProcess[str]:
        if args[:3] == ["glab", "mr", "view"]:
            return subprocess.CompletedProcess(
                args,
                0,
                json.dumps(
                    {
                        "state": "opened",
                        "web_url": mr.url,
                        "source_branch": mr.source_branch,
                        "target_branch": mr.target_branch,
                        "sha": source_sha,
                        "merge_commit_sha": "f" * 40,
                        "merge_status": "can_be_merged",
                        "detailed_merge_status": "mergeable",
                        "description": "GitLab review",
                        "notes": [{"id": 3}],
                    }
                ),
                "",
            )
        endpoint = args[-1]
        if "/repository/branches/" in endpoint:
            payload = {"commit": {"sha": target_sha}}
        elif endpoint == "projects/group%2Fproject":
            payload = {"only_allow_merge_if_pipeline_succeeds": False}
        elif endpoint.split("?")[0].endswith("/pipelines"):
            payload = []
        elif endpoint.endswith("/approval_state"):
            payload = {"rules": []}
        else:
            raise AssertionError(args)
        return subprocess.CompletedProcess(args, 0, json.dumps(payload), "")

    snapshot = tracking.merge_request_snapshot(tmp_path, mr, runner=runner)

    assert snapshot["state"] == "opened"
    assert snapshot["comments"] == [{"id": 3}]
    assert snapshot["merge_sha"] == "f" * 40
    assert snapshot["source_revision"] == source_sha
    assert snapshot["target_revision"] == target_sha
    assert snapshot["required_check_policy"]["required"] == []
    assert snapshot["required_check_policy"]["confirmed_empty"] is True
    assert snapshot["review_health"]["state"] == "green"


def _github_evidence_runner(
    mr: tracking.MergeRequest,
    *,
    policy: object,
    checks: list[dict[str, object]],
    statuses: list[dict[str, object]] | None = None,
    target_sha: str = "b" * 40,
    policy_error: str | None = None,
    review_decision: str = "APPROVED",
    reviews: list[dict[str, object]] | None = None,
    source_sha: str = "a" * 40,
):

    def runner(args: list[str], root: Path) -> subprocess.CompletedProcess[str]:
        if args[:3] == ["gh", "pr", "view"]:
            payload = {
                "state": "OPEN",
                "url": mr.url,
                "headRefName": mr.source_branch,
                "baseRefName": mr.target_branch,
                "commits": [{"oid": source_sha}],
                "mergeable": "MERGEABLE",
                "mergeStateStatus": "CLEAN",
                "comments": [],
                "reviews": reviews or [],
                "reviewDecision": review_decision,
            }
            return subprocess.CompletedProcess(args, 0, json.dumps(payload), "")
        endpoint = args[-1].split("?")[0]
        if endpoint.endswith(f"/pulls/{mr.number}"):
            payload = {"state": "open", "html_url": mr.url,
                       "head": {"ref": mr.source_branch, "sha": source_sha},
                       "base": {"ref": mr.target_branch, "sha": target_sha}}
        elif endpoint.endswith("/comments"):
            payload = []
        elif endpoint.endswith(f"/branches/{mr.target_branch}") or "/branches/" in endpoint and "/protection/" not in endpoint:
            payload = {"commit": {"sha": target_sha}}
        elif endpoint.endswith("/protection/required_status_checks"):
            if policy_error:
                return subprocess.CompletedProcess(args, 1, "", policy_error)
            payload = policy
        elif endpoint.endswith("/check-runs"):
            payload = {"total_count": len(checks), "check_runs": [{"app": {"id": 42}, **row} for row in checks]}
        elif endpoint.endswith("/status"):
            payload = {"sha": source_sha, "total_count": len(statuses or []), "statuses": statuses or []}
        else:
            raise AssertionError(args)
        return subprocess.CompletedProcess(args, 0, json.dumps(payload), "")

    return runner


def test_github_rate_limit_stops_remaining_rest_reads_in_snapshot(tmp_path):
    mr = tracking.MergeRequest("https://github.com/example/project/pull/10", "10", "github", "feat/x", "main", False)
    transport = _github_evidence_runner(mr, policy={"contexts": []}, checks=[])
    calls = []

    def runner(args, root):
        if args[:2] == ["gh", "api"]:
            calls.append(args)
            return subprocess.CompletedProcess(args, 1, "", "gh: API rate limit exceeded for user")
        return transport(args, root)

    snapshot = tracking.merge_request_snapshot(tmp_path, mr, runner=runner)
    assert len(calls) == 1
    assert snapshot["required_check_results"]["available"] is False
    assert snapshot["review_health"]["state"] == "transient_outage"
    assert tracking.merge_request_snapshot(tmp_path, mr, runner=transport)["required_check_results"]["available"]


def test_github_zero_listed_checks_does_not_invent_empty_policy(tmp_path: Path) -> None:
    mr = tracking.MergeRequest(
        "https://github.com/example/project/pull/10",
        "10",
        "github",
        "feat/x",
        "main",
        False,
    )
    snapshot = tracking.merge_request_snapshot(
        tmp_path,
        mr,
        runner=_github_evidence_runner(
            mr, policy={}, checks=[], policy_error="service unavailable"
        ),
    )

    assert snapshot["required_check_policy"]["available"] is False
    assert snapshot["required_check_results"]["available"] is True
    assert snapshot["review_health"] == {
        "state": "transient_outage",
        "reason": "required_check_policy_unavailable",
    }


def test_github_required_result_is_missing_and_stale_heads_are_distinct(
    tmp_path: Path,
) -> None:
    mr = tracking.MergeRequest(
        "https://github.com/example/project/pull/11",
        "11",
        "github",
        "feat/x",
        "main",
        False,
    )
    missing = tracking.merge_request_snapshot(
        tmp_path,
        mr,
        runner=_github_evidence_runner(mr, policy={"contexts": ["tests"]}, checks=[]),
    )
    stale = tracking.merge_request_snapshot(
        tmp_path,
        mr,
        runner=_github_evidence_runner(
            mr,
            policy={"contexts": ["tests"]},
            checks=[
                {"id": 2, "name": "tests", "head_sha": "old", "conclusion": "success"}
            ],
        ),
    )

    assert missing["review_health"] == {"state": "missing", "checks": ["tests"]}
    assert stale["required_check_results"]["checks"]["tests"]["source_head"] == "old"
    assert stale["review_health"] == {
        "state": "conflict_or_moving_target",
        "reason": "stale_check_generation",
    }


def test_github_duplicate_current_check_name_is_ambiguous(
    tmp_path: Path,
) -> None:
    mr = tracking.MergeRequest(
        "https://github.com/example/project/pull/12",
        "12",
        "github",
        "feat/x",
        "main",
        False,
    )
    snapshot = tracking.merge_request_snapshot(
        tmp_path,
        mr,
        runner=_github_evidence_runner(
            mr,
            policy={"checks": [{"context": "tests"}]},
            checks=[
                {
                    "id": 1,
                    "name": "tests",
                    "head_sha": "a" * 40,
                    "conclusion": "success",
                    "completed_at": "2026-01-01T00:00:00Z",
                },
                {
                    "id": 2,
                    "name": "tests",
                    "head_sha": "a" * 40,
                    "conclusion": "failure",
                    "completed_at": "2026-01-02T00:00:00Z",
                },
            ],
        ),
    )

    assert snapshot["review_health"] == {"state": "transient_outage", "reason": "ambiguous_current_check_name_or_producer"}


@pytest.mark.parametrize("same_workflow", [True, False])
def test_github_epic_pr_uses_its_own_run_when_a_push_also_ran(tmp_path, same_workflow):
    mr = tracking.MergeRequest("https://github.com/example/project/pull/12", "12", "github",
                               "epic/epic_001", "main", False)
    source, target = "a" * 40, "b" * 40
    link = {"url": "https://api.github.com/repos/example/project/pulls/12", "number": 12,
            "head": {"ref": mr.source_branch, "sha": source}, "base": {"ref": "main", "sha": target}}
    checks = [{"name": "tests", "id": i, "head_sha": source, "status": "completed",
               "conclusion": result, "check_suite": {"id": i}, "pull_requests": [link]}
              for i, result in [(1, "failure"), (2, "success")]]
    transport = _github_evidence_runner(mr, policy={"contexts": ["tests"]}, checks=checks)

    def runner(args, root):
        if "/actions/runs?" in args[-1]:
            payload = {"workflow_runs": [
                {"check_suite_id": 1, "workflow_id": 4, "head_sha": source,
                 "event": "pull_request", "pull_requests": [link]},
                {"check_suite_id": 2, "workflow_id": 4 if same_workflow else 5,
                 "head_sha": source, "event": "push", "pull_requests": [link]},
            ]}
            return subprocess.CompletedProcess(args, 0, json.dumps(payload), "")
        return transport(args, root)

    observed = tracking.merge_request_snapshot(tmp_path, mr, runner=runner)
    if same_workflow:
        assert observed["review_health"]["state"] == "failed"
        assert observed["required_check_results"]["checks"]["tests"]["generation"] == 1
    else:
        assert observed["review_health"]["reason"] == "ambiguous_current_check_name_or_producer"


def test_merged_feature_skips_merge_commit_check_reads(tmp_path):
    mr = tracking.MergeRequest("https://github.com/example/project/pull/12", "12", "github",
                               "feat/feat_001", "epic/epic_001", False)
    transport = _github_evidence_runner(mr, policy={"contexts": ["tests"]}, checks=[])
    merge = "c" * 40

    def runner(args, root):
        assert f"/commits/{merge}/" not in args[-1]
        response = transport(args, root)
        if args[:3] == ["gh", "pr", "view"]:
            data = json.loads(response.stdout)
            data.update(state="MERGED", mergeCommit={"oid": merge})
            response.stdout = json.dumps(data)
        return response

    observed = tracking.merge_request_snapshot(tmp_path, mr, runner=runner)
    assert observed["accepted_merge_identity"]["merge_sha"] == merge
    assert "post_merge_ci" not in observed


def test_github_merged_ci_pages_exact_merge_and_ignores_source_green(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(tracking, "_FORGE_PAGE_SIZE", 2)
    mr = tracking.MergeRequest(
        "https://github.com/example/project/pull/21",
        "21",
        "github",
        "feat/x",
        "main",
        False,
    )
    source_sha, merge_sha, target_sha = "a" * 40, "b" * 40, "c" * 40

    def runner(args: list[str], root: Path) -> subprocess.CompletedProcess[str]:
        if args[:3] == ["gh", "pr", "view"]:
            payload = {
                "state": "MERGED",
                "url": mr.url,
                "headRefName": mr.source_branch,
                "baseRefName": mr.target_branch,
                "commits": [{"oid": source_sha}],
                "mergeCommit": {"oid": merge_sha},
                "mergeable": "MERGEABLE",
                "mergeStateStatus": "CLEAN",
                "comments": [],
                "reviews": [],
                "reviewDecision": "APPROVED",
            }
            return subprocess.CompletedProcess(args, 0, json.dumps(payload), "")
        endpoint = args[-1]
        if endpoint.endswith("/comments"):
            payload = []
        elif endpoint.endswith("/branches/main"):
            payload = {"commit": {"sha": target_sha}}
        elif endpoint.endswith("/protection/required_status_checks"):
            payload = {"contexts": ["tests"]}
        elif endpoint.endswith(f"/commits/{source_sha}/check-runs"):
            payload = {
                "check_runs": [
                    {
                        "id": 1,
                        "name": "tests",
                        "head_sha": source_sha,
                        "conclusion": "success",
                    }
                ]
            }
        elif endpoint.endswith(f"/commits/{source_sha}/status"):
            payload = {"statuses": []}
        elif endpoint.endswith("check-runs?per_page=2&page=1"):
            payload = {
                "check_runs": [
                    {
                        "id": 1,
                        "name": "tests",
                        "head_sha": merge_sha,
                        "conclusion": "success",
                        "completed_at": "2026-01-01T00:00:00Z",
                    },
                    {
                        "id": 2,
                        "name": "lint",
                        "head_sha": merge_sha,
                        "conclusion": "success",
                        "completed_at": "2026-01-01T00:00:00Z",
                    },
                ]
            }
        elif endpoint.endswith("check-runs?per_page=2&page=2"):
            payload = {
                "check_runs": [
                    {
                        "id": 3,
                        "name": "tests",
                        "head_sha": merge_sha,
                        "conclusion": "failure",
                        "completed_at": "2026-01-02T00:00:00Z",
                    }
                ]
            }
        elif "/status?per_page=2&page=" in endpoint:
            payload = {"statuses": []}
        else:
            raise AssertionError(args)
        return subprocess.CompletedProcess(args, 0, json.dumps(payload), "")

    snapshot = tracking.merge_request_snapshot(tmp_path, mr, runner=runner)

    assert snapshot["required_check_results"]["statuses"]["tests"] == "success"
    assert snapshot["post_merge_ci"]["state"] == "red"
    assert snapshot["post_merge_ci"]["merge_sha"] == merge_sha
    exact = snapshot["post_merge_ci"]["required_check_results"]["checks"]["tests"]
    assert exact["generation"] == 3
    assert exact["source_head"] == merge_sha

    (tmp_path / "cascade.toml").write_text(
        '[automation]\nmandatory_review_checks = ["Recovery contract"]\n'
    )
    ci = tracking.merge_request_snapshot(tmp_path, mr, runner=runner)["post_merge_ci"]
    assert ci["state"] == "pending"
    assert ci["checks"] == ["Recovery contract"]
    assert ci["required_check_policy"]["required"] == ["Recovery contract", "tests"]
    assert ci["required_check_policy"]["confirmed_empty"] is False


def test_github_incomplete_exact_merge_pagination_is_unknown(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(tracking, "_FORGE_PAGE_SIZE", 1)
    mr = tracking.MergeRequest(
        "https://github.com/example/project/pull/22",
        "22",
        "github",
        "feat/x",
        "main",
        False,
    )
    source_sha, merge_sha, target_sha = "a" * 40, "b" * 40, "c" * 40

    def runner(args: list[str], root: Path) -> subprocess.CompletedProcess[str]:
        if args[:3] == ["gh", "pr", "view"]:
            payload = {
                "state": "MERGED",
                "url": mr.url,
                "headRefName": mr.source_branch,
                "baseRefName": mr.target_branch,
                "commits": [{"oid": source_sha}],
                "mergeCommit": {"oid": merge_sha},
                "mergeable": "MERGEABLE",
                "mergeStateStatus": "CLEAN",
                "comments": [],
                "reviews": [],
            }
            return subprocess.CompletedProcess(args, 0, json.dumps(payload), "")
        endpoint = args[-1]
        if endpoint.endswith("/comments"):
            payload = []
        elif endpoint.endswith("/branches/main"):
            payload = {"commit": {"sha": target_sha}}
        elif endpoint.endswith("/protection/required_status_checks"):
            payload = {"contexts": ["tests"]}
        elif endpoint.endswith(f"/commits/{source_sha}/check-runs"):
            payload = {"check_runs": []}
        elif endpoint.endswith(f"/commits/{source_sha}/status"):
            payload = {"statuses": []}
        elif endpoint.endswith("check-runs?per_page=1&page=1"):
            payload = {"check_runs": [{"id": 1, "name": "tests"}]}
        elif endpoint.endswith("check-runs?per_page=1&page=2"):
            return subprocess.CompletedProcess(args, 1, "", "page unavailable")
        elif "/status?per_page=1&page=" in endpoint:
            payload = {"statuses": []}
        else:
            raise AssertionError(args)
        return subprocess.CompletedProcess(args, 0, json.dumps(payload), "")

    snapshot = tracking.merge_request_snapshot(tmp_path, mr, runner=runner)

    assert snapshot["post_merge_ci"]["state"] == "unknown"
    assert snapshot["post_merge_ci"]["reason"] == "required_check_results_unavailable"


def test_gitlab_merged_ci_uses_exact_merge_pipeline_pages(tmp_path: Path) -> None:
    mr = tracking.MergeRequest(
        "https://gitlab.example/group/project/-/merge_requests/23",
        "23",
        "gitlab",
        "feat/x",
        "main",
        False,
    )
    source_sha, merge_sha, target_sha = "a" * 40, "b" * 40, "c" * 40
    move_target = False
    branch_calls = 0

    def runner(args: list[str], root: Path) -> subprocess.CompletedProcess[str]:
        nonlocal branch_calls
        if args[:3] == ["glab", "mr", "view"]:
            payload = {
                "state": "merged",
                "merged_at": "2026-01-03T00:00:00Z",
                "web_url": mr.url,
                "source_branch": mr.source_branch,
                "target_branch": mr.target_branch,
                "sha": source_sha,
                "merge_commit_sha": merge_sha,
                "merge_status": "can_be_merged",
                "notes": [],
            }
        elif "/repository/branches/" in args[-1]:
            branch_calls += 1
            observed = "d" * 40 if move_target and branch_calls % 2 == 0 else target_sha
            payload = {"commit": {"sha": observed}}
        elif args[-1] == "projects/group%2Fproject":
            payload = {"only_allow_merge_if_pipeline_succeeds": True}
        elif args[-1].endswith("/merge_requests/23/pipelines"):
            payload = [
                {
                    "id": 1,
                    "sha": source_sha,
                    "status": "success",
                    "updated_at": "2026-01-02T00:00:00Z",
                }
            ]
        elif args[-1].endswith("/pipelines/1/jobs"):
            payload = []
        elif "pipelines?sha=" in args[-1]:
            payload = [
                {
                    "id": 2,
                    "sha": merge_sha,
                    "status": "success",
                    "updated_at": "2026-01-03T00:00:00Z",
                }
            ]
        elif args[-1].endswith("/pipelines/2/jobs?per_page=100&page=1"):
            payload = [{"id": 20, "name": "tests", "status": "success"}]
        elif args[-1].endswith("/approval_state"):
            payload = {"rules": []}
        else:
            raise AssertionError(args)
        return subprocess.CompletedProcess(args, 0, json.dumps(payload), "")

    snapshot = tracking.merge_request_snapshot(tmp_path, mr, runner=runner)

    assert snapshot["required_check_results"]["source_head"] == source_sha
    assert snapshot["post_merge_ci"]["state"] == "green"
    assert snapshot["post_merge_ci"]["merge_sha"] == merge_sha
    assert (
        snapshot["post_merge_ci"]["required_check_results"]["checks"]["pipeline"][
            "generation"
        ]
        == 2
    )

    move_target = True
    branch_calls = 0
    moved = tracking.merge_request_snapshot(tmp_path, mr, runner=runner)
    assert moved["target_revision"] == "d" * 40
    assert moved["post_merge_ci"]["state"] == "unknown"
    assert (
        moved["post_merge_ci"]["required_check_results"]["reason"]
        == "target_identity_changed"
    )


def test_github_feedback_distinguishes_approval_wait_and_actionable_change(
    tmp_path: Path,
) -> None:
    mr = tracking.MergeRequest(
        "https://github.com/example/project/pull/13",
        "13",
        "github",
        "feat/x",
        "main",
        False,
    )
    waiting = tracking.merge_request_snapshot(
        tmp_path,
        mr,
        runner=_github_evidence_runner(
            mr, policy={"contexts": []}, checks=[], review_decision="REVIEW_REQUIRED"
        ),
    )
    actionable = tracking.merge_request_snapshot(
        tmp_path,
        mr,
        runner=_github_evidence_runner(
            mr,
            policy={"contexts": []},
            checks=[],
            review_decision="CHANGES_REQUESTED",
            reviews=[
                {
                    "id": "review-2",
                    "author": {"login": "reviewer"},
                    "state": "CHANGES_REQUESTED",
                }
            ],
        ),
    )
    approved_head = "a" * 40
    approved = tracking.merge_request_snapshot(
        tmp_path,
        mr,
        runner=_github_evidence_runner(
            mr,
            policy={"contexts": []},
            checks=[],
            review_decision="APPROVED",
            reviews=[
                {
                    "id": "review-3",
                    "author": {"login": "reviewer"},
                    "state": "APPROVED",
                    "commit": {"oid": approved_head},
                }
            ],
        ),
    )

    assert waiting["review_health"] == {
        "state": "approval_only_wait",
        "reason": "approval_pending",
    }
    assert actionable["review_health"] == {
        "state": "actionable_human_feedback",
        "reason": "changes_requested",
    }
    assert approved["review_feedback"]["approval_source_head"] == approved_head
    assert actionable["review_feedback"]["actionable_feedback"] == [
        {"id": "review-2", "reviewer": "reviewer", "submitted_at": None}
    ]


def test_gitlab_latest_pipeline_generation_and_approval_wait(tmp_path: Path) -> None:
    mr = tracking.MergeRequest(
        "https://gitlab.example/group/project/-/merge_requests/5",
        "5",
        "gitlab",
        "feat/x",
        "main",
        False,
    )
    source_sha = "a" * 40

    def runner(args: list[str], root: Path) -> subprocess.CompletedProcess[str]:
        if args[:3] == ["glab", "mr", "view"]:
            payload = {
                "state": "opened",
                "web_url": mr.url,
                "source_branch": mr.source_branch,
                "target_branch": mr.target_branch,
                "sha": source_sha,
                "merge_status": "can_be_merged",
                "notes": [],
                "head_pipeline": {"id": 10},
            }
        elif "/repository/branches/" in args[-1]:
            payload = {"commit": {"sha": "b" * 40}}
        elif args[-1] == "projects/group%2Fproject":
            payload = {"only_allow_merge_if_pipeline_succeeds": True}
        elif args[-1].split("?")[0].endswith("/pipelines"):
            payload = [
                {
                    "id": 9,
                    "sha": source_sha,
                    "status": "success",
                    "updated_at": "2026-01-01T00:00:00Z",
                },
                {
                    "id": 10,
                    "sha": source_sha,
                    "status": "failed",
                    "updated_at": "2026-01-02T00:00:00Z",
                },
            ]
        elif args[-1].split("?")[0].endswith("/pipelines/10/jobs"):
            payload = [{"id": 100, "name": "tests", "stage": "test", "status": "failed"}]
        elif args[-1].endswith("/approval_state"):
            payload = {"rules": [{"name": "maintainers", "approved": False}]}
        else:
            raise AssertionError(args)
        return subprocess.CompletedProcess(args, 0, json.dumps(payload), "")

    snapshot = tracking.merge_request_snapshot(tmp_path, mr, runner=runner)

    assert snapshot["required_check_results"]["checks"]["pipeline"]["generation"] == 10
    assert snapshot["required_check_results"]["checks"]["tests"]["generation"] == {
        "pipeline_id": 10,
        "job_id": 100,
    }
    assert snapshot["review_health"] == {"state": "failed", "checks": ["pipeline"]}


@pytest.mark.parametrize("policy, checks, expected", [
    ({"contexts": []}, [("Recovery contract", "failure")], "failed"),
    ({"contexts": ["build"]}, [("Recovery contract", "failure")], "failed"),
    ({"contexts": ["build"]}, [("Recovery contract", "success"), ("build", "failure")], "failed"),
    ({"contexts": []}, [("Recovery contract", "success"), ("optional", "failure")], "approval_only_wait"),
    ({"contexts": []}, [("optional", "failure")], "missing"),
    ({"contexts": []}, [("Recovery contract", "in_progress")], "pending"),
    ({"contexts": "bad"}, [("Recovery contract", "success")], "transient_outage"),
    ({"checks": [{"context": "Recovery contract", "app_id": 99}]},
     [("Recovery contract", "failure")], "conflict_or_moving_target"),
])
def test_github_project_policy_union(tmp_path, policy, checks, expected):
    (tmp_path / "cascade.toml").write_text('[automation]\nmandatory_review_checks = ["Recovery contract"]\n')
    mr = tracking.MergeRequest("https://github.com/example/project/pull/11", "11",
                               "github", "feat/x", "main", False)
    snapshot = tracking.merge_request_snapshot(tmp_path, mr, runner=_github_evidence_runner(
        mr, policy=policy, review_decision="REVIEW_REQUIRED",
        checks=[{"id": i + 1, "name": name, "head_sha": "a" * 40, "conclusion": status}
                for i, (name, status) in enumerate(checks)],
    ))
    assert snapshot["review_health"]["state"] == expected
    evidence = snapshot["required_check_policy"]
    assert evidence["project_required"] == ["Recovery contract"]
    if isinstance(policy.get("contexts"), list):
        assert evidence["required"] == sorted(set(policy["contexts"]) | {"Recovery contract"})
    if checks and snapshot["required_check_results"]["available"]:
        first = snapshot["required_check_results"]["checks"][checks[0][0]]
        assert first["binding"] == "source"
        assert first["identity"]["producer_id"] == 42


@pytest.mark.parametrize("status,conclusion,passed", [
    ("completed", "success", True),
    ("completed", "skipped", False),
    ("completed", "neutral", False),
    ("completed", "cancelled", False),
    ("completed", None, False),
    ("in_progress", "success", False),
    (None, "success", False),
    ("completed", {"status": "success"}, False),
])
def test_current_run_requires_terminal_pass_independent_of_health(status, conclusion, passed):
    check = {"id": 57, "name": "Recovery contract", "head_sha": "a" * 40,
             "app": {"id": 42}, "status": status, "conclusion": conclusion}
    result = tracking._github_check_results(
        {"check_runs": [check]}, {"statuses": []},
        source_head="a" * 40, target_head="b" * 40, current=True,
    )
    row = result["checks"]["Recovery contract"]
    assert row["actual_pass"] is passed
    if conclusion in ("skipped", "neutral"):
        assert row["status"] == "success"


def test_github_partial_transport_and_invalid_project_policy_refuse(tmp_path):
    mr = tracking.MergeRequest("https://github.com/example/project/pull/11", "11",
                               "github", "feat/x", "main", False)
    path = tmp_path / "cascade.toml"
    path.write_text('[automation]\nmandatory_review_checks = ["Recovery contract"]\n')
    runner = _github_evidence_runner(mr, policy={"contexts": []}, checks=[])
    def partial(args, root):
        result = runner(args, root)
        if "check-runs?" in args[-1]:
            return subprocess.CompletedProcess(args, 0, '{"total_count": 2, "check_runs": []}', "")
        return result
    snapshot = tracking.merge_request_snapshot(tmp_path, mr, runner=partial)
    assert snapshot["review_health"]["reason"] == "current_check_transport_incomplete"
    path.write_text('[automation]\nmandatory_review_checks = true\n')
    snapshot = tracking.merge_request_snapshot(tmp_path, mr, runner=runner)
    assert snapshot["review_health"]["reason"] == "project_mandatory_review_policy_invalid"


def test_native_retarget_does_not_stamp_new_pair_on_source_run(tmp_path):
    (tmp_path / "cascade.toml").write_text('[automation]\nmandatory_review_checks = ["Recovery contract"]\n')
    mr = tracking.MergeRequest("https://github.com/example/project/pull/11", "11",
                               "github", "feat/x", "main", False)
    snapshot = tracking.merge_request_snapshot(tmp_path, mr, runner=_github_evidence_runner(
        mr, policy={"contexts": []}, checks=[{"id": 2, "name": "Recovery contract",
            "head_sha": "a" * 40, "conclusion": "failure"}]))
    record = {"url": mr.url, "source_branch": "feat/x", "source_head": "a" * 40,
              "target_branch": "feat/predecessor", "target_head": "d" * 40}
    snapshot["review_identity"]["target_branch"] = "feat/predecessor"
    reconciled = tracking.reconcile_review_observation(snapshot, record, intended_target="main")
    assert reconciled["review_identity"]["target_branch"] == "main"
    assert reconciled["review_health"]["reason"] == "current_candidate_pair_unproven"
    record.update(target_branch="main", target_head="b" * 40,
                  unproven_target_source="a" * 40)
    assert tracking.reconcile_review_observation(snapshot | {
        "review_identity": reconciled["review_identity"]}, record)["review_health"]["reason"] == "current_candidate_pair_unproven"


@pytest.mark.parametrize("pipeline_sha, jobs, expected", [
    ("a" * 40, [{"id": 13, "name": "Recovery contract", "stage": "test", "status": "failed"}], "failed"),
    ("a" * 40, [{"id": 13, "name": "optional", "stage": "test", "status": "failed"}], "missing"),
    ("a" * 40, [{"id": 13, "name": "Recovery contract", "stage": "test", "status": "running"}], "pending"),
    ("a" * 40, [{"id": 13, "name": "Recovery contract", "stage": "test", "status": "skipped"}], "approval_only_wait"),
    ("a" * 40, [{"id": 13, "name": "Recovery contract", "stage": "test", "status": "passed"}], "approval_only_wait"),
    ("c" * 40, [], "transient_outage"),
    ("a" * 40, [{"id": 13, "name": "Recovery contract", "stage": "test", "status": "failed"},
                {"id": 14, "name": "Recovery contract", "stage": "other", "status": "success"}], "transient_outage"),
    ("a" * 40, None, "transient_outage"),
])
def test_gitlab_project_requirement_without_forge_requirement(tmp_path, pipeline_sha, jobs, expected):
    (tmp_path / "cascade.toml").write_text('[automation]\nmandatory_review_checks = ["Recovery contract"]\n')
    mr = tracking.MergeRequest("https://gitlab.example/group/project/-/merge_requests/5",
                               "5", "gitlab", "feat/x", "main", False)
    def runner(args, _root):
        endpoint = args[-1].split("?")[0]
        if args[:3] == ["glab", "mr", "view"]:
            payload = {"state": "opened", "web_url": mr.url, "source_branch": "feat/x",
                       "target_branch": "main", "sha": "a" * 40, "head_pipeline": {"id": 10},
                       "merge_status": "can_be_merged", "notes": []}
        elif "/repository/branches/" in endpoint:
            payload = {"commit": {"sha": "b" * 40}}
        elif endpoint == "projects/group%2Fproject":
            payload = {"only_allow_merge_if_pipeline_succeeds": False}
        elif endpoint.endswith("/pipelines"):
            payload = [{"id": 10, "sha": pipeline_sha, "status": "failed"}]
        elif endpoint.endswith("/jobs"):
            if jobs is None:
                return subprocess.CompletedProcess(args, 1, "", "transport unavailable")
            payload = jobs
        elif endpoint.endswith("/approval_state"):
            payload = {"rules": [{"approved": False}]}
        else:
            raise AssertionError(args)
        return subprocess.CompletedProcess(args, 0, json.dumps(payload), "")
    observed = tracking.merge_request_snapshot(tmp_path, mr, runner=runner)
    assert observed["required_check_policy"]["forge_policy"] == "known_empty"
    assert observed["required_check_policy"]["required"] == ["Recovery contract"]
    assert observed["review_health"]["state"] == expected
    if observed["required_check_results"]["available"] and jobs:
        for job in jobs:
            check = observed["required_check_results"]["checks"].get(job["name"])
            if check:
                assert check["actual_pass"] is (job["status"] in ("success", "passed"))
    if expected == "failed":
        check = observed["required_check_results"]["checks"]["Recovery contract"]
        assert check["generation"] == {"pipeline_id": 10, "job_id": 13}
        assert check["identity"]["producer"] == "group/project"
        assert check["binding"] == "source"


def test_outage_and_exact_github_failure_after_unproven_target(tmp_path):
    (tmp_path / "cascade.toml").write_text('[automation]\nmandatory_review_checks = ["Recovery contract"]\n')
    mr = tracking.MergeRequest("https://github.com/example/project/pull/11", "11",
                               "github", "feat/x", "main", False)
    record = {"url": mr.url, "source_branch": mr.source_branch, "source_head": "a" * 40,
              "target_branch": mr.target_branch, "target_head": "b" * 40}
    link = {"url": "https://api.github.com/repos/example/project/pulls/11", "number": 11,
            "head": {"ref": "feat/x", "sha": "a" * 40}, "base": {"ref": "main", "sha": "b" * 40}}

    def observe(association, conclusion="failure"):
        runner = _github_evidence_runner(
            mr, policy={"contexts": []}, checks=[{"id": 2, "name": "Recovery contract",
                "head_sha": "a" * 40, "conclusion": conclusion, "pull_requests": [association]}])
        return tracking.merge_request_snapshot(tmp_path, mr, runner=runner)

    snapshot = observe(link)
    outage = dict(snapshot, target_revision=None, observation_prerequisite="current_review_heads_unavailable")
    assert not tracking.reconcile_review_observation(outage, record).get("unproven_target_source")
    record["unproven_target_source"] = record["source_head"]
    result = tracking.reconcile_review_observation(snapshot, record)
    assert result["review_health"] == {"state": "failed", "checks": ["Recovery contract"]}
    for stale in (observe(dict(link, number=12)), observe(dict(link, base={"ref": "main", "sha": "d" * 40})),
                  observe(dict(link, head={"ref": "other", "sha": "a" * 40})), observe(link, "success")):
        assert tracking.reconcile_review_observation(stale, record)["review_health"]["reason"] == "current_candidate_pair_unproven"


@pytest.mark.parametrize("second_target,expected", [
    ("b" * 40, "github_base_revision_mismatch"),
    ("d" * 40, "current_review_heads_unavailable"),
])
def test_github_stale_pr_base_requires_stable_branch_before_following_route(
    tmp_path, second_target, expected,
):
    from cascade.review import _native_route_matches

    mr = tracking.MergeRequest("https://github.com/example/project/pull/11", "11",
                               "github", "feat/x", "epic/y", False)
    runner = _github_evidence_runner(mr, policy={"contexts": []}, checks=[])
    targets = iter(("b" * 40, second_target))

    def transport(args, cwd):
        result = runner(args, cwd)
        if args[-1].endswith("/pulls/11"):
            data = json.loads(result.stdout)
            data["base"]["sha"] = "c" * 40
        elif "/branches/" in args[-1] and "/protection/" not in args[-1]:
            data = {"commit": {"sha": next(targets)}}
        else:
            return result
        return subprocess.CompletedProcess(args, 0, json.dumps(data), "")

    old = tracking.MergeRequest(mr.url, mr.number, mr.forge, mr.source_branch, "feat/previous", False)
    snapshot = tracking.merge_request_snapshot(tmp_path, old, runner=transport)
    record = {**snapshot["review_identity"], "source_head": "a" * 40}
    assert _native_route_matches(record, snapshot) == (second_target == "b" * 40)
    result = tracking.reconcile_review_observation(snapshot, record, intended_target=mr.target_branch)
    assert result["review_health"] == {"state": "transient_outage", "reason": expected}


@pytest.mark.parametrize("error, missing", [("gh: Branch not found (HTTP 404)", True),
                                            ("gh: timed out", False)])
def test_merged_stack_distinguishes_deleted_base_from_lookup_error(tmp_path, error, missing):
    mr = tracking.MergeRequest("https://github.com/example/project/pull/12", "12", "github",
                               "feat/feat_001", "feat/feat_002", False)
    transport = _github_evidence_runner(mr, policy={"contexts": ["tests"]}, checks=[])

    def runner(args, root):
        if "/branches/" in args[-1] and "/protection/" not in args[-1]:
            return subprocess.CompletedProcess(args, 1, "", error)
        response = transport(args, root)
        if args[:3] == ["gh", "pr", "view"]:
            data = json.loads(response.stdout)
            data.update(state="MERGED", mergeCommit={"oid": "c" * 40})
            response.stdout = json.dumps(data)
        return response

    observed = tracking.merge_request_snapshot(tmp_path, mr, runner=runner)
    assert observed.get("target_branch_missing", False) is missing
    assert observed["accepted_merge_identity"] == {
        "available": False, "reason": "accepted_observed_target_head_unavailable",
    }


@pytest.mark.parametrize("forge", ["github", "gitlab"])
def test_epic_state_only_needs_one_host_read_after_branch_deletion(tmp_path, forge):
    suffix = "pull/17" if forge == "github" else "-/merge_requests/17"
    url = f"https://{forge}.com/org/repo/{suffix}"
    mr = tracking.MergeRequest(url, "17", forge, "epic/epic_001", "main", False)
    calls = []

    def runner(args, cwd):
        calls.append(args)
        if forge == "github":
            assert args == ["gh", "pr", "view", url, "--json", "state,url,headRefName,baseRefName,mergeCommit"]
            data = dict(state="MERGED", url=url, headRefName=mr.source_branch, baseRefName="main",
                        mergeCommit={"oid": "a" * 40})
        else:
            assert args == ["glab", "mr", "view", url, "--output", "json"]
            data = dict(state="merged", web_url=url, source_branch=mr.source_branch,
                        target_branch="main", merge_commit_sha="a" * 40)
        return subprocess.CompletedProcess(args, 0, json.dumps(data), "")

    observed = tracking.merge_request_snapshot(tmp_path, mr, runner=runner, state_only=True)
    assert len(calls) == 1
    assert observed["state"] == "merged" and observed["url"] == url
    assert observed["source_branch"] == mr.source_branch and observed["target_branch"] == "main"
    assert observed["merge_sha"] == "a" * 40
    assert "post_merge_ci" not in observed


@pytest.mark.parametrize("conflict,conclusion,number,expected", [
    (True, "success", 11, "merge_conflict"),
    (False, "failure", 11, "failed"),
    (False, "success", 11, "github_base_revision_mismatch"),
    (False, "failure", 12, "github_base_revision_mismatch"),
])
def test_epic_advancing_main_keeps_investigation_but_fences_success(
    tmp_path, conflict, conclusion, number, expected,
):
    mr = tracking.MergeRequest("https://github.com/example/project/pull/11", "11",
                               "github", "epic/epic_068", "main", False)
    link = {"url": "https://api.github.com/repos/example/project/pulls/11", "number": number,
            "head": {"ref": mr.source_branch, "sha": "a" * 40},
            "base": {"ref": "main", "sha": "c" * 40}}
    runner = _github_evidence_runner(mr, policy={"contexts": ["build"]}, checks=[{
        "id": 2, "name": "build", "head_sha": "a" * 40, "conclusion": conclusion,
        "pull_requests": [link],
    }])

    def transport(args, cwd):
        result = runner(args, cwd)
        if args[-1].endswith("/pulls/11"):
            payload = json.loads(result.stdout)
            payload["base"]["sha"] = "c" * 40
            result.stdout = json.dumps(payload)
        elif args[:3] == ["gh", "pr", "view"] and conflict:
            payload = json.loads(result.stdout)
            payload.update(mergeable="CONFLICTING", mergeStateStatus="DIRTY")
            result.stdout = json.dumps(payload)
        return result

    snapshot = tracking.merge_request_snapshot(tmp_path, mr, runner=transport)
    assert snapshot["reported_base_sha"] == "c" * 40
    record = {"url": mr.url, "source_head": "a" * 40, "target_head": "c" * 40,
              "source_branch": mr.source_branch, "target_branch": mr.target_branch}
    health = tracking.reconcile_review_observation(snapshot, record)["review_health"]
    assert health.get("reason", health["state"]) == expected


@pytest.mark.parametrize("mismatch", [None, "producer", "workflow", "pr", "number", "id", "attempt"])
def test_reopened_pr_selects_new_execution_only_with_unambiguous_identity(tmp_path, mismatch):
    mr = tracking.MergeRequest("https://github.com/example/project/pull/12", "12", "github",
                               "epic/epic_001", "main", False)
    source, target = "a" * 40, "b" * 40
    link = {"url": "https://api.github.com/repos/example/project/pulls/12", "number": 12,
            "head": {"ref": mr.source_branch, "sha": source}, "base": {"ref": "main", "sha": target}}
    checks = [{"name": "tests", "id": 100 - i, "head_sha": source, "status": "completed",
               "conclusion": result, "check_suite": {"id": i}, "pull_requests": [link]}
              for i, result in enumerate(["success", "failure", "success"], 1)]
    runs = [dict(id=i, run_number=i, run_attempt=1, check_suite_id=i, head_sha=source,
                 workflow_id=4, event=event, pull_requests=[link])
            for i, event in enumerate(["pull_request", "pull_request", "push"], 1)]
    if mismatch == "producer":
        checks[1]["app"] = {"id": 88}
    elif mismatch == "pr":
        runs[1]["pull_requests"] = [{"number": 13}]
    elif mismatch:
        field = {"number": "run_number", "id": "id", "workflow": "workflow_id", "attempt": "run_attempt"}[mismatch]
        runs[1][field] = {"workflow": 5, "attempt": None}.get(mismatch, 1)
    transport = _github_evidence_runner(mr, policy={"contexts": ["tests"]}, checks=checks)

    def runner(args, root):
        if "/actions/runs?" in args[-1]:
            return subprocess.CompletedProcess(args, 0, json.dumps({"workflow_runs": runs}), "")
        return transport(args, root)

    observed = tracking.merge_request_snapshot(tmp_path, mr, runner=runner)
    if mismatch:
        assert observed["review_health"]["reason"] == "ambiguous_current_check_name_or_producer"
    else:
        assert observed["review_health"]["state"] == "failed"
        assert observed["required_check_results"]["checks"]["tests"]["generation"] == 98


def test_moved_epic_only_accepts_current_linked_pr_jobs(tmp_path):
    (tmp_path / "cascade.toml").write_text('[automation]\nmandatory_review_checks = ["verify", "build"]\n')
    mr = tracking.MergeRequest("https://github.com/example/project/pull/11", "11",
                               "github", "epic/epic_001", "main", False)
    record = {"url": mr.url, "source_branch": mr.source_branch, "source_head": "a" * 40,
              "target_branch": mr.target_branch, "target_head": "c" * 40}
    link = {"url": "https://api.github.com/repos/example/project/pulls/11", "number": 11,
            "head": {"ref": mr.source_branch, "sha": "a" * 40}, "base": {"ref": "main", "sha": "b" * 40}}
    for links in ([], [dict(link, number=12)], [dict(link, base={"ref": "main", "sha": "c" * 40})], [link]):
        runner = _github_evidence_runner(
            mr, policy={"contexts": []}, checks=[
                {"id": i, "name": name, "head_sha": "a" * 40, "status": "completed", "conclusion": "success",
                 "pull_requests": [link] if i == 1 else links}
                for i, name in enumerate(("verify", "build"), 1)
            ])
        snapshot = tracking.merge_request_snapshot(tmp_path, mr, runner=runner)
        health = tracking.reconcile_review_observation(snapshot, record)["review_health"]
        assert (health["state"] == "green") == (links == [link]), health
