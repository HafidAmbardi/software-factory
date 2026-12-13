#!/usr/bin/env python3
"""Regenerate the generated blocks in the factory repo's documentation.

Usage: gen_docs.py [--repo PATH] [--check]

--repo defaults to the parent of this script's directory. The text between
`<!-- generated:NAME:start -->` and `<!-- generated:NAME:end -->` is
replaced by a table built from the source files:

  adr-index          docs/adr/README.md, from docs/adr/NNNN-*.md
  experiment-index   docs/factory/experiments/README.md, from
                     docs/factory/experiments/NNNN-*.md
  toolbox-tools      docs/toolbox.md, from toolbox.json
  toolbox-upstreams  docs/toolbox.md, from toolbox.json
  upstream-plugins   plugins/factory/skills/setup/upstream-plugins.md, from
                     toolbox.json

A missing target file, a target without its marker pair, or a missing or
unreadable toolbox.json is a problem: one `path: problem` line is printed
and the exit status is 1 in both modes. With --check nothing is written; the
exit status is 1 and each stale file is named when any block would change,
else 0. Without --check only files whose content changes are rewritten, with
one `wrote path` line each, and the exit status is 0.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

RECORD_NAME = re.compile(r"^(\d{4})-(.+)\.md$")
FRONT_KEY = re.compile(r"^([A-Za-z0-9_-]+)\s*:\s*(.*)$")
TOOL_KINDS = (("upstream", "upstream"), ("builtin", "built-in"), ("local", "local"))


class _Problem(Exception):
    pass


def cell(value: Any) -> str:
    text = "" if value is None else str(value)
    return " ".join(text.split()).replace("|", "\\|")


def table(header: List[str], rows: List[List[str]]) -> str:
    lines = ["| " + " | ".join(header) + " |", "|" + "|".join("---" for _ in header) + "|"]
    lines.extend("| " + " | ".join(row) + " |" for row in rows)
    return "\n".join(lines)


def read_text(path: Path) -> Optional[str]:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None


def front_matter(text: str) -> Optional[Dict[str, str]]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    fields: Dict[str, str] = {}
    for line in lines[1:]:
        if line.strip() == "---":
            return fields
        match = FRONT_KEY.match(line)
        if match and not line[:1].isspace():
            value = match.group(2).strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
                value = value[1:-1]
            fields[match.group(1)] = value
    return None


def records(directory: Path) -> List[Tuple[str, str, Path]]:
    found: List[Tuple[str, str, Path]] = []
    if directory.is_dir():
        for path in directory.iterdir():
            match = RECORD_NAME.match(path.name)
            if match and path.is_file():
                found.append((match.group(1), match.group(2), path))
    return sorted(found, key=lambda item: (item[0], item[2].name))


def first_heading(text: str) -> Optional[str]:
    for line in text.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return None


def adr_index(repo: Path, toolbox: Callable[[], Dict[str, Any]]) -> str:
    rows: List[List[str]] = []
    for number, slug, path in records(repo / "docs" / "adr"):
        text = read_text(path) or ""
        fields = front_matter(text) or {}
        rows.append([
            "[%s](%s)" % (number, path.name),
            cell(first_heading(text) or slug),
            cell(fields.get("status") or "accepted"),
        ])
    return table(["#", "Decision", "Status"], rows)


def experiment_index(repo: Path, toolbox: Callable[[], Dict[str, Any]]) -> str:
    rows: List[List[str]] = []
    for number, _, path in records(repo / "docs" / "factory" / "experiments"):
        fields = front_matter(read_text(path) or "") or {}
        rows.append([
            "[%s](%s)" % (cell(fields.get("id") or number), path.name),
            cell(fields.get("title")),
            cell(fields.get("status")),
            cell(fields.get("opened")),
            cell(fields.get("closed")),
        ])
    if not rows:
        return "No experiments recorded yet."
    return table(["#", "Experiment", "Status", "Opened", "Closed"], rows)


def entries(data: Dict[str, Any], group: str) -> List[Dict[str, Any]]:
    items = data.get(group)
    if not isinstance(items, list):
        return []
    return [item for item in items if isinstance(item, dict)]


def jobs_text(entry: Dict[str, Any]) -> str:
    jobs = entry.get("jobs")
    if not isinstance(jobs, list):
        return ""
    return cell(", ".join(str(job) for job in jobs))


def code(value: Any) -> str:
    text = cell(value)
    return "`%s`" % text if text else ""


def toolbox_tools(repo: Path, toolbox: Callable[[], Dict[str, Any]]) -> str:
    data = toolbox()
    rows: List[List[str]] = []
    for group, kind in TOOL_KINDS:
        for entry in entries(data, group):
            rows.append([code(entry.get("name")), kind, cell(entry.get("what")), jobs_text(entry)])
    return table(["Tool", "Kind", "What it is", "Jobs"], rows)


def toolbox_upstreams(repo: Path, toolbox: Callable[[], Dict[str, Any]]) -> str:
    rows: List[List[str]] = []
    for entry in entries(toolbox(), "upstream"):
        pinned = entry.get("pinned_sha")
        rows.append([
            cell(entry.get("name")),
            cell(entry.get("repo")),
            cell(entry.get("tracking")),
            code(pinned[:7] if isinstance(pinned, str) else ""),
            cell(entry.get("license")),
            "yes" if entry.get("required") is True else "no",
            cell(entry.get("last_reviewed")),
        ])
    return table(["Upstream", "Source", "Version tracking", "Reviewed pin", "Licence", "Required", "Last reviewed"], rows)


def upstream_plugins(repo: Path, toolbox: Callable[[], Dict[str, Any]]) -> str:
    data = toolbox()
    rows: List[List[str]] = []
    for entry in entries(data, "upstream"):
        if entry.get("tracking") == "playbook":
            continue
        rows.append([
            cell(entry.get("name")),
            "required" if entry.get("required") is True else "optional",
            code(entry.get("install")),
            jobs_text(entry),
        ])
    for entry in entries(data, "builtin"):
        if "install" in entry:
            rows.append([cell(entry.get("name")), "recommended", code(entry.get("install")), jobs_text(entry)])
    return table(["Plugin", "Needed", "Install command", "Used for"], rows)


TARGETS: List[Tuple[str, List[Tuple[str, Callable[[Path, Callable[[], Dict[str, Any]]], str]]]]] = [
    ("docs/adr/README.md", [("adr-index", adr_index)]),
    ("docs/factory/experiments/README.md", [("experiment-index", experiment_index)]),
    ("docs/toolbox.md", [("toolbox-tools", toolbox_tools), ("toolbox-upstreams", toolbox_upstreams)]),
    ("plugins/factory/skills/setup/upstream-plugins.md", [("upstream-plugins", upstream_plugins)]),
]


def replace_block(text: str, name: str, body: str) -> Optional[str]:
    start = "<!-- generated:%s:start -->" % name
    end = "<!-- generated:%s:end -->" % name
    start_at = text.find(start)
    if start_at < 0:
        return None
    end_at = text.find(end, start_at + len(start))
    if end_at < 0:
        return None
    return text[: start_at + len(start)] + "\n" + body + "\n" + text[end_at:]


def toolbox_loader(repo: Path) -> Callable[[], Dict[str, Any]]:
    cache: Dict[str, Any] = {}

    def load() -> Dict[str, Any]:
        if "data" not in cache:
            text = read_text(repo / "toolbox.json")
            if text is None:
                raise _Problem("toolbox.json: missing or unreadable")
            try:
                data = json.loads(text)
            except ValueError:
                raise _Problem("toolbox.json: not valid JSON")
            if not isinstance(data, dict):
                raise _Problem("toolbox.json: not a JSON object")
            cache["data"] = data
        return cache["data"]

    return load


def generate(repo: Path) -> Tuple[List[Tuple[str, str, str]], List[str]]:
    toolbox = toolbox_loader(repo)
    results: List[Tuple[str, str, str]] = []
    problems: List[str] = []
    for relative, blocks in TARGETS:
        original = read_text(repo / relative)
        if original is None:
            problems.append("%s: missing" % relative)
            continue
        updated = original
        for name, builder in blocks:
            try:
                body = builder(repo, toolbox)
            except _Problem as exc:
                if str(exc) not in problems:
                    problems.append(str(exc))
                continue
            replaced = replace_block(updated, name, body)
            if replaced is None:
                problems.append("%s: no generated:%s marker pair" % (relative, name))
                continue
            updated = replaced
        results.append((relative, original, updated))
    return results, problems


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Regenerate generated documentation blocks.")
    parser.add_argument("--repo", default=str(Path(__file__).resolve().parent.parent), help="repository root")
    parser.add_argument("--check", action="store_true", help="write nothing; exit 1 if any block is stale")
    args = parser.parse_args(argv)
    repo = Path(args.repo).resolve()
    results, problems = generate(repo)
    for problem in problems:
        print(problem)
    stale = [relative for relative, original, updated in results if original != updated]
    if args.check:
        for relative in stale:
            print("%s: generated documentation is out of date; run scripts/gen_docs.py" % relative)
        return 1 if problems or stale else 0
    for relative, original, updated in results:
        if original != updated:
            (repo / relative).write_text(updated, encoding="utf-8")
            print("wrote %s" % relative)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
