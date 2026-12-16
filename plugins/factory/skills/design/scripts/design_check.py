#!/usr/bin/env python3
"""Check a design record for orphans, missing coverage and low colour contrast.

Usage: design_check.py --dir PATH [--stage N] [--repo PATH] [--json | --index | --links]

--dir is the design record folder, one Markdown file per stage: 1-frame.md,
2-evidence.md, 3-define.md, 4-structure.md, 5-skeleton.md, 6-surface.md,
7-handoff.md and 8-qa.md. --stage (1 to 8) checks the record as if it must be complete up to
that stage; the default is the highest stage whose file exists. Every file
from 1 to that stage must exist. A file above it that exists is still parsed
and its items are checked. --repo is the repository root; the default is the
nearest parent of --dir that contains .git, else the current directory.

The script writes only with --links, and makes no network call. --links first
rewrites the stage files: every item row gets an anchor, <a id="req-1"></a>, in
its first cell, and every id of a defined item that the record names outside
code, comments and existing links becomes a link to that row, such as
[REQ-1](3-define.md#req-1), or [REQ-1](#req-1) in its own file. An id wrapped
in code marks alone is unwrapped first. Run twice, it changes nothing. Then
it checks as without the option. Exit status: 0 with no
problem, 1 with problems, 2 for a usage error or a folder that does not exist.
Without --json or --index it prints one `<file>:<line>: <message>` line per problem (file
relative to --dir, line 0 when there is no line) and then a short summary.
With --json it prints one object: {"stage", "size", "problems": [{"file",
"line", "message"}], "summary"}. The summary holds stage, size, items (the
number of items of each kind), decisions (the number of DECISION items of each
type), direction (new, inherited or null), open_assumptions,
unvalidated_requirements (requirements that cite assumptions only),
open_issues and accepted_issues (id and severity of each),
sections_not_written, and screens: each
screen a STEP names, with the number of different must REQ items that the
steps on it cite, most first, then in the order of each screen's first STEP. Every value taken from the record or the token
file is printed with its control and other non-printable characters escaped,
so it cannot add lines to the text output.

With --index it prints one Markdown page instead of the report, with the same
exit status: the verdict, a table of the stage files that exist with the
number of items of each kind and the dates of their front matter, a table
that follows each REQ, by its Requirement cell and Priority, to the STEP items
that cite it, the STATE items that cite those, the SPEC items that cite those
and the CHECK items that cite those, and the open lists of the summary. A `|`
in a cell is written as `\\|`. Only the stage files are read, so the page can
be kept as README.md in the record folder.

1-frame.md starts with a `---` block of `key: value` lines that holds size:
medium, large or xlarge, and confirmed: the date of the owner's yes to the
frame, as YYYY-MM-DD. 3-define.md starts with one that holds confirmed, the
date of the owner's yes to the requirements. 5-skeleton.md starts with one
that holds inspected, the date a subagent in a fresh context inspected the
skeleton. 6-surface.md starts with one that holds direction: new or
inherited, and with direction new, critiqued: the date the critic looked at
the rendered directions. It may name its token file there with tokens: a
path relative to the repository root. The default is design.tokens.json in
the record folder. 8-qa.md starts with one that holds critiqued, the date
the critic looked at the built screens.

An item is a table row whose first cell is an id, PREFIX-number. Column names
ignore case; Cites, Class, Source, Priority, Test, Severity, Status, Screen,
Kind, Result, Evidence, Type, By, Rejected and Shows are read in item tables,
Screen, Not needed and Reason in the Not needed table, Text, Background and
Use in the contrast table, and Direction, Layout idea, Type, Colour, Bold
element and Shot in the directions table. Cites holds ids separated by
commas or spaces. Emphasis and code marks around an id or a value are ignored,
and a cell that holds only dashes counts as empty. Every cell of an item row
must hold something, except Cites, whose rules are below; a cell missing at
the end of the row counts as empty. Rows inside fenced code, inside comment
blocks and inside block quotes are not read, and `\\|` does not split a cell.
A fully blank row is skipped.

  BRIEF     1-frame.md                   must cite nothing; Kind
  REF       1-frame.md                   must cite nothing; Where, Element,
                                         Take or avoid
  FACT      2-evidence.md                must cite nothing; Class, Source
  ASSUME    2-evidence.md                must cite nothing; Test, and Status
                                         if its table has the column
  REQ       3-define.md                  BRIEF, FACT or ASSUME; Priority
  UC        3-define.md                  REQ, also of its own file
  STEP      4-structure.md               REQ; Screen
  STATE     5-skeleton.md                STEP; Screen, Kind
  SPEC      6-surface.md                 STATE
  CHECK     8-qa.md                      SPEC; Result, Evidence
  DECISION  3-define.md to 7-handoff.md  any other item; Type, By, Rejected
  ISSUE     5-skeleton.md, 6-surface.md  STATE, STEP or SPEC, or in 8-qa.md a
            and 8-qa.md                  CHECK; Severity, Status

Each row gives the prefix, the files where it may be defined, the kinds of
which it must cite at least one, and its required cells.

A REF Element is whole, layout, type, colour, imagery, motion, density,
words, navigation or components, and its Take or avoid is take or avoid. A
From stage 6 a STATE also needs Mockup. A BRIEF Kind is problem, people, outcome, limit or out-of-scope. Class is
users, data, owner, desk, repo or synthetic. Priority is must, should, could
or out. An ASSUME status is open, confirmed or refuted; an ISSUE status is
open, fixed or accepted, and its severity is 0 to 4. A STATE Kind is default,
loading, empty, error, partial, success, offline, no-access or first-use.
Result is pass, fail or not-run. Type is what a decision rests on:
evidence, direction (a choice of taste), constraint or assumption. By is owner
or agent.

STATE rows whose Screen differs only in case or spacing belong to one screen.
In 5-skeleton.md, a row of a table with the columns Screen, Not needed and
Reason says that the screen does not need the Kind under Not needed, and why.
A row with nothing under Not needed and Reason is skipped.

Problems reported:
- a missing stage file, and a missing or invalid size;
- a confirmed in 1-frame.md, from stage 3 one in 3-define.md, from stage 5
  an inspected in 5-skeleton.md, from stage 6 with direction new a critiqued
  in 6-surface.md, and from stage 8 a critiqued in 8-qa.md, that is missing,
  empty or not a real calendar date written YYYY-MM-DD. With direction
  inherited, missing or invalid, the critiqued of 6-surface.md is not read;
- a 1-frame.md without a BRIEF of each of the kinds problem, people and
  outcome;
- a file at or below the stage without an item of each kind its stage
  produces: BRIEF, FACT, REQ and UC, STEP, STATE, SPEC, none for stage 7,
  and CHECK, in stage order;
- in a file at or below the stage, a section of that stage that is missing
  or stands before a section that comes earlier in the list below. A section
  is a heading of level two, compared without case. It holds a line
  "Rests on:" that names at least one item id, each defined in the record and
  not in a later stage file; a section marked * also holds a fenced block
  that opens with ```mermaid and has at least two lines, and any other holds
  some text, a fenced block or a table row with a filled cell. In place of all that a section may hold a
  line "Same as:" that starts with a file relative to the record folder or
  the repository root, such as the page of an earlier record, or a line
  "Not needed:" with a reason, and then nothing else. A heading of the list
  that stands twice is a problem. The summary lists both under
  sections_not_written, and the index page repeats the list;
- in a table with an Id or Cites column, a row that is not blank and whose
  first cell is not an id of a known prefix; an item in a file that does not
  allow its prefix; an id defined twice; an item row with more cells than its
  table has columns; a code fence or comment block left open;
- a line whose first cell holds an id of a known prefix, or a line that starts
  with a pipe, that no table reads, such as a row after a blank line, a
  comment or a heading, or a row followed by a row of dashes, which the header
  of a table that follows another with no blank line also is;
- a missing or invalid required cell, and an empty cell in an item row;
- a Cites entry that is not an id or is not defined; an item that cites none
  of the kinds it must cite; a citation of a later stage file, unless a
  DECISION cites an ISSUE, and of the item's own file unless the item is a
  DECISION or an ISSUE;
- a desk FACT whose Source holds no http:// or https:// URL, and a repo FACT
  whose Source does not start with a path that exists under the repository
  root (backticks and a trailing :line are dropped). Once 8-qa.md exists, the
  path only has to stay under the repository root, since the build may move
  files after the facts were written;
- while 8-qa.md does not exist, a repo FACT whose path ends in :N or :N-M and
  names a file, where a line named is below 1 or beyond the file's last line.
  The file is opened only once it is known to be inside the repository root,
  and a file larger than 5 MB is not read, so its line is not checked;
- a users or data FACT whose Source holds the word model in any case, a
  synthetic FACT whose Source is not model in any case, and the fourth and
  each later synthetic FACT of the record;
- a CHECK whose Evidence does not start with a file relative to the record
  folder or the repository root, or with an https:// URL, and a CHECK whose
  Evidence names a further path, a word that holds a / and no ://, that is not
  such a file. Words are split at spaces and commas, and backticks, a trailing
  :line and surrounding brackets, quotes and punctuation are dropped. A folder
  is not evidence, and a path may not be absolute or leave both folders;
- a REQ whose citations are all synthetic FACT items;
- from stage 3 a must REQ that cites an ASSUME but no BRIEF and no FACT that
  is not synthetic, unless a DECISION of type assumption whose By is owner
  cites it;
- from stage 4 a STEP whose cited REQ items are all of priority out;
- a SPEC row that holds a literal colour: # and 3, 4, 6 or 8 hex digits as a
  word, or rgb(, rgba(, hsl(, hsla(, oklch( or oklab( in any case;
- a STATE whose Shows holds lorem in any case, or the word TODO or TBD;
- an evidence DECISION that cites no FACT or ISSUE, or none but synthetic FACT
  items; an assumption DECISION that cites no ASSUME; a constraint DECISION
  that cites no BRIEF of kind limit and no FACT that is not synthetic; a
  direction DECISION whose By is agent;
- from stage 3 an outcome BRIEF that no REQ cites, from stage 4 a must or
  should REQ that no STEP cites, from stage 5 a STEP that no STATE cites, from
  stage 6 a STATE that no SPEC cites, from stage 8 a SPEC that no CHECK cites;
- from stage 4 a large or xlarge record without a DECISION in
  4-structure.md, the choice between two structures;
- from stage 5 a STEP whose Screen no STATE has;
- from stage 5 a screen that has, for one of the kinds default, loading, empty
  and error, neither a STATE nor a Not needed row with a Reason, and a Not
  needed row that names a screen no STATE has or an unknown kind;
- an ISSUE of severity 3 or 4 in a file at or below the stage that is open,
  or that is accepted while no DECISION whose By is owner cites it;
- from stage 6 a missing or invalid direction, direction new without a
  DECISION of type direction in 6-surface.md, and, for either direction, a
  docs/design/DESIGN.md under the repository root that is missing or holds no
  text outside HTML comments under its ## Direction heading;
- from stage 6 with direction new: 6-surface.md without a table that has the
  directions columns, fewer than two rows in it that are not blank, a blank
  cell in those columns, two rows with the same Layout idea, Type or Colour
  (compared as screens are), and a Shot that names no path or a path that is
  not a file, by the rules for further paths in Evidence. With direction
  inherited the table is not read;
- from stage 6: no table in 6-surface.md with Text and Background columns, a
  token file that is missing or is not a JSON object, a token that is missing,
  is a group, is an alias cycle or is not a colour, a pair whose contrast
  cannot be computed, and a pair whose WCAG 2 contrast ratio is below 4.5 (Use
  text, the default) or 3 (Use large-text or ui). The ratio is cut to two
  decimals, never rounded up. Exit 0 from stage 6 means that every pair was
  computed and meets its ratio;
- from stage 8 a CHECK whose Result is fail or not-run;
- an item row without its anchor, and a citation in a Cites cell or a Rests on
  line that is not a link to the anchor of the row it names;
- an id of a known prefix that is not defined, wherever a stage file names it
  outside comments and code that is not Mermaid: a sentence, a heading, a
  diagram or a table cell. Cites cells and Rests on lines report their own;
- a fenced block with no language or text, txt, ascii, plain or plaintext
  that holds box-drawing characters or a line that starts with +---, or, in
  one with a named text language, a line that starts and ends with a pipe: a
  screen drawn in characters, which belongs in an HTML mockup;
- a task or section label of a Mermaid journey longer than 24 characters;
- a line in stage files 1 to 7 that names a framework, host, database or
  vendor from a fixed list, unless it is the row of a FACT or REF item or of
  a BRIEF of kind limit or out-of-scope;
- from stage 3 a must or should REQ that no UC cites, when any UC exists;
- from stage 6 a STATE whose Mockup is empty, is not an .html file inside the
  record folder, or holds no element whose id is the state's id in lower case;
- from stage 6 a screen of the STATE rows without its "### <screen>" heading
  under "Screens"; under such a heading, a count of linked .html pages other
  than one, a missing table with the columns #, Element, Evidence, Principle,
  Rejected and Test, an empty cell, an Evidence cell that names no item, rows
  not numbered 1 to n, and a number without an element data-mark="n" on the
  page or a data-mark without its row;
- from stage 4 a written "Layout proposals", and from stage 6 a written
  "Tuning", that links no .html file, or links one that is not a file inside
  the record folder;
- a written section that does not name, anywhere in it, each id it must
  answer: from stage 3 "Use case specifications" and from stage 4 "Activity
  diagrams" every UC whose Release is 1; from stage 6 with direction new
  "Visual research" every REF; from stage 7 "Success metrics" every outcome
  BRIEF, and "Validation plan" with "Open design questions" every ASSUME that
  is not confirmed or refuted;
- from stage 6 a docs/design/kit.html that is missing, and a component of the
  Components table of docs/design/DESIGN.md (a table with Component and
  States columns) that has no element with data-component set to its name in
  the kit, or a state of its States cell, split at commas, semicolons and
  "and", without an element with data-state inside it;
- from stage 7 an AGENTS.md in the record folder that is missing, that does
  not link README.md, 7-handoff.md and ../DESIGN.md, or whose relative link
  leads nowhere;
- an image in the record folder (.png, .jpg, .jpeg, .gif, .webp or .avif)
  whose file name holds a space, whose bytes are those of another image there,
  or whose file name no page names: no .md, .html, .css or .js file in the
  record folder or directly in the folder above it. Each is the leftover of a
  second save of a screenshot, or a picture nothing shows.

A path is inside a folder when its real path is, so a link that leads out of
the record folder or the repository root is refused: for a stage file, the
token file, docs/design/DESIGN.md and every path a cell names.

Token values follow `{dot.path}` aliases. Colours read: #rgb, #rgba, #rrggbb,
#rrggbbaa, rgb() and rgba(), hsl() and hsla(), oklch(), and the Design Tokens
object form with colorSpace srgb, oklch or oklab, in any case. Its srgb
components and its alpha are numbers from 0 to 1, and an oklch chroma is not
negative. Another colorSpace is read from its hex member. A colour without
one, another CSS colour function, a number out of range and a background with
alpha below 1 are problems. Text with alpha below 1 is composited over its
background in sRGB first.

The sections, in order; * marks a diagram:

  1-frame.md      Mind map*, System context*, Problem tree*, Stakeholder
                  map*, Current and proposed routine*, How might we,
                  References
  2-evidence.md   Personas, Empathy map, A day in the calendar*, Journey
                  as-is and to-be*
  3-define.md     Roles and scope, Actors, Use case diagram*, Release
                  timeline*, Use case specifications
  4-structure.md  Activity diagrams*, Process as-is and to-be*, Domain and
                  data model*, State machines*, Sequence diagrams*,
                  Design principles, Sitemap*, Screen flow*, Navigation
                  rules, Layout proposals, Decision matrix, Order of
                  content
  5-skeleton.md   Prioritisation, System states
  6-surface.md    Visual research, Tuning, Design system, Screens,
                  Accessibility checklist
  7-handoff.md    Existing and proposed, Open design questions, Validation
                  plan, Success metrics, Gaps and conflicts, Brief for the
                  build

Tests call two pure functions: contrast_ratio(text, background), which takes
two colour values as a token file holds them, and format_ratio(ratio).
"""
from __future__ import annotations

