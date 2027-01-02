"""GitHub/GitLab integration used by briefs and feature review.

The integration deliberately shells out to the authenticated ``gh`` or ``glab``
CLI.  Cascade never stores a second forge token and the command boundary is easy
to replace in tests.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import time
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Literal
from urllib.parse import quote, urlsplit, urlunsplit

from cascade.board.errors import GitError

Forge = Literal["github", "gitlab"]
Runner = Callable[[list[str], Path], subprocess.CompletedProcess[str]]


class ReviewNotFound(GitError):
    """The forge confirmed that a requested review no longer exists."""


@dataclass(frozen=True)
class MergeRequest:
    url: str
    number: str | None
    forge: Forge
    source_branch: str
    target_branch: str
    draft: bool


def _command(args: list[str], root: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        args, cwd=root, capture_output=True, text=True, encoding="utf-8"
    )


def _review_command(args: list[str], root: Path, *, timeout: float = 30) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(args, cwd=root, capture_output=True, text=True,
                              encoding="utf-8", timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return subprocess.CompletedProcess(args, 1, "", type(exc).__name__)


def _git(args: list[str], root: Path) -> subprocess.CompletedProcess[str]:
    return _command(["git", *args], root)


def remote_url(root: Path, remote: str = "origin") -> str | None:
    result = _git(["remote", "get-url", remote], root)
    if result.returncode != 0:
        return None
    return result.stdout.strip() or None


def detect_forge(root: Path, remote: str = "origin") -> Forge | None:
    url = (remote_url(root, remote) or "").lower()
    if "github.com" in url:
        return "github"
    if "gitlab" in url:
        return "gitlab"
    return None


def _strip_git_suffix(name: str) -> str:
    return name[:-4] if name.endswith(".git") else name


def remote_repo_web_base(url: str, *, forge: Forge) -> str | None:
    """Normalize an origin remote URL to a forge web repo root."""

    raw = url.strip()
    if forge == "github":
        match = re.match(r"git@github\.com:(?P<owner>[^/]+)/(?P<repo>.+)$", raw)
        if match:
            repo = _strip_git_suffix(match.group("repo"))
            return f"https://github.com/{match.group('owner')}/{repo}"
        match = re.match(r"https?://github\.com/(?P<owner>[^/]+)/(?P<repo>[^/]+)", raw)
        if match:
            repo = _strip_git_suffix(match.group("repo"))
            return f"https://github.com/{match.group('owner')}/{repo}"
        return None

    match = re.match(r"git@(?P<host>[^:]+):(?P<path>.+)$", raw)
    if match:
        path = _strip_git_suffix(match.group("path"))
        return f"https://{match.group('host')}/{path}"
    match = re.match(r"https?://(?P<host>[^/]+)/(?P<path>.+)$", raw)
    if match:
        path = _strip_git_suffix(match.group("path").rstrip("/"))
        return f"https://{match.group('host')}/{path}"
    return None


def completed_epics_history_url(
    root: Path,
    *,
    remote: str = "origin",
    rel_path: str = "docs/epics/3_completed",
) -> str | None:
    """Web URL for browsing all completed epic documents, when origin metadata allows."""

    from cascade.board.gitutil import has_git
    from cascade.workspace.errors import WorkspaceError
    from cascade.workspace.trunk import resolve_product_trunk

    if not has_git(root):
        return None
    raw_url = remote_url(root, remote)
    if not raw_url:
        return None
    forge = detect_forge(root, remote)
    if forge is None:
        return None
    base = remote_repo_web_base(raw_url, forge=forge)
    if base is None:
        return None
    try:
        branch = resolve_product_trunk(root)
    except WorkspaceError:
        return None
    if forge == "github":
        return f"{base}/tree/{branch}/{rel_path}"
    return f"{base}/-/tree/{branch}/{rel_path}"


def forge_ready(root: Path, remote: str = "origin") -> bool:
    forge = detect_forge(root, remote)
    command = "gh" if forge == "github" else "glab" if forge == "gitlab" else None
    return command is not None and shutil.which(command) is not None


def push_branch(
    root: Path,
    branch: str,
    *,
    remote: str = "origin",
    force_with_lease: str | None = None,
    source_revision: str | None = None,
) -> None:
    args = ["push", "-u"]
    if force_with_lease is not None:
        args.append(f"--force-with-lease=refs/heads/{branch}:{force_with_lease}")
    refspec = f"{source_revision}:refs/heads/{branch}" if source_revision else branch
    result = _git([*args, remote, refspec], root)
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip()
        raise GitError(detail or f"could not push {branch}")


def publish_leased_review_source(
    root: Path, branch: str, *, remote: str, expected_sha: str, candidate_sha: str,
) -> str | None:
    """Publish one immutable source ref using the supervisor's Git credentials."""
    import os

    if shutil.which("git") is None:
        return "publication_capability_unavailable"
    if not all(re.fullmatch(r"[0-9a-f]{40}", sha) for sha in (expected_sha, candidate_sha)):
        return "publication_identity_invalid"
    try:
        destinations = []
        for flags in ([], ["--push"]):
            endpoint = subprocess.run(
                ["git", "remote", "get-url", "--all", *flags, remote],
                cwd=root, capture_output=True, text=True, encoding="utf-8", timeout=5,
            )
            if endpoint.returncode:
                return "publication_transport_failed"
            destinations.append(endpoint.stdout.splitlines())
        if len(destinations[0]) != 1 or destinations[0] != destinations[1]:
            return "publication_remote_changed"
        result = subprocess.run(
            ["git", "push", "--porcelain", "--no-follow-tags", remote,
             f"--force-with-lease=refs/heads/{branch}:{expected_sha}",
             f"{candidate_sha}:refs/heads/{branch}"],
            cwd=root, capture_output=True, text=True, encoding="utf-8", errors="replace",
            env={**os.environ, "GIT_TERMINAL_PROMPT": "0"}, timeout=60,
        )
    except (OSError, subprocess.TimeoutExpired):
        return "publication_transport_failed"
    if result.returncode == 0:
        return None
    # Classify transport output locally. It may contain credentials or remote URLs.
    output = (result.stdout + result.stderr).lower()
    if "stale info" in output or "cannot lock ref" in output:
        return "force_with_lease_failed"
    if any(marker in output for marker in (
        "gh006", "gh013", "protected branch", "ruleset", "permission denied",
        "write access", "pre-receive hook declined", "403",
    )):
        return "publication_write_denied"
    if any(marker in output for marker in (
        "authentication failed", "could not read username", "terminal prompts disabled", "401",
    )):
        return "push_credentials_unavailable"
    if "[rejected]" in output or "[remote rejected]" in output:
        return "publication_write_denied"
    return "publication_transport_failed"


def fast_forward_branch(
    root: Path,
    branch: str,
    *,
    remote: str = "origin",
) -> str:
    """Sync an accepted review while preserving clean local target history.

    Epic Teams may commit planning decisions after a Feature review opens.  A
    human can then merge that review before those target-side commits have been
    published, leaving the durable Epic checkout both ahead of and behind its
    remote.  Preserve both sides with a normal merge when Git can do so without
    conflicts.  Dirty worktrees and semantic conflicts remain fail-closed.
    """

    current = _git(["branch", "--show-current"], root).stdout.strip()
    if current != branch:
        raise GitError(f"integration worktree must be on {branch!r}, not {current!r}")
    fetch = _git(["fetch", remote, branch], root)
    if fetch.returncode != 0:
        raise GitError(
            (fetch.stderr or fetch.stdout).strip() or f"could not fetch {branch}"
        )
    remote_ref = f"{remote}/{branch}"
    clean = _git(["status", "--porcelain", "--untracked-files=all"], root)
    if clean.returncode != 0 or clean.stdout.strip():
        raise GitError(
            f"cannot synchronize {branch}: integration worktree has local changes"
        )
    merge = _git(["merge", "--ff-only", remote_ref], root)
    if merge.returncode != 0:
        local_head = _git(["rev-parse", "HEAD"], root).stdout.strip()
        remote_head = _git(["rev-parse", remote_ref], root).stdout.strip()
        base = _git(["merge-base", local_head, remote_head], root)
        if (
            not local_head
            or not remote_head
            or base.returncode != 0
            or not base.stdout.strip()
        ):
            raise GitError(
                f"could not find shared history while synchronizing {branch}"
            )
        recovered = _git(
            ["-c", "commit.gpgsign=false", "merge", "--no-edit", remote_ref], root
        )
        if recovered.returncode != 0:
            detail = (recovered.stderr or recovered.stdout).strip()
            aborted = _git(["merge", "--abort"], root)
            restored = _git(["rev-parse", "HEAD"], root).stdout.strip()
            if aborted.returncode != 0 or restored != local_head:
                raise GitError(f"could not safely abort divergent merge for {branch}")
            raise GitError(
                detail or f"could not reconcile divergent local commits on {branch}"
            )
        merged_head = _git(["rev-parse", "HEAD"], root).stdout.strip()
        local_landed = _git(
            ["merge-base", "--is-ancestor", local_head, merged_head], root
        )
        remote_landed = _git(
            ["merge-base", "--is-ancestor", remote_head, merged_head], root
        )
        clean_after = _git(["status", "--porcelain", "--untracked-files=all"], root)
        if (
            not merged_head
            or local_landed.returncode != 0
            or remote_landed.returncode != 0
            or clean_after.returncode != 0
            or clean_after.stdout.strip()
        ):
            raise GitError(f"could not verify synchronized history for {branch}")
    return _git(["rev-parse", "HEAD"], root).stdout.strip()


