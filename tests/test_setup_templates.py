"""Tests for the files that setup copies into a product repo."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from typing import List, Optional

ROOT = Path(__file__).resolve().parents[1]
SETUP = ROOT / "plugins" / "factory" / "skills" / "setup"
TEMPLATES = SETUP / "templates"
DASH = "/bin/dash"
GIT = shutil.which("git") or "git"
SECRET = "api_key = live-1234\n"
NOT_CONFIGURED = "no quick checks are configured yet"
NO_SCAN = "pushes without a secret scan"
NOT_SCANNED = "no secret scan ran"
SCAN_COMMAND = re.compile(r'betterleaks (?:git|dir) [.\w]+ (-[^`"\n]*)')
SCAN_FLAGS = "--redact --ignore-gitleaks-allow --report-format json --report-path -"
GLOB_PARTS = {"**/": "(?:.*/)?", "**": ".*", "*": "[^/]*"}

# Reads commits only, takes the range from --log-opts and exits with 1 on a hit, as Betterleaks 1.10.1 does.
FAKE_BETTERLEAKS = r"""#!/bin/sh
range="--full-history --all"
for argument in "$@"; do
  case "$argument" in --log-opts=*) range="${argument#--log-opts=}" ;; esac
done
cat >/dev/null
if git log -p -U0 $range | grep -q "^+.*api_key"; then
  echo '[{"Fingerprint": "app.py:generic-api-key:1"}]'
  exit 1
