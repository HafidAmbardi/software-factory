---
confirmed: 2026-12-01
---

# Define: room in the next firing

## Requirements

| id | Requirement | Priority | Done when | Cites |
|---|---|---|---|---|
| REQ-1 | A member can see how much room each coming firing has left, from two metres, without touching anything. | must | In a photo of the tablet taken from two metres, the free halves of each firing can be counted. | BRIEF-1, FACT-1, FACT-5 |
| REQ-2 | A member can claim half shelves in a firing in at most three taps. | must | Three taps from the board store a claim for the recognised member. | BRIEF-1, FACT-4 |
| REQ-3 | A firing cannot be claimed beyond its room. A full firing says so and points to the next one of its kind. | must | A claim for more than is left is refused and says what is left. A full firing names the next one. | BRIEF-4, FACT-2 |
| REQ-4 | A member can see their own claim and give it back until loading. | must | Giving back two halves raises the firing's free count by two at once. | FACT-3 |
| REQ-5 | Everything a member taps at the tablet works with clay on the finger. | should | Every target on the board and the sheet measures at least 64 px each way. | BRIEF-3, FACT-6, ASSUME-2 |
| REQ-6 | A member is told when their firing is unloaded. | could | Not built in this work. | FACT-7, ASSUME-3 |
| REQ-7 | A calendar page for booking, as the request proposed. | out | Not built: the question members ask is about room in the next firing, not about a date. | FACT-1 |

## Decisions

| id | Decision | Type | By | Cites | Rejected |
|---|---|---|---|---|---|
| DECISION-1 | A full firing points to the next one of its kind. There is no waiting list. | evidence | owner | FACT-2, REQ-3 | A waiting list: the manager would work through it on loading day, which is when the overbooking happens now. |
| DECISION-2 | The unloading message waits until ASSUME-3 has been tested. | assumption | owner | ASSUME-3, REQ-6 | Building it now: its only support is a model's guess, FACT-7. |