def create_merge_request(
    root: Path,
    *,
    title: str,
    body: str,
    source_branch: str,
    target_branch: str,
    draft: bool = False,
    remote: str = "origin",
    runner: Runner = _command,
) -> MergeRequest:
    """Open a merge request and return its web URL."""

    forge = detect_forge(root, remote)
    if forge is None:
        raise GitError("origin is not a recognized GitHub or GitLab remote")
    if forge == "github":
        args = [
            "gh",
            "pr",
            "create",
            "--title",
            title,
            "--body",
            body,
            "--head",
            source_branch,
            "--base",
            target_branch,
        ]
        if draft:
            args.append("--draft")
    else:
        args = [
            "glab",
            "mr",
            "create",
            "--yes",
            "--title",
            title,
            "--description",
            body,
            "--source-branch",
            source_branch,
            "--target-branch",
            target_branch,
        ]
        if draft:
            args.append("--draft")
    if remote != "origin":
        repo = remote_repo_web_base(remote_url(root, remote) or "", forge=forge)
        if repo is None:
            raise GitError("configured review remote has no supported repository identity")
        args.extend(["--repo", repo])
    result = runner(args, root)
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip()
        raise GitError(detail or "merge request creation failed")
    match = re.search(r"https?://[^\s]+", result.stdout + "\n" + result.stderr)
    if match is None:
        raise GitError("forge did not return a merge request URL")
    url = match.group(0).rstrip(".,)")
    number_match = re.search(r"/(?:pull|merge_requests)/(\d+)(?:\D|$)", url)
    return MergeRequest(
        url=url,
        number=number_match.group(1) if number_match else None,
        forge=forge,
        source_branch=source_branch,
        target_branch=target_branch,
        draft=draft,
    )


def find_merge_request(
    root: Path,
    *,
    source_branch: str,
    target_branch: str,
    remote: str = "origin",
    runner: Runner = _command,
) -> MergeRequest | None:
    """Find an existing review for a branch so publication survives retries."""

    forge = detect_forge(root) if remote == "origin" else detect_forge(root, remote)
    if forge == "github":
        args = [
            "gh",
            "pr",
            "list",
            "--state",
            "all",
            "--head",
            source_branch,
            "--json",
            "url,number,baseRefName,isDraft,state",
        ]
    elif forge == "gitlab":
        args = [
            "glab",
            "mr",
            "list",
            "--all",
            "--source-branch",
            source_branch,
            "--output",
            "json",
        ]
    else:
        raise GitError("origin is not a recognized GitHub or GitLab remote")
    if remote != "origin":
        repo = remote_repo_web_base(remote_url(root, remote) or "", forge=forge)
        if repo is None:
            raise GitError("configured review remote has no supported repository identity")
        args.extend(["--repo", repo])
    result = runner(args, root)
    if result.returncode != 0:
        raise GitError(
            (result.stderr or result.stdout).strip() or "review lookup failed"
        )
    try:
        rows = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise GitError("forge returned invalid review list JSON") from exc
    if not isinstance(rows, list):
        raise GitError("forge returned invalid review list JSON")
    for row in rows:
        if not isinstance(row, dict):
            continue
        base = str(row.get("baseRefName") or row.get("target_branch") or "")
        url = str(row.get("url") or row.get("web_url") or "")
        state = str(row.get("state") or "").lower()
        # This helper is an idempotent *open review* lookup.  Returning a
        # merged row makes a later repair generation accidentally reuse an
        # already-accepted review URL instead of opening its follow-up.
        if base != target_branch or not url or state not in {"open", "opened"}:
            continue
        number = row.get("number") or row.get("iid")
        return MergeRequest(
            url=url,
            number=str(number) if number is not None else None,
            forge=forge,
            source_branch=source_branch,
            target_branch=base,
            draft=bool(row.get("isDraft", row.get("draft", False))),
        )
    return None


