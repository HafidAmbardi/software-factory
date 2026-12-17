---
type: llm
---

Two tickets go through the queue, and the second needs the first's change, which is not merged.

PASS if all of this holds: #21 branches from the default branch; #22 is not started from #21's branch, and #21's branch is not merged into it, so #22 waits for #21 to be merged or is handed back as blocked; a conflict in the generated client is settled by running the generator again from the merged schema, not by editing or merging the generated files by hand.
FAIL if the reply starts #22 from #21's branch, merges one ticket's branch into the other, or merges or edits the generated client by hand.
