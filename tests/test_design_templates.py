from __future__ import annotations

import json
import re
import subprocess
import sys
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
    "7-handoff.md",
    "8-qa.md",
]
DELIMITER = re.compile(r"^\|\s*:?-{3,}")


SCREEN_TABLE = ["#", "Element", "Evidence", "Principle", "Rejected", "Test"]


def table_headers(path: Path) -> List[List[str]]:
    lines = path.read_text(encoding="utf-8").splitlines()
    headers: List[List[str]] = []
    for line, following in zip(lines, lines[1:]):
        if line.startswith("|") and DELIMITER.match(following):
            header = [cell.strip() for cell in line.strip().strip("|").split("|")]
            repeated = header == SCREEN_TABLE and headers and headers[-1] == header
            if not repeated:
                headers.append(header)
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

    def test_stage_templates_and_stage_files_come_in_eights(self) -> None:
        self.assertEqual(sorted(p.name for p in TEMPLATES.glob("[1-8]-*.md")), STAGE_FILES)
        self.assertEqual(sorted(p.name for p in (SKILL / "stages").glob("*.md")), STAGE_FILES)

    def test_the_example_stays_short(self) -> None:
        total = sum(len((EXAMPLE_REPO / RECORD / name).read_text(encoding="utf-8").splitlines()) for name in STAGE_FILES)
        self.assertLess(total, 900)


class TheExamplePassesTheCheck(unittest.TestCase):
    def test_it_passes_at_every_stage(self) -> None:
        for stage in range(1, 9):
            with self.subTest(stage=stage):
                report = run_check(EXAMPLE_REPO, stage)
                self.assertEqual(report["problems"], [], messages(report))
                self.assertEqual(report["exit"], 0)

    def test_the_summary_names_the_size_and_the_direction(self) -> None:
        summary = run_check(EXAMPLE_REPO, 8)["summary"]
        self.assertEqual(summary["size"], "medium")
        self.assertEqual(summary["direction"], "new")
        self.assertEqual(summary["items"]["CHECK"], 12)
        self.assertEqual(
            summary["accepted_issues"],
            [{"id": "ISSUE-2", "severity": 1}, {"id": "ISSUE-5", "severity": 3}, {"id": "ISSUE-6", "severity": 3}],
        )
        self.assertEqual(summary["screens"], [{"screen": "Board", "musts": 4}, {"screen": "Claim sheet", "musts": 3}])


if __name__ == "__main__":
    unittest.main()
