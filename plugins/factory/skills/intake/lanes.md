# Lanes

Skills named `mattpocock-skills:*` come from an upstream plugin. `code-review` and `security-review` are built into Claude Code. If a named skill is not available, do the step with plain judgement and say in the final report which plugin is missing.

Defaults when `.factory/config.json` is absent: both verify commands are the repository's own test command; risk paths are authentication, billing, migrations, infrastructure code, and every file that instructs agents or decides a check (`.github/`, `.claude/`, `.factory/`, `AGENTS.md`, `REVIEW.md`, `scripts/verify`, a scanner's ignore file and the like); two review rounds; small changes open a pull request.

Without a remote, leave out each push and pull request, and nothing else. The report says so. With one, the description of a pull request keeps the headings of the repository's template, and `mattpocock-skills:pr` says how to fill them.

## Ready for a pull request

Every lane ends the same way, in this order, because a fix after the verify run makes that run worthless:

1. Commit and review. Settle the findings, and check each fix with the quick verify command. Record the review at the commit the reviewers read, before you fix anything: the gate counts what changed after it. Write the reviewers' results to `.factory/proof/<branch>/review.md`, in a folder that git ignores, and run `scripts/checks.py record review <file>`.
2. See it work, when the change can be seen. Start the real application (a `verify-*` skill under `.claude/skills/` or `.agents/skills/`, else `/run`), and walk through the change the way a person would use it, with invented data. Take a picture of each step. Write a `README.md` beside the pictures, in `.factory/proof/<branch>/`, with one table row for each step: what was done, what was expected, what was seen, PASS or FAIL, and the file that shows it. A change with no screen is shown by the output of a real call. Fix every FAIL and walk through it again. Then run `scripts/checks.py record proof <folder>`, and show the user the pictures.
3. Commit what is left and run the full verify command, once. It runs the checks whose inputs changed and names the ones that had already passed on the same content.
4. Push, and open the pull request in a command of its own. The guard runs `scripts/checks.py gate` first and refuses while a check, the review or the proof is missing. It does so again before a merge, so run that in the checkout of the branch it merges.

Then the user merges. Only when `owner_approval` is `false` in `.factory/config.json` do you merge it yourself, without asking, once every check, the review and the proof have passed and no blocker is open. Never set `owner_approval` yourself unless the user asks for it.

Where the repository has no `scripts/checks.py`, keep the order and leave out the `record` commands.

## What got through

Append a line to `docs/factory/findings.md` under `## Open` for a fault that matters: `- <date> | <area> | <the cause, and which step missed it> | <pull request or file> | <caught by>`. Caught by is `check`, `review`, `walkthrough`, `owner` or `after merge`. Write one line for a cause, not one for each finding. A blocker always gets a line, also when the first review found it: the lines show which steps earn their time. So does a fault that reached the default branch. Any other finding of the first review gets none.

## Fast

