---
name: intake
description: Route a new request that will change files in this repository to a lane (fast, bug, full or queue) and run that lane. Use at the start of any task that edits code, configuration or docs, and to go through the open issues and pull requests. Not for questions, explanations, reviews or other read-only requests.
---

# Intake

Pick one lane, say which, then run it. The lane sets how much ceremony the change gets.

One request has no lane: going through the open issues, pull requests and their comments. That is a sweep. Run `python3 "${CLAUDE_SKILL_DIR}/scripts/sweep.py" plan --repo-dir . --format report` and follow [sweep.md](sweep.md) instead of the steps below.

## 1. Read the settings

Read `.factory/config.json`. It names the verify commands, the risk paths and the limits used below. If the file is missing, use the defaults at the top of [lanes.md](lanes.md) and tell the user once that `/factory:setup` has not been run here.

Done when you know the quick and full verify commands and the risk paths.

## 2. Choose the lane

| Lane | Choose it when |
|---|---|
| fast | The change is small and its expected behaviour is not in doubt: a few files, no risk path, no change to a public interface or a data schema. |
| bug | Something that worked is now broken, failing or slow. |
| full | A new feature, a refactor across modules, unclear requirements, or any change that touches a risk path, a public interface or a data schema. |
| queue | The user asks to work through tickets, by the label `ready-for-agent` or by number. |

When two lanes fit, take the heavier one. A change that touches a risk path is never fast.

Say the choice in one line before any other work, in this form, with the lane's name and one sentence of reason:

`Lane: <name>. <reason>.`

If the user names a different lane, switch without argument.

Done when that line is in your reply.

## 3. Run the lane

In [lanes.md](lanes.md), read what stands above the first lane and the section of the chosen lane, and no other. Follow its steps in order.

## Rules for every lane

- Work is done when the verify command passes, not when the code is written. Run it and read the output.
- If the same verify error survives three fix attempts, stop and report what was tried.
- The first review round reads the whole diff. Each later one reads only the commits since the last round and the code they touch. A round follows another only when the last one found a blocker, or when the gate says that too much changed since.
- A blocker is a failure that ordinary use reaches and that loses or leaks data, charges or sends what it should not, passes a consent or access rule, or stops a main task. Reproduce it, or show the line that causes it, before you fix it: reviewers rate too high. Fix any other finding that names a concrete failure in the same go, without a round of its own. List the rest without fixing them.
- After `review.max_rounds` rounds that still found a blocker, or when a finding came back, stop and give the user the reports. The change is too large or its design is wrong: say which, and propose how to split it.
- Never edit a path listed under `protected_paths`, and never weaken or skip a check, to make verify pass.
- Record a decision in `docs/adr/` when it is hard to reverse, would surprise a later reader, and was a real trade-off. The `mattpocock-skills:domain-modeling` skill holds the format.
- Never commit on the default branch. If you are on it, create a branch named `factory/<short-slug>` first.
- End with a short report: the lane, what changed, the verify result, the review result, and what is left for the user.
