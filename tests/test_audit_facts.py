from __future__ import annotations

import datetime as dt
import importlib.util
import io
import json
import os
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
PINNED_OFFICIAL = "2" * 40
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
                "name": "official-one",
                "repo": "owner/official",
                "tracking": "official-marketplace",
                "pinned_sha": PINNED_OFFICIAL,
                "paths": ["skills"],
                "license": "MIT",
                "jobs": ["spec"],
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
    if "claude-plugins-official" in target:
        return {"plugins": [{"name": "official-one", "source": {"source": "github", "repo": "owner/official", "sha": PINNED_OFFICIAL}}]}
    if target in ("repos/owner/local", "repos/owner/official"):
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
        self.assertIsNone(upstreams["official-one"]["marketplace_pin"])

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
        official = upstreams["official-one"]
        self.assertEqual(official["marketplace_pin"], PINNED_OFFICIAL)
        self.assertFalse(official["pin_mismatch"])
        self.assertEqual(official["changed_paths"], ["skills/a/SKILL.md", "skills/ab/x.md"])
        self.assertFalse(official["license_changed"])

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


def git(root: Path, *args: str, date: str = "") -> None:
    env = dict(os.environ)
    env.update({
        "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
        "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com",
    })
    if date:
        env["GIT_AUTHOR_DATE"] = date + "T12:00:00"
        env["GIT_COMMITTER_DATE"] = date + "T12:00:00"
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

    def test_instruction_characters_do_not_count_an_import_twice(self) -> None:
        budget = self.budget()
        self.assertEqual(
            budget["instruction_characters"],
            [{"path": "AGENTS.md", "characters": 11}, {"path": "CLAUDE.md", "characters": 0}],
        )

    def test_claude_md_own_text_is_counted(self) -> None:
        build_budget_fixture(self.root)
        write(self.root / "CLAUDE.md", "@AGENTS.md\nExtra.\n")
        budget = audit_facts.build_report(self.root, True, None, gh=forbidden_gh)["prompt_budget"]
        self.assertEqual(budget["instruction_characters"][1], {"path": "CLAUDE.md", "characters": 7})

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
                self.assertEqual(budget["session_start_characters"], 11 + 0 + listed + session)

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
            "unknown key: sweep.extra",
        ]))
        self.assertEqual(report["prompt_budget"]["limits"]["session_start_characters"], 5400)
        self.assertEqual(report["prompt_budget"]["limits"]["listed_skills"], 3)

    def test_config_validation_of_remaining_wrong_types(self) -> None:
        config = {
            "budget": {"description_characters": 1.5, "listed_skills": True},
            "scout": {"max_looked_at": "1", "max_proposals": None, "min_age_days": [], "recheck_days": "x"},
            "sweep": {"writes": 1, "stale_days": "x", "trusted_logins": "me", "host": 1},
        }
        build_budget_fixture(self.root, config)
        errors = audit_facts.build_report(self.root, True, None, gh=forbidden_gh)["config"]["errors"]
        self.assertEqual(len(errors), 10)
        self.assertTrue(all(e.startswith("wrong type: ") for e in errors))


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

    def evals(self, now: Any = None) -> Dict[str, Any]:
        return audit_facts.build_report(self.root, True, None, gh=forbidden_gh, now=now)["evals"]

    def test_coverage_by_name_prefix_and_tag(self) -> None:
        evals = self.evals()
        self.assertEqual(evals["cases"], 3)
        self.assertEqual(evals["by_skill"], {
            "intake": ["intake", "intake-bug"],
            "quiet": ["safety-check"],
            "tagged": ["safety-check"],
        })
        self.assertEqual(evals["skills_without_case"], ["review", "setup"])

    def test_no_results_folder(self) -> None:
        evals = self.evals()
        self.assertIsNone(evals["results"])
        self.assertEqual(evals["unmeasured"], [
            {"skill": "intake", "reason": "no recorded result"},
            {"skill": "quiet", "reason": "no recorded result"},
            {"skill": "review", "reason": "no eval case"},
            {"skill": "setup", "reason": "no eval case"},
            {"skill": "tagged", "reason": "no recorded result"},
        ])

    def test_results_file_and_changes_after_it(self) -> None:
        git(self.root, "init", "-q")
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", "first", date="2026-01-10")
        write(self.root / "plugins" / "one" / "skills" / "tagged" / "SKILL.md", skill_text("tagged", "Changed."))
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", "second", date="2026-03-01")
        results = self.root / "docs" / "factory" / "evals"
        write(results / "2026-02-01.json", "{}")
        write(results / "2026-01-05-run.md", "old")
        write(results / "README.md", "not dated")
        write(results / "latest.json", "not dated")
        now = dt.datetime(2026, 2, 11, 9, 0).astimezone()
        evals = self.evals(now)
        self.assertEqual(evals["results"], dict(
            PLAIN_RESULTS, file="docs/factory/evals/2026-02-01.json", date="2026-02-01", age_days=10,
        ))
        self.assertEqual(evals["no_gain"], [])
        self.assertEqual(evals["unmeasured"], [
            {"skill": "review", "reason": "no eval case"},
            {"skill": "setup", "reason": "no eval case"},
            {"skill": "tagged", "reason": "changed after the last recorded result"},
        ])

    def test_uncommitted_skill_without_git_counts_as_measured(self) -> None:
        write(self.root / "docs" / "factory" / "evals" / "2026-02-01.json", "{}")
        unmeasured = self.evals()["unmeasured"]
        self.assertEqual([u["skill"] for u in unmeasured], ["review", "setup"])


