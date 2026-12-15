#!/usr/bin/env python3
"""Check the factory repository for structural problems.

Usage: check_repo.py [--repo PATH]

--repo defaults to the parent of this script's directory. Prints one
`path: problem` line per problem and exits 1 when there is any; otherwise
prints one line with the number of checks that ran and exits 0.

Shared facts come from running
plugins/factory/skills/audit/scripts/audit_facts.py (relative to this file)
with `--repo <repo> --offline`: duplicate jobs, descriptions over the limit,
skill bodies over 500 lines, instruction files over budget, dead references,
config errors and upstreams whose pin_mismatch is true.

Own checks: every *.json file parses (skipping .git, node_modules, reports,
research_notes, .claude/worktrees and any results folder under an evals folder);
.claude-plugin/marketplace.json fields and plugin sources; each
plugins/*/.claude-plugin/plugin.json has a kebab-case name, an N.N.N version
and a description; each SKILL.md under plugins/*/skills/ (outside templates
folders) has a name and description and the name equals its folder; each
plugins/*/hooks/hooks.json parses and every ${CLAUDE_PLUGIN_ROOT}/ path in a
command exists; every toolbox.json local entry named <plugin>:<skill> names an
existing skill folder; every eval case folder has prompt.md and a graders/*.md
file; CHANGELOG.md has a `## <version>` heading for each plugin version; and
scripts/gen_docs.py --check passes (its output lines become problems).
A check whose input file does not exist is skipped, except marketplace.json
and CHANGELOG.md, which are required.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable, Dict, Iterator, List, Optional, Tuple

SCRIPTS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS_DIR))

import gen_docs

AUDIT_FACTS = SCRIPTS_DIR.parent / "plugins" / "factory" / "skills" / "audit" / "scripts" / "audit_facts.py"
GEN_DOCS = SCRIPTS_DIR / "gen_docs.py"
SUBPROCESS_TIMEOUT = 120
SKILL_BODY_LIMIT = 500
JSON_SKIP_DIRS = {".git", "node_modules", "reports", "research_notes"}
KEBAB = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
SEMVER = re.compile(r"^\d+\.\d+\.\d+$")
SHA = re.compile(r"^[0-9a-f]{40}$")
PLUGIN_ROOT_PATH = re.compile(r"\$\{CLAUDE_PLUGIN_ROOT\}/([^\s\"']+)")
LOCAL_SKILL = re.compile(r"^([a-z0-9][a-z0-9-]*):([a-z0-9][a-z0-9-]*)$")

Problems = List[str]


def rel(repo: Path, path: Path) -> str:
    try:
        return path.relative_to(repo).as_posix()
    except ValueError:
        return path.name


def load_json(path: Path) -> Tuple[Any, Optional[str]]:
    try:
        return json.loads(path.read_text(encoding="utf-8")), None
    except OSError:
        return None, "cannot be read"
    except (ValueError, UnicodeDecodeError) as exc:
        return None, "is not valid JSON (%s)" % exc


def front_matter(path: Path) -> Optional[Dict[str, str]]:
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None
    return gen_docs.front_matter(text)


def plugin_dirs(repo: Path) -> List[Path]:
    plugins = repo / "plugins"
    if not plugins.is_dir():
        return []
    return sorted(p for p in plugins.iterdir() if p.is_dir())


def run_script(args: List[str]) -> Tuple[Optional[int], str]:
    try:
        completed = subprocess.run(
            [sys.executable, *args], capture_output=True, text=True, timeout=SUBPROCESS_TIMEOUT
        )
    except (OSError, subprocess.TimeoutExpired):
        return None, ""
    return completed.returncode, completed.stdout


def audit_problems(repo: Path) -> Problems:
    status, output = run_script([str(AUDIT_FACTS), "--repo", str(repo), "--offline"])
    if status != 0:
        return ["plugins/factory/skills/audit/scripts/audit_facts.py: did not run"]
    try:
        facts = json.loads(output)
    except ValueError:
        return ["plugins/factory/skills/audit/scripts/audit_facts.py: printed output that is not JSON"]
    problems: Problems = []
    for duplicate in (facts.get("jobs") or {}).get("duplicates") or []:
        problems.append("toolbox.json: job %s is claimed by more than one tool: %s"
                        % (duplicate.get("job"), ", ".join(str(t) for t in duplicate.get("tools") or [])))
    limit = (facts.get("description_budget") or {}).get("limit_per_skill", 1536)
    for skill in facts.get("skills") or []:
        if isinstance(skill.get("description_chars"), int) and skill["description_chars"] > limit:
            problems.append("%s: description and when_to_use are %d characters, over the limit of %d"
                            % (skill.get("path"), skill["description_chars"], limit))
        if isinstance(skill.get("body_lines"), int) and skill["body_lines"] > SKILL_BODY_LIMIT:
            problems.append("%s: body is %d lines, over the limit of %d"
                            % (skill.get("path"), skill["body_lines"], SKILL_BODY_LIMIT))
    for entry in facts.get("instructions") or []:
        if entry.get("over_budget"):
            problems.append("%s: %s lines, over the budget of 150" % (entry.get("path"), entry.get("lines")))
    for dead in facts.get("dead_references") or []:
        problems.append("%s: line %s: dead reference to %s" % (dead.get("file"), dead.get("line"), dead.get("target")))
    for error in (facts.get("config") or {}).get("errors") or []:
        problems.append(".factory/config.json: %s" % error)
    for upstream in facts.get("upstreams") or []:
        if upstream.get("pin_mismatch") is True:
            problems.append("toolbox.json: upstream %s has pinned_sha %s but the marketplace pin is %s"
                            % (upstream.get("name"), upstream.get("pinned_sha"), upstream.get("marketplace_pin")))
    return problems


def json_files(repo: Path) -> Iterator[Path]:
    for dirpath, dirnames, filenames in os.walk(repo):
        current = Path(dirpath)
        keep = []
        for name in sorted(dirnames):
            if name in JSON_SKIP_DIRS:
                continue
            if name == "results" and "evals" in current.relative_to(repo).parts:
                continue
            if name == "worktrees" and current == repo / ".claude":
                continue
            keep.append(name)
        dirnames[:] = keep
        for name in sorted(filenames):
            if name.endswith(".json"):
                yield current / name


def check_json_parses(repo: Path) -> Problems:
    problems: Problems = []
    for path in json_files(repo):
        _, error = load_json(path)
        if error:
            problems.append("%s: %s" % (rel(repo, path), error))
    return problems


def check_marketplace(repo: Path) -> Problems:
    label = ".claude-plugin/marketplace.json"
    path = repo / label
    if not path.is_file():
        return ["%s: missing" % label]
    data, error = load_json(path)
    if error:
        return []
    if not isinstance(data, dict):
        return ["%s: not a JSON object" % label]
    problems: Problems = []
    if not isinstance(data.get("name"), str) or not data["name"]:
        problems.append("%s: no name" % label)
    owner = data.get("owner")
    if not isinstance(owner, dict) or not isinstance(owner.get("name"), str) or not owner["name"]:
        problems.append("%s: no owner.name" % label)
    plugins = data.get("plugins")
    if not isinstance(plugins, list):
        problems.append("%s: no plugins list" % label)
        return problems
    for index, plugin in enumerate(plugins):
        if not isinstance(plugin, dict):
            problems.append("%s: plugin %d is not an object" % (label, index))
            continue
        name = plugin.get("name")
        tag = name if isinstance(name, str) and name else "#%d" % index
        if not isinstance(name, str) or not name:
            problems.append("%s: plugin %s has no name" % (label, tag))
        source = plugin.get("source")
        if isinstance(source, str):
            if not source.startswith("./"):
                problems.append("%s: plugin %s source does not start with ./" % (label, tag))
                continue
            target = repo / source
            if not target.is_dir():
                problems.append("%s: plugin %s source %s does not exist" % (label, tag, source))
            elif not (target / ".claude-plugin" / "plugin.json").is_file():
                problems.append("%s: plugin %s source %s has no .claude-plugin/plugin.json" % (label, tag, source))
        elif isinstance(source, dict):
            if not isinstance(source.get("source"), str) or not source["source"]:
                problems.append("%s: plugin %s source has no source kind" % (label, tag))
            if not source.get("repo") and not source.get("url"):
                problems.append("%s: plugin %s source has no repo or url" % (label, tag))
            if not isinstance(source.get("sha"), str) or not SHA.match(source["sha"]):
                problems.append("%s: plugin %s source sha is not 40 hex characters" % (label, tag))
        else:
            problems.append("%s: plugin %s has no source" % (label, tag))
    return problems


def plugin_manifests(repo: Path) -> List[Path]:
    return [p / ".claude-plugin" / "plugin.json" for p in plugin_dirs(repo) if (p / ".claude-plugin" / "plugin.json").is_file()]


def check_plugin_manifests(repo: Path) -> Problems:
    problems: Problems = []
    for path in plugin_manifests(repo):
        label = rel(repo, path)
        data, error = load_json(path)
        if error:
            continue
        if not isinstance(data, dict):
            problems.append("%s: not a JSON object" % label)
            continue
        if not isinstance(data.get("name"), str) or not KEBAB.match(data["name"]):
            problems.append("%s: name is missing or not kebab-case" % label)
        if not isinstance(data.get("version"), str) or not SEMVER.match(data["version"]):
            problems.append("%s: version is missing or not N.N.N" % label)
        if not isinstance(data.get("description"), str) or not data["description"].strip():
            problems.append("%s: no description" % label)
    return problems


def skill_files(repo: Path) -> List[Path]:
    found: List[Path] = []
    for plugin in plugin_dirs(repo):
        skills = plugin / "skills"
        if skills.is_dir():
            for path in sorted(skills.rglob("SKILL.md")):
                if "templates" not in path.relative_to(skills).parts:
                    found.append(path)
    return found


def check_skills(repo: Path) -> Problems:
    problems: Problems = []
    for path in skill_files(repo):
        label = rel(repo, path)
        fields = front_matter(path)
        if fields is None:
            problems.append("%s: no front matter" % label)
            continue
        if not fields.get("name"):
            problems.append("%s: front matter has no name" % label)
        elif fields["name"] != path.parent.name:
            problems.append("%s: name %s does not match folder %s" % (label, fields["name"], path.parent.name))
        if not fields.get("description"):
            problems.append("%s: front matter has no description" % label)
    return problems


def commands_in(value: Any) -> Iterator[str]:
    if isinstance(value, dict):
        for key, item in value.items():
            if key == "command" and isinstance(item, str):
                yield item
            else:
                yield from commands_in(item)
    elif isinstance(value, list):
        for item in value:
            yield from commands_in(item)


def check_hooks(repo: Path) -> Problems:
    problems: Problems = []
    for plugin in plugin_dirs(repo):
        path = plugin / "hooks" / "hooks.json"
        if not path.is_file():
            continue
        label = rel(repo, path)
        data, error = load_json(path)
        if error:
            problems.append("%s: %s" % (label, error))
            continue
        for command in commands_in(data):
            for match in PLUGIN_ROOT_PATH.finditer(command):
                if not (plugin / match.group(1)).exists():
                    problems.append("%s: command names %s, which does not exist" % (label, match.group(1)))
    return problems


def check_toolbox_local(repo: Path) -> Problems:
    path = repo / "toolbox.json"
    data, error = load_json(path)
    if error or not isinstance(data, dict):
        return []
    problems: Problems = []
    local = data.get("local") if isinstance(data.get("local"), list) else []
    for entry in local:
        name = entry.get("name") if isinstance(entry, dict) else None
        match = LOCAL_SKILL.match(name) if isinstance(name, str) else None
        if match and not (repo / "plugins" / match.group(1) / "skills" / match.group(2)).is_dir():
            problems.append("toolbox.json: local tool %s names a skill folder that does not exist" % name)
    return problems


def check_evals(repo: Path) -> Problems:
    problems: Problems = []
    for plugin in plugin_dirs(repo):
        evals = plugin / "evals"
        if not evals.is_dir():
            continue
        for case in sorted(p for p in evals.iterdir() if p.is_dir() and p.name != "results"):
            label = rel(repo, case)
            if not (case / "prompt.md").is_file():
                problems.append("%s: no prompt.md" % label)
            graders = case / "graders"
            if not graders.is_dir() or not any(p.is_file() for p in graders.glob("*.md")):
                problems.append("%s: no grader in graders/" % label)
    return problems


def check_changelog(repo: Path) -> Problems:
    path = repo / "CHANGELOG.md"
    if not path.is_file():
        return ["CHANGELOG.md: missing"]
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        return ["CHANGELOG.md: cannot be read"]
    problems: Problems = []
    for manifest in plugin_manifests(repo):
        data, error = load_json(manifest)
        version = data.get("version") if isinstance(data, dict) else None
        if error or not isinstance(version, str) or not version:
            continue
        heading = re.compile(r"^## " + re.escape(version) + r"(?![0-9.])")
        if not any(heading.match(line) for line in lines):
            problems.append("CHANGELOG.md: no heading for %s version %s" % (rel(repo, manifest), version))
    return problems


def check_generated_docs(repo: Path) -> Problems:
    status, output = run_script([str(GEN_DOCS), "--repo", str(repo), "--check"])
    if status is None:
        return ["scripts/gen_docs.py: did not run"]
    if status == 0:
        return []
    lines = [line for line in output.splitlines() if line.strip()]
    return lines or ["scripts/gen_docs.py: --check failed"]


def checks(repo: Path) -> List[Tuple[Callable[[Path], Problems], bool]]:
    has_hooks = any((p / "hooks" / "hooks.json").is_file() for p in plugin_dirs(repo))
    has_evals = any((p / "evals").is_dir() for p in plugin_dirs(repo))
    return [
        (audit_problems, AUDIT_FACTS.is_file()),
        (check_json_parses, True),
        (check_marketplace, True),
        (check_plugin_manifests, bool(plugin_manifests(repo))),
        (check_skills, bool(skill_files(repo))),
        (check_hooks, has_hooks),
        (check_toolbox_local, (repo / "toolbox.json").is_file()),
        (check_evals, has_evals),
        (check_changelog, True),
        (check_generated_docs, GEN_DOCS.is_file()),
    ]


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Check the factory repository for structural problems.")
    parser.add_argument("--repo", default=str(SCRIPTS_DIR.parent), help="repository root")
    args = parser.parse_args(argv)
    repo = Path(args.repo).resolve()
    problems: Problems = []
    ran = 0
    for check, applies in checks(repo):
        if not applies:
            continue
        ran += 1
        problems.extend(check(repo))
    for problem in problems:
        print(problem)
    if problems:
        return 1
    print("%d checks ran; no problems found." % ran)
    return 0


if __name__ == "__main__":
    sys.exit(main())
