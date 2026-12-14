from __future__ import annotations

import datetime as dt
import json
import os
import pty
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "run_evals.py"
AUDIT_FACTS = "plugins/factory/skills/audit/scripts/audit_facts.py"
LOCAL_PATH = "/Users/someone/private/notes.txt"
WITHHELD = "withheld: it named a local path"
FAKE_CLAUDE = r"""#!/bin/sh
printf '%s\n' "$@" > "$0.args"
pwd > "$0.cwd"
for word in "$@"; do
  [ "$previous" = --output-dir ] && folder="$word"
  previous="$word"
done
. "$0.behaviour"
if [ -f "$0.result" ] && [ -n "$folder" ]; then
  /bin/mkdir -p "$folder"
  /bin/cat "$0.result" > "$folder/aggregate-result.json"
  echo "<html>" > "$folder/report.html"
fi
. "$0.ending"
"""


def beside(path: Path, what: str) -> Path:
    return Path("%s.%s" % (path, what))


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def eval_case(name: str, score: float = 1.0, delta: float = 0.5) -> Dict[str, Any]:
    return {"name": name, "aggregates": {"score": score, "delta": delta}}


def without_scores(name: str) -> Dict[str, Any]:
    return {"name": name, "aggregates": {"score": None, "delta": None}}


def recorded(case: Dict[str, Any], **skills: str) -> Dict[str, Any]:
    return dict(case, skills=skills)


def eval_result(*cases: Dict[str, Any], **fields: Any) -> Dict[str, Any]:
    result: Dict[str, Any] = {
        "schemaVersion": 1,
        "claudeVersion": "2.1.346",
        "partial": False,
        "partialReason": None,
        "costUsd": 0.42,
        "aggregates": {"overallScore": 0.9, "casesPassed": 2, "casesTotal": 3, "meanDelta": 0.25},
        "cases": list(cases),
    }
    result.update(fields)
    return result


class RunEvalsTestCase(unittest.TestCase):
    executable: Path

    @classmethod
    def setUpClass(cls) -> None:
        # macOS scans an executable file the first time it runs. One file that every fake links to is scanned once.
        folder = tempfile.mkdtemp()
        cls.addClassCleanup(shutil.rmtree, folder, ignore_errors=True)
        cls.executable = Path(folder) / "claude"
        cls.executable.write_text(FAKE_CLAUDE, encoding="utf-8")
        cls.executable.chmod(0o755)

    def setUp(self) -> None:
        self.scratch = Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(shutil.rmtree, self.scratch, ignore_errors=True)
        self.path_folder = self.scratch / "bin"
        self.path_folder.mkdir()
        self.claude = self.scratch / "claude-a"
        self.repo = self.scratch / "repo"
        self.script = self.repo / "scripts" / "run_evals.py"
        self.script.parent.mkdir(parents=True)
        shutil.copy(str(SCRIPT), str(self.script))
        (self.repo / AUDIT_FACTS).parent.mkdir(parents=True)
        shutil.copy(str(ROOT / AUDIT_FACTS), str(self.repo / AUDIT_FACTS))
        (self.repo / "plugins" / "factory" / "evals").mkdir(parents=True)

    def write_fake(self, path: Path, result: Any = None, behaviour: str = ":", ending: str = "exit 0") -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            path.symlink_to(self.executable)
        beside(path, "behaviour").write_text(behaviour + "\n", encoding="utf-8")
        beside(path, "ending").write_text(ending + "\n", encoding="utf-8")
        if result is None:
            beside(path, "result").unlink(missing_ok=True)
        else:
            text = result if isinstance(result, str) else json.dumps(result)
            beside(path, "result").write_text(text, encoding="utf-8")
        return path

    def environment(self, **extra: str) -> Dict[str, str]:
        # Apple's Python caches compiled modules under HOME. Without it every start compiles them again.
        return {"PATH": str(self.path_folder), "HOME": os.environ.get("HOME", ""), **extra}

    def command(self, *args: str) -> List[str]:
        return [sys.executable, str(self.script), *args]

    def run_script(self, *args: str, **extra: str) -> "subprocess.CompletedProcess[str]":
        return subprocess.run(
            self.command(*args),
            cwd=str(self.scratch),
            env=self.environment(**extra),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            universal_newlines=True,
            timeout=60,
        )

    def record_result(self, result: Any, *args: str, ending: str = "exit 0") -> "subprocess.CompletedProcess[str]":
        self.write_fake(self.claude, result=result, ending=ending)
        return self.run_script(*args, CLAUDE_BIN=str(self.claude))

    def noted(self, fake: Path, what: str) -> str:
        return beside(fake, what).read_text(encoding="utf-8")

    def was_run(self, fake: Path) -> bool:
        return beside(fake, "args").exists()

    def arguments(self) -> List[str]:
        return self.noted(self.claude, "args").splitlines()

    def record_path(self) -> Path:
        records = list((self.repo / "docs" / "factory" / "evals").glob("*"))
        self.assertEqual(len(records), 1, records)
        return records[0]

    def record(self) -> Dict[str, Any]:
        return json.loads(self.record_path().read_text(encoding="utf-8"))

    def visible_to_git(self) -> Dict[str, str]:
        return {
            path.relative_to(self.repo).as_posix(): path.read_text(encoding="utf-8") if path.is_file() else ""
            for path in self.repo.rglob("*") if "results" not in path.relative_to(self.repo).parts
        }

    def counts(self, completed: "subprocess.CompletedProcess[str]") -> str:
        return completed.stdout.splitlines()[-2]

    def assert_one_line_on_stderr(
        self, completed: "subprocess.CompletedProcess[str]", status: int, *words: str
    ) -> None:
        self.assertEqual(completed.returncode, status, completed.stderr)
        self.assertEqual([line for line in completed.stdout.splitlines() if not line.startswith("report: ")], [])
        self.assertEqual(len(completed.stderr.splitlines()), 1, completed.stderr)
        for word in words:
            self.assertIn(word, completed.stderr)


