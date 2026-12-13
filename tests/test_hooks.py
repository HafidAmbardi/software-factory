from __future__ import annotations

import datetime
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from typing import Any, Dict, List, Optional, Union

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOOKS_DIR = os.path.join(REPO_ROOT, "plugins", "factory", "hooks")
ON_PROMPT = os.path.join(HOOKS_DIR, "on_prompt.py")
SESSION_START = os.path.join(HOOKS_DIR, "session_start.py")
VERIFY_ON_STOP = os.path.join(HOOKS_DIR, "verify_on_stop.py")
GUARD_BASH = os.path.join(HOOKS_DIR, "guard_bash.py")
ALL_HOOKS = [ON_PROMPT, SESSION_START, VERIFY_ON_STOP, GUARD_BASH]
SESSION_ID = "session-1"

ISOLATED_GIT_ENV = {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}


def isolated_environment(project_dir: str, data_dir: str) -> Dict[str, str]:
    environment = dict(os.environ)
    environment.update(ISOLATED_GIT_ENV)
    environment["CLAUDE_PROJECT_DIR"] = project_dir
    environment["CLAUDE_PLUGIN_DATA"] = data_dir
    return environment


class HookTestCase(unittest.TestCase):
    def setUp(self) -> None:
        project = tempfile.TemporaryDirectory()
        data = tempfile.TemporaryDirectory()
        outside = tempfile.TemporaryDirectory()
        self.addCleanup(project.cleanup)
        self.addCleanup(data.cleanup)
        self.addCleanup(outside.cleanup)
        self.project_dir = os.path.realpath(project.name)
        self.data_dir = os.path.realpath(data.name)
        self.counter_file = os.path.join(os.path.realpath(outside.name), "verify-runs.log")

    def write_config(self, config: Optional[Dict[str, Any]] = None) -> None:
        self.write_file(".factory/config.json", json.dumps(config or {}))

    def write_file(self, relative: str, content: str) -> None:
        path = os.path.join(self.project_dir, relative)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(content)

    def run_hook(self, script: str, payload: Union[Dict[str, Any], str]) -> subprocess.CompletedProcess:
        stdin = payload if isinstance(payload, str) else json.dumps(payload)
        return subprocess.run(
            [sys.executable, script],
            input=stdin,
            capture_output=True,
            text=True,
            env=isolated_environment(self.project_dir, self.data_dir),
            timeout=60,
        )

    def git(self, *args: str) -> None:
        environment = dict(os.environ)
        environment.update(ISOLATED_GIT_ENV)
        subprocess.run(
            ["git"] + list(args),
            cwd=self.project_dir,
            check=True,
            capture_output=True,
            env=environment,
            timeout=30,
        )

    def init_git_repo(self) -> None:
        self.git("init", "-q")
        self.git("config", "user.name", "Test User")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "commit.gpgsign", "false")
        self.write_file(".gitignore", "ignored/\n")
        self.write_file("README.md", "hello\n")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "initial")

    def commit_all(self, message: str) -> None:
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)

    def counting_command(self, body: str) -> str:
        return "echo run >> '{0}'; {1}".format(self.counter_file, body)

    def verify_runs(self) -> int:
        if not os.path.exists(self.counter_file):
            return 0
        with open(self.counter_file, encoding="utf-8") as handle:
            return len(handle.read().splitlines())

    def state_files(self) -> List[str]:
        return sorted(name for name in os.listdir(self.data_dir) if name.startswith("turn-"))

    def read_state(self) -> Dict[str, Any]:
        names = self.state_files()
        self.assertEqual(len(names), 1)
        with open(os.path.join(self.data_dir, names[0]), encoding="utf-8") as handle:
            return json.load(handle)

    def prompt(self, text: str = "What does this module do?") -> subprocess.CompletedProcess:
        return self.run_hook(ON_PROMPT, {"prompt": text, "session_id": SESSION_ID})

    def stop(self, **extra: Any) -> subprocess.CompletedProcess:
        payload: Dict[str, Any] = {"session_id": SESSION_ID}
        payload.update(extra)
        return self.run_hook(VERIFY_ON_STOP, payload)


