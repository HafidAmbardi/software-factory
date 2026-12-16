from __future__ import annotations

import copy
import importlib.util
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from types import ModuleType
from typing import Any, Dict, List, Optional, Tuple
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "plugins" / "factory" / "skills" / "design"
SCRIPT = SKILL / "scripts" / "design_check.py"
TEMPLATES = SKILL / "templates"
EXAMPLE_REPO = ROOT / "tests" / "fixtures" / "design-record"
EXAMPLE_RECORD = Path("docs") / "design" / "firing-board"

STAGE_NAMES: Dict[int, str] = {
    1: "1-frame.md",
    2: "2-evidence.md",
    3: "3-define.md",
    4: "4-structure.md",
    5: "5-skeleton.md",
    6: "6-surface.md",
    7: "7-handoff.md",
    8: "8-qa.md",
}

ALLOWED_STAGES: Dict[str, set] = {
    "BRIEF": {1},
    "FACT": {2},
    "ASSUME": {2},
    "REQ": {3},
    "UC": {3},
    "STEP": {4},
    "STATE": {5},
    "SPEC": {6},
    "CHECK": {8},
    "DECISION": {3, 4, 5, 6, 7},
    "ISSUE": {5, 6, 8},
}

RECORD: Dict[str, str] = {
    "1-frame.md": """---
size: large
confirmed: 2026-11-30
---
# Frame

| Id | Statement | Kind |
|---|---|---|
| BRIEF-1 | Fewer people abandon checkout | outcome |
| BRIEF-2 | No new payment provider | limit |
| BRIEF-3 | People leave at the address form | problem |
| BRIEF-4 | Shoppers who buy once or twice a year | people |
""",
    "2-evidence.md": """# Evidence

| Id | Fact | Class | Source |
|---|---|---|---|
| FACT-1 | 38% of sessions end at the address form | data | analytics export, November 2026 |
| FACT-2 | Long forms lose more people | desk | Form study, https://example.com/research/forms |
| FACT-3 | The form posts every field in one request | repo | `src/checkout/form.py:1` posts the whole form |
| FACT-4 | A generated persona asked for a guest path | synthetic | model |

| Id | Assumption | Test | Status |
|---|---|---|---|
| ASSUME-1 | Guests finish more often than members | compare completion in a two-week trial | open |
""",
    "3-define.md": """---
confirmed: 2026-12-01
---
# Define

| Id | Requirement | Priority | Cites |
|---|---|---|---|
| REQ-1 | A person can pay without an account | must | BRIEF-1, FACT-1 |
| REQ-2 | The total is visible before payment | should | FACT-2 FACT-4 |
| REQ-3 | The basket survives a closed tab | could | ASSUME-1, FACT-3 |

| Id | Decision | Rejected | Type | By | Cites |
|---|---|---|---|---|---|
| DECISION-1 | Guest path comes first | account first \\| a login wall | evidence | agent | REQ-1, FACT-1 |
""",
    "4-structure.md": """# Structure

| Id | Step | Screen | Cites |
|---|---|---|---|
| STEP-1 | Enter the delivery address | Address form | REQ-1 |
| STEP-2 | Review the order and its total | Review | REQ-2, REQ-1 |

| Id | Decision | Type | By | Cites | Rejected |
|---|---|---|---|---|---|
| DECISION-9 | Review gets its own screen | evidence | agent | FACT-3, STEP-2 | One long page with the form |
""",
    "5-skeleton.md": """---
inspected: 2026-12-03
---
# Skeleton

| Id | State | Screen | Kind | Cites | Mockup |
|---|---|---|---|---|---|
| STATE-1 | Address form, empty | Address form | default | STEP-1 | mockups/address-form.html#state-1 |
| STATE-2 | Address form, field error | Address form | error | STEP-1 | mockups/address-form.html#state-2 |
| STATE-3 | Review, loaded | Review | default | STEP-2 | mockups/review.html#state-3 |

| Id | Issue | Severity | Status | Cites |
|---|---|---|---|---|
| ISSUE-1 | The error text sits far from its field | 2 | open | STATE-2 |

| Screen | Not needed | Reason |
|---|---|---|
| Address form | loading | The form is part of the page |
| Address form | empty | The form opens empty, so that is its default |
| Review | loading | The order is already in the page |
| Review | empty | An empty basket never reaches this step |
| Review | error | Payment errors belong to the payment page |
""",
    "6-surface.md": """---
direction: inherited
critiqued: 2026-12-05
---
# Surface

| Id | Spec | Cites |
|---|---|---|
| SPEC-1 | Address form | STATE-1, STATE-2 |
| SPEC-2 | Review panel | STATE-3 |

| Pair | Text | Background | Use |
|---|---|---|---|
| Body text | color.text.primary | color.bg.surface | text |
| Hint text | `color.text.muted` | `color.bg.surface` | |
""",
}

QA = """---
critiqued: 2026-12-09
---
# QA

| Id | Check | Result | Evidence | Cites |
|---|---|---|---|---|
| CHECK-1 | Address form at 320 px | pass | `shots/address-form.png` | SPEC-1 |
| CHECK-2 | Review panel by keyboard | pass | `shots/keyboard.txt` shows the focus order | SPEC-2 |

| Id | Issue | Severity | Status | Cites |
|---|---|---|---|---|
| ISSUE-2 | The total is clipped at 320 px | 1 | fixed | SPEC-2 |
"""

TOKENS: Dict[str, Any] = {
    "color": {
        "$type": "color",
        "base": {
            "black": {"$value": "#000000"},
            "white": {"$value": "#ffffff"},
            "grey": {"$value": "#767676"},
        },
        "text": {
            "primary": {"$value": "{color.base.black}"},
            "muted": {"$value": "{color.base.grey}"},
        },
        "bg": {"surface": {"$value": "{color.base.white}"}},
    }
}

SUMMARY_KEYS = {
    "stage",
    "size",
    "items",
    "decisions",
    "direction",
    "open_assumptions",
    "unvalidated_requirements",
    "open_issues",
    "accepted_issues",
    "screens",
    "sections_not_written",
}

REQ_1 = "| REQ-1 | A person can pay without an account | must | BRIEF-1, FACT-1 |"
REQ_2 = "| REQ-2 | The total is visible before payment | should | FACT-2 FACT-4 |"
REQ_3 = "| REQ-3 | The basket survives a closed tab | could | ASSUME-1, FACT-3 |"
DECISION_1 = "| DECISION-1 | Guest path comes first | account first \\| a login wall | evidence | agent | REQ-1, FACT-1 |"
STEP_1 = "| STEP-1 | Enter the delivery address | Address form | REQ-1 |"
STEP_2 = "| STEP-2 | Review the order and its total | Review | REQ-2, REQ-1 |"
STATE_2 = "| STATE-2 | Address form, field error | Address form | error | STEP-1 | mockups/address-form.html#state-2 |"
STATE_3 = "| STATE-3 | Review, loaded | Review | default | STEP-2 | mockups/review.html#state-3 |"
ISSUE_1 = "| ISSUE-1 | The error text sits far from its field | 2 | open | STATE-2 |"
NO_LOADING = "| Review | loading | The order is already in the page |"
NO_EMPTY = "| Review | empty | An empty basket never reaches this step |"
NO_ERROR = "| Review | error | Payment errors belong to the payment page |"
SPEC_2 = "| SPEC-2 | Review panel | STATE-3 |"
CHECK_2 = "| CHECK-2 | Review panel by keyboard | pass | `shots/keyboard.txt` shows the focus order | SPEC-2 |"
ISSUE_2 = "| ISSUE-2 | The total is clipped at 320 px | 1 | fixed | SPEC-2 |"
FACT_1 = "| FACT-1 | 38% of sessions end at the address form | data | analytics export, November 2026 |"
FACT_2 = "| FACT-2 | Long forms lose more people | desk | Form study, https://example.com/research/forms |"
FACT_3 = "| FACT-3 | The form posts every field in one request | repo | `src/checkout/form.py:1` posts the whole form |"
ASSUME_1 = "| ASSUME-1 | Guests finish more often than members | compare completion in a two-week trial | open |"
HINT_PAIR = "| Hint text | `color.text.muted` | `color.bg.surface` | |"
PAIR_TABLE_HEADER = "| Pair | Text | Background | Use |"
BRIEF_1 = "| BRIEF-1 | Fewer people abandon checkout | outcome |"
EVIDENCE_2 = "| `shots/keyboard.txt` shows the focus order |"
DECISION_HEADER = "| Id | Decision | Type | By | Cites | Rejected |"


DIRECTIONS_HEADER = "| Direction | Layout idea | Type | Colour | Bold element | Shot |"
DIRECTION_A = "| A, Ledger | One column like a till receipt | Plex Mono | Ink on paper white | The running total | `shots/dir-a.png` |"
DIRECTION_B = "| B, Cards | One card per step | Inter | Navy and sand | The step number | `shots/dir-b.png`, `shots/dir-b-r1.png` |"


def load_module() -> ModuleType:
    spec = importlib.util.spec_from_file_location("design_check", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules["design_check"] = module
    spec.loader.exec_module(module)
    return module


design_check = load_module()

RESTS_ON: Dict[int, str] = {1: "BRIEF-3", 2: "FACT-1", 3: "REQ-1", 4: "REQ-1, UC-1", 5: "STEP-1", 6: "STATE-1", 7: "REQ-1"}
UC_1 = "| UC-1 | Pay as a guest | REQ-1, REQ-2 |"


SECTION_BODIES: Dict[str, str] = {
    "Layout proposals": "[Proposal A](mockups/proposal-a.html) puts the form first.",
    "Tuning": "[The tuning page](mockups/tune.html) holds the owner's settings.",
    "Success metrics": "Completed payments per session measure BRIEF-1.",
    "Validation plan": "A two-week trial tests ASSUME-1.",
    "Screens": "".join(
        "\n### %s\n\n[The page](mockups/%s)\n\n| # | Element | Evidence | Principle | Rejected | Test |\n"
        "|---|---|---|---|---|---|\n| 1 | The first field | REQ-1 | Errors by their field | A wizard | 5 of 5 finish |\n"
        % (screen, page) for screen, page in (("Address form", "address-form.html"), ("Review", "review.html"))
    ),
}
MOCKUPS: Dict[str, str] = {
    "address-form.html": '<main data-mark="1"><section id="state-1">Address</section><section id="state-2">Fix the postcode</section></main>',
    "review.html": '<main data-mark="1">%s</main>' % "".join('<section id="state-%d">Review</section>' % n for n in range(3, 8)),
    "proposal-a.html": "<main>Address, then review</main>",
    "tune.html": "<main>Tuning</main>",
}
ENTRY = "# Agents\n\nRead [the index](README.md), [the brief](7-handoff.md) and [the look](../DESIGN.md).\n"
KIT = "<main><div data-component=\"Button\"><button data-state=\"default\">Pay</button></div></main>\n"


def section(heading: str, diagram: bool, rests_on: str) -> str:
    body = "```mermaid\nflowchart LR\n  a --> b\n```" if diagram else SECTION_BODIES.get(heading, "It follows from the items above.")
    return "\n## %s\n\nRests on: %s\n\n%s\n" % (heading, rests_on, body)


def sections(stage: int) -> str:
    return "".join(
        section(entry.heading, entry.diagram, RESTS_ON[stage]) for entry in design_check.ARTIFACTS if entry.stage == stage
    )


def with_sections(stage: int, text: str) -> str:
    head, title, rest = text.partition("# %s\n" % design_check.STAGE_TITLES[stage])
    extra = "\n| Id | Use case | Cites |\n|---|---|---|\n%s\n" % UC_1 if stage == 3 else ""
    return head + title + sections(stage) + extra + rest


HANDOFF = with_sections(7, "# Handoff\n")
for _stage in range(1, 7):
    RECORD[STAGE_NAMES[_stage]] = with_sections(_stage, RECORD[STAGE_NAMES[_stage]])


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def run_main(*args: str) -> Tuple[int, str]:
    stdout, stderr = io.StringIO(), io.StringIO()
    with redirect_stdout(stdout), redirect_stderr(stderr):
        try:
            status = design_check.main(list(args))
        except SystemExit as exc:
            status = exc.code
    return status, stdout.getvalue()


def run_script(*args: str, cwd: Optional[Path] = None) -> Tuple[int, str, str]:
    completed = subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True,
        text=True,
        timeout=60,
        cwd=str(cwd) if cwd else None,
    )
    return completed.returncode, completed.stdout, completed.stderr


def has_git_parent(path: Path) -> bool:
    return any((candidate / ".git").exists() for candidate in (path, *path.parents))


def snapshot(root: Path) -> Dict[str, Optional[bytes]]:
    return {
        path.relative_to(root).as_posix(): path.read_bytes() if path.is_file() else None
        for path in sorted(root.rglob("*"))
    }


def quoted(text: str) -> str:
    return '"%s"' % text


def table(header: str, *rows: str) -> str:
    cells = header.count("|") - 1
    return "\n%s\n|%s\n%s\n" % (header, "---|" * cells, "\n".join(rows))


class RecordTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name).resolve()
        self.repo = self.base / "product"
        self.record = self.repo / "docs" / "design" / "checkout"
        self.files: Dict[str, str] = dict(RECORD)
        self.mockups: Dict[str, str] = dict(MOCKUPS)
        self.tokens: Any = copy.deepcopy(TOKENS)
        self.token_text: Optional[str] = None
        write(self.repo / "src" / "checkout" / "form.py", "pass\n" * 12)
        self.product_design = self.repo / "docs" / "design" / "DESIGN.md"
        self.kit = self.repo / "docs" / "design" / "kit.html"
        write(self.kit, KIT)
        self.linked = True
        self.entry: Optional[str] = ENTRY
        write(self.product_design, "# Design\n\n## Direction\n\nA calm ledger look.\n")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def reset(self) -> None:
        self.files = dict(RECORD)
        self.mockups = dict(MOCKUPS)
        self.tokens = copy.deepcopy(TOKENS)
        self.token_text = None

    def keep_stages(self, last: int) -> None:
        self.files = {name: text for name, text in self.files.items() if int(name[0]) <= last}

    def edit(self, name: str, old: str, new: str) -> None:
        self.assertEqual(self.files[name].count(old), 1, "%r must occur once in %s" % (old, name))
        self.files[name] = self.files[name].replace(old, new)

    def add_row(self, name: str, after: str, row: str) -> None:
        self.edit(name, after + "\n", "%s\n%s\n" % (after, row))

    def line(self, name: str, needle: str) -> int:
        for number, line in enumerate(self.files[name].splitlines(), start=1):
            if needle in line:
                return number
        raise AssertionError("%r is not in %s" % (needle, name))

    def muted(self, value: Any) -> None:
        self.tokens["color"]["text"]["muted"] = {"$value": value}

    def add_tokens_key(self, line: str) -> None:
        self.edit("6-surface.md", "---\ndirection: inherited\n", "---\n%s\ndirection: inherited\n" % line)

    def hint_line(self) -> int:
        return self.line("6-surface.md", "| Hint text |")

    def build(self) -> None:
        if self.record.exists():
            shutil.rmtree(self.record)
        self.record.mkdir(parents=True)
        if "8-qa.md" in self.files:
            self.files.setdefault("7-handoff.md", HANDOFF)
        for name, text in self.files.items():
            write(self.record / name, text)
        if "6-surface.md" in self.files:
            for shot in ("dir-a.png", "dir-b.png", "dir-b-r1.png"):
                if self.names(shot):
                    write(self.record / "shots" / shot, "image of %s\n" % shot)
        if "8-qa.md" in self.files:
            if self.names("address-form.png"):
                write(self.record / "shots" / "address-form.png", "image of address-form.png\n")
            write(self.record / "shots" / "keyboard.txt", "image\n")
        for name, page in self.mockups.items():
            write(self.record / "mockups" / name, page)
        if "7-handoff.md" in self.files:
            write(self.record / "README.md", "# Index\n")
            if self.entry is not None:
                write(self.record / "AGENTS.md", self.entry)
        if self.linked:
            design_check.link_record(self.record)
        if self.token_text is not None:
            write(self.record / "design.tokens.json", self.token_text)
        elif self.tokens is not None:
            write(self.record / "design.tokens.json", json.dumps(self.tokens, indent=2))

    def names(self, file_name: str) -> bool:
        return any(file_name in text for text in list(self.files.values()) + list(self.mockups.values()))

    def check(self, *args: str) -> Tuple[int, Dict[str, Any]]:
        self.build()
        status, output = run_main("--dir", str(self.record), "--repo", str(self.repo), "--json", *args)
        return status, json.loads(output)

    def assert_passes(self, *args: str) -> Dict[str, Any]:
        status, data = self.check(*args)
        self.assertEqual(data["problems"], [])
        self.assertEqual(status, 0)
        return data

    def assert_problems(self, expected: List[Tuple[str, int, str]], *args: str) -> Dict[str, Any]:
        status, data = self.check(*args)
        found = [(problem["file"], problem["line"]) for problem in data["problems"]]
        self.assertEqual(found, [(name, line) for name, line, _ in expected], data["problems"])
        for problem, (_, _, fragment) in zip(data["problems"], expected):
            self.assertIn(fragment, problem["message"])
        self.assertEqual(status, 1)
        return data


class ValidRecordTest(RecordTestCase):
    def test_complete_record_passes_at_stage_6(self) -> None:
        data = self.assert_passes()
        self.assertEqual((data["stage"], data["size"]), (6, "large"))
        self.assertEqual(
            data["summary"],
            {
                "stage": 6,
                "size": "large",
                "items": {
                    "BRIEF": 4,
                    "REF": 0,
                    "FACT": 4,
                    "ASSUME": 1,
                    "REQ": 3,
                    "UC": 1,
                    "STEP": 2,
                    "STATE": 3,
                    "SPEC": 2,
                    "CHECK": 0,
                    "DECISION": 2,
                    "ISSUE": 1,
                },
                "decisions": {"evidence": 2, "direction": 0, "constraint": 0, "assumption": 0},
                "direction": "inherited",
                "open_assumptions": ["ASSUME-1"],
                "unvalidated_requirements": [],
                "open_issues": [{"id": "ISSUE-1", "severity": 2}],
                "accepted_issues": [],
                "screens": [{"screen": "Address form", "musts": 1}, {"screen": "Review", "musts": 1}],
                "sections_not_written": [],
            },
        )

    def test_stage_defaults_to_the_highest_stage_file_present(self) -> None:
        for last in (1, 2, 3, 4, 5):
            with self.subTest(last=last):
                self.reset()
                self.keep_stages(last)
                self.assertEqual(self.assert_passes()["stage"], last)

    def test_record_with_a_qa_file_is_checked_at_stage_8(self) -> None:
        self.files["8-qa.md"] = QA
        data = self.assert_passes()
        self.assertEqual(data["stage"], 8)
        self.assertEqual(data["summary"]["items"]["ISSUE"], 2)
        self.assertEqual(data["summary"]["open_issues"], [{"id": "ISSUE-1", "severity": 2}])

    def test_record_passes_at_every_stage_from_1_to_7(self) -> None:
        for direction in ("inherited", "new"):
            self.reset()
            self.files["8-qa.md"] = QA
            if direction == "new":
                self.edit("6-surface.md", "direction: inherited", "direction: new")
                self.files["6-surface.md"] += table(DIRECTIONS_HEADER, DIRECTION_A, DIRECTION_B) + table(
                    DECISION_HEADER, "| DECISION-2 | A calm ledger look | direction | owner | BRIEF-1 | A busy look |"
                )
            for stage in STAGE_NAMES:
                with self.subTest(direction=direction, stage=stage, record="complete"):
                    self.assertEqual(self.assert_passes("--stage", str(stage))["stage"], stage)
            for stage in reversed(list(STAGE_NAMES)):
                with self.subTest(direction=direction, stage=stage, record="up to this stage"):
                    self.keep_stages(stage)
                    self.assertEqual(self.assert_passes()["stage"], stage)

    def test_stage_option_overrides_the_default(self) -> None:
        data = self.assert_passes("--stage", "3")
        self.assertEqual((data["stage"], data["summary"]["stage"]), (3, 3))

    def test_file_above_the_stage_is_still_parsed_and_checked(self) -> None:
        self.edit("4-structure.md", STEP_1, STEP_1.replace("| REQ-1 |", "| |"))
        data = self.assert_problems(
            [("4-structure.md", self.line("4-structure.md", "| STEP-1 |"), "STEP-1 cites nothing")],
            "--stage", "3",
        )
        self.assertEqual(data["summary"]["items"]["STEP"], 2)

    def test_requirement_resting_only_on_assumptions_is_listed_not_failed(self) -> None:
        self.edit("3-define.md", REQ_3, "| REQ-3 | The basket survives a closed tab | could | ASSUME-1 |")
        self.assertEqual(self.assert_passes()["summary"]["unvalidated_requirements"], ["REQ-3"])


class StageFileTest(RecordTestCase):
    def test_missing_stage_file(self) -> None:
        self.keep_stages(3)
        self.assert_problems([("4-structure.md", 0, "file is missing")], "--stage", "4")

    def test_every_file_up_to_the_stage_is_required(self) -> None:
        self.keep_stages(1)
        self.assert_problems(
            [(STAGE_NAMES[stage], 0, "file is missing") for stage in (2, 3, 4)],
            "--stage", "4",
        )

    def test_gap_below_the_highest_file_is_reported(self) -> None:
        del self.files["4-structure.md"]
        status, data = self.check()
        self.assertEqual((status, data["stage"]), (1, 6))
        self.assertIn(("4-structure.md", 0), [(p["file"], p["line"]) for p in data["problems"]])

    def test_empty_folder_is_checked_at_stage_1(self) -> None:
        self.files, self.tokens = {}, None
        data = self.assert_problems([("1-frame.md", 0, "file is missing")])
        self.assertEqual((data["stage"], data["size"]), (1, None))

    def test_missing_size(self) -> None:
        self.edit("1-frame.md", "size: large\n", "owner: Dana\n")
        data = self.assert_problems([("1-frame.md", 0, "size")])
        self.assertIsNone(data["size"])

    def test_missing_front_matter(self) -> None:
        self.edit("1-frame.md", "---\nsize: large\nconfirmed: 2026-11-30\n---\n", "")
        self.assert_problems([("1-frame.md", 0, "size"), ("1-frame.md", 0, "the owner has not confirmed the frame")])

    def test_invalid_size(self) -> None:
        self.edit("1-frame.md", "size: large", "size: huge")
        data = self.assert_problems([("1-frame.md", 2, '"huge"')])
        self.assertIsNone(data["size"])

    def test_front_matter_that_is_never_closed(self) -> None:
        self.edit("1-frame.md", "confirmed: 2026-11-30\n---\n", "confirmed: 2026-11-30\n")
        data = self.assert_problems(
            [("1-frame.md", 0, "closed by a --- line"), ("1-frame.md", 0, "the owner has not confirmed the frame")]
        )
        self.assertEqual(data["summary"]["items"]["BRIEF"], 4)

    def test_front_matter_never_hides_a_table(self) -> None:
        self.edit("1-frame.md", "confirmed: 2026-11-30\n---\n", "confirmed: 2026-11-30\n")
        self.files["1-frame.md"] += "\n---\n\nNotes follow the rule above.\n"
        data = self.assert_passes()
        self.assertEqual((data["size"], data["summary"]["items"]["BRIEF"]), ("large", 4))

    def test_byte_order_mark_and_windows_line_ends(self) -> None:
        self.files = {name: "\ufeff" + text.replace("\n", "\r\n") for name, text in self.files.items()}
        self.assert_passes()
        self.files["1-frame.md"] = self.files["1-frame.md"].replace("size: large", "size: huge")
        self.files["3-define.md"] = self.files["3-define.md"].replace("ASSUME-1, FACT-3", "")
        self.assert_problems(
            [("1-frame.md", 2, '"huge"'), ("3-define.md", self.line("3-define.md", "| REQ-3 |"), "REQ-3 cites nothing")]
        )

    def test_bytes_that_are_not_utf8_do_not_stop_the_check(self) -> None:
        self.build()
        with (self.record / "3-define.md").open("ab") as handle:
            handle.write(b"\nA note with a stray byte \xff\xfe.\n")
        status, output = run_main("--dir", str(self.record), "--repo", str(self.repo), "--json")
        self.assertEqual((status, json.loads(output)["problems"]), (0, []))

    def test_each_size_is_accepted(self) -> None:
        for size in ("medium", "large", "xlarge"):
            with self.subTest(size=size):
                self.reset()
                self.edit("1-frame.md", "size: large", "size: %s" % size)
                self.assertEqual(self.assert_passes()["size"], size)


