# Lessons

What worked and what did not when the factory was made faster or stricter. Read it before choosing a change, so that a dead end is not tried twice. Each line names its evidence. The numbers are in [the efficiency report](efficiency/2026-12-17.md), unless a line says otherwise.

Add a line when a measurement settled something, also when the answer was no. Correct a line that a later measurement disproves, and say which one did.

## What works

- **Remember a pass by the content of the inputs, for the whole clone.** A repeated full verify went from 303 s to 0.5 s. Most of the waste was repeats: the agent, the orchestrator and the merge checked the same code.
- **Let an undeclared file run everything.** A forgotten file then costs time and not safety.
- **Prove the inputs in a folder that holds only them.** It found a root `.gitignore` that the format checks obey and the list had left out. Reading the configuration had not.
- **Plant faults before you trust a faster check.** Eight faults, each run through the quick and the full check, found the one hole that two review rounds had missed. Include faults that cross a language or a package.
- **Review, prove, then verify once.** A fix after a full verify calls for another one.
- **Make a rule a gate.** "Show it working in the real application" was a sentence, and it was forgotten. A refused pull request is not.
- **Keep whole-program checks out of commit hooks.** The median commit took 63 s, and 2.5 to 4 s without them. Verify runs them anyway.
- **Ask a fresh reviewer to attack a new check, and then to attack the fixes.** Round one found 12 defects in the check runner. Round two found that the fixes had made two new false passes.

## What does not work

- **Expecting 100 times on a real change.** It holds where nothing the checks read has changed. One changed code file still runs its own tests, types and build, and gained between 2 and 8 times.
- **Related tests alone before a pull request.** `vitest --changed` follows imports. It missed a fault in a file that a test opens by its path. Use it in the quick run only.
- **Dropping a step because it looks redundant.** Linking only the server in place of every program saved CPU time and stopped checking 102 programs. A reviewer found it.
- **Path filters as the only guard.** They skip what no filter names in silence, and never show that the skipped check once passed.
- **Trusting that a check ran.** Hooks and tests that step aside when their tool is missing report a pass, and a memory keeps that pass. The setup step of the checks must fail when a tool is missing.
- **A writer beside its readers.** A check that rewrites files another check reads gives either of them a false result. It runs alone, and the others are decided after it.
- **Waiting in a `sleep` loop.** It was about 56 percent of the tool time of one 16-hour session. Start the command in the background and let its end call you.
- **Timing on a busy machine, or past the shared queue.** The same web change took 462 s at load 90 and 128 s at load 29. Write the load beside each time, and compare CPU seconds too.
- **A wall-time limit in a test.** The guard's limit of 2.5 s failed on a busy machine, for the old code as well (2.97 s, of which 1.3 s was its own CPU time). The test now limits CPU time, with the same number.
- **Blaming the agent first.** The repeated verifies looked like an agent's mistake. The lane had ordered them.

## Where time is left

- Splitting the longest checks, such as the whole web test suite, or running them on more cores. Below the longest affected check, only that helps.
- The factory's own `scripts/verify` does not use the check runner yet.
- Cold caches: the first full verify on a machine stays as long as its checks are.
