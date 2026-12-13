#!/usr/bin/env python3
"""PreToolUse hook for Bash: deny or ask before destructive shell commands,
and ask before a push to the default branch or a merge on GitHub.

Reads one JSON object on stdin and uses `tool_name`, `tool_input.command` and
`cwd`. The project root is `CLAUDE_PROJECT_DIR`, else the input's `cwd`.
Without `.factory/config.json` at the project root it does nothing.

It prints nothing when `hooks.guard_bash` is false, when the tool is not
`Bash`, or when the command matches any regular expression in `guard.allow`.
Otherwise the whole command string is matched against DENY_RULES, then
ASK_RULES. With no match, the command is split into the simple commands a
shell would run, in order, and each merge on GitHub and each push that reaches
the default branch asks. On a match it prints a PreToolUse
`hookSpecificOutput` object with `permissionDecision` set to `deny` or `ask`
and a short reason. With no match it prints nothing. It always exits 0,
including on any internal error.

The default branch is main, master, or what origin/HEAD points to. A push that
names no branch goes where the current branch goes: that of `cwd`, or the one
an earlier cd, checkout or switch in the same command leads to. Quoted text
and the body of a here-document are not commands, so a mention passes.

This is a seatbelt, not the control that protects production.
"""
from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
import sys
from typing import Any, Dict, Iterator, List, Optional, Pattern, Set, Tuple

SAME_COMMAND = r"[^;&|\n]*"
GIT = r"\bgit\s+(?:-[Cc]\s+\S+\s+|--[\w-]+(?:=\S+)?\s+)*"
FORCE_PUSH_FLAG = r"(?=" + SAME_COMMAND + r"\s(?:--force(?:-with-lease)?(?:=\S*)?|-[a-zA-Z]*f[a-zA-Z]*)(?=\s|$|[;&|]))"
NAMES_MAIN_OR_MASTER = r"(?=" + SAME_COMMAND + r"[\s:+](?:main|master)(?=\s|$|[;&|]))"
RECURSIVE_FLAG = r"(?=" + SAME_COMMAND + r"\s(?:-[a-zA-Z]*[rR][a-zA-Z]*|--recursive)(?=\s|$))"
FORCE_FLAG = r"(?=" + SAME_COMMAND + r"\s(?:-[a-zA-Z]*f[a-zA-Z]*|--force)(?=\s|$))"
PRECIOUS_RM_TARGET = r"""\s["']?(?:/\*?|~/?\*?|\$HOME/?\*?|\$\{HOME\}/?\*?|(?:\./)?\.git/?)["']?(?=\s|$|[;&|])"""

OPERATORS = "();<>|&\n"
HERE_DOCUMENT = re.compile(r"""(?<!<)<<-?[ \t]*["']?(\w+)""")
CURRENT_BRANCH_LOOKUP = re.compile(
    r"\$\(\s*git\s+(?:branch\s+--show-current|rev-parse\s+--abbrev-ref\s+HEAD|symbolic-ref\s+--short\s+HEAD)\s*\)"
)
ASSIGNMENT = re.compile(r"\w+=")
RUNS_ANOTHER_COMMAND = {
    "!", "{", "command", "do", "elif", "else", "env", "exec", "if", "nohup", "sudo", "then", "time", "timeout",
    "until", "while", "xargs",
}
GIT_OPTIONS_WITH_VALUE = {"-C", "-c", "--exec-path", "--git-dir", "--namespace", "--work-tree"}
PUSH_OPTIONS_WITH_VALUE = {"-o", "--push-option", "--receive-pack", "--exec"}
GH_OPTIONS_WITH_VALUE = {"-R", "--repo"}
MERGE_ENDPOINT = re.compile(r"(?:^|/)pulls/[^/\s]+/merge$")
MERGE_MUTATIONS = ("mergePullRequest", "enablePullRequestAutoMerge")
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


def without_here_documents(command: str) -> str:
    kept: List[str] = []
    waiting: List[str] = []
    for line in command.split("\n"):
        if waiting:
            if line.strip() == waiting[0]:
                waiting.pop(0)
            continue
        kept.append(line)
        waiting = HERE_DOCUMENT.findall(line)
    return command if waiting else "\n".join(kept)


def without_comment(line: str) -> str:
    return re.sub(r"(?:^|(?<=\s))#.*", "", line) if line.count("#") and not re.search(r"[\"'].*#", line) else line


def shell_words(command: str) -> List[str]:
    text = without_here_documents(command.replace("\\\n", " "))
    text = "\n".join(without_comment(line) for line in CURRENT_BRANCH_LOOKUP.sub("HEAD", text).split("\n"))
    lexer = shlex.shlex(text, posix=True, punctuation_chars=OPERATORS)
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    lexer.commenters = ""
    try:
        return list(lexer)
    except ValueError:
        return [word.strip("\"'") for word in re.findall(r"[^\s();<>|&]+|[();<>|&\n]+", text)]


