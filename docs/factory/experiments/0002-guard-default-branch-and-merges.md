---
id: 0002
title: Ask before a push to the default branch or a merge
status: running
opened: 2026-12-14
closed:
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

## Verdict
