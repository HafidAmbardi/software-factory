from __future__ import annotations

import datetime as dt
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from types import ModuleType
from typing import Any, Dict, List
from unittest import mock

SCRIPT = Path(__file__).resolve().parents[1] / "plugins" / "factory" / "skills" / "audit" / "scripts" / "audit_facts.py"
PINNED_LOCAL = "1" * 40
PINNED_MATCHING = "2" * 40
PINNED_SCANNER = "4" * 40
HEAD = "3" * 40


def load_module() -> ModuleType:
    spec = importlib.util.spec_from_file_location("audit_facts", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules["audit_facts"] = module
    spec.loader.exec_module(module)
    return module


audit_facts = load_module()


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def skill_text(name: str, description: str, extra: str = "", body_lines: int = 3) -> str:
    body = "\n".join("line %d" % i for i in range(body_lines))
    return "---\nname: %s\ndescription: \"%s\"\n%s---\n%s\n" % (name, description, extra, body)


def build_fixture(root: Path) -> None:
    toolbox = {
        "version": 1,
        "upstream": [
            {
                "name": "local-pinned",
                "repo": "owner/local",
                "tracking": "pinned",
                "pinned_sha": PINNED_LOCAL,
                "paths": ["skills/a"],
                "license": "MIT",
                "jobs": ["clarify"],
            },
            {
                "name": "matching-pinned",
                "repo": "owner/matching",
                "tracking": "pinned",
                "pinned_sha": PINNED_MATCHING,
                "paths": ["skills"],
                "license": "MIT",
                "jobs": ["spec"],
            },
            {
                "name": "playbook-scanner",
                "repo": "owner/scanner",
                "tracking": "playbook",
                "pinned_sha": PINNED_SCANNER,
                "paths": ["README.md"],
                "license": "MIT",
                "jobs": ["secret-scan"],
            },
        ],
        "builtin": [{"name": "code-review", "jobs": ["review-bugs", "clarify"]}],
        "local": [{"name": "factory:intake", "jobs": ["route"]}],
    }
    write(root / "toolbox.json", json.dumps(toolbox))
    marketplace = {
        "name": "m",
        "owner": {"name": "o"},
        "plugins": [
            {"name": "factory", "source": "./plugins/factory"},
            {
                "name": "local-pinned",
                "source": {"source": "git-subdir", "url": "https://github.com/owner/local.git", "path": "skills/a", "sha": "9" * 40},
            },
            {"name": "matching-pinned", "source": {"source": "github", "repo": "owner/matching", "sha": PINNED_MATCHING}},
        ],
    }
    write(root / ".claude-plugin" / "marketplace.json", json.dumps(marketplace))
    skills = root / "plugins" / "factory" / "skills"
    write(skills / "intake" / "SKILL.md", skill_text("intake", "Routes requests.", body_lines=5))
    write(skills / "audit" / "SKILL.md", skill_text("audit", "Audits.", "disable-model-invocation: true\n"))
    write(skills / "long" / "SKILL.md", skill_text("long", "x" * 1600))
    write(root / "plugins" / "factory" / "evals" / "intake-routes-bug" / "prompt.md", "prompt\n")
    write(root / "AGENTS.md", "\n".join("rule %d" % i for i in range(200)) + "\n")
    write(root / "CLAUDE.md", "@AGENTS.md\n")
    write(root / "docs" / "existing.md", "# Existing\n")
    write(
        root / "docs" / "guide.md",
        "\n".join([
            "# Guide",
            "See [existing](existing.md) and [missing](missing.md).",
            "Web [site](https://example.com) and [anchor](#top) and [part](existing.md#part).",
            "Run `/factory:intake` or `/factory:nosuchskill`.",
            "",
        ]),
    )
    write(root / "reports" / "r.md", "[gone](nowhere.md)\n")
    write(root / "research_notes" / "n.md", "[gone](nowhere.md)\n")
    write(root / "plugins" / "factory" / "skills" / "setup" / "templates" / "t.md", "[gone](nowhere.md)\n")
    write(root / ".factory" / "config.json", json.dumps({"version": 1, "bogus": 1, "trust_level": "high"}))


def fake_gh(args: List[str]) -> Any:
    target = args[-1]
    if target in ("repos/owner/local", "repos/owner/matching", "repos/owner/scanner"):
        return {"default_branch": "main"}
    if target.endswith("/commits/main"):
        return {"sha": HEAD}
    if "/compare/" in target:
        return {
            "ahead_by": 7,
            "files": [{"filename": "skills/a/SKILL.md"}, {"filename": "README.md"}, {"filename": "skills/ab/x.md"}],
        }
    if target.endswith("/license"):
        return {"license": {"spdx_id": "Apache-2.0" if "local" in target else "MIT"}}
    raise AssertionError("unexpected gh call: %r" % (args,))


def forbidden_gh(args: List[str]) -> Any:
    raise AssertionError("gh must not be called offline")


class HasEvalsTest(unittest.TestCase):
    def test_case_folder_must_belong_to_the_skill(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            plugin = Path(tmp)
            (plugin / "evals" / "auditor-basic").mkdir(parents=True)
            (plugin / "evals" / "intake-fast").mkdir(parents=True)
            (plugin / "evals" / "improve").mkdir(parents=True)
            self.assertFalse(audit_facts.has_evals(plugin, "audit"))
            self.assertTrue(audit_facts.has_evals(plugin, "intake"))
            self.assertTrue(audit_facts.has_evals(plugin, "improve"))


class InstalledVersionTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.scratch = Path(self.tmp.name)
        self.on_path = self.scratch / "bin" / "claude"
        self.running = self.fake_claude(self.scratch / "running", "2.0.2")

    def fake_claude(self, path: Path, version: str) -> Path:
        write(path, "#!/bin/sh\necho '%s (Claude Code)'\n" % version)
        path.chmod(0o755)
        return path

    def version(self, running: Path, claude_bin: Any = None) -> Any:
        environment = {"PATH": str(self.on_path.parent), "CLAUDE_CODE_EXECPATH": str(running)}
        with mock.patch.dict(os.environ, environment, clear=True):
            report = audit_facts.build_report(self.scratch, True, claude_bin, gh=forbidden_gh)
        return report["claude_code"]["installed_version"]

    def test_is_that_of_the_running_session_when_no_claude_is_on_the_path(self) -> None:
        self.assertEqual(self.version(self.running), "2.0.2")

    def test_the_running_claude_code_wins_over_the_path(self) -> None:
        self.fake_claude(self.on_path, "2.0.1")
        self.assertEqual(self.version(self.running), "2.0.2")

    def test_a_running_claude_code_that_cannot_run_falls_through_to_the_path(self) -> None:
        self.fake_claude(self.on_path, "2.0.1")
        not_executable = self.scratch / "plain-file"
        write(not_executable, "#!/bin/sh\necho '2.0.3 (Claude Code)'\n")
        for stale in (self.scratch / "gone", not_executable, self.scratch):
            with self.subTest(stale=stale.name):
                self.assertEqual(self.version(stale), "2.0.1")

    def test_nothing_stands_in_for_a_given_command_that_cannot_run(self) -> None:
        self.fake_claude(self.on_path, "2.0.1")
        self.assertIsNone(self.version(self.running, str(self.scratch / "gone")))


class AuditFactsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "fixture-repo"
        self.root.mkdir()
        build_fixture(self.root)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def report(self, offline: bool = True, gh: Any = None) -> Dict[str, Any]:
        return audit_facts.build_report(self.root, offline, str(self.root / "no-claude"), gh=gh or forbidden_gh)

    def test_repo_is_directory_name(self) -> None:
        report = self.report()
        self.assertEqual(report["repo"], "fixture-repo")
        self.assertIsNone(report["claude_code"]["installed_version"])

    def test_duplicate_job(self) -> None:
        duplicates = self.report()["jobs"]["duplicates"]
        self.assertEqual(duplicates, [{"job": "clarify", "tools": ["local-pinned", "code-review"]}])

    def test_skills(self) -> None:
        report = self.report()
        skills = {s["name"]: s for s in report["skills"]}
        self.assertEqual(set(skills), {"intake", "audit", "long"})
        self.assertTrue(skills["intake"]["has_evals"])
        self.assertFalse(skills["audit"]["has_evals"])
        self.assertFalse(skills["audit"]["model_invocable"])
        self.assertTrue(skills["intake"]["model_invocable"])
        self.assertEqual(skills["intake"]["body_lines"], 5)
        self.assertEqual(skills["intake"]["path"], "plugins/factory/skills/intake/SKILL.md")
        self.assertEqual(skills["long"]["description_chars"], 1600)
        self.assertEqual(report["description_budget"], {"limit_per_skill": 1536, "over_limit": ["long"]})

    def test_instructions(self) -> None:
        entries = {e["path"]: e for e in self.report()["instructions"]}
        self.assertEqual(entries["AGENTS.md"]["lines"], 200)
        self.assertTrue(entries["AGENTS.md"]["over_budget"])
        self.assertFalse(entries["CLAUDE.md"]["over_budget"])

    def test_dead_references(self) -> None:
        dead = self.report()["dead_references"]
        self.assertIn({"file": "docs/guide.md", "line": 2, "target": "missing.md"}, dead)
        self.assertIn({"file": "docs/guide.md", "line": 4, "target": "/factory:nosuchskill"}, dead)
        targets = [d["target"] for d in dead]
        self.assertNotIn("existing.md", targets)
        self.assertNotIn("/factory:intake", targets)
        self.assertNotIn("https://example.com", targets)
        self.assertNotIn("#top", targets)
        self.assertNotIn("existing.md#part", targets)
        files = {d["file"] for d in dead}
        self.assertEqual(files, {"docs/guide.md"})

    def test_dead_references_ignore_agent_worktrees_but_not_the_rest_of_the_claude_folder(self) -> None:
        link = "[x](missing.md)\n"
        write(self.root / ".claude" / "worktrees" / "agent-1" / "docs" / "other.md", link)
        write(self.root / ".claude" / "rules" / "ui.md", link)
        files = {d["file"] for d in self.report()["dead_references"]}
        self.assertEqual(files, {"docs/guide.md", ".claude/rules/ui.md"})

    def test_dead_references_ignore_files_that_git_ignores(self) -> None:
        subprocess.run(["git", "init", "-q", str(self.root)], check=True, timeout=30)
        write(self.root / ".gitignore", "drafts/\n")
        write(self.root / "drafts" / "idea.md", "[x](missing.md)\n")
        write(self.root / "docs" / "new.md", "[x](missing.md)\n")
        files = {d["file"] for d in self.report()["dead_references"]}
        self.assertEqual(files, {"docs/guide.md", "docs/new.md"})

    def test_the_address_of_a_page_is_not_a_missing_file(self) -> None:
        write(self.root / "docs" / "site.md", "[x](/terms#licence)\n[y](/docs/api)\n[z](/docs/missing.md)\n")
        dead = [d["target"] for d in self.report()["dead_references"] if d["file"] == "docs/site.md"]
        self.assertEqual(dead, ["/docs/missing.md"])

    def test_a_product_repository_may_name_the_skills_it_does_not_hold(self) -> None:
        shutil.rmtree(self.root / "plugins")
        self.assertNotIn("/factory:nosuchskill", [d["target"] for d in self.report()["dead_references"]])

    def test_the_configuration_that_setup_writes_is_known(self) -> None:
        template = SCRIPT.parents[2] / "setup" / "templates" / ".factory" / "config.json"
        write(self.root / ".factory" / "config.json", template.read_text(encoding="utf-8"))
        self.assertEqual(self.report()["config"]["errors"], [])

    def test_no_audit_is_overdue(self) -> None:
        report = self.report()
        self.assertIsNone(report["last_audit"])
        self.assertIsNone(report["days_since_last_audit"])
        self.assertTrue(report["overdue"]["audit"])
        self.assertTrue(report["overdue"]["improve"])

    def test_fresh_audit_parsed(self) -> None:
        today = dt.date.today().isoformat()
        write(self.root / "docs" / "factory" / "audits" / "2020-01-01.md", "---\ndate: 2020-01-01\n---\n")
        write(
            self.root / "docs" / "factory" / "audits" / ("%s.md" % today),
            "---\ndate: %s\nclaude_code_version: 2.1.345\nupstream_shas: a=%s, b=%s\nfindings: 3\n---\n# Audit\n"
            % (today, "a" * 40, "b" * 40),
        )
        write(
            self.root / "docs" / "factory" / "experiments" / "0001-x.md",
            "---\nid: 0001\nopened: %s\n---\n" % today,
        )
        report = self.report()
        audit = report["last_audit"]
        self.assertEqual(audit["file"], "docs/factory/audits/%s.md" % today)
        self.assertEqual(audit["date"], today)
        self.assertEqual(audit["claude_code_version"], "2.1.345")
        self.assertEqual(audit["upstream_shas"], {"a": "a" * 40, "b": "b" * 40})
        self.assertEqual(report["days_since_last_audit"], 0)
        self.assertFalse(report["overdue"]["audit"])
        self.assertFalse(report["overdue"]["improve"])

    def test_second_audit_of_a_day_is_the_newer_one(self) -> None:
        for name in ("2026-03-01.md", "2026-03-01b.md"):
            write(self.root / "docs" / "factory" / "audits" / name, "---\ndate: 2026-03-01\n---\n")
        self.assertEqual(self.report()["last_audit"]["file"], "docs/factory/audits/2026-03-01b.md")

    def test_config_errors(self) -> None:
        config = self.report()["config"]
        self.assertTrue(config["present"])
        self.assertIn("unknown key: bogus", config["errors"])
        self.assertTrue(any("trust_level" in e and "wrong type" in e for e in config["errors"]))

    def test_offline_upstreams_make_no_call(self) -> None:
        with mock.patch.object(audit_facts, "run_gh", forbidden_gh):
            report = audit_facts.build_report(self.root, True, str(self.root / "no-claude"))
        upstreams = {u["name"]: u for u in report["upstreams"]}
        local = upstreams["local-pinned"]
        self.assertIsNone(local["head_sha"])
        self.assertIsNone(local["behind"])
        self.assertEqual(local["marketplace_pin"], "9" * 40)
        self.assertTrue(local["pin_mismatch"])
        self.assertEqual(upstreams["matching-pinned"]["marketplace_pin"], PINNED_MATCHING)
        self.assertIs(upstreams["matching-pinned"]["pin_mismatch"], False)

    def test_offline_command_line(self) -> None:
        buffer = io.StringIO()
        with mock.patch.object(audit_facts, "run_gh", forbidden_gh), redirect_stdout(buffer):
            status = audit_facts.main(["--repo", str(self.root), "--offline", "--claude-bin", str(self.root / "no-claude")])
        self.assertEqual(status, 0)
        output = buffer.getvalue()
        data = json.loads(output)
        self.assertEqual(data["repo"], "fixture-repo")
        self.assertNotIn(self.tmp.name, output)

    def test_online_upstreams(self) -> None:
        with mock.patch.object(audit_facts, "run_gh", fake_gh):
            report = audit_facts.build_report(self.root, False, str(self.root / "no-claude"))
        upstreams = {u["name"]: u for u in report["upstreams"]}
        local = upstreams["local-pinned"]
        self.assertEqual(local["head_sha"], HEAD)
        self.assertEqual(local["behind"], 7)
        self.assertEqual(local["changed_paths"], ["skills/a/SKILL.md"])
        self.assertEqual(local["license_now"], "Apache-2.0")
        self.assertTrue(local["license_changed"])
        self.assertEqual(local["marketplace_pin"], "9" * 40)
        self.assertTrue(local["pin_mismatch"])
        self.assertIsNone(local["error"])
        matching = upstreams["matching-pinned"]
        self.assertEqual(matching["marketplace_pin"], PINNED_MATCHING)
        self.assertFalse(matching["pin_mismatch"])
        self.assertEqual(matching["changed_paths"], ["skills/a/SKILL.md", "skills/ab/x.md"])
        self.assertFalse(matching["license_changed"])

    def test_a_tool_that_a_playbook_names_has_no_marketplace_pin(self) -> None:
        for offline, gh, behind, changed in ((True, forbidden_gh, None, None), (False, fake_gh, 7, ["README.md"])):
            with self.subTest(offline=offline), mock.patch.object(audit_facts, "run_gh", gh):
                report = audit_facts.build_report(self.root, offline, str(self.root / "no-claude"))
                scanner = {u["name"]: u for u in report["upstreams"]}["playbook-scanner"]
                self.assertIsNone(scanner["error"])
                self.assertIsNone(scanner["marketplace_pin"])
                self.assertIsNone(scanner["pin_mismatch"])
                self.assertEqual((scanner["behind"], scanner["changed_paths"]), (behind, changed))

    def test_a_cut_list_of_changed_files_is_an_error(self) -> None:
        for changed, expected in ((299, None), (300, "GitHub names only the first 300 changed files")):
            def many_files(args: List[str]) -> Any:
                if "/compare/" in args[-1]:
                    return {"ahead_by": 7, "files": [{"filename": "docs/%d.md" % n} for n in range(changed)]}
                return fake_gh(args)

            with self.subTest(changed=changed), mock.patch.object(audit_facts, "run_gh", many_files):
                report = audit_facts.build_report(self.root, False, str(self.root / "no-claude"))
                scanner = {u["name"]: u for u in report["upstreams"]}["playbook-scanner"]
                self.assertEqual(scanner["changed_paths"], [])
                if expected:
                    self.assertIn(expected, scanner["error"] or "")
                else:
                    self.assertIsNone(scanner["error"])

    def test_an_unknown_tracking_value_is_an_error(self) -> None:
        toolbox = json.loads((self.root / "toolbox.json").read_text(encoding="utf-8"))
        toolbox["upstream"][0]["tracking"] = "playbok"
        write(self.root / "toolbox.json", json.dumps(toolbox))
        report = audit_facts.build_report(self.root, True, str(self.root / "no-claude"))
        self.assertEqual(report["upstreams"][0]["error"], "unknown tracking value")
        self.assertTrue(report["upstreams"][0]["pin_mismatch"])

    def test_gh_failure_becomes_error(self) -> None:
        def failing(args: List[str]) -> Any:
            raise audit_facts._GhError("gh is not installed")

        with mock.patch.object(audit_facts, "run_gh", failing):
            report = audit_facts.build_report(self.root, False, str(self.root / "no-claude"))
        for entry in report["upstreams"]:
            self.assertIn("gh is not installed", entry["error"])
            self.assertIsNone(entry["head_sha"])


class SkillHashTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / "repo"
        self.skill = self.fill(self.root / "plugins" / "one" / "skills" / "alpha")

    def fill(self, folder: Path) -> Path:
        write(folder / "SKILL.md", skill_text("alpha", "Does one thing."))
        write(folder / "scripts" / "run.py", "print(1)\n")
        write(folder / "templates" / ".github" / "flow.yml", "on: push\n")
        return folder

    def hashes(self) -> List[str]:
        report = audit_facts.build_report(self.root, True, str(self.root / "no-claude"), gh=forbidden_gh)
        return [skill["hash"] for skill in report["skills"]]

    def test_changes_with_each_name_and_each_byte_in_the_folder(self) -> None:
        script = self.skill / "scripts" / "run.py"
        changes = {
            "another description": lambda: write(self.skill / "SKILL.md", skill_text("alpha", "Does two things.")),
            "another script": lambda: write(script, "print(2)\n"),
            "another file name": lambda: script.rename(script.with_name("start.py")),
            "another file in a dotted folder": lambda: write(self.skill / "templates" / ".github" / "flow.yml", "on: x\n"),
            "an empty file more": lambda: write(self.skill / "notes.md", ""),
        }
        seen = self.hashes()
        self.assertRegex(seen[0], r"^[0-9a-f]{64}$")
        for name, change in changes.items():
            with self.subTest(change=name):
                change()
                found = self.hashes()
                self.assertEqual(len(found), 1)
                self.assertNotIn(found[0], seen)
                seen += found

    def test_caches_and_hidden_files_are_left_out(self) -> None:
        before = self.hashes()
        write(self.skill / ".DS_Store", "x")
        write(self.skill / "scripts" / "run.pyc", "x")
        write(self.skill / "scripts" / "__pycache__" / "run.txt", "x")
        self.assertEqual(self.hashes(), before)

    def test_every_skill_has_one_that_does_not_depend_on_its_place(self) -> None:
        self.fill(self.root / ".claude" / "skills" / "beta")
        found = self.hashes()
        self.assertEqual(len(found), 2)
        self.assertEqual(found[0], found[1])

    def test_a_file_that_cannot_be_read_does_not_stop_the_script(self) -> None:
        (self.skill / "gone.md").symlink_to("nowhere.md")
        locked = self.skill / "locked.md"
        write(locked, "x")
        locked.chmod(0)
        self.assertEqual(len(self.hashes()), 1)


ROUTING_SOURCE = (
    '"""Doc."""\n'
    "from __future__ import annotations\n\n"
    "ROUTING_NOTE = (\n"
    '    "abcde "\n'
    '    "fghij"\n'
    ")\n\n\n"
    "def helper() -> None:\n"
    '    ROUTING_NOTE = "ignored because it is not at module level"\n'
)
ROUTING_LENGTH = len("abcde fghij")
ALPHA_DESCRIPTION = "Reviews pull requests for security problems and risky changes."
BETA_DESCRIPTION = "Reviews pull requests for security problems and slow changes."
GAMMA_DESCRIPTION = "Plans database migrations for security problems carefully."


def plugin_manifest(root: Path, folder: str) -> None:
    write(root / "plugins" / folder / ".claude-plugin" / "plugin.json", json.dumps({"name": folder}))


def build_budget_fixture(root: Path, config: Any = None) -> None:
    plugin_manifest(root, "one")
    plugin_manifest(root, "two")
    skills_one = root / "plugins" / "one" / "skills"
    write(skills_one / "alpha" / "SKILL.md", skill_text("alpha", ALPHA_DESCRIPTION, "when_to_use: \"wtu\"\n"))
    write(skills_one / "gamma" / "SKILL.md", skill_text("gamma", GAMMA_DESCRIPTION))
    write(skills_one / "quiet" / "SKILL.md", skill_text("quiet", "x" * 900, "disable-model-invocation: true\n"))
    write(root / "plugins" / "two" / "skills" / "beta" / "SKILL.md", skill_text("beta", BETA_DESCRIPTION))
    write(root / "plugins" / "one" / "hooks" / "hook_context.py", ROUTING_SOURCE)
    write(root / "plugins" / "two" / "hooks" / "hook_context.py", "OTHER = 'x'\n")
    write(root / "plugins" / "nomanifest" / "skills" / "zeta" / "SKILL.md", skill_text("zeta", ALPHA_DESCRIPTION))
    write(root / "AGENTS.md", "0123456789\n")
    write(root / "CLAUDE.md", "@AGENTS.md\n")
    if config is not None:
        write(root / ".factory" / "config.json", json.dumps(config))


def listed_characters(*skills: Any) -> int:
    return sum(len(name) + len(description) + len(extra) for name, description, extra in skills)


def git(root: Path, *args: str) -> None:
    env = dict(os.environ)
    env.update({
        "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
        "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com",
    })
    subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True, env=env, timeout=30)


class PromptBudgetTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "repo"
        self.root.mkdir()

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def budget(self, config: Any = None) -> Dict[str, Any]:
        build_budget_fixture(self.root, config)
        return audit_facts.build_report(self.root, True, str(self.root / "no-claude"), gh=forbidden_gh)["prompt_budget"]

    def test_a_file_and_the_file_it_imports_count_with_all_their_text(self) -> None:
        self.assertEqual(
            self.budget()["instruction_characters"],
            [{"path": "CLAUDE.md", "characters": 11}, {"path": "AGENTS.md", "characters": 11}],
        )

    def test_listed_skips_user_only_skills_and_plugins_without_manifest(self) -> None:
        budget = self.budget()
        self.assertEqual(budget["listed"], [
            {"plugin": "one", "skills": 2, "characters": listed_characters(
                ("alpha", ALPHA_DESCRIPTION, "wtu"), ("gamma", GAMMA_DESCRIPTION, ""))},
            {"plugin": "two", "skills": 1, "characters": listed_characters(("beta", BETA_DESCRIPTION, ""))},
        ])

    def test_hook_note_follows_routing_reminder(self) -> None:
        cases = [
            (None, 0, 0),
            ({"version": 1}, 0, ROUTING_LENGTH),
            ({"routing": {"reminder": "prompt"}}, ROUTING_LENGTH, 0),
            ({"routing": {"reminder": "session"}}, 0, ROUTING_LENGTH),
            ({"routing": {"reminder": "off"}}, 0, 0),
        ]
        for config, per_prompt, session in cases:
            with self.subTest(config=config):
                config_path = self.root / ".factory" / "config.json"
                if config_path.exists():
                    config_path.unlink()
                budget = self.budget(config)
                self.assertEqual(
                    budget["hook_notes"],
                    [{"plugin": "one", "per_prompt_characters": per_prompt, "session_start_characters": session}],
                )
                self.assertEqual(budget["per_prompt_characters"], per_prompt)
                listed = sum(entry["characters"] for entry in budget["listed"])
                self.assertEqual(budget["session_start_characters"], 11 + 11 + listed + session)

    def test_similar_descriptions(self) -> None:
        budget = self.budget()
        self.assertEqual(budget["similar_descriptions"], [{"skills": ["alpha", "beta"], "overlap": 0.8}])

    def test_default_limits_and_per_prompt_sentence(self) -> None:
        budget = self.budget({"routing": {"reminder": "prompt"}})
        self.assertEqual(
            budget["limits"],
            {"session_start_characters": 5400, "description_characters": 350, "listed_skills": 5},
        )
        self.assertEqual(budget["over"], [
            "The routing note adds %d characters to every prompt; the target is 0." % ROUTING_LENGTH,
        ])

    def test_nothing_over(self) -> None:
        budget = self.budget({"routing": {"reminder": "off"}})
        self.assertEqual(budget["over"], [])

    def test_every_over_sentence_with_overridden_limits(self) -> None:
        config = {
            "routing": {"reminder": "session"},
            "budget": {"session_start_characters": 100, "description_characters": 62, "listed_skills": 1},
        }
        budget = self.budget(config)
        self.assertEqual(
            budget["limits"],
            {"session_start_characters": 100, "description_characters": 62, "listed_skills": 1},
        )
        total = budget["session_start_characters"]
        self.assertEqual(budget["over"], [
            "Session-start text is %d characters, over the limit of 100." % total,
            "The description of skill alpha is %d characters, over the limit of 62."
            % (len(ALPHA_DESCRIPTION) + 3),
            "Plugin one lists 2 model-invocable skills, over the limit of 1.",
        ])

    def test_config_validation_of_new_blocks(self) -> None:
        config = {
            "budget": {"session_start_characters": "big", "listed_skills": 3, "extra": 1},
            "scout": {
                "enabled": "yes", "max_looked_at": 5, "max_proposals": 1, "min_age_days": 2,
                "recheck_days": 7, "extra": 1,
            },
            "sweep": {
                "writes": "issues", "max_items": "many", "stale_days": 3, "trusted_logins": [],
                "host": "github.com", "extra": 1,
            },
        }
        build_budget_fixture(self.root, config)
        report = audit_facts.build_report(self.root, True, None, gh=forbidden_gh)
        errors = report["config"]["errors"]
        self.assertEqual(sorted(errors), sorted([
            "wrong type: budget.session_start_characters should be a integer",
            "unknown key: budget.extra",
            "wrong type: scout.enabled should be a boolean",
            "unknown key: scout.extra",
            "wrong type: sweep.max_items should be a integer",
            "unknown key: sweep.trusted_logins",
            "unknown key: sweep.host",
            "unknown key: sweep.extra",
        ]))
        self.assertEqual(report["prompt_budget"]["limits"]["session_start_characters"], 5400)
        self.assertEqual(report["prompt_budget"]["limits"]["listed_skills"], 3)

    def test_config_validation_of_remaining_wrong_types(self) -> None:
        config = {
            "budget": {"description_characters": 1.5, "listed_skills": True},
            "scout": {"max_looked_at": "1", "max_proposals": None, "min_age_days": [], "recheck_days": "x"},
            "sweep": {"writes": 1, "stale_days": "x"},
        }
        build_budget_fixture(self.root, config)
        errors = audit_facts.build_report(self.root, True, None, gh=forbidden_gh)["config"]["errors"]
        self.assertEqual(len(errors), 8)
        self.assertTrue(all(e.startswith("wrong type: ") for e in errors))


class SessionStartTextTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / "repo"
        self.claude = self.root / ".claude"
        self.claude.mkdir(parents=True)

    def report(self) -> Dict[str, Any]:
        return audit_facts.build_report(self.root, True, str(self.root / "no-claude"), gh=forbidden_gh)

    def loaded(self) -> Dict[str, int]:
        return {entry["path"]: entry["characters"] for entry in self.report()["prompt_budget"]["instruction_characters"]}

    def test_agents_md_loads_only_when_there_is_no_claude_md(self) -> None:
        names = ["CLAUDE.md", ".claude/CLAUDE.md", "CLAUDE.local.md", "AGENTS.md", ".claude/AGENTS.md"]
        for name in names:
            write(self.root / name, "0123456789")
        for removed, loaded in (([], names[:3]), (names[:2], names[2:3]), (names[2:3], names[3:]), (names[3:], [])):
            for name in removed:
                (self.root / name).unlink()
            with self.subTest(loaded=loaded):
                self.assertEqual(self.loaded(), {name: 10 for name in loaded})

    def test_imports_count_once_each_and_up_to_four_hops_away(self) -> None:
        docs = self.root / "docs"
        write(self.root / "CLAUDE.md", "\n".join([
            "See @docs/one.md and again @docs/one.md",
            "`@docs/code.md` \"@docs/quoted.md\" me@docs/mail.md @docs @docs/missing.md @../outside.md",
            "```",
            "@docs/fenced.md",
            "```",
            "@docs/a\\ space.md @%s" % (docs / "absolute.md"),
        ]))
        imported = {
            "one.md": "@two.md @../CLAUDE.md", "two.md": "@sub/three.md", "sub/three.md": "@../four.md",
            "four.md": "@five.md", "a space.md": "x", "absolute.md": "x",
        }
        for name, content in imported.items():
            write(docs / name, content)
        for name in ("five.md", "code.md", "quoted.md", "mail.md", "fenced.md"):
            write(docs / name, "x")
        write(self.root.parent / "outside.md", "x")
        loaded = self.loaded()
        self.assertGreater(loaded.pop("CLAUDE.md"), 100)
        self.assertEqual(loaded, {"docs/" + name: len(content) for name, content in imported.items()})

    def test_a_linked_file_counts_once(self) -> None:
        write(self.root / "AGENTS.md", "x" * 1000)
        (self.root / "CLAUDE.md").symlink_to("AGENTS.md")
        self.assertEqual(self.loaded(), {"AGENTS.md": 1000})

    def test_rules_count_unless_they_are_limited_to_paths(self) -> None:
        rules = self.claude / "rules"
        write(rules / "always.md", "Always.\n")
        write(rules / "api" / "errors.md", "---\nowner: me\n---\nErrors. @../../../docs/codes.md\n")
        write(rules / "api" / "scoped.md", "---\npaths:\n  - \"src/**\"\n---\nScoped.\n")
        write(rules / "notes.txt", "Notes.\n")
        write(self.root / "docs" / "codes.md", "Codes.\n")
        write(self.root / "CLAUDE.md", "@.claude/rules/always.md\n")
        self.assertEqual(self.loaded(), {
            "CLAUDE.md": 25, ".claude/rules/always.md": 8, ".claude/rules/api/errors.md": 32, "docs/codes.md": 7,
        })

    def test_html_comments_on_lines_of_their_own_do_not_count(self) -> None:
        kept = "Text <!-- here -->\n```html\n<!-- An example -->\n```\n"
        write(self.root / "CLAUDE.md", "<!-- A note\n@docs/more.md -->\n" + kept)
        write(self.root / "docs" / "more.md", "x")
        self.assertEqual(self.loaded(), {"CLAUDE.md": len(kept)})

    def test_the_own_skills_and_commands_of_the_project_are_listed(self) -> None:
        skills, commands = self.claude / "skills", self.claude / "commands"
        write(skills / "deploy" / "SKILL.md", skill_text("deploy", "Ships it.", "when_to_use: \"On request.\"\n"))
        write(skills / "first-line" / "SKILL.md", "---\nname: first-line\n---\n\nThe first line.\nMore.\n")
        write(skills / "long" / "SKILL.md", skill_text("long", "x" * 2000))
        write(skills / "quiet" / "SKILL.md", skill_text("quiet", "Quiet.", "disable-model-invocation: 1\n"))
        write(skills / "group" / "inner" / "SKILL.md", skill_text("inner", "Claude Code does not look here."))
        write(self.root / "shared" / "linked" / "SKILL.md", skill_text("linked", "Linked."))
        for name in ("linked", "linked-again"):
            (skills / name).symlink_to("../../shared/linked")
        write(commands / "tidy.md", "---\ndescription: Tidies.\n---\nGo.\n")
        write(commands / "web" / "check.md", "Checks the web.\n")
        write(commands / "deploy.md", "The skill of the same name hides this.\n")
        write(commands / "manual.md", "---\ndisable-model-invocation: true\n---\nManual.\n")
        budget = self.report()["prompt_budget"]
        characters = listed_characters(
            ("deploy", "Ships it.", "On request."), ("first-line", "The first line.", ""), ("long", "x" * 1536, ""),
            ("linked", "Linked.", ""), ("tidy", "Tidies.", ""), ("web:check", "Checks the web.", ""),
        )
        self.assertEqual(budget["listed"], [{"plugin": None, "skills": 6, "characters": characters}])
        self.assertEqual(budget["session_start_characters"], characters)

    def test_a_plugin_skill_linked_into_the_project_counts_once(self) -> None:
        build_budget_fixture(self.root)
        (self.claude / "skills").mkdir()
        (self.claude / "skills" / "beta").symlink_to("../../plugins/two/skills/beta")
        listed = self.report()["prompt_budget"]["listed"]
        self.assertEqual([entry["plugin"] for entry in listed], ["one", "two"])

    def test_the_own_skills_of_the_project_are_held_to_the_description_limit_and_compared(self) -> None:
        build_budget_fixture(self.root, {"budget": {"description_characters": 62, "listed_skills": 1}})
        shutil.rmtree(self.root / "plugins" / "one")
        for name in ("own", "other"):
            write(self.claude / "skills" / name / "SKILL.md", skill_text(name, ALPHA_DESCRIPTION, "when_to_use: wtu\n"))
        budget = self.report()["prompt_budget"]
        length = len(ALPHA_DESCRIPTION) + 3
        self.assertEqual(budget["over"], [
            "The description of skill %s is %d characters, over the limit of 62." % (name, length)
            for name in ("other", "own")
        ])
        self.assertEqual(budget["similar_descriptions"], [
            {"skills": ["other", "own"], "overlap": 1.0},
            {"skills": ["beta", "other"], "overlap": 0.8},
            {"skills": ["beta", "own"], "overlap": 0.8},
        ])


class EvalsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "repo"
        self.root.mkdir()
        plugin_manifest(self.root, "one")
        skills = self.root / "plugins" / "one" / "skills"
        for name in ("intake", "review", "setup", "tagged"):
            write(skills / name / "SKILL.md", skill_text(name, "Does %s." % name))
        write(skills / "quiet" / "SKILL.md", skill_text("quiet", "Quiet.", "disable-model-invocation: true\n"))
        evals = self.root / "plugins" / "one" / "evals"
        write(evals / "intake" / "prompt.md", "---\ntags: [safety]\n---\nprompt\n")
        write(evals / "intake-bug" / "prompt.md", "---\ndescription: d\n---\nprompt\n")
        write(evals / "safety-check" / "prompt.md", "---\ntags: [tagged, \"quiet\"]\n---\nprompt\n")
        write(evals / "review-empty" / "graders" / "g.md", "no prompt here\n")
        write(evals / "results" / "prompt.md", "not a case\n")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def evals(self) -> Dict[str, Any]:
        return audit_facts.build_report(self.root, True, None, gh=forbidden_gh)["evals"]

    def test_coverage_by_name_prefix_and_tag(self) -> None:
        evals = self.evals()
        self.assertEqual(evals["cases"], 3)
        self.assertEqual(evals["by_skill"], {
            "intake": ["intake", "intake-bug"],
            "quiet": ["safety-check"],
            "tagged": ["safety-check"],
        })
        self.assertEqual(evals["skills_without_case"], ["review", "setup"])

    def test_without_a_record_no_skill_is_measured(self) -> None:
        evals = self.evals()
        self.assertEqual(evals["results"], {})
        self.assertEqual(evals["no_gain"], [])
        self.assertEqual(evals["unmeasured"], [
            {"skill": "intake", "reason": "no recorded result"},
            {"skill": "quiet", "reason": "no recorded result"},
            {"skill": "review", "reason": "no eval case"},
            {"skill": "setup", "reason": "no eval case"},
            {"skill": "tagged", "reason": "no recorded result"},
        ])


NO_DIFFERENCE = "no difference recorded: the run was cut short or had no baseline"
CHANGED = "changed since it was measured"


class EvalRecordsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name) / "repo"
        self.skills = self.root / "plugins" / "one" / "skills"
        self.records = self.root / "docs" / "factory" / "evals"
        plugin_manifest(self.root, "one")
        for skill, cases in (("alpha", ["alpha-a", "alpha-b"]), ("beta", ["beta-a"]), ("nocase", [])):
            write(self.skills / skill / "SKILL.md", skill_text(skill, "Does %s." % skill))
            for case in cases:
                write(self.root / "plugins" / "one" / "evals" / case / "prompt.md", "prompt\n")

    def report(self) -> Dict[str, Any]:
        return audit_facts.build_report(self.root, True, str(self.root / "no-claude"), gh=forbidden_gh)

    def evals(self) -> Dict[str, Any]:
        return self.report()["evals"]

    def reasons(self) -> Dict[str, str]:
        return {entry["skill"]: entry["reason"] for entry in self.evals()["unmeasured"]}

    def case(self, name: str, delta: Any = 0.5) -> Dict[str, Any]:
        hashes = {skill["name"]: skill["hash"] for skill in self.report()["skills"]}
        skill = name.split("-")[0]
        return {"name": name, "aggregates": {"score": 1.0, "delta": delta}, "skills": {skill: hashes[skill]}}

    def record(self, day: str, *cases: Any) -> None:
        write(self.records / (day + ".json"), json.dumps({"schemaVersion": 1, "cases": list(cases)}))

    def test_one_case_with_a_difference_and_the_same_hash_measures_a_skill(self) -> None:
        self.record("2026-02-01", self.case("alpha-b"), self.case("beta-a", 0))
        self.assertEqual(self.reasons(), {"nocase": "no eval case"})

    def test_a_skill_is_compared_by_its_content_and_not_by_a_date(self) -> None:
        self.record("2999-01-01", self.case("alpha-a"), self.case("beta-a"))
        script = self.skills / "beta" / "scripts" / "run.py"
        write(script, "print(1)\n")
        self.assertEqual(self.reasons(), {"beta": CHANGED, "nocase": "no eval case"})
        script.unlink()
        self.assertNotIn("beta", self.reasons())

    def test_a_case_goes_by_the_name_that_its_prompt_gives(self) -> None:
        prompt = self.root / "plugins" / "one" / "evals" / "beta-a" / "prompt.md"
        write(prompt, "---\nname: First of beta\n---\nprompt\n")
        self.record("2026-02-01", dict(self.case("beta-a"), name="First of beta"))
        self.assertEqual(self.evals()["by_skill"]["beta"], ["First of beta"])
        self.assertNotIn("beta", self.reasons())

    def test_each_case_counts_by_the_newest_record_that_holds_it(self) -> None:
        self.record("2026-02-01", self.case("alpha-a", 0.4), self.case("beta-a", 0.3))
        self.record("2026-02-03", self.case("beta-a", -0.2))
        write(self.records / "README.md", "No record.\n")
        write(self.records / "latest.json", "No record either.\n")
        evals = self.evals()
        self.assertEqual(evals["results"], {
            "alpha-a": {"file": "docs/factory/evals/2026-02-01.json", "delta": 0.4},
            "beta-a": {"file": "docs/factory/evals/2026-02-03.json", "delta": -0.2},
        })
        self.assertEqual(evals["unmeasured"], [{"skill": "nocase", "reason": "no eval case"}])
        self.assertEqual(evals["no_gain"], [{"skill": "beta", "cases": ["beta-a"]}])
        self.record("2026-02-04", self.case("beta-a", None))
        self.assertEqual(self.reasons()["beta"], NO_DIFFERENCE)

    def test_what_measured_nothing_never_counts_and_the_reason_says_what_it_was(self) -> None:
        case = self.case("beta-a")
        unread = "no recorded result; docs/factory/evals/2026-02-01.json "
        for content, reason in (
            ("{ broken", unread + "is not valid JSON"),
            ("[" * 200000, unread + "is not valid JSON"),
            ("[]", unread + "is not a record with schemaVersion 1"),
            (json.dumps({"schemaVersion": 2, "cases": [case]}), unread + "is not a record with schemaVersion 1"),
            (json.dumps({"schemaVersion": 1}), "no recorded result"),
            (json.dumps({"schemaVersion": 1, "cases": {"beta-a": case}}), "no recorded result"),
        ):
            with self.subTest(content=content[:80]):
                write(self.records / "2026-02-01.json", content)
                self.assertTrue(self.reasons()["beta"].startswith(reason), self.reasons()["beta"])
                self.assertEqual(self.evals()["no_gain"], [])
        for changes, reason in (
            ({"name": ["beta-a"]}, unread + "holds a case whose name is not text"),
            ({"name": None}, unread + "holds a case whose name is not text"),
            ({"aggregates": {"score": 0, "delta": None}}, NO_DIFFERENCE),
            ({"aggregates": {"score": 0}}, NO_DIFFERENCE),
            ({"aggregates": None}, NO_DIFFERENCE),
            ({"aggregates": {"score": 0, "delta": "0.5"}}, NO_DIFFERENCE),
            ({"aggregates": {"score": 0, "delta": float("nan")}}, NO_DIFFERENCE),
            ({"skills": {}}, "no recorded result"),
            ({"skills": None}, "no recorded result"),
            ({"skills": {"beta": ["a list"]}}, CHANGED),
        ):
            with self.subTest(changes=changes):
                self.record("2026-02-01", dict(case, **changes), "not an object")
                self.assertIn(reason, self.reasons()["beta"])
                self.assertEqual(self.evals()["no_gain"], [])

    def test_a_record_that_cannot_be_read_does_not_hide_an_older_one(self) -> None:
        self.record("2026-02-01", self.case("alpha-a"))
        write(self.records / "2026-02-02.json", "<<<<<<< HEAD\n")
        reasons = self.reasons()
        self.assertNotIn("alpha", reasons)
        self.assertIn("2026-02-02.json is not valid JSON", reasons["beta"])

    def test_two_cases_that_fail_in_two_ways_give_two_reasons(self) -> None:
        outdated = dict(self.case("alpha-a"), skills={"alpha": "0" * 64})
        self.record("2026-02-01", outdated, self.case("alpha-b", None))
        self.assertEqual(self.reasons()["alpha"], "%s; %s" % (CHANGED, NO_DIFFERENCE))

    def test_no_gain_needs_a_measured_difference_of_zero_or_less_in_every_case(self) -> None:
        for second, expected in (
            (self.case("alpha-b", -0.3), [{"skill": "alpha", "cases": ["alpha-a", "alpha-b"]}]),
            (self.case("alpha-b", 0.1), []),
            (self.case("alpha-b", None), []),
            (dict(self.case("alpha-b", -0.3), skills={"alpha": "0" * 64}), []),
        ):
            with self.subTest(second=second):
                self.record("2026-02-01", self.case("alpha-a", 0), second)
                self.assertEqual(self.evals()["no_gain"], expected)
                self.assertNotIn("alpha", self.reasons())
        self.record("2026-02-01", self.case("alpha-a", 0))
        self.assertEqual(self.evals()["no_gain"], [])


class HandledByPullRequestTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "repo"
        self.root.mkdir()

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def handled(self, root: Any = None) -> Dict[str, Any]:
        root = root or self.root
        return audit_facts.build_report(root, True, str(root / "no-claude"), gh=forbidden_gh)["handled_by_pull_request"]

    def write_report(self, day: str = "2026-03-01", text: str = "") -> None:
        write(self.root / "docs" / "factory" / "audits" / (day + ".md"), "---\ndate: %s\n---\n%s" % (day, text))

    def commit(self) -> None:
        if not (self.root / ".git").exists():
            git(self.root, "init", "-q")
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", "x")

    def write_findings(self) -> None:
        write(self.root / "docs" / "factory" / "findings.md", "\n".join([
            "# Findings",
            "",
            "## Open",
            "",
            "- 2026-06-01 | verify | open item | x -> pull request #9",
            "",
            "## Handled",
            "",
            "- 2026-01-01 | verify | old | x -> pull request #1",
            "- 2026-03-01 | verify | new | x -> pull request #2",
            "- 2026-03-02 | verify | new again | x -> pull request #3",
            "- 2026-03-03 | review | new | x -> pull request #4",
            "- 2026-03-04 | review | other ending | x -> experiment 0002",
            "- 2026-03-05 | review | pull request in the middle -> pull request #5 then text",
            "",
            "## Later",
            "",
            "- 2026-04-01 | verify | another section | x -> pull request #6",
            "",
        ]))

    def add_handled(self, line: str) -> None:
        path = self.root / "docs" / "factory" / "findings.md"
        path.write_text(path.read_text(encoding="utf-8").replace("\n## Later\n", line + "\n\n## Later\n"), encoding="utf-8")

    def test_no_file(self) -> None:
        self.assertEqual(self.handled(), {"total": 0, "since_last_audit": 0, "areas": {}, "counted_by": None})

    def test_no_audit_counts_everything(self) -> None:
        self.write_findings()
        self.assertEqual(self.handled(), {
            "total": 4, "since_last_audit": 4, "areas": {"verify": 3, "review": 1}, "counted_by": None,
        })

    def test_counts_the_lines_that_the_commit_of_the_last_report_did_not_have(self) -> None:
        self.write_findings()
        self.write_report()
        self.commit()
        self.assertEqual(self.handled(), {"total": 4, "since_last_audit": 0, "areas": {}, "counted_by": "commit"})
        self.add_handled("- 2026-01-01 | hooks | open at the audit | x -> pull request #7")
        self.commit()
        self.add_handled("- 2026-01-02 | hooks | open at the audit | caf\u00e9 -> pull request #8")
        self.assertEqual(
            self.handled(), {"total": 6, "since_last_audit": 2, "areas": {"hooks": 2}, "counted_by": "commit"}
        )
        self.write_report(text="Corrected.\n")
        self.commit()
        self.assertEqual(self.handled()["since_last_audit"], 2, "a corrected report is not a new audit")

    def test_every_line_is_new_when_the_commit_of_the_last_report_had_no_findings_file(self) -> None:
        self.write_report()
        self.commit()
        self.write_findings()
        handled = self.handled()
        self.assertEqual((handled["since_last_audit"], handled["counted_by"]), (4, "commit"))

    def test_works_in_a_folder_of_a_larger_repository(self) -> None:
        outer = self.root
        self.root = outer / "product"
        self.write_findings()
        self.write_report()
        self.root, inner = outer, self.root
        self.commit()
        self.assertEqual(self.handled(inner)["since_last_audit"], 0)
        self.assertEqual(self.handled(inner)["counted_by"], "commit")

    def test_falls_back_to_the_dates_without_the_commit_of_the_last_report(self) -> None:
        by_date = {"total": 4, "since_last_audit": 2, "areas": {"verify": 1, "review": 1}, "counted_by": "date"}
        self.write_findings()
        self.write_report()
        with self.subTest("no git repository"):
            self.assertEqual(self.handled(), by_date)
        with self.subTest("no git program"), mock.patch.dict(os.environ, {"PATH": ""}):
            self.assertEqual(self.handled(), by_date)
        self.commit()
        self.add_handled("- 2026-03-06 | review | after the audit | x -> pull request #7")
        self.commit()
        clone = self.root / "clone"
        git(self.root, "clone", "-q", "--depth", "1", "file://%s" % self.root, str(clone))
        with self.subTest("a shallow clone"):
            self.assertEqual(self.handled(clone), {
                "total": 5, "since_last_audit": 3, "areas": {"verify": 1, "review": 2}, "counted_by": "date",
            })
        self.write_report("2026-03-05")
        with self.subTest("a report that is not committed yet"):
            self.assertEqual(self.handled(), {
                "total": 5, "since_last_audit": 1, "areas": {"review": 1}, "counted_by": "date",
            })


class ThisRepositoryTest(unittest.TestCase):
    def test_output_for_this_repository(self) -> None:
        repo = Path(__file__).resolve().parents[1]
        buffer = io.StringIO()
        with mock.patch.object(audit_facts, "run_gh", forbidden_gh), redirect_stdout(buffer):
            status = audit_facts.main(["--repo", str(repo), "--offline", "--claude-bin", str(repo / "no-claude")])
        self.assertEqual(status, 0)
        data = json.loads(buffer.getvalue())
        for key in (
            "generated_at", "repo", "claude_code", "last_audit", "days_since_last_audit", "upstreams", "jobs",
            "skills", "description_budget", "instructions", "dead_references", "config", "overdue",
            "prompt_budget", "evals", "handled_by_pull_request",
        ):
            self.assertIn(key, data)
        self.assertEqual(data["config"]["errors"], [])
        self.assertEqual([upstream["name"] for upstream in data["upstreams"] if upstream["error"]], [])


if __name__ == "__main__":
    unittest.main()
