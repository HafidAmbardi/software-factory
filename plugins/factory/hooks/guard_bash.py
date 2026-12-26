#!/usr/bin/env python3
"""PreToolUse hook for Bash and for the tools that open or merge a pull request: deny or ask before destructive shell commands,
ask before a push that reaches the default branch or a merge on GitHub, and
deny a pull request that is not ready.

Reads one JSON object on stdin and uses `tool_name`, `tool_input.command` and
`cwd`. The project root is `CLAUDE_PROJECT_DIR`, else the input's `cwd`.
Without `.factory/config.json` at the project root it does nothing.

It prints nothing when `hooks.guard_bash` is false, when the tool is not
`Bash`, or when the command matches any regular expression in `guard.allow`.
Otherwise the first of these that matches decides:

1. DENY_RULES, searched in the whole command string.
2. `gh pr create`, `new` or `ready`, drafts included, a merge, or a connector's
   tool that opens or merges a pull request, when the shell command in
   `pull_requests.gate`, run at the root of the checkout, exits 1. Its output is
   the reason. With any other failure, or after 20 seconds, the answer is `ask`.
3. A push that reaches the default branch, or a merge. The command is split
   into the simple commands a shell would run, so quoted text, a comment and
   the body of a here-document are not commands, and a mention passes.
4. ASK_RULES, searched in the whole command string.

When `owner_approval` is false nobody is asked. Each `ask` then passes, except
three that become `deny`: a push that overwrites or deletes the default branch,
a gate that does not answer, and a push or merge that takes too long to follow.

A match prints a PreToolUse `hookSpecificOutput` object with
`permissionDecision` set to `deny` or `ask` and a reason of one sentence. With
no match it prints nothing. It always exits 0, including on any internal error.

The default branch is main, master, or what origin/HEAD points to. A push that
names no branch goes where the current branch goes: that of `cwd`, or the one
an earlier cd, checkout or switch in the same command leads to. When git cannot
name that branch, such a push passes.

Claude Code runs the command when this hook takes longer than its time limit in
hooks.json. So the older rules take time in proportion to the length of the
command, and the answer is `ask` when following it takes more than 3 seconds.

This is a seatbelt, not the control that protects production.
"""
from __future__ import annotations

import functools
import json
import os
import re
import subprocess
import sys
import time
from typing import Any, Dict, Iterator, List, Optional, Pattern, Set, Tuple

SEGMENT_END = re.compile(r"[;&|\n]|\Z")
WORD_END = r"(?=[\s)]|$)"
GIT = r"\bgit\s+(?:-[Cc]\s+\S+\s+|--[\w-]+(?:=\S+)?\s+){0,30}"
FORCE_PUSH_FLAG = r"\s(?:--force(?:-with-lease)?(?:=\S*)?|-(?=[a-zA-Z]*f)[a-zA-Z]+)" + WORD_END
MAIN_OR_MASTER = r"[\s:+](?:refs/heads/)?(?:main|master)" + WORD_END
RECURSIVE_FLAG = r"\s(?:-(?=[a-zA-Z]*[rR])[a-zA-Z]+|--recursive)" + WORD_END
FORCE_FLAG = r"\s(?:-(?=[a-zA-Z]*f)[a-zA-Z]+|--force)" + WORD_END
DELETE_BRANCH_FLAG = r"\s-(?=[a-zA-Z]*D)[a-zA-Z]+" + WORD_END
PRECIOUS_RM_TARGET = r"""\s["']?(?:/\*?|~/?\*?|\$HOME/?\*?|\$\{HOME\}/?\*?|(?:\./)?\.git/?)["']?""" + WORD_END

Rule = Tuple[str, List[Pattern[str]]]


def rule(label: str, start: str, *same_segment: str, flags: int = 0) -> Rule:
    return label, [re.compile(pattern, flags) for pattern in (start, *same_segment)]


