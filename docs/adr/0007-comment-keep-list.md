---
status: accepted
date: 2026-12-13
---

# Delete comments except five kinds

Agents read comments as facts. A stale or wrong comment misleads them more than a missing one, and agents add comments of their own that restate the code. The factory adopts the keep-list from Lauren Tan's pstack: licence headers, behaviour forced by something outside our control, suppressions that name their rule and reason, doc comments on public interfaces, and links to an issue or specification. Everything else is deleted, and a surprise in our own code is fixed in the code. This replaces the looser advice in the first research report, which was to keep any comment that explains why.

## Considered options

- Keep every comment that explains why: the judgement call is too wide. Most such comments describe a surprise that a better name or type would remove.
- Delete all comments: loses the few that carry facts the code cannot.
- The five-kind keep-list (chosen).

## Consequences

- The list is written into `CODING_STANDARDS.md`, which the spec-and-standards reviewer reads at every review.
- Lint rules catch what a machine can: commented-out code, `TODO` comments, blanket suppressions, and suppressions that do nothing. The language playbooks name the rules.
- `/pstack:no-comments` is available for a one-off sweep of an existing codebase. It first turns "do not change this" comments into a type, a test or a lint rule.
- In this repository the module docstring of a script or hook counts as the fourth kind, because it states the command line or the hook contract.

## Evidence

- Pan, Sun, Zhang, Lo and Du, "What Makes Comments Help Code Generation?" (arXiv 2609.09242, 2026): on LiveCodeBench, comments taken from a correct solution raised the pass rate by 17.2%, and comments taken from a different problem cut it by 20.8%. How many comments there were did not predict success. Comments help only through correct content. <https://arxiv.org/abs/2609.09242>
- The keep-list itself: the `comment-sicko` agent and the `no-comments` skill in pstack, read at the commit pinned in `toolbox.json`.
