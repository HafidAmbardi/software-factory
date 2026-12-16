---
inspected: 2026-12-03
---

# Skeleton: room in the next firing

## Prioritisation

Rests on: [REQ-1](3-define.md#req-1), [REQ-2](3-define.md#req-2), [REQ-4](3-define.md#req-4), [REQ-6](3-define.md#req-6)

| Block | Impact | Effort | Release | Why |
|---|---|---|---|---|
| The free count and the shelves | high | medium | 1 | They answer the question ([REQ-1](3-define.md#req-1)) |
| Claiming and giving back | high | medium | 1 | Without them the count is wrong by loading day ([REQ-2](3-define.md#req-2), [REQ-4](3-define.md#req-4)) |
| A message when a firing is unloaded | unknown | low | 2 | It rests on a guess ([REQ-6](3-define.md#req-6)) |

## Screens

| id | Screen | Kind | Shows | Cites | Mockup |
|---|---|---|---|---|---|
| <a id="state-1"></a>STATE-1 | Board | default | Three firings side by side, soonest on the left. Each: the count "5 halves free", "Glaze, cone 6", "Loads Thu 17 Dec", and its six shelves as two halves each. Free halves can be tapped. | [STEP-1](4-structure.md#step-1), [STEP-2](4-structure.md#step-2) | mockups/board.html#state-1 |
| <a id="state-2"></a>STATE-2 | Board | success | The member's halves read "Yours". The count has dropped by the number claimed. | [STEP-4](4-structure.md#step-4) | mockups/board.html#state-2 |
| <a id="state-3"></a>STATE-3 | Board | partial | A full firing reads "Full" where the count was, then "Next glaze: Tue 22 Dec". That firing is marked. | [STEP-7](4-structure.md#step-7) | mockups/board.html#state-3 |
| <a id="state-4"></a>STATE-4 | Board | loading | Three sets of empty shelves. No counts, no words. | [STEP-1](4-structure.md#step-1) | mockups/board.html#state-4 |
| <a id="state-5"></a>STATE-5 | Board | empty | "No firings are scheduled. The manager adds them: ask at the desk." | [STEP-1](4-structure.md#step-1) | mockups/board.html#state-5 |
| <a id="state-6"></a>STATE-6 | Board | error | "Can't reach the studio's server. Trying again every 30 seconds." Button: "Try now". | [STEP-1](4-structure.md#step-1) | mockups/board.html#state-6 |
| <a id="state-7"></a>STATE-7 | Board | offline | The last known board. "As of 14:05. Claiming is off until the tablet is back online." Free halves cannot be tapped. | [STEP-8](4-structure.md#step-8) | mockups/board.html#state-7 |
| <a id="state-8"></a>STATE-8 | Claim sheet | default | "Glaze, cone 6, loads Thu 17 Dec". "How many halves?" with a stepper from 1 to what is free. Buttons: "Claim 2 halves", "Cancel". | [STEP-3](4-structure.md#step-3) | mockups/claim-sheet.html#state-8 |
| <a id="state-9"></a>STATE-9 | Claim sheet | error | "Only 1 half is left. Someone claimed while you were choosing." The stepper is back at 1. Buttons: "Claim 1 half", "Cancel". | [STEP-5](4-structure.md#step-5) | mockups/claim-sheet.html#state-9 |
| <a id="state-10"></a>STATE-10 | Claim sheet | default | Opened on the member's own halves: "You have 2 halves in this firing." Buttons: "Give back 2 halves", "Keep". Afterwards the board shows "Given back. Undo" for 10 seconds. | [STEP-6](4-structure.md#step-6) | mockups/claim-sheet.html#state-10 |

## Not needed

| Screen | Not needed | Reason |
|---|---|---|
| Claim sheet | loading | It opens from numbers the board already holds. |
| Claim sheet | empty | It opens only on a firing with a free half or on the member's own claim. |

## System states

Rests on: [STEP-1](4-structure.md#step-1), [STEP-8](4-structure.md#step-8)

| Situation | What every screen does | Matches |
|---|---|---|
| Slow | Shows the shelf lines with no counts | [STATE-4](#state-4) |
| Offline | Keeps the last known board with its age, and takes no claim | [STATE-7](#state-7) |
| The server cannot be reached | Says so and tries again by itself | [STATE-6](#state-6) |

## Decisions

| id | Decision | Type | By | Cites | Principle | Rejected | Test |
|---|---|---|---|---|---|---|---|
| <a id="decision-5"></a>DECISION-5 | Room is shown as a count of halves and as the shelves themselves. | evidence | agent | [FACT-4](2-evidence.md#fact-4), [REQ-1](3-define.md#req-1) | Room looks like room | A percentage: a member brings pieces, and pieces go on shelves, not on "58% full". | In a five-second look at the board, 4 of 5 members say how many halves are free |
| <a id="decision-6"></a>DECISION-6 | Every target is at least 64 px each way. | assumption | agent | [ASSUME-2](2-evidence.md#assume-2), [REQ-5](3-define.md#req-5) | One wet finger | The 24 px of [FACT-6](2-evidence.md#fact-6): it is a floor for a clean finger. | At most one missed tap in ten claims ([ASSUME-2](2-evidence.md#assume-2)) |

## Inspection

| id | Issue | Severity | Status | Cites |
|---|---|---|---|---|
| <a id="issue-1"></a>ISSUE-1 | Giving back took effect at once with no way to reverse it. One slip of a wet hand frees room that another member can take. Added the undo line. | 3 | fixed | [STATE-10](#state-10) |
| <a id="issue-2"></a>ISSUE-2 | The empty board sends the member to the desk, which is the trip this work removes. Accepted: with no firing scheduled only the manager can act. | 1 | accepted | [STATE-5](#state-5) |