DENY_RULES: List[Rule] = [
    rule("terraform destroy", r"\bterraform\s+destroy\b"),
    rule("terraform apply -destroy", r"\bterraform\s+apply\b", r"\s-destroy\b"),
    rule("tofu destroy", r"\btofu\s+destroy\b"),
    rule("pulumi destroy", r"\bpulumi\s+destroy\b"),
    rule("recursive forced rm of /, ~, $HOME or .git", r"\brm\b", RECURSIVE_FLAG, FORCE_FLAG, PRECIOUS_RM_TARGET),
    rule("SQL DROP DATABASE", r"\bdrop\s+database\b", flags=re.IGNORECASE),
    rule("gh repo delete", r"\bgh\s+repo\s+delete\b"),
    rule("force push to main or master", GIT + r"push\b", FORCE_PUSH_FLAG, MAIN_OR_MASTER),
    rule("aws rds delete-db-instance or delete-db-cluster", r"\baws\s+rds\s+delete-db-(?:instance|cluster)\b"),
    rule("gcloud sql instances delete", r"\bgcloud\s+sql\s+instances\s+delete\b"),
    rule("supabase db reset --linked", r"\bsupabase\s+db\s+reset\b", r"\s--linked\b"),
    rule(
        "railway volume, environment or service delete",
        r"\brailway\s+(?:volumes?|environments?|services?)\s+delete\b",
    ),
    rule("fly apps or volumes destroy", r"\b(?:fly|flyctl)\s+(?:apps?|volumes?)\s+(?:destroy|delete)\b"),
    rule("kubectl delete namespace", r"\bkubectl\b", r"\bdelete\s+(?:namespaces?|ns)\b"),
]

ASK_RULES: List[Rule] = [
    rule("SQL DROP TABLE", r"\bdrop\s+table\b", flags=re.IGNORECASE),
    rule("SQL DROP SCHEMA", r"\bdrop\s+schema\b", flags=re.IGNORECASE),
    rule("SQL TRUNCATE", r"\btruncate\s+(?:table\s+)?[A-Za-z_\"`]", flags=re.IGNORECASE),
    rule("git reset --hard", GIT + r"reset\b", r"\s--hard\b"),
    rule("git clean -f", GIT + r"clean\b", FORCE_FLAG),
    rule("force push", GIT + r"push\b", FORCE_PUSH_FLAG),
    rule("git branch -D", GIT + r"branch\b", DELETE_BRANCH_FLAG),
    rule("prisma migrate reset", r"\bprisma\s+migrate\s+reset\b"),
    rule("alembic downgrade base", r"\balembic\b", r"\bdowngrade\s+base\b"),
    rule("rails db:drop or db:reset", r"\b(?:rails|rake)\s+db:(?:drop|reset)\b"),
    rule("dropdb", r"\bdropdb\b"),
]

BARE_TOKEN = re.compile(
    r"""(?P<comment>(?<![^\s;&|()])\#[^\n]*)
      | (?P<here><<(?P<dash>-?)[^\S\n]*(?P<delimiter>'[^'\n]*'|"[^"\n]*"|[^\s\d'"();<>|&][^\s'"();<>|&]*))
      | (?P<redirect>\d*[<>]+)
      | (?P<end>\(?\)|[;&|\n][;&|\s]*)
      | (?P<open>\$?\(|`)
      | (?P<quote>")
      | (?P<blank>(?:[^\S\n]|\\\n)+)
      | (?P<text>(?:[^\s'"\\`$();<>|&]+|\\.|'[^']*'?|\$'(?:[^'\\]+|\\.)*'?|\$(?!\())+)""",
    re.VERBOSE | re.DOTALL,
)
QUOTED_TOKEN = re.compile(r"""(?P<quote>")|(?P<open>\$\(|`)|(?P<text>(?:[^"\\`$]+|\\.|\$(?!\())+)""", re.DOTALL)
QUOTING = re.compile(r"""\\\n|[\\'"]""")
LINE = re.compile(r"\n(?P<tabs>\t*)(?P<text>.*)")
SUBSHELL, SUBSHELL_END = ["("], [")"]
UNKNOWN = "$()"
KNOWN_ANSWERS = {
    "git branch --show-current": "HEAD",
    "git rev-parse --abbrev-ref HEAD": "HEAD",
    "git symbolic-ref --short HEAD": "HEAD",
    "git rev-parse --show-toplevel": ".",
}
KEYWORDS = {"!", "{", "do", "elif", "else", "if", "then", "until", "while"}
WRAPPERS = {"command", "env", "exec", "nohup", "sudo", "time", "timeout", "xargs"}
ASSIGNMENT = re.compile(r"\w+=")
GIT_OPTIONS_WITH_VALUE = {"-C", "-c", "--git-dir", "--work-tree"}
OPTIONS_WITH_VALUE = {"-o", "--push-option", "-R", "--repo"}
RESETS_BRANCH = {"-B", "-C"}
MAKES_BRANCH = {"-b", "-c", "--create"} | RESETS_BRANCH
MERGE_ENDPOINT = re.compile(r"pulls/[^/\s]+/merge$")
MERGE_MUTATION = re.compile(r"mergePullRequest|enablePullRequestAutoMerge")
PUT = re.compile(r"(?:-X|--method=)?PUT")
SECONDS_TO_FOLLOW = 3
SECONDS_FOR_THE_GATE = 20
GATE_CLOSED = 1
MOVES_HEAD = {"commit", "merge", "switch", "checkout", "rebase", "pull", "reset", "cherry-pick", "revert", "am"}
PULL_REQUEST_WORDS = re.compile(r"\bpr\b[\s\S]*\b(?:create|new|ready|merge)\b|\bapi\b[\s\S]*(?:pulls|PullRequest)")
PULLS_ENDPOINT = re.compile(r"(?:^|/)repos/[^/]+/[^/]+/pulls/?$")
READY_MUTATION = re.compile(r"\b(?:createPullRequest|markPullRequestReadyForReview)\b")
METHOD = re.compile(r"(?:-X|--method=)?(GET|HEAD|POST)", re.IGNORECASE)
SENDS_FIELDS = {"-f", "-F", "--field", "--raw-field", "--input"}
PULL_REQUEST_TOOL = re.compile(
    r"mcp__.*__(?:create_pull_request|pull_request_create|merge_pull_request|pull_request_merge)"
)