class NoConfigTest(HookTestCase):
    def test_every_hook_is_silent_without_config(self) -> None:
        payloads = {
            ON_PROMPT: {"prompt": "add a feature", "session_id": SESSION_ID},
            SESSION_START: {"source": "startup"},
            VERIFY_ON_STOP: {"session_id": SESSION_ID},
            GUARD_BASH: {"tool_name": "Bash", "tool_input": {"command": "terraform destroy"}},
        }
        self.init_git_repo()
        self.write_file("README.md", "dirty\n")
        for script in ALL_HOOKS:
            with self.subTest(script=os.path.basename(script)):
                result = self.run_hook(script, payloads[script])
                self.assertEqual(result.returncode, 0)
                self.assertEqual(result.stdout, "")
                self.assertEqual(result.stderr, "")
        self.assertEqual(self.state_files(), [])

    def test_every_hook_exits_zero_on_malformed_stdin(self) -> None:
        self.write_config()
        for script in ALL_HOOKS:
            with self.subTest(script=os.path.basename(script)):
                result = self.run_hook(script, "{not json")
                self.assertEqual(result.returncode, 0)
                self.assertEqual(result.stdout, "")
                self.assertEqual(result.stderr, "")


class OnPromptTest(HookTestCase):
    def test_silent_by_default(self) -> None:
        self.write_config()
        result = self.prompt("Add a login page")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")

    def test_prints_note_for_normal_prompt_in_prompt_mode(self) -> None:
        self.write_config({"routing": {"reminder": "prompt"}})
        result = self.prompt("Add a login page")
        self.assertEqual(result.returncode, 0)
        note = result.stdout.strip()
        self.assertLessEqual(len(note), 250)
        for expected in ("factory:intake", "fast", "bug", "full", "queue"):
            self.assertIn(expected, note)

    def test_silent_for_slash_command(self) -> None:
        self.write_config({"routing": {"reminder": "prompt"}})
        result = self.prompt("   /factory:audit")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")

    def test_silent_when_reminder_is_session_or_off(self) -> None:
        for mode in ("session", "off"):
            with self.subTest(mode=mode):
                self.write_config({"routing": {"reminder": mode}})
                result = self.prompt("Add a login page")
                self.assertEqual(result.returncode, 0)
                self.assertEqual(result.stdout, "")

    def test_reminder_off_still_takes_snapshot(self) -> None:
        self.init_git_repo()
        self.write_config({"routing": {"reminder": "off"}})
        result = self.prompt()
        self.assertEqual(result.stdout, "")
        self.assertTrue(self.read_state()["turn_start_fingerprint"])

    def test_no_snapshot_when_verify_on_stop_is_false(self) -> None:
        self.init_git_repo()
        self.write_config({"hooks": {"verify_on_stop": False}, "routing": {"reminder": "prompt"}})
        result = self.prompt()
        self.assertIn("factory:intake", result.stdout)
        self.assertEqual(self.state_files(), [])

    def test_no_snapshot_outside_git(self) -> None:
        self.write_config({"routing": {"reminder": "prompt"}})
        result = self.prompt()
        self.assertEqual(result.returncode, 0)
        self.assertIn("factory:intake", result.stdout)
        self.assertEqual(self.state_files(), [])

    def test_state_file_name_and_fields(self) -> None:
        self.init_git_repo()
        self.write_config()
        self.prompt()
        names = self.state_files()
        self.assertEqual(len(names), 1)
        self.assertRegex(names[0], r"^turn-[0-9a-f]{12}-session-1\.json$")
        self.assertEqual(
            set(self.read_state()),
            {
                "turn_start_fingerprint",
                "passed_fingerprint",
                "released_fingerprint",
                "blocked_fingerprint",
                "consecutive_blocks",
            },
        )


