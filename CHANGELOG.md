# Changelog

What changed in the `factory` plugin and this repository, newest first. The reasons are in [docs/adr/](docs/adr/README.md). The tests behind each change the factory proposed to itself are in [docs/factory/experiments/](docs/factory/experiments/README.md).

## Unreleased

- **Attribution.** This repository and the settings template turn Claude's attribution off, so Claude adds no line to commits or pull requests and no session link to commits. The owner asked for it: "claude attribution should also be turned off in settings please". The setting is written as an object, `{"commit": "", "pr": "", "sessionUrl": false}`, because a Claude Code older than 2.1.281 rejects `"attribution": false` and then skips the whole settings file, deny rules included. An agent pull request is told apart by its `agent` label.
- **Verify.** `scripts/verify` no longer skips the manifest validation when no `claude` command is on `PATH`. It finds Claude Code through the running session, CI installs a version that a lock file pins by hash, with install scripts off, and the step fails when no command is found or when the path it was given cannot run. `scripts/verify --manifests` runs the step alone.
- **GitHub playbook.** Says what to do when GitHub refuses rulesets on a private repository, what to check before a repository is made public, and why stacked pull requests need merge commits.
- **Risk paths.** In this repository every skill, every eval case, every test and everything under `scripts/` is now a risk path, so a change there takes the full lane and waits for the owner.
- **Records.** An owner request, a change the owner asks for in their own words, skips the improvement loop. It is built in its lane, with a decision record for a new job and an eval case for each skill it adds or changes, and the audit judges it afterwards. The owner did not ask for this rule in words. The factory chose it to carry a request with several parts, under the owner's "use your best judgement". See decision 0014.
- **Records.** A defect fix repairs a part that breaks its own contract, states something false or cannot be followed as written. It goes through its lane with a failing test or the reproduced failure as its evidence, and writes no experiment record. The factory chose this rule; the owner did not ask for it in words. See decision 0015.

- **Audit: scouting.** The audit looks for better owners for the jobs in `toolbox.json`. The owner asked for it: "Audit skill should also search online for any new skills that could be useful / replaces existing skills (have a list of principles or stuff that are searched for)". The ten principles and the scorecard are in `skills/audit/scout.md`. `docs/factory/watchlist.md` holds one line for every tool looked at, and starts with a verdict on each tool in the owner's list. Scouting starts from jobs and from quiet sources, not from what is popular this month. That narrowing is the factory's choice. See decision 0017.
- **Audit: prompt text.** The audit counts the characters the setup puts in front of the agent at session start and on every prompt, holds them to a budget, and reports skills whose descriptions read alike. The owner asked to "be very aware of preventing prompt bloating, so make sure unused skills etc aren't being added to the prompt needlessly, and we keep redundancy to an absolute minimum". See decision 0016.
- **Less always-loaded text.** For the same request, the routing note is shorter and is printed once per session and after compaction, no longer on every prompt, and `AGENTS.md` in this repository lost what other files already say. Session start went from 5,327 to 4,419 characters, and every prompt from 293 to 0. A repository whose `.factory/config.json` says `"reminder": "prompt"` keeps the old behaviour until that line changes.
- **Audit: what was measured.** The owner asked that the audit be "balancing leanness and accuracy (and it's based on data)". `scripts/run_evals.py` runs the eval cases and writes a small record to `docs/factory/evals/`. The audit lists every skill that was never measured, that changed since, or that showed no gain, and counts the fixes that went in without an experiment record.
- **Improvement loop.** A finding or an audit verdict newer than the last record now lifts the loop's pause, as its rules always said. Before, only a drift alarm could.
- **Command guard.** The guard asks a person before a session pushes to the default branch or merges a pull request. The rule was written down and nothing enforced it. [Experiment 0002](docs/factory/experiments/0002-guard-default-branch-and-merges.md) has the numbers: 16 of 16 command shapes are asked about, up from none, and replaying 2,816 real commands produced no wrong question.
- **Metrics.** The metrics script reads pull requests again. It asked GitHub for the commits of 200 pull requests in one query, which GitHub refuses, so the `pull_requests` block was null in every repository and no drift alarm could fire.
- **Checks.** `check_repo.py` and the audit leave `.claude/worktrees/` alone, so another agent's unfinished branch no longer fails this one.

## 0.1.0 (2026-12-14)

First version.

- **Intake.** `factory:intake` routes a request that changes files to one of four lanes (fast, bug, full, queue) and runs it with upstream skills.
- **Setup.** `/factory:setup` detects a repository's stack, copies the factory files without overwriting anything, and follows playbooks for Python, TypeScript, GitHub, databases, scheduling and connectors.
- **Audit.** `factory:audit` compares the setup with Claude Code's release notes and each upstream's newest commit, and writes a dated report of what is stale, obsolete or redundant.
- **Improvement loop.** `factory:improve` runs one measured cycle with a default verdict of no change, and `collect_metrics.py` writes a metrics snapshot with drift alarms.
- **Hooks.** A routing note on each prompt, an overdue note at session start, a verify run before the agent stops, for changes made during the turn and for at most two blocks in a row, and a guard against destructive shell commands.
- **Toolbox.** `toolbox.json` lists every tool and the job it owns. `mattpocock-skills` is the backbone, from Anthropic's official marketplace. `pstack` and Cloudflare's `security-audit` are listed in this marketplace at reviewed commits.
- **Records.** Thirteen decision records, the documentation map, the philosophy and architecture pages, and the first audit report.
