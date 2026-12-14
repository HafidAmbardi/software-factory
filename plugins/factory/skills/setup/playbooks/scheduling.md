# Playbook: scheduling

Some factory work should happen without being asked: the audit, the improvement cycle, the ticket queue, security audits, restore drills. There are four ways to run it. Pick the first one that the repository qualifies for, and keep the last one switched on everywhere.

| Way | Runs where | Needs | Limits |
|---|---|---|---|
| Cloud scheduled task | Anthropic's cloud, on a fresh clone | the repository on GitHub; a Pro, Max, Ultra, Team or Enterprise plan | one hour minimum interval; counts against plan usage; plugins come from the claude.ai account, not from the repository |
| Desktop scheduled task | this computer | the desktop app open and the machine awake | runs under your local settings and files |
| GitHub Actions on a cron | a GitHub runner | `anthropics/claude-code-action` and a token from `claude setup-token` stored as `CLAUDE_CODE_OAUTH_TOKEN` | counts against plan usage, and the plans' limits assume ordinary, individual use; the token lasts a year and sits in the repository's secrets, so give the job only the permissions it needs |
| Session-start note | every session | nothing; the factory plugin does it | it only tells you what is overdue; it runs nothing |

Do not run checks on every prompt. A per-prompt check adds delay and cost to every message and finds nothing new between messages. The session-start note gives the same safety net at the cost of one line per session.

## What to schedule

| Job | Command | Suggested interval |
|---|---|---|
| Audit | `/factory:audit` | monthly |
| Improvement cycle | `/factory:improve` | every two weeks |
| Sweep of issues and pull requests | `/factory:intake`, asked for a sweep | daily, once other people or agents open items |
| Ticket queue | the Queue lane of `/factory:intake` | daily, once tickets exist |
| Deep security audit | the `security-audit` skill, if installed | monthly or per release |
| Restore drill | a plain CI job, no agent | nightly |

The intervals for the first two also live in `.factory/config.json` under `cadence`, which is what the session-start note reads.

## What each scheduled prompt must say

A scheduled run starts with no memory. Its prompt opens with the switch: run `gh variable get AGENTS_ENABLED`, and stop if that prints `false`, `0`, `off` or `no`. No such variable means on. Then it states: the one job to do, the verify command, what it may touch, when to stop, and that every result is a pull request or a report file, never a push to the default branch.

For a sweep, for example:

> Use the factory:intake skill to sweep the open issues and pull requests of this repository. Do only what the plan allows. Build nothing, merge nothing, close nothing. End with the sweep's report.

Start it as a desktop scheduled task. It uses the `gh` sign-in that exists on the computer, so no token has to be stored anywhere. Leave `sweep.writes` at `none` for the first week and read the reports.

## Safeguards for any unattended job

- A cap on open agent pull requests (`queue.wip_limit`), checked when the job starts.
- A cap on attempts per ticket (`queue.max_attempts`), after which the ticket goes to `ready-for-human`.
- A turn or time limit on the job itself.
- A concurrency group, so two runs never overlap.
- One switch that stops everything: a repository variable `AGENTS_ENABLED`, checked first by every job.
- An end date on anything experimental.
- For jobs that file issues: a fingerprint hidden in the issue body, so a repeat comments on the existing issue instead of filing another.

Add one automated trigger at a time. Watch a week of its results before adding the next.

## Cloud sessions and the factory plugin

A cloud session clones the repository and loads what the repository holds: `CLAUDE.md`, `.claude/` rules, skills, agents, and the hooks and deny rules in `.claude/settings.json`. It does not install the marketplaces a repository lists. To have the factory plugin there, add it on the claude.ai account. Without it, the lane rules in `AGENTS.md` and the checks in CI still apply, which is why both exist.
