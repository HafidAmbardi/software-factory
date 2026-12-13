from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from typing import Dict, List

ROOT = Path(__file__).resolve().parents[1]
VERIFY = ROOT / "scripts" / "verify"


def plugin_directories() -> List[str]:
    return sorted(
        manifest.parent.parent.relative_to(ROOT).as_posix()
        for manifest in ROOT.glob("plugins/*/.claude-plugin/plugin.json")
    )


class ManifestStepTest(unittest.TestCase):
    def setUp(self) -> None:
        self.scratch = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.scratch, ignore_errors=True)
        self.path_without_claude = self.scratch / "bin"
        self.path_without_claude.mkdir()
        dirname = shutil.which("dirname")
        assert dirname is not None
        os.symlink(dirname, self.path_without_claude / "dirname")

    def fake_claude(self, name: str, exit_code: int = 0) -> Path:
        script = self.scratch / name
        script.write_text(
            '#!/bin/sh\necho "$@" >> "%s.log"\nexit %d\n' % (script, exit_code),
            encoding="utf-8",
        )
        script.chmod(0o755)
        return script

    def calls(self, script: Path) -> List[str]:
        log = Path(str(script) + ".log")
        return log.read_text(encoding="utf-8").splitlines() if log.exists() else []

    def run_manifests(self, extra: Dict[str, str]) -> "subprocess.CompletedProcess[str]":
        env = {"PATH": str(self.path_without_claude)}
        env.update(extra)
        return subprocess.run(
            [str(VERIFY), "--manifests"],
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            universal_newlines=True,
            timeout=60,
        )

    def test_validates_the_marketplace_and_every_plugin(self) -> None:
        claude = self.fake_claude("claude-a")
        result = self.run_manifests({"CLAUDE_BIN": str(claude)})
        self.assertEqual(result.returncode, 0, result.stderr)
        expected = ["plugin validate . --strict"] + [
            "plugin validate %s --strict" % directory for directory in plugin_directories()
        ]
        self.assertEqual(self.calls(claude), expected)
        self.assertGreaterEqual(len(plugin_directories()), 1)

    def test_claude_bin_wins_over_the_running_claude_code(self) -> None:
        chosen = self.fake_claude("claude-a")
        other = self.fake_claude("claude-b")
        result = self.run_manifests({"CLAUDE_BIN": str(chosen), "CLAUDE_CODE_EXECPATH": str(other)})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(self.calls(chosen))
        self.assertEqual(self.calls(other), [])

    def test_falls_back_to_the_running_claude_code(self) -> None:
        running = self.fake_claude("claude-b")
        result = self.run_manifests({"CLAUDE_CODE_EXECPATH": str(running)})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(self.calls(running))

    def test_a_stale_execpath_falls_through_to_the_path(self) -> None:
        on_path = self.path_without_claude / "claude"
        on_path.write_text('#!/bin/sh\necho "$@" >> "%s.log"\n' % on_path, encoding="utf-8")
        on_path.chmod(0o755)
        result = self.run_manifests({"CLAUDE_CODE_EXECPATH": str(self.scratch / "gone")})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(self.calls(on_path))

    def test_fails_when_no_claude_command_exists(self) -> None:
        result = self.run_manifests({})
        self.assertEqual(result.returncode, 1)
        self.assertIn("CLAUDE_BIN", result.stderr)
        self.assertNotIn("skipped", result.stderr)

    def test_fails_when_claude_bin_names_nothing(self) -> None:
        running = self.fake_claude("claude-b")
        result = self.run_manifests(
            {"CLAUDE_BIN": str(self.scratch / "typo"), "CLAUDE_CODE_EXECPATH": str(running)}
        )
        self.assertEqual(result.returncode, 1)
        self.assertEqual(self.calls(running), [])

    def test_fails_when_a_manifest_is_invalid(self) -> None:
        claude = self.fake_claude("claude-a", exit_code=1)
        result = self.run_manifests({"CLAUDE_BIN": str(claude)})
        self.assertNotEqual(result.returncode, 0)

    def test_unknown_option_prints_usage(self) -> None:
        result = self.run_manifests({"CLAUDE_BIN": str(self.fake_claude("claude-a"))})
        self.assertEqual(result.returncode, 0, result.stderr)
        usage = subprocess.run(
            [str(VERIFY), "--nope"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True, timeout=60
        )
        self.assertEqual(usage.returncode, 2)
        self.assertIn("--manifests", usage.stderr)


if __name__ == "__main__":
    unittest.main()