def matches_allow_list(command: str, allow_patterns: Any) -> bool:
    if not isinstance(allow_patterns, list):
        return False
    for pattern in allow_patterns:
        if not isinstance(pattern, str):
            continue
        try:
            if re.search(pattern, command):
                return True
        except (re.error, OverflowError, RecursionError):
            continue
    return False


def first_matching_label(command: str, rules: List[Rule]) -> Optional[str]:
    for label, (start, *same_segment) in rules:
        found = start.search(command)
        while found:
            end = SEGMENT_END.search(command, found.end()).start()
            if all(pattern.search(command, found.end(), end) for pattern in same_segment):
                return label
            found = start.search(command, end)
    return None


class CannotTell(Exception):
    pass


def end_of_here_document(text: str, position: int, dash: str, delimiter: str) -> int:
    for line in LINE.finditer(text, position):
        if line["text"] == delimiter and (dash or not line["tabs"]):
            return line.end()
    raise CannotTell


def simple_commands(command: str) -> Iterator[List[str]]:
    text, position = command + "\n", 0
    words: List[str] = []
    word: List[str] = []
    quoted = is_target = False
    outer: List[Tuple[str, List[str], List[str], bool, bool]] = []
    here_documents: List[Tuple[str, str]] = []
    while position < len(text):
        token = (QUOTED_TOKEN if quoted else BARE_TOKEN).match(text, position)
        kind, piece, position = token.lastgroup, token.group(), token.end()
        if kind == "text":
            word.append(piece if quoted else QUOTING.sub("", piece))
            continue
        if kind == "quote":
            quoted = not quoted
            continue
        closes = bool(outer) and piece == outer[-1][0]
        if kind == "open" and not closes:
            outer.append(("`" if piece == "`" else ")", words, word, is_target, quoted))
            words, word, is_target, quoted = [], [], False, False
            yield SUBSHELL
            continue
        if word:
            if not is_target:
                words.append("".join(word))
            word, is_target = [], False
        if kind == "redirect":
            is_target = True
        elif kind == "here":
            here_documents.append((token["dash"], QUOTING.sub("", token["delimiter"])))
        elif closes:
            yield words
            yield SUBSHELL_END
            answer = KNOWN_ANSWERS.get(" ".join(words), UNKNOWN)
            _, words, word, is_target, quoted = outer.pop()
            word.append(answer)
        elif kind == "end":
            yield words
            words, is_target = [], False
            if here_documents and "\n" in piece:
                position = text.index("\n", token.start())
                for dash, delimiter in here_documents:
                    position = end_of_here_document(text, position, dash, delimiter)
                here_documents = []


