# factory

A Claude Code plugin that turns a prompt into a checked and reviewed pull request, and keeps its own setup current.

| Skill | Started by | What it does |
|---|---|---|
| `factory:intake` | the model, on any request that changes files | Picks a lane (fast, bug, full or queue), says which, and runs it |
| `/factory:setup` | you | Makes a new or existing repository ready: instructions, verify command, CI and safety rules |
| `factory:audit` | you, the model or a schedule | Reports stale, obsolete and redundant parts of the setup |
| `factory:improve` | you, the model or a schedule | Tests at most one change per cycle and records the verdict |

Four hooks come with it: a routing note at session start, a note when maintenance is overdue, a verify run before the agent stops, and a guard that stops destructive shell commands and asks before a push to the default branch or a merge. The hooks do nothing in a repository that has no `.factory/config.json`.

## Requirements

- Python 3.9 or newer, and git, on the PATH.
- The `gh` command, signed in, for the sweep, the audit, the metrics and the GitHub part of setup. A sweep on GitLab needs `glab` instead.
- The `mattpocock-skills` plugin: `claude plugin install mattpocock-skills@claude-plugins-official`.

## Use

Type `/factory:setup` once in a repository. After that, ask for what you want in plain words. Intake does the routing and tells you which lane it picked.

## What it reaches

The hooks touch only the local repository. The setup, audit and metrics scripts use the network only through `gh`, and only to read from GitHub. The sweep calls the host that the address of `origin` names, through `gh`, or through `glab` on GitLab. It writes only to GitHub, and only what `sweep.writes` allows. The plugin manifest lists the public hosts; a host of your own is not in that list.

Settings, hook behaviour and script contracts are described in `docs/reference.md` of the factory repository.
