---
status: accepted
date: 2026-12-13
---

# One short root instruction file instead of one per directory

An instruction file is loaded into every session, so each line costs context on every request, relevant or not. A product repo gets one `AGENTS.md` of at most 150 lines, a `CLAUDE.md` that imports it, and path-scoped rules for anything that applies to only part of the tree. A directory gets its own instruction file only when it truly differs: another language or toolchain, generated code, a protected test suite, migrations, infrastructure or vendored code.

## Considered options

- `AGENTS.md` in every directory: it looks thorough. In Claude Code a nested file loads only when a file in that directory is read, is skipped when a `CLAUDE.md` sits beside it, and drops out after the conversation is compacted. The rules would arrive unpredictably.
- One long root file: everything always loads, and the lines that matter drown.
- One short root file plus scoped rules (chosen).

## Consequences

- `scripts/check_repo.py` and the audit flag a root instruction file of more than 150 lines.
- A rule is added to `AGENTS.md` only after an agent got the same thing wrong twice, and a lint rule or a test is preferred to a sentence.
- The root file holds what an agent cannot work out from the code: the commands, the lanes, and the rules that are easy to get wrong.

## Evidence

- Gloaguen and others, "Evaluating AGENTS.md" (arXiv 2602.11988, 2026): context files gave no general gain in task success and raised inference cost by more than 20%. Agents did follow the instructions, so the files are useful mainly for practices an agent would not guess. <https://arxiv.org/abs/2602.11988>
- Khatri, "Do Context Files Help Coding Agents? A Two-Agent Ablation Study" (arXiv 2607.27250, 2026): 288 runs of 17 real tasks with two agents. The context strategy did not measurably change correctness; failures came from implementation skill, not from missing knowledge of the repository. <https://arxiv.org/abs/2607.27250>
