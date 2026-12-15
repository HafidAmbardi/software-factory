# Software factory

A Claude Code plugin marketplace that holds one plugin, `factory`, and the records of how it is built and why. The plugin routes each request to a lane, sets a repository up for agents, audits the setup, and runs a measured improvement loop.

## Commands

| Task | Command |
|---|---|
| Check everything (what CI runs) | `scripts/verify` |
| Quick check while working | `scripts/verify --quick` |
| Run the tests only | `python3 -m unittest discover -s tests` |
| Regenerate the generated docs | `python3 scripts/gen_docs.py` |
| Validate the plugin manifests | `scripts/verify --manifests` |
| Run the eval cases (uses plan usage) | `claude plugin eval plugins/factory --no-publish --max-cost-usd 5` |

## How work flows here

This repository uses its own workflow. A request that will change files starts with the `factory:intake` skill, which picks a lane and says which.

| Lane | For | What happens |
|---|---|---|
| fast | a small change with a clear expected result | change, quick verify, light review, pull request |
| bug | something that worked and is now broken | failing test first, fix, full verify, review, pull request |
| full | a feature, a refactor, anything that touches a risk path | clarify, design check, test-first build, full verify, up to three reviewers, pull request |
| queue | tickets labelled `ready-for-agent` | one worktree and one draft pull request per ticket |

A question or a read-only request needs no lane. If the factory plugin is not installed in this session, follow the table by hand.

## Rules that are easy to get wrong

- Custom code is glue. Before adding a skill, hook or script, read `toolbox.json`. If an upstream or built-in tool already does the job, use it. One job has one owner.
- A change to the setup (a skill, a hook, a template, a default) needs evidence and an experiment record. `docs/factory/experiments/README.md` has the rules. The default verdict is no change.
- An owner request needs no experiment record. It is a change the owner asked for in their own words. The pull request and the changelog entry quote the owner's words for each part of the change, and the owner merges it at every trust level. Never present the factory's own idea as an owner request. A new job arrives with a decision record, and a skill that is added or changed arrives with an eval case.
- A defect fix needs none either. It repairs a part that breaks its own contract, states something false or cannot be followed as written. The pull request shows the failing test or the reproduced failure, and the fix leaves what the part is meant to do unchanged.
- `docs/reference.md` is the contract for settings, hooks, scripts and record formats. Change it in the same pull request as the code it describes.
- Four files hold generated tables: `docs/toolbox.md`, `docs/adr/README.md`, `docs/factory/experiments/README.md` and `plugins/factory/skills/setup/upstream-plugins.md`. Edit the source (`toolbox.json`, or the record files), then run `python3 scripts/gen_docs.py`.
- Python is 3.9-compatible and uses the standard library only.
- Templates under `plugins/factory/skills/setup/templates/` may use two placeholders: `__PROJECT_NAME__` and `__DEFAULT_BRANCH__`.
- A release bumps `version` in `plugins/factory/.claude-plugin/plugin.json` and adds a `CHANGELOG.md` entry.
- Most comments are deleted. `CODING_STANDARDS.md` lists the five kinds that stay.
- `reports/` and `research_notes/` are research inputs kept out of version control. Do not edit them or link to them from tracked files.

## Where things are

| Path | What lives there |
|---|---|
| `.claude-plugin/marketplace.json` | the marketplace: the `factory` plugin and the pinned third-party plugins |
| `plugins/factory/skills/` | the four skills: `intake`, `setup`, `audit`, `improve` |
| `plugins/factory/hooks/` | the four hooks and the two modules they share |
| `plugins/factory/evals/` | eval cases for `claude plugin eval` |
| `plugins/factory/skills/setup/templates/` | files that setup copies into a product repo |
| `toolbox.json` | every tool the factory relies on, and the job each does |
| `scripts/` | `verify`, `check_repo.py`, `gen_docs.py` |
| `tests/` | unit tests for hooks and scripts |
| `docs/README.md` | the map of the documentation |
| `docs/adr/` | decisions and their reasons |
| `docs/factory/` | findings, audits, experiments, metrics |
| `GLOSSARY.md` | the factory's own words |
