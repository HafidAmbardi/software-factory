from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from typing import Dict, List, Optional

ROOT = Path(__file__).resolve().parents[1]
VERIFY = ROOT / "scripts" / "verify"
DASH = "/bin/dash"
WAITS_FOR_THE_OTHER = """import pathlib, time, unittest

class Meeting(unittest.TestCase):
    def test_the_other_file_runs_at_the_same_time(self):
        pathlib.Path("%s").touch()
        deadline = time.monotonic() + 10
        while not pathlib.Path("%s").exists():
            self.assertLess(time.monotonic(), deadline, "the other file did not start")
            time.sleep(0.01)
"""
PASSES = """import pathlib, unittest

class Fine(unittest.TestCase):
    def test_it(self):
        pathlib.Path("%s").touch()
"""
SLOW_PASS = """import pathlib, time, unittest

class Slow(unittest.TestCase):
    def test_it(self):
        time.sleep(1)
        pathlib.Path("%s").touch()
"""
FINDS = """import pathlib, unittest

class Alone(unittest.TestCase):
    def test_it(self):
        self.assertTrue(pathlib.Path("%s").exists(), "the timed file ran beside another")
        pathlib.Path("%s").touch()
"""
FAILS = """import unittest

class Broken(unittest.TestCase):
    def test_it(self):
        self.fail("%s")
"""


def plugin_directories() -> List[str]:
    return sorted(
        manifest.parent.parent.relative_to(ROOT).as_posix()
        for manifest in ROOT.glob("plugins/*/.claude-plugin/plugin.json")
    )


