---
critiqued: 2026-12-09
---

# QA: room in the next firing

## Checks

| id | Check | Result | Evidence | Cites |
|---|---|---|---|---|
| <a id="check-1"></a>CHECK-1 | At 1280 px: three stacks, six rows of two halves, each half 64 px or more each way. | pass | `shots/board-default-1280-r1.txt` | [SPEC-1](6-surface.md#spec-1) |
| <a id="check-2"></a>CHECK-2 | At 375 px: one stack per view, halves 64 px or more. | pass | `shots/board-default-375-r1.txt` | [SPEC-1](6-surface.md#spec-1) |
| <a id="check-3"></a>CHECK-3 | Loading shows shelf lines and nothing else. | pass | `shots/board-loading-1280.txt` | [SPEC-1](6-surface.md#spec-1) |
| <a id="check-4"></a>CHECK-4 | Free, taken and own halves have three different fills, and own halves say "Yours". | pass | `shots/board-success-1280.txt` | [SPEC-2](6-surface.md#spec-2) |
| <a id="check-5"></a>CHECK-5 | The count is the largest thing on the board and its digits keep their width. | pass | `shots/board-default-1280-r1.txt` | [SPEC-3](6-surface.md#spec-3) |
| <a id="check-6"></a>CHECK-6 | A full firing says "Full" and names the next glaze firing, whose stack is outlined. | pass | `shots/board-partial-1280.txt` | [SPEC-4](6-surface.md#spec-4) |
| <a id="check-7"></a>CHECK-7 | The empty, error and offline lines match the words in the skeleton; offline halves have no outline. | pass | `shots/board-empty-1280.txt` with `shots/board-error-1280.txt` and `shots/board-offline-1280.txt` | [SPEC-5](6-surface.md#spec-5), [SPEC-2](6-surface.md#spec-2) |
| <a id="check-8"></a>CHECK-8 | The sheet's buttons are 64 px high and the main button is the only cobalt on it. | pass | `shots/sheet-default-1280.txt` and `shots/sheet-default-375.txt` | [SPEC-6](6-surface.md#spec-6) |
| <a id="check-9"></a>CHECK-9 | The refusal says what is left and the stepper is back at 1. | pass | `shots/sheet-error-1280.txt` | [SPEC-7](6-surface.md#spec-7) |
| <a id="check-11"></a>CHECK-11 | At 375 px neither screen scrolls sideways. | pass | `shots/board-default-375-r1.txt` and `shots/sheet-default-375.txt` | [SPEC-1](6-surface.md#spec-1), [SPEC-6](6-surface.md#spec-6) |
| <a id="check-12"></a>CHECK-12 | Focus moves from a firing's heading to its halves, top shelf first. | pass | `shots/board-focus-order.txt` | [SPEC-2](6-surface.md#spec-2), [SPEC-3](6-surface.md#spec-3) |
| <a id="check-10"></a>CHECK-10 | After giving back, the undo line shows and restores the claim. | pass | `shots/sheet-give-back-1280.txt` | [SPEC-6](6-surface.md#spec-6), [SPEC-8](6-surface.md#spec-8) |

## Critique of the built screens

| id | Issue | Severity | Status | Cites |
|---|---|---|---|---|
| <a id="issue-7"></a>ISSUE-7 | `board-default-375.txt`, the stack: the halves are 58 px high, under `size.half`. Fixed in the build: the stack takes the full width. New screenshot `board-default-375-r1.txt`. | 3 | fixed | [CHECK-2](#check-2), [SPEC-1](6-surface.md#spec-1) |
| <a id="issue-8"></a>ISSUE-8 | `board-default-1280.txt`, the counts: the digits change width from "5" to "11", so the headings shift. Fixed: tabular numbers. New screenshot `board-default-1280-r1.txt`. | 1 | fixed | [CHECK-5](#check-5), [SPEC-3](6-surface.md#spec-3) |
