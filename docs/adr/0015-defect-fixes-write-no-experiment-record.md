---
status: accepted
date: 2026-12-14
---

# A defect fix writes no experiment record

[Decision 0010](0010-measured-improvement-with-stop-rules.md) asks for evidence and an experiment record before the setup changes, and [decision 0014](0014-owner-requests-skip-the-loop.md) excuses an owner request. Neither says what happens when a part of the setup is simply wrong: a hook crashes, a script breaks the contract in the reference, a playbook gives an instruction that fails. An experiment asks whether a change makes things better, and its default answer is no change. A defect raises no such question, because the part already promises a behaviour and the fix restores it. So a defect fix goes through its lane as a bug does, with a failing test or the reproduced failure first, and it writes no experiment record. The owner did not ask for this rule in words. The factory chose it under the owner's "use your best judgement", so the owner accepts or declines it by merging or closing the pull request that carries this record.

## Considered options

- An experiment record for every defect fix: with one change per cycle and a cooldown of two weeks, a false line in a playbook would stay false for weeks. The record would also hold no hypothesis that the cycle could reject.
- No rule: the first review of the pull request that set this repository up found that the standing rule asked for an experiment record for each of its fixes, which nobody had intended.
- A narrow definition of a defect, the evidence shown in the pull request, and the audit counting the fixes (chosen).

## Consequences

- A defect is a part of the setup that breaks its own contract, states something false or cannot be followed as written. The contract is what `docs/reference.md`, the part's own text and its tests already say.
- "It could work better" is not a defect, and a new behaviour is not a fix. Both are changes to the setup, and they need an improvement cycle or an owner request.
- The evidence is a failing test. Where no test can hold the failure, such as a refusal from a server or a false sentence in a playbook, the pull request quotes the reproduced failure.
- A defect fix leaves what the part is meant to do unchanged, so `docs/reference.md` changes only where the reference itself was wrong.
- The finding moves to Handled and ends with ` -> pull request #N`.
- A defect fix takes the lane that intake picks for a bug, which is the full lane when it touches a risk path. It follows `trust_level` like any other change, and a fix on a risk path waits for the owner.
- A defect fix does not count towards the loop's pause or its cooldown.
- The category can be misused to pass a change of behaviour as a fix. The audit is the check: it is to count the defect fixes since the last report and read what they changed. The audit has no such step today, so the release that carries this decision adds it.

## Evidence

- The pull request that set this repository up fixed three defects in the setup that running setup here showed. The GitHub playbook told every repository to squash, although stacked pull requests conflict after the first squash. It gave an instruction that GitHub refuses with HTTP 403 on a private repository of a free account. The settings template used a form of a setting that makes an older Claude Code skip the whole file.
- `docs/reference.md` already gave a handled finding the ending ` -> pull request #N`, and no rule said when a fix may arrive without an experiment.
- The loop's numbers: `improve.max_changes_per_cycle` is 1 and `improve.cooldown_days` is 14 in `.factory/config.json`.
