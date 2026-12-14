---
critiqued: 2026-12-09
---

# QA: room in the next firing

## Checks

| id | Check | Result | Evidence | Cites |
|---|---|---|---|---|
| CHECK-1 | At 1280 px: three stacks, six rows of two halves, each half 64 px or more each way. | pass | `shots/board-default-1280-r1.txt` | SPEC-1 |
| CHECK-2 | At 375 px: one stack per view, halves 64 px or more. | pass | `shots/board-default-375-r1.txt` | SPEC-1 |
| CHECK-3 | Loading shows shelf lines and nothing else. | pass | `shots/board-loading-1280.txt` | SPEC-1 |
| CHECK-4 | Free, taken and own halves have three different fills, and own halves say "Yours". | pass | `shots/board-success-1280.txt` | SPEC-2 |
| CHECK-5 | The count is the largest thing on the board and its digits keep their width. | pass | `shots/board-default-1280-r1.txt` | SPEC-3 |
| CHECK-6 | A full firing says "Full" and names the next glaze firing, whose stack is outlined. | pass | `shots/board-partial-1280.txt` | SPEC-4 |
| CHECK-7 | The empty, error and offline lines match the words in the skeleton; offline halves have no outline. | pass | `shots/board-empty-1280.txt` with `shots/board-error-1280.txt` and `shots/board-offline-1280.txt` | SPEC-5, SPEC-2 |
| CHECK-8 | The sheet's buttons are 64 px high and the main button is the only cobalt on it. | pass | `shots/sheet-default-1280.txt` and `shots/sheet-default-375.txt` | SPEC-6 |
| CHECK-9 | The refusal says what is left and the stepper is back at 1. | pass | `shots/sheet-error-1280.txt` | SPEC-7 |
| CHECK-10 | After giving back, the undo line shows and restores the claim. | pass | `shots/sheet-give-back-1280.txt` | SPEC-6, SPEC-8 |

## Critique of the built screens

| id | Issue | Severity | Status | Cites |
|---|---|---|---|---|
| ISSUE-7 | `board-default-375.txt`, the stack: the halves are 58 px high, under `size.half`. Fixed in the build: the stack takes the full width. New screenshot `board-default-375-r1.txt`. | 3 | fixed | CHECK-2, SPEC-1 |
| ISSUE-8 | `board-default-1280.txt`, the counts: the digits change width from "5" to "11", so the headings shift. Fixed: tabular numbers. New screenshot `board-default-1280-r1.txt`. | 1 | fixed | CHECK-5, SPEC-3 |

## Plan for trying it on people

Not run. The owner runs it; each row tests an open assumption.

| Who | Task | Result that would change the design |
|---|---|---|
| Five members at the wall tablet, straight from the wheel | Claim two halves in the next glaze firing, then give one back | More than one missed tap in ten claims refutes ASSUME-2: the targets grow, or the stepper is replaced. |
| Every member, over two firings, with the paper sheet left up | Claim room as they usually would | More than a quarter of the pieces on paper only refutes ASSUME-1: the manager loads from the board alone, and says so on it. |
| The members' meeting | Say whether they want a message when a firing is unloaded | A third or more saying yes confirms ASSUME-3: REQ-6 becomes a `should` in new work. |
