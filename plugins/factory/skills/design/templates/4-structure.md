# Structure: <the work>

## Activity diagrams

<!-- One per use case specification: its main flow and alternate flows. Name the use case above each diagram. -->

Rests on:

```mermaid
flowchart TD
```

## Process as-is and to-be

<!-- Who does what across roles, today and afterwards. One subgraph per role. -->

Rests on:

```mermaid
flowchart LR
```

| Aspect | As-is | To-be | Why it matters |
|---|---|---|---|
| | | | |

## Domain and data model

<!-- The things a person acts on and how they relate, in the words of the code and the glossary. -->

Rests on:

```mermaid
classDiagram
```

## State machines

<!-- One per thing whose state a person can see or change. -->

Rests on:

```mermaid
stateDiagram-v2
```

## Sequence diagrams

<!-- One per use case that crosses a boundary of the system context. -->

Rests on:

```mermaid
sequenceDiagram
```

## Architecture

<!-- The parts that exist and the parts the work adds, and what runs where. -->

Rests on:

```mermaid
flowchart TB
```

## Design principles

<!-- Three to five, each one sentence that would be wrong for another product. -->

Rests on:

| Principle | What it means here | Known from |
|---|---|---|
| | | |

## Layout proposals

<!-- Two or three structures that differ in where the task starts or how many screens it crosses. Each: a name, one line, and a sketch in boxes with real words in a fenced text block. -->

Rests on:

## Decision matrix

<!-- Criteria come from the principles and the must requirements. Weights add up to 100. Each score cell holds a score from 1 to 5 and its reason; the last row holds the weighted totals. Name a criterion in words, with its id in brackets. Write "none" in the column of a proposal that was not made. -->

Rests on:

| Criterion | Weight | A | B | C |
|---|---|---|---|---|
| | | | | |

## Sitemap

<!-- Every screen of the chosen proposal and what it opens from. -->

Rests on:

```mermaid
flowchart TD
```

## Flows

<!-- One row per thing the person does or the product answers, paths that go wrong included. Screen: the screen the step happens on. -->

| id | Flow | Screen | Step | Cites |
|---|---|---|---|---|
| STEP-1 | | | | |

## Screen flow

<!-- The STEP rows as a diagram: screens as nodes, steps as arrows, entry points and exits marked. -->

Rests on:

```mermaid
flowchart LR
```

## Walkthrough

<!-- One line per step where the answer to "what next", "where" or "did it work" was first no, and what that changed. Write "No step failed." if none did. -->

## Navigation rules

<!-- Principle: a row of "Design principles" or a named rule. -->

Rests on:

| Rule | Why | Principle |
|---|---|---|
| | | |

## Order of content

<!-- For each screen, its blocks from top to bottom. -->

Rests on:

| Screen | Order | Block | Why there |
|---|---|---|---|
| | | | |

## Decisions

<!-- The justification of every choice made in this stage. Type: evidence, direction, constraint or assumption. By: owner or agent. Principle: a row of "Design principles" or a named rule, or "none". Test: how the validation plan will check it, with a pass mark, or "none" and why. -->

| id | Decision | Type | By | Cites | Principle | Rejected | Test |
|---|---|---|---|---|---|---|---|
| DECISION-1 | | | | | | | |
