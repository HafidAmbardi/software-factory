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
sorted by number, one on each line. An item has number, kind, author_class,
age_days, labels, row, action, allowed and reason; where they apply deferred,
build_from and looks; and either author and title (trusted author) or
text_chars. Names that other people choose
stay out as well: labels holds only the labels the factory knows, and failed
checks are counted. It has a body only when its author is trusted and its action is
judge-readiness or queue, because no other step reads one. A key whose value
is empty, null or false is left out of an item, except allowed. A 0 stays.

Rows, first match: issue-conflict and pr-conflict (more than one state label),
issue-parked and pr-parked (wontfix, needs-triage or ready-for-human),
issue-ready, issue-needs-info, issue-new-trusted, issue-new-untrusted,
pr-foreign and pr-open. Actions: none, report, queue, set-label:<label>,
judge-readiness. A set-label action is allowed from
sweep.writes labels on, judge-readiness only with judged and within
sweep.max_items; no write is allowed when the switch is off or the viewer
cannot write. --action NAME prints the same object with only the items that
have this action and are allowed; counts still covers the whole plan.

--format report prints Markdown: the counts; the setting in force, or every
reason why no write is allowed; the items under Needs you, Will do, Ready for
the queue and Deferred; and the notes. An item with a title has a line of its
own. Items without one that are alike in kind, author class and text share a
line, which gives their count and the first 20 numbers.

An item labelled needs-triage or ready-for-human waits for the owner, so every
plan reports it, on one line with all others of its kind.

A pull request from a fork or from an account without write access (pr-foreign)
gets needs-triage. Every other one (pr-open) goes through the same checks, and
the first that applies is its reason: a merge conflict; checks that failed;
comments since the last push; changes requested by a reviewer with write
access. A comment counts when a trusted account wrote it, the sweep's own left
out: in the conversation, on a line of the diff, or as the text of a review.
When none applies, a change to a risk path gets the risk:high label, and a pull
request that is not a draft and whose checks passed waits for the owner's
merge. If its base is the branch of another open pull request, the reason names
the number that merges first. What is left is reported after sweep.stale_days
without an update. The script never merges or approves.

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

On GitLab the label history, the comments, the reviews and the switch are not
read, so a merge request is never said to wait only for its merge; no write is
allowed, and label and judge refuse. None of this has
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
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple
from urllib.parse import quote, urlsplit

