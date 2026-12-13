# Eval results

One file per day on which the eval cases were run, `YYYY-MM-DD.json`, with each case's score, the difference the plugin made, and a hash of each skill the case covers. For each case the audit reads the newest file that holds it. It says which skills were never measured, which changed since, and which showed no gain.

Run the cases with:

```sh
scripts/run_evals.py
```

It calls the built-in `claude plugin eval`, which runs each case three times with the plugin and three times without it, and stops at a list-price estimate of 5 dollars. A run that stops there measures nothing. Take one skill at a time, as in `scripts/run_evals.py --case 'intake-*'`, or raise `--max-cost-usd`. Every run spends your plan usage, so an agent runs it only when you or an improvement cycle asks for it. Claude Code asks once whether you trust the folder, and that answer is yours. The full result, with transcripts and local paths, stays in a folder that git ignores. The file here holds only names, numbers and hashes.

**No run is recorded yet.** Until one is, the audit lists every skill as unmeasured.
