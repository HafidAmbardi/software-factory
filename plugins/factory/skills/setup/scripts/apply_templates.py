#!/usr/bin/env python3
"""Copy the setup template tree into a target directory without overwriting.

Usage: apply_templates.py --target PATH [--templates DIR] [--var NAME=VALUE ...] [--dry-run]

--templates defaults to the templates directory beside this script's parent
directory (skills/setup/templates). Every file under it, dotfiles and
dot-directories included, maps to the same relative path under --target.

A placeholder is __NAME__ where NAME starts with a capital letter and holds
capitals, digits and single underscores. Placeholders are replaced in file
contents only, never in file names. A file that is not valid UTF-8 is copied
byte for byte without substitution. Every placeholder found must be given with
--var; otherwise nothing is written, the names are listed under missing_vars
and the exit status is 2.

A target file that does not exist is created, parents too, with the template's
executable bit. A target file that exists is never changed: it is listed under
identical or differs.

Output, one JSON object on stdout, paths relative to the target:
{"created": [], "identical": [], "differs": [], "missing_vars": []}
With --dry-run the same report is produced and nothing is written. Invalid
arguments, a missing target or a missing templates directory exit 2 with an
"error" string in the JSON.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import stat
import sys
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

PLACEHOLDER = re.compile(r"(?<![A-Za-z0-9_])__([A-Z][A-Z0-9]*(?:_[A-Z0-9]+)*)__(?![A-Za-z0-9_])")
VAR_NAME = re.compile(r"^[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)*$")
IGNORED_NAMES = {".DS_Store"}
IGNORED_DIRS = {"__pycache__"}
EXECUTABLE_BITS = stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH


class Template:
    def __init__(self, relative: str, data: bytes, text: Optional[str], executable: bool) -> None:
        self.relative = relative
        self.data = data
        self.text = text
        self.executable = executable

    def placeholders(self) -> Set[str]:
        if self.text is None:
            return set()
        return {match.group(1) for match in PLACEHOLDER.finditer(self.text)}

    def render(self, variables: Dict[str, str]) -> bytes:
        if self.text is None:
            return self.data
        return PLACEHOLDER.sub(lambda match: variables[match.group(1)], self.text).encode("utf-8")


def empty_report() -> Dict[str, List[str]]:
    return {"created": [], "identical": [], "differs": [], "missing_vars": []}


def fail(message: str) -> int:
    report: Dict[str, object] = dict(empty_report())
    report["error"] = message
    print(json.dumps(report, indent=2))
    return 2


def load_templates(templates_dir: Path) -> List[Template]:
    templates: List[Template] = []
    for current, dirs, files in os.walk(str(templates_dir)):
        dirs[:] = sorted(d for d in dirs if d not in IGNORED_DIRS)
        for name in sorted(files):
            if name in IGNORED_NAMES or name.endswith(".pyc"):
                continue
            path = Path(current) / name
            if not path.is_file():
                continue
            data = path.read_bytes()
            try:
                text: Optional[str] = data.decode("utf-8")
            except UnicodeDecodeError:
                text = None
            executable = bool(path.stat().st_mode & EXECUTABLE_BITS)
            templates.append(Template(path.relative_to(templates_dir).as_posix(), data, text, executable))
    return templates


def parse_vars(raw: List[str]) -> Tuple[Dict[str, str], Optional[str]]:
    variables: Dict[str, str] = {}
    for item in raw:
        if "=" not in item:
            return {}, "--var must be NAME=VALUE"
        name, value = item.split("=", 1)
        if not VAR_NAME.match(name):
            return {}, "--var name must be capitals, digits and single underscores: " + name
        variables[name] = value
    return variables, None


def blocked_by_file(target: Path, relative: str) -> bool:
    current = target
    for part in relative.split("/")[:-1]:
        current = current / part
        if os.path.lexists(str(current)) and not current.is_dir():
            return True
    return False


def classify(target: Path, template: Template, content: bytes) -> str:
    destination = target / template.relative
    if blocked_by_file(target, template.relative):
        return "differs"
    if not os.path.lexists(str(destination)):
        return "created"
    if destination.is_file():
        try:
            return "identical" if destination.read_bytes() == content else "differs"
        except OSError:
            return "differs"
    return "differs"


def write_new_file(destination: Path, content: bytes, executable: bool) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    mode = 0o777 if executable else 0o666
    descriptor = os.open(str(destination), os.O_WRONLY | os.O_CREAT | os.O_EXCL, mode)
    with os.fdopen(descriptor, "wb") as handle:
        handle.write(content)


def parse_args(argv: Optional[List[str]]) -> argparse.Namespace:
    default_templates = Path(__file__).resolve().parent.parent / "templates"
    parser = argparse.ArgumentParser(description="Copy the setup templates into a repository without overwriting.")
    parser.add_argument("--target", required=True, help="directory to copy the templates into")
    parser.add_argument("--templates", default=str(default_templates), help="template directory (default: skills/setup/templates)")
    parser.add_argument("--var", action="append", default=[], metavar="NAME=VALUE", help="value for a __NAME__ placeholder")
    parser.add_argument("--dry-run", action="store_true", help="report what would happen and write nothing")
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    target = Path(args.target).expanduser()
    templates_dir = Path(args.templates).expanduser()
    if not target.is_dir():
        return fail("--target does not exist or is not a directory")
    if not templates_dir.is_dir():
        return fail("--templates does not exist or is not a directory")
    variables, error = parse_vars(args.var)
    if error is not None:
        return fail(error)
    try:
        templates = load_templates(templates_dir)
    except OSError as exc:
        return fail("cannot read templates: " + exc.__class__.__name__)
    needed: Set[str] = set()
    for template in templates:
        needed |= template.placeholders()
    report = empty_report()
    missing = sorted(needed - set(variables))
    if missing:
        report["missing_vars"] = missing
        print(json.dumps(report, indent=2))
        return 2
    planned: List[Tuple[Template, bytes]] = []
    for template in templates:
        content = template.render(variables)
        outcome = classify(target, template, content)
        report[outcome].append(template.relative)
        if outcome == "created":
            planned.append((template, content))
    if not args.dry_run:
        for template, content in planned:
            try:
                write_new_file(target / template.relative, content, template.executable)
            except FileExistsError:
                report["created"].remove(template.relative)
                report["differs"].append(template.relative)
            except OSError as exc:
                report["created"] = report["created"][: report["created"].index(template.relative)]
                print(json.dumps(dict(report, error="write failed for " + template.relative + ": " + exc.__class__.__name__), indent=2))
                return 1
    for key in report:
        report[key].sort()
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
