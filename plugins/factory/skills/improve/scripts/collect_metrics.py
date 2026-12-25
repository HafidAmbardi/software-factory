#!/usr/bin/env python3
"""Collect one metrics snapshot for the improvement loop.

Usage: collect_metrics.py [--repo-dir PATH] [--github OWNER/NAME] [--days N]
                          [--out-dir DIR] [--transcripts-dir DIR]
                          [--no-network] [--no-write]

Prints the snapshot (docs/reference.md, section 6) as one JSON object and
writes it to <out-dir>/<YYYY-MM-DD>.json (local date, overwriting a snapshot
from the same day). --out-dir defaults to docs/factory/metrics under the
repo. With --no-write nothing is written. --github defaults to the GitHub
slug of the origin remote. With --no-network, or without a slug, or when
`gh` fails, the pull_requests block is null and a note says why.
--transcripts-dir defaults to the Claude Code project folders of the repo
and of its git worktrees (~/.claude/projects/<slug>); when none exists the
sessions block is null. Every *.jsonl file in those folders and below them
is read, so that the transcripts of subagents count. Only transcript lines whose timestamp falls in
the window (or that carry no timestamp) are counted. Without .factory/config.json the default
alarm settings are used.

Pure functions for tests:
  summarize_pull_requests(prs, first_check_conclusions, now, days) -> dict
  summarize_transcripts(records) -> dict
  summarize_findings(text, now, days) -> dict
  compute_fingerprint(repo_dir) -> dict
  evaluate_alarms(snapshot, previous, alarms_config) -> (alarms, notes),
      a tuple of two lists of strings.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import statistics
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, Iterator, List, Optional, Tuple

GH_TIMEOUT_SECONDS = 20
GH_RETRY_SECONDS = 3
PR_LIST_LIMIT = 200
CHECK_LOOKUP_LIMIT = 100
CHECKS_OF_A_COMMIT = 50
PASSING_CONCLUSIONS = {"success", "neutral", "skipped"}
COMMITS_QUERY = """query($owner: String!, $name: String!, $number: Int!) {
  repository(owner: $owner, name: $name) {
    pullRequest(number: $number) {
      commits(first: 100) { nodes { commit { oid message statusCheckRollup { state } } } }
    }
  }
}"""
CHECKS_QUERY = """query($owner: String!, $name: String!, $oid: GitObjectID!) {
  repository(owner: $owner, name: $name) {
    object(oid: $oid) { ... on Commit { statusCheckRollup { contexts(first: %d) { nodes {
      __typename
      ... on CheckRun { conclusion steps(first: 1) { totalCount } checkSuite { app { slug } } }
      ... on StatusContext { state }
    } } } } }
  }
}""" % CHECKS_OF_A_COMMIT
CO_AUTHOR_CLAUDE = re.compile(r"^\s*co-authored-by:.*claude", re.IGNORECASE | re.MULTILINE)
REVIEW_LINE = re.compile(r"^\W*Review:\W*(\d+) rounds?\b", re.MULTILINE)
FINDINGS_FILE = "docs/factory/findings.md"
FINDING_LINE = re.compile(r"^- (\d{4}-\d{2}-\d{2}) \| (.+)$")
FINDING_SETTLED = re.compile(r" -> (?:experiment|pull request|dropped)\b.*$")
CAUGHT_BY = ("check", "review", "walkthrough", "owner", "after merge")
NOT_SAID = "not said"
SNAPSHOT_NAME = re.compile(r"^\d{4}-\d{2}-\d{2}\.json$")
GITHUB_REMOTE = re.compile(r"github\.com[:/]+([^/\s]+)/([^/\s]+?)(?:\.git)?/?$")
DEFAULT_ALARMS: Dict[str, float] = {
    "min_prs": 10,
    "first_pass_ci_rate_min": 0.7,
    "revert_rate_max": 0.05,
    "relative_drop": 0.2,
}
FINGERPRINT_ROOT_FILES = (
    "AGENTS.md",
    "CLAUDE.md",
    "CODING_STANDARDS.md",
    ".factory/config.json",
    "toolbox.json",
    ".claude-plugin/marketplace.json",
)
WORKTREE_FOLDER_MARK = "--claude-worktrees-"
FINGERPRINT_SKIP_NAMES = {"settings.local.json", ".DS_Store"}
FINGERPRINT_SKIP_DIRS = {"__pycache__"}
NOT_TYPED_FLAGS = ("isMeta", "isSidechain", "isCompactSummary")
INJECTED_PREFIXES = ("[Request interrupted", "<task-notification")
TOKEN_FIELDS = (
    ("input_tokens", "input_tokens"),
    ("output_tokens", "output_tokens"),
    ("cache_read_input_tokens", "cache_read_tokens"),
    ("cache_creation_input_tokens", "cache_creation_tokens"),
)


class _GhError(Exception):
    pass


class _RateLimited(_GhError):
    pass


def run_gh(args: List[str]) -> Any:
    try:
        return run_gh_once(args)
    except _RateLimited:
        raise
    except _GhError:
        time.sleep(GH_RETRY_SECONDS)
        return run_gh_once(args)


def run_gh_once(args: List[str]) -> Any:
    try:
        completed = subprocess.run(
            ["gh", *args],
            capture_output=True,
            text=True,
            timeout=GH_TIMEOUT_SECONDS,
        )
    except FileNotFoundError as exc:
        raise _GhError("gh is not installed") from exc
    except subprocess.TimeoutExpired as exc:
        raise _GhError("gh timed out") from exc
    except OSError as exc:
        raise _GhError("gh could not be started") from exc
    if completed.returncode != 0 and "rate limit" in completed.stderr.lower():
        raise _RateLimited("the hourly limit of GitHub calls is used up")
    if completed.returncode != 0:
        raise _GhError("gh exited with status %d" % completed.returncode)
    try:
        return json.loads(completed.stdout)
    except ValueError as exc:
        raise _GhError("gh returned output that is not JSON") from exc


def iso_utc(moment: dt.datetime) -> str:
    return as_utc(moment).replace(microsecond=0).strftime("%Y-%m-%dT%H:%M:%SZ")


def as_utc(moment: dt.datetime) -> dt.datetime:
    if moment.tzinfo is None:
        return moment.replace(tzinfo=dt.timezone.utc)
    return moment.astimezone(dt.timezone.utc)


def parse_time(value: Any) -> Optional[dt.datetime]:
    if not isinstance(value, str) or not value:
        return None
    text = value.strip()
    if text.endswith("Z") or text.endswith("z"):
        text = text[:-1] + "+00:00"
    match = re.match(r"^(.*T\d{2}:\d{2}:\d{2})(\.\d+)?(.*)$", text)
    if match and match.group(2):
        text = match.group(1) + match.group(2)[:7].ljust(7, "0") + match.group(3)
    try:
        return as_utc(dt.datetime.fromisoformat(text))
    except ValueError:
        return None


def rate(numerator: int, denominator: int) -> Optional[float]:
    if denominator == 0:
        return None
    return round(numerator / denominator, 4)


def is_agent_pr(pr: Dict[str, Any]) -> Optional[bool]:
    labels = pr.get("labels") if isinstance(pr.get("labels"), list) else []
    for label in labels:
        name = label.get("name") if isinstance(label, dict) else label
        if isinstance(name, str) and name.strip().lower() == "agent":
            return True
    commits = pr.get("commits")
    if not commits:
        return None
    return any(CO_AUTHOR_CLAUDE.search(commit["message"]) for commit in commits)


def is_revert_pr(pr: Dict[str, Any]) -> bool:
    title = pr.get("title")
    body = pr.get("body")
    if isinstance(title, str) and title.startswith("Revert"):
        return True
    return isinstance(body, str) and "This reverts commit" in body


def first_pass(conclusions: Optional[List[Any]]) -> Optional[bool]:
    if not conclusions:
        return None
    return all(isinstance(c, str) and c.lower() in PASSING_CONCLUSIONS for c in conclusions)


def int_value(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        return 0
    return value


def summarize_pull_requests(
    prs: List[Dict[str, Any]],
    first_check_conclusions: Dict[int, List[Any]],
    now: dt.datetime,
    days: int,
) -> Dict[str, Any]:
    start = as_utc(now) - dt.timedelta(days=days)
    merged = 0
    by_agent: List[Optional[bool]] = []
    reverts = 0
    added = 0
    deleted = 0
    checked = 0
    passed = 0
    hours: List[float] = []
    rounds: List[int] = []
    for pr in prs:
        if not isinstance(pr, dict):
            continue
        merged_at = parse_time(pr.get("mergedAt"))
        if merged_at is None or merged_at < start:
            continue
        merged += 1
        by_agent.append(is_agent_pr(pr))
        if is_revert_pr(pr):
            reverts += 1
        review = REVIEW_LINE.search(pr["body"]) if isinstance(pr.get("body"), str) else None
        if review:
            rounds.append(int(review.group(1)))
        added += int_value(pr.get("additions"))
        deleted += int_value(pr.get("deletions"))
        created_at = parse_time(pr.get("createdAt"))
        if created_at is not None:
            hours.append((merged_at - created_at).total_seconds() / 3600.0)
        outcome = first_pass(first_check_conclusions.get(pr.get("number")))
        if outcome is not None:
            checked += 1
            if outcome:
                passed += 1
    return {
        "merged": merged,
        "agent_merged": None if None in by_agent else by_agent.count(True),
        "first_pass_ci_rate": rate(passed, checked),
        "first_pass_rated": checked,
        "median_hours_to_merge": round(statistics.median(hours), 2) if hours else None,
        "reverts": reverts,
        "revert_rate": rate(reverts, merged),
        "lines_added": added,
        "lines_deleted": deleted,
        "reviews": {
            "recorded": len(rounds),
            "median_rounds": statistics.median(rounds) if rounds else None,
            "most_rounds": max(rounds) if rounds else None,
        },
    }


def summarize_findings(text: str, now: dt.datetime, days: int) -> Dict[str, Any]:
    start = (as_utc(now) - dt.timedelta(days=days)).date().isoformat()
    counts = {"open": 0, "handled": 0}
    caught_by = {name: 0 for name in (*CAUGHT_BY, NOT_SAID)}
    section = ""
    for line in text.splitlines():
        if line.startswith("## "):
            section = line[3:].strip().lower()
        match = FINDING_LINE.match(line)
        if not match or section not in counts:
            continue
        counts[section] += 1
        if match.group(1) >= start:
            last = FINDING_SETTLED.sub("", match.group(2)).split(" | ")[-1].strip().lower()
            caught_by[last if last in CAUGHT_BY else NOT_SAID] += 1
    return {**counts, "caught_by": caught_by}


def empty_counters() -> Dict[str, Any]:
    return {
        "sessions": 0,
        "user_prompts": 0,
        "input_tokens": 0,
        "output_tokens": 0,
        "cache_read_tokens": 0,
        "cache_creation_tokens": 0,
    }


def prompt_text(record: Dict[str, Any]) -> Optional[str]:
    message = record.get("message")
    if not isinstance(message, dict):
        return None
    content = message.get("content")
    if isinstance(content, str):
        return content
    if not isinstance(content, list):
        return None
    items = [item for item in content if isinstance(item, dict)]
    if any(item.get("type") == "tool_result" for item in items):
        return None
    texts = [item.get("text") for item in items if item.get("type") == "text"]
    if not texts:
        return None
    return "\n".join(text for text in texts if isinstance(text, str))


def is_user_prompt(record: Dict[str, Any]) -> bool:
    if any(record.get(flag) is True for flag in NOT_TYPED_FLAGS):
        return False
    origin = record.get("origin")
    if isinstance(origin, dict) and isinstance(origin.get("kind"), str) and origin["kind"] != "human":
        return False
    text = prompt_text(record)
    if text is None or not text.strip():
        return False
    return not text.lstrip().startswith(INJECTED_PREFIXES)


def usage_of(record: Dict[str, Any]) -> Optional[Dict[str, int]]:
    message = record.get("message")
    if not isinstance(message, dict) or not isinstance(message.get("usage"), dict):
        return None
    usage = message["usage"]
    return {target: int_value(usage.get(source)) for source, target in TOKEN_FIELDS}


def request_key(record: Dict[str, Any]) -> Optional[str]:
    request_id = record.get("requestId")
    if isinstance(request_id, str) and request_id:
        return "request:" + request_id
    message = record.get("message")
    if isinstance(message, dict) and isinstance(message.get("id"), str) and message["id"]:
        return "message:" + message["id"]
    return None


def summarize_transcripts(records: Iterable[Any]) -> Dict[str, Any]:
    totals = empty_counters()
    by_branch: Dict[str, Dict[str, Any]] = {}
    sessions: set = set()
    branch_sessions: Dict[str, set] = {}
    requests: Dict[str, Tuple[Optional[str], Dict[str, int]]] = {}
    anonymous: List[Tuple[Optional[str], Dict[str, int]]] = []
    for record in records:
        try:
            if not isinstance(record, dict):
                continue
            branch = record.get("gitBranch") if isinstance(record.get("gitBranch"), str) and record.get("gitBranch") else None
            session = record.get("sessionId") if isinstance(record.get("sessionId"), str) and record.get("sessionId") else None
            if session is not None:
                sessions.add(session)
                if branch is not None:
                    branch_sessions.setdefault(branch, set()).add(session)
            kind = record.get("type")
            if kind == "user" and is_user_prompt(record):
                totals["user_prompts"] += 1
                if branch is not None:
                    by_branch.setdefault(branch, empty_counters())["user_prompts"] += 1
            elif kind == "assistant":
                usage = usage_of(record)
                if usage is None:
                    continue
                key = request_key(record)
                if key is None:
                    anonymous.append((branch, usage))
                elif key in requests:
                    first_branch, seen = requests[key]
                    requests[key] = (first_branch or branch, {k: max(seen[k], usage[k]) for k in seen})
                else:
                    requests[key] = (branch, usage)
        except (TypeError, ValueError, AttributeError, KeyError):
            continue
    for branch, usage in list(requests.values()) + anonymous:
        for field, value in usage.items():
            totals[field] += value
            if branch is not None:
                by_branch.setdefault(branch, empty_counters())[field] += value
    totals["sessions"] = len(sessions)
    for branch, members in branch_sessions.items():
        by_branch.setdefault(branch, empty_counters())["sessions"] = len(members)
    totals["by_branch"] = {name: by_branch[name] for name in sorted(by_branch)}
    return totals


def fingerprint_paths(repo: Path) -> List[Path]:
    found: List[Path] = []
    for name in FINGERPRINT_ROOT_FILES:
        path = repo / name
        if path.is_file():
            found.append(path)
    roots: List[Path] = [repo / ".claude"]
    plugins = repo / "plugins"
    if plugins.is_dir():
        for plugin in sorted(p for p in plugins.iterdir() if p.is_dir()):
            roots.extend([plugin / "skills", plugin / "hooks"])
    for root in roots:
        if not root.is_dir():
            continue
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = sorted(
                d for d in dirnames
                if d not in FINGERPRINT_SKIP_DIRS and not (Path(dirpath) == repo / ".claude" and d == "worktrees")
            )
            for filename in sorted(filenames):
                if filename in FINGERPRINT_SKIP_NAMES or filename.endswith(".pyc"):
                    continue
                path = Path(dirpath) / filename
                if path.is_file():
                    found.append(path)
    return found


def factory_version(repo: Path) -> Optional[str]:
    path = repo / "plugins" / "factory" / ".claude-plugin" / "plugin.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    version = data.get("version") if isinstance(data, dict) else None
    return version if isinstance(version, str) else None


def compute_fingerprint(repo_dir: Any) -> Dict[str, Any]:
    repo = Path(repo_dir)
    entries: List[Tuple[str, str]] = []
    for path in fingerprint_paths(repo):
        try:
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
        except OSError:
            continue
        entries.append((path.relative_to(repo).as_posix(), digest))
    combined = hashlib.sha256()
    for relative, digest in sorted(entries):
        combined.update(relative.encode("utf-8") + b"\0" + digest.encode("ascii") + b"\n")
    return {
        "config_hash": combined.hexdigest(),
        "files": len(entries),
        "factory_version": factory_version(repo),
    }


def number_setting(config: Dict[str, Any], key: str) -> float:
    value = config.get(key) if isinstance(config, dict) else None
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value)
    return float(DEFAULT_ALARMS[key])


def evaluate_alarms(
    snapshot: Dict[str, Any],
    previous: Optional[Dict[str, Any]],
    alarms_config: Optional[Dict[str, Any]],
) -> Tuple[List[str], List[str]]:
    settings = alarms_config if isinstance(alarms_config, dict) else {}
    alarms: List[str] = []
    notes: List[str] = []
    prs = snapshot.get("pull_requests") if isinstance(snapshot, dict) else None
    if not isinstance(prs, dict):
        notes.append("No pull request data, so no alarm was evaluated.")
        return alarms, notes
    merged = int_value(prs.get("merged"))
    min_prs = number_setting(settings, "min_prs")
    if merged < min_prs:
        notes.append(
            "Only %d merged pull requests in the window (alarms need at least %g), so no alarm was evaluated."
            % (merged, min_prs)
        )
        return alarms, notes
    current_rate = prs.get("first_pass_ci_rate") if int_value(prs.get("first_pass_rated")) >= min_prs else None
    revert_rate = prs.get("revert_rate")
    rate_min = number_setting(settings, "first_pass_ci_rate_min")
    revert_max = number_setting(settings, "revert_rate_max")
    drop = number_setting(settings, "relative_drop")
    if isinstance(current_rate, (int, float)) and current_rate < rate_min:
        alarms.append("first_pass_ci_rate %.2f is below the minimum %.2f." % (current_rate, rate_min))
    if isinstance(revert_rate, (int, float)) and revert_rate > revert_max:
        alarms.append("revert_rate %.2f is above the maximum %.2f." % (revert_rate, revert_max))
    previous_prs = previous.get("pull_requests") if isinstance(previous, dict) else None
    previous_rate = previous_prs.get("first_pass_ci_rate") if isinstance(previous_prs, dict) else None
    previous_merged = int_value(previous_prs.get("merged")) if isinstance(previous_prs, dict) else 0
    if (
        previous_merged >= min_prs
        and isinstance(current_rate, (int, float))
        and isinstance(previous_rate, (int, float))
        and previous_rate > 0
        and (previous_rate - current_rate) / previous_rate > drop
    ):
        alarms.append(
            "first_pass_ci_rate fell from %.2f to %.2f, more than %.0f%% of the previous value."
            % (previous_rate, current_rate, drop * 100)
        )
    return alarms, notes


def per_merged_pr(sessions: Optional[Dict[str, Any]], prs: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    result: Dict[str, Any] = {"user_prompts": None, "output_tokens": None}
    if not isinstance(sessions, dict) or not isinstance(prs, dict):
        return result
    merged = int_value(prs.get("merged"))
    if merged == 0:
        return result
    for key in result:
        result[key] = round(int_value(sessions.get(key)) / merged, 2)
    return result


def git_origin_slug(repo: Path) -> Optional[str]:
    try:
        completed = subprocess.run(
            ["git", "-C", str(repo), "remote", "get-url", "origin"],
            capture_output=True,
            text=True,
            timeout=10,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if completed.returncode != 0:
        return None
    match = GITHUB_REMOTE.search(completed.stdout.strip())
    if not match:
        return None
    return "%s/%s" % (match.group(1), match.group(2))


def gave_no_verdict(check: Dict[str, Any]) -> bool:
    conclusion = str(check.get("conclusion")).lower()
    if conclusion == "cancelled":
        return True
    suite = check.get("checkSuite")
    app = suite.get("app") if isinstance(suite, dict) else None
    steps = check.get("steps")
    return (
        isinstance(app, dict)
        and app.get("slug") == "github-actions"
        and isinstance(steps, dict)
        and steps.get("totalCount") == 0
    )


def nested(answer: Any, *keys: str) -> Any:
    for key in keys:
        answer = answer.get(key) if isinstance(answer, dict) else None
    return answer


def only_checks_without_verdict_failed(answer: Any) -> bool:
    nodes = nested(answer, "data", "repository", "object", "statusCheckRollup", "contexts", "nodes")
    if not isinstance(nodes, list) or len(nodes) >= CHECKS_OF_A_COMMIT:
        return False
    failed = [
        check for check in nodes
        if isinstance(check, dict)
        and str(check.get("conclusion") or check.get("state")).lower() not in PASSING_CONCLUSIONS
    ]
    return bool(failed) and all(gave_no_verdict(check) for check in failed)


def commits_of(answer: Any) -> List[Dict[str, Any]]:
    nodes = nested(answer, "data", "repository", "pullRequest", "commits", "nodes")
    commits: List[Dict[str, Any]] = []
    for node in nodes if isinstance(nodes, list) else []:
        detail = node.get("commit") if isinstance(node, dict) else None
        if isinstance(detail, dict):
            message = detail.get("message")
            commits.append({
                "message": message if isinstance(message, str) else "",
                "oid": detail.get("oid"),
                "state": nested(detail, "statusCheckRollup", "state"),
            })
    return commits


def fetch_pull_requests(
    slug: str, now: dt.datetime, days: int, gh: Callable[[List[str]], Any]
) -> Tuple[Optional[Dict[str, Any]], List[str]]:
    notes: List[str] = []
    since = (as_utc(now) - dt.timedelta(days=days)).date().isoformat()
    try:
        prs = gh([
            "pr", "list", "--repo", slug, "--state", "merged",
            "--limit", str(PR_LIST_LIMIT), "--search", "merged:>=%s" % since,
            "--json", "number,title,body,createdAt,mergedAt,additions,deletions,labels",
        ])
    except _GhError as exc:
        return None, ["Pull request data unavailable: %s." % exc]
    if not isinstance(prs, list):
        return None, ["Pull request data unavailable: unexpected response from gh."]
    if len(prs) >= PR_LIST_LIMIT:
        notes.append("The pull request list hit the limit of %d; older ones in the window are missing." % PR_LIST_LIMIT)
    owner, name = slug.split("/", 1)
    conclusions: Dict[int, List[Any]] = {}
    failures = 0
    reason = ""
    no_verdict = 0
    looked_up = 0
    for pr in prs:
        merged_at = parse_time(pr.get("mergedAt")) if isinstance(pr, dict) else None
        if merged_at is None or merged_at < as_utc(now) - dt.timedelta(days=days):
            continue
        if looked_up >= CHECK_LOOKUP_LIMIT:
            notes.append("Commits and check runs were read for the first %d pull requests only." % CHECK_LOOKUP_LIMIT)
            break
        if not isinstance(pr.get("number"), int):
            continue
        looked_up += 1
        try:
            pr["commits"] = commits_of(gh([
                "api", "graphql", "-f", "query=" + COMMITS_QUERY,
                "-f", "owner=" + owner, "-f", "name=" + name, "-F", "number=%d" % pr["number"],
            ]))
            first = next((commit for commit in pr["commits"] if commit["state"]), None)
            if first is None:
                continue
            if first["state"].lower() not in PASSING_CONCLUSIONS and only_checks_without_verdict_failed(gh([
                "api", "graphql", "-f", "query=" + CHECKS_QUERY,
                "-f", "owner=" + owner, "-f", "name=" + name, "-f", "oid=%s" % first["oid"],
            ])):
                no_verdict += 1
                continue
            conclusions[pr["number"]] = [first["state"]]
        except _GhError as exc:
            failures += 1
            reason = str(exc)
    if failures:
        notes.append(
            "Commits or check runs could not be read for %d pull requests (%s); they are left out of the rate."
            % (failures, reason)
        )
    if no_verdict:
        notes.append(
            "The first checks of %d pull requests never started on GitHub or were cancelled; "
            "they are left out of the rate." % no_verdict
        )
    block = summarize_pull_requests(prs, conclusions, now, days)
    if block["agent_merged"] is None:
        notes.append(
            "agent_merged is null: it depends on the commits of pull requests without the label `agent`, "
            "and some of those were not read."
        )
    return block, notes


def project_folder(projects: Path, checkout: Path) -> Path:
    absolute = str(checkout.resolve())
    contract_slug = absolute.replace("/", "-").replace(".", "-")
    candidate = projects / contract_slug
    if candidate.is_dir():
        return candidate
    return projects / re.sub(r"[^A-Za-z0-9]", "-", absolute)


def git_worktree_paths(repo: Path) -> List[Path]:
    try:
        completed = subprocess.run(
            ["git", "-C", str(repo), "worktree", "list", "--porcelain"],
            capture_output=True,
            text=True,
            timeout=10,
        )
    except (OSError, subprocess.TimeoutExpired):
        return []
    if completed.returncode != 0:
        return []
    return [Path(line[len("worktree "):]) for line in completed.stdout.splitlines() if line.startswith("worktree ")]


def default_transcript_dirs(repo: Path, projects: Optional[Path] = None) -> List[Path]:
    root = projects if projects is not None else Path.home() / ".claude" / "projects"
    main = project_folder(root, repo)
    found: List[Path] = [main] if main.is_dir() else []
    if root.is_dir():
        found.extend(sorted(
            p for p in root.iterdir() if p.is_dir() and p.name.startswith(main.name + WORKTREE_FOLDER_MARK)
        ))
    for checkout in git_worktree_paths(repo):
        folder = project_folder(root, checkout)
        if folder.is_dir() and folder not in found:
            found.append(folder)
    return found


def transcript_records(directories: List[Path], start: dt.datetime) -> Iterator[Any]:
    paths = sorted(path for directory in directories for path in directory.rglob("*.jsonl"))
    for path in paths:
        try:
            if not path.is_file() or dt.datetime.fromtimestamp(path.stat().st_mtime, dt.timezone.utc) < start:
                continue
            with path.open("r", encoding="utf-8", errors="replace") as handle:
                for line in handle:
                    try:
                        record = json.loads(line)
                    except ValueError:
                        continue
                    if isinstance(record, dict):
                        stamp = parse_time(record.get("timestamp"))
                        if stamp is not None and stamp < start:
                            continue
                    yield record
        except OSError:
            continue


def snapshot_name(now: dt.datetime) -> str:
    return now.astimezone().date().isoformat() + ".json"


def read_previous(out_dir: Path, today_name: str) -> Optional[Dict[str, Any]]:
    if not out_dir.is_dir():
        return None
    names = sorted(p.name for p in out_dir.iterdir() if SNAPSHOT_NAME.match(p.name) and p.name != today_name)
    if not names:
        return None
    try:
        data = json.loads((out_dir / names[-1]).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def load_alarm_config(repo: Path) -> Tuple[Dict[str, Any], List[str]]:
    path = repo / ".factory" / "config.json"
    if not path.is_file():
        return {}, ["No .factory/config.json; default alarm settings were used."]
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}, [".factory/config.json could not be read; default alarm settings were used."]
    alarms = data.get("alarms") if isinstance(data, dict) else None
    return (alarms if isinstance(alarms, dict) else {}), []


def read_findings(repo: Path, now: dt.datetime, days: int) -> Optional[Dict[str, Any]]:
    try:
        text = (repo / FINDINGS_FILE).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    return summarize_findings(text, now, days)


def build_snapshot(
    repo: Path,
    slug: Optional[str],
    days: int,
    transcript_dirs: List[Path],
    out_dir: Path,
    no_network: bool,
    now: dt.datetime,
    gh: Optional[Callable[[List[str]], Any]] = None,
) -> Dict[str, Any]:
    notes: List[str] = []
    prs: Optional[Dict[str, Any]] = None
    if no_network:
        notes.append("Run with --no-network; pull request data was not read.")
    elif not slug:
        notes.append("No GitHub repository found; pull request data was not read.")
    else:
        prs, pr_notes = fetch_pull_requests(slug, now, days, gh if gh is not None else run_gh)
        notes.extend(pr_notes)
    sessions: Optional[Dict[str, Any]] = None
    existing = [directory for directory in transcript_dirs if directory.is_dir()]
    if existing:
        try:
            sessions = summarize_transcripts(transcript_records(existing, as_utc(now) - dt.timedelta(days=days)))
        except Exception:
            sessions = None
            notes.append("Transcripts could not be summarized.")
    else:
        notes.append("No transcript folder found; session data was not read.")
    alarm_config, config_notes = load_alarm_config(repo)
    notes.extend(config_notes)
    snapshot: Dict[str, Any] = {
        "schema": 1,
        "generated_at": iso_utc(now),
        "window_days": days,
        "fingerprint": compute_fingerprint(repo),
        "pull_requests": prs,
        "findings": read_findings(repo, now, days),
        "sessions": sessions,
        "per_merged_pr": per_merged_pr(sessions, prs),
        "alarms": [],
        "notes": [],
    }
    previous = read_previous(out_dir, snapshot_name(now))
    alarms, alarm_notes = evaluate_alarms(snapshot, previous, alarm_config)
    snapshot["alarms"] = alarms
    snapshot["notes"] = notes + alarm_notes
    return snapshot


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Collect one metrics snapshot.")
    parser.add_argument("--repo-dir", default=".", help="repository root (default: current directory)")
    parser.add_argument("--github", default=None, help="OWNER/NAME (default: the origin remote)")
    parser.add_argument("--days", type=int, default=30, help="window in days (default: 30)")
    parser.add_argument("--out-dir", default=None, help="snapshot folder (default: docs/factory/metrics)")
    parser.add_argument("--transcripts-dir", default=None, help="Claude Code transcript folder")
    parser.add_argument("--no-network", action="store_true", help="make no network call")
    parser.add_argument("--no-write", action="store_true", help="print the snapshot without writing it")
    args = parser.parse_args(argv)
    if args.days < 1:
        parser.error("--days must be at least 1")
    repo = Path(args.repo_dir).resolve()
    if not repo.is_dir():
        print(json.dumps({"error": "repository directory not found"}, indent=2))
        return 2
    out_dir = Path(args.out_dir) if args.out_dir else repo / "docs" / "factory" / "metrics"
    if not out_dir.is_absolute():
        out_dir = Path.cwd() / out_dir
    transcript_dirs = [Path(args.transcripts_dir).expanduser()] if args.transcripts_dir else default_transcript_dirs(repo)
    slug = args.github if args.github else (None if args.no_network else git_origin_slug(repo))
    now = dt.datetime.now(dt.timezone.utc)
    snapshot = build_snapshot(repo, slug, args.days, transcript_dirs, out_dir, args.no_network, now)
    text = json.dumps(snapshot, indent=2) + "\n"
    if not args.no_write:
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / snapshot_name(now)).write_text(text, encoding="utf-8")
    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
