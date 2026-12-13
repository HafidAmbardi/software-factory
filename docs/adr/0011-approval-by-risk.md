---
status: accepted
date: 2026-12-13
---

# People approve by risk, on a trust ladder

The owner wants to review as little as possible without losing control. Whether a change is healthy is decided by machine checks. Whether a person must approve it is decided by what it touches. Paths listed under `risk_paths` (authentication, billing, migrations, CI, agent instructions, infrastructure) always wait for the owner. Everything else follows `trust_level`, which starts at 0, where the owner merges every pull request after reading its evidence summary, and rises only through a new decision record that cites the metrics.

## Considered options

- A person reads every pull request: it sounds safest and is the first thing dropped under load, because attention falls as volume rises.
- Merge everything automatically from the first day: nothing has yet shown that the checks catch what matters in a given repository.
- Risk tiers with a trust ladder (chosen).

## Consequences

- Each pull request carries its own evidence: the lane, the verify output, each reviewer's result and a rollback note. Approving means reading that summary, not the diff.
- GitHub does not let an account approve its own pull request. Until agent pull requests come from a separate identity, approval at level 0 is the owner pressing merge.
- Claude Code's approval-policy feature needs a Team or Enterprise plan, so the ladder is built from GitHub rulesets, labels and auto-merge.
- The thresholds for moving up a level, in the GitHub playbook, are this factory's starting values. Experience should correct them.

## Evidence

- Summaries of SOC 2 CC8.1 and ISO 27001 Annex A 8.32 ask that a change is authorised, tested, approved and recorded. They do not say that a person must read the code. The standards' own wording was not read at the source, so this is a reading and not audit advice. Auditors commonly object when one person develops, approves and deploys a change, which is why a person stays on high-risk changes.
