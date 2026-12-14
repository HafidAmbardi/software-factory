# Eval results

One file per day on which the eval cases were run, `YYYY-MM-DD.json`, with each case's score, the difference the plugin made, and a hash of each skill the case covers. For each case the audit reads the newest file that holds it. It says which skills were never measured, which changed since, and which showed no gain.

Run the cases with:

```sh
scripts/run_evals.py
```

It calls the built-in `claude plugin eval`, which runs each case three times with the plugin and three times without it, and stops at a list-price estimate of 5 dollars. A run that stops there measures nothing. Take one skill at a time, as in `scripts/run_evals.py --case 'intake-*'`, or raise `--max-cost-usd`. Every run spends your plan usage, so an agent runs it only when you or an improvement cycle asks for it. Claude Code asks once whether you trust the folder, and that answer is yours. The full result, with transcripts and local paths, stays in a folder that git ignores. The file here holds only names, numbers and hashes.

**No run is recorded yet.** Until one is, the audit lists every skill as unmeasured.

## What the difference counts

The difference is the score with the plugin minus the score without it. A check that only the plugin can pass therefore shows a gain whatever the plugin is worth. The lane line is such a check, because a session without the plugin never prints it. So the graders that read it are marked `arm: with-only`. [Claude Code leaves those out of both scores](https://code.claude.com/docs/en/plugin-evals.md#compare-against-a-no-plugin-baseline) and shows in `report.html` whether each passed in the runs with the plugin. `intake-question` is the exception. No lane is the right answer there, so its checks count on both sides and can only show harm.

A wrong lane no longer lowers a score, and the file here does not show it. Read it in the report. To make every grader count, run the cases with the plugin only. That gives a score and no difference, and it spends plan usage too:

```sh
claude plugin eval ./plugins/factory --case 'intake-*' --ablation none --no-publish --max-cost-usd 5
```

Each case needs a grader on the work itself that a good session without the plugin could pass. When every grader of a case is left out, Claude Code counts them all again.

Two cases have no such grader yet, so their gain says little. `intake-sweep` asks for the factory's own script, and `improve-pause-lifted` for a rule that only the skill states. The `arm` field does not help there, because no grader would be left to count.
