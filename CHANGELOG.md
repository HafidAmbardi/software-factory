# Changelog

What changed in the `factory` plugin and this repository, newest first. The reasons are in [docs/adr/](docs/adr/README.md). The tests behind each change the factory proposed to itself are in [docs/factory/experiments/](docs/factory/experiments/README.md).

## Unreleased

- **Attribution.** This repository and the settings template turn Claude's attribution off, so Claude adds no line to commits or pull requests and no session link to commits. The owner asked for it: "claude attribution should also be turned off in settings please". The setting is written as an object, `{"commit": "", "pr": "", "sessionUrl": false}`, because a Claude Code older than 2.1.281 rejects `"attribution": false` and then skips the whole settings file, deny rules included. An agent pull request is told apart by its `agent` label.
- **Verify.** `scripts/verify` no longer skips the manifest validation when no `claude` command is on `PATH`. It finds Claude Code through the running session, CI installs a version that a lock file pins by hash, with install scripts off, and the step fails when no command is found or when the path it was given cannot run. `scripts/verify --manifests` runs the step alone.
- **GitHub playbook.** Says what to do when GitHub refuses rulesets on a private repository, what to check before a repository is made public, and why stacked pull requests need merge commits.
- **Risk paths.** In this repository every skill, every eval case, every test and everything under `scripts/` is now a risk path, so a change there takes the full lane and waits for the owner.
- **Records.** An owner request, a change the owner asks for in their own words, skips the improvement loop. It is built in its lane, with a decision record for a new job and an eval case for each skill it adds or changes, and the audit judges it afterwards. The owner did not ask for this rule in words. The factory chose it to carry a request with several parts, under the owner's "use your best judgement". See decision 0014.
- **Records.** A defect fix repairs a part that breaks its own contract, states something false or cannot be followed as written. It goes through its lane with a failing test or the reproduced failure as its evidence, and writes no experiment record. The factory chose this rule; the owner did not ask for it in words. See decision 0015.

## 0.1.0 (2026-12-14)

First version.

- **Intake.** `factory:intake` routes a request that changes files to one of four lanes (fast, bug, full, queue) and runs it with upstream skills.
- **Setup.** `/factory:setup` detects a repository's stack, copies the factory files without overwriting anything, and follows playbooks for Python, TypeScript, GitHub, databases, scheduling and connectors.
- **Audit.** `factory:audit` compares the setup with Claude Code's release notes and each upstream's newest commit, and writes a dated report of what is stale, obsolete or redundant.
- **Improvement loop.** `factory:improve` runs one measured cycle with a default verdict of no change, and `collect_metrics.py` writes a metrics snapshot with drift alarms.
- **Hooks.** A routing note on each prompt, an overdue note at session start, a verify run before the agent stops, for changes made during the turn and for at most two blocks in a row, and a guard against destructive shell commands.
- **Toolbox.** `toolbox.json` lists every tool and the job it owns. `mattpocock-skills` is the backbone, from Anthropic's official marketplace. `pstack` and Cloudflare's `security-audit` are listed in this marketplace at reviewed commits.
- **Records.** Thirteen decision records, the documentation map, the philosophy and architecture pages, and the first audit report.
