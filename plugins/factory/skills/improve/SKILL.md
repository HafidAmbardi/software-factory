---
name: improve
description: Run one measured improvement cycle on the factory setup. Reads the findings inbox, the newest audit and the metrics, tests at most one change against evidence, and records the result. The default outcome is no change. Use when the user asks to improve or tune the factory setup, or when a scheduled run asks for it.
---

# Improve

One cycle, one record. The cycle exists to find out whether a change helps. Most cycles should end with no change.

Read the limits from `.factory/config.json` under `improve` and `alarms`.

## 1. Check that a cycle may start

Read the records in `docs/factory/experiments/`.

- A record with status `running` exists: continue that one from its step. Start nothing new.
- The last `improve.pause_after_no_change_cycles` records all have status `no-change`: the loop is paused. Go on only for an alarm in step 2, or a line under `## Open` in `docs/factory/findings.md` dated after the last of them. Otherwise say so and what would lift the pause, and stop. A lifted pause still needs the evidence of step 3.

## 2. Take a snapshot

Run `python3 "${CLAUDE_SKILL_DIR}/scripts/collect_metrics.py" --repo-dir .` and read the output. `alarms` lists drift. `findings.caught_by` says which step caught the faults of the window; `after merge` and `owner` mean that no step did. `notes` says when there is too little data to judge. Too little data is not an alarm.

## 3. Collect evidence

A candidate needs at least one of:
- `improve.min_evidence` lines under `## Open` in `docs/factory/findings.md` with the same cause;
- an alarm from step 2;
- `pull_requests.reviews.median_rounds` above `review.max_rounds`;
- a finding in the newest audit with the verdict `remove`, `replace` or `bump`.

Where `docs/factory/lessons.md` exists, read it here. A candidate that repeats a line under its "What does not work" needs new evidence that the line is wrong.

Anything else is an idea, not evidence. Drop it. A suggestion to adopt a different upstream skill or tool is a candidate only if it names the recorded failures it would fix.

No candidate: write a record with status `no-change`, one sentence on what was looked at, and stop.

## 4. Pick the change

Take at most `improve.max_changes_per_cycle` candidates, in this order: a cause that reached the default branch or that the user had to point out; one that a late step caught. To delete a step that costs time, show that no line and no pull request of the window names a blocker it caught. Skip a candidate whose files were changed by a cycle within the last `improve.cooldown_days`, unless the change is a revert.

For each, choose the cheapest fix that would work, in this order:
1. delete something;
2. a deterministic check: a lint rule, a test, a hook, a deny rule;
3. a configuration switch;
4. an upstream version bump;
5. an edit to instructions, as a short itemised change of 20 lines or fewer, never a rewrite.

## 5. Write the record first

Copy [experiment-template.md](experiment-template.md) to `docs/factory/experiments/<next number>-<slug>.md`. Fill in the hypothesis, the metric, the method and the decision rule before touching anything else. Set status to `running`.

Done when the record says what result would count as a rejection.

## 6. Make and test the change

Work on a branch. Download or run a tool that is not installed yet only after the user has said yes to that tool at that commit.

- A skill or hook change: run `claude plugin eval <plugin directory> --case <affected cases> --no-publish --max-cost-usd <improve.max_cost_usd>` on the branch and on the default branch, with the same pinned `--model`. Compare the two. The first run asks the user to trust the folder, and that answer is theirs. Every run spends their plan usage. In the factory's own repository, record the branch's result with `python3 scripts/run_evals.py --from-json <its aggregate-result.json>`. Otherwise the audit still calls the skill unmeasured.
- A deterministic check: show it failing on the recorded failure and passing after the fix.
- A configuration switch or upstream bump with no eval case that covers it: mark the record as a live trial with an end date and the metric that will decide it. The cycle ends here until that date.

Read the diff yourself before trusting a score. A change that names a test case, or that only makes sense for the eval, is rejected whatever the score says.

## 7. Decide by the rule you wrote

- `adopted`: the result met the rule.
- `rejected`: it did not.
- `inconclusive`: the result is inside the noise. Treat it as rejected and revert.

Fill in the result and its evidence. Move the findings that led here to `## Handled` with ` -> experiment <id>`. Add a line to `CHANGELOG.md` for an adopted change. Whatever the verdict, add what the measurement settled to `docs/factory/lessons.md`, with the number; create the page if it is missing.

## 8. Hand over

Take the branch through steps 5 to 7 of the Full lane in [lanes.md](../intake/lanes.md). The pull request is titled `factory: <change>` and holds the change and the record. Tell the user the verdict and the one number behind it.
