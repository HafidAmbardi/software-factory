#!/usr/bin/env python3
"""Stop hook: keep the agent working while its own turn's changes fail verify.

Reads one JSON object on stdin and uses `session_id`; `stop_hook_active` is
not used. The project root is `CLAUDE_PROJECT_DIR`, else the input's `cwd`.
Without `.factory/config.json` at the project root it does nothing. Fingerprint
and state come from the `turn_state` module beside this script.

Exits 0 at once when `hooks.verify_on_stop` is false, when the project is not
inside a git work tree, or when `verify.quick` is empty. "Closing the turn"
clears `turn_start_fingerprint` and `blocked_fingerprint` and resets
`consecutive_blocks`. Otherwise the first case that applies wins:

1. Fingerprint equals `turn_start_fingerprint`: closes the turn, exits 0.
2. Fingerprint equals `passed_fingerprint` or `released_fingerprint`: closes
   the turn, exits 0.
3. No `turn_start_fingerprint` and a clean work tree: exits 0.
4. Fingerprint equals `blocked_fingerprint`: releases.
5. The program in `verify.quick` (its first word that is not a `NAME=value`
   assignment) contains `/` and names no file (relative paths are looked up
   under the project root): prints a `systemMessage` naming
   `/factory:setup`, closes the turn, exits 0.
6. Runs `verify.quick` through the shell from the project root, limited by
   `hooks.verify_timeout_seconds` (capped at 240; 120 when not a positive
   number); on timeout the whole process group is killed.
   After a run, "the fingerprint" is that of the tree as the run left it.
   - Pass: stores it as `passed_fingerprint`, closes the turn, exits 0.
   - Exit status 127 or timeout: an environment failure. Stores it as
     `released_fingerprint`, closes the turn, prints a `systemMessage` that
     names the cause and ends with the last 500 characters of the output,
     exits 0.
   - Other fail below `hooks.max_stop_blocks`: increments the counter,
     stores it as `blocked_fingerprint`, writes the block message to stderr,
     exits 2.
   - Other fail at the limit: releases.

Release: stores the fingerprint as `released_fingerprint`, closes the turn,
prints a `systemMessage` saying verify still fails and a person should look,
exits 0. The block message is a line naming the command and its exit status, a line asking to fix what this turn broke, or to say so and stop
without more edits when the failure is not the agent's own work or needs the
person's answer, and the last 4,000 characters of the combined output. A shell that cannot be
launched yields a `systemMessage`, closes the turn and exits 0. Any internal
error exits 0 silently.
"""
from __future__ import annotations

import json
import os
import re
import shlex
import signal
import subprocess
import sys
from typing import Any, Dict, Optional, Tuple

DEFAULT_QUICK_COMMAND = "scripts/verify --quick"
DEFAULT_TIMEOUT_SECONDS = 120.0
MAX_TIMEOUT_SECONDS = 240.0
DEFAULT_MAX_STOP_BLOCKS = 2
OUTPUT_TAIL_CHARACTERS = 4000
ENVIRONMENT_TAIL_CHARACTERS = 500
COMMAND_NOT_FOUND_STATUS = 127
KILL_GRACE_SECONDS = 5
BLOCK_EXIT_STATUS = 2
ENVIRONMENT_ASSIGNMENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
OWNERSHIP_LINE = (
    "Fix what this turn's changes broke. If the failure comes from work that is not yours, "
    "or you need the person's answer before you can fix it, say so and stop without more edits."
)


def is_positive_number(value: Any) -> bool:
    return not isinstance(value, bool) and isinstance(value, (int, float)) and value > 0


def verify_timeout(configured: Any) -> float:
    seconds = float(configured) if is_positive_number(configured) else DEFAULT_TIMEOUT_SECONDS
    return min(seconds, MAX_TIMEOUT_SECONDS)


def max_stop_blocks(configured: Any) -> int:
    if isinstance(configured, bool) or not isinstance(configured, int) or configured < 0:
        return DEFAULT_MAX_STOP_BLOCKS
    return configured


def block_count(state: Dict[str, Any]) -> int:
    blocks = state.get("consecutive_blocks")
    return blocks if isinstance(blocks, int) and not isinstance(blocks, bool) and blocks >= 0 else 0


def program_word(command: str) -> str:
    try:
        words = shlex.split(command)
    except ValueError:
        words = command.split()
    for word in words:
        if not ENVIRONMENT_ASSIGNMENT.match(word):
            return word
    return ""


def names_missing_file(command: str, root: str) -> bool:
    program = program_word(command)
    return "/" in program and not os.path.isfile(os.path.join(root, program))


def run_verify(command: str, cwd: str, timeout: float) -> Tuple[Optional[int], str]:
    process = subprocess.Popen(
        command,
        shell=True,
        cwd=cwd,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        start_new_session=True,
    )
    try:
        output, _ = process.communicate(timeout=timeout)
        return process.returncode, output.decode("utf-8", errors="replace")
    except subprocess.TimeoutExpired:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except OSError:
            process.kill()
        try:
            output, _ = process.communicate(timeout=KILL_GRACE_SECONDS)
        except subprocess.TimeoutExpired:
            output = b""
        return None, output.decode("utf-8", errors="replace")


