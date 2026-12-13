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
from a candidate's repository is untrusted: the output holds facts, file
paths and matching lines cut to 160 characters, never a whole file, and no
star, download or install count. A folder in feeds is printed only when its
name is made of letters, digits and `._/-`, and is null otherwise. Exit
status is 0 whenever the script ran, and 2 for a usage error or a --repo or
--fixtures that is not a folder. --today replaces the local date; it exists
for tests.

--fixtures DIR answers every call from a file instead of `gh`, with or
without --offline. The file for a call is DIR/<name>.json, where <name> is
the endpoint (the last argument of `gh api`) with every character other than
a letter, a digit, `.`, `_` and `-` replaced by `_`. It holds the JSON the
call would return. The call `repos/acme/tool/git/trees/<sha>?recursive=1` is
answered from `repos_acme_tool_git_trees_<sha>_recursive_1.json`. A file
that is missing or not JSON is a failed call, and its error names the file.
A sha in an answer must be 40 lower-case hexadecimal characters, as GitHub
gives it: a commit answer without one is a failed call, and a file whose
blob sha is not one is not read.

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
  sha and path are null when the source does not give them in that form.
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

One candidate. Keys: candidate, repo, sha, path, today, repository, account,
activity, inventory, licence_file, hits, hits_skipped, files_read,
files_not_read, checks, errors. Of the settings only min_age_days counts
here.
- sha: the commit looked at, in full: the given one, else the head of the
  default branch.
- repository: created_at, pushed_at, age_days, archived, fork, parent,
  licence, owner_type. account: created_at and age_days of its owner.
- activity.commits_on_path_90_days: counted among the newest 100 commits to
  --path on the default branch, so 100 means 100 or more.
- inventory: files (a count), truncated, and a {count, paths} list, paths cut
  to 50, for each of manifests (.claude-plugin/plugin.json and
  marketplace.json), hooks (hooks/hooks.json), mcp (.mcp.json), bin (files
  under a bin/ folder), scripts (.sh .py .js .mjs .ts .ps1 .rb), binaries
  (.exe .dll .so .dylib .jar .zip .gz .tgz .whl .pyc .node .wasm), packages
  (package.json, requirements.txt, pyproject.toml, setup.py) and skills
  (SKILL.md). Only files under --path count.
- licence_file: the path of the nearest licence file in the folder of --path
  or in a folder above it (at the root when no --path is given), or null. It
  comes from the same tree and is not read.
- hits: {file, line, pattern, text}, at most 50; hits_skipped counts the
  rest. At most 40 files are read, in the order hooks, mcp, bin, skills,
  scripts, and none over 200,000 bytes. files_read and files_not_read are
  {count, paths} lists like those of the inventory. The patterns are
  pipe_to_shell (curl or wget on a line that pipes into sh, bash, zsh or
  python, or that one of the four runs as `$(...)` or `<(...)`),
  unpinned_runner (npx, uvx or pipx run with no `@<digit>` or `==<digit>`
  after it), package_install (pip install or npm install of a named
  package), git_clone, and url_in_config (an http or https URL in a hooks
  file or .mcp.json).
- checks: pass, fail or unknown for original (fails for a fork), age (fails
  when the repository is younger than min_age_days or its owner's account
  younger than 365 days), licence (fails when GitHub detects none and there
  is no licence_file; unknown when GitHub cannot name the one it found, and
  when it detects none but there is a licence_file for someone to read),
  maintained (fails when archived or without a commit on the path in 90
  days), no_opaque_code (fails when binaries is not empty) and
  nothing_fetched_at_run_time (fails on any hit). A check that does not fail
  is unknown when a fact it needs is missing. A truncated tree is such a
  missing fact for the last two, and for licence when GitHub detects none. A
  file that was not read is one for the last.
Calls: repos/<slug>, repos/<slug>/commits/<SHA or HEAD>, users/<owner>,
repos/<slug>/commits?path=<SUBDIR>&per_page=100 (without `path=<SUBDIR>&`
when no --path is given), repos/<slug>/git/trees/<sha>?recursive=1, and
repos/<slug>/git/blobs/<sha> for each file read.
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import json
import re
import sys
from pathlib import Path
from typing import Any, Callable, Dict, Iterator, List, Optional, Set, Tuple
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
PATH_LIST_LIMIT = 50
READ_LIMIT = 40
READ_BYTES_LIMIT = 200000
HIT_LIMIT = 50
HIT_TEXT_LIMIT = 160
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

