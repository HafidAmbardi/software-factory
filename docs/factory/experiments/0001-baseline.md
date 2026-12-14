---
id: 0001
title: Baseline for version 0.1.0
status: no-change
opened: 2026-12-14
closed: 2026-12-14
touches:
---

# 0001: Baseline for version 0.1.0

This record fixes the starting point. It changes nothing. Later cycles compare against the numbers here.

## Evidence

Three things went wrong while version 0.1.0 was built. They are in [findings.md](../findings.md) under Handled, and all were fixed before this baseline:

- The first Stop hook never checked committed work and could block only once.
- The first script contracts left output shapes open, so each implementer had to choose.
- The second Stop hook would have blocked an agent that was only asked a question in a repository with failing work in progress.

One review round with the built-in `/code-review` then reported ten findings in the hooks and scripts. All ten were fixed, each with a test. Two matter for every later cycle, because they were errors in the measuring itself: the metrics script missed the transcripts of subagents (about two thirds of the output tokens in this window) and counted system notices as typed prompts (15 counted, 5 real).

No finding is open, so there is no evidence for a change.

## Hypothesis

None. A baseline tests nothing.

## Change

None.

## Measure

- Primary metric: none for this cycle.
- Guardrails: the unit tests, the repository checks and the plugin validator pass.
- Method: `scripts/verify`, and one metrics snapshot taken with `collect_metrics.py --no-network`.
- Budget: no eval run, so no cost.

## Decision rule

A baseline is always `no-change`.

## Result

| What | Value | Source |
|---|---|---|
| Unit tests | 115 pass | `python3 -m unittest discover -s tests` |
| Repository checks | 10 ran, no problems | `python3 scripts/check_repo.py` |
| Plugin validation | passes for the marketplace and the plugin | `claude plugin validate . --strict`, Claude Code 2.1.345 |
| Eval cases | 6 written, 0 run | `plugins/factory/evals/` |
| Merged pull requests in the window | not read (no remote yet) | `docs/factory/metrics/2026-12-14.json` at commit `c5187d1`; release 0.2.0 wrote a new one on the same day |
| Sessions, typed prompts | 4, 5 | the same snapshot |
| Output tokens, subagents included | about 1.25 million | the same snapshot |

The token figure covers building the factory itself in one long session. It is not a per-change cost and should not be compared with later windows of ordinary work.

What this baseline cannot say: whether intake picks the right lane, and whether any skill improves on running without it. Those need the eval cases to run, which has not happened. The first eval run is the first measurement worth comparing. The [audit of the same day](../audits/2026-12-14.md) lists the rest of what is unverified.

## Verdict

no-change: this is the baseline, and no finding is open.