class SessionStartTest(HookTestCase):
    def write_fresh_records(self) -> None:
        today = datetime.date.today().isoformat()
        self.write_file("docs/factory/audits/{0}.md".format(today), "---\ndate: {0}\n---\n".format(today))
        self.write_file(
            "docs/factory/experiments/0001-first.md",
            "---\nid: 0001\nstatus: proposed\nopened: {0}\nclosed:\n---\n".format(today),
        )

    def startup(self, source: str = "startup") -> subprocess.CompletedProcess:
        result = self.run_hook(SESSION_START, {"source": source, "session_id": SESSION_ID})
        self.assertEqual(result.returncode, 0)
        return result

    def test_prints_routing_note_in_session_mode_which_is_the_default(self) -> None:
        self.write_fresh_records()
        for config in ({"routing": {"reminder": "session"}}, None):
            with self.subTest(config=config):
                self.write_config(config)
                result = self.startup()
                self.assertIn("factory:intake", result.stdout)
                self.assertNotIn("overdue", result.stdout)

    def test_prints_the_routing_note_again_after_compaction(self) -> None:
        self.write_config()
        self.assertIn("factory:intake", self.startup(source="compact").stdout)

    def test_prints_nothing_when_nothing_is_overdue(self) -> None:
        self.write_config({"routing": {"reminder": "off"}})
        self.write_fresh_records()
        self.assertEqual(self.startup().stdout, "")

    def test_header_and_never_lines_when_no_records_exist(self) -> None:
        self.write_config({"routing": {"reminder": "off"}})
        lines = self.startup().stdout.strip().splitlines()
        self.assertEqual(len(lines), 3)
        self.assertIn("not a task", lines[0])
        self.assertIn("/factory:audit", lines[1])
        self.assertIn("none is recorded", lines[1])
        self.assertIn("/factory:improve", lines[2])
        self.assertIn("none is recorded", lines[2])
        for line in lines:
            self.assertNotIn("Run ", line)

    def test_silent_about_audit_when_fresh_audit_exists(self) -> None:
        self.write_config()
        today = datetime.date.today().isoformat()
        self.write_file("docs/factory/audits/{0}.md".format(today), "---\ndate: {0}\n---\n".format(today))
        result = self.startup()
        self.assertNotIn("/factory:audit", result.stdout)
        self.assertIn("/factory:improve", result.stdout)

    def test_reports_overdue_audit_with_its_date(self) -> None:
        self.write_config({"cadence": {"audit_days": 30}})
        old = (datetime.date.today() - datetime.timedelta(days=45)).isoformat()
        older = (datetime.date.today() - datetime.timedelta(days=90)).isoformat()
        self.write_file("docs/factory/audits/{0}.md".format(old), "---\ndate: {0}\n---\n".format(old))
        self.write_file("docs/factory/audits/{0}.md".format(older), "---\ndate: {0}\n---\n".format(older))
        self.write_file("docs/factory/audits/README.md", "not an audit\n")
        audit_lines = [line for line in self.startup().stdout.splitlines() if "/factory:audit" in line]
        self.assertEqual(len(audit_lines), 1)
        self.assertIn(old, audit_lines[0])
        self.assertNotIn("none is recorded", audit_lines[0])

    def test_reports_overdue_experiment_with_its_date(self) -> None:
        self.write_config({"cadence": {"improve_days": 14}, "routing": {"reminder": "off"}})
        today = datetime.date.today().isoformat()
        old = (datetime.date.today() - datetime.timedelta(days=20)).isoformat()
        self.write_file("docs/factory/audits/{0}.md".format(today), "")
        self.write_file("docs/factory/experiments/0001-old.md", "---\nid: 0001\nopened: {0}\n---\n".format(old))
        self.write_file("docs/factory/experiments/README.md", "---\nopened: {0}\n---\n".format(today))
        lines = self.startup().stdout.strip().splitlines()
        self.assertEqual(len(lines), 2)
        self.assertIn("/factory:improve", lines[1])
        self.assertIn(old, lines[1])

    def test_overdue_items_only_on_startup(self) -> None:
        self.write_config({"routing": {"reminder": "off"}})
        for source in ("resume", "clear", "compact"):
            with self.subTest(source=source):
                self.assertEqual(self.startup(source).stdout, "")

    def write_state_file(self, name: str, age_days: float) -> str:
        path = os.path.join(self.data_dir, name)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("{}")
        stamp = time.time() - age_days * 24 * 60 * 60
        os.utime(path, (stamp, stamp))
        return path

    def test_every_session_start_prunes_old_state_files(self) -> None:
        self.write_config()
        for source in ("startup", "resume", "clear", "compact"):
            with self.subTest(source=source):
                old = self.write_state_file("turn-aaaaaaaaaaaa-old.json", 31)
                fresh = self.write_state_file("turn-aaaaaaaaaaaa-fresh.json", 1)
                self.startup(source)
                self.assertFalse(os.path.exists(old))
                self.assertTrue(os.path.exists(fresh))


