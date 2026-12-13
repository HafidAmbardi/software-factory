# Eval results

One file per day on which the eval cases were run, `YYYY-MM-DD.json`, with each case's score, the difference the plugin made, and a hash of each skill the case covers. For each case the audit reads the newest file that holds it. It says which skills were never measured, which changed since, and which showed no gain.

Run the cases with:

```sh
scripts/run_evals.py
```

It calls the built-in `claude plugin eval` with and without the plugin. It spends plan usage, stops at a list-price estimate of 5 dollars unless told otherwise, and asks you once to trust the plugin folder. Only you can answer that, so no agent runs it for you. The full result, with transcripts and local paths, stays in a folder that git ignores. The file here holds only names, numbers and hashes.

**No run is recorded yet.** Until one is, the audit lists every skill as unmeasured.
