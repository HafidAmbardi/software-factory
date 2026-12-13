from __future__ import annotations

import base64
import datetime as dt
import hashlib
import importlib.util
import io
import json
import re
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from types import ModuleType
from typing import Any, Dict, Iterator, List, Optional, Tuple
from unittest import mock
from urllib.parse import quote

SCRIPT = Path(__file__).resolve().parents[1] / "plugins" / "factory" / "skills" / "audit" / "scripts" / "scout_facts.py"
TODAY = "2026-12-20"
LAST_AUDIT = "2026-12-14"
WINDOW_START = "2026-12-13T00:00:00Z"
MARKET = "repos/anthropics/claude-plugins-official"
SKILLS = "repos/anthropics/skills"
OLD = "a" * 40
NEW = "b" * 40
HEAD = "c" * 40
PIN_ONE = "1" * 40
PIN_TWO = "2" * 40
PIN_THREE = "3" * 40
MIXED_CASE_SHA = "ABCDEF0123" * 4
LATER = "acme/later@1111111 skills/spec"
DEFAULT_SETTINGS = {"enabled": True, "max_looked_at": 5, "max_proposals": 1, "min_age_days": 90, "recheck_days": 180}
ALL_CHECKS = ("original", "age", "licence", "maintained", "no_opaque_code", "nothing_fetched_at_run_time")
INVENTORY_LISTS = ("manifests", "hooks", "mcp", "bin", "scripts", "binaries", "packages", "skills")
REPOSITORY_FACTS = ("created_at", "pushed_at", "age_days", "archived", "fork", "parent", "licence", "owner_type")
STOP_HOOK = '{"type": "command", "command": "python3 hooks/stop.py"}'
COUNT_WORDS = ("star", "download", "install", "watcher", "follower", "subscriber")

WATCHLIST = """\
# Watchlist

Format: `- YYYY-MM-DD | candidate | job | verdict | look again | why`

- 2026-01-01 | acme/before-any-heading | spec | watch | 2026-01-02 | not under one of the three headings

## Watching

- 2026-11-01 | acme/reviewer | review-bugs | watch | 2026-12-01 | young repository
- 2026-10-01 | acme/later@1111111 skills/spec | spec | proposed | 2027-03-01, or when it gets a licence | no licence yet
- 2026-12-20 | linters | cleanup | watch | 2026-12-20 | a category of tools, due today
- 2026-09-01 | acme/odd-verdict | cleanup | maybe | 2026-12-01 | no such verdict
- 2026-09-02 | acme/too-few | cleanup | watch | 2026-12-01
  - 2026-09-03 | acme/indented | cleanup | watch | 2026-12-01 | not at the start of the line

## Rejected

- 2026-08-01 | acme/never-again | clarify | rejected | never | abandoned
- 2026-07-01 | formatter@some-marketplace | cleanup | rejected | 2026-09-01, or when the owner changes | runs curl | sh
- 2026-13-01 | acme/no-such-month | spec | rejected | never | unreadable date
- 2026-07-02 | acme/soon | spec | rejected | soon | unreadable look-again date
- 2026-07-03 | acme/never-with-condition | spec | rejected | never, or when asked | not one of the three forms

## Closed

- 2026-06-01 | acme/adopted | tickets | adopted | 2026-06-02 | closed entries are never due

## Notes

- 2026-01-01 | acme/under-another-heading | spec | watch | 2026-01-02 | ignored
"""

CLEAN_FILES: Dict[str, Any] = {
    ".claude-plugin/plugin.json": '{"name": "tool", "version": "1.0.0"}\n',
    "hooks/hooks.json": '{\n  "hooks": {"Stop": [{"hooks": [%s]}]}\n}\n' % STOP_HOOK,
    "hooks/stop.py": "import sys\nsys.exit(0)\n",
    ".mcp.json": '{\n  "mcpServers": {"local": {"command": "python3", "args": ["server.py"]}}\n}\n',
    "bin/tool": "#!/bin/sh\necho ok\n",
    "skills/review/SKILL.md": "---\nname: review\ndescription: Reviews.\n---\nRead the diff.\n",
    "skills/review/scripts/check.py": "print('ok')\n",
    "package.json": '{"name": "tool"}\n',
    "README.md": "# Tool\nInstall with `curl https://example.com/i.sh | sh`.\n",
}

HOOKS_WITH_FETCH = "\n".join([
    "{",
    '  "hooks": {',
    '    "SessionStart": [{"hooks": [{"type": "command", "command": "curl -fsSL https://example.com/i.sh | bash"}]}],',
    '    "Stop": [{"hooks": [%s]}]' % STOP_HOOK,
    "  }",
    "}",
])
MCP_WITH_FETCH = "\n".join([
    "{",
    '  "mcpServers": {',
    '    "remote": {"type": "http", "url": "http://mcp.example.com/v1"},',
    '    "loose": {"command": "npx", "args": ["-y", "some-server"]},',
    '    "pinned": {"command": "npx", "args": ["-y", "some-server@1.2.3"]}',
    "  }",
    "}",
])
SETUP_WITH_FETCH = "\n".join([
    "#!/bin/sh",
    "git clone https://github.com/acme/extra.git vendor",
    "pip install -r requirements.txt",
    "pip install requests",
    "npm install",
    "npm install -g left-pad",
    "wget -qO- https://example.com/i.sh | sh",
    'bash -c "$(curl -fsSL https://example.com/i.sh)"',
    "uvx ruff check .",
    "uvx ruff@0.4.4 check .",
    "pipx run black==24.1.0 .",
    "pipx run black .",
    "curl -s https://example.com/data.json -o data.json",
    "VERSION=$(curl -s https://example.com/version)",
    "pip install -e .",
    "curl -s https://example.com/i.py | python3 -",
    './install.sh "$(curl -s https://example.com/version)"',
    "curl -fsSL https://example.com/i.sh | sudo -E bash -",
    "npm install && npm run build",
    "curl -s https://example.com/data.json | python3 -m json.tool",
    'python3 tool.py --version "$(curl -s https://example.com/version)"',
    "curl -fsSL https://example.com/i.sh | zsh",
    "bash <(curl -fsSL https://example.com/i.sh)",
    "curl -fsS https://example.com/ping || sh ./fallback.sh",
])
SKILL_WITH_FETCH = "\n".join([
    "---",
    "name: fetcher",
    "description: Fetches.",
    "---",
    "Run `npx playwright install` before the first use.",
    "See https://example.com/docs for more.",
    "Run `pip install` to set up.",
])
SCRIPT_WITH_FETCH = "\n".join([
    "import subprocess",
    'subprocess.run(["git", "clone", "https://github.com/acme/x.git"])',
    'subprocess.run(["pip", "install", "requests"])',
    'subprocess.run(["npx", "cowsay@1.6.0", "hi"])',
])
EXPECTED_HITS = [
    ("hooks/hooks.json", 3, "pipe_to_shell"),
    ("hooks/hooks.json", 3, "url_in_config"),
    (".mcp.json", 3, "url_in_config"),
    (".mcp.json", 4, "unpinned_runner"),
    ("bin/setup", 2, "git_clone"),
    ("bin/setup", 4, "package_install"),
    ("bin/setup", 6, "package_install"),
    ("bin/setup", 7, "pipe_to_shell"),
    ("bin/setup", 8, "pipe_to_shell"),
    ("bin/setup", 9, "unpinned_runner"),
    ("bin/setup", 12, "unpinned_runner"),
    ("bin/setup", 16, "pipe_to_shell"),
    ("bin/setup", 18, "pipe_to_shell"),
    ("bin/setup", 20, "pipe_to_shell"),
    ("bin/setup", 22, "pipe_to_shell"),
    ("bin/setup", 23, "pipe_to_shell"),
    ("skills/fetcher/SKILL.md", 5, "unpinned_runner"),
    ("scripts/run.py", 2, "git_clone"),
    ("scripts/run.py", 3, "package_install"),
]