class ItemTableTest(RecordTestCase):
    def test_unknown_prefix_in_a_table_with_cites(self) -> None:
        self.add_row("3-define.md", REQ_3, "| GOAL-1 | Sell more | must | BRIEF-1 |")
        self.assert_problems([("3-define.md", self.line("3-define.md", "GOAL-1"), "unknown prefix")])

    def test_lower_case_prefix_is_unknown(self) -> None:
        self.add_row("3-define.md", REQ_3, "| req-4 | Pay by wallet | could | BRIEF-1 |")
        self.assert_problems([("3-define.md", self.line("3-define.md", "req-4"), "unknown prefix")])

    def test_unknown_prefix_without_a_cites_column_is_not_an_item(self) -> None:
        self.files["2-evidence.md"] += table("| Ticket | Note |", "| SHOP-812 | Tracks the form rewrite |")
        self.assert_passes()

    def test_malformed_id_in_a_table_with_cites(self) -> None:
        self.add_row("3-define.md", REQ_3, "| REQ-4a | Pay by wallet | could | BRIEF-1 |")
        self.assert_problems([("3-define.md", self.line("3-define.md", "REQ-4a"), "is not an id")])

    def test_item_in_a_file_that_does_not_allow_its_prefix(self) -> None:
        self.files["2-evidence.md"] += table("| Id | Statement | Kind |", "| BRIEF-9 | A late goal | problem |")
        self.assert_problems(
            [("2-evidence.md", self.line("2-evidence.md", "BRIEF-9"), "a BRIEF belongs in 1-frame.md")]
        )

    def test_each_prefix_is_allowed_only_in_its_files(self) -> None:
        for prefix, allowed in ALLOWED_STAGES.items():
            for stage, name in STAGE_NAMES.items():
                with self.subTest(prefix=prefix, file=name):
                    self.reset()
                    self.files["8-qa.md"] = QA
                    self.files["7-handoff.md"] = HANDOFF
                    self.files[name] += table("| Id | Note |", "| %s-90 | Probe |" % prefix)
                    _, data = self.check()
                    misplaced = [
                        (problem["file"], problem["line"])
                        for problem in data["problems"]
                        if "belongs in" in problem["message"]
                    ]
                    expected = [] if stage in allowed else [(name, self.line(name, "%s-90" % prefix))]
                    self.assertEqual(misplaced, expected, data["problems"])

    def test_id_defined_twice_in_one_file(self) -> None:
        self.add_row("1-frame.md", BRIEF_1, "| BRIEF-1 | Again | outcome |")
        first = self.line("1-frame.md", "| BRIEF-1 |")
        data = self.assert_problems([("1-frame.md", first + 1, "already defined at 1-frame.md:%d" % first)])
        self.assertEqual(data["summary"]["items"]["BRIEF"], 4)

    def test_id_defined_twice_across_files(self) -> None:
        self.files["4-structure.md"] += table(
            DECISION_HEADER, "| DECISION-1 | Steps in one page | constraint | agent | STEP-1, BRIEF-2 | Two pages |"
        )
        self.assert_problems(
            [(
                "4-structure.md",
                self.line("4-structure.md", "DECISION-1"),
                "already defined at 3-define.md:%d" % self.line("3-define.md", "| DECISION-1 |"),
            )]
        )

    def test_rows_inside_fenced_code_are_ignored(self) -> None:
        example = "| Id | Requirement | Priority | Cites |\n|---|---|---|---|\n| REQ-9 | An example row | must | |\n"
        blocks = {
            "backticks": "\n```markdown\n%s```\n" % example,
            "tildes": "\n~~~\n%s~~~\n" % example,
            "indented": "\n1. Example:\n\n   ```\n%s   ```\n" % example,
            "longer fence": "\n````markdown\n```\n%s````\n" % example,
        }
        for label, block in blocks.items():
            with self.subTest(fence=label):
                self.reset()
                self.files["3-define.md"] += block
                self.assertEqual(self.assert_passes()["summary"]["items"]["REQ"], 3)

    def test_rows_after_a_closed_fence_are_checked(self) -> None:
        self.files["3-define.md"] += "\n```\nexample\n```\n" + table(
            "| Id | Requirement | Priority | Cites |", "| REQ-9 | A late requirement | could | |"
        )
        self.assert_problems([("3-define.md", self.line("3-define.md", "REQ-9"), "REQ-9 cites nothing")])

    def test_unclosed_fence_is_a_problem(self) -> None:
        self.files["3-define.md"] += "\n```\nexample\n"
        opened = len(self.files["3-define.md"].splitlines()) - 1
        self.assert_problems([("3-define.md", opened, "never closed")])

    def test_rows_inside_a_comment_block_are_ignored(self) -> None:
        self.files["3-define.md"] += (
            "\n<!--\n| Id | Requirement | Priority | Cites |\n|---|---|---|---|\n"
            "| REQ-9 | An example row | must | |\n-->\n"
        )
        self.assertEqual(self.assert_passes()["summary"]["items"]["REQ"], 3)

    def test_unclosed_comment_block_is_a_problem(self) -> None:
        self.files["3-define.md"] += "\n<!-- example\n| REQ-9 | An example row | must | |\n"
        self.assert_problems([("3-define.md", self.line("3-define.md", "<!--"), "never closed")])

    def test_rows_inside_a_block_quote_are_ignored(self) -> None:
        self.files["3-define.md"] += (
            "\n> | Id | Requirement | Priority | Cites |\n> |---|---|---|---|\n"
            "> | REQ-1 | A quoted row | must | |\n"
        )
        self.assertEqual(self.assert_passes()["summary"]["items"]["REQ"], 3)

    def test_unescaped_pipe_in_a_cell_is_reported(self) -> None:
        self.edit("3-define.md", DECISION_1, DECISION_1.replace("\\|", "|"))
        _, data = self.check()
        line = self.line("3-define.md", "| DECISION-1 |")
        self.assertEqual({(problem["file"], problem["line"]) for problem in data["problems"]}, {("3-define.md", line)})
        first = data["problems"][0]["message"]
        self.assertIn("DECISION-1 has 7 cells but its table has 6 columns", first)
        self.assertIn("\\|", first)

    def test_row_with_fewer_cells_than_columns(self) -> None:
        self.add_row("3-define.md", REQ_3, "| REQ-4 | Pay by wallet | could |")
        self.assert_problems([("3-define.md", self.line("3-define.md", "| REQ-4 |"), "REQ-4 cites nothing")])

    def test_empty_cell_after_the_last_column_is_ignored(self) -> None:
        self.edit("3-define.md", REQ_3, REQ_3 + " |")
        self.assert_passes()

    def test_escaped_pipe_does_not_split_a_cell(self) -> None:
        self.add_row("3-define.md", REQ_3, "| REQ-4 | Pay by card \\| wallet | could | BRIEF-2 |")
        self.assertEqual(self.assert_passes()["summary"]["items"]["REQ"], 4)

    def test_columns_that_another_kind_uses_are_free_text(self) -> None:
        self.files["8-qa.md"] = QA + table(
            "| Id | Issue | Severity | Status | Type | By | Screen | Kind | Result | Evidence | Cites |",
            "| ISSUE-3 | Label is cut | 1 | fixed | direction | agent | Basket | visual | fail | shots/cut.png | SPEC-2 |",
        )
        data = self.assert_passes()
        self.assertEqual(data["summary"]["decisions"]["direction"], 0)

    def test_column_names_ignore_case(self) -> None:
        self.edit("3-define.md", "| Id | Requirement | Priority | Cites |", "| ID | Requirement | PRIORITY | cites |")
        self.edit("2-evidence.md", "| Id | Fact | Class | Source |", "| Id | Fact | CLASS | source |")
        self.assert_passes()

    def test_emphasis_and_code_marks_around_ids_and_values_are_ignored(self) -> None:
        self.edit("3-define.md", REQ_1, "| **REQ-1** | A person can pay without an account | `Must` | `BRIEF-1`, **FACT-1** |")
        self.edit("2-evidence.md", "| desk |", "| Desk |")
        self.assertEqual(self.assert_passes()["summary"]["items"]["REQ"], 3)

    def test_table_without_outer_pipes(self) -> None:
        self.files["4-structure.md"] = (
            "# Structure\n\nId | Step | Screen | Cites\n---|---|---|---\n"
            "STEP-1 | Enter the delivery address | Address form | REQ-1\n"
            "STEP-2 | Review the order and its total | Review | REQ-2, REQ-1\n"
            "\nId | Decision | Type | By | Cites | Rejected\n---|---|---|---|---|---\n"
            "DECISION-9 | Review gets its own screen | evidence | agent | FACT-3, STEP-2 | One long page with the form\n"
        ) + sections(4)
        self.assertEqual(self.assert_passes()["summary"]["items"]["STEP"], 2)

    def test_two_tables_without_a_blank_line_between_them(self) -> None:
        self.edit("5-skeleton.md", STATE_3 + "\n\n", STATE_3 + "\n")
        data = self.assert_problems([("5-skeleton.md", self.line("5-skeleton.md", "| Id | Issue |"), "no table reads it")])
        self.assertEqual(data["summary"]["items"]["ISSUE"], 1)


class RequiredCellTest(RecordTestCase):
    def assert_cell_defect(self, name: str, row: str, old: str, new: str, fragment: str) -> None:
        self.reset()
        self.assertIn(old, row)
        self.edit(name, row, row.replace(old, new))
        self.assert_problems([(name, self.line(name, row.split("|")[1].strip() + " |"), fragment)])

    def test_fact_cells(self) -> None:
        cases = [
            (FACT_1, "| data |", "| |", "FACT-1 has no Class"),
            (FACT_1, "| data |", "| web |", 'FACT-1 has Class "web"'),
            (FACT_1, "| analytics export, November 2026 |", "| |", "FACT-1 has no Source"),
            (FACT_1, "| analytics export, November 2026 |", "| \u2014 |", "FACT-1 has no Source"),
        ]
        for row, old, new, fragment in cases:
            with self.subTest(new=new, fragment=fragment):
                self.assert_cell_defect("2-evidence.md", row, old, new, fragment)

    def test_fact_table_without_a_source_column(self) -> None:
        self.files["2-evidence.md"] += table("| Id | Fact | Class |", "| FACT-5 | Support hears this weekly | owner |")
        self.assert_problems([("2-evidence.md", self.line("2-evidence.md", "FACT-5"), "no Source column")])

    def test_each_fact_class_is_accepted(self) -> None:
        for fact_class in ("users", "data", "owner", "synthetic"):
            with self.subTest(fact_class=fact_class):
                self.reset()
                self.edit("2-evidence.md", "| data |", "| %s |" % fact_class)
                if fact_class == "synthetic":
                    self.edit("2-evidence.md", "| analytics export, November 2026 |", "| model |")
                self.edit("3-define.md", DECISION_1, DECISION_1.replace("FACT-1 |", "FACT-1, FACT-2 |"))
                self.assert_passes()

    def test_assumption_cells(self) -> None:
        cases = [
            ("| compare completion in a two-week trial |", "| |", "ASSUME-1 has no Test"),
            ("| open |", "| maybe |", 'ASSUME-1 has Status "maybe"'),
            ("| open |", "| |", "ASSUME-1 has nothing under Status"),
        ]
        for old, new, fragment in cases:
            with self.subTest(new=new):
                self.assert_cell_defect("2-evidence.md", ASSUME_1, old, new, fragment)

    def test_assumption_status_is_optional(self) -> None:
        cases = {"| open |": ["ASSUME-1"], "| confirmed |": [], "| refuted |": [], "| Confirmed |": []}
        for cell, still_open in cases.items():
            with self.subTest(cell=cell):
                self.reset()
                self.edit("2-evidence.md", ASSUME_1, ASSUME_1.replace("| open |", cell))
                self.assertEqual(self.assert_passes()["summary"]["open_assumptions"], still_open)

    def test_assumption_table_without_a_status_column(self) -> None:
        self.edit(
            "2-evidence.md",
            "| Id | Assumption | Test | Status |\n|---|---|---|---|",
            "| Id | Assumption | Test |\n|---|---|---|",
        )
        self.edit("2-evidence.md", ASSUME_1, ASSUME_1.replace(" open |", ""))
        self.assertEqual(self.assert_passes()["summary"]["open_assumptions"], ["ASSUME-1"])

    def test_requirement_cells(self) -> None:
        cases = [
            ("| could |", "| |", "REQ-3 has no Priority"),
            ("| could |", "| high |", 'REQ-3 has Priority "high"'),
        ]
        for old, new, fragment in cases:
            with self.subTest(new=new):
                self.assert_cell_defect("3-define.md", REQ_3, old, new, fragment)

    def test_issue_cells(self) -> None:
        cases = [
            ("| 2 | open |", "| | open |", "ISSUE-1 has no Severity"),
            ("| 2 | open |", "| 5 | open |", 'ISSUE-1 has Severity "5"'),
            ("| 2 | open |", "| high | open |", 'ISSUE-1 has Severity "high"'),
            ("| 2 | open |", "| 2 | |", "ISSUE-1 has no Status"),
            ("| 2 | open |", "| 2 | closed |", 'ISSUE-1 has Status "closed"'),
        ]
        for old, new, fragment in cases:
            with self.subTest(new=new):
                self.assert_cell_defect("5-skeleton.md", ISSUE_1, old, new, fragment)

    def test_issue_without_a_status_is_not_listed_as_open(self) -> None:
        self.edit("5-skeleton.md", ISSUE_1, ISSUE_1.replace("| 2 | open |", "| 2 | |"))
        _, data = self.check()
        self.assertEqual(data["summary"]["open_issues"], [])


class SectionTest(RecordTestCase):
    MIND_MAP = section("Mind map", True, "BRIEF-3")
    PERSONAS = section("Personas", False, "FACT-1")

    def test_every_stage_but_the_last_has_sections(self) -> None:
        self.assertEqual({entry.stage for entry in design_check.ARTIFACTS}, set(range(1, 8)))

    def test_missing_section(self) -> None:
        self.edit("1-frame.md", self.MIND_MAP, "")
        self.assert_problems([("1-frame.md", 0, 'no section "## Mind map"')])

    def test_section_of_a_later_stage_is_not_asked_for_yet(self) -> None:
        self.edit("2-evidence.md", self.PERSONAS, "")
        self.assert_passes("--stage", "1")
        self.assert_problems([("2-evidence.md", 0, 'no section "## Personas"')], "--stage", "2")

    def test_heading_is_compared_without_case(self) -> None:
        self.edit("1-frame.md", "## Mind map", "## MIND  MAP ##")
        self.assert_passes()

    def test_section_out_of_order(self) -> None:
        self.edit("1-frame.md", self.MIND_MAP, "")
        self.files["1-frame.md"] += self.MIND_MAP
        line = self.line("1-frame.md", "## System context")
        self.assert_problems([("1-frame.md", line, '"System context" stands before a section it builds on')])

    def test_section_that_rests_on_nothing(self) -> None:
        cases = {
            "": "rests on nothing",
            "Rests on:": "names no id",
            "Rests on: the interview": "names no id",
            "Rests on: BRIEF-77": "rests on BRIEF-77, which is not defined",
            "Rests on: FACT-1": "rests on FACT-1, which is defined in a later stage file (2-evidence.md)",
        }
        for line, fragment in cases.items():
            with self.subTest(line=line):
                self.reset()
                self.edit("1-frame.md", self.MIND_MAP, self.MIND_MAP.replace("Rests on: BRIEF-3", line))
                data = self.assert_problems([("1-frame.md", self.line("1-frame.md", line or "## Mind map"), fragment)])
                self.assertIn('"Mind map"', data["problems"][0]["message"])

    def test_diagram_section_needs_a_mermaid_block(self) -> None:
        bodies = ("", "A sentence about the map.", "```text\nroot\n```", "```mermaid\n```", "<!--\n```mermaid\nmindmap\n```\n-->")
        for body in bodies:
            with self.subTest(body=body):
                self.reset()
                self.edit("1-frame.md", self.MIND_MAP, "\n## Mind map\n\nRests on: BRIEF-3\n\n%s\n" % body)
                self.assert_problems([("1-frame.md", self.line("1-frame.md", "## Mind map"), '"Mind map" holds no diagram')])

    def test_document_section_needs_some_content(self) -> None:
        for body, passes in (("", False), ("<!-- a hint -->", False), ("| A | B |\n|---|---|\n| 1 | 2 |", True), ("```text\nbox\n```", True)):
            with self.subTest(body=body):
                self.reset()
                self.edit("2-evidence.md", self.PERSONAS, "\n## Personas\n\nRests on: FACT-1\n\n%s\n" % body)
                if passes:
                    self.assert_passes()
                else:
                    self.assert_problems([("2-evidence.md", self.line("2-evidence.md", "## Personas"), '"Personas" is empty')])

    def test_section_not_needed_gives_a_reason_and_is_listed(self) -> None:
        self.edit("1-frame.md", self.MIND_MAP, "\n## Mind map\n\nNot needed: one sentence holds the whole problem.\n")
        data = self.assert_passes()
        self.assertEqual(data["summary"]["sections_not_written"], ["1-frame.md: Mind map (not needed)"])
        self.edit("1-frame.md", "Not needed: one sentence holds the whole problem.", "Not needed:")
        self.assert_problems([("1-frame.md", self.line("1-frame.md", "Not needed:"), "gives no reason")])

    def test_section_taken_from_an_earlier_record(self) -> None:
        write(self.repo / "docs" / "design" / "earlier" / "2-evidence.md", "# Evidence\n")
        self.edit("2-evidence.md", self.PERSONAS, "\n## Personas\n\nSame as: docs/design/earlier/2-evidence.md\n")
        data = self.assert_passes()
        self.assertEqual(data["summary"]["sections_not_written"], ["2-evidence.md: Personas (same as)"])
        self.edit("2-evidence.md", "earlier/2-evidence.md", "absent/2-evidence.md")
        self.assert_problems([("2-evidence.md", self.line("2-evidence.md", "Same as:"), "does not exist")])
        self.edit("2-evidence.md", "docs/design/absent/2-evidence.md", "../../../../outside.md")
        self.assert_problems([("2-evidence.md", self.line("2-evidence.md", "Same as:"), "outside the repository root")])

    def test_template_stub_is_not_a_written_section(self) -> None:
        self.edit("1-frame.md", self.MIND_MAP, "\n## Mind map\n\nRests on: BRIEF-3\n\n```mermaid\nmindmap\n```\n")
        self.assert_problems([("1-frame.md", self.line("1-frame.md", "## Mind map"), '"Mind map" holds no diagram')])
        stub = "\n## Personas\n\nRests on: FACT-1\n\n| Persona | Attribute |\n|---|---|\n| | |\n"
        self.edit("2-evidence.md", self.PERSONAS, stub)
        self.files["1-frame.md"] = RECORD["1-frame.md"]
        self.assert_problems([("2-evidence.md", self.line("2-evidence.md", "## Personas"), '"Personas" is empty')])

    def test_diagram_block_inside_a_longer_fence_does_not_count(self) -> None:
        body = "````text\n```mermaid\nmindmap\n  root\n```\n````"
        self.edit("1-frame.md", self.MIND_MAP, "\n## Mind map\n\nRests on: BRIEF-3\n\n%s\n" % body)
        self.assert_problems([("1-frame.md", self.line("1-frame.md", "## Mind map"), '"Mind map" holds no diagram')])

    def test_same_as_names_another_page(self) -> None:
        for target, fragment in (("", "it names no page"), ("2-evidence.md", "it names this page")):
            with self.subTest(target=target):
                self.reset()
                self.edit("2-evidence.md", self.PERSONAS, "\n## Personas\n\nSame as: %s\n" % target)
                self.assert_problems([("2-evidence.md", self.line("2-evidence.md", "Same as:"), fragment)])

    def test_section_is_written_or_left_out_but_not_both(self) -> None:
        both = self.MIND_MAP.replace("Rests on: BRIEF-3\n", "Rests on: BRIEF-3\n\nNot needed: for the second release.\n")
        self.edit("1-frame.md", self.MIND_MAP, both)
        self.assert_problems([("1-frame.md", self.line("1-frame.md", "Not needed: for"), "is written out as well")])

    def test_rests_on_reports_an_id_it_does_not_know(self) -> None:
        self.edit("1-frame.md", self.MIND_MAP, self.MIND_MAP.replace("Rests on: BRIEF-3", "Rests on: BRIEF-3, BREIF-9"))
        self.assert_problems([("1-frame.md", self.line("1-frame.md", "BREIF-9"), "rests on BREIF-9, which is not defined")])

    def test_heading_that_stands_twice(self) -> None:
        self.files["1-frame.md"] += "\n## Mind map\n\nA second one.\n"
        line = len(self.files["1-frame.md"].splitlines()) - 2
        self.assert_problems([("1-frame.md", line, "stands twice")])

    def test_stage_3_needs_a_use_case_that_cites_a_requirement(self) -> None:
        self.edit("3-define.md", UC_1, UC_1.replace("REQ-1, REQ-2", "FACT-1"))
        self.assert_problems([
            ("3-define.md", self.line("3-define.md", "| UC-1 |"), "a UC must cite at least one REQ"),
            ("3-define.md", self.line("3-define.md", "| REQ-1 |"), "REQ-1 (must) is not cited by any UC"),
            ("3-define.md", self.line("3-define.md", "| REQ-2 |"), "REQ-2 (should) is not cited by any UC"),
        ])
        self.reset()
        self.edit("3-define.md", UC_1 + "\n", "")
        self.assert_problems([("3-define.md", 0, "the file holds no UC")], "--stage", "3")


