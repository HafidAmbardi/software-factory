# Design: the studio's firing board

The product's design system: its point of view, its visual direction, its components and what it is built with. Work on the user interface reads this first. The values are in `design.tokens.json`.

## Who it is for

About 40 members of one shared pottery studio and the manager who loads its kiln. They read it standing two metres from a wall tablet, with clay on their hands, and sometimes from a phone at home (BRIEF-2, BRIEF-3 and BRIEF-5 in `docs/design/firing-board/1-frame.md`).

## Never looks like

- A craft shop: cream ground, a serif and terracotta. It is the first look anyone reaches for with pottery, and it is pale and low in contrast where the tablet needs to be read across a dusty room.
- A booking product: a calendar grid or a column of equal cards. Members do not pick a date; they look for room.
- A dashboard: charts, percentages, tiles of figures. The only number that matters is how many halves are free.

## References

| Reference | Liked or disliked | For which quality |
|---|---|---|
| The kiln's own controller | liked | Few, very large figures that can be read from across the room |
| A loaded kiln seen with the lid open | liked | Room is something you see as shelves, not something you read |
| Glaze test tiles on the studio wall | liked | Colour that means one thing each: this tile is this glaze |
| The paper sign-up sheet | disliked | Finding the free lines means reading every line |

## Direction

Kiln section. Each firing is drawn as the kiln cut open: six shelves, two halves each, and a member taps a free half to claim it. The stack is the one bold element; nothing else on the board has a fill.

- Type: Archivo Expanded Black for the free count, and only for that. Atkinson Hyperlegible for every word, because it was drawn to be read at a distance and in poor light.
- Colour: a grey slip ground with ink lines. Cobalt means "a tap here does something". Celadon means "taken". Ink fill means "yours". Glow means "no room here". No colour is decoration.
- Shape: square corners and no shadows. Kiln shelves are flat slabs.

## Principles

- Readable before touched: the answer is on the board at rest, from two metres.
- Room looks like room: free space is drawn as shelves, not as a figure to work out.
- One wet finger: nothing needs a precise tap, a second hand or typing.

## Components

| Component | From | States | Used for |
|---|---|---|---|
| Firing stack | own, `src/board/stack` | default, loading, full, offline | The room in one firing, and the control to claim it |
| `Button` | library | free, taken, own, disabled | A half shelf, and the buttons of the sheet |
| `Heading` | library | count, full | The free count of a firing |
| `Sheet` | library | default, error | Claiming and giving back |
| `Alert` | library | message | Empty, error and offline lines, and the refusal |
| `Toast` | library | undo | "Given back. Undo" |

## Packages and skills in use

| Job | Package or skill | Since |
|---|---|---|
| The look and the words | `frontend-design` | firing-board |

## Set by

- `docs/design/firing-board/6-surface.md`, DECISION-8, picked by the owner from three directions.
