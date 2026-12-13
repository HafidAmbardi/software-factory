#!/usr/bin/env python3
"""Gather facts for a factory audit and print them as one JSON object.

Usage: audit_facts.py [--repo PATH] [--offline] [--claude-bin PATH]

The script never writes. With --offline it makes no network call. Network
calls go through the `gh` command only; when `gh` is missing or fails, the
affected upstream entry carries an `error` string and the script continues.
It runs whether or not `.factory/config.json` exists; defaults apply when it
does not.

Output keys: generated_at, repo, claude_code, last_audit,
days_since_last_audit, upstreams (only when toolbox.json exists), jobs,
skills, description_budget, instructions, dead_references, config, overdue,
prompt_budget, evals, handled_by_pull_request.
See docs/reference.md, section 5, for the meaning of each key. Paths in the
output are relative to the repository; `repo` is the directory name only.
Exit status is 0 whenever the script ran.
"""
from __future__ import annotations

import argparse
import ast
import datetime as dt
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, Iterator, List, Optional, Set, Tuple
from urllib.parse import unquote

DESCRIPTION_LIMIT = 1536
INSTRUCTION_LINE_BUDGET = 150
CHANGED_PATHS_LIMIT = 50
GITHUB_COMPARE_FILES_LIMIT = 300
GH_TIMEOUT_SECONDS = 20
GIT_TIMEOUT_SECONDS = 20
OFFICIAL_MARKETPLACE_ARGS = [
    "api",
    "-H",
    "Accept: application/vnd.github.raw",
    "repos/anthropics/claude-plugins-official/contents/.claude-plugin/marketplace.json",
]
DATE_PREFIX = re.compile(r"^(\d{4}-\d{2}-\d{2})")
FRONT_KEY = re.compile(r"^([A-Za-z0-9_-]+)\s*:\s*(.*)$")
INLINE_LINK = re.compile(r"!?\[[^\]]*\]\(\s*(<[^>]*>|[^)\s]+)(?:\s+(?:\"[^\"]*\"|'[^']*'))?\s*\)")
REFERENCE_LINK = re.compile(r"^\s{0,3}\[[^\]]+\]:\s*(<[^>]*>|\S+)")
INLINE_CODE = re.compile(r"`+[^`]*`+")
INSTRUCTION_FILES = (("CLAUDE.md", ".claude/CLAUDE.md", "CLAUDE.local.md"), ("AGENTS.md", ".claude/AGENTS.md"))
IMPORT = re.compile(r"(?:^|\s)@((?:\\ |\S)+)")
IMPORT_HOPS = 4
COMMENT_BLOCK = re.compile(
    r"(^[ \t]*(```|~~~).*?^[ \t]*\2)|^[ \t]*<!--.*?-->[ \t]*(?:\n|\Z)", re.DOTALL | re.MULTILINE
)
FACTORY_MENTION = re.compile(r"(?<![\w/])/factory:([a-z0-9][a-z0-9_-]*)")
URL_SCHEME = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")
SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", ".mypy_cache", ".pytest_cache"}
TOP_LEVEL_EXCLUDED = {"reports", "research_notes"}
DESCRIPTION_WORD = re.compile(r"[^\W_]+")
SIMILARITY_THRESHOLD = 0.5
FINDINGS_FILE = "docs/factory/findings.md"
HANDLED_LINE = re.compile(r"^\s*[-*]\s*(.*\s->\s*pull request #\d+)\s*$")
DEFAULT_BUDGET = {"session_start_characters": 5400, "description_characters": 350, "listed_skills": 5}

CONFIG_SCHEMA: Dict[str, Any] = {
    "version": int,
    "verify": {"quick": str, "full": str},
    "risk_paths": list,
    "protected_paths": list,
    "review": {"max_rounds": int},
    "pull_requests": {"fast_lane": bool},
    "queue": {"wip_limit": int, "max_attempts": int},
    "trust_level": int,
    "routing": {"reminder": str},
    "hooks": {
        "verify_on_stop": bool,
        "verify_timeout_seconds": "number",
        "max_stop_blocks": int,
        "guard_bash": bool,
    },
    "guard": {"allow": list},
    "cadence": {"audit_days": "number", "improve_days": "number"},
    "improve": {
        "max_changes_per_cycle": int,
        "min_evidence": int,
        "cooldown_days": "number",
        "pause_after_no_change_cycles": int,
        "max_cost_usd": "number",
    },
    "alarms": {
        "min_prs": int,
        "first_pass_ci_rate_min": "number",
        "revert_rate_max": "number",
        "relative_drop": "number",
    },
    "budget": {"session_start_characters": int, "description_characters": int, "listed_skills": int},
    "scout": {
        "enabled": bool,
        "max_looked_at": int,
        "max_proposals": int,
        "min_age_days": int,
        "recheck_days": int,
    },
    "sweep": {"writes": str, "max_items": int, "stale_days": int, "trusted_logins": list},
}
DEFAULT_CADENCE = {"audit_days": 30, "improve_days": 14}


class _GhError(Exception):
    pass