class CitationTest(RecordTestCase):
    def test_cited_id_that_is_not_defined(self) -> None:
        self.edit("3-define.md", REQ_1, REQ_1.replace("BRIEF-1, FACT-1", "BRIEF-1, FACT-9"))
        self.assert_problems([("3-define.md", self.line("3-define.md", "| REQ-1 |"), "REQ-1 cites FACT-9, which is not defined")])

    def test_orphan_requirement(self) -> None:
        self.edit("3-define.md", REQ_3, REQ_3.replace("ASSUME-1, FACT-3", ""))
        self.assert_problems([("3-define.md", self.line("3-define.md", "| REQ-3 |"), "REQ-3 cites nothing")])

    def test_requirement_table_without_a_cites_column(self) -> None:
        self.files["3-define.md"] += table("| Id | Requirement | Priority |", "| REQ-4 | Pay by wallet | could |")
        self.assert_problems([("3-define.md", self.line("3-define.md", "REQ-4"), "no Cites column")])

    def test_item_that_cites_none_of_the_kinds_it_must_cite(self) -> None:
        cases = [
            ("4-structure.md", STEP_1, "| REQ-1 |", "| FACT-1 |", "a STEP must cite at least one REQ"),
            ("5-skeleton.md", STATE_2, "| STEP-1 |", "| REQ-1 |", "a STATE must cite at least one STEP"),
            ("5-skeleton.md", ISSUE_1, "| STATE-2 |", "| REQ-1 |", "an ISSUE must cite at least one STATE, STEP or SPEC"),
        ]
        for name, row, old, new, fragment in cases:
            with self.subTest(row=row):
                self.reset()
                self.edit(name, row, row.replace(old, new))
                self.assert_problems([(name, self.line(name, row.split("|")[1].strip() + " |"), fragment)])

    def test_item_that_cites_nothing(self) -> None:
        cases = [
            ("4-structure.md", "| STEP-3 | Pay | Review | |", STEP_2, "STEP-3 cites nothing", "4"),
            ("5-skeleton.md", "| STATE-4 | Review, empty basket | Review | empty | | mockups/review.html |", STATE_3, "STATE-4 cites nothing", "5"),
            ("6-surface.md", "| SPEC-3 | Footer | |", SPEC_2, "SPEC-3 cites nothing", "6"),
            ("5-skeleton.md", "| ISSUE-2 | Low hit area | 1 | open | |", ISSUE_1, "ISSUE-2 cites nothing", "6"),
            (
                "3-define.md",
                "| DECISION-2 | One page | one \\| many | evidence | agent | |",
                DECISION_1,
                "DECISION-2 cites nothing",
                "6",
            ),
        ]
        for name, row, after, fragment, stage in cases:
            with self.subTest(row=row):
                self.reset()
                self.add_row(name, after, row)
                self.assert_problems([(name, self.line(name, row), fragment)], "--stage", stage)

    def test_decision_that_cites_only_itself(self) -> None:
        self.edit("3-define.md", DECISION_1, DECISION_1.replace("REQ-1, FACT-1", "DECISION-1"))
        self.assert_problems(
            [("3-define.md", self.line("3-define.md", "| DECISION-1 |"), "a DECISION must cite at least one other item")]
        )

    def test_forward_citation(self) -> None:
        self.edit("4-structure.md", STEP_1, STEP_1.replace("| REQ-1 |", "| REQ-1, STATE-1 |"))
        message = "STATE-1, which is defined in a later stage file (5-skeleton.md)"
        self.assert_problems([("4-structure.md", self.line("4-structure.md", "| STEP-1 |"), message)])

    def test_decision_may_not_cite_a_later_file(self) -> None:
        self.edit("3-define.md", DECISION_1, DECISION_1.replace("REQ-1, FACT-1", "REQ-1, FACT-1, STEP-1"))
        message = "STEP-1, which is defined in a later stage file (4-structure.md)"
        self.assert_problems([("3-define.md", self.line("3-define.md", "| DECISION-1 |"), message)])

    def test_decision_may_cite_an_issue_of_a_later_file(self) -> None:
        self.files["8-qa.md"] = QA
        self.edit("3-define.md", DECISION_1, DECISION_1.replace("REQ-1, FACT-1", "REQ-1, FACT-1, ISSUE-1"))
        self.files["6-surface.md"] += table(
            DECISION_HEADER, "| DECISION-2 | Total on its own line | evidence | agent | ISSUE-2, SPEC-2 | A clipped total |"
        )
        self.assert_passes()

    def test_citation_cycle_through_a_later_issue_ends(self) -> None:
        self.edit("3-define.md", DECISION_1, DECISION_1.replace("REQ-1, FACT-1", "REQ-1, FACT-1, ISSUE-1"))
        self.edit("4-structure.md", STEP_1, STEP_1.replace("| REQ-1 |", "| REQ-1, DECISION-1 |"))
        self.assert_passes()

    def test_only_a_decision_may_cite_a_later_issue(self) -> None:
        self.files["8-qa.md"] = QA
        self.edit("5-skeleton.md", ISSUE_1, ISSUE_1.replace("| STATE-2 |", "| STATE-2, ISSUE-2 |"))
        self.edit("4-structure.md", STEP_1, STEP_1.replace("| REQ-1 |", "| REQ-1, ISSUE-1 |"))
        self.assert_problems([
            ("4-structure.md", self.line("4-structure.md", "| STEP-1 |"), "ISSUE-1, which is defined in a later stage file"),
            ("5-skeleton.md", self.line("5-skeleton.md", "| ISSUE-1 |"), "ISSUE-2, which is defined in a later stage file"),
        ])

    def test_only_decisions_and_issues_cite_their_own_file(self) -> None:
        self.edit("4-structure.md", STEP_2, STEP_2.replace("REQ-2, REQ-1", "REQ-2, REQ-1, STEP-1"))
        self.assert_problems([("4-structure.md", self.line("4-structure.md", "| STEP-2 |"), "STEP-1 from its own file")])

    def test_assumption_may_not_cite_a_fact_in_its_own_file(self) -> None:
        self.edit(
            "2-evidence.md",
            "| Id | Assumption | Test | Status |\n|---|---|---|---|",
            "| Id | Assumption | Test | Status | Cites |\n|---|---|---|---|---|",
        )
        self.edit("2-evidence.md", ASSUME_1, ASSUME_1 + " FACT-1 |")
        self.assert_problems([("2-evidence.md", self.line("2-evidence.md", "| ASSUME-1 |"), "FACT-1 from its own file")])

    def test_decision_and_issue_may_cite_their_own_file(self) -> None:
        self.files["4-structure.md"] += table(
            DECISION_HEADER,
            "| DECISION-2 | Steps on one page | constraint | agent | STEP-1, DECISION-1, BRIEF-2 | Two pages |",
        )
        self.files["6-surface.md"] += table(
            "| Id | Issue | Severity | Status | Cites |", "| ISSUE-2 | Thin focus ring | 1 | open | SPEC-1 |"
        )
        data = self.assert_passes()
        self.assertEqual((data["summary"]["items"]["DECISION"], data["summary"]["items"]["ISSUE"]), (3, 2))

    def test_item_may_cite_an_earlier_file_it_need_not_cite(self) -> None:
        self.edit(
            "2-evidence.md",
            "| Id | Fact | Class | Source |\n|---|---|---|---|",
            "| Id | Fact | Class | Source | Cites |\n|---|---|---|---|---|",
        )
        self.edit("2-evidence.md", FACT_1, FACT_1 + " BRIEF-1 |")
        self.assert_passes()

    def test_cites_cell_that_holds_something_other_than_ids(self) -> None:
        self.edit("3-define.md", REQ_1, REQ_1.replace("BRIEF-1, FACT-1", "BRIEF-1, see FACT-1"))
        self.assert_problems([("3-define.md", self.line("3-define.md", "| REQ-1 |"), '"see" in Cites, which is not an id')])

    def test_cites_cell_separators_and_placeholders(self) -> None:
        self.edit("1-frame.md", "| Id | Statement | Kind |\n|---|---|---|", "| Id | Statement | Kind | Cites |\n|---|---|---|---|")
        self.edit("1-frame.md", "| outcome |", "| outcome | \u2014 |")
        self.edit("1-frame.md", "| limit |", "| limit | - |")
        self.edit("3-define.md", REQ_1, REQ_1.replace("BRIEF-1, FACT-1", "BRIEF-1<br>FACT-1,BRIEF-2"))
        self.assert_passes()


class FactSourceTest(RecordTestCase):
    def source(self, row: str, value: str) -> None:
        cells = row.split("|")
        cells[4] = " %s " % value
        self.edit("2-evidence.md", row, "|".join(cells))

    def test_desk_fact_needs_a_url(self) -> None:
        self.source(FACT_2, "Form study, example.com")
        self.assert_problems([("2-evidence.md", self.line("2-evidence.md", "| FACT-2 |"), "http:// or https:// URL")])

    def test_desk_fact_with_a_url(self) -> None:
        for value in ("http://example.com/a", "[study](https://example.com/a)", "<https://example.com>"):
            with self.subTest(value=value):
                self.reset()
                self.source(FACT_2, value)
                self.assert_passes()

    def test_repo_fact_whose_path_exists(self) -> None:
        values = [
            "src/checkout/form.py",
            "`src/checkout/form.py`",
            "src/checkout/form.py:12",
            "`src/checkout/form.py`:12",
            "`src/checkout/form.py:12` builds the request",
            "` src/checkout/form.py `",
            "src/checkout/form.py:3-9",
            "./src/checkout/form.py",
            "src/checkout",
        ]
        for value in values:
            with self.subTest(value=value):
                self.reset()
                self.source(FACT_3, value)
                self.assert_passes()

    def test_repo_fact_whose_path_does_not_exist(self) -> None:
        self.source(FACT_3, "`src/checkout/missing.py:4` builds the request")
        data = self.assert_problems(
            [("2-evidence.md", self.line("2-evidence.md", "| FACT-3 |"), '"src/checkout/missing.py" does not exist')]
        )
        self.assertNotIn(":4", data["problems"][0]["message"])

    def test_repo_fact_whose_path_leaves_the_repository(self) -> None:
        write(self.base / "outside.txt", "x\n")
        for value in ("../outside.txt", str(self.base / "outside.txt")):
            with self.subTest(value=value):
                self.reset()
                self.source(FACT_3, value)
                data = self.assert_problems([("2-evidence.md", self.line("2-evidence.md", "| FACT-3 |"), "FACT-3 has class repo")])
                self.assertNotIn(str(self.base), data["problems"][0]["message"])

    def test_default_repo_is_the_nearest_parent_with_git(self) -> None:
        for kind in ("folder", "file"):
            with self.subTest(git=kind):
                marker = self.repo / ".git"
                if marker.is_dir():
                    marker.rmdir()
                if kind == "folder":
                    marker.mkdir()
                else:
                    marker.write_text("gitdir: elsewhere\n", encoding="utf-8")
                self.build()
                status, output, _ = run_script("--dir", str(self.record), "--json", cwd=self.base)
                self.assertEqual(json.loads(output)["problems"], [])
                self.assertEqual(status, 0)

    def test_outer_git_folder_is_used_when_it_is_the_nearest(self) -> None:
        (self.base / ".git").mkdir()
        self.build()
        status, output, _ = run_script("--dir", str(self.record), "--json", cwd=self.repo)
        problems = json.loads(output)["problems"]
        self.assertEqual(
            [(p["file"], p["line"]) for p in problems],
            [("2-evidence.md", self.line("2-evidence.md", "| FACT-3 |")), ("6-surface.md", 0), ("6-surface.md", 2)],
        )
        self.assertEqual(status, 1)

    def test_default_repo_falls_back_to_the_current_directory(self) -> None:
        if has_git_parent(self.record):
            self.skipTest("the temporary folder is inside a git repository")
        self.build()
        status, output, _ = run_script("--dir", str(self.record), "--json", cwd=self.repo)
        self.assertEqual((status, json.loads(output)["problems"]), (0, []))
        status, output, _ = run_script("--dir", str(self.record), "--json", cwd=self.record)
        problems = json.loads(output)["problems"]
        self.assertEqual(
            [(p["file"], p["line"]) for p in problems],
            [("2-evidence.md", self.line("2-evidence.md", "| FACT-3 |")), ("6-surface.md", 0), ("6-surface.md", 2)],
        )
        self.assertEqual(status, 1)

    def test_relative_dir_argument(self) -> None:
        (self.repo / ".git").mkdir()
        self.build()
        status, output, _ = run_script("--dir", "docs/design/checkout", "--json", cwd=self.repo)
        self.assertEqual((status, json.loads(output)["problems"]), (0, []))


class SyntheticEvidenceTest(RecordTestCase):
    def test_requirement_resting_only_on_synthetic_facts(self) -> None:
        self.edit("3-define.md", REQ_2, REQ_2.replace("FACT-2 FACT-4", "FACT-4"))
        self.assert_problems([("3-define.md", self.line("3-define.md", "| REQ-2 |"), "REQ-2 rests only on synthetic facts")])

    def test_two_synthetic_facts_are_still_only_synthetic(self) -> None:
        self.edit("2-evidence.md", "| desk | Form study, https://example.com/research/forms |", "| synthetic | model |")
        self.assert_problems([("3-define.md", self.line("3-define.md", "| REQ-2 |"), "REQ-2 rests only on synthetic facts")])

    def test_synthetic_fact_beside_other_evidence_is_accepted(self) -> None:
        for other in ("BRIEF-1", "ASSUME-1", "FACT-1"):
            with self.subTest(other=other):
                self.reset()
                self.edit("3-define.md", REQ_2, REQ_2.replace("FACT-2 FACT-4", "FACT-4, %s" % other))
                self.assert_passes()


class CoverageTest(RecordTestCase):
    def test_requirement_without_a_step(self) -> None:
        self.edit("4-structure.md", STEP_2, STEP_2.replace("REQ-2, REQ-1", "REQ-1"))
        expected = [("3-define.md", self.line("3-define.md", "| REQ-2 |"), "REQ-2 (should) is not cited by any STEP")]
        self.assert_problems(expected)
        self.assert_problems(expected, "--stage", "4")
        self.assert_passes("--stage", "3")

    def test_must_requirement_without_a_step(self) -> None:
        self.add_row("3-define.md", REQ_3, "| REQ-4 | Pay by wallet | must | BRIEF-2 |")
        self.add_row("3-define.md", UC_1, "| UC-2 | Pay by wallet | REQ-1, REQ-4 |")
        self.assert_problems(
            [("3-define.md", self.line("3-define.md", "| REQ-4 |"), "REQ-4 (must) is not cited by any STEP")],
            "--stage", "4",
        )

    def test_could_and_out_requirements_need_no_step(self) -> None:
        for priority in ("could", "out"):
            with self.subTest(priority=priority):
                self.reset()
                self.add_row("3-define.md", REQ_3, "| REQ-4 | Pay by wallet | %s | BRIEF-2 |" % priority)
                self.assert_passes()

    def test_step_without_a_state(self) -> None:
        self.add_row("4-structure.md", STEP_2, "| STEP-3 | Pay | Review | REQ-1 |")
        expected = [("4-structure.md", self.line("4-structure.md", "| STEP-3 |"), "STEP-3 is not cited by any STATE")]
        self.assert_problems(expected)
        self.assert_problems(expected, "--stage", "5")
        self.assert_passes("--stage", "4")

    def test_state_without_a_spec(self) -> None:
        self.add_row("5-skeleton.md", STATE_3, "| STATE-4 | Review, empty basket | Review | empty | STEP-2 | mockups/review.html |")
        expected = [("5-skeleton.md", self.line("5-skeleton.md", "| STATE-4 |"), "STATE-4 is not cited by any SPEC")]
        self.assert_problems(expected)
        self.assert_problems(expected, "--stage", "6")
        self.assert_passes("--stage", "5")


class DecisionTest(RecordTestCase):
    def drop_structure_decisions(self) -> None:
        self.files["4-structure.md"] = self.files["4-structure.md"].split("| Id | Decision |")[0]

    def test_large_record_needs_a_structure_decision_from_stage_4(self) -> None:
        for size in ("large", "xlarge"):
            with self.subTest(size=size):
                self.reset()
                self.edit("1-frame.md", "size: large", "size: %s" % size)
                self.drop_structure_decisions()
                expected = [("4-structure.md", 0, "a %s record compares two structures in stage 4" % size)]
                self.assert_problems(expected)
                self.assert_problems(expected, "--stage", "4")
                self.assert_passes("--stage", "3")

    def test_medium_record_needs_no_decision(self) -> None:
        self.edit("1-frame.md", "size: large", "size: medium")
        self.drop_structure_decisions()
        self.files["3-define.md"] = self.files["3-define.md"].split("| Id | Decision |")[0]
        self.assertEqual(self.assert_passes()["summary"]["items"]["DECISION"], 0)

    def test_decision_in_another_stage_file_does_not_count(self) -> None:
        self.drop_structure_decisions()
        self.files["5-skeleton.md"] += table(
            DECISION_HEADER, "| DECISION-2 | Errors sit by their field | evidence | agent | FACT-2, STATE-2 | A list on top |"
        )
        self.assert_problems([("4-structure.md", 0, "records the choice there")])


class DecisionTypeTest(RecordTestCase):
    def decide(self, decision_type: str, by: str, cites: str) -> None:
        cells = "| %s | %s | %s |" % (decision_type, by, cites)
        self.edit("3-define.md", DECISION_1, DECISION_1.replace("| evidence | agent | REQ-1, FACT-1 |", cells))

    def decision_line(self) -> int:
        return self.line("3-define.md", "| DECISION-1 |")

    def add_decision(self, name: str, cells: str) -> None:
        self.files[name] += table(DECISION_HEADER, "| DECISION-2 | A later choice | %s | A sooner one |" % cells)

    def test_type_and_by_cells(self) -> None:
        cases = [
            ("", "agent", "DECISION-1 has no Type; use one of evidence, direction, constraint, assumption"),
            ("taste", "agent", 'DECISION-1 has Type "taste"'),
            ("evidence", "", "DECISION-1 has no By; use one of owner, agent"),
            ("evidence", "designer", 'DECISION-1 has By "designer"'),
            ("direction", "", "DECISION-1 has no By"),
            ("direction", "designer", 'DECISION-1 has By "designer"'),
        ]
        for decision_type, by, fragment in cases:
            with self.subTest(type=decision_type, by=by):
                self.reset()
                self.decide(decision_type, by, "REQ-1, FACT-1")
                self.assert_problems([("3-define.md", self.decision_line(), fragment)])

    def test_decision_table_without_type_and_by_columns(self) -> None:
        self.files["4-structure.md"] += table("| Id | Decision | Cites |", "| DECISION-2 | Steps on one page | STEP-1 |")
        line = self.line("4-structure.md", "| DECISION-2 |")
        self.assert_problems(
            [("4-structure.md", line, "no Type column"), ("4-structure.md", line, "no By column"), ("4-structure.md", line, "no Rejected column")]
        )

    def test_each_type_with_the_citation_it_needs(self) -> None:
        cases = [
            ("evidence", "agent", "FACT-1"),
            ("evidence", "owner", "REQ-1, FACT-1"),
            ("assumption", "agent", "ASSUME-1"),
            ("assumption", "owner", "REQ-1, ASSUME-1"),
            ("direction", "owner", "REQ-1"),
            ("constraint", "agent", "BRIEF-2"),
            ("constraint", "owner", "REQ-1, FACT-3"),
            ("`Evidence`", "**Agent**", "FACT-1"),
        ]
        for decision_type, by, cites in cases:
            with self.subTest(type=decision_type, by=by, cites=cites):
                self.reset()
                self.decide(decision_type, by, cites)
                self.assert_passes()

    def test_type_without_the_citation_it_needs(self) -> None:
        cases = [
            (
                "evidence",
                "REQ-1",
                "DECISION-1 cites REQ-1, but a DECISION of type evidence must cite at least one FACT or ISSUE",
            ),
            ("evidence", "BRIEF-1, ASSUME-1", "a DECISION of type evidence must cite at least one FACT or ISSUE"),
            ("assumption", "REQ-1, FACT-1", "a DECISION of type assumption must cite at least one ASSUME"),
        ]
        for decision_type, cites, fragment in cases:
            with self.subTest(type=decision_type, cites=cites):
                self.reset()
                self.decide(decision_type, "owner", cites)
                self.assert_problems([("3-define.md", self.decision_line(), fragment)])

    def test_evidence_may_be_an_issue(self) -> None:
        for name in ("5-skeleton.md", "6-surface.md"):
            with self.subTest(file=name):
                self.reset()
                self.add_decision(name, "evidence | agent | ISSUE-1")
                self.assert_passes()

    def test_evidence_that_is_only_synthetic(self) -> None:
        for cites, named in (("FACT-4", "FACT-4"), ("FACT-4, FACT-5", "FACT-4, FACT-5"), ("REQ-1, FACT-4", "FACT-4")):
            with self.subTest(cites=cites):
                self.reset()
                self.add_row("2-evidence.md", FACT_1, "| FACT-5 | A second persona agreed | synthetic | model |")
                self.decide("evidence", "agent", cites)
                message = "DECISION-1 has only synthetic facts as evidence (%s)" % named
                self.assert_problems([("3-define.md", self.decision_line(), message)])

    def test_evidence_that_is_partly_synthetic_is_accepted(self) -> None:
        for cites in ("FACT-4, FACT-1", "FACT-4, ISSUE-1"):
            with self.subTest(cites=cites):
                self.reset()
                self.add_decision("6-surface.md", "evidence | agent | %s" % cites)
                self.assert_passes()

    def test_synthetic_facts_are_enough_for_the_other_types(self) -> None:
        for decision_type, cites in (("direction", "FACT-4"), ("assumption", "FACT-4, ASSUME-1")):
            with self.subTest(type=decision_type):
                self.reset()
                self.decide(decision_type, "owner", cites)
                self.assert_passes()

    def test_direction_decision_by_the_agent(self) -> None:
        self.decide("direction", "agent", "REQ-1, FACT-1")
        data = self.assert_problems([("3-define.md", self.decision_line(), "DECISION-1 is of type direction")])
        self.assertIn("its By must be owner", data["problems"][0]["message"])

    def test_citation_that_is_not_defined_is_reported_once(self) -> None:
        for cites in ("FACT-9", "FACT-4, FACT-9"):
            with self.subTest(cites=cites):
                self.reset()
                self.decide("evidence", "agent", cites)
                self.assert_problems([("3-define.md", self.decision_line(), "DECISION-1 cites FACT-9, which is not defined")])

    def test_types_are_checked_in_every_file_and_below_the_stage(self) -> None:
        for name in ("3-define.md", "4-structure.md", "5-skeleton.md", "6-surface.md"):
            with self.subTest(file=name):
                self.reset()
                self.add_decision(name, "evidence | agent | BRIEF-1")
                expected = [(name, self.line(name, "| DECISION-2 |"), "at least one FACT or ISSUE")]
                self.assert_problems(expected)
                self.assert_problems(expected, "--stage", "3")

    def test_summary_counts_decisions_by_type(self) -> None:
        rows = [
            "| DECISION-2 | A calm ledger look | direction | owner | BRIEF-1 | Something else |",
            "| DECISION-3 | Guests need no reminder | assumption | agent | ASSUME-1 | Something else |",
            "| DECISION-4 | Keep the provider | constraint | owner | BRIEF-2 | Something else |",
            "| DECISION-5 | One address form | Evidence | agent | FACT-2 | Something else |",
        ]
        self.files["4-structure.md"] += table(DECISION_HEADER, *rows)
        summary = self.assert_passes()["summary"]
        self.assertEqual(summary["decisions"], {"evidence": 3, "direction": 1, "constraint": 1, "assumption": 1})
        self.assertEqual(summary["items"]["DECISION"], 6)
        self.files["4-structure.md"] = self.files["4-structure.md"].replace("| constraint |", "| taste |")
        _, data = self.check()
        self.assertEqual(
            data["summary"]["decisions"], {"evidence": 3, "direction": 1, "constraint": 0, "assumption": 1}
        )


class VisualDirectionTest(RecordTestCase):
    def set_direction(self, lines: str) -> None:
        self.edit("6-surface.md", "direction: inherited\n", lines)
        if "new" in lines:
            self.files["6-surface.md"] += table(DIRECTIONS_HEADER, DIRECTION_A, DIRECTION_B)

    def add_decision(self, name: str, item_id: str, cells: str) -> None:
        self.files[name] += table(DECISION_HEADER, "| %s | A calm ledger look | %s | A busy look |" % (item_id, cells))

    def test_missing_direction(self) -> None:
        cases = {
            "another key": ("direction: inherited\n", "owner: Dana\n"),
            "no key": ("direction: inherited\n", ""),
            "no front matter": ("---\ndirection: inherited\ncritiqued: 2026-12-05\n---\n", ""),
        }
        for label, (old, new) in cases.items():
            with self.subTest(label):
                self.reset()
                self.edit("6-surface.md", old, new)
                expected = [("6-surface.md", 0, "no direction in the front matter")]
                data = self.assert_problems(expected)
                self.assertIsNone(data["summary"]["direction"])
                self.assert_problems(expected, "--stage", "6")
                self.assert_passes("--stage", "5")

    def test_unknown_direction(self) -> None:
        for line, shown in (("direction: bold\n", '"bold"'), ("direction:\n", '""')):
            with self.subTest(line=line):
                self.reset()
                self.set_direction(line)
                data = self.assert_problems([("6-surface.md", 2, "direction is %s; use one of new, inherited" % shown)])
                self.assertIsNone(data["summary"]["direction"])
                self.assert_passes("--stage", "5")

    def test_direction_ignores_case_and_quotes(self) -> None:
        for value in ("Inherited", '"inherited"'):
            with self.subTest(value=value):
                self.reset()
                self.set_direction("direction: %s\n" % value)
                self.assertEqual(self.assert_passes()["summary"]["direction"], "inherited")

    def test_new_direction_needs_a_direction_decision_in_the_surface_file(self) -> None:
        self.set_direction("direction: new\n")
        expected = [("6-surface.md", 2, "direction is new, but this file holds no DECISION of type direction")]
        self.assertEqual(self.assert_problems(expected)["summary"]["direction"], "new")
        self.assert_passes("--stage", "5")
        self.add_decision("3-define.md", "DECISION-2", "direction | owner | BRIEF-1")
        self.assert_problems(expected)
        self.add_decision("6-surface.md", "DECISION-3", "evidence | agent | FACT-1")
        self.assert_problems(expected)
        self.add_decision("6-surface.md", "DECISION-4", "direction | owner | BRIEF-1")
        self.assertEqual(self.assert_passes()["summary"]["direction"], "new")

    def test_new_direction_decided_by_the_agent_has_one_problem(self) -> None:
        self.set_direction("direction: new\n")
        self.add_decision("6-surface.md", "DECISION-2", "direction | agent | BRIEF-1")
        self.assert_problems([("6-surface.md", self.line("6-surface.md", "| DECISION-2 |"), "its By must be owner")])

    def test_both_directions_need_a_chosen_look_in_the_product_design_file(self) -> None:
        template = (TEMPLATES / "DESIGN.md").read_text(encoding="utf-8")
        cases = {
            "missing": (None, "does not exist"),
            "empty": ("", "holds no text under its ## Direction heading"),
            "untouched template": (template, "holds no text under its ## Direction heading"),
            "comment only": ("# Design\n\n## Direction\n\n<!-- later\nstill later -->\n\n## Set by\n\nDECISION-2\n", "holds no text"),
            "no Direction heading": ("# Design\n\nA calm ledger look.\n", "holds no text under its ## Direction heading"),
        }
        for direction in ("inherited", "new"):
            for label, (text, fragment) in cases.items():
                with self.subTest(direction=direction, case=label):
                    self.reset()
                    if direction == "new":
                        self.set_direction("direction: new\n")
                        self.add_decision("6-surface.md", "DECISION-2", "direction | owner | BRIEF-1")
                    if text is None:
                        self.product_design.unlink()
                    else:
                        write(self.product_design, text)
                    expected = [("6-surface.md", 2, "direction is %s, but docs/design/DESIGN.md %s" % (direction, fragment))]
                    self.assert_problems(expected)
                    self.assert_passes("--stage", "5")
                    write(self.product_design, "# Design\n\n## Direction\n\nA calm ledger look.\n")
                    self.assert_passes()

    def test_direction_text_may_sit_under_a_lower_heading(self) -> None:
        write(self.product_design, "## Direction\n<!-- note -->\n### Type\n\nOne sans serif.\n## Set by\n")
        self.assert_passes()

    def test_inherited_direction_needs_the_product_design_file(self) -> None:
        self.product_design.unlink()
        expected = [("6-surface.md", 2, "direction is inherited, but docs/design/DESIGN.md does not exist")]
        data = self.assert_problems(expected)
        self.assertEqual(data["summary"]["direction"], "inherited")
        self.assertNotIn(str(self.base), data["problems"][0]["message"])
        self.assert_passes("--stage", "5")
        self.product_design.mkdir()
        self.assert_problems(expected)

    def test_summary_names_the_direction_whenever_the_surface_file_exists(self) -> None:
        self.assertEqual(self.assert_passes("--stage", "3")["summary"]["direction"], "inherited")
        self.keep_stages(5)
        self.assertIsNone(self.assert_passes()["summary"]["direction"])