API_TIMEOUT_SECONDS = 30
PAGED_TIMEOUT_SECONDS = 180
GIT_TIMEOUT_SECONDS = 10
MERGE_PAUSE_SECONDS = 2
MERGE_PAUSES = 10
MERGE_TRIES = 3
SCAN_LIMIT = 300
LABEL_LIMIT = 50
BODY_LIMIT = 2000
MAX_LOOKS = 2
NAMED_ITEMS = 20
SECTION_LINES = 20
GITLAB_AUTHOR_LIMIT = 50
GITLAB_WRITE_LEVEL = 30
STATE_LABELS = ("needs-triage", "needs-info", "ready-for-agent", "ready-for-human", "wontfix")
OWNER_LABELS = ("needs-triage", "ready-for-human")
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
SET_LABEL = "set-label:"
ACTIONS = READ_ACTIONS + (JUDGE,) + tuple(SET_LABEL + label for label in SETTABLE_LABELS)
LOOKUP_ASSOCIATIONS = ("OWNER", "MEMBER", "COLLABORATOR")
WRITE_PERMISSIONS = ("admin", "write")
SWITCH_OFF_VALUES = ("false", "0", "off", "no")
RATE_LIMIT_STATUSES = (403, 429)
FAILED_BUCKETS = ("fail", "cancel")
NOT_MERGEABLE_YET = {
    "BLOCKED": "GitHub does not let it merge yet: a required check or review is missing",
    "BEHIND": "GitHub does not let it merge yet: its branch is behind the base branch",
    "UNKNOWN": "GitHub has not worked out yet whether it can merge",
}
GITLAB_REFUSAL = "writes are not supported on GitLab yet"
OUTSIDE_EDIT = "edited by an account not known to have write access"
FOREIGN_TEXT = "its text is copied from another post, or %s" % OUTSIDE_EDIT
BOT_SUFFIX = "[bot]"
MARKER_TEXT = "<!-- factory-sweep"
MARKER = re.compile(r"<!-- factory-sweep v1 (\{.*?\}) -->")
BRIEF_HEADING = "## Agent Brief"
# GitHub writes this line into an issue that somebody makes from a comment or a discussion of another account.
COPIED_POST = "originally posted by"
BLOCKED_BY = re.compile(r"^[^\w\n]*blocked by\b.*(?:\n[ \t]*(?:[-*].*)?\r?$)*", re.I | re.M)
CLOSING_WORD = r"\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?):?\s+"
HTML_COMMENT = re.compile(r"<!--.*?-->", re.S)
MENTION = re.compile(r"@[A-Za-z0-9_]")
HTTP_STATUS = re.compile(r"\(HTTP (\d{3})\)")
SCP_REMOTE = re.compile(r"^(?:[^@/:\s]+@)?([^@/:\s]+):(\S+)$")
HOST_NAME = re.compile(r"[a-z0-9]([a-z0-9.-]*[a-z0-9])?(:\d+)?")
PATH_SEGMENT = re.compile(r"(?!\.+\Z)[A-Za-z0-9_.-]+")
EPOCH = dt.datetime(1970, 1, 1, tzinfo=dt.timezone.utc)
REPORT_SECTIONS = ("Needs you", "Will do", "Ready for the queue", "Deferred")
WHO = "{ login type: __typename }"
SAID = "body authorAssociation author %s" % WHO
EDITS = "lastEditedAt includesCreatedEdit edits: userContentEdits(first: 100) { pageInfo { hasNextPage } nodes { editor %s } }" % WHO
ITEM_QUERY = """query($owner: String!, $name: String!, $number: Int!) {
  repository(owner: $owner, name: $name) { item: %s(number: $number) {
    labelings: timelineItems(last: 100, itemTypes: [LABELED_EVENT]) {
      nodes { ... on LabeledEvent { createdAt label { name } actor %s } }
    }
    renames: timelineItems(first: 100, itemTypes: [RENAMED_TITLE_EVENT]) {
      pageInfo { hasNextPage } nodes { ... on RenamedTitleEvent { editor: actor %s } }
    }
    comments(last: 100) { pageInfo { hasPreviousPage } nodes { databaseId createdAt %s } }
    %s
  } }
}"""
ISSUE_QUERY = ITEM_QUERY % ("issue", WHO, WHO, "%s %s" % (SAID, EDITS), """%s
    closing: closedByPullRequestsReferences(first: 100) {
      nodes { number state isCrossRepository repository { nameWithOwner } authorAssociation author %s }
    }
""" % (EDITS, WHO))
PULL_QUERY = ITEM_QUERY % ("pullRequest", WHO, WHO, SAID, """
    isCrossRepository isDraft mergeStateStatus
    baseRef { associatedPullRequests(states: OPEN, first: 100) { nodes { number repository { nameWithOwner } } } }
    commits(last: 1) { nodes { commit { committedDate } } }
    reviews(last: 100) { pageInfo { hasPreviousPage } nodes { submittedAt %s comments(first: 100) { nodes { replyTo { id } } } } }
    verdicts: latestOpinionatedReviews(first: 100) { nodes { state authorAssociation author %s } }
""" % (SAID, WHO))


class SweepError(Exception):
    pass


class Unread(SweepError):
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
    blocked_by: int = 0
    vouched: bool = False


@dataclass
class Comment:
    id: int
    author: Account
    body: str
    created: dt.datetime
    row: Dict[str, Any]

    @property
    def marked(self) -> bool:
        return MARKER_TEXT in self.body


@dataclass
class Pull:
    fork: bool
    draft: bool = False
    merge_state: str = ""
    checks: List[str] = field(default_factory=list)
    comments: Optional[int] = None
    objections: int = 0
    merges_after: Optional[int] = None


@dataclass
class Decision:
    row: str
    action: str
    reason: str = ""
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

    def blocker(self, action: str) -> Optional[str]:
        if action in READ_ACTIONS:
            return None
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