class ManifestStepTest(unittest.TestCase):
    shell: Optional[str] = None

    def setUp(self) -> None:
        self.scratch = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.scratch, ignore_errors=True)
        self.path_without_claude = self.scratch / "bin"
        self.path_without_claude.mkdir()
        dirname = shutil.which("dirname")
        assert dirname is not None
        os.symlink(dirname, self.path_without_claude / "dirname")

    def fake_claude(self, name: str, exit_code: int = 0, fails_for: str = "") -> Path:
        return self.write_fake(self.scratch / name, exit_code, fails_for)

    def claude_on_path(self) -> Path:
        return self.write_fake(self.path_without_claude / "claude", 0, "")

    def write_fake(self, script: Path, exit_code: int, fails_for: str) -> Path:
        lines = ["#!/bin/sh", 'echo "$@" >> "%s.log"' % script]
        if fails_for:
            lines.append('case "$*" in *"%s"*) exit 1 ;; esac' % fails_for)
        lines.append("exit %d" % exit_code)
        script.write_text("\n".join(lines) + "\n", encoding="utf-8")
        script.chmod(0o755)
        return script

    def calls(self, script: Path) -> List[str]:
        log = Path(str(script) + ".log")
        return log.read_text(encoding="utf-8").splitlines() if log.exists() else []

    def run_manifests(self, extra: Dict[str, str]) -> "subprocess.CompletedProcess[str]":
        env = {"PATH": str(self.path_without_claude)}
        env.update(extra)
        command = [str(VERIFY), "--manifests"]
        if self.shell:
            command.insert(0, self.shell)
        return subprocess.run(
            command,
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

    def test_the_running_claude_code_wins_over_the_path(self) -> None:
        running = self.fake_claude("claude-b")
        on_path = self.claude_on_path()
        result = self.run_manifests({"CLAUDE_CODE_EXECPATH": str(running)})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(self.calls(running))
        self.assertEqual(self.calls(on_path), [])

    def test_a_stale_execpath_falls_through_to_the_path(self) -> None:
        on_path = self.claude_on_path()
        result = self.run_manifests({"CLAUDE_CODE_EXECPATH": str(self.scratch / "gone")})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(self.calls(on_path))

    def test_an_execpath_that_cannot_run_falls_through_to_the_path(self) -> None:
        on_path = self.claude_on_path()
        not_executable = self.scratch / "claude-plain-file"
        not_executable.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        for stale in (not_executable, self.scratch):
            result = self.run_manifests({"CLAUDE_CODE_EXECPATH": str(stale)})
            self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(self.calls(on_path)), 2 * (1 + len(plugin_directories())))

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

    def test_fails_when_claude_bin_cannot_run(self) -> None:
        not_executable = self.scratch / "claude-plain-file"
        not_executable.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        for broken in (not_executable, self.scratch):
            result = self.run_manifests({"CLAUDE_BIN": str(broken)})
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertIn("Set CLAUDE_BIN", result.stderr)

    def test_fails_when_the_claude_on_path_cannot_run(self) -> None:
        on_path = self.path_without_claude / "claude"
        on_path.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        result = self.run_manifests({})
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("Set CLAUDE_BIN", result.stderr)

    def test_fails_when_the_marketplace_is_invalid(self) -> None:
        claude = self.fake_claude("claude-a", exit_code=1)
        result = self.run_manifests({"CLAUDE_BIN": str(claude)})
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.calls(claude), ["plugin validate . --strict"])

    def test_fails_when_one_plugin_is_invalid(self) -> None:
        last = plugin_directories()[-1]
        claude = self.fake_claude("claude-a", fails_for=last)
        result = self.run_manifests({"CLAUDE_BIN": str(claude)})
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.calls(claude)[-1], "plugin validate %s --strict" % last)

    def test_unknown_option_prints_usage(self) -> None:
        result = self.run_manifests({"CLAUDE_BIN": str(self.fake_claude("claude-a"))})
        self.assertEqual(result.returncode, 0, result.stderr)
        usage = subprocess.run(
            [str(VERIFY), "--nope"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True, timeout=60
        )
        self.assertEqual(usage.returncode, 2)
        self.assertIn("--manifests", usage.stderr)


@unittest.skipUnless(os.access(DASH, os.X_OK), "dash is not installed")
class ManifestStepUnderDashTest(ManifestStepTest):
    shell = DASH


class QuickStepTest(unittest.TestCase):
    shell: Optional[str] = None

    def setUp(self) -> None:
        self.repo = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.repo, ignore_errors=True)
        self.write("scripts/check_repo.py", "")
        self.verify = self.repo / "scripts" / "verify"
        shutil.copy(VERIFY, self.verify)

    def write(self, name: str, text: str) -> None:
        path = self.repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def run_quick(self) -> "subprocess.CompletedProcess[str]":
        command = [str(self.verify), "--quick"]
        if self.shell:
            command.insert(0, self.shell)
        return subprocess.run(
            command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True, timeout=60
        )

    @unittest.skipIf((os.cpu_count() or 1) < 2, "needs two processors")
    def test_the_test_files_run_side_by_side(self) -> None:
        self.write("tests/test_a.py", WAITS_FOR_THE_OTHER % ("a-runs", "b-runs"))
        self.write("tests/test_b.py", WAITS_FOR_THE_OTHER % ("b-runs", "a-runs"))
        result = self.run_quick()
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_the_timed_hook_tests_run_after_the_others_alone(self) -> None:
        self.write("tests/test_a.py", SLOW_PASS % "a-ran")
        self.write("tests/test_hooks.py", FINDS % ("a-ran", "hooks-ran"))
        result = self.run_quick()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue((self.repo / "hooks-ran").exists())

    def test_a_failing_timed_file_fails_the_check(self) -> None:
        self.write("tests/test_a.py", PASSES % "a-ran")
        self.write("tests/test_hooks.py", FAILS % "too slow")
        result = self.run_quick()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("too slow", result.stderr)
        self.assertTrue((self.repo / "a-ran").exists())

    def test_one_failing_file_fails_the_check_and_the_others_still_run(self) -> None:
        self.write("tests/test_a.py", PASSES % "a-ran")
        self.write("tests/test_b.py", FAILS % "the reason")
        self.write("tests/test_c.py", PASSES % "c-ran")
        result = self.run_quick()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("the reason", result.stderr)
        self.assertTrue((self.repo / "a-ran").exists())
        self.assertTrue((self.repo / "c-ran").exists())

    def test_every_file_that_unittest_finds_is_run(self) -> None:
        self.write("tests/test_a.py", PASSES % "a-ran")
        self.write("tests/testguard.py", FAILS % "a name without an underscore")
        self.write("tests/deeper/__init__.py", "")
        self.write("tests/deeper/test_d.py", FAILS % "a file in a package")
        errors = self.run_quick().stderr
        for reason in ("a name without an underscore", "a file in a package"):
            with self.subTest(reason):
                self.assertIn(reason, errors)

    def test_a_failing_repository_check_fails_the_check(self) -> None:
        self.write("scripts/check_repo.py", "raise SystemExit(1)\n")
        self.write("tests/test_a.py", PASSES % "a-ran")
        self.assertNotEqual(self.run_quick().returncode, 0)

    def test_a_missing_tests_folder_fails_the_check(self) -> None:
        self.assertNotEqual(self.run_quick().returncode, 0)


@unittest.skipUnless(os.access(DASH, os.X_OK), "dash is not installed")
class QuickStepUnderDashTest(QuickStepTest):
    shell = DASH


if __name__ == "__main__":
    unittest.main()