def program_call(words: List[str]) -> Tuple[str, List[str]]:
    start = 0
    while start < len(words) and (words[start] in KEYWORDS or ASSIGNMENT.match(words[start])):
        start += 1
    if start == len(words):
        return "", []
    if words[start] == "xargs":
        words = words + [UNKNOWN]
    if words[start] in WRAPPERS:
        calls = (index for index in range(start, len(words)) if words[index].rpartition("/")[2] in ("git", "gh"))
        start = next(calls, start)
    return words[start].rpartition("/")[2], words[start + 1 :]


def options_and_names(arguments: List[str]) -> Tuple[Set[str], List[str]]:
    options: Set[str] = set()
    names: List[str] = []
    is_value = False
    for word in arguments:
        if is_value:
            is_value = False
            continue
        is_value = word in OPTIONS_WITH_VALUE
        if word.startswith("--"):
            options.add(word.split("=", 1)[0])
        elif word.startswith("-"):
            options.update("-" + letter for letter in word[1:])
        else:
            names.append(word)
    return options, names


def merges_on_github(arguments: List[str], names_merge_mutation: bool) -> bool:
    options, names = options_and_names(arguments)
    if names[:2] == ["pr", "merge"]:
        return "-h" not in arguments and not options & {"--help", "--disable-auto"}
    if names[:1] != ["api"]:
        return False
    if "graphql" in names:
        return names_merge_mutation
    return any(map(MERGE_ENDPOINT.search, names)) and any(map(PUT.fullmatch, arguments))


def opens_pull_request(arguments: List[str], names_ready_mutation: bool) -> bool:
    options, names = options_and_names(arguments)
    if names[:1] == ["pr"] and names[1:2] in (["create"], ["new"], ["ready"]):
        return "-h" not in arguments and not options & {"--help", "--undo", "--dry-run"}
    if names[:1] != ["api"]:
        return False
    if "graphql" in names:
        return names_ready_mutation
    methods = {match.group(1).upper() for match in map(METHOD.fullmatch, arguments) if match}
    sends = "POST" in methods or (not methods and bool(options & SENDS_FIELDS))
    return sends and any(map(PULLS_ENDPOINT.search, names))


def joined(directory: str, target: str) -> str:
    return os.path.normpath(os.path.join(directory, os.path.expanduser(target)))


def full_ref(name: str) -> str:
    return name if name.startswith("refs/") else "refs/heads/" + name.removeprefix("heads/")


def covers(ref: str, branch: str) -> bool:
    return ref == branch or "*" in ref and branch.startswith(ref.split("*")[0])


@functools.lru_cache(maxsize=None)
def checkout_root(directory: str) -> str:
    if not os.path.isdir(directory):
        return directory
    path = directory
    while not os.path.exists(os.path.join(path, ".git")) and path != os.path.dirname(path):
        path = os.path.dirname(path)
    return path


class Checkouts:
    def __init__(self) -> None:
        self.switched: Dict[str, str] = {}
        self.answers: Dict[Tuple[str, ...], str] = {}
        self.deadline = time.monotonic() + SECONDS_TO_FOLLOW

    def seconds_left(self) -> float:
        seconds = self.deadline - time.monotonic()
        if seconds <= 0:
            raise CannotTell
        return seconds

    def ask_git(self, root: str, *question: str) -> str:
        asked = (root, *question)
        if asked not in self.answers:
            limit = self.seconds_left()
            call = ["git", "-C", root, *question]
            try:
                self.answers[asked] = subprocess.run(call, capture_output=True, text=True, timeout=limit).stdout.strip()
            except subprocess.TimeoutExpired:
                raise CannotTell
            except (OSError, ValueError):
                self.answers[asked] = ""
        return self.answers[asked]

    def is_default(self, name: str, directory: str) -> bool:
        root, ref = checkout_root(directory), full_ref(name)
        if ref in ("refs/heads/HEAD", "refs/heads/@"):
            ref = self.switched.get(root) or self.ask_git(root, "symbolic-ref", "-q", "HEAD")
        if covers(ref, "refs/heads/main") or covers(ref, "refs/heads/master"):
            return True
        remote_head = self.ask_git(root, "symbolic-ref", "-q", "refs/remotes/origin/HEAD")
        return bool(remote_head) and covers(ref, remote_head.replace("refs/remotes/origin/", "refs/heads/", 1))

    def change_branch(self, directory: str, arguments: List[str]) -> None:
        root = checkout_root(directory)
        options, names = options_and_names(arguments)
        if "-" in arguments:
            if self.switched.pop(root, None) is None:
                self.switched[root] = self.ask_git(root, "rev-parse", "-q", "--verify", "--symbolic-full-name", "@{-1}")
        elif names and options & MAKES_BRANCH:
            if options & RESETS_BRANCH or not self.has_branch(root, names[0]):
                self.switched[root] = full_ref(names[0])
        elif len(names) == 1 and "--" not in options:
            if not os.path.exists(os.path.join(directory, names[0])) or self.has_branch(root, names[0]):
                self.switched[root] = full_ref(names[0])

    def has_branch(self, root: str, name: str) -> bool:
        return bool(self.ask_git(root, "rev-parse", "-q", "--verify", "refs/heads/" + name))