def nodes(value: Any, key: str) -> List[Dict[str, Any]]:
    listed = dig(value, key, "nodes")
    return [row for row in listed if isinstance(row, dict)] if isinstance(listed, list) else []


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

    def run(
        self, arguments: List[str], call: str, payload: Optional[Dict[str, Any]] = None, timeout: int = API_TIMEOUT_SECONDS
    ) -> subprocess.CompletedProcess:
        try:
            return subprocess.run(
                [self.program, *arguments],
                input=None if payload is None else json.dumps(payload),
                stdin=subprocess.DEVNULL if payload is None else None,
                capture_output=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout,
            )
        except FileNotFoundError as exc:
            raise SweepError("%s is not installed" % self.program) from exc
        except subprocess.TimeoutExpired as exc:
            raise ApiFailure(call) from exc
        except OSError as exc:
            raise SweepError("%s could not be started" % self.program) from exc

    def call(
        self, method: str, path: str, paginate: bool = False, payload: Optional[Dict[str, Any]] = None, accept: str = ""
    ) -> List[Any]:
        arguments = ["api", "--hostname", self.hostname]
        if paginate:
            arguments.append("--paginate")
        if accept:
            arguments += ["--header", "Accept: %s" % accept]
        if method != "GET":
            arguments += ["--method", method]
        arguments.append(path)
        if payload is not None:
            arguments += ["--input", "-"]
        call = "%s %s" % (method, path)
        completed = self.run(arguments, call, payload, PAGED_TIMEOUT_SECONDS if paginate else API_TIMEOUT_SECONDS)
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

    def rows(self, path: str) -> List[Dict[str, Any]]:
        rows: List[Dict[str, Any]] = []
        # With --paginate, gh and glab write one JSON document per page, back to back.
        for page in self.call("GET", path, paginate=True):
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
        return same_login(account, self.viewer)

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
            try:
                self.access[login] = self.has_write_access(account)
            except ApiFailure as failure:
                raise Unread("the write access of an account could not be read") from failure
        return "trusted" if self.access[login] else "untrusted"

    def is_trusted(self, account: Account) -> bool:
        return self.classify(account) == "trusted"

    def can_write(self) -> bool:
        return self.is_trusted(self.viewer)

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

    def newest_label(self, entry: Entry, labels: List[str]) -> str:
        return ""

    def new_issue(self, entry: Entry, room: bool) -> Decision:
        return Decision("issue-new-trusted", JUDGE, "new issue from a person with write access")

    def ready_issue(self, entry: Entry) -> Decision:
        raise NotImplementedError

    def needs_info_issue(self, entry: Entry) -> Decision:
        raise NotImplementedError

    def pull(self, entry: Entry) -> Pull:
        raise NotImplementedError

    def changed_paths(self, entry: Entry) -> List[str]:
        raise NotImplementedError