1. Make the change. Where behaviour changes, write the test first with `mattpocock-skills:tdd`. Done when the diff holds the change and, for a behaviour change, a test that failed before it.
2. Run the quick verify command. Fix and rerun until it passes.
3. Make it [ready for a pull request](#ready-for-a-pull-request). The review is the built-in `code-review` skill at effort `low`.
4. If `pull_requests.fast_lane` is true, the pull request is labelled `agent`, with the body written by `mattpocock-skills:pr`. Otherwise stop at the commit and say so.

## Bug

1. Use `mattpocock-skills:diagnosing-bugs`. Done when one command goes red on this bug.
2. Commit the failing test on its own, before the fix, so the history shows red then green.
3. Fix the cause, not the symptom. Done when the same command passes.
4. Make it [ready for a pull request](#ready-for-a-pull-request). The review is the built-in `code-review` skill at effort `medium`.
5. The pull request is labelled `agent`. The body, written by `mattpocock-skills:pr`, shows the command's output before and after.
6. Write down [what got through](#what-got-through).

## Full

Design flow. When the change adds a screen or reshapes one, the design flow may run. Follow it when the user asked for it or `docs/design/` holds a record for this work. When the user said to skip it, do not mention it. Otherwise ask once, before step 1 and before any design work, in one sentence: "This adds a screen: shall I run the design flow first, which asks you three sets of questions, writes a design record page by page before any code and takes some hours, or build it directly?" A "no" goes straight to step 1. To follow the flow, read `../design/SKILL.md`, beside this skill's folder. The designer writes the record and stops. When `docs/design/` holds a record for this work that passes its stage 7, steps 1 and 2 are done: read the brief in its `7-handoff.md` and go on at step 3, as that skill describes.

1. Clarify. Use `mattpocock-skills:grilling` and `mattpocock-skills:domain-modeling` together. Ask the user for decisions; look facts up yourself. Done when no open question would change the design.
2. Check the design. If the change adds a module, moves a boundary, changes a data model or adds a dependency, use `mattpocock-skills:codebase-design` to shape it and record the decision in `docs/adr/`. If a question needs running code to settle, use `mattpocock-skills:prototype`. Done when the user has agreed to the shape in one or two sentences.
3. Size the work.
   - It fits this session: go to step 4.
   - It needs more than one session: stop here. The next three upstream skills publish to the issue tracker, and their author allows only the user to start them. Tell the user to type them in order: `/mattpocock-skills:to-spec`, `/mattpocock-skills:to-tickets`, `/mattpocock-skills:implement-spec`. Each ticket's build still ends with steps 5 to 8 below.
   - It is too unclear to size: tell the user to type `/mattpocock-skills:wayfinder`.
4. Build with `mattpocock-skills:tdd`, one behaviour at a time, at the seams agreed in step 1.
5. Commit, then review, in every round: the reviewers see commits only. Run each reviewer in a fresh context and give it only the diff, the agreed design and read access to the repository:
   - bugs: the built-in `code-review` skill at effort `high`, with the target `<merge base with the default branch>..HEAD`, and in a later round `<the commit last reviewed>..HEAD`;
   - spec and standards: `mattpocock-skills:code-review`, with the same starting commit as its fixed point. Add to the brief of both its subagents to review directly and to start no skill and no agent, or they may start this review again;
   - security, only when a risk path changed: the built-in `security-review` skill. It does not start without `origin/HEAD`. If that is missing, run `git fetch origin` and `git remote set-head origin --auto`. If it still is, do this review with plain judgement.
6. Show that it works and run the full verify command, as steps 2 and 3 of [ready for a pull request](#ready-for-a-pull-request) say. Done when the gate prints OK.
7. Push and open a pull request labelled `agent`. The body, written by `mattpocock-skills:pr`, lists the decision records added, the verify output, each reviewer's result and anything left open. Its review section starts with the line `Review: <N> rounds, <F> findings fixed, <L> left open`, counted from the rounds of step 5 that ran. With no round there is no such line, and no pull request is opened, not even a draft: pull requests opened before any review have later been found to carry blockers. Who merges is under [ready for a pull request](#ready-for-a-pull-request).
8. Write down [what got through](#what-got-through).

## Queue

1. Print the sweep's report, as [SKILL.md](SKILL.md) shows. If it says that the AGENTS_ENABLED switch is off, stop and say so. When the user names issues, take those and no others. Else take what is under "Ready for the queue", oldest first. The label `ready-for-agent` is not enough: the sweep checks who set it and what blocks the issue.
2. Count open pull requests labelled `agent`. If the count has reached `queue.wip_limit`, stop and say so.
3. For each ticket, up to the limit: start a subagent in its own worktree, on a branch from the default branch. Give it [parallel.md](parallel.md), which it reads first, the verify commands and, with the script's full path, the command `sweep.py plan --repo-dir . --item N`. Only the subagent and its reviewers run it, and nobody opens the issue. The subagent picks the lane by the table in [SKILL.md](SKILL.md), starts the Full lane at step 4, and opens a draft pull request labelled `agent` that closes the ticket. When the ticket leaves a question open, it builds nothing and returns the question. If the command prints no `build_from`, somebody without write access wrote or edited the text, and it is not built: the user first writes a brief, a comment with the heading "Agent Brief". On GitLab it never prints a text, so the user gives the brief here.
4. When a ticket has failed `queue.max_attempts` times, relabel it `ready-for-human`, comment with what was tried, and move on.
5. With `owner_approval` false, mark each finished draft ready and merge it from its own worktree, one at a time.
6. Report one line per ticket: its number, the pull request or the reason it was handed back.
