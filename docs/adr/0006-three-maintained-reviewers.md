---
status: accepted
date: 2026-12-13
---

# Review with up to three maintained reviewers, for at most two rounds

One review pass misses whole classes of problem, and the owner's plan covers Claude models only, so a reviewer from a second vendor is not available. The full lane therefore runs up to three reviewers that ask different questions, each in a fresh context: Claude Code's `/code-review` for bugs, the upstream `code-review` skill for the spec and the coding standards, and `/security-review` when a risk path changed. None of the three is custom.

Review stops after two rounds. If the number of blocking findings did not fall between rounds, or a finding came back, the change goes to the owner with both reports.

## Considered options

- Custom reviewer agents, one per concern: the earlier plan. Dropped under [decision 0003](0003-depend-on-maintained-upstreams.md), because maintained reviewers already ask the same questions.
- A reviewer from another model vendor: better independence, not available on a Claude-only plan.
- One reviewer: cheapest, and blind to whatever it was not asked.

## Consequences

- Independence comes from a fresh context and a different question, not from a different model. Shared blind spots remain, so the deterministic gates stay the real backstop.
- A finding is fixed only when it names a concrete failure. The rest is listed in the report and left alone.
- The fast lane runs one reviewer at low effort. The bug lane runs one at medium effort.

## Evidence

- Contrast Security, "When AI reviewers cannot agree" (July 2026): a controlled run with several AI reviewers went three rounds and ended with 37 findings, 7 of them blocking, none resolved. The reviewers agreed the bug was real and prescribed fixes that could not all be applied. The write-up recommends counting findings per round and treating a finding that recurs as a sign the loop will not converge. <https://www.contrastsecurity.com/security-influencers/when-ai-reviewers-cannot-agree>
