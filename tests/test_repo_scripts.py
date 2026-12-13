from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any, Dict, List, Tuple

ROOT = Path(__file__).resolve().parents[1]
GEN_DOCS = ROOT / "scripts" / "gen_docs.py"
CHECK_REPO = ROOT / "scripts" / "check_repo.py"
SHA_A = "a" * 40
SHA_B = "b" * 40
SHA_C = "c" * 40


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def markers(*names: str) -> str:
    return "\n".join("<!-- generated:%s:start -->\nold\n<!-- generated:%s:end -->" % (n, n) for n in names)


def toolbox_data() -> Dict[str, Any]:
    return {
        "version": 1,
        "upstream": [
            {
                "name": "pinned-one",
                "what": "A pinned | piped tool.",
                "repo": "owner/pinned",
                "tracking": "pinned",
                "pinned_sha": SHA_A,
                "paths": ["skills"],
                "license": "MIT",
                "required": True,
                "install": "claude plugin install pinned-one@m",
                "jobs": ["clarify", "spec"],
                "last_reviewed": "2026-12-13",
            },
            {
                "name": "optional-one",
                "repo": "owner/optional",
                "tracking": "pinned",
                "pinned_sha": SHA_B,
                "license": "Apache-2.0",
                "required": False,
                "install": "claude plugin install optional-one@m",
                "jobs": ["audit-deep"],
                "last_reviewed": "2026-12-01",
            },
            {
                "name": "scanner-one",
                "what": "A command-line scanner.",
                "repo": "owner/scanner",
                "tracking": "playbook",
                "pinned_sha": SHA_C,
                "license": "MIT",
                "required": False,
                "jobs": ["secret-scan"],
                "last_reviewed": "2026-12-14",
            },
        ],
        "builtin": [
            {"name": "code-review", "what": "Built-in review.", "jobs": ["review-bugs"]},
            {"name": "lsp", "what": "Language server.", "install": "claude plugin install lsp@x", "jobs": ["navigate"]},
        ],
        "local": [
            {"name": "factory:intake", "what": "Routes requests.", "jobs": ["route"]},
            {"name": "factory hooks", "what": "Hooks.", "jobs": ["guard"]},
        ],
    }


def build_fixture(root: Path) -> None:
    write(root / "toolbox.json", json.dumps(toolbox_data(), indent=2))
    write(root / ".claude-plugin" / "marketplace.json", json.dumps({
        "name": "m",
        "owner": {"name": "o"},
        "plugins": [
            {"name": "factory", "source": "./plugins/factory"},
            {"name": "pinned-one", "source": {"source": "github", "repo": "owner/pinned", "sha": SHA_A}},
            {"name": "optional-one", "source": {"source": "github", "repo": "owner/optional", "sha": SHA_B}},
        ],
    }, indent=2))
    plugin = root / "plugins" / "factory"
    write(plugin / ".claude-plugin" / "plugin.json", json.dumps({"name": "factory", "version": "0.1.0", "description": "Factory."}))
    write(plugin / "skills" / "intake" / "SKILL.md", "---\nname: intake\ndescription: Routes requests.\n---\nBody\n")
    write(plugin / "skills" / "setup" / "SKILL.md", "---\nname: setup\ndescription: Sets up.\n---\nBody\n")
    write(plugin / "skills" / "setup" / "upstream-plugins.md", "# Upstream plugins\n\n%s\n" % markers("upstream-plugins"))
    write(plugin / "hooks" / "guard.py", "print()\n")
    write(plugin / "hooks" / "hooks.json", json.dumps({"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [
        {"type": "command", "command": "python3 \"${CLAUDE_PLUGIN_ROOT}/hooks/guard.py\""}]}]}}))
    write(plugin / "evals" / "intake-routes" / "prompt.md", "Prompt\n")
    write(plugin / "evals" / "intake-routes" / "graders" / "lane.md", "Grader\n")
    write(plugin / "evals" / "results" / "run.json", "not json")
    write(root / "CHANGELOG.md", "# Changelog\n\n## 0.1.0 - 2026-12-13\n\n- First.\n")
    write(root / "AGENTS.md", "# Map\n")
    write(root / "docs" / "adr" / "README.md", "# Decisions\n\n%s\n" % markers("adr-index"))
    write(root / "docs" / "adr" / "0002-use-tables.md", "---\nstatus: superseded\n---\n# Use | tables\n")
    write(root / "docs" / "adr" / "0001-record-decisions.md", "# Record decisions\n\nText.\n")
    write(root / "docs" / "adr" / "0003-no-heading.md", "Text only.\n")
    write(root / "docs" / "factory" / "experiments" / "README.md", "# Experiments\n\n%s\n" % markers("experiment-index"))
    write(root / "docs" / "toolbox.md", "# Toolbox\n\n%s\n" % markers("toolbox-tools", "toolbox-upstreams"))


