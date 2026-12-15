# factory

A Claude Code plugin that turns a request into a checked, reviewed pull request, with more steps for riskier changes.

It decides how much process a change needs and keeps a few safety nets in place. To clarify requests, build test-first and debug, it calls upstream skills, which it names and does not copy.

## Install

```text
/plugin install factory --marketplace HafidAmbardi/software-factory
```

Then type `/factory:setup` in the repository you want to make ready.

## Commands

Ask for a change in plain words, and intake starts by itself. It picks a lane (fast, bug, full or queue) and says which before any work.

| Skill | Started by | What it does |
|---|---|---|
| `factory:intake` | the model, when a request will change files | Picks the lane and runs it. Asked to go through the open issues and pull requests, it runs a sweep instead. |
| `/factory:setup` | only you | Makes a repository ready. Run it once, then after each factory update. |
| `/factory:design` | only you, or the full lane after you agree | Takes a new or reshaped screen through seven checked stages and keeps a design record. A script checks that every item cites what it rests on. |
| `/factory:launch-check` | only you, before a release | Checks legal pages, store rules, security and marketing pages, and writes a report. It is not legal advice. |
| `/factory:audit` | you, the model or a schedule | Reports stale, obsolete and redundant parts of the setup, and applies nothing. |
| `/factory:improve` | you, the model or a schedule | Tests at most one change to the setup per cycle and records the verdict. |

## Hooks

Four hooks run, and only in a repository that has `.factory/config.json`:

- **At session start**, a short routing note, and a line when an audit or an improvement cycle is overdue.
- **At each prompt**, a snapshot of the work tree, so that the last hook knows what the turn changed.
- **Before a shell command**, the guard. It blocks destructive commands and asks you about risky ones, such as a push to the default branch or a merge. A script or an alias gets past it.
- **When the agent stops** after changing files, your quick checks. While they fail the agent keeps working, for at most two rounds. Then it stops and tells you.

## What it needs

- Python 3.9 or newer, as `python3`, and git, both on the PATH.
- The GitHub CLI (`gh`), signed in, for pull requests, the sweep, the audit and the metrics. On GitLab the sweep reads through `glab` and only reports.
- The upstream skills: `claude plugin install mattpocock-skills@software-factory`.
- For the design flow, Anthropic's `frontend-design` plugin, which owns the look: `claude plugin install frontend-design@claude-plugins-official`.

## What it reaches

The hooks make no network call of their own. The setup, audit and metrics scripts read from GitHub through `gh`. The sweep calls the host that the address of `origin` names, through `gh`, or through `glab` on GitLab. It writes only to GitHub, and only what `sweep.writes` allows. The plugin manifest lists the public hosts; a host of your own is not in that list. The metrics count prompts and tokens in your local Claude Code transcripts and write the totals to your repository. There is no telemetry.

## Documentation

The [repository](https://github.com/HafidAmbardi/software-factory#readme) has the quick start, the reasons and the records. The [reference](https://github.com/HafidAmbardi/software-factory/blob/main/docs/reference.md) describes every setting, hook and script. Both are private for now and need an account with access.
