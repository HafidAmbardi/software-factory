# factory

A Claude Code plugin that turns a request into a checked, reviewed pull request, with more steps for riskier changes.

It decides how much process a change needs and keeps a few safety nets in place. To clarify requests, build test-first and debug, it calls upstream skills, which it names and does not copy.

## Install and commands

The [quick start](https://github.com/HafidAmbardi/software-factory#quick-start) has the install command, the [lane table](https://github.com/HafidAmbardi/software-factory#how-a-request-flows) says how a request flows, and [what you can type](https://github.com/HafidAmbardi/software-factory#what-you-can-type) lists the commands. An improvement cycle tests at most one change to the setup.

## Hooks

The [main README](https://github.com/HafidAmbardi/software-factory#what-it-changes-and-what-it-will-not-do) describes the four hooks. At session start a line also says when an audit or an improvement cycle is overdue. While your quick checks fail, the agent keeps working for at most two rounds, then it stops and tells you.

## What it needs

- Python 3.9 or newer, as `python3`, and git, both on the PATH.
- The GitHub CLI (`gh`), signed in, for pull requests, the sweep, the audit and the metrics. On GitLab the sweep reads through `glab` and only reports.
- The upstream skills: `claude plugin install mattpocock-skills@software-factory`.
- For the design flow, Anthropic's `frontend-design` plugin, which owns the look: `claude plugin install frontend-design@claude-plugins-official`.

## What it reaches

The [main README](https://github.com/HafidAmbardi/software-factory#what-it-changes-and-what-it-will-not-do) says what reaches the network. The sweep calls the host that the address of `origin` names, through `gh`, or through `glab` on GitLab. It writes only to GitHub, and only what `sweep.writes` allows. The plugin manifest lists the public hosts; a host of your own is not in that list.

## Documentation

The [repository](https://github.com/HafidAmbardi/software-factory#readme) has the quick start, the reasons and the records. The [reference](https://github.com/HafidAmbardi/software-factory/blob/main/docs/reference.md) describes every setting, hook and script. Both are private for now and need an account with access.