class GitHub(Tracker):
    kind = "github"
    program = "gh"
    writes_supported = True

    def __init__(self, host: str, repo: str) -> None:
        super().__init__(host, repo)
        self.base = "repos/%s" % repo
        self.listed: List[Entry] = []
        self.threads: Dict[int, List[Comment]] = {}
        self.pauses_left = MERGE_PAUSES
        own = re.escape(repo)
        self.reference = r"(?:(?<![\w/.-])(?:%s)?#|https://%s/%s/issues/)(\d+)\b" % (own, re.escape(host), own)

    def config_file(self) -> Any:
        return self.api.get("%s/contents/%s" % (self.base, CONFIG_FILE), accept="application/vnd.github.raw+json")

    def account(self, user: Any, association: Any = None, lookup: bool = False) -> Account:
        # A bot is "name[bot]" in the REST API and "name" in GraphQL.
        login = text_of(dig(user, "login"))
        name = login[: -len(BOT_SUFFIX)] if login.endswith(BOT_SUFFIX) else login
        return Account(name, dig(user, "type") == "Bot" or name != login, lookup or association in LOOKUP_ASSOCIATIONS)

    def has_write_access(self, account: Account) -> bool:
        viewer = self.is_viewer(account)
        # GitHub says who can write only to an account that can push, and answers 403 to any other.
        if not viewer and not self.can_write():
            return False
        try:
            answer = self.api.get("%s/collaborators/%s/permission" % (self.base, quote(account.login, safe="")))
        except ApiFailure as failure:
            if failure.status == 404 or (viewer and failure.status == 403):
                return False
            raise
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
        blocked_by = dig(row, "issue_dependencies_summary", "blocked_by")
        return Entry(
            number=row["number"],
            kind="pull_request" if "pull_request" in row else "issue",
            author=self.account(row.get("user"), row.get("author_association")),
            title=text_of(row.get("title")),
            body=text_of(row.get("body")),
            labels=known_labels(names),
            created=parse_time(row.get("created_at")),
            updated=parse_time(row.get("updated_at")),
            is_open=row.get("state") == "open",
            blocked_by=blocked_by if is_count(blocked_by) else 0,
        )

    def entries(self) -> List[Entry]:
        rows = self.api.rows("%s/issues?state=open&per_page=100&sort=created&direction=asc" % self.base)
        self.listed = [entry for entry in map(self.entry_of, rows) if entry is not None]
        return self.listed

    def entry(self, number: int) -> Entry:
        path = "%s/issues/%d" % (self.base, number)
        entry = self.entry_of(self.api.get(path))
        if entry is None or entry.number != number:
            raise unexpected("GET %s" % path)
        return entry

    def ask(self, entry: Entry) -> Dict[str, Any]:
        owner, name = self.repo.split("/")
        payload = {
            "query": ISSUE_QUERY if entry.kind == "issue" else PULL_QUERY,
            "variables": {"owner": owner, "name": name, "number": entry.number},
        }
        item = dig(self.api.send("POST", "graphql", payload), "data", "repository", "item")
        if not isinstance(item, dict):
            raise unexpected("POST graphql")
        entry.vouched = (
            self.is_trusted(entry.author)
            and self.only_trusted(item, "renames")
            and (entry.kind != "issue" or (COPIED_POST not in entry.body.lower() and self.is_unaltered(item)))
        )
        return item

    def writer(self, row: Dict[str, Any]) -> Account:
        return self.account(row.get("author"), row.get("authorAssociation"))

    def only_trusted(self, item: Dict[str, Any], key: str) -> bool:
        editors = [self.account(change.get("editor"), lookup=True) for change in nodes(item, key)]
        return dig(item, key, "pageInfo", "hasNextPage") is False and all(map(self.is_trusted, editors))

    def is_unaltered(self, row: Dict[str, Any]) -> bool:
        if row.get("lastEditedAt") is None and not nodes(row, "edits"):
            return True
        return row.get("includesCreatedEdit") is True and self.only_trusted(row, "edits")

    def is_vouched(self, comment: Comment) -> bool:
        return self.is_trusted(comment.author) and self.is_unaltered(comment.row)

    def thread(self, entry: Entry) -> Dict[str, Any]:
        item = self.ask(entry)
        if is_cut(item, "comments"):
            raise Unread("more than 100 comments")
        self.threads[entry.number] = [
            Comment(
                row["databaseId"], self.writer(row), text_of(row.get("body")), parse_time(row.get("createdAt")) or EPOCH, row
            )
            for row in nodes(item, "comments") if is_count(row.get("databaseId"))
        ]
        return item

    def newest_label(self, entry: Entry, labels: List[str]) -> str:
        events = [event for event in nodes(self.ask(entry), "labelings") if label_name(event) in labels]
        return label_name(events[-1]) if self.set_by_trusted(events) else ""

    def set_by_trusted(self, labelings: List[Dict[str, Any]]) -> bool:
        return bool(labelings) and self.is_trusted(self.account(labelings[-1].get("actor"), lookup=True))

    def conversation(self, entry: Entry) -> Tuple[Optional[Comment], List[Comment]]:
        question: Optional[Comment] = None
        replies: List[Comment] = []
        for comment in self.threads[entry.number]:
            if comment.marked:
                if self.is_vouched(comment):
                    question, replies = comment, []
            elif same_login(comment.author, entry.author):
                replies.append(comment)
        return question, replies

    def answers(self, question: Optional[Comment], replies: List[Comment]) -> Dict[str, Any]:
        if not all(map(self.is_vouched, replies)):
            raise Unread("a reply was %s" % OUTSIDE_EDIT)
        return {"question": without_marker(question.body) if question else "", "replies": [reply.body for reply in replies]}

    def new_issue(self, entry: Entry, room: bool) -> Decision:
        decision = super().new_issue(entry, room)
        if not room:
            return decision
        self.thread(entry)
        if not entry.vouched:
            return Decision("issue-new-untrusted", SET_LABEL + "needs-triage", "new issue; %s" % FOREIGN_TEXT)
        question, replies = self.conversation(entry)
        decision.extras = {"body": entry.body, **(self.answers(question, replies) if question and replies else {})}
        return decision

    def is_ours(self, row: Any) -> bool:
        return text_of(dig(row, "repository", "nameWithOwner")).lower() == self.repo.lower()

    def closing_pull(self, entry: Entry, item: Dict[str, Any]) -> Optional[int]:
        linked = [
            row["number"] for row in nodes(item, "closing")
            if is_count(row.get("number")) and row.get("state") == "OPEN" and self.is_ours(row)
            and (row.get("isCrossRepository") is False or self.is_trusted(self.writer(row)))
        ]
        # GitHub links a pull request to an issue only when the base is the default branch, so a stacked one is read here.
        closed = re.compile(CLOSING_WORD + self.reference, re.I)
        named = [
            other.number for other in self.listed
            if other.kind == "pull_request" and self.is_trusted(other.author)
            and str(entry.number) in closed.findall(HTML_COMMENT.sub("", other.body))
        ]
        return min(linked + named, default=None)

    def open_blockers(self, text: str) -> int:
        named = {number for match in BLOCKED_BY.finditer(text) for number in re.findall(self.reference, match.group(0), re.I)}
        return sum(1 for other in self.listed if str(other.number) in named)

    def ready_issue(self, entry: Entry) -> Decision:
        row = "issue-ready"
        if entry.blocked_by:
            return Decision(row, "none", "blocked by %s" % counted(entry.blocked_by, "open issue"))
        item = self.thread(entry)
        if not self.set_by_trusted(label_events(item, "ready-for-agent")):
            return Decision(row, "report", "the label was applied by an account without write access")
        pull = self.closing_pull(entry, item)
        if pull is not None:
            return Decision(row, "none", "pull request #%d closes it" % pull)
        briefs = [
            comment for comment in self.threads[entry.number]
            if not comment.marked and has_brief(comment.body) and self.is_vouched(comment)
        ]
        by_trusted = self.is_trusted(entry.author)
        if not briefs and not entry.vouched:
            reason = "no agent brief from a person with write access"
            return Decision(row, "report", "%s; %s" % (reason, FOREIGN_TEXT) if by_trusted else reason)
        extras = {"brief": briefs[-1].body} if briefs else {"body": entry.body}
        blockers = self.open_blockers(briefs[-1].body if briefs else entry.body)
        if blockers:
            return Decision(row, "none", "blocked by %s" % counted(blockers, "open issue"))
        build_from = "the agent brief in comment %d" % briefs[-1].id if briefs else "the issue body"
        question, replies = self.conversation(entry)
        if by_trusted and question and replies and (not briefs or question.id > briefs[-1].id):
            extras.update(self.answers(question, replies))
            ids = ", ".join(str(reply.id) for reply in replies)
            build_from += " and %s %s" % ("comment" if len(replies) == 1 else "comments", ids)
        return Decision(row, "queue", "labelled ready by a person with write access", {"build_from": build_from, **extras})

    def needs_info_issue(self, entry: Entry) -> Decision:
        row = "issue-needs-info"
        labelings = label_events(self.thread(entry), "needs-info")
        asked = max((parse_time(event.get("createdAt")) or EPOCH for event in labelings), default=EPOCH)
        question, replies = self.conversation(entry)
        looks, seen = read_marker(question.body) if question else (0, None)
        new = [reply for reply in replies if reply.id > (seen or 0) and reply.created > asked]
        extras: Dict[str, Any] = {"looks": looks}
        if not new:
            return Decision(row, "none", "no new reply from the reporter", extras)
        if not entry.vouched:
            return Decision(row, "report", "the reporter replied", extras)
        if looks >= MAX_LOOKS:
            reason = "the reporter replied and the sweep has looked %s" % counted(looks, "time")
            return Decision(row, SET_LABEL + "ready-for-human", reason, extras)
        extras.update(body=entry.body, **self.answers(question, replies if question else new))
        return Decision(row, JUDGE, "the reporter replied", extras)

    def pull(self, entry: Entry) -> Pull:
        item = self.ask(entry)
        if item.get("isCrossRepository") is not False:
            return Pull(fork=True)
        for _ in range(MERGE_TRIES):
            if item.get("mergeStateStatus") != "UNKNOWN" or not self.pauses_left:
                break
            # GitHub works out whether a pull request can merge only after somebody asked.
            self.pauses_left -= 1
            time.sleep(MERGE_PAUSE_SECONDS)
            item = self.ask(entry)
        pull = Pull(False, item.get("isDraft") is True, text_of(item.get("mergeStateStatus")))
        if pull.merge_state == "DIRTY":
            return pull
        pull.checks = self.checks(entry)
        pull.comments = self.comments_since_the_push(item, entry.author)
        pull.objections = sum(
            1 for verdict in nodes(item, "verdicts")
            if verdict.get("state") == "CHANGES_REQUESTED" and self.is_trusted(self.writer(verdict))
        )
        stacked_on = [
            row["number"] for row in nodes(item.get("baseRef"), "associatedPullRequests")
            if is_count(row.get("number")) and row["number"] != entry.number and self.is_ours(row)
        ]
        pull.merges_after = min(stacked_on, default=None)
        return pull

    def changed_paths(self, entry: Entry) -> List[str]:
        paths: List[str] = []
        for row in self.api.rows("%s/pulls/%d/files" % (self.base, entry.number)):
            paths.extend(text_of(row.get(key)) for key in ("filename", "previous_filename") if row.get(key))
        return paths

    def checks(self, entry: Entry) -> List[str]:
        call = "gh pr checks %d" % entry.number
        arguments = ["pr", "checks", str(entry.number), "--repo", "%s/%s" % (self.host, self.repo), "--json", "bucket"]
        completed = self.api.run(arguments, call)
        # Versions of gh differ in the exit status for failed checks. Without any check they print only this message.
        if not completed.stdout.strip() and "no checks reported" in completed.stderr:
            return []
        try:
            return [text_of(dig(row, "bucket")) for row in json.loads(completed.stdout)]
        except (TypeError, ValueError) as exc:
            raise ApiFailure(call) from exc

    def comments_since_the_push(self, item: Dict[str, Any], author: Account) -> Optional[int]:
        pushes = [parse_time(dig(row, "commit", "committedDate")) for row in nodes(item, "commits")]
        if not pushes or pushes[-1] is None:
            return None
        waiting, unread = 0, False
        for key, moment in (("comments", "createdAt"), ("reviews", "submittedAt")):
            rows = nodes(item, key)
            newer = [row for row in rows if (parse_time(row.get(moment)) or EPOCH) > pushes[-1]]
            unread = unread or (is_cut(item, key) and len(newer) == len(rows))
            for row in newer:
                body, writer = text_of(row.get("body")), self.writer(row)
                if MARKER_TEXT not in body and self.is_trusted(writer):
                    by_author = same_login(writer, author)
                    remarks = [remark for remark in nodes(row, "comments") if not (by_author and remark.get("replyTo"))]
                    waiting += bool(body.strip()) + len(remarks)
        return waiting if waiting or not unread else None

    def set_label(self, entry: Entry, label: str) -> List[str]:
        path = "%s/issues/%d/labels" % (self.base, entry.number)
        if not has_label(entry, label):
            self.api.send("POST", path, {"labels": [label]})
        others = [name for name in entry.labels if name.lower() in STATE_LABELS and name.lower() != label]
        removed = others if label in STATE_LABELS else []
        for name in removed:
            self.api.send("DELETE", "%s/%s" % (path, quote(name, safe="")))
        return removed

    def record_look(self, entry: Entry, body: Optional[str], waits: bool) -> Optional[int]:
        question, _ = self.conversation(entry)
        if question is None and body is None:
            return None
        looks, seen = read_marker(question.body) if question else (0, None)
        if waits:
            seen = max((comment.id for comment in self.threads[entry.number] if not comment.marked), default=None)
        text = without_marker(question.body) if body is None else body
        payload = {"body": "\n\n".join(part for part in (text, write_marker(looks + 1, seen)) if part)}
        if question is not None:
            self.api.send("PATCH", "%s/issues/comments/%d" % (self.base, question.id), payload)
            return question.id
        created = dig(self.api.send("POST", "%s/issues/%d/comments" % (self.base, entry.number), payload), "id")
        return created if is_count(created) else None


