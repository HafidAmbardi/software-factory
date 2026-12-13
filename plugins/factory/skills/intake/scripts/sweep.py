#!/usr/bin/env python3
"""Plan and carry out one sweep of a repository's issue tracker.

Usage: sweep.py plan --repo-dir PATH [--format json|report] [--now ISO8601]
       sweep.py plan --repo-dir PATH --action NAME [--now ISO8601]
       sweep.py label --repo-dir PATH --item N --set LABEL [--now ISO8601]
       sweep.py label --repo-dir PATH --all [--now ISO8601]
       sweep.py judge --repo-dir PATH --item N --verdict ready|needs-info|handback
                      [--body-file PATH] [--now ISO8601]
Every command also takes --host github|gitlab.

The script decides from fields alone what to do with each open issue and pull
request, so that a model reads its output and never the tracker. Text written
by an account without write access never reaches the output: an item by an
untrusted or bot author carries no title and no body, only text_chars, and a
comment is named by its id.

Exit status: 0 done; 1 refused by a guard, with one line on stderr and nothing
written; 2 usage or environment error (not a git repository, no origin remote,
unsupported host, host program missing, or a failed API call that the rules
below do not excuse). --now exists for tests; the default is the current time.

Host: the origin remote, as https://host/owner/name(.git),
git@host:owner/name(.git) or ssh://git@host/owner/name(.git). github.com is
read with `gh api`. A host whose name contains "gitlab" is read with
`glab api`. --host github or --host gitlab says it for any other name.

Settings: sweep.writes (none, labels or judged; default none), sweep.max_items
(10), sweep.stale_days (14), sweep.trusted_logins ([]) and risk_paths (the
globs in docs/reference.md, section 2). They come from .factory/config.json on
the default branch, read through the host, and never from the checkout: there
a branch under review could allow itself anything. In a glob, ** spans any
number of path segments and * stays inside one. A file that is missing or
cannot be read, and a value that is not valid, take the default and add a line
to the plan's notes.

Trust: an account is `bot` (type Bot, or a login ending in [bot]), `trusted`
(listed in sweep.trusted_logins, or holding admin or write permission) or
`untrusted`. Permission is looked up once per login, and only for the viewer,
for authors GitHub calls OWNER, MEMBER or COLLABORATOR, and for the account
that applied ready-for-agent. A failed lookup means untrusted. can_write is
true when the viewer is trusted.

Switch: the Actions variable AGENTS_ENABLED. Missing means on; false, 0, off
or no means off; any other failure means off, with a note.

plan never writes. It prints one object: host, repo, viewer, can_write,
enabled, writes, generated_at, limits, counts, notes and items. Items are
sorted by number, one on each line. An item has number, kind, author,
author_class, age_days, labels, row, action, allowed, reason and flags; where
they apply deferred, build_from, checks, failing_checks,
review_comments_waiting and looks; and either title (trusted author) or
text_chars. It has a body only when its author is trusted and its action is
judge-readiness or queue, because no other step reads one. A key whose value
is empty, null or false is left out of an item, except allowed. A 0 stays.

Rows, first match: issue-conflict, issue-ready, issue-parked,
issue-needs-info, issue-new-trusted, issue-new-untrusted, pr-foreign, pr-bot,
pr-risk-unlabelled, pr-agent, pr-owner. Actions: none, report, queue,
set-label:<label>, judge-readiness. A set-label action is allowed from
sweep.writes labels on, judge-readiness only with judged and within
sweep.max_items; no write is allowed when the switch is off or the viewer
cannot write. --action NAME prints the same object with only the items that
have this action and are allowed; counts still covers the whole plan.

--format report prints Markdown: the counts; the setting in force, or every
reason why no write is allowed; the items under Needs you, Will do, Ready for
the queue and Deferred; and the notes. An item with a title has a line of its
own. Items without one that are alike in kind, author class and text share a
line, which gives their count and the first 20 numbers. So that stale ones are
alike, the reason of an item without a title gives the limit it passed and not
its own number of days.

An agent pull request (row pr-agent) that is not a draft, whose checks passed
and that has no conflict, no review comment since the last push and no standing
change request from a reviewer with write access is reported as waiting for
the owner's merge. When its base is the branch of another open pull request,
the reason names the number that merges first. The script never merges or
approves.

label and judge rebuild the entry of one open item from live data and refuse
unless it carries exactly that action and allows it. An item labelled wontfix
is never changed. label adds the label after removing the other state labels,
and prints item, added and removed.

label --all does this for every set-label action of a fresh plan that is
allowed, at most 50 in one run, because GitHub limits writes per minute. It
prints added (a count for each label), refused (a list of item and reason) and
left (how many wait for another run). A failed call is listed like a refusal,
and the exit status stays 0. The run ends early when no write is allowed any
more, or at HTTP 403 or 429, GitHub's answers to too many requests.

judge first creates or edits the sweep's one comment on the item (the body,
then the marker <!-- factory-sweep v1 {"looks":N,"last_comment":ID_OR_NULL} -->),
then sets ready-for-agent, needs-info or ready-for-human. It prints item,
verdict, label and comment_id. The body is 1 to 2,000 characters and holds no
mention and no "<!--"; needs-info and handback need one and ready takes none. A
comment that holds the marker is never read as input.

On GitLab the label history, the replies, the review comments, the reviews
and the switch are not read, so a merge request is never said to wait only for
its merge; no write is allowed, and label and judge refuse. None of this has
ever run against a live GitLab server. It was written from GitLab's
documentation and tested with made-up answers.

Pure functions for tests:
  parse_remote(url) -> (host, path), or None
  matches_glob(pattern, path) -> bool
  parse_documents(text) -> the JSON documents written back to back in text
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple
from urllib.parse import quote, urlsplit

API_TIMEOUT_SECONDS = 30
PAGED_TIMEOUT_SECONDS = 180
GIT_TIMEOUT_SECONDS = 10
SCAN_LIMIT = 300
LABEL_LIMIT = 50
BODY_LIMIT = 2000
MAX_LOOKS = 2
NAMED_CHECKS = 5
NAMED_ITEMS = 20
GITLAB_AUTHOR_LIMIT = 50
GITLAB_WRITE_LEVEL = 30
STATE_LABELS = ("needs-triage", "needs-info", "ready-for-agent", "ready-for-human", "wontfix")
SETTABLE_LABELS = ("needs-triage", "needs-info", "ready-for-agent", "ready-for-human", "risk:high")
KNOWN_LABELS = STATE_LABELS + ("agent", "risk:high")
VERDICT_LABELS = {"ready": "ready-for-agent", "needs-info": "needs-info", "handback": "ready-for-human"}
WRITE_STAGES = ("none", "labels", "judged")
CONFIG_FILE = ".factory/config.json"
DEFAULT_RISK_PATHS = (
    ".github/**", ".claude/**", ".factory/**", "AGENTS.md", "CLAUDE.md", "CODING_STANDARDS.md",
    "**/migrations/**", "**/auth/**", "**/billing/**", "infra/**",
)
READ_ACTIONS = ("none", "report", "queue")
JUDGE = "judge-readiness"
BODY_ACTIONS = (JUDGE, "queue")
SET_LABEL = "set-label:"
ACTIONS = READ_ACTIONS + (JUDGE,) + tuple(SET_LABEL + label for label in SETTABLE_LABELS)
LOOKUP_ASSOCIATIONS = ("OWNER", "MEMBER", "COLLABORATOR")
WRITE_PERMISSIONS = ("admin", "write")
SWITCH_OFF_VALUES = ("false", "0", "off", "no")
RATE_LIMIT_STATUSES = (403, 429)
FAILING_CONCLUSIONS = ("failure", "timed_out", "startup_failure")
REVIEW_VERDICTS = ("APPROVED", "CHANGES_REQUESTED", "DISMISSED")
GITLAB_PIPELINE_STATES = {"failed": "failing", "success": "passing"}
GITLAB_REFUSAL = "writes are not supported on GitLab yet"
MARKER_TEXT = "<!-- factory-sweep"
MARKER = re.compile(r"<!-- factory-sweep v1 (\{.*?\}) -->")
BRIEF_HEADING = "## Agent Brief"
MENTION = re.compile(r"@[A-Za-z0-9_]")
HTTP_STATUS = re.compile(r"\(HTTP (\d{3})\)")
SCP_REMOTE = re.compile(r"^(?:[^@/:\s]+@)?([^@/:\s]+):(\S+)$")
HOST_NAME = re.compile(r"[a-z0-9]([a-z0-9.-]*[a-z0-9])?(:\d+)?")
PATH_SEGMENT = re.compile(r"(?!\.+\Z)[A-Za-z0-9_.-]+")
COMMIT_SHA = re.compile(r"[0-9a-f]{40}([0-9a-f]{24})?")
EPOCH = dt.datetime(1970, 1, 1, tzinfo=dt.timezone.utc)
REPORT_SECTIONS = ("Needs you", "Will do", "Ready for the queue", "Deferred")


class SweepError(Exception):
    pass


class Refused(Exception):
    pass


class GateClosed(Refused):
    pass


class ApiFailure(SweepError):
    def __init__(self, call: str, status: Optional[int] = None) -> None:
        super().__init__("%s failed%s" % (call, " (HTTP %d)" % status if status else ""))
        self.status = status


@dataclass
class Settings:
    writes: str = "none"
    max_items: int = 10
    stale_days: int = 14
    trusted_logins: Tuple[str, ...] = ()
    risk_paths: Tuple[str, ...] = DEFAULT_RISK_PATHS
    notes: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class Account:
    login: str
    bot: Optional[bool]
    lookup: bool
    user_id: Optional[int] = None


@dataclass
class Entry:
    number: int
    kind: str
    author: Account
    title: str
    body: str
    labels: List[str]
    created: Optional[dt.datetime]
    updated: Optional[dt.datetime]
    is_open: bool = True
    fork: bool = False
    draft: bool = False


@dataclass
class Comment:
    id: int
    author: Account
    body: str
    created: Optional[dt.datetime]

    @property
    def marked(self) -> bool:
        return MARKER_TEXT in self.body


@dataclass
class Pull:
    fork: bool
    head_sha: str = ""
    draft: bool = False
    conflict: bool = False
    base_branch: str = ""
    default_branch: str = ""


@dataclass
class Decision:
    row: str
    action: str
    reason: str = ""
    flags: List[str] = field(default_factory=list)
    extras: Dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Gate:
    writes: str
    can_write: bool
    enabled: bool
    supported: bool

    def closed(self) -> List[str]:
        if not self.supported:
            return [GITLAB_REFUSAL]
        reasons = (
            (not self.enabled, "the AGENTS_ENABLED switch is off"),
            (not self.can_write, "the viewer has no write access"),
            (self.writes == "none", "sweep.writes is none"),
        )
        return [reason for holds, reason in reasons if holds]

    def blocker(self, action: str, deferred: bool = False) -> Optional[str]:
        if action in READ_ACTIONS:
            return None
        if deferred:
            return "it is beyond sweep.max_items for one sweep"
        closed = self.closed()
        if closed:
            return closed[0]
        if action == JUDGE and self.writes != "judged":
            return "sweep.writes is %s" % self.writes
        return None


def as_utc(moment: dt.datetime) -> dt.datetime:
    if moment.tzinfo is None:
        return moment.replace(tzinfo=dt.timezone.utc)
    return moment.astimezone(dt.timezone.utc)


def parse_time(value: Any) -> Optional[dt.datetime]:
    if not isinstance(value, str) or not value:
        return None
    text = value.strip()
    if text.endswith(("Z", "z")):
        text = text[:-1] + "+00:00"
    match = re.match(r"^(.*T\d{2}:\d{2}:\d{2})(\.\d+)?(.*)$", text)
    if match and match.group(2):
        text = match.group(1) + match.group(2)[:7].ljust(7, "0") + match.group(3)
    try:
        return as_utc(dt.datetime.fromisoformat(text))
    except ValueError:
        return None


def iso_utc(moment: Optional[dt.datetime]) -> Optional[str]:
    if moment is None:
        return None
    return as_utc(moment).replace(microsecond=0).strftime("%Y-%m-%dT%H:%M:%SZ")


def whole_days(earlier: Optional[dt.datetime], now: dt.datetime) -> Optional[int]:
    if earlier is None:
        return None
    return max(0, (now - earlier).days)


def counted(count: int, noun: str) -> str:
    return "%d %s%s" % (count, noun, "" if count == 1 else "s")


def days_text(days: Optional[int]) -> str:
    return "an unknown time" if days is None else counted(days, "day")


def text_of(value: Any) -> str:
    return value if isinstance(value, str) else ""


def one_line(text: str) -> str:
    return " ".join(text.split())


def is_blank(value: Any) -> bool:
    return value is None or value is False or value in ("", [], {})


def is_count(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def is_strings(value: Any) -> bool:
    return isinstance(value, list) and all(isinstance(entry, str) for entry in value)


def dig(value: Any, *keys: str) -> Any:
    for key in keys:
        if not isinstance(value, dict):
            return None
        value = value.get(key)
    return value


def unexpected(call: str) -> SweepError:
    return SweepError("%s gave an answer the sweep cannot read" % call)


def parse_remote(url: str) -> Optional[Tuple[str, str]]:
    text = url.strip()
    if "://" in text:
        try:
            parts = urlsplit(text)
            host, port = parts.hostname, parts.port
        except ValueError:
            return None
        if parts.scheme not in ("https", "ssh") or not host:
            return None
        if parts.scheme == "https" and port:
            host = "%s:%d" % (host, port)
        path = parts.path
    else:
        match = SCP_REMOTE.match(text)
        if not match:
            return None
        host, path = match.group(1).lower(), match.group(2)
    path = path.strip("/")
    if path.endswith(".git"):
        path = path[: -len(".git")]
    segments = path.split("/")
    if len(segments) < 2 or not HOST_NAME.fullmatch(host) or not all(map(PATH_SEGMENT.fullmatch, segments)):
        return None
    return host, "/".join(segments)


def matches_glob(pattern: str, path: str) -> bool:
    expression = ""
    for segment in filter(None, pattern.split("/")):
        if segment == "**":
            expression += "(?:[^/]+/)*"
        else:
            expression += "[^/]*".join(re.escape(piece) for piece in segment.split("*")) + "/"
    return re.fullmatch(expression, path.strip("/") + "/") is not None


def parse_documents(text: str) -> List[Any]:
    decoder = json.JSONDecoder()
    documents: List[Any] = []
    position = len(text) - len(text.lstrip())
    while position < len(text):
        document, position = decoder.raw_decode(text, position)
        documents.append(document)
        while position < len(text) and text[position].isspace():
            position += 1
    return documents


def origin_url(repo: Path) -> str:
    try:
        completed = subprocess.run(
            ["git", "-C", str(repo), "remote", "get-url", "origin"],
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=GIT_TIMEOUT_SECONDS,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise SweepError("git could not be run") from exc
    if completed.returncode != 0:
        raise SweepError("the folder is not a git repository with an origin remote")
    return completed.stdout


def chosen(source: Dict[str, Any], key: str, name: str, valid: Callable[[Any], bool], default: Any, notes: List[str]) -> Any:
    if key not in source:
        return default
    if valid(source[key]):
        return source[key]
    notes.append("%s in %s is not valid; the default was used." % (name, CONFIG_FILE))
    return default


def load_settings(read: Callable[[], Any]) -> Settings:
    settings = Settings()
    problem = "on the default branch could not be read as a JSON object"
    try:
        config = read()
    except ApiFailure as failure:
        config = None
        if failure.status == 404:
            problem = "does not exist on the default branch"
    if not isinstance(config, dict):
        settings.notes.append("%s %s, so the defaults hold." % (CONFIG_FILE, problem))
        return settings
    notes = settings.notes
    sweep = chosen(config, "sweep", "sweep", lambda value: isinstance(value, dict), {}, notes)
    settings.writes = chosen(sweep, "writes", "sweep.writes", lambda value: value in WRITE_STAGES, settings.writes, notes)
    settings.max_items = chosen(sweep, "max_items", "sweep.max_items", is_count, settings.max_items, notes)
    settings.stale_days = chosen(sweep, "stale_days", "sweep.stale_days", is_count, settings.stale_days, notes)
    logins = chosen(sweep, "trusted_logins", "sweep.trusted_logins", is_strings, [], notes)
    settings.trusted_logins = tuple(login.lower() for login in logins)
    settings.risk_paths = tuple(chosen(config, "risk_paths", "risk_paths", is_strings, settings.risk_paths, notes))
    return settings


class Api:
    def __init__(self, program: str, hostname: str) -> None:
        self.program = program
        self.hostname = hostname

    def call(
        self, method: str, path: str, paginate: bool = False, payload: Optional[Dict[str, Any]] = None, accept: str = ""
    ) -> List[Any]:
        command = [self.program, "api", "--hostname", self.hostname]
        if paginate:
            command.append("--paginate")
        if accept:
            command += ["--header", "Accept: %s" % accept]
        if method != "GET":
            command += ["--method", method]
        command.append(path)
        if payload is not None:
            command += ["--input", "-"]
        call = "%s %s" % (method, path)
        try:
            completed = subprocess.run(
                command,
                input=None if payload is None else json.dumps(payload),
                stdin=subprocess.DEVNULL if payload is None else None,
                capture_output=True,
                encoding="utf-8",
                errors="replace",
                timeout=PAGED_TIMEOUT_SECONDS if paginate else API_TIMEOUT_SECONDS,
            )
        except FileNotFoundError as exc:
            raise SweepError("%s is not installed" % self.program) from exc
        except subprocess.TimeoutExpired as exc:
            raise ApiFailure(call) from exc
        except OSError as exc:
            raise SweepError("%s could not be started" % self.program) from exc
        if completed.returncode != 0:
            # gh and glab report a failed request only on stderr, as "<program>: <message> (HTTP <status>)".
            status = HTTP_STATUS.search(completed.stderr)
            raise ApiFailure(call, int(status.group(1)) if status else None)
        try:
            return parse_documents(completed.stdout)
        except ValueError as exc:
            raise ApiFailure(call) from exc

    def get(self, path: str, accept: str = "") -> Any:
        documents = self.call("GET", path, accept=accept)
        return documents[0] if documents else None

    def pages(self, path: str) -> List[Any]:
        # With --paginate, gh and glab write one JSON document per page, back to back.
        return self.call("GET", path, paginate=True)

    def rows(self, path: str) -> List[Dict[str, Any]]:
        rows: List[Dict[str, Any]] = []
        for page in self.pages(path):
            if not isinstance(page, list):
                raise unexpected("GET %s" % path)
            rows.extend(row for row in page if isinstance(row, dict))
        return rows

    def send(self, method: str, path: str, payload: Optional[Dict[str, Any]] = None) -> Any:
        documents = self.call(method, path, payload=payload)
        return documents[0] if documents else None


class Tracker:
    kind = ""
    program = ""
    writes_supported = False

    def __init__(self, host: str, repo: str) -> None:
        self.host = host
        self.repo = repo
        self.settings = Settings()
        self.api = Api(self.program, host)
        self.notes: List[str] = []
        self.viewer = Account("", None, False)
        self.access: Dict[str, bool] = {}

    def is_viewer(self, account: Account) -> bool:
        return bool(account.login) and account.login.lower() == self.viewer.login.lower()

    def classify(self, account: Account) -> str:
        if self.is_viewer(account):
            account = self.viewer
        login = account.login.lower()
        if account.bot:
            return "bot"
        if not login:
            return "untrusted"
        if login in self.settings.trusted_logins:
            return "trusted"
        if not account.lookup:
            return "untrusted"
        if login not in self.access:
            self.access[login] = self.has_write_access(account)
        return "trusted" if self.access[login] else "untrusted"

    def can_write(self) -> bool:
        return self.classify(self.viewer) == "trusted"

    def note(self, text: str) -> None:
        if text not in self.notes:
            self.notes.append(text)

    def sign_in(self) -> None:
        self.viewer = self.account(self.api.get("user"), lookup=True)
        if not self.viewer.login:
            raise unexpected("GET user")
        self.settings = load_settings(self.config_file)

    def account(self, user: Any, association: Any = None, lookup: bool = False) -> Account:
        raise NotImplementedError

    def config_file(self) -> Any:
        raise NotImplementedError

    def has_write_access(self, account: Account) -> bool:
        raise NotImplementedError

    def switch(self) -> Tuple[bool, Optional[str]]:
        raise NotImplementedError

    def entries(self) -> List[Entry]:
        raise NotImplementedError

    def ready_issue(self, entry: Entry, author_class: str) -> Decision:
        raise NotImplementedError

    def needs_info_issue(self, entry: Entry, author_class: str) -> Decision:
        raise NotImplementedError

    def pull(self, entry: Entry) -> Pull:
        raise NotImplementedError

    def changed_paths(self, entry: Entry) -> List[str]:
        raise NotImplementedError

    def checks(self, entry: Entry, pull: Pull) -> Tuple[str, List[str]]:
        raise NotImplementedError

    def review_comments_waiting(self, entry: Entry, pull: Pull) -> Optional[int]:
        raise NotImplementedError

    def change_requests(self, entry: Entry) -> Optional[int]:
        raise NotImplementedError

    def merges_after(self, entry: Entry, pull: Pull) -> Optional[int]:
        raise NotImplementedError


class GitHub(Tracker):
    kind = "github"
    program = "gh"
    writes_supported = True

    def __init__(self, host: str, repo: str) -> None:
        super().__init__(host, repo)
        self.base = "repos/%s" % repo
        self.threads: Dict[int, List[Comment]] = {}

    def config_file(self) -> Any:
        return self.api.get("%s/contents/%s" % (self.base, CONFIG_FILE), accept="application/vnd.github.raw+json")

    def account(self, user: Any, association: Any = None, lookup: bool = False) -> Account:
        login = text_of(dig(user, "login"))
        bot = dig(user, "type") == "Bot" or login.endswith("[bot]")
        return Account(login, bot, lookup or association in LOOKUP_ASSOCIATIONS)

    def has_write_access(self, account: Account) -> bool:
        try:
            answer = self.api.get("%s/collaborators/%s/permission" % (self.base, quote(account.login, safe="")))
        except ApiFailure:
            return False
        return dig(answer, "permission") in WRITE_PERMISSIONS

    def switch(self) -> Tuple[bool, Optional[str]]:
        unreadable = "The AGENTS_ENABLED switch could not be read, so every write is off."
        try:
            value = dig(self.api.get("%s/actions/variables/AGENTS_ENABLED" % self.base), "value")
        except ApiFailure as failure:
            return (True, None) if failure.status == 404 else (False, unreadable)
        if not isinstance(value, str):
            return False, unreadable
        return value.strip().lower() not in SWITCH_OFF_VALUES, None

    def entry_of(self, row: Any) -> Optional[Entry]:
        if not isinstance(row, dict) or not is_count(row.get("number")):
            return None
        labels = row.get("labels") if isinstance(row.get("labels"), list) else []
        names = [label if isinstance(label, str) else dig(label, "name") for label in labels]
        return Entry(
            number=row["number"],
            kind="pull_request" if "pull_request" in row else "issue",
            author=self.account(row.get("user"), row.get("author_association")),
            title=text_of(row.get("title")),
            body=text_of(row.get("body")),
            labels=[name for name in names if isinstance(name, str)],
            created=parse_time(row.get("created_at")),
            updated=parse_time(row.get("updated_at")),
            is_open=row.get("state") == "open",
        )

    def entries(self) -> List[Entry]:
        rows = self.api.rows("%s/issues?state=open&per_page=100&sort=created&direction=asc" % self.base)
        return [entry for entry in map(self.entry_of, rows) if entry is not None]

    def entry(self, number: int) -> Entry:
        self.threads.pop(number, None)
        path = "%s/issues/%d" % (self.base, number)
        entry = self.entry_of(self.api.get(path))
        if entry is None or entry.number != number:
            raise unexpected("GET %s" % path)
        return entry

    def comments_at(self, path: str) -> List[Comment]:
        comments = [
            Comment(
                row["id"],
                self.account(row.get("user"), row.get("author_association")),
                text_of(row.get("body")),
                parse_time(row.get("created_at")),
            )
            for row in self.api.rows(path)
            if is_count(row.get("id"))
        ]
        return sorted(comments, key=lambda comment: (comment.created or EPOCH, comment.id))

    def comments(self, number: int) -> List[Comment]:
        if number not in self.threads:
            self.threads[number] = self.comments_at("%s/issues/%d/comments" % (self.base, number))
        return self.threads[number]

    def own_comment(self, comments: List[Comment]) -> Optional[Comment]:
        own = [comment for comment in comments if comment.marked and self.is_viewer(comment.author)]
        return own[-1] if own else None

    def label_actor(self, number: int, label: str) -> Optional[Account]:
        newest: Optional[Dict[str, Any]] = None
        for event in self.api.rows("%s/issues/%d/events" % (self.base, number)):
            if event.get("event") != "labeled" or text_of(dig(event, "label", "name")).lower() != label:
                continue
            if newest is None or text_of(event.get("created_at")) >= text_of(newest.get("created_at")):
                newest = event
        return None if newest is None else self.account(newest.get("actor"), lookup=True)

    def ready_issue(self, entry: Entry, author_class: str) -> Decision:
        row = "issue-ready"
        actor = self.label_actor(entry.number, "ready-for-agent")
        if actor is None or self.classify(actor) != "trusted":
            return Decision(row, "report", "the label was applied by an account without write access")
        if author_class == "trusted":
            return Decision(row, "queue", "labelled ready by a person with write access", extras={"build_from": "body"})
        for comment in reversed(self.comments(entry.number)):
            if not comment.marked and has_brief(comment.body) and self.classify(comment.author) == "trusted":
                return Decision(
                    row, "queue", "an agent brief from a person with write access",
                    extras={"build_from": {"comment_id": comment.id}},
                )
        return Decision(row, "report", "no agent brief from a person with write access")

    def needs_info_issue(self, entry: Entry, author_class: str) -> Decision:
        row = "issue-needs-info"
        comments = self.comments(entry.number)
        own = self.own_comment(comments)
        looks, seen = read_marker(own.body) if own else (0, None)
        reply = newest_unmarked(comments)
        extras = {"looks": looks}
        if reply is None or not same_login(reply.author, entry.author) or (own is not None and reply.id == seen):
            return Decision(row, "none", "no new reply from the reporter", extras=extras)
        if author_class != "trusted":
            return Decision(row, "report", "the reporter replied", extras=extras)
        if looks >= MAX_LOOKS:
            reason = "the reporter replied and the sweep has looked %s" % counted(looks, "time")
            return Decision(row, SET_LABEL + "ready-for-human", reason, extras=extras)
        return Decision(row, JUDGE, "the reporter replied", extras=extras)

    def pull(self, entry: Entry) -> Pull:
        path = "%s/pulls/%d" % (self.base, entry.number)
        answer = self.api.get(path)
        head, base = dig(answer, "head", "repo", "full_name"), dig(answer, "base", "repo", "full_name")
        if not (isinstance(head, str) and isinstance(base, str) and head.lower() == base.lower()):
            return Pull(fork=True)
        sha = dig(answer, "head", "sha")
        if not isinstance(sha, str) or not COMMIT_SHA.fullmatch(sha):
            raise unexpected("GET %s" % path)
        return Pull(
            fork=False,
            head_sha=sha,
            draft=dig(answer, "draft") is True,
            conflict=dig(answer, "mergeable_state") == "dirty",
            base_branch=text_of(dig(answer, "base", "ref")),
            default_branch=text_of(dig(answer, "base", "repo", "default_branch")),
        )

    def changed_paths(self, entry: Entry) -> List[str]:
        paths: List[str] = []
        for row in self.api.rows("%s/pulls/%d/files" % (self.base, entry.number)):
            paths.extend(text_of(row.get(key)) for key in ("filename", "previous_filename") if row.get(key))
        return paths

    def checks(self, entry: Entry, pull: Pull) -> Tuple[str, List[str]]:
        path = "%s/commits/%s/check-runs" % (self.base, pull.head_sha)
        runs: List[Dict[str, Any]] = []
        for page in self.api.pages(path):
            listed = dig(page, "check_runs")
            if not isinstance(listed, list):
                raise unexpected("GET %s" % path)
            runs.extend(run for run in listed if isinstance(run, dict))
        failing = [
            one_line(text_of(run.get("name"))) or "unnamed check"
            for run in runs
            if run.get("conclusion") in FAILING_CONCLUSIONS
        ]
        if failing:
            return "failing", list(dict.fromkeys(failing))
        if not runs:
            return "none", []
        if any(run.get("status") != "completed" for run in runs):
            return "pending", []
        return "passing", []

    def review_comments_waiting(self, entry: Entry, pull: Pull) -> Optional[int]:
        path = "%s/commits/%s" % (self.base, pull.head_sha)
        pushed = parse_time(dig(self.api.get(path), "commit", "committer", "date"))
        if pushed is None:
            raise unexpected("GET %s" % path)
        waiting = 0
        for comment in self.comments_at("%s/pulls/%d/comments" % (self.base, entry.number)):
            after_push = comment.created is not None and comment.created > pushed
            if after_push and not comment.marked and self.classify(comment.author) == "trusted":
                waiting += 1
        return waiting

    def change_requests(self, entry: Entry) -> Optional[int]:
        reviews = self.api.rows("%s/pulls/%d/reviews" % (self.base, entry.number))
        verdicts: Dict[str, str] = {}
        for review in sorted(reviews, key=lambda review: text_of(review.get("submitted_at"))):
            reviewer = self.account(review.get("user"), review.get("author_association"))
            if review.get("state") in REVIEW_VERDICTS and self.classify(reviewer) == "trusted":
                verdicts[reviewer.login.lower()] = review["state"]
        return sum(1 for verdict in verdicts.values() if verdict == "CHANGES_REQUESTED")

    def merges_after(self, entry: Entry, pull: Pull) -> Optional[int]:
        if not (pull.base_branch and pull.default_branch) or pull.base_branch == pull.default_branch:
            return None
        head = quote("%s:%s" % (self.repo.split("/")[0], pull.base_branch), safe="")
        numbers = [
            row["number"]
            for row in self.api.rows("%s/pulls?state=open&head=%s" % (self.base, head))
            if is_count(row.get("number")) and row["number"] != entry.number and dig(row, "head", "ref") == pull.base_branch
        ]
        return min(numbers) if numbers else None

    def set_label(self, entry: Entry, label: str) -> List[str]:
        path = "%s/issues/%d/labels" % (self.base, entry.number)
        removed: List[str] = []
        if label in STATE_LABELS:
            for name in entry.labels:
                if name.lower() in STATE_LABELS and name.lower() != label:
                    self.api.send("DELETE", "%s/%s" % (path, quote(name, safe="")))
                    removed.append(name)
        if not has_label(entry, label):
            self.api.send("POST", path, {"labels": [label]})
        return removed

    def record_look(self, entry: Entry, body: Optional[str]) -> Optional[int]:
        comments = self.comments(entry.number)
        own = self.own_comment(comments)
        if own is None and body is None:
            return None
        previous = own.body if own else ""
        text = MARKER.sub("", previous).strip() if body is None else body
        newest = newest_unmarked(comments)
        marker = write_marker(read_marker(previous)[0] + 1, newest.id if newest else None)
        payload = {"body": "\n\n".join(part for part in (text, marker) if part)}
        if own is not None:
            self.api.send("PATCH", "%s/issues/comments/%d" % (self.base, own.id), payload)
            return own.id
        created = dig(self.api.send("POST", "%s/issues/%d/comments" % (self.base, entry.number), payload), "id")
        return created if is_count(created) else None


class GitLab(Tracker):
    kind = "gitlab"
    program = "glab"

    def __init__(self, host: str, repo: str) -> None:
        super().__init__(host, repo)
        self.base = "projects/%s" % quote(repo, safe="")
        self.details: Dict[int, Any] = {}
        self.authors_looked_up = 0

    def config_file(self) -> Any:
        return self.api.get("%s/repository/files/%s/raw" % (self.base, quote(CONFIG_FILE, safe="")))

    def account(self, user: Any, association: Any = None, lookup: bool = False) -> Account:
        bot, user_id = dig(user, "bot"), dig(user, "id")
        return Account(
            text_of(dig(user, "username")),
            bot if isinstance(bot, bool) else None,
            True,
            user_id if is_count(user_id) else None,
        )

    def has_write_access(self, account: Account) -> bool:
        if not self.is_viewer(account):
            if self.authors_looked_up == GITLAB_AUTHOR_LIMIT:
                self.note("Only %d authors were looked up; the others count as untrusted." % GITLAB_AUTHOR_LIMIT)
                return False
            self.authors_looked_up += 1
        if account.user_id is None:
            return False
        try:
            member = self.api.get("%s/members/all/%d" % (self.base, account.user_id))
        except ApiFailure:
            return False
        if not is_count(dig(member, "access_level")) or member["access_level"] < GITLAB_WRITE_LEVEL:
            return False
        if account.bot is False or dig(member, "bot") is False:
            return True
        self.note("GitLab did not say whether some authors with write access are bots; they count as untrusted.")
        return False

    def switch(self) -> Tuple[bool, Optional[str]]:
        return True, "The AGENTS_ENABLED switch is not read on GitLab."

    def entry_of(self, row: Dict[str, Any], kind: str) -> Optional[Entry]:
        if not is_count(row.get("iid")):
            return None
        labels = row.get("labels") if isinstance(row.get("labels"), list) else []
        source, target = row.get("source_project_id"), row.get("target_project_id")
        return Entry(
            number=row["iid"],
            kind=kind,
            author=self.account(row.get("author")),
            title=text_of(row.get("title")),
            body=text_of(row.get("description")),
            labels=[name for name in labels if isinstance(name, str) and name.lower() in KNOWN_LABELS],
            created=parse_time(row.get("created_at")),
            updated=parse_time(row.get("updated_at")),
            fork=kind == "pull_request" and not (is_count(source) and source == target),
            draft=row.get("draft") is True,
        )

    def entries(self) -> List[Entry]:
        query = "?state=opened&per_page=100&order_by=created_at&sort=asc"
        found = [self.entry_of(row, "issue") for row in self.api.rows(self.base + "/issues" + query)]
        found += [self.entry_of(row, "pull_request") for row in self.api.rows(self.base + "/merge_requests" + query)]
        return [entry for entry in found if entry is not None]

    def ready_issue(self, entry: Entry, author_class: str) -> Decision:
        return Decision("issue-ready", "report", "label history is not read on GitLab; the owner starts the queue")

    def needs_info_issue(self, entry: Entry, author_class: str) -> Decision:
        return Decision("issue-needs-info", "none", "replies are not read on GitLab")

    def detail(self, number: int) -> Any:
        if number not in self.details:
            self.details[number] = self.api.get("%s/merge_requests/%d" % (self.base, number))
        return self.details[number]

    def pull(self, entry: Entry) -> Pull:
        if entry.fork:
            return Pull(fork=True)
        return Pull(False, draft=entry.draft, conflict=dig(self.detail(entry.number), "has_conflicts") is True)

    def changed_paths(self, entry: Entry) -> List[str]:
        paths: List[str] = []
        for row in self.api.rows("%s/merge_requests/%d/diffs?per_page=100" % (self.base, entry.number)):
            paths.extend(text_of(row.get(key)) for key in ("new_path", "old_path") if row.get(key))
        return paths

    def checks(self, entry: Entry, pull: Pull) -> Tuple[str, List[str]]:
        status = dig(self.detail(entry.number), "head_pipeline", "status")
        if not isinstance(status, str):
            return "none", []
        state = GITLAB_PIPELINE_STATES.get(status, "pending")
        return state, ["pipeline"] if state == "failing" else []

    def review_comments_waiting(self, entry: Entry, pull: Pull) -> Optional[int]:
        return None

    def change_requests(self, entry: Entry) -> Optional[int]:
        return None

    def merges_after(self, entry: Entry, pull: Pull) -> Optional[int]:
        return None


def has_brief(body: str) -> bool:
    return any(line.startswith(BRIEF_HEADING) for line in body.splitlines())


def same_login(one: Account, other: Account) -> bool:
    return bool(one.login) and one.login.lower() == other.login.lower()


def newest_unmarked(comments: List[Comment]) -> Optional[Comment]:
    unmarked = [comment for comment in comments if not comment.marked]
    return unmarked[-1] if unmarked else None


def read_marker(body: str) -> Tuple[int, Optional[int]]:
    looks, seen = 0, None
    for match in MARKER.finditer(body):
        try:
            state = json.loads(match.group(1))
        except ValueError:
            continue
        looks = dig(state, "looks") if is_count(dig(state, "looks")) else 0
        seen = dig(state, "last_comment") if is_count(dig(state, "last_comment")) else None
    return looks, seen


def write_marker(looks: int, seen: Optional[int]) -> str:
    return "%s v1 %s -->" % (MARKER_TEXT, json.dumps({"looks": looks, "last_comment": seen}, separators=(",", ":")))


def lowered_labels(entry: Entry) -> List[str]:
    return [name.lower() for name in entry.labels]


def has_label(entry: Entry, label: str) -> bool:
    return label in lowered_labels(entry)


def is_stale(entry: Entry, now: dt.datetime, settings: Settings) -> bool:
    return entry.updated is not None and now - entry.updated > dt.timedelta(days=settings.stale_days)


def idle_text(entry: Entry, author_class: str, settings: Settings, now: dt.datetime) -> str:
    if author_class == "trusted":
        return days_text(whole_days(entry.updated, now))
    return "more than %s" % counted(settings.stale_days, "day")


def failing_text(names: List[str]) -> str:
    text = "checks failing: %s" % ", ".join(names[:NAMED_CHECKS])
    return text if len(names) <= NAMED_CHECKS else "%s and %d more" % (text, len(names) - NAMED_CHECKS)


def check_facts(state: str, failing: List[str]) -> Dict[str, Any]:
    return {"checks": state, "failing_checks": failing} if state == "failing" else {"checks": state}


def decide_issue(tracker: Tracker, entry: Entry, author_class: str, now: dt.datetime) -> Decision:
    states = sorted({name for name in lowered_labels(entry) if name in STATE_LABELS})
    if len(states) > 1:
        return Decision("issue-conflict", "report", "more than one state label: %s" % ", ".join(states))
    if states == ["ready-for-agent"]:
        return tracker.ready_issue(entry, author_class)
    if states == ["needs-info"]:
        return tracker.needs_info_issue(entry, author_class)
    if states:
        if is_stale(entry, now, tracker.settings):
            idle = idle_text(entry, author_class, tracker.settings, now)
            return Decision("issue-parked", "report", "waiting for the owner for %s" % idle)
        return Decision("issue-parked", "none", "parked under %s" % states[0])
    if author_class == "trusted":
        return Decision("issue-new-trusted", JUDGE, "new issue from a person with write access")
    source = "a bot" if author_class == "bot" else "an account without write access"
    return Decision("issue-new-untrusted", SET_LABEL + "needs-triage", "new issue from %s" % source)


def decide_checked_pull(
    tracker: Tracker, entry: Entry, pull: Pull, author_class: str, flags: List[str], now: dt.datetime
) -> Decision:
    row = "pr-bot" if author_class == "bot" else "pr-owner"
    state, failing = tracker.checks(entry, pull)
    reasons: List[str] = []
    if state == "failing":
        reasons.append(failing_text(failing))
    if is_stale(entry, now, tracker.settings):
        reasons.append("no update for %s" % idle_text(entry, author_class, tracker.settings, now))
    return Decision(row, "report" if reasons else "none", "; ".join(reasons), flags, check_facts(state, failing))


def decide_agent_pull(tracker: Tracker, entry: Entry, pull: Pull, flags: List[str], now: dt.datetime) -> Decision:
    row = "pr-agent"
    if has_label(entry, "ready-for-human"):
        return Decision(row, "none", "handed to the owner", flags)
    if pull.conflict:
        return Decision(row, "report", "merge conflict", flags)
    state, failing = tracker.checks(entry, pull)
    facts = check_facts(state, failing)
    if state == "failing":
        return Decision(row, "report", failing_text(failing), flags, facts)
    waiting = tracker.review_comments_waiting(entry, pull)
    if waiting is not None:
        facts["review_comments_waiting"] = waiting
    if waiting:
        return Decision(row, "report", "%s since the last push" % counted(waiting, "review comment"), flags, facts)
    requests = tracker.change_requests(entry) if state == "passing" and not pull.draft else None
    if requests:
        return Decision(row, "report", "changes requested by %s" % counted(requests, "reviewer"), flags, facts)
    only_the_merge_is_missing = requests == 0
    if state in ("passing", "none") and is_stale(entry, now, tracker.settings):
        reason = "ready and waiting for the owner for %s" % days_text(whole_days(entry.updated, now))
    elif only_the_merge_is_missing:
        reason = "checks passed; it waits for you to merge it"
    else:
        return Decision(row, "none", "", flags, facts)
    first = tracker.merges_after(entry, pull) if only_the_merge_is_missing else None
    if first is not None:
        reason = "%s; #%d merges first" % (reason, first)
    return Decision(row, "report", reason, flags, facts)


def decide_pull(tracker: Tracker, entry: Entry, author_class: str, now: dt.datetime) -> Decision:
    pull = Pull(fork=True) if author_class == "untrusted" else tracker.pull(entry)
    if pull.fork:
        if has_label(entry, "needs-triage"):
            return Decision("pr-foreign", "none", "already labelled needs-triage")
        return Decision("pr-foreign", SET_LABEL + "needs-triage", "from a fork or from an account without write access")
    flags = ["draft"] if pull.draft else []
    if author_class == "bot":
        return decide_checked_pull(tracker, entry, pull, author_class, flags, now)
    risk_paths = tracker.settings.risk_paths
    if risk_paths and any(matches_glob(glob, path) for path in tracker.changed_paths(entry) for glob in risk_paths):
        flags.insert(0, "risk-path")
        if not has_label(entry, "risk:high"):
            return Decision("pr-risk-unlabelled", SET_LABEL + "risk:high", "changes a risk path without the risk:high label", flags)
    if has_label(entry, "agent") and tracker.is_viewer(entry.author):
        return decide_agent_pull(tracker, entry, pull, flags, now)
    return decide_checked_pull(tracker, entry, pull, author_class, flags, now)


def decide(tracker: Tracker, entry: Entry, author_class: str, now: dt.datetime) -> Decision:
    choose = decide_issue if entry.kind == "issue" else decide_pull
    decision = choose(tracker, entry, author_class, now)
    if decision.action not in READ_ACTIONS and has_label(entry, "wontfix"):
        decision.action = "none"
        decision.reason = "labelled wontfix, which the sweep never changes"
    return decision


def build_item(tracker: Tracker, entry: Entry, now: dt.datetime) -> Dict[str, Any]:
    author_class = tracker.classify(entry.author)
    decision = decide(tracker, entry, author_class, now)
    item: Dict[str, Any] = {
        "number": entry.number,
        "kind": entry.kind,
        "author": entry.author.login,
        "author_class": author_class,
        "age_days": whole_days(entry.created, now),
        "labels": entry.labels,
        "row": decision.row,
        "action": decision.action,
        "allowed": False,
        "reason": decision.reason,
        "flags": decision.flags,
        **decision.extras,
    }
    if author_class == "trusted":
        item["title"] = entry.title
        if decision.action in BODY_ACTIONS:
            item["body"] = entry.body
    else:
        item["text_chars"] = len(entry.title) + len(entry.body)
    return {key: value for key, value in item.items() if key == "allowed" or not is_blank(value)}


def count_items(items: List[Dict[str, Any]]) -> Dict[str, Any]:
    by_action: Dict[str, int] = {}
    for item in items:
        by_action[item["action"]] = by_action.get(item["action"], 0) + 1
    return {
        "issues": sum(1 for item in items if item["kind"] == "issue"),
        "pull_requests": sum(1 for item in items if item["kind"] == "pull_request"),
        "untrusted": sum(1 for item in items if item["author_class"] == "untrusted"),
        "bots": sum(1 for item in items if item["author_class"] == "bot"),
        "deferred": sum(1 for item in items if "deferred" in item),
        "by_action": {action: by_action[action] for action in sorted(by_action)},
    }


def build_plan(tracker: Tracker, now: dt.datetime) -> Dict[str, Any]:
    settings = tracker.settings
    can_write = tracker.can_write()
    enabled, switch_note = tracker.switch()
    gate = Gate(settings.writes, can_write, enabled, tracker.writes_supported)
    notes = settings.notes + ([switch_note] if switch_note else [])
    entries = sorted(tracker.entries(), key=lambda entry: (entry.created or EPOCH, entry.number))
    if len(entries) > SCAN_LIMIT:
        notes.append("More than %d items are open; only the %d oldest were scanned." % (SCAN_LIMIT, SCAN_LIMIT))
    items: List[Dict[str, Any]] = []
    judged = 0
    for entry in entries[:SCAN_LIMIT]:
        item = build_item(tracker, entry, now)
        if item["action"] == JUDGE:
            judged += 1
            if judged > settings.max_items:
                item["deferred"] = True
        item["allowed"] = gate.blocker(item["action"], "deferred" in item) is None
        items.append(item)
    items.sort(key=lambda item: (item["number"], item["kind"]))
    return {
        "host": tracker.kind,
        "repo": tracker.repo,
        "viewer": tracker.viewer.login,
        "can_write": can_write,
        "enabled": enabled,
        "writes": settings.writes,
        "generated_at": iso_utc(now),
        "limits": {"max_items": settings.max_items, "stale_days": settings.stale_days},
        "counts": count_items(items),
        "notes": notes + tracker.notes,
        "items": items,
    }


def render_json(plan: Dict[str, Any]) -> str:
    facts = json.dumps({key: value for key, value in plan.items() if key != "items"})
    return '%s, "items": [\n%s\n]}\n' % (facts[:-1], ",\n".join(map(json.dumps, plan["items"])))


def report_section(item: Dict[str, Any]) -> Optional[str]:
    if "deferred" in item:
        return "Deferred"
    if item["action"] == "queue":
        return "Ready for the queue"
    if item["action"] == "none":
        return None
    if item["action"] == "report" or not item["allowed"]:
        return "Needs you"
    return "Will do"


def report_text(item: Dict[str, Any], gate: Gate) -> str:
    action = item["action"]
    if action == "report":
        return item["reason"]
    if action == "queue":
        comment_id = dig(item.get("build_from"), "comment_id")
        return "build from the issue body" if comment_id is None else "build from comment %d" % comment_id
    text = "%s (%s)" % ("judge readiness" if action == JUDGE else "set " + action[len(SET_LABEL):], item["reason"])
    if item["allowed"]:
        return text
    blocker = gate.blocker(action, "deferred" in item)
    return "would %s" % text if blocker in gate.closed() else "would %s, but %s" % (text, blocker)


def report_line(items: List[Dict[str, Any]], text: str) -> str:
    first = items[0]
    kind = "issue" if first["kind"] == "issue" else "pull request"
    if len(items) > 1:
        named = ", ".join("#%d" % item["number"] for item in items[:NAMED_ITEMS])
        more = " and %d more" % (len(items) - NAMED_ITEMS) if len(items) > NAMED_ITEMS else ""
        return "- %s, %s: %s: %s%s" % (counted(len(items), kind), first["author_class"], text, named, more)
    line = "- #%d %s, %s, %s old: %s" % (first["number"], kind, first["author_class"], days_text(first.get("age_days")), text)
    return '%s ("%s")' % (line, one_line(first["title"])) if "title" in first else line


def report_lines(items: List[Dict[str, Any]], gate: Gate) -> List[str]:
    groups: Dict[Tuple[Any, ...], List[Dict[str, Any]]] = {}
    for item in items:
        alone = item["number"] if "title" in item else None
        groups.setdefault((alone, item["kind"], item["author_class"], report_text(item, gate)), []).append(item)
    return [report_line(alike, key[-1]) for key, alike in groups.items()]


def render_report(plan: Dict[str, Any]) -> str:
    gate = Gate(plan["writes"], plan["can_write"], plan["enabled"], plan["host"] == GitHub.kind)
    sections: Dict[str, List[Dict[str, Any]]] = {name: [] for name in REPORT_SECTIONS}
    for item in plan["items"]:
        section = report_section(item)
        if section is not None:
            sections[section].append(item)
    counts, closed = plan["counts"], gate.closed()
    lines = [
        "Sweep of %s on %s as %s: %s and %s; %d need you, %d will be done, %d ready for the queue, %d deferred."
        % (
            plan["repo"], plan["host"], plan["viewer"],
            counted(counts["issues"], "open issue"), counted(counts["pull_requests"], "open pull request"),
            *(len(sections[name]) for name in REPORT_SECTIONS),
        ),
        "No write is allowed: %s." % "; ".join(closed) if closed
        else "sweep.writes is %s and the AGENTS_ENABLED switch is on." % plan["writes"],
    ]
    for name in REPORT_SECTIONS:
        lines += ["", "## %s" % name, *(report_lines(sections[name], gate) or ["Nothing."])]
    if plan["notes"]:
        lines += ["", "## Notes", *("- %s" % note for note in plan["notes"])]
    return "\n".join(lines) + "\n"


def require_open_gate(tracker: GitHub, action: str) -> None:
    enabled, unreadable = tracker.switch()
    gate = Gate(tracker.settings.writes, tracker.can_write(), enabled, tracker.writes_supported)
    blocker = unreadable or gate.blocker(action)
    if blocker:
        raise GateClosed(blocker)


def live_entry(tracker: GitHub, number: int, action: str, now: dt.datetime) -> Entry:
    require_open_gate(tracker, action)
    entry = tracker.entry(number)
    if not entry.is_open:
        raise Refused("the item is closed")
    if has_label(entry, "wontfix"):
        raise Refused("the item is labelled wontfix, which the sweep never changes")
    planned = build_item(tracker, entry, now)["action"]
    if planned != action:
        raise Refused("the plan says %s, not %s" % (planned, action))
    return entry


def apply_label(tracker: GitHub, number: int, label: str, now: dt.datetime) -> List[str]:
    return tracker.set_label(live_entry(tracker, number, SET_LABEL + label, now), label)


def run_label(tracker: GitHub, number: int, label: str, now: dt.datetime) -> Dict[str, Any]:
    if label not in SETTABLE_LABELS:
        raise Refused("the sweep may not set that label")
    tracker.sign_in()
    return {"item": number, "added": label, "removed": apply_label(tracker, number, label, now)}


def ends_the_run(problem: Exception) -> bool:
    return isinstance(problem, GateClosed) or (isinstance(problem, ApiFailure) and problem.status in RATE_LIMIT_STATUSES)


def run_label_all(tracker: GitHub, now: dt.datetime) -> Dict[str, Any]:
    tracker.sign_in()
    require_open_gate(tracker, SET_LABEL)
    items = build_plan(tracker, now)["items"]
    waiting = [item for item in items if item["allowed"] and item["action"].startswith(SET_LABEL)]
    added: Dict[str, int] = {}
    refused: List[Dict[str, Any]] = []
    for item in waiting[:LABEL_LIMIT]:
        label = item["action"][len(SET_LABEL):]
        try:
            apply_label(tracker, item["number"], label, now)
        except (Refused, SweepError) as problem:
            refused.append({"item": item["number"], "reason": str(problem)})
            if ends_the_run(problem):
                break
        else:
            added[label] = added.get(label, 0) + 1
    return {"added": added, "refused": refused, "left": len(waiting) - sum(added.values()) - len(refused)}


def read_body(verdict: str, body_file: Optional[str]) -> Optional[str]:
    if verdict == "ready":
        if body_file is not None:
            raise SweepError("--body-file is not accepted with --verdict ready")
        return None
    if body_file is None:
        raise SweepError("--verdict %s needs --body-file" % verdict)
    try:
        body = Path(body_file).read_text(encoding="utf-8").strip()
    except (OSError, UnicodeError) as exc:
        raise SweepError("the body file could not be read") from exc
    if not 1 <= len(body) <= BODY_LIMIT:
        raise Refused("the body must be 1 to %d characters long" % BODY_LIMIT)
    if MENTION.search(body):
        raise Refused("the body mentions an account")
    if "<!--" in body:
        raise Refused("the body opens an HTML comment")
    return body


def run_judge(tracker: GitHub, number: int, verdict: str, body_file: Optional[str], now: dt.datetime) -> Dict[str, Any]:
    body = read_body(verdict, body_file)
    tracker.sign_in()
    entry = live_entry(tracker, number, JUDGE, now)
    comment_id = tracker.record_look(entry, body)
    label = VERDICT_LABELS[verdict]
    tracker.set_label(entry, label)
    return {"item": number, "verdict": verdict, "label": label, "comment_id": comment_id}


def open_tracker(repo_dir: Path, kind: Optional[str]) -> Tracker:
    remote = parse_remote(origin_url(repo_dir))
    if remote is None:
        raise SweepError("the origin remote is not a repository address the sweep can read")
    host, path = remote
    name = host.split(":")[0]
    if kind is None:
        kind = GitHub.kind if name == "github.com" else GitLab.kind if "gitlab" in name else ""
    if kind == GitLab.kind:
        return GitLab(host, path)
    if kind == GitHub.kind and path.count("/") == 1:
        return GitHub(host, path)
    raise SweepError("the origin remote is not a GitHub or GitLab repository the sweep can read; --host says which of the two it is")


def item_number(text: str) -> int:
    number = int(text)
    if number < 1:
        raise argparse.ArgumentTypeError("an item number is 1 or more")
    return number


def moment(text: str) -> dt.datetime:
    parsed = parse_time(text)
    if parsed is None:
        raise argparse.ArgumentTypeError("not an ISO 8601 time")
    return parsed


def parse_args(argv: Optional[List[str]]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Plan and carry out one sweep of the issue tracker.")
    commands = parser.add_subparsers(dest="command", required=True)
    plan = commands.add_parser("plan", help="print what the sweep would do; never writes")
    plan.add_argument("--format", choices=("json", "report"), default="json", help="output form (default: json)")
    plan.add_argument("--action", choices=ACTIONS, default=None, help="print only the allowed items with this action")
    label = commands.add_parser("label", help="set the label the plan proposes, for one item or for all")
    target = label.add_mutually_exclusive_group(required=True)
    target.add_argument("--item", type=item_number, help="issue or pull request number; needs --set")
    target.add_argument("--all", action="store_true", help="every label the plan allows, at most %d in one run" % LABEL_LIMIT)
    label.add_argument("--set", dest="label", help="the label to set")
    judge = commands.add_parser("judge", help="record a readiness verdict for one issue")
    judge.add_argument("--item", type=item_number, required=True, help="issue number")
    judge.add_argument("--verdict", choices=tuple(VERDICT_LABELS), required=True)
    judge.add_argument("--body-file", default=None, help="comment text; needed for needs-info and handback")
    for command in (plan, label, judge):
        command.add_argument("--repo-dir", required=True, help="repository root")
        command.add_argument("--host", choices=(GitHub.kind, GitLab.kind), default=None, help="when the address of origin does not say it")
        command.add_argument("--now", type=moment, default=None, help="the current time, for tests")
    args = parser.parse_args(argv)
    if args.command == "plan" and args.action and args.format == "report":
        plan.error("--action prints JSON, so it does not go with --format report")
    if args.command == "label" and args.all == bool(args.label):
        label.error("--item needs --set, and --all does not take it")
    return args


def run(args: argparse.Namespace) -> str:
    tracker = open_tracker(Path(args.repo_dir), args.host)
    now = args.now or dt.datetime.now(dt.timezone.utc)
    if args.command == "plan":
        tracker.sign_in()
        plan = build_plan(tracker, now)
        if args.action:
            plan["items"] = [item for item in plan["items"] if item["action"] == args.action and item["allowed"]]
        return render_report(plan) if args.format == "report" else render_json(plan)
    if not isinstance(tracker, GitHub):
        raise Refused(GITLAB_REFUSAL)
    if args.command == "judge":
        done = run_judge(tracker, args.item, args.verdict, args.body_file, now)
    elif args.all:
        done = run_label_all(tracker, now)
    else:
        done = run_label(tracker, args.item, args.label, now)
    return json.dumps(done) + "\n"


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    try:
        output = run(args)
    except Refused as refusal:
        print("sweep: %s" % refusal, file=sys.stderr)
        return 1
    except SweepError as error:
        print("sweep: %s" % error, file=sys.stderr)
        return 2
    sys.stdout.write(output)
    return 0


if __name__ == "__main__":
    sys.exit(main())
