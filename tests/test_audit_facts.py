from __future__ import annotations

import datetime as dt
import importlib.util
import io
import json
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


if __name__ == "__main__":
    unittest.main()