class GitLab(Tracker):
    kind = "gitlab"
    program = "glab"

    def __init__(self, host: str, repo: str) -> None:
        super().__init__(host, repo)
        self.base = "projects/%s" % quote(repo, safe="")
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
        except ApiFailure as failure:
            if failure.status == 404:
                return False
            raise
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
            labels=known_labels(labels),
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

    def ready_issue(self, entry: Entry) -> Decision:
        return Decision("issue-ready", "report", "label history is not read on GitLab; the owner starts the queue")

    def needs_info_issue(self, entry: Entry) -> Decision:
        return Decision("issue-needs-info", "none", "replies are not read on GitLab")

    def pull(self, entry: Entry) -> Pull:
        if entry.fork:
            return Pull(fork=True)
        detail = self.api.get("%s/merge_requests/%d" % (self.base, entry.number))
        return Pull(
            fork=False,
            draft=entry.draft,
            merge_state="DIRTY" if dig(detail, "has_conflicts") is True else "",
            checks=["fail"] if dig(detail, "head_pipeline", "status") == "failed" else [],
        )

    def changed_paths(self, entry: Entry) -> List[str]:
        paths: List[str] = []
        for row in self.api.rows("%s/merge_requests/%d/diffs?per_page=100" % (self.base, entry.number)):
            paths.extend(text_of(row.get(key)) for key in ("new_path", "old_path") if row.get(key))
        return paths