class ScreenStateTest(RecordTestCase):
    def skeleton_line(self, needle: str) -> int:
        return self.line("5-skeleton.md", needle)

    def drop_row(self, row: str) -> None:
        self.edit("5-skeleton.md", row + "\n", "")

    def test_screen_and_kind_cells(self) -> None:
        cases = [
            ("| | success |", "STATE-4 has no Screen"),
            ("| \u2014 | success |", "STATE-4 has no Screen"),
            ("| Review | |", "STATE-4 has no Kind; use one of default, loading, empty, error"),
            ("| Review | busy |", 'STATE-4 has Kind "busy"'),
        ]
        for cells, fragment in cases:
            with self.subTest(cells=cells):
                self.reset()
                self.add_row("5-skeleton.md", STATE_3, "| STATE-4 | Review, order placed %s STEP-2 | mockups/review.html |" % cells)
                expected = [("5-skeleton.md", self.skeleton_line("| STATE-4 |"), fragment)]
                self.assert_problems(expected, "--stage", "5")
                self.assert_problems(expected, "--stage", "4")

    def test_state_table_without_screen_and_kind_columns(self) -> None:
        self.files["5-skeleton.md"] += table("| Id | State | Cites | Mockup |", "| STATE-4 | Review, order placed | STEP-2 | mockups/review.html |")
        line = self.skeleton_line("| STATE-4 |")
        self.assert_problems(
            [("5-skeleton.md", line, "no Kind column"), ("5-skeleton.md", line, "no Screen column")], "--stage", "5"
        )

    def test_each_kind_is_accepted(self) -> None:
        kinds = ("default", "loading", "empty", "error", "partial", "success", "offline", "no-access", "first-use", "`Success`")
        for kind in kinds:
            with self.subTest(kind=kind):
                self.reset()
                self.add_row("5-skeleton.md", STATE_3, "| STATE-4 | Review, another state | Review | %s | STEP-2 | mockups/review.html |" % kind)
                self.assert_passes("--stage", "5")

    def test_screen_without_a_required_kind_needs_a_row_that_says_why(self) -> None:
        cases = {
            "default": (STATE_3, STATE_3.replace("| default |", "| partial |")),
            "loading": (NO_LOADING + "\n", ""),
            "empty": (NO_EMPTY + "\n", ""),
            "error": (NO_ERROR + "\n", ""),
        }
        for kind, (old, new) in cases.items():
            with self.subTest(kind=kind):
                self.reset()
                self.edit("5-skeleton.md", old, new)
                message = 'screen "Review" has no STATE of kind %s; from stage 5' % kind
                expected = [("5-skeleton.md", self.skeleton_line("| STATE-3 |"), message)]
                self.assert_problems(expected)
                self.assert_problems(expected, "--stage", "5")
                self.assert_passes("--stage", "4")
                self.files["5-skeleton.md"] += "| Review | %s | This cannot happen on the review screen |\n" % kind
                self.assert_passes()

    def test_state_row_closes_the_gap(self) -> None:
        self.drop_row(NO_LOADING)
        self.add_row("5-skeleton.md", STATE_3, "| STATE-4 | Review, prices pending | Review | loading | STEP-2 | mockups/review.html |")
        self.assert_passes("--stage", "5")

    def test_each_missing_kind_of_a_screen_is_reported(self) -> None:
        self.add_row("4-structure.md", STEP_2, "| STEP-3 | See the receipt | Receipt | REQ-1 |")
        self.add_row("5-skeleton.md", STATE_3, "| STATE-4 | Receipt, order placed | Receipt | success | STEP-3 | mockups/review.html |")
        line = self.skeleton_line("| STATE-4 |")
        self.assert_problems(
            [
                ("5-skeleton.md", line, 'screen "Receipt" has no STATE of kind %s;' % kind)
                for kind in ("default", "loading", "empty", "error")
            ],
            "--stage", "5",
        )

    def test_not_needed_row_without_a_reason(self) -> None:
        for reason in ("", "\u2014"):
            with self.subTest(reason=reason):
                self.reset()
                self.edit("5-skeleton.md", NO_LOADING, "| Review | loading | %s |" % reason)
                message = 'screen "Review" has no STATE of kind loading, and this row gives no Reason'
                self.assert_problems([("5-skeleton.md", self.skeleton_line("| Review | loading |"), message)])

    def test_reason_in_a_second_row_closes_the_gap(self) -> None:
        self.add_row("5-skeleton.md", NO_ERROR, "| Review | loading | |")
        self.assert_passes()

    def test_not_needed_row_that_names_an_unknown_screen(self) -> None:
        for screen in ("Basket", ""):
            with self.subTest(screen=screen):
                self.reset()
                row = "| %s | loading | The basket is already in the page |" % screen
                self.add_row("5-skeleton.md", NO_ERROR, row)
                message = 'the row names the screen "%s", which no STATE row has' % screen
                self.assert_problems([("5-skeleton.md", self.skeleton_line(row), message)])

    def test_not_needed_row_that_names_an_unknown_kind(self) -> None:
        for kind in ("spinner", "loading, empty", ""):
            with self.subTest(kind=kind):
                self.reset()
                row = "| Review | %s | The order is already in the page |" % kind
                self.add_row("5-skeleton.md", NO_ERROR, row)
                message = 'Not needed is "%s"; use one of default, loading, empty, error' % kind
                self.assert_problems([("5-skeleton.md", self.skeleton_line(row), message)])

    def test_row_with_an_unknown_screen_or_kind_closes_no_gap(self) -> None:
        cases = [
            ("| Reviews | loading | Already in the page |", 'the row names the screen "Reviews"'),
            ("| Review | loadng | Already in the page |", 'Not needed is "loadng"'),
        ]
        for row, message in cases:
            with self.subTest(row=row):
                self.reset()
                self.edit("5-skeleton.md", NO_LOADING, row)
                self.assert_problems([
                    ("5-skeleton.md", self.skeleton_line("| STATE-3 |"), 'screen "Review" has no STATE of kind loading'),
                    ("5-skeleton.md", self.skeleton_line(row), message),
                ])

    def test_kind_with_a_state_and_a_not_needed_row_is_accepted(self) -> None:
        self.add_row("5-skeleton.md", STATE_3, "| STATE-4 | Review, prices pending | Review | loading | STEP-2 | mockups/review.html |")
        self.assert_passes("--stage", "5")

    def test_not_needed_row_may_name_a_kind_that_is_not_required(self) -> None:
        self.add_row("5-skeleton.md", NO_ERROR, "| Review | offline | Checkout needs a connection |")
        self.assert_passes()

    def test_not_needed_table_is_checked_from_stage_5(self) -> None:
        self.add_row("5-skeleton.md", NO_ERROR, "| Basket | spinner | Already in the page |")
        self.assert_passes("--stage", "4")

    def test_spellings_that_differ_only_in_case_or_spacing_are_one_screen(self) -> None:
        for spelling in ("address form", "ADDRESS FORM", "Address  form", "`Address form`"):
            with self.subTest(spelling=spelling):
                self.reset()
                self.edit("5-skeleton.md", STATE_2, STATE_2.replace("| Address form | error |", "| %s | error |" % spelling))
                self.assert_passes()
                self.reset()
                self.edit("5-skeleton.md", "| Address form | loading |", "| %s | loading |" % spelling)
                self.assert_passes()

    def test_gap_is_reported_at_the_first_row_of_the_screen_in_its_spelling(self) -> None:
        self.edit("5-skeleton.md", STATE_2, STATE_2.replace("| Address form | error |", "| ADDRESS FORM | partial |"))
        self.assert_problems(
            [("5-skeleton.md", self.skeleton_line("| STATE-1 |"), 'screen "Address form" has no STATE of kind error')]
        )

    def test_not_needed_kind_ignores_case_and_code_marks(self) -> None:
        for kind in ("Loading", "`loading`", "**LOADING**"):
            with self.subTest(kind=kind):
                self.reset()
                self.edit("5-skeleton.md", NO_LOADING, NO_LOADING.replace("| loading |", "| %s |" % kind))
                self.assert_passes()

    def test_not_needed_columns_ignore_case_order_and_other_columns(self) -> None:
        self.files["5-skeleton.md"] = self.files["5-skeleton.md"].split("| Screen | Not needed |")[0] + table(
            "| REASON | Note | **not needed** | screen |",
            "| The form is part of the page | | loading | Address form |",
            "| The form opens empty | | empty | Address form |",
            "| The order is already in the page | | loading | Review |",
            "| An empty basket never reaches this step | | empty | Review |",
            "| Payment errors belong to the payment page | agreed | error | Review |",
            "| | | | |",
        )
        self.assert_passes()

    def test_not_needed_table_counts_only_in_the_skeleton_file(self) -> None:
        self.drop_row(NO_LOADING)
        self.files["6-surface.md"] += table("| Screen | Not needed | Reason |", NO_LOADING)
        self.assert_problems(
            [("5-skeleton.md", self.skeleton_line("| STATE-3 |"), 'screen "Review" has no STATE of kind loading')]
        )


class IssueGateTest(RecordTestCase):
    def issue(self, severity: str, status: str) -> None:
        self.edit("5-skeleton.md", ISSUE_1, ISSUE_1.replace("| 2 | open |", "| %s | %s |" % (severity, status)))

    def test_open_issue_of_severity_3_or_4_blocks_the_stage(self) -> None:
        for severity in ("3", "4"):
            with self.subTest(severity=severity):
                self.reset()
                self.issue(severity, "open")
                expected = [("5-skeleton.md", self.line("5-skeleton.md", "| ISSUE-1 |"), "ISSUE-1 is open with severity %s" % severity)]
                data = self.assert_problems(expected)
                self.assertEqual(data["summary"]["open_issues"], [{"id": "ISSUE-1", "severity": int(severity)}])
                self.assert_problems(expected, "--stage", "5")

    def test_issue_in_a_file_above_the_stage_does_not_block(self) -> None:
        self.issue("4", "open")
        data = self.assert_passes("--stage", "4")
        self.assertEqual(data["summary"]["open_issues"], [{"id": "ISSUE-1", "severity": 4}])

    def test_issue_in_the_qa_file_blocks_only_at_stage_7(self) -> None:
        self.files["8-qa.md"] = QA.replace("| 1 | fixed |", "| 3 | open |")
        self.assert_problems([("8-qa.md", self.line("8-qa.md", "| ISSUE-2 |"), "ISSUE-2 is open with severity 3")])
        self.assert_passes("--stage", "6")

    def test_issues_that_do_not_block(self) -> None:
        for severity, status in (("0", "open"), ("2", "open"), ("3", "fixed"), ("2", "accepted"), ("4", "Fixed")):
            with self.subTest(severity=severity, status=status):
                self.reset()
                self.issue(severity, status)
                self.assert_passes()


class AcceptedIssueTest(RecordTestCase):
    def accept(self, severity: str) -> None:
        self.edit("5-skeleton.md", ISSUE_1, ISSUE_1.replace("| 2 | open |", "| %s | accepted |" % severity))

    def decide(self, by: str, name: str = "5-skeleton.md") -> None:
        self.files[name] += table(
            DECISION_HEADER, "| DECISION-2 | Keep the error text | evidence | %s | ISSUE-1, REQ-1 | Move it |" % by
        )

    def test_accepted_issue_of_severity_3_or_4_needs_the_owner(self) -> None:
        for severity in ("3", "4"):
            with self.subTest(severity=severity):
                self.reset()
                self.accept(severity)
                message = (
                    "ISSUE-1 is accepted with severity %s; fix it, or ask the owner and record their answer as a "
                    "DECISION that cites ISSUE-1" % severity
                )
                expected = [("5-skeleton.md", self.line("5-skeleton.md", "| ISSUE-1 |"), message)]
                data = self.assert_problems(expected)
                self.assertEqual(data["summary"]["accepted_issues"], [{"id": "ISSUE-1", "severity": int(severity)}])
                self.assert_problems(expected, "--stage", "5")
                self.assert_passes("--stage", "4")

    def test_a_decision_by_the_agent_does_not_accept_it(self) -> None:
        self.accept("3")
        self.decide("agent")
        self.assert_problems([("5-skeleton.md", self.line("5-skeleton.md", "| ISSUE-1 |"), "ISSUE-1 is accepted with severity 3")])

    def test_a_decision_by_the_owner_accepts_it(self) -> None:
        for name in ("5-skeleton.md", "3-define.md", "6-surface.md"):
            with self.subTest(file=name):
                self.reset()
                self.accept("4")
                self.decide("owner", name)
                data = self.assert_passes()
                self.assertEqual(data["summary"]["accepted_issues"], [{"id": "ISSUE-1", "severity": 4}])

    def test_accepted_issue_in_the_qa_file(self) -> None:
        self.files["8-qa.md"] = QA.replace("| 1 | fixed |", "| 3 | accepted |")
        self.assert_problems([("8-qa.md", self.line("8-qa.md", "| ISSUE-2 |"), "ISSUE-2 is accepted with severity 3")])
        self.assert_passes("--stage", "6")
        self.files["6-surface.md"] += table(
            DECISION_HEADER, "| DECISION-2 | Leave the total clipped | evidence | owner | ISSUE-2, SPEC-2 | A wider panel |"
        )
        self.assert_passes()