def simple_commands(command: str) -> Iterator[List[str]]:
    words: List[str] = []
    skip_target = False
    for word in shell_words(command) + ["\n"]:
        is_operator = bool(word) and not word.strip(OPERATORS)
        if is_operator and ("<" in word or ">" in word):
            if words and words[-1].isdigit():
                words.pop()
            skip_target = True
        elif is_operator:
            if words:
                yield words
            words, skip_target = [], False
        elif skip_target:
            skip_target = False
        else:
            words.append(word)


def program_call(words: List[str]) -> List[str]:
    while words and ASSIGNMENT.match(words[0]):
        words = words[1:]
    if words and words[0] in RUNS_ANOTHER_COMMAND:
        starts = [index for index, word in enumerate(words) if word in ("git", "gh")]
        return words[starts[0]:] if starts else []
    return words


def without_options(words: List[str], with_value: Set[str]) -> List[str]:
    kept: List[str] = []
    skip_value = False
    for word in words:
        if skip_value:
            skip_value = False
        elif word in with_value:
            skip_value = True
        elif not word.startswith("-"):
            kept.append(word)
    return kept


def merges_on_github(words: List[str]) -> bool:
    plain = without_options(words, GH_OPTIONS_WITH_VALUE)
    if plain[1:3] == ["pr", "merge"]:
        return True
    if plain[1:2] != ["api"]:
        return False
    if any(mutation in word for word in words for mutation in MERGE_MUTATIONS):
        return True
    return any(MERGE_ENDPOINT.search(word) for word in words) and any(word.upper().endswith("PUT") for word in words)


class Checkout:
    """Where the next git command would run, and the branch it would find there."""

    def __init__(self, directory: str) -> None:
        self.directory = directory
        self.switched_to: Optional[str] = None

    def enter(self, directory: str) -> "Checkout":
        return Checkout(os.path.join(self.directory, os.path.expanduser(directory)))

    def branch(self) -> Optional[str]:
        return self.switched_to or symbolic_ref(self.directory, "HEAD")

    def default_branches(self) -> Set[str]:
        remote_head = symbolic_ref(self.directory, "refs/remotes/origin/HEAD")
        return USUAL_DEFAULT_BRANCHES | ({remote_head.split("/", 1)[-1]} if remote_head else set())


def reaches_default_branch(arguments: List[str], checkout: Checkout) -> bool:
    options = {word for word in arguments if word.startswith("-")}
    if options & {"--dry-run", "-n"}:
        return False
    if options & {"--all", "--branches", "--mirror"}:
        return True
    refspecs = without_options(arguments, PUSH_OPTIONS_WITH_VALUE)[1:]
    if not refspecs and "--tags" not in options:
        refspecs = ["HEAD"]
    names = {refspec.lstrip("+").split(":")[-1].replace("refs/heads/", "", 1) for refspec in refspecs}
    if names & {"HEAD", "@"}:
        names.add(checkout.branch() or "")
    return any("*" in name for name in names) or bool(names & checkout.default_branches())


def pushes_to_default_branch(command: str, directory: str) -> bool:
    checkout = Checkout(directory)
    for words in map(program_call, simple_commands(command)):
        if words[:1] == ["cd"] and len(words) == 2:
            checkout = checkout.enter(words[1])
        if words[:1] != ["git"]:
            continue
        here, rest = checkout, words[1:]
        while rest and rest[0].startswith("-"):
            if rest[0] == "-C" and len(rest) > 1:
                here = here.enter(rest[1])
            rest = rest[2 if rest[0] in GIT_OPTIONS_WITH_VALUE else 1:]
        if rest[:1] == ["push"] and reaches_default_branch(rest[1:], here):
            return True
        if rest[:1] in (["checkout"], ["switch"]) and "--" not in rest:
            names = without_options(rest[1:], set())
            here.switched_to = names[0] if names else here.switched_to
    return False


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
    if "merge" in command.lower() and any(
        words[:1] == ["gh"] and merges_on_github(words) for words in map(program_call, simple_commands(command))
    ):
        return decision(
            "ask",
            "The factory guard asks a person to confirm this command because it merges a pull request; "
            "leave the pull request open and the owner can merge it.",
        )
    if "push" in command and pushes_to_default_branch(command, directory):
        return decision(
            "ask",
            "The factory guard asks a person to confirm this command because it pushes to the default branch; "
            "push a branch and open a pull request instead.",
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