def label_name(event: Dict[str, Any]) -> str:
    return text_of(dig(event, "label", "name")).lower()


def label_events(item: Dict[str, Any], label: str) -> List[Dict[str, Any]]:
    return [event for event in nodes(item, "labelings") if label_name(event) == label]


def is_cut(item: Dict[str, Any], key: str) -> bool:
    return dig(item, key, "pageInfo", "hasPreviousPage") is not False


def has_brief(body: str) -> bool:
    return any(line.startswith(BRIEF_HEADING) for line in body.splitlines())


def same_login(one: Account, other: Account) -> bool:
    return bool(one.login) and (one.login.lower(), bool(one.bot)) == (other.login.lower(), bool(other.bot))


def without_marker(body: str) -> str:
    return MARKER.sub("", body).strip()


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


def known_labels(names: List[Any]) -> List[str]:
    return [name for name in names if isinstance(name, str) and name.lower() in KNOWN_LABELS]


def lowered_labels(entry: Entry) -> List[str]:
    return [name.lower() for name in entry.labels]


def has_label(entry: Entry, label: str) -> bool:
    return label in lowered_labels(entry)


def is_stale(entry: Entry, now: dt.datetime, settings: Settings) -> bool:
    return entry.updated is not None and now - entry.updated > dt.timedelta(days=settings.stale_days)


