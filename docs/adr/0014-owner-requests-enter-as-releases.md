---
status: accepted
date: 2026-12-14
---

# A capability the owner asks for is a release, and the audit judges it afterwards

[Decision 0010](0010-measured-improvement-with-stop-rules.md) treats every change to the setup as an experiment. That fits a change the factory proposes to itself. It does not fit a capability the owner asks for. The reason for such a change is the request, a skill that does not exist yet has no earlier version to be compared with, and one change per cycle at one cycle every two weeks would spread a request for five capabilities over ten weeks. So the two kinds of change are recorded differently. A change the factory proposes to itself still needs evidence and an experiment record. A capability the owner asks for takes the full lane and arrives with a decision record, an eval case for each new skill and the reference updated. After that it is judged like every other part: the audit reports a skill whose eval run shows no gain over running without it, and that verdict can start an improvement cycle.

## Considered options

- One rule, with an experiment record for each requested capability: the record would hold no hypothesis that the cycle could reject, because the owner has already decided. The experiment log is useful because every record in it is a test whose rule was written first, and these records would not be.
- No record for an owner request: the factory would grow, and nobody could say later why a part exists or whether it earns its place.
- A decision record and eval cases on entry, the audit and the loop afterwards (chosen).

## Consequences

- A release that adds capabilities ends with a baseline record in `docs/factory/experiments/`, as version 0.1.0 did. Later cycles compare against numbers taken after the release.
- The stop rules of the loop do not change. They cover what the factory proposes, which is where the risk of endless tinkering lies.
- The request has to be in the owner's words. The pull request quotes it. The factory may not present its own idea as an owner request.
- A requested capability is still held to "one job, one tool" and to a small always-loaded context.

## Evidence

- The loop's own numbers: `improve.max_changes_per_cycle` is 1 and `cadence.improve_days` is 14 in `.factory/config.json`.
- The owner's request of 14 December 2026 asked for several capabilities at once: a design flow, a sweep of issues and pull requests, a scouting step in the audit and launch checks.
