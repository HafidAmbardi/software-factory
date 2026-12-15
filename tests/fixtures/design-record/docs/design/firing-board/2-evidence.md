# Evidence: room in the next firing

## Facts

| id | Fact | Class | Source |
|---|---|---|---|
| FACT-1 | The owner reports that members ask "is there room in the next glaze firing?" at the desk several times a day. | owner | Frame interview, 30 November 2026 |
| FACT-2 | 3 of the last 8 firings were overbooked and pieces were left out. | data | Sign-up sheets against the loading log, counted from the owner's photos |
| FACT-3 | In 5 of the last 8 firings at least one shelf went in empty. | data | The same sheets and log |
| FACT-4 | A firing has a kind (bisque or glaze), a cone, a loading time and 6 shelves. A claim is a number of half shelves. | repo | `src/schema.sql:1` |
| FACT-5 | The owner reports that the tablet runs as a kiosk with no browser buttons, and that members read it from about two metres before they walk up. | owner | Frame interview, 30 November 2026 |
| FACT-6 | WCAG 2.2 sets 24 by 24 CSS px as the smallest target and says larger targets help people who cannot point precisely. | desk | https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html |
| FACT-7 | A member would probably want a message when their firing is unloaded. | synthetic | model |
| FACT-8 | The tablet has a member picker and the phone has sign-in. No page shows firings; the home page lists one member's pieces. | repo | `src/routes.txt:2` |
| FACT-9 | The component library's command line lists five components: `Alert`, `Button`, `Heading`, `Sheet`, `Toast`. | repo | `src/components.txt:1` |
| FACT-10 | The pages that exist use the system typeface in black on white with one blue for links, set in one stylesheet. | repo | `src/app.css:1` |

## Assumptions

| id | Belief | Test | Status |
|---|---|---|---|
| ASSUME-1 | Members will trust a claim on the board enough to stop writing on the paper sheet. | Leave the sheet up for two firings. Refuted if more than a quarter of the pieces are on the sheet only. | open |
| ASSUME-2 | A 64 px target is large enough for a finger covered in clay. | Watch five members claim at the tablet. Refuted by more than one missed tap in ten claims. | open |
| ASSUME-3 | Members want to be told when their firing is unloaded. | Ask at the next members' meeting. Refuted if fewer than a third say yes. | open |

## Personas

Rests on: BRIEF-2, BRIEF-3, FACT-1, FACT-5

| Persona | Attribute | What it is | Known from |
|---|---|---|---|
| The member at the kiln | Goal | Get this week's pieces into the next firing of the right kind | FACT-1 |
| The member at the kiln | Where and on what | Standing two metres from the wall tablet, hands covered in clay | BRIEF-3, FACT-5 |
| The member at the kiln | Frustration | Finds out on loading day that pieces were left out | FACT-2 |
| The member at the kiln | Trust in a screen over the sheet | Not known | ASSUME-1 |
| The manager | Goal | Load a full kiln and leave nobody's pieces out | BRIEF-2, FACT-3 |

## Empathy map

Rests on: FACT-1, FACT-2, FACT-5, ASSUME-1

| Says | Thinks | Does | Feels | Pains | Gains |
|---|---|---|---|---|---|
| "Is there room in the next glaze firing?" (FACT-1) | Not known | Asks at the desk several times a day (FACT-1) | Not known | Pieces left out of an overbooked firing (FACT-2) | Knowing before loading day (ASSUME-1) |

## A day in the calendar

Rests on: BRIEF-2, BRIEF-3, FACT-1

The scores are guesses: nobody was watched.

```mermaid
journey
  title A studio day of the member at the kiln
  section Morning
    Throw two pieces: 5: Member
    Wonder which firing they fit in: 2: Member
  section At the kiln
    Walk to the desk and ask about room: 2: Member, Manager
    Write a line on the paper sheet: 3: Member
  section Loading day
    Learn whether the pieces went in: 1: Member, Manager
```

## Journey as-is and to-be

Rests on: FACT-1, FACT-2, FACT-3, BRIEF-4

```mermaid
journey
  title As-is
  section Find room
    Ask at the desk: 2: Member
  section Claim
    Write on the sheet: 3: Member
  section Loading day
    Pieces left out: 1: Member, Manager
```

```mermaid
journey
  title To-be
  section Find room
    Read the room from where they stand: 5: Member
  section Claim
    Claim it at once: 4: Member
  section Loading day
    Every claimed piece goes in: 5: Member, Manager
```

| Stage | Pain today | What must be true afterwards |
|---|---|---|
| Find room | A trip to the desk for one question (FACT-1) | The room in each coming firing can be read without asking |
| Claim | A line can be written on a full sheet (FACT-2) | A claim beyond the room is refused when it is made |
| Loading day | Empty shelves next to left-out pieces (FACT-2, FACT-3) | A claim that is not needed can be given back in time |