def format_seconds(seconds: float) -> str:
    return str(int(seconds)) if seconds == int(seconds) else str(seconds)


def failure_summary(command: str, exit_status: int) -> str:
    return "Verify command `{0}` failed with exit status {1}.".format(command, exit_status)


def environment_failure(command: str, exit_status: Optional[int], timeout: float) -> str:
    if exit_status is None:
        return (
            "Verify command `{0}` timed out after {1} seconds. A timeout most often comes from the size of the check "
            "or the load on the machine, not from this turn's changes; `hooks.verify_timeout_seconds` "
            "(at most 240) sets the limit, and a quick command that checks only changed files finishes sooner."
        ).format(command, format_seconds(timeout))
    return (
        "Verify command `{0}` failed with exit status 127: the shell could not find a program it runs. "
        "The hook runs it through /bin/sh without a login shell's setup, so tools that a manager "
        "such as mise or asdf puts on PATH are missing unless `verify.quick` puts their shims on PATH."
    ).format(command)


def environment_message(reason: str, output: str) -> str:
    message = "{0} No change to the code fixes this, so the agent was allowed to stop; a person should look.".format(reason)
    tail = output[-ENVIRONMENT_TAIL_CHARACTERS:].strip()
    return message + ("\nLast output:\n" + tail if tail else "")


def system_message(text: str) -> None:
    sys.stdout.write(json.dumps({"systemMessage": text}) + "\n")


def release_message(reason: str) -> str:
    return "{0} Verify still fails, so the agent was allowed to stop; a person should look.".format(reason)


def main() -> int:
    import hook_context
    import turn_state

    payload = hook_context.read_payload()
    found = hook_context.project_and_config(payload)
    if found is None:
        return 0
    root, config = found
    if hook_context.setting(config, "hooks", "verify_on_stop", True) is False:
        return 0
    command = hook_context.setting(config, "verify", "quick", DEFAULT_QUICK_COMMAND)
    if not isinstance(command, str) or not command.strip():
        return 0
    top = turn_state.work_tree_top(root)
    if top is None:
        return 0

    path = turn_state.state_path(root, payload.get("session_id"))
    state = turn_state.load(path) or turn_state.empty_state()
    fingerprint, clean = turn_state.fingerprint(top)
    turn_start = state.get("turn_start_fingerprint")

    if fingerprint == turn_start or fingerprint in (
        state.get("passed_fingerprint"),
        state.get("released_fingerprint"),
    ):
        turn_state.close_turn(state)
        turn_state.save(path, state)
        return 0

    if not turn_start and clean:
        return 0

    if fingerprint == state.get("blocked_fingerprint"):
        state["released_fingerprint"] = fingerprint
        turn_state.close_turn(state)
        turn_state.save(path, state)
        system_message(
            release_message("Nothing changed since the factory Stop hook last blocked on `{0}`.".format(command))
        )
        return 0

    if names_missing_file(command, root):
        turn_state.close_turn(state)
        turn_state.save(path, state)
        system_message(
            "The verify command `{0}` is missing from this repository; /factory:setup creates it.".format(command)
        )
        return 0

    timeout = verify_timeout(hook_context.setting(config, "hooks", "verify_timeout_seconds", None))
    try:
        exit_status, output = run_verify(command, root, timeout)
    except OSError:
        turn_state.close_turn(state)
        turn_state.save(path, state)
        system_message("The factory Stop hook could not launch a shell to run `{0}`.".format(command))
        return 0

    after_run, _ = turn_state.fingerprint(top)
    if exit_status == 0:
        state["passed_fingerprint"] = after_run
        turn_state.close_turn(state)
        turn_state.save(path, state)
        return 0

    if exit_status is None or exit_status == COMMAND_NOT_FOUND_STATUS:
        state["released_fingerprint"] = after_run
        turn_state.close_turn(state)
        turn_state.save(path, state)
        system_message(environment_message(environment_failure(command, exit_status, timeout), output))
        return 0

    blocks = block_count(state)
    limit = max_stop_blocks(hook_context.setting(config, "hooks", "max_stop_blocks", DEFAULT_MAX_STOP_BLOCKS))
    summary = failure_summary(command, exit_status)
    if blocks < limit:
        state["consecutive_blocks"] = blocks + 1
        state["blocked_fingerprint"] = after_run
        turn_state.save(path, state)
        sys.stderr.write(summary + "\n" + OWNERSHIP_LINE + "\n" + output[-OUTPUT_TAIL_CHARACTERS:])
        return BLOCK_EXIT_STATUS

    state["released_fingerprint"] = after_run
    turn_state.close_turn(state)
    turn_state.save(path, state)
    reason = summary if limit == 0 else "{0} It has failed {1} times in a row.".format(summary, limit + 1)
    system_message(release_message(reason))
    return 0


if __name__ == "__main__":
    try:
        exit_status = main()
    except Exception:
        exit_status = 0
    sys.exit(exit_status)
