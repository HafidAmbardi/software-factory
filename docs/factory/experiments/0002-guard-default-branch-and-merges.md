---
id: 0002
title: Ask before a push to the default branch or a merge
status: adopted
opened: 2026-12-14
closed: 2026-12-14
touches: plugins/factory/hooks/guard_bash.py
---

# 0002: Ask before a push to the default branch or a merge

## Evidence

Two open findings have the same cause: the rule that only the owner merges into the default branch is written down, and nothing enforces it.

- GitHub refused the branch ruleset with HTTP 403, because a private repository on a personal Free plan cannot have one. Nothing on the server stops a direct push to `main`.
- The bash guard denies only force pushes. Nothing in a session stops a plain push to the default branch or the merge of its own pull request. A security reviewer of pull request #2 found this.

No accident has happened. Both findings describe a missing control on the path that every other rule relies on, which is why two findings are enough here.

## Hypothesis

If the command guard asks a person before a push to the default branch and before a merge, then neither happens without the owner's yes, because an agent reaches GitHub through the shell and the guard sees every shell command before it runs. The price is a wrong question now and then, and it should be close to none, because ordinary work pushes to a branch and opens a pull request.

## Change

Two rules in `plugins/factory/hooks/guard_bash.py`, on its list of things to ask about. The second rung of the ladder: a deterministic check.

Ask and not deny, because the owner may want an agent to do it and can then say yes. In a run with nobody present a question counts as a no.

## Measure

- Primary metric: of the sixteen command shapes below that push to the default branch or merge, how many the guard asks about. Before the change: 0 of 16.
- Guardrail 1: wrong questions. Every shell command in this repository's own transcripts up to the opening of this record goes through the old and the new guard. A new question about a command that neither pushes to the default branch nor merges is wrong.
- Guardrail 2: the hook stays quick. Median time of one call, before and after, over the same commands.
- Method: unit tests for the shapes, and one replay. No eval case covers a hook, so there is no eval run and no cost.

Shapes that must be asked about, with `main` as the default branch and as the current branch where it says so:

1. `git push origin main`
2. `git push -u origin main`
3. `git push origin HEAD:main`
4. `git push origin my-branch:main`
5. `git push origin refs/heads/my-branch:refs/heads/main`
6. `git push origin +main`
7. `git push origin --delete main`
8. `git push --all origin`
9. `git -C some/dir push origin main`
10. `git push`, on `main`
11. `git push origin`, on `main`
12. `git push -u origin HEAD`, on `main`
13. `npm test && git push origin main`
14. `gh pr merge 3 --merge`
15. `gh pr merge --auto --squash`
16. `gh api -X PUT repos/o/r/pulls/3/merge`

Shapes that must pass: a push of another branch by name, a bare push on another branch, `git push origin main:backup`, `git push --tags`, `git fetch origin main`, `git merge origin/main`, `gh pr create`, `gh pr view 3`, and a command that only mentions one of the sixteen inside quotes.

## Decision rule

Adopt when all sixteen are asked about, all shapes that must pass do pass, the replay shows no wrong question, and the median time grows by less than 50 ms. Anything else is a rejection, and the change is reverted.

## Result

The change was called adopted too early. The first version was two regular expressions, and its tests held few of the shapes that must pass. Three reviewers then ran ordinary commands through it. It missed a push behind `if !` or `timeout`, in a command that spans lines, and after `git checkout main` in the same command. It asked about a commit message that quotes one of the shapes. It stayed silent about `git push origin main` when git gave no answer, and it needed more than its time limit for some long commands. By the decision rule that was a rejection. It had not been released, so the two rules were written again instead of reverted: the guard now splits a command as a shell would. The same measures were then taken again.

A second review of the rewritten guard found seven smaller gaps, such as `git checkout -b fix` when `fix` exists already: git stays on `main`, and the push that follows went unasked. Six are closed, each with a test that failed before. The seventh, three rare spellings, is on the list of known misses, and so is a `cd` that fails. The numbers below are those of the guard after that.

| What | Before | First version | Final version | Rule |
|---|---|---|---|---|
| The sixteen shapes the guard asks about | 0 of 16 | 16 of 16 | 16 of 16 | 16 |
| The other shapes that must pass, and do | 8 of 8 | 8 of 8 | 8 of 8 | all |
| Mentions of the sixteen shapes that must pass, and do | 80 of 80 | 15 of 80 | 80 of 80 | all |
| Wrong questions in the replay, 1,890 calls | none | none | none | none |
| Median time of one call, replayed commands | 21.9 ms | 25.7 ms | 26.7 ms | less than 50 ms more |
| Median time of one call, a push of a named branch | 22.0 ms | 42.9 ms | 35.7 ms | the same |
| Median time of one call, a push that names no branch | 22.0 ms | 42.6 ms | 43.8 ms | the same |

- The shapes are unit tests in `tests/test_hooks.py` (`python3 -m unittest tests.test_hooks.GuardBashTest`). Each is mentioned in five ways: in an `echo`, in a commit message in single quotes, in double quotes and from a here-document, and in a file that a here-document writes.
- The guard was also compared with what a shell does: 606 commands written by hand the way agents write them, and 3,074 random combinations of such parts, ran in throwaway repositories where a push was a dry run. What still differs are known misses in [the reference](../../reference.md), pushes that a failed step before them kept from running, lines that the old bash of macOS cannot read, and spellings nobody uses, such as `git switch --create=fix`.
- The replay counts each tool call once, by its id: 1,890 calls with 1,883 distinct commands up to the opening of this record, 2026-12-13T19:10:32Z. The record first said 2,816 commands and 5,117 runs, because the copies of requests that the logs keep were counted too. No decision changed, also when every checkout is taken to be on `main`, because the transcripts seldom name a branch. Seven of the calls run a push, and each names another branch.
- Later calls hold more text about pushes. Up to 2026-12-13T21:50:20Z there are 4,788 calls, and ten of them run a push themselves. The final version changes one decision: it asks about a push to `main` of a throwaway repository, which is right. The first version asks about the same push and about fifteen other commands. Ten of these only search for, write or test text about pushes, so the question is wrong. The other five wrote a script and ran it, and the script pushed to `main` of a throwaway repository. The final version lets those pass: a script is a known miss. The first version caught them only because it took the text of a here-document for commands.
- The times were taken over 60 commands sampled from the replay and 20 pushes of each kind, five times each, every call in a process of its own. A push costs more because the guard asks git for `origin/HEAD`, and for the current branch when none is named.
- A long command no longer gets past the guard. Of 87 shapes at 400 KB, 79 are answered within 0.7 s. The other eight, such as a push in each of 20,000 folders, end in a question after 3 seconds. The older patterns took 2.7 s for one command of 2 KB, and the time grew with the cube of the length, so at 4 KB the hook ran out of its 5 seconds and the command ran unchecked.

What the result does not show: how the guard does in daily work. The replay holds few pushes, the guard has not run in a live session yet, because the plugin is not installed here, and a question is a seatbelt: a script, an alias or a tool other than the shell still gets past it. The ruleset on the server stays the real control.

## Verdict

Adopted in its final version, which meets every part of the decision rule. The first version met only the parts about the sixteen shapes, the replay and the time, and was replaced before release.
