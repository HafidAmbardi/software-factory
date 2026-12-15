# Software factory

A Claude Code plugin marketplace with one plugin of its own, `factory`, next to pinned upstream ones, and the records of how it is built and why. The plugin routes each request to a lane, sets a repository up for agents, audits the setup, and runs a measured improvement loop.

## Commands

| Task | Command |
|---|---|
| Check everything (CI adds three scanners) | `scripts/verify` |
| Quick check while working | `scripts/verify --quick` |
| Run the tests only | `python3 -m unittest discover -s tests` |
| Regenerate the generated docs | `python3 scripts/gen_docs.py` |
| Run the evals (only when asked: uses plan usage, asks the owner for trust) | `scripts/run_evals.py` |

## How work flows here

This repository uses its own workflow. A request that will change files starts with the `factory:intake` skill, which picks a lane and says which. If the factory plugin is not installed in this session, read `plugins/factory/skills/intake/SKILL.md` and follow it by hand, except its Queue lane. A question or a read-only request needs no lane.

## Rules that are easy to get wrong

- Custom code is glue. Before adding a skill, hook or script, read `toolbox.json`. If an upstream or built-in tool already does the job, use it. One job has one owner.
- A change to the setup (a skill, a hook, a template, a default) needs evidence and an experiment record. `docs/factory/experiments/README.md` has the rules. The default verdict is no change. Two kinds of change need no record:
  - An owner request, which the owner asked for in their own words. The pull request and the changelog entry quote those words for each part, and the owner merges it at every trust level. Never present the factory's own idea as one. A new job arrives with a decision record, and a skill that is added or changed arrives with an eval case.
  - A defect fix, which repairs a part that breaks its own contract, states something false or cannot be followed as written. The pull request shows the failing test or the reproduced failure. What the part is meant to do stays the same.
- Always-loaded text has a budget (decision 0016). Put new text in a file that is read on demand, not in this one.
- `docs/reference.md` is the contract for settings, hooks, scripts and record formats. Change it in the same pull request as the code it describes.
- Four files hold generated tables: `docs/toolbox.md`, `docs/adr/README.md`, `docs/factory/experiments/README.md` and `plugins/factory/skills/setup/upstream-plugins.md`. Edit the source (`toolbox.json`, or the record files), then run `python3 scripts/gen_docs.py`.
- Python is 3.9-compatible and uses the standard library only.
- Templates under `plugins/factory/skills/setup/templates/` may use two placeholders: `__PROJECT_NAME__` and `__DEFAULT_BRANCH__`.
- A release bumps `version` in `plugins/factory/.claude-plugin/plugin.json`, puts the same version in the README's status line and adds a `CHANGELOG.md` entry.
- Most comments are deleted. `CODING_STANDARDS.md` lists the five kinds that stay.
- `reports/` and `research_notes/` are research inputs kept out of version control. Do not edit them or link to them from tracked files.

## Where things are

`docs/README.md` is the map of the documentation, and `docs/architecture.md` is the map of the code. `toolbox.json` names every tool the factory relies on and the job each does. `GLOSSARY.md` holds the factory's own words.