class QaCheckTest(RecordTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.reset()

    def reset(self) -> None:
        super().reset()
        self.files["8-qa.md"] = QA

    def qa_line(self, needle: str) -> int:
        return self.line("8-qa.md", needle)

    def set_evidence(self, value: str) -> None:
        self.edit("8-qa.md", CHECK_2, CHECK_2.replace(EVIDENCE_2, "| %s |" % value))

    def test_check_that_cites_no_spec(self) -> None:
        cases = {
            "": "CHECK-3 cites nothing; a CHECK must cite at least one SPEC",
            "STATE-3": "CHECK-3 cites STATE-3, but a CHECK must cite at least one SPEC",
        }
        for cites, message in cases.items():
            with self.subTest(cites=cites):
                self.reset()
                self.add_row("8-qa.md", CHECK_2, "| CHECK-3 | Order total | pass | shots/address-form.png | %s |" % cites)
                self.assert_problems([("8-qa.md", self.qa_line("| CHECK-3 |"), message)])

    def test_result_and_evidence_cells(self) -> None:
        cases = [
            ("| pass |", "| |", "CHECK-2 has no Result; use one of pass, fail, not-run"),
            ("| pass |", "| passed |", 'CHECK-2 has Result "passed"'),
            (EVIDENCE_2, "| |", "CHECK-2 has no Evidence"),
            (EVIDENCE_2, "| \u2014 |", "CHECK-2 has no Evidence"),
        ]
        for old, new, message in cases:
            with self.subTest(old=old, new=new):
                self.reset()
                self.edit("8-qa.md", CHECK_2, CHECK_2.replace(old, new))
                expected = [("8-qa.md", self.qa_line("| CHECK-2 |"), message)]
                self.assert_problems(expected)
                self.assert_problems(expected, "--stage", "6")

    def test_check_table_without_result_and_evidence_columns(self) -> None:
        self.files["8-qa.md"] += table("| Id | Check | Cites |", "| CHECK-3 | Order total | SPEC-2 |")
        line = self.qa_line("| CHECK-3 |")
        self.assert_problems([("8-qa.md", line, "no Result column"), ("8-qa.md", line, "no Evidence column")])

    def test_result_ignores_case_and_code_marks(self) -> None:
        self.edit("8-qa.md", CHECK_2, CHECK_2.replace("| pass |", "| `Pass` |"))
        self.assert_passes()

    def test_evidence_path_relative_to_the_record_folder(self) -> None:
        values = [
            "shots/address-form.png",
            "`shots/address-form.png`",
            "` shots/address-form.png `",
            "./shots/address-form.png",
            "shots/address-form.png at 320 px",
            "(shots/address-form.png).",
            "`shots/address-form.png`, `shots/keyboard.txt`",
            "shots/address-form.png,shots/keyboard.txt",
            "shots/address-form.png and shots/keyboard.txt.",
        ]
        for value in values:
            with self.subTest(value=value):
                self.reset()
                self.set_evidence(value)
                self.assert_passes()

    def test_evidence_path_relative_to_the_repository_root(self) -> None:
        for value in ("src/checkout/form.py", "`src/checkout/form.py`", "docs/design/checkout/shots/address-form.png"):
            with self.subTest(value=value):
                self.reset()
                self.set_evidence(value)
                self.assert_passes()

    def test_evidence_path_with_a_line_suffix(self) -> None:
        for value in ("src/checkout/form.py:1", "`src/checkout/form.py:1` sets the order", "`src/checkout/form.py`:3-9"):
            with self.subTest(value=value):
                self.reset()
                self.set_evidence(value)
                self.assert_passes()

    def test_evidence_path_that_does_not_exist(self) -> None:
        values = [
            "shots/review.png",
            "`shots/review.png:4`",
            "` shots/review.png `",
            "shots/review.png shows the panel",
        ]
        for value in values:
            with self.subTest(value=value):
                self.reset()
                self.set_evidence(value)
                expected = [("8-qa.md", self.qa_line("| CHECK-2 |"), '"shots/review.png" does not exist')]
                data = self.assert_problems(expected)
                self.assertIn("CHECK-2 has Evidence whose first word must be a file", data["problems"][0]["message"])
                self.assert_problems(expected, "--stage", "6")

    def test_evidence_path_that_leaves_the_repository(self) -> None:
        write(self.base / "outside.png", "image\n")
        cases = [
            ("../../../../outside.png", '"../../../../outside.png" is outside the repository root'),
            ("../outside.png", '"../outside.png" does not exist'),
            (str(self.base / "outside.png"), "it starts with an absolute path"),
            (str(self.repo / "src" / "checkout" / "form.py"), "it starts with an absolute path"),
        ]
        for value, fragment in cases:
            with self.subTest(value=value):
                self.reset()
                self.set_evidence(value)
                self.assert_problems([("8-qa.md", self.qa_line("| CHECK-2 |"), fragment)])

    def test_evidence_path_of_a_record_outside_the_repository(self) -> None:
        self.record = self.base / "records" / "checkout"
        write(self.base / "records" / "DESIGN.md", "# Design\n")
        self.set_evidence("shots/address-form.png:1")
        self.assert_passes()
        self.reset()
        self.set_evidence("src/checkout/form.py")
        self.assert_passes()

    def test_evidence_that_is_a_url(self) -> None:
        for value in ("https://ci.example.com/runs/812", "`https://ci.example.com/runs/812`", "<https://ci.example.com/runs/812>"):
            with self.subTest(value=value):
                self.reset()
                self.set_evidence(value)
                self.assert_passes()

    def test_evidence_that_does_not_start_with_a_file(self) -> None:
        values = {
            "TODO": '"TODO" does not exist',
            "shots/": '"shots" is a folder, not a file',
            "shots": '"shots" is a folder, not a file',
            "missing.png": '"missing.png" does not exist',
            "Focus follows the reading order": '"Focus" does not exist',
            "4.54:1": '"4.54" does not exist',
            "[run 812](https://ci.example.com/runs/812)": '"run" does not exist',
            "http://ci.example.com/runs/812": "does not exist",
        }
        for value, fragment in values.items():
            with self.subTest(value=value):
                self.reset()
                self.set_evidence(value)
                data = self.assert_problems([("8-qa.md", self.qa_line("| CHECK-2 |"), fragment)])
                self.assertIn("CHECK-2 has Evidence whose first word must be a file", data["problems"][0]["message"])

    def test_every_path_in_the_evidence_must_exist(self) -> None:
        cases = {
            "shots/address-form.png and shots/missing.png": '"shots/missing.png" does not exist',
            "shots/address-form.png, see light/dark": '"light/dark" does not exist',
            "`shots/address-form.png` with `shots/`": '"shots" is a folder, not a file',
        }
        for value, fragment in cases.items():
            with self.subTest(value=value):
                self.reset()
                self.set_evidence(value)
                data = self.assert_problems([("8-qa.md", self.qa_line("| CHECK-2 |"), fragment)])
                self.assertIn("CHECK-2 has Evidence that names a path", data["problems"][0]["message"])

    def test_spec_without_a_check(self) -> None:
        self.edit("8-qa.md", CHECK_2 + "\n", "")
        expected = [("6-surface.md", self.line("6-surface.md", "| SPEC-2 |"), "SPEC-2 is not cited by any CHECK; from stage 8")]
        self.assert_problems(expected)
        self.assert_problems(expected, "--stage", "8")
        self.assert_passes("--stage", "7")

    def test_check_that_did_not_pass(self) -> None:
        for result, shown in (("fail", "fail"), ("not-run", "not-run"), ("Fail", "fail")):
            with self.subTest(result=result):
                self.reset()
                self.edit("8-qa.md", CHECK_2, CHECK_2.replace("| pass |", "| %s |" % result))
                message = "CHECK-2 has Result %s; from stage 8 every CHECK must pass" % shown
                self.assert_problems([("8-qa.md", self.qa_line("| CHECK-2 |"), message)])
                self.assert_passes("--stage", "6")

    def test_failed_check_with_an_accepted_issue_still_blocks(self) -> None:
        self.edit("8-qa.md", CHECK_2, CHECK_2.replace("| pass |", "| fail |"))
        self.edit("8-qa.md", ISSUE_2, ISSUE_2.replace("| fixed | SPEC-2 |", "| accepted | CHECK-2 |"))
        self.assert_problems([("8-qa.md", self.qa_line("| CHECK-2 |"), "CHECK-2 has Result fail")])

    def test_issue_in_the_qa_file_may_cite_a_check(self) -> None:
        for cites in ("CHECK-2", "SPEC-2, CHECK-2"):
            with self.subTest(cites=cites):
                self.reset()
                self.edit("8-qa.md", ISSUE_2, ISSUE_2.replace("| SPEC-2 |", "| %s |" % cites))
                self.assert_passes()

    def test_issue_in_an_earlier_file_may_not_cite_a_check(self) -> None:
        self.edit("5-skeleton.md", ISSUE_1, ISSUE_1.replace("| STATE-2 |", "| CHECK-1 |"))
        message = "CHECK-1, which is defined in a later stage file (8-qa.md)"
        self.assert_problems([("5-skeleton.md", self.line("5-skeleton.md", "| ISSUE-1 |"), message)])

    def test_check_may_not_cite_its_own_file(self) -> None:
        self.edit("8-qa.md", CHECK_2, CHECK_2.replace("| SPEC-2 |", "| SPEC-2, ISSUE-2 |"))
        self.assert_problems([("8-qa.md", self.qa_line("| CHECK-2 |"), "CHECK-2 cites ISSUE-2 from its own file")])

    def test_summary_counts_checks(self) -> None:
        self.assertEqual(self.assert_passes()["summary"]["items"]["CHECK"], 2)
        self.assertEqual(self.assert_passes("--stage", "6")["summary"]["items"]["CHECK"], 2)


class ContrastTableTest(RecordTestCase):
    def test_low_contrast_pair(self) -> None:
        self.muted("#777777")
        data = self.assert_problems([("6-surface.md", self.hint_line(), "4.47:1")])
        message = data["problems"][0]["message"]
        self.assertIn("color.text.muted on color.bg.surface", message)
        self.assertIn("text needs at least 4.5:1", message)

    def test_contrast_is_not_checked_below_stage_6(self) -> None:
        self.muted("#777777")
        self.tokens["color"]["bg"]["surface"] = {"$value": {"colorSpace": "display-p3", "components": [1, 1, 1]}}
        self.assert_passes("--stage", "5")

    def test_no_contrast_table(self) -> None:
        self.files["6-surface.md"] = self.files["6-surface.md"].split(PAIR_TABLE_HEADER)[0]
        self.assert_problems([("6-surface.md", 0, "no contrast table")])

    def test_contrast_table_without_pairs(self) -> None:
        self.files["6-surface.md"] = self.files["6-surface.md"].split("| Body text |")[0]
        self.assert_problems([("6-surface.md", self.line("6-surface.md", PAIR_TABLE_HEADER), "names no pair")])

    def test_contrast_columns_ignore_case_and_may_sit_in_the_spec_table(self) -> None:
        self.files["6-surface.md"] = "---\ndirection: inherited\n---\n# Surface\n" + table(
            "| Id | Spec | Cites | TEXT | background | USE |",
            "| SPEC-1 | Address form | STATE-1, STATE-2 | color.text.muted | color.bg.surface | Text |",
            "| SPEC-2 | Review panel | STATE-3 | color.text.primary | color.bg.surface | text |",
        ) + sections(6)
        self.assert_passes()
        self.muted("#777777")
        self.assert_problems([("6-surface.md", self.line("6-surface.md", "| SPEC-1 |"), "4.47:1")])

    def test_missing_token_file(self) -> None:
        self.tokens = None
        self.assert_problems([("design.tokens.json", 0, "token file is missing")])
        self.assert_passes("--stage", "5")

    def test_token_file_that_is_not_valid_json(self) -> None:
        self.token_text = '{\n  "color": {\n    oops\n  }\n}\n'
        self.assert_problems([("design.tokens.json", 3, "not valid JSON")])

    def test_token_file_that_is_not_an_object(self) -> None:
        self.token_text = "[]\n"
        self.assert_problems([("design.tokens.json", 0, "JSON object")])

    def test_tokens_key_names_a_file_under_the_repository_root(self) -> None:
        self.add_tokens_key("tokens: tokens/brand.json")
        write(self.repo / "tokens" / "brand.json", json.dumps(self.tokens))
        self.tokens = None
        self.assert_passes()
        brand = copy.deepcopy(TOKENS)
        brand["color"]["base"]["grey"] = {"$value": "#777777"}
        write(self.repo / "tokens" / "brand.json", json.dumps(brand))
        self.assert_problems([("6-surface.md", self.hint_line(), "4.47:1")])

    def test_empty_tokens_key_means_the_default_file(self) -> None:
        self.add_tokens_key("tokens:")
        self.assert_passes()
        self.muted("#777777")
        self.assert_problems([("6-surface.md", self.hint_line(), "4.47:1")])

    def test_tokens_key_that_names_a_missing_file(self) -> None:
        self.add_tokens_key("tokens: tokens/brand.json")
        self.assert_problems([("6-surface.md", 2, '"tokens/brand.json"')])

    def test_tokens_key_that_leaves_the_repository(self) -> None:
        write(self.base / "outside.json", json.dumps(self.tokens))
        for value in ("../outside.json", str(self.base / "outside.json")):
            with self.subTest(value=value):
                self.reset()
                self.add_tokens_key("tokens: %s" % value)
                data = self.assert_problems([("6-surface.md", 2, "under the repository root")])
                self.assertNotIn(str(self.base), data["problems"][0]["message"])

    def test_invalid_json_in_a_named_token_file_is_reported_relative_to_the_record(self) -> None:
        self.add_tokens_key("tokens: tokens/brand.json")
        write(self.repo / "tokens" / "brand.json", "{")
        self.tokens = None
        self.assert_problems([("../../../tokens/brand.json", 1, "not valid JSON")])

    def test_thresholds_by_use(self) -> None:
        cases = [
            ("text", "#949494", "3.03:1"),
            ("", "#949494", "3.03:1"),
            ("large-text", "#949494", None),
            ("ui", "#949494", None),
            ("UI", "#949494", None),
            ("large-text", "#959595", "2.99:1"),
            ("ui", "#959595", "2.99:1"),
        ]
        for use, value, ratio in cases:
            with self.subTest(use=use, value=value):
                self.reset()
                self.edit("6-surface.md", HINT_PAIR, HINT_PAIR.replace("| |", "| %s |" % use))
                self.muted(value)
                if ratio is None:
                    self.assert_passes()
                else:
                    data = self.assert_problems([("6-surface.md", self.hint_line(), ratio)])
                    self.assertIn("%s needs at least" % (use or "text"), data["problems"][0]["message"])

    def test_unknown_use(self) -> None:
        self.edit("6-surface.md", HINT_PAIR, HINT_PAIR.replace("| |", "| heading |"))
        self.assert_problems([("6-surface.md", self.hint_line(), '"heading"')])

    def test_row_that_names_one_token_only(self) -> None:
        self.edit("6-surface.md", HINT_PAIR, "| Hint text | color.text.muted | | |")
        self.assert_problems([("6-surface.md", self.hint_line(), "no Background token")])

    def test_token_path_in_braces(self) -> None:
        self.edit("6-surface.md", HINT_PAIR, "| Hint text | {color.text.muted} | `{color.bg.surface}` | |")
        self.muted("#777777")
        self.assert_problems([("6-surface.md", self.hint_line(), "4.47:1")])


class TokenTest(RecordTestCase):
    def test_alias_chain(self) -> None:
        self.tokens["color"]["base"]["grey"] = {"$value": "{color.palette.slate.500}"}
        self.tokens["color"]["palette"] = {"slate": {"500": {"$value": "#777777"}}}
        self.assert_problems([("6-surface.md", self.hint_line(), "4.47:1")])
        self.tokens["color"]["palette"]["slate"]["500"] = {"$value": "#767676"}
        self.assert_passes()

    def test_alias_cycle(self) -> None:
        self.tokens["color"]["base"]["grey"] = {"$value": "{color.text.muted}"}
        data = self.assert_problems([("6-surface.md", self.hint_line(), "alias cycle")])
        self.assertIn("color.text.muted -> color.base.grey -> color.text.muted", data["problems"][0]["message"])

    def test_missing_token(self) -> None:
        self.edit("6-surface.md", HINT_PAIR, "| Hint text | color.text.faint | color.bg.surface | |")
        self.assert_problems([("6-surface.md", self.hint_line(), "Text token color.text.faint is not in the token file")])

    def test_both_tokens_missing(self) -> None:
        self.edit("6-surface.md", HINT_PAIR, "| Hint text | color.text.faint | color.bg.raised | |")
        line = self.hint_line()
        self.assert_problems(
            [("6-surface.md", line, "Text token color.text.faint"), ("6-surface.md", line, "Background token color.bg.raised")]
        )

    def test_alias_to_a_missing_token(self) -> None:
        self.muted("{color.base.slate}")
        self.assert_problems([("6-surface.md", self.hint_line(), "{color.base.slate}, which is not in the token file")])

    def test_path_that_names_a_group(self) -> None:
        self.edit("6-surface.md", HINT_PAIR, "| Hint text | color.text | color.bg.surface | |")
        self.assert_problems([("6-surface.md", self.hint_line(), "is a group")])

    def test_value_that_is_not_a_colour(self) -> None:
        values: List[Any] = [
            "16px",
            12,
            "#12345",
            "#gggggg",
            "rgb(1 2)",
            "oklch(58 0.18 260)",
            "oklch(0.5 1e200 0)",
            "oklch(0.5 0.1 1e999)",
            "rgb(1e999 0 0)",
            "bold",
            {"colorSpace": "srgb", "components": [0.5, 0.5]},
            {"colorSpace": "oklch", "components": [0.5, 0.1, "x"]},
            {"colorSpace": "oklab", "components": [0.5, 1e200, 0]},
            {"colorSpace": "display-p3", "components": [0, 0, 0], "hex": "777777"},
            {"components": [0, 0, 0]},
            {"colorSpace": "srgb", "components": [0, 0, 0], "alpha": "half"},
            "#14211EE",
            "#1234567",
            {"colorSpace": "srgb", "components": [119, 119, 119]},
            {"colorSpace": "srgb", "components": [-0.1, 0, 0]},
            {"colorSpace": "srgb", "components": [0, 0, 0], "alpha": 1.5},
            {"colorSpace": "srgb", "components": [0, 0, 0], "alpha": -0.5},
            {"colorSpace": "oklch", "components": [0.5, -0.1, 0]},
            "oklch(50% 0.1 1e308turn)",
            "hsl(1e308turn 0% 0%)",
        ]
        for value in values:
            with self.subTest(value=value):
                self.reset()
                self.muted(value)
                self.assert_problems([("6-surface.md", self.hint_line(), "not a colour")])


class ColourValueTest(RecordTestCase):
    def test_values_below_the_text_threshold(self) -> None:
        cases: List[Tuple[Any, str]] = [
            ("#777777", "4.47"),
            ("#777", "4.47"),
            ("#777777ff", "4.47"),
            ("#7E7666", "4.49"),
            ("#a06866", "4.49"),
            ("#00000080", "4.00"),
            ("rgb(119 119 119)", "4.47"),
            ("rgb(119, 119, 119)", "4.47"),
            ("rgb(46.67% 46.67% 46.67%)", "4.47"),
            ("rgb(0 0 0 / 0.5)", "3.97"),
            ("rgb(0 0 0 / 50%)", "3.97"),
            ("rgba(0, 0, 0, 0.5)", "3.97"),
            ("rgb(0 0 0 / 0.53)", "4.42"),
            ("oklch(0.58 0.18 260)", "4.38"),
            ("oklch(58% 0.18 260)", "4.38"),
            ("oklch(0.58 0.18 260deg)", "4.38"),
            ("oklch(0.56 0.15 150)", "4.35"),
            ("oklch(0.6279553606 0.2576833077 29.2338852)", "3.99"),
            ("oklch(0 0 0 / 0.5)", "3.97"),
            ({"colorSpace": "srgb", "components": [0.4667, 0.4667, 0.4667]}, "4.47"),
            ({"colorSpace": "srgb", "components": [0.4655644524033861, 0.4655644524033861, 0.4655644524033861]}, "4.49"),
            ({"colorSpace": "srgb", "components": [0.4667, 0.4667, 0.4667], "hex": "#000000"}, "4.47"),
            ({"colorSpace": "srgb", "components": [0, 0, 0], "alpha": 0.5}, "3.97"),
            ({"colorSpace": "srgb", "components": ["none", "none", "none"], "alpha": 0.5}, "3.97"),
            ({"colorSpace": "oklch", "components": [0.58, 0.18, 260]}, "4.38"),
            ({"colorSpace": "oklch", "components": [0.58, "none", "none"]}, "4.28"),
            ({"colorSpace": "oklab", "components": [0.59, -0.03, -0.17]}, "4.19"),
            ({"colorSpace": "display-p3", "components": [0.4, 0.4, 0.4], "hex": "#777777"}, "4.47"),
            ({"colorSpace": "display-p3", "components": [0, 0, 0], "alpha": 0.5, "hex": "#000000"}, "3.97"),
        ]
        for value, ratio in cases:
            with self.subTest(value=value):
                self.reset()
                self.muted(value)
                data = self.assert_problems([("6-surface.md", self.hint_line(), "%s:1" % ratio)])
                self.assertNotIn("4.50", data["problems"][0]["message"])

    def test_values_at_or_above_the_text_threshold(self) -> None:
        values: List[Any] = [
            "#767676",
            "#000",
            "#000000ff",
            "#000000cc",
            "rgb(118 118 118)",
            "rgb(118, 118, 118)",
            "RGB(118 118 118)",
            "rgb(0 0 0 / 0.54)",
            "oklch(0.57 0.18 260)",
            "oklch(57% 0.18 260)",
            "oklch(0.55 0.15 150)",
            "oklch(0.2 0.05 260 / 0.6)",
            {"colorSpace": "srgb", "components": [0.4627, 0.4627, 0.4627]},
            {"colorSpace": "srgb", "components": [0.4627, 0.4627, 0.4627], "alpha": 1},
            {"colorSpace": "oklch", "components": [0.57, 0.18, 260]},
            {"colorSpace": "oklch", "components": [0.5, 0, "none"]},
            {"colorSpace": "oklab", "components": [0.57, -0.03, -0.17]},
            {"colorSpace": "display-p3", "components": [0.4, 0.4, 0.4], "hex": "#767676"},
        ]
        for value in values:
            with self.subTest(value=value):
                self.reset()
                self.muted(value)
                self.assert_passes()

    def test_light_text_on_a_dark_background(self) -> None:
        self.tokens["color"]["bg"]["surface"] = {"$value": "oklch(0 0 0)"}
        self.tokens["color"]["text"]["primary"] = {"$value": "oklch(1 0 0)"}
        self.muted("rgb(255 255 255 / 0.6)")
        self.assert_passes()
        self.muted("rgb(255 255 255 / 0.4)")
        self.assert_problems([("6-surface.md", self.hint_line(), "3.65:1")])

    def test_colour_space_names_ignore_case(self) -> None:
        for space, components, ratio in (("sRGB", [0.4667, 0.4667, 0.4667], "4.47"), ("OKLCH", [0.58, 0.18, 260], "4.38")):
            with self.subTest(space=space):
                self.reset()
                self.muted({"colorSpace": space, "components": components})
                self.assert_problems([("6-surface.md", self.hint_line(), "%s:1" % ratio)])

    def test_hsl_is_read(self) -> None:
        for value, ratio in (("hsl(0 0% 46.667%)", "4.47:1"), ("hsl(0, 0%, 46.667%)", "4.47:1"), ("hsla(0deg 0% 0% / 0.5)", "3.97:1")):
            with self.subTest(value=value):
                self.reset()
                self.muted(value)
                self.assert_problems([("6-surface.md", self.hint_line(), ratio)])
        self.reset()
        self.muted("hsl(0.5turn 0% 46.27%)")
        self.assert_passes()

    def test_colour_that_cannot_be_computed_is_a_problem(self) -> None:
        values: List[Any] = [
            {"colorSpace": "display-p3", "components": [0.4, 0.4, 0.4]},
            "color(display-p3 0.4 0.4 0.4)",
            "lab(50% 0 0)",
            "oklab(0.5 0 0)",
        ]
        for value in values:
            with self.subTest(value=value):
                self.reset()
                self.muted(value)
                self.assert_problems([("6-surface.md", self.hint_line(), "Text token color.text.muted")])

    def test_background_that_is_not_opaque_is_a_problem(self) -> None:
        self.tokens["color"]["bg"]["scrim"] = {"$value": "#ffffff80"}
        self.edit("6-surface.md", HINT_PAIR, "| Hint text | color.text.muted | color.bg.scrim | |")
        self.assert_problems([("6-surface.md", self.hint_line(), "Background token color.bg.scrim is not opaque")])

    def test_invalid_background_is_a_problem(self) -> None:
        for value in ("#14211EE", "#ffff1", {"colorSpace": "srgb", "components": [1, 1, 2]}):
            with self.subTest(value=value):
                self.reset()
                self.tokens["color"]["base"]["white"] = {"$value": value}
                _, data = self.check()
                self.assertTrue(data["problems"])
                self.assertTrue(all("Background token color.bg.surface" in p["message"] for p in data["problems"]), data["problems"])


class RatioFunctionTest(unittest.TestCase):
    def test_reference_ratios(self) -> None:
        cases = [
            ("#000000", "#ffffff", "21.00"),
            ("#ffffff", "#000000", "21.00"),
            ("oklch(0 0 0)", "oklch(1 0 0)", "21.00"),
            ({"colorSpace": "srgb", "components": [0, 0, 0]}, {"colorSpace": "oklab", "components": [1, 0, 0]}, "21.00"),
            ("#767676", "#ffffff", "4.54"),
            ("#777777", "#ffffff", "4.47"),
            ("#ff0000", "#ffffff", "3.99"),
            ("#0000ff", "#ffffff", "8.59"),
            ("#008000", "#ffffff", "5.13"),
            ("#ffffff", "#ffffff", "1.00"),
        ]
        for text, background, expected in cases:
            with self.subTest(text=text, background=background):
                self.assertEqual(design_check.format_ratio(design_check.contrast_ratio(text, background)), expected)

    def test_ratio_is_cut_to_two_decimals_and_never_rounded_up(self) -> None:
        cases = [
            (4.496, "4.49"),
            (4.4999, "4.49"),
            (4.5, "4.50"),
            (2.9953, "2.99"),
            (21.0, "21.00"),
            (20.999999999999996, "21.00"),
            (1.0, "1.00"),
        ]
        for ratio, expected in cases:
            with self.subTest(ratio=ratio):
                self.assertEqual(design_check.format_ratio(ratio), expected)

    def test_translucent_text_is_composited_over_the_background(self) -> None:
        self.assertAlmostEqual(design_check.contrast_ratio("rgb(0 0 0 / 0.5)", "#ffffff"), 3.97665302, places=6)
        self.assertAlmostEqual(design_check.contrast_ratio("#00000080", "#ffffff"), 4.00410696, places=6)

    def test_hsl_matches_the_same_colour_in_hex(self) -> None:
        pairs = [
            ("hsl(0 100% 50%)", "#ff0000"),
            ("hsl(120deg, 100%, 25%)", "rgb(0 127.5 0)"),
            ("hsl(0.6667turn 100% 50%)", "#0000ff"),
            ("hsla(0, 0%, 0%, 0.5)", "rgba(0, 0, 0, 0.5)"),
        ]
        for hsl, other in pairs:
            with self.subTest(hsl=hsl):
                self.assertAlmostEqual(
                    design_check.contrast_ratio(hsl, "#ffffff"), design_check.contrast_ratio(other, "#ffffff"), places=2,
                )

    def test_oklch_matches_the_same_colour_in_hex(self) -> None:
        pairs = [
            ("oklch(0.6279553606 0.2576833077 29.2338852)", "#ff0000"),
            ("oklch(0.8664396115 0.2948272403 142.4953389)", "#00ff00"),
            ("oklch(0.4520137184 0.3132143717 264.0520206)", "#0000ff"),
        ]
        for oklch, hex_value in pairs:
            with self.subTest(hex=hex_value):
                self.assertAlmostEqual(
                    design_check.contrast_ratio(oklch, "#ffffff"),
                    design_check.contrast_ratio(hex_value, "#ffffff"),
                    places=4,
                )


class OutputTest(RecordTestCase):
    def test_json_output_shape(self) -> None:
        self.edit("3-define.md", REQ_3, REQ_3.replace("ASSUME-1, FACT-3", ""))
        self.build()
        status, output, _ = run_script("--dir", str(self.record), "--repo", str(self.repo), "--json")
        data = json.loads(output)
        self.assertEqual(status, 1)
        self.assertEqual(set(data), {"stage", "size", "problems", "summary"})
        self.assertEqual(set(data["summary"]), SUMMARY_KEYS)
        self.assertEqual(len(data["problems"]), 1)
        self.assertEqual(set(data["problems"][0]), {"file", "line", "message"})
        self.assertIsInstance(data["problems"][0]["line"], int)
        self.assertNotIn(str(self.base), output)

    def test_text_output_for_a_valid_record(self) -> None:
        self.build()
        status, output, errors = run_script("--dir", str(self.record), "--repo", str(self.repo))
        self.assertEqual((status, errors), (0, ""))
        self.assertEqual(
            output.splitlines(),
            [
                "stage 6, size large: no problems",
                "items: BRIEF 4, REF 0, FACT 4, ASSUME 1, REQ 3, UC 1, STEP 2, STATE 3, SPEC 2, CHECK 0, DECISION 2, ISSUE 1",
                "decisions: evidence 2, direction 0, constraint 0, assumption 0",
                "visual direction: inherited",
                "open assumptions: ASSUME-1",
                "unvalidated requirements: none",
                "open issues: ISSUE-1 (severity 2)",
                "accepted issues: none",
                "screens by must requirements: Address form 1, Review 1",
                "sections not written: none",
            ],
        )

    def test_screens_are_ordered_by_their_must_requirements(self) -> None:
        self.edit("3-define.md", REQ_2, REQ_2.replace("| should |", "| must |"))
        self.add_row("4-structure.md", STEP_2, "| STEP-3 | Check the total again | ` review ` | REQ-2, REQ-1 |")
        self.add_row("4-structure.md", STEP_2, "| STEP-4 | Keep the basket | Basket | REQ-3 |")
        self.add_row("5-skeleton.md", STATE_3, "| STATE-4 | Basket, kept | Basket | default | STEP-4 | mockups/review.html |")
        self.edit("5-skeleton.md", STATE_3, STATE_3.replace("| STEP-2 |", "| STEP-2, STEP-3 |"))
        for kind in ("loading", "empty", "error"):
            self.add_row("5-skeleton.md", NO_ERROR, "| Basket | %s | The basket is part of the page |" % kind)
        self.assertEqual(
            self.assert_passes("--stage", "5")["summary"]["screens"],
            [{"screen": "Review", "musts": 2}, {"screen": "Address form", "musts": 1}, {"screen": "Basket", "musts": 0}],
        )
        status, output = run_main("--dir", str(self.record), "--repo", str(self.repo), "--stage", "5")
        self.assertIn("screens by must requirements: Review 2, Address form 1, Basket 0", output.splitlines())

    def test_screens_tie_in_the_order_of_their_first_step(self) -> None:
        self.edit("4-structure.md", STEP_1 + "\n" + STEP_2, STEP_2 + "\n" + STEP_1)
        self.assertEqual(
            self.assert_passes()["summary"]["screens"],
            [{"screen": "Review", "musts": 1}, {"screen": "Address form", "musts": 1}],
        )

    def test_text_output_without_steps(self) -> None:
        self.keep_stages(3)
        self.build()
        _, output = run_main("--dir", str(self.record), "--repo", str(self.repo))
        self.assertIn("screens by must requirements: none", output.splitlines())

    def test_text_output_without_a_surface_file(self) -> None:
        self.keep_stages(5)
        self.build()
        _, output = run_main("--dir", str(self.record), "--repo", str(self.repo))
        self.assertIn("visual direction: none", output.splitlines())

    def test_text_output_lists_problems_then_the_summary(self) -> None:
        self.edit("3-define.md", REQ_3, REQ_3.replace("ASSUME-1, FACT-3", "ASSUME-1"))
        self.edit("4-structure.md", STEP_1, STEP_1.replace("| REQ-1 |", "| |"))
        self.muted({"colorSpace": "display-p3", "components": [0.4, 0.4, 0.4]})
        self.files["1-frame.md"] = self.files["1-frame.md"].replace("size: large\n", "")
        _, data = self.check()
        status, output = run_main("--dir", str(self.record), "--repo", str(self.repo))
        lines = output.splitlines()
        self.assertEqual(status, 1)
        self.assertEqual(len(data["problems"]), 3)
        self.assertEqual(
            lines[:3],
            ["%s:%d: %s" % (p["file"], p["line"], p["message"]) for p in data["problems"]],
        )
        self.assertEqual(lines[0].split(": ")[0], "1-frame.md:0")
        self.assertEqual(lines[1].split(": ")[0], "4-structure.md:%d" % self.line("4-structure.md", "| STEP-1 |"))
        self.assertEqual(lines[2].split(": ")[0], "6-surface.md:%d" % self.hint_line())
        self.assertEqual(
            lines[3:],
            [
                "stage 6, size unknown: 3 problems",
                "items: BRIEF 4, REF 0, FACT 4, ASSUME 1, REQ 3, UC 1, STEP 2, STATE 3, SPEC 2, CHECK 0, DECISION 2, ISSUE 1",
                "decisions: evidence 2, direction 0, constraint 0, assumption 0",
                "visual direction: inherited",
                "open assumptions: ASSUME-1",
                "unvalidated requirements: REQ-3",
                "open issues: ISSUE-1 (severity 2)",
                "accepted issues: none",
                "screens by must requirements: Review 1, Address form 0",
                "sections not written: none",
            ],
        )

    def test_problems_are_ordered_by_stage_file_then_line(self) -> None:
        self.edit("3-define.md", REQ_3, REQ_3.replace("ASSUME-1, FACT-3", ""))
        self.edit("1-frame.md", "size: large", "size: huge")
        self.muted("#777777")
        self.add_row("2-evidence.md", FACT_1, "| FACT-5 | Support hears this weekly | | ticket export |")
        _, data = self.check()
        self.assertEqual(
            [(p["file"], p["line"]) for p in data["problems"]],
            [
                ("1-frame.md", 2),
                ("2-evidence.md", self.line("2-evidence.md", "| FACT-5 |")),
                ("3-define.md", self.line("3-define.md", "| REQ-3 |")),
                ("6-surface.md", self.hint_line()),
            ],
        )

    def test_exit_status_0_1_and_2(self) -> None:
        self.build()
        base = ["--dir", str(self.record), "--repo", str(self.repo)]
        self.assertEqual(run_script(*base)[0], 0)
        self.assertEqual(run_script(*base, "--stage", "8")[0], 1)
        usage_errors = [
            [],
            ["--repo", str(self.repo)],
            base + ["--stage", "0"],
            base + ["--stage", "9"],
            base + ["--stage", "two"],
            base + ["--unknown"],
            ["--dir", str(self.record / "1-frame.md")],
            ["--dir", str(self.record / "absent")],
            ["--dir", str(self.record), "--repo", str(self.repo / "absent")],
        ]
        for args in usage_errors:
            with self.subTest(args=args):
                status, output, errors = run_script(*args)
                self.assertEqual(status, 2)
                self.assertEqual(output, "")
                self.assertTrue(errors.strip())
                self.assertNotIn(str(self.base), errors)

    def test_folder_error_with_json_prints_an_error_object(self) -> None:
        status, output = run_main("--dir", str(self.record / "absent"), "--json")
        self.assertEqual(status, 2)
        self.assertEqual(set(json.loads(output)), {"error"})
        self.assertNotIn(str(self.base), output)

    def test_never_writes(self) -> None:
        self.muted("#777777")
        self.build()
        before = snapshot(self.base)
        for extra in ([], ["--json"]):
            status, _, _ = run_script("--dir", str(self.record), "--repo", str(self.repo), *extra)
            self.assertEqual(status, 1)
        self.assertEqual(snapshot(self.base), before)

    def test_makes_no_network_call(self) -> None:
        with mock.patch("socket.socket", side_effect=AssertionError("network call")):
            self.assert_passes()


class ExampleTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name).resolve() / "repo"
        shutil.copytree(str(EXAMPLE_REPO), str(self.repo))
        self.record = self.repo / EXAMPLE_RECORD

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def edit(self, name: str, old: str, new: str) -> None:
        path = self.record / name
        text = path.read_text(encoding="utf-8")
        self.assertEqual(text.count(old), 1, "%r must occur once in %s" % (old, name))
        path.write_text(text.replace(old, new), encoding="utf-8")

    def line(self, name: str, needle: str) -> int:
        for number, line in enumerate((self.record / name).read_text(encoding="utf-8").splitlines(), start=1):
            if needle in line:
                return number
        raise AssertionError("%r is not in %s" % (needle, name))

    def run_check(self, stage: int) -> Tuple[int, Dict[str, Any]]:
        status, output = run_main("--dir", str(self.record), "--repo", str(self.repo), "--json", "--stage", str(stage))
        return status, json.loads(output)

    def assert_passes(self, stage: int) -> None:
        status, data = self.run_check(stage)
        self.assertEqual((status, data["problems"]), (0, []))

    def assert_problem(self, stage: int, name: str, line: Optional[int], fragment: str) -> Dict[str, Any]:
        status, data = self.run_check(stage)
        self.assertEqual(status, 1)
        found = [
            problem for problem in data["problems"]
            if problem["file"] == name and (line is None or problem["line"] == line) and fragment in problem["message"]
        ]
        self.assertTrue(found, data["problems"])
        return data


