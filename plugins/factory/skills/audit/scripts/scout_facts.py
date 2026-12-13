#!/usr/bin/env python3
"""Gather facts for the scouting step of an audit and print one JSON object.

Usage: scout_facts.py --repo PATH [--offline] [--fixtures DIR] [--today YYYY-MM-DD]
       scout_facts.py --repo PATH --candidate OWNER/REPO[@SHA] [--path SUBDIR]
                      [--offline] [--fixtures DIR] [--today YYYY-MM-DD]

The first form says what to look at; the second gives facts about one
candidate. The script never writes. Its only network program is `gh`, run as
`gh api ...` with a 20-second limit. A failed call becomes a string in
`errors`, the facts it would have given are null, and the script goes on.
With --offline and no fixtures it makes no call and `errors` says so. Text
from other repositories is untrusted. Of a candidate's files the output holds
shas, sizes and paths, never a line, and a path or folder name that is not
made of letters, digits and `._/-` is null. It holds no star, download or
install count. Exit status is 0 whenever the script ran, and 2 for a usage
error or a --repo or --fixtures that is not a folder. --today replaces the
local date; it exists for tests.

--fixtures DIR answers every call from a file instead of `gh`, with or
without --offline. The file for a call is DIR/<name>.json, where <name> is
the endpoint (the last argument of `gh api`) with every character other than
a letter, a digit, `.`, `_` and `-` replaced by `_`. It holds the JSON the
call would return. The call `repos/acme/tool/git/trees/<sha>?recursive=1` is
answered from `repos_acme_tool_git_trees_<sha>_recursive_1.json`. A file
that is missing or not JSON is a failed call, and its error names the file.
A sha in an answer must be 40 lower-case hexadecimal characters, as GitHub
gives it. An answer without one is a failed call.

Settings come from the `scout` block of .factory/config.json: enabled (true),
max_looked_at (5), max_proposals (1), min_age_days (90), recheck_days (180).
A missing file or key means the default. So does a value that is not a
boolean for enabled, or not a whole number of zero or more for the others.

What to look at. Keys: today, last_audit, settings, watchlist, feeds, owners,
to_look_at, skipped, errors.
- last_audit: the date of the newest report in docs/factory/audits/, or null.
- watchlist: path, entries (a count), due, errors. An entry is a line of
  docs/factory/watchlist.md that starts with `- `, under `## Watching`,
  `## Rejected` or `## Closed`, in the form
  `- YYYY-MM-DD | candidate | job | verdict | look again | why`.
  The verdict is watch, rejected, proposed or adopted. Look again is `never`,
  a date, or a date followed by `, or when <condition>`. A `|` after the
  fifth one belongs to why. A line that does not fit is not an entry: it is
  listed in errors as {line, error}. An entry under Watching or Rejected is
  due from its look-again date on. due lists those, oldest date first, each
  with line, section, date, candidate, job, verdict, look_again, condition
  and why.
- feeds.official_marketplace: .claude-plugin/marketplace.json of
  anthropics/claude-plugins-official now, against the last commit to it up to
  <start>: 00:00 UTC on the day before the last audit's date, so that nothing
  from that date is lost, or 30 days before today when there is no audit.
  Keys: old_sha, new_sha, added, removed (names), renamed ({from, to} for
  each new entry of the top-level `renames` map) and pins_moved (a count). A
  renamed plugin is neither added nor removed. An added plugin has name,
  description (cut to 200 characters), hosted_here (true when its source is a
  folder of that repository), repo (OWNER/REPO when its source names a GitHub
  repository), sha (the commit that source pins) and path (its folder). repo,
  sha and path are null when the source does not give them in that form. For a
  plugin hosted here repo is that repository and sha is new_sha.
- feeds.anthropic_skills: added and removed, the folders under skills/ of
  anthropics/skills that came or went between the same two moments. An added
  one has name and the description in its SKILL.md, cut to 200 characters, or
  null when there is none or the call for it fails.
- owners: {job, owner, repo, doubts} for each job of each upstream in
  toolbox.json that names a GitHub repository. doubts holds any of
  `archived`, `no push in 90 days` and `no licence detected`. A licence file
  is a file whose name starts with LICENSE, LICENCE or COPYING, in any case.
  When GitHub detects no licence, each folder in the entry's `paths` is
  listed once at its `pinned_sha`, and a licence file in one of them removes
  `no licence detected`. That doubt stays when a listing fails, and when the
  entry has no `paths` or no `pinned_sha`.
- to_look_at: the first max_looked_at entries of watchlist.due. skipped counts
  the others, which stay due. What feeds lists as added is never cut.
- With scout.enabled false no call is made, to_look_at is empty and errors
  says the scout is switched off.
Calls. For each feed, with <path> .claude-plugin/marketplace.json or skills:
repos/<slug>/commits?path=<path>&until=<start>&per_page=1, the same without
`&until=<start>`, and when the two commits differ
repos/<slug>/contents/<path>?ref=<sha> for each of them (the marketplace
file with the raw media type), then the SKILL.md of each added folder in the
same way. Then repos/<slug> once for each upstream repository, followed, when
GitHub detects no licence there, by
repos/<slug>/contents/<path>?ref=<pinned_sha> for each of the entry's paths.

One candidate. Keys: candidate, repo, moved_to, sha, path, today, repository,
account, activity, file_count, truncated, licence_file, opaque, to_read,
leads, checks, errors. Of the settings only min_age_days counts here.
- moved_to: the OWNER/REPO that GitHub answers with when it is not the one
  asked for, else null.
- sha: the commit looked at, in full: the given one, else the head of the
  default branch.
- repository: created_at, pushed_at, age_days, archived, fork, parent,
  licence, owner_type. account: created_at and age_days of its owner.
- activity.commits_on_path_90_days: counted among the newest 100 commits to
  --path on the default branch, so 100 means 100 or more.
- file_count: the files under --path, links and submodules included. No file
  there is a failed call. truncated: GitHub cut the list of files short, which
  is a line in errors too.
- A file in the next three is {sha, size, kind, path, path_withheld}. sha
  names its content. kind is file, executable, link or submodule; for a
  submodule sha is a commit of another repository and size is null.
  path_withheld is true when the characters of the path made path null.
- licence_file: the nearest licence file in the folder of --path or in a
  folder above it (at the root when no --path is given), or null.
- to_read: {count, files}, every file under --path that is not known to be
  inert, in the order of their paths, cut to 100. Inert is a plain file that
  is an image, a font or a licence text (INERT_PATH).
- opaque: in the same form, the files of to_read with the suffix of an
  archive, a bundle or a binary (OPAQUE_SUFFIXES), and the searched
  executables that hold a NUL byte.
- leads: {files_searched, count, found}: places to start reading, each
  {sha, line, pattern}, cut to 50. A lead is no verdict, and neither is the
  lack of one. Searched are the first 40 files of to_read that are not a link,
  a submodule, opaque by suffix or over 200,000 bytes. LEAD_PATTERNS has the
  patterns, and http_address counts in .md files only. leads is null when the
  call for one of the files fails.
- checks: pass, fail, unknown when a fact is missing, or read when no fact
  settles the answer and the agent has to read the files first.
  original: fail for a fork, and for a commit that is not on the default
  branch; otherwise read.
  age: fail when the repository is younger than min_age_days or its owner's
  account younger than 365 days.
  licence: pass when GitHub names one of PERMISSIVE_LICENCES and licence_file
  has the content GitHub read for it, which is that of the default branch;
  fail when GitHub names none and there is no licence_file; otherwise unknown.
  maintained: fail when archived or without a commit on the path in 90 days.
  no_opaque_code: fail when opaque is not empty; otherwise read.
  nothing_fetched_at_run_time: always read.
  After a truncated tree, licence and a no_opaque_code that does not fail
  are unknown.
Calls: repos/<slug>, repos/<slug>/license when GitHub names a licence,
repos/<slug>/commits/<SHA or HEAD>, repos/<slug>/compare/HEAD...<sha>,
users/<owner>,
repos/<slug>/commits?path=<SUBDIR>&per_page=100 (without `path=<SUBDIR>&`
when no --path is given), repos/<slug>/git/trees/<sha>?recursive=1, and
repos/<slug>/git/blobs/<sha> for each file searched.
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import json
import re
import sys
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set, Tuple
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parent))

import audit_facts

WATCHLIST_FILE = "docs/factory/watchlist.md"
SECTIONS = ("Watching", "Rejected", "Closed")
DUE_SECTIONS = ("Watching", "Rejected")
VERDICTS = ("watch", "rejected", "proposed", "adopted")
DEFAULT_SETTINGS: Dict[str, Any] = {
    "enabled": True,
    "max_looked_at": 5,
    "max_proposals": 1,
    "min_age_days": 90,
    "recheck_days": 180,
}
MARKETPLACE_REPO = "anthropics/claude-plugins-official"
MARKETPLACE_FILE = ".claude-plugin/marketplace.json"
SKILLS_REPO = "anthropics/skills"
SKILLS_FOLDER = "skills"
RAW_MEDIA_TYPE = ["-H", "Accept: application/vnd.github.raw"]
NO_AUDIT_LOOKBACK_DAYS = 30
QUIET_DAYS = 90
MIN_ACCOUNT_AGE_DAYS = 365
DESCRIPTION_LIMIT = 200
FILE_LIST_LIMIT = 100
SEARCH_LIMIT = 40
SEARCH_BYTES_LIMIT = 200000
LEAD_LIMIT = 50
COMMITS_PAGE = 100
OFFLINE_NOTE = "offline: no call was made, so every fact that needs one is null"
SWITCHED_OFF_NOTE = "the scout is switched off (scout.enabled is false): no call was made"

REPO_SLUG = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*/(?!\.\.?\Z)[A-Za-z0-9._-]+\Z")
OWNER_LOGIN = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*\Z")
GIVEN_SHA = re.compile(r"[0-9A-Fa-f]{7,40}\Z")
FULL_SHA = re.compile(r"[0-9a-f]{40}\Z")
GITHUB_PREFIXES = ("https://github.com/", "git@github.com:", "ssh://git@github.com/")
PLAIN_PATH = re.compile(r"[A-Za-z0-9._/-]+\Z")
LOOK_AGAIN = re.compile(r"(\d{4}-\d{2}-\d{2})(?:\s*,\s*or when\s+(\S.*))?\Z")

PERMISSIVE_LICENCES = ("MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "ISC", "0BSD", "Unlicense", "CC0-1.0")
LICENCE_NAMES = ("LICENSE", "LICENCE", "COPYING")
FILE_FACTS = ("file_count", "truncated", "licence_file", "opaque", "to_read", "leads")
KIND_BY_MODE = {"100755": "executable", "120000": "link", "160000": "submodule"}
INERT_PATH = re.compile(
    r"(?:.*/)?(?:[^/]*\.(?:png|jpe?g|gif|webp|ico|ttf|otf|woff2?)|(?:licen[sc]e|copying)(?:\.(?:md|txt))?)",
    re.IGNORECASE,
)
OPAQUE_SUFFIXES = (
    ".zip", ".tar", ".gz", ".tgz", ".bz2", ".xz", ".7z", ".rar",
    ".whl", ".jar", ".mcpb", ".dxt", ".skill", ".vsix", ".asar",
    ".exe", ".dll", ".so", ".dylib", ".node", ".wasm", ".pyc", ".bin",
)
LEAD_PATTERNS = (
    ("downloader", re.compile(r"\b(?:curl|wget)\b")),
    ("package_runner", re.compile(r"\b(?:npx|bunx|uvx|pipx|dlx)\b")),
    ("package_install", re.compile(r"\b(?:pip3?|npm|pnpm|yarn|bun|brew)\W+(?:install|add|i)\b")),
    ("git_clone", re.compile(r"\bgit\W+clone\b")),
    ("http_address", re.compile(r"https?://")),
)

Ask = Callable[..., Any]


class CallFailed(Exception):
    pass


def fixture_name(endpoint: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]", "_", endpoint) + ".json"


def ask_fixtures(folder: Path) -> Ask:
    def ask(endpoint: str, raw: bool = False) -> Any:
        name = fixture_name(endpoint)
        data, problem = audit_facts.read_json(folder / name)
        if problem:
            raise CallFailed("fixture %s %s" % (name, problem))
        return data

    return ask


def ask_gh(endpoint: str, raw: bool = False) -> Any:
    try:
        return audit_facts.run_gh(["api", *(RAW_MEDIA_TYPE if raw else []), endpoint])
    except Exception as exc:
        raise CallFailed(str(exc)) from exc


def answer_of(ask: Ask, endpoint: str, kind: type, raw: bool = False) -> Any:
    answer = ask(endpoint, raw)
    if not isinstance(answer, kind):
        raise CallFailed("unexpected answer from %s" % endpoint)
    return answer


def attempt(errors: List[str], label: str, action: Callable[..., Any], *arguments: Any) -> Any:
    try:
        return action(*arguments)
    except CallFailed as exc:
        errors.append("%s: %s" % (label, exc))
        return None


def field(data: Any, kind: type, *keys: str) -> Any:
    for key in keys:
        if not isinstance(data, dict):
            return None
        data = data.get(key)
    return data if isinstance(data, kind) else None


def whole_date(value: str) -> Optional[dt.date]:
    day = audit_facts.parse_date(value)
    return day if day is not None and day.isoformat() == value else None


def days_since(moment: Any, today: dt.date) -> Optional[int]:
    day = audit_facts.parse_date(moment)
    return (today - day).days if day is not None else None


def clean_subdir(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    return "/".join(part for part in value.split("/") if part not in ("", ".")) or None


def plain_path(value: Optional[str]) -> Optional[str]:
    return value if value is not None and PLAIN_PATH.match(value) else None


def fits(value: Any, default: Any) -> bool:
    if isinstance(default, bool):
        return isinstance(value, bool)
    return audit_facts.type_matches(value, int) and value >= 0


def scout_settings(repo: Path) -> Dict[str, Any]:
    _, config = audit_facts.load_config(repo)
    block = field(config, dict, "scout") or {}
    return {key: block[key] if fits(block.get(key), default) else default for key, default in DEFAULT_SETTINGS.items()}


def parse_entry(line: str) -> Tuple[Optional[Dict[str, Any]], str]:
    fields = [part.strip() for part in line[2:].split("|", 5)]
    if len(fields) != 6:
        return None, "wrong number of fields"
    date, candidate, job, verdict, look_again, why = fields
    if whole_date(date) is None:
        return None, "unreadable date"
    if verdict not in VERDICTS:
        return None, "unknown verdict"
    when = LOOK_AGAIN.match(look_again)
    if look_again != "never" and (when is None or whole_date(when.group(1)) is None):
        return None, "unreadable look-again date"
    entry = {
        "date": date,
        "candidate": candidate,
        "job": job,
        "verdict": verdict,
        "look_again": when.group(1) if when else None,
        "condition": when.group(2) if when else None,
        "why": why,
    }
    return entry, ""


def is_due(entry: Dict[str, Any], today: dt.date) -> bool:
    look_again = entry["look_again"]
    return entry["section"] in DUE_SECTIONS and look_again is not None and look_again <= today.isoformat()


def read_watchlist(repo: Path, today: dt.date) -> Dict[str, Any]:
    text = audit_facts.read_text(repo / WATCHLIST_FILE) or ""
    entries: List[Dict[str, Any]] = []
    errors: List[Dict[str, Any]] = []
    section: Optional[str] = None
    for number, line in enumerate(text.split("\n"), start=1):
        marks, _, title = line.partition(" ")
        if marks in ("#", "##"):
            section = title.strip() if marks == "##" and title.strip() in SECTIONS else None
        elif section is not None and line.startswith("- "):
            entry, problem = parse_entry(line)
            if entry is None:
                errors.append({"line": number, "error": problem})
            else:
                entries.append({"line": number, "section": section, **entry})
    due = sorted((entry for entry in entries if is_due(entry, today)), key=lambda entry: (entry["date"], entry["line"]))
    return {"path": WATCHLIST_FILE, "entries": len(entries), "due": due, "errors": errors}


def window_start(last_audit: Optional[str], today: dt.date) -> str:
    audited = audit_facts.parse_date(last_audit)
    day = audited - dt.timedelta(days=1) if audited else today - dt.timedelta(days=NO_AUDIT_LOOKBACK_DAYS)
    return day.isoformat() + "T00:00:00Z"


def last_commit(ask: Ask, slug: str, path: str, until: Optional[str]) -> Optional[str]:
    moment = "&until=%s" % until if until else ""
    endpoint = "repos/%s/commits?path=%s%s&per_page=1" % (slug, quote(path), moment)
    commits = answer_of(ask, endpoint, list)
    if not commits:
        return None
    sha = field(commits[0], str, "sha")
    if sha is None or not FULL_SHA.match(sha):
        raise CallFailed("unexpected answer from %s" % endpoint)
    return sha


def marketplace_at(ask: Ask, sha: Optional[str]) -> Dict[str, Any]:
    if sha is None:
        return {}
    return answer_of(ask, "repos/%s/contents/%s?ref=%s" % (MARKETPLACE_REPO, MARKETPLACE_FILE, sha), dict, raw=True)


def plugins_by_name(marketplace: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    plugins = field(marketplace, list, "plugins") or []
    return {entry["name"]: entry for entry in plugins if field(entry, str, "name") is not None}


def renames_in(marketplace: Dict[str, Any]) -> Dict[str, Optional[str]]:
    renames = field(marketplace, dict, "renames") or {}
    return {source: target if isinstance(target, str) else None for source, target in renames.items()}


def github_slug(source: Any) -> Optional[str]:
    name = field(source, str, "repo") or field(source, str, "url") or ""
    for prefix in GITHUB_PREFIXES:
        if name.startswith(prefix):
            name = name[len(prefix):]
            break
    name = name[:-1] if name.endswith("/") else name
    name = name[:-4] if name.endswith(".git") else name
    return name if REPO_SLUG.match(name) else None


def added_plugin(entry: Dict[str, Any], marketplace_sha: Optional[str]) -> Dict[str, Any]:
    source = entry.get("source")
    hosted_here = isinstance(source, str)
    folder = clean_subdir(source if isinstance(source, str) else field(source, str, "path"))
    description = field(entry, str, "description")
    sha = marketplace_sha if hosted_here else audit_facts.plugin_sha(entry)
    return {
        "name": entry["name"],
        "description": description[:DESCRIPTION_LIMIT] if description is not None else None,
        "hosted_here": hosted_here,
        "repo": MARKETPLACE_REPO if hosted_here else github_slug(source),
        "sha": sha if sha is not None and GIVEN_SHA.match(sha) else None,
        "path": plain_path(folder),
    }


def marketplace_feed(ask: Ask, until: str) -> Dict[str, Any]:
    old_sha = last_commit(ask, MARKETPLACE_REPO, MARKETPLACE_FILE, until)
    new_sha = last_commit(ask, MARKETPLACE_REPO, MARKETPLACE_FILE, None)
    feed: Dict[str, Any] = {
        "old_sha": old_sha,
        "new_sha": new_sha,
        "added": [],
        "removed": [],
        "renamed": [],
        "pins_moved": 0,
    }
    if old_sha == new_sha:
        return feed
    old = marketplace_at(ask, old_sha)
    new = marketplace_at(ask, new_sha)
    old_plugins = plugins_by_name(old)
    new_plugins = plugins_by_name(new)
    old_renames = renames_in(old)
    renames = {
        source: target for source, target in renames_in(new).items()
        if source not in old_renames or old_renames[source] != target
    }
    carried_over = {target for source, target in renames.items() if source in old_plugins}
    feed["added"] = [
        added_plugin(new_plugins[name], new_sha) for name in sorted(new_plugins)
        if name not in old_plugins and name not in carried_over
    ]
    feed["removed"] = sorted(name for name in old_plugins if name not in new_plugins and renames.get(name) is None)
    feed["renamed"] = [{"from": source, "to": renames[source]} for source in sorted(renames)]
    pin = audit_facts.plugin_sha
    feed["pins_moved"] = sum(
        1 for name in old_plugins if name in new_plugins and pin(old_plugins[name]) != pin(new_plugins[name])
    )
    return feed


def listing_at(ask: Ask, slug: str, path: str, sha: str) -> List[Any]:
    return answer_of(ask, "repos/%s/contents/%s?ref=%s" % (slug, quote(path, errors="surrogatepass"), sha), list)


def folders_at(ask: Ask, sha: Optional[str]) -> Set[str]:
    if sha is None:
        return set()
    return {
        entry["name"] for entry in listing_at(ask, SKILLS_REPO, SKILLS_FOLDER, sha)
        if field(entry, str, "type") == "dir" and field(entry, str, "name") is not None
    }


def file_content(ask: Ask, endpoint: str) -> bytes:
    answer = answer_of(ask, endpoint, dict)
    try:
        if answer.get("encoding") == "base64":
            return base64.b64decode(answer.get("content"))
    except (TypeError, ValueError):
        pass
    raise CallFailed("unexpected answer from %s" % endpoint)


def skill_description(ask: Ask, folder: str, sha: str) -> Optional[str]:
    skill = "%s/%s/SKILL.md" % (SKILLS_FOLDER, quote(folder, errors="surrogatepass"))
    content = file_content(ask, "repos/%s/contents/%s?ref=%s" % (SKILLS_REPO, skill, sha))
    front_matter = audit_facts.split_front_matter(content.decode("utf-8", errors="replace"))[0]
    return front_matter.get("description", "")[:DESCRIPTION_LIMIT] or None


def skills_feed(ask: Ask, until: str, errors: List[str]) -> Dict[str, Any]:
    old_sha = last_commit(ask, SKILLS_REPO, SKILLS_FOLDER, until)
    new_sha = last_commit(ask, SKILLS_REPO, SKILLS_FOLDER, None)
    if old_sha == new_sha:
        return {"added": [], "removed": []}
    old = folders_at(ask, old_sha)
    new = folders_at(ask, new_sha)
    added = [
        {
            "name": plain_path(name),
            "description": attempt(errors, "anthropic_skills", skill_description, ask, name, new_sha),
        }
        for name in sorted(new - old)
    ]
    return {"added": added, "removed": [plain_path(name) for name in sorted(old - new)]}


def job_ids(tool: Dict[str, Any]) -> List[str]:
    jobs = field(tool, list, "jobs") or []
    return list(dict.fromkeys(job for job in jobs if isinstance(job, str)))


def upstreams_on_github(repo: Path, errors: List[str]) -> List[Dict[str, Any]]:
    path = repo / "toolbox.json"
    if not path.is_file():
        return []
    toolbox, problem = audit_facts.read_json(path)
    if problem or not isinstance(toolbox, dict):
        errors.append("toolbox.json " + (problem or "is not a JSON object"))
        return []
    tools = audit_facts.tool_lists({"upstream": toolbox.get("upstream")})
    return [tool for tool in tools if REPO_SLUG.match(field(tool, str, "repo") or "")]


def is_licence_name(name: str) -> bool:
    return name.upper().startswith(LICENCE_NAMES)


def holds_licence_file(listing: List[Any]) -> bool:
    return any(
        field(entry, str, "type") == "file" and is_licence_name(field(entry, str, "name") or "") for entry in listing
    )


def licence_in_its_folders(tool: Dict[str, Any], ask: Ask, errors: List[str]) -> bool:
    slug = tool["repo"]
    sha = field(tool, str, "pinned_sha") or ""
    if not GIVEN_SHA.match(sha):
        return False
    paths = [clean_subdir(path) for path in field(tool, list, "paths") or [] if isinstance(path, str)]
    listings = [
        attempt(errors, "owners %s %s" % (slug, folder), listing_at, ask, slug, folder, sha)
        for folder in dict.fromkeys(path for path in paths if path)
    ]
    return None not in listings and any(holds_licence_file(listing) for listing in listings)


def doubts_about(tool: Dict[str, Any], info: Dict[str, Any], ask: Ask, today: dt.date, errors: List[str]) -> List[str]:
    doubts: List[str] = []
    if info.get("archived") is True:
        doubts.append("archived")
    quiet = days_since(info.get("pushed_at"), today)
    if quiet is not None and quiet > QUIET_DAYS:
        doubts.append("no push in %d days" % QUIET_DAYS)
    if info.get("license") is None and not licence_in_its_folders(tool, ask, errors):
        doubts.append("no licence detected")
    return doubts


def owner_doubts(tools: List[Dict[str, Any]], ask: Ask, today: dt.date, errors: List[str]) -> List[Optional[List[str]]]:
    answers: Dict[str, Optional[Dict[str, Any]]] = {}
    doubts: List[Optional[List[str]]] = []
    for tool in tools:
        slug = tool["repo"]
        if slug not in answers:
            answers[slug] = attempt(errors, "owners %s" % slug, answer_of, ask, "repos/%s" % slug, dict)
        info = answers[slug]
        doubts.append(None if info is None else doubts_about(tool, info, ask, today, errors))
    return doubts


def owner_rows(tools: List[Dict[str, Any]], doubts: List[Optional[List[str]]]) -> List[Dict[str, Any]]:
    return [
        {"job": job, "owner": tool.get("name"), "repo": tool["repo"], "doubts": known}
        for tool, known in zip(tools, doubts) for job in job_ids(tool)
    ]


def what_to_look_at(repo: Path, ask: Optional[Ask], today: dt.date) -> Dict[str, Any]:
    errors: List[str] = []
    settings = scout_settings(repo)
    audit = audit_facts.last_audit(repo)
    last = audit["date"] if audit else None
    watchlist = read_watchlist(repo, today)
    tools = upstreams_on_github(repo, errors)
    doubts: List[Optional[List[str]]] = [None for _ in tools]
    feeds: Dict[str, Any] = {"official_marketplace": None, "anthropic_skills": None}
    if not settings["enabled"]:
        errors.append(SWITCHED_OFF_NOTE)
    elif ask is None:
        errors.append(OFFLINE_NOTE)
    else:
        start = window_start(last, today)
        feeds["official_marketplace"] = attempt(errors, "official_marketplace", marketplace_feed, ask, start)
        feeds["anthropic_skills"] = attempt(errors, "anthropic_skills", skills_feed, ask, start, errors)
        doubts = owner_doubts(tools, ask, today, errors)
    due = watchlist["due"] if settings["enabled"] else []
    shown = due[:settings["max_looked_at"]]
    return {
        "today": today.isoformat(),
        "last_audit": last,
        "settings": settings,
        "watchlist": watchlist,
        "feeds": feeds,
        "owners": owner_rows(tools, doubts),
        "to_look_at": shown,
        "skipped": len(due) - len(shown),
        "errors": errors,
    }


def commit_sha(ask: Ask, slug: str, ref: str) -> str:
    endpoint = "repos/%s/commits/%s" % (slug, ref)
    sha = field(answer_of(ask, endpoint, dict), str, "sha")
    if sha is None or not FULL_SHA.match(sha):
        raise CallFailed("unexpected answer from %s" % endpoint)
    return sha


def recent_commits(ask: Ask, slug: str, subdir: Optional[str], today: dt.date) -> int:
    scope = "path=%s&" % quote(subdir, errors="surrogatepass") if subdir else ""
    commits = answer_of(ask, "repos/%s/commits?%sper_page=%d" % (slug, scope, COMMITS_PAGE), list)
    ages = [days_since(field(commit, str, "commit", "committer", "date"), today) for commit in commits]
    return sum(1 for age in ages if age is not None and age <= QUIET_DAYS)


def off_default_branch(ask: Ask, slug: str, sha: str) -> bool:
    endpoint = "repos/%s/compare/HEAD...%s" % (slug, sha)
    status = field(answer_of(ask, endpoint, dict), str, "status")
    if status is None:
        raise CallFailed("unexpected answer from %s" % endpoint)
    return status not in ("behind", "identical")


def files_at(ask: Ask, slug: str, sha: str) -> Tuple[List[Dict[str, Any]], bool]:
    endpoint = "repos/%s/git/trees/%s?recursive=1" % (slug, sha)
    tree = answer_of(ask, endpoint, dict)
    files = [entry for entry in field(tree, list, "tree") or [] if field(entry, str, "type") != "tree"]
    if not all(field(entry, str, "path") and FULL_SHA.match(field(entry, str, "sha") or "") for entry in files):
        raise CallFailed("unexpected answer from %s" % endpoint)
    return sorted(files, key=lambda entry: entry["path"]), tree.get("truncated") is True


def kind_of(entry: Dict[str, Any]) -> str:
    return KIND_BY_MODE.get(field(entry, str, "mode") or "", "file")


def is_inert(entry: Dict[str, Any]) -> bool:
    return kind_of(entry) == "file" and INERT_PATH.fullmatch(entry["path"]) is not None


def has_opaque_suffix(entry: Dict[str, Any]) -> bool:
    return entry["path"].lower().endswith(OPAQUE_SUFFIXES)


def is_searchable(entry: Dict[str, Any]) -> bool:
    small = (field(entry, int, "size") or 0) <= SEARCH_BYTES_LIMIT
    return small and kind_of(entry) in ("file", "executable") and not has_opaque_suffix(entry)


def described(entry: Dict[str, Any]) -> Dict[str, Any]:
    path = plain_path(entry["path"])
    return {
        "sha": entry["sha"],
        "size": field(entry, int, "size"),
        "kind": kind_of(entry),
        "path": path,
        "path_withheld": path is None,
    }


def cut_list(entries: List[Dict[str, Any]]) -> Dict[str, Any]:
    return {"count": len(entries), "files": [described(entry) for entry in entries[:FILE_LIST_LIMIT]]}


def nearest_licence_file(files: List[Dict[str, Any]], subdir: Optional[str]) -> Optional[Dict[str, Any]]:
    here = "%s/" % subdir if subdir else ""
    found = []
    for entry in files:
        folder, slash, name = entry["path"].rpartition("/")
        if is_licence_name(name) and here.startswith(folder + slash):
            found.append(entry)
    return min(found, key=lambda entry: (-entry["path"].count("/"), entry["path"]), default=None)


def leads_in(contents: List[Tuple[Dict[str, Any], bytes]]) -> Dict[str, Any]:
    texts = [(entry, content.decode("utf-8", errors="replace").split("\n")) for entry, content in contents]
    found = [
        {"sha": entry["sha"], "line": number, "pattern": name}
        for name, pattern in LEAD_PATTERNS
        for entry, lines in texts
        if name != "http_address" or entry["path"].lower().endswith(".md")
        for number, line in enumerate(lines, start=1)
        if pattern.search(line)
    ]
    return {"files_searched": len(contents), "count": len(found), "found": found[:LEAD_LIMIT]}


def search_files(ask: Ask, slug: str, files: List[Dict[str, Any]]) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    contents = [(entry, file_content(ask, "repos/%s/git/blobs/%s" % (slug, entry["sha"]))) for entry in files]
    return [entry for entry, content in contents if b"\0" in content], leads_in(contents)


def file_facts(ask: Ask, slug: str, sha: str, subdir: Optional[str], errors: List[str]) -> Dict[str, Any]:
    tree, truncated = files_at(ask, slug, sha)
    used = [entry for entry in tree if audit_facts.within_paths(entry["path"], [subdir] if subdir else [])]
    if not used:
        raise CallFailed("there is no file in the place to look at")
    if truncated:
        errors.append("files: GitHub cut the list of files short")
    to_read = [entry for entry in used if not is_inert(entry)]
    searched = [entry for entry in to_read if is_searchable(entry)][:SEARCH_LIMIT]
    with_nul, leads = attempt(errors, "leads", search_files, ask, slug, searched) or ([], None)
    licence_file = nearest_licence_file(tree, subdir)
    return {
        "file_count": len(used),
        "truncated": truncated,
        "licence_file": described(licence_file) if licence_file else None,
        "opaque": cut_list([
            entry for entry in to_read
            if has_opaque_suffix(entry) or (entry in with_nul and kind_of(entry) == "executable")
        ]),
        "to_read": cut_list(to_read),
        "leads": leads,
    }


def repository_facts(info: Optional[Dict[str, Any]], today: dt.date) -> Dict[str, Any]:
    return {
        "created_at": field(info, str, "created_at"),
        "pushed_at": field(info, str, "pushed_at"),
        "age_days": days_since(field(info, str, "created_at"), today),
        "archived": field(info, bool, "archived"),
        "fork": field(info, bool, "fork"),
        "parent": field(info, str, "parent", "full_name"),
        "licence": field(info, str, "license", "spdx_id"),
        "owner_type": field(info, str, "owner", "type"),
    }


def owner_login(info: Optional[Dict[str, Any]], slug: str) -> str:
    login = field(info, str, "owner", "login")
    return login if login is not None and OWNER_LOGIN.match(login) else slug.split("/")[0]


def moved_to(info: Optional[Dict[str, Any]], slug: str) -> Optional[str]:
    name = field(info, str, "full_name")
    return name if name is not None and name.lower() != slug.lower() else None


def verdict(fails: Optional[bool], otherwise: str = "pass") -> str:
    if fails is None:
        return "unknown"
    return "fail" if fails else otherwise


def any_fails(*facts: Optional[bool]) -> Optional[bool]:
    if any(fact is True for fact in facts):
        return True
    return None if any(fact is None for fact in facts) else False


def below(value: Optional[int], limit: int) -> Optional[bool]:
    return None if value is None else value < limit


def licence_fails(
    info: Optional[Dict[str, Any]], files: Dict[str, Any], named_file: Optional[Dict[str, Any]]
) -> Optional[bool]:
    if info is None or files["truncated"] is not False:
        return None
    nearest = files["licence_file"]
    if info.get("license") is None:
        return True if nearest is None else None
    same_text = nearest is not None and nearest["sha"] == field(named_file, str, "sha")
    return False if same_text and field(info, str, "license", "spdx_id") in PERMISSIVE_LICENCES else None


def has_opaque_code(files: Dict[str, Any]) -> Optional[bool]:
    all_known = files["truncated"] is False and files["leads"] is not None
    return any_fails(bool(field(files, int, "opaque", "count")), False if all_known else None)


def candidate_facts(
    repo: Path,
    ask: Optional[Ask],
    today: dt.date,
    candidate: str,
    slug: str,
    given_sha: Optional[str],
    subdir: Optional[str],
) -> Dict[str, Any]:
    errors: List[str] = []
    info: Optional[Dict[str, Any]] = None
    named_file: Optional[Dict[str, Any]] = None
    sha: Optional[str] = None
    off_branch: Optional[bool] = None
    account: Optional[Dict[str, Any]] = None
    commits: Optional[int] = None
    files: Optional[Dict[str, Any]] = None
    if ask is None:
        errors.append(OFFLINE_NOTE)
    else:
        info = attempt(errors, "repository", answer_of, ask, "repos/%s" % slug, dict)
        if field(info, dict, "license") is not None:
            named_file = attempt(errors, "licence", answer_of, ask, "repos/%s/license" % slug, dict)
        sha = attempt(errors, "sha", commit_sha, ask, slug, given_sha or "HEAD")
        if sha is not None:
            off_branch = attempt(errors, "default branch", off_default_branch, ask, slug, sha)
        account = attempt(errors, "account", answer_of, ask, "users/%s" % owner_login(info, slug), dict)
        commits = attempt(errors, "activity", recent_commits, ask, slug, subdir, today)
        if sha is not None:
            files = attempt(errors, "files", file_facts, ask, slug, sha, subdir, errors)
    files = files or dict.fromkeys(FILE_FACTS)
    repository = repository_facts(info, today)
    account_age = days_since(field(account, str, "created_at"), today)
    min_age_days = scout_settings(repo)["min_age_days"]
    too_young = any_fails(below(repository["age_days"], min_age_days), below(account_age, MIN_ACCOUNT_AGE_DAYS))
    unmaintained = any_fails(repository["archived"], None if commits is None else commits == 0)
    return {
        "candidate": candidate,
        "repo": slug,
        "moved_to": moved_to(info, slug),
        "sha": sha,
        "path": subdir,
        "today": today.isoformat(),
        "repository": repository,
        "account": {"created_at": field(account, str, "created_at"), "age_days": account_age},
        "activity": {"commits_on_path_90_days": commits},
        **files,
        "checks": {
            "original": verdict(any_fails(repository["fork"], off_branch), "read"),
            "age": verdict(too_young),
            "licence": verdict(licence_fails(info, files, named_file)),
            "maintained": verdict(unmaintained),
            "no_opaque_code": verdict(has_opaque_code(files), "read"),
            "nothing_fetched_at_run_time": "read",
        },
        "errors": errors,
    }


def candidate_argument(value: str) -> Tuple[str, str, Optional[str]]:
    slug, marker, sha = value.partition("@")
    if not REPO_SLUG.match(slug) or (marker and not GIVEN_SHA.match(sha)):
        raise argparse.ArgumentTypeError("expected OWNER/REPO or OWNER/REPO@SHA")
    return value, slug, sha.lower() or None


def day_argument(value: str) -> dt.date:
    day = whole_date(value)
    if day is None:
        raise argparse.ArgumentTypeError("expected a date as YYYY-MM-DD")
    return day


def refuse(problem: str) -> int:
    print(json.dumps({"error": problem}, indent=2))
    return 2


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Gather facts for the scouting step of a factory audit.",
        usage="%(prog)s --repo PATH [--candidate OWNER/REPO[@SHA] [--path SUBDIR]] "
              "[--offline] [--fixtures DIR] [--today YYYY-MM-DD]",
    )
    parser.add_argument("--repo", required=True, metavar="PATH", help="repository root")
    parser.add_argument("--candidate", type=candidate_argument, metavar="OWNER/REPO[@SHA]",
                        help="give facts about this candidate instead of the list of what to look at")
    parser.add_argument("--path", metavar="SUBDIR", help="the folder of the candidate inside its repository")
    parser.add_argument("--offline", action="store_true", help="make no network call")
    parser.add_argument("--fixtures", metavar="DIR", help="answer every call from the files in this folder")
    parser.add_argument("--today", type=day_argument, metavar="YYYY-MM-DD", help="the date to take as today, for tests")
    args = parser.parse_args(argv)
    if args.path is not None and args.candidate is None:
        parser.error("--path needs --candidate")
    repo = Path(args.repo).resolve()
    if not repo.is_dir():
        return refuse("repository directory not found")
    ask: Optional[Ask] = None if args.offline else ask_gh
    if args.fixtures is not None:
        if not Path(args.fixtures).is_dir():
            return refuse("fixtures directory not found")
        ask = ask_fixtures(Path(args.fixtures))
    today = args.today or audit_facts.local_now().date()
    if args.candidate is None:
        report = what_to_look_at(repo, ask, today)
    else:
        candidate, slug, given_sha = args.candidate
        report = candidate_facts(repo, ask, today, candidate, slug, given_sha, clean_subdir(args.path))
    sys.stdout.write(json.dumps(report, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
