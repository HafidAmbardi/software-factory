---
id: 0000
title: Short name of the change
status: proposed
opened: YYYY-MM-DD
closed:
touches: path/one, path/two
---

# NNNN: Short name of the change

## Evidence

What was observed, with links: the findings lines, the alarm, or the audit finding. Not what might be better.

## Hypothesis

If we change X, then Y will happen, because Z.

## Change

The smallest change that tests the hypothesis. Which rung of the ladder it is: delete, deterministic check, configuration switch, upstream bump, or instruction edit.

## Measure

- Primary metric: the one number that decides this.
- Guardrails: numbers that must not get worse (cost, time, other eval cases).
- Method: which eval cases or which check, how many runs, which pinned model.
- Budget: the cost ceiling for this cycle.

## Decision rule

Written before the run. What result means adopt, and what result means reject.

## Result

The numbers, the command that produced them, and where the output is.

## Verdict

adopted, rejected, inconclusive or no-change, in one sentence, with the reason.
