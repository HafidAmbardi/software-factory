# Structure: room in the next firing

## Activity diagrams

Rests on: [UC-1](3-define.md#uc-1), [UC-2](3-define.md#uc-2), [UC-3](3-define.md#uc-3)

[UC-1](3-define.md#uc-1) and [UC-2](3-define.md#uc-2):

```mermaid
flowchart TD
  start((Start)) --> look[Member looks at the board]
  look --> any{Any firing scheduled?}
  any -- no --> none[Say that none is scheduled] --> stop((End))
  any -- yes --> show[Show each firing with its free halves]
  show --> full{Room in the firing they need?}
  full -- no --> next[Say it is full and name the next of its kind] --> stop
  full -- yes --> tap[Member taps a free half]
  tap --> ask[Ask how many halves, up to what is free]
  ask --> confirm[Member confirms]
  confirm --> still{Still free?}
  still -- no --> left[Say what is left] --> ask
  still -- yes --> store[Store the claim and mark the halves as theirs] --> stop
```

[UC-3](3-define.md#uc-3):

```mermaid
flowchart TD
  start((Start)) --> own[Member taps their own halves]
  own --> claim[Show the claim]
  claim --> choice{Give back?}
  choice -- keep --> stop((End))
  choice -- give back --> free[Free the halves at once and offer to undo]
  free --> undo{Undo within 10 seconds?}
  undo -- yes --> restore[Restore the claim] --> stop
  undo -- no --> stop
```

## Process as-is and to-be

Rests on: [FACT-1](2-evidence.md#fact-1), [FACT-2](2-evidence.md#fact-2), [FACT-3](2-evidence.md#fact-3), [UC-1](3-define.md#uc-1), [UC-2](3-define.md#uc-2)

```mermaid
flowchart LR
  subgraph asis[As-is]
    subgraph m1lane[Member]
      m1[Asks at the desk] --> m2[Writes a line on the sheet]
    end
    subgraph g1lane[Manager]
      g1[Answers from memory] --> g2[Adds up the sheet on loading day] --> g3[Leaves pieces out or loads empty shelves]
    end
    m1 -.-> g1
    m2 -.-> g2
  end
  subgraph tobe[To-be]
    subgraph n1lane[Member]
      n1[Reads the room on the board] --> n2[Claims half shelves]
    end
    subgraph h1lane[Manager]
      h1[Loads from the claims]
    end
    n2 -.-> h1
  end
```

| Aspect | As-is | To-be | Why it matters |
|---|---|---|---|
| Who knows the room | The manager, after adding up | Anyone who looks at the board | The question at the desk goes away ([FACT-1](2-evidence.md#fact-1)) |
| When overbooking shows | On loading day | When the claim is made | No piece is left out ([FACT-2](2-evidence.md#fact-2)) |

## Domain and data model

Rests on: [FACT-4](2-evidence.md#fact-4), [REQ-2](3-define.md#req-2), [REQ-4](3-define.md#req-4)

```mermaid
classDiagram
  class Firing {
    kind: bisque or glaze
    cone
    loadsAt
    shelves = 6
    freeHalves()
  }
  class Claim {
    halves
    givenBackAt
  }
  class Member
  Firing "1" --> "0..12" Claim : holds
  Member "1" --> "0..*" Claim : makes
```

## State machines

Rests on: [REQ-3](3-define.md#req-3), [REQ-4](3-define.md#req-4), [FACT-4](2-evidence.md#fact-4)

A firing, as a member sees it:

```mermaid
stateDiagram-v2
  [*] --> HasRoom
  HasRoom --> Full: last half claimed
  Full --> HasRoom: a claim given back
  HasRoom --> Loaded: loading time
  Full --> Loaded: loading time
  Loaded --> [*]
```

## Sequence diagrams

Rests on: [UC-2](3-define.md#uc-2), [REQ-3](3-define.md#req-3)

```mermaid
sequenceDiagram
  actor Member
  participant Board
  participant Server
  Member->>Board: tap a free half, set 2, confirm
  Board->>Server: claim 2 halves in this firing
  alt still free
    Server-->>Board: stored, 3 halves free
    Board-->>Member: the halves read "Yours"
  else taken meanwhile
    Server-->>Board: refused, 1 half free
    Board-->>Member: "Only 1 half is left"
  end
```

## Design principles

Rests on: [FACT-1](2-evidence.md#fact-1), [FACT-4](2-evidence.md#fact-4), [FACT-5](2-evidence.md#fact-5), [BRIEF-3](1-frame.md#brief-3)

| Principle | What it means here | Known from |
|---|---|---|
| Readable before touched | The answer to "is there room?" is on the board at rest, from two metres | [FACT-1](2-evidence.md#fact-1), [FACT-5](2-evidence.md#fact-5) |
| Room looks like room | Free space is drawn as the shelves a member will fill, not as a figure to work out | [FACT-4](2-evidence.md#fact-4) |
| One wet finger | Nothing needs a precise tap, a second hand or typing | [BRIEF-3](1-frame.md#brief-3) |

## Sitemap

Rests on: [FACT-8](2-evidence.md#fact-8), [UC-1](3-define.md#uc-1), [UC-2](3-define.md#uc-2), [UC-3](3-define.md#uc-3)

```mermaid
flowchart TD
  picker[Member picker, exists] --> board[Board, new]
  signin[Sign-in, exists] --> board
  board --> sheet[Claim sheet, new, over the board]
  board --> home[Home: one member's pieces, exists]
```

## Flows

| id | Flow | Screen | Step | Cites |
|---|---|---|---|---|
| <a id="step-1"></a>STEP-1 | Claim | Board | Reads the board and finds the next firing of the kind they need. | [REQ-1](3-define.md#req-1) |
| <a id="step-2"></a>STEP-2 | Claim | Board | Taps a free half shelf in that firing. | [REQ-2](3-define.md#req-2), [REQ-5](3-define.md#req-5) |
| <a id="step-3"></a>STEP-3 | Claim | Claim sheet | Sets how many halves, up to what is free, and confirms. | [REQ-2](3-define.md#req-2), [REQ-3](3-define.md#req-3) |
| <a id="step-4"></a>STEP-4 | Claim | Board | Sees their halves marked as theirs in that firing. | [REQ-4](3-define.md#req-4) |
| <a id="step-5"></a>STEP-5 | Claim | Claim sheet | Someone took the room meanwhile: is told what is left and sets the number again. | [REQ-3](3-define.md#req-3) |
| <a id="step-6"></a>STEP-6 | Give back | Claim sheet | Taps their own halves, gives them back, and can undo. | [REQ-4](3-define.md#req-4) |
| <a id="step-7"></a>STEP-7 | Full | Board | Sees that the firing is full and which firing of that kind comes next. | [REQ-3](3-define.md#req-3) |
| <a id="step-8"></a>STEP-8 | Claim | Board | The tablet is offline: sees the last known board and its age, and cannot claim. | [REQ-1](3-define.md#req-1) |

## Screen flow

Rests on: [UC-1](3-define.md#uc-1), [UC-2](3-define.md#uc-2), [UC-3](3-define.md#uc-3)

```mermaid
flowchart LR
  board[Board] -- STEP-2 taps a free half --> sheet[Claim sheet]
  sheet -- STEP-3 confirms --> board
  sheet -- STEP-5 room taken, sets the number again --> sheet
  board -- STEP-6 taps own halves --> sheet
  board -- STEP-8 offline: last known board, no claim --> board
```

## Walkthrough

- [STEP-4](#step-4), did it work: first no. The count dropped, and nothing said whose halves they were. The step now marks them as theirs.
- [STEP-7](#step-7), what next: first no. A full firing left the member with nothing to do. The step now names the next firing of that kind.

## Navigation rules

Rests on: [FACT-5](2-evidence.md#fact-5), [REQ-2](3-define.md#req-2)

| Rule | Why | Principle |
|---|---|---|
| The board is where the tablet rests and where every flow ends | The kiosk has no browser buttons ([FACT-5](2-evidence.md#fact-5)) | Readable before touched |
| Nothing opens as a page from the board | A page needs a way back and a fourth tap ([REQ-2](3-define.md#req-2)) | One wet finger |

## Layout proposals

Rests on: [REQ-1](3-define.md#req-1), [REQ-2](3-define.md#req-2), [FACT-5](2-evidence.md#fact-5), [FACT-8](2-evidence.md#fact-8)

Two layouts of the board, over the sitemap, flows and navigation above. A medium record weighs two: the request's calendar was set aside in stage 3 ([REQ-7](3-define.md#req-7)).

A, Shelves side by side: every coming firing as a column of half shelves, its free count on top, claimed in a sheet over the board.

[Wireframe A](mockups/proposal-a.html): three firings as columns of shelves, each with its free count on top.

B, A list of firings: one row per firing with its free count; a row opens its shelves when tapped.

[Wireframe B](mockups/proposal-b.html): a list of the next firings, one opened to its shelves.

## Decision matrix

Rests on: [REQ-1](3-define.md#req-1), [REQ-2](3-define.md#req-2), [FACT-5](2-evidence.md#fact-5), [FACT-8](2-evidence.md#fact-8)

The heaviest weight goes to reading from two metres, because that is where the question is asked ([FACT-5](2-evidence.md#fact-5)).

| Criterion | Weight | A | B | C |
|---|---|---|---|---|
| Readable before touched | 50 | 5: the shelves are what the tablet shows at rest | 3: the counts read from afar, the shelves are a tap away | none |
| Three taps to a claim ([REQ-2](3-define.md#req-2)) | 30 | 5: half, number, confirm | 3: opening a row adds a tap | none |
| Uses what exists ([FACT-8](2-evidence.md#fact-8)) | 20 | 3: shelves drawn anew | 4: rows like the existing pages | none |
| Weighted total | 100 | 4.6 | 3.2 | none |

## Order of content

Rests on: [REQ-1](3-define.md#req-1), [REQ-2](3-define.md#req-2), [REQ-3](3-define.md#req-3)

| Screen | Order | Block | Why there |
|---|---|---|---|
| Board | 1 | The free count of each firing | It is the answer ([REQ-1](3-define.md#req-1)) |
| Board | 2 | Kind, cone and loading day | They say which firing the count belongs to |
| Board | 3 | The shelves | They are the control ([REQ-2](3-define.md#req-2)) |
| Claim sheet | 1 | Which firing | So a slip is seen before it is confirmed |
| Claim sheet | 2 | How many halves | The one thing to set ([REQ-3](3-define.md#req-3)) |
| Claim sheet | 3 | Claim and cancel | Last, under the thumb |

## Decisions

| id | Decision | Type | By | Cites | Principle | Rejected | Test |
|---|---|---|---|---|---|---|---|
| <a id="decision-3"></a>DECISION-3 | The board is a new screen, what the wall tablet shows at rest, and it draws every coming firing as shelves side by side (proposal A). | evidence | agent | [FACT-1](2-evidence.md#fact-1), [FACT-8](2-evidence.md#fact-8) | Readable before touched | Adding firings to the home page: it lists one member's pieces, and the question at the kiln is about everyone's room. B, a list of firings: the shelves are a tap away, so the board does not answer at rest. | Five members say from two metres which firing has room: 5 of 5 |
| <a id="decision-4"></a>DECISION-4 | Claiming opens as a sheet over the board, not as a page. | constraint | agent | [FACT-5](2-evidence.md#fact-5), [REQ-2](3-define.md#req-2) | One wet finger | A page: the kiosk has no back button, so a page would need its own way back and a fourth tap. | A claim takes three taps or fewer in 9 of 10 tries |