def effect_on_default_branch(arguments: List[str], directory: str, checkouts: Checkouts) -> str:
    options, names = options_and_names(arguments)
    if options & {"-n", "--dry-run", "-h", "--help"}:
        return ""
    refspecs = names[1:]
    if options & {"--all", "--branches", "--mirror"}:
        refspecs = ["*"]
    elif not refspecs and "--tags" not in options:
        refspecs = ["HEAD"]
    effect = ""
    for refspec in refspecs:
        source, colon, name = refspec.lstrip("+").rpartition(":")
        if checkouts.is_default(name, directory):
            if options & {"-d", "--delete"} or colon and not source:
                return "deletes"
            if refspec.startswith("+") or options & {"-f", "--force", "--force-with-lease", "--mirror"}:
                return "overwrites"
            effect = "pushes to"
    return effect


def git_call(arguments: List[str], directory: str) -> Tuple[str, List[str], str]:
    rest = iter(arguments)
    for word in rest:
        if word in GIT_OPTIONS_WITH_VALUE:
            value = next(rest, "")
            directory = joined(directory, value) if word == "-C" else directory
        elif not word.startswith("-"):
            return word, list(rest), directory
    return "", [], directory


def program_calls(command: str, directory: str, checkouts: Checkouts) -> Iterator[Tuple[str, List[str], str]]:
    previous = directory
    enclosing: List[str] = []
    for words in simple_commands(command):
        checkouts.seconds_left()
        if words is SUBSHELL:
            enclosing.append(directory)
            continue
        if words is SUBSHELL_END:
            directory = enclosing.pop()
            continue
        program, arguments = program_call(words)
        if program in ("cd", "pushd", "popd"):
            targets = [word for word in arguments if word == "-" or not word.startswith("-")]
            target = targets[0] if targets else "-"
            directory, previous = previous if target == "-" else joined(directory, target), directory
        else:
            yield program, arguments, directory


def pull_requests_to_gate(command: str, directory: str) -> Tuple[Set[str], bool]:
    checkouts: Set[str] = set()
    moves_first = False
    moves = False
    names_ready_mutation = READY_MUTATION.search(command) is not None
    names_merge_mutation = MERGE_MUTATION.search(command) is not None
    for program, arguments, where in program_calls(command, directory, Checkouts()):
        if program == "git":
            moves = moves or git_call(arguments, where)[0] in MOVES_HEAD
        elif program == "gh" and (
            opens_pull_request(arguments, names_ready_mutation) or merges_on_github(arguments, names_merge_mutation)
        ):
            checkouts.add(checkout_root(where))
            moves_first = moves_first or moves
    return checkouts, moves_first


def not_ready(missing: str) -> Dict[str, Any]:
    return decision(
        "deny",
        "The factory guard stopped this pull request because it is not ready; "
        "settle what is missing, then run the command on its own.\n" + missing,
    )


