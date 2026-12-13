---
status: accepted
date: 2026-12-13
---

# Run maintenance on a schedule where one exists, with a session-start note as the fallback

Audits, improvement cycles and the ticket queue should happen without being asked. Where a scheduler is available they run on it: a cloud scheduled task (included in the owner's plan; it needs the repository on GitHub), a scheduled task in the desktop app, or a GitHub Actions cron job. Everywhere, a hook at session start prints a short note when an audit or a cycle is overdue. The note is worded as something to pass on to the owner, and the hook runs nothing.

## Considered options

- A check on every prompt: it adds delay and context to each message and finds nothing new between two messages.
- Scheduling only: silent when no scheduler is set up, which is the state of every new repository.
- A scheduler where one is available, plus a note at session start (chosen).

## Consequences

- The cadence lives in `.factory/config.json`, so the note and the schedule agree.
- The `audit` and `improve` skills may be started by the model, so that a scheduled run can use them. Both only report or open a pull request. Neither pushes to the default branch.
- Unattended jobs get a cap on open agent pull requests, a cap on attempts per ticket, and one switch that stops them all.
- A cloud session does not install the marketplaces a repository lists. The lane rules in `AGENTS.md` and the checks in CI still apply there, which is one reason both exist.

## Open point

- The documentation that was read does not say whether a personal subscription may drive unattended runs from GitHub Actions. Check the terms before relying on that route.
