# Handoff: room in the next firing

## Existing and proposed

Rests on: FACT-1, FACT-2, FACT-8, DECISION-3

| Aspect | Today | Proposed |
|---|---|---|
| Where the room is | On a paper sheet, added up by the manager | On the wall tablet at rest, and on the phone |
| Steps to a claim | A trip to the desk and a line on the sheet | Three taps where the member stands |
| When overbooking shows | Loading day | The moment of the claim |

## Open design questions

Rests on: ASSUME-1, ASSUME-2, ASSUME-3, DECISION-7

| Question | Who answers | Blocks |
|---|---|---|
| Will members stop writing on the paper sheet? | The first two firings | nothing |
| Is 64 px enough for a finger covered in clay? | Five members at the tablet | nothing |
| Do members want a message when a firing is unloaded? | The members' meeting | UC-4 |
| When do the pages that exist take the new look? | The owner | nothing |

## Validation plan

Rests on: ASSUME-1, ASSUME-2, ASSUME-3, UC-1, UC-2, DECISION-3, DECISION-5

Not run. The owner runs it.

| Method | Who | Task | Pass mark | Checks |
|---|---|---|---|---|
| Watching at the wall tablet | Five members, straight from the wheel | Claim two halves in the next glaze firing, then give one back | At most one missed tap in ten claims, and three taps or fewer in 9 of 10 | ASSUME-2, DECISION-4, DECISION-6 |
| A five-second look from two metres | The same five | Say which firing has room and how many halves | 4 of 5 | DECISION-3, DECISION-5, DECISION-8 |
| The paper sheet left up for two firings | Every member | Claim room as they usually would | No more than a quarter of the pieces on paper only | ASSUME-1 |
| A show of hands | The members' meeting | Say whether they want the unloading message | A third or more | ASSUME-3 |

## Success metrics

Rests on: BRIEF-4

| Measure | Counted from | Target | Outcome |
|---|---|---|---|
| Pieces left out per firing | The manager's loading log, four firings before and after | None | BRIEF-4 |

## Gaps and conflicts

Rests on: BRIEF-6, FACT-8, REQ-4

| Kind | What | Where it shows | Proposed answer |
|---|---|---|---|
| Gap | Nothing says what happens to a claim when the manager moves a firing | The state machine has no such change | Ask the owner; until then the claim stays with the firing |
| Conflict | The frame calls recognising a member out of scope, and UC-2 needs it | BRIEF-6 against UC-2 | The member picker and the sign-in that exist are used as they are (FACT-8) |

## Brief for the build

Rests on: UC-1, UC-2, UC-3, SPEC-1, DECISION-8

Build release 1: UC-1, UC-2 and UC-3. The tests come from the `Done when` column of `3-define.md`, the behaviour and the data from `4-structure.md`, the words from `5-skeleton.md`, and the look from `6-surface.md`, `docs/design/DESIGN.md` and `docs/design/design.tokens.json`. Do not decide again: the board as its own screen (DECISION-3), the sheet over the board (DECISION-4) and direction A (DECISION-8). Nothing blocks release 1. UC-4 waits for the members' meeting.
