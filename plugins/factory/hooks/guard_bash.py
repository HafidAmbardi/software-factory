#!/usr/bin/env python3
"""PreToolUse hook for Bash: deny or ask before destructive shell commands,
and ask before a push to the default branch or a merge on GitHub.

Reads one JSON object on stdin and uses `tool_name`, `tool_input.command` and
`cwd`. The project root is `CLAUDE_PROJECT_DIR`, else the input's `cwd`.
Without `.factory/config.json` at the project root it does nothing.

It prints nothing when `hooks.guard_bash` is false, when the tool is not
`Bash`, or when the command matches any regular expression in `guard.allow`.
Otherwise the whole command string is matched against DENY_RULES, then
ASK_RULES, then GITHUB_MERGE, and every `git push` in it is checked for the
default branch. On a match it prints a PreToolUse `hookSpecificOutput` object
with `permissionDecision` set to `deny` or `ask` and a short reason. With no
match it prints nothing. It always exits 0, including on any internal error.

The default branch is main, master, or what origin/HEAD points to. A push that
names no branch goes where the current branch of `cwd` goes. The last two
checks match only where a shell command can start, so a quoted mention passes.

This is a seatbelt, not the control that protects production.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from typing import Any, Dict, List, Optional, Pattern, Set, Tuple

SAME_COMMAND = r"[^;&|\n]*"
GIT = r"\bgit\s+(?:-[Cc]\s+\S+\s+|--[\w-]+(?:=\S+)?\s+)*"
FORCE_PUSH_FLAG = r"(?=" + SAME_COMMAND + r"\s(?:--force(?:-with-lease)?(?:=\S*)?|-[a-zA-Z]*f[a-zA-Z]*)(?=\s|$|[;&|]))"
NAMES_MAIN_OR_MASTER = r"(?=" + SAME_COMMAND + r"[\s:+](?:main|master)(?=\s|$|[;&|]))"
RECURSIVE_FLAG = r"(?=" + SAME_COMMAND + r"\s(?:-[a-zA-Z]*[rR][a-zA-Z]*|--recursive)(?=\s|$))"
FORCE_FLAG = r"(?=" + SAME_COMMAND + r"\s(?:-[a-zA-Z]*f[a-zA-Z]*|--force)(?=\s|$))"
PRECIOUS_RM_TARGET = r"""\s["']?(?:/\*?|~/?\*?|\$HOME/?\*?|\$\{HOME\}/?\*?|(?:\./)?\.git/?)["']?(?=\s|$|[;&|])"""

COMMAND_START = r"(?:^|[;&|(\n]|\b(?:do|then|else)\s)\s*(?:\w+=\S*\s+)*(?:sudo\s+)?"
GIT_PUSH = re.compile(COMMAND_START + GIT + r"push\b(?P<arguments>" + SAME_COMMAND + r")")
GITHUB_MERGE = re.compile(COMMAND_START + r"gh\s+(?:pr\s+merge\b|api\b" + SAME_COMMAND + r"\bpulls/\d+/merge\b)")
REDIRECTION = re.compile(r"^\d*[<>]")
USUAL_DEFAULT_BRANCHES = {"main", "master"}
GIT_TIMEOUT_SECONDS = 5

Rule = Tuple[Pattern[str], str]

DENY_RULES: List[Rule] = [
    (re.compile(r"\bterraform\s+destroy\b"), "terraform destroy"),
    (re.compile(r"\bterraform\s+apply\b" + SAME_COMMAND + r"\s-destroy\b"), "terraform apply -destroy"),
    (re.compile(r"\btofu\s+destroy\b"), "tofu destroy"),
    (re.compile(r"\bpulumi\s+destroy\b"), "pulumi destroy"),
    (
        re.compile(r"\brm\b" + RECURSIVE_FLAG + FORCE_FLAG + SAME_COMMAND + PRECIOUS_RM_TARGET),
        "recursive forced rm of /, ~, $HOME or .git",
    ),
    (re.compile(r"\bdrop\s+database\b", re.IGNORECASE), "SQL DROP DATABASE"),
    (re.compile(r"\bgh\s+repo\s+delete\b"), "gh repo delete"),
    (
        re.compile(GIT + r"push\b" + FORCE_PUSH_FLAG + NAMES_MAIN_OR_MASTER),
        "force push to main or master",
    ),
    (re.compile(r"\baws\s+rds\s+delete-db-(?:instance|cluster)\b"), "aws rds delete-db-instance or delete-db-cluster"),
    (re.compile(r"\bgcloud\s+sql\s+instances\s+delete\b"), "gcloud sql instances delete"),
    (re.compile(r"\bsupabase\s+db\s+reset\b" + SAME_COMMAND + r"\s--linked\b"), "supabase db reset --linked"),
    (
        re.compile(r"\brailway\s+(?:volumes?|environments?|services?)\s+delete\b"),
        "railway volume, environment or service delete",
    ),
    (
        re.compile(r"\b(?:fly|flyctl)\s+(?:apps?|volumes?)\s+(?:destroy|delete)\b"),
        "fly apps or volumes destroy",
    ),
    (
        re.compile(r"\bkubectl\b" + SAME_COMMAND + r"\bdelete\s+(?:namespaces?|ns)\b"),
        "kubectl delete namespace",
    ),
]

ASK_RULES: List[Rule] = [
    (re.compile(r"\bdrop\s+table\b", re.IGNORECASE), "SQL DROP TABLE"),
    (re.compile(r"\bdrop\s+schema\b", re.IGNORECASE), "SQL DROP SCHEMA"),
    (re.compile(r"\btruncate\s+(?:table\s+)?[A-Za-z_\"`]", re.IGNORECASE), "SQL TRUNCATE"),
    (re.compile(GIT + r"reset\b" + SAME_COMMAND + r"\s--hard\b"), "git reset --hard"),
    (re.compile(GIT + r"clean\b" + FORCE_FLAG), "git clean -f"),
    (re.compile(GIT + r"push\b" + FORCE_PUSH_FLAG), "force push"),
    (
        re.compile(GIT + r"branch\b" + SAME_COMMAND + r"\s(?:-[a-zA-Z]*D[a-zA-Z]*)(?=\s|$|[;&|])"),
        "git branch -D",
    ),
    (re.compile(r"\bprisma\s+migrate\s+reset\b"), "prisma migrate reset"),
    (re.compile(r"\balembic\b" + SAME_COMMAND + r"\bdowngrade\s+base\b"), "alembic downgrade base"),
    (re.compile(r"\b(?:rails|rake)\s+db:(?:drop|reset)\b"), "rails db:drop or db:reset"),
    (re.compile(r"\bdropdb\b"), "dropdb"),
]


def matches_allow_list(command: str, allow_patterns: Any) -> bool:
    if not isinstance(allow_patterns, list):
        return False
    for pattern in allow_patterns:
        if not isinstance(pattern, str):
            continue
        try:
            if re.search(pattern, command):
                return True
        except re.error:
            continue
    return False


def first_matching_label(command: str, rules: List[Rule]) -> Optional[str]:
    for pattern, label in rules:
        if pattern.search(command):
            return label
    return None


def symbolic_ref(directory: str, name: str) -> Optional[str]:
    completed = subprocess.run(
        ["git", "-C", directory, "symbolic-ref", "--short", "-q", name],
        capture_output=True,
        text=True,
        timeout=GIT_TIMEOUT_SECONDS,
    )
    return completed.stdout.strip() or None


def pushes_to_default_branch(command: str, directory: str) -> bool:
    for match in GIT_PUSH.finditer(command):
        words = [word.strip("\"'") for word in match.group("arguments").split()]
        options = {word for word in words if word.startswith("-")}
        if options & {"--dry-run", "-n"}:
            continue
        if options & {"--all", "--branches", "--mirror"}:
            return True
        current = symbolic_ref(directory, "HEAD")
        refspecs = [word for word in words if not word.startswith("-") and not REDIRECTION.match(word)][1:]
        if not refspecs and "--tags" not in options:
            refspecs = ["HEAD"]
        if destinations(refspecs, current) & default_branches(directory):
            return True
    return False


def destinations(refspecs: List[str], current: Optional[str]) -> Set[str]:
    names = {refspec.lstrip("+").split(":")[-1] for refspec in refspecs}
    return {(current or "") if name in ("HEAD", "@") else name.replace("refs/heads/", "", 1) for name in names}


def default_branches(directory: str) -> Set[str]:
    remote_head = symbolic_ref(directory, "refs/remotes/origin/HEAD")
    return USUAL_DEFAULT_BRANCHES | ({remote_head.split("/", 1)[-1]} if remote_head else set())


def decision(kind: str, reason: str) -> Dict[str, Any]:
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": kind,
            "permissionDecisionReason": reason,
        }
    }


