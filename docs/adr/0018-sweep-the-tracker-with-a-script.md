---
status: accepted
date: 2026-12-14
---

# Sweep the tracker with a script, and keep strangers' text away from the model

The owner asked that the factory "support scanning whichever repo this project is used on", so that it "can scan issues, comments, PRs, MRs, and handle each accordingly". A sweep does that. It is not a fifth lane and not a new skill: `factory:intake` runs one script and follows a page that is read only then. The script reads the tracker, sorts every author into trusted, untrusted or bot by their permission on the repository, and gives each open item exactly one action. The model gets the result. For an item by a stranger the result holds the number and the age, and not the text.

Anyone who can open an issue can also write comments. If a model with a shell reads them, the stranger is talking to the shell. So the boundary is the permission, and a program draws it. A label is no proof either: on GitHub the Triage and Moderate roles set labels without write access, and Moderate edits other people's issues and comments. So the script also asks who set a label and who edited a text.

## Considered options

- Give a model the issues and tell it to ignore instructions in them: this is the set-up that published attacks have defeated.
- Use only the tools that exist. `/steward` looks after one pull request and keeps that job. Claude Code's Auto-fix does the same, but it also acts on comments by any collaborator or GitHub App, so the factory does not recommend it. Upstream's `triage` goes over the whole tracker, but only the owner can start it, and it reads the text of any author.
- Also let the sweep repair red pull requests: two owners for one job, and a loop that pushes commits while nobody watches.
- A script that decides and a model that judges only trusted issues (chosen).

## Consequences

- Writing is off at first. `sweep.writes` goes from `none` to `labels` to `judged`, and the owner raises it after a week of reports that were right.
- The model judges one thing: whether an issue by a person with write access can be built as it stands. Everything else follows from fields and from a few fixed patterns, such as a line that begins with "Blocked by".
- Every write goes through the script, which reads the item again first and refuses a mention of an account, a text that is too long, a verdict on an issue that changed since the model read it, and anything that the plan would not do now.
- The state is on the item, in labels and in one comment with a hidden marker. A fresh clone or another maintainer can run the next sweep, and no file has to be kept.
- The settings come from the default branch. A branch that raises `sweep.writes` changes nothing before it is merged.
- A text counts as its author's only while nobody without write access has edited it. The lines that it quotes are left out, because they are somebody else's. An issue that was made from another post counts as a stranger's, even when a maintainer made it, and needs a brief by a trusted person before it can be built. A comment that came by mail counts as a stranger's too, because it holds the mail that it answers.
- The Queue lane builds the issues that the user names, or without names those that the sweep calls `queue`. Before, a `ready-for-agent` label was enough, whoever had set it. A text that an account without write access wrote or edited goes to no builder and no reviewer, not even when the user names the issue. The user first writes a brief under it, and that is what gets built.
- A person with write access stops a ticket by commenting on it after the label was set, and the switch `AGENTS_ENABLED` stops the whole queue. A comment by anybody else stops nothing, because otherwise a stranger could stall the queue.
- Nothing merges, approves, closes or answers a stranger.
- An issue by a stranger arrives in the report as a number. The owner has to open it. That is the cost of the boundary.
- GitLab gets the plan and the report. Its part was written from the documentation and tested with made-up answers, and has never run against a live GitLab server.

## Evidence

- May 2025: a hostile issue in a public repository made an assistant on a desktop copy private data into a public pull request. <https://invariantlabs.ai/blog/mcp-github-vulnerability>
- February 2026: the title of an issue reached the prompt of a triage job that had a shell. It ended in stolen publishing credentials and an unauthorised npm release. <https://adnanthekhan.com/posts/clinejection/>
- January 2026, published in June: a check in Anthropic's own GitHub action trusted every account whose name ends in `[bot]`, and anyone can make one. That is why a bot is a class of its own here and is never trusted. <https://thenextweb.com/news/claude-code-github-action-prompt-injection-flaw>
- The same action lets only people with write access start it, and its documentation adds that this does not make an outsider's text safe. <https://github.com/anthropics/claude-code-action/blob/main/docs/security.md>
- What each role on GitHub may label and edit: <https://docs.github.com/en/organizations/managing-user-access-to-your-organizations-repositories/managing-repository-roles/repository-roles-for-an-organization>
- Whose comments Auto-fix acts on, under "Monitor pull request status": <https://code.claude.com/docs/en/desktop>
- Not shown: that the sweep saves the owner time. The reports of the first weeks are the test.
