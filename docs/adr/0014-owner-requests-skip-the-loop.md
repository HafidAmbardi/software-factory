---
status: accepted
date: 2026-12-14
---

# An owner request skips the improvement loop, and the audit judges it afterwards

[Decision 0010](0010-measured-improvement-with-stop-rules.md) treats every change to the setup as an experiment. That fits a change the factory proposes to itself. It does not fit a change the owner asks for. The reason for such a change is the request, a skill that does not exist yet has no earlier version to be compared with, and one change per cycle at one cycle every two weeks would spread a request with five parts over ten weeks. So an owner request is excused from the rule that a change to the setup needs evidence and an experiment record. [Decision 0015](0015-defect-fixes-write-no-experiment-record.md) excuses a defect fix as well. It goes through its lane like any other change. A new job arrives with a decision record, a skill that is added or changed arrives with an eval case, and the reference changes in the same pull request. After that the result is to be judged like every other part: once eval results are recorded, the audit lists a skill with no recorded result as unmeasured, and reports a skill whose recorded result shows no gain over running without it.

## Considered options

- One rule, with an experiment record for each owner request: the record would hold no hypothesis that the cycle could reject, because the owner has already decided. The experiment log is useful because every record in it is a test whose rule was written first, and these records would not be.
- No record for an owner request: the factory would grow, and nobody could say later why a part exists or whether it earns its place.
- The owner's words quoted in the pull request, a decision record for a new job and eval cases on entry, then the audit and the loop afterwards (chosen).

## Consequences

- An owner request is a request in the owner's own words. The pull request quotes the words behind each part of the change. A ticket or a comment written by anyone else is not an owner request, and the factory never presents its own idea as one. When the owner leaves a choice to the factory's judgement, the pull request says which parts the factory chose. The changelog entry quotes the words too, so the repository still holds them after the merge, as [decision 0001](0001-keep-records-in-the-repository.md) asks.
- The owner merges a pull request that carries an owner request, at every trust level. The exception takes away the loop's checks, so a person takes their place. This adds a second case to [decision 0011](0011-approval-by-risk.md), under which only a risk path waited for the owner at every level.
- An owner request writes no experiment record, so it does not count towards the loop's pause. A release that carries owner requests ends with an audit report and a metrics snapshot, and later cycles compare against those. The snapshot comes from running `collect_metrics.py` directly. An improvement cycle would also write one, but with no candidate it writes a `no-change` record, which counts towards the pause.
- An owner request does not override an earlier decision record silently. When the two conflict, as a request for a graph or memory tool would with [decision 0008](0008-search-and-language-servers-first.md), the factory says so and shows the evidence. If the owner still asks, the same pull request supersedes the earlier record.
- An owner request is still held to "one job, one tool" and to a small always-loaded context.
- The audit can judge a skill only when an eval result is recorded where it can read one. Eval results are not tracked today, so the release that carries this decision adds that record and the audit step that reads it. An eval run spends the owner's plan usage, and the first run in a folder asks the owner to trust it, so a new case is measured only when the owner or an improvement cycle asks for a run.

## Evidence

- The loop's own numbers: `improve.max_changes_per_cycle` is 1 and `cadence.improve_days` is 14 in `.factory/config.json`.
- The owner's request of 14 December 2026 had several parts at once. Three of them, in the owner's words: "Audit skill should also search online for any new skills that could be useful", "it can scan issues, comments, PRs, MRs, and handle each accordingly" and "think about how I can integrate a UI UX flow into the process". A fourth part left the choice open: a list of tools and checks to analyse, with "use your best judgement to replace anything, add on, or decide not to".
- The exception itself is the factory's choice of how to carry such a request. The owner did not ask for it in words, so the owner accepts or declines it by merging or closing the pull request that carries this record.
