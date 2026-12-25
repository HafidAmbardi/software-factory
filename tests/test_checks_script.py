"""Tests for the check runner that setup copies into a product repo."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "plugins" / "factory" / "skills" / "setup" / "templates" / "scripts" / "checks.py"
PICTURE = b"\x89PNG\r\n\x1a\n picture"
SETTINGS: Dict[str, Any] = {
    "shared": ["tools.lock"],
    "inert": ["notes/**"],
    "checks": [
        {"name": "api", "run": "echo api >> \"$RAN\"; ! grep -rq broken api", "inputs": ["api/**", "!api/**/*.md"]},
        {"name": "web", "run": "echo web >> \"$RAN\"", "inputs": ["web/**"]},
        {"name": "links", "run": "echo links >> \"$RAN\"", "inputs": ["**"], "quick": False},
    ],
    "proof": {"screens": ["web/**"], "behaviour": ["api/**"]},
}


class ChecksCase(unittest.TestCase):
    def setUp(self) -> None:
        self.base = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.base, ignore_errors=True)
        self.repo = self.base / "repo"
        self.ran = self.base / "ran"
        self.ran.write_text("")
        self.env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
        self.env.update({
            "RAN": str(self.ran), "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_AUTHOR_NAME": "Test", "GIT_AUTHOR_EMAIL": "test@example.com",
            "GIT_COMMITTER_NAME": "Test", "GIT_COMMITTER_EMAIL": "test@example.com",
        })
        self.repo.mkdir()
        self.git("init", "-q", "-b", "main")
        self.write("scripts/checks.py", SCRIPT.read_text(encoding="utf-8"))
        self.settings(SETTINGS)
        for path in ("api/main.txt", "api/guide.md", "web/page.txt", "notes/idea.txt", "tools.lock"):
            self.write(path, "first\n")
        self.commit("first")
        self.git("update-ref", "refs/remotes/origin/main", "HEAD")
        self.git("checkout", "-q", "-b", "work")

    def git(self, *arguments: str) -> str:
        result = subprocess.run(
            ["git", *arguments], cwd=str(self.repo), env=self.env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            universal_newlines=True, timeout=60,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout.strip()

    def write(self, path: str, text: str) -> None:
        target = self.repo / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")

    def settings(self, value: Any) -> None:
        self.write(".factory/checks.json", json.dumps(value))

    def commit(self, message: str) -> None:
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)

    def checks(self, *arguments: str, root: Any = None) -> "subprocess.CompletedProcess[str]":
        folder = root or self.repo
        return subprocess.run(
            [sys.executable, str(folder / "scripts" / "checks.py"), *arguments], cwd=str(folder), env=self.env,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True, timeout=120,
        )

    def ran_by(self, *arguments: str, status: int = 0, root: Any = None) -> List[str]:
        self.ran.write_text("")
        result = self.checks(*arguments, root=root)
        self.assertEqual(result.returncode, status, result.stdout + result.stderr)
        return sorted(self.ran.read_text().split())


class RunTest(ChecksCase):
    def test_every_check_runs_once_for_one_state(self) -> None:
        self.assertEqual(self.ran_by("run"), ["api", "links", "web"])
        self.assertEqual(self.ran_by("run"), [])

    def test_a_change_runs_only_the_checks_that_read_it(self) -> None:
        self.ran_by("run")
        self.write("web/page.txt", "second\n")
        self.assertEqual(self.ran_by("run"), ["links", "web"])

    def test_a_new_file_and_a_deleted_file_are_changes(self) -> None:
        self.ran_by("run")
        self.write("api/new.txt", "new\n")
        self.assertEqual(self.ran_by("run"), ["api", "links"])
        (self.repo / "api/main.txt").unlink()
        self.assertEqual(self.ran_by("run"), ["api", "links"])

    def test_the_mode_of_a_file_is_part_of_its_content(self) -> None:
        self.ran_by("run")
        (self.repo / "api/main.txt").chmod(0o755)
        self.assertEqual(self.ran_by("run"), ["api", "links"])

    def test_a_file_that_nothing_names_runs_everything(self) -> None:
        self.ran_by("run")
        self.write("surprise.cfg", "new\n")
        self.assertEqual(self.ran_by("run"), ["api", "links", "web"])

    def test_a_shared_file_runs_everything(self) -> None:
        self.ran_by("run")
        self.write("tools.lock", "second\n")
        self.assertEqual(self.ran_by("run"), ["api", "links", "web"])

    def test_an_inert_file_runs_only_the_check_of_everything(self) -> None:
        self.ran_by("run")
        self.write("notes/idea.txt", "second\n")
        self.assertEqual(self.ran_by("run"), ["links"])

    def test_a_file_taken_out_of_its_check_runs_everything(self) -> None:
        self.ran_by("run")
        self.write("api/guide.md", "second\n")
        self.assertEqual(self.ran_by("run"), ["api", "links", "web"])

    def test_a_changed_command_runs_again(self) -> None:
        self.ran_by("run")
        changed = json.loads(json.dumps(SETTINGS))
        changed["checks"][1]["run"] += "; true"
        changed["inert"].append(".factory/checks.json")
        self.settings(changed)
        self.assertIn("web", self.ran_by("run"))

    def test_a_failure_is_shown_and_never_remembered(self) -> None:
        self.write("api/main.txt", "broken\n")
        self.assertIn("api", self.ran_by("run", status=1))
        self.assertEqual(self.ran_by("run", status=1), ["api"])

    def test_the_fixed_state_before_a_failure_is_still_known(self) -> None:
        self.ran_by("run")
        self.write("api/main.txt", "broken\n")
        self.ran_by("run", status=1)
        self.write("api/main.txt", "first\n")
        self.assertEqual(self.ran_by("run"), [])

    def test_a_pass_is_not_remembered_when_the_inputs_moved(self) -> None:
        moving = {"checks": [{"name": "moving", "run": "echo moving >> \"$RAN\"; date >> api/main.txt; sleep 1", "inputs": ["**"]}]}
        self.settings(moving)
        self.assertEqual(self.ran_by("run"), ["moving"])
        self.assertEqual(self.ran_by("run"), ["moving"])

    def test_a_pass_counts_in_every_worktree_of_the_clone(self) -> None:
        self.ran_by("run")
        other = self.base / "other"
        self.git("worktree", "add", "-q", "-b", "other", str(other))
        self.assertEqual(self.ran_by("run", root=other), [])
        (other / "web/page.txt").write_text("second\n")
        self.assertEqual(self.ran_by("run", root=other), ["links", "web"])
        self.assertEqual(self.ran_by("run"), [])

    def test_running_leaves_the_index_alone(self) -> None:
        self.write("web/new.txt", "new\n")
        before = self.git("status", "--porcelain")
        self.ran_by("run")
        self.assertEqual(self.git("status", "--porcelain"), before)

    def test_a_check_that_reads_the_outside_world_expires(self) -> None:
        self.settings({"checks": [{"name": "advisories", "run": "echo advisories >> \"$RAN\"", "inputs": ["**"], "max_age_hours": 1}]})
        self.ran_by("run")
        self.assertEqual(self.ran_by("run"), [])
        for path in (self.repo / ".git/factory-checks").glob("pass-*.json"):
            path.write_text(json.dumps({"at": time.time() - 3700}))
        self.assertEqual(self.ran_by("run"), ["advisories"])

    def test_an_edit_of_the_same_size_in_the_same_second_is_seen(self) -> None:
        for attempt in range(5):
            self.write("api/main.txt", "broken%d\n" % attempt)
            self.commit("break it")
            self.write("api/main.txt", "fixed!%d\n" % attempt)
            self.ran_by("run")
            self.assertIn("not passed on the content of HEAD: api", self.checks("gate").stdout)

    def test_a_failure_takes_back_an_earlier_pass(self) -> None:
        flag = self.base / "down"
        self.settings({"checks": [{"name": "site", "run": "test ! -e ../down", "inputs": ["**"]}]})
        self.ran_by("run")
        flag.write_text("")
        self.ran_by("run", "--fresh", status=1)
        self.ran_by("run", status=1)

    def test_an_edit_inside_a_submodule_is_never_remembered(self) -> None:
        self.git("-c", "protocol.file.allow=always", "clone", "-q", str(self.repo), str(self.repo / "web/part"))
        self.commit("add a part")
        self.ran_by("run")
        self.assertEqual(self.ran_by("run"), [])
        self.write("web/part/web/page.txt", "edited\n")
        self.assertEqual(self.ran_by("run"), ["links", "web"])
        self.assertEqual(self.ran_by("run"), ["links", "web"])

    def test_a_check_that_runs_alone_runs_before_the_others(self) -> None:
        order = "echo %s >> \"$RAN\""
        self.settings({"jobs": 4, "checks": [
            {"name": "reads", "run": order % "reads", "inputs": ["**"]},
            {"name": "writes", "run": "sleep 0.3; " + order % "writes", "inputs": ["**"], "alone": True},
        ]})
        self.assertEqual(self.checks("run").returncode, 0)
        self.assertEqual(self.ran.read_text().split(), ["writes", "reads"])

    def test_a_file_that_a_lone_check_writes_is_read_again(self) -> None:
        self.settings({"shared": [".factory/**", "scripts/**"], "inert": ["notes/**"], "checks": [
            {"name": "gen", "run": "cat notes/source > web/gen.txt", "inputs": ["api/**"], "alone": True, "varies_with": "cat notes/source"},
            {"name": "web", "run": "! grep -q broken web/gen.txt", "inputs": ["web/**"]},
        ]})
        self.write("notes/source", "good")
        self.ran_by("run")
        self.write("notes/source", "broken")
        self.assertIn("FAIL web", self.checks("run").stdout)

    def test_settings_that_would_silently_match_nothing_are_refused(self) -> None:
        check = {"name": "a", "run": "true", "inputs": ["**"]}
        for settings in (
            {"checks": [dict(check, inputs=["web/*.{ts,js}"])]},
            {"checks": [check], "proof": {"behavior": ["api/**"]}},
            {"checks": [check], "proof": {"screens": ["web/*.{ts,js}"]}},
            {"checks": [check], "ignored": ["notes/**"]},
            {"checks": [dict(check, alone="true")]},
        ):
            self.settings(settings)
            self.assertEqual(self.checks("run").returncode, 2, settings)

    def test_only_the_quick_run_runs_the_related_tests(self) -> None:
        run = "echo %s >> \"$RAN\""
        self.settings({"checks": [
            {"name": "related", "run": run % "related", "inputs": ["**"], "quick": "only"},
            {"name": "all", "run": run % "all", "inputs": ["**"], "quick": False},
        ]})
        self.commit("settings")
        self.assertEqual(self.ran_by("run"), ["all"])
        self.assertNotIn("not passed", self.checks("gate").stdout)
        self.assertEqual(self.ran_by("run", "--quick"), ["related"])

    def test_what_a_check_varies_with_is_an_input(self) -> None:
        self.settings({"checks": [{"name": "compare", "run": "echo compare >> \"$RAN\"", "inputs": ["api/**"], "varies_with": "cat ../base"}]})
        self.ran_by("run", status=2)
        (self.base / "base").write_text("one")
        self.assertEqual(self.ran_by("run"), ["compare"])
        self.assertEqual(self.ran_by("run"), [])
        (self.base / "base").write_text("two")
        self.assertEqual(self.ran_by("run"), ["compare"])

    def test_quick_fresh_and_only(self) -> None:
        self.assertEqual(self.ran_by("run", "--quick"), ["api", "web"])
        self.assertEqual(self.ran_by("run"), ["links"])
        self.assertEqual(self.ran_by("run", "--fresh"), ["api", "links", "web"])
        self.assertEqual(self.ran_by("run", "--fresh", "--only", "web"), ["web"])
        self.ran_by("run", "--only", "nothing", status=2)

    def test_checks_run_side_by_side_when_asked(self) -> None:
        slow = [{"name": name, "run": "sleep 1; echo %s >> \"$RAN\"" % name, "inputs": ["**"]} for name in "abcd"]
        self.settings({"jobs": 4, "checks": slow})
        started = time.monotonic()
        self.assertEqual(self.ran_by("run"), ["a", "b", "c", "d"])
        self.assertLess(time.monotonic() - started, 3.5)

    def test_setup_runs_only_when_a_check_runs(self) -> None:
        self.settings(dict(SETTINGS, setup=["echo setup >> \"$RAN\""]))
        self.assertIn("setup", self.ran_by("run"))
        self.assertEqual(self.ran_by("run"), [])

    def test_broken_settings_are_refused(self) -> None:
        for value in (
            {"checks": [{"name": "a", "run": "true"}]},
            {"checks": [{"name": "a", "run": "true", "inputs": ["!b"]}]},
            {"checks": [{"name": "a", "run": "true", "inputs": ["b"], "input": ["c"]}]},
            {"checks": [{"name": "a", "run": "true", "inputs": ["b"]}] * 2},
            [],
        ):
            self.settings(value)
            self.assertEqual(self.checks("run").returncode, 2, value)
        self.settings({"checks": []})
        self.assertEqual(self.checks("run").returncode, 1)


class GateTest(ChecksCase):
    def missing(self) -> str:
        result = self.checks("gate")
        self.assertEqual(result.returncode, 1 if "MISSING" in result.stdout else 0, result.stdout + result.stderr)
        return result.stdout

    def review(self) -> None:
        report = self.base / "review.md"
        report.write_text("Nothing found.\n")
        self.assertEqual(self.checks("record", "review", str(report)).returncode, 0)

    def proof(self, text: str, **files: bytes) -> "subprocess.CompletedProcess[str]":
        folder = self.base / "proof"
        shutil.rmtree(folder, ignore_errors=True)
        folder.mkdir()
        (folder / "README.md").write_text(text)
        for name, content in files.items():
            (folder / name.replace("_", ".")).write_bytes(content)
        return self.checks("record", "proof", str(folder))

    def test_a_change_of_a_screen_needs_checks_review_and_a_picture(self) -> None:
        self.write("web/page.txt", "second\n")
        self.commit("change the page")
        report = self.missing()
        for part in ("not passed", "reviewed", "no proof"):
            self.assertIn(part, report)
        self.ran_by("run")
        self.review()
        self.assertIn("screenshots", self.missing())
        steps = "| Failed sign-in with a wrong password | a message | a message | PASS | ![page](page.png) |"
        self.assertEqual(self.proof(steps, page_png=PICTURE).returncode, 0)
        self.assertNotIn("MISSING", self.missing())

    def test_work_that_is_not_committed_does_not_count(self) -> None:
        self.write("notes/idea.txt", "second\n")
        self.commit("change a note")
        self.review()
        self.ran_by("run")
        self.assertNotIn("MISSING", self.missing())
        self.write("api/main.txt", "broken\n")
        self.commit("break it")
        self.write("api/main.txt", "first\n")
        self.ran_by("run")
        self.assertIn("not passed on the content of HEAD: api", self.missing())

    def test_weak_proof_is_refused(self) -> None:
        self.write("web/page.txt", "second\n")
        self.commit("change the page")
        for text, files in (
            ("It works.", {}),
            ("![page](page.png)", {}),
            ("![page](page.png)", {"page_png": b""}),
            ("[log](log.txt)", {"log_txt": b"200 OK"}),
            ("| open | a page | an error | **FAIL** | ![page](page.png)", {"page_png": PICTURE}),
            ("| open | a page | an error | Failed | ![page](page.png)", {"page_png": PICTURE}),
            ("| open | a page | an error | \u274c FAIL | ![page](page.png)", {"page_png": PICTURE}),
        ):
            self.assertEqual(self.proof(text, **files).returncode, 1, text)
        self.assertIn("no proof", self.missing())

    def test_the_gate_stays_closed_while_no_check_is_configured(self) -> None:
        for checks in ([], [{"name": "a", "run": "false", "inputs": ["**"], "quick": "only"}]):
            self.settings({"checks": checks})
            self.commit("no full checks")
            self.review()
            self.assertIn("no checks are configured", self.missing())

    def test_a_review_of_a_merge_commit_counts(self) -> None:
        self.write("notes/idea.txt", "second\n")
        self.commit("change a note")
        self.git("checkout", "-q", "main")
        self.write("notes/other.txt", "other\n")
        self.commit("other work")
        self.git("update-ref", "refs/remotes/origin/main", "HEAD")
        self.git("checkout", "-q", "work")
        self.git("merge", "-q", "--no-edit", "main")
        self.review()
        self.assertNotIn("reviewed", self.missing())

    def test_a_long_change_after_the_review_needs_another_look(self) -> None:
        def lines(count: int, word: str) -> str:
            return "".join(f"{word} {number}\n" for number in range(count))

        self.write("api/main.txt", "second\n")
        self.commit("change the api")
        self.review()
        self.write("api/fix.txt", lines(40, "fix"))
        self.write("notes/idea.txt", lines(500, "note"))
        self.commit("a short fix and a long note")
        self.assertNotIn("review", self.missing())
        self.write("api/fix.txt", lines(41, "fix"))
        self.commit("one line more")
        report = self.missing()
        self.assertIn("41 lines changed since the last review", report)
        self.assertIn("api/fix.txt", report)
        self.review()
        self.assertNotIn("review", self.missing())

    def test_work_merged_from_main_after_the_review_needs_no_other_look(self) -> None:
        self.write("api/main.txt", "second\n")
        self.commit("change the api")
        self.review()
        self.git("checkout", "-q", "main")
        self.write("api/other.txt", "other\n" * 200)
        self.commit("other work")
        self.git("update-ref", "refs/remotes/origin/main", "HEAD")
        self.git("checkout", "-q", "work")
        self.git("merge", "-q", "--no-edit", "main")
        self.assertNotIn("review", self.missing())

    def test_a_conflict_settled_by_hand_after_the_review_counts(self) -> None:
        self.write("api/main.txt", "ours\n")
        self.commit("change the api")
        self.review()
        self.git("checkout", "-q", "main")
        self.write("api/main.txt", "theirs\n")
        self.commit("other work")
        self.git("update-ref", "refs/remotes/origin/main", "HEAD")
        self.git("checkout", "-q", "work")
        subprocess.run(["git", "merge", "-q", "main"], cwd=str(self.repo), env=self.env, capture_output=True, timeout=60)
        self.write("api/main.txt", "both\n" * 60)
        self.commit("merge main")
        self.assertIn("lines changed since the last review", self.missing())

    def test_what_two_reviewed_branches_hold_was_all_read(self) -> None:
        self.git("checkout", "-q", "-b", "side")
        self.write("api/side.txt", "side\n")
        self.commit("a small side branch")
        self.review()
        self.git("checkout", "-q", "work")
        self.write("api/large.txt", "large\n" * 200)
        self.commit("a large change")
        self.review()
        self.git("merge", "-q", "--no-edit", "side")
        self.assertNotIn("review", self.missing())

    def test_a_file_that_only_moved_after_the_review_needs_no_other_look(self) -> None:
        self.write("api/old.txt", "".join(f"line {number}\n" for number in range(100)))
        self.commit("change the api")
        self.review()
        self.git("mv", "api/old.txt", "api/new name.txt")
        self.commit("move it")
        self.assertNotIn("review", self.missing())
        self.write("api/new name.txt", "".join(f"line {number}\n" for number in range(150)))
        self.git("mv", "api/new name.txt", "api/third.txt")
        self.commit("move it and add to it")
        self.assertIn("50 lines changed since the last review", self.missing())

    def test_a_file_that_leaves_the_proven_folders_still_counts(self) -> None:
        self.write("api/old.txt", "".join(f"line {number}\n" for number in range(200)))
        self.commit("change the api")
        self.review()
        self.git("mv", "api/old.txt", "notes/old.txt")
        self.write("notes/old.txt", "".join(f"line {number}\n" for number in range(60, 200)))
        self.commit("move it out and cut it")
        self.assertIn("60 lines changed since the last review", self.missing())

    def test_old_pictures_do_not_prove_a_new_change(self) -> None:
        self.write("web/page.txt", "second\n")
        self.commit("change the page")
        folder = self.base / "old"
        folder.mkdir()
        (folder / "README.md").write_text("![page](page.png)")
        (folder / "page.png").write_bytes(PICTURE)
        os.utime(str(folder / "page.png"), (1, 1))
        result = self.checks("record", "proof", str(folder))
        self.assertEqual(result.returncode, 1)
        self.assertIn("older than the change", result.stderr)

    def test_proof_ends_with_the_next_change_and_survives_other_work(self) -> None:
        self.write("web/page.txt", "second\n")
        self.commit("change the page")
        self.assertEqual(self.proof("![page](page.png)", page_png=PICTURE).returncode, 0)
        self.write("notes/idea.txt", "second\n")
        self.commit("change a note")
        self.assertNotIn("no proof", self.missing())
        self.git("checkout", "-q", "main")
        self.write("web/other.txt", "from main\n")
        self.commit("someone else's page")
        self.git("update-ref", "refs/remotes/origin/main", "HEAD")
        self.git("checkout", "-q", "work")
        self.git("merge", "-q", "--no-edit", "main")
        self.assertNotIn("no proof", self.missing())
        self.write("web/page.txt", "third\n")
        self.commit("change the page again")
        self.assertIn("no proof", self.missing())

    def test_a_change_behind_the_screen_takes_any_evidence_file(self) -> None:
        self.write("api/main.txt", "second\n")
        self.commit("change the api")
        self.assertIn("output of the running app", self.missing())
        self.assertEqual(self.proof("The call is in `call.txt`.", call_txt=b"200 OK").returncode, 0)
        self.assertNotIn("no proof", self.missing())

    def test_an_empty_review_is_refused(self) -> None:
        empty = self.base / "empty.md"
        empty.write_text("\n")
        self.assertEqual(self.checks("record", "review", str(empty)).returncode, 1)
        self.assertEqual(self.checks("record", "review", str(self.base / "none.md")).returncode, 1)


if __name__ == "__main__":
    unittest.main()
