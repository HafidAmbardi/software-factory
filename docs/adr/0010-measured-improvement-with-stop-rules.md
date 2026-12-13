---
status: accepted
date: 2026-12-13
---

# Change the setup only on evidence, one change per cycle, with "no change" as the default

The owner wants the factory to improve itself from data, and also fears a loop that always finds something to fix. Both are met by treating every change to the setup as an experiment with a decision rule written beforehand, and by making "no change" the normal result. A cycle needs evidence to start: two findings with one cause, a drift alarm, or an audit verdict. It tests at most one small change, prefers deleting to adding, and the loop pauses itself after three cycles in a row without a change.

## Considered options

- Let an agent rewrite prompts and skills whenever it sees room for improvement: the published failure modes are overfitting to the test cases, instructions that keep growing, later edits undoing earlier gains, and optimising the number instead of the goal.
- Judge each change by live delivery numbers: at about ten pull requests a week, the noise is larger than the effect of any one change.
- Evidence-gated cycles tested offline on eval cases, with live numbers as alarms only (chosen).

## Consequences

- Delivery numbers (first-pass CI rate, revert rate, prompts and tokens per merged pull request, time to merge) raise drift alarms. They do not prove that a change helped. Lines added and removed are recorded as context and never as a goal.
- A change to a skill or hook is run with and without the change on the same eval cases and the same pinned model. A result inside the noise is treated as a rejection.
- Every cycle writes a record, including the ones that change nothing, so a later cycle builds on earlier results and does not retry them.
- Each cycle has a cost ceiling, and a file changed by one cycle is left alone for two weeks.
- A search for a better upstream skill is a candidate only when it names recorded failures the new skill would fix.
- A replay benchmark built from the repository's own merged pull requests is the next level of evidence. It needs about 30 such pull requests with tests and is not built yet.

## Evidence

- "Regularized Recursive Self-Improvement" (arXiv 2609.24972, 2026): an agent setup that evolves without limits can overfit by memorising its training tasks, and the gains vanish on new tasks. A change budget that shrinks over time, a critic that screens out benchmark-specific proposals and a pruner that removes changes no longer worth their cost gave better results on unseen benchmarks with 30% fewer tokens. <https://arxiv.org/abs/2609.24972>
- A sign test on paired eval cases: six of six disagreeing cases pointing the same way gives a p-value of about 0.03, nine of ten about 0.02, and eight of ten is not significant. With 30 to 60 cases only an effect of 15 to 20 points can be detected.