class LooseRowTest(RecordTestCase):
    def test_item_row_that_no_table_reads(self) -> None:
        row = "| CHECK-3 | Order total | fail | shots/address-form.png | SPEC-2 |"
        separations = {
            "blank line": ("\n%s\n" % row),
            "comment": ("<!-- one more -->\n%s\n" % row),
            "heading": ("## More\n%s\n" % row),
            "row of dashes after it": ("\n%s\n|---|---|---|---|---|\n" % row),
        }
        for label, text in separations.items():
            with self.subTest(label):
                self.reset()
                self.files["8-qa.md"] = QA + text
                self.assert_problems([("8-qa.md", self.line("8-qa.md", "| CHECK-3 |"), "no table reads it")])

    def test_open_issue_and_orphan_requirement_that_no_table_reads(self) -> None:
        cases = [
            ("3-define.md", "| REQ-4 | Pay by wallet | must | |"),
            ("5-skeleton.md", "| ISSUE-2 | The form loses its data | 4 | open | STATE-1 |"),
        ]
        for name, row in cases:
            with self.subTest(row=row):
                self.reset()
                self.files[name] += "\n%s\n" % row
                self.assert_problems([(name, self.line(name, row), "no table reads it")])

    def test_contrast_row_that_no_table_reads(self) -> None:
        row = "| Hint text | color.text.muted | color.bg.surface | |"
        self.muted("#777777")
        self.edit("6-surface.md", HINT_PAIR + "\n", "")
        self.files["6-surface.md"] += "\n" + row + "\n"
        self.assert_problems([("6-surface.md", self.line("6-surface.md", row), "no table reads it")])

    def test_row_of_dashes_inside_a_table_hides_no_row(self) -> None:
        ghost = "| Ghost text | `color.bg.surface` | `color.bg.surface` | |"
        self.edit("6-surface.md", HINT_PAIR + "\n", "%s\n| - | - | - | - |\n%s\n" % (HINT_PAIR, ghost))
        self.assert_problems([("6-surface.md", self.hint_line(), "no table reads it")])

    def test_header_right_after_a_line_that_is_no_table_row_is_still_a_header(self) -> None:
        self.files["8-qa.md"] = QA.replace("# QA\n\n| Id | Check |", "# QA\nChecks, pass | fail:\n| Id | Check |")
        self.assert_passes("--stage", "7")

    def test_rows_in_comments_and_fences_are_still_not_read(self) -> None:
        self.files["8-qa.md"] = QA + "\n<!--\n| CHECK-3 | Order total | fail | x | SPEC-2 |\n-->\n"
        self.assert_passes()


class MalformedIdTest(RecordTestCase):
    def test_first_cell_that_is_not_an_id(self) -> None:
        for first in ("REQ 8", "REQ8", "REQ–8", "must", "8"):
            with self.subTest(first=first):
                self.reset()
                row = "| %s | Pay by wallet | must | |" % first
                self.add_row("3-define.md", REQ_3, row)
                self.assert_problems([("3-define.md", self.line("3-define.md", row), "%s is not an id" % quoted(first))])

    def test_row_without_an_id(self) -> None:
        row = "| | Pay by wallet | must | BRIEF-1 |"
        self.add_row("3-define.md", REQ_3, row)
        self.assert_problems([("3-define.md", self.line("3-define.md", row), "no id in its first cell")])

    def test_table_with_an_id_column_and_no_cites_column(self) -> None:
        row = "| BRIEF5 | People pay twice | problem |"
        self.add_row("1-frame.md", "| BRIEF-4 | Shoppers who buy once or twice a year | people |", row)
        self.assert_problems([("1-frame.md", self.line("1-frame.md", row), '"BRIEF5" is not an id')])

    def test_fully_blank_row_in_an_item_table_is_skipped(self) -> None:
        self.add_row("3-define.md", REQ_3, "| | | | |")
        self.assert_passes()


class BlankCellTest(RecordTestCase):
    def test_blank_cell_in_an_item_row(self) -> None:
        cases = [
            ("3-define.md", REQ_3, "| The basket survives a closed tab |", "| |", "REQ-3 has nothing under Requirement"),
            ("5-skeleton.md", STATE_3, "| Review, loaded |", "| — |", "STATE-3 has nothing under State"),
            ("1-frame.md", BRIEF_1, "| Fewer people abandon checkout |", "| ** |", "BRIEF-1 has nothing under Statement"),
        ]
        for name, row, old, new, fragment in cases:
            with self.subTest(row=row):
                self.reset()
                self.edit(name, row, row.replace(old, new))
                self.assert_problems([(name, self.line(name, row.split("|")[1].strip() + " |"), fragment)])

    def test_missing_cells_count_as_blank(self) -> None:
        self.add_row("1-frame.md", BRIEF_1, "| BRIEF-5 |")
        line = self.line("1-frame.md", "| BRIEF-5 |")
        self.assert_problems([("1-frame.md", line, "BRIEF-5 has nothing under Statement;"), ("1-frame.md", line, "BRIEF-5 has no Kind")])

    def test_many_blank_cells_are_one_problem(self) -> None:
        self.files["2-evidence.md"] += table(
            "| Id | Fact | Class | Source | A | B | C | D | E |", "| FACT-5 | Support hears this weekly | owner | call log | | | | | |"
        )
        self.assert_problems(
            [("2-evidence.md", self.line("2-evidence.md", "| FACT-5 |"), "FACT-5 has nothing under A, B, C and 2 more columns")]
        )

    def test_blank_cites_is_left_to_the_citation_rules(self) -> None:
        self.edit("1-frame.md", "| Id | Statement | Kind |\n|---|---|---|", "| Id | Statement | Kind | Cites |\n|---|---|---|---|")
        self.assert_passes()


class StageItemTest(RecordTestCase):
    def test_each_stage_file_holds_an_item_of_its_kind(self) -> None:
        produced = {1: "BRIEF", 2: "FACT", 3: "REQ", 4: "STEP", 5: "STATE", 6: "SPEC"}
        for stage, prefix in produced.items():
            with self.subTest(stage=stage):
                self.reset()
                self.keep_stages(stage)
                name = STAGE_NAMES[stage]
                front = self.files[name].split("#")[0]
                self.files[name] = front + "# Nothing yet\n"
                _, data = self.check("--stage", str(stage))
                self.assertIn(
                    (name, 0), [(p["file"], p["line"]) for p in data["problems"] if "holds no %s" % prefix in p["message"]],
                    data["problems"],
                )
        self.reset()
        self.files["8-qa.md"] = "# QA\n"
        _, data = self.check()
        self.assertIn(("8-qa.md", 0), [(p["file"], p["line"]) for p in data["problems"] if "holds no CHECK" in p["message"]])

    def test_file_above_the_stage_need_not_hold_its_items_yet(self) -> None:
        self.files["8-qa.md"] = "# QA\n"
        self.assert_passes("--stage", "6")


class ImageTest(RecordTestCase):
    def shots(self, *names: str) -> None:
        self.build()
        write(self.record / "shots.md", "".join("![](shots/%s)\n" % name for name in names))

    def problems_at_stage_6(self) -> Tuple[int, List[Dict[str, Any]]]:
        status, output = run_main("--dir", str(self.record), "--repo", str(self.repo), "--json", "--stage", "6")
        return status, json.loads(output)["problems"]

    def test_a_linked_image_passes(self) -> None:
        self.shots("board.png")
        write(self.record / "shots" / "board.png", "the board\n")
        status, problems = self.problems_at_stage_6()
        self.assertEqual(problems, [])
        self.assertEqual(status, 0)

    def test_an_image_whose_name_holds_a_space(self) -> None:
        self.build()
        write(self.record / "shots" / "dir-a 1040.png", "a second save\n")
        status, output = run_main("--dir", str(self.record), "--repo", str(self.repo), "--json", "--stage", "6")
        problems = json.loads(output)["problems"]
        self.assertEqual([(problem["file"], problem["line"]) for problem in problems], [("shots/dir-a 1040.png", 0)])
        self.assertIn("holds a space", problems[0]["message"])
        self.assertEqual(status, 1)

    def test_an_image_with_the_bytes_of_another(self) -> None:
        self.shots("board.png", "board-copy.png")
        write(self.record / "shots" / "board.png", "the board\n")
        write(self.record / "shots" / "board-copy.png", "the board\n")
        status, problems = self.problems_at_stage_6()
        self.assertEqual([(problem["file"], problem["line"]) for problem in problems], [("shots/board-copy.png", 0)])
        self.assertIn("same bytes as shots/board.png", problems[0]["message"])
        self.assertEqual(status, 1)

    def test_an_image_no_page_names(self) -> None:
        self.build()
        write(self.record / "mockups" / "old-board.webp", "nothing shows this\n")
        status, output = run_main("--dir", str(self.record), "--repo", str(self.repo), "--json", "--stage", "6")
        problems = json.loads(output)["problems"]
        self.assertEqual([(problem["file"], problem["line"]) for problem in problems], [("mockups/old-board.webp", 0)])
        self.assertIn("no page of the record names", problems[0]["message"])
        self.assertEqual(status, 1)

    def test_an_image_named_only_by_the_folder_above_passes(self) -> None:
        self.build()
        write(self.record / "shots" / "kit.png", "the kit\n")
        write(self.repo / "docs" / "design" / "DESIGN.md", "# Design\n\n## Direction\n\nA calm ledger look. ![Kit](checkout/shots/kit.png)\n")
        status, output = run_main("--dir", str(self.record), "--repo", str(self.repo), "--json", "--stage", "6")
        self.assertEqual(json.loads(output)["problems"], [])
        self.assertEqual(status, 0)


class StepScreenTest(RecordTestCase):
    def test_step_on_a_screen_without_states(self) -> None:
        self.add_row("4-structure.md", STEP_2, "| STEP-3 | See the receipt | Receipt | REQ-1 |")
        self.add_row("5-skeleton.md", STATE_3, "| STATE-4 | Review, receipt | Review | success | STEP-2, STEP-3 | mockups/review.html |")
        message = 'STEP-3 is on the screen "Receipt", which no STATE has'
        self.assert_problems([("4-structure.md", self.line("4-structure.md", "| STEP-3 |"), message)], "--stage", "5")
        self.assert_passes("--stage", "4")

    def test_step_screen_ignores_case_and_spacing(self) -> None:
        self.edit("4-structure.md", STEP_2, STEP_2.replace("| Review |", "| ` review ` |"))
        self.assert_passes()

    def test_step_needs_a_screen(self) -> None:
        self.files["4-structure.md"] += table("| Id | Step | Cites |", "| STEP-3 | Pay | REQ-1 |")
        line = self.line("4-structure.md", "| STEP-3 |")
        self.assert_problems([("4-structure.md", line, "no Screen column")], "--stage", "4")
        self.reset()
        self.add_row("4-structure.md", STEP_2, "| STEP-3 | Pay | | REQ-1 |")
        self.assert_problems([("4-structure.md", self.line("4-structure.md", "| STEP-3 |"), "STEP-3 has no Screen")], "--stage", "4")


class ExampleBlankTest(ExampleTestCase):
    def test_example_with_every_statement_blanked_fails(self) -> None:
        for name in STAGE_NAMES.values():
            path = self.record / name
            lines = []
            for line in path.read_text(encoding="utf-8").splitlines():
                cells = line.split("|")
                if len(cells) > 3 and re.fullmatch(r"[A-Z]+-[0-9]+", re.sub(r'<a id="[^"]*"></a>', "", cells[1]).strip()):
                    cells[2] = " "
                lines.append("|".join(cells))
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        status, data = self.run_check(8)
        self.assertEqual(status, 1)
        blank = [p["file"] for p in data["problems"] if "has nothing under" in p["message"] or " has no " in p["message"]]
        self.assertEqual(set(blank), set(STAGE_NAMES.values()) - {"7-handoff.md"})


class ExampleSectionCoverageTest(ExampleTestCase):
    def test_a_use_case_moved_to_release_one_needs_its_specification_and_activity_diagram(self) -> None:
        self.edit("3-define.md", "| Hear that a firing is unloaded | Member | 2 |", "| Hear that a firing is unloaded | Member | 1 |")
        self.assert_problem(4, "3-define.md", 0, '"Use case specifications" does not name UC-4')
        self.assert_problem(4, "4-structure.md", 0, '"Activity diagrams" does not name UC-4')

    def test_visual_research_answers_every_reference(self) -> None:
        self.edit("6-surface.md", ", [REF-1](1-frame.md#ref-1), [REF-2](1-frame.md#ref-2)", "")
        self.assert_problem(6, "6-surface.md", 0, '"Visual research" does not name REF-1 and REF-2')


class TemplateTest(ExampleTestCase):
    def test_an_untouched_template_fails_its_stage(self) -> None:
        for stage, name in STAGE_NAMES.items():
            with self.subTest(template=name):
                self.tearDown()
                self.setUp()
                for later in range(stage + 1, 9):
                    (self.record / STAGE_NAMES[later]).unlink()
                shutil.copyfile(str(TEMPLATES / name), str(self.record / name))
                status, data = self.run_check(stage)
                self.assertEqual(status, 1)
                self.assertIn(name, [p["file"] for p in data["problems"]], data["problems"])

    def test_an_untouched_first_template_fails_for_its_blank_row(self) -> None:
        for later in range(2, 9):
            (self.record / STAGE_NAMES[later]).unlink()
        shutil.copyfile(str(TEMPLATES / "1-frame.md"), str(self.record / "1-frame.md"))
        self.assert_problem(1, "1-frame.md", 14, "BRIEF-1 has nothing under")


class BuildMovesFilesTest(RecordTestCase):
    def test_repo_fact_path_need_not_exist_once_the_qa_file_does(self) -> None:
        (self.repo / "src" / "checkout" / "form.py").unlink()
        self.assert_problems([("2-evidence.md", self.line("2-evidence.md", "| FACT-3 |"), "does not exist")])
        self.files["8-qa.md"] = QA
        for stage in range(2, 8):
            with self.subTest(stage=stage):
                self.assert_passes("--stage", str(stage))

    def test_repo_fact_path_must_still_stay_in_the_repository(self) -> None:
        self.files["8-qa.md"] = QA
        self.edit("2-evidence.md", FACT_3, FACT_3.replace("`src/checkout/form.py:1`", "../outside.py"))
        self.assert_problems([("2-evidence.md", self.line("2-evidence.md", "| FACT-3 |"), "outside the repository root")])

    def test_check_evidence_must_still_exist(self) -> None:
        self.files["8-qa.md"] = QA
        self.build()
        (self.record / "shots" / "keyboard.txt").unlink()
        status, output = run_main("--dir", str(self.record), "--repo", str(self.repo), "--json")
        self.assertEqual(status, 1)
        self.assertIn('"shots/keyboard.txt" does not exist', json.loads(output)["problems"][0]["message"])


class ExampleBuildTest(ExampleTestCase):
    def test_renamed_source_file_after_qa_keeps_the_record_passing(self) -> None:
        (self.repo / "src" / "routes.txt").rename(self.repo / "src" / "routes.md")
        for stage in range(1, 8):
            with self.subTest(stage=stage):
                self.assert_passes(stage)