import argparse
import bisect
import colorsys
import datetime
import hashlib
import itertools
import json
import math
import os
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from typing import Any, Callable, Dict, List, NamedTuple, Optional, Sequence, Set, Tuple

STAGE_FILES: Dict[int, str] = {
    1: "1-frame.md",
    2: "2-evidence.md",
    3: "3-define.md",
    4: "4-structure.md",
    5: "5-skeleton.md",
    6: "6-surface.md",
    7: "7-handoff.md",
    8: "8-qa.md",
}
STAGE_TITLES: Dict[int, str] = {
    1: "Frame", 2: "Evidence", 3: "Define", 4: "Structure", 5: "Skeleton", 6: "Surface", 7: "Handoff", 8: "QA",
}
SIZES = ("medium", "large", "xlarge")
SIZES_THAT_NEED_A_DECISION = ("large", "xlarge")
DIRECTIONS = ("new", "inherited")
DECISION_STAGE = 4
SCREEN_STAGE = 5
DIRECTION_STAGE = 6
CONTRAST_STAGE = 6
RESULT_STAGE = 8
ASSUMED_MUST_STAGE = 3
OUT_STEP_STAGE = 4
DEFAULT_TOKEN_FILE = "design.tokens.json"
PRODUCT_DESIGN_FILE = "docs/design/DESIGN.md"
PRODUCT_KIT_FILE = "docs/design/kit.html"
ENTRY_FILE = "AGENTS.md"
ENTRY_STAGE = 7
KIT_STAGE = 6
LONGEST_JOURNEY_LABEL = 24
ENTRY_LINKS = ("README.md", "7-handoff.md", "../DESIGN.md")

PREFIXES = ("BRIEF", "REF", "FACT", "ASSUME", "REQ", "UC", "STEP", "STATE", "SPEC", "CHECK", "DECISION", "ISSUE")


class DatedStep(NamedTuple):
    stage: int
    key: str
    missing: str
    after: str
    day: str
    direction: Optional[str]


DATED_STEPS = (
    DatedStep(1, "confirmed", "the owner has not confirmed the frame", "after their yes, write its date",
              "the day of the owner's yes", None),
    DatedStep(3, "confirmed", "the owner has not agreed to the requirements", "after their yes, write its date",
              "the day of the owner's yes", None),
    DatedStep(5, "inspected", "the skeleton has not been inspected",
              "after a subagent in a fresh context has inspected it, write the date", "the day of the inspection", None),
    DatedStep(6, "critiqued", "the directions have not been shown to the critic",
              "after the critic has looked at the rendered directions, write the date", "the day of the critique", "new"),
    DatedStep(8, "critiqued", "the built screens have not been shown to the critic",
              "after the critic has looked at them, write the date", "the day of the critique", None),
)


class Kind(NamedTuple):
    stages: Tuple[int, ...]
    must_cite: Tuple[str, ...]
    must_cite_label: str


KINDS: Dict[str, Kind] = {
    "BRIEF": Kind((1,), (), ""),
    "REF": Kind((1,), (), ""),
    "FACT": Kind((2,), (), ""),
    "ASSUME": Kind((2,), (), ""),
    "REQ": Kind((3,), ("BRIEF", "FACT", "ASSUME"), "BRIEF, FACT or ASSUME"),
    "UC": Kind((3,), ("REQ",), "REQ"),
    "STEP": Kind((4,), ("REQ",), "REQ"),
    "STATE": Kind((5,), ("STEP",), "STEP"),
    "SPEC": Kind((6,), ("STATE",), "STATE"),
    "CHECK": Kind((8,), ("SPEC",), "SPEC"),
    "DECISION": Kind((3, 4, 5, 6, 7), PREFIXES, "other item"),
    "ISSUE": Kind((5, 6, 8), ("STATE", "STEP", "SPEC", "CHECK"), "STATE, STEP or SPEC, or in 8-qa.md a CHECK"),
}
KINDS_THAT_CITE_THEIR_OWN_FILE = ("DECISION", "ISSUE", "UC")
LATER_CITATIONS = (("DECISION", "ISSUE"),)
PRODUCED: Dict[int, Tuple[str, ...]] = {
    1: ("BRIEF",), 2: ("FACT",), 3: ("REQ", "UC"), 4: ("STEP",), 5: ("STATE",), 6: ("SPEC",), 7: (), 8: ("CHECK",),
}
COVERAGE = (
    ("BRIEF", "REQ", 3, "outcome BRIEF"),
    ("REQ", "UC", 3, "must and should REQ"),
    ("REQ", "STEP", 4, "must and should REQ"),
    ("STEP", "STATE", 5, "STEP"),
    ("STATE", "SPEC", 6, "STATE"),
    ("SPEC", "CHECK", 8, "SPEC"),
)



class Artifact(NamedTuple):
    stage: int
    heading: str
    diagram: bool


def _sections(stage: int, *names: str) -> Tuple[Artifact, ...]:
    return tuple(Artifact(stage, name.rstrip("*"), name.endswith("*")) for name in names)


ARTIFACTS: Tuple[Artifact, ...] = (
    _sections(1, "Mind map*", "System context*", "Problem tree*", "Stakeholder map*",
              "Current and proposed routine*", "How might we", "References")
    + _sections(2, "Personas", "Empathy map", "A day in the calendar*", "Journey as-is and to-be*")
    + _sections(3, "Roles and scope", "Actors", "Use case diagram*", "Release timeline*", "Use case specifications")
    + _sections(4, "Activity diagrams*", "Process as-is and to-be*", "Domain and data model*", "State machines*",
                "Sequence diagrams*", "Design principles", "Sitemap*", "Screen flow*", "Navigation rules",
                "Layout proposals", "Decision matrix", "Order of content")
    + _sections(5, "Prioritisation", "System states")
    + _sections(6, "Visual research", "Tuning", "Design system", "Screens", "Accessibility checklist")
    + _sections(7, "Existing and proposed", "Open design questions", "Validation plan", "Success metrics",
                "Gaps and conflicts", "Brief for the build")
)
HEADING = re.compile(r"^##\s+(.*?)\s*#*\s*$")
SECTION_LINE = re.compile(r"^\s*(rests on|same as|not needed)\s*:(.*)$", re.IGNORECASE)
DIAGRAM_FENCE = "mermaid"

ITEM_COLUMNS = (
    "cites", "class", "source", "priority", "test", "severity", "status",
    "type", "by", "screen", "kind", "result", "evidence", "rejected", "shows", "requirement",
    "where", "element", "take or avoid", "mockup", "release",
)
REF_ELEMENTS = (
    "whole", "layout", "type", "colour", "imagery", "motion", "density", "words", "navigation", "components",
)
REF_VERDICTS = ("take", "avoid")
BRIEF_KINDS = ("problem", "people", "outcome", "limit", "out-of-scope")
FRAME_KINDS = ("problem", "people", "outcome")
FACT_CLASSES = ("users", "data", "owner", "desk", "repo", "synthetic")
OBSERVED_CLASSES = ("users", "data")
SYNTHETIC_SOURCE = "model"
MOST_SYNTHETIC_FACTS = 3
LARGEST_LINE_CHECKED_FILE = 5 * 1024 * 1024
MOST_LINE_DIGITS = 9
PRIORITIES = ("must", "should", "could", "out")
PRIORITIES_THAT_NEED_A_STEP = ("must", "should")
ASSUME_STATUSES = ("open", "confirmed", "refuted")
SETTLED_ASSUME_STATUSES = ("confirmed", "refuted")
ISSUE_STATUSES = ("open", "fixed", "accepted")
SEVERITIES = ("0", "1", "2", "3", "4")
BLOCKING_SEVERITIES = (3, 4)
DECISION_TYPES = ("evidence", "direction", "constraint", "assumption")
DECIDERS = ("owner", "agent")
GROUNDS: Dict[str, Tuple[str, ...]] = {"evidence": ("FACT", "ISSUE"), "assumption": ("ASSUME",)}
STATE_KINDS = ("default", "loading", "empty", "error", "partial", "success", "offline", "no-access", "first-use")
REQUIRED_STATE_KINDS = ("default", "loading", "empty", "error")
NOT_NEEDED_COLUMNS = ("screen", "not needed", "reason")
RESULTS = ("pass", "fail", "not-run")
BLOCKING_RESULTS = ("fail", "not-run")
CHOICE_CELLS: Dict[str, Tuple[Tuple[str, Tuple[str, ...], bool], ...]] = {
    "BRIEF": (("kind", BRIEF_KINDS, True),),
    "REF": (("element", REF_ELEMENTS, True), ("take or avoid", REF_VERDICTS, True)),
    "FACT": (("class", FACT_CLASSES, True),),
    "ASSUME": (("status", ASSUME_STATUSES, False),),
    "REQ": (("priority", PRIORITIES, True),),
    "STATE": (("kind", STATE_KINDS, True),),
    "CHECK": (("result", RESULTS, True),),
    "DECISION": (("type", DECISION_TYPES, True), ("by", DECIDERS, True)),
    "ISSUE": (("severity", SEVERITIES, True), ("status", ISSUE_STATUSES, True)),
}
TEXT_CELLS: Dict[str, Tuple[Tuple[str, str], ...]] = {
    "REF": (("where", "say where it can be seen: its URL, or where the owner keeps it"),),
    "FACT": (("source", "say where the fact was observed"),),
    "ASSUME": (("test", "say how the assumption will be tested"),),
    "STEP": (("screen", "name the screen the step happens on"),),
    "STATE": (("screen", "name the screen that the state belongs to"),),
    "CHECK": (("evidence", "start with the path of the screenshot or test, or with an https:// URL"),),
    "DECISION": (("rejected", "name the alternative that lost and why it lost"),),
}
LATE_CELLS: Dict[str, Tuple[Tuple[str, int, str], ...]] = {
    "STATE": (("mockup", 6, "give the screen's HTML mockup, drawn in stage 6, as mockups/<screen>.html#<state id>"),),
}
SCREEN_TABLE_COLUMNS = ("#", "Element", "Evidence", "Principle", "Rejected", "Test")
MARK = re.compile(r"\bdata-mark\s*=\s*[\"']?(\d+)")
DIRECTION_COLUMNS = ("Direction", "Layout idea", "Type", "Colour", "Bold element", "Shot")
DISTINCT_DIRECTION_COLUMNS = ("Layout idea", "Type", "Colour")
THRESHOLDS: Dict[str, float] = {"text": 4.5, "large-text": 3.0, "ui": 3.0}
DEFAULT_USE = "text"
EPSILON = 1e-9

FRONT_KEY = re.compile(r"^([A-Za-z0-9_-]+)\s*:\s*(.*)$")
LINE_BREAK = re.compile(r"\r\n|\r|\n")
FENCE = re.compile(r"^\s*(`{3,}|~{3,})(.*)$")
UNESCAPED_PIPE = re.compile(r"(?<!\\)\|")
DELIMITER_CELL = re.compile(r":?-+:?")
ID = re.compile(r"([A-Za-z][A-Za-z0-9]*)-(\d+)")
ANY_ID = re.compile(r"(?<![\w#/-])([A-Z][A-Z0-9]*)-(\d+)(?![\w-])")
ANCHOR = re.compile(r"<a\s+id=\"([^\"]*)\"\s*>\s*</a>", re.IGNORECASE)
LINK = re.compile(r"(!?)\[([^\]\n]*)\]\(([^)\s]*)\)")
BOX_DRAWING = re.compile(r"[\u2500-\u257f]|^\s*\+[-=+]{3,}")
TEXT_ART_FENCES = ("", "text", "txt", "ascii", "plain", "plaintext")
PIPE_BOX = re.compile(r"^\s*\|.*\|\s*$")
JOURNEY_TASK = re.compile(r"^\s*([^:]+?)\s*:\s*\d+\s*(?::.*)?$")
DATA_ATTRIBUTE = re.compile(r"data-(component|state)\s*=\s*[\"']([^\"']*)[\"']", re.IGNORECASE)
TECHNOLOGY = re.compile(
    r"\b(?:Vercel|Netlify|Supabase|Firebase|PostgreSQL|Postgres|MySQL|MongoDB|Redis|Kubernetes|Docker|AWS|"
    r"Google Cloud|GCP|Azure|Heroku|Cloudflare|Next\.js|Nuxt|Remix|TanStack|React|Vue|Svelte|Angular|Django|"
    r"Rails|Laravel|Express\.js|Prisma|Drizzle|GraphQL|tRPC)\b"
)
LIST_SEPARATOR = re.compile(r"[,\s]+")
BREAK_TAG = re.compile(r"<br\s*/?>", re.IGNORECASE)
URL = re.compile(r"https?://[^\s/?#]", re.IGNORECASE)
SECURE_URL = re.compile(r"https://[^\s/?#]", re.IGNORECASE)
WORD_SEPARATOR = re.compile(r"[\s,]+")
COMMENT = re.compile(r"<!--.*?(?:-->|\Z)", re.DOTALL)
SECTION_END = re.compile(r"#{1,2}\s")
LITERAL_COLOUR = re.compile(
    r"(?<![\w#])#(?:[0-9A-Fa-f]{8}|[0-9A-Fa-f]{6}|[0-9A-Fa-f]{4}|[0-9A-Fa-f]{3})(?!\w)|\b(?:rgba?|hsla?|oklch|oklab)\(",
    re.IGNORECASE,
)
PLACEHOLDER = re.compile(r"(?i:lorem)|\b(?:TODO|TBD)\b")
LINE_NUMBERS = re.compile(r"\d+(?:-\d+)?")
DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
MODEL_WORD = re.compile(r"\bmodel\b", re.IGNORECASE)
ORDINALS = ("fourth", "fifth", "sixth", "seventh", "eighth", "ninth", "tenth")
ALIAS = re.compile(r"\{([^{}]+)\}")
HEX = re.compile(r"#([0-9A-Fa-f]{8}|[0-9A-Fa-f]{6}|[0-9A-Fa-f]{4}|[0-9A-Fa-f]{3})")
CSS_FUNCTION = re.compile(r"([A-Za-z][A-Za-z0-9-]*)\((.*)\)", re.DOTALL)
CSS_QUANTITY = re.compile(r"([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)(%|[A-Za-z]*)")
ANGLE_UNITS: Dict[str, float] = {"": 1.0, "deg": 1.0, "grad": 0.9, "rad": 180 / math.pi, "turn": 360.0}
UNREAD_CSS_FUNCTIONS = ("hwb", "lab", "lch", "oklab", "color", "color-mix")
READ_SPACES = ("srgb", "oklch", "oklab")
OKLCH_CHROMA_AT_100_PERCENT = 0.4

Rgba = Tuple[float, float, float, float]


class ColorError(ValueError):
    pass


class Unreadable(Exception):
    pass


class _TokenError(Exception):
    pass


class Problem(NamedTuple):
    file: str
    line: int
    message: str


class Table(NamedTuple):
    line: int
    columns: List[str]
    rows: List[Tuple[int, List[str]]]
    titles: List[str]
    positions: Dict[str, int]


class Item(NamedTuple):
    id: str
    prefix: str
    stage: int
    line: int
    cells: Dict[str, str]
    cites: Tuple[str, ...]
    text: str


def plain(text: str) -> str:
    text = ANCHOR.sub("", text).strip().strip("*_`").strip()
    link = LINK.fullmatch(text)
    if link and not link.group(1) and ID.fullmatch(link.group(2).strip("*_`")):
        return link.group(2).strip("*_`")
    return text


def unlinked(text: str) -> str:
    return LINK.sub(lambda match: match.group(2), ANCHOR.sub("", text))


def is_blank(text: str) -> bool:
    return not plain(text).strip("-\u2013\u2014")


def quoted(text: str) -> str:
    return '"%s"' % (text if len(text) <= 60 else text[:57] + "...")


def article(prefix: str) -> str:
    return "an" if prefix[:1] in "AEIO" else "a"


def joined(values: Sequence[str], word: str) -> str:
    if len(values) < 2:
        return "".join(values)
    return "%s %s %s" % (", ".join(values[:-1]), word, values[-1])