INVENTORY_KINDS = ("manifests", "hooks", "mcp", "bin", "scripts", "binaries", "packages", "skills")
READ_ORDER = ("hooks", "mcp", "bin", "skills", "scripts")
CONFIG_KINDS = ("hooks", "mcp")
MANIFEST_NAMES = ("plugin.json", "marketplace.json")
SCRIPT_SUFFIXES = (".sh", ".py", ".js", ".mjs", ".ts", ".ps1", ".rb")
BINARY_SUFFIXES = (".exe", ".dll", ".so", ".dylib", ".jar", ".zip", ".gz", ".tgz", ".whl", ".pyc", ".node", ".wasm")
PACKAGE_FILES = ("package.json", "requirements.txt", "pyproject.toml", "setup.py")
LICENCE_NAMES = ("LICENSE", "LICENCE", "COPYING")

BETWEEN_WORDS = r"(?:\s+|[\"'],\s*[\"'])"
DOWNLOADER = r"(?:curl|wget)(?![\w-])"
SHELL = r"(?:sh|bash|zsh|python[0-9.]*)(?![\w-])"
DOWNLOAD = re.compile(r"(?<![\w.-])" + DOWNLOADER)
PIPE_INTO_SHELL = re.compile(r"(?<!\|)\|(?!\|)\s*(?:sudo\s+(?:-\S+\s+)*)?(?:[\w./-]{0,40}/)?" + SHELL)
SHELL_RUNS_DOWNLOAD = re.compile(
    r"(?<![\w.-])%s(?:\s+-[\w-]*)*\s*(?:[\"']\s*)?(?:\$\(|<\()\s*%s" % (SHELL, DOWNLOADER)
)
RUNNER = re.compile(r"(?<![\w.-])(?:npx|uvx|pipx%srun)(?![\w-])([^;&|`]*)" % BETWEEN_WORDS)
PINNED = re.compile(r"\S(?:@|==)\d")
INSTALL = re.compile(
    r"(?<![\w.-])(?:pip[0-9.]*%sinstall|npm%s(?:install|i|add))(?![\w-])([^;&|`]*)" % (BETWEEN_WORDS, BETWEEN_WORDS)
)
VALUE_FLAGS = frozenset((
    "-r", "--requirement", "-c", "--constraint", "-e", "--editable", "-t", "--target",
    "-i", "--index-url", "--extra-index-url", "-f", "--find-links", "--prefix", "--registry",
))
WORD_EDGES = "\"'`,[](){}"
GIT_CLONE = re.compile(r"(?<![\w.-])git%sclone(?![\w-])" % BETWEEN_WORDS)
URL = re.compile(r"https?://")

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


def cut_list(paths: List[str]) -> Dict[str, Any]:
    return {"count": len(paths), "paths": paths[:PATH_LIST_LIMIT]}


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