class FingerprintBudgetTest(HookTestCase):
    def rewrite_keeping_size_and_time(self, name: str, content: str) -> None:
        path = os.path.join(self.project_dir, name)
        details = os.stat(path)
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(content)
        os.utime(path, ns=(details.st_atime_ns, details.st_mtime_ns))

    def test_content_hashing_stops_at_the_budget(self) -> None:
        sys.path.insert(0, HOOKS_DIR)
        try:
            import turn_state
        finally:
            sys.path.remove(HOOKS_DIR)
        self.init_git_repo()
        self.write_file("a.txt", "aaaa")
        self.write_file("b.txt", "bbbb")
        top = turn_state.work_tree_top(self.project_dir)
        original_budget = turn_state.CONTENT_HASH_BUDGET_BYTES
        turn_state.CONTENT_HASH_BUDGET_BYTES = 4
        try:
            before, _ = turn_state.fingerprint(top)
            self.rewrite_keeping_size_and_time("b.txt", "BBBB")
            self.assertEqual(turn_state.fingerprint(top)[0], before)
            self.rewrite_keeping_size_and_time("a.txt", "AAAA")
            self.assertNotEqual(turn_state.fingerprint(top)[0], before)
        finally:
            turn_state.CONTENT_HASH_BUDGET_BYTES = original_budget


