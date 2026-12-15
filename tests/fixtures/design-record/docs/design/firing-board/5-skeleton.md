---
inspected: 2026-12-03
---

# Skeleton: room in the next firing

## Prioritisation

Rests on: REQ-1, REQ-2, REQ-4, REQ-6

| Block | Impact | Effort | Release | Why |
|---|---|---|---|---|
| The free count and the shelves | high | medium | 1 | They answer the question (REQ-1) |
| Claiming and giving back | high | medium | 1 | Without them the count is wrong by loading day (REQ-2, REQ-4) |
| A message when a firing is unloaded | unknown | low | 2 | It rests on a guess (REQ-6) |

## Screens

| id | Screen | Kind | Shows | Cites |
|---|---|---|---|---|
| STATE-1 | Board | default | Three firings side by side, soonest on the left. Each: the count "5 halves free", "Glaze, cone 6", "Loads Thu 17 Dec", and its six shelves as two halves each. Free halves can be tapped. | STEP-1, STEP-2 |
| STATE-2 | Board | success | The member's halves read "Yours". The count has dropped by the number claimed. | STEP-4 |
| STATE-3 | Board | partial | A full firing reads "Full" where the count was, then "Next glaze: Tue 22 Dec". That firing is marked. | STEP-7 |
| STATE-4 | Board | loading | Three sets of empty shelves. No counts, no words. | STEP-1 |
| STATE-5 | Board | empty | "No firings are scheduled. The manager adds them: ask at the desk." | STEP-1 |
| STATE-6 | Board | error | "Can't reach the studio's server. Trying again every 30 seconds." Button: "Try now". | STEP-1 |
| STATE-7 | Board | offline | The last known board. "As of 14:05. Claiming is off until the tablet is back online." Free halves cannot be tapped. | STEP-8 |
| STATE-8 | Claim sheet | default | "Glaze, cone 6, loads Thu 17 Dec". "How many halves?" with a stepper from 1 to what is free. Buttons: "Claim 2 halves", "Cancel". | STEP-3 |
| STATE-9 | Claim sheet | error | "Only 1 half is left. Someone claimed while you were choosing." The stepper is back at 1. Buttons: "Claim 1 half", "Cancel". | STEP-5 |
| STATE-10 | Claim sheet | default | Opened on the member's own halves: "You have 2 halves in this firing." Buttons: "Give back 2 halves", "Keep". Afterwards the board shows "Given back. Undo" for 10 seconds. | STEP-6 |

## Not needed

| Screen | Not needed | Reason |
|---|---|---|
| Claim sheet | loading | It opens from numbers the board already holds. |
| Claim sheet | empty | It opens only on a firing with a free half or on the member's own claim. |

## System states

Rests on: STEP-1, STEP-8

| Situation | What every screen does | Matches |
|---|---|---|
| Slow | Shows the shelf lines with no counts | STATE-4 |
| Offline | Keeps the last known board with its age, and takes no claim | STATE-7 |
| The server cannot be reached | Says so and tries again by itself | STATE-6 |

## Decisions

| id | Decision | Type | By | Cites | Principle | Rejected | Test |
|---|---|---|---|---|---|---|---|
| DECISION-5 | Room is shown as a count of halves and as the shelves themselves. | evidence | agent | FACT-4, REQ-1 | Room looks like room | A percentage: a member brings pieces, and pieces go on shelves, not on "58% full". | In a five-second look at the board, 4 of 5 members say how many halves are free |
| DECISION-6 | Every target is at least 64 px each way. | assumption | agent | ASSUME-2, REQ-5 | One wet finger | The 24 px of FACT-6: it is a floor for a clean finger. | At most one missed tap in ten claims (ASSUME-2) |

## Inspection

| id | Issue | Severity | Status | Cites |
|---|---|---|---|---|
| ISSUE-1 | Giving back took effect at once with no way to reverse it. One slip of a wet hand frees room that another member can take. Added the undo line. | 3 | fixed | STATE-10 |
| ISSUE-2 | The empty board sends the member to the desk, which is the trip this work removes. Accepted: with no firing scheduled only the manager can act. | 1 | accepted | STATE-5 |