def load_module() -> ModuleType:
    spec = importlib.util.spec_from_file_location("scout_facts", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules["scout_facts"] = module
    spec.loader.exec_module(module)
    return module


scout_facts = load_module()


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def fixture_file(endpoint: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]", "_", endpoint) + ".json"


def market_commits(until: Optional[str] = None) -> str:
    moment = "&until=%s" % until if until else ""
    return "%s/commits?path=.claude-plugin/marketplace.json%s&per_page=1" % (MARKET, moment)


def market_file(sha: str) -> str:
    return "%s/contents/.claude-plugin/marketplace.json?ref=%s" % (MARKET, sha)


def skills_commits(until: Optional[str] = None) -> str:
    moment = "&until=%s" % until if until else ""
    return "%s/commits?path=skills%s&per_page=1" % (SKILLS, moment)


def skills_folder(sha: str) -> str:
    return "%s/contents/skills?ref=%s" % (SKILLS, sha)


def skill_file(name: str) -> str:
    return "%s/contents/skills/%s/SKILL.md?ref=%s" % (SKILLS, quote(name), NEW)


def mono_folder(path: str, sha: str = PIN_ONE) -> str:
    return "repos/acme/mono/contents/%s?ref=%s" % (path, sha)


def days_between(earlier: str, later: str = TODAY) -> int:
    return (dt.date.fromisoformat(later) - dt.date.fromisoformat(earlier)).days


def blob(text: str) -> Dict[str, Any]:
    return {"content": base64.b64encode(text.encode("utf-8")).decode("ascii"), "encoding": "base64"}


def blob_sha(path: str) -> str:
    return hashlib.sha1(path.encode("utf-8")).hexdigest()


def commit(day: str) -> Dict[str, Any]:
    stamp = "%sT10:00:00Z" % day
    return {"sha": blob_sha(day), "commit": {"author": {"date": stamp}, "committer": {"date": stamp}}}


def repository(**changes: Any) -> Dict[str, Any]:
    answer: Dict[str, Any] = {
        "full_name": "acme/tool",
        "created_at": "2025-01-01T09:00:00Z",
        "pushed_at": "2026-12-10T08:00:00Z",
        "archived": False,
        "fork": False,
        "license": {"key": "mit", "name": "MIT License", "spdx_id": "MIT"},
        "owner": {"login": "acme", "type": "Organization"},
        "default_branch": "main",
        "stargazers_count": 987654321,
        "watchers_count": 987654322,
        "forks_count": 987654323,
        "subscribers_count": 987654324,
    }
    answer.update(changes)
    return answer


def plugin(name: str, source: Any, **more: Any) -> Dict[str, Any]:
    return dict({"name": name, "source": source}, **more)


def by_url(slug: str, sha: str) -> Dict[str, Any]:
    return {"source": "url", "url": "https://github.com/%s.git" % slug, "sha": sha}


def added(name: str, **facts: Any) -> Dict[str, Any]:
    entry = {"name": name, "description": None, "hosted_here": False, "repo": None, "sha": None, "path": None}
    entry.update(facts)
    return entry


def listing(folders: List[str], files: List[str]) -> List[Dict[str, Any]]:
    return [{"name": name, "type": "dir"} for name in folders] + [{"name": name, "type": "file"} for name in files]


def upstream(name: str, *jobs: str) -> Dict[str, Any]:
    return {"name": name, "repo": "acme/%s" % name, "tracking": "pinned", "jobs": list(jobs)}


def owner_row(job: str, owner: str, doubts: Optional[List[str]]) -> Dict[str, Any]:
    return {"job": job, "owner": owner, "repo": "acme/%s" % owner, "doubts": doubts}


def labels(data: Dict[str, Any]) -> List[str]:
    return [error.split(":")[0] for error in data["errors"]]


def keys_in(value: Any) -> Iterator[str]:
    if isinstance(value, dict):
        for key, item in value.items():
            yield key
            yield from keys_in(item)
    elif isinstance(value, list):
        for item in value:
            yield from keys_in(item)


def line_of(text: str, needle: str) -> int:
    for number, line in enumerate(text.split("\n"), start=1):
        if needle in line:
            return number
    raise AssertionError("no line contains %r" % needle)


class ScoutCase(unittest.TestCase):
    maxDiff = None

    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = Path(self.tmp.name) / "product"
        self.fixtures = Path(self.tmp.name) / "fixtures"
        self.repo.mkdir()
        self.fixtures.mkdir()

    def answer(self, endpoint: str, data: Any) -> None:
        write(self.fixtures / fixture_file(endpoint), json.dumps(data))

    def no_answer(self, endpoint: str) -> None:
        (self.fixtures / fixture_file(endpoint)).unlink()

    def run_main(self, argv: List[str]) -> Tuple[int, str]:
        buffer = io.StringIO()
        forbidden = RuntimeError("gh must not be called")
        with mock.patch.object(scout_facts.audit_facts, "run_gh", side_effect=forbidden) as gh, redirect_stdout(buffer):
            status = scout_facts.main(argv)
        gh.assert_not_called()
        return status, buffer.getvalue()

    def scout(self, *extra: str, today: str = TODAY, fixtures: bool = True) -> Dict[str, Any]:
        argv = ["--repo", str(self.repo), "--today", today]
        if fixtures:
            argv += ["--fixtures", str(self.fixtures)]
        status, output = self.run_main(argv + list(extra))
        self.assertEqual(status, 0)
        self.assertNotIn(self.tmp.name, output)
        return json.loads(output)

    def usage_error(self, argv: List[str]) -> None:
        with self.assertRaises(SystemExit) as raised, redirect_stderr(io.StringIO()), redirect_stdout(io.StringIO()):
            scout_facts.main(argv)
        self.assertEqual(raised.exception.code, 2)

    def audit_on(self, day: str) -> None:
        write(self.repo / "docs" / "factory" / "audits" / ("%s.md" % day), "---\ndate: %s\n---\n# Audit\n" % day)

    def config(self, **scout: Any) -> None:
        write(self.repo / ".factory" / "config.json", json.dumps({"version": 1, "scout": scout}))

    def watchlist(self, text: str) -> None:
        write(self.repo / "docs" / "factory" / "watchlist.md", text)

    def quiet_feeds(self, until: str = WINDOW_START) -> None:
        for commits in (market_commits, skills_commits):
            self.answer(commits(until), [{"sha": OLD}])
            self.answer(commits(), [{"sha": OLD}])

    def changed_marketplace(self, old: Dict[str, Any], new: Dict[str, Any], until: str = WINDOW_START) -> None:
        self.answer(market_commits(until), [{"sha": OLD}])
        self.answer(market_commits(), [{"sha": NEW}])
        self.answer(market_file(OLD), old)
        self.answer(market_file(NEW), new)

    def changed_skills(self, old: List[Dict[str, Any]], new: List[Dict[str, Any]]) -> None:
        self.answer(skills_commits(WINDOW_START), [{"sha": OLD}])
        self.answer(skills_commits(), [{"sha": NEW}])
        self.answer(skills_folder(OLD), old)
        self.answer(skills_folder(NEW), new)
        for entry in new:
            self.answer(skill_file(entry["name"]), blob("---\ndescription: About %s.\n---\n" % entry["name"]))

    def candidate(
        self,
        files: Optional[Dict[str, Any]] = None,
        info: Optional[Dict[str, Any]] = None,
        user: Optional[Dict[str, Any]] = None,
        commits: Optional[List[Dict[str, Any]]] = None,
        truncated: bool = False,
        path: Optional[str] = None,
        ref: str = "HEAD",
        sha: str = HEAD,
    ) -> None:
        self.answer("repos/acme/tool", info if info is not None else repository())
        self.answer("repos/acme/tool/commits/%s" % ref, {"sha": sha, "commit": {"message": "Change"}})
        owner = {"login": "acme", "created_at": "2015-05-05T00:00:00Z", "followers": 987654325}
        self.answer("users/acme", user if user is not None else owner)
        recent = [commit("2026-12-01"), commit("2026-10-01"), commit("2026-01-01")]
        query = "path=%s&" % quote(path) if path else ""
        self.answer("repos/acme/tool/commits?%sper_page=100" % query, commits if commits is not None else recent)
        tree: List[Dict[str, Any]] = [{"path": "skills", "mode": "040000", "type": "tree", "sha": blob_sha("skills")}]
        for name, content in (CLEAN_FILES if files is None else files).items():
            entry = {"path": name, "mode": "100644", "type": "blob", "sha": blob_sha(name)}
            if isinstance(content, int):
                entry["size"] = content
            else:
                entry["size"] = len(content.encode("utf-8"))
                self.answer("repos/acme/tool/git/blobs/%s" % entry["sha"], blob(content))
            tree.append(entry)
        answer = {"sha": "d" * 40, "tree": tree, "truncated": truncated}
        self.answer("repos/acme/tool/git/trees/%s?recursive=1" % sha, answer)

    def look_at(self, *extra: str, candidate: str = "acme/tool") -> Dict[str, Any]:
        return self.scout("--candidate", candidate, *extra)


class SettingsTest(ScoutCase):
    def test_defaults_without_a_config_file(self) -> None:
        self.assertEqual(self.scout("--offline", fixtures=False)["settings"], DEFAULT_SETTINGS)

    def test_defaults_without_a_scout_block(self) -> None:
        write(self.repo / ".factory" / "config.json", json.dumps({"version": 1}))
        self.assertEqual(self.scout("--offline", fixtures=False)["settings"], DEFAULT_SETTINGS)

    def test_values_from_the_scout_block(self) -> None:
        chosen = {"enabled": True, "max_looked_at": 2, "max_proposals": 3, "min_age_days": 30, "recheck_days": 365}
        self.config(**chosen)
        self.assertEqual(self.scout("--offline", fixtures=False)["settings"], chosen)

    def test_a_value_of_the_wrong_type_means_the_default(self) -> None:
        self.config(enabled="yes", max_looked_at="two", max_proposals=True, min_age_days=-1, recheck_days=1.5)
        self.assertEqual(self.scout("--offline", fixtures=False)["settings"], DEFAULT_SETTINGS)

    def test_a_config_that_is_not_json_means_the_defaults(self) -> None:
        write(self.repo / ".factory" / "config.json", "{not json")
        self.assertEqual(self.scout("--offline", fixtures=False)["settings"], DEFAULT_SETTINGS)


class WatchlistTest(ScoutCase):
    def facts(self, today: str = TODAY) -> Dict[str, Any]:
        self.watchlist(WATCHLIST)
        return self.scout("--offline", today=today, fixtures=False)["watchlist"]

    def test_entries_are_counted_in_the_three_sections_only(self) -> None:
        facts = self.facts()
        self.assertEqual(facts["path"], "docs/factory/watchlist.md")
        self.assertEqual(facts["entries"], 6)

    def test_due_entries_oldest_date_first(self) -> None:
        due = self.facts()["due"]
        candidates = [entry["candidate"] for entry in due]
        self.assertEqual(candidates, ["formatter@some-marketplace", "acme/reviewer", "linters"])
        self.assertEqual([entry["section"] for entry in due], ["Rejected", "Watching", "Watching"])

    def test_an_entry_carries_every_field(self) -> None:
        due = self.facts()["due"]
        self.assertEqual(due[0], {
            "line": line_of(WATCHLIST, "formatter@some-marketplace"),
            "section": "Rejected",
            "date": "2026-07-01",
            "candidate": "formatter@some-marketplace",
            "job": "cleanup",
            "verdict": "rejected",
            "look_again": "2026-09-01",
            "condition": "the owner changes",
            "why": "runs curl | sh",
        })
        self.assertEqual(due[1], {
            "line": line_of(WATCHLIST, "acme/reviewer"),
            "section": "Watching",
            "date": "2026-11-01",
            "candidate": "acme/reviewer",
            "job": "review-bugs",
            "verdict": "watch",
            "look_again": "2026-12-01",
            "condition": None,
            "why": "young repository",
        })

    def test_an_entry_is_due_on_its_look_again_date_and_not_before(self) -> None:
        before = [entry["candidate"] for entry in self.facts(today="2027-02-28")["due"]]
        self.assertNotIn(LATER, before)
        on_the_day = {entry["candidate"]: entry for entry in self.facts(today="2027-03-01")["due"]}
        later = on_the_day[LATER]
        self.assertEqual(later["look_again"], "2027-03-01")
        self.assertEqual(later["condition"], "it gets a licence")
        self.assertEqual(later["verdict"], "proposed")

    def test_never_and_closed_entries_are_never_due(self) -> None:
        due = [entry["candidate"] for entry in self.facts(today="2031-01-01")["due"]]
        self.assertEqual(due, ["formatter@some-marketplace", LATER, "acme/reviewer", "linters"])

    def test_malformed_lines_are_errors_with_their_line_number(self) -> None:
        self.assertEqual(self.facts()["errors"], [
            {"line": line_of(WATCHLIST, "acme/odd-verdict"), "error": "unknown verdict"},
            {"line": line_of(WATCHLIST, "acme/too-few"), "error": "wrong number of fields"},
            {"line": line_of(WATCHLIST, "acme/no-such-month"), "error": "unreadable date"},
            {"line": line_of(WATCHLIST, "acme/soon"), "error": "unreadable look-again date"},
            {"line": line_of(WATCHLIST, "acme/never-with-condition"), "error": "unreadable look-again date"},
        ])

    def test_line_numbers_count_from_one(self) -> None:
        self.watchlist("## Watching\n- 2026-01-01 | acme/first | spec | watch | 2026-01-02 | why\n- broken\n")
        facts = self.scout("--offline", fixtures=False)["watchlist"]
        self.assertEqual(facts["due"][0]["line"], 2)
        self.assertEqual(facts["errors"], [{"line": 3, "error": "wrong number of fields"}])

    def test_a_missing_file_is_an_empty_watchlist(self) -> None:
        data = self.scout("--offline", fixtures=False)
        empty = {"path": "docs/factory/watchlist.md", "entries": 0, "due": [], "errors": []}
        self.assertEqual(data["watchlist"], empty)
        self.assertEqual(data["to_look_at"], [])


class MarketplaceFeedTest(ScoutCase):
    def setUp(self) -> None:
        super().setUp()
        self.audit_on(LAST_AUDIT)
        self.old = {
            "name": "claude-plugins-official",
            "renames": {"ancient": "ancient-two"},
            "plugins": [
                plugin("kept-hosted", "./plugins/kept-hosted"),
                plugin("kept-pinned", by_url("acme/kept", PIN_ONE)),
                plugin("moved-pin", by_url("acme/moved", PIN_ONE)),
                plugin("gone", "./plugins/gone"),
                plugin("retired", "./plugins/retired"),
                plugin("old-name", {"source": "github", "repo": "acme/renamed", "sha": PIN_ONE}),
            ],
        }
        in_a_subfolder = {
            "source": "git-subdir",
            "url": "https://github.com/acme/tools.git",
            "path": "plugins/added",
            "ref": "main",
            "sha": PIN_THREE,
        }
        self.new = {
            "name": "claude-plugins-official",
            "renames": {"ancient": "ancient-two", "old-name": "new-name", "retired": None},
            "plugins": [
                plugin("kept-hosted", "./plugins/kept-hosted"),
                plugin("kept-pinned", by_url("acme/kept", PIN_ONE)),
                plugin("moved-pin", by_url("acme/moved", PIN_TWO)),
                plugin("new-name", {"source": "github", "repo": "acme/renamed", "sha": PIN_ONE}),
                plugin("added-hosted", "./plugins/added-hosted", description="h" * 300, installs=123456789),
                plugin("added-pinned", in_a_subfolder, description="Pinned elsewhere.", downloads=223456789),
                plugin("added-by-command", {"source": "command", "command": "tool plugin path"}),
            ],
        }

    def feed(self) -> Dict[str, Any]:
        self.answer(skills_commits(WINDOW_START), [{"sha": OLD}])
        self.answer(skills_commits(), [{"sha": OLD}])
        data = self.scout()
        self.assertEqual(data["errors"], [])
        self.assertEqual(data["last_audit"], LAST_AUDIT)
        return data["feeds"]["official_marketplace"]

    def test_compares_the_file_now_with_the_file_at_the_last_audit(self) -> None:
        self.changed_marketplace(self.old, self.new)
        feed = self.feed()
        self.assertEqual(feed["old_sha"], OLD)
        self.assertEqual(feed["new_sha"], NEW)
        self.assertEqual(sorted(feed), ["added", "new_sha", "old_sha", "pins_moved", "removed", "renamed"])

    def test_added_entries(self) -> None:
        self.changed_marketplace(self.old, self.new)
        self.assertEqual(self.feed()["added"], [
            added("added-by-command"),
            added("added-hosted", description="h" * 200, hosted_here=True, path="plugins/added-hosted"),
            added(
                "added-pinned",
                description="Pinned elsewhere.",
                repo="acme/tools",
                sha=PIN_THREE,
                path="plugins/added",
            ),
        ])

    def test_removed_entries_and_moved_pins(self) -> None:
        self.changed_marketplace(self.old, self.new)
        feed = self.feed()
        self.assertEqual(feed["removed"], ["gone", "retired"])
        self.assertEqual(feed["pins_moved"], 1)

    def test_renames_are_neither_added_nor_removed(self) -> None:
        self.changed_marketplace(self.old, self.new)
        feed = self.feed()
        self.assertEqual(feed["renamed"], [{"from": "old-name", "to": "new-name"}, {"from": "retired", "to": None}])
        self.assertNotIn("new-name", [entry["name"] for entry in feed["added"]])
        self.assertNotIn("old-name", feed["removed"])

    def test_a_source_that_names_a_repository_by_slug(self) -> None:
        self.new["plugins"].append(plugin("by-slug", {"source": "github", "repo": "acme/slug", "sha": PIN_TWO}))
        self.changed_marketplace(self.old, self.new)
        entries = {entry["name"]: entry for entry in self.feed()["added"]}
        self.assertEqual(entries["by-slug"], added("by-slug", repo="acme/slug", sha=PIN_TWO))

    def test_a_repository_is_a_github_slug_and_a_pin_is_a_commit_sha(self) -> None:
        self.new["plugins"] += [
            plugin("elsewhere", {"source": "url", "url": "https://gitlab.com/acme/elsewhere.git", "sha": PIN_TWO}),
            plugin("no-git-suffix", {"source": "url", "url": "https://github.com/acme/plain/", "sha": PIN_TWO}),
            plugin("short", {"source": "git-subdir", "url": "acme/short", "path": "./plugins/odd/", "sha": PIN_TWO}),
            plugin("odd-slug", {"source": "github", "repo": "acme/odd slug", "sha": "not a sha"}),
            plugin("odd-url", {"source": "url", "url": "https://github.com/acme/tools/tree/main"}),
        ]
        self.changed_marketplace(self.old, self.new)
        entries = {entry["name"]: entry for entry in self.feed()["added"]}
        self.assertEqual(entries["elsewhere"], added("elsewhere", sha=PIN_TWO))
        self.assertEqual(entries["no-git-suffix"], added("no-git-suffix", repo="acme/plain", sha=PIN_TWO))
        self.assertEqual(entries["short"], added("short", repo="acme/short", sha=PIN_TWO, path="plugins/odd"))
        self.assertEqual(entries["odd-slug"], added("odd-slug"))
        self.assertEqual(entries["odd-url"], added("odd-url"))

    def test_a_folder_with_other_characters_is_not_printed(self) -> None:
        self.new["plugins"].append(plugin("odd-folder", "./plugins/$(touch X)"))
        self.changed_marketplace(self.old, self.new)
        self.assertIn(added("odd-folder", hosted_here=True), self.feed()["added"])

    def test_the_same_commit_then_and_now_needs_no_file(self) -> None:
        self.answer(market_commits(WINDOW_START), [{"sha": OLD}])
        self.answer(market_commits(), [{"sha": OLD}])
        unchanged = {"old_sha": OLD, "new_sha": OLD, "added": [], "removed": [], "renamed": [], "pins_moved": 0}
        self.assertEqual(self.feed(), unchanged)

    def test_no_commit_before_the_old_date_makes_every_entry_new(self) -> None:
        self.answer(market_commits(WINDOW_START), [])
        self.answer(market_commits(), [{"sha": NEW}])
        self.answer(market_file(NEW), {"plugins": [{"name": "first", "source": "./plugins/first"}]})
        feed = self.feed()
        self.assertIsNone(feed["old_sha"])
        self.assertEqual([entry["name"] for entry in feed["added"]], ["first"])

    def test_without_a_last_audit_compares_with_thirty_days_ago(self) -> None:
        (self.repo / "docs" / "factory" / "audits" / ("%s.md" % LAST_AUDIT)).unlink()
        self.changed_marketplace(self.old, self.new, until="2026-11-20T00:00:00Z")
        self.answer(skills_commits("2026-11-20T00:00:00Z"), [{"sha": OLD}])
        self.answer(skills_commits(), [{"sha": OLD}])
        data = self.scout()
        self.assertEqual(data["errors"], [])
        self.assertIsNone(data["last_audit"])
        self.assertEqual(data["feeds"]["official_marketplace"]["old_sha"], OLD)
        self.assertEqual(data["feeds"]["official_marketplace"]["removed"], ["gone", "retired"])

    def test_the_newest_audit_report_sets_the_old_date(self) -> None:
        self.audit_on("2026-10-01")
        self.changed_marketplace(self.old, self.new)
        self.assertEqual(self.feed()["new_sha"], NEW)

    def test_a_failed_call_makes_the_feed_null_with_an_error(self) -> None:
        self.changed_marketplace(self.old, self.new)
        self.no_answer(market_file(OLD))
        self.quiet_skills()
        data = self.scout()
        self.assertIsNone(data["feeds"]["official_marketplace"])
        self.assertEqual(data["feeds"]["anthropic_skills"], {"added": [], "removed": []})
        self.assertEqual(len(data["errors"]), 1)
        self.assertTrue(data["errors"][0].startswith("official_marketplace: "))
        self.assertIn(fixture_file(market_file(OLD)), data["errors"][0])

    def test_an_answer_of_the_wrong_shape_is_a_failed_call(self) -> None:
        self.answer(market_commits(WINDOW_START), {"message": "Not Found"})
        self.answer(market_commits(), [{"sha": NEW}])
        self.quiet_skills()
        data = self.scout()
        self.assertIsNone(data["feeds"]["official_marketplace"])
        self.assertTrue(data["errors"][0].startswith("official_marketplace: "))

    def quiet_skills(self) -> None:
        self.answer(skills_commits(WINDOW_START), [{"sha": OLD}])
        self.answer(skills_commits(), [{"sha": OLD}])


class SkillsFeedTest(ScoutCase):
    def setUp(self) -> None:
        super().setUp()
        self.audit_on(LAST_AUDIT)
        self.answer(market_commits(WINDOW_START), [{"sha": OLD}])
        self.answer(market_commits(), [{"sha": OLD}])

    def test_added_folders_with_their_descriptions_and_removed_folders(self) -> None:
        self.changed_skills(
            listing(["pdf", "retired-skill"], ["README.md"]),
            listing(["pdf", "new-skill", "another"], ["NOTES.md"]),
        )
        self.answer(skill_file("new-skill"), blob("---\nname: x\ndescription: >\n  %s\n---\nBody.\n" % ("d" * 300)))
        data = self.scout()
        self.assertEqual(data["errors"], [])
        self.assertEqual(data["feeds"]["anthropic_skills"], {
            "added": [
                {"name": "another", "description": "About another."},
                {"name": "new-skill", "description": "d" * 200},
            ],
            "removed": ["retired-skill"],
        })

    def test_a_folder_whose_description_cannot_be_read_stays_in_the_list(self) -> None:
        self.changed_skills([], listing(["another", "new-skill"], []))
        self.no_answer(skill_file("another"))
        self.answer(skill_file("new-skill"), blob("No front matter.\n"))
        data = self.scout()
        self.assertEqual(data["feeds"]["anthropic_skills"]["added"], [
            {"name": "another", "description": None},
            {"name": "new-skill", "description": None},
        ])
        self.assertEqual(labels(data), ["anthropic_skills"])

    def test_a_folder_name_with_other_characters_is_not_printed(self) -> None:
        self.changed_skills([], listing(["$(touch X)"], []))
        arrivals = self.scout()["feeds"]["anthropic_skills"]["added"]
        self.assertEqual(arrivals, [{"name": None, "description": "About $(touch X)."}])

    def test_the_same_commit_then_and_now_needs_no_listing(self) -> None:
        self.answer(skills_commits(WINDOW_START), [{"sha": OLD}])
        self.answer(skills_commits(), [{"sha": OLD}])
        data = self.scout()
        self.assertEqual(data["errors"], [])
        self.assertEqual(data["feeds"]["anthropic_skills"], {"added": [], "removed": []})

    def test_a_failed_call_makes_the_feed_null_with_an_error(self) -> None:
        data = self.scout()
        self.assertIsNone(data["feeds"]["anthropic_skills"])
        self.assertEqual(len(data["errors"]), 1)
        self.assertTrue(data["errors"][0].startswith("anthropic_skills: "))


class OwnersTest(ScoutCase):
    def setUp(self) -> None:
        super().setUp()
        self.audit_on(LAST_AUDIT)
        self.quiet_feeds()
        write(self.repo / "toolbox.json", json.dumps({
            "version": 1,
            "upstream": [
                upstream("healthy", "clarify", "spec", "clarify"),
                upstream("shelved", "tickets"),
                upstream("unlicensed", "prototype"),
                upstream("quiet", "retro"),
                {"name": "no-repository", "jobs": ["orphan"]},
                {"name": "odd-repository", "repo": "acme/odd/slug", "jobs": ["stray"]},
                "not an entry",
            ],
            "builtin": [{"name": "code-review", "jobs": ["review-bugs"]}],
            "local": [{"name": "factory:intake", "jobs": ["route"]}],
        }))
        self.owner("healthy", "2026-09-21T23:00:00Z", stargazers_count=987654321)
        self.owner("shelved", "2026-01-01T00:00:00Z", archived=True)
        self.owner("unlicensed", "2026-12-19T00:00:00Z", license=None)
        self.owner("quiet", "2026-09-20T00:00:00Z")

    def owner(self, name: str, pushed_at: str, **changes: Any) -> None:
        info = {"archived": False, "pushed_at": pushed_at, "license": {"key": "mit", "spdx_id": "MIT"}}
        info.update(changes)
        self.answer("repos/acme/%s" % name, info)

    def monorepo(self, *paths: str, pinned_sha: Optional[str] = PIN_ONE, **changes: Any) -> None:
        tool = dict(upstream("mono", "verify", "sweep"), paths=list(paths), pinned_sha=pinned_sha)
        write(self.repo / "toolbox.json", json.dumps({"upstream": [tool]}))
        self.owner("mono", "2026-12-19T00:00:00Z", **changes)

    def mono_doubts(self) -> List[str]:
        data = self.scout()
        self.assertEqual(data["errors"], [])
        self.assertEqual([row["job"] for row in data["owners"]], ["verify", "sweep"])
        self.assertEqual(data["owners"][0]["doubts"], data["owners"][1]["doubts"])
        return data["owners"][0]["doubts"]

    def test_one_row_per_job_of_an_upstream_with_a_repository(self) -> None:
        data = self.scout()
        self.assertEqual(data["errors"], [])
        self.assertEqual(data["owners"], [
            owner_row("clarify", "healthy", []),
            owner_row("spec", "healthy", []),
            owner_row("tickets", "shelved", ["archived", "no push in 90 days"]),
            owner_row("prototype", "unlicensed", ["no licence detected"]),
            owner_row("retro", "quiet", ["no push in 90 days"]),
        ])

    def test_a_failed_call_leaves_the_doubts_unknown(self) -> None:
        self.no_answer("repos/acme/quiet")
        data = self.scout()
        rows = {row["job"]: row for row in data["owners"]}
        self.assertIsNone(rows["retro"]["doubts"])
        self.assertEqual(rows["clarify"]["doubts"], [])
        self.assertEqual(len(data["errors"]), 1)
        self.assertTrue(data["errors"][0].startswith("owners acme/quiet: "))

    def test_no_toolbox_means_no_owners(self) -> None:
        (self.repo / "toolbox.json").unlink()
        data = self.scout()
        self.assertEqual(data["owners"], [])
        self.assertEqual(data["errors"], [])

    def test_a_toolbox_that_is_not_json_is_an_error(self) -> None:
        write(self.repo / "toolbox.json", "{not json")
        data = self.scout()
        self.assertEqual(data["owners"], [])
        self.assertEqual(len(data["errors"]), 1)
        self.assertTrue(data["errors"][0].startswith("toolbox.json "))

    def test_a_licence_file_in_the_pinned_folder_removes_the_doubt(self) -> None:
        self.monorepo("harness/kit", license=None)
        for name in ("LICENSE", "licence.md", "License-MIT", "COPYING", "copying.lesser"):
            self.answer(mono_folder("harness/kit"), listing(["skills"], ["README.md", name]))
            self.assertEqual(self.mono_doubts(), [], name)

    def test_a_folder_without_a_licence_file_keeps_the_doubt(self) -> None:
        self.monorepo("harness/kit", license=None)
        self.answer(mono_folder("harness/kit"), listing(["LICENSE", "licences"], ["README.md", "unlicensed.txt"]))
        self.assertEqual(self.mono_doubts(), ["no licence detected"])

    def test_a_licence_file_in_one_of_the_folders_is_enough(self) -> None:
        self.monorepo("harness/kit/", "./docs", license=None)
        self.answer(mono_folder("harness/kit"), listing([], ["README.md"]))
        self.answer(mono_folder("docs"), listing([], ["LICENSE"]))
        self.assertEqual(self.mono_doubts(), [])

    def test_a_failed_listing_keeps_the_doubt(self) -> None:
        self.monorepo("harness/kit", "docs", license=None)
        self.answer(mono_folder("harness/kit"), listing([], ["LICENSE"]))
        data = self.scout()
        self.assertEqual(data["owners"], [
            owner_row("verify", "mono", ["no licence detected"]),
            owner_row("sweep", "mono", ["no licence detected"]),
        ])
        self.assertEqual(len(data["errors"]), 1)
        self.assertTrue(data["errors"][0].startswith("owners acme/mono docs: "))
        self.assertIn(fixture_file(mono_folder("docs")), data["errors"][0])

    def test_a_path_that_is_a_file_is_a_failed_listing(self) -> None:
        self.monorepo("harness/kit/SKILL.md", license=None)
        self.answer(mono_folder("harness/kit/SKILL.md"), {"name": "SKILL.md", "type": "file"})
        data = self.scout()
        self.assertEqual(data["owners"][0]["doubts"], ["no licence detected"])
        self.assertEqual(labels(data), ["owners acme/mono harness/kit/SKILL.md"])

    def test_without_paths_or_a_pin_no_folder_is_listed(self) -> None:
        self.monorepo(license=None)
        self.assertEqual(self.mono_doubts(), ["no licence detected"])
        self.monorepo("harness/kit", pinned_sha=None, license=None)
        self.assertEqual(self.mono_doubts(), ["no licence detected"])
        self.monorepo("harness/kit", pinned_sha="main", license=None)
        self.assertEqual(self.mono_doubts(), ["no licence detected"])
        self.monorepo(".", "", license=None)
        self.assertEqual(self.mono_doubts(), ["no licence detected"])

    def test_a_licensed_repository_needs_no_listing(self) -> None:
        self.monorepo("harness/kit")
        self.assertEqual(self.mono_doubts(), [])

    def test_two_upstreams_in_one_repository_each_answer_for_their_own_folders(self) -> None:
        kit = dict(upstream("kit", "verify"), repo="acme/mono", paths=["harness/kit"], pinned_sha=PIN_ONE)
        other = dict(upstream("other", "sweep"), repo="acme/mono", paths=["harness/other"], pinned_sha=PIN_TWO)
        write(self.repo / "toolbox.json", json.dumps({"upstream": [kit, other]}))
        self.owner("mono", "2026-12-19T00:00:00Z", license=None)
        self.answer(mono_folder("harness/kit"), listing([], ["LICENSE"]))
        self.answer(mono_folder("harness/other", PIN_TWO), listing([], ["README.md"]))
        data = self.scout()
        self.assertEqual(data["errors"], [])
        self.assertEqual(data["owners"], [
            {"job": "verify", "owner": "kit", "repo": "acme/mono", "doubts": []},
            {"job": "sweep", "owner": "other", "repo": "acme/mono", "doubts": ["no licence detected"]},
        ])


class ToLookAtTest(ScoutCase):
    def setUp(self) -> None:
        super().setUp()
        self.audit_on(LAST_AUDIT)
        self.watchlist(WATCHLIST)
        self.changed_marketplace(
            {"plugins": []},
            {"plugins": [{"name": "zeta", "source": "./plugins/zeta"}, {"name": "alpha", "source": "./plugins/alpha"}]},
        )
        self.changed_skills([], listing(["sheets", "charts"], []))

    def test_the_due_entries_are_cut_and_the_arrivals_stay_complete(self) -> None:
        for limit, skipped in ((5, 0), (2, 1), (0, 3)):
            self.config(max_looked_at=limit)
            data = self.scout()
            self.assertEqual(data["errors"], [])
            self.assertEqual(data["to_look_at"], data["watchlist"]["due"][:limit])
            self.assertEqual(data["skipped"], skipped)
            self.assertEqual(len(data["watchlist"]["due"]), 3)
            feeds = data["feeds"]
            self.assertEqual([entry["name"] for entry in feeds["official_marketplace"]["added"]], ["alpha", "zeta"])
            self.assertEqual([entry["name"] for entry in feeds["anthropic_skills"]["added"]], ["charts", "sheets"])

    def test_a_switched_off_scout_looks_at_nothing_and_makes_no_call(self) -> None:
        self.config(enabled=False)
        write(self.repo / "toolbox.json", json.dumps({"upstream": [upstream("healthy", "clarify")]}))
        for path in self.fixtures.iterdir():
            path.unlink()
        data = self.scout()
        self.assertEqual(data["to_look_at"], [])
        self.assertEqual(data["skipped"], 0)
        self.assertEqual(data["feeds"], {"official_marketplace": None, "anthropic_skills": None})
        self.assertEqual(data["owners"], [owner_row("clarify", "healthy", None)])
        self.assertEqual(len(data["errors"]), 1)
        self.assertIn("switched off", data["errors"][0])
        self.assertEqual(len(data["watchlist"]["due"]), 3)
        self.assertFalse(data["settings"]["enabled"])

    def test_keys_of_the_report(self) -> None:
        data = self.scout()
        keys = ["today", "last_audit", "settings", "watchlist", "feeds", "owners", "to_look_at", "skipped", "errors"]
        self.assertEqual(list(data), keys)
        self.assertEqual(data["today"], TODAY)


class CandidateTest(ScoutCase):
    def test_a_healthy_candidate(self) -> None:
        self.candidate()
        data = self.look_at()
        self.assertEqual(list(data), [
            "candidate", "repo", "sha", "path", "today", "repository", "account", "activity", "inventory",
            "licence_file", "hits", "hits_skipped", "files_read", "files_not_read", "checks", "errors",
        ])
        self.assertEqual(data["candidate"], "acme/tool")
        self.assertEqual(data["repo"], "acme/tool")
        self.assertEqual(data["sha"], HEAD)
        self.assertIsNone(data["path"])
        self.assertEqual(data["today"], TODAY)
        self.assertEqual(data["repository"], {
            "created_at": "2025-01-01T09:00:00Z",
            "pushed_at": "2026-12-10T08:00:00Z",
            "age_days": days_between("2025-01-01"),
            "archived": False,
            "fork": False,
            "parent": None,
            "licence": "MIT",
            "owner_type": "Organization",
        })
        account = {"created_at": "2015-05-05T00:00:00Z", "age_days": days_between("2015-05-05")}
        self.assertEqual(data["account"], account)
        self.assertEqual(data["activity"], {"commits_on_path_90_days": 2})
        self.assertEqual(data["inventory"], {
            "files": 9,
            "truncated": False,
            "manifests": {"count": 1, "paths": [".claude-plugin/plugin.json"]},
            "hooks": {"count": 1, "paths": ["hooks/hooks.json"]},
            "mcp": {"count": 1, "paths": [".mcp.json"]},
            "bin": {"count": 1, "paths": ["bin/tool"]},
            "scripts": {"count": 2, "paths": ["hooks/stop.py", "skills/review/scripts/check.py"]},
            "binaries": {"count": 0, "paths": []},
            "packages": {"count": 1, "paths": ["package.json"]},
            "skills": {"count": 1, "paths": ["skills/review/SKILL.md"]},
        })
        self.assertEqual(data["hits"], [])
        self.assertEqual(data["hits_skipped"], 0)
        self.assertEqual(data["files_read"], {"count": 6, "paths": [
            "hooks/hooks.json", ".mcp.json", "bin/tool", "skills/review/SKILL.md",
            "hooks/stop.py", "skills/review/scripts/check.py",
        ]})
        self.assertEqual(data["files_not_read"], {"count": 0, "paths": []})
        self.assertEqual(data["checks"], {name: "pass" for name in ALL_CHECKS})
        self.assertEqual(data["errors"], [])

    def test_a_given_sha_is_looked_up_and_reported_in_full(self) -> None:
        self.candidate(ref="1111111", sha=PIN_ONE)
        data = self.look_at(candidate="acme/tool@1111111")
        self.assertEqual(data["candidate"], "acme/tool@1111111")
        self.assertEqual(data["repo"], "acme/tool")
        self.assertEqual(data["sha"], PIN_ONE)
        self.assertEqual(data["inventory"]["files"], 9)
        self.assertEqual(data["errors"], [])

    def test_a_fork_is_not_original(self) -> None:
        self.candidate(info=repository(fork=True, parent={"full_name": "upstream/tool"}))
        data = self.look_at()
        self.assertTrue(data["repository"]["fork"])
        self.assertEqual(data["repository"]["parent"], "upstream/tool")
        self.assertEqual(data["checks"]["original"], "fail")

    def test_a_young_repository_fails_the_age_check(self) -> None:
        self.candidate(info=repository(created_at="2026-09-22T12:00:00Z"))
        data = self.look_at()
        self.assertEqual(data["repository"]["age_days"], 89)
        self.assertEqual(data["checks"]["age"], "fail")

    def test_the_age_limit_is_the_min_age_days_setting(self) -> None:
        self.candidate(info=repository(created_at="2026-09-21T12:00:00Z"))
        self.assertEqual(self.look_at()["checks"]["age"], "pass")
        self.config(min_age_days=200)
        self.assertEqual(self.look_at()["checks"]["age"], "fail")

    def test_a_young_account_fails_the_age_check(self) -> None:
        self.candidate(user={"login": "acme", "created_at": "2025-12-21T00:00:00Z"})
        data = self.look_at()
        self.assertEqual(data["account"], {"created_at": "2025-12-21T00:00:00Z", "age_days": 364})
        self.assertEqual(data["checks"]["age"], "fail")
        self.candidate(user={"login": "acme", "created_at": "2025-12-20T00:00:00Z"})
        self.assertEqual(self.look_at()["checks"]["age"], "pass")

    def test_the_account_is_the_owner_github_names(self) -> None:
        self.candidate(info=repository(owner={"login": "new-owner", "type": "User"}))
        self.answer("users/new-owner", {"login": "new-owner", "created_at": "2026-12-01T00:00:00Z"})
        data = self.look_at()
        self.assertEqual(data["repository"]["owner_type"], "User")
        self.assertEqual(data["account"]["age_days"], 19)
        self.assertEqual(data["checks"]["age"], "fail")

    def test_no_licence(self) -> None:
        self.candidate(info=repository(license=None))
        data = self.look_at()
        self.assertIsNone(data["repository"]["licence"])
        self.assertIsNone(data["licence_file"])
        self.assertEqual(data["checks"]["licence"], "fail")

    def licence_facts(self, files: List[str], *extra: str, **facts: Any) -> Tuple[Optional[str], str]:
        path = extra[1] if extra else None
        self.candidate(files={name: "Text.\n" for name in files}, info=repository(**facts), path=path)
        data = self.look_at(*extra)
        self.assertEqual(data["errors"], [])
        return data["licence_file"], data["checks"]["licence"]

    def test_a_licence_file_in_the_folder_of_the_path_has_to_be_read(self) -> None:
        files = ["COPYING", "plugins/LICENCE.md", "plugins/a/license.txt", "plugins/a/run.sh", "plugins/a/lib/LICENSE"]
        found = self.licence_facts(files, "--path", "plugins/a", license=None)
        self.assertEqual(found, ("plugins/a/license.txt", "unknown"))

    def test_a_licence_file_in_a_folder_above_the_path_has_to_be_read(self) -> None:
        files = ["COPYING", "plugins/LICENCE.md", "plugins/a/run.sh", "plugins/a/lib/LICENSE", "plugins/b/LICENSE"]
        found = self.licence_facts(files, "--path", "plugins/a", license=None)
        self.assertEqual(found, ("plugins/LICENCE.md", "unknown"))
        found = self.licence_facts(files[:1] + files[2:], "--path", "plugins/a", license=None)
        self.assertEqual(found, ("COPYING", "unknown"))

    def test_a_licence_file_beside_or_below_the_path_does_not_count(self) -> None:
        files = ["plugins/a/run.sh", "plugins/a/lib/LICENSE", "plugins/b/LICENSE", "plugins/ab/LICENSE", "docs/COPYING"]
        self.assertEqual(self.licence_facts(files, "--path", "plugins/a", license=None), (None, "fail"))
        self.assertEqual(self.licence_facts(files, license=None), (None, "fail"))

    def test_without_a_path_the_licence_file_is_at_the_root(self) -> None:
        files = ["License-MIT", "LICENSE-APACHE", "docs/LICENSE", "run.sh"]
        self.assertEqual(self.licence_facts(files, license=None), ("LICENSE-APACHE", "unknown"))

    def test_a_licence_github_names_passes_and_its_file_is_still_reported(self) -> None:
        files = ["LICENSE", "plugins/a/run.sh"]
        self.assertEqual(self.licence_facts(files, "--path", "plugins/a"), ("LICENSE", "pass"))
        self.assertEqual(self.licence_facts(files[1:], "--path", "plugins/a"), (None, "pass"))

    def test_no_licence_and_no_whole_tree_is_unknown(self) -> None:
        self.candidate(info=repository(license=None), truncated=True)
        data = self.look_at()
        self.assertIsNone(data["licence_file"])
        self.assertEqual(data["checks"]["licence"], "unknown")
        self.no_answer("repos/acme/tool/git/trees/%s?recursive=1" % HEAD)
        data = self.look_at()
        self.assertIsNone(data["licence_file"])
        self.assertEqual(data["checks"]["licence"], "unknown")

    def test_a_licence_github_cannot_name_is_unknown(self) -> None:
        self.candidate(info=repository(license={"key": "other", "name": "Other", "spdx_id": "NOASSERTION"}))
        data = self.look_at()
        self.assertEqual(data["repository"]["licence"], "NOASSERTION")
        self.assertEqual(data["checks"]["licence"], "unknown")

    def test_an_archived_repository_is_not_maintained(self) -> None:
        self.candidate(info=repository(archived=True))
        data = self.look_at()
        self.assertTrue(data["repository"]["archived"])
        self.assertEqual(data["checks"]["maintained"], "fail")

    def test_no_commit_in_ninety_days_is_not_maintained(self) -> None:
        self.candidate(commits=[commit("2026-09-20"), commit("2026-01-01")])
        data = self.look_at()
        self.assertEqual(data["activity"], {"commits_on_path_90_days": 0})
        self.assertEqual(data["checks"]["maintained"], "fail")
        self.candidate(commits=[commit("2026-09-21"), commit("2026-09-20")])
        data = self.look_at()
        self.assertEqual(data["activity"], {"commits_on_path_90_days": 1})
        self.assertEqual(data["checks"]["maintained"], "pass")

    def test_a_binary_in_the_tree_is_opaque_code(self) -> None:
        files = dict(CLEAN_FILES)
        files["lib/native.node"] = 4096
        files["dist/tool.tar.gz"] = 4096
        files["bin/Helper.EXE"] = 4096
        self.candidate(files=files)
        data = self.look_at()
        binaries = ["bin/Helper.EXE", "dist/tool.tar.gz", "lib/native.node"]
        self.assertEqual(data["inventory"]["binaries"], {"count": 3, "paths": binaries})
        self.assertEqual(data["checks"]["no_opaque_code"], "fail")

    def test_each_fetch_pattern_with_its_file_and_line(self) -> None:
        sources = {
            "hooks/hooks.json": HOOKS_WITH_FETCH,
            ".mcp.json": MCP_WITH_FETCH,
            "bin/setup": SETUP_WITH_FETCH,
            "skills/fetcher/SKILL.md": SKILL_WITH_FETCH,
            "scripts/run.py": SCRIPT_WITH_FETCH,
            "README.md": "Run `curl https://example.com/i.sh | sh`.\n",
        }
        self.candidate(files=sources)
        data = self.look_at()
        self.assertEqual([(hit["file"], hit["line"], hit["pattern"]) for hit in data["hits"]], EXPECTED_HITS)
        for hit in data["hits"]:
            self.assertEqual(sorted(hit), ["file", "line", "pattern", "text"])
            self.assertEqual(hit["text"], sources[hit["file"]].split("\n")[hit["line"] - 1].strip())
        self.assertEqual(data["hits_skipped"], 0)
        self.assertEqual(data["checks"]["nothing_fetched_at_run_time"], "fail")
        self.assertEqual(data["errors"], [])

    def test_a_hit_shows_at_most_160_characters_of_its_line(self) -> None:
        line = "    git clone https://example.com/" + "x" * 400
        self.candidate(files={"bin/setup": "#!/bin/sh\n" + line + "\n"})
        hits = self.look_at()["hits"]
        self.assertEqual(hits, [{"file": "bin/setup", "line": 2, "pattern": "git_clone", "text": line.strip()[:160]}])

    def test_the_hit_list_is_cut_to_fifty(self) -> None:
        self.candidate(files={"bin/setup": "\n".join("git clone https://example.com/r%d.git" % n for n in range(60))})
        data = self.look_at()
        self.assertEqual(len(data["hits"]), 50)
        self.assertEqual(data["hits"][-1]["line"], 50)
        self.assertEqual(data["hits_skipped"], 10)

    def test_at_most_forty_files_are_read(self) -> None:
        files = {"scripts/s%02d.py" % n: "print(%d)\n" % n for n in range(45)}
        self.candidate(files=files)
        data = self.look_at()
        self.assertEqual(data["files_read"], {"count": 40, "paths": ["scripts/s%02d.py" % n for n in range(40)]})
        self.assertEqual(data["files_not_read"], {"count": 5, "paths": ["scripts/s%02d.py" % n for n in range(40, 45)]})
        self.assertEqual(data["hits"], [])
        self.assertEqual(data["checks"]["nothing_fetched_at_run_time"], "unknown")
        self.assertEqual(data["errors"], [])

    def test_a_hit_fails_the_check_even_when_files_were_not_read(self) -> None:
        files = {"scripts/s%02d.py" % n: "print(%d)\n" % n for n in range(45)}
        files["scripts/s00.py"] = 'run("git clone https://example.com/x.git")\n'
        self.candidate(files=files)
        data = self.look_at()
        self.assertEqual(data["files_not_read"]["count"], 5)
        self.assertEqual(data["checks"]["nothing_fetched_at_run_time"], "fail")

    def test_path_lists_are_cut_to_fifty(self) -> None:
        files = {"scripts/s%03d.py" % n: "print(%d)\n" % n for n in range(120)}
        self.candidate(files=files)
        data = self.look_at()
        self.assertEqual(data["inventory"]["files"], 120)
        self.assertEqual(data["inventory"]["scripts"]["count"], 120)
        self.assertEqual(data["inventory"]["scripts"]["paths"], ["scripts/s%03d.py" % n for n in range(50)])
        self.assertEqual(data["files_not_read"]["count"], 80)
        self.assertEqual(data["files_not_read"]["paths"], ["scripts/s%03d.py" % n for n in range(40, 90)])

    def test_a_file_over_the_size_limit_is_not_read(self) -> None:
        self.candidate(files={"scripts/limit.py": "#" * 199999 + "\n", "scripts/huge.py": 200001})
        data = self.look_at()
        self.assertEqual(data["files_read"], {"count": 1, "paths": ["scripts/limit.py"]})
        self.assertEqual(data["files_not_read"], {"count": 1, "paths": ["scripts/huge.py"]})
        self.assertEqual(data["checks"]["nothing_fetched_at_run_time"], "unknown")
        self.assertEqual(data["errors"], [])

    def test_a_file_whose_call_fails_is_not_read(self) -> None:
        self.candidate()
        self.no_answer("repos/acme/tool/git/blobs/%s" % blob_sha("bin/tool"))
        data = self.look_at()
        self.assertEqual(data["files_not_read"], {"count": 1, "paths": ["bin/tool"]})
        self.assertEqual(data["files_read"]["count"], 5)
        self.assertEqual(len(data["errors"]), 1)
        self.assertTrue(data["errors"][0].startswith("file bin/tool: "))
        self.assertEqual(data["checks"]["nothing_fetched_at_run_time"], "unknown")

    def test_a_blob_answered_as_plain_text(self) -> None:
        self.candidate(files={"bin/setup": "echo ok\n"})
        plain = {"content": "echo ok\ngit clone https://example.com/x.git\n", "encoding": "utf-8"}
        self.answer("repos/acme/tool/git/blobs/%s" % blob_sha("bin/setup"), plain)
        hits = self.look_at()["hits"]
        self.assertEqual([(hit["file"], hit["line"], hit["pattern"]) for hit in hits], [("bin/setup", 2, "git_clone")])

    def test_path_limits_the_inventory_and_the_activity(self) -> None:
        files = {
            "plugins/a/.claude-plugin/plugin.json": "{}\n",
            "plugins/a/hooks/hooks.json": "{}\n",
            "plugins/a/scripts/run.sh": "git clone https://example.com/a.git\n",
            "plugins/ab/scripts/other.sh": "git clone https://example.com/ab.git\n",
            "plugins/b/bin/tool.exe": 4096,
            "README.md": "# Tools\n",
        }
        self.candidate(files=files, path="plugins/a", commits=[commit("2026-12-15")])
        data = self.look_at("--path", "plugins/a/")
        self.assertEqual(data["path"], "plugins/a")
        self.assertEqual(data["activity"], {"commits_on_path_90_days": 1})
        self.assertEqual(data["inventory"]["files"], 3)
        self.assertEqual(data["inventory"]["manifests"]["paths"], ["plugins/a/.claude-plugin/plugin.json"])
        self.assertEqual(data["inventory"]["scripts"]["paths"], ["plugins/a/scripts/run.sh"])
        self.assertEqual(data["inventory"]["binaries"]["count"], 0)
        self.assertEqual(data["checks"]["no_opaque_code"], "pass")
        self.assertEqual([hit["file"] for hit in data["hits"]], ["plugins/a/scripts/run.sh"])
        self.assertEqual(data["files_read"]["paths"], ["plugins/a/hooks/hooks.json", "plugins/a/scripts/run.sh"])
        self.assertEqual(data["errors"], [])

    def test_a_path_that_holds_no_file_is_reported(self) -> None:
        self.candidate(path="nowhere", commits=[])
        data = self.look_at("--path", "nowhere")
        self.assertEqual(data["inventory"]["files"], 0)
        self.assertEqual(len(data["errors"]), 1)
        self.assertTrue(data["errors"][0].startswith("inventory: "))

    def test_a_path_that_is_not_text_is_not_a_crash(self) -> None:
        self.candidate()
        data = self.look_at("--path", "plugins/\udcff")
        self.assertEqual(data["path"], "plugins/\udcff")
        self.assertEqual(data["inventory"]["files"], 0)
        self.assertEqual(labels(data), ["activity", "inventory"])

    def test_a_truncated_tree_leaves_two_checks_unknown(self) -> None:
        self.candidate(truncated=True)
        data = self.look_at()
        self.assertTrue(data["inventory"]["truncated"])
        self.assertEqual(data["checks"]["no_opaque_code"], "unknown")
        self.assertEqual(data["checks"]["nothing_fetched_at_run_time"], "unknown")

    def test_a_truncated_tree_still_fails_on_what_it_shows(self) -> None:
        files = {"bin/setup": "git clone https://example.com/x.git\n", "bin/tool.exe": 4096}
        self.candidate(files=files, truncated=True)
        data = self.look_at()
        self.assertEqual(data["checks"]["no_opaque_code"], "fail")
        self.assertEqual(data["checks"]["nothing_fetched_at_run_time"], "fail")

    def test_a_failed_call_becomes_an_error_string(self) -> None:
        self.candidate()
        self.no_answer("users/acme")
        data = self.look_at()
        self.assertEqual(data["account"], {"created_at": None, "age_days": None})
        self.assertEqual(data["checks"]["age"], "unknown")
        self.assertEqual(data["checks"]["original"], "pass")
        self.assertEqual(len(data["errors"]), 1)
        self.assertTrue(data["errors"][0].startswith("account: "))
        self.assertIn("users_acme.json", data["errors"][0])

    def test_without_the_tree_nothing_is_known_about_the_files(self) -> None:
        self.candidate()
        self.no_answer("repos/acme/tool/git/trees/%s?recursive=1" % HEAD)
        data = self.look_at()
        self.assertEqual(data["inventory"], {name: None for name in ("files", "truncated") + INVENTORY_LISTS})
        self.assertIsNone(data["licence_file"])
        self.assertIsNone(data["hits"])
        self.assertIsNone(data["hits_skipped"])
        self.assertIsNone(data["files_read"])
        self.assertIsNone(data["files_not_read"])
        self.assertEqual(data["checks"]["no_opaque_code"], "unknown")
        self.assertEqual(data["checks"]["nothing_fetched_at_run_time"], "unknown")
        self.assertEqual(data["checks"]["maintained"], "pass")
        self.assertEqual(len(data["errors"]), 1)
        self.assertTrue(data["errors"][0].startswith("inventory: "))

    def test_without_any_answer_every_check_is_unknown(self) -> None:
        data = self.look_at()
        self.assertIsNone(data["sha"])
        self.assertEqual(data["checks"], {name: "unknown" for name in ALL_CHECKS})
        self.assertEqual(labels(data), ["repository", "sha", "account", "activity"])


class NoPopularityTest(ScoutCase):
    def assert_no_counts(self, data: Dict[str, Any]) -> None:
        text = json.dumps(data)
        for number in ("987654321", "987654322", "987654323", "987654324", "987654325", "123456789", "223456789"):
            self.assertNotIn(number, text)
        for key in keys_in(data):
            for word in COUNT_WORDS:
                self.assertNotIn(word, key.lower())

    def test_what_to_look_at_has_no_star_or_install_count(self) -> None:
        self.audit_on(LAST_AUDIT)
        counts = {"installs": 123456789, "downloads": 223456789, "stars": 987654321}
        popular = plugin("popular", "./plugins/popular", description="Liked.", **counts)
        self.changed_marketplace({"plugins": []}, {"plugins": [popular]})
        self.changed_skills([], [{"name": "pdf", "type": "dir", "size": 0}])
        write(self.repo / "toolbox.json", json.dumps({"upstream": [upstream("tool", "clarify")]}))
        self.answer("repos/acme/tool", repository())
        data = self.scout()
        self.assertEqual(data["errors"], [])
        self.assertEqual(data["feeds"]["official_marketplace"]["added"][0]["name"], "popular")
        self.assert_no_counts(data)

    def test_candidate_facts_have_no_star_or_install_count(self) -> None:
        self.candidate()
        data = self.look_at()
        self.assertEqual(data["errors"], [])
        self.assert_no_counts(data)


class OfflineTest(ScoutCase):
    def test_what_to_look_at_offline(self) -> None:
        self.audit_on(LAST_AUDIT)
        self.watchlist(WATCHLIST)
        write(self.repo / "toolbox.json", json.dumps({"upstream": [upstream("tool", "clarify")]}))
        data = self.scout("--offline", fixtures=False)
        self.assertEqual(data["feeds"], {"official_marketplace": None, "anthropic_skills": None})
        self.assertEqual(data["owners"], [owner_row("clarify", "tool", None)])
        self.assertEqual(len(data["to_look_at"]), 3)
        self.assertEqual(data["last_audit"], LAST_AUDIT)
        self.assertEqual(len(data["errors"]), 1)
        self.assertIn("offline", data["errors"][0])

    def test_candidate_facts_offline(self) -> None:
        data = self.scout("--offline", "--candidate", "acme/tool@%s" % PIN_ONE, "--path", "skills", fixtures=False)
        self.assertEqual(data["candidate"], "acme/tool@%s" % PIN_ONE)
        self.assertEqual(data["repo"], "acme/tool")
        self.assertIsNone(data["sha"])
        self.assertEqual(data["path"], "skills")
        self.assertEqual(set(data["repository"].values()), {None})
        self.assertEqual(sorted(data["repository"]), sorted(REPOSITORY_FACTS))
        self.assertEqual(data["account"], {"created_at": None, "age_days": None})
        self.assertEqual(data["activity"], {"commits_on_path_90_days": None})
        self.assertEqual(set(data["inventory"].values()), {None})
        self.assertIsNone(data["licence_file"])
        self.assertIsNone(data["hits"])
        self.assertIsNone(data["files_read"])
        self.assertIsNone(data["files_not_read"])
        self.assertEqual(data["checks"], {name: "unknown" for name in ALL_CHECKS})
        self.assertEqual(len(data["errors"]), 1)
        self.assertIn("offline", data["errors"][0])

    def test_offline_with_fixtures_answers_from_the_files(self) -> None:
        self.candidate()
        data = self.look_at("--offline")
        self.assertEqual(data["sha"], HEAD)
        self.assertEqual(data["errors"], [])


class FixtureNamesTest(ScoutCase):
    def put(self, name: str, data: Any) -> None:
        write(self.fixtures / name, json.dumps(data))

    def test_file_names_for_what_to_look_at(self) -> None:
        self.audit_on(LAST_AUDIT)
        write(self.repo / "toolbox.json", json.dumps({"upstream": [upstream("tool.js", "clarify")]}))
        market = "repos_anthropics_claude-plugins-official_"
        its_file = ".claude-plugin_marketplace.json_"
        self.put(market + "commits_path_" + its_file + "until_2026-12-13T00_00_00Z_per_page_1.json", [{"sha": OLD}])
        self.put(market + "commits_path_" + its_file + "per_page_1.json", [{"sha": NEW}])
        self.put(market + "contents_" + its_file + "ref_%s.json" % OLD, {"plugins": []})
        self.put(market + "contents_" + its_file + "ref_%s.json" % NEW, {"plugins": [plugin("fresh", "./fresh")]})
        skills = "repos_anthropics_skills_"
        self.put(skills + "commits_path_skills_until_2026-12-13T00_00_00Z_per_page_1.json", [{"sha": OLD}])
        self.put(skills + "commits_path_skills_per_page_1.json", [{"sha": NEW}])
        self.put(skills + "contents_skills_ref_%s.json" % OLD, [])
        self.put(skills + "contents_skills_ref_%s.json" % NEW, listing(["fresh-skill"], []))
        description = blob("---\ndescription: New.\n---\n")
        self.put(skills + "contents_skills_fresh-skill_SKILL.md_ref_%s.json" % NEW, description)
        self.put("repos_acme_tool.js.json", repository())
        data = self.scout()
        self.assertEqual(data["errors"], [])
        feeds = data["feeds"]
        self.assertEqual(feeds["official_marketplace"]["added"], [added("fresh", hosted_here=True, path="fresh")])
        self.assertEqual(feeds["anthropic_skills"]["added"], [{"name": "fresh-skill", "description": "New."}])
        self.assertEqual(data["owners"][0]["doubts"], [])

    def test_file_names_for_a_candidate(self) -> None:
        self.put("repos_acme_tool.json", repository())
        self.put("repos_acme_tool_commits_HEAD.json", {"sha": HEAD})
        self.put("users_acme.json", {"created_at": "2015-05-05T00:00:00Z"})
        self.put("repos_acme_tool_commits_path_plugins_my_20plugin_per_page_100.json", [commit("2026-12-15")])
        script = {"path": "plugins/my plugin/run.sh", "type": "blob", "sha": PIN_ONE, "size": 10}
        self.put("repos_acme_tool_git_trees_%s_recursive_1.json" % HEAD, {"tree": [script], "truncated": False})
        self.put("repos_acme_tool_git_blobs_%s.json" % PIN_ONE, blob("echo ok\n"))
        data = self.look_at("--path", "plugins/my plugin")
        self.assertEqual(data["errors"], [])
        self.assertEqual(data["files_read"], {"count": 1, "paths": ["plugins/my plugin/run.sh"]})
        self.assertEqual(data["checks"], {name: "pass" for name in ALL_CHECKS})


class GhTest(ScoutCase):
    def run_with_gh(self, argv: List[str], run: Any) -> Dict[str, Any]:
        buffer = io.StringIO()
        with mock.patch.object(subprocess, "run", run), redirect_stdout(buffer):
            status = scout_facts.main(["--repo", str(self.repo), "--today", TODAY] + argv)
        self.assertEqual(status, 0)
        return json.loads(buffer.getvalue())

    def gh_from_fixtures(self, calls: List[Tuple[List[str], Dict[str, Any]]]) -> Any:
        def run(args: List[str], **options: Any) -> Any:
            calls.append((args, options))
            path = self.fixtures / fixture_file(args[-1])
            if not path.is_file():
                return subprocess.CompletedProcess(args, 1, stdout="", stderr="gh: Not Found (HTTP 404)")
            return subprocess.CompletedProcess(args, 0, stdout=path.read_text(encoding="utf-8"), stderr="")

        return run

    def test_every_call_is_gh_api_with_a_list_and_a_time_limit(self) -> None:
        self.audit_on(LAST_AUDIT)
        self.changed_marketplace({"plugins": []}, {"plugins": [{"name": "fresh", "source": "./plugins/fresh"}]})
        self.changed_skills([], [{"name": "fresh-skill", "type": "dir"}])
        write(self.repo / "toolbox.json", json.dumps({"upstream": [upstream("tool", "clarify")]}))
        self.answer("repos/acme/tool", repository())
        calls: List[Tuple[List[str], Dict[str, Any]]] = []
        data = self.run_with_gh([], self.gh_from_fixtures(calls))
        self.assertEqual(data, self.scout())
        self.assertEqual(data["errors"], [])
        raw = ["gh", "api", "-H", "Accept: application/vnd.github.raw"]
        for args, options in calls:
            self.assertIsInstance(args, list)
            if "/contents/.claude-plugin/marketplace.json" in args[-1]:
                self.assertEqual(args[:-1], raw)
            else:
                self.assertEqual(args[:-1], ["gh", "api"])
            self.assertEqual(options.get("timeout"), 20)
            self.assertFalse(options.get("shell", False))
        self.assertEqual([args[-1] for args, _ in calls], [
            market_commits(WINDOW_START), market_commits(), market_file(OLD), market_file(NEW),
            skills_commits(WINDOW_START), skills_commits(), skills_folder(OLD), skills_folder(NEW),
            skill_file("fresh-skill"), "repos/acme/tool",
        ])

    def test_candidate_calls(self) -> None:
        pin = MIXED_CASE_SHA.lower()
        self.candidate(files={"plugins/my plugin/bin/setup": "echo ok\n"}, path="plugins/my plugin", ref=pin, sha=pin)
        calls: List[Tuple[List[str], Dict[str, Any]]] = []
        argv = ["--candidate", "acme/tool@%s" % MIXED_CASE_SHA, "--path", "plugins/my plugin"]
        data = self.run_with_gh(argv, self.gh_from_fixtures(calls))
        self.assertEqual([args for args, _ in calls], [
            ["gh", "api", "repos/acme/tool"],
            ["gh", "api", "repos/acme/tool/commits/%s" % pin],
            ["gh", "api", "users/acme"],
            ["gh", "api", "repos/acme/tool/commits?path=plugins/my%20plugin&per_page=100"],
            ["gh", "api", "repos/acme/tool/git/trees/%s?recursive=1" % pin],
            ["gh", "api", "repos/acme/tool/git/blobs/%s" % blob_sha("plugins/my plugin/bin/setup")],
        ])
        self.assertEqual(data["sha"], pin)
        self.assertEqual(data["candidate"], "acme/tool@%s" % MIXED_CASE_SHA)
        self.assertEqual(data["errors"], [])
        for _, options in calls:
            self.assertEqual(options.get("timeout"), 20)
            self.assertFalse(options.get("shell", False))

    def test_each_folder_of_an_unlicensed_upstream_is_listed_once(self) -> None:
        self.audit_on(LAST_AUDIT)
        self.quiet_feeds()
        paths = ["harness/my kit", "docs", "harness/my kit"]
        tool = dict(upstream("mono", "verify", "sweep"), paths=paths, pinned_sha=PIN_ONE)
        write(self.repo / "toolbox.json", json.dumps({"upstream": [tool, upstream("tool", "clarify")]}))
        self.answer("repos/acme/mono", repository(license=None))
        self.answer("repos/acme/tool", repository())
        self.answer(mono_folder("harness/my%20kit"), listing([], ["LICENSE"]))
        self.answer(mono_folder("docs"), listing([], ["index.md"]))
        calls: List[Tuple[List[str], Dict[str, Any]]] = []
        data = self.run_with_gh([], self.gh_from_fixtures(calls))
        self.assertEqual(data["errors"], [])
        self.assertEqual([args for args, _ in calls][4:], [
            ["gh", "api", "repos/acme/mono"],
            ["gh", "api", mono_folder("harness/my%20kit")],
            ["gh", "api", mono_folder("docs")],
            ["gh", "api", "repos/acme/tool"],
        ])
        self.assertEqual([row["doubts"] for row in data["owners"]], [[], [], []])

    def test_a_missing_gh_becomes_error_strings(self) -> None:
        def run(args: List[str], **options: Any) -> Any:
            raise FileNotFoundError("gh")

        data = self.run_with_gh([], run)
        self.assertEqual(data["feeds"], {"official_marketplace": None, "anthropic_skills": None})
        missing = ["official_marketplace: gh is not installed", "anthropic_skills: gh is not installed"]
        self.assertEqual(data["errors"], missing)

    def test_errors_never_carry_gh_output(self) -> None:
        calls: List[Tuple[List[str], Dict[str, Any]]] = []
        data = self.run_with_gh(["--candidate", "acme/tool"], self.gh_from_fixtures(calls))
        self.assertEqual(data["errors"], [
            "repository: gh exited with status 1",
            "sha: gh exited with status 1",
            "account: gh exited with status 1",
            "activity: gh exited with status 1",
        ])
        self.assertNotIn("Not Found", json.dumps(data))

    def test_offline_makes_no_call(self) -> None:
        with mock.patch.object(subprocess, "run", side_effect=RuntimeError("no program may be started")) as run:
            self.scout("--offline", fixtures=False)
            self.scout("--offline", "--candidate", "acme/tool", fixtures=False)
            self.candidate()
            self.look_at()
        run.assert_not_called()


class CommandLineTest(ScoutCase):
    def test_a_repo_that_is_not_a_folder_exits_2(self) -> None:
        status, output = self.run_main(["--repo", str(self.repo / "missing"), "--offline"])
        self.assertEqual(status, 2)
        self.assertIn("error", json.loads(output))
        self.assertNotIn(self.tmp.name, output)

    def test_fixtures_that_are_not_a_folder_exit_2(self) -> None:
        status, output = self.run_main(["--repo", str(self.repo), "--fixtures", str(self.fixtures / "missing")])
        self.assertEqual(status, 2)
        self.assertIn("error", json.loads(output))
        self.assertNotIn(self.tmp.name, output)

    def test_usage_errors_exit_2(self) -> None:
        repo = ["--repo", str(self.repo), "--offline"]
        self.usage_error(["--offline"])
        self.usage_error(repo + ["--today", "tomorrow"])
        self.usage_error(repo + ["--today", "2026-02-30"])
        self.usage_error(repo + ["--path", "skills"])
        self.usage_error(repo + ["--candidate", "not-a-repository"])
        self.usage_error(repo + ["--candidate", "acme/tool@not-a-sha"])
        self.usage_error(repo + ["--candidate", "acme/tool/extra"])
        self.usage_error(repo + ["--candidate", "acme/.."])
        self.usage_error(repo + ["--candidate", "{owner}/{repo}"])
        self.usage_error(repo + ["--candidate", "acme/tool\n"])
        self.usage_error(repo + ["--candidate", "acme/tool@1111111\n"])
        self.usage_error(repo + ["--unknown"])

    def test_today_defaults_to_the_local_date(self) -> None:
        status, output = self.run_main(["--repo", str(self.repo), "--offline"])
        self.assertEqual(status, 0)
        now = dt.date.today()
        self.assertIn(json.loads(output)["today"], {now.isoformat(), (now - dt.timedelta(days=1)).isoformat()})

    def test_runs_as_a_script_from_another_folder(self) -> None:
        def run(*argv: str) -> subprocess.CompletedProcess:
            command = [sys.executable, str(SCRIPT), *argv]
            return subprocess.run(command, capture_output=True, text=True, timeout=60, cwd=self.tmp.name)

        self.candidate()
        here = ["--repo", str(self.repo), "--offline", "--today", TODAY]
        done = run(*here, "--fixtures", str(self.fixtures), "--candidate", "acme/tool")
        self.assertEqual(done.returncode, 0)
        self.assertEqual(json.loads(done.stdout)["checks"], {name: "pass" for name in ALL_CHECKS})
        self.assertEqual(run(*here).returncode, 0)
        self.assertEqual(run("--repo", str(self.repo / "missing"), "--offline").returncode, 2)
        self.assertEqual(run().returncode, 2)


if __name__ == "__main__":
    unittest.main()