def run(script: Path, *args: str) -> Tuple[int, List[str]]:
    completed = subprocess.run(
        [sys.executable, str(script), *args], capture_output=True, text=True, timeout=120
    )
    return completed.returncode, [line for line in (completed.stdout + completed.stderr).splitlines() if line.strip()]


class FixtureTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "repo"
        build_fixture(self.root)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def read(self, relative: str) -> str:
        return (self.root / relative).read_text(encoding="utf-8")


class GenDocsTest(FixtureTestCase):
    def test_fills_blocks_and_is_idempotent(self) -> None:
        status, lines = run(GEN_DOCS, "--repo", str(self.root))
        self.assertEqual(status, 0, lines)
        self.assertEqual(len(lines), 4)
        adr = self.read("docs/adr/README.md")
        self.assertIn("| # | Decision | Status |", adr)
        self.assertIn("| [0001](0001-record-decisions.md) | Record decisions | accepted |", adr)
        self.assertIn("| [0002](0002-use-tables.md) | Use \\| tables | superseded |", adr)
        self.assertIn("| [0003](0003-no-heading.md) | no-heading | accepted |", adr)
        self.assertLess(adr.index("0001"), adr.index("0002"))
        self.assertNotIn("\nold\n", adr)
        self.assertIn("No experiments recorded yet.", self.read("docs/factory/experiments/README.md"))
        toolbox = self.read("docs/toolbox.md")
        self.assertIn("| Tool | Kind | What it is | Jobs |", toolbox)
        self.assertIn("| `pinned-one` | upstream | A pinned \\| piped tool. | clarify, spec |", toolbox)
        self.assertIn("| `code-review` | built-in | Built-in review. | review-bugs |", toolbox)
        self.assertIn("| `factory:intake` | local | Routes requests. | route |", toolbox)
        self.assertIn("| pinned-one | owner/pinned | pinned | `aaaaaaa` | MIT | yes | 2026-12-13 |", toolbox)
        self.assertIn("| optional-one | owner/optional | pinned | `bbbbbbb` | Apache-2.0 | no | 2026-12-01 |", toolbox)
        plugins = self.read("plugins/factory/skills/setup/upstream-plugins.md")
        self.assertIn("| pinned-one | required | `claude plugin install pinned-one@m` | clarify, spec |", plugins)
        self.assertIn("| optional-one | optional |", plugins)
        self.assertIn("| lsp | recommended | `claude plugin install lsp@x` | navigate |", plugins)
        self.assertNotIn("code-review", plugins)
        self.assertIn("| `scanner-one` | upstream | A command-line scanner. | secret-scan |", toolbox)
        self.assertIn("| scanner-one | owner/scanner | playbook | `ccccccc` | MIT | no | 2026-12-14 |", toolbox)
        self.assertNotIn("scanner-one", plugins)
        before = {p: self.read(p) for p in ("docs/adr/README.md", "docs/toolbox.md")}
        status, lines = run(GEN_DOCS, "--repo", str(self.root))
        self.assertEqual((status, lines), (0, []))
        self.assertEqual(before, {p: self.read(p) for p in before})

    def test_experiment_rows(self) -> None:
        write(self.root / "docs" / "factory" / "experiments" / "0001-shorter-intake.md",
              "---\nid: 0001\ntitle: Shorter intake\nstatus: running\nopened: 2026-12-13\nclosed:\n---\n")
        run(GEN_DOCS, "--repo", str(self.root))
        text = self.read("docs/factory/experiments/README.md")
        self.assertIn("| # | Experiment | Status | Opened | Closed |", text)
        self.assertIn("| [0001](0001-shorter-intake.md) | Shorter intake | running | 2026-12-13 |  |", text)
        self.assertNotIn("No experiments recorded yet.", text)

    def test_check_mode(self) -> None:
        status, lines = run(GEN_DOCS, "--repo", str(self.root), "--check")
        self.assertEqual(status, 1)
        self.assertTrue(any("docs/toolbox.md" in line for line in lines))
        self.assertIn("\nold\n", self.read("docs/toolbox.md"))
        run(GEN_DOCS, "--repo", str(self.root))
        status, lines = run(GEN_DOCS, "--repo", str(self.root), "--check")
        self.assertEqual((status, lines), (0, []))

    def test_missing_marker_pair(self) -> None:
        write(self.root / "docs" / "toolbox.md", "# Toolbox\n\n%s\n" % markers("toolbox-tools"))
        for extra in ([], ["--check"]):
            status, lines = run(GEN_DOCS, "--repo", str(self.root), *extra)
            self.assertEqual(status, 1)
            self.assertTrue(any(line.startswith("docs/toolbox.md:") and "toolbox-upstreams" in line for line in lines))

    def test_missing_target_file(self) -> None:
        (self.root / "docs" / "adr" / "README.md").unlink()
        status, lines = run(GEN_DOCS, "--repo", str(self.root), "--check")
        self.assertEqual(status, 1)
        self.assertIn("docs/adr/README.md: missing", lines)