def gate_decision(
    command: str, directory: str, gate: Any, may_ask: bool = True
) -> Optional[Dict[str, Any]]:
    if not isinstance(gate, str) or not gate.strip() or not PULL_REQUEST_WORDS.search(command):
        return None
    cannot_tell = decision(
        "ask" if may_ask else "deny",
        "The factory guard cannot tell whether this pull request is ready, because its gate did not answer.",
    )
    give_up_at = time.monotonic() + SECONDS_FOR_THE_GATE
    try:
        checkouts, moves_first = pull_requests_to_gate(command, directory)
        if moves_first:
            return not_ready("The command first changes the commit that is checked out, and the gate judges the one there now.")
        for checkout in sorted(checkouts):
            result = subprocess.run(
                gate, shell=True, cwd=checkout, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL, timeout=max(give_up_at - time.monotonic(), 0.1),
            )
            if result.returncode == GATE_CLOSED:
                return not_ready(result.stdout.decode("utf-8", "replace").strip())
            if result.returncode:
                return cannot_tell
    except (CannotTell, OSError, subprocess.TimeoutExpired):
        return cannot_tell
    return None


def pushes_and_merges(command: str, directory: str) -> Iterator[str]:
    checkouts = Checkouts()
    names_merge_mutation = MERGE_MUTATION.search(command) is not None
    for program, arguments, directory in program_calls(command, directory, checkouts):
        if program == "gh":
            if merges_on_github(arguments, names_merge_mutation):
                yield "merges a pull request; leave the pull request open so that the owner can merge it"
            if options_and_names(arguments)[1][:2] == ["pr", "checkout"]:
                checkouts.switched[checkout_root(directory)] = "a pull request"
        elif program == "git":
            subcommand, arguments, checkout = git_call(arguments, directory)
            if subcommand in ("checkout", "switch"):
                checkouts.change_branch(checkout, arguments)
            effect = effect_on_default_branch(arguments, checkout, checkouts) if subcommand == "push" else ""
            if effect:
                yield effect + " the default branch; change that branch through a pull request instead"


def decision(kind: str, reason: str) -> Dict[str, Any]:
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": kind,
            "permissionDecisionReason": reason,
        }
    }


def guard_decision(
    command: str, directory: str, gate: Any = None, may_ask: bool = True
) -> Optional[Dict[str, Any]]:
    joined_lines = command.replace("\\\n", " ")
    denied = first_matching_label(joined_lines, DENY_RULES)
    if denied is not None:
        return decision(
            "deny",
            "The factory guard blocked this command because it matches '{0}'; "
            "if it is intended, a person can run it themselves.".format(denied),
        )
    gated = gate_decision(command, directory, gate, may_ask)
    if gated is not None:
        return gated
    reason = ""
    if re.search("push|merge", command, re.IGNORECASE):
        try:
            found = pushes_and_merges(command, directory)
            reason = next((one for one in found if may_ask or one.startswith(("overwrites", "deletes"))), "")
        except CannotTell:
            reason = "may push to the default branch and the guard could not tell; name the branch in a push of its own"
    if not may_ask:
        return decision("deny", "The factory guard blocked this command because it {0}.".format(reason)) if reason else None
    asked = first_matching_label(joined_lines, ASK_RULES)
    if not reason and asked is not None:
        reason = "matches '{0}', which can destroy work or data that may not be recoverable".format(asked)
    if reason:
        return decision("ask", "The factory guard asks a person to confirm this command because it {0}.".format(reason))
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
    tool_name = str(payload.get("tool_name"))
    tool_input = payload.get("tool_input")
    command = tool_input.get("command") if isinstance(tool_input, dict) else None
    if PULL_REQUEST_TOOL.fullmatch(tool_name):
        command = "gh pr merge" if "merge" in tool_name.rsplit("__", 1)[1] else "gh pr create"
    elif tool_name != "Bash":
        return 0
    if not isinstance(command, str) or not command.strip():
        return 0
    if matches_allow_list(command, hook_context.setting(config, "guard", "allow", [])):
        return 0
    cwd = payload.get("cwd")
    gate = hook_context.setting(config, "pull_requests", "gate", "")
    judge = guard_decision if tool_name == "Bash" else gate_decision
    directory = cwd if isinstance(cwd, str) and os.path.isdir(cwd) else root
    result = judge(command, directory, gate, config.get("owner_approval") is not False)
    if result is not None:
        sys.stdout.write(json.dumps(result) + "\n")
    return 0


if __name__ == "__main__":
    try:
        exit_status = main()
    except Exception:
        exit_status = 0
    sys.exit(exit_status)
