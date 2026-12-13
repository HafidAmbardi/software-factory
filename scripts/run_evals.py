#!/usr/bin/env python3
"""Run the plugin's eval cases and keep a small tracked record of the result.

Usage: run_evals.py [--plugin DIR] [--case GLOB] [--runs N]
                    [--max-cost-usd N] [--out-dir DIR] [--from-json FILE]

Runs `claude plugin eval` on --plugin (default ./plugins/factory) up to a cost
of --max-cost-usd (default 5), and writes <out-dir>/<YYYY-MM-DD>.json (local
date; --out-dir defaults to docs/factory/evals). A run spends the plan usage
of the person who starts it. Its full result, with excerpts and local paths,
stays in <plugin>/evals/results/<timestamp>/, which git ignores for a plugin
under plugins/. --from-json reads such an aggregate-result.json and runs
nothing, so only --plugin and --out-dir apply with it.

Relative paths are taken from the repository root, which is the parent of
this script's folder. A --plugin that starts with neither a dot nor a slash
gets `./` in front, so that it is never read as the name of an installed
plugin.

Claude Code is found as scripts/verify finds it: CLAUDE_BIN and nothing else
when that is set, else CLAUDE_CODE_EXECPATH when it can run, else `claude` on
PATH. The command keeps the terminal. The person reads and answers its
questions, Ctrl-C is left to it, it has no time limit, and no flag that
answers a question for the person is passed. Nor is --json, under which it
refuses an untrusted folder instead of asking about it
(https://code.claude.com/docs/en/plugin-evals.md).

The record holds schemaVersion, claudeVersion, partial, partialReason,
costUsd, aggregates (overallScore, casesPassed, casesTotal, meanDelta) and
cases (name, aggregates with score and delta, and skills), sorted by name. A
field that the result lacks, or holds in another type, is null. Text is cut to
200 characters, and withheld when it has a slash or a backslash in it. A
result whose schemaVersion is not 1 is refused. Score and delta are null for
every case of a run that was cut short (partial), and for a case in which the
cost ceiling skipped a judge: the documentation calls those not comparable.

skills maps each skill of the plugin that the case covers to the hash of its
folder. Both come from plugins/factory/skills/audit/scripts/audit_facts.py,
which is asked before the run, so a skill that is edited during the run does
not count as measured. With --from-json they are the hashes of that moment:
record a result before its skills change.

When today's record exists, a new case replaces the one of the same name and
the other cases stay, with the hashes they had. If any stays, aggregates is
null, because the totals of one run do not describe a merged list.

Prints the path of the run's report.html when there is one, then how many
cases were replaced, added and kept, then the path of the record. The exit
status is that of the command as a shell reports it, or 0 with --from-json.
When no record is written, one line on stderr says why and the exit status is
1, or that of the command when it failed and left no readable result. A usage
error exits 2.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
AUDIT_FACTS = "plugins/factory/skills/audit/scripts/audit_facts.py"
AUDIT_FACTS_TIMEOUT_SECONDS = 120
TEXT_LIMIT = 200
WITHHELD = "withheld: it named a local path"
VERSION_NUMBER = re.compile(r"\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?")
SHA256 = re.compile(r"[0-9a-f]{64}")
RUN_TOTALS = ("overallScore", "casesPassed", "casesTotal", "meanDelta")
CASE_SCORES = ("score", "delta")
NO_CLAUDE_CODE = (
    "no case was run, because no Claude Code command that can run was found."
    " Set CLAUDE_BIN to the path of Claude Code."
)


class _Problem(Exception):
    def __init__(self, message: str, status: int = 1) -> None:
        super().__init__(message)
        self.status = status


def plugin_path(text: str) -> str:
    return text if text.startswith((".", "/")) else "./" + text


def not_a_flag(text: str) -> str:
    if text.startswith("-"):
        raise argparse.ArgumentTypeError("a value that starts with a dash would reach the command as a flag")
    return text


def run_count(text: str) -> str:
    if not re.fullmatch(r"[1-9][0-9]*", text):
        raise argparse.ArgumentTypeError("must be a whole number above 0")
    return text


def cost_limit(text: str) -> str:
    if not re.fullmatch(r"[0-9]*\.?[0-9]+", text) or float(text) == 0:
        raise argparse.ArgumentTypeError("must be a number above 0")
    return text


def claude_command() -> Optional[str]:
    chosen = os.environ.get("CLAUDE_BIN")
    if chosen:
        return shutil.which(chosen)
    running = os.environ.get("CLAUDE_CODE_EXECPATH")
    return (shutil.which(running) if running else None) or shutil.which("claude")


def run_to_the_end(command: List[str]) -> int:
    try:
        process = subprocess.Popen(command)
    except OSError:
        raise _Problem(NO_CLAUDE_CODE)
    while True:
        try:
            status = process.wait()
        except KeyboardInterrupt:
            continue
        return status if status >= 0 else 128 - status


def new_results_folder(plugin: str) -> str:
    while True:
        timestamp = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H-%M-%S-%fZ")
        folder = os.path.join(plugin, "evals", "results", timestamp)
        if not os.path.exists(folder):
            return folder


def read_object(path: Path) -> Optional[Dict[str, Any]]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def skills_by_case(plugin: str) -> Dict[str, Dict[str, str]]:
    command = [sys.executable, AUDIT_FACTS, "--repo", ".", "--offline", "--claude-bin", os.devnull]
    try:
        completed = subprocess.run(command, capture_output=True, timeout=AUDIT_FACTS_TIMEOUT_SECONDS)
        facts = json.loads(completed.stdout)
    except (OSError, subprocess.TimeoutExpired, ValueError):
        raise _Problem("%s did not run, so no case was run and nothing was recorded." % AUDIT_FACTS)
    covered: Dict[str, Dict[str, str]] = {}
    for skill in facts["skills"]:
        if Path(plugin).resolve() in Path(skill["path"]).resolve().parents:
            for case in facts["evals"]["by_skill"].get(skill["name"], []):
                covered.setdefault(case, {})[skill["name"]] = skill["hash"]
    return covered


def result_of_run(args: argparse.Namespace) -> Tuple[int, Dict[str, Any]]:
    claude = claude_command()
    if claude is None:
        raise _Problem(NO_CLAUDE_CODE)
    folder = new_results_folder(args.plugin)
    command = [claude, "plugin", "eval", args.plugin, "--no-publish", "--output-dir", folder]
    command += ["--max-cost-usd", args.max_cost_usd]
    if args.case is not None:
        command += ["--case", args.case]
    if args.runs is not None:
        command += ["--runs", args.runs]
    status = run_to_the_end(command)
    report = os.path.join(folder, "report.html")
    if os.path.exists(report):
        print("report: %s" % os.path.relpath(report))
    result = read_object(Path(folder) / "aggregate-result.json")
    if result is None:
        raise _Problem(
            "the command ended with status %d and left no readable result, so nothing was recorded." % status,
            status or 1,
        )
    return status, result


def result_in_file(path: Path) -> Dict[str, Any]:
    result = read_object(path)
    if result is None:
        raise _Problem(
            "the --from-json file is not a readable result, so nothing was recorded."
            " A relative path is taken from the repository root."
        )
    return result


def schema_version(document: Dict[str, Any]) -> str:
    return json.dumps(document.get("schemaVersion"))


def finite_number(value: Any) -> Optional[float]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return value if abs(value) < math.inf else None


def numbers(value: Any, names: Tuple[str, ...]) -> Optional[Dict[str, Optional[float]]]:
    if not isinstance(value, dict):
        return None
    return {name: finite_number(value.get(name)) for name in names}


def text_without_path(value: Any) -> Optional[str]:
    if not isinstance(value, str):
        return None
    return WITHHELD if "/" in value or "\\" in value else value[:TEXT_LIMIT]


def version_number(value: Any) -> Optional[str]:
    match = VERSION_NUMBER.search(value) if isinstance(value, str) else None
    return match.group(0) if match else None


def by_name(cases: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return sorted(cases, key=lambda case: case["name"] or "")


def hashes(value: Any) -> Dict[str, str]:
    if not isinstance(value, dict):
        return {}
    return {name: text for name, text in value.items() if isinstance(text, str) and SHA256.fullmatch(text)}


def has_skipped_judges(case: Dict[str, Any]) -> bool:
    arms = case.get("arms")
    runs = [run for arm in arms.values() if isinstance(arm, list) for run in arm] if isinstance(arms, dict) else []
    return any(isinstance(run, dict) and run.get("skippedPaidGraders") is True for run in runs)


def case_records(cases: Any, cut_short: bool = False) -> Optional[List[Dict[str, Any]]]:
    if not isinstance(cases, list):
        return None
    return by_name([
        {
            "name": text_without_path(case.get("name")),
            "aggregates": numbers({} if cut_short or has_skipped_judges(case) else case.get("aggregates"), CASE_SCORES),
            "skills": hashes(case.get("skills")),
        }
        for case in cases if isinstance(case, dict)
    ])


def record_of(result: Dict[str, Any], covered: Dict[str, Dict[str, str]]) -> Dict[str, Any]:
    partial = result.get("partial")
    cases = case_records(result.get("cases"), cut_short=partial is True)
    for case in cases or []:
        case["skills"] = covered.get(case["name"], {})
    return {
        "schemaVersion": 1,
        "claudeVersion": version_number(result.get("claudeVersion")),
        "partial": partial if isinstance(partial, bool) else None,
        "partialReason": text_without_path(result.get("partialReason")),
        "costUsd": finite_number(result.get("costUsd")),
        "aggregates": numbers(result.get("aggregates"), RUN_TOTALS),
        "cases": cases,
    }


def recorded_cases(path: Path) -> List[Dict[str, Any]]:
    if not os.path.exists(path):
        return []
    earlier = read_object(path)
    if earlier is None or schema_version(earlier) != "1":
        raise _Problem(
            "%s exists and is not a readable record, so nothing was written."
            " Repair or remove it, then pass the run's aggregate-result.json to --from-json." % os.path.relpath(path)
        )
    return case_records(earlier.get("cases")) or []


def update_record(path: Path, record: Dict[str, Any]) -> str:
    new = record["cases"] or []
    old = recorded_cases(path)
    new_names = {case["name"] for case in new}
    old_names = {case["name"] for case in old}
    kept = [case for case in old if case["name"] not in new_names]
    if kept:
        record = dict(record, aggregates=None, cases=by_name(new + kept))
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    except OSError as error:
        raise _Problem("%s cannot be written: %s." % (os.path.relpath(path), error.strerror))
    return "cases: %d replaced, %d added, %d kept" % (
        len(new_names & old_names), len(new_names - old_names), len(kept)
    )


def parse_arguments(argv: Optional[List[str]]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the plugin's eval cases and record the result.")
    parser.add_argument("--plugin", metavar="DIR", type=plugin_path, default="./plugins/factory",
                        help="plugin folder (default: ./plugins/factory)")
    parser.add_argument("--case", metavar="GLOB", type=not_a_flag, help="run only the cases whose name matches")
    parser.add_argument("--runs", metavar="N", type=run_count,
                        help="runs of each case (default: the case's own number)")
    parser.add_argument("--max-cost-usd", metavar="N", type=cost_limit, default="5",
                        help="cost at which the run stops (default: 5)")
    parser.add_argument("--out-dir", metavar="DIR", default="docs/factory/evals",
                        help="folder of the records (default: docs/factory/evals)")
    parser.add_argument("--from-json", metavar="FILE", help="record this aggregate-result.json and run nothing")
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_arguments(argv)
    os.chdir(ROOT)
    try:
        covered = skills_by_case(args.plugin)
        if args.from_json is None:
            status, result = result_of_run(args)
        else:
            status, result = 0, result_in_file(Path(args.from_json))
        found = schema_version(result)
        if found != "1":
            raise _Problem("the result has schemaVersion %s and only 1 is supported, so nothing was recorded." % found)
        path = Path(args.out_dir) / (dt.date.today().isoformat() + ".json")
        counts = update_record(path, record_of(result, covered))
    except _Problem as problem:
        print("scripts/run_evals.py: %s" % problem, file=sys.stderr)
        return problem.status
    print(counts)
    print(os.path.relpath(path))
    return status


if __name__ == "__main__":
    sys.exit(main())
