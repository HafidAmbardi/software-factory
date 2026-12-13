# Findings

Things that went wrong while working in this repository: a bug that a check should have caught, a correction you had to give an agent, a review that needed extra rounds. One line each.

The improvement cycle (`/factory:improve`) reads this file. It acts on a cause only when the cause shows up at least twice, so write a finding down even when it looks like a one-off.

Format: `- YYYY-MM-DD | area | what happened | where it happened`

## Open

## Handled

- 2026-12-13 | hook design | the first design of the Stop hook never verified committed work, and it read an input flag that would have limited it to one block; the worker that implemented it found both, no check did | docs/reference.md section 4 -> experiment 0001
- 2026-12-13 | script contracts | the first contracts for the four scripts left output shapes and error cases undefined, so each implementer had to choose and report back (44 deviations in all) | docs/reference.md section 5 -> experiment 0001
- 2026-12-14 | hook design | the Stop hook would have blocked an agent that was only asked a question in a repository with failing work in progress, and pushed it to edit work that was not its own; found by reading the code, no test covered it | plugins/factory/hooks/verify_on_stop.py -> experiment 0001
- 2026-12-14 | metrics | the metrics script skipped subagent transcripts and counted system notices as typed prompts, so both cost numbers were wrong; found by comparing its output with the transcripts, no test covered it | plugins/factory/skills/improve/scripts/collect_metrics.py -> experiment 0001
- 2026-12-14 | review | one `/code-review` round found ten defects in the hooks and scripts that the unit tests had passed, among them a verify command wrongly reported as missing and a default branch read from the checked-out branch | plugins/factory/hooks, plugins/factory/skills -> experiment 0001