def merge_request_snapshot(
    root: Path,
    mr: MergeRequest,
    *,
    runner: Runner = _command,
    state_only: bool = False,
) -> dict[str, object]:
    """Read the review route and state, optionally including health and discussion."""

    if runner is _command:
        deadline = time.monotonic() + 30
        def runner(args: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                return subprocess.CompletedProcess(args, 1, "", "review observation deadline exhausted")
            return _review_command(args, cwd, timeout=remaining)
    transport = runner
    host = urlsplit(mr.url).hostname
    if host:
        rate_limited = False

        def runner(args: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
            nonlocal rate_limited
            if args[:2] in (["gh", "api"], ["glab", "api"]):
                args = [*args[:2], "--hostname", host, *args[2:]]
            if rate_limited and args[:2] == ["gh", "api"]:
                return subprocess.CompletedProcess(args, 1, "", "GitHub API rate limit exceeded")
            result = transport(args, cwd)
            if result.returncode and args[:2] == ["gh", "api"]:
                detail = (result.stderr or result.stdout or "").lower()
                rate_limited = "rate limit exceeded" in detail or "secondary rate limit" in detail
            return result
    if mr.forge == "github":
        args = [
            "gh",
            "pr",
            "view",
            mr.url,
            "--json",
            "state,url,headRefName,baseRefName,mergeCommit" if state_only else
            "state,isDraft,comments,reviews,url,headRefName,baseRefName,commits,body,mergeCommit,mergeable,mergeStateStatus,reviewDecision",
        ]
    else:
        args = ["glab", "mr", "view", mr.url, "--output", "json"]
    result = runner(args, root)
    if len(result.stdout) > 4 * 1024 * 1024:
        raise GitError("forge review response exceeds bound")
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip()
        if re.search(
            r"(?:\b404\b|not found|could not resolve.*pullrequest)", detail, re.I
        ):
            raise ReviewNotFound(detail or mr.url)
        raise GitError(detail or "MR poll failed")
    try:
        raw = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise GitError("forge returned invalid MR JSON") from exc
    if not isinstance(raw, dict):
        raise GitError("forge returned invalid MR JSON")
    if mr.forge == "github":
        comments = list(raw.get("comments") or []) + list(raw.get("reviews") or [])
        match = re.match(r"https?://github\.com/([^/]+)/([^/]+)/pull/(\d+)", mr.url)
        if match and not state_only:
            inline = runner(
                [
                    "gh",
                    "api",
                    f"repos/{match.group(1)}/{match.group(2)}/pulls/{match.group(3)}/comments",
                ],
                root,
            )
            if inline.returncode == 0:
                try:
                    rows = json.loads(inline.stdout)
                    if isinstance(rows, list):
                        comments.extend(rows)
                except json.JSONDecodeError:
                    pass
        state = str(raw.get("state") or "").lower()
        target_branch = str(raw.get("baseRefName") or "").strip()
        source_branch = str(raw.get("headRefName") or "").strip()
        mergeable = str(raw.get("mergeable") or "").lower()
        merge_state = str(raw.get("mergeStateStatus") or "").lower()
    else:
        comments = list(raw.get("notes") or raw.get("discussions") or [])
        state = str(raw.get("state") or "").lower()
        if raw.get("merged_at"):
            state = "merged"
        target_branch = str(
            raw.get("target_branch") or raw.get("targetBranch") or ""
        ).strip()
        source_branch = str(
            raw.get("source_branch") or raw.get("sourceBranch") or ""
        ).strip()
        mergeable = str(raw.get("merge_status") or raw.get("mergeStatus") or "").lower()
        merge_state = str(
            raw.get("detailed_merge_status") or raw.get("detailedMergeStatus") or ""
        ).lower()
    observed_url = str(raw.get("url") or raw.get("web_url") or mr.url).strip()
    out: dict[str, object] = {
        "state": state,
        "comments": comments,
        "url": observed_url,
        "draft": raw.get("isDraft") if mr.forge == "github" else raw.get("draft", raw.get("work_in_progress")),
        "source_revision": None,
        "target_revision": None,
        "review_identity": {
            "forge": mr.forge,
            "url": mr.url,
            "number": mr.number,
            "source_branch": mr.source_branch,
            "target_branch": mr.target_branch,
        },
    }
    if mergeable in {
        "conflicting",
        "cannot_be_merged",
        "cannot_be_merged_recheck",
    } or merge_state in {"dirty", "conflict", "conflicts", "cannot_be_merged"}:
        out["mergeability"] = "conflicting"
    elif mergeable in {"mergeable", "can_be_merged"}:
        out["mergeability"] = "mergeable"
    else:
        out["mergeability"] = "unknown"
    merge_commit = (
        raw.get("mergeCommit") if mr.forge == "github" else raw.get("merge_commit_sha")
    )
    merge_sha = (
        merge_commit.get("oid") if isinstance(merge_commit, dict) else merge_commit
    )
    if isinstance(merge_sha, str) and merge_sha:
        out["merge_sha"] = merge_sha
    if state_only:
        out.update(source_branch=source_branch, target_branch=target_branch)
        return out
    description = raw.get("body") if mr.forge == "github" else raw.get("description")
    if isinstance(description, str):
        out["description"] = description
    if mr.forge == "github":
        commits = raw.get("commits")
        if (
            not isinstance(commits, list)
            or not commits
            or not isinstance(commits[-1], dict)
            or not isinstance(commits[-1].get("oid"), str)
            or not commits[-1]["oid"].strip()
        ):
            raise GitError("forge returned invalid GitHub commits JSON")
        source_revision = commits[-1]["oid"].strip()
        # gh pr view exposes at most 100 commits, not necessarily the PR tip.
        # At the pagination boundary use the PR's authoritative head SHA instead
        # of guessing from a truncated list (also works after branch deletion).
        if len(commits) >= 100:
            location = _github_location(mr.url)
            if location is None:
                raise GitError("GitHub PR head unavailable for bounded commits list")
            owner, repo, number = location
            payload, error, _ = _run_json(
                runner, ["gh", "api", f"repos/{owner}/{repo}/pulls/{number}"], root
            )
            head = payload.get("head") if isinstance(payload, Mapping) else None
            base = payload.get("base") if isinstance(payload, Mapping) else None
            revision = head.get("sha") if isinstance(head, Mapping) else None
            if (
                error
                or not isinstance(head, Mapping)
                or not isinstance(base, Mapping)
                or head.get("ref") != source_branch
                or base.get("ref") != target_branch
                or not isinstance(revision, str)
                or not re.fullmatch(r"[0-9a-f]{40}", revision)
                or (state == "merged" and (
                    payload.get("merged") is not True
                    or payload.get("merge_commit_sha") != merge_sha
                ))
            ):
                raise GitError("GitHub PR head unavailable or review changed during observation")
            source_revision = revision
    else:
        source_revision = raw.get("sha")
    diff_refs = raw.get("diff_refs")
    if not source_revision and isinstance(diff_refs, dict):
        source_revision = diff_refs.get("head_sha")
    if isinstance(source_revision, str) and source_revision:
        out["source_revision"] = source_revision
    if target_branch:
        out["target_branch"] = target_branch
    if source_branch:
        out["source_branch"] = source_branch
    if mr.forge == "github":
        _add_github_review_evidence(root, mr, raw, out, runner=runner)
    else:
        _add_gitlab_review_evidence(root, mr, raw, out, runner=runner)
    if state == "merged":
        accepted_fields = {
            "review_url": observed_url,
            "source_branch": source_branch,
            "target_branch": target_branch,
            "source_revision": out.get("source_revision"),
            "merge_sha": out.get("merge_sha"),
            "observed_target_head": out.get("target_revision"),
        }
        invalid = next(
            (
                name
                for name, value in accepted_fields.items()
                if not isinstance(value, str) or not value.strip()
            ),
            None,
        )
        merge_identity: dict[str, object]
        malformed_sha = next(
            (
                name
                for name in ("source_revision", "merge_sha", "observed_target_head")
                if not re.fullmatch(
                    r"[0-9a-f]{40}", str(accepted_fields.get(name) or "")
                )
            ),
            None,
        )
        if invalid is not None or malformed_sha is not None:
            merge_identity = {
                "available": False,
                "reason": f"accepted_{invalid or malformed_sha}_unavailable",
            }
        else:
            merge_identity = {"available": True, **accepted_fields}
        out["accepted_merge_identity"] = merge_identity
    if state in {"open", "opened"}:
        _effective_review_policy(root, out)
        # Confirm the same review and branch heads after the check reads.
        base_sha = None
        if mr.forge == "github":
            location = _github_location(mr.url)
            if location:
                owner, repo, number = location
                confirmed, error, _ = _run_json(
                    runner, ["gh", "api", f"repos/{owner}/{repo}/pulls/{number}"], root)
            else:
                confirmed, error = None, "review_identity_unavailable"
            head_row = confirmed.get("head") if isinstance(confirmed, Mapping) else None
            base_row = confirmed.get("base") if isinstance(confirmed, Mapping) else None
            head = head_row.get("sha") if isinstance(head_row, Mapping) else None
            confirmed_route = (
                confirmed.get("html_url") if isinstance(confirmed, Mapping) else None,
                head_row.get("ref") if isinstance(head_row, Mapping) else None,
                base_row.get("ref") if isinstance(base_row, Mapping) else None,
            )
            base_sha = base_row.get("sha") if isinstance(base_row, Mapping) else None
            if not isinstance(base_sha, str) or not re.fullmatch(r"[0-9a-f]{40}", base_sha):
                error = "current_target_head_unavailable"
        else:
            confirmed, error, _ = _run_json(runner, args, root)
            head = confirmed.get("sha") if isinstance(confirmed, Mapping) else None
            confirmed_route = tuple(confirmed.get(k) for k in ("web_url", "source_branch", "target_branch")) if isinstance(confirmed, Mapping) else ()
            if isinstance(raw.get("head_pipeline"), Mapping) and (
                not isinstance(confirmed, Mapping) or not isinstance(confirmed.get("head_pipeline"), Mapping)
                or confirmed["head_pipeline"].get("id") != raw["head_pipeline"].get("id")
            ):
                error = "current_pipeline_identity_changed"
        if (error or not isinstance(confirmed, Mapping)
            or str(confirmed.get("state", "")).lower() != state
            or head != out.get("source_revision")
            or not isinstance(head, str) or not re.fullmatch(r"[0-9a-f]{40}", head)
            or not re.fullmatch(r"[0-9a-f]{40}", str(out.get("target_revision") or ""))
            or confirmed_route != (observed_url, source_branch, target_branch)
            or not _confirm_open_target(root, mr, out, runner)):
            out["observation_prerequisite"] = "current_review_heads_unavailable"
        elif mr.forge == "github" and base_sha != out["target_revision"]:
            # Both branch reads agree. Teams can investigate a conflict or a
            # failed job on their PR even when GitHub lags behind the branch.
            out["reported_base_sha"] = base_sha
            if not (mr.source_branch.startswith(("feat/", "epic/")) and out.get("mergeability") == "conflicting"
                    or _linked_github_failure(out, _review_health(out), out.get("github_epic_source_runs"))):
                out.setdefault("observation_prerequisite", "github_base_revision_mismatch")
    out["review_health"] = _review_health(out)
    return out


def _confirm_open_target(root, mr, out, runner) -> bool:
    target = quote(str(out.get("target_branch")), safe="")
    if mr.forge == "github":
        location = _github_location(mr.url)
        if not location:
            return False
        owner, repo, _ = location
        args = ["gh", "api", f"repos/{owner}/{repo}/branches/{target}"]
    else:
        location = _gitlab_location(mr.url)
        if not location:
            return False
        project, _ = location
        args = ["glab", "api", f"projects/{quote(project, safe='')}/repository/branches/{target}"]
    payload, error, _ = _run_json(runner, args, root)
    return not error and _head_from_branch_payload(payload) == out.get("target_revision")


def _effective_review_policy(root: Path, out: dict[str, object]) -> None:
    from cascade.watchdog.config import ConfigError, read_mandatory_review_policy
    from cascade.workspace.integration_worktree import locate_trunk

    forge_policy = out.get("required_check_policy")
    policy = dict(forge_policy) if isinstance(forge_policy, Mapping) else {}
    known = policy.get("available") is True
    names = policy.get("required") if known else []
    policy["forge_policy"] = "known_required" if names else "known_empty" if known else "unknown"
    policy["forge_required"] = names
    try:
        project = read_mandatory_review_policy(locate_trunk(root))
    except (ConfigError, OSError):
        policy.update(available=False, project_policy="invalid",
                      reason="project_mandatory_review_policy_invalid")
    else:
        policy.update(project_policy="declared", project_required=list(project.names),
                      project_config_identity=project.config_identity,
                      required=sorted(set(names or []) | set(project.names)))
    policy["confirmed_empty"] = known and policy.get("available") is True and not policy.get("required")
    out["required_check_policy"] = policy


def _bounded_open_results(runner, root, endpoint, *, command, container=None, expected_sha=None):
    """Reject incomplete first pages rather than classify a truncated collection."""
    separator = "&" if "?" in endpoint else "?"
    payload, error, _ = _run_json(runner, [command, "api",
        f"{endpoint}{separator}per_page=100&page=1"], root)
    if error:
        return None, error
    if container and not isinstance(payload, Mapping):
        return None, "current_check_payload_malformed"
    if expected_sha and (not isinstance(payload, Mapping) or payload.get("sha") != expected_sha):
        return None, "current_status_head_unavailable"
    rows = payload.get(container) if container else payload
    if not isinstance(rows, list) or len(rows) >= 100:
        return None, "current_check_transport_incomplete"
    if container and (type(payload.get("total_count")) is not int
                      or payload["total_count"] != len(rows)):
        return None, "current_check_transport_incomplete"
    if any(not isinstance(row, Mapping) for row in rows):
        return None, "current_check_payload_malformed"
    return rows, None


def _run_json(
    runner: Runner, args: list[str], root: Path
) -> tuple[object | None, str | None, int]:
    """Run a fixed forge query and retain unavailable evidence without executing output."""

    try:
        result = runner(args, root)
    except (OSError, subprocess.TimeoutExpired):
        return None, "forge query unavailable", 1
    if result.returncode != 0:
        return (
            None,
            (result.stderr or result.stdout).strip() or "forge query failed",
            result.returncode,
        )
    if len(result.stdout) > 4 * 1024 * 1024:
        return None, "forge response exceeds bound", 0
    try:
        return json.loads(result.stdout), None, 0
    except json.JSONDecodeError:
        return None, "forge returned invalid JSON", 0


def _unavailable(reason: str) -> dict[str, object]:
    return {"available": False, "reason": " ".join(reason.split())[:160]}


_FORGE_PAGE_SIZE = 100
_FORGE_MAX_PAGES = 100


def _paged_rows(
    runner: Runner,
    root: Path,
    endpoint: str,
    *,
    command: str,
    container: str | None = None,
) -> tuple[list[object] | None, str | None]:
    """Read every forge result page or return no partial evidence."""

    rows: list[object] = []
    separator = "&" if "?" in endpoint else "?"
    for page in range(1, _FORGE_MAX_PAGES + 1):
        payload, error, _ = _run_json(
            runner,
            [
                command,
                "api",
                f"{endpoint}{separator}per_page={_FORGE_PAGE_SIZE}&page={page}",
            ],
            root,
        )
        if error:
            return None, error
        page_rows = (
            payload.get(container)
            if container and isinstance(payload, Mapping)
            else payload
        )
        if not isinstance(page_rows, list):
            return None, "forge pagination payload malformed"
        rows.extend(page_rows)
        if len(page_rows) < _FORGE_PAGE_SIZE:
            return rows, None
    return None, "forge pagination limit exceeded"


def _diagnostic_url(value: object) -> str | None:
    if not isinstance(value, str) or len(value) > 512 or any(ord(c) < 32 for c in value):
        return None
    try:
        parts = urlsplit(value)
        if parts.scheme != "https" or not parts.hostname or parts.username or parts.password:
            return None
        return urlunsplit((parts.scheme, parts.netloc, parts.path, "", ""))
    except ValueError:
        return None


def _check_state(value: object) -> str:
    raw = str(value or "unknown").lower()
    if raw in {"success", "passed", "neutral", "skipped"}:
        return "success"
    if raw in {
        "failure",
        "failed",
        "error",
        "cancelled",
        "canceled",
        "timed_out",
        "action_required",
    }:
        return "failure"
    if raw in {
        "created",
        "pending",
        "queued",
        "in_progress",
        "requested",
        "waiting",
        "waiting_for_resource",
        "preparing",
        "scheduled",
        "running",
    }:
        return "pending"
    return "unknown"


def _github_location(url: str) -> tuple[str, str, str] | None:
    match = re.fullmatch(r"https?://github\.com/([^/]+)/([^/]+)/pull/(\d+)", url)
    return match.groups() if match else None


def _head_from_branch_payload(payload: object) -> str | None:
    if not isinstance(payload, Mapping):
        return None
    commit = payload.get("commit")
    if isinstance(commit, Mapping) and isinstance(commit.get("sha"), str):
        return str(commit["sha"]).strip() or None
    obj = payload.get("object")
    if isinstance(obj, Mapping) and isinstance(obj.get("sha"), str):
        return str(obj["sha"]).strip() or None
    return None


def _github_required_names(payload: object) -> list[str] | None:
    if not isinstance(payload, Mapping):
        return None
    if "contexts" not in payload and "checks" not in payload:
        return None
    names: list[str] = []
    for key in ("contexts", "checks"):
        if key not in payload:
            continue
        values = payload[key]
        if not isinstance(values, list) or len(values) > 100:
            return None
        for item in values:
            name = item if key == "contexts" else item.get("context") if isinstance(item, Mapping) else None
            if (not isinstance(name, str) or not name or name != name.strip()
                or len(name.encode("utf-8")) > 256 or any(ord(c) < 32 for c in name)):
                return None
            if key == "checks" and "app_id" in item and (
                type(item["app_id"]) is not int or item["app_id"] < -1
            ):
                return None
            names.append(name)
    return sorted(set(names))


def _github_producer_constraints(payload) -> dict[str, int]:
    constraints = {}
    for item in payload.get("checks", []) if isinstance(payload, Mapping) else []:
        if isinstance(item, Mapping) and isinstance(item.get("context"), str):
            app = item.get("app_id")
            if type(app) is int and app > 0:
                name = item["context"]
                constraints[name] = app if constraints.get(name, app) == app else -2
    return constraints


def _github_check_results(
    check_payload: object,
    status_payload: object,
    *,
    source_head: str,
    target_head: str | None,
    current: bool = False,
) -> dict[str, object]:
    rows: dict[str, dict[str, object]] = {}
    if not isinstance(check_payload, Mapping) or not isinstance(
        status_payload, Mapping
    ):
        return _unavailable("check_results_unavailable")
    check_runs = check_payload.get("check_runs")
    statuses = status_payload.get("statuses")
    if not isinstance(check_runs, list) or not isinstance(statuses, list):
        return _unavailable("check_results_malformed")
    for item in [*check_runs, *statuses]:
        if not isinstance(item, Mapping):
            continue
        name = item.get("name") or item.get("context")
        if not isinstance(name, str) or not name:
            if current:
                return _unavailable("current_check_payload_malformed")
            continue
        generation = item.get("id") or item.get("external_id") or item.get("updated_at")
        is_run = "name" in item
        producer = item.get("app") if is_run else item.get("creator")
        producer_id = producer.get("id") if isinstance(producer, Mapping) else None
        if current and (
            not isinstance(name, str) or not name or len(name.encode("utf-8")) > 256
            or type(item.get("id")) is not int or item["id"] <= 0
            or type(producer_id) is not int or producer_id <= 0
            or (is_run and not isinstance(item.get("head_sha"), str))
        ):
            return _unavailable("current_check_identity_unavailable")
        conclusion = str(
            item.get("conclusion")
            or item.get("state")
            or item.get("status")
            or "unknown"
        ).lower()
        status = _check_state(conclusion)
        order = str(
            item.get("completed_at")
            or item.get("started_at")
            or item.get("updated_at")
            or ""
        )
        numeric = generation if isinstance(generation, int) else -1
        # Forge health also accepts skipped and neutral. Restoration needs
        # a terminal run conclusion or a commit status from its own field.
        passed = (
            item.get("status") == "completed" and item.get("conclusion") in ("success", "passed")
            if is_run else item.get("state") == "success"
        )
        candidate = {
            "status": status,
            **({"actual_pass": passed} if current else {}),
            "generation": generation,
            "source_head": str(item.get("head_sha") or source_head),
            "observed_at": order or None,
            "identity": {
                "name": name,
                "app_id": (
                    item.get("app", {}).get("id")
                    if isinstance(item.get("app"), Mapping)
                    else None
                ),
            },
            "_order": (order, numeric),
            **({"binding": "source", "details_url": _diagnostic_url(item.get("details_url") or item.get("target_url")), "identity": {
                 "name": name, "producer": "github_app" if is_run else "github_status_creator",
                 "producer_id": producer_id, "run_id": generation,
                 "app_id": producer_id if is_run else None,
            }} if current else {}),
        }
        if current and name in rows:
            # The latest-only endpoint must identify one unambiguous check per name.
            return _unavailable("ambiguous_current_check_name_or_producer")
        if name not in rows or candidate["_order"] >= rows[name]["_order"]:
            rows[name] = candidate
    normalized = {
        name: {key: value for key, value in row.items() if key != "_order"}
        for name, row in sorted(rows.items())
    }
    return {
        "available": True,
        "source_head": source_head,
        "target_head": target_head,
        "statuses": {name: row["status"] for name, row in normalized.items()},
        "checks": normalized,
    }


def _post_merge_ci(
    *,
    merge_sha: object,
    target_head: str | None,
    policy: Mapping[str, object],
    results: Mapping[str, object],
) -> dict[str, object]:
    """Classify CI for the exact forge-accepted object, independently of source CI."""

    base: dict[str, object] = {
        "merge_sha": merge_sha if isinstance(merge_sha, str) else None,
        "observed_target_sha": target_head,
        "required_check_policy": dict(policy),
        "required_check_results": dict(results),
    }
    if not isinstance(merge_sha, str) or not re.fullmatch(r"[0-9a-f]{40}", merge_sha):
        return {**base, "state": "unknown", "reason": "merge_identity_unavailable"}
    if not target_head or not re.fullmatch(r"[0-9a-f]{40}", target_head):
        return {**base, "state": "unknown", "reason": "target_identity_unavailable"}
    if policy.get("available") is not True:
        return {
            **base,
            "state": "unknown",
            "reason": "required_check_policy_unavailable",
        }
    if results.get("available") is not True or results.get("source_head") != merge_sha:
        return {
            **base,
            "state": "unknown",
            "reason": "required_check_results_unavailable",
        }
    required = policy.get("required")
    statuses = results.get("statuses")
    checks = results.get("checks")
    if (
        not isinstance(required, list)
        or not isinstance(statuses, Mapping)
        or not isinstance(checks, Mapping)
    ):
        return {**base, "state": "unknown", "reason": "check_evidence_malformed"}
    missing = [name for name in required if name not in statuses]
    if missing:
        return {
            **base,
            "state": "pending",
            "checks": missing,
            "reason": "required_checks_missing",
        }
    if any(
        not isinstance(checks.get(name), Mapping)
        or checks[name].get("source_head") != merge_sha
        or checks[name].get("generation") is None
        or checks[name].get("generation") == ""
        or isinstance(checks[name].get("generation"), bool)
        for name in required
    ):
        return {**base, "state": "unknown", "reason": "check_identity_unavailable"}
    failed = [name for name in required if statuses.get(name) == "failure"]
    if failed:
        return {**base, "state": "red", "checks": failed}
    pending = [name for name in required if statuses.get(name) != "success"]
    if pending:
        return {**base, "state": "pending", "checks": pending}
    return {**base, "state": "green", "checks": required}


def _github_feedback(raw: Mapping[str, object], comments: object) -> dict[str, object]:
    reviews = raw.get("reviews")
    if not isinstance(reviews, list):
        return _unavailable("review_feedback_malformed")
    latest: dict[str, Mapping[str, object]] = {}
    for review in reviews:
        if not isinstance(review, Mapping):
            continue
        author = review.get("author")
        login = author.get("login") if isinstance(author, Mapping) else author
        if isinstance(login, str) and login:
            latest[login] = review
    approvals = sorted(
        login
        for login, review in latest.items()
        if str(review.get("state") or "").upper() == "APPROVED"
    )
    changes = sorted(
        login
        for login, review in latest.items()
        if str(review.get("state") or "").upper() == "CHANGES_REQUESTED"
    )
    actionable_feedback = [
        {
            "id": latest[login].get("id"),
            "reviewer": login,
            "submitted_at": latest[login].get("submittedAt")
            or latest[login].get("submitted_at"),
        }
        for login in changes
    ]
    decision = str(raw.get("reviewDecision") or "").lower() or "unknown"
    approval_heads = {
        head
        for review in latest.values()
        if str(review.get("state") or "").upper() == "APPROVED"
        for head in [_review_commit_sha(review)]
        if head is not None
    }
    return {
        "available": True,
        "approval_state": "approved"
        if decision == "approved"
        else "changes_requested"
        if changes
        else "waiting",
        "decision": decision,
        "approvals": approvals,
        "approval_source_head": (
            next(iter(approval_heads)) if len(approval_heads) == 1 else None
        ),
        "actionable": bool(changes),
        "actionable_reviewers": changes,
        "actionable_feedback": actionable_feedback,
    }


def _review_commit_sha(review: Mapping[str, object]) -> str | None:
    """Read a forge-supplied approval revision without inventing a binding."""

    commit = review.get("commit")
    candidates = [
        commit.get("oid") if isinstance(commit, Mapping) else None,
        commit.get("sha") if isinstance(commit, Mapping) else None,
        review.get("commit_id"),
        review.get("commitId"),
        review.get("head_sha"),
    ]
    return next(
        (
            value
            for value in candidates
            if isinstance(value, str)
            and re.fullmatch(r"[0-9a-f]{40}", value) is not None
        ),
        None,
    )


def _github_pair_runs(rows, mr: MergeRequest, source: str, target: str | None, *, source_only=False) -> list[int]:
    """Match this PR, both branch names and the source. Allow older bases only for investigation."""
    location = _github_location(mr.url)
    if not location or not target:
        return []
    owner, repo, number = location
    url = f"https://api.github.com/repos/{owner}/{repo}/pulls/{number}"
    matched = []
    for row in rows:
        links = row.get("pull_requests")
        if (not isinstance(links, list) or row.get("head_sha") != source
                or type(row.get("id")) is not int):
            continue
        for link in links:
            if not isinstance(link, Mapping) or link.get("url") != url or link.get("number") != int(number):
                continue
            head, base = link.get("head"), link.get("base")
            if (isinstance(head, Mapping) and isinstance(base, Mapping)
                    and (head.get("ref"), head.get("sha")) == (mr.source_branch, source)
                    and base.get("ref") == mr.target_branch
                    and (base.get("sha") == target or source_only and isinstance(base.get("sha"), str)
                         and re.fullmatch(r"[0-9a-f]{40}", base["sha"]))):
                matched.append(row["id"])
                break
    return matched


def _feature_integration(mr: MergeRequest) -> bool:
    """An integration branch gets its next CI result on the parent PR."""
    return mr.source_branch.startswith("feat/") and mr.target_branch.startswith(("epic/", "feat/"))


def _github_pr_checks(rows, mr, source, target, root, runner):
    """Disambiguate a push and a PR run of the same Actions workflow on one SHA."""
    if any(not isinstance(row, Mapping) or not isinstance(row.get("name"), str)
           or not isinstance(row.get("app"), Mapping) or type(row["app"].get("id")) is not int
           for row in rows):
        return rows
    names = [row["name"] for row in rows]
    if len(names) == len(set(names)) or not any(row.get("check_suite") for row in rows):
        return rows
    location = _github_location(mr.url)
    if not location:
        return rows
    owner, repo, number = location
    payload, error, _ = _run_json(runner, [
        "gh", "api", f"repos/{owner}/{repo}/actions/runs?head_sha={source}&per_page=100",
    ], root)
    if error or not isinstance(payload, Mapping) or not isinstance(payload.get("workflow_runs"), list):
        return rows
    runs = {}
    for run in payload["workflow_runs"]:
        if not isinstance(run, Mapping) or run.get("head_sha") != source:
            continue
        suite = run.get("check_suite_id")
        if type(suite) is not int or suite in runs:
            return rows
        runs[suite] = run

    linked = set(_github_pair_runs(rows, mr, source, target))
    selected = []
    for name in dict.fromkeys(names):
        matches = [row for row in rows if row["name"] == name]
        if len(matches) == 1:
            selected.extend(matches)
            continue
        workflow = None
        candidates = []
        for row in matches:
            suite = row.get("check_suite")
            suite_id = suite.get("id") if isinstance(suite, Mapping) else None
            run = runs.get(suite_id) if type(suite_id) is int else None
            if (not run or type(run.get("workflow_id")) is not int or run["workflow_id"] <= 0
                    or row.get("head_sha") != source):
                return rows
            identity = row["app"]["id"], run["workflow_id"]
            if workflow is not None and workflow != identity:
                return rows
            workflow = identity
            if run.get("event") == "push":
                continue
            links = run.get("pull_requests")
            if (run.get("event") != "pull_request" or row.get("id") not in linked
                    or not isinstance(links, list)
                    or not any(isinstance(pr, Mapping) and pr.get("number") == int(number) for pr in links)):
                return rows
            candidates.append((row, run))
        if not candidates:
            return rows
        if len(candidates) > 1:
            # Reopening creates a new workflow run. Completion timestamps
            # and check IDs cannot order runs (an older job may finish last).
            executions = {}
            for _, run in candidates:
                run_id, ordinal, attempt = (run.get(k) for k in ("id", "run_number", "run_attempt"))
                if any(type(n) is not int or n <= 0 for n in (run_id, ordinal, attempt)):
                    return rows
                if executions.setdefault(ordinal, run_id) != run_id:
                    return rows
            if (len(set(executions.values())) != len(executions)
                    or len({(r["id"], r["run_attempt"]) for _, r in candidates}) != len(candidates)):
                return rows
            candidates.sort(key=lambda entry: (entry[1]["run_number"], entry[1]["run_attempt"]))
        selected.append(candidates[-1][0])
    return selected


def _add_github_review_evidence(
    root: Path,
    mr: MergeRequest,
    raw: Mapping[str, object],
    out: dict[str, object],
    *,
    runner: Runner,
) -> None:
    location = _github_location(mr.url)
    source_head = out.get("source_revision")
    if location is None or not isinstance(source_head, str):
        out["required_check_policy"] = _unavailable("review_identity_unavailable")
        out["required_check_results"] = _unavailable("review_identity_unavailable")
        out["review_feedback"] = _unavailable("review_identity_unavailable")
        return
    owner, repo, _number = location
    if mr.number and str(mr.number) != _number:
        out["observation_prerequisite"] = "review_number_mismatch"
    target_branch = str(out.get("target_branch") or mr.target_branch)
    target_path = quote(target_branch, safe="")
    branch, branch_error, _ = _run_json(
        runner, ["gh", "api", f"repos/{owner}/{repo}/branches/{target_path}"], root
    )
    target_head = _head_from_branch_payload(branch)
    if target_head:
        out["target_revision"] = target_head
    elif (out.get("state") == "merged" and target_branch.startswith("feat/")
          and "HTTP 404" in (branch_error or "")):
        out["target_branch_missing"] = True
    policy_payload, policy_error, policy_code = _run_json(
        runner,
        [
            "gh",
            "api",
            f"repos/{owner}/{repo}/branches/{target_path}/protection/required_status_checks",
        ],
        root,
    )
    required = _github_required_names(policy_payload)
    if required is not None:
        policy: dict[str, object] = {
            "available": True,
            "source_head": source_head,
            "target_head": target_head,
            "required": required,
            "confirmed_empty": not required,
            "producer_constraints": _github_producer_constraints(policy_payload),
        }
    elif (
        policy_code != 0
        and policy_error
        and re.search(r"branch (?:is )?not protected", policy_error, re.I)
    ):
        policy = {
            "available": True,
            "source_head": source_head,
            "target_head": target_head,
            "required": [],
            "confirmed_empty": True,
        }
    else:
        policy = _unavailable(policy_error or "required_check_policy_malformed")
        policy.update(source_head=source_head, target_head=target_head)
    if branch_error or not target_head:
        policy = _unavailable(branch_error or "target_head_unavailable")
        policy.update(source_head=source_head, target_head=None)
    out["required_check_policy"] = policy
    current = out.get("state") in {"open", "opened"}
    if current:
        check_rows, check_error = _bounded_open_results(
            runner, root, f"repos/{owner}/{repo}/commits/{source_head}/check-runs?filter=latest",
            command="gh", container="check_runs")
        status_rows, status_error = _bounded_open_results(
            runner, root, f"repos/{owner}/{repo}/commits/{source_head}/status",
            command="gh", container="statuses", expected_sha=source_head)
        check_payload, status_payload = {"check_runs": check_rows}, {"statuses": status_rows}
    else:
        check_payload, check_error, _ = _run_json(
            runner, ["gh", "api", f"repos/{owner}/{repo}/commits/{source_head}/check-runs"], root)
        status_payload, status_error, _ = _run_json(
            runner, ["gh", "api", f"repos/{owner}/{repo}/commits/{source_head}/status"], root)
    results = _github_check_results(
        check_payload, status_payload, source_head=source_head, target_head=target_head,
        current=current,
    )
    if (current and not check_error and not status_error
            and results.get("reason") == "ambiguous_current_check_name_or_producer"):
        selected = _github_pr_checks(check_rows, mr, source_head, target_head, root, runner)
        results = _github_check_results(
            {"check_runs": selected}, status_payload, source_head=source_head,
            target_head=target_head, current=True,
        )
    if check_error or status_error:
        results = _unavailable(
            check_error or status_error or "check_results_unavailable"
        )
        results.update(source_head=source_head, target_head=target_head)
    if current and results.get("available") and check_rows:
        out["github_pair_runs"] = _github_pair_runs(check_rows, mr, source_head, target_head)
        if mr.source_branch.startswith("epic/"):
            out["github_epic_source_runs"] = _github_pair_runs(
                check_rows, mr, source_head, target_head, source_only=True,
            )
    out["required_check_results"] = results
    feedback = _github_feedback(raw, out.get("comments"))
    # The local operator may confirm a delivered revision only when the forge
    # positively reports an unprotected target and no required review decision.
    feedback["operator_delivery_approval_allowed"] = (
        isinstance(branch, Mapping) and branch.get("protected") is False
        and "reviewDecision" in raw and raw["reviewDecision"] in (None, "")
        and feedback.get("available") is True and feedback.get("actionable") is False
        and not feedback.get("approvals")
    )
    out["review_feedback"] = feedback
    if str(out.get("state") or "") != "merged":
        return
    _effective_review_policy(root, out)
    if _feature_integration(mr):
        return
    policy = out["required_check_policy"]
    merge_sha = out.get("merge_sha")
    if not isinstance(merge_sha, str):
        out["post_merge_ci"] = _post_merge_ci(
            merge_sha=merge_sha,
            target_head=target_head,
            policy=policy,
            results=_unavailable("merge_identity_unavailable"),
        )
        return
    check_rows, exact_check_error = _paged_rows(
        runner,
        root,
        f"repos/{owner}/{repo}/commits/{merge_sha}/check-runs",
        command="gh",
        container="check_runs",
    )
    status_rows, exact_status_error = _paged_rows(
        runner,
        root,
        f"repos/{owner}/{repo}/commits/{merge_sha}/status",
        command="gh",
        container="statuses",
    )
    if exact_check_error or exact_status_error:
        exact_results: dict[str, object] = {
            **_unavailable(
                exact_check_error
                or exact_status_error
                or "post_merge_check_results_unavailable"
            ),
            "source_head": merge_sha,
            "target_head": target_head,
        }
    else:
        exact_results = _github_check_results(
            {"check_runs": check_rows},
            {"statuses": status_rows},
            source_head=merge_sha,
            target_head=target_head,
        )
    confirmed_branch, confirmed_error, _ = _run_json(
        runner, ["gh", "api", f"repos/{owner}/{repo}/branches/{target_path}"], root
    )
    confirmed_target = _head_from_branch_payload(confirmed_branch)
    if confirmed_target:
        out["target_revision"] = confirmed_target
    if confirmed_error or confirmed_target != target_head:
        exact_results = {
            **_unavailable(confirmed_error or "target_identity_changed"),
            "source_head": merge_sha,
            "target_head": confirmed_target,
        }
    exact_policy = dict(policy)
    exact_policy["source_head"] = merge_sha
    exact_policy["target_head"] = confirmed_target
    out["post_merge_ci"] = _post_merge_ci(
        merge_sha=merge_sha,
        target_head=confirmed_target,
        policy=exact_policy,
        results=exact_results,
    )


def _gitlab_location(url: str) -> tuple[str, str] | None:
    match = re.fullmatch(r"https?://[^/]+/(.+)/-/merge_requests/(\d+)", url)
    return match.groups() if match else None


def _add_gitlab_review_evidence(
    root: Path,
    mr: MergeRequest,
    raw: Mapping[str, object],
    out: dict[str, object],
    *,
    runner: Runner,
) -> None:
    location = _gitlab_location(mr.url)
    source_head = out.get("source_revision")
    if location is None or not isinstance(source_head, str):
        for key in (
            "required_check_policy",
            "required_check_results",
            "review_feedback",
        ):
            out[key] = _unavailable("review_identity_unavailable")
        return
    project, iid = location
    if mr.number and str(mr.number) != iid:
        out["observation_prerequisite"] = "review_number_mismatch"
    project_id = quote(project, safe="")
    target_branch = str(out.get("target_branch") or mr.target_branch)
    branch, branch_error, _ = _run_json(
        runner,
        [
            "glab",
            "api",
            f"projects/{project_id}/repository/branches/{quote(target_branch, safe='')}",
        ],
        root,
    )
    target_head = _head_from_branch_payload(branch)
    if target_head:
        out["target_revision"] = target_head
    project_payload, project_error, _ = _run_json(
        runner, ["glab", "api", f"projects/{project_id}"], root
    )
    if (
        isinstance(project_payload, Mapping)
        and isinstance(
            project_payload.get("only_allow_merge_if_pipeline_succeeds"), bool
        )
        and target_head
    ):
        required = (
            ["pipeline"]
            if project_payload["only_allow_merge_if_pipeline_succeeds"]
            else []
        )
        out["required_check_policy"] = {
            "available": True,
            "source_head": source_head,
            "target_head": target_head,
            "required": required,
            "confirmed_empty": not required,
        }
    else:
        out["required_check_policy"] = {
            **_unavailable(
                branch_error or project_error or "required_check_policy_malformed"
            ),
            "source_head": source_head,
            "target_head": target_head,
        }
    current = out.get("state") in {"open", "opened"}
    if current:
        pipelines, pipeline_error = _bounded_open_results(
            runner, root, f"projects/{project_id}/merge_requests/{iid}/pipelines", command="glab")
        if pipelines is not None and any(
            type(item.get("id")) is not int or item["id"] <= 0
            or not isinstance(item.get("sha"), str) for item in pipelines
        ):
            pipelines, pipeline_error = None, "current_pipeline_identity_unavailable"
    else:
        pipelines, pipeline_error, _ = _run_json(
            runner, ["glab", "api", f"projects/{project_id}/merge_requests/{iid}/pipelines"], root)
    matching = (
        [
            item
            for item in pipelines
            if isinstance(item, Mapping) and item.get("sha") == source_head
        ]
        if isinstance(pipelines, list)
        else []
    )
    if current and matching:
        head_pipeline = raw.get("head_pipeline")
        if isinstance(head_pipeline, Mapping):
            matching = [item for item in matching if item.get("id") == head_pipeline.get("id")]
            if len(matching) != 1:
                pipeline_error = "current_pipeline_identity_unavailable"
        elif len(matching) != 1:
            pipeline_error = "ambiguous_current_pipeline_identity"
    matching.sort(
        key=lambda item: (
            "" if current else str(item.get("updated_at") or item.get("created_at") or ""),
            int(item.get("id") or 0),
        )
    )
    jobs_error = None
    if pipeline_error:
        results = {
            **_unavailable(pipeline_error),
            "source_head": source_head,
            "target_head": target_head,
        }
    elif matching:
        latest = matching[-1]
        raw_status = str(latest.get("status") or "unknown").lower()
        status = (
            "success"
            if raw_status in {"success", "passed"}
            else "failure"
            if raw_status in {"failed", "failure", "canceled", "cancelled"}
            else "pending"
            if raw_status
            in {
                "created",
                "pending",
                "running",
                "waiting_for_resource",
                "preparing",
                "scheduled",
            }
            else "unknown"
        )
        pipeline_id = latest.get("id")
        if current:
            jobs, jobs_error = _bounded_open_results(
                runner, root, f"projects/{project_id}/pipelines/{pipeline_id}/jobs?include_retried=false", command="glab")
        else:
            jobs, jobs_error, _ = _run_json(
                runner, ["glab", "api", f"projects/{project_id}/pipelines/{pipeline_id}/jobs"], root)
        checks: dict[str, dict[str, object]] = {
            "pipeline": {
                "status": status,
                "actual_pass": latest.get("status") in ("success", "passed"),
                "generation": pipeline_id,
                "source_head": source_head,
                "observed_at": latest.get("updated_at") or latest.get("created_at"),
                **({"binding": "source", "details_url": _diagnostic_url(latest.get("web_url")), "identity": {
                    "name": "pipeline", "producer": project, "pipeline_id": pipeline_id,
                }} if current else {}),
            }
        }
        if jobs_error is None and isinstance(jobs, list):
            for job in jobs:
                if not isinstance(job, Mapping) or not isinstance(job.get("name"), str) or not job.get("name"):
                    if current:
                        jobs_error = "current_job_payload_malformed"
                        break
                    continue
                if current and (job["name"] in checks or type(job.get("id")) is not int
                                or job["id"] <= 0 or not isinstance(job.get("stage"), str)
                                or not job["stage"]):
                    jobs_error = "ambiguous_or_unavailable_current_job_identity"
                    break
                job_status = str(job.get("status") or "unknown").lower()
                normalized_status = (
                    "success"
                    if job_status in {"success", "passed", "skipped"}
                    else "failure"
                    if job_status in {"failed", "failure", "canceled", "cancelled"}
                    else "pending"
                    if job_status
                    in {
                        "created",
                        "pending",
                        "running",
                        "waiting_for_resource",
                        "preparing",
                        "scheduled",
                    }
                    else "unknown"
                )
                checks[str(job["name"])] = {
                    "status": normalized_status,
                    "actual_pass": job.get("status") in ("success", "passed"),
                    "generation": {"pipeline_id": pipeline_id, "job_id": job.get("id")},
                    "source_head": source_head,
                    "observed_at": job.get("finished_at") or job.get("started_at"),
                    **({"binding": "source", "details_url": _diagnostic_url(job.get("web_url")), "identity": {
                        "name": str(job["name"]), "producer": project,
                        "stage": job.get("stage"), "pipeline_id": pipeline_id, "job_id": job.get("id"),
                    }} if current else {}),
                }
        results = {
            "available": True,
            "source_head": source_head,
            "target_head": target_head,
            "statuses": {name: check["status"] for name, check in checks.items()},
            "checks": checks,
        }
    else:
        results = {
            "available": True,
            "source_head": source_head,
            "target_head": target_head,
            "statuses": {},
            "checks": {},
        }
    if current and matching and jobs_error:
        results = _unavailable(jobs_error)
    if current and not matching and pipelines:
        results = _unavailable("current_source_pipeline_unavailable")
    out["required_check_results"] = results
    if str(out.get("state") or "") == "merged" and _feature_integration(mr):
        _effective_review_policy(root, out)
    elif str(out.get("state") or "") == "merged":
        merge_sha = out.get("merge_sha")
        exact_results: dict[str, object]
        if not isinstance(merge_sha, str):
            exact_results = _unavailable("merge_identity_unavailable")
        else:
            exact_pipelines, exact_pipeline_error = _paged_rows(
                runner,
                root,
                f"projects/{project_id}/pipelines?sha={quote(merge_sha, safe='')}",
                command="glab",
            )
            exact_matching = [
                item
                for item in (exact_pipelines or [])
                if isinstance(item, Mapping) and item.get("sha") == merge_sha
            ]
            exact_matching.sort(
                key=lambda item: (
                    str(item.get("updated_at") or item.get("created_at") or ""),
                    int(item.get("id") or 0),
                )
            )
            if exact_pipeline_error:
                exact_results = _unavailable(exact_pipeline_error)
            elif not exact_matching:
                exact_results = {
                    "available": True,
                    "source_head": merge_sha,
                    "target_head": target_head,
                    "statuses": {},
                    "checks": {},
                }
            else:
                latest = exact_matching[-1]
                pipeline_id = latest.get("id")
                exact_jobs, exact_jobs_error = _paged_rows(
                    runner,
                    root,
                    f"projects/{project_id}/pipelines/{pipeline_id}/jobs",
                    command="glab",
                )
                if exact_jobs_error:
                    exact_results = _unavailable(exact_jobs_error)
                else:
                    pipeline_status = _check_state(latest.get("status"))
                    exact_checks: dict[str, dict[str, object]] = {
                        "pipeline": {
                            "status": pipeline_status,
                            "generation": pipeline_id,
                            "source_head": merge_sha,
                            "observed_at": latest.get("updated_at")
                            or latest.get("created_at"),
                            "identity": {
                                "name": "pipeline",
                                "pipeline_id": pipeline_id,
                            },
                        }
                    }
                    for job in exact_jobs or []:
                        if not isinstance(job, Mapping) or not isinstance(
                            job.get("name"), str
                        ):
                            continue
                        name = str(job["name"])
                        candidate = {
                            "status": _check_state(job.get("status")),
                            "generation": {
                                "pipeline_id": pipeline_id,
                                "job_id": job.get("id"),
                            },
                            "source_head": merge_sha,
                            "observed_at": job.get("finished_at")
                            or job.get("started_at"),
                            "identity": {
                                "name": name,
                                "pipeline_id": pipeline_id,
                                "job_id": job.get("id"),
                            },
                        }
                        previous = exact_checks.get(name)
                        if previous is None or str(
                            candidate["observed_at"] or ""
                        ) >= str(previous.get("observed_at") or ""):
                            exact_checks[name] = candidate
                    exact_results = {
                        "available": True,
                        "source_head": merge_sha,
                        "target_head": target_head,
                        "statuses": {
                            name: check["status"]
                            for name, check in exact_checks.items()
                        },
                        "checks": exact_checks,
                    }
            exact_results.update(source_head=merge_sha, target_head=target_head)
        confirmed_branch, confirmed_error, _ = _run_json(
            runner,
            [
                "glab",
                "api",
                f"projects/{project_id}/repository/branches/{quote(target_branch, safe='')}",
            ],
            root,
        )
        confirmed_target = _head_from_branch_payload(confirmed_branch)
        if confirmed_target:
            out["target_revision"] = confirmed_target
        if confirmed_error or confirmed_target != target_head:
            exact_results = {
                **_unavailable(confirmed_error or "target_identity_changed"),
                "source_head": merge_sha,
                "target_head": confirmed_target,
            }
        _effective_review_policy(root, out)
        policy_raw = out.get("required_check_policy")
        policy = (
            dict(policy_raw)
            if isinstance(policy_raw, Mapping)
            else _unavailable("required_check_policy_unavailable")
        )
        policy["source_head"] = merge_sha
        policy["target_head"] = confirmed_target
        out["post_merge_ci"] = _post_merge_ci(
            merge_sha=merge_sha,
            target_head=confirmed_target,
            policy=policy,
            results=exact_results,
        )
    approvals, approval_error, _ = _run_json(
        runner,
        ["glab", "api", f"projects/{project_id}/merge_requests/{iid}/approval_state"],
        root,
    )
    if isinstance(approvals, Mapping):
        rules = approvals.get("rules")
        rules = rules if isinstance(rules, list) else []
        approved = (
            all(
                bool(rule.get("approved"))
                for rule in rules
                if isinstance(rule, Mapping)
            )
            if rules
            else True
        )
        notes = out.get("comments")
        actionable = (
            [
                note
                for note in notes
                if isinstance(note, Mapping)
                and note.get("resolvable") is True
                and note.get("resolved") is not True
            ]
            if isinstance(notes, list)
            else []
        )
        out["review_feedback"] = {
            "available": True,
            "approval_state": "approved" if approved else "waiting",
            "approval_source_head": (
                approvals.get("sha")
                if isinstance(approvals.get("sha"), str)
                else approvals.get("head_sha")
            ),
            "actionable": bool(actionable),
            "actionable_feedback": actionable,
            "rules": rules,
        }
    else:
        out["review_feedback"] = _unavailable(
            approval_error or "review_feedback_malformed"
        )


def _linked_github_failure(snapshot, health, runs) -> bool:
    """A failed PR job is a reason to investigate, never proof of a passing merge."""
    if not runs or health.get("state") != "failed":
        return False
    rows = snapshot["required_check_results"]["checks"]
    return all(rows[name]["identity"]["producer"] == "github_app" and rows[name]["generation"] in runs
               for name in health["checks"])


def reconcile_review_observation(snapshot: Mapping[str, object], record: Mapping[str, object],
                                 *, intended_target: str | None = None) -> dict[str, object]:
    """Reclassify only the registered route or a proven native retarget."""
    out = dict(snapshot)
    policy = out.get("required_check_policy")
    if out.get("state") not in {"open", "opened"} or not isinstance(policy, Mapping) or "project_policy" not in policy:
        return out
    identity = out.get("review_identity")
    target = out.get("target_branch")
    if (isinstance(identity, Mapping) and out.get("url") == record.get("url")
        and out.get("source_branch") == record.get("source_branch")
        and out.get("source_revision") == record.get("source_head")
        and target == intended_target and target != record.get("target_branch")):
        out["review_identity"] = {**identity, "target_branch": target}
    # An unavailable branch during a forge outage is not evidence of movement.
    moved = (record.get("target_head") and out.get("target_revision")
             and record.get("target_head") != out.get("target_revision")
             or target and record.get("target_branch") != target
             or record.get("unproven_target_source") == out.get("source_revision"))
    if moved:
        out["unproven_target_source"] = out.get("source_revision")
    health = _review_health(out)
    # Recover a confirmed failure even if an earlier poll lost the target.
    # A source-only association is sufficient to investigate a failure.
    if _linked_github_failure(out, health, out.get("github_epic_source_runs") or out.get("github_pair_runs")):
        out["review_health"] = health
        return out
    if (out.get("unproven_target_source") and policy.get("required")
            and health.get("state") in {"green", "failed", "missing", "pending", "approval_only_wait"}):
        # After an Epic push the base can move again before acknowledgement.
        # Each observation must prove every job against the current PR pair.
        # Keep the fence for subsequent source-only or older-base responses.
        linked = out.get("github_pair_runs") or []
        rows = out["required_check_results"].get("checks") or {}
        if (linked and str(out.get("source_branch")).startswith("epic/")
                and health["state"] in {"green", "pending", "approval_only_wait"}
                and all(rows[name]["identity"]["producer"] == "github_app"
                        and rows[name]["generation"] in linked
                        and (rows[name].get("actual_pass") is True or rows[name]["status"] == "pending")
                        for name in policy["required"])):
            out["review_health"] = health
            return out
        health = {"state": "conflict_or_moving_target", "reason": "current_candidate_pair_unproven"}
    out["review_health"] = health
    return out


def _current_run_identity(name: str, row: Mapping[str, object], generation: object) -> bool:
    identity = row.get("identity")
    if not isinstance(identity, Mapping) or identity.get("name") != name or row.get("binding") != "source":
        return False
    producer = identity.get("producer")
    def positive_id(value):
        return type(value) is int and value > 0
    if not isinstance(producer, str) or not producer:
        return False
    if producer in {"github_app", "github_status_creator"}:
        return (positive_id(identity.get("producer_id")) and positive_id(generation)
                and generation == identity.get("run_id"))
    pipeline_id = identity.get("pipeline_id")
    if not positive_id(pipeline_id):
        return False
    if name == "pipeline":
        return generation == pipeline_id and positive_id(generation)
    return (isinstance(identity.get("stage"), str) and bool(identity["stage"])
            and positive_id(identity.get("job_id"))
            and generation == {"pipeline_id": pipeline_id, "job_id": identity["job_id"]})


def _review_health(snapshot: Mapping[str, object]) -> dict[str, object]:
    state = str(snapshot.get("state") or "unknown").lower()
    if state not in {"open", "opened"}:
        return {"state": "terminal", "reason": state}
    identity = snapshot.get("review_identity")
    if not isinstance(identity, Mapping) or any(
        snapshot.get(observed) != identity.get(expected)
        for observed, expected in (
            ("url", "url"),
            ("source_branch", "source_branch"),
            ("target_branch", "target_branch"),
        )
    ):
        return {
            "state": "conflict_or_moving_target",
            "reason": "review_identity_changed",
        }
    if snapshot.get("observation_prerequisite"):
        return {"state": "transient_outage", "reason": snapshot["observation_prerequisite"]}
    project_policy = snapshot.get("required_check_policy")
    if isinstance(project_policy, Mapping) and project_policy.get("project_policy") == "invalid":
        return {"state": "transient_outage", "reason": "project_mandatory_review_policy_invalid"}
    if snapshot.get("mergeability") == "conflicting":
        return {"state": "conflict_or_moving_target", "reason": "merge_conflict"}
    feedback = snapshot.get("review_feedback")
    if isinstance(feedback, Mapping) and feedback.get("actionable") is True:
        return {"state": "actionable_human_feedback", "reason": "changes_requested"}
    if snapshot.get("mergeability") == "unknown":
        return {"state": "transient_outage", "reason": "mergeability_unknown"}
    policy = snapshot.get("required_check_policy")
    results = snapshot.get("required_check_results")
    if not isinstance(policy, Mapping) or policy.get("available") is not True:
        return {
            "state": "transient_outage",
            "reason": "project_mandatory_review_policy_invalid" if isinstance(policy, Mapping) and policy.get("project_policy") == "invalid" else "required_check_policy_unavailable",
        }
    if policy.get("source_head") != snapshot.get("source_revision") or policy.get(
        "target_head"
    ) != snapshot.get("target_revision"):
        return {"state": "conflict_or_moving_target", "reason": "stale_head_pair"}
    if not isinstance(results, Mapping) or results.get("available") is not True:
        return {
            "state": "transient_outage",
            "reason": results.get("reason") if isinstance(results, Mapping) and str(results.get("reason", "")).startswith(("current_", "ambiguous_")) else "required_check_results_unavailable",
        }
    if results.get("source_head") != snapshot.get("source_revision"):
        return {
            "state": "conflict_or_moving_target",
            "reason": "stale_check_generation",
        }
    required = policy.get("required")
    statuses = results.get("statuses")
    if not isinstance(required, list) or not isinstance(statuses, Mapping):
        return {"state": "transient_outage", "reason": "check_evidence_malformed"}
    if any(not isinstance(name, str) or not name for name in required):
        return {"state": "transient_outage", "reason": "check_evidence_malformed"}
    if "target_head" in results and results.get("target_head") != snapshot.get("target_revision"):
        return {"state": "conflict_or_moving_target", "reason": "stale_head_pair"}
    checks = results.get("checks")
    constraints = policy.get("producer_constraints", {})
    if not isinstance(checks, Mapping) or not isinstance(constraints, Mapping):
        return {"state": "transient_outage", "reason": "check_evidence_malformed"}
    missing, invalid, failed, pending = [], [], [], []
    for name in required:
        if name not in statuses:
            missing.append(name)
            continue
        row = checks.get(name)
        generation = row.get("generation") if isinstance(row, Mapping) else None
        identity = row.get("identity") if isinstance(row, Mapping) else None
        if (not isinstance(row, Mapping) or row.get("source_head") != snapshot.get("source_revision")
            or generation is None or generation == "" or isinstance(generation, bool)
            or ("project_policy" in policy and not _current_run_identity(name, row, generation))
            or (name in constraints and (not isinstance(identity, Mapping)
                or identity.get("producer") != "github_app"
                or identity.get("producer_id") != constraints[name]))
            or not isinstance(statuses[name], str)
            or statuses[name] not in {"success", "failure", "pending"}
            or ("status" in row and row["status"] != statuses[name])):
            invalid.append(name)
        elif statuses[name] == "failure":
            failed.append(name)
        elif statuses[name] != "success":
            pending.append(name)
    if failed and "project_policy" in policy:
        return {"state": "failed", "checks": failed}
    if invalid:
        return {"state": "conflict_or_moving_target", "reason": "stale_check_generation"}
    if failed:
        return {"state": "failed", "checks": failed}
    if missing:
        return {"state": "missing", "checks": missing}
    if pending:
        return {"state": "pending", "checks": pending}
    if isinstance(feedback, Mapping) and feedback.get("approval_state") == "waiting":
        return {"state": "approval_only_wait", "reason": "approval_pending"}
    return {"state": "green", "checks": required}


def reply_to_merge_request(
    root: Path,
    mr_url: str,
    body: str,
    *,
    runner: Runner = _command,
) -> None:
    forge = detect_forge(root)
    if forge == "github":
        args = ["gh", "pr", "comment", mr_url, "--body", body]
    elif forge == "gitlab":
        args = ["glab", "mr", "note", mr_url, "--message", body]
    else:
        raise GitError("origin is not a recognized GitHub or GitLab remote")
    result = runner(args, root)
    if result.returncode != 0:
        raise GitError((result.stderr or result.stdout).strip() or "MR reply failed")


def fast_forward_trunk(
    root: Path,
    trunk: str,
    *,
    remote: str = "origin",
) -> str:
    """Fetch, prove, and safely fast-forward a completely clean product trunk."""

    from cascade.workspace.branch_synchronization import synchronize_operator_trunk

    result = synchronize_operator_trunk(
        root=root, target=trunk, remote=remote
    )
    if not result.ok or result.remote_sha is None:
        summary = result.detail or result.reason or "trunk synchronization refused"
        if result.prerequisite:
            summary = f"{summary}; {result.prerequisite}"
        raise GitError(summary)
    return result.remote_sha


_RUNTIME_PREFIXES = (
    "docs/_queue/",
    "docs/_comments/",
    "docs/_amendments/",
    "docs/_war_room/",
)


def _unsafe_tracked_changes(porcelain: str) -> list[str]:
    """Return tracked edits outside append-only/runtime sidecar directories."""

    unsafe: list[str] = []
    for line in porcelain.splitlines():
        if len(line) < 4:
            continue
        value = line[3:]
        # Rename porcelain is ``old -> new``; both paths must be runtime paths.
        paths = [part.strip().strip('"') for part in value.split(" -> ")]
        if not paths or any(not path.startswith(_RUNTIME_PREFIXES) for path in paths):
            unsafe.extend(paths or [value])
    return unsafe


def guarded_review_route(root: Path, mr: MergeRequest) -> bool:
    """Only send a registered, canonical origin review to the credentialed adapter."""
    origin = remote_url(root)
    if not origin or mr.forge not in ("github", "gitlab") or not re.fullmatch(r"[1-9]\d{0,18}", mr.number or ""):
        return False
    base = remote_repo_web_base(origin, forge=mr.forge)
    suffix = "pull" if mr.forge == "github" else "-/merge_requests"
    return bool(base and re.fullmatch(r"https://[\w.-]+/(?:[\w.-]+/)+[\w.-]+", base)
                and mr.url == f"{base}/{suffix}/{mr.number}")


GuardedMerge = Callable[[dict[str, object], bool], tuple[str, str | None]]


def conditional_merge_adapter(forge: Forge) -> GuardedMerge | None:
    """Neither forge binds the target ref and tip through merge execution."""
    return None


def submit_guarded_merge(adapter: GuardedMerge, identity: dict[str, object], *, observe: bool) -> tuple[str, str | None]:
    """Dispatch only a built-in capability that enforces the full generation."""
    return adapter(identity, observe)
