---
size: medium
confirmed: 2026-11-30
---

# Frame: room in the next firing

## Problem statement

| id | Kind | Statement |
|---|---|---|
| <a id="brief-1"></a>BRIEF-1 | problem | Members cannot tell whether the next firing has room. They ask at the desk, or loading day shows the kiln overbooked or half empty. |
| <a id="brief-2"></a>BRIEF-2 | people | The owner reports about 40 members who throw one to three times a week, and one manager who loads the kiln. |
| <a id="brief-3"></a>BRIEF-3 | people | The owner reports that members look for room while standing at the kiln with clay on their hands, or from home on a phone. |
| <a id="brief-4"></a>BRIEF-4 | outcome | No firing is overbooked. Counted from the manager's loading log: pieces left out per firing, before and over the four firings after release. |
| <a id="brief-5"></a>BRIEF-5 | limit | One 10-inch wall tablet beside the kiln, landscape, 1280 px wide, and members' phones from 375 px. |
| <a id="brief-6"></a>BRIEF-6 | out-of-scope | Paying for firings, scheduling them, and how a member is recognised at the tablet. |

## Proposed in the request

- "A calendar page where members book a firing."

## Handed over

- Photos of the paper sign-up sheets of the last eight firings, and the manager's loading log for the same firings.

## Mind map

Rests on: [BRIEF-1](#brief-1), [BRIEF-2](#brief-2), [BRIEF-3](#brief-3), [BRIEF-4](#brief-4), [BRIEF-5](#brief-5)

```mermaid
mindmap
  root((Room in the next firing))
    Problem
      Members cannot tell whether there is room
      Loading day shows it overbooked or half empty
    People
      About 40 members
      One manager who loads the kiln
    Place
      At the kiln with clay on their hands
      At home on a phone
    Outcome
      No firing is overbooked
    Handed over
      Sign-up sheets of eight firings
      The loading log
```

## System context

Rests on: [BRIEF-2](#brief-2), [BRIEF-5](#brief-5), [BRIEF-6](#brief-6)

```mermaid
flowchart LR
  member([Member]) -- asks for room and claims it --> app[Studio app]
  app -- room left in each firing --> member
  manager([Manager]) -- loads the kiln from the claims --> app
  app --- tablet[[Wall tablet beside the kiln]]
  app --- phone[[A member's phone]]
  schedule[(Firing schedule, out of scope)] -- coming firings --> app
```

## Problem tree

Rests on: [BRIEF-1](#brief-1), [BRIEF-4](#brief-4)

```mermaid
flowchart BT
  c1[Room is written on a paper sheet that nobody adds up] --> p[Members cannot tell whether the next firing has room]
  c2[Nothing stops a line being written on a full sheet] --> p
  p --> e1[Members ask at the desk]
  p --> e2[Firings are overbooked and pieces are left out]
  p --> e3[Firings go in half empty]
```

| Cause | Known from | What the work must answer |
|---|---|---|
| Room is written on a paper sheet that nobody adds up | The owner, and the photos of the sheets | Can a member see the room without adding anything up? |
| Nothing stops a line being written on a full sheet | The photos of the sheets | Can a claim beyond the room be refused when it is made? |

## Stakeholder map

Rests on: [BRIEF-2](#brief-2)

The places are as the owner described them.

```mermaid
quadrantChart
  title Who gains or loses
  x-axis Low interest --> High interest
  y-axis Low influence --> High influence
  Manager: [0.9, 0.8]
  Studio owner: [0.6, 0.95]
  Members: [0.85, 0.35]
```

## Current and proposed routine

Rests on: [BRIEF-1](#brief-1), [BRIEF-3](#brief-3), [BRIEF-4](#brief-4)

```mermaid
flowchart LR
  subgraph Today
    a1[Finish a piece] --> a2[Walk to the desk and ask] --> a3[Write a line on the sheet] --> a4[Find out on loading day]
  end
  subgraph Proposed
    b1[Finish a piece] --> b2[See the room from where they stand] --> b3[Claim it there] --> b4[Know before loading day]
  end
```

## How might we

Rests on: [BRIEF-1](#brief-1), [BRIEF-3](#brief-3)

| Question | For which cause |
|---|---|
| How might we let a member see the room in a firing without adding anything up? | The paper sheet nobody adds up |
| How might we make a claim beyond the room impossible at the moment it is made? | Nothing stops a line on a full sheet |

## References

Rests on: [BRIEF-3](#brief-3), [BRIEF-5](#brief-5)

| id | Reference | Where | Element | Take or avoid | What exactly |
|---|---|---|---|---|---|
| <a id="ref-1"></a>REF-1 | The kiln's own controller | In the studio | type | take | "Two big numbers I can read from the wheel" |
| <a id="ref-2"></a>REF-2 | A class booking product the studio used before | https://example.com/class-booking | layout | avoid | "A calendar made me hunt for the free slot" |
