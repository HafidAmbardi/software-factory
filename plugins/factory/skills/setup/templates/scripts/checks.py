#!/usr/bin/env python3
"""Run each check once for each state of its inputs, and say whether a commit is ready for a pull request.

Usage:
  checks.py run [--quick] [--fresh] [--only NAME ...]
  checks.py plan [--quick]
  checks.py record review REPORT
  checks.py record proof FOLDER
  checks.py gate

The checks are in `.factory/checks.json`:
  {"shared": [GLOB], "inert": [GLOB], "setup": [COMMAND], "jobs": 1,
   "checks": [{"name": NAME, "run": COMMAND, "inputs": [GLOB],
               "quick": true, "alone": false,
               "max_age_hours": HOURS, "varies_with": COMMAND}],
   "proof": {"screens": [GLOB], "behaviour": [GLOB]},
   "unreviewed_lines": 40}

A glob that starts with `!` takes files out again. A check is skipped only when
the same command has passed on the same content of all its inputs, on this
machine, in any worktree of this clone. Its inputs are the files its globs
match, the `shared` files, and every file that no check names and `inert` does
not list. So a file nobody thought of runs every check. `**` alone does not count
as naming a file. `max_age_hours` is for a check whose
answer also depends on the world outside. The output of `varies_with` counts as
an input, for a check that compares with another commit. Only a pass is
remembered, and not when the inputs changed while the check ran. `setup` runs
first, when anything runs. `--fresh` ignores what is remembered. `--quick`
leaves out the checks with `"quick": false`, and only `--quick` runs one with
`"quick": "only"`, such as the tests related to a change. A check with `"alone": true` runs
before the others and beside none, because it writes files that others read.

`record review` remembers that the commit at HEAD was reviewed. `record proof`
remembers that the branch's change was seen working: FOLDER holds a README.md
that names its evidence files, no step in it says FAIL, and the evidence is
newer than the change. A change under `proof.screens` needs a picture or a
video; one under `proof.behaviour` needs any evidence file.

`gate` exits 0 when every check has passed on the content of HEAD, a commit of
this branch was reviewed, the commits after it add and delete at most
`unreviewed_lines` lines (40 when not set) in the files that `proof` names, and
the change has the proof it needs. Otherwise it says what is missing and exits
1. It runs no check. Where `proof` names no files, every file counts. What
came from the default branch does not count; a merge conflict settled by hand
does.

Exit status: 0 good, 1 a check failed or the gate is closed, 2 bad arguments or settings.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import functools
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import time
from collections.abc import Sequence
from pathlib import Path
from re import Pattern
from typing import Any, NamedTuple

SETTINGS = ".factory/checks.json"
EVERYTHING = "**"
GLOB_PARTS = {"**/": "(?:.*/)?", "**": ".*", "*": "[^/]*", "?": "[^/]"}
GIT_SECONDS = 120
CHECK_SECONDS = 3 * 3600
SUBMODULE = "160000"
SHOWN_OF_A_FAILURE = 12000
KEPT_DAYS = 30
UNREVIEWED_LINES = 40
SHOWN_FILES = 5
NUMSTAT = re.compile(r"\n*(\d+|-)\t(\d+|-)\t")
PICTURES = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".mp4", ".webm", ".mov"}
LINK = re.compile(r"\]\(<?([^)>\s]+)>?[^)]*\)|`([^`\s]+\.[A-Za-z0-9]{2,5})`")
FAILED_STEP = re.compile(r"\|[^\w|\n]*fail(?:ed|s)?[^\w|\n]*(?:\||$)", re.I | re.M)

Files = dict[str, str]


class BadSettings(Exception):
    pass


class Check(NamedTuple):
    name: str
    command: str
    inputs: list[str]
    quick: Any
    max_age_hours: float | None
    varies_with: str
    alone: bool


class Settings(NamedTuple):
    shared: list[str]
    inert: list[str]
    setup: list[str]
    jobs: int
    checks: list[Check]
    screens: list[str]
    behaviour: list[str]
    unreviewed_lines: int


def git(
    root: Path,
    *arguments: str,
    env: dict[str, str] | None = None,
) -> bytes:
    result = subprocess.run(
        ["git", *arguments],
        cwd=str(root),
        env=env,
        capture_output=True,
        timeout=GIT_SECONDS,
    )
    if result.returncode:
        raise BadSettings(
            "git {} failed: {}".format(
                arguments[0], result.stderr.decode("utf-8", "replace").strip()
            )
        )
    return result.stdout


def git_line(root: Path, *arguments: str) -> str:
    try:
        return git(root, *arguments).decode("utf-8", "replace").strip()
    except BadSettings:
        return ""


def texts(value: Any, where: str) -> list[str]:
    if not isinstance(value, list) or not all(
        isinstance(item, str) and item for item in value
    ):
        raise BadSettings(f"{where} in {SETTINGS} must be a list of texts")
    return value


def known_keys(value: dict[str, Any], known: set[str], where: str) -> None:
    unknown = sorted(set(value) - known)
    if unknown:
        raise BadSettings(f"{where} has an unknown key: {', '.join(unknown)}")


def globs(value: Any, where: str) -> list[str]:
    value = texts(value, where)
    if any(set(glob) & set("{}") for glob in value):
        raise BadSettings(f"{where} in {SETTINGS}: write one glob for each {{a,b}}")
    return value


def read_check(entry: Any) -> Check:
    words = (entry.get("name"), entry.get("run")) if isinstance(entry, dict) else (0,)
    if not all(isinstance(word, str) and word for word in words):
        raise BadSettings(f"every check in {SETTINGS} needs a name and a run command")
    quick = entry.get("quick", True)
    if quick not in (True, False, "only"):
        raise BadSettings(f"quick of check {entry['name']} must be true, false or only")
    alone = entry.get("alone", False)
    if type(alone) is not bool:
        raise BadSettings(f"alone of check {entry['name']} must be true or false")
    optional = {"quick", "max_age_hours", "varies_with", "alone"}
    known_keys(entry, {"name", "run", "inputs"} | optional, "check " + entry["name"])
    age = entry.get("max_age_hours")
    if age is not None and (
        isinstance(age, bool) or not isinstance(age, (int, float)) or age <= 0
    ):
        raise BadSettings(
            "max_age_hours of check {} must be a positive number".format(entry["name"])
        )
    varies_with = entry.get("varies_with", "")
    if not isinstance(varies_with, str):
        raise BadSettings(
            "varies_with of check {} must be a command".format(entry["name"])
        )
    inputs = globs(entry.get("inputs"), "inputs of check " + entry["name"])
    if not any(not glob.startswith("!") for glob in inputs):
        raise BadSettings("check {} names no inputs".format(entry["name"]))
    return Check(
        entry["name"],
        entry["run"],
        inputs,
        quick,
        age,
        varies_with,
        alone,
    )


def read_settings(root: Path) -> Settings:
    try:
        raw = json.loads((root / SETTINGS).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise BadSettings(
            f"cannot read {SETTINGS}: {error.__class__.__name__}"
        ) from None
    if not isinstance(raw, dict) or not isinstance(raw.get("checks", []), list):
        raise BadSettings(f"{SETTINGS} must hold an object with a list of checks")
    top = {"shared", "inert", "setup", "jobs", "checks", "proof", "unreviewed_lines"}
    known_keys(raw, top, SETTINGS)
    checks = [read_check(entry) for entry in raw.get("checks", [])]
    if len({check.name for check in checks}) != len(checks):
        raise BadSettings(f"two checks in {SETTINGS} have the same name")
    jobs = raw.get("jobs", 1)
    proof = raw.get("proof", {})
    if type(jobs) is not int or jobs < 1 or not isinstance(proof, dict):
        raise BadSettings(f"jobs in {SETTINGS} must be 1 or more, and proof an object")
    unreviewed = raw.get("unreviewed_lines", UNREVIEWED_LINES)
    if type(unreviewed) is not int or unreviewed < 0:
        raise BadSettings(f"unreviewed_lines in {SETTINGS} must be 0 or more")
    known_keys(proof, {"screens", "behaviour"}, "proof in " + SETTINGS)
    return Settings(
        globs(raw.get("shared", []), "shared"),
        globs(raw.get("inert", []), "inert"),
        texts(raw.get("setup", []), "setup"),
        jobs,
        checks,
        globs(proof.get("screens", []), "proof.screens"),
        globs(proof.get("behaviour", []), "proof.behaviour"),
        unreviewed,
    )


def glob_source(glob: str) -> str:
    return "".join(
        GLOB_PARTS.get(part, re.escape(part))
        for part in re.split(r"(\*\*/|\*\*|\*|\?)", glob)
    )


@functools.cache
def any_of(patterns: tuple[str, ...]) -> Pattern[str]:
    return re.compile(
        "|".join(f"(?:{glob_source(glob)})" for glob in patterns) or r"(?!)", re.DOTALL
    )


def matching(paths: Sequence[str], patterns: Sequence[str]) -> set[str]:
    wanted = any_of(tuple(glob for glob in patterns if not glob.startswith("!")))
    unwanted = any_of(tuple(glob[1:] for glob in patterns if glob.startswith("!")))
    found = {path for path in paths if wanted.fullmatch(path)}
    return {path for path in found if not unwanted.fullmatch(path)}


def listed(output: bytes, column: int) -> Files:
    files: Files = {}
    for record in output.split(b"\0"):
        if record:
            facts, _, path = record.partition(b"\t")
            fields = facts.decode("ascii").split()
            name = path.decode("utf-8", "surrogateescape")
            files[name] = fields[0] + " " + fields[column]
    return files


def files_in_work_tree(root: Path) -> Files:
    index = Path(git_line(root, "rev-parse", "--absolute-git-dir")) / "index"
    descriptor, name = tempfile.mkstemp(prefix="factory-checks-")
    os.close(descriptor)
    copy = Path(name)
    try:
        if index.exists():
            shutil.copy2(
                index, copy
            )  # Git finds an edit within one second only by the mtime.
        else:
            copy.unlink()
        env = dict(os.environ, GIT_INDEX_FILE=name)
        quiet = ("-c", "core.safecrlf=false", "-c", "advice.addEmbeddedRepo=false")
        git(root, *quiet, "add", "-A", ".", env=env)
        files = listed(git(root, "ls-files", "-s", "-z", env=env), 1)
        for path, facts in files.items():
            inside = root / path
            if not facts.startswith(SUBMODULE) or not (inside / ".git").exists():
                continue
            if git_line(inside, "status", "--porcelain"):
                files[path] = f"{SUBMODULE} with edits, seen at {time.time_ns()}"
        return files
    finally:
        for leftover in (copy, Path(name + ".lock")):
            if leftover.exists():
                leftover.unlink()


def files_at_head(root: Path) -> Files:
    return listed(git(root, "ls-tree", "-r", "-z", "--full-tree", "HEAD"), 2)


def output_of(root: Path, command: str) -> str:
    result = subprocess.run(
        command,
        shell=True,
        cwd=str(root),
        stdin=subprocess.DEVNULL,
        capture_output=True,
        timeout=GIT_SECONDS,
    )
    if result.returncode:
        raise BadSettings("varies_with failed: " + command)
    return hashlib.sha256(result.stdout).hexdigest()


def keys_of(root: Path, settings: Settings, files: Files) -> dict[str, str]:
    paths = sorted(files)
    named = matching(paths, settings.shared) | matching(paths, settings.inert)
    own: dict[str, set[str]] = {}
    for check in settings.checks:
        own[check.name] = matching(paths, check.inputs)
        named |= matching(paths, [glob for glob in check.inputs if glob != EVERYTHING])
    common = (set(paths) - named) | matching(paths, settings.shared)
    keys = {}
    for check in settings.checks:
        digest = hashlib.sha256()
        outside = output_of(root, check.varies_with) if check.varies_with else ""
        for fact in (
            check.name,
            check.command,
            outside,
            platform.system(),
            platform.machine(),
            *settings.setup,
        ):
            digest.update(fact.encode("utf-8") + b"\0")
        for path in sorted(own[check.name] | common):
            digest.update(
                path.encode("utf-8", "surrogateescape")
                + b"\0"
                + files[path].encode("ascii")
                + b"\0"
            )
        keys[check.name] = digest.hexdigest()
    return keys


class Memory:
    def __init__(self, root: Path) -> None:
        common = git_line(root, "rev-parse", "--git-common-dir")
        self.folder = (root / common / "factory-checks").resolve()
        self.folder.mkdir(parents=True, exist_ok=True)

    def path(self, kind: str, key: str) -> Path:
        return self.folder / (f"{kind}-{key}.json")

    def read(self, kind: str, key: str) -> dict[str, Any] | None:
        try:
            found = json.loads(self.path(kind, key).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        return (
            found
            if isinstance(found, dict) and isinstance(found.get("at"), (int, float))
            else None
        )

    def write(self, kind: str, key: str, facts: dict[str, Any]) -> None:
        descriptor, temporary = tempfile.mkstemp(dir=str(self.folder))
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            json.dump(dict(facts, at=time.time()), handle)
        Path(temporary).replace(self.path(kind, key))

    def forget(self, kind: str, key: str) -> None:
        self.path(kind, key).unlink(missing_ok=True)

    def earlier_pass(self, check: Check, key: str) -> dict[str, Any] | None:
        found = self.read("pass", key)
        if (
            found
            and check.max_age_hours
            and time.time() - found["at"] > check.max_age_hours * 3600
        ):
            return None
        return found

    def prune(self) -> None:
        for path in self.folder.iterdir():
            try:
                if time.time() - path.stat().st_mtime > KEPT_DAYS * 86400:
                    path.unlink()
            except OSError:
                continue


def say(text: str) -> None:
    print(text, flush=True)


def complain(text: str) -> None:
    print(text, file=sys.stderr)


def run_command(root: Path, command: str, log: Path) -> int:
    with log.open("wb") as output:
        return subprocess.run(
            command,
            shell=True,
            cwd=str(root),
            stdin=subprocess.DEVNULL,
            stdout=output,
            stderr=subprocess.STDOUT,
            timeout=CHECK_SECONDS,
        ).returncode


def show_failure(name: str, status: int, log: Path) -> None:
    text = log.read_text(encoding="utf-8", errors="replace")
    say(f"FAIL {name} (exit status {status})\n{text[-SHOWN_OF_A_FAILURE:]}")
    say(f"The whole output is in factory-checks/{log.name} of the common git directory")


def mode(settings: Settings, quick: bool) -> list[Check]:
    unwanted = False if quick else "only"
    return [check for check in settings.checks if check.quick != unwanted]


def run(
    root: Path, settings: Settings, quick: bool, fresh: bool, only: list[str]
) -> int:
    started = time.monotonic()
    unknown = set(only) - {check.name for check in settings.checks}
    if unknown:
        raise BadSettings("no check is called " + ", ".join(sorted(unknown)))
    wanted = [c for c in settings.checks if c.name in only] or mode(settings, quick)
    if not wanted:
        kind = "quick " if quick else ""
        complain(f"no {kind}checks are configured yet. Fill in {SETTINGS}.")
        return 1
    memory = Memory(root)
    memory.prune()
    keys = keys_of(root, settings, files_in_work_tree(root))
    logs = memory.folder
    ready = False

    def due(alone: bool) -> list[Check]:
        found = []
        for check in wanted:
            if check.alone != alone:
                continue
            earlier = None if fresh else memory.earlier_pass(check, keys[check.name])
            if not earlier:
                found.append(check)
                continue
            when = time.strftime("%Y-%m-%d %H:%M", time.localtime(earlier["at"]))
            took = f"{earlier.get('seconds', 0):.0f} s"
            say(f"SAME {check.name}: passed on the same inputs at {when} in {took}")
        return found

    def run_one(check: Check) -> bool:
        say("RUN  " + check.name)
        begun = time.monotonic()
        name = re.sub(r"\W+", "-", check.name)
        log = logs / f"{name}-{keys[check.name][:16]}.log"
        status = run_command(root, check.command, log)
        seconds = time.monotonic() - begun
        if status:
            memory.forget("pass", keys[check.name])
            show_failure(check.name, status, log)
            return False
        note = ", not remembered: its inputs changed while it ran"
        now = keys_of(root, settings, files_in_work_tree(root))
        if now[check.name] == keys[check.name]:
            facts = {"check": check.name, "seconds": round(seconds, 1)}
            memory.write("pass", keys[check.name], facts)
            note = ""
        say(f"PASS {check.name} ({seconds:.1f} s){note}")
        return True

    ran = failures = 0
    for alone in (True, False):
        checks = due(alone)
        for command in settings.setup if checks and not ready else []:
            log = logs / f"setup-{os.getpid()}.log"
            status = run_command(root, command, log)
            if status:
                show_failure(command, status, log)
                return 1
        ready = ready or bool(checks)
        jobs = 1 if alone else settings.jobs
        with concurrent.futures.ThreadPoolExecutor(max_workers=jobs) as pool:
            failures += list(pool.map(run_one, checks)).count(False)
        ran += len(checks)
        if alone and checks:
            keys = keys_of(root, settings, files_in_work_tree(root))
    result = "FAILED" if failures else "OK"
    say(
        f"{result}: {ran} ran, {failures} failed,"
        f" {len(wanted) - ran} had passed on the same inputs,"
        f" {time.monotonic() - started:.1f} s"
    )
    return 1 if failures else 0


def plan(root: Path, settings: Settings, quick: bool) -> int:
    memory = Memory(root)
    keys = keys_of(root, settings, files_in_work_tree(root))
    for check in mode(settings, quick):
        state = "same" if memory.earlier_pass(check, keys[check.name]) else "run "
        say(f"{state} {check.name}: {check.command}")
    return 0


def base_commit(root: Path) -> str:
    for name in ("HEAD", "main", "master"):
        remote = "refs/remotes/origin/" + name
        if git_line(root, "rev-parse", "-q", "--verify", remote):
            return git_line(root, "merge-base", remote, "HEAD")
    return ""


class Change(NamedTuple):
    files: set[str]
    needs_picture: bool
    key: str
    last_commit_at: int


def change_to_prove(root: Path, settings: Settings) -> Change | None:
    base = base_commit(root)
    if not base:
        raise BadSettings(
            "cannot tell what this branch changes, because origin has no default branch here"
        )
    names = git(root, "diff", "--no-renames", "--name-only", "-z", base, "HEAD").decode(
        "utf-8", "surrogateescape"
    )
    paths = [name for name in names.split("\0") if name]
    screens = matching(paths, settings.screens)
    files = screens | matching(paths, settings.behaviour)
    if not files:
        return None
    chosen = [":(top,literal)" + name for name in sorted(files)]
    patch = git(
        root,
        "diff",
        "--no-renames",
        "--no-ext-diff",
        "--no-color",
        "--binary",
        base,
        "HEAD",
        "--",
        *chosen,
    )
    content = b"\n".join(
        line for line in patch.split(b"\n") if not line.startswith((b"index ", b"@@ "))
    )
    latest = git_line(
        root,
        "log",
        "-1",
        "--no-merges",
        "--format=%at %ct",
        base + "..HEAD",
        "--",
        *chosen,
    )
    return Change(
        files,
        bool(screens),
        hashlib.sha256(content).hexdigest(),
        max(map(int, latest.split()), default=0),
    )


def evidence_problem(folder: Path, change: Change) -> str:
    try:
        text = (folder / "README.md").read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return "it holds no README.md that says what was done and seen"
    if FAILED_STEP.search(text):
        return "README.md has a step that says FAIL; fix it and walk through it again"
    evidence = []
    for link in LINK.finditer(text):
        name = link.group(1) or link.group(2)
        path = folder / name.split("#")[0]
        if "://" in name or path.name == "README.md":
            continue
        if path.is_file() and path.stat().st_size:
            evidence.append(path)
        elif link.group(1):
            return f"README.md names {name}, which is missing or empty"
    if change.needs_picture:
        evidence = [path for path in evidence if path.suffix.lower() in PICTURES]
    if not evidence:
        return f"README.md names no {'picture' if change.needs_picture else 'evidence'} file"
    if any(path.stat().st_mtime < change.last_commit_at for path in evidence):
        return "some of the evidence is older than the change it should show"
    return ""


def record(root: Path, settings: Settings, kind: str, target: Path) -> int:
    memory = Memory(root)
    if kind == "review":
        if not target.is_file() or not target.read_bytes().strip():
            complain(f"the review was not recorded: {target} is missing or empty")
            return 1
        commit = git_line(root, "rev-parse", "HEAD")
        memory.write("review", commit, {"report": target.name})
        say(f"recorded: {commit[:9]} was reviewed")
        return 0
    change = change_to_prove(root, settings)
    if change is None:
        say("nothing to record: this branch changes nothing that needs proof")
        return 0
    problem = evidence_problem(target, change)
    if problem:
        complain("the proof was not recorded: " + problem)
        return 1
    memory.write("proof", change.key, {"folder": target.name})
    say(f"recorded: the change to {len(change.files)} files was seen working")
    return 0


def lines_in(root: Path, settings: Settings, commits: list[str]) -> dict[str, int]:
    changed: dict[str, int] = {}
    arguments = ("log", "--remerge-diff", "--find-renames", "--numstat", "--format=")
    output = git(root, *arguments, "-z", *commits).decode("utf-8", "surrogateescape")
    entries = iter(output.split("\0"))
    for entry in entries:
        counts = NUMSTAT.match(entry)
        if not counts:
            continue
        path = entry[counts.end() :]
        if not path:
            next(entries)
            path = next(entries)
        added, deleted = counts.groups()
        lines = 1 if added == "-" else int(added) + int(deleted)
        changed[path] = changed.get(path, 0) + lines
    named = settings.screens + settings.behaviour
    if not named:
        return changed
    wanted = matching(list(changed), settings.screens)
    wanted |= matching(list(changed), settings.behaviour)
    return {path: lines for path, lines in changed.items() if path in wanted}


def review_problem(root: Path, settings: Settings, memory: Memory) -> str:
    base = base_commit(root)
    outside = ["^" + base] if base else []
    own = git_line(root, "rev-list", "HEAD", *outside).split()
    reviewed = [name for name in own if memory.read("review", name)]
    if not reviewed:
        return "no commit of this branch was reviewed. Then: checks.py record review REPORT"
    unread = ["HEAD", *("^" + name for name in reviewed), *outside]
    changed = lines_in(root, settings, unread)
    total = sum(changed.values())
    if total <= settings.unreviewed_lines:
        return ""
    largest = sorted(changed, key=lambda path: (-changed[path], path))[:SHOWN_FILES]
    more = len(changed) - len(largest)
    names = ", ".join(largest) + (f" and {more} more" if more else "")
    shown = " ".join(name[:10] for name in unread)
    return (
        f"{total} lines changed since the last review: {names}."
        f" Review only `git log -p --remerge-diff {shown}`,"
        " then: checks.py record review REPORT"
    )


def gate(root: Path, settings: Settings) -> int:
    memory = Memory(root)
    missing = []
    if not mode(settings, False):
        missing.append(f"no checks are configured in {SETTINGS}")
    keys = keys_of(root, settings, files_at_head(root))
    unproven = [
        check.name
        for check in mode(settings, False)
        if not memory.earlier_pass(check, keys[check.name])
    ]
    if unproven:
        names = ", ".join(unproven)
        missing.append(
            f"not passed on the content of HEAD: {names}. Commit, then run scripts/verify."
        )
    unread = review_problem(root, settings, memory)
    if unread:
        missing.append(unread)
    change = change_to_prove(root, settings)
    if change and not memory.read("proof", change.key):
        what = "screenshots" if change.needs_picture else "output"
        missing.append(
            f"no proof that this change works: {what} of the running app."
            " Then: checks.py record proof FOLDER"
        )
    for line in missing:
        say("MISSING " + line)
    if not missing:
        say("OK: checked, reviewed and proven")
    return 1 if missing else 0


def arguments(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="action", required=True)
    runner = commands.add_parser("run")
    runner.add_argument("--quick", action="store_true")
    runner.add_argument("--fresh", action="store_true")
    runner.add_argument("--only", action="append", default=[], metavar="NAME")
    commands.add_parser("plan").add_argument("--quick", action="store_true")
    recorder = commands.add_parser("record")
    recorder.add_argument("kind", choices=("review", "proof"))
    recorder.add_argument("target", type=Path)
    commands.add_parser("gate")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    chosen = arguments(argv)
    root = Path(__file__).resolve().parents[1]
    try:
        settings = read_settings(root)
        if chosen.action == "run":
            return run(root, settings, chosen.quick, chosen.fresh, chosen.only)
        if chosen.action == "plan":
            return plan(root, settings, chosen.quick)
        if chosen.action == "record":
            return record(root, settings, chosen.kind, chosen.target)
        return gate(root, settings)
    except (BadSettings, OSError, subprocess.TimeoutExpired) as error:
        complain(f"scripts/checks.py: {error}")
        return 2


if __name__ == "__main__":
    sys.exit(main())
