# __PROJECT_NAME__

<One sentence: what this project is and who uses it.>

## Commands

| Task | Command |
|---|---|
| Check everything (what CI runs) | `scripts/verify` |
| Quick check while working | `scripts/verify --quick` |
| Run the app locally | `<command>` |
| Run one test | `<command>` |

## How work flows here

This repository uses the software-factory workflow. A request that will change files starts with the `factory:intake` skill, which picks a lane and says which.

| Lane | For | What happens |
|---|---|---|
| fast | a small change with a clear expected result | change, quick verify, light review, proof, full verify, pull request |
| bug | something that worked and is now broken | failing test first, fix, review, proof, full verify, pull request |
| full | a feature, a refactor, anything that touches a risk path | clarify, design check, test-first build, up to three reviewers, proof, full verify, pull request |
| queue | tickets the plugin's sweep finds ready, or the user names | one worktree and one draft pull request per ticket |

A question or a read-only request needs no lane. If the factory plugin is not installed in this session, follow the table by hand, except the queue: only the plugin checks who labelled a ticket.

## Rules that are easy to get wrong

- Work is done when `scripts/verify` passes, not when the code is written.
- Never weaken, skip or delete a check to make it pass. Never edit a path listed under `protected_paths` in `.factory/config.json`.
- Changes reach `__DEFAULT_BRANCH__` only through a pull request. A change to a path under `risk_paths` needs the owner's approval, unless `owner_approval` is `false` in `.factory/config.json`.
- Most comments are deleted; the reason goes into a name, a type or a test. `CODING_STANDARDS.md` lists the five kinds that stay.
- <Add a rule here only after an agent got the same thing wrong twice. Prefer a lint rule or a test to a sentence.>

## Where things are

| Path | What lives there |
|---|---|
| `<source directory>` | <what it holds> |
| `docs/architecture.md` | the module map and diagrams |
| `docs/adr/` | decisions and their reasons |
| `GLOSSARY.md` | this project's own words |
| `CODING_STANDARDS.md` | the standards checked at review |
| `docs/factory/` | factory health: findings, audits, experiments, metrics |
