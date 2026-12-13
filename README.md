# Software factory

A Claude Code setup that turns a prompt into a checked and reviewed pull request, and that measures whether it is actually helping.

It is one plugin, `factory`, plus the maintained tools it relies on and a record of every decision behind it. It works in a new repository and in an existing one.

## What it does

| Part | What you get |
|---|---|
| Intake | Each request that changes files is routed to a lane: fast, bug, full or queue. Small work stays light. Risky work gets clarifying questions, a design check, tests first and up to three reviewers. |
| Setup | `/factory:setup` reads a repository, writes the agent instructions, the verify command, CI and safety rules, and lists what only you can do. |
| Hooks | An agent that changed files is kept working while the checks fail (for at most two rounds), destructive commands are blocked, a push to the default branch or a merge waits for your yes, and you are told when maintenance is overdue. |
| Audit | `/factory:audit` compares the setup with new Claude Code releases and new upstream versions, and reports what is stale, obsolete or redundant. |
| Improvement loop | `/factory:improve` tests at most one change per cycle against evidence and records the result. Its default answer is "no change". |

Most of the engineering method is not written here. It comes from maintained upstream skills, listed in [docs/toolbox.md](docs/toolbox.md). This repository holds the glue between them.

## Start

Add the marketplace from wherever this repository lives (a local path, or its owner and name on GitHub), then install the two required plugins:

```
claude plugin marketplace add <location of this repository>
claude plugin install factory@software-factory
claude plugin install mattpocock-skills@claude-plugins-official
```

In the repository you want to work in, type `/factory:setup` once. After that, ask for what you want in plain words. Intake picks the lane and tells you which one it picked.

## Read next

| If you want to know | Read |
|---|---|
| Why it is built this way | [docs/philosophy.md](docs/philosophy.md) |
| How the parts connect, with diagrams | [docs/architecture.md](docs/architecture.md) |
| What was decided and why | [docs/adr/](docs/adr/README.md) |
| Everything else | [docs/README.md](docs/README.md), the map of the documentation |

## Status

Version 0.1.0. The unit tests and the repository checks pass. What has and has not been exercised in a live session is listed in the [first audit report](docs/factory/audits/2026-12-14.md).