def touches_risk_path(tracker: Tracker, entry: Entry) -> bool:
    globs = tracker.settings.risk_paths
    return bool(globs) and any(matches_glob(glob, path) for path in tracker.changed_paths(entry) for glob in globs)


def decide_pull(tracker: Tracker, entry: Entry, author_class: str, label: str, now: dt.datetime) -> Decision:
    pull = Pull(fork=True) if author_class == "untrusted" else tracker.pull(entry)
    if pull.fork:
        if label == "needs-info":
            return Decision("pr-foreign", "report", "from outside, labelled needs-info")
        return Decision("pr-foreign", SET_LABEL + "needs-triage", "from a fork or from an account without write access")
    row = "pr-open"
    if pull.merge_state == "DIRTY":
        return Decision(row, "report", "merge conflict")
    failed = sum(pull.checks.count(bucket) for bucket in FAILED_BUCKETS)
    if failed:
        return Decision(row, "report", "%s failed" % counted(failed, "check"))
    if pull.comments:
        return Decision(row, "report", "%s since the last push" % counted(pull.comments, "comment"))
    if pull.objections:
        return Decision(row, "report", "changes requested by %s" % counted(pull.objections, "reviewer"))
    reasons: List[str] = []
    if not has_label(entry, "risk:high") and touches_risk_path(tracker, entry):
        reasons.append("changes a risk path")
    action = SET_LABEL + "risk:high" if reasons else "report"
    finished = pull.comments is not None and set(pull.checks) <= {"pass", "skipping"}
    passed = "checks passed" if pull.checks else "no checks ran"
    if finished and (not pull.draft or has_label(entry, "agent")):
        waits = "%s; %s" % (passed, "an agent's draft that waits for your review" if pull.draft else "only your merge is missing")
        reasons.append(waits if pull.draft else NOT_MERGEABLE_YET.get(pull.merge_state, waits))
        reasons += ["#%d merges first" % pull.merges_after] if pull.merges_after else []
    elif is_stale(entry, now, tracker.settings):
        reasons.append("no update for more than %s" % counted(tracker.settings.stale_days, "day"))
    return Decision(row, action if reasons else "none", "; ".join(reasons))


def row_of(entry: Entry, name: str) -> str:
    return "%s-%s" % ("issue" if entry.kind == "issue" else "pr", name)