def added_plugin(entry: Dict[str, Any]) -> Dict[str, Any]:
    source = entry.get("source")
    folder = clean_subdir(source if isinstance(source, str) else field(source, str, "path"))
    description = field(entry, str, "description")
    sha = audit_facts.plugin_sha(entry) if isinstance(source, dict) else None
    return {
        "name": entry["name"],
        "description": description[:DESCRIPTION_LIMIT] if description is not None else None,
        "hosted_here": isinstance(source, str),
        "repo": github_slug(source),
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
        added_plugin(new_plugins[name]) for name in sorted(new_plugins)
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


def tree_blobs(ask: Ask, slug: str, sha: str) -> Tuple[Dict[str, Dict[str, Any]], bool]:
    endpoint = "repos/%s/git/trees/%s?recursive=1" % (slug, sha)
    tree = answer_of(ask, endpoint, dict)
    entries = field(tree, list, "tree")
    if entries is None:
        raise CallFailed("unexpected answer from %s" % endpoint)
    blobs = {
        entry["path"]: entry for entry in entries
        if field(entry, str, "type") == "blob" and field(entry, str, "path") is not None
    }
    return blobs, tree.get("truncated") is True


def licence_file_for(paths: List[str], subdir: Optional[str]) -> Optional[str]:
    here = "%s/" % subdir if subdir else ""
    found = [
        path for path in paths
        if here.startswith(path[:path.rfind("/") + 1]) and is_licence_name(path[path.rfind("/") + 1:])
    ]
    return min(found, key=lambda path: (-path.count("/"), path), default=None)


def kinds_of(path: str) -> List[str]:
    folders = path.split("/")
    name = folders.pop()
    folder = folders[-1] if folders else ""
    lowered = name.lower()
    kinds = {
        "manifests": folder == ".claude-plugin" and name in MANIFEST_NAMES,
        "hooks": folder == "hooks" and name == "hooks.json",
        "mcp": name == ".mcp.json",
        "bin": "bin" in folders,
        "scripts": lowered.endswith(SCRIPT_SUFFIXES),
        "binaries": lowered.endswith(BINARY_SUFFIXES),
        "packages": name in PACKAGE_FILES,
        "skills": name == "SKILL.md",
    }
    return [kind for kind in INVENTORY_KINDS if kinds[kind]]


def paths_by_kind(paths: List[str]) -> Dict[str, List[str]]:
    found: Dict[str, List[str]] = {kind: [] for kind in INVENTORY_KINDS}
    for path in sorted(paths):
        for kind in kinds_of(path):
            found[kind].append(path)
    return found


def pipes_download_to_shell(line: str) -> bool:
    download = DOWNLOAD.search(line)
    if download and PIPE_INTO_SHELL.search(line, download.end()):
        return True
    return SHELL_RUNS_DOWNLOAD.search(line) is not None


def runs_unpinned(line: str) -> bool:
    return any(not PINNED.search(match.group(1)) for match in RUNNER.finditer(line))


def names_a_package(arguments: str) -> bool:
    value_expected = False
    for word in (word.strip(WORD_EDGES) for word in arguments.split()):
        if not word:
            continue
        if value_expected:
            value_expected = False
        elif word in VALUE_FLAGS:
            value_expected = True
        elif not word.startswith(("-", ".", "/", "~")):
            return True
    return False


def installs_named_package(line: str) -> bool:
    return any(names_a_package(match.group(1)) for match in INSTALL.finditer(line))


def clones(line: str) -> bool:
    return GIT_CLONE.search(line) is not None


FETCH_PATTERNS: Tuple[Tuple[str, Callable[[str], bool]], ...] = (
    ("pipe_to_shell", pipes_download_to_shell),
    ("unpinned_runner", runs_unpinned),
    ("package_install", installs_named_package),
    ("git_clone", clones),
)


def patterns_in(line: str, in_config: bool) -> List[str]:
    names = [name for name, found in FETCH_PATTERNS if found(line)]
    if in_config and URL.search(line):
        names.append("url_in_config")
    return names


def hits_in(path: str, text: str, in_config: bool) -> Iterator[Dict[str, Any]]:
    for number, line in enumerate(text.split("\n"), start=1):
        for pattern in patterns_in(line, in_config):
            yield {"file": path, "line": number, "pattern": pattern, "text": line.strip()[:HIT_TEXT_LIMIT]}


def blob_text(ask: Ask, slug: str, sha: Any) -> str:
    if not isinstance(sha, str) or not FULL_SHA.match(sha):
        raise CallFailed("the tree names no blob for it")
    endpoint = "repos/%s/git/blobs/%s" % (slug, sha)
    blob = answer_of(ask, endpoint, dict)
    content = field(blob, str, "content")
    if content is None:
        raise CallFailed("unexpected answer from %s" % endpoint)
    if blob.get("encoding") != "base64":
        return content
    try:
        return base64.b64decode(content).decode("utf-8", errors="replace")
    except ValueError as exc:
        raise CallFailed("unexpected answer from %s" % endpoint) from exc


def search_files(
    ask: Ask,
    slug: str,
    blobs: Dict[str, Dict[str, Any]],
    found: Dict[str, List[str]],
    errors: List[str],
) -> Dict[str, Any]:
    order = list(dict.fromkeys(path for kind in READ_ORDER for path in found[kind]))
    config = {path for kind in CONFIG_KINDS for path in found[kind]}
    read: List[str] = []
    not_read: List[str] = []
    hits: List[Dict[str, Any]] = []
    calls = 0
    skipped = 0
    for path in order:
        size = blobs[path].get("size")
        if calls >= READ_LIMIT or (isinstance(size, int) and size > READ_BYTES_LIMIT):
            not_read.append(path)
            continue
        calls += 1
        text = attempt(errors, "file %s" % path, blob_text, ask, slug, blobs[path].get("sha"))
        if text is None:
            not_read.append(path)
            continue
        read.append(path)
        for hit in hits_in(path, text, path in config):
            if len(hits) < HIT_LIMIT:
                hits.append(hit)
            else:
                skipped += 1
    return {"hits": hits, "hits_skipped": skipped, "files_read": cut_list(read), "files_not_read": cut_list(not_read)}


def file_facts(ask: Ask, slug: str, sha: str, subdir: Optional[str], errors: List[str]) -> Dict[str, Any]:
    tree, truncated = tree_blobs(ask, slug, sha)
    scope = [subdir] if subdir else []
    blobs = {path: entry for path, entry in tree.items() if audit_facts.within_paths(path, scope)}
    if subdir and not blobs:
        errors.append("inventory: no file under %s" % subdir)
    found = paths_by_kind(list(blobs))
    lists = {kind: cut_list(found[kind]) for kind in INVENTORY_KINDS}
    return {
        "inventory": {"files": len(blobs), "truncated": truncated, **lists},
        "licence_file": licence_file_for(list(tree), subdir),
        **search_files(ask, slug, blobs, found, errors),
    }


def unknown_file_facts() -> Dict[str, Any]:
    return {
        "inventory": {"files": None, "truncated": None, **{kind: None for kind in INVENTORY_KINDS}},
        "licence_file": None,
        "hits": None,
        "hits_skipped": None,
        "files_read": None,
        "files_not_read": None,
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


def verdict(fails: Optional[bool]) -> str:
    if fails is None:
        return "unknown"
    return "fail" if fails else "pass"


def any_fails(*facts: Optional[bool]) -> Optional[bool]:
    if any(fact is True for fact in facts):
        return True
    return None if any(fact is None for fact in facts) else False


def below(value: Optional[int], limit: int) -> Optional[bool]:
    return None if value is None else value < limit


def unknown_when(doubtful: bool) -> Optional[bool]:
    return None if doubtful else False


def licence_fails(info: Optional[Dict[str, Any]], files: Dict[str, Any]) -> Optional[bool]:
    if info is None:
        return None
    if info.get("license") is not None:
        return unknown_when(field(info, str, "license", "spdx_id") in (None, "NOASSERTION"))
    inventory = files["inventory"]
    whole_tree = inventory["files"] is not None and not inventory["truncated"]
    return True if whole_tree and files["licence_file"] is None else None


def opaque_code(files: Dict[str, Any]) -> Optional[bool]:
    inventory = files["inventory"]
    if inventory["files"] is None:
        return None
    return any_fails(inventory["binaries"]["count"] > 0, unknown_when(inventory["truncated"]))


def fetches_at_run_time(files: Dict[str, Any]) -> Optional[bool]:
    if files["hits"] is None:
        return None
    unsearched = files["inventory"]["truncated"] or files["files_not_read"]["count"] > 0
    return any_fails(bool(files["hits"]), unknown_when(unsearched))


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
    sha: Optional[str] = None
    account: Optional[Dict[str, Any]] = None
    commits: Optional[int] = None
    files: Optional[Dict[str, Any]] = None
    if ask is None:
        errors.append(OFFLINE_NOTE)
    else:
        info = attempt(errors, "repository", answer_of, ask, "repos/%s" % slug, dict)
        sha = attempt(errors, "sha", commit_sha, ask, slug, given_sha or "HEAD")
        account = attempt(errors, "account", answer_of, ask, "users/%s" % owner_login(info, slug), dict)
        commits = attempt(errors, "activity", recent_commits, ask, slug, subdir, today)
        if sha is not None:
            files = attempt(errors, "inventory", file_facts, ask, slug, sha, subdir, errors)
    files = files or unknown_file_facts()
    repository = repository_facts(info, today)
    account_age = days_since(field(account, str, "created_at"), today)
    min_age_days = scout_settings(repo)["min_age_days"]
    too_young = any_fails(below(repository["age_days"], min_age_days), below(account_age, MIN_ACCOUNT_AGE_DAYS))
    unmaintained = any_fails(repository["archived"], None if commits is None else commits == 0)
    return {
        "candidate": candidate,
        "repo": slug,
        "sha": sha,
        "path": subdir,
        "today": today.isoformat(),
        "repository": repository,
        "account": {"created_at": field(account, str, "created_at"), "age_days": account_age},
        "activity": {"commits_on_path_90_days": commits},
        **files,
        "checks": {
            "original": verdict(repository["fork"]),
            "age": verdict(too_young),
            "licence": verdict(licence_fails(info, files)),
            "maintained": verdict(unmaintained),
            "no_opaque_code": verdict(opaque_code(files)),
            "nothing_fetched_at_run_time": verdict(fetches_at_run_time(files)),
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