class GuardBashTest(HookTestCase):
    def decision_for(self, command: str, tool_name: str = "Bash") -> Optional[str]:
        result = self.run_hook(GUARD_BASH, {"tool_name": tool_name, "tool_input": {"command": command}})
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stderr, "")
        if not result.stdout.strip():
            return None
        output = json.loads(result.stdout)["hookSpecificOutput"]
        self.assertEqual(output["hookEventName"], "PreToolUse")
        self.assertTrue(output["permissionDecisionReason"])
        return output["permissionDecision"]

    def assert_decisions(self, expected: Optional[str], commands: List[str]) -> None:
        for command in commands:
            with self.subTest(command=command):
                self.assertEqual(self.decision_for(command), expected)

    def test_denies_destructive_commands(self) -> None:
        self.write_config()
        self.assert_decisions(
            "deny",
            [
                "terraform destroy -auto-approve",
                "terraform apply -destroy -auto-approve",
                "tofu destroy",
                "pulumi destroy --yes",
                "rm -rf /",
                "rm -rf /*",
                "rm -fr ~",
                "rm -r -f ~/*",
                "sudo rm -rf $HOME",
                "rm -rf .git",
                "psql -c 'drop database prod'",
                "gh repo delete owner/name --yes",
                "git push --force origin main",
                "git push -f origin master",
                "git push origin HEAD:main --force-with-lease",
                "aws rds delete-db-instance --db-instance-identifier prod",
                "aws rds delete-db-cluster --db-cluster-identifier prod",
                "gcloud sql instances delete prod",
                "supabase db reset --linked",
                "railway volume delete",
                "fly apps destroy my-app",
                "flyctl volumes destroy vol_123",
                "kubectl delete namespace prod",
                "kubectl --context prod delete ns staging",
            ],
        )

    def test_asks_for_risky_commands(self) -> None:
        self.write_config()
        self.assert_decisions(
            "ask",
            [
                'psql -c "DROP TABLE users"',
                "psql -c 'drop schema public cascade'",
                'psql -c "TRUNCATE TABLE events"',
                "git reset --hard HEAD~1",
                "git clean -fdx",
                "git push origin feature --force-with-lease",
                "git push -f origin feature",
                "git push origin main-feature --force-with-lease",
                "git branch -D old-feature",
                "npx prisma migrate reset",
                "alembic downgrade base",
                "bin/rails db:drop",
                "rails db:reset",
                "dropdb myapp_dev",
                'grep -r "DROP TABLE" docs/',
            ],
        )

    def test_allows_ordinary_commands(self) -> None:
        self.write_config()
        self.assert_decisions(
            None,
            [
                "rm -rf ./build",
                "rm -rf node_modules",
                "rm -rf ~/projects/tmp",
                "rm -rf /tmp/scratch",
                "rm -rf .github/old",
                "git push origin feature",
                "git reset --soft HEAD~1",
                "git clean -n",
                "git branch -d merged-feature",
                "truncate -s 0 app.log",
                "terraform plan",
                "kubectl get namespaces",
                "ls -la",
            ],
        )

    def start_on_branch(self, name: str) -> None:
        self.init_git_repo()
        self.git("checkout", "-q", "-B", name)
        self.write_config()

    def test_asks_before_a_push_that_names_the_default_branch(self) -> None:
        self.start_on_branch("my-branch")
        self.assert_decisions(
            "ask",
            [
                "git push origin main",
                "git push -u origin main",
                "git push origin HEAD:main",
                "git push origin my-branch:main",
                "git push origin refs/heads/my-branch:refs/heads/main",
                "git push origin +main",
                "git push origin --delete main",
                "git push --all origin",
                "git push --mirror origin",
                "git -C some/dir push origin main",
                "npm test && git push origin main",
                "cd app; git push origin 'main' 2>&1 | tail -3",
                "git push origin master",
            ],
        )

    def test_asks_before_a_bare_push_from_the_default_branch(self) -> None:
        self.start_on_branch("main")
        self.assert_decisions(
            "ask",
            ["git push", "git push origin", "git push -u origin HEAD", "git push --follow-tags", "git push 2>&1 | cat"],
        )

    def test_asks_before_a_merge_on_github(self) -> None:
        self.write_config()
        self.assert_decisions(
            "ask",
            [
                "gh pr merge 3 --merge",
                "gh pr merge --auto --squash",
                "gh api -X PUT repos/o/r/pulls/3/merge",
                "gh api repos/o/r/pulls/3/merge --method PUT -f merge_method=merge",
            ],
        )

    def test_passes_pushes_of_other_branches_and_mere_mentions(self) -> None:
        self.start_on_branch("my-branch")
        self.assert_decisions(
            None,
            [
                "git push",
                "git push origin",
                "git push -u origin HEAD",
                "git push -u origin my-branch",
                "git push origin main-page",
                "git push origin main:backup",
                "git push --tags",
                "git push --dry-run origin main",
                "git fetch origin main",
                "git merge origin/main",
                "gh pr create --base main --title 'Merge later'",
                "gh pr view 3",
                "gh api repos/o/r/pulls/3/commits",
                'git commit -m "Explain why git push origin main asks"',
                'echo "git push origin main"',
                "grep -rn 'gh pr merge' docs/",
            ],
        )

    def test_finds_a_push_or_merge_wherever_a_command_can_start(self) -> None:
        self.start_on_branch("my-branch")
        self.assert_decisions(
            "ask",
            [
                "(cd app && git push origin main)",
                "if git push origin main; then echo ok; fi",
                "if ! git push origin main; then exit 1; fi",
                "timeout 60 git push origin main",
                "git push \\\n  origin main",
                'GIT_SSH_COMMAND="ssh -i key" git push origin main',
                "echo done # don't stop\ngit push origin main",
                "git push origin 'refs/heads/*'",
                "gh -R o/r pr merge 3",
                "gh pr -R o/r merge 3 --squash",
                "gh api \\\n  --method PUT \\\n  /repos/o/r/pulls/3/merge",
                "gh api -X PUT repos/o/r/pulls/$PR/merge",
                "gh api graphql -f query='mutation { mergePullRequest(input: {pullRequestId: \"x\"}) { clientMutationId } }'",
                "gh pr list --json number -q '.[].number' | xargs -n1 gh pr merge --squash",
            ],
        )

    def test_follows_a_branch_change_earlier_in_the_command(self) -> None:
        self.start_on_branch("main")
        self.git("branch", "my-branch")
        self.git("worktree", "add", "-q", os.path.join(self.project_dir, "ignored", "side"), "my-branch")
        self.assert_decisions(
            None,
            [
                "git switch -c fix && git commit -am x && git push -u origin HEAD",
                "git checkout -b fix; git push",
                "git checkout my-branch && git push",
                "cd ignored/side && git push",
                "git -C ignored/side push -u origin HEAD",
            ],
        )
        self.git("checkout", "-q", "-b", "other")
        self.assert_decisions(
            "ask",
            ["git checkout main && git merge --no-ff my-branch && git push", "git switch main; git push origin HEAD"],
        )

    def test_reads_only_refspecs_as_refspecs(self) -> None:
        self.start_on_branch("main")
        self.assert_decisions(
            "ask",
            [
                "git push origin > push.log 2>&1",
                "git push -o ci.skip origin",
                'git push -u origin "$(git branch --show-current)"',
                "git push -u origin $(git rev-parse --abbrev-ref HEAD)",
            ],
        )
        self.assert_decisions(None, ["git push origin my-branch > main", "gh api repos/o/r/pulls/3/merge"])

    def test_passes_every_shape_when_it_is_only_mentioned(self) -> None:
        shapes = [
            "git push origin main",
            "git push -u origin main",
            "git push origin HEAD:main",
            "git push origin my-branch:main",
            "git push origin refs/heads/my-branch:refs/heads/main",
            "git push origin +main",
            "git push origin --delete main",
            "git push --all origin",
            "git -C some/dir push origin main",
            "git push",
            "git push origin",
            "git push -u origin HEAD",
            "npm test && git push origin main",
            "gh pr merge 3 --merge",
            "gh pr merge --auto --squash",
            "gh api -X PUT repos/o/r/pulls/3/merge",
        ]
        self.start_on_branch("main")
        for mention in (
            'echo "{}"',
            "git commit -m 'Run the tests, then {}'",
            'git commit -m "Say why:\n{}\nasks"',
            "cat > notes.md <<'EOF'\nIt isn't run:\n{}\nEOF",
        ):
            self.assert_decisions(None, [mention.format(shape) for shape in shapes])

    def test_a_very_long_command_is_quick(self) -> None:
        self.start_on_branch("my-branch")
        for command in ("git push origin " + "a" * 400000, "git push <<A\n" * 30000, "git push 'x" * 40000):
            started = time.monotonic()
            self.decision_for(command)
            self.assertLess(time.monotonic() - started, 5)

    def test_the_default_branch_can_have_another_name(self) -> None:
        self.start_on_branch("trunk")
        self.assertIsNone(self.decision_for("git push"))
        self.git("symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/trunk")
        self.assert_decisions("ask", ["git push", "git push origin trunk", "git push origin HEAD:trunk"])

    def test_a_named_push_is_recognised_without_a_repository(self) -> None:
        self.write_config()
        self.assertEqual(self.decision_for("git push origin main"), "ask")
        self.assertIsNone(self.decision_for("git push"))

    def test_ignores_other_tools(self) -> None:
        self.write_config()
        self.assertIsNone(self.decision_for("terraform destroy", tool_name="Write"))

    def test_guard_allow_skips_the_guard(self) -> None:
        self.write_config({"guard": {"allow": ["^terraform destroy -target=module\\.scratch", "("]}})
        self.assertIsNone(self.decision_for("terraform destroy -target=module.scratch"))
        self.assertEqual(self.decision_for("terraform destroy"), "deny")

    def test_disabled_guard_does_nothing(self) -> None:
        self.write_config({"hooks": {"guard_bash": False}})
        self.assertIsNone(self.decision_for("rm -rf /"))

    def test_reasons_do_not_mention_the_escape_hatch(self) -> None:
        self.write_config()
        for command in ("terraform destroy", "git reset --hard"):
            with self.subTest(command=command):
                result = self.run_hook(GUARD_BASH, {"tool_name": "Bash", "tool_input": {"command": command}})
                reason = json.loads(result.stdout)["hookSpecificOutput"]["permissionDecisionReason"]
                self.assertNotIn("guard.allow", reason)
                self.assertNotIn("config.json", reason)


