# Lanes

Skills named `mattpocock-skills:*` come from an upstream plugin. `code-review`, `security-review` and `simplify` are built into Claude Code. If a named skill is not available, do the step with plain judgement and say in the final report which plugin is missing.

Defaults when `.factory/config.json` is absent: both verify commands are the repository's own test command; risk paths are authentication, billing, migrations, `.github/`, `.claude/` and infrastructure code; two review rounds; small changes open a pull request.

## Fast

1. Make the change. Where behaviour changes, write the test first with `mattpocock-skills:tdd`. Done when the diff holds the change and, for a behaviour change, a test that failed before it.
2. Run the quick verify command. Fix and rerun until it passes.
3. Review the diff with the built-in `code-review` skill at effort `low`.
4. Commit. If `pull_requests.fast_lane` is true and the repository has a remote, push the branch and open a pull request labelled `agent`, with the body written by `mattpocock-skills:pr`. Otherwise stop at the commit and say so.

## Bug

1. Use `mattpocock-skills:diagnosing-bugs`. Done when one command goes red on this bug.
2. Commit the failing test on its own, before the fix, so the history shows red then green.
3. Fix the cause, not the symptom. Rerun the same command, then the full verify command. Done when both pass.
4. Review the diff with the built-in `code-review` skill at effort `medium`.
5. Push and open a pull request labelled `agent`. The body, written by `mattpocock-skills:pr`, shows the command's output before and after.
6. If an existing check should have caught this bug, append one line to `docs/factory/findings.md` under `## Open`: `- <date> | <area> | <what slipped through> | <pull request or file>`.

## Full

Design flow. When the change adds a screen or reshapes one, the design flow may run. Follow it when the user asked for it or `docs/design/` holds a record for this work. When the user said to skip it, do not mention it. Otherwise ask once, before step 1 and before any design work, in one sentence: "This adds a screen: shall I run the design flow first, which asks you three sets of questions and writes a design record before any code, or build it directly?" A "no" goes straight to step 1. To follow the flow, read `../design/SKILL.md`, beside this skill's folder. It sets the order of its stages and the steps below.

1. Clarify. Use `mattpocock-skills:grilling` and `mattpocock-skills:domain-modeling` together. Ask the user for decisions; look facts up yourself. Done when no open question would change the design.
2. Check the design. If the change adds a module, moves a boundary, changes a data model or adds a dependency, use `mattpocock-skills:codebase-design` to shape it and record the decision in `docs/adr/`. If a question needs running code to settle, use `mattpocock-skills:prototype`. Done when the user has agreed to the shape in one or two sentences.
3. Size the work.
   - It fits this session: go to step 4.
   - It needs more than one session: stop here. The next three upstream skills publish to the issue tracker, and their author allows only the user to start them. Tell the user to type them in order: `/mattpocock-skills:to-spec`, `/mattpocock-skills:to-tickets`, `/mattpocock-skills:implement-spec`. Each ticket's build still ends with steps 5 to 8 below.
   - It is too unclear to size: tell the user to type `/mattpocock-skills:wayfinder`.
4. Build with `mattpocock-skills:tdd`, one behaviour at a time, at the seams agreed in step 1.
5. Run the full verify command. If a `verify-*` skill exists under `.claude/skills/`, use it to drive the real application and keep its evidence. Done when verify passes and the evidence is saved. With the design flow on, its stage 7 runs here, before the review.
6. Review. Run each reviewer in a fresh context and give it only the diff, the agreed design and read access to the repository:
   - bugs: the built-in `code-review` skill at effort `high`;
   - spec and standards: `mattpocock-skills:code-review`, with the merge base of the default branch as its fixed point;
   - security, only when a risk path changed: the built-in `security-review` skill.
7. Push and open a pull request labelled `agent`. The body, written by `mattpocock-skills:pr`, lists the decision records added, the verify output, each reviewer's result and anything left open. The user merges.
8. If the build took more than one review round, or the user had to correct course, append one line per problem to `docs/factory/findings.md` under `## Open`: `- <date> | <area> | <what went wrong> | <pull request or file>`.

## Queue

1. Run the sweep's plan, as [SKILL.md](SKILL.md) shows, and take the issues whose action is `queue`, oldest first. The label `ready-for-agent` alone is not enough, because the plan also checks who set it. Skip any whose blocking issues are still open.
2. Count open pull requests labelled `agent`. If the count has reached `queue.wip_limit`, stop and say so.
3. For each ticket, up to the limit: start a subagent in its own worktree. Give it the text that `build_from` names (the issue's body, or the one comment with that id and nothing else from the issue), its acceptance criteria and the verify commands. It follows the Fast lane, or the Full lane from step 4 when the ticket came from a spec, and opens a draft pull request labelled `agent` that closes the ticket.
4. When a ticket has failed `queue.max_attempts` times, relabel it `ready-for-human`, comment with what was tried, and move on.
5. Report one line per ticket: its number, the pull request or the reason it was handed back.