class SymlinkTest(RecordTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.outside = self.base / "outside"
        write(self.outside / "shot.png", "image\n")
        write(self.outside / "form.py", "pass\n")
        write(self.outside / "tokens.json", json.dumps(TOKENS))
        write(self.outside / "DESIGN.md", "# Design\n\n## Direction\n\nA calm ledger look.\n")

    def run_record(self) -> Tuple[int, Dict[str, Any]]:
        status, output = run_main("--dir", str(self.record), "--repo", str(self.repo), "--json")
        self.assertNotIn(str(self.base), output)
        return status, json.loads(output)

    def assert_refused(self, name: str, line: int, fragment: str) -> None:
        status, data = self.run_record()
        self.assertEqual(status, 1)
        self.assertIn((name, line), [(p["file"], p["line"]) for p in data["problems"] if fragment in p["message"]], data["problems"])

    def test_evidence_that_leaves_through_a_link(self) -> None:
        self.files["8-qa.md"] = QA
        self.build()
        (self.record / "shots" / "keyboard.txt").unlink()
        (self.record / "shots" / "keyboard.txt").symlink_to(self.outside / "shot.png")
        self.assert_refused("8-qa.md", self.line("8-qa.md", "| CHECK-2 |"), "leads outside the repository root through a link")

    def test_link_that_stays_inside_is_accepted(self) -> None:
        self.files["8-qa.md"] = QA
        self.build()
        (self.record / "shots" / "keyboard.txt").unlink()
        (self.record / "shots" / "keyboard.txt").symlink_to(self.record / "shots" / "address-form.png")
        status, data = self.run_record()
        self.assertEqual((status, data["problems"]), (0, []))

    def test_fact_source_that_leaves_through_a_link(self) -> None:
        self.build()
        (self.repo / "src" / "checkout" / "form.py").unlink()
        (self.repo / "src" / "checkout" / "form.py").symlink_to(self.outside / "form.py")
        self.assert_refused("2-evidence.md", self.line("2-evidence.md", "| FACT-3 |"), "leads outside the repository root through a link")

    def test_named_token_file_that_leaves_through_a_link(self) -> None:
        self.add_tokens_key("tokens: tokens/brand.json")
        self.build()
        (self.repo / "tokens").mkdir()
        (self.repo / "tokens" / "brand.json").symlink_to(self.outside / "tokens.json")
        self.assert_refused("6-surface.md", 2, "under the repository root")

    def test_default_token_file_that_leaves_through_a_link(self) -> None:
        self.build()
        (self.record / "design.tokens.json").unlink()
        (self.record / "design.tokens.json").symlink_to(self.outside / "tokens.json")
        self.assert_refused("design.tokens.json", 0, "leads outside")

    def test_stage_file_that_leaves_through_a_link(self) -> None:
        self.build()
        write(self.outside / "3-define.md", self.files["3-define.md"])
        (self.record / "3-define.md").unlink()
        (self.record / "3-define.md").symlink_to(self.outside / "3-define.md")
        self.assert_refused("3-define.md", 0, "leads outside the record folder")

    def test_product_design_file_that_leaves_through_a_link(self) -> None:
        self.build()
        self.product_design.unlink()
        self.product_design.symlink_to(self.outside / "DESIGN.md")
        self.assert_refused("6-surface.md", 2, "leads outside the repository root")


class TextOutputSafetyTest(RecordTestCase):
    def test_control_characters_from_the_record_are_escaped(self) -> None:
        self.muted("x\n6-surface.md:1: forged line\x1b[2J")
        self.edit("3-define.md", REQ_1, REQ_1.replace("BRIEF-1, FACT-1", "BRIEF-1, FACT-1, \x1b[31mred"))
        _, data = self.check()
        status, output = run_main("--dir", str(self.record), "--repo", str(self.repo))
        self.assertEqual(status, 1)
        self.assertNotIn("\x1b", output)
        self.assertFalse([line for line in output.splitlines() if line.startswith("6-surface.md:1:")])
        self.assertIn("\\n6-surface.md:1: forged line\\x1b[2J", output)
        self.assertEqual(len(output.splitlines()), len(data["problems"]) + 10)
        self.assertIn("\n", json.dumps(data["problems"]).replace("\\n", "\n"))


class SlowInputTest(RecordTestCase):
    def assert_quick(self, *args: str) -> Dict[str, Any]:
        self.build()
        started = time.monotonic()
        status, output, errors = run_script("--dir", str(self.record), "--repo", str(self.repo), "--json", *args)
        elapsed = time.monotonic() - started
        self.assertNotIn("Traceback", errors)
        self.assertIn(status, (0, 1))
        self.assertLess(elapsed, 3.0)
        return json.loads(output)

    def test_long_number_in_a_colour(self) -> None:
        for value in ("rgb(%s! 0 0)" % ("1" * 20000), "rgb(%s 0 0)" % ("1" * 20000), "oklch(0.%s 0 0)" % ("5" * 20000)):
            with self.subTest(value=value[:12]):
                self.reset()
                self.muted(value)
                self.assert_quick()

    def test_long_line_suffix_in_evidence(self) -> None:
        for tail in ("", "x"):
            with self.subTest(tail=tail):
                self.reset()
                self.files["8-qa.md"] = QA.replace(EVIDENCE_2, "| shots/keyboard.txt%s%s |" % (":1" * 20000, tail))
                data = self.assert_quick()
                self.assertEqual(bool(data["problems"]), bool(tail))

    def test_wide_and_long_table(self) -> None:
        columns = 16000
        header = "| Id | Requirement | Priority | Cites | %s |" % " | ".join("C%d" % index for index in range(columns))
        rows = ["| REQ-%d | x |" % index for index in range(10, 10 + columns)]
        self.files["3-define.md"] += "\n%s\n|%s\n%s\n" % (header, "---|" * (columns + 4), "\n".join(rows))
        data = self.assert_quick("--stage", "3")
        self.assertTrue(data["problems"])

    def test_long_alias_chain(self) -> None:
        steps = 4000
        chain = {"c%d" % index: {"$value": "{chain.c%d}" % (index + 1)} for index in range(steps)}
        chain["c%d" % steps] = {"$value": "#000000"}
        self.tokens["chain"] = chain
        rows = ["| Pair %d | chain.c0 | color.bg.surface | |" % index for index in range(200)]
        self.edit("6-surface.md", HINT_PAIR, "\n".join(rows))
        self.assertEqual(self.assert_quick()["problems"], [])

    def test_huge_hue_is_an_invalid_colour(self) -> None:
        self.muted("oklch(50% 0.1 1e308turn)")
        data = self.assert_quick()
        self.assertEqual([(p["line"], "not a colour" in p["message"]) for p in data["problems"]], [(self.hint_line(), True)])


class BriefKindTest(RecordTestCase):
    def test_kind_cell(self) -> None:
        cases = [
            ("| outcome |", "| |", "BRIEF-1 has no Kind; use one of problem, people, outcome, limit, out-of-scope"),
            ("| outcome |", "| goal |", 'BRIEF-1 has Kind "goal"'),
        ]
        for old, new, fragment in cases:
            with self.subTest(new=new):
                self.reset()
                self.keep_stages(1)
                self.edit("1-frame.md", BRIEF_1, BRIEF_1.replace(old, new))
                _, data = self.check()
                self.assertIn(fragment, [p["message"][:len(fragment)] for p in data["problems"]])

    def test_each_kind_is_accepted(self) -> None:
        for kind in ("limit", "out-of-scope", "`Out-of-scope`"):
            with self.subTest(kind=kind):
                self.reset()
                self.edit("1-frame.md", "| limit |", "| %s |" % kind)
                self.assert_passes()

    def test_frame_needs_a_problem_people_and_an_outcome(self) -> None:
        for kind, row in (("problem", "| BRIEF-3 |"), ("people", "| BRIEF-4 |")):
            with self.subTest(kind=kind):
                self.reset()
                self.keep_stages(1)
                self.files["1-frame.md"] = "\n".join(
                    line.replace("| %s |" % kind, "| limit |") if line.startswith(row) else line
                    for line in self.files["1-frame.md"].split("\n")
                )
                self.assert_problems([("1-frame.md", 0, "no BRIEF of kind %s; stage 1 needs at least one each" % kind)])
        self.reset()
        self.keep_stages(1)
        self.edit("1-frame.md", BRIEF_1, BRIEF_1.replace("| outcome |", "| problem |"))
        self.assert_problems([("1-frame.md", 0, "no BRIEF of kind outcome")])


class OutcomeCoverageTest(RecordTestCase):
    def test_outcome_that_no_requirement_cites(self) -> None:
        self.add_row("1-frame.md", BRIEF_1, "| BRIEF-5 | Orders arrive when promised | outcome |")
        expected = [("1-frame.md", self.line("1-frame.md", "| BRIEF-5 |"), "BRIEF-5 (outcome) is not cited by any REQ; from stage 3")]
        self.assert_problems(expected)
        self.assert_problems(expected, "--stage", "3")
        self.assert_passes("--stage", "2")
        self.edit("3-define.md", REQ_3, REQ_3.replace("ASSUME-1, FACT-3", "ASSUME-1, FACT-3, BRIEF-5"))
        self.assert_passes()

    def test_other_kinds_need_no_requirement(self) -> None:
        self.add_row("1-frame.md", BRIEF_1, "| BRIEF-5 | No chat support | out-of-scope |")
        self.assert_passes()


class RejectedTest(RecordTestCase):
    def test_decision_names_the_alternative_that_lost(self) -> None:
        for cell in ("| |", "| — |"):
            with self.subTest(cell=cell):
                self.reset()
                self.edit("3-define.md", DECISION_1, DECISION_1.replace("| account first \\| a login wall |", cell))
                self.assert_problems([("3-define.md", self.line("3-define.md", "| DECISION-1 |"), "DECISION-1 has no Rejected")])


class DirectionsTableTest(RecordTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.edit("6-surface.md", "direction: inherited", "direction: new")
        self.files["6-surface.md"] += table(DECISION_HEADER, "| DECISION-2 | Direction A | direction | owner | BRIEF-1 | B |")

    def directions(self, *rows: str) -> None:
        self.files["6-surface.md"] += table(DIRECTIONS_HEADER, *rows)

    def test_two_directions_pass(self) -> None:
        self.directions(DIRECTION_A, DIRECTION_B)
        self.assert_passes()

    def test_new_direction_needs_the_table(self) -> None:
        self.assert_problems([("6-surface.md", 0, "no table has the columns Direction, Layout idea, Type, Colour, Bold element and Shot")])
        self.assert_passes("--stage", "5")

    def test_new_direction_needs_two_rows(self) -> None:
        self.directions(DIRECTION_A, "| | | | | | |")
        self.assert_problems([("6-surface.md", self.line("6-surface.md", DIRECTIONS_HEADER), "needs at least two")])

    def test_blank_cell(self) -> None:
        self.directions(DIRECTION_A, DIRECTION_B.replace("| The step number |", "| |"))
        self.assert_problems([("6-surface.md", self.line("6-surface.md", "| B, Cards |"), "nothing under Bold element")])

    def test_directions_differ_in_layout_type_and_colour(self) -> None:
        for column, old, new in (
            ("Layout idea", "| One card per step |", "| one column like a  till receipt |"),
            ("Type", "| Inter |", "| plex mono |"),
            ("Colour", "| Navy and sand |", "| `Ink on paper white` |"),
        ):
            with self.subTest(column=column):
                self.reset()
                self.setUp()
                self.directions(DIRECTION_A, DIRECTION_B.replace(old, new))
                self.assert_problems(
                    [("6-surface.md", self.line("6-surface.md", "| B, Cards |"), "the same %s as the direction on line" % column)]
                )

    def test_shot_names_files_that_exist(self) -> None:
        cases = [
            ("`shots/dir-b.png`, `shots/dir-b-r1.png`", "`shots/dir-b.png`, `shots/missing.png`", '"shots/missing.png" does not exist'),
            ("`shots/dir-b.png`, `shots/dir-b-r1.png`", "first render, then revised", "names no file"),
            ("`shots/dir-b.png`, `shots/dir-b-r1.png`", "`shots/`", "is a folder, not a file"),
        ]
        for old, new, fragment in cases:
            with self.subTest(new=new):
                self.reset()
                self.setUp()
                self.directions(DIRECTION_A, DIRECTION_B.replace(old, new))
                self.assert_problems([("6-surface.md", self.line("6-surface.md", "| B, Cards |"), fragment)])

    def test_inherited_direction_does_not_read_the_table(self) -> None:
        self.reset()
        self.files["6-surface.md"] += table(DIRECTIONS_HEADER, "| A | | | | | `shots/none.png` |")
        self.assert_passes()


class ExampleDirectionsTest(ExampleTestCase):
    def test_missing_direction_shot_fails(self) -> None:
        (self.record / "shots" / "dir-b.txt").unlink()
        self.assert_problem(6, "6-surface.md", self.line("6-surface.md", "| B, Sign-up sheet |"), '"shots/dir-b.txt" does not exist')


class SpecColourTest(RecordTestCase):
    def test_spec_names_colours_by_token(self) -> None:
        for rule in ("Ink #1B3A9B on white", "#fff text", "Border rgb(0 0 0)", "OKLCH(0.5 0 0) ground", "hsla(0, 0%, 0%, 1)", "oklab(0.5 0 0)", "(#ABCD)"):
            with self.subTest(rule=rule):
                self.reset()
                self.edit("6-surface.md", SPEC_2, SPEC_2.replace("| Review panel |", "| %s |" % rule))
                self.assert_problems([("6-surface.md", self.line("6-surface.md", "| SPEC-2 |"), "SPEC-2 holds the literal colour")])

    def test_words_that_are_not_colours(self) -> None:
        for rule in ("See issue #12345", "Grid #1", "Colour color.ink", "the #fffff mark", "background-rgb is a name"):
            with self.subTest(rule=rule):
                self.reset()
                self.edit("6-surface.md", SPEC_2, SPEC_2.replace("| Review panel |", "| %s |" % rule))
                self.assert_passes()


class PlaceholderTest(RecordTestCase):
    def add_state(self, shows: str) -> str:
        row = "| STATE-4 | Review | success | %s | STEP-2 | mockups/review.html |" % shows
        self.files["5-skeleton.md"] += table("| Id | Screen | Kind | Shows | Cites | Mockup |", row)
        return row

    def test_shows_holds_no_placeholder(self) -> None:
        for shows in ("Lorem ipsum dolor", "A LOREM line", "TODO", "Total: TBD", "Thanks, TODO."):
            with self.subTest(shows=shows):
                self.reset()
                row = self.add_state(shows)
                self.assert_problems([("5-skeleton.md", self.line("5-skeleton.md", row), "STATE-4 shows placeholder text")], "--stage", "5")

    def test_real_words_pass(self) -> None:
        for shows in ("Your order is placed", "A todo list", "TODOS", "Paid by TBDX"):
            with self.subTest(shows=shows):
                self.reset()
                self.add_state(shows)
                self.assert_passes("--stage", "5")


class ConfirmedTest(RecordTestCase):
    FRAME = "the owner has not confirmed the frame: after their yes, write its date as `confirmed: YYYY-MM-DD` in the front matter"
    DEFINE = "the owner has not agreed to the requirements: after their yes, write its date as `confirmed: YYYY-MM-DD`"

    def test_frame_without_confirmed(self) -> None:
        for last in (1, 6):
            with self.subTest(last=last):
                self.reset()
                self.keep_stages(last)
                self.edit("1-frame.md", "confirmed: 2026-11-30\n", "")
                self.assert_problems([("1-frame.md", 0, self.FRAME)])

    def test_frame_with_an_empty_confirmed(self) -> None:
        for value in ("confirmed:", "confirmed: ", "confirmed: ''"):
            with self.subTest(value=value):
                self.reset()
                self.edit("1-frame.md", "confirmed: 2026-11-30", value)
                self.assert_problems([("1-frame.md", 3, self.FRAME)], "--stage", "1")

    def test_confirmed_that_is_not_a_date(self) -> None:
        for value in ("2026-13-01", "2026-02-30", "2026-2-3", "30 November 2026", "yesterday", "2026-11-30T10:00"):
            with self.subTest(value=value):
                self.reset()
                self.edit("1-frame.md", "confirmed: 2026-11-30", "confirmed: %s" % value)
                self.edit("3-define.md", "confirmed: 2026-12-01", "confirmed: %s" % value)
                data = self.assert_problems(
                    [("1-frame.md", 3, quoted(value)), ("3-define.md", 2, quoted(value))], "--stage", "3"
                )
                for problem in data["problems"]:
                    self.assertIn("`confirmed: YYYY-MM-DD`", problem["message"])

    def test_quoted_date_is_accepted(self) -> None:
        self.edit("1-frame.md", "confirmed: 2026-11-30", "confirmed: \"2026-11-30\"")
        self.assert_passes()

    def test_requirements_without_confirmed(self) -> None:
        self.edit("3-define.md", "confirmed: 2026-12-01\n", "")
        for stage in ("3", "6"):
            with self.subTest(stage=stage):
                self.assert_problems([("3-define.md", 0, self.DEFINE)], "--stage", stage)
        self.assert_passes("--stage", "2")

    def test_requirements_without_front_matter(self) -> None:
        self.edit("3-define.md", "---\nconfirmed: 2026-12-01\n---\n", "")
        self.assert_problems([("3-define.md", 0, self.DEFINE)])

    def test_requirements_with_an_empty_confirmed(self) -> None:
        self.edit("3-define.md", "confirmed: 2026-12-01", "confirmed:")
        self.assert_problems([("3-define.md", 2, self.DEFINE)])


class DatedStepTest(RecordTestCase):
    SKELETON = (
        "the skeleton has not been inspected: after a subagent in a fresh context has inspected it, write the date "
        "as `inspected: YYYY-MM-DD` in the front matter"
    )
    DIRECTIONS = (
        "the directions have not been shown to the critic: after the critic has looked at the rendered directions, "
        "write the date as `critiqued: YYYY-MM-DD` in the front matter"
    )
    BUILT = (
        "the built screens have not been shown to the critic: after the critic has looked at them, write the date "
        "as `critiqued: YYYY-MM-DD` in the front matter"
    )

    def go_new(self) -> None:
        self.edit("6-surface.md", "direction: inherited", "direction: new")
        self.files["6-surface.md"] += table(DIRECTIONS_HEADER, DIRECTION_A, DIRECTION_B) + table(
            DECISION_HEADER, "| DECISION-2 | A calm ledger look | direction | owner | BRIEF-1 | A busy look |"
        )

    def test_skeleton_without_inspected(self) -> None:
        self.edit("5-skeleton.md", "---\ninspected: 2026-12-03\n---\n", "")
        for stage in ("5", "6"):
            with self.subTest(stage=stage):
                self.assert_problems([("5-skeleton.md", 0, self.SKELETON)], "--stage", stage)
        self.assert_passes("--stage", "4")

    def test_skeleton_with_an_empty_or_wrong_date(self) -> None:
        self.edit("5-skeleton.md", "inspected: 2026-12-03", "inspected:")
        self.assert_problems([("5-skeleton.md", 2, self.SKELETON)])
        self.reset()
        self.edit("5-skeleton.md", "inspected: 2026-12-03", "inspected: 2026-12-32")
        data = self.assert_problems([("5-skeleton.md", 2, 'inspected is "2026-12-32", which is not a date')])
        self.assertIn("write the day of the inspection as `inspected: YYYY-MM-DD`", data["problems"][0]["message"])

    def test_new_directions_without_critiqued(self) -> None:
        self.go_new()
        self.edit("6-surface.md", "critiqued: 2026-12-05\n", "")
        self.assert_problems([("6-surface.md", 0, self.DIRECTIONS)])
        self.assert_passes("--stage", "5")
        self.reset()
        self.go_new()
        self.edit("6-surface.md", "critiqued: 2026-12-05", "critiqued: last week")
        self.assert_problems([("6-surface.md", 3, 'critiqued is "last week", which is not a date; write the day of the critique')])

    def test_inherited_or_unknown_direction_needs_no_critique(self) -> None:
        self.edit("6-surface.md", "critiqued: 2026-12-05\n", "critiqued: never\n")
        self.assert_passes()
        self.edit("6-surface.md", "direction: inherited", "direction: both")
        self.assert_problems([("6-surface.md", 2, 'direction is "both"')])

    def test_built_screens_without_critiqued(self) -> None:
        self.files["8-qa.md"] = QA.replace("---\ncritiqued: 2026-12-09\n---\n", "")
        self.assert_problems([("8-qa.md", 0, self.BUILT)])
        self.assert_passes("--stage", "6")
        self.files["8-qa.md"] = QA.replace("critiqued: 2026-12-09", "critiqued: ''")
        self.assert_problems([("8-qa.md", 2, self.BUILT)])


class ExampleDatedStepTest(ExampleTestCase):
    def test_the_example_holds_the_three_dates(self) -> None:
        for stage, name, key, fragment in (
            (5, "5-skeleton.md", "inspected", "the skeleton has not been inspected"),
            (6, "6-surface.md", "critiqued", "the directions have not been shown to the critic"),
            (8, "8-qa.md", "critiqued", "the built screens have not been shown to the critic"),
        ):
            with self.subTest(file=name):
                text = (self.record / name).read_text(encoding="utf-8")
                value = re.search(r"^%s: (.*)$" % key, text, re.MULTILINE)
                self.assertIsNotNone(value)
                self.edit(name, value.group(0), "%s:" % key)
                self.assert_problem(stage, name, self.line(name, "%s:" % key), fragment)

    def test_the_untouched_templates_have_no_date(self) -> None:
        for stage, name, fragment in (
            (5, "5-skeleton.md", "the skeleton has not been inspected"),
            (8, "8-qa.md", "the built screens have not been shown to the critic"),
        ):
            with self.subTest(template=name):
                shutil.copyfile(str(TEMPLATES / name), str(self.record / name))
                self.assert_problem(stage, name, None, fragment)

    def test_the_surface_template_with_direction_new_has_no_date(self) -> None:
        shutil.copyfile(str(TEMPLATES / "6-surface.md"), str(self.record / "6-surface.md"))
        self.edit("6-surface.md", "direction: <new or inherited>", "direction: new")
        self.assert_problem(6, "6-surface.md", None, "the directions have not been shown to the critic")


class ExampleConfirmedTest(ExampleTestCase):
    def test_the_example_holds_both_dates(self) -> None:
        self.edit("1-frame.md", "confirmed: 2026-11-30", "confirmed:")
        self.assert_problem(1, "1-frame.md", 3, "the owner has not confirmed the frame")
        self.edit("3-define.md", "confirmed: 2026-12-01", "confirmed: soon")
        self.assert_problem(3, "3-define.md", 2, '"soon"')

    def test_the_untouched_templates_have_no_date(self) -> None:
        for stage, name, fragment in ((1, "1-frame.md", "confirmed the frame"), (3, "3-define.md", "agreed to the requirements")):
            with self.subTest(template=name):
                shutil.copyfile(str(TEMPLATES / name), str(self.record / name))
                self.assert_problem(stage, name, None, fragment)


class ModelSourceTest(RecordTestCase):
    def test_users_or_data_fact_from_a_model(self) -> None:
        for fact_class, source in (("data", "model"), ("users", "Model run 2"), ("data", "`MODEL`"), ("users", "a model's summary")):
            with self.subTest(fact_class=fact_class, source=source):
                self.reset()
                self.edit("2-evidence.md", FACT_1, "| FACT-1 | 38%% of sessions end at the address form | %s | %s |" % (fact_class, source))
                data = self.assert_problems(
                    [("2-evidence.md", self.line("2-evidence.md", "| FACT-1 |"), "FACT-1 has class %s" % fact_class)]
                )
                self.assertIn("a model is not a source", data["problems"][0]["message"])
                self.assertIn("class synthetic", data["problems"][0]["message"])

    def test_model_inside_another_word_or_another_class(self) -> None:
        for fact_class, source in (("data", "modelling export"), ("users", "remodel interviews"), ("owner", "the model, said the owner")):
            with self.subTest(fact_class=fact_class, source=source):
                self.reset()
                self.edit("2-evidence.md", FACT_1, "| FACT-1 | 38%% of sessions end at the address form | %s | %s |" % (fact_class, source))
                self.assert_passes()


class SyntheticSourceTest(RecordTestCase):
    FACT_4 = "| FACT-4 | A generated persona asked for a guest path | synthetic | model |"

    def synthetic(self, *numbers: int) -> None:
        rows = "\n".join("| FACT-%d | Persona %d agreed | synthetic | model |" % (number, number) for number in numbers)
        self.add_row("2-evidence.md", self.FACT_4, rows)

    def test_synthetic_fact_whose_source_is_not_model(self) -> None:
        for source in ("persona run 3", "a model", "ChatGPT", "models"):
            with self.subTest(source=source):
                self.reset()
                self.edit("2-evidence.md", self.FACT_4, self.FACT_4.replace("| model |", "| %s |" % source))
                self.assert_problems(
                    [("2-evidence.md", self.line("2-evidence.md", "| FACT-4 |"), "FACT-4 has class synthetic, so its Source must be model")]
                )

    def test_model_in_any_case_and_marks(self) -> None:
        for source in ("Model", "`model`", "**MODEL**"):
            with self.subTest(source=source):
                self.reset()
                self.edit("2-evidence.md", self.FACT_4, self.FACT_4.replace("| model |", "| %s |" % source))
                self.assert_passes()

    def test_three_synthetic_facts_pass(self) -> None:
        self.synthetic(5, 6)
        self.assertEqual(self.assert_passes()["summary"]["items"]["FACT"], 6)

    def test_fourth_and_later_synthetic_facts(self) -> None:
        self.synthetic(5, 6, 7, 8)
        self.assert_problems(
            [
                ("2-evidence.md", self.line("2-evidence.md", "| FACT-7 |"), "FACT-7 is the fourth synthetic FACT"),
                ("2-evidence.md", self.line("2-evidence.md", "| FACT-8 |"), "at most three"),
            ]
        )


class RepoLineTest(RecordTestCase):
    def source(self, value: str) -> None:
        self.edit("2-evidence.md", FACT_3, FACT_3.replace("`src/checkout/form.py:1`", value))

    def fact_line(self) -> int:
        return self.line("2-evidence.md", "| FACT-3 |")

    def test_line_beyond_the_file(self) -> None:
        for value in ("`src/checkout/form.py:13`", "src/checkout/form.py:0", "`src/checkout/form.py`:40", "src/checkout/form.py:3-13"):
            with self.subTest(value=value):
                self.reset()
                self.source(value)
                data = self.assert_problems([("2-evidence.md", self.fact_line(), "FACT-3 has class repo")])
                self.assertIn("has 12 lines", data["problems"][0]["message"])

    def test_line_within_the_file(self) -> None:
        for value in ("src/checkout/form.py:1", "src/checkout/form.py:12", "src/checkout/form.py:3-9", "src/checkout:40"):
            with self.subTest(value=value):
                self.reset()
                self.source(value)
                self.assert_passes()

    def test_line_number_longer_than_any_file(self) -> None:
        self.source("src/checkout/form.py:" + "9" * 5000)
        data = self.assert_problems([("2-evidence.md", self.fact_line(), "has 12 lines")])
        self.assertLess(len(data["problems"][0]["message"]), 300)

    def test_line_number_with_leading_zeros(self) -> None:
        self.source("src/checkout/form.py:" + "0" * 5000 + "7")
        self.assert_passes()

    def test_last_line_without_a_line_break(self) -> None:
        write(self.repo / "src" / "short.py", "a\nb")
        self.source("src/short.py:2")
        self.assert_passes()
        self.reset()
        self.source("src/short.py:3")
        self.assert_problems([("2-evidence.md", self.fact_line(), "has 2 lines")])

    def test_empty_file(self) -> None:
        write(self.repo / "src" / "empty.py", "")
        self.source("src/empty.py:1")
        self.assert_problems([("2-evidence.md", self.fact_line(), "has 0 lines")])

    def test_line_is_not_checked_once_the_qa_file_exists(self) -> None:
        self.files["8-qa.md"] = QA
        self.source("src/checkout/form.py:99")
        self.assert_passes()

    def test_file_larger_than_5_mb_is_not_read(self) -> None:
        write(self.repo / "src" / "big.txt", "x" * (5 * 1024 * 1024 + 1))
        self.source("src/big.txt:99")
        self.build()
        opened: List[str] = []
        real_open = io.open

        def watched_open(file: Any, *args: Any, **kwargs: Any) -> Any:
            opened.append(str(file))
            return real_open(file, *args, **kwargs)

        with mock.patch("io.open", watched_open), mock.patch("builtins.open", watched_open):
            status, output = run_main("--dir", str(self.record), "--repo", str(self.repo), "--json")
        self.assertEqual((status, json.loads(output)["problems"]), (0, []))
        self.assertTrue(opened)
        self.assertFalse([name for name in opened if name.endswith("big.txt")])

    def test_link_out_is_refused_before_the_file_is_read(self) -> None:
        write(self.base / "outside" / "form.py", "pass\n")
        self.source("src/checkout/form.py:5")
        self.build()
        (self.repo / "src" / "checkout" / "form.py").unlink()
        (self.repo / "src" / "checkout" / "form.py").symlink_to(self.base / "outside" / "form.py")
        status, output = run_main("--dir", str(self.record), "--repo", str(self.repo), "--json")
        messages = [problem["message"] for problem in json.loads(output)["problems"]]
        self.assertEqual(status, 1)
        self.assertEqual(len(messages), 1, messages)
        self.assertIn("through a link", messages[0])
        self.assertNotIn("lines", messages[0])


class AssumedMustTest(RecordTestCase):
    REQ_4 = "| REQ-4 | A guest is remembered next time | must | %s |"
    FRAGMENT = "REQ-4 is a must that rests on no BRIEF and no FACT that is not synthetic"

    def add_must(self, cites: str) -> None:
        self.add_row("3-define.md", REQ_3, self.REQ_4 % cites)
        self.add_row("3-define.md", UC_1, "| UC-2 | Be remembered | REQ-1, REQ-4 |")

    def add_decision(self, name: str, cells: str) -> None:
        self.files[name] += table(DECISION_HEADER, "| DECISION-2 | Accept the belief | %s | Wait for the trial |" % cells)

    def req_line(self) -> int:
        return self.line("3-define.md", "| REQ-4 |")

    def test_must_on_assumptions_only(self) -> None:
        for cites in ("ASSUME-1", "ASSUME-1, FACT-4"):
            with self.subTest(cites=cites):
                self.reset()
                self.add_must(cites)
                data = self.assert_problems([("3-define.md", self.req_line(), self.FRAGMENT)], "--stage", "3")
                message = data["problems"][0]["message"]
                self.assertIn("cite a fact or a frame row it rests on", message)
                self.assertIn("a DECISION of type assumption that cites REQ-4", message)

    def test_must_with_a_frame_row_or_a_fact(self) -> None:
        for cites in ("ASSUME-1, BRIEF-2", "ASSUME-1, FACT-1", "ASSUME-1, FACT-3", "FACT-4, FACT-2"):
            with self.subTest(cites=cites):
                self.reset()
                self.add_must(cites)
                self.assert_passes("--stage", "3")

    def test_owner_accepts_the_belief(self) -> None:
        for name in ("3-define.md", "4-structure.md"):
            with self.subTest(file=name):
                self.reset()
                self.add_must("ASSUME-1")
                self.add_decision(name, "assumption | owner | REQ-4, ASSUME-1")
                self.assert_passes("--stage", "3")

    def test_decision_that_does_not_accept_it(self) -> None:
        cases = [
            "assumption | agent | REQ-4, ASSUME-1",
            "`Assumption` | agent | REQ-4, ASSUME-1",
            "evidence | owner | REQ-4, FACT-1",
            "assumption | owner | REQ-1, ASSUME-1",
        ]
        for cells in cases:
            with self.subTest(cells=cells):
                self.reset()
                self.add_must("ASSUME-1")
                self.add_decision("3-define.md", cells)
                self.assert_problems([("3-define.md", self.req_line(), self.FRAGMENT)], "--stage", "3")

    def test_other_priorities_and_earlier_stages(self) -> None:
        for priority in ("should", "could", "out"):
            with self.subTest(priority=priority):
                self.reset()
                self.add_row("3-define.md", REQ_3, "| REQ-4 | A guest is remembered next time | %s | ASSUME-1 |" % priority)
                self.add_row("3-define.md", UC_1, "| UC-2 | Be remembered | REQ-1, REQ-4 |")
                self.assert_passes("--stage", "3")
        self.reset()
        self.add_must("ASSUME-1")
        self.assert_passes("--stage", "2")

    def test_all_synthetic_must_keeps_its_own_problem(self) -> None:
        self.add_must("FACT-4")
        self.assert_problems([("3-define.md", self.req_line(), "REQ-4 rests only on synthetic facts")], "--stage", "3")


class ConstraintTest(RecordTestCase):
    FRAGMENT = "a DECISION of type constraint must cite at least one BRIEF of kind limit or one FACT that is not synthetic"

    def decide(self, cites: str) -> None:
        self.edit("3-define.md", DECISION_1, DECISION_1.replace("| evidence | agent | REQ-1, FACT-1 |", "| constraint | agent | %s |" % cites))

    def test_constraint_without_its_limit(self) -> None:
        for cites in ("REQ-1", "BRIEF-1", "FACT-4", "REQ-1, ASSUME-1", "BRIEF-3, FACT-4"):
            with self.subTest(cites=cites):
                self.reset()
                self.decide(cites)
                self.assert_problems([("3-define.md", self.line("3-define.md", "| DECISION-1 |"), self.FRAGMENT)])

    def test_constraint_with_its_limit(self) -> None:
        for cites in ("BRIEF-2", "FACT-3", "FACT-1", "REQ-1, BRIEF-2", "FACT-4, FACT-2"):
            with self.subTest(cites=cites):
                self.reset()
                self.decide(cites)
                self.assert_passes()

    def test_constraint_in_a_later_file(self) -> None:
        self.files["4-structure.md"] += table(DECISION_HEADER, "| DECISION-2 | Steps in one page | constraint | owner | STEP-1 | Two pages |")
        self.assert_problems([("4-structure.md", self.line("4-structure.md", "| DECISION-2 |"), self.FRAGMENT)], "--stage", "4")


class ExampleConstraintTest(ExampleTestCase):
    def test_constraint_that_loses_its_fact(self) -> None:
        self.edit("4-structure.md", "| [FACT-5](2-evidence.md#fact-5), [REQ-2](3-define.md#req-2) |", "| [REQ-2](3-define.md#req-2) |")
        self.assert_problem(4, "4-structure.md", self.line("4-structure.md", "DECISION-4 |"), "type constraint must cite")


class OutStepTest(RecordTestCase):
    REQ_4 = "| REQ-4 | Pay by wallet | out | BRIEF-2 |"
    REQ_5 = "| REQ-5 | Pay by voucher | Out | BRIEF-2 |"

    def add_step(self, cites: str) -> None:
        self.add_row("3-define.md", REQ_3, "%s\n%s" % (self.REQ_4, self.REQ_5))
        self.add_row("4-structure.md", STEP_2, "| STEP-3 | Pick a wallet | Review | %s |" % cites)

    def test_step_for_requirements_that_are_out(self) -> None:
        for cites, named in (("REQ-4", "REQ-4"), ("REQ-4, REQ-5", "REQ-4, REQ-5"), ("REQ-5, BRIEF-1", "REQ-5")):
            with self.subTest(cites=cites):
                self.reset()
                self.add_step(cites)
                data = self.assert_problems(
                    [("4-structure.md", self.line("4-structure.md", "| STEP-3 |"), "STEP-3 cites only requirements of priority out (%s)" % named)],
                    "--stage", "4",
                )
                self.assertIn("not built", data["problems"][0]["message"])

    def test_step_with_another_requirement(self) -> None:
        for cites in ("REQ-4, REQ-1", "REQ-3, REQ-5"):
            with self.subTest(cites=cites):
                self.reset()
                self.add_step(cites)
                self.assert_passes("--stage", "4")

    def test_out_step_is_checked_from_stage_4(self) -> None:
        self.add_step("REQ-4")
        self.assert_passes("--stage", "3")


class IndexTest(RecordTestCase):
    def raw_index(self, *args: str) -> Tuple[int, str]:
        self.build()
        return run_main("--dir", str(self.record), "--repo", str(self.repo), "--index", *args)

    def index(self, *args: str) -> Tuple[int, str]:
        status, output = self.raw_index(*args)
        return status, re.sub(r"\[([A-Z]+-\d+)\]\([^)]*\)", r"\1", output)

    def test_every_id_in_the_index_links_to_its_row(self) -> None:
        _, output = self.raw_index()
        self.assertIn("| [REQ-2](3-define.md#req-2): The total is visible before payment | should | "
                      "[FACT-2](2-evidence.md#fact-2), [FACT-4](2-evidence.md#fact-4) |", output)

    def test_index_of_a_record_without_problems(self) -> None:
        status, output = self.index()
        self.assertEqual(status, 0)
        self.assertEqual(output, "\n".join([
            "# Design record: checkout",
            "",
            "Written by the design check from the stage files. Do not edit it: run the check with `--index` again.",
            "",
            "Checked up to stage 6, size large: no problems.",
            "",
            "| Stage | Page | Holds | Dated |",
            "|---|---|---|---|",
            "| 1 | [Frame](1-frame.md) | 4 BRIEF | confirmed 2026-11-30 |",
            "| 2 | [Evidence](2-evidence.md) | 4 FACT, 1 ASSUME | |",
            "| 3 | [Define](3-define.md) | 3 REQ, 1 UC, 1 DECISION | confirmed 2026-12-01 |",
            "| 4 | [Structure](4-structure.md) | 2 STEP, 1 DECISION | |",
            "| 5 | [Skeleton](5-skeleton.md) | 3 STATE, 1 ISSUE | inspected 2026-12-03 |",
            "| 6 | [Surface](6-surface.md) | 2 SPEC | critiqued 2026-12-05 |",
            "",
            "## From each requirement to what was built",
            "",
            "| Requirement | Priority | Rests on | Steps | States | Specification | Checks |",
            "|---|---|---|---|---|---|---|",
            "| REQ-1: A person can pay without an account | must | BRIEF-1, FACT-1 | STEP-1, STEP-2 "
            "| STATE-1, STATE-2, STATE-3 | SPEC-1, SPEC-2 | none |",
            "| REQ-2: The total is visible before payment | should | FACT-2, FACT-4 | STEP-2 | STATE-3 | SPEC-2 | none |",
            "| REQ-3: The basket survives a closed tab | could | ASSUME-1, FACT-3 | none | none | none | none |",
            "",
            "## Still open",
            "",
            "- Beliefs not yet tested: ASSUME-1",
            "- Requirements that rest on beliefs only: none",
            "- Issues open: ISSUE-1 (severity 2)",
            "- Issues accepted and not fixed: none",
            "- Sections taken from an earlier record or not needed: none",
            "",
        ]))

    def test_requirements_follow_the_number_of_their_id_and_lists_hold_no_repeats(self) -> None:
        self.edit("3-define.md", REQ_1, REQ_1.replace("REQ-1", "REQ-10"))
        self.edit("4-structure.md", STEP_1, STEP_1.replace("| REQ-1 |", "| REQ-10 |"))
        self.edit("4-structure.md", STEP_2, STEP_2.replace("REQ-2, REQ-1", "REQ-10, REQ-2"))
        self.edit("3-define.md", "REQ-1, FACT-1 |", "REQ-10, FACT-1 |")
        self.files["8-qa.md"] = QA
        _, output = self.index()
        rows = [line for line in output.splitlines() if line.startswith("| REQ-")]
        self.assertEqual([row.split(":")[0] for row in rows], ["| REQ-2", "| REQ-3", "| REQ-10"])
        self.assertTrue(rows[2].endswith(
            "| STEP-1, STEP-2 | STATE-1, STATE-2, STATE-3 | SPEC-1, SPEC-2 | CHECK-1, CHECK-2 |"
        ), rows[2])

    def test_an_id_with_a_number_of_any_length_does_not_stop_the_index(self) -> None:
        long_id = "REQ-" + "7" * 5000
        self.edit("3-define.md", REQ_3, REQ_3.replace("REQ-3", long_id))
        status, output = self.index()
        self.assertEqual(status, 0)
        rows = [line for line in output.splitlines() if line.startswith("| REQ-")]
        self.assertEqual([row.split(":")[0] for row in rows], ["| REQ-1", "| REQ-2", "| " + long_id])

    def test_verdict_counts_the_problems(self) -> None:
        self.files["1-frame.md"] = self.files["1-frame.md"].replace("size: large\n", "")
        status, output = self.index()
        self.assertEqual(status, 1)
        self.assertIn(
            "Checked up to stage 6, size unknown: 1 problem. Run the check without `--index` to list them.",
            output.splitlines(),
        )
        self.reset()
        self.muted("#777777")
        _, data = self.check("--stage", "7")
        status, output = self.index("--stage", "7")
        self.assertEqual(status, 1)
        self.assertGreater(len(data["problems"]), 1)
        self.assertIn(
            "Checked up to stage 7, size large: %d problems. Run the check without `--index` to list them."
            % len(data["problems"]),
            output.splitlines(),
        )

    def test_a_file_without_items_holds_nothing_yet(self) -> None:
        self.files["8-qa.md"] = "# QA\n"
        _, output = self.index()
        self.assertIn("| 8 | [QA](8-qa.md) | nothing yet | |", output.splitlines())

    def test_values_from_the_record_cannot_break_the_page(self) -> None:
        _, untouched = self.index()
        self.edit("3-define.md", REQ_1, REQ_1.replace("pay without", "pay \\| without\x1b[2J"))
        _, output = self.index()
        self.assertIn(
            "| REQ-1: A person can pay \\| without\\x1b[2J an account | must |", output,
        )
        self.assertNotIn("\x1b", output)
        self.assertEqual(len(output.splitlines()), len(untouched.splitlines()))

    def test_json_and_index_together_are_a_usage_error(self) -> None:
        self.build()
        status, output, errors = run_script("--dir", str(self.record), "--repo", str(self.repo), "--json", "--index")
        self.assertEqual((status, output), (2, ""))
        self.assertIn("not allowed with", errors)

    def test_index_never_writes(self) -> None:
        self.muted("#777777")
        self.build()
        before = snapshot(self.base)
        status, output, _ = run_script("--dir", str(self.record), "--repo", str(self.repo), "--index")
        self.assertEqual(status, 1)
        self.assertTrue(output.startswith("# Design record: checkout\n"))
        self.assertEqual(snapshot(self.base), before)


class ExampleIndexTest(ExampleTestCase):
    def test_the_example_index_is_what_the_check_prints(self) -> None:
        status, output = run_main("--dir", str(self.record), "--repo", str(self.repo), "--index")
        self.assertEqual(status, 0)
        written = (EXAMPLE_REPO / EXAMPLE_RECORD / "README.md").read_text(encoding="utf-8")
        self.assertEqual(written[:-1] if written.endswith("\n") else written, output[:-1] if output.endswith("\n") else output)

    def test_a_readme_in_the_record_folder_is_not_read(self) -> None:
        readme = self.record / "README.md"
        original = readme.read_text(encoding="utf-8")
        readme.write_text("---\nsize: huge\n---\n\n| Id | Cites |\n|---|---|\n| REQ-99 | FACT-99 |\n", encoding="utf-8")
        with_readme = run_main("--dir", str(self.record), "--repo", str(self.repo), "--json")
        readme.write_text(original, encoding="utf-8")
        without_readme = run_main("--dir", str(self.record), "--repo", str(self.repo), "--json")
        self.assertEqual(with_readme, without_readme)
        self.assertEqual(with_readme[0], 0)

class ReferenceTest(RecordTestCase):
    REFS = table(
        "| Id | Reference | Where | Element | Take or avoid | What exactly |",
        "| REF-1 | The kiln controller | In the studio | type | take | Two big numbers |",
    )

    def test_a_reference_row_needs_its_element_and_verdict(self) -> None:
        self.files["1-frame.md"] += self.REFS.replace("| type | take |", "| mood | maybe |")
        line = self.line("1-frame.md", "REF-1 |")
        self.assert_problems([
            ("1-frame.md", line, 'REF-1 has Element "mood"'),
            ("1-frame.md", line, 'REF-1 has Take or avoid "maybe"'),
        ], "--stage", "1")

    def test_a_reference_belongs_in_the_frame(self) -> None:
        self.files["2-evidence.md"] += self.REFS
        self.assert_problems([("2-evidence.md", self.line("2-evidence.md", "REF-1 |"), "belongs in 1-frame.md")], "--stage", "2")

    def test_a_reference_row_passes(self) -> None:
        self.files["1-frame.md"] += self.REFS
        self.assert_passes("--stage", "1")


class LinkTest(RecordTestCase):
    def test_plain_citations_are_reported_and_the_link_writer_mends_them(self) -> None:
        self.linked = False
        status, data = self.check("--stage", "1")
        self.assertEqual(status, 1)
        self.assertTrue(all("--links" in problem["message"] for problem in data["problems"]), data["problems"])
        self.assertTrue(any("BRIEF-1 has no anchor" in problem["message"] for problem in data["problems"]))
        status, _ = run_main("--dir", str(self.record), "--repo", str(self.repo), "--links", "--stage", "1")
        self.assertEqual(status, 0)
        once = snapshot(self.record)
        run_main("--dir", str(self.record), "--repo", str(self.repo), "--links", "--stage", "1")
        self.assertEqual(snapshot(self.record), once)

    def test_written_links_point_at_the_defining_row(self) -> None:
        self.build()
        text = (self.record / "3-define.md").read_text(encoding="utf-8")
        self.assertIn('| <a id="req-1"></a>REQ-1 | A person can pay without an account | must | '
                      "[BRIEF-1](1-frame.md#brief-1), [FACT-1](2-evidence.md#fact-1) |", text)
        self.assertIn("[REQ-1](#req-1)", text)

    def test_a_link_to_the_wrong_row_is_reported(self) -> None:
        self.build()
        path = self.record / "3-define.md"
        path.write_text(path.read_text(encoding="utf-8").replace(
            "[BRIEF-1](1-frame.md#brief-1), [FACT-1]", "[BRIEF-1](1-frame.md#brief-2), [FACT-1]", 1), encoding="utf-8")
        status, output = run_main("--dir", str(self.record), "--repo", str(self.repo), "--json", "--stage", "3")
        problems = json.loads(output)["problems"]
        self.assertEqual([p["message"][:40] for p in problems], ["REQ-1 cites BRIEF-1 as plain text; every"])
        self.assertEqual(status, 1)


class UndefinedIdTest(RecordTestCase):
    def test_an_id_in_a_sentence_or_heading_must_be_defined(self) -> None:
        for text in ("\nThe guest path follows REQ-77.\n", "\n### UC-9 Pay later\n", "\n```mermaid\nflowchart LR\n  STEP-40 --> b\n```\n"):
            with self.subTest(text=text):
                self.reset()
                self.files["4-structure.md"] += text
                needle = [word for word in text.split() if "-" in word and word[0].isupper()][0].strip(".")
                self.assert_problems([("4-structure.md", self.line("4-structure.md", needle), "which is not defined")], "--stage", "4")

    def test_an_id_in_quoted_code_is_not_read(self) -> None:
        self.files["4-structure.md"] += "\n```\nREQ-77 in an old note\n```\n"
        self.assert_passes("--stage", "4")


class MockupTest(RecordTestCase):
    def test_a_screen_drawn_in_text_is_reported(self) -> None:
        for sketch in ("```text\n+-----+-----+\n| Pay | Back |\n```", "```\n┌──┐\n```", "```text\n| Next firings  |\n```"):
            with self.subTest(sketch=sketch):
                self.reset()
                self.files["4-structure.md"] += "\n" + sketch + "\n"
                line = self.line("4-structure.md", sketch.splitlines()[0]) if sketch.startswith("```text") else None
                status, data = self.check("--stage", "4")
                found = [p for p in data["problems"] if "draws a screen in text" in p["message"]]
                self.assertEqual(len(found), 1, data["problems"])
                if line is not None:
                    self.assertEqual(found[0]["line"], len(self.files["4-structure.md"].splitlines()) - len(sketch.splitlines()) + 1)

    def test_layout_proposals_link_an_html_page(self) -> None:
        self.edit("4-structure.md", SECTION_BODIES["Layout proposals"], "A puts the form first.")
        self.assert_problems([("4-structure.md", 0, '"Layout proposals" links no HTML page')], "--stage", "4")
        self.reset()
        self.edit("4-structure.md", "mockups/proposal-a.html", "mockups/missing.html")
        self.assert_problems([("4-structure.md", 0, '"mockups/missing.html" does not exist')], "--stage", "4")

    def test_every_state_names_its_mockup(self) -> None:
        cases = (
            (" mockups/review.html#state-3 |", " |", "STATE-3 has no Mockup"),
            ("mockups/review.html#state-3", "mockups/gone.html#state-3", '"mockups/gone.html" does not exist'),
            ("mockups/review.html#state-3", "shots/review.png", "is not an .html file"),
        )
        for old, new, fragment in cases:
            with self.subTest(new=new):
                self.reset()
                self.edit("5-skeleton.md", STATE_3, STATE_3.replace(old, new))
                self.assert_problems([("5-skeleton.md", self.line("5-skeleton.md", "STATE-3 |"), fragment)], "--stage", "6")

    def test_a_skeleton_draws_no_screen_yet(self) -> None:
        self.edit("5-skeleton.md", STATE_3, STATE_3.replace(" mockups/review.html#state-3 |", " |"))
        self.assert_passes("--stage", "5")

    def test_the_mockup_holds_the_state(self) -> None:
        self.edit("5-skeleton.md", STATE_2, STATE_2.replace("address-form.html#state-2", "review.html"))
        self.assert_problems([("5-skeleton.md", self.line("5-skeleton.md", "STATE-2 |"), 'holds no element with id="state-2"')], "--stage", "6")


class ScreenTableTest(RecordTestCase):
    ROW = "| 1 | The first field | REQ-1 | Errors by their field | A wizard | 5 of 5 finish |"

    def screens(self) -> str:
        return SECTION_BODIES["Screens"]

    def test_the_record_passes(self) -> None:
        self.assert_passes("--stage", "6")

    def test_every_screen_of_the_states_is_drawn(self) -> None:
        self.edit("6-surface.md", "### Review", "### Basket")
        self.assert_problems([
            ("6-surface.md", 0, '"Screens" has no "### Review"'),
        ], "--stage", "6")

    def test_a_screen_links_one_page_that_exists(self) -> None:
        self.edit("6-surface.md", "[The page](mockups/review.html)", "[The page](mockups/gone.html)")
        self.assert_problems([("6-surface.md", 0, '"mockups/gone.html" does not exist')], "--stage", "6")
        self.reset()
        self.edit("6-surface.md", "[The page](mockups/review.html)", "The page")
        self.assert_problems([("6-surface.md", 0, "links 0 HTML pages")], "--stage", "6")

    def test_rows_match_the_marks_on_the_page(self) -> None:
        self.mockups["review.html"] = MOCKUPS["review.html"].replace(
            'data-mark="1"', 'data-mark="2"')
        self.assert_problems([
            ("6-surface.md", 0, 'the page has no element with data-mark="1"'),
            ("6-surface.md", 0, "the page marks 2, which the table has no row for"),
        ], "--stage", "6")

    def test_rows_are_numbered_in_order(self) -> None:
        text = self.files["6-surface.md"]
        at = text.index("### Review")
        self.files["6-surface.md"] = text[:at] + text[at:].replace(self.ROW, self.ROW.replace("| 1 |", "| 3 |"), 1)
        self.assert_problems([
            ("6-surface.md", 0, "numbers its rows 3; number them 1 to 1"),
            ("6-surface.md", 0, 'the page has no element with data-mark="3"'),
            ("6-surface.md", 0, "the page marks 1, which the table has no row for"),
        ], "--stage", "6")

    def test_a_row_is_justified_in_every_column(self) -> None:
        text = self.files["6-surface.md"]
        at = text.index("### Review")
        self.files["6-surface.md"] = text[:at] + text[at:].replace(
            self.ROW, "| 1 | The first field | the owner liked it | Errors by their field | | 5 of 5 finish |", 1)
        self.assert_problems([
            ("6-surface.md", 0, 'row "1" leaves Rejected empty'),
            ("6-surface.md", 0, 'row "1" names no item in Evidence'),
        ], "--stage", "6")

    def test_a_table_needs_its_columns(self) -> None:
        text = self.files["6-surface.md"]
        at = text.index("### Review")
        self.files["6-surface.md"] = text[:at] + text[at:].replace("| Principle | Rejected |", "| Rejected |", 1).replace(
            "| Errors by their field | A wizard |", "| A wizard |", 1)
        self.assert_problems([("6-surface.md", 0, "the table lacks the column Principle")], "--stage", "6")


class JourneyTest(RecordTestCase):
    def test_a_long_journey_label_is_reported(self) -> None:
        self.files["2-evidence.md"] += "\n```mermaid\njourney\n  title A day\n  section Morning\n    Walk to the desk and ask about room: 2: Member\n    Ask: 3: Member\n```\n"
        self.assert_problems([("2-evidence.md", self.line("2-evidence.md", "Walk to the desk"), "has 35 characters")], "--stage", "2")

    def test_a_long_section_is_reported_and_a_title_is_not(self) -> None:
        self.files["2-evidence.md"] += "\n```mermaid\njourney\n  title A title that is long enough to wrap\n  section A section name far too long here\n    Ask: 3: Member\n```\n"
        self.assert_problems([("2-evidence.md", self.line("2-evidence.md", "section A section"), "labels longer than 24 overlap")], "--stage", "2")


class TechnologyTest(RecordTestCase):
    def test_a_technology_outside_a_fact_or_limit_is_reported(self) -> None:
        self.files["4-structure.md"] += "\nThe board reads from Supabase and runs on Vercel.\n"
        self.assert_problems([("4-structure.md", self.line("4-structure.md", "Supabase"), "names Supabase and Vercel")], "--stage", "4")

    def test_a_fact_or_a_limit_may_name_one(self) -> None:
        self.add_row("2-evidence.md", FACT_3, "| FACT-5 | The shop runs on Postgres | repo | `src/checkout/form.py:2` |")
        self.add_row("1-frame.md", "| BRIEF-4 | Shoppers who buy once or twice a year | people |", "| BRIEF-5 | It stays on Django | limit |")
        status, data = self.check("--stage", "2")
        self.assertFalse([p for p in data["problems"] if "names" in p["message"] and "technology" in p["message"]], data["problems"])


class KitTest(RecordTestCase):
    COMPONENTS = "\n## Components\n\n| Component | From | States | Used for |\n|---|---|---|---|\n| `Button` | library | default, disabled | Pay |\n"

    def test_the_kit_must_exist(self) -> None:
        self.kit.unlink()
        self.build()
        status, output = run_main("--dir", str(self.record), "--repo", str(self.repo), "--json", "--stage", "6")
        self.assertIn("docs/design/kit.html does not exist", output)
        self.assertEqual(status, 1)

    def test_every_component_and_state_of_design_md_is_in_the_kit(self) -> None:
        write(self.product_design, self.product_design.read_text(encoding="utf-8") + self.COMPONENTS)
        self.assert_problems([("6-surface.md", 0, 'the component "Button" in docs/design/kit.html does not show disabled')])
        write(self.product_design, self.product_design.read_text(encoding="utf-8").replace("`Button`", "Stepper"))
        self.assert_problems([("6-surface.md", 0, 'the component "Stepper" of DESIGN.md is not in docs/design/kit.html')])
        write(self.kit, KIT.replace('data-state="default">Pay</button>', 'data-state="default">Pay</button><button data-state="disabled" disabled>Pay</button>'))
        write(self.product_design, self.product_design.read_text(encoding="utf-8").replace("Stepper", "`Button`"))
        self.assert_passes()


class EntryTest(RecordTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.files["7-handoff.md"] = HANDOFF

    def test_the_record_has_an_entry_for_the_build(self) -> None:
        self.assert_passes("--stage", "7")
        self.entry = None
        self.assert_problems([("AGENTS.md", 0, "the record has no AGENTS.md")], "--stage", "7")

    def test_the_entry_links_the_brief_the_index_and_the_look(self) -> None:
        self.entry = "# Agents\n\nRead [the brief](7-handoff.md) and [the plan](plan.md).\n"
        self.assert_problems([
            ("AGENTS.md", 0, "AGENTS.md does not link README.md"),
            ("AGENTS.md", 0, "AGENTS.md does not link ../DESIGN.md"),
            ("AGENTS.md", 3, 'the link to "plan.md" leads nowhere'),
        ], "--stage", "7")


class SectionCoverageTest(RecordTestCase):
    def test_handoff_measures_every_outcome_and_covers_every_open_belief(self) -> None:
        self.files["7-handoff.md"] = HANDOFF.replace("measure BRIEF-1", "measure the outcome").replace("tests ASSUME-1", "tests it")
        self.assert_problems([
            ("7-handoff.md", 0, '"Success metrics" does not name BRIEF-1'),
            ("7-handoff.md", 0, '"Validation plan" or "Open design questions" does not name ASSUME-1'),
        ], "--stage", "7")


if __name__ == "__main__":
    unittest.main()