def guard_decision(command: str, directory: str) -> Optional[Dict[str, Any]]:
    denied = first_matching_label(command, DENY_RULES)
    if denied is not None:
        return decision(
            "deny",
            "The factory guard blocked this command because it matches '{0}'; "
            "if it is intended, a person can run it themselves.".format(denied),
        )
    asked = first_matching_label(command, ASK_RULES)
    if asked is not None:
        return decision(
            "ask",
            "The factory guard asks a person to confirm this command because it matches "
            "'{0}', which can destroy work or data that may not be recoverable.".format(asked),
        )
    if GITHUB_MERGE.search(command):
        return decision(
            "ask",
            "The factory guard asks a person to confirm this command because it merges a pull request, "
            "and the owner decides what is merged.",
        )
    if pushes_to_default_branch(command, directory):
        return decision(
            "ask",
            "The factory guard asks a person to confirm this command because it pushes to the default branch. "
            "Push a branch and open a pull request instead.",
        )
    return None


def main() -> int:
    import hook_context

    payload = hook_context.read_payload()
    found = hook_context.project_and_config(payload)
    if found is None:
        return 0
    root, config = found
    if hook_context.setting(config, "hooks", "guard_bash", True) is False:
        return 0
    if payload.get("tool_name") != "Bash":
        return 0
    tool_input = payload.get("tool_input")
    command = tool_input.get("command") if isinstance(tool_input, dict) else None
    if not isinstance(command, str) or not command.strip():
        return 0
    if matches_allow_list(command, hook_context.setting(config, "guard", "allow", [])):
        return 0
    cwd = payload.get("cwd")
    result = guard_decision(command, cwd if isinstance(cwd, str) and os.path.isdir(cwd) else root)
    if result is not None:
        sys.stdout.write(json.dumps(result) + "\n")
    return 0


if __name__ == "__main__":
    try:
        exit_status = main()
    except Exception:
        exit_status = 0
    sys.exit(exit_status)
