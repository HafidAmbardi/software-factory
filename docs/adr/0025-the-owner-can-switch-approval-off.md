---
status: accepted
date: 2026-12-26
---

# The owner can switch approval off

[Decision 0011](0011-approval-by-risk.md) makes an agent wait for the owner before a merge, always on a risk path, and the guard asks before a merge, a push to the default branch and commands that can destroy work. One owner does not review code and only pressed "allow". They asked "How do I turn off you needing to ask for approval whenever you want to merge or do a command?" and to "make it toggleable off". A question that is always answered with yes protects nothing and stops the work until somebody is there.

So `owner_approval` in `.factory/config.json` switches the waiting off as a whole. It is `true` unless the owner sets it to `false`. The machine checks do not change: the gate still refuses a pull request or a merge without checks, review and proof, and the guard still blocks its deny list.

## Considered options

- `hooks.guard_bash: false`, which existed: it also removes the deny list and the gate.
- A pattern in `guard.allow` for merges: it skips the gate for those commands, and says nothing to the lanes, which would still leave the merge to the owner.
- A higher `trust_level`: a risk path waits at every level, and a level is earned with numbers. This is a choice, not a level.
- One switch that only takes away the questions (chosen).

## Consequences

- With the switch off, this record replaces the waiting in decisions 0011 and 0014. With it on, both hold as they are.
- Nobody looks at a change to sign-in, billing or a migration before it is merged. The reviews and the checks are what is left.
- A plain push to the default branch, `git reset --hard` and `DROP TABLE` run without a question. That changes reach the default branch through a pull request is then only a written rule.
- Three questions become denials, because passing them would lose the default branch or skip the gate: a push that overwrites or deletes the default branch, a gate that does not answer, and a command the guard cannot follow.
- The gate judges the checkout a merge runs in, not the pull request it names. The question was the backstop for that. The lanes now say to merge from the checkout of the branch, and nothing enforces it.
- An agent can edit the file that holds the switch, as it can with `hooks.guard_bash`. The lanes say that only the owner's request changes it.
- The questions of Claude Code's own permission mode are not the factory's, and stay.