def run_gh(args: List[str]) -> Any:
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
    if completed.returncode != 0:
        raise _GhError("gh exited with status %d" % completed.returncode)
    try:
        return json.loads(completed.stdout)
    except ValueError as exc:
        raise _GhError("gh returned output that is not JSON") from exc


def local_now() -> dt.datetime:
    return dt.datetime.now().astimezone()


def iso_utc(moment: dt.datetime) -> str:
    return moment.astimezone(dt.timezone.utc).replace(microsecond=0).strftime("%Y-%m-%dT%H:%M:%SZ")


def read_text(path: Path) -> Optional[str]:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None


def read_bytes(path: Path) -> bytes:
    try:
        return path.read_bytes()
    except OSError:
        return b""


def read_json(path: Path) -> Tuple[Any, Optional[str]]:
    text = read_text(path)
    if text is None:
        return None, "cannot be read"
    try:
        return json.loads(text), None
    except (ValueError, RecursionError) as exc:
        return None, "is not valid JSON (%s)" % exc


def strip_quotes(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
        return value[1:-1]
    return value


def split_front_matter(text: str) -> Tuple[Dict[str, str], List[str], bool]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, lines, False
    end = None
    for index in range(1, len(lines)):
        if lines[index].strip() == "---":
            end = index
            break
    if end is None:
        return {}, lines, False
    fields: Dict[str, str] = {}
    current: Optional[str] = None
    for line in lines[1:end]:
        match = FRONT_KEY.match(line)
        if match and not line[:1].isspace():
            current = match.group(1)
            raw = match.group(2).strip()
            if raw in (">", "|", ">-", "|-", ">+", "|+"):
                raw = ""
            fields[current] = strip_quotes(raw)
        elif current is not None and line.strip():
            joined = (fields[current] + " " + line.strip()).strip()
            fields[current] = joined
    return fields, lines[end + 1:], True


def parse_date(value: Any) -> Optional[dt.date]:
    if not isinstance(value, str):
        return None
    match = DATE_PREFIX.match(value.strip())
    if not match:
        return None
    try:
        return dt.date.fromisoformat(match.group(1))
    except ValueError:
        return None


def parse_sha_map(value: str) -> Dict[str, str]:
    result: Dict[str, str] = {}
    for part in value.split(","):
        if "=" not in part:
            continue
        name, sha = part.split("=", 1)
        if name.strip():
            result[name.strip()] = sha.strip()
    return result


def is_truthy(value: Optional[str]) -> bool:
    return value is not None and value.strip().lower() in ("true", "yes", "on", "1")


def claude_version(claude_bin: Optional[str]) -> Optional[str]:
    running = os.environ.get("CLAUDE_CODE_EXECPATH") or "claude"
    binary = claude_bin or shutil.which(running) or shutil.which("claude")
    if not binary:
        return None
    try:
        completed = subprocess.run(
            [binary, "--version"], capture_output=True, text=True, timeout=15
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if completed.returncode != 0:
        return None
    match = re.search(r"\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?", completed.stdout)
    return match.group(0) if match else None


def load_config(repo: Path) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    path = repo / ".factory" / "config.json"
    if not path.is_file():
        return {"present": False, "errors": []}, {}
    data, problem = read_json(path)
    if problem:
        return {"present": True, "errors": [".factory/config.json " + problem]}, {}
    if not isinstance(data, dict):
        return {"present": True, "errors": [".factory/config.json is not a JSON object"]}, {}
    return {"present": True, "errors": config_errors(data, CONFIG_SCHEMA, "")}, data


def type_matches(value: Any, expected: Any) -> bool:
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected is int:
        return isinstance(value, int) and not isinstance(value, bool)
    return isinstance(value, expected)


def type_name(expected: Any) -> str:
    if isinstance(expected, dict):
        return "object"
    if expected == "number":
        return "number"
    return {int: "integer", str: "string", bool: "boolean", list: "list"}.get(expected, "value")


def config_errors(data: Dict[str, Any], schema: Dict[str, Any], prefix: str) -> List[str]:
    errors: List[str] = []
    for key in sorted(data):
        label = prefix + key
        if key not in schema:
            errors.append("unknown key: %s" % label)
            continue
        expected = schema[key]
        value = data[key]
        if isinstance(expected, dict):
            if not isinstance(value, dict):
                errors.append("wrong type: %s should be an object" % label)
            else:
                errors.extend(config_errors(value, expected, label + "."))
        elif not type_matches(value, expected):
            errors.append("wrong type: %s should be a %s" % (label, type_name(expected)))
    return errors


def cadence_days(config: Dict[str, Any], key: str) -> float:
    cadence = config.get("cadence")
    if isinstance(cadence, dict):
        value = cadence.get(key)
        if type_matches(value, "number"):
            return float(value)
    return float(DEFAULT_CADENCE[key])


def dated_files(directory: Path, pattern: str) -> List[Path]:
    if not directory.is_dir():
        return []
    return sorted(p for p in directory.glob(pattern) if p.is_file())


def last_audit(repo: Path) -> Optional[Dict[str, Any]]:
    candidates = [
        p for p in dated_files(repo / "docs" / "factory" / "audits", "*.md")
        if parse_date(p.name) is not None
    ]
    if not candidates:
        return None
    newest = max(candidates, key=lambda p: (parse_date(p.name), p.name))
    fields, _, _ = split_front_matter(read_text(newest) or "")
    front_date = parse_date(fields.get("date"))
    audit_date = front_date or parse_date(newest.name)
    return {
        "file": newest.relative_to(repo).as_posix(),
        "date": audit_date.isoformat() if audit_date else None,
        "claude_code_version": fields.get("claude_code_version") or None,
        "upstream_shas": parse_sha_map(fields.get("upstream_shas", "")),
    }


def newest_experiment_date(repo: Path) -> Optional[dt.date]:
    newest: Optional[dt.date] = None
    for path in dated_files(repo / "docs" / "factory" / "experiments", "*.md"):
        if not re.match(r"^\d{4}-", path.name):
            continue
        fields, _, _ = split_front_matter(read_text(path) or "")
        opened = parse_date(fields.get("opened"))
        if opened and (newest is None or opened > newest):
            newest = opened
    return newest


def is_overdue(last: Optional[dt.date], today: dt.date, days: float) -> bool:
    if last is None:
        return True
    return (today - last).days > days


def find_plugin_entry(marketplace: Any, name: str) -> Optional[Dict[str, Any]]:
    if not isinstance(marketplace, dict):
        return None
    plugins = marketplace.get("plugins")
    if not isinstance(plugins, list):
        return None
    for entry in plugins:
        if isinstance(entry, dict) and entry.get("name") == name:
            return entry
    return None


def plugin_sha(entry: Optional[Dict[str, Any]]) -> Optional[str]:
    if entry is None:
        return None
    source = entry.get("source")
    if isinstance(source, dict) and isinstance(source.get("sha"), str):
        return source["sha"]
    if isinstance(entry.get("sha"), str):
        return entry["sha"]
    return None


def within_paths(filename: str, paths: List[str]) -> bool:
    if not paths:
        return True
    for prefix in paths:
        clean = prefix.strip("/")
        if not clean or filename == clean or filename.startswith(clean + "/"):
            return True
    return False


def gh_field(gh: Callable[[List[str]], Any], args: List[str], *keys: str) -> Any:
    value = gh(args)
    for key in keys:
        if not isinstance(value, dict) or key not in value:
            raise _GhError("unexpected response from gh api %s" % args[-1])
        value = value[key]
    return value


def upstream_facts(
    entry: Dict[str, Any],
    local_marketplace: Any,
    offline: bool,
    gh: Callable[[List[str]], Any],
    official_cache: Dict[str, Any],
) -> Dict[str, Any]:
    name = entry.get("name")
    tracking = entry.get("tracking")
    pinned = entry.get("pinned_sha")
    raw_paths = entry.get("paths")
    paths = [p for p in raw_paths if isinstance(p, str)] if isinstance(raw_paths, list) else []
    facts: Dict[str, Any] = {
        "name": name,
        "tracking": tracking,
        "pinned_sha": pinned,
        "head_sha": None,
        "behind": None,
        "changed_paths": None,
        "license_now": None,
        "license_changed": None,
        "marketplace_pin": None,
        "pin_mismatch": None,
        "error": None,
    }
    errors: List[str] = []
    if tracking == "pinned":
        facts["marketplace_pin"] = plugin_sha(find_plugin_entry(local_marketplace, name))
        facts["pin_mismatch"] = facts["marketplace_pin"] != pinned
    elif tracking not in ("official-marketplace", "playbook"):
        errors.append("unknown tracking value")
    if offline:
        facts["error"] = "; ".join(errors) or None
        return facts
    if tracking == "official-marketplace":
        if "data" not in official_cache and "error" not in official_cache:
            try:
                official_cache["data"] = gh(OFFICIAL_MARKETPLACE_ARGS)
            except _GhError as exc:
                official_cache["error"] = str(exc)
        if "error" in official_cache:
            errors.append("official marketplace: %s" % official_cache["error"])
        else:
            pin = plugin_sha(find_plugin_entry(official_cache["data"], name))
            facts["marketplace_pin"] = pin
            if pin is None:
                errors.append("official marketplace: no pinned sha for this plugin")
            else:
                facts["pin_mismatch"] = pin != pinned
    repo_slug = entry.get("repo")
    if not isinstance(repo_slug, str) or "/" not in repo_slug:
        errors.append("no repo in toolbox.json")
    else:
        head: Optional[str] = None
        try:
            branch = gh_field(gh, ["api", "repos/%s" % repo_slug], "default_branch")
            head = gh_field(gh, ["api", "repos/%s/commits/%s" % (repo_slug, branch)], "sha")
            facts["head_sha"] = head
        except _GhError as exc:
            errors.append("head: %s" % exc)
        if head and isinstance(pinned, str) and pinned:
            if head == pinned:
                facts["behind"] = 0
                facts["changed_paths"] = []
            else:
                try:
                    compare = gh(["api", "repos/%s/compare/%s...%s" % (repo_slug, pinned, head)])
                    if not isinstance(compare, dict):
                        raise _GhError("unexpected response from gh api compare")
                    behind = compare.get("ahead_by")
                    facts["behind"] = behind if isinstance(behind, int) else None
                    files = compare.get("files") if isinstance(compare.get("files"), list) else []
                    names = [
                        f["filename"] for f in files
                        if isinstance(f, dict) and isinstance(f.get("filename"), str)
                    ]
                    facts["changed_paths"] = [n for n in names if within_paths(n, paths)][:CHANGED_PATHS_LIMIT]
                    if len(files) >= GITHUB_COMPARE_FILES_LIMIT:
                        errors.append(
                            "compare: GitHub names only the first %d changed files, so changed_paths can miss some. "
                            "Read each of the entry's paths at both commits" % GITHUB_COMPARE_FILES_LIMIT
                        )
                except _GhError as exc:
                    errors.append("compare: %s" % exc)
        elif head:
            errors.append("no pinned_sha in toolbox.json")
        try:
            license_now = gh_field(gh, ["api", "repos/%s/license" % repo_slug], "license", "spdx_id")
            facts["license_now"] = license_now if isinstance(license_now, str) else None
        except _GhError as exc:
            errors.append("license: %s" % exc)
        recorded = entry.get("license")
        if facts["license_now"] and isinstance(recorded, str) and recorded:
            facts["license_changed"] = facts["license_now"] != recorded
    facts["error"] = "; ".join(errors) or None
    return facts


def tool_lists(toolbox: Dict[str, Any]) -> Iterator[Dict[str, Any]]:
    for group in ("upstream", "builtin", "local"):
        items = toolbox.get(group)
        if isinstance(items, list):
            for item in items:
                if isinstance(item, dict):
                    yield item


def duplicate_jobs(toolbox: Dict[str, Any]) -> List[Dict[str, Any]]:
    owners: Dict[str, List[str]] = {}
    for tool in tool_lists(toolbox):
        jobs = tool.get("jobs")
        if not isinstance(jobs, list):
            continue
        tool_name = str(tool.get("name"))
        for job in dict.fromkeys(j for j in jobs if isinstance(j, str)):
            owners.setdefault(job, []).append(tool_name)
    return [{"job": job, "tools": tools} for job, tools in sorted(owners.items()) if len(tools) > 1]


def distinct_files(paths: Iterable[Path], known: Iterable[Path] = ()) -> List[Path]:
    seen = {path.resolve() for path in known}
    distinct: List[Path] = []
    for path in sorted(paths):
        if path.is_file() and path.resolve() not in seen:
            seen.add(path.resolve())
            distinct.append(path)
    return distinct


def skill_files(repo: Path) -> List[Tuple[Path, Optional[Path]]]:
    found: List[Tuple[Path, Optional[Path]]] = []
    plugins = repo / "plugins"
    if plugins.is_dir():
        for plugin in sorted(p for p in plugins.iterdir() if p.is_dir()):
            skills_dir = plugin / "skills"
            if skills_dir.is_dir():
                for skill in sorted(skills_dir.rglob("SKILL.md")):
                    if "templates" not in skill.relative_to(skills_dir).parts:
                        found.append((skill, plugin))
    own = distinct_files((repo / ".claude" / "skills").glob("*/SKILL.md"), [path for path, _ in found])
    return found + [(path, None) for path in own]


def has_evals(plugin: Optional[Path], skill_name: str) -> bool:
    if plugin is None or not skill_name:
        return False
    evals = plugin / "evals"
    if not evals.is_dir():
        return False
    return any(
        p.is_dir() and (p.name == skill_name or p.name.startswith(skill_name + "-")) for p in evals.iterdir()
    )


def folder_hash(folder: Path) -> str:
    combined = hashlib.sha256()
    for path in sorted(folder.rglob("*"), key=lambda path: path.as_posix()):
        relative = path.relative_to(folder)
        cached = path.suffix == ".pyc" or not SKIP_DIRS.isdisjoint(relative.parts)
        if path.is_file() and not cached and not path.name.startswith("."):
            content = hashlib.sha256(read_bytes(path)).hexdigest()
            combined.update(os.fsencode(relative.as_posix()) + b"\0" + content.encode("ascii") + b"\n")
    return combined.hexdigest()


def skill_record(path: Path, plugin: Optional[Path]) -> Dict[str, Any]:
    fields, body, _ = split_front_matter(read_text(path) or "")
    return {
        "name": fields.get("name") or path.parent.name,
        "file": path,
        "plugin": plugin,
        "description": fields.get("description") or next((line.strip() for line in body if line.strip()), ""),
        "when_to_use": fields.get("when_to_use", ""),
        "body_lines": len(body),
        "model_invocable": not is_truthy(fields.get("disable-model-invocation")),
    }


def skill_records(repo: Path) -> List[Dict[str, Any]]:
    return [dict(skill_record(path, plugin), hash=folder_hash(path.parent)) for path, plugin in skill_files(repo)]


def command_records(repo: Path) -> List[Dict[str, Any]]:
    folder = repo / ".claude" / "commands"
    return [
        dict(skill_record(path, None), name=":".join(path.relative_to(folder).with_suffix("").parts))
        for path in distinct_files(folder.rglob("*.md"))
    ]


def description_length(record: Dict[str, Any]) -> int:
    return len(record["description"]) + len(record["when_to_use"])


def skill_facts(repo: Path, records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return [
        {
            "name": record["name"],
            "path": record["file"].relative_to(repo).as_posix(),
            "description_chars": description_length(record),
            "body_lines": record["body_lines"],
            "model_invocable": record["model_invocable"],
            "has_evals": has_evals(record["plugin"], record["name"]),
            "hash": record["hash"],
        }
        for record in records
    ]


def manifest_plugins(repo: Path) -> List[Tuple[Path, str]]:
    plugins = repo / "plugins"
    if not plugins.is_dir():
        return []
    found: List[Tuple[Path, str]] = []
    for folder in sorted(p for p in plugins.iterdir() if p.is_dir()):
        manifest = folder / ".claude-plugin" / "plugin.json"
        if not manifest.is_file():
            continue
        data, _ = read_json(manifest)
        name = data.get("name") if isinstance(data, dict) else None
        found.append((folder, name if isinstance(name, str) and name else folder.name))
    return found


def lines_without_code(text: str) -> Iterator[Tuple[str, str]]:
    fence = ""
    for line in text.splitlines():
        marker = line.lstrip()[:3]
        if marker in ("```", "~~~") and fence in ("", marker):
            fence = "" if fence else marker
            yield line, ""
        else:
            yield line, "" if fence else INLINE_CODE.sub("", line)


def imported_files(text: str, folder: Path) -> List[Path]:
    names = [name.replace("\\ ", " ") for _, visible in lines_without_code(text) for name in IMPORT.findall(visible)]
    return [folder / name for name in names if os.path.isfile(folder / name)]


def session_start_files(repo: Path) -> Iterator[Tuple[Path, str]]:
    groups = [[repo / name for name in names if (repo / name).is_file()] for names in INSTRUCTION_FILES]
    for path in groups[0] or groups[1]:
        yield path, read_text(path) or ""
    for path in distinct_files((repo / ".claude" / "rules").rglob("*.md")):
        fields, body, _ = split_front_matter(read_text(path) or "")
        if not fields.get("paths"):
            yield path, "".join(line + "\n" for line in body)


def instruction_characters(repo: Path) -> List[Dict[str, Any]]:
    results: List[Dict[str, Any]] = []
    seen: Set[Path] = set()
    waiting = [(path, text, 0) for path, text in session_start_files(repo)]
    for path, text, hops in waiting:
        real = path.resolve()
        if real in seen or repo.resolve() not in real.parents:
            continue
        seen.add(real)
        text = COMMENT_BLOCK.sub(r"\1", text)
        results.append({"path": real.relative_to(repo.resolve()).as_posix(), "characters": len(text)})
        if hops < IMPORT_HOPS:
            waiting.extend((file, read_text(file) or "", hops + 1) for file in imported_files(text, real.parent))
    return results


def routing_note_length(plugin: Path) -> Optional[int]:
    text = read_text(plugin / "hooks" / "hook_context.py")
    if text is None:
        return None
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError):
        return None
    length: Optional[int] = None
    for node in tree.body:
        if isinstance(node, ast.Assign):
            targets, value = node.targets, node.value
        elif isinstance(node, ast.AnnAssign) and node.value is not None:
            targets, value = [node.target], node.value
        else:
            continue
        if not any(isinstance(t, ast.Name) and t.id == "ROUTING_NOTE" for t in targets):
            continue
        try:
            literal = ast.literal_eval(value)
        except ValueError:
            continue
        if isinstance(literal, str):
            length = len(literal)
    return length


def routing_reminder(repo: Path, config: Dict[str, Any]) -> Any:
    if not (repo / ".factory" / "config.json").is_file():
        return "off"
    routing = config.get("routing")
    if isinstance(routing, dict) and "reminder" in routing:
        return routing["reminder"]
    return "session"


def budget_limits(config: Dict[str, Any]) -> Dict[str, int]:
    block = config.get("budget")
    limits = dict(DEFAULT_BUDGET)
    if isinstance(block, dict):
        for key in limits:
            if type_matches(block.get(key), int):
                limits[key] = block[key]
    return limits


def description_words(text: str) -> set:
    return {word for word in DESCRIPTION_WORD.findall(text.lower()) if len(word) >= 3}


def similar_descriptions(records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    words = [(record["name"], description_words(record["description"])) for record in records]
    pairs: List[Tuple[float, str, str]] = []
    for index, (first, first_words) in enumerate(words):
        for second, second_words in words[index + 1:]:
            union = first_words | second_words
            if not union:
                continue
            overlap = len(first_words & second_words) / len(union)
            if overlap >= SIMILARITY_THRESHOLD:
                pairs.append((overlap, first, second))
    pairs.sort(key=lambda pair: (-pair[0], pair[1], pair[2]))
    return [{"skills": [first, second], "overlap": round(overlap, 2)} for overlap, first, second in pairs]


def records_of(records: List[Dict[str, Any]], plugin: Optional[Path]) -> List[Dict[str, Any]]:
    return [record for record in records if record["plugin"] == plugin]


def listing(plugin: Optional[str], skills: List[Dict[str, Any]]) -> Dict[str, Any]:
    characters = sum(len(skill["name"]) + min(description_length(skill), DESCRIPTION_LIMIT) for skill in skills)
    return {"plugin": plugin, "skills": len(skills), "characters": characters}


def prompt_budget(repo: Path, config: Dict[str, Any], records: List[Dict[str, Any]]) -> Dict[str, Any]:
    reminder = routing_reminder(repo, config)
    limits = budget_limits(config)
    instructions = instruction_characters(repo)
    listed: List[Dict[str, Any]] = []
    hook_notes: List[Dict[str, Any]] = []
    invocable_all: List[Dict[str, Any]] = []
    for folder, name in manifest_plugins(repo):
        invocable = [r for r in records_of(records, folder) if r["model_invocable"]]
        invocable_all.extend(invocable)
        listed.append(listing(name, invocable))
        note = routing_note_length(folder)
        if note is not None:
            hook_notes.append({
                "plugin": name,
                "per_prompt_characters": note if reminder == "prompt" else 0,
                "session_start_characters": note if reminder == "session" else 0,
            })
    own = records_of(records, None)
    skill_names = {record["name"] for record in own}
    own += [record for record in command_records(repo) if record["name"] not in skill_names]
    invocable = [record for record in own if record["model_invocable"]]
    if invocable:
        invocable_all.extend(invocable)
        listed.append(listing(None, invocable))
    session_start = (
        sum(entry["characters"] for entry in instructions)
        + sum(entry["characters"] for entry in listed)
        + sum(entry["session_start_characters"] for entry in hook_notes)
    )
    per_prompt = sum(entry["per_prompt_characters"] for entry in hook_notes)
    over: List[str] = []
    if session_start > limits["session_start_characters"]:
        over.append("Session-start text is %d characters, over the limit of %d."
                    % (session_start, limits["session_start_characters"]))
    for record in invocable_all:
        length = description_length(record)
        if length > limits["description_characters"]:
            over.append("The description of skill %s is %d characters, over the limit of %d."
                        % (record["name"], length, limits["description_characters"]))
    for entry in listed:
        if entry["plugin"] and entry["skills"] > limits["listed_skills"]:
            over.append("Plugin %s lists %d model-invocable skills, over the limit of %d."
                        % (entry["plugin"], entry["skills"], limits["listed_skills"]))
    if per_prompt > 0:
        over.append("The routing note adds %d characters to every prompt; the target is 0." % per_prompt)
    return {
        "instruction_characters": instructions,
        "listed": listed,
        "hook_notes": hook_notes,
        "session_start_characters": session_start,
        "per_prompt_characters": per_prompt,
        "similar_descriptions": similar_descriptions(invocable_all),
        "limits": limits,
        "over": over,
    }


def front_matter_list(value: str) -> List[str]:
    value = value.strip()
    if value.startswith("[") and value.endswith("]"):
        parts = value[1:-1].split(",")
    elif value.startswith("- "):
        parts = re.split(r"(?:^|\s)-\s+", value)
    else:
        parts = [value]
    return [strip_quotes(part) for part in parts if strip_quotes(part)]


def eval_cases(plugin: Path) -> List[Dict[str, Any]]:
    evals = plugin / "evals"
    if not evals.is_dir():
        return []
    cases: List[Dict[str, Any]] = []
    for folder in sorted(p for p in evals.iterdir() if p.is_dir() and p.name != "results"):
        prompt = folder / "prompt.md"
        if not prompt.is_file():
            continue
        fields, _, _ = split_front_matter(read_text(prompt) or "")
        cases.append({
            "name": fields.get("name") or folder.name,
            "folder": folder.name,
            "tags": front_matter_list(fields.get("tags", "")),
        })
    return cases


def case_covers(case: Dict[str, Any], skill: str) -> bool:
    return case["folder"] == skill or case["folder"].startswith(skill + "-") or skill in case["tags"]


def field(data: Any, *keys: str) -> Any:
    for key in keys:
        if not isinstance(data, dict):
            return None
        data = data.get(key)
    return data


def newest_results(repo: Path) -> Tuple[Dict[str, Dict[str, Any]], List[str]]:
    results: Dict[str, Dict[str, Any]] = {}
    problems: List[str] = []
    for path in dated_files(repo / "docs" / "factory" / "evals", "????-??-??*.json"):
        name = path.relative_to(repo).as_posix()
        data, problem = read_json(path)
        if problem or field(data, "schemaVersion") != 1:
            problems.append("%s %s" % (name, problem or "is not a record with schemaVersion 1"))
            continue
        cases = data.get("cases")
        for case in cases if isinstance(cases, list) else []:
            if not isinstance(field(case, "name"), str):
                problems.append("%s holds a case whose name is not text" % name)
                continue
            delta = field(case, "aggregates", "delta")
            finite = type_matches(delta, "number") and abs(delta) < math.inf
            results[case["name"]] = {"file": name, "delta": delta if finite else None, "skills": case.get("skills")}
    return results, problems


def why_unmeasured(skill: Dict[str, Any], result: Optional[Dict[str, Any]]) -> Optional[str]:
    recorded = field(result, "skills", skill["name"])
    if recorded is None:
        return "no recorded result"
    if field(result, "delta") is None:
        return "no difference recorded: the run was cut short or had no baseline"
    return None if recorded == skill["hash"] else "changed since it was measured"


def eval_facts(repo: Path, records: List[Dict[str, Any]]) -> Dict[str, Any]:
    results, problems = newest_results(repo)
    count = 0
    by_skill: Dict[str, List[str]] = {}
    without_case: List[str] = []
    unmeasured: List[Dict[str, str]] = []
    no_gain: List[Dict[str, Any]] = []
    for folder, _ in manifest_plugins(repo):
        cases = eval_cases(folder)
        count += len(cases)
        for skill in records_of(records, folder):
            names = [case["name"] for case in cases if case_covers(case, skill["name"])]
            reasons = [why_unmeasured(skill, results.get(name)) for name in names]
            if not names:
                without_case.append(skill["name"])
                unmeasured.append({"skill": skill["name"], "reason": "no eval case"})
                continue
            by_skill.setdefault(skill["name"], []).extend(names)
            if all(reasons):
                unmeasured.append({"skill": skill["name"], "reason": "; ".join(dict.fromkeys(reasons + problems))})
            elif not any(reasons) and all(results[name]["delta"] <= 0 for name in names):
                no_gain.append({"skill": skill["name"], "cases": names})
    return {
        "cases": count,
        "by_skill": {name: sorted(set(cases)) for name, cases in sorted(by_skill.items())},
        "skills_without_case": without_case,
        "results": {name: {"file": result["file"], "delta": result["delta"]} for name, result in results.items()},
        "unmeasured": unmeasured,
        "no_gain": no_gain,
    }


def git_output(repo: Path, *args: str, stdin: str = "") -> Optional[str]:
    try:
        completed = subprocess.run(
            ["git", "-C", str(repo), *args],
            input=stdin,
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=GIT_TIMEOUT_SECONDS,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    return completed.stdout.strip() if completed.returncode == 0 else None


def findings_at_last_audit(repo: Path, report: str) -> Optional[str]:
    if git_output(repo, "rev-parse", "--is-shallow-repository") != "false":
        return None
    # A later commit to the same report corrects it. The audit took place where the file was added.
    adding = ("log", "-1", "--no-show-signature", "--diff-filter=A", "--format=%H", "HEAD")
    commit = git_output(repo, *adding, "--", report)
    if not commit:
        return None
    # For a file that the commit does not have, `git show` fails as it does for an error.
    # `git cat-file --batch` succeeds, with nothing after its first line.
    answer = git_output(repo, "cat-file", "--batch", stdin="%s:./%s\n" % (commit, FINDINGS_FILE))
    return None if answer is None else answer.partition("\n")[2]


def handled_lines(text: str) -> List[str]:
    lines: List[str] = []
    in_handled = False
    for line in text.splitlines():
        if line.startswith("## "):
            in_handled = line[3:].strip() == "Handled"
        elif in_handled:
            lines.extend(HANDLED_LINE.findall(line))
    return lines


def handled_by_pull_request(repo: Path, audit: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    lines = handled_lines(read_text(repo / FINDINGS_FILE) or "")
    counted_by = None
    recent = lines
    if audit:
        earlier = findings_at_last_audit(repo, audit["file"])
        if earlier is not None:
            counted_by = "commit"
            known = handled_lines(earlier)
            recent = [line for line in lines if line not in known]
        else:
            counted_by = "date"
            day = parse_date(audit["date"])
            recent = [line for line in lines if (parse_date(line) or dt.date.min) > day]
    areas: Dict[str, int] = {}
    for line in recent:
        fields = line.partition(" -> ")[0].split("|")
        if len(fields) > 1 and fields[1].strip():
            areas[fields[1].strip()] = areas.get(fields[1].strip(), 0) + 1
    return {"total": len(lines), "since_last_audit": len(recent), "areas": areas, "counted_by": counted_by}


def instruction_facts(repo: Path) -> List[Dict[str, Any]]:
    results: List[Dict[str, Any]] = []
    for name in ("AGENTS.md", "CLAUDE.md"):
        path = repo / name
        if path.is_file():
            lines = len((read_text(path) or "").splitlines())
            results.append({"path": name, "lines": lines, "over_budget": lines > INSTRUCTION_LINE_BUDGET})
    return results


def markdown_files(repo: Path) -> List[Path]:
    found: List[Path] = []

    def walk(directory: Path, top: bool) -> None:
        try:
            entries = sorted(directory.iterdir())
        except OSError:
            return
        for entry in entries:
            if entry.is_symlink():
                continue
            if entry.is_dir():
                if entry.name in SKIP_DIRS or entry.name == "templates":
                    continue
                if top and entry.name in TOP_LEVEL_EXCLUDED:
                    continue
                if entry == repo / ".claude" / "worktrees":
                    continue
                walk(entry, False)
            elif entry.suffix.lower() == ".md" and entry.is_file():
                found.append(entry)

    walk(repo, True)
    return found


def factory_skill_names(repo: Path) -> set:
    names = set()
    skills_dir = repo / "plugins" / "factory" / "skills"
    if skills_dir.is_dir():
        for skill in skills_dir.rglob("SKILL.md"):
            if "templates" in skill.relative_to(skills_dir).parts:
                continue
            names.add(skill.parent.name)
            fields, _, _ = split_front_matter(read_text(skill) or "")
            if fields.get("name"):
                names.add(fields["name"])
    return names


def link_is_dead(repo: Path, source: Path, raw_target: str) -> bool:
    target = raw_target.strip()
    if target.startswith("<") and target.endswith(">"):
        target = target[1:-1].strip()
    if not target or target.startswith("#") or URL_SCHEME.match(target) or target.startswith("//"):
        return False
    target = unquote(target.split("#", 1)[0].split("?", 1)[0])
    if not target:
        return False
    base = repo if target.startswith("/") else source.parent
    return not (base / target.lstrip("/")).exists()


def dead_references(repo: Path) -> List[Dict[str, Any]]:
    skills = factory_skill_names(repo)
    results: List[Dict[str, Any]] = []
    for path in markdown_files(repo):
        text = read_text(path)
        if text is None:
            continue
        relative = path.relative_to(repo).as_posix()
        for number, (line, visible) in enumerate(lines_without_code(text), start=1):
            for match in FACTORY_MENTION.finditer(line):
                if match.group(1) not in skills:
                    results.append({"file": relative, "line": number, "target": "/factory:" + match.group(1)})
            targets = [m.group(1) for m in INLINE_LINK.finditer(visible)]
            reference = REFERENCE_LINK.match(visible)
            if reference:
                targets.append(reference.group(1))
            for target in targets:
                if link_is_dead(repo, path, target):
                    results.append({"file": relative, "line": number, "target": target})
    return results


def build_report(
    repo: Path,
    offline: bool,
    claude_bin: Optional[str],
    gh: Optional[Callable[[List[str]], Any]] = None,
    now: Optional[dt.datetime] = None,
) -> Dict[str, Any]:
    gh_call = gh if gh is not None else run_gh
    moment = now or local_now()
    today = moment.date()
    config_block, config = load_config(repo)
    audit = last_audit(repo)
    audit_date = parse_date(audit["date"]) if audit else None
    report: Dict[str, Any] = {
        "generated_at": iso_utc(moment),
        "repo": repo.name,
        "claude_code": {"installed_version": claude_version(claude_bin)},
        "last_audit": audit,
        "days_since_last_audit": (today - audit_date).days if audit_date else None,
    }
    toolbox_path = repo / "toolbox.json"
    toolbox: Dict[str, Any] = {}
    if toolbox_path.is_file():
        data, problem = read_json(toolbox_path)
        upstreams: List[Dict[str, Any]] = []
        if problem or not isinstance(data, dict):
            upstreams.append({"name": None, "error": "toolbox.json " + (problem or "is not a JSON object")})
        else:
            toolbox = data
            local_marketplace, _ = read_json(repo / ".claude-plugin" / "marketplace.json")
            official_cache: Dict[str, Any] = {}
            entries = toolbox.get("upstream") if isinstance(toolbox.get("upstream"), list) else []
            for entry in entries:
                if isinstance(entry, dict):
                    upstreams.append(upstream_facts(entry, local_marketplace, offline, gh_call, official_cache))
        report["upstreams"] = upstreams
    report["jobs"] = {"duplicates": duplicate_jobs(toolbox)}
    records = skill_records(repo)
    skills = skill_facts(repo, records)
    report["skills"] = skills
    report["description_budget"] = {
        "limit_per_skill": DESCRIPTION_LIMIT,
        "over_limit": [s["name"] for s in skills if s["description_chars"] > DESCRIPTION_LIMIT],
    }
    report["instructions"] = instruction_facts(repo)
    report["dead_references"] = dead_references(repo)
    report["config"] = config_block
    report["overdue"] = {
        "audit": is_overdue(audit_date, today, cadence_days(config, "audit_days")),
        "improve": is_overdue(newest_experiment_date(repo), today, cadence_days(config, "improve_days")),
    }
    report["prompt_budget"] = prompt_budget(repo, config, records)
    report["evals"] = eval_facts(repo, records)
    report["handled_by_pull_request"] = handled_by_pull_request(repo, audit)
    return report


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Gather facts for a factory audit.")
    parser.add_argument("--repo", default=".", help="repository root (default: current directory)")
    parser.add_argument("--offline", action="store_true", help="make no network call")
    parser.add_argument("--claude-bin", default=None, help="Claude Code binary to ask for its version")
    args = parser.parse_args(argv)
    repo = Path(args.repo).resolve()
    if not repo.is_dir():
        print(json.dumps({"error": "repository directory not found"}, indent=2))
        return 2
    report = build_report(repo, args.offline, args.claude_bin)
    sys.stdout.write(json.dumps(report, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
