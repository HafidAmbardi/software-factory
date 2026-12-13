# Experiments

Every improvement cycle leaves one record here, including the cycles that change nothing. The records are the factory's memory of what was tried. They stop the same idea being tried twice, and they let a later cycle build on an earlier result.

<!-- generated:experiment-index:start -->
| # | Experiment | Status | Opened | Closed |
|---|---|---|---|---|
| [0001](0001-baseline.md) | Baseline for version 0.1.0 | no-change | 2026-12-14 | 2026-12-14 |
| [0002](0002-guard-default-branch-and-merges.md) | Ask before a push to the default branch or a merge | adopted | 2026-12-14 | 2026-12-14 |
<!-- generated:experiment-index:end -->

The table is generated. Run `python3 scripts/gen_docs.py` after adding a record. The record format is in [the reference](../../reference.md), and the template is `plugins/factory/skills/improve/experiment-template.md`.

## The rules of the loop

The `factory:improve` skill follows these rules. They exist so that the loop stops when there is nothing worth doing.

1. **The default verdict is no change.** A cycle has to earn a change. It does not have to find one.
2. **Evidence starts a cycle.** Two findings with the same cause, a drift alarm, or an audit verdict of remove, replace or bump. An idea with no evidence behind it is dropped.
3. **One change per cycle.** Two changes made together cannot be told apart in the result.
4. **The record comes first.** The hypothesis, the metric and the rule for deciding are written before anything is changed, so the result cannot shape the rule.
5. **The cheapest fix wins.** In order: delete something, add a deterministic check, flip a configuration switch, bump an upstream version, edit instructions by 20 lines or fewer.
6. **A change must beat the noise.** The same eval cases run with and without the change on the same pinned model. An unclear result counts as a rejection.
7. **Read the diff, not only the score.** A change that names a test case, or that makes sense only for the eval, is rejected whatever its score.
8. **Cool-down.** A file changed by one cycle is left alone for two weeks, unless the next change is a revert.
9. **The loop pauses itself.** After three cycles in a row with no change, nothing runs until a drift alarm, a new finding or a new audit verdict of remove, replace or bump arrives.
10. **A cost ceiling.** The eval runs of one cycle stop at the amount set in `improve.max_cost_usd`.

The numbers behind rules 2, 8, 9 and 10 are in `.factory/config.json` under `improve`. [Decision 0010](../../adr/0010-measured-improvement-with-stop-rules.md) has the reasons.

## What the loop does not cover

An owner request is not a cycle. It is a change the owner asked for in their own words, and it leaves no record in this folder. It goes through its lane, a new job arrives with a decision record, and a skill that is added or changed arrives with an eval case. Once eval results are recorded where the audit can read them, the audit judges it like any other part: it lists a skill with no recorded result as unmeasured and reports a skill whose result shows no gain, and that finding is evidence for a cycle under rule 2. Until then the audit cannot tell the two apart, and the findings file says so. [Decision 0014](../../adr/0014-owner-requests-skip-the-loop.md) has the reasons.

A defect fix is not a cycle either. A defect is a part of the setup that breaks its own contract, states something false or cannot be followed as written. The fix goes through its lane as a bug does: a failing test first, or the reproduced failure quoted in the pull request where no test can hold it. It leaves what the part is meant to do unchanged, and its finding moves to Handled with the number of the pull request. A change of behaviour is not a defect fix, however small. [Decision 0015](../../adr/0015-defect-fixes-write-no-experiment-record.md) has the reasons.

## Three levels of evidence

| Level | The question it answers | How | When |
|---|---|---|---|
| Skill | Does this skill or hook behave as intended, and better than without it? | `claude plugin eval` on the cases in `plugins/factory/evals/`, with and without the plugin | every change to a skill or hook that has a case. A defect fix in a part with no case rests on its failing test or its reproduced failure |
| Replay | Does the whole setup solve real past tasks better than before? | a benchmark built from this repository's own merged pull requests that have tests | once about 30 such pull requests exist; not built yet |
| Delivery | Is day-to-day delivery getting worse? | the metrics snapshot and its drift alarms | every cycle |

Only the first two can show that a change helped. Delivery numbers at the scale of one person are too noisy for that. They tell you when to look, not what to conclude.

## What the delivery numbers mean

| Number | What it shows | How it can mislead |
|---|---|---|
| First-pass CI rate | how often an agent's first push passes every check | it rises if checks are weakened, which is why check files are risk paths |
| Revert rate | how often merged work was undone | at low volume one revert looks like a crisis |
| Prompts per merged pull request | how much steering a change needed | task size varies a lot; compare over weeks, not days |
| Output tokens per merged pull request | what a change cost | the same |
| Hours to merge | waiting time | it says more about your calendar than about the factory |
| Lines added and deleted | context only | never a goal: an agent can hit any line count |

Every snapshot carries a fingerprint of the setup. When a number moves, first check whether the fingerprint moved too.

## How sure a result is

With few eval cases, most differences are luck. For a paired comparison, count only the cases where the two arms disagree.

| Disagreeing cases that favour the change | Verdict |
|---|---|
| 6 of 6 | unlikely to be luck (p about 0.03) |
| 9 of 10 | unlikely to be luck (p about 0.02) |
| 8 of 10 | could be luck; treat as inconclusive |

With 30 to 60 cases, only a difference of 15 to 20 points can be detected at all. A smaller claimed gain is not evidence.

## Statuses

`proposed`, `running`, `adopted`, `rejected`, `inconclusive` and `no-change`. An inconclusive change is reverted like a rejected one.
