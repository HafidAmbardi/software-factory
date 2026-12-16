---
confirmed: 2026-12-01
---

# Define: room in the next firing

## Roles and scope

Rests on: [BRIEF-2](1-frame.md#brief-2), [BRIEF-6](1-frame.md#brief-6), [FACT-8](2-evidence.md#fact-8)

| Role | Sees | Does | Left out |
|---|---|---|---|
| Member | The room in every coming firing, and their own claims | Claims half shelves and gives them back | Other members' names |
| Manager | The same board | Loads from the claims | Scheduling firings stays on the page that exists ([BRIEF-6](1-frame.md#brief-6)) |

## Requirements: from evidence to feature

| id | Requirement | Priority | Done when | Cites |
|---|---|---|---|---|
| <a id="req-1"></a>REQ-1 | A member can see how much room each coming firing has left, from two metres, without touching anything. | must | In a photo of the tablet taken from two metres, the free halves of each firing can be counted. | [BRIEF-1](1-frame.md#brief-1), [FACT-1](2-evidence.md#fact-1), [FACT-5](2-evidence.md#fact-5) |
| <a id="req-2"></a>REQ-2 | A member can claim half shelves in a firing in at most three taps. | must | Three taps from the board store a claim for the recognised member. | [BRIEF-1](1-frame.md#brief-1), [FACT-4](2-evidence.md#fact-4) |
| <a id="req-3"></a>REQ-3 | A firing cannot be claimed beyond its room. A full firing says so and points to the next one of its kind. | must | A claim for more than is left is refused and says what is left. A full firing names the next one. | [BRIEF-4](1-frame.md#brief-4), [FACT-2](2-evidence.md#fact-2) |
| <a id="req-4"></a>REQ-4 | A member can see their own claim and give it back until loading. | must | Giving back two halves raises the firing's free count by two at once. | [FACT-3](2-evidence.md#fact-3) |
| <a id="req-5"></a>REQ-5 | Everything a member taps at the tablet works with clay on the finger. | should | Every target on the board and the sheet measures at least 64 px each way. | [BRIEF-3](1-frame.md#brief-3), [FACT-6](2-evidence.md#fact-6), [ASSUME-2](2-evidence.md#assume-2) |
| <a id="req-6"></a>REQ-6 | A member is told when their firing is unloaded. | could | Not built in this work. | [FACT-7](2-evidence.md#fact-7), [ASSUME-3](2-evidence.md#assume-3) |
| <a id="req-7"></a>REQ-7 | A calendar page for booking, as the request proposed. | out | Not built: the question members ask is about room in the next firing, not about a date. | [FACT-1](2-evidence.md#fact-1) |

## Actors

Rests on: [BRIEF-2](1-frame.md#brief-2), [FACT-8](2-evidence.md#fact-8)

| Actor | Type | Goal |
|---|---|---|
| Member | primary | Get pieces into a firing |
| Manager | secondary | Load a full kiln |
| Firing schedule | system | Supplies the coming firings and their shelves |

## Use case diagram

Rests on: [REQ-1](#req-1), [REQ-2](#req-2), [REQ-3](#req-3), [REQ-4](#req-4), [REQ-6](#req-6)

```mermaid
flowchart LR
  member([Member])
  manager([Manager])
  schedule[(Firing schedule)]
  subgraph app[Studio app]
    uc1([UC-1 See the room in coming firings])
    uc2([UC-2 Claim half shelves])
    uc3([UC-3 Give a claim back])
    uc4([UC-4 Hear that a firing is unloaded])
  end
  member --- uc1
  member --- uc2
  member --- uc3
  member --- uc4
  manager --- uc1
  uc2 -. include .-> uc1
  schedule --- uc1
```

## Use case inventory

| id | Use case | Primary actor | Release | Cites |
|---|---|---|---|---|
| <a id="uc-1"></a>UC-1 | See the room in coming firings | Member | 1 | [REQ-1](#req-1), [REQ-3](#req-3) |
| <a id="uc-2"></a>UC-2 | Claim half shelves | Member | 1 | [REQ-2](#req-2), [REQ-3](#req-3), [REQ-5](#req-5) |
| <a id="uc-3"></a>UC-3 | Give a claim back | Member | 1 | [REQ-4](#req-4) |
| <a id="uc-4"></a>UC-4 | Hear that a firing is unloaded | Member | 2 | [REQ-6](#req-6) |

## Release timeline

Rests on: [UC-1](#uc-1), [UC-2](#uc-2), [UC-3](#uc-3), [UC-4](#uc-4)

```mermaid
timeline
  title Use cases by release
  Release 1 : UC-1 See the room : UC-2 Claim half shelves : UC-3 Give a claim back
  Release 2 : UC-4 Hear that a firing is unloaded, once ASSUME-3 is tested
```

## Use case specifications

Rests on: [UC-1](#uc-1), [UC-2](#uc-2), [UC-3](#uc-3), [REQ-1](#req-1), [REQ-2](#req-2), [REQ-3](#req-3), [REQ-4](#req-4), [REQ-5](#req-5)

**[UC-1](#uc-1) See the room in coming firings**

- Trigger: a member wants to know whether pieces fit in a firing.
- Preconditions: none. The wall tablet shows the board at rest.
- Main flow: 1. The member looks at the board. 2. The product shows each coming firing with its kind, its loading day and its free halves.
- Alternate flows: 2a. A firing is full: the product says so and names the next firing of that kind. 2b. No firing is scheduled: the product says so. 2c. The tablet is offline: the product shows the last known board and its age.
- Rules: room is counted in half shelves ([FACT-4](2-evidence.md#fact-4)).
- Quality targets: readable from two metres ([REQ-1](#req-1)).
- Open: none.

**[UC-2](#uc-2) Claim half shelves**

- Trigger: the member has found a firing with room.
- Preconditions: the member is recognised at the tablet or signed in on the phone ([FACT-8](2-evidence.md#fact-8)).
- Main flow: 1. The member taps a free half. 2. The product asks how many halves, up to what is free. 3. The member sets the number and confirms. 4. The product stores the claim and marks the halves as theirs.
- Alternate flows: 3a. The room was taken meanwhile: the product says what is left and asks again. 1a. The tablet is offline: nothing can be claimed.
- Rules: a firing is never claimed beyond its room ([REQ-3](#req-3)). Three taps at most ([REQ-2](#req-2)).
- Quality targets: every target at least 64 px each way ([REQ-5](#req-5), proposed until [ASSUME-2](2-evidence.md#assume-2) is tested).
- Open: [ASSUME-2](2-evidence.md#assume-2).

**[UC-3](#uc-3) Give a claim back**

- Trigger: the member needs less room than they claimed.
- Preconditions: the member has a claim in a firing that is not yet loaded.
- Main flow: 1. The member taps their own halves. 2. The product shows the claim. 3. The member gives halves back. 4. The product frees them at once and offers to undo.
- Alternate flows: 3a. The member keeps the claim: nothing changes.
- Rules: a claim can be given back until loading ([REQ-4](#req-4)).
- Quality targets: none.
- Open: none.

## Decisions

| id | Decision | Type | By | Cites | Rejected |
|---|---|---|---|---|---|
| <a id="decision-1"></a>DECISION-1 | A full firing points to the next one of its kind. There is no waiting list. | evidence | owner | [FACT-2](2-evidence.md#fact-2), [REQ-3](#req-3) | A waiting list: the manager would work through it on loading day, which is when the overbooking happens now. |
| <a id="decision-2"></a>DECISION-2 | The unloading message waits until [ASSUME-3](2-evidence.md#assume-3) has been tested. | assumption | owner | [ASSUME-3](2-evidence.md#assume-3), [REQ-6](#req-6) | Building it now: its only support is a model's guess, [FACT-7](2-evidence.md#fact-7). |