fi
echo '[]'
"""


def matches_glob(glob: str, path: str) -> bool:
    pattern = "".join(GLOB_PARTS.get(part, re.escape(part)) for part in re.split(r"(\*\*/|\*\*|\*)", glob))
    return re.fullmatch(pattern, path) is not None


def write_executable(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    path.chmod(0o755)


def run_in(directory: Path, command: List[str], path: str = "/usr/bin:/bin") -> "subprocess.CompletedProcess[str]":
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    env.update({
        "PATH": path,
        "HOME": tempfile.gettempdir(),
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_AUTHOR_NAME": "Test",
        "GIT_AUTHOR_EMAIL": "test@example.com",
        "GIT_COMMITTER_NAME": "Test",
        "GIT_COMMITTER_EMAIL": "test@example.com",
    })
    return subprocess.run(
        command, cwd=str(directory), env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        universal_newlines=True, timeout=60,
    )


def build_remote_and_clone(base: Path, shell: str) -> None:
    def git(directory: Path, *arguments: str) -> None:
        run_in(directory, [GIT, *arguments]).check_returncode()

    clone = base / "clone"
    git(base, "init", "-q", "--bare", "-b", "main", "remote.git")
    git(base, "init", "-q", "-b", "main", "clone")
    git(clone, "remote", "add", "origin", "../remote.git")
    (clone / "app.py").write_text("before setup\n", encoding="utf-8")
    git(clone, "add", "-A")
    git(clone, "commit", "-q", "-m", "Before setup")
    git(clone, "branch", "before-setup")
    (clone / ".factory").mkdir()
    shutil.copy(TEMPLATES / ".factory" / "checks.json", clone / ".factory" / "checks.json")
    write_executable(clone / "scripts" / "checks.py", (TEMPLATES / "scripts" / "checks.py").read_text(encoding="utf-8"))
    for name in ("verify", "pre-push"):
        text = (TEMPLATES / "scripts" / name).read_text(encoding="utf-8")
        write_executable(clone / "scripts" / name, text.replace("#!/bin/sh", "#!" + shell, 1))
    git(clone, "add", "-A")
    git(clone, "commit", "-q", "-m", "After setup")
    git(clone, "push", "-q", "origin", "main", "before-setup")


class PushScanTest(unittest.TestCase):
    shell = "/bin/sh"
    seed: Path

    @classmethod
    def setUpClass(cls) -> None:
        cls.seed = Path(tempfile.mkdtemp())
        cls.addClassCleanup(shutil.rmtree, cls.seed, ignore_errors=True)
        build_remote_and_clone(cls.seed, cls.shell)

    def setUp(self) -> None:
        scratch = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, scratch, ignore_errors=True)
        self.base = scratch / "base"
        shutil.copytree(self.seed, self.base)
        self.clone = self.base / "clone"
        write_executable(self.base / "bin" / "betterleaks", FAKE_BETTERLEAKS)
        self.path = "%s:/usr/bin:/bin" % (self.base / "bin")
        self.no_tools = self.base / "no-tools"
        self.no_tools.mkdir()

    def git(self, directory: Path, *arguments: str) -> str:
        result = run_in(directory, [GIT, *arguments], self.path)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout.strip()

    def commit(self, directory: Path, name: str, text: str) -> None:
        (directory / name).write_text(text, encoding="utf-8")
        self.git(directory, "add", "-A")
        self.git(directory, "commit", "-q", "-m", "Change " + name)

    def verify(self, directory: Path) -> str:
        result = run_in(directory, ["scripts/verify", "--quick"], self.path)
        self.assertIn(NOT_CONFIGURED, result.stderr)
        return result.stderr

    def push(self, directory: Path, *arguments: str, path: Optional[str] = None) -> "subprocess.CompletedProcess[str]":
        return run_in(directory, [GIT, "push", "origin", *arguments], path or self.path)

    def remote_branches(self) -> List[str]:
        return self.git(self.base / "remote.git", "for-each-ref", "--format=%(refname:short)").splitlines()

    def assert_stopped(self, directory: Path, branch: str) -> None:
        result = self.push(directory, branch)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("nothing was pushed", result.stderr)
        self.assertNotIn(branch, self.remote_branches())

    def start_branch(self, directory: Path, branch: str) -> None:
        self.git(directory, "checkout", "-q", "-b", branch, "origin/main")

    def test_a_commit_that_holds_a_secret_is_not_pushed(self) -> None:
        self.assertNotIn(NO_SCAN, self.verify(self.clone))
        self.start_branch(self.clone, "leak")
        self.commit(self.clone, "app.py", SECRET)
        self.assert_stopped(self.clone, "leak")

    def test_a_clean_commit_is_pushed(self) -> None:
        self.verify(self.clone)
        self.start_branch(self.clone, "clean")
        self.commit(self.clone, "app.py", "print()\n")
        result = self.push(self.clone, "clean")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("clean", self.remote_branches())

    def test_deleting_the_secret_in_a_later_commit_is_not_enough(self) -> None:
        self.verify(self.clone)
        self.start_branch(self.clone, "leak")
        self.commit(self.clone, "app.py", SECRET)
        self.commit(self.clone, "app.py", "print()\n")
        self.assert_stopped(self.clone, "leak")

    def test_a_commit_that_the_remote_already_has_is_not_scanned_again(self) -> None:
        self.start_branch(self.clone, "old-leak")
        self.commit(self.clone, "app.py", SECRET)
        self.git(self.clone, "push", "-q", "origin", "old-leak")
        self.verify(self.clone)
        self.commit(self.clone, "README.md", "print()\n")
        result = self.push(self.clone, "old-leak")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_a_secret_that_only_another_remote_has_is_not_pushed(self) -> None:
        self.git(self.base, "init", "-q", "--bare", "-b", "main", "public.git")
        self.git(self.clone, "remote", "add", "public", "../public.git")
        self.verify(self.clone)
        self.start_branch(self.clone, "leak")
        self.commit(self.clone, "app.py", SECRET)
        self.git(self.clone, "push", "-q", "--no-verify", "origin", "leak")
        result = run_in(self.clone, [GIT, "push", "public", "leak"], self.path)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.git(self.base / "public.git", "for-each-ref"), "")

    def test_a_commit_named_by_an_expression_with_spaces_is_scanned(self) -> None:
        self.verify(self.clone)
        self.start_branch(self.clone, "leak")
        self.commit(self.clone, "app.py", SECRET)
        self.git(self.clone, "commit", "-q", "--allow-empty", "-m", "Fix main menu")
        self.assertNotEqual(self.push(self.clone, ":/Fix main menu:refs/heads/topic").returncode, 0)
        self.assertNotIn("topic", self.remote_branches())

    def test_every_branch_of_one_push_is_scanned(self) -> None:
        self.verify(self.clone)
        for branch, text in (("a-clean", "print()\n"), ("b-leak", SECRET), ("c-clean", "print()\n")):
            self.start_branch(self.clone, branch)
            self.commit(self.clone, "app.py", text)
        result = self.push(self.clone, "a-clean", "b-leak", "c-clean")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.remote_branches(), ["before-setup", "main"])

    def test_a_missing_scanner_stops_a_push_but_not_a_deletion(self) -> None:
        self.verify(self.clone)
        deletion = self.push(self.clone, "--delete", "before-setup", path=str(self.no_tools))
        self.assertEqual(deletion.returncode, 0, deletion.stderr)
        self.start_branch(self.clone, "unscanned")
        self.commit(self.clone, "app.py", "print()\n")
        self.assertNotEqual(self.push(self.clone, "unscanned", path=str(self.no_tools)).returncode, 0)
        self.assertEqual(self.remote_branches(), ["main"])

    def test_one_verify_run_in_a_worktree_covers_every_worktree(self) -> None:
        self.git(self.clone, "worktree", "add", "-q", "-b", "in-worktree", "../worktree", "origin/main")
        worktree = self.base / "worktree"
        self.assertNotIn(NO_SCAN, self.verify(worktree))
        self.start_branch(self.clone, "in-clone")
        for directory, branch in ((worktree, "in-worktree"), (self.clone, "in-clone")):
            self.commit(directory, "app.py", SECRET)
            self.assert_stopped(directory, branch)

    def test_a_fresh_clone_is_covered_once_verify_has_run(self) -> None:
        self.git(self.base, "clone", "-q", "remote.git", "fresh")
        fresh = self.base / "fresh"
        self.verify(fresh)
        self.start_branch(fresh, "leak")
        self.commit(fresh, "app.py", SECRET)
        self.assert_stopped(fresh, "leak")

    def test_a_clone_without_a_hooks_folder_is_covered_too(self) -> None:
        hooks = self.clone / ".git" / "hooks"
        shutil.rmtree(hooks)
        self.assertNotIn(NO_SCAN, self.verify(self.clone))
        self.assertTrue((hooks / "pre-push").is_file())

    def test_a_branch_from_before_setup_can_still_be_pushed(self) -> None:
        self.verify(self.clone)
        self.git(self.clone, "checkout", "-q", "before-setup")
        self.commit(self.clone, "app.py", "print()\n")
        result = self.push(self.clone, "before-setup")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(NOT_SCANNED, result.stderr)

    def test_a_push_from_another_folder_says_that_nothing_was_scanned(self) -> None:
        self.verify(self.clone)
        self.start_branch(self.clone, "elsewhere")
        self.commit(self.clone, "app.py", "print()\n")
        command = [GIT, "--git-dir=%s" % (self.clone / ".git"), "push", "origin", "elsewhere"]
        self.assertIn(NOT_SCANNED, run_in(self.base / "bin", command, self.path).stderr)
        self.assertNotIn(NOT_SCANNED, self.push(self.clone, "elsewhere:again").stderr)

    def test_a_hook_manager_that_passes_no_refs_still_gets_a_scan(self) -> None:
        self.start_branch(self.clone, "leak")
        self.commit(self.clone, "app.py", "print()\n")
        self.assertEqual(run_in(self.clone, ["scripts/pre-push"], self.path).returncode, 0)
        self.commit(self.clone, "app.py", SECRET)
        self.assertNotEqual(run_in(self.clone, ["scripts/pre-push"], self.path).returncode, 0)

    def test_the_commit_that_the_pre_commit_framework_names_is_scanned(self) -> None:
        self.start_branch(self.clone, "leak")
        self.commit(self.clone, "app.py", SECRET)
        named = ["PRE_COMMIT_TO_REF=%s" % self.git(self.clone, "rev-parse", "leak"), "PRE_COMMIT_REMOTE_NAME=origin"]
        self.git(self.clone, "checkout", "-q", "main")
        self.assertEqual(run_in(self.clone, ["scripts/pre-push"], self.path).returncode, 0)
        self.assertNotEqual(run_in(self.clone, ["env", *named, "scripts/pre-push"], self.path).returncode, 0)

    def test_a_hook_that_is_already_there_is_kept_and_reported(self) -> None:
        hook = self.clone / ".git" / "hooks" / "pre-push"
        write_executable(hook, "#!/bin/sh\nexit 0\n")
        self.assertIn(NO_SCAN, self.verify(self.clone))
        self.assertEqual(hook.read_text(encoding="utf-8"), "#!/bin/sh\nexit 0\n")
        write_executable(hook, "#!/bin/sh\nexec scripts/pre-push\n")
        self.assertNotIn(NO_SCAN, self.verify(self.clone))

    def test_a_shared_hooks_folder_gets_no_file_and_is_reported(self) -> None:
        shared = self.base / "company-hooks"
        shared.mkdir()
        self.git(self.clone, "config", "core.hooksPath", str(shared))
        self.assertIn(NO_SCAN, self.verify(self.clone))
        self.assertEqual(list(shared.iterdir()), [])

    def test_a_hooks_folder_that_cannot_be_written_is_reported(self) -> None:
        hooks = self.clone / ".git" / "hooks"
        hooks.chmod(0o555)
        self.addCleanup(hooks.chmod, 0o755)
        if os.access(hooks, os.W_OK):
            self.skipTest("this user can write to a read-only folder")
        self.assertIn(NO_SCAN, self.verify(self.clone))

    def test_verify_runs_outside_a_repository(self) -> None:
        shutil.copytree(self.clone / "scripts", self.base / "export" / "scripts")
        shutil.copytree(self.clone / ".factory", self.base / "export" / ".factory")
        self.assertNotIn(NO_SCAN, self.verify(self.base / "export"))


@unittest.skipUnless(os.access(DASH, os.X_OK), "dash is not installed")
class PushScanUnderDashTest(PushScanTest):
    shell = DASH


class ScanCommandTest(unittest.TestCase):
    def test_every_scan_prints_the_redacted_report_and_takes_no_other_flag(self) -> None:
        sources = sorted((SETUP / "playbooks").glob("*.md")) + [TEMPLATES / "scripts" / "pre-push"]
        scans = [(path.name, flags) for path in sources for flags in SCAN_COMMAND.findall(path.read_text(encoding="utf-8"))]
        self.assertEqual({name for name, _ in scans}, {"git-github.md", "python.md", "typescript.md", "pre-push"})
        for name, flags in scans:
            with self.subTest(source=name):
                self.assertEqual(flags.rstrip(" \\"), SCAN_FLAGS)


class DefaultSettingsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.template = json.loads((TEMPLATES / ".factory" / "config.json").read_text(encoding="utf-8"))
        reference = (ROOT / "docs" / "reference.md").read_text(encoding="utf-8")
        section = reference.split("\n## 2. `.factory/config.json`\n", 1)[1]
        self.documented = json.loads(section.split("```json\n", 1)[1].split("```", 1)[0])

    def test_the_template_states_the_defaults_of_the_reference(self) -> None:
        self.assertEqual(self.template["pull_requests"].pop("gate"), "python3 scripts/checks.py gate")
        self.assertEqual(self.documented["pull_requests"].pop("gate"), "")
        self.assertEqual(self.template, {key: self.documented[key] for key in self.documented if key not in ("budget", "scout")})

    def test_a_file_that_decides_a_check_is_a_risk_path(self) -> None:
        for path in (
            "REVIEW.md",
            "scripts/verify",
            "scripts/checks.py",
            ".factory/checks.json",
            "scripts/pre-push",
            "scripts/checks/no_float_money.py",
            "eslint-rules/no-float-money.js",
            ".betterleaksignore",
            ".betterleaks.toml",
            ".gitleaksignore",
            "zizmor.yml",
            "osv-scanner.toml",
            "packages/web/osv-scanner.toml",
        ):
            with self.subTest(path=path):
                self.assertTrue(any(matches_glob(glob, path) for glob in self.template["risk_paths"]))


if __name__ == "__main__":
    unittest.main()