class CheckRepoTest(FixtureTestCase):
    def setUp(self) -> None:
        super().setUp()
        status, lines = run(GEN_DOCS, "--repo", str(self.root))
        self.assertEqual(status, 0, lines)

    def assert_problem(self, path: str) -> List[str]:
        status, lines = run(CHECK_REPO, "--repo", str(self.root))
        self.assertEqual(status, 1, lines)
        self.assertTrue(any(line.startswith(path + ":") for line in lines), lines)
        return lines

    def test_valid_fixture_passes(self) -> None:
        status, lines = run(CHECK_REPO, "--repo", str(self.root))
        self.assertEqual(status, 0, lines)
        self.assertEqual(len(lines), 1)
        self.assertIn("checks ran", lines[0])

    def test_invalid_json(self) -> None:
        write(self.root / "docs" / "data.json", "{nope")
        self.assert_problem("docs/data.json")

    def test_invalid_json_in_an_agent_worktree_is_ignored(self) -> None:
        write(self.root / ".claude" / "worktrees" / "agent-1" / "broken.json", "{nope")
        status, lines = run(CHECK_REPO, "--repo", str(self.root))
        self.assertEqual(status, 0, lines)

    def test_marketplace_bad_sha_and_source(self) -> None:
        data = json.loads(self.read(".claude-plugin/marketplace.json"))
        data["plugins"][1]["source"]["sha"] = "short"
        data["plugins"].append({"name": "ghost", "source": "./plugins/ghost"})
        write(self.root / ".claude-plugin" / "marketplace.json", json.dumps(data))
        lines = self.assert_problem(".claude-plugin/marketplace.json")
        self.assertTrue(any("40 hex" in line for line in lines))
        self.assertTrue(any("ghost" in line for line in lines))

    def test_marketplace_required(self) -> None:
        (self.root / ".claude-plugin" / "marketplace.json").unlink()
        self.assert_problem(".claude-plugin/marketplace.json")

    def test_plugin_manifest(self) -> None:
        write(self.root / "plugins" / "factory" / ".claude-plugin" / "plugin.json",
              json.dumps({"name": "Factory_Plugin", "version": "1.0", "description": "x"}))
        lines = self.assert_problem("plugins/factory/.claude-plugin/plugin.json")
        self.assertTrue(any("kebab-case" in line for line in lines))
        self.assertTrue(any("N.N.N" in line for line in lines))

    def test_skill_name_mismatch(self) -> None:
        write(self.root / "plugins" / "factory" / "skills" / "intake" / "SKILL.md",
              "---\nname: intake-two\ndescription: Routes.\n---\nBody\n")
        self.assert_problem("plugins/factory/skills/intake/SKILL.md")

    def test_hook_path_missing(self) -> None:
        (self.root / "plugins" / "factory" / "hooks" / "guard.py").unlink()
        self.assert_problem("plugins/factory/hooks/hooks.json")

    def test_toolbox_local_skill_missing(self) -> None:
        data = toolbox_data()
        data["local"].append({"name": "factory:nosuch", "what": "Missing.", "jobs": ["other"]})
        write(self.root / "toolbox.json", json.dumps(data, indent=2))
        run(GEN_DOCS, "--repo", str(self.root))
        lines = self.assert_problem("toolbox.json")
        self.assertTrue(any("factory:nosuch" in line for line in lines))

    def test_eval_case_without_grader(self) -> None:
        write(self.root / "plugins" / "factory" / "evals" / "intake-bare" / "prompt.md", "Prompt\n")
        self.assert_problem("plugins/factory/evals/intake-bare")

    def test_changelog_missing_version(self) -> None:
        write(self.root / "CHANGELOG.md", "# Changelog\n\n## 0.1.01\n")
        self.assert_problem("CHANGELOG.md")

    def test_changelog_required(self) -> None:
        (self.root / "CHANGELOG.md").unlink()
        self.assert_problem("CHANGELOG.md")

    def test_stale_generated_docs(self) -> None:
        write(self.root / "docs" / "adr" / "0004-new.md", "# New decision\n")
        self.assert_problem("docs/adr/README.md")

    def test_duplicate_job_from_audit_facts(self) -> None:
        data = toolbox_data()
        data["builtin"][0]["jobs"].append("clarify")
        write(self.root / "toolbox.json", json.dumps(data, indent=2))
        run(GEN_DOCS, "--repo", str(self.root))
        lines = self.assert_problem("toolbox.json")
        self.assertTrue(any("clarify" in line for line in lines))


if __name__ == "__main__":
    unittest.main()