def any_of(values: Sequence[str]) -> str:
    return joined(values, "or")


def file_of(item: Item) -> str:
    return STAGE_FILES[item.stage]


def read_lines(path: Path) -> Optional[List[str]]:
    try:
        return LINE_BREAK.split(path.read_text(encoding="utf-8-sig", errors="replace"))
    except OSError:
        return None


def unquoted(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
        return value[1:-1].strip()
    return value


def front_matter(lines: List[str]) -> Dict[str, Tuple[str, int]]:
    fields: Dict[str, Tuple[str, int]] = {}
    if not lines or lines[0].strip() != "---":
        return fields
    for end in range(1, len(lines)):
        if lines[end].strip() != "---":
            continue
        for index in range(1, end):
            match = FRONT_KEY.match(lines[index])
            if match:
                fields.setdefault(match.group(1).lower(), (unquoted(match.group(2)), index + 1))
        break
    return fields


def visible_lines(lines: List[str]) -> Tuple[List[Optional[str]], List[Tuple[int, str]]]:
    visible: List[Optional[str]] = []
    fence = ""
    in_comment = False
    opened_at = 0
    for number, line in enumerate(lines, start=1):
        content: Optional[str] = None
        marker = FENCE.match(line)
        if fence:
            if marker and marker.group(1).startswith(fence) and not marker.group(2).strip():
                fence = ""
        elif in_comment:
            in_comment = "-->" not in line
        elif marker and not (marker.group(1)[0] == "`" and "`" in marker.group(2)):
            fence, opened_at = marker.group(1), number
        elif line.lstrip().startswith("<!--"):
            in_comment, opened_at = "-->" not in line, number
        else:
            content = line
        visible.append(content)
    unclosed: List[Tuple[int, str]] = []
    if fence:
        unclosed.append((opened_at, "the code fence opened here is never closed, so the rest of the file is not checked"))
    if in_comment:
        unclosed.append((opened_at, "the comment opened here is never closed, so the rest of the file is not checked"))
    return visible, unclosed


def split_row(line: str) -> List[str]:
    text = line.strip()
    if text.startswith("|"):
        text = text[1:]
    if text.endswith("|") and not text.endswith("\\|"):
        text = text[:-1]
    return [cell.replace("\\|", "|").strip() for cell in UNESCAPED_PIPE.split(text)]


def is_table_row(line: Optional[str]) -> bool:
    return line is not None and UNESCAPED_PIPE.search(line) is not None


def is_delimiter_row(line: Optional[str]) -> bool:
    return is_table_row(line) and all(DELIMITER_CELL.fullmatch(cell) for cell in split_row(line or ""))


def find_tables(visible: List[Optional[str]]) -> List[Table]:
    tables: List[Table] = []
    index = 0
    while index + 1 < len(visible):
        header = visible[index]
        if not is_table_row(header) or not is_delimiter_row(visible[index + 1]):
            index += 1
            continue
        rows: List[Tuple[int, List[str]]] = []
        cursor = index + 2
        while cursor < len(visible) and is_table_row(visible[cursor]):
            if cursor + 1 < len(visible) and is_delimiter_row(visible[cursor + 1]):
                break
            rows.append((cursor + 1, split_row(visible[cursor] or "")))
            cursor += 1
        titles = [plain(cell) for cell in split_row(header or "")]
        columns = [title.lower() for title in titles]
        positions: Dict[str, int] = {}
        for position, column in enumerate(columns):
            positions.setdefault(column, position)
        tables.append(Table(index + 1, columns, rows, titles, positions))
        index = cursor
    return tables


def check_loose_rows(
    stage: int, visible: List[Optional[str]], tables: List[Table], problems: List[Problem]
) -> None:
    rows = {line for table in tables for line, _ in table.rows}
    dashes = {table.line + 1 for table in tables}
    headers = {table.line for table in tables if table.line - 1 not in rows | dashes}
    for number, line in enumerate(visible, start=1):
        if number in rows or number in dashes or not is_table_row(line):
            continue
        match = ID.fullmatch(plain(split_row(line or "")[0]))
        if match and match.group(1) in KINDS:
            subject = "%s looks like an item row" % match.group(0)
        elif number not in headers and (line or "").lstrip().startswith("|"):
            subject = "the line looks like a table row"
        else:
            continue
        problems.append(Problem(
            STAGE_FILES[stage], number,
            "%s, but no table reads it; a table is a header row, one row of dashes and its rows, "
            "with no blank line, comment, heading or second row of dashes between them" % subject,
        ))


def cell_at(cells: List[str], position: int) -> str:
    return cells[position] if position < len(cells) else ""


def read_cites(item_id: str, cell: str, name: str, line: int, problems: List[Problem]) -> Tuple[str, ...]:
    cited: List[str] = []
    for token in LIST_SEPARATOR.split(BREAK_TAG.sub(" ", cell)):
        word = plain(token)
        if is_blank(word):
            continue
        if not ID.fullmatch(word):
            problems.append(Problem(
                name, line,
                "%s has %s in Cites, which is not an id; Cites holds ids separated by commas or spaces"
                % (item_id, quoted(word)),
            ))
        elif word not in cited:
            cited.append(word)
    return tuple(cited)


def blank_cells(table: Table, checked: List[int], skipped: Set[int], row: List[str]) -> Tuple[List[str], int]:
    end = bisect.bisect_left(checked, len(row))
    inside = [position for position in checked[:end] if position not in skipped and is_blank(row[position])]
    beyond = (position for position in checked[end:] if position not in skipped)
    shown = inside[:3] + list(itertools.islice(beyond, max(0, 3 - len(inside))))
    count = len(inside) + len(checked) - end - sum(1 for position in skipped if position >= len(row))
    return [table.titles[position] for position in shown], count


def blank_problem(item_id: str, titles: List[str], count: int) -> str:
    if count > len(titles):
        names = "%s and %d more columns" % (", ".join(titles), count - len(titles))
    else:
        names = joined(titles, "and")
    return "%s has nothing under %s; every cell of an item row holds something" % (item_id, names)


def id_problem(first: str, match: Optional[Any]) -> str:
    if match:
        return "%s has an unknown prefix; an id starts with %s" % (first, any_of(PREFIXES))
    if is_blank(first):
        return "the row has no id in its first cell; each row of a table with an Id or Cites column starts with one"
    return "%s is not an id; an id is a prefix, a hyphen and a number, such as REQ-4" % quoted(first)


def read_items(stage: int, tables: List[Table], problems: List[Problem]) -> List[Item]:
    name = STAGE_FILES[stage]
    items: List[Item] = []
    for table in tables:
        holds_ids = "id" in table.positions or "cites" in table.positions
        read = [(column, position) for column, position in table.positions.items() if column in ITEM_COLUMNS]
        checked = [position for position, column in enumerate(table.columns) if column and column != "cites"]
        for line, row in table.rows:
            first = plain(row[0])
            match = ID.fullmatch(first)
            if not (match and match.group(1) in KINDS):
                if holds_ids and not all(is_blank(cell) for cell in row):
                    problems.append(Problem(name, line, id_problem(first, match)))
                continue
            prefix = match.group(1)
            cells = {column: cell_at(row, position) for column, position in read}
            filled = len(row) - sum(1 for _ in itertools.takewhile(is_blank, reversed(row)))
            if filled > len(table.columns):
                problems.append(Problem(
                    name, line,
                    "%s has %d cells but its table has %d columns; write a pipe inside a cell as \\|"
                    % (first, filled, len(table.columns)),
                ))
            skipped = {table.positions[column] for column in own_cells(prefix) if column in table.positions}
            titles, count = blank_cells(table, checked, skipped, row)
            if count:
                problems.append(Problem(name, line, blank_problem(first, titles, count)))
            cites = read_cites(first, cells.get("cites", ""), name, line, problems)
            items.append(Item(first, prefix, stage, line, cells, cites, " | ".join(row)))
    return items


def own_cells(prefix: str) -> List[str]:
    required = [column for column, _, needed in CHOICE_CELLS.get(prefix, ()) if needed]
    return (
        required + [column for column, _ in TEXT_CELLS.get(prefix, ())]
        + [column for column, _, _ in LATE_CELLS.get(prefix, ())]
    )


def check_stage_items(items: List[Item], stage: int, present: Sequence[int], problems: List[Problem]) -> None:
    for number in present:
        for prefix in PRODUCED[number]:
            if number <= stage and not any(item.stage == number and item.prefix == prefix for item in items):
                problems.append(Problem(
                    STAGE_FILES[number], 0,
                    "the file holds no %s; stage %d exists to produce them, so it needs at least one" % (prefix, number),
                ))


def choice(item: Item, column: str, choices: Sequence[str]) -> Optional[str]:
    value = plain(item.cells.get(column, "")).lower()
    return value if value in choices else None


def severity_of(item: Item) -> Optional[int]:
    value = choice(item, "severity", SEVERITIES)
    return int(value) if value is not None else None


def decision_type(item: Item) -> Optional[str]:
    return choice(item, "type", DECISION_TYPES) if item.prefix == "DECISION" else None


def cited_ids(item: Item, prefixes: Sequence[str]) -> List[str]:
    return [cited_id for cited_id in item.cites if cited_id != item.id and cited_id.split("-")[0] in prefixes]


def check_placement(items: List[Item], problems: List[Problem]) -> Dict[str, Item]:
    by_id: Dict[str, Item] = {}
    for item in items:
        allowed = KINDS[item.prefix].stages
        if item.stage not in allowed:
            problems.append(Problem(
                file_of(item), item.line,
                "%s is defined here, but %s %s belongs in %s"
                % (item.id, article(item.prefix), item.prefix, any_of([STAGE_FILES[stage] for stage in allowed])),
            ))
        first = by_id.setdefault(item.id, item)
        if first is not item:
            problems.append(Problem(
                file_of(item), item.line,
                "%s is already defined at %s:%d; each id is defined once, by a row whose first cell holds it"
                % (item.id, file_of(first), first.line),
            ))
    return by_id


def missing_cell(item: Item, column: str, hint: str) -> Problem:
    title = column.capitalize()
    if column not in item.cells:
        return Problem(
            file_of(item), item.line,
            "%s has no %s: its table has no %s column; %s" % (item.id, title, title, hint),
        )
    return Problem(file_of(item), item.line, "%s has no %s; %s" % (item.id, title, hint))


def check_cells(items: List[Item], problems: List[Problem]) -> None:
    for item in items:
        for column, choices, required in CHOICE_CELLS.get(item.prefix, ()):
            hint = "use one of %s" % ", ".join(choices)
            raw = item.cells.get(column, "")
            if is_blank(raw):
                if required:
                    problems.append(missing_cell(item, column, hint))
            elif choice(item, column, choices) is None:
                problems.append(Problem(
                    file_of(item), item.line,
                    "%s has %s %s; %s" % (item.id, column.capitalize(), quoted(plain(raw)), hint),
                ))
        for column, hint in TEXT_CELLS.get(item.prefix, ()):
            if is_blank(item.cells.get(column, "")):
                problems.append(missing_cell(item, column, hint))


def check_frame(items: List[Item], problems: List[Problem]) -> None:
    kinds = {choice(item, "kind", BRIEF_KINDS) for item in items if item.prefix == "BRIEF" and item.stage == 1}
    for kind in FRAME_KINDS:
        if kind not in kinds:
            problems.append(Problem(
                STAGE_FILES[1], 0,
                "the frame has no BRIEF of kind %s; stage 1 needs at least one each of %s"
                % (kind, joined(FRAME_KINDS, "and")),
            ))


def check_texts(items: List[Item], problems: List[Problem]) -> None:
    for item in items:
        colour = LITERAL_COLOUR.search(item.text) if item.prefix == "SPEC" else None
        if colour:
            problems.append(Problem(
                file_of(item), item.line,
                "%s holds the literal colour %s; a SPEC names each colour by its token" % (item.id, quoted(colour.group(0))),
            ))
        placeholder = PLACEHOLDER.search(item.cells.get("shows", "")) if item.prefix == "STATE" else None
        if placeholder:
            problems.append(Problem(
                file_of(item), item.line,
                "%s shows placeholder text (%s); write the words the person will read" % (item.id, quoted(placeholder.group(0))),
            ))


def check_citations(items: List[Item], by_id: Dict[str, Item], problems: List[Problem]) -> None:
    for item in items:
        name = file_of(item)
        for cited_id in item.cites:
            cited = by_id.get(cited_id)
            if cited is None:
                problems.append(Problem(
                    name, item.line, "%s cites %s, which is not defined in the record" % (item.id, cited_id),
                ))
            elif cited.stage > item.stage and (item.prefix, cited.prefix) not in LATER_CITATIONS:
                problems.append(Problem(
                    name, item.line,
                    "%s cites %s, which is defined in a later stage file (%s); an item rests only on earlier stages, "
                    "and only a DECISION may cite an ISSUE that a later stage found" % (item.id, cited_id, file_of(cited)),
                ))
            elif cited.stage == item.stage and item.prefix not in KINDS_THAT_CITE_THEIR_OWN_FILE:
                problems.append(Problem(
                    name, item.line,
                    "%s cites %s from its own file; %s %s may cite only items from earlier stage files"
                    % (item.id, cited_id, article(item.prefix), item.prefix),
                ))
        kind = KINDS[item.prefix]
        if not kind.must_cite or cited_ids(item, kind.must_cite):
            continue
        needs = "%s %s must cite at least one %s" % (article(item.prefix), item.prefix, kind.must_cite_label)
        if item.cites:
            message = "%s cites %s, but %s" % (item.id, ", ".join(item.cites), needs)
        elif "cites" not in item.cells:
            message = "%s cites nothing: its table has no Cites column; %s" % (item.id, needs)
        else:
            message = "%s cites nothing; %s" % (item.id, needs)
        problems.append(Problem(name, item.line, message))


def is_within(target: str, root: str) -> bool:
    return target == root or target.startswith(root.rstrip(os.sep) + os.sep)


def is_inside(target: str, root: str) -> bool:
    return is_within(os.path.realpath(target), os.path.realpath(root))


def first_word(text: str) -> str:
    words = text.replace("`", "").split()
    return words[0] if words else ""


def cited_words(text: str) -> List[str]:
    words = (word.lstrip("([{<'\"").rstrip(")]}>'\".,;:!?") for word in WORD_SEPARATOR.split(text.replace("`", " ")))
    return [word for word in words if word]


def is_path(word: str) -> bool:
    return "/" in word and "://" not in word


def without_line_suffix(word: str) -> str:
    end = len(word)
    while True:
        start = word.rfind(":", 0, end)
        if start <= 0 or not LINE_NUMBERS.fullmatch(word, start + 1, end):
            return word[:end]
        end = start


def path_problem(word: str, roots: Sequence[str], need: Optional[str]) -> Optional[str]:
    path = without_line_suffix(word).rstrip("/")
    if not path:
        return "it names no path"
    if os.path.isabs(path):
        return "it starts with an absolute path"
    targets = [os.path.normpath(os.path.join(root, path)) for root in roots]
    named = [target for target in targets if any(is_within(target, root) for root in roots)]
    if not named:
        return "%s is outside the repository root" % quoted(path)
    inside = [target for target in named if any(is_inside(target, root) for root in roots)]
    found = [target for target in inside if (os.path.isfile if need == "file" else os.path.exists)(target)]
    if found:
        return None
    if any(os.path.lexists(target) for target in named if target not in inside):
        return "%s leads outside the repository root through a link" % quoted(path)
    if need is None:
        return None
    if any(os.path.isdir(target) for target in inside):
        return "%s is a folder, not a file" % quoted(path)
    return "%s does not exist" % quoted(path)


def file_problems(text: str, roots: Sequence[str], first_may_be_url: bool) -> Tuple[Optional[str], List[str]]:
    words = cited_words(text)
    first: Optional[str] = None
    if words and not (first_may_be_url and SECURE_URL.match(words[0])):
        first = path_problem(words[0], roots, "file")
    later = [path_problem(word, roots, "file") for word in words[1:] if is_path(word)]
    return first, [problem for problem in later if problem]


def line_count(path: str) -> Optional[int]:
    try:
        if os.path.getsize(path) > LARGEST_LINE_CHECKED_FILE:
            return None
    except OSError:
        return None
    lines = read_lines(Path(path))
    if lines is None:
        return None
    return len(lines) - (1 if lines[-1] == "" else 0)


def is_line_of(number: str, count: int) -> bool:
    digits = number.lstrip("0")
    return 0 < len(digits) <= MOST_LINE_DIGITS and int(digits) <= count


def line_problem(word: str, repo: Path) -> Optional[str]:
    path = without_line_suffix(word)
    suffix = word[len(path):]
    if not suffix:
        return None
    target = os.path.normpath(os.path.join(str(repo), path.rstrip("/")))
    if not is_inside(target, str(repo)) or not os.path.isfile(target):
        return None
    count = line_count(target)
    named = suffix[1:].split(":")[0]
    if count is None or all(is_line_of(number, count) for number in named.split("-")):
        return None
    shown = named if len(named) <= 2 * MOST_LINE_DIGITS + 1 else named[:MOST_LINE_DIGITS] + "..."
    return "%s has %d line%s, and the Source names %s %s" % (
        quoted(path), count, "" if count == 1 else "s", "lines" if "-" in named else "line", shown,
    )


def ordinal(number: int) -> str:
    if 4 <= number < 4 + len(ORDINALS):
        return ORDINALS[number - 4]
    suffix = "th" if 10 <= number % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(number % 10, "th")
    return "%d%s" % (number, suffix)


def check_synthetic_count(items: List[Item], problems: List[Problem]) -> None:
    synthetic = [item for item in items if is_synthetic_fact(item)]
    for number, item in enumerate(synthetic[MOST_SYNTHETIC_FACTS:], start=MOST_SYNTHETIC_FACTS + 1):
        problems.append(Problem(
            file_of(item), item.line,
            "%s is the %s synthetic FACT; a record holds at most three, as they only raise questions"
            % (item.id, ordinal(number)),
        ))


def check_fact_sources(items: List[Item], repo: Path, built: bool, problems: List[Problem]) -> None:
    for item in items:
        source = item.cells.get("source", "")
        if item.prefix != "FACT" or is_blank(source):
            continue
        fact_class = choice(item, "class", FACT_CLASSES)
        if fact_class in OBSERVED_CLASSES and MODEL_WORD.search(source):
            problems.append(Problem(
                file_of(item), item.line,
                "%s has class %s, but a model is not a source for class users or data; text a model wrote is "
                "a FACT of class synthetic. If the word names something else, such as a data model, say it "
                "another way" % (item.id, fact_class),
            ))
        elif fact_class == "synthetic" and plain(source).lower() != SYNTHETIC_SOURCE:
            problems.append(Problem(
                file_of(item), item.line,
                "%s has class synthetic, so its Source must be model" % item.id,
            ))
        elif fact_class == "desk" and not URL.search(source):
            problems.append(Problem(
                file_of(item), item.line,
                "%s has class desk, so its Source must hold an http:// or https:// URL" % item.id,
            ))
        elif fact_class == "repo":
            word = first_word(source)
            problem = path_problem(word, (str(repo),), None if built else "exists")
            if problem is None and not built:
                line = line_problem(word, repo)
                if line:
                    problems.append(Problem(
                        file_of(item), item.line,
                        "%s has class repo, so the line its Source names must be in its file; %s" % (item.id, line),
                    ))
            if problem:
                problems.append(Problem(
                    file_of(item), item.line,
                    "%s has class repo, so its Source must start with a path that exists under the repository "
                    "root; %s" % (item.id, problem),
                ))


def check_evidence(items: List[Item], directory: Path, repo: Path, problems: List[Problem]) -> None:
    for item in items:
        evidence = item.cells.get("evidence", "")
        if item.prefix != "CHECK" or is_blank(evidence):
            continue
        first, later = file_problems(evidence, (str(directory), str(repo)), True)
        if first:
            problems.append(Problem(
                file_of(item), item.line,
                "%s has Evidence whose first word must be a file relative to the record folder or the repository "
                "root, or an https:// URL; %s" % (item.id, first),
            ))
        problems.extend(
            Problem(
                file_of(item), item.line,
                "%s has Evidence that names a path, so it must be a file relative to the record folder or the "
                "repository root; %s" % (item.id, problem),
            )
            for problem in later
        )


def is_synthetic_fact(item: Item) -> bool:
    return item.prefix == "FACT" and choice(item, "class", FACT_CLASSES) == "synthetic"


def is_assumption(item: Item) -> bool:
    return item.prefix == "ASSUME"


def are_all(ids: Sequence[str], by_id: Dict[str, Item], accepts: Callable[[Item], bool]) -> bool:
    cited = [by_id.get(cited_id) for cited_id in ids]
    return bool(cited) and all(other is not None and accepts(other) for other in cited)


def check_synthetic_evidence(items: List[Item], by_id: Dict[str, Item], problems: List[Problem]) -> None:
    for item in items:
        if item.prefix == "REQ" and are_all(item.cites, by_id, is_synthetic_fact):
            problems.append(Problem(
                file_of(item), item.line,
                "%s rests only on synthetic facts (%s); cite at least one BRIEF, ASSUME or FACT of another class"
                % (item.id, ", ".join(item.cites)),
            ))


def is_limit_or_fact(item: Optional[Item]) -> bool:
    if item is None:
        return True
    if item.prefix == "BRIEF":
        return choice(item, "kind", BRIEF_KINDS) == "limit"
    return item.prefix == "FACT" and not is_synthetic_fact(item)


def check_decision_types(items: List[Item], by_id: Dict[str, Item], problems: List[Problem]) -> None:
    for item in items:
        basis = decision_type(item)
        if basis == "direction" and choice(item, "by", DECIDERS) == "agent":
            problems.append(Problem(
                file_of(item), item.line,
                "%s is of type direction, which is a choice of taste, so its By must be owner" % item.id,
            ))
        if basis == "constraint" and cited_ids(item, PREFIXES) and not any(
            is_limit_or_fact(by_id.get(cited_id)) for cited_id in cited_ids(item, ("BRIEF", "FACT"))
        ):
            problems.append(Problem(
                file_of(item), item.line,
                "%s cites %s, but a DECISION of type constraint must cite at least one BRIEF of kind limit or one "
                "FACT that is not synthetic: the limit that forces it" % (item.id, ", ".join(item.cites)),
            ))
        accepted = GROUNDS.get(basis or "", ())
        if not accepted or not cited_ids(item, PREFIXES):
            continue
        needs = "a DECISION of type %s must cite at least one" % basis
        grounds = cited_ids(item, accepted)
        if not grounds:
            problems.append(Problem(
                file_of(item), item.line,
                "%s cites %s, but %s %s" % (item.id, ", ".join(item.cites), needs, any_of(accepted)),
            ))
        elif are_all(grounds, by_id, is_synthetic_fact):
            problems.append(Problem(
                file_of(item), item.line,
                "%s has only synthetic facts as evidence (%s); %s ISSUE or FACT of another class"
                % (item.id, ", ".join(grounds), needs),
            ))


def check_assumed_musts(items: List[Item], by_id: Dict[str, Item], stage: int, problems: List[Problem]) -> None:
    if stage < ASSUMED_MUST_STAGE:
        return
    accepted = {
        cited_id
        for item in items
        if decision_type(item) == "assumption" and choice(item, "by", DECIDERS) == "owner"
        for cited_id in item.cites
    }
    for item in items:
        if item.prefix != "REQ" or choice(item, "priority", PRIORITIES) != "must" or item.id in accepted:
            continue
        cited = [by_id[cited_id] for cited_id in item.cites if cited_id in by_id]
        if not any(is_assumption(other) for other in cited) or any(
            other.prefix == "BRIEF" or (other.prefix == "FACT" and not is_synthetic_fact(other)) for other in cited
        ):
            continue
        problems.append(Problem(
            file_of(item), item.line,
            "%s is a must that rests on no BRIEF and no FACT that is not synthetic, only on %s; cite a fact or a "
            "frame row it rests on, or have the owner accept the belief in a DECISION of type assumption that "
            "cites %s" % (item.id, ", ".join(other.id for other in cited), item.id),
        ))


def check_out_steps(items: List[Item], by_id: Dict[str, Item], stage: int, problems: List[Problem]) -> None:
    if stage < OUT_STEP_STAGE:
        return
    for item in items:
        if item.prefix != "STEP":
            continue
        cited = [by_id[cited_id] for cited_id in cited_ids(item, ("REQ",)) if cited_id in by_id]
        if cited and all(choice(other, "priority", PRIORITIES) == "out" for other in cited):
            problems.append(Problem(
                file_of(item), item.line,
                "%s cites only requirements of priority out (%s); a step may not exist only for something the "
                "owner was told is not built" % (item.id, ", ".join(other.id for other in cited)),
            ))


def check_coverage(
    items: List[Item], by_id: Dict[str, Item], stage: int, present: Sequence[int], problems: List[Problem]
) -> None:
    for cited_prefix, citing_prefix, from_stage, subject in COVERAGE:
        if stage < from_stage or from_stage not in present:
            continue
        if citing_prefix == "UC" and not any(item.prefix == "UC" for item in items):
            continue
        covered = {cited_id for item in items if item.prefix == citing_prefix for cited_id in item.cites}
        for item in by_id.values():
            if item.prefix != cited_prefix or item.id in covered:
                continue
            label = item.id
            if cited_prefix == "BRIEF":
                if choice(item, "kind", BRIEF_KINDS) != "outcome":
                    continue
                label = "%s (outcome)" % item.id
            if cited_prefix == "REQ":
                priority = choice(item, "priority", PRIORITIES)
                if priority not in PRIORITIES_THAT_NEED_A_STEP:
                    continue
                label = "%s (%s)" % (item.id, priority)
            problems.append(Problem(
                file_of(item), item.line,
                "%s is not cited by any %s; from stage %d every %s needs one"
                % (label, citing_prefix, from_stage, subject),
            ))


def check_decisions(
    items: List[Item], stage: int, size: Optional[str], present: Sequence[int], problems: List[Problem]
) -> None:
    if stage < DECISION_STAGE or DECISION_STAGE not in present or size not in SIZES_THAT_NEED_A_DECISION:
        return
    if not any(item.prefix == "DECISION" and item.stage == DECISION_STAGE for item in items):
        problems.append(Problem(
            STAGE_FILES[DECISION_STAGE], 0,
            "the file holds no DECISION; a %s record compares two structures in stage %d and records the choice "
            "there as a DECISION" % (size, DECISION_STAGE),
        ))


def section_bounds(name: str, visible: List[Optional[str]], problems: List[Problem]) -> Dict[str, Tuple[int, int]]:
    starts: List[Tuple[int, str]] = []
    for index, line in enumerate(visible):
        match = HEADING.match(line) if line is not None else None
        if match:
            starts.append((index, screen_key(match.group(1))))
    wanted = {screen_key(entry.heading) for entry in ARTIFACTS}
    bounds: Dict[str, Tuple[int, int]] = {}
    for position, (index, key) in enumerate(starts):
        end = starts[position + 1][0] if position + 1 < len(starts) else len(visible)
        if key in bounds and key in wanted:
            problems.append(Problem(
                name, index + 1, "the heading stands twice in the file, at line %d too; keep one" % (bounds[key][0] + 1),
            ))
        bounds.setdefault(key, (index, end))
    return bounds


def diagram_lines(lines: List[str], start: int, end: int) -> int:
    most = 0
    fence = ""
    counting = False
    count = 0
    in_comment = False
    for index in range(start, end):
        line = lines[index]
        marker = FENCE.match(line)
        if fence:
            if marker and marker.group(1).startswith(fence) and not marker.group(2).strip():
                fence = ""
                most = max(most, count) if counting else most
            elif counting and line.strip():
                count += 1
        elif in_comment:
            in_comment = "-->" not in line
        elif marker and not (marker.group(1)[0] == "`" and "`" in marker.group(2)):
            fence = marker.group(1)
            counting, count = marker.group(2).strip().lower() == DIAGRAM_FENCE, 0
        elif line.lstrip().startswith("<!--"):
            in_comment = "-->" not in line
    return most


def is_filled_line(visible: List[Optional[str]], lines: List[str], index: int, end: int) -> bool:
    line = visible[index]
    if line is None:
        return FENCE.match(lines[index]) is not None and not lines[index].lstrip().startswith("<!--")
    if not line.strip():
        return False
    if not is_table_row(line):
        return True
    if is_delimiter_row(line) or (index + 1 < end and is_delimiter_row(visible[index + 1])):
        return False
    return not all(is_blank(cell) for cell in split_row(line))


def check_artifacts(
    number: int, lines: List[str], visible: List[Optional[str]], by_id: Dict[str, Item],
    directory: Path, repo: Path, problems: List[Problem],
) -> List[Dict[str, str]]:
    name = STAGE_FILES[number]
    bounds = section_bounds(name, visible, problems)
    found: List[Dict[str, str]] = []
    last = 0
    for artifact in (entry for entry in ARTIFACTS if entry.stage == number):
        title = artifact.heading
        if screen_key(title) not in bounds:
            problems.append(Problem(
                name, 0,
                "the file has no section \"## %s\"; the stage writes it, in the order of its template, or the "
                "section says Not needed: and the reason" % title,
            ))
            continue
        start, end = bounds[screen_key(title)]
        if start < last:
            problems.append(Problem(
                name, start + 1,
                "the section \"%s\" stands before a section it builds on; keep the order of the template" % title,
            ))
        last = start
        marks: Dict[str, Tuple[int, str]] = {}
        content = False
        for index in range(start + 1, end):
            line = visible[index]
            match = SECTION_LINE.match(line) if line is not None else None
            if match:
                marks.setdefault(match.group(1).lower(), (index + 1, match.group(2).strip()))
            elif is_filled_line(visible, lines, index, end):
                content = True
        status = "written"
        instead = next((mark for mark in ("not needed", "same as") if mark in marks), None)
        if instead and (content or "rests on" in marks):
            problems.append(Problem(
                name, marks[instead][0],
                "\"%s\" has a line \"%s:\" and is written out as well; a section is one or the other"
                % (title, instead.capitalize()),
            ))
        elif instead == "not needed":
            status = instead
            if is_blank(marks[instead][1]):
                problems.append(Problem(name, marks[instead][0], "\"%s\" is not needed, but gives no reason" % title))
        elif instead == "same as":
            status = instead
            line, text = marks[instead]
            words = cited_words(text)
            first = file_problems(text, (str(directory), str(repo)), False)[0] if words else "it names no page"
            if not first and os.path.realpath(os.path.join(str(directory), without_line_suffix(words[0]))) == \
                    os.path.realpath(os.path.join(str(directory), name)):
                first = "it names this page"
            if first:
                problems.append(Problem(
                    name, line,
                    "\"%s\" is the same as an earlier page, which must be a file relative to the record folder or "
                    "the repository root; %s" % (title, first),
                ))
        else:
            if "rests on" not in marks:
                problems.append(Problem(
                    name, start + 1,
                    "\"%s\" rests on nothing; add a line \"Rests on:\" with the ids of the earlier items it was "
                    "built from" % title,
                ))
            else:
                line, text = marks["rests on"]
                cited = [match.group(0) for match in ID.finditer(unlinked(text))]
                if not cited:
                    problems.append(Problem(name, line, "\"%s\" has a Rests on line that names no id" % title))
                for cited_id in cited:
                    if cited_id not in by_id:
                        problems.append(Problem(
                            name, line, "\"%s\" rests on %s, which is not defined in the record" % (title, cited_id),
                        ))
                    elif by_id[cited_id].stage > number:
                        problems.append(Problem(
                            name, line,
                            "\"%s\" rests on %s, which is defined in a later stage file (%s)"
                            % (title, cited_id, file_of(by_id[cited_id])),
                        ))
            if artifact.diagram and diagram_lines(lines, start, end) < 2:
                problems.append(Problem(
                    name, start + 1,
                    "\"%s\" holds no diagram; draw it in a fenced block that opens with ```mermaid, with the kind "
                    "of diagram on its first line and the diagram below" % title,
                ))
            elif not artifact.diagram and not content:
                problems.append(Problem(name, start + 1, "\"%s\" is empty" % title))
        found.append({"file": name, "section": title, "status": status})
    return found


def screen_key(name: str) -> str:
    return " ".join(plain(name).split()).casefold()


def not_needed_rows(tables: List[Table]) -> List[Tuple[int, str, str, str]]:
    rows: List[Tuple[int, str, str, str]] = []
    for table in tables:
        if not all(column in table.columns for column in NOT_NEEDED_COLUMNS):
            continue
        screen_at, kind_at, reason_at = (table.columns.index(column) for column in NOT_NEEDED_COLUMNS)
        for line, cells in table.rows:
            screen, kind, reason = cell_at(cells, screen_at), cell_at(cells, kind_at), cell_at(cells, reason_at)
            if not is_blank(kind) or not is_blank(reason):
                rows.append((line, plain(screen), plain(kind), plain(reason)))
    return rows


def check_screens(items: List[Item], tables: List[Table], stage: int, problems: List[Problem]) -> None:
    if stage < SCREEN_STAGE:
        return
    name = STAGE_FILES[SCREEN_STAGE]
    first_states: Dict[str, Item] = {}
    settled: Set[Tuple[str, str]] = set()
    for item in items:
        if item.prefix == "STATE" and not is_blank(item.cells.get("screen", "")):
            key = screen_key(item.cells["screen"])
            first_states.setdefault(key, item)
            settled.add((key, choice(item, "kind", STATE_KINDS) or ""))
    for item in items:
        screen = item.cells.get("screen", "")
        if item.prefix == "STEP" and not is_blank(screen) and screen_key(screen) not in first_states:
            problems.append(Problem(
                file_of(item), item.line,
                "%s is on the screen %s, which no STATE has; from stage %d every screen a STEP names needs its states"
                % (item.id, quoted(plain(screen)), SCREEN_STAGE),
            ))
    unexplained: Dict[Tuple[str, str], int] = {}
    for line, screen, kind, reason in not_needed_rows(tables):
        need = (screen_key(screen), kind.lower())
        if need[0] not in first_states:
            problems.append(Problem(name, line, "the row names the screen %s, which no STATE row has" % quoted(screen)))
        if need[1] not in STATE_KINDS:
            problems.append(Problem(
                name, line, "Not needed is %s; use one of %s" % (quoted(kind), ", ".join(STATE_KINDS)),
            ))
        elif is_blank(reason):
            unexplained.setdefault(need, line)
        else:
            settled.add(need)
    for key, first in first_states.items():
        for kind in REQUIRED_STATE_KINDS:
            need = (key, kind)
            if need in settled:
                continue
            gap = "screen %s has no STATE of kind %s" % (quoted(plain(first.cells["screen"])), kind)
            if need in unexplained:
                problems.append(Problem(
                    name, unexplained[need], "%s, and this row gives no Reason; say why it is not needed" % gap,
                ))
            else:
                problems.append(Problem(
                    file_of(first), first.line,
                    "%s; from stage %d every screen needs one, or a row under Screen, Not needed and Reason "
                    "that says why not" % (gap, SCREEN_STAGE),
                ))


def check_results(items: List[Item], stage: int, problems: List[Problem]) -> None:
    if stage < RESULT_STAGE:
        return
    for item in items:
        result = choice(item, "result", RESULTS)
        if item.prefix == "CHECK" and result in BLOCKING_RESULTS:
            problems.append(Problem(
                file_of(item), item.line,
                "%s has Result %s; from stage %d every CHECK must pass" % (item.id, result, RESULT_STAGE),
            ))


def has_issue_status(item: Item, status: str) -> bool:
    return item.prefix == "ISSUE" and choice(item, "status", ISSUE_STATUSES) == status


def check_blocking_issues(by_id: Dict[str, Item], stage: int, problems: List[Problem]) -> None:
    owned = {
        cited_id
        for item in by_id.values()
        if item.prefix == "DECISION" and choice(item, "by", DECIDERS) == "owner"
        for cited_id in item.cites
    }
    for item in by_id.values():
        severity = severity_of(item)
        if item.stage > stage or severity not in BLOCKING_SEVERITIES:
            continue
        if has_issue_status(item, "open"):
            problems.append(Problem(
                file_of(item), item.line,
                "%s is open with severity %d; an issue of severity 3 or 4 must be fixed, or accepted by the owner "
                "in a DECISION that cites it, before stage %d passes" % (item.id, severity, stage),
            ))
        elif has_issue_status(item, "accepted") and item.id not in owned:
            problems.append(Problem(
                file_of(item), item.line,
                "%s is accepted with severity %d; fix it, or ask the owner and record their answer as a DECISION "
                "that cites %s" % (item.id, severity, item.id),
            ))


def clamp(value: float) -> float:
    return min(1.0, max(0.0, value))


def srgb_to_linear(channel: float) -> float:
    return channel / 12.92 if channel <= 0.04045 else ((channel + 0.055) / 1.055) ** 2.4


def linear_to_srgb(channel: float) -> float:
    return channel * 12.92 if channel <= 0.0031308 else 1.055 * channel ** (1 / 2.4) - 0.055


def oklab_to_linear(lightness: float, a: float, b: float) -> Tuple[float, float, float]:
    if not 0.0 <= lightness <= 1.0:
        raise ColorError("lightness is a number from 0 to 1, or a percentage")
    try:
        long_ = (lightness + 0.3963377774 * a + 0.2158037573 * b) ** 3
        medium = (lightness - 0.1055613458 * a - 0.0638541728 * b) ** 3
        short = (lightness - 0.0894841775 * a - 1.2914855480 * b) ** 3
    except OverflowError as exc:
        raise ColorError("its chroma is far outside every colour") from exc
    red = 4.0767416621 * long_ - 3.3077115913 * medium + 0.2309699292 * short
    green = -1.2684380046 * long_ + 2.6097574011 * medium - 0.3413193965 * short
    blue = -0.0041960863 * long_ - 0.7034186147 * medium + 1.7076147010 * short
    if not (math.isfinite(red) and math.isfinite(green) and math.isfinite(blue)):
        raise ColorError("its chroma is far outside every colour")
    return (clamp(red), clamp(green), clamp(blue))


def oklch_to_linear(lightness: float, chroma: float, hue: float) -> Tuple[float, float, float]:
    angle = math.radians(hue)
    return oklab_to_linear(lightness, max(0.0, chroma) * math.cos(angle), max(0.0, chroma) * math.sin(angle))


def color_from_hex(text: str) -> Rgba:
    match = HEX.fullmatch(text)
    if not match:
        raise ColorError("a hex colour is # and 3, 4, 6 or 8 hex digits")
    digits = match.group(1)
    if len(digits) < 6:
        digits = "".join(digit * 2 for digit in digits)
    channels = [int(digits[index:index + 2], 16) / 255 for index in range(0, len(digits), 2)]
    alpha = channels[3] if len(channels) == 4 else 1.0
    return (srgb_to_linear(channels[0]), srgb_to_linear(channels[1]), srgb_to_linear(channels[2]), alpha)


def css_arguments(body: str, usage: str) -> Tuple[List[str], str]:
    main, slash, tail = body.partition("/")
    parts = [part for part in LIST_SEPARATOR.split(main.strip()) if part]
    alpha = "1"
    if slash:
        alpha = tail.strip()
    elif len(parts) == 4:
        alpha = parts.pop()
    if len(parts) != 3 or len(alpha.split()) != 1:
        raise ColorError(usage)
    return parts, alpha


def css_number(token: str, usage: str, percent_of: Optional[float] = None, units: Optional[Dict[str, float]] = None) -> float:
    if token.lower() == "none":
        return 0.0
    match = CSS_QUANTITY.fullmatch(token)
    if not match:
        raise ColorError(usage)
    number, unit = float(match.group(1)), match.group(2).lower()
    if not math.isfinite(number):
        raise ColorError(usage)
    if unit == "%" and percent_of is not None:
        return number / 100 * percent_of
    scale = (units or {"": 1.0}).get(unit)
    if scale is None or not math.isfinite(number * scale):
        raise ColorError(usage)
    return number * scale


def color_from_rgb_function(body: str) -> Rgba:
    usage = "rgb() takes three numbers or percentages and an optional alpha"
    parts, alpha = css_arguments(body, usage)
    red, green, blue = (srgb_to_linear(clamp(css_number(part, usage, percent_of=255.0) / 255)) for part in parts)
    return (red, green, blue, clamp(css_number(alpha, usage, percent_of=1.0)))


def color_from_oklch_function(body: str) -> Rgba:
    usage = "oklch() takes a lightness, a chroma, a hue and an optional alpha"
    parts, alpha = css_arguments(body, usage)
    red, green, blue = oklch_to_linear(
        css_number(parts[0], usage, percent_of=1.0),
        css_number(parts[1], usage, percent_of=OKLCH_CHROMA_AT_100_PERCENT),
        css_number(parts[2], usage, units=ANGLE_UNITS),
    )
    return (red, green, blue, clamp(css_number(alpha, usage, percent_of=1.0)))


def color_from_hsl_function(body: str) -> Rgba:
    usage = "hsl() takes a hue, a saturation, a lightness and an optional alpha"
    parts, alpha = css_arguments(body, usage)
    hue = css_number(parts[0], usage, units=ANGLE_UNITS) % 360 / 360
    saturation, lightness = (clamp(css_number(part, usage, percent_of=100.0) / 100) for part in parts[1:])
    red, green, blue = colorsys.hls_to_rgb(hue, lightness, saturation)
    return (srgb_to_linear(red), srgb_to_linear(green), srgb_to_linear(blue), clamp(css_number(alpha, usage, percent_of=1.0)))


def color_from_string(text: str) -> Rgba:
    if text.startswith("#"):
        return color_from_hex(text)
    match = CSS_FUNCTION.fullmatch(text)
    name = match.group(1).lower() if match else ""
    if match and name in ("rgb", "rgba"):
        return color_from_rgb_function(match.group(2))
    if match and name == "oklch":
        return color_from_oklch_function(match.group(2))
    if match and name in ("hsl", "hsla"):
        return color_from_hsl_function(match.group(2))
    if name in UNREAD_CSS_FUNCTIONS:
        raise Unreadable("it is written as %s()" % name)
    raise ColorError("write it as hex, rgb(), hsl(), oklch() or a Design Tokens colour object")


def is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def component(value: Any) -> float:
    if value == "none":
        return 0.0
    if not is_number(value):
        raise ColorError("components holds three numbers")
    return float(value)


def in_range(value: float, low: float, high: float, message: str) -> float:
    if not low <= value <= high:
        raise ColorError(message)
    return value


def color_from_object(value: Dict[str, Any]) -> Rgba:
    alpha = value.get("alpha", 1)
    if not is_number(alpha):
        raise ColorError("alpha is a number from 0 to 1")
    in_range(alpha, 0.0, 1.0, "alpha is a number from 0 to 1")
    space = value.get("colorSpace")
    key = space.lower() if isinstance(space, str) else ""
    if key in READ_SPACES:
        components = value.get("components")
        if not isinstance(components, list) or len(components) != 3:
            raise ColorError("components holds three numbers")
        first, second, third = (component(entry) for entry in components)
        if key == "srgb":
            channels = (in_range(entry, 0.0, 1.0, "srgb components are numbers from 0 to 1") for entry in (first, second, third))
            rgb = tuple(srgb_to_linear(channel) for channel in channels)
        elif key == "oklab":
            rgb = oklab_to_linear(first, second, third)
        else:
            rgb = oklch_to_linear(first, in_range(second, 0.0, math.inf, "oklch chroma is not negative"), third)
        return (rgb[0], rgb[1], rgb[2], float(alpha))
    fallback = value.get("hex")
    if not isinstance(fallback, str):
        if key:
            raise Unreadable("it is in the colour space %s and has no hex" % space)
        raise ColorError("a colour object needs a colorSpace")
    red, green, blue, hex_alpha = color_from_hex(fallback.strip())
    return (red, green, blue, float(alpha) if "alpha" in value else hex_alpha)


def parse_color(value: Any) -> Rgba:
    if isinstance(value, dict):
        return color_from_object(value)
    if isinstance(value, str):
        return color_from_string(value.strip())
    raise ColorError("write it as hex, rgb(), hsl(), oklch() or a Design Tokens colour object")


def luminance(red: float, green: float, blue: float) -> float:
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def ratio_between(text: Rgba, background: Rgba) -> float:
    if background[3] < 1:
        raise Unreadable("the background is not opaque")
    alpha = text[3]
    mixed = [
        front if alpha >= 1 else srgb_to_linear(alpha * linear_to_srgb(front) + (1 - alpha) * linear_to_srgb(back))
        for front, back in zip(text[:3], background[:3])
    ]
    first, second = luminance(*mixed), luminance(*background[:3])
    return (max(first, second) + 0.05) / (min(first, second) + 0.05)


def contrast_ratio(text: Any, background: Any) -> float:
    return ratio_between(parse_color(text), parse_color(background))


def format_ratio(ratio: float) -> str:
    return "%.2f" % (math.floor(ratio * 100 + EPSILON) / 100)


def find_token(tokens: Dict[str, Any], path: str) -> Optional[Dict[str, Any]]:
    node: Any = tokens
    for name in path.split("."):
        if not isinstance(node, dict) or name not in node or name.startswith("$"):
            return None
        node = node[name]
    return node if isinstance(node, dict) else None


def resolve_token(tokens: Dict[str, Any], path: str) -> Any:
    trail: List[str] = []
    seen: Set[str] = set()
    current = path
    while True:
        if current in seen:
            raise _TokenError("is an alias cycle: %s" % " -> ".join(trail + [current]))
        trail.append(current)
        seen.add(current)
        token = find_token(tokens, current)
        reached = "" if current == path else "leads to {%s}, which " % current
        if token is None:
            raise _TokenError("%sis not in the token file" % reached)
        if "$value" not in token:
            raise _TokenError("%sis a group, not a token: it has no $value" % reached)
        value = token["$value"]
        alias = ALIAS.fullmatch(value.strip()) if isinstance(value, str) else None
        if alias is None:
            return value
        current = alias.group(1).strip()


def shown(value: Any) -> str:
    return quoted(value if isinstance(value, str) else json.dumps(value))


def token_color(tokens: Dict[str, Any], label: str, path: str) -> Tuple[Optional[Rgba], str]:
    try:
        value = resolve_token(tokens, path)
    except _TokenError as exc:
        return None, "%s token %s %s" % (label, path, exc)
    try:
        return parse_color(value), ""
    except ColorError as exc:
        reason = str(exc)
    except (ValueError, OverflowError):
        reason = "a number in it is out of range"
    except Unreadable as exc:
        return None, (
            "%s token %s has the value %s, which this check cannot read, so the contrast cannot be computed: %s; "
            "write it as hex, rgb(), hsl(), oklch() or a Design Tokens colour object in srgb, oklch or oklab"
            % (label, path, shown(value), exc)
        )
    return None, "%s token %s has the value %s, which is not a colour: %s" % (label, path, shown(value), reason)


def token_path(cell: str) -> str:
    path = cell.strip().strip("`").strip()
    if path.startswith("{") and path.endswith("}"):
        path = path[1:-1].strip()
    return "" if is_blank(path) else path


def contrast_rows(table: Table) -> List[Tuple[int, str, str, str]]:
    text_at, background_at = table.columns.index("text"), table.columns.index("background")
    use_at = table.columns.index("use") if "use" in table.columns else None
    rows: List[Tuple[int, str, str, str]] = []
    for line, cells in table.rows:
        text, background = token_path(cell_at(cells, text_at)), token_path(cell_at(cells, background_at))
        if text or background:
            rows.append((line, text, background, "" if use_at is None else cell_at(cells, use_at)))
    return rows


def load_tokens(
    directory: Path, repo: Path, declared: Optional[Tuple[str, int]], problems: List[Problem]
) -> Optional[Dict[str, Any]]:
    surface = STAGE_FILES[CONTRAST_STAGE]
    path = directory / DEFAULT_TOKEN_FILE
    label = DEFAULT_TOKEN_FILE
    if declared and declared[0]:
        value, line = declared
        target = os.path.normpath(os.path.join(str(repo), value))
        if os.path.isabs(value) or not is_inside(target, str(repo)):
            problems.append(Problem(
                surface, line, "tokens must name a file under the repository root, by a path relative to it",
            ))
            return None
        if not os.path.isfile(target):
            problems.append(Problem(
                surface, line, "tokens names %s, which is not a file under the repository root" % quoted(value),
            ))
            return None
        path = Path(target)
        try:
            label = Path(os.path.relpath(target, str(directory))).as_posix()
        except ValueError:
            label = value
    elif not path.is_file():
        problems.append(Problem(
            label, 0,
            "token file is missing; create it, or name another file with a tokens key in the front matter of %s"
            % surface,
        ))
        return None
    elif not (is_inside(str(path), str(directory)) or is_inside(str(path), str(repo))):
        problems.append(Problem(label, 0, "token file leads outside the record folder and the repository root"))
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as exc:
        problems.append(Problem(label, exc.lineno, "token file is not valid JSON (%s)" % exc.msg))
        return None
    except (OSError, ValueError, RecursionError):
        problems.append(Problem(label, 0, "token file cannot be read as JSON text"))
        return None
    if not isinstance(data, dict):
        problems.append(Problem(label, 0, "token file must hold a JSON object of tokens"))
        return None
    return data


def check_contrast(
    directory: Path,
    repo: Path,
    declared: Optional[Tuple[str, int]],
    tables: List[Table],
    problems: List[Problem],
) -> None:
    surface = STAGE_FILES[CONTRAST_STAGE]
    contrast_tables = [table for table in tables if "text" in table.columns and "background" in table.columns]
    rows = [row for table in contrast_tables for row in contrast_rows(table)]
    if not contrast_tables:
        problems.append(Problem(
            surface, 0,
            "no contrast table; from stage %d the file needs a table with Text and Background columns "
            "that names each pair of colour tokens" % CONTRAST_STAGE,
        ))
    elif not rows:
        problems.append(Problem(
            surface, contrast_tables[0].line,
            "the contrast table names no pair of tokens; give each row a Text and a Background token",
        ))
    tokens = load_tokens(directory, repo, declared, problems)
    for line, text, background, raw_use in rows:
        if not text or not background:
            named, absent = ("Text", "Background") if text else ("Background", "Text")
            problems.append(Problem(surface, line, "the row names a %s token but no %s token" % (named, absent)))
            continue
        use = DEFAULT_USE if is_blank(raw_use) else plain(raw_use).lower()
        if use not in THRESHOLDS:
            problems.append(Problem(
                surface, line, "Use is %s; use one of %s" % (quoted(plain(raw_use)), ", ".join(THRESHOLDS)),
            ))
            continue
        if tokens is None:
            continue
        front, front_problem = token_color(tokens, "Text", text)
        back, back_problem = token_color(tokens, "Background", background)
        broken = [message for message in (front_problem, back_problem) if message]
        if back is not None and back[3] < 1:
            broken.append(
                "Background token %s is not opaque, so the contrast cannot be computed; give the pair an opaque "
                "background" % background
            )
        if broken:
            problems.extend(Problem(surface, line, message) for message in broken)
        elif front is not None and back is not None:
            ratio = ratio_between(front, back)
            if ratio + EPSILON < THRESHOLDS[use]:
                problems.append(Problem(
                    surface, line,
                    "%s on %s has a contrast ratio of %s:1; %s needs at least %g:1"
                    % (text, background, format_ratio(ratio), use, THRESHOLDS[use]),
                ))


def read_choice(
    stage: int, fields: Dict[str, Tuple[str, int]], key: str, choices: Sequence[str], problems: List[Problem]
) -> Optional[str]:
    name = STAGE_FILES[stage]
    if key not in fields:
        problems.append(Problem(
            name, 0,
            "no %s in the front matter; start the file with a --- block, closed by a --- line, "
            "that holds %s: %s" % (key, key, any_of(choices)),
        ))
        return None
    value, line = fields[key]
    if value.lower() not in choices:
        problems.append(Problem(name, line, "%s is %s; use one of %s" % (key, quoted(value), ", ".join(choices))))
        return None
    return value.lower()


def is_date(value: str) -> bool:
    if not DATE.fullmatch(value):
        return False
    try:
        datetime.date.fromisoformat(value)
    except ValueError:
        return False
    return True


def check_dates(
    fields: Dict[int, Dict[str, Tuple[str, int]]],
    stage: int,
    present: Sequence[int],
    direction: Optional[str],
    problems: List[Problem],
) -> None:
    for step in DATED_STEPS:
        if step.stage > stage or step.stage not in present or step.direction not in (None, direction):
            continue
        name = STAGE_FILES[step.stage]
        value, line = fields[step.stage].get(step.key, ("", 0))
        if not value:
            problems.append(Problem(
                name, line,
                "%s: %s as `%s: YYYY-MM-DD` in the front matter" % (step.missing, step.after, step.key),
            ))
        elif not is_date(value):
            problems.append(Problem(
                name, line,
                "%s is %s, which is not a date; write %s as `%s: YYYY-MM-DD`"
                % (step.key, quoted(value), step.day, step.key),
            ))


def direction_rows(tables: List[Table]) -> Tuple[Optional[Table], List[Tuple[int, Dict[str, str]]]]:
    keys = [column.lower() for column in DIRECTION_COLUMNS]
    found = [table for table in tables if all(key in table.positions for key in keys)]
    rows = [
        (line, {column: cell_at(cells, table.positions[key]) for column, key in zip(DIRECTION_COLUMNS, keys)})
        for table in found
        for line, cells in table.rows
        if not all(is_blank(cell) for cell in cells)
    ]
    return (found[0] if found else None), rows


def check_directions(tables: List[Table], directory: Path, repo: Path, problems: List[Problem]) -> None:
    name = STAGE_FILES[DIRECTION_STAGE]
    table, rows = direction_rows(tables)
    if table is None:
        problems.append(Problem(
            name, 0,
            "direction is new, but no table has the columns %s; show at least two directions in one"
            % joined(DIRECTION_COLUMNS, "and"),
        ))
        return
    if len(rows) < 2:
        problems.append(Problem(
            name, table.line,
            "the directions table has %d direction, and direction new needs at least two" % len(rows),
        ))
    seen: Dict[Tuple[str, str], int] = {}
    for line, cells in rows:
        label = "direction %s" % quoted(plain(cells["Direction"]))
        blank = [column for column in DIRECTION_COLUMNS if is_blank(cells[column])]
        if blank:
            problems.append(Problem(name, line, "the %s has nothing under %s" % (label, joined(blank, "and"))))
        for column in DISTINCT_DIRECTION_COLUMNS:
            key = (column, screen_key(cells[column]))
            if not is_blank(cells[column]) and key in seen:
                problems.append(Problem(
                    name, line,
                    "the %s has the same %s as the direction on line %d; directions differ in layout idea, type "
                    "and colour" % (label, column, seen[key]),
                ))
            seen.setdefault(key, line)
        paths = [word for word in cited_words(cells["Shot"]) if is_path(word)]
        if not paths and not is_blank(cells["Shot"]):
            problems.append(Problem(name, line, "the %s names no file under Shot; give each screenshot by its path" % label))
        for word in paths:
            problem = path_problem(word, (str(directory), str(repo)), "file")
            if problem:
                problems.append(Problem(
                    name, line,
                    "the %s names a Shot that must be a file relative to the record folder or the repository root; %s"
                    % (label, problem),
                ))


def has_direction_text(lines: List[str]) -> bool:
    inside = False
    for line in LINE_BREAK.split(COMMENT.sub("", "\n".join(lines))):
        if line.strip().lower() == "## direction":
            inside = True
        elif SECTION_END.match(line):
            inside = False
        elif inside and line.strip():
            return True
    return False


def design_file_problem(repo: Path) -> Optional[str]:
    path = repo / PRODUCT_DESIGN_FILE
    if not path.is_file():
        return "%s does not exist under the repository root" % PRODUCT_DESIGN_FILE
    if not is_inside(str(path), str(repo)):
        return "%s leads outside the repository root through a link" % PRODUCT_DESIGN_FILE
    lines = read_lines(path)
    if lines is None:
        return "%s cannot be read" % PRODUCT_DESIGN_FILE
    if not has_direction_text(lines):
        return "%s holds no text under its ## Direction heading; write the chosen look there" % PRODUCT_DESIGN_FILE
    return None


def read_direction(
    fields: Dict[str, Tuple[str, int]], items: List[Item], stage: int, repo: Path, problems: List[Problem]
) -> Optional[str]:
    name = STAGE_FILES[DIRECTION_STAGE]
    found: List[Problem] = []
    direction = read_choice(DIRECTION_STAGE, fields, "direction", DIRECTIONS, found)
    if direction == "new" and not any(
        item.stage == DIRECTION_STAGE and decision_type(item) == "direction" for item in items
    ):
        found.append(Problem(
            name, fields["direction"][1],
            "direction is new, but this file holds no DECISION of type direction; record the owner's choice as one",
        ))
    design_problem = design_file_problem(repo) if direction else None
    if design_problem:
        found.append(Problem(name, fields["direction"][1], "direction is %s, but %s" % (direction, design_problem)))
    if stage >= DIRECTION_STAGE:
        problems.extend(found)
    return direction

def without_comments(lines: List[str]) -> List[str]:
    text = COMMENT.sub(lambda match: "\n" * match.group(0).count("\n"), "\n".join(lines))
    return LINE_BREAK.split(text)


def fenced_blocks(lines: List[str]) -> List[Tuple[int, str, List[Tuple[int, str]]]]:
    blocks: List[Tuple[int, str, List[Tuple[int, str]]]] = []
    fence = ""
    for number, line in enumerate(lines, start=1):
        marker = FENCE.match(line)
        if fence:
            if marker and marker.group(1).startswith(fence) and not marker.group(2).strip():
                fence = ""
            else:
                blocks[-1][2].append((number, line))
        elif marker and not (marker.group(1)[0] == "`" and "`" in marker.group(2)):
            fence = marker.group(1)
            info = marker.group(2).strip().lower()
            blocks.append((number, info.split()[0] if info else "", []))
    return blocks


def check_text_art(number: int, lines: List[str], problems: List[Problem]) -> None:
    for start, info, body in fenced_blocks(without_comments(lines)):
        sketched = info in TEXT_ART_FENCES and any(BOX_DRAWING.search(line) for _, line in body)
        boxed = info in TEXT_ART_FENCES[1:] and any(PIPE_BOX.match(line) for _, line in body)
        if sketched or boxed:
            problems.append(Problem(
                STAGE_FILES[number], start,
                "the fenced block opened here draws a screen in text; draw a screen as an HTML file in mockups/, "
                "link it, and show its screenshot here",
            ))


def check_journeys(number: int, lines: List[str], problems: List[Problem]) -> None:
    for _, info, body in fenced_blocks(without_comments(lines)):
        filled = [(line_number, line.strip()) for line_number, line in body if line.strip()]
        if info != DIAGRAM_FENCE or not filled or filled[0][1].lower() != "journey":
            continue
        for line_number, line in filled[1:]:
            if line.lower().startswith("title"):
                continue
            if line.lower().startswith("section"):
                label = line[len("section"):].strip()
            else:
                match = JOURNEY_TASK.match(line)
                if not match:
                    continue
                label = match.group(1)
            if len(label) > LONGEST_JOURNEY_LABEL:
                problems.append(Problem(
                    STAGE_FILES[number], line_number,
                    "the journey label %s has %d characters, and labels longer than %d overlap when the diagram is "
                    "drawn; shorten it and put the detail in the table under the diagram"
                    % (quoted(label), len(label), LONGEST_JOURNEY_LABEL),
                ))


def anchor_of(item_id: str) -> str:
    return item_id.lower()


def link_target(item: Item, from_stage: int) -> str:
    return "#%s" % anchor_of(item.id) if item.stage == from_stage else "%s#%s" % (file_of(item), anchor_of(item.id))


def check_undefined_ids(
    number: int, lines: List[str], items: List[Item], by_id: Dict[str, Item], problems: List[Problem]
) -> None:
    reported = {(item.line, cited) for item in items if item.stage == number for cited in item.cites}
    reported.update((item.line, item.id) for item in items if item.stage == number)
    quoted_code = {
        line_number for _, info, body in fenced_blocks(lines) if info != DIAGRAM_FENCE for line_number, _ in body
    }
    for line_number, line in enumerate(without_comments(lines), start=1):
        if line_number in quoted_code or SECTION_LINE.match(line):
            continue
        if is_table_row(line):
            reported.add((line_number, plain(unlinked(split_row(line)[0]))))
        missing: List[str] = []
        for match in ANY_ID.finditer(unlinked(line)):
            if (line_number, match.group(0)) in reported:
                continue
            if match.group(1) in KINDS and match.group(0) not in by_id and match.group(0) not in missing:
                missing.append(match.group(0))
        if missing:
            problems.append(Problem(
                STAGE_FILES[number], line_number,
                "the line names %s, which %s not defined in the record; every id the record names, in a table, a "
                "heading, a diagram or a sentence, is defined by one row" % (joined(missing, "and"),
                                                                             "is" if len(missing) == 1 else "are"),
            ))


def unlinked_citations(text: str, from_stage: int, by_id: Dict[str, Item]) -> List[str]:
    found: List[str] = []
    for match in ID.finditer(unlinked(text)):
        cited = by_id.get(match.group(0))
        if cited is None or match.group(0) in found:
            continue
        if "[%s](%s)" % (cited.id, link_target(cited, from_stage)) not in text:
            found.append(cited.id)
    return found


def check_links(
    number: int, lines: List[str], visible: List[Optional[str]], items: List[Item], by_id: Dict[str, Item],
    problems: List[Problem],
) -> None:
    name = STAGE_FILES[number]
    hint = "run design_check.py with --links to write them"
    for item in items:
        if item.stage != number or by_id.get(item.id) is not item:
            continue
        first = split_row(lines[item.line - 1])[0]
        if not any(match.group(1) == anchor_of(item.id) for match in ANCHOR.finditer(first)):
            problems.append(Problem(
                name, item.line, "%s has no anchor for links to land on, <a id=\"%s\"></a>; %s"
                % (item.id, anchor_of(item.id), hint),
            ))
        loose = unlinked_citations(item.cells.get("cites", ""), number, by_id)
        if loose:
            problems.append(Problem(
                name, item.line, "%s cites %s as plain text; every citation is a link to the row it names; %s"
                % (item.id, joined(loose, "and"), hint),
            ))
    for index, line in enumerate(visible):
        match = SECTION_LINE.match(line) if line is not None else None
        if not match or match.group(1).lower() != "rests on":
            continue
        loose = unlinked_citations(match.group(2), number, by_id)
        if loose:
            problems.append(Problem(
                name, index + 1, "the Rests on line names %s as plain text; every citation is a link to the row it "
                "names; %s" % (joined(loose, "and"), hint),
            ))


def check_technology(number: int, lines: List[str], items: List[Item], problems: List[Problem]) -> None:
    allowed = {
        item.line for item in items
        if item.stage == number and (
            item.prefix in ("FACT", "REF")
            or (item.prefix == "BRIEF" and choice(item, "kind", BRIEF_KINDS) in ("limit", "out-of-scope"))
        )
    }
    for line_number, line in enumerate(without_comments(lines), start=1):
        found = sorted(set(TECHNOLOGY.findall(line)))
        if found and line_number not in allowed:
            problems.append(Problem(
                STAGE_FILES[number], line_number,
                "the line names %s; the design record says what a person sees and does, and the full lane chooses "
                "how it is built. A technology may stand only in a FACT about what exists or a BRIEF limit the "
                "owner set" % joined(found, "and"),
            ))


class SectionText(NamedTuple):
    status: str
    text: str


def section_texts(number: int, lines: List[str], visible: List[Optional[str]]) -> Dict[str, SectionText]:
    texts: Dict[str, SectionText] = {}
    for key, (start, end) in section_bounds(STAGE_FILES[number], visible, []).items():
        body = without_comments(lines[start + 1:end])
        marks = [SECTION_LINE.match(line) for line in body]
        status = next(
            (match.group(1).lower() for match in marks if match and match.group(1).lower() != "rests on"), "written",
        )
        texts[key] = SectionText(status, "\n".join(body))
    return texts


def named_in(text: str) -> Set[str]:
    return {match.group(0) for match in ANY_ID.finditer(unlinked(text))}


def check_section_coverage(
    texts: Dict[int, Dict[str, SectionText]], by_id: Dict[str, Item], stage: int, direction: Optional[str],
    problems: List[Problem],
) -> None:
    items = list(by_id.values())
    release_one = [
        item for item in items if item.prefix == "UC" and plain(item.cells.get("release", "")) == "1"
    ]
    outcomes = [item for item in items if item.prefix == "BRIEF" and choice(item, "kind", BRIEF_KINDS) == "outcome"]
    open_beliefs = [
        item for item in items
        if is_assumption(item) and choice(item, "status", ASSUME_STATUSES) not in SETTLED_ASSUME_STATUSES
    ]
    references = [item for item in items if item.prefix == "REF"] if direction == "new" else []
    rules = (
        (3, ("Use case specifications",), release_one, "a use case of release 1 needs its specification block"),
        (4, ("Activity diagrams",), release_one, "a use case of release 1 needs its activity diagram"),
        (6, ("Visual research",), references, "with direction new, visual research answers every reference the "
                                              "owner handed over"),
        (7, ("Success metrics",), outcomes, "every outcome is measured by a success metric that names it"),
        (7, ("Validation plan", "Open design questions"), open_beliefs,
         "every open belief is tested in the validation plan or listed as an open question"),
    )
    for number, headings, wanted, reason in rules:
        if stage < number or number not in texts:
            continue
        found = [texts[number].get(screen_key(heading)) for heading in headings]
        if any(entry is None or entry.status != "written" for entry in found):
            continue
        named = set().union(*(named_in(entry.text) for entry in found if entry))
        missing = [item.id for item in wanted if item.id not in named]
        if missing:
            problems.append(Problem(
                STAGE_FILES[number], 0,
                "%s does not name %s; %s" % (joined(["\"%s\"" % heading for heading in headings], "or"),
                                            joined(missing, "and"), reason),
            ))


def link_path(target: str) -> str:
    return target.split("#", 1)[0]


def html_problem(target: str, directory: Path) -> Optional[str]:
    path = link_path(target)
    if not path.lower().endswith(".html"):
        return "%s is not an .html file" % quoted(path)
    full = directory / path
    if path.startswith("/") or not is_inside(str(full), str(directory)):
        return "%s is not inside the record folder" % quoted(path)
    if not full.is_file():
        return "%s does not exist" % quoted(path)
    return None


def check_mockup_sections(
    texts: Dict[int, Dict[str, SectionText]], directory: Path, stage: int, problems: List[Problem]
) -> None:
    for number, heading in ((4, "Layout proposals"), (6, "Tuning")):
        entry = texts.get(number, {}).get(screen_key(heading))
        if stage < number or entry is None or entry.status != "written":
            continue
        targets = [match.group(3) for match in LINK.finditer(entry.text) if not match.group(1)]
        pages = [target for target in targets if link_path(target).lower().endswith(".html")]
        if not pages:
            problems.append(Problem(
                STAGE_FILES[number], 0,
                "\"%s\" links no HTML page; build it as an .html file in the record folder, link it, and show its "
                "screenshot" % heading,
            ))
        for target in pages:
            problem = html_problem(target, directory)
            if problem:
                problems.append(Problem(STAGE_FILES[number], 0, "\"%s\" links a page that fails: %s" % (heading, problem)))


def screen_blocks(text: str) -> List[Tuple[str, List[str]]]:
    blocks: List[Tuple[str, List[str]]] = []
    for line in text.splitlines():
        heading = re.match(r"^###\s+(.*?)\s*#*\s*$", line)
        if heading:
            blocks.append((plain(heading.group(1)), []))
        elif blocks:
            blocks[-1][1].append(line)
    return blocks


def screen_table(lines: List[str]) -> Optional[Tuple[List[str], List[List[str]]]]:
    rows = [split_row(line) for line in lines if is_table_row(line) and not is_delimiter_row(line)]
    for index, row in enumerate(rows):
        if [plain(cell).lower() for cell in row[:2]] == ["#", "element"]:
            return [plain(cell) for cell in row], rows[index + 1:]
    return None


def screen_page_marks(title: str, lines: List[str], directory: Path, problems: List[Problem]) -> Optional[Set[str]]:
    where = "\"Screens\", %s" % quoted(title)
    pages = sorted({link_path(m.group(3)) for m in LINK.finditer("\n".join(lines))
                    if link_path(m.group(3)).lower().endswith(".html")})
    if len(pages) != 1:
        problems.append(Problem(STAGE_FILES[6], 0, "%s links %d HTML pages; link exactly one, the screen's page"
                                % (where, len(pages))))
        return None
    problem = html_problem(pages[0], directory)
    if problem:
        problems.append(Problem(STAGE_FILES[6], 0, "%s links a page that fails: %s" % (where, problem)))
        return None
    return set(MARK.findall((directory / pages[0]).read_text(encoding="utf-8", errors="replace")))


def check_screen_rows(
    title: str, lines: List[str], marks: Optional[Set[str]], by_id: Dict[str, Item], problems: List[Problem]
) -> None:
    name, where = STAGE_FILES[6], "\"Screens\", %s" % quoted(title)
    table = screen_table(lines)
    if table is None:
        problems.append(Problem(name, 0, "%s has no table of numbered components; write one with the columns %s"
                                % (where, ", ".join(SCREEN_TABLE_COLUMNS))))
        return
    header, rows = table
    lowered = [column.lower() for column in header]
    missing = [column for column in SCREEN_TABLE_COLUMNS if column.lower() not in lowered]
    if missing:
        problems.append(Problem(name, 0, "%s: the table lacks the column%s %s"
                                % (where, "s" if len(missing) > 1 else "", ", ".join(missing))))
        return
    numbers: List[str] = []
    for row in rows:
        cells = {column: (row[index] if index < len(row) else "") for index, column in enumerate(lowered)}
        number = plain(cells["#"])
        numbers.append(number)
        blank = [column for column in SCREEN_TABLE_COLUMNS[1:] if is_blank(cells[column.lower()])]
        if blank:
            problems.append(Problem(name, 0, "%s, row %s leaves %s empty" % (where, quoted(number), ", ".join(blank))))
        if not is_blank(cells["evidence"]) and not any(found in by_id for found in named_in(cells["evidence"])):
            problems.append(Problem(
                name, 0, "%s, row %s names no item in Evidence; cite the facts, requirements, references or "
                "decisions it rests on" % (where, quoted(number)),
            ))
    if numbers != [str(n) for n in range(1, len(numbers) + 1)]:
        problems.append(Problem(name, 0, "%s numbers its rows %s; number them 1 to %d in order"
                                % (where, ", ".join(numbers) or "not at all", len(numbers))))
    if marks is None:
        return
    unmarked = [n for n in numbers if n not in marks]
    unlisted = sorted(marks - set(numbers), key=int)
    if unmarked:
        problems.append(Problem(
            name, 0, "%s: the page has no element with data-mark=\"%s\"; mark each numbered component on the page"
            % (where, "\", \"".join(unmarked)),
        ))
    if unlisted:
        problems.append(Problem(
            name, 0, "%s: the page marks %s, which the table has no row for; justify every marked component"
            % (where, ", ".join(unlisted)),
        ))


def check_screen_tables(
    texts: Dict[int, Dict[str, SectionText]], items: List[Item], by_id: Dict[str, Item], directory: Path,
    stage: int, problems: List[Problem],
) -> None:
    entry = texts.get(6, {}).get(screen_key("Screens"))
    if stage < 6 or entry is None or entry.status == "same as":
        return
    blocks = screen_blocks(entry.text)
    drawn = {screen_key(title) for title, _ in blocks}
    screens: List[str] = []
    for item in items:
        screen = plain(item.cells.get("screen", ""))
        if item.prefix == "STATE" and screen and screen_key(screen) not in {screen_key(s) for s in screens}:
            screens.append(screen)
    for screen in screens:
        if screen_key(screen) not in drawn:
            problems.append(Problem(
                STAGE_FILES[6], 0,
                "\"Screens\" has no \"### %s\"; draw every screen of the STATE rows in full, with its page and its "
                "table of numbered components" % screen,
            ))
    for title, lines in blocks:
        check_screen_rows(title, lines, screen_page_marks(title, lines, directory, problems), by_id, problems)


def check_state_mockups(items: List[Item], directory: Path, stage: int, problems: List[Problem]) -> None:
    ((column, first_stage, hint),) = LATE_CELLS["STATE"]
    if stage < first_stage:
        return
    pages: Dict[str, str] = {}
    for item in items:
        if item.prefix != "STATE":
            continue
        mockup = item.cells.get(column, "")
        if is_blank(mockup):
            problems.append(missing_cell(item, column, hint))
            continue
        link = LINK.search(mockup)
        target = link.group(3) if link else plain(mockup).split()[0]
        problem = html_problem(target, directory)
        if problem is None:
            path = link_path(target)
            if path not in pages:
                pages[path] = (directory / path).read_text(encoding="utf-8", errors="replace")
            if not re.search(r"\bid\s*=\s*[\"']%s[\"']" % re.escape(anchor_of(item.id)), pages[path]):
                problem = "%s holds no element with id=\"%s\"" % (quoted(path), anchor_of(item.id))
        if problem:
            problems.append(Problem(
                file_of(item), item.line,
                "%s has a Mockup that fails: %s; each state is drawn in an HTML mockup, in an element whose id is "
                "the state's id" % (item.id, problem),
            ))


VOID_TAGS = ("area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr")


class KitReader(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.stack: List[Optional[str]] = []
        self.found: Dict[str, Set[str]] = {}

    def handle_starttag(self, tag: str, attrs: List[Tuple[str, Optional[str]]]) -> None:
        values = dict(attrs)
        component = values.get("data-component")
        current = screen_key(component) if component is not None else (self.stack[-1] if self.stack else None)
        if current is not None:
            states = self.found.setdefault(current, set())
            if values.get("data-state") is not None:
                states.add(screen_key(values["data-state"] or ""))
        if tag not in VOID_TAGS:
            self.stack.append(current)

    def handle_startendtag(self, tag: str, attrs: List[Tuple[str, Optional[str]]]) -> None:
        self.handle_starttag(tag, attrs)
        if tag not in VOID_TAGS and self.stack:
            self.stack.pop()

    def handle_endtag(self, tag: str) -> None:
        if tag not in VOID_TAGS and self.stack:
            self.stack.pop()


def design_components(repo: Path) -> List[Tuple[str, List[str]]]:
    lines = read_lines(repo / PRODUCT_DESIGN_FILE) or []
    found: List[Tuple[str, List[str]]] = []
    for table in find_tables(visible_lines(lines)[0]):
        if "component" not in table.positions or "states" not in table.positions:
            continue
        for _, row in table.rows:
            name = plain(cell_at(row, table.positions["component"]))
            if is_blank(name):
                continue
            states = [
                plain(state) for state in re.split(r",|;|\band\b", cell_at(row, table.positions["states"]))
                if not is_blank(state)
            ]
            found.append((name, states))
    return found


def check_kit(repo: Path, stage: int, present: Sequence[int], problems: List[Problem]) -> None:
    if stage < KIT_STAGE or KIT_STAGE not in present:
        return
    name = STAGE_FILES[KIT_STAGE]
    path = repo / PRODUCT_KIT_FILE
    if not path.is_file() or not is_inside(str(path), str(repo)):
        problems.append(Problem(
            name, 0,
            "%s does not exist under the repository root; after the tokens, build the component kit there: every "
            "component of DESIGN.md in every state it lists" % PRODUCT_KIT_FILE,
        ))
        return
    reader = KitReader()
    reader.feed(path.read_text(encoding="utf-8", errors="replace"))
    for component, states in design_components(repo):
        shown = reader.found.get(screen_key(component))
        if shown is None:
            problems.append(Problem(
                name, 0, "the component %s of DESIGN.md is not in %s; give it an element with "
                "data-component=\"%s\"" % (quoted(component), PRODUCT_KIT_FILE, component),
            ))
            continue
        missing = [state for state in states if screen_key(state) not in shown]
        if missing:
            problems.append(Problem(
                name, 0, "the component %s in %s does not show %s; give each state an element with data-state "
                "inside the component" % (quoted(component), PRODUCT_KIT_FILE, joined(missing, "and")),
            ))


def check_entry(directory: Path, stage: int, present: Sequence[int], problems: List[Problem]) -> None:
    if stage < ENTRY_STAGE or ENTRY_STAGE not in present:
        return
    path = directory / ENTRY_FILE
    lines = read_lines(path) if path.is_file() else None
    if lines is None:
        problems.append(Problem(
            ENTRY_FILE, 0,
            "the record has no %s; write it from the template, so a build can start from this folder alone"
            % ENTRY_FILE,
        ))
        return
    targets = {
        os.path.normpath(link_path(match.group(3))): number
        for number, line in enumerate(without_comments(lines), start=1)
        for match in LINK.finditer(line)
        if "://" not in match.group(3) and link_path(match.group(3))
    }
    for target, number in sorted(targets.items(), key=lambda entry: entry[1]):
        if not os.path.exists(os.path.join(str(directory), target)):
            problems.append(Problem(ENTRY_FILE, number, "the link to %s leads nowhere" % quoted(target)))
    for wanted in ENTRY_LINKS:
        if os.path.normpath(wanted) not in targets:
            problems.append(Problem(ENTRY_FILE, 0, "%s does not link %s; a build reads it first" % (ENTRY_FILE, wanted)))


def protected_spans(line: str) -> List[Tuple[int, int]]:
    spans = [match.span() for pattern in (LINK, ANCHOR) for match in pattern.finditer(line)]
    spans.extend(match.span() for match in re.finditer(r"`[^`]*`", line))
    return spans


def linked_line(line: str, number: int, by_id: Dict[str, Item], own: Optional[Item]) -> str:
    if own is not None:
        cells = UNESCAPED_PIPE.split(line)
        position = 1 if line.strip().startswith("|") else 0
        first = ANCHOR.sub("", cells[position]).strip()
        cells[position] = " <a id=\"%s\"></a>%s " % (anchor_of(own.id), first)
        line = "|".join(cells)
    line = re.sub(
        r"`\*{0,2}([A-Z][A-Z0-9]*-\d+)\*{0,2}`",
        lambda match: match.group(1) if match.group(1) in by_id else match.group(0), line,
    )
    spans = protected_spans(line)
    if own is not None:
        spans.append((0, len("|".join(UNESCAPED_PIPE.split(line)[:position + 1]))))
    pieces: List[str] = []
    last = 0
    for match in ANY_ID.finditer(line):
        cited = by_id.get(match.group(0))
        if cited is None or any(start <= match.start() < end for start, end in spans):
            continue
        pieces.append(line[last:match.start()])
        pieces.append("[%s](%s)" % (cited.id, link_target(cited, number)))
        last = match.end()
    pieces.append(line[last:])
    return "".join(pieces)


def link_record(directory: Path) -> List[str]:
    sources: Dict[int, List[str]] = {}
    items: List[Item] = []
    for number, name in STAGE_FILES.items():
        path = directory / name
        lines = read_lines(path) if path.is_file() and is_inside(str(path), str(directory)) else None
        if lines is None:
            continue
        sources[number] = lines
        items.extend(read_items(number, find_tables(visible_lines(lines)[0]), []))
    by_id: Dict[str, Item] = {}
    for item in items:
        by_id.setdefault(item.id, item)
    changed: List[str] = []
    for number, lines in sources.items():
        visible = visible_lines(lines)[0]
        rows = {item.line: item for item in by_id.values() if item.stage == number}
        out = [
            line if visible[index] is None else linked_line(line, number, by_id, rows.get(index + 1))
            for index, line in enumerate(lines)
        ]
        if out != lines:
            (directory / STAGE_FILES[number]).write_text("\n".join(out), encoding="utf-8")
            changed.append(STAGE_FILES[number])
    return changed


def ordered(problems: List[Problem]) -> List[Problem]:
    rank = {name: stage for stage, name in STAGE_FILES.items()}
    return sorted(problems, key=lambda problem: (rank.get(problem.file, len(rank) + 1), problem.file, problem.line))


def issues_with(items: List[Item], status: str) -> List[Dict[str, Any]]:
    return [{"id": item.id, "severity": severity_of(item)} for item in items if has_issue_status(item, status)]


def screens_by_musts(items: List[Item], by_id: Dict[str, Item]) -> List[Dict[str, Any]]:
    names: Dict[str, str] = {}
    musts: Dict[str, Set[str]] = {}
    for item in items:
        screen = item.cells.get("screen", "")
        if item.prefix != "STEP" or is_blank(screen):
            continue
        key = screen_key(screen)
        names.setdefault(key, plain(screen))
        musts.setdefault(key, set()).update(
            cited_id for cited_id in cited_ids(item, ("REQ",))
            if cited_id in by_id and choice(by_id[cited_id], "priority", PRIORITIES) == "must"
        )
    ranked = sorted(names, key=lambda key: -len(musts[key]))
    return [{"screen": names[key], "musts": len(musts[key])} for key in ranked]


def summarise(
    stage: int, size: Optional[str], direction: Optional[str], by_id: Dict[str, Item], sections: List[Dict[str, str]]
) -> Dict[str, Any]:
    items = list(by_id.values())
    return {
        "stage": stage,
        "size": size,
        "items": {prefix: sum(1 for item in items if item.prefix == prefix) for prefix in PREFIXES},
        "decisions": {basis: sum(1 for item in items if decision_type(item) == basis) for basis in DECISION_TYPES},
        "direction": direction,
        "open_assumptions": [
            item.id for item in items
            if is_assumption(item) and choice(item, "status", ASSUME_STATUSES) not in SETTLED_ASSUME_STATUSES
        ],
        "unvalidated_requirements": [
            item.id for item in items if item.prefix == "REQ" and are_all(item.cites, by_id, is_assumption)
        ],
        "open_issues": issues_with(items, "open"),
        "accepted_issues": issues_with(items, "accepted"),
        "screens": screens_by_musts(items, by_id),
        "sections_not_written": [
            "%s: %s (%s)" % (entry["file"], entry["section"], entry["status"])
            for entry in sections if entry["status"] != "written"
        ],
    }


IMAGE_SUFFIXES = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".avif")
PAGE_SUFFIXES = (".md", ".html", ".css", ".js")


def record_images(directory: Path) -> List[Path]:
    return sorted(
        (
            path for path in directory.rglob("*")
            if path.suffix.lower() in IMAGE_SUFFIXES and path.is_file() and is_inside(str(path), str(directory))
        ),
        key=lambda path: (len(path.name), path.as_posix()),
    )


def page_text(directory: Path) -> str:
    pages = [path for path in directory.rglob("*") if path.suffix.lower() in PAGE_SUFFIXES]
    pages += [path for path in directory.parent.glob("*") if path.suffix.lower() in PAGE_SUFFIXES]
    texts = []
    for path in pages:
        if path.is_file():
            texts.append(path.read_text(encoding="utf-8", errors="replace"))
    return "\n".join(texts)


def check_images(directory: Path, problems: List[Problem]) -> None:
    images = record_images(directory)
    if not images:
        return
    text = page_text(directory)
    first_with: Dict[str, str] = {}
    for path in images:
        name = path.relative_to(directory).as_posix()
        if any(character.isspace() for character in path.name):
            problems.append(Problem(
                name, 0, "the file name holds a space, as a second save of a screenshot gets; rename it, or delete "
                "it if it is a copy",
            ))
            continue
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest in first_with:
            problems.append(Problem(
                name, 0, "the image has the same bytes as %s; keep one and link that" % first_with[digest],
            ))
            continue
        first_with[digest] = name
        if path.name not in text:
            problems.append(Problem(
                name, 0, "no page of the record names this image; link it where it belongs, or delete it",
            ))


def check_record(
    directory: Path, repo: Path, requested_stage: Optional[int] = None
) -> Tuple[Dict[str, Any], List[Item], Dict[int, Dict[str, Tuple[str, int]]]]:
    problems: List[Problem] = []
    sources: Dict[int, List[str]] = {}
    for number, name in STAGE_FILES.items():
        path = directory / name
        if not path.is_file():
            continue
        if not is_inside(str(path), str(directory)):
            problems.append(Problem(name, 0, "file leads outside the record folder through a link, so it is not read"))
            sources[number] = []
            continue
        lines = read_lines(path)
        if lines is None:
            problems.append(Problem(name, 0, "file cannot be read"))
        sources[number] = lines or []
    stage = requested_stage or max(sources, default=1)
    for number in range(1, stage + 1):
        if number not in sources:
            problems.append(Problem(
                STAGE_FILES[number], 0,
                "file is missing; a check at stage %d needs every stage file up to %s" % (stage, STAGE_FILES[stage]),
            ))
    fields: Dict[int, Dict[str, Tuple[str, int]]] = {}
    tables: Dict[int, List[Table]] = {}
    visible: Dict[int, List[Optional[str]]] = {}
    items: List[Item] = []
    for number, lines in sources.items():
        fields[number] = front_matter(lines)
        visible[number], unclosed = visible_lines(lines)
        problems.extend(Problem(STAGE_FILES[number], line, message) for line, message in unclosed)
        tables[number] = find_tables(visible[number])
        check_loose_rows(number, visible[number], tables[number], problems)
        items.extend(read_items(number, tables[number], problems))
    size = read_choice(1, fields[1], "size", SIZES, problems) if 1 in sources else None
    by_id = check_placement(items, problems)
    check_stage_items(items, stage, sorted(sources), problems)
    check_cells(items, problems)
    if 1 in sources:
        check_frame(items, problems)
    check_texts(items, problems)
    check_citations(items, by_id, problems)
    check_fact_sources(items, repo, RESULT_STAGE in sources, problems)
    check_evidence(items, directory, repo, problems)
    check_synthetic_count(items, problems)
    check_synthetic_evidence(items, by_id, problems)
    check_assumed_musts(items, by_id, stage, problems)
    check_out_steps(items, by_id, stage, problems)
    check_decision_types(items, by_id, problems)
    check_coverage(items, by_id, stage, list(sources), problems)
    check_decisions(items, stage, size, list(sources), problems)
    check_screens(items, tables.get(SCREEN_STAGE, []), stage, problems)
    check_blocking_issues(by_id, stage, problems)
    check_results(items, stage, problems)
    sections: List[Dict[str, str]] = []
    texts: Dict[int, Dict[str, SectionText]] = {}
    for number in sorted(sources):
        if number <= stage:
            sections.extend(check_artifacts(number, sources[number], visible[number], by_id, directory, repo, problems))
        texts[number] = section_texts(number, sources[number], visible[number])
        check_text_art(number, sources[number], problems)
        check_journeys(number, sources[number], problems)
        check_undefined_ids(number, sources[number], items, by_id, problems)
        check_links(number, sources[number], visible[number], items, by_id, problems)
        if number < RESULT_STAGE:
            check_technology(number, sources[number], items, problems)
    check_state_mockups(items, directory, stage, problems)
    check_mockup_sections(texts, directory, stage, problems)
    check_screen_tables(texts, items, by_id, directory, stage, problems)
    direction: Optional[str] = None
    if DIRECTION_STAGE in sources:
        direction = read_direction(fields[DIRECTION_STAGE], items, stage, repo, problems)
        if direction == "new" and stage >= DIRECTION_STAGE:
            check_directions(tables[DIRECTION_STAGE], directory, repo, problems)
    check_dates(fields, stage, list(sources), direction, problems)
    check_section_coverage(texts, by_id, stage, direction, problems)
    check_kit(repo, stage, list(sources), problems)
    check_entry(directory, stage, list(sources), problems)
    check_images(directory, problems)
    if stage >= CONTRAST_STAGE and CONTRAST_STAGE in sources:
        check_contrast(directory, repo, fields[CONTRAST_STAGE].get("tokens"), tables[CONTRAST_STAGE], problems)
    result = {
        "stage": stage,
        "size": size,
        "problems": [problem._asdict() for problem in ordered(problems)],
        "summary": summarise(stage, size, direction, by_id, sections),
    }
    return result, items, fields


def listed(entries: List[str]) -> str:
    return ", ".join(entries) or "none"


def printable(text: str) -> str:
    return "".join(char if char.isprintable() else char.encode("unicode_escape").decode("ascii") for char in text)


def issue_list(issues: List[Dict[str, Any]]) -> str:
    return listed([
        "%s (severity %s)" % (issue["id"], "unknown" if issue["severity"] is None else issue["severity"])
        for issue in issues
    ])


def text_report(result: Dict[str, Any]) -> List[str]:
    summary = result["summary"]
    count = len(result["problems"])
    verdict = "no problems" if not count else "%d problem%s" % (count, "" if count == 1 else "s")
    lines = ["%s:%d: %s" % (problem["file"], problem["line"], problem["message"]) for problem in result["problems"]]
    lines.append("stage %d, size %s: %s" % (summary["stage"], summary["size"] or "unknown", verdict))
    lines.append("items: %s" % ", ".join("%s %d" % entry for entry in summary["items"].items()))
    lines.append("decisions: %s" % ", ".join("%s %d" % entry for entry in summary["decisions"].items()))
    lines.append("visual direction: %s" % (summary["direction"] or "none"))
    lines.append("open assumptions: %s" % listed(summary["open_assumptions"]))
    lines.append("unvalidated requirements: %s" % listed(summary["unvalidated_requirements"]))
    for status in ("open", "accepted"):
        lines.append("%s issues: %s" % (status, issue_list(summary["%s_issues" % status])))
    lines.append("screens by must requirements: %s" % listed([
        "%s %d" % (screen["screen"], screen["musts"]) for screen in summary["screens"]
    ]))
    lines.append("sections not written: %s" % listed(summary["sections_not_written"]))
    return [printable(line) for line in lines]


def table_row(cells: Sequence[str]) -> str:
    escaped = (printable(value).replace("|", "\\|") for value in cells)
    return "|" + "|".join(" %s " % value if value else " " for value in escaped) + "|"


def id_number(item: Item) -> Tuple[int, str]:
    digits = item.id.rsplit("-", 1)[1].lstrip("0")
    return len(digits), digits


def citing(by_id: Dict[str, Item], prefix: str, cited: Sequence[str]) -> List[str]:
    found = [item for item in by_id.values() if item.prefix == prefix and set(cited).intersection(item.cites)]
    return [item.id for item in sorted(found, key=id_number)]


def holds(items: List[Item], stage: int) -> str:
    counts = [(prefix, sum(1 for item in items if item.stage == stage and item.prefix == prefix)) for prefix in PREFIXES]
    sections = "its sections" if stage in PRODUCED and not PRODUCED[stage] else "nothing yet"
    return ", ".join("%d %s" % (count, prefix) for prefix, count in counts if count) or sections


def dated(fields: Dict[str, Tuple[str, int]], stage: int) -> str:
    days = [(step.key, fields.get(step.key, ("", 0))[0]) for step in DATED_STEPS if step.stage == stage]
    return ", ".join("%s %s" % (key, day) for key, day in days if is_date(day))


def linked_ids(ids: Sequence[str], by_id: Dict[str, Item]) -> str:
    return listed(["[%s](%s)" % (cited, link_target(by_id[cited], 0)) if cited in by_id else cited for cited in ids])


def index_page(
    name: str, result: Dict[str, Any], items: List[Item], fields: Dict[int, Dict[str, Tuple[str, int]]]
) -> List[str]:
    summary = result["summary"]
    count = len(result["problems"])
    verdict = "no problems." if not count else "%d problem%s. Run the check without `--index` to list them." % (
        count, "" if count == 1 else "s",
    )
    by_id = {item.id: item for item in reversed(items)}
    lines = [
        "# Design record: %s" % printable(name),
        "",
        "Written by the design check from the stage files. Do not edit it: run the check with `--index` again.",
        "",
        "Checked up to stage %d, size %s: %s" % (summary["stage"], summary["size"] or "unknown", verdict),
        "",
        "| Stage | Page | Holds | Dated |",
        "|---|---|---|---|",
    ]
    lines.extend(
        table_row([str(stage), "[%s](%s)" % (STAGE_TITLES[stage], STAGE_FILES[stage]), holds(items, stage),
                   dated(fields[stage], stage)])
        for stage in sorted(fields)
    )
    lines.extend(["", "## From each requirement to what was built", "",
                  "| Requirement | Priority | Rests on | Steps | States | Specification | Checks |",
                  "|---|---|---|---|---|---|---|"])
    for requirement in sorted((item for item in by_id.values() if item.prefix == "REQ"), key=id_number):
        steps = citing(by_id, "STEP", [requirement.id])
        states = citing(by_id, "STATE", steps)
        specs = citing(by_id, "SPEC", states)
        lines.append(table_row([
            "%s: %s" % (linked_ids([requirement.id], by_id), unlinked(plain(requirement.cells.get("requirement", "")))),
            plain(requirement.cells.get("priority", "")), linked_ids(list(requirement.cites), by_id),
            linked_ids(steps, by_id), linked_ids(states, by_id), linked_ids(specs, by_id),
            linked_ids(citing(by_id, "CHECK", specs), by_id),
        ]))
    lines.extend(["", "## Still open", ""] + [printable(line) for line in (
        "- Beliefs not yet tested: %s" % listed(summary["open_assumptions"]),
        "- Requirements that rest on beliefs only: %s" % listed(summary["unvalidated_requirements"]),
        "- Issues open: %s" % issue_list(summary["open_issues"]),
        "- Issues accepted and not fixed: %s" % issue_list(summary["accepted_issues"]),
        "- Sections taken from an earlier record or not needed: %s" % listed(summary["sections_not_written"]),
    )])
    return lines


def default_repo(directory: Path) -> Path:
    for candidate in (directory, *directory.parents):
        if (candidate / ".git").exists():
            return candidate
    return Path.cwd().resolve()


def write_out(text: str) -> None:
    encoding = getattr(sys.stdout, "encoding", None) or "utf-8"
    sys.stdout.write(text.encode(encoding, "backslashreplace").decode(encoding) + "\n")


def folder_error(message: str, as_json: bool) -> int:
    if as_json:
        write_out(json.dumps({"error": message}, indent=2))
    else:
        sys.stderr.write("design_check.py: %s\n" % message)
    return 2


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Check a design record folder.")
    parser.add_argument("--dir", required=True, help="design record folder")
    parser.add_argument(
        "--stage", type=int, choices=sorted(STAGE_FILES), metavar="N",
        help="check the record as complete up to this stage, 1 to 8 (default: the highest stage file present)",
    )
    parser.add_argument(
        "--repo", default=None,
        help="repository root (default: nearest parent of --dir that contains .git, else the current directory)",
    )
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--json", action="store_true", help="print one JSON object")
    output.add_argument("--index", action="store_true", help="print a Markdown page of the record instead of the report")
    output.add_argument(
        "--links", action="store_true",
        help="write the record's links: an anchor on every item row and a link for every id it names, then check",
    )
    args = parser.parse_args(argv)
    directory = Path(args.dir).resolve()
    if not directory.is_dir():
        return folder_error("--dir is not a folder", args.json)
    repo = Path(args.repo).resolve() if args.repo else default_repo(directory)
    if not repo.is_dir():
        return folder_error("--repo is not a folder", args.json)
    if args.links:
        for name in link_record(directory):
            sys.stderr.write("design_check.py: wrote the links of %s\n" % name)
    result, items, fields = check_record(directory, repo, args.stage)
    if args.json:
        write_out(json.dumps(result, indent=2))
    elif args.index:
        write_out("\n".join(index_page(directory.name, result, items, fields)))
    else:
        write_out("\n".join(text_report(result)))
    return 1 if result["problems"] else 0


if __name__ == "__main__":
    sys.exit(main())
