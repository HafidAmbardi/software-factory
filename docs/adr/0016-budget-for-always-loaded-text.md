---
status: accepted
date: 2026-12-14
---

# Hold always-loaded text to a budget

The owner asked to "be very aware of preventing prompt bloating", so that unused skills are not added to the prompt and redundancy stays "to an absolute minimum". Some of the factory's text reaches every session whether it is needed or not: the root instruction file, the name and description of each skill the model may start, and the notes that hooks print. This decision gives that text a limit, has the audit measure it, and says where new text goes instead. The limit is 5,400 characters at session start, about 2,000 tokens, and nothing on every prompt.

## Considered options

- Judge each addition by taste: every line looks cheap on its own, and no single addition ever breaks anything.
- Count skills only: the routing note was the largest cost in a long session, and Claude Code's own per-plugin figure does not count hook text.
- A budget in characters that a script can compute without a network call or a model, with a tripwire for each part (chosen).

## Where new text goes

In this order. Take the first that works.

1. An upstream or built-in skill, named in a lane.
2. A reference file that a skill or a lane reads on demand.
3. A skill that only the user can start (`disable-model-invocation: true`). Claude Code leaves its description out of the session.
4. A rule file limited to certain paths, written into a product repo by setup. A plugin cannot ship one.
5. A skill the model may start. This comes last, and it needs eval cases for when it should start and when it should not.

`factory:audit` and `factory:improve` stay open to the model, because a scheduled prompt cannot start a skill that only the user may start.

## Consequences

- The routing note is printed once per session, and again after compaction, instead of on every prompt. It said what the instruction file and the skill's own description already say. This replaces the per-prompt default of [decision 0005](0005-route-requests-by-lane.md). `routing.reminder` set to `prompt` brings it back.
- The risk is the one decision 0005 named: in a long session the agent may forget the lane. If findings show that, the default is worth an improvement cycle.
- This repository's `AGENTS.md` no longer repeats the lane table or the list of folders. Both stand in files it points to.
- The audit reports every limit that is passed and every pair of skills whose descriptions read alike.
- The budget covers this repository's own text. Upstream plugins add theirs: `mattpocock-skills` lists 11 skills with 2,262 characters. `/context` shows that share in a live session, and the audit report has a row for it.
- The limits are in `.factory/config.json` under `budget`. Raising one is a change to the setup like any other.

## Evidence

- Measured in this repository before and after: session start about 5,300 and about 4,400 characters, every prompt 293 and 0. At the old default, 19 prompts added more text than everything loaded at session start.
- With names and descriptions visible, two Claude models lost 0.08 of their pass rate with 52 skills installed and 0.14 with 102, against a library that held only the helpful ones. <https://arxiv.org/abs/2605.24050>
- The harm comes from choosing the wrong skill among many that look alike more than from the number of tokens. That is why the audit also compares descriptions.
- The limits themselves are judgement. No source gives a threshold for this setup, and the token figure is an estimate from character counts.