class VerifyOnStopTest(HookTestCase):
    def setup_repo(self, command: str, **hooks: Any) -> None:
        self.init_git_repo()
        self.write_config({"verify": {"quick": command}, "hooks": hooks})
        self.commit_all("config")

    def change(self, content: str) -> None:
        self.write_file("feature.txt", content)

    def assert_released(self, result: subprocess.CompletedProcess) -> None:
        self.assertEqual(result.returncode, 0)
        message = json.loads(result.stdout)["systemMessage"]
        self.assertIn("still fails", message)
        self.assertIn("person should look", message)

    def test_question_in_dirty_repo_is_not_blocked(self) -> None:
        self.setup_repo(self.counting_command("exit 1"))
        self.write_file("README.md", "owner's failing work in progress\n")
        self.prompt()
        result = self.stop()
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        self.assertEqual(self.verify_runs(), 0)

    def test_change_during_turn_is_verified_and_blocks(self) -> None:
        self.setup_repo("printf 'x%.0s' $(seq 1 5000); echo; echo LAST-LINE-OF-OUTPUT; exit 3")
        self.prompt()
        self.change("new\n")
        result = self.stop()
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        summary, ownership, tail = result.stderr.split("\n", 2)
        self.assertIn("exit status 3", summary)
        self.assertIn("exit 3", summary)
        self.assertIn("not yours", ownership)
        self.assertIn("person's answer", ownership)
        self.assertIn("stop without more edits", ownership)
        self.assertIn("LAST-LINE-OF-OUTPUT", tail)
        self.assertLessEqual(len(tail), 4000)

    def test_no_change_after_block_releases_without_rerun(self) -> None:
        self.setup_repo(self.counting_command("exit 1"))
        self.prompt()
        self.change("new\n")
        self.assertEqual(self.stop().returncode, 2)
        self.assertEqual(self.verify_runs(), 1)
        self.assert_released(self.stop())
        self.assertEqual(self.verify_runs(), 1)
        after = self.stop()
        self.assertEqual(after.returncode, 0)
        self.assertEqual(after.stdout, "")
        self.assertEqual(self.verify_runs(), 1)

    def test_block_change_block_change_release(self) -> None:
        self.setup_repo(self.counting_command("echo broken; exit 1"), max_stop_blocks=2)
        self.prompt()
        self.change("one\n")
        self.assertEqual(self.stop().returncode, 2)
        self.change("two\n")
        self.assertEqual(self.stop().returncode, 2)
        self.change("three\n")
        self.assert_released(self.stop())
        self.assertEqual(self.verify_runs(), 3)
        state = self.read_state()
        self.assertIsNone(state["turn_start_fingerprint"])
        self.assertIsNone(state["blocked_fingerprint"])
        self.assertEqual(state["consecutive_blocks"], 0)

    def test_pass_then_unchanged_turns_are_skipped(self) -> None:
        self.setup_repo(self.counting_command("exit 0"))
        self.prompt()
        self.change("new\n")
        self.assertEqual(self.stop().returncode, 0)
        self.assertEqual(self.verify_runs(), 1)
        self.prompt()
        self.assertEqual(self.stop().returncode, 0)
        self.assertEqual(self.verify_runs(), 1)
        self.assertIsNone(self.read_state()["turn_start_fingerprint"])
        self.assertEqual(self.stop().returncode, 0)
        self.assertEqual(self.verify_runs(), 1)

    def test_second_prompt_in_open_turn_keeps_snapshot(self) -> None:
        self.setup_repo(self.counting_command("exit 1"))
        self.prompt()
        self.change("new\n")
        self.prompt("and also this")
        self.assertEqual(self.stop().returncode, 2)

    def test_no_snapshot_and_clean_tree_does_nothing(self) -> None:
        self.setup_repo(self.counting_command("exit 1"))
        result = self.stop()
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        self.assertEqual(self.verify_runs(), 0)

    def test_no_snapshot_and_dirty_tree_is_verified(self) -> None:
        self.setup_repo(self.counting_command("exit 1"))
        self.change("new\n")
        self.assertEqual(self.stop().returncode, 2)
        self.assertEqual(self.verify_runs(), 1)

    def test_commit_during_turn_is_verified(self) -> None:
        self.setup_repo(self.counting_command("exit 1"))
        self.prompt()
        self.change("new\n")
        self.commit_all("feature")
        self.assertEqual(self.stop().returncode, 2)
        self.assertEqual(self.verify_runs(), 1)

    def test_max_stop_blocks_zero_never_blocks(self) -> None:
        self.setup_repo(self.counting_command("exit 1"), max_stop_blocks=0)
        self.prompt()
        self.change("new\n")
        self.assert_released(self.stop())
        self.assertEqual(self.verify_runs(), 1)

    def test_stop_hook_active_is_ignored(self) -> None:
        self.setup_repo(self.counting_command("exit 1"))
        self.prompt()
        self.change("new\n")
        self.assertEqual(self.stop(stop_hook_active=True).returncode, 2)
        self.assertEqual(self.verify_runs(), 1)

    def test_missing_verify_script_reports_setup(self) -> None:
        self.setup_repo("scripts/verify --quick")
        self.prompt()
        self.change("new\n")
        result = self.stop()
        self.assertEqual(result.returncode, 0)
        self.assertIn("/factory:setup", json.loads(result.stdout)["systemMessage"])
        self.assertIsNone(self.read_state()["turn_start_fingerprint"])

    def test_untracked_output_of_passing_verify_is_not_rerun(self) -> None:
        self.setup_repo(self.counting_command("echo generated > generated-report.txt"))
        self.prompt()
        self.change("new\n")
        self.assertEqual(self.stop().returncode, 0)
        self.assertTrue(os.path.exists(os.path.join(self.project_dir, "generated-report.txt")))
        self.assertEqual(self.stop().returncode, 0)
        self.assertEqual(self.verify_runs(), 1)

    def test_failing_verify_that_writes_files_releases_without_rerun(self) -> None:
        self.setup_repo(self.counting_command("echo generated > generated-report.txt; exit 1"))
        self.prompt()
        self.change("new\n")
        self.assertEqual(self.stop().returncode, 2)
        self.assert_released(self.stop())
        self.assertEqual(self.verify_runs(), 1)

    def test_undoing_the_change_after_a_block_closes_the_turn(self) -> None:
        self.setup_repo(self.counting_command("exit 1"))
        self.prompt()
        self.change("new\n")
        self.assertEqual(self.stop().returncode, 2)
        self.assertEqual(self.read_state()["consecutive_blocks"], 1)
        os.remove(os.path.join(self.project_dir, "feature.txt"))
        result = self.stop()
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        self.assertEqual(self.verify_runs(), 1)
        state = self.read_state()
        self.assertIsNone(state["turn_start_fingerprint"])
        self.assertIsNone(state["blocked_fingerprint"])
        self.assertEqual(state["consecutive_blocks"], 0)

    def test_environment_prefix_is_not_taken_for_a_missing_script(self) -> None:
        self.setup_repo("SETTING=some/path " + self.counting_command("exit 0"))
        self.prompt()
        self.change("new\n")
        result = self.stop()
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        self.assertEqual(self.verify_runs(), 1)

    def test_ignored_files_do_not_count_as_changes(self) -> None:
        self.setup_repo(self.counting_command("exit 1"))
        self.prompt()
        self.write_file("ignored/cache.bin", "noise\n")
        self.assertEqual(self.stop().returncode, 0)
        self.assertEqual(self.verify_runs(), 0)

    def test_timeout_is_a_failure(self) -> None:
        self.setup_repo("echo started; sleep 10", verify_timeout_seconds=0.5)
        self.prompt()
        self.change("new\n")
        result = self.stop()
        self.assertEqual(result.returncode, 2)
        self.assertIn("timed out", result.stderr)

    def test_disabled_hook_does_nothing(self) -> None:
        self.setup_repo(self.counting_command("exit 1"), verify_on_stop=False)
        self.change("new\n")
        self.assertEqual(self.stop().returncode, 0)
        self.assertEqual(self.verify_runs(), 0)

    def test_empty_quick_command_does_nothing(self) -> None:
        self.init_git_repo()
        self.write_config({"verify": {"quick": ""}})
        result = self.stop()
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")

    def test_non_git_directory_does_nothing(self) -> None:
        self.write_config({"verify": {"quick": self.counting_command("exit 1")}})
        self.write_file("file.txt", "content\n")
        self.prompt()
        result = self.stop()
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        self.assertEqual(result.stderr, "")
        self.assertEqual(self.verify_runs(), 0)


class HooksManifestTest(unittest.TestCase):
    def test_manifest_names_existing_executable_scripts(self) -> None:
        with open(os.path.join(HOOKS_DIR, "hooks.json"), encoding="utf-8") as handle:
            manifest = json.load(handle)
        for event in ("SessionStart", "UserPromptSubmit", "PreToolUse", "Stop"):
            command = manifest["hooks"][event][0]["hooks"][0]["command"]
            script = command.split("/hooks/")[1].rstrip('"')
            path = os.path.join(HOOKS_DIR, script)
            self.assertTrue(os.path.isfile(path), path)
            self.assertTrue(os.access(path, os.X_OK), path)
        self.assertIn("on_prompt.py", manifest["hooks"]["UserPromptSubmit"][0]["hooks"][0]["command"])


if __name__ == "__main__":
    unittest.main()
