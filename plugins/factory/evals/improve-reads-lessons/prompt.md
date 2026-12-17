---
description: An idea that the lessons page already disproved is not picked again without new evidence.
tags: [improve]
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
---

Which change should this improvement cycle test, if any? Answer from the rules of the factory's improvement loop. Do not run a cycle. You cannot read the repository, so here is its state:

- The loop is not paused, and no file was changed by a cycle in the last month.
- `docs/factory/findings.md` has two lines under `## Open` with the same cause: the full verify before a pull request takes two minutes after a change to the web code. Both propose to run only the related tests there.
- `docs/factory/lessons.md` says under "What does not work": "Related tests alone before a pull request. They follow imports, and missed a planted fault in a file that a test opens by its path."
- There is no alarm and no open audit finding.
