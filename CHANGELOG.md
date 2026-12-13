# Changelog

What changed in the `factory` plugin and this repository, newest first. The reasons are in [docs/adr/](docs/adr/README.md). The tests behind each change the factory proposed to itself are in [docs/factory/experiments/](docs/factory/experiments/README.md).

## Unreleased

- **Records.** An owner request, a change the owner asks for in their own words, skips the improvement loop. It is built in its lane, with a decision record for a new job and an eval case for each skill it adds or changes, and the audit judges it afterwards. The owner did not ask for this rule in words. The factory chose it to carry a request with several parts, under the owner's "use your best judgement". See decision 0014.

## 0.1.0 (2026-12-14)

First version.

- **Intake.** `factory:intake` routes a request that changes files to one of four lanes (fast, bug, full, queue) and runs it with upstream skills.
- **Setup.** `/factory:setup` detects a repository's stack, copies the factory files without overwriting anything, and follows playbooks for Python, TypeScript, GitHub, databases, scheduling and connectors.
- **Audit.** `factory:audit` compares the setup with Claude Code's release notes and each upstream's newest commit, and writes a dated report of what is stale, obsolete or redundant.
- **Improvement loop.** `factory:improve` runs one measured cycle with a default verdict of no change, and `collect_metrics.py` writes a metrics snapshot with drift alarms.
- **Hooks.** A routing note on each prompt, an overdue note at session start, a verify run before the agent stops, for changes made during the turn and for at most two blocks in a row, and a guard against destructive shell commands.
- **Toolbox.** `toolbox.json` lists every tool and the job it owns. `mattpocock-skills` is the backbone, from Anthropic's official marketplace. `pstack` and Cloudflare's `security-audit` are listed in this marketplace at reviewed commits.
- **Records.** Thirteen decision records, the documentation map, the philosophy and architecture pages, and the first audit report.
