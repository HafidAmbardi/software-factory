---
status: accepted
date: 2026-12-13
---

# Route every request through one intake skill with four lanes

The owner wants to type a request and have the right amount of process happen. The full process on a typo wastes time and plan usage. No process on a feature causes rework. So one skill that the model starts by itself, `factory:intake`, picks a lane (fast, bug, full or queue), says which in one line, and runs it. A hook adds a short factual note to each prompt so the skill is not forgotten in a long session.

## Considered options

- Always run the full process: simple, and far too heavy for most requests.
- Have the user pick a command each time: accurate, but it is the manual work the owner wants to avoid.
- A hook that classifies the prompt and forces a lane: a hook cannot start a skill, and a wrong forced lane is worse than a wrong suggested one.
- One intake skill that chooses and can be overruled (chosen).

## Consequences

- The lane line makes routing visible and testable. The eval cases in `plugins/factory/evals/` check it.
- When two lanes fit, the heavier one wins. A change to a risk path is never fast.
- The note is printed once per session since [decision 0016](0016-budget-for-always-loaded-text.md). Before that it was added to every prompt. `routing.reminder` in the config brings that back or turns the note off.
- Follow-up questions are expected in the full lane and nowhere else.
- The sweep of issues and pull requests is a page of the same skill and not a fifth lane, because it changes no code. See [decision 0018](0018-sweep-the-tracker-with-a-script.md).
