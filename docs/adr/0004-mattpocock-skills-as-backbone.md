---
status: accepted
date: 2026-12-13
---

# Use mattpocock-skills as the engineering backbone

One upstream should own the chain from clarifying questions to review, so that its skills share conventions. `mattpocock-skills` covers that chain with small skills that combine, keeps its conventions in plain files (`GLOSSARY.md`, `docs/adr/`, issue labels), and is listed in Anthropic's official marketplace at a screened commit. The lanes call the skills that a model may start: `grilling`, `domain-modeling`, `tdd`, `diagnosing-bugs`, `codebase-design`, `prototype`, `code-review` and `pr`.

## Considered options

- pstack as the backbone: strong on verification and comment discipline, but written for Cursor first. Its Claude Code build is an adapter, and most of its skills can be started only by the user. It is used for two jobs instead.
- The factory's own set of skills: ruled out by [decision 0003](0003-depend-on-maintained-upstreams.md).

## Consequences

- `/grill-with-docs` is part of the full lane in substance. That command only starts `grilling` and `domain-modeling` together, and the lane calls those two.
- The author locks `to-spec`, `to-tickets`, `implement-spec` and `wayfinder` to the user. Work too large for one session therefore needs three typed commands.
- The factory's file layout follows this upstream: decision records in `docs/adr/`, the glossary at the root, and its triage label names.
- Help with system design comes from this upstream too: `codebase-design` for module shape, `improve-codebase-architecture` for a survey of an existing codebase, `wayfinder` for work too unclear to plan.
- Corrected on 14 December 2026: the commit is not screened by Anthropic, and the plugin now installs from this repository's marketplace ([decision 0022](0022-list-every-upstream-plugin-here.md)).