class CommandTest(RunEvalsTestCase):
    def test_passes_exactly_these_arguments_by_default(self) -> None:
        completed = self.record_result(eval_result(eval_case("intake-bug")))
        self.assertEqual(completed.returncode, 0, completed.stderr)
        arguments = self.arguments()
        folder = arguments[5]
        self.assertEqual(
            arguments,
            ["plugin", "eval", "./plugins/factory", "--no-publish", "--output-dir", folder, "--max-cost-usd", "5"],
        )
        self.assertRegex(folder, r"^\./plugins/factory/evals/results/\d{4}-\d{2}-\d{2}T[0-9-]+Z$")

    def test_passes_the_optional_flags_when_given(self) -> None:
        completed = self.record_result(
            eval_result(eval_case("intake-bug")),
            "--runs", "1", "--case", "intake-*", "--max-cost-usd", "0.50", "--plugin", "plugins/other",
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        arguments = self.arguments()
        self.assertEqual(
            arguments,
            ["plugin", "eval", "./plugins/other", "--no-publish", "--output-dir", arguments[5],
             "--max-cost-usd", "0.50", "--case", "intake-*", "--runs", "1"],
        )

    def test_the_plugin_is_always_passed_as_a_path(self) -> None:
        elsewhere = str(self.scratch / "other")
        for given, passed in (
            ("factory", "./factory"),
            ("factory@marketplace", "./factory@marketplace"),
            ("--trust-plugin", "./--trust-plugin"),
            ("./plugins/other", "./plugins/other"),
            ("../other", "../other"),
            (elsewhere, elsewhere),
        ):
            with self.subTest(given=given):
                completed = self.record_result(eval_result(), "--plugin=%s" % given)
                self.assertEqual(completed.returncode, 0, completed.stderr)
                arguments = self.arguments()
                self.assertEqual(arguments[2], passed)
                self.assertEqual(os.path.dirname(arguments[5]), passed + "/evals/results")

    def test_every_run_keeps_its_full_result_in_a_folder_of_its_own(self) -> None:
        kept = {}
        for score in (0.1, 0.2, 0.3):
            result = eval_result(eval_case("intake-bug", score=score), transcript=LOCAL_PATH)
            self.record_result(result)
            kept[self.repo / self.arguments()[5] / "aggregate-result.json"] = result
        self.assertEqual(len(kept), 3)
        for path, result in kept.items():
            self.assertEqual(json.loads(path.read_text(encoding="utf-8")), result)

    def test_an_earlier_result_is_not_taken_for_the_result_of_this_run(self) -> None:
        self.record_result(eval_result(eval_case("intake-bug")))
        before = self.visible_to_git()
        self.assert_one_line_on_stderr(self.record_result(None, ending="exit 1"), 1, "nothing was recorded")
        self.assertEqual(self.visible_to_git(), before)

    def test_prints_the_path_of_the_report_when_there_is_one(self) -> None:
        for given in ("plugins/factory", str(self.scratch / "other")):
            for result, status in ((eval_result(), 0), (eval_result(schemaVersion=2), 1)):
                with self.subTest(given=given, status=status):
                    completed = self.record_result(result, "--plugin", given)
                    self.assertEqual(completed.returncode, status, completed.stderr)
                    label, _, printed = completed.stdout.splitlines()[0].partition(" ")
                    self.assertEqual(label, "report:")
                    self.assertFalse(os.path.isabs(printed))
                    self.assertEqual(
                        os.path.normpath(str(self.repo / printed)),
                        os.path.normpath(str(self.repo / self.arguments()[5] / "report.html")),
                    )
        completed = self.record_result(eval_result(), ending='/bin/rm "$folder/report.html"; exit 0')
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertNotIn("report", completed.stdout)

    def test_runs_in_the_repository_root_from_any_folder(self) -> None:
        self.record_result(eval_result())
        self.assertEqual(self.noted(self.claude, "cwd").strip(), str(self.repo))

    def test_usage_errors_run_nothing(self) -> None:
        self.write_fake(self.claude, result=eval_result())
        before = self.visible_to_git()
        for arguments in (
            ["--trust-plugin"],
            ["--case=--trust-plugin"],
            ["--runs", "0"],
            ["--runs", "two"],
            ["--max-cost-usd", "0"],
            ["--max-cost-usd", "nan"],
            ["--max-cost-usd=-1"],
            ["stray"],
        ):
            with self.subTest(arguments=arguments):
                completed = self.run_script(*arguments, CLAUDE_BIN=str(self.claude))
                self.assertEqual(completed.returncode, 2, completed.stderr)
                self.assertIn("usage:", completed.stderr)
        self.assertFalse(self.was_run(self.claude))
        self.assertEqual(self.visible_to_git(), before)

    def test_the_person_sees_the_question_and_answers_it(self) -> None:
        self.write_fake(
            self.claude,
            result=eval_result(eval_case("intake-bug")),
            behaviour="\n".join([
                'case " $* " in *" --json "*) exit 1 ;; esac',
                "[ -t 0 ] && [ -t 1 ] && [ -t 2 ] || exit 1",
                'echo "Trust this?"',
                "read answer",
                'echo "$answer" > "$0.answer"',
            ]),
        )
        person, terminal = pty.openpty()
        self.addCleanup(os.close, terminal)
        self.addCleanup(os.close, person)
        os.write(person, b"only me\n")
        completed = subprocess.run(
            self.command(),
            env=self.environment(CLAUDE_BIN=str(self.claude)),
            stdin=terminal,
            stdout=terminal,
            stderr=terminal,
            timeout=60,
        )
        self.assertEqual(completed.returncode, 0)
        self.assertIn(b"Trust this?", os.read(person, 65536))
        self.assertEqual(self.noted(self.claude, "answer"), "only me\n")

    def test_ctrl_c_is_left_to_the_command(self) -> None:
        self.write_fake(
            self.claude,
            result=eval_result(eval_case("intake-bug"), partial=True),
            behaviour="\n".join([
                "trap '/bin/sleep 0.6; stopped=yes' INT",
                ': > "$0.ready"',
                "turns=0",
                'while [ -z "$stopped" ] && [ "$turns" -lt 200 ]; do /bin/sleep 0.05; turns=$((turns + 1)); done',
                '[ -n "$stopped" ] || exit 9',
            ]),
            ending="exit 2",
        )
        previous = signal.signal(signal.SIGINT, signal.default_int_handler)
        self.addCleanup(signal.signal, signal.SIGINT, previous)
        process = subprocess.Popen(
            self.command(),
            env=self.environment(CLAUDE_BIN=str(self.claude)),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            universal_newlines=True,
            start_new_session=True,
        )
        deadline = time.monotonic() + 30
        while not beside(self.claude, "ready").exists() and time.monotonic() < deadline:
            time.sleep(0.05)
        os.killpg(process.pid, signal.SIGINT)
        _, errors = process.communicate(timeout=60)
        self.assertEqual(process.returncode, 2, errors)
        self.assertEqual(errors, "")
        self.assertIs(self.record()["partial"], True)


class FindingClaudeCodeTest(RunEvalsTestCase):
    def setUp(self) -> None:
        super().setUp()
        result = eval_result(eval_case("intake-bug"))
        self.chosen = self.write_fake(self.scratch / "claude-chosen", result=result)
        self.running = self.write_fake(self.scratch / "claude-running", result=result)
        self.on_path = self.write_fake(self.path_folder / "claude", result=result)
        self.not_executable = self.scratch / "claude-plain-file"
        self.not_executable.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")

    def assert_only_ran(self, expected: Path, **extra: str) -> None:
        completed = self.run_script(**extra)
        self.assertEqual(completed.returncode, 0, completed.stderr)
        for fake in (self.chosen, self.running, self.on_path):
            self.assertEqual(self.was_run(fake), fake == expected, fake.name)

    def assert_none_can_run(self, **extra: str) -> None:
        before = self.visible_to_git()
        completed = self.run_script(**extra)
        self.assert_one_line_on_stderr(completed, 1, "CLAUDE_BIN")
        self.assertEqual(completed.stdout, "")
        self.assertNotIn(str(self.scratch), completed.stderr)
        self.assertEqual(self.visible_to_git(), before)

    def test_claude_bin_wins(self) -> None:
        self.assert_only_ran(self.chosen, CLAUDE_BIN=str(self.chosen), CLAUDE_CODE_EXECPATH=str(self.running))

    def test_the_running_claude_code_wins_over_the_path(self) -> None:
        self.assert_only_ran(self.running, CLAUDE_CODE_EXECPATH=str(self.running))

    def test_an_empty_claude_bin_counts_as_not_set(self) -> None:
        self.assert_only_ran(self.running, CLAUDE_BIN="", CLAUDE_CODE_EXECPATH=str(self.running))

    def test_falls_back_to_the_path(self) -> None:
        self.assert_only_ran(self.on_path)

    def test_an_execpath_that_cannot_run_falls_through_to_the_path(self) -> None:
        for stale in (self.scratch / "gone", self.not_executable, self.scratch):
            with self.subTest(stale=stale.name):
                self.assert_only_ran(self.on_path, CLAUDE_CODE_EXECPATH=str(stale))
                beside(self.on_path, "args").unlink()

    def test_claude_bin_may_be_a_command_name(self) -> None:
        named = self.write_fake(self.path_folder / "claude-next", result=eval_result())
        completed = self.run_script(CLAUDE_BIN="claude-next")
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertTrue(self.was_run(named))
        self.assertFalse(self.was_run(self.on_path))

    def test_a_relative_claude_bin_is_taken_from_the_repository_root(self) -> None:
        inside = self.write_fake(self.repo / "tools" / "claude", result=eval_result())
        completed = self.run_script(CLAUDE_BIN="tools/claude")
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertTrue(self.was_run(inside))

    def test_nothing_else_is_tried_when_claude_bin_cannot_run(self) -> None:
        unknown_format = self.scratch / "claude-unknown-format"
        unknown_format.write_bytes(b"\x00\x01\x02\x03")
        unknown_format.chmod(0o755)
        for broken in (self.scratch / "typo", self.not_executable, self.scratch, unknown_format):
            with self.subTest(broken=broken.name):
                self.assert_none_can_run(CLAUDE_BIN=str(broken), CLAUDE_CODE_EXECPATH=str(self.running))
        self.assertFalse(self.was_run(self.running))
        self.assertFalse(self.was_run(self.on_path))

    def test_fails_when_none_can_run(self) -> None:
        self.on_path.unlink()
        self.assert_none_can_run()
        shutil.copy(str(self.not_executable), str(self.on_path))
        self.assert_none_can_run()


class RecordTest(RunEvalsTestCase):
    def test_holds_only_the_fields_of_the_contract(self) -> None:
        noisy = eval_case("intake-bug", score=0.75, delta=-0.25)
        noisy["aggregates"]["explanation"] = "read %s" % LOCAL_PATH
        noisy.update(explanation="the agent opened %s" % LOCAL_PATH, runs=[{"transcript": LOCAL_PATH}])
        result = eval_result(noisy, partial=True, partialReason="credential in %s was rejected" % LOCAL_PATH)
        result["aggregates"]["report"] = LOCAL_PATH
        result.update(pluginDir=LOCAL_PATH, startedAt="2026-12-14T01:02:03Z")
        completed = self.record_result(result)
        self.assertEqual(completed.returncode, 0, completed.stderr)
        expected = {
            "schemaVersion": 1,
            "claudeVersion": "2.1.346",
            "partial": True,
            "partialReason": WITHHELD,
            "costUsd": 0.42,
            "aggregates": {"overallScore": 0.9, "casesPassed": 2, "casesTotal": 3, "meanDelta": 0.25},
            "cases": [{"name": "intake-bug", "aggregates": {"score": None, "delta": None}, "skills": {}}],
        }
        self.assertEqual(self.record_path().read_text(encoding="utf-8"), json.dumps(expected, indent=2) + "\n")

    def test_a_case_whose_judges_were_skipped_has_no_score(self) -> None:
        for arm in ("with", "without"):
            with self.subTest(arm=arm):
                skipped = dict(eval_case("intake-bug"), arms={"with": [{}], "without": [{}]})
                skipped["arms"][arm] = [{"skippedPaidGraders": False}, {"skippedPaidGraders": True}]
                whole = dict(eval_case("setup"), arms={"with": [{"skippedPaidGraders": False}], "without": [{}]})
                self.record_result(eval_result(skipped, whole))
                self.assertEqual(
                    self.record()["cases"], [recorded(without_scores("intake-bug")), recorded(eval_case("setup"))]
                )

    def test_no_case_of_a_run_that_was_cut_short_has_a_score(self) -> None:
        self.record_result(eval_result(eval_case("intake-bug"), eval_case("setup"), partial=True))
        self.assertEqual(
            self.record()["cases"], [recorded(without_scores("intake-bug")), recorded(without_scores("setup"))]
        )

    def test_a_partial_reason_is_cut_to_200_characters(self) -> None:
        self.record_result(eval_result(partial=True, partialReason="cost limit " * 30))
        self.assertEqual(self.record()["partialReason"], ("cost limit " * 30)[:200])

    def test_a_partial_reason_that_names_a_path_is_withheld(self) -> None:
        for reason in (LOCAL_PATH, "C:\\Users\\someone", "x" * 300 + LOCAL_PATH):
            with self.subTest(reason=reason):
                self.record_result(eval_result(partial=True, partialReason=reason))
                self.assertEqual(self.record()["partialReason"], WITHHELD)

    def test_no_other_field_can_hold_a_path_or_free_text(self) -> None:
        text = "see %s" % LOCAL_PATH
        self.record_result(eval_result(
            {"name": LOCAL_PATH, "aggregates": {"score": text, "delta": [text]}},
            claudeVersion=text,
            partial=text,
            partialReason={"file": text},
            costUsd=text,
            aggregates={
                "overallScore": text, "casesPassed": {"file": text}, "casesTotal": True, "meanDelta": float("nan"),
            },
        ))
        self.assertEqual(self.record(), {
            "schemaVersion": 1,
            "claudeVersion": None,
            "partial": None,
            "partialReason": None,
            "costUsd": None,
            "aggregates": {"overallScore": None, "casesPassed": None, "casesTotal": None, "meanDelta": None},
            "cases": [{"name": WITHHELD, "aggregates": {"score": None, "delta": None}, "skills": {}}],
        })

    def test_only_the_number_of_the_claude_version_is_kept(self) -> None:
        for given, kept in (("2.1.346 (Claude Code) in %s" % LOCAL_PATH, "2.1.346"), ("3.0.0-beta.1", "3.0.0-beta.1")):
            with self.subTest(given=given):
                self.record_result(eval_result(claudeVersion=given))
                self.assertEqual(self.record()["claudeVersion"], kept)

    def test_missing_fields_become_null(self) -> None:
        self.record_result({"schemaVersion": 1})
        self.assertEqual(self.record(), {
            "schemaVersion": 1,
            "claudeVersion": None,
            "partial": None,
            "partialReason": None,
            "costUsd": None,
            "aggregates": None,
            "cases": None,
        })
        self.record_result({"schemaVersion": 1, "aggregates": {"casesTotal": 2}, "cases": [
            {"name": "b", "aggregates": {"score": 1}}, {"name": "a"},
        ]})
        record = self.record()
        self.assertEqual(
            record["aggregates"], {"overallScore": None, "casesPassed": None, "casesTotal": 2, "meanDelta": None}
        )
        self.assertEqual(record["cases"], [
            {"name": "a", "aggregates": None, "skills": {}},
            {"name": "b", "aggregates": {"score": 1, "delta": None}, "skills": {}},
        ])

    def test_cases_are_sorted_by_name(self) -> None:
        self.record_result(eval_result(eval_case("intake-full"), eval_case("improve"), eval_case("intake-bug")))
        self.assertEqual([case["name"] for case in self.record()["cases"]], ["improve", "intake-bug", "intake-full"])

    def test_is_named_after_the_local_date(self) -> None:
        self.write_fake(self.claude, result=eval_result())
        for zone, hours in (("EAST-14", 14), ("WEST+12", -12)):
            with self.subTest(zone=zone):
                clock = dt.timezone(dt.timedelta(hours=hours))
                days = [dt.datetime.now(clock).date().isoformat()]
                completed = self.run_script("--out-dir", zone, CLAUDE_BIN=str(self.claude), TZ=zone)
                days.append(dt.datetime.now(clock).date().isoformat())
                self.assertEqual(completed.returncode, 0, completed.stderr)
                self.assertIn(completed.stdout.splitlines()[-1], ["%s/%s.json" % (zone, day) for day in days])

    def test_the_last_line_names_the_record_from_the_repository_root(self) -> None:
        completed = self.record_result(eval_result(eval_case("intake-bug")))
        self.assertEqual(
            completed.stdout.splitlines()[-1], self.record_path().relative_to(self.repo).as_posix()
        )

    def test_creates_a_missing_out_dir(self) -> None:
        inside = self.repo / "records" / "evals"
        outside = self.scratch / "elsewhere" / "evals"
        for given, folder in (("records/evals", inside), (str(outside), outside)):
            with self.subTest(given=given):
                completed = self.record_result(eval_result(eval_case("intake-bug")), "--out-dir", given)
                self.assertEqual(completed.returncode, 0, completed.stderr)
                printed = completed.stdout.splitlines()[-1]
                self.assertFalse(os.path.isabs(printed))
                self.assertEqual([os.path.normpath(str(self.repo / printed))], [str(path) for path in folder.iterdir()])
        self.assertFalse((self.repo / "docs").exists())

    def test_an_out_dir_that_cannot_be_created_is_one_line(self) -> None:
        (self.repo / "taken").write_text("a file\n", encoding="utf-8")
        completed = self.record_result(eval_result(), "--out-dir", "taken/evals")
        self.assert_one_line_on_stderr(completed, 1, "taken/evals")


class MergeTest(RunEvalsTestCase):
    def test_a_second_run_replaces_adds_and_keeps_cases(self) -> None:
        self.record_result(eval_result(
            eval_case("improve", score=0.1), eval_case("intake-bug", score=0.2),
            eval_case("intake-full", score=0.3), eval_case("setup", score=0.4),
        ))
        second = eval_result(
            eval_case("intake-fast", score=0.9), eval_case("intake-bug", score=0.8), eval_case("audit", score=0.7),
            claudeVersion="2.1.350", costUsd=5,
        )
        completed = self.record_result(second)
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(self.counts(completed), "cases: 1 replaced, 2 added, 3 kept")
        self.assertEqual(self.record(), {
            "schemaVersion": 1,
            "claudeVersion": "2.1.350",
            "partial": False,
            "partialReason": None,
            "costUsd": 5,
            "aggregates": None,
            "cases": [
                recorded(eval_case("audit", score=0.7)), recorded(eval_case("improve", score=0.1)),
                recorded(eval_case("intake-bug", score=0.8)), recorded(eval_case("intake-fast", score=0.9)),
                recorded(eval_case("intake-full", score=0.3)), recorded(eval_case("setup", score=0.4)),
            ],
        })

    def test_the_totals_stay_when_the_new_result_holds_every_case(self) -> None:
        self.record_result(eval_result(eval_case("intake-bug", score=0.1)))
        totals = {"overallScore": 0.6, "casesPassed": 1, "casesTotal": 2, "meanDelta": 0.1}
        completed = self.record_result(
            eval_result(eval_case("intake-bug", score=0.9), eval_case("setup"), aggregates=totals)
        )
        self.assertEqual(self.counts(completed), "cases: 1 replaced, 1 added, 0 kept")
        self.assertEqual(self.record()["aggregates"], totals)
        self.assertEqual(
            self.record()["cases"], [recorded(eval_case("intake-bug", score=0.9)), recorded(eval_case("setup"))]
        )

    def test_a_result_without_cases_keeps_the_recorded_ones(self) -> None:
        self.record_result(eval_result(eval_case("intake-bug")))
        completed = self.record_result({"schemaVersion": 1})
        self.assertEqual(self.counts(completed), "cases: 0 replaced, 0 added, 1 kept")
        self.assertEqual(self.record()["cases"], [recorded(eval_case("intake-bug"))])
        self.record_path().unlink()
        self.record_result({"schemaVersion": 1})
        self.record_result(eval_result(eval_case("setup")))
        self.assertEqual(self.record()["cases"], [recorded(eval_case("setup"))])

    def test_a_kept_case_is_held_to_the_contract_too(self) -> None:
        self.record_result(eval_result(eval_case("intake-bug")))
        edited = self.record()
        kept = {"intake": "a" * 64}
        for skills in (dict(kept, setup=LOCAL_PATH, improve=5), [LOCAL_PATH]):
            with self.subTest(skills=skills):
                edited["cases"][0].update(note=LOCAL_PATH, skills=skills)
                self.record_path().write_text(json.dumps(edited), encoding="utf-8")
                self.record_result(eval_result(eval_case("setup")))
                self.assertEqual(self.record()["cases"], [
                    recorded(eval_case("intake-bug"), **(kept if isinstance(skills, dict) else {})),
                    recorded(eval_case("setup")),
                ])

    def test_a_record_that_cannot_be_read_is_not_overwritten(self) -> None:
        self.record_result(eval_result(eval_case("intake-bug")))
        for damaged in ("<<<<<<< HEAD\n", "[]", json.dumps(eval_result(schemaVersion=2))):
            with self.subTest(damaged=damaged):
                self.record_path().write_text(damaged, encoding="utf-8")
                completed = self.record_result(eval_result(eval_case("setup")))
                self.assert_one_line_on_stderr(
                    completed, 1, self.record_path().relative_to(self.repo).as_posix(), "--from-json"
                )
                self.assertEqual(self.record_path().read_text(encoding="utf-8"), damaged)


class SkillsOfACaseTest(RunEvalsTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.add_plugin(self.repo / "plugins" / "factory")

    def add_plugin(self, folder: Path) -> None:
        write(folder / ".claude-plugin" / "plugin.json", json.dumps({"name": folder.name}))
        for skill in ("intake", "setup"):
            write(folder / "skills" / skill / "SKILL.md", "---\nname: %s\n---\nOf %s.\n" % (skill, folder.name))
        write(folder / "evals" / "intake-bug" / "prompt.md", "---\ntags: [setup]\n---\nprompt\n")
        write(folder / "evals" / "intake-fast" / "prompt.md", "prompt\n")

    def hashes(self, plugin: str = "factory") -> Dict[str, str]:
        completed = subprocess.run(
            [sys.executable, str(ROOT / AUDIT_FACTS), "--repo", str(self.repo), "--offline", "--claude-bin", os.devnull],
            stdout=subprocess.PIPE, timeout=60, check=True,
        )
        skills = json.loads(completed.stdout)["skills"]
        return {skill["name"]: skill["hash"] for skill in skills if skill["path"].startswith("plugins/%s/" % plugin)}

    def recorded_skills(self) -> Dict[str, Dict[str, str]]:
        return {case["name"]: case["skills"] for case in self.record()["cases"]}

    def test_a_case_names_the_skills_it_covers_with_their_hashes(self) -> None:
        hashes = self.hashes()
        stranger = dict(eval_case("stranger"), skills={"intake": LOCAL_PATH})
        for arguments in ([], ["--from-json", "result.json"]):
            with self.subTest(arguments=arguments):
                result = eval_result(eval_case("intake-bug"), eval_case("intake-fast"), stranger)
                write(self.repo / "result.json", json.dumps(result))
                completed = self.record_result(result, *arguments)
                self.assertEqual(completed.returncode, 0, completed.stderr)
                self.assertEqual(self.recorded_skills(), {
                    "intake-bug": hashes, "intake-fast": {"intake": hashes["intake"]}, "stranger": {},
                })
                self.record_path().unlink()

    def test_a_skill_edited_during_the_run_keeps_the_hash_it_had_at_the_start(self) -> None:
        before = self.hashes()
        self.write_fake(
            self.claude, result=eval_result(eval_case("intake-fast")),
            behaviour="echo more >> plugins/factory/skills/intake/SKILL.md",
        )
        self.run_script(CLAUDE_BIN=str(self.claude))
        self.assertNotEqual(self.hashes(), before)
        self.assertEqual(self.recorded_skills(), {"intake-fast": {"intake": before["intake"]}})

    def test_a_kept_case_keeps_the_hashes_it_was_measured_with(self) -> None:
        first = self.hashes()
        self.record_result(eval_result(eval_case("intake-bug")))
        write(self.repo / "plugins" / "factory" / "skills" / "intake" / "SKILL.md", "Rewritten.\n")
        self.record_result(eval_result(eval_case("intake-fast")))
        self.assertEqual(self.recorded_skills(), {
            "intake-bug": first, "intake-fast": {"intake": self.hashes()["intake"]},
        })

    def test_the_hashes_are_those_of_the_plugin_that_was_run(self) -> None:
        self.add_plugin(self.repo / "plugins" / "other")
        self.add_plugin(self.scratch / "elsewhere")
        self.assertNotEqual(self.hashes("other"), self.hashes())
        for plugin, hashes in (("plugins/other", self.hashes("other")), (str(self.scratch / "elsewhere"), {})):
            with self.subTest(plugin=plugin):
                self.record_result(eval_result(eval_case("intake-bug")), "--plugin", plugin)
                self.assertEqual(self.recorded_skills(), {"intake-bug": hashes})

    def test_no_case_is_run_when_the_hashes_cannot_be_had(self) -> None:
        for broken in ("raise ValueError('a crash')\n", "print('no JSON')\n"):
            with self.subTest(broken=broken):
                write(self.repo / AUDIT_FACTS, broken)
                before = self.visible_to_git()
                completed = self.record_result(eval_result(eval_case("intake-bug")))
                self.assert_one_line_on_stderr(completed, 1, AUDIT_FACTS, "no case was run")
                self.assertFalse(self.was_run(self.claude))
                self.assertEqual(self.visible_to_git(), before)


class ExitStatusTest(RunEvalsTestCase):
    def test_a_run_that_failed_or_stopped_early_is_still_recorded(self) -> None:
        for ending, status in (("exit 1", 1), ("exit 2", 2), ("kill -TERM $$", 143)):
            with self.subTest(ending=ending):
                completed = self.record_result(
                    eval_result(eval_case("intake-bug"), partial=True, partialReason=ending.split()[0]), ending=ending
                )
                self.assertEqual(completed.returncode, status, completed.stderr)
                self.assertEqual(completed.stderr, "")
                self.assertEqual(self.record()["partialReason"], ending.split()[0])

    def test_nothing_is_written_without_a_readable_result(self) -> None:
        before = self.visible_to_git()
        broken = '{"schemaVersion": 1, "cases": ['
        for result, ending, status in (
            (None, "exit 0", 1), (None, "exit 2", 2), (None, "kill -TERM $$", 143),
            (broken, "exit 0", 1), (broken, "exit 3", 3),
            ("", "exit 0", 1), ("[]", "exit 0", 1), ("null", "exit 2", 2),
        ):
            with self.subTest(result=result, ending=ending):
                completed = self.record_result(result, ending=ending)
                self.assert_one_line_on_stderr(completed, status, "nothing was recorded")
        self.assertEqual(self.visible_to_git(), before)

    def test_another_schema_version_is_refused(self) -> None:
        before = self.visible_to_git()
        for version, ending, shown in (
            (2, "exit 0", "schemaVersion 2 "), (2, "exit 2", "schemaVersion 2 "),
            ("1", "exit 0", 'schemaVersion "1" '), (True, "exit 0", "schemaVersion true "),
        ):
            with self.subTest(version=version, ending=ending):
                completed = self.record_result(eval_result(schemaVersion=version), ending=ending)
                self.assert_one_line_on_stderr(completed, 1, shown)
        unversioned = eval_result()
        del unversioned["schemaVersion"]
        self.assert_one_line_on_stderr(self.record_result(unversioned), 1, "schemaVersion null")
        self.assertEqual(self.visible_to_git(), before)


class FromJsonTest(RunEvalsTestCase):
    given = "plugins/factory/evals/results/2026-12-14T01-02-03Z/aggregate-result.json"

    def write_result(self, text: str) -> None:
        path = self.repo / self.given
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def test_records_an_existing_result_without_a_run(self) -> None:
        self.write_fake(self.claude, result=eval_result(), ending="exit 1")
        self.write_result(json.dumps(eval_result(eval_case("intake-bug"), partial=True)))
        for extra, counts in (({"CLAUDE_BIN": str(self.claude)}, "0 replaced, 1 added"), ({}, "1 replaced, 0 added")):
            with self.subTest(claude_code_found=bool(extra)):
                completed = self.run_script("--from-json", self.given, **extra)
                self.assertEqual(completed.returncode, 0, completed.stderr)
                self.assertEqual(self.counts(completed), "cases: %s, 0 kept" % counts)
                self.assertEqual(self.record()["cases"], [recorded(without_scores("intake-bug"))])
        self.assertFalse(self.was_run(self.claude))

    def test_a_result_that_cannot_be_recorded_is_one_line(self) -> None:
        self.write_result("{nope")
        before = self.visible_to_git()
        missing = str(self.scratch / "gone.json")
        for given in (self.given, missing, "plugins"):
            with self.subTest(given=given):
                completed = self.run_script("--from-json", given)
                self.assert_one_line_on_stderr(completed, 1, "--from-json", "nothing was recorded")
                self.assertNotIn(str(self.scratch), completed.stderr)
        self.assertEqual(self.visible_to_git(), before)
        self.write_result(json.dumps(eval_result(schemaVersion=3)))
        completed = self.run_script("--from-json", self.given)
        self.assert_one_line_on_stderr(completed, 1, "schemaVersion 3")


class ScriptFileTest(unittest.TestCase):
    def test_runs_by_its_path(self) -> None:
        completed = subprocess.run(
            [str(SCRIPT), "--help"],
            env={"PATH": os.environ.get("PATH", os.defpath)},
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            universal_newlines=True,
            timeout=60,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        for option in ("--plugin", "--case", "--runs", "--max-cost-usd", "--out-dir", "--from-json"):
            self.assertIn(option, completed.stdout)


if __name__ == "__main__":
    unittest.main()
