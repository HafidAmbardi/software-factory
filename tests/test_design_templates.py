from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "plugins" / "factory" / "skills" / "design"
CHECKER = SKILL / "scripts" / "design_check.py"
TEMPLATES = SKILL / "templates"
EXAMPLE_REPO = ROOT / "tests" / "fixtures" / "design-record"
RECORD = Path("docs") / "design" / "firing-board"
STAGE_FILES = [
    "1-frame.md",
    "2-evidence.md",
    "3-define.md",
    "4-structure.md",
    "5-skeleton.md",
    "6-surface.md",
    "7-qa.md",
]
DELIMITER = re.compile(r"^\|\s*:?-{3,}")
NEEDS_CHECKER = "waits for plugins/factory/skills/design/scripts/design_check.py"


def table_headers(path: Path) -> List[List[str]]:
    lines = path.read_text(encoding="utf-8").splitlines()
    headers: List[List[str]] = []
    for line, following in zip(lines, lines[1:]):
        if line.startswith("|") and DELIMITER.match(following):
            headers.append([cell.strip() for cell in line.strip().strip("|").split("|")])
    return headers


def run_check(repo: Path, stage: int) -> Dict[str, Any]:
    result = subprocess.run(
        [sys.executable, str(CHECKER), "--dir", str(repo / RECORD), "--repo", str(repo), "--stage", str(stage), "--json"],
        capture_output=True,
        text=True,
        timeout=60,
    )
    report: Dict[str, Any] = json.loads(result.stdout)
    report["exit"] = result.returncode
    return report


def messages(report: Dict[str, Any]) -> str:
    return "\n".join("%s:%s: %s" % (p["file"], p["line"], p["message"]) for p in report["problems"])


class TemplatesMatchTheExample(unittest.TestCase):
    def test_every_stage_template_has_the_example_headers(self) -> None:
        for name in STAGE_FILES:
            with self.subTest(file=name):
                template = table_headers(TEMPLATES / name)
                self.assertTrue(template, "%s has no table" % name)
                self.assertEqual(template, table_headers(EXAMPLE_REPO / RECORD / name))

    def test_design_md_template_has_the_example_headers_and_headings(self) -> None:
        template, example = TEMPLATES / "DESIGN.md", EXAMPLE_REPO / "docs" / "design" / "DESIGN.md"
        self.assertEqual(table_headers(template), table_headers(example))
        headings = [
            [line for line in path.read_text(encoding="utf-8").splitlines() if line.startswith("## ")]
            for path in (template, example)
        ]
        self.assertEqual(headings[0], headings[1])

    def test_stage_templates_and_stage_files_come_in_sevens(self) -> None:
        self.assertEqual(sorted(p.name for p in TEMPLATES.glob("[1-7]-*.md")), STAGE_FILES)
        self.assertEqual(sorted(p.name for p in (SKILL / "stages").glob("*.md")), STAGE_FILES)

    def test_the_example_stays_short(self) -> None:
        total = sum(len((EXAMPLE_REPO / RECORD / name).read_text(encoding="utf-8").splitlines()) for name in STAGE_FILES)
        self.assertLess(total, 250)


@unittest.skipUnless(CHECKER.is_file(), NEEDS_CHECKER)
class TheExamplePassesTheCheck(unittest.TestCase):
    def test_it_passes_at_every_stage(self) -> None:
        for stage in range(1, 8):
            with self.subTest(stage=stage):
                report = run_check(EXAMPLE_REPO, stage)
                self.assertEqual(report["problems"], [], messages(report))
                self.assertEqual(report["exit"], 0)

    def test_the_summary_names_the_size_and_the_direction(self) -> None:
        summary = run_check(EXAMPLE_REPO, 7)["summary"]
        self.assertEqual(summary["size"], "medium")
        self.assertEqual(summary["direction"], "new")
        self.assertEqual(summary["items"]["CHECK"], 10)
        self.assertEqual(
            summary["accepted_issues"],
            [{"id": "ISSUE-2", "severity": 1}, {"id": "ISSUE-5", "severity": 3}, {"id": "ISSUE-6", "severity": 3}],
        )
        self.assertEqual(summary["screens"], [{"screen": "Board", "musts": 4}, {"screen": "Claim sheet", "musts": 3}])


@unittest.skipUnless(CHECKER.is_file(), NEEDS_CHECKER)
class ABrokenCopyFails(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name) / "repo"
        shutil.copytree(EXAMPLE_REPO, self.repo)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def edit(self, name: str, old: str, new: str) -> None:
        path = self.repo / RECORD / name
        text = path.read_text(encoding="utf-8")
        self.assertEqual(text.count(old), 1, "%r should occur once in %s" % (old, name))
        path.write_text(text.replace(old, new), encoding="utf-8")

    def drop_row(self, name: str, item_id: str) -> None:
        path = self.repo / RECORD / name
        lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
        kept = [line for line in lines if not line.startswith("| %s |" % item_id)]
        self.assertEqual(len(lines) - len(kept), 1)
        path.write_text("".join(kept), encoding="utf-8")

    def assert_fails(self, stage: int, mention: str) -> None:
        report = run_check(self.repo, stage)
        self.assertEqual(report["exit"], 1)
        self.assertIn(mention, messages(report))

    def test_the_untouched_copy_passes(self) -> None:
        self.assertEqual(run_check(self.repo, 7)["exit"], 0)

    def test_without_one_citation(self) -> None:
        self.edit("3-define.md", "| BRIEF-1, FACT-4 |", "| |")
        self.assert_fails(3, "REQ-2")

    def test_without_one_state(self) -> None:
        self.drop_row("5-skeleton.md", "STATE-6")
        self.edit("6-surface.md", "| STATE-5, STATE-6, STATE-7 |", "| STATE-5, STATE-7 |")
        self.assert_fails(5, "error")

    def test_without_one_check(self) -> None:
        self.drop_row("7-qa.md", "CHECK-9")
        self.assert_fails(7, "SPEC-7")

    def test_with_a_missing_screenshot(self) -> None:
        (self.repo / RECORD / "shots" / "board-loading-1280.txt").unlink()
        self.assert_fails(7, "CHECK-3")

    def test_with_a_direction_the_owner_did_not_choose(self) -> None:
        self.edit("6-surface.md", "| direction | owner |", "| direction | agent |")
        self.assert_fails(6, "DECISION-7")

    def test_with_a_fallen_direction_the_owner_did_not_cite(self) -> None:
        self.edit("6-surface.md", "| REQ-1, ISSUE-3, ISSUE-4, ISSUE-5, ISSUE-6 |", "| REQ-1, ISSUE-3, ISSUE-4, ISSUE-5 |")
        self.assert_fails(6, "ISSUE-6 is accepted with severity 3")

    def test_with_a_requirement_that_rests_on_a_model_alone(self) -> None:
        self.edit("3-define.md", "| FACT-7, ASSUME-3 |", "| FACT-7 |")
        self.assert_fails(3, "REQ-6")


if __name__ == "__main__":
    unittest.main()
