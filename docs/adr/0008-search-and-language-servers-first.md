---
status: accepted
date: 2026-12-13
---

# Search and language servers first; graph and memory tools only as experiments

Code-graph tools and session-memory tools promise that an agent finds its way faster. The measurements say the gain is narrow. So the default is Claude Code's own search plus the official language-server plugin for each typed language, and Claude Code's built-in memory plus written rules. A graph or memory tool comes in only through an experiment record that names the failures it is meant to fix.

## Considered options

- A code-graph tool by default: it helps with finding every reference in a large repository, and it adds an index to keep fresh and a second way to answer every question.
- A session-memory tool such as claude-mem by default: in the one independent test found, its benefit came from having the rule written down, which a rule file gave at about half the tokens. It also adds context to every request.
- Search and language servers, with the others as experiments (chosen).

## Consequences

- Setup recommends one language-server plugin per typed language.
- When a repository passes about 100,000 lines, or findings show repeated regressions across files, one graph tool becomes a candidate for an improvement cycle.
- `docs/toolbox.md` lists both tools under "Deliberately not used", so an audit does not keep proposing them without new evidence.
- Corrected on 14 December 2026: the test of claude-mem had no rule file. Typing the rule again did as well as the tool for about half the tokens, in three runs each, with another company's model. <https://hackernoon.com/claude-mem-tested-perfect-recall-but-at-a-cost-of-5200-tokens-per-request>

## Evidence

- Xu, "Does a Language Server Save Tokens for Coding Agents?" (arXiv 2608.13568, 2026, preliminary): for locating code, search and a language server both succeeded every time, and the language server cost more tokens on the two stronger models. Left to choose, the agent used the language server for at most 6% of lookups. <https://arxiv.org/abs/2608.13568>
- CircleCI, "Why you should use LSP with Claude Code" (June 2026): on a codebase of about 149,000 lines, finding references through the language server used 31 to 33% fewer tool-output tokens, and the weaker model missed 11 of 260 references with search alone. <https://circleci.com/blog/claude-code-lsp/>
- Rybalchenko, 936 runs on a codebase of about 400,000 lines (June 2026): accuracy tied on simple tasks. On hard change-impact tasks the graph and language-server arms were 6 to 24 times cheaper, with no significant gain in accuracy. <https://dev.to/neko1313_4/how-much-does-context-cost-an-ai-coding-agent-grep-vs-graph-vs-lsp-measured-across-936-runs-33m8>
