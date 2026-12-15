#!/usr/bin/env python3
"""SessionStart hook: routing note, overdue maintenance note, state pruning.

Reads one JSON object on stdin and uses its `source` field. The project root is
`CLAUDE_PROJECT_DIR`, else the input's `cwd`. Without `.factory/config.json` at
the project root it does nothing.

When `routing.reminder` is `session`, the default, it prints the routing note,
after compaction too. When `source` is `startup` and something is overdue, it
prints one header line saying that what follows is a note to pass on to the user
and not a task to start, then one line per overdue item: what it is, the date of
the last one (or that none is recorded) and the command that runs one. Nothing
is run.

- audit: the newest `docs/factory/audits/YYYY-MM-DD*` file is older than
  `cadence.audit_days`, or there is none;
- improve: the newest `opened:` date in the front matter of
  `docs/factory/experiments/NNNN-*.md` is older than `cadence.improve_days`,
  or no record with a valid date exists.

"Older than N days" means more than N whole days between that date and today.
At every session start it also prunes turn-state files not modified for 30 days
(module `turn_state` beside this script). It always exits 0, including on any
internal error.
"""
from __future__ import annotations

import datetime
import os
import re
import sys
from typing import Any, Dict, List, Optional

OVERDUE_HEADER = (
    "Factory maintenance note for the user: the lines below are information to pass on, "
    "not a task to start."
)

AUDIT_FILE_NAME = re.compile(r"^(\d{4}-\d{2}-\d{2})")
EXPERIMENT_FILE_NAME = re.compile(r"^\d{4}-.+\.md$")
OPENED_LINE = re.compile(r"^opened:\s*(\d{4}-\d{2}-\d{2})\s*$")
DEFAULT_AUDIT_DAYS = 30
DEFAULT_IMPROVE_DAYS = 14


def day_count(value: Any, default: int) -> int:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0:
        return default
    return int(value)


def parse_date(text: str) -> Optional[datetime.date]:
    try:
        return datetime.datetime.strptime(text, "%Y-%m-%d").date()
    except ValueError:
        return None


def list_files(directory: str) -> List[str]:
    if not os.path.isdir(directory):
        return []
    return [name for name in os.listdir(directory) if os.path.isfile(os.path.join(directory, name))]


def newest_audit_date(root: str) -> Optional[datetime.date]:
    dates = []
    for name in list_files(os.path.join(root, "docs", "factory", "audits")):
        match = AUDIT_FILE_NAME.match(name)
        parsed = parse_date(match.group(1)) if match else None
        if parsed is not None:
            dates.append(parsed)
    return max(dates) if dates else None


def front_matter_lines(path: str) -> List[str]:
    with open(path, encoding="utf-8", errors="replace") as handle:
        lines = handle.read().splitlines()
    if not lines or lines[0].strip() != "---":
        return []
    for index in range(1, len(lines)):
        if lines[index].strip() == "---":
            return lines[1:index]
    return []


def opened_date(path: str) -> Optional[datetime.date]:
    for line in front_matter_lines(path):
        match = OPENED_LINE.match(line.strip())
        if match:
            return parse_date(match.group(1))
    return None


def newest_experiment_date(root: str) -> Optional[datetime.date]:
    directory = os.path.join(root, "docs", "factory", "experiments")
    dates = []
    for name in list_files(directory):
        if not EXPERIMENT_FILE_NAME.match(name):
            continue
        parsed = opened_date(os.path.join(directory, name))
        if parsed is not None:
            dates.append(parsed)
    return max(dates) if dates else None


def overdue_line(
    item: str, last: Optional[datetime.date], limit_days: int, command: str, today: datetime.date
) -> Optional[str]:
    if last is not None and (today - last).days <= limit_days:
        return None
    if last is None:
        return "- {0} is overdue: none is recorded; {1} runs one.".format(item, command)
    return "- {0} is overdue: the last one was on {1}, more than {2} days ago; {3} runs one.".format(
        item, last.isoformat(), limit_days, command
    )


def overdue_lines(root: str, config: Dict[str, Any]) -> List[str]:
    import hook_context

    today = datetime.date.today()
    audit_days = day_count(
        hook_context.setting(config, "cadence", "audit_days", DEFAULT_AUDIT_DAYS), DEFAULT_AUDIT_DAYS
    )
    improve_days = day_count(
        hook_context.setting(config, "cadence", "improve_days", DEFAULT_IMPROVE_DAYS), DEFAULT_IMPROVE_DAYS
    )
    candidates = [
        overdue_line("An audit", newest_audit_date(root), audit_days, "/factory:audit", today),
        overdue_line(
            "An improvement cycle", newest_experiment_date(root), improve_days, "/factory:improve", today
        ),
    ]
    items = [line for line in candidates if line is not None]
    return [OVERDUE_HEADER] + items if items else []


def prune_turn_state() -> None:
    import turn_state

    turn_state.prune()


def main() -> int:
    import hook_context

    payload = hook_context.read_payload()
    found = hook_context.project_and_config(payload)
    if found is None:
        return 0
    root, config = found
    output = []
    if hook_context.routing_reminder(config) == "session":
        output.append(hook_context.ROUTING_NOTE)
    if payload.get("source") == "startup":
        output.extend(overdue_lines(root, config))
    try:
        prune_turn_state()
    except Exception:
        pass
    if output:
        sys.stdout.write("\n".join(output) + "\n")
    return 0


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
    sys.exit(0)
