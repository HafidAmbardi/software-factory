from __future__ import annotations

import runpy
import unittest
from pathlib import Path
from typing import Dict, List

ROOT = Path(__file__).resolve().parents[1]
EVALS = ROOT / "plugins" / "factory" / "evals"
front_matter = runpy.run_path(str(ROOT / "scripts" / "gen_docs.py"))["front_matter"]


def graders(case: Path) -> Dict[str, Dict[str, str]]:
    return {path.stem: front_matter(path.read_text(encoding="utf-8")) for path in sorted(case.glob("graders/*.md"))}


# https://code.claude.com/docs/en/plugin-evals.md#compare-against-a-no-plugin-baseline
def counts_in_both_arms(grader: Dict[str, str]) -> bool:
    left_out_by_default = grader["type"] == "tool_used" and grader["tool"] == "Skill"
    return grader.get("arm", "with-only" if left_out_by_default else "both") == "both"


class ComparisonTest(unittest.TestCase):
    def setUp(self) -> None:
        self.counted: Dict[str, Dict[str, Dict[str, str]]] = {
            prompt.parent.name: {
                name: grader for name, grader in graders(prompt.parent).items() if counts_in_both_arms(grader)
            }
            for prompt in sorted(EVALS.glob("*/prompt.md"))
        }

    def test_the_lane_line_counts_only_where_no_lane_is_the_right_answer(self) -> None:
        reads_the_lane_line: Dict[str, List[str]] = {}
        for case, counted in self.counted.items():
            for name, grader in counted.items():
                if "Lane:" in grader.get("pattern", ""):
                    reads_the_lane_line.setdefault(case, []).append(name)
        self.assertEqual(reads_the_lane_line, {"intake-question": ["no-lane-line"]})

    def test_every_case_keeps_a_grader_that_counts_in_both_arms(self) -> None:
        without_one = [case for case, counted in self.counted.items() if not counted]
        self.assertEqual(without_one, [], "Claude Code counts every grader of such a case again")


if __name__ == "__main__":
    unittest.main()
