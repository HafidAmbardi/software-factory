# Design record: firing-board

Written by the design check from the stage files. Do not edit it: run the check with `--index` again.

Checked up to stage 8, size medium: no problems.

| Stage | Page | Holds | Dated |
|---|---|---|---|
| 1 | [Frame](1-frame.md) | 6 BRIEF, 2 REF | confirmed 2026-11-30 |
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
| [REQ-1](3-define.md#req-1): A member can see how much room each coming firing has left, from two metres, without touching anything. | must | [BRIEF-1](1-frame.md#brief-1), [FACT-1](2-evidence.md#fact-1), [FACT-5](2-evidence.md#fact-5) | [STEP-1](4-structure.md#step-1), [STEP-8](4-structure.md#step-8) | [STATE-1](5-skeleton.md#state-1), [STATE-4](5-skeleton.md#state-4), [STATE-5](5-skeleton.md#state-5), [STATE-6](5-skeleton.md#state-6), [STATE-7](5-skeleton.md#state-7) | [SPEC-1](6-surface.md#spec-1), [SPEC-2](6-surface.md#spec-2), [SPEC-3](6-surface.md#spec-3), [SPEC-5](6-surface.md#spec-5) | [CHECK-1](8-qa.md#check-1), [CHECK-2](8-qa.md#check-2), [CHECK-3](8-qa.md#check-3), [CHECK-4](8-qa.md#check-4), [CHECK-5](8-qa.md#check-5), [CHECK-7](8-qa.md#check-7), [CHECK-11](8-qa.md#check-11), [CHECK-12](8-qa.md#check-12) |
| [REQ-2](3-define.md#req-2): A member can claim half shelves in a firing in at most three taps. | must | [BRIEF-1](1-frame.md#brief-1), [FACT-4](2-evidence.md#fact-4) | [STEP-2](4-structure.md#step-2), [STEP-3](4-structure.md#step-3) | [STATE-1](5-skeleton.md#state-1), [STATE-8](5-skeleton.md#state-8) | [SPEC-1](6-surface.md#spec-1), [SPEC-2](6-surface.md#spec-2), [SPEC-3](6-surface.md#spec-3), [SPEC-6](6-surface.md#spec-6) | [CHECK-1](8-qa.md#check-1), [CHECK-2](8-qa.md#check-2), [CHECK-3](8-qa.md#check-3), [CHECK-4](8-qa.md#check-4), [CHECK-5](8-qa.md#check-5), [CHECK-7](8-qa.md#check-7), [CHECK-8](8-qa.md#check-8), [CHECK-10](8-qa.md#check-10), [CHECK-11](8-qa.md#check-11), [CHECK-12](8-qa.md#check-12) |
| [REQ-3](3-define.md#req-3): A firing cannot be claimed beyond its room. A full firing says so and points to the next one of its kind. | must | [BRIEF-4](1-frame.md#brief-4), [FACT-2](2-evidence.md#fact-2) | [STEP-3](4-structure.md#step-3), [STEP-5](4-structure.md#step-5), [STEP-7](4-structure.md#step-7) | [STATE-3](5-skeleton.md#state-3), [STATE-8](5-skeleton.md#state-8), [STATE-9](5-skeleton.md#state-9) | [SPEC-4](6-surface.md#spec-4), [SPEC-6](6-surface.md#spec-6), [SPEC-7](6-surface.md#spec-7) | [CHECK-6](8-qa.md#check-6), [CHECK-8](8-qa.md#check-8), [CHECK-9](8-qa.md#check-9), [CHECK-10](8-qa.md#check-10), [CHECK-11](8-qa.md#check-11) |
| [REQ-4](3-define.md#req-4): A member can see their own claim and give it back until loading. | must | [FACT-3](2-evidence.md#fact-3) | [STEP-4](4-structure.md#step-4), [STEP-6](4-structure.md#step-6) | [STATE-2](5-skeleton.md#state-2), [STATE-10](5-skeleton.md#state-10) | [SPEC-2](6-surface.md#spec-2), [SPEC-6](6-surface.md#spec-6), [SPEC-8](6-surface.md#spec-8) | [CHECK-4](8-qa.md#check-4), [CHECK-7](8-qa.md#check-7), [CHECK-8](8-qa.md#check-8), [CHECK-10](8-qa.md#check-10), [CHECK-11](8-qa.md#check-11), [CHECK-12](8-qa.md#check-12) |
| [REQ-5](3-define.md#req-5): Everything a member taps at the tablet works with clay on the finger. | should | [BRIEF-3](1-frame.md#brief-3), [FACT-6](2-evidence.md#fact-6), [ASSUME-2](2-evidence.md#assume-2) | [STEP-2](4-structure.md#step-2) | [STATE-1](5-skeleton.md#state-1) | [SPEC-1](6-surface.md#spec-1), [SPEC-2](6-surface.md#spec-2), [SPEC-3](6-surface.md#spec-3) | [CHECK-1](8-qa.md#check-1), [CHECK-2](8-qa.md#check-2), [CHECK-3](8-qa.md#check-3), [CHECK-4](8-qa.md#check-4), [CHECK-5](8-qa.md#check-5), [CHECK-7](8-qa.md#check-7), [CHECK-11](8-qa.md#check-11), [CHECK-12](8-qa.md#check-12) |
| [REQ-6](3-define.md#req-6): A member is told when their firing is unloaded. | could | [FACT-7](2-evidence.md#fact-7), [ASSUME-3](2-evidence.md#assume-3) | none | none | none | none |
| [REQ-7](3-define.md#req-7): A calendar page for booking, as the request proposed. | out | [FACT-1](2-evidence.md#fact-1) | none | none | none | none |

## Still open

- Beliefs not yet tested: ASSUME-1, ASSUME-2, ASSUME-3
- Requirements that rest on beliefs only: none
- Issues open: none
- Issues accepted and not fixed: ISSUE-2 (severity 1), ISSUE-5 (severity 3), ISSUE-6 (severity 3)
- Sections taken from an earlier record or not needed: none