PLAIN_RESULTS = {
    "cases_passed": None, "cases_total": None, "mean_delta": None,
    "claude_version": None, "partial": None, "cases": [],
}


def eval_case(name: str, score: Any, delta: Any) -> Dict[str, Any]:
    return {"name": name, "aggregates": {"score": score, "delta": delta}}


class EvalResultsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "repo"
        self.root.mkdir()
        plugin_manifest(self.root, "one")
        skills = self.root / "plugins" / "one" / "skills"
        evals = self.root / "plugins" / "one" / "evals"
        cases = {
            "gain": ["gain-a", "gain-b"], "zero": ["zero-a"], "neg": ["neg-a"], "nulled": ["nulled-a"],
            "missing": ["missing-a"], "partly": ["partly-a", "partly-b"], "nocase": [],
        }
        for skill, names in cases.items():
            write(skills / skill / "SKILL.md", skill_text(skill, "Does %s." % skill))
            for name in names:
                write(evals / name / "prompt.md", "prompt\n")
        self.results = self.root / "docs" / "factory" / "evals"

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def evals(self) -> Dict[str, Any]:
        now = dt.datetime(2026, 2, 3, 9, 0).astimezone()
        return audit_facts.build_report(self.root, True, None, gh=forbidden_gh, now=now)["evals"]

    def test_json_results_document(self) -> None:
        document = {
            "schemaVersion": 1,
            "claudeVersion": "2.1.400",
            "partial": False,
            "aggregates": {"casesPassed": 5, "casesTotal": 6, "meanDelta": 0.05},
            "cases": [
                eval_case("gain-a", 1.0, 0.3),
                eval_case("gain-b", 1.0, 0),
                eval_case("zero-a", 0.5, 0),
                eval_case("neg-a", 0.2, -0.4),
                eval_case("nulled-a", 0.9, None),
                eval_case("partly-a", 0.9, -0.1),
                {"name": "bare"},
            ],
        }
        write(self.results / "2026-02-01.json", json.dumps(document))
        evals = self.evals()
        self.assertEqual(evals["results"], {
            "file": "docs/factory/evals/2026-02-01.json", "date": "2026-02-01", "age_days": 2,
            "cases_passed": 5, "cases_total": 6, "mean_delta": 0.05,
            "claude_version": "2.1.400", "partial": False,
            "cases": [
                {"name": "gain-a", "score": 1.0, "delta": 0.3},
                {"name": "gain-b", "score": 1.0, "delta": 0},
                {"name": "zero-a", "score": 0.5, "delta": 0},
                {"name": "neg-a", "score": 0.2, "delta": -0.4},
                {"name": "nulled-a", "score": 0.9, "delta": None},
                {"name": "partly-a", "score": 0.9, "delta": -0.1},
                {"name": "bare", "score": None, "delta": None},
            ],
        })
        self.assertEqual(evals["no_gain"], [
            {"skill": "neg", "cases": ["neg-a"]},
            {"skill": "zero", "cases": ["zero-a"]},
        ])
        self.assertEqual(evals["unmeasured"], [
            {"skill": "missing", "reason": "not in the last recorded result"},
            {"skill": "nocase", "reason": "no eval case"},
        ])

    def test_missing_fields_become_null(self) -> None:
        write(self.results / "2026-02-01.json", json.dumps({"schemaVersion": 1}))
        evals = self.evals()
        self.assertEqual(evals["results"], dict(
            PLAIN_RESULTS, file="docs/factory/evals/2026-02-01.json", date="2026-02-01", age_days=2,
        ))
        self.assertEqual(evals["no_gain"], [])
        reasons = {u["skill"]: u["reason"] for u in evals["unmeasured"]}
        self.assertEqual(reasons["gain"], "not in the last recorded result")

    def test_plain_shape_for_other_results_files(self) -> None:
        documents = {
            "2026-02-01.md": "# Not JSON\n",
            "2026-02-01.json": "{ broken",
            "2026-02-01-v2.json": json.dumps({"schemaVersion": 2, "cases": [eval_case("neg-a", 0, -1)]}),
        }
        for name, content in documents.items():
            with self.subTest(file=name):
                for old in self.results.glob("*") if self.results.is_dir() else []:
                    old.unlink()
                write(self.results / name, content)
                evals = self.evals()
                self.assertEqual(evals["results"], dict(
                    PLAIN_RESULTS, file="docs/factory/evals/" + name, date="2026-02-01", age_days=2,
                ))
                self.assertEqual(evals["no_gain"], [])
                self.assertEqual(evals["unmeasured"], [{"skill": "nocase", "reason": "no eval case"}])

    def test_no_results_file_gives_empty_no_gain(self) -> None:
        self.assertEqual(self.evals()["no_gain"], [])


class HandledByPullRequestTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "repo"
        self.root.mkdir()

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def handled(self) -> Dict[str, Any]:
        return audit_facts.build_report(self.root, True, None, gh=forbidden_gh)["handled_by_pull_request"]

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

    def test_no_file(self) -> None:
        self.assertEqual(self.handled(), {"total": 0, "since_last_audit": 0, "areas": {}})

    def test_no_audit_counts_everything(self) -> None:
        self.write_findings()
        self.assertEqual(self.handled(), {"total": 4, "since_last_audit": 4, "areas": {"verify": 3, "review": 1}})

    def test_lines_before_and_after_the_last_audit(self) -> None:
        self.write_findings()
        write(self.root / "docs" / "factory" / "audits" / "2026-03-01.md", "---\ndate: 2026-03-01\n---\n")
        self.assertEqual(self.handled(), {"total": 4, "since_last_audit": 2, "areas": {"verify": 1, "review": 1}})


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


if __name__ == "__main__":
    unittest.main()