def decide(tracker: Tracker, entry: Entry, author_class: str, now: dt.datetime, room: bool) -> Decision:
    labels = sorted({name for name in lowered_labels(entry) if name in STATE_LABELS})
    label = labels[0] if labels else ""
    if len(labels) > 1:
        row, reason = row_of(entry, "conflict"), "more than one state label: %s" % ", ".join(labels)
        newest = "" if "wontfix" in labels else tracker.newest_label(entry, labels)
        return Decision(row, SET_LABEL + newest, reason + "; the newest stands") if newest else Decision(row, "report", reason)
    if label == "wontfix":
        return Decision(row_of(entry, "parked"), "none", "labelled wontfix, which the sweep never changes")
    if label in OWNER_LABELS:
        return Decision(row_of(entry, "parked"), "report", "labelled %s" % label)
    if entry.kind == "pull_request":
        return decide_pull(tracker, entry, author_class, label, now)
    if label == "ready-for-agent":
        return tracker.ready_issue(entry)
    if label == "needs-info":
        return tracker.needs_info_issue(entry)
    if author_class == "trusted":
        return tracker.new_issue(entry, room)
    source = "a bot" if author_class == "bot" else "an account without write access"
    return Decision("issue-new-untrusted", SET_LABEL + "needs-triage", "new issue from %s" % source)


def build_item(tracker: Tracker, entry: Entry, now: dt.datetime, room: bool = True) -> Dict[str, Any]:
    author_class = "unknown"
    try:
        author_class = tracker.classify(entry.author)
        decision = decide(tracker, entry, author_class, now, room)
    except SweepError as problem:
        reason = str(problem) if isinstance(problem, Unread) else "the details could not be read"
        decision, entry.vouched = Decision(row_of(entry, "unread"), "report", reason), False
    if decision.action == JUDGE and not room:
        decision.extras, entry.vouched = {"deferred": True}, False
    item: Dict[str, Any] = {
        "number": entry.number,
        "kind": entry.kind,
        "author": entry.author.login if author_class == "trusted" else "",
        "author_class": author_class,
        "age_days": whole_days(entry.created, now),
        "labels": entry.labels,
        "row": decision.row,
        "action": decision.action,
        "allowed": False,
        "reason": decision.reason,
        "title": entry.title if entry.vouched and decision.action != "none" else "",
        **decision.extras,
    }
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
        item = build_item(tracker, entry, now, room=judged < settings.max_items)
        judged += item["action"] == JUDGE
        item["allowed"] = "deferred" not in item and gate.blocker(item["action"]) is None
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
    if "deferred" in item:
        return "beyond sweep.max_items for one sweep"
    if action == "report":
        return item["reason"]
    if action == "queue":
        return "build from %s" % item["build_from"]
    text = "%s (%s)" % ("judge readiness" if action == JUDGE else "set " + action[len(SET_LABEL):], item["reason"])
    if item["allowed"]:
        return text
    blocker = gate.blocker(action)
    return "would %s" % text if blocker in gate.closed() else "would %s, but %s" % (text, blocker)


def named(items: List[Dict[str, Any]]) -> str:
    numbers = ", ".join("#%d" % item["number"] for item in items[:NAMED_ITEMS])
    return numbers + (" and %d more" % (len(items) - NAMED_ITEMS) if len(items) > NAMED_ITEMS else "")


def report_line(items: List[Dict[str, Any]], noun: str, who: str, text: str) -> str:
    first = items[0]
    if "title" in first:
        age = days_text(first.get("age_days"))
        return '- #%d %s%s, %s old: %s ("%s")' % (first["number"], noun, who, age, text, one_line(first["title"]))
    return "- %s%s: %s: %s" % (counted(len(items), noun), who, text, named(items))


def report_lines(items: List[Dict[str, Any]], gate: Gate) -> List[str]:
    groups: Dict[Tuple[Any, ...], List[Dict[str, Any]]] = {}
    for item in items:
        who = "" if "deferred" in item or item["row"].endswith("-parked") else ", %s" % item["author_class"]
        alone = item["number"] if "title" in item else None
        noun = "issue" if item["kind"] == "issue" else "pull request"
        groups.setdefault((alone, noun, who, report_text(item, gate)), []).append(item)
    lines = [report_line(alike, *key[1:]) for key, alike in groups.items()]
    if len(lines) <= SECTION_LINES:
        return lines
    rest = [item for alike in list(groups.values())[SECTION_LINES - 1:] for item in alike]
    return lines[: SECTION_LINES - 1] + ["- %d more: %s" % (len(rest), named(rest))]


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
    planned = build_item(tracker, entry, now)
    if planned["action"] != action:
        why = " (%s)" % planned["reason"] if "reason" in planned else ""
        raise Refused("the plan says %s, not %s%s" % (planned["action"], action, why))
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
    comment_id = tracker.record_look(entry, body, waits=verdict == "needs-info")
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
