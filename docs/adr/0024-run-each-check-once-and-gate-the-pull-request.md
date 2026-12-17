---
status: accepted
date: 2026-12-17
---

# Run each check once for each state of its inputs, and gate the pull request

The owner asked for the factory to be "100x more efficient and consistent without sacrificing code quality at all", that "small changes should run only the tests that relate to the code that changed", and noted that "sometimes the agent forgets to show proof when it finishes a feature by simulating using it in a real environment".

The first big run had started the full verify 87 times for about 18 pull requests. The lanes caused part of it: they verified before the review, so every fix called for another run. Nothing remembered a pass, so the agent, the orchestrator and the merge each ran it again on the same content. And the rules on reviews and proof were sentences, which an agent can forget.

So a product repo lists its checks with the files each one reads. `scripts/checks.py` skips a check only when the same command has passed on the same content of those files, in any worktree of the clone. The lanes review first, prove second and verify last. The guard runs a gate before `gh pr create` and refuses while a check, the review or the proof is missing.

## Considered options

- Path filters, as most CI services have them: they compare with a base branch and skip what the paths do not touch. Nothing then shows that the skipped check ever passed on this content, and a file that no filter names is skipped in silence. The product repo of the first run had such a hole: tests of its web package read two files that belong to its Go code, and the filter did not know.
- Turborepo, Nx or Wireit: they remember by content too, but describe packages of JavaScript, and a product repo may have none.
- mise tasks with `sources`: one memory for each checkout, so each worktree starts again.
- The result caches of the tools themselves, such as Go's: kept, and better than anything above where they exist. Most linters, type checkers and builds have none.
- A small script with declared inputs (chosen). It is custom code, about 700 lines with the gate.

## Consequences

- The inputs have to be right. A file that no check names counts as an input of every check, so a forgotten file costs time and not safety. A file that is named by one check and also read by another is the case that remains, and the setup playbook has a test for it: run each check in a folder that holds only its inputs.
- A check whose answer depends on the outside world gets an age limit. A check that compares with another commit says so.
- Only passes are remembered, so a failure is always shown again.
- A flaky check that passed once counts as passed for that content. `--fresh` runs it again.
- The memory is a file that an agent could write by hand. The gate is against forgetting, not against deceit.
- The gate sees `gh`, `gh api` and a connector's `create_pull_request` tool. A pull request opened in the browser or with `curl` does not pass it.

## Evidence

The measurements are in [the efficiency report](../factory/efficiency/2026-12-17.md).
