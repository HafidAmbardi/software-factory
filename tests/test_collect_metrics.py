from __future__ import annotations

import datetime as dt
import importlib.util
import io
import json
import re
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from types import ModuleType
from typing import Any, Dict, List
from unittest import mock

SCRIPT = Path(__file__).resolve().parents[1] / "plugins" / "factory" / "skills" / "improve" / "scripts" / "collect_metrics.py"
NOW = dt.datetime(2026, 12, 13, 12, 0, tzinfo=dt.timezone.utc)


def load_module() -> ModuleType:
    spec = importlib.util.spec_from_file_location("collect_metrics", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules["collect_metrics"] = module
    spec.loader.exec_module(module)
    return module


collect_metrics = load_module()


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def pr(number: int, hours: float, title: str = "Change", body: str = "", labels: Any = None,
       commits: Any = None, merged_days_ago: float = 1) -> Dict[str, Any]:
    merged = NOW - dt.timedelta(days=merged_days_ago)
    created = merged - dt.timedelta(hours=hours)
    return {
        "number": number,
        "title": title,
        "body": body,
        "createdAt": created.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "mergedAt": merged.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "headRefName": "branch-%d" % number,
        "additions": 10,
        "deletions": 2,
        "labels": labels or [],
        "commits": commits or [{"oid": "%040d" % number, "message": "Do it"}],
    }


def forbidden_gh(args: List[str]) -> Any:
    raise AssertionError("gh must not be called")


class SummarizePullRequestsTest(unittest.TestCase):
    def test_counts_and_rates(self) -> None:
        prs = [
            pr(1, 2, labels=[{"name": "agent"}]),
            pr(2, 4, commits=[{"oid": "a", "message": "Fix\n\nBody\n\nCo-Authored-By: Claude Opus <noreply@anthropic.com>"}]),
            pr(3, 6, title="Revert \"Change\""),
            pr(4, 8, body="This reverts commit abc."),
            pr(5, 10),
            pr(6, 1, merged_days_ago=40),
        ]
        conclusions = {
            1: ["success", "neutral"],
            2: ["skipped", "success"],
            3: ["failure", "success"],
            4: [],
        }
        result = collect_metrics.summarize_pull_requests(prs, conclusions, NOW, 30)
        self.assertEqual(result["merged"], 5)
        self.assertEqual(result["agent_merged"], 2)
        self.assertAlmostEqual(result["first_pass_ci_rate"], 2 / 3, places=3)
        self.assertEqual(result["median_hours_to_merge"], 6)
        self.assertEqual(result["reverts"], 2)
        self.assertAlmostEqual(result["revert_rate"], 0.4)
        self.assertEqual(result["lines_added"], 50)
        self.assertEqual(result["lines_deleted"], 10)

    def test_no_pull_requests(self) -> None:
        result = collect_metrics.summarize_pull_requests([], {}, NOW, 30)
        self.assertEqual(result["merged"], 0)
        self.assertIsNone(result["first_pass_ci_rate"])
        self.assertIsNone(result["revert_rate"])
        self.assertIsNone(result["median_hours_to_merge"])

    def test_a_lookup_that_gave_no_commits_leaves_the_number_of_agent_pull_requests_unknown(self) -> None:
        result = collect_metrics.summarize_pull_requests([dict(pr(1, 1), commits=[]), pr(2, 1)], {}, NOW, 30)
        self.assertEqual(result["merged"], 2)
        self.assertIsNone(result["agent_merged"])

    def test_no_check_runs_gives_null_rate(self) -> None:
        result = collect_metrics.summarize_pull_requests([pr(1, 1)], {}, NOW, 30)
        self.assertEqual(result["merged"], 1)
        self.assertIsNone(result["first_pass_ci_rate"])
        self.assertEqual(result["agent_merged"], 0)


class SummarizeTranscriptsTest(unittest.TestCase):
    def test_counts(self) -> None:
        usage = {"input_tokens": 2, "output_tokens": 100, "cache_creation_input_tokens": 5, "cache_read_input_tokens": 50}
        records: List[Any] = [
            {"type": "user", "sessionId": "s1", "gitBranch": "feature-x", "message": {"content": "text prompt"}},
            {"type": "assistant", "sessionId": "s1", "gitBranch": "feature-x", "requestId": "req_1", "message": {"usage": usage}},
            {"type": "assistant", "sessionId": "s1", "gitBranch": "feature-x", "requestId": "req_1", "message": {"usage": usage}},
            {"type": "user", "sessionId": "s1", "gitBranch": "feature-x", "message": {"content": [{"type": "tool_result", "content": "ok"}]}},
            {"type": "user", "sessionId": "s2", "gitBranch": "main", "message": {"content": [{"type": "text", "text": "hi"}]}},
            {"type": "assistant", "sessionId": "s2", "gitBranch": "main", "requestId": "req_2", "message": {"usage": usage}},
            {"type": "user", "sessionId": "s2", "isMeta": True, "message": {"content": "a caveat the harness added"}},
            {"type": "user", "sessionId": "s2", "isCompactSummary": True, "message": {"content": "This session is being continued"}},
            {"type": "user", "sessionId": "s2", "origin": {"kind": "task-notification"}, "message": {"content": "a background task finished"}},
            {"type": "user", "sessionId": "s2", "message": {"content": "<task-notification>from an older format</task-notification>"}},
            {"type": "user", "sessionId": "s2", "message": {"content": [{"type": "text", "text": "[Request interrupted by user]"}]}},
            {"type": "user", "sessionId": "s2", "isSidechain": True, "message": {"content": "the brief a subagent received"}},
            {"type": "summary", "summary": "ignored"},
            {"type": "assistant", "message": "not a dict"},
            {"type": "user", "message": {"content": 5}},
            {"type": "assistant", "requestId": "req_3", "message": {"usage": {"output_tokens": "many"}}},
            "garbage",
            None,
            42,
        ]
        result = collect_metrics.summarize_transcripts(records)
        self.assertEqual(result["sessions"], 2)
        self.assertEqual(result["user_prompts"], 2)
        self.assertEqual(result["output_tokens"], 200)
        self.assertEqual(result["input_tokens"], 4)
        self.assertEqual(result["cache_read_tokens"], 100)
        self.assertEqual(result["cache_creation_tokens"], 10)
        self.assertEqual(set(result["by_branch"]), {"feature-x", "main"})
        typed = {"type": "user", "sessionId": "s3", "origin": {"kind": "human"}, "message": {"content": "typed"}}
        self.assertEqual(collect_metrics.summarize_transcripts([typed])["user_prompts"], 1)
        feature = result["by_branch"]["feature-x"]
        self.assertEqual(feature["sessions"], 1)
        self.assertEqual(feature["user_prompts"], 1)
        self.assertEqual(feature["output_tokens"], 100)
        self.assertEqual(result["by_branch"]["main"]["user_prompts"], 1)

    def test_empty(self) -> None:
        result = collect_metrics.summarize_transcripts([])
        self.assertEqual(result["sessions"], 0)
        self.assertEqual(result["by_branch"], {})


class FingerprintTest(unittest.TestCase):
    def test_stable_and_sensitive(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write(root / "AGENTS.md", "one\n")
            write(root / ".claude" / "settings.json", "{}\n")
            write(root / "plugins" / "factory" / "skills" / "intake" / "SKILL.md", "---\nname: intake\n---\n")
            write(root / "plugins" / "factory" / ".claude-plugin" / "plugin.json", json.dumps({"name": "factory", "version": "0.1.0"}))
            first = collect_metrics.compute_fingerprint(root)
            second = collect_metrics.compute_fingerprint(root)
            self.assertEqual(first, second)
            self.assertEqual(first["files"], 3)
            self.assertEqual(first["factory_version"], "0.1.0")
            write(root / ".claude" / "settings.local.json", "{\"x\": 1}\n")
            self.assertEqual(collect_metrics.compute_fingerprint(root), first)
            write(root / "AGENTS.md", "two\n")
            changed = collect_metrics.compute_fingerprint(root)
            self.assertNotEqual(changed["config_hash"], first["config_hash"])
            write(root / "toolbox.json", json.dumps({"upstream": [{"name": "a", "pinned_sha": "1" * 40}]}))
            write(root / ".claude-plugin" / "marketplace.json", json.dumps({"plugins": []}))
            pinned = collect_metrics.compute_fingerprint(root)
            self.assertEqual(pinned["files"], 5)
            write(root / "toolbox.json", json.dumps({"upstream": [{"name": "a", "pinned_sha": "2" * 40}]}))
            self.assertNotEqual(collect_metrics.compute_fingerprint(root)["config_hash"], pinned["config_hash"])

    def test_worktree_sessions_are_found(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp).resolve()
            repo = base / "work" / "my.repo"
            repo.mkdir(parents=True)
            projects = base / "projects"
            slug = str(repo).replace("/", "-").replace(".", "-")
            for name in (slug, slug + "--claude-worktrees-ticket-7", slug + "-other-project"):
                (projects / name).mkdir(parents=True)
            found = collect_metrics.default_transcript_dirs(repo, projects)
            self.assertEqual([p.name for p in found], [slug, slug + "--claude-worktrees-ticket-7"])


class EvaluateAlarmsTest(unittest.TestCase):
    config = {"min_prs": 10, "first_pass_ci_rate_min": 0.7, "revert_rate_max": 0.05, "relative_drop": 0.2}

    def snapshot(self, merged: int, rate: Any, revert_rate: Any) -> Dict[str, Any]:
        return {"pull_requests": {"merged": merged, "first_pass_ci_rate": rate, "revert_rate": revert_rate}}

    def test_below_min_prs(self) -> None:
        alarms, notes = collect_metrics.evaluate_alarms(self.snapshot(3, 0.1, 0.5), None, self.config)
        self.assertEqual(alarms, [])
        self.assertEqual(len(notes), 1)

    def test_null_pull_requests(self) -> None:
        alarms, notes = collect_metrics.evaluate_alarms({"pull_requests": None}, None, self.config)
        self.assertEqual(alarms, [])
        self.assertEqual(len(notes), 1)

    def test_healthy(self) -> None:
        alarms, notes = collect_metrics.evaluate_alarms(self.snapshot(20, 0.9, 0.0), self.snapshot(20, 0.9, 0.0), self.config)
        self.assertEqual(alarms, [])
        self.assertEqual(notes, [])

    def test_low_first_pass_rate(self) -> None:
        alarms, _ = collect_metrics.evaluate_alarms(self.snapshot(20, 0.5, 0.0), None, self.config)
        self.assertEqual(len(alarms), 1)
        self.assertIn("first_pass_ci_rate", alarms[0])

    def test_high_revert_rate(self) -> None:
        alarms, _ = collect_metrics.evaluate_alarms(self.snapshot(20, 0.9, 0.1), None, self.config)
        self.assertEqual(len(alarms), 1)
        self.assertIn("revert_rate", alarms[0])

    def test_no_drop_alarm_when_previous_too_small(self) -> None:
        alarms, _ = collect_metrics.evaluate_alarms(self.snapshot(20, 0.75, 0.0), self.snapshot(5, 1.0, 0.0), self.config)
        self.assertEqual(alarms, [])
        alarms, _ = collect_metrics.evaluate_alarms(self.snapshot(20, 0.75, 0.0), self.snapshot(20, None, 0.0), self.config)
        self.assertEqual(alarms, [])

    def test_relative_drop(self) -> None:
        alarms, _ = collect_metrics.evaluate_alarms(self.snapshot(20, 0.75, 0.0), self.snapshot(20, 1.0, 0.0), self.config)
        self.assertEqual(len(alarms), 1)
        self.assertIn("fell", alarms[0])
        alarms, _ = collect_metrics.evaluate_alarms(self.snapshot(20, 0.85, 0.0), self.snapshot(20, 1.0, 0.0), self.config)
        self.assertEqual(alarms, [])


class CommandLineTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "repo"
        write(self.root / "AGENTS.md", "map\n")
        write(self.root / ".factory" / "config.json", json.dumps({"version": 1}))
        self.transcripts = Path(self.tmp.name) / "transcripts"
        write(
            self.transcripts / "a.jsonl",
            "\n".join([
                json.dumps({"type": "user", "sessionId": "s1", "gitBranch": "main", "message": {"content": "go"}}),
                "{not json",
                json.dumps({"type": "assistant", "sessionId": "s1", "requestId": "r", "message": {"usage": {"output_tokens": 7}}}),
                "",
            ]),
        )
        write(
            self.transcripts / "s1" / "subagents" / "agent-1.jsonl",
            "\n".join([
                json.dumps({"type": "user", "sessionId": "s1", "isSidechain": True, "message": {"content": "brief"}}),
                json.dumps({"type": "assistant", "sessionId": "s1", "isSidechain": True, "requestId": "r2", "message": {"usage": {"output_tokens": 5}}}),
                "",
            ]),
        )
        self.out = Path(self.tmp.name) / "metrics"

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def run_main(self, *extra: str) -> str:
        buffer = io.StringIO()
        with mock.patch.object(collect_metrics, "run_gh", forbidden_gh), redirect_stdout(buffer):
            status = collect_metrics.main([
                "--repo-dir", str(self.root),
                "--out-dir", str(self.out),
                "--transcripts-dir", str(self.transcripts),
                "--no-network",
                *extra,
            ])
        self.assertEqual(status, 0)
        return buffer.getvalue()

    def test_writes_snapshot(self) -> None:
        output = self.run_main()
        files = list(self.out.glob("*.json"))
        self.assertEqual(len(files), 1)
        self.assertEqual(files[0].name, dt.date.today().isoformat() + ".json")
        written = json.loads(files[0].read_text(encoding="utf-8"))
        self.assertEqual(written, json.loads(output))
        self.assertEqual(written["schema"], 1)
        self.assertIsNone(written["pull_requests"])
        self.assertEqual(written["per_merged_pr"], {"user_prompts": None, "output_tokens": None})
        self.assertEqual(written["sessions"]["user_prompts"], 1)
        self.assertEqual(written["sessions"]["output_tokens"], 12)
        self.assertEqual(written["sessions"]["sessions"], 1)
        self.assertEqual(written["alarms"], [])
        self.assertNotIn(self.tmp.name, output)
        self.run_main()
        self.assertEqual(len(list(self.out.glob("*.json"))), 1)

    def test_no_write(self) -> None:
        output = self.run_main("--no-write")
        json.loads(output)
        self.assertFalse(self.out.exists())

    def test_missing_transcripts_gives_null_sessions(self) -> None:
        buffer = io.StringIO()
        with mock.patch.object(collect_metrics, "run_gh", forbidden_gh), redirect_stdout(buffer):
            collect_metrics.main([
                "--repo-dir", str(self.root),
                "--transcripts-dir", str(Path(self.tmp.name) / "absent"),
                "--no-network",
                "--no-write",
            ])
        self.assertIsNone(json.loads(buffer.getvalue())["sessions"])

    def test_previous_snapshot_used(self) -> None:
        write(self.out / "2000-01-01.json", json.dumps({"pull_requests": {"first_pass_ci_rate": 1.0}}))
        write(self.out / "2000-02-01.json", json.dumps({"pull_requests": {"first_pass_ci_rate": 0.5}}))
        previous = collect_metrics.read_previous(self.out, "2000-02-01.json")
        self.assertEqual(previous["pull_requests"]["first_pass_ci_rate"], 1.0)

    def network_snapshot(
        self, prs: List[Dict[str, Any]], messages: Any = None, broken: Any = (), states: Any = None
    ) -> Dict[str, Any]:
        self.calls: List[List[str]] = []

        def commits_of(number: int) -> List[Dict[str, Any]]:
            if number in broken:
                raise collect_metrics._GhError("gh exited with status 1")
            return [
                {
                    "oid": "%d-%d" % (number, index),
                    "message": (messages or {}).get(number, "Do it") if index == 0 else "Go on",
                    "statusCheckRollup": {"state": state} if state else None,
                }
                for index, state in enumerate((states or {}).get(number, ["SUCCESS", None]))
            ]

        def fake_gh(args: List[str]) -> Any:
            self.calls.append(args)
            if args[:2] == ["pr", "list"]:
                return [{key: value for key, value in entry.items() if key != "commits"} for entry in prs]
            listed = re.match(r"repos/o/r/pulls/(\d+)/commits\?per_page=100$", args[-1])
            if listed:
                return [{"sha": c["oid"], "commit": c} for c in commits_of(int(listed.group(1)))]
            checked = re.match(r"repos/o/r/commits/(\d+)-(\d+)/check-runs\?per_page=100$", args[-1])
            if checked:
                rollup = commits_of(int(checked.group(1)))[int(checked.group(2))]["statusCheckRollup"]
                return {"check_runs": [{"conclusion": rollup["state"].lower()}] if rollup else []}
            raise AssertionError(args)

        return collect_metrics.build_snapshot(
            self.root, "o/r", 30, [self.transcripts], self.out, False, NOW, gh=fake_gh,
        )

    def test_network_path_with_fake_gh(self) -> None:
        snapshot = self.network_snapshot([pr(i, i) for i in range(1, 13)])
        self.assertEqual(snapshot["pull_requests"]["merged"], 12)
        self.assertEqual(snapshot["pull_requests"]["first_pass_ci_rate"], 1.0)
        self.assertAlmostEqual(snapshot["per_merged_pr"]["user_prompts"], round(1 / 12, 2))
        self.assertEqual(snapshot["alarms"], [])

    def test_the_first_pass_rate_reads_the_first_push_and_not_the_first_commit(self) -> None:
        snapshot = self.network_snapshot([pr(1, 1), pr(2, 1), pr(3, 1)], states={
            1: [None, None, "SUCCESS"],
            2: [None, "FAILURE", "SUCCESS"],
            3: [None, None],
        })
        self.assertEqual(snapshot["pull_requests"]["first_pass_ci_rate"], 0.5)

    def test_the_list_call_leaves_out_commits_which_github_refuses_for_more_than_49_pull_requests(self) -> None:
        self.network_snapshot([pr(1, 1)])
        fields = self.calls[0][self.calls[0].index("--json") + 1].split(",")
        self.assertIn("labels", fields)
        self.assertNotIn("commits", fields)

    def test_an_agent_is_recognised_by_a_co_author_line_in_any_commit(self) -> None:
        line = "Fix\n\nCo-Authored-By: Claude Opus <noreply@anthropic.com>"
        snapshot = self.network_snapshot([pr(1, 1), pr(2, 1)], messages={2: line})
        self.assertEqual(snapshot["pull_requests"]["agent_merged"], 1)

    def test_a_pull_request_whose_commits_cannot_be_read_still_counts_as_merged(self) -> None:
        snapshot = self.network_snapshot([pr(1, 1), pr(2, 1, labels=[{"name": "agent"}])], broken=(2,))
        self.assertEqual(snapshot["pull_requests"]["merged"], 2)
        self.assertEqual(snapshot["pull_requests"]["agent_merged"], 1)
        self.assertEqual(snapshot["pull_requests"]["first_pass_ci_rate"], 1.0)
        self.assertTrue(any("could not be read for 1 pull requests" in note for note in snapshot["notes"]), snapshot["notes"])

    def test_the_number_of_agent_pull_requests_is_null_when_commits_it_depends_on_were_not_read(self) -> None:
        labelled = pr(101, 1, labels=[{"name": "agent"}])
        outside = pr(101, 1, merged_days_ago=30.5)
        hundred = [pr(i, 1) for i in range(1, 101)]
        for name, prs, broken, expected in (
            ("a lookup failed", [pr(1, 1), pr(2, 1), labelled], (2,), None),
            ("a lookup was not made", hundred + [pr(101, 1)], (), None),
            ("the label decides without a lookup", hundred + [labelled], (), 1),
            ("merged before the window", hundred + [outside], (), 0),
        ):
            with self.subTest(name):
                snapshot = self.network_snapshot(prs, broken=broken)
                self.assertEqual(snapshot["pull_requests"]["agent_merged"], expected)
                notes = [note for note in snapshot["notes"] if note.startswith("agent_merged is null")]
                self.assertEqual(len(notes), 1 if expected is None else 0, snapshot["notes"])

    def test_commits_and_checks_are_read_for_the_first_hundred_only(self) -> None:
        snapshot = self.network_snapshot([pr(i, 1) for i in range(1, 103)])
        self.assertEqual(snapshot["pull_requests"]["merged"], 102)
        self.assertEqual(sum(1 for call in self.calls if "/pulls/" in call[-1]), 100)
        self.assertTrue(any("first 100 pull requests only" in note for note in snapshot["notes"]), snapshot["notes"])


if __name__ == "__main__":
    unittest.main()
