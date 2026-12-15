# Design record: firing-board

Written by the design check from the stage files. Do not edit it: run the check with `--index` again.

Checked up to stage 8, size medium: no problems.

| Stage | Page | Holds | Dated |
|---|---|---|---|
| 1 | [Frame](1-frame.md) | 6 BRIEF | confirmed 2026-11-30 |
| 2 | [Evidence](2-evidence.md) | 10 FACT, 3 ASSUME | |
| 3 | [Define](3-define.md) | 7 REQ, 4 UC, 2 DECISION | confirmed 2026-12-01 |
| 4 | [Structure](4-structure.md) | 8 STEP, 2 DECISION | |
| 5 | [Skeleton](5-skeleton.md) | 10 STATE, 2 DECISION, 2 ISSUE | inspected 2026-12-03 |
| 6 | [Surface](6-surface.md) | 8 SPEC, 2 DECISION, 4 ISSUE | critiqued 2026-12-05 |
| 7 | [Handoff](7-handoff.md) | its sections | |
| 8 | [QA](8-qa.md) | 12 CHECK, 2 ISSUE | critiqued 2026-12-09 |

## From each requirement to what was built

| Requirement | Priority | Rests on | Steps | States | Specification | Checks |
|---|---|---|---|---|---|---|
| REQ-1: A member can see how much room each coming firing has left, from two metres, without touching anything. | must | BRIEF-1, FACT-1, FACT-5 | STEP-1, STEP-8 | STATE-1, STATE-4, STATE-5, STATE-6, STATE-7 | SPEC-1, SPEC-2, SPEC-3, SPEC-5 | CHECK-1, CHECK-2, CHECK-3, CHECK-4, CHECK-5, CHECK-7, CHECK-11, CHECK-12 |
| REQ-2: A member can claim half shelves in a firing in at most three taps. | must | BRIEF-1, FACT-4 | STEP-2, STEP-3 | STATE-1, STATE-8 | SPEC-1, SPEC-2, SPEC-3, SPEC-6 | CHECK-1, CHECK-2, CHECK-3, CHECK-4, CHECK-5, CHECK-7, CHECK-8, CHECK-10, CHECK-11, CHECK-12 |
| REQ-3: A firing cannot be claimed beyond its room. A full firing says so and points to the next one of its kind. | must | BRIEF-4, FACT-2 | STEP-3, STEP-5, STEP-7 | STATE-3, STATE-8, STATE-9 | SPEC-4, SPEC-6, SPEC-7 | CHECK-6, CHECK-8, CHECK-9, CHECK-10, CHECK-11 |
| REQ-4: A member can see their own claim and give it back until loading. | must | FACT-3 | STEP-4, STEP-6 | STATE-2, STATE-10 | SPEC-2, SPEC-6, SPEC-8 | CHECK-4, CHECK-7, CHECK-8, CHECK-10, CHECK-11, CHECK-12 |
| REQ-5: Everything a member taps at the tablet works with clay on the finger. | should | BRIEF-3, FACT-6, ASSUME-2 | STEP-2 | STATE-1 | SPEC-1, SPEC-2, SPEC-3 | CHECK-1, CHECK-2, CHECK-3, CHECK-4, CHECK-5, CHECK-7, CHECK-11, CHECK-12 |
| REQ-6: A member is told when their firing is unloaded. | could | FACT-7, ASSUME-3 | none | none | none | none |
| REQ-7: A calendar page for booking, as the request proposed. | out | FACT-1 | none | none | none | none |

## Still open

- Beliefs not yet tested: ASSUME-1, ASSUME-2, ASSUME-3
- Requirements that rest on beliefs only: none
- Issues open: none
- Issues accepted and not fixed: ISSUE-2 (severity 1), ISSUE-5 (severity 3), ISSUE-6 (severity 3)
- Sections taken from an earlier record or not needed: none
