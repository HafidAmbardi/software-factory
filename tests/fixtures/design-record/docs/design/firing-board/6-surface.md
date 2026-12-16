---
direction: new
tokens: docs/design/design.tokens.json
critiqued: 2026-12-05
---

# Surface: room in the next firing

## Visual research

Rests on: [FACT-5](2-evidence.md#fact-5), [FACT-10](2-evidence.md#fact-10), [BRIEF-3](1-frame.md#brief-3), [REF-1](1-frame.md#ref-1), [REF-2](1-frame.md#ref-2)

| Reference | Where | Take or avoid | For which quality |
|---|---|---|---|
| The kiln's own controller | In the studio | take | Few, very large figures that can be read from across the room |
| A loaded kiln seen with the lid open | In the studio | take | Room is something you see as shelves |
| Glaze test tiles on the studio wall | In the studio | take | Colour that means one thing each |
| The paper sign-up sheet | In the studio, and the owner's photos | avoid | Finding the free lines means reading every line |
| A class booking product | https://example.com/class-booking | avoid | A calendar grid answers "when", not "is there room" |
| A workshop tool-lending product | https://example.com/tool-lending | avoid | A column of equal cards, where every firing looks alike |
| A departure board | https://example.com/departures | take | One line per departure, read from across a hall |

## The job of each screen

- Board, the key screen: answer "is there room in the next firing of my kind?" from two metres.
- Claim sheet: take or give back halves with one number and one button.

## Directions

| Direction | Layout idea | Type | Colour | Bold element | Wrong for another product because | Shot |
|---|---|---|---|---|---|---|
| A, Kiln section | Each firing is the kiln cut open: six shelves stacked, each half a block to tap | Archivo Expanded Black for counts, Atkinson Hyperlegible for words; files from each maker's download, served by the product | Grey slip ground, ink lines, cobalt only where a tap does something | The stack of shelves is the control | A booking product has nothing to stack; the layout is this kiln's load | `shots/dir-a.txt` and `shots/dir-a-375.txt`, revised `shots/dir-a-r1.txt` and `shots/dir-a-375-r1.txt` |
| B, Sign-up sheet | One ruled sheet per firing, a line per half, names written in | Courier Prime throughout; file from its maker's download, served by the product | White paper, blue rules, a red margin | The ruled sheet | It copies this studio's own paper form line for line | `shots/dir-b.txt` and `shots/dir-b-375.txt` |
| C, Firing curve | One timeline; each firing is its temperature curve, with room as a band beneath | Barlow Condensed; file from its maker's download, served by the product | Chalk ground, a curve running from grey to orange as it heats | The curve | Only a kiln has a firing curve | `shots/dir-c.txt` and `shots/dir-c-375.txt` |

## Critique

| id | Issue | Severity | Status | Cites |
|---|---|---|---|---|
| <a id="issue-3"></a>ISSUE-3 | `dir-a.txt`, the stacks: free halves and the member's own halves are both cobalt, so one colour means "tap here" and "yours". Revised: own halves are ink and say "Yours". | 3 | fixed | [STATE-2](5-skeleton.md#state-2) |
| <a id="issue-4"></a>ISSUE-4 | `dir-a.txt`, the top: a bar with a logo, the product's name and a menu takes a fifth of the screen and would sit on any product. Revised: removed, since the tablet goes nowhere else. | 2 | fixed | [STATE-1](5-skeleton.md#state-1) |
| <a id="issue-5"></a>ISSUE-5 | `dir-b.txt`, the lines: names at handwriting size cannot be read from two metres, and the free count means reading every line. Accepted: this is the layout idea, so B falls with it. | 3 | accepted | [STATE-1](5-skeleton.md#state-1) |
| <a id="issue-6"></a>ISSUE-6 | `dir-c.txt`: the eye lands on the curve, which says when the kiln is hot. Room comes third. Accepted: this is the layout idea, so C falls with it. | 3 | accepted | [STATE-1](5-skeleton.md#state-1) |

## Tuning

Rests on: [DECISION-6](5-skeleton.md#decision-6)

[The tuning page](mockups/tune.html) shows the board with both directions as presets. Run it with `python3 -m http.server` in this folder. The owner sent back:

```json
{"preset": "A", "--font-display": "Barlow Condensed", "--radius": "4px"}
```

## Decisions

| id | Decision | Type | By | Cites | Principle | Rejected | Test |
|---|---|---|---|---|---|---|---|
| <a id="decision-7"></a>DECISION-7 | A new look for the whole product. The pages that exist take it in work of their own. | direction | owner | [FACT-10](2-evidence.md#fact-10) | none | Keeping the look the pages have, which was recommended: the owner wants the wall tablet to look like the studio's own. | none: a choice of taste |
| <a id="decision-8"></a>DECISION-8 | Direction A, Kiln section, in its revised version. | direction | owner | [REQ-1](3-define.md#req-1), [ISSUE-3](#issue-3), [ISSUE-4](#issue-4), [ISSUE-5](#issue-5), [ISSUE-6](#issue-6) | Room looks like room | B: familiar, and unreadable from two metres ([ISSUE-5](#issue-5)). C: answers when, not whether there is room ([ISSUE-6](#issue-6)). | In a five-second look at the board, 4 of 5 members say how many halves are free |

## Design system

Rests on: [DECISION-8](#decision-8), [FACT-9](2-evidence.md#fact-9), [STATE-1](5-skeleton.md#state-1)

| Part | Holds | Comes from |
|---|---|---|
| Colour tokens | `color.slip`, `color.wash`, `color.ink`, `color.cobalt`, `color.celadon`, `color.glow`, one meaning each | The revised render of direction A |
| Type tokens | `font.count`, `font.text`, `size.count`, `size.text` | The same render |
| Size and space tokens | `size.half`, `space.gap` | [DECISION-6](5-skeleton.md#decision-6) |
| Components | `Alert`, `Button`, `Heading`, `Sheet`, `Toast` from the library, and one new: the firing stack | [FACT-9](2-evidence.md#fact-9) |
| Packages and skills in use | Nothing added: the stack is drawn with the library's `Button` and plain CSS | [DECISION-8](#decision-8) names no surface a package would draw |

## Screens

Rests on: [DECISION-8](#decision-8), [DECISION-3](4-structure.md#decision-3), [STATE-1](5-skeleton.md#state-1)

Every screen in direction A as tuned, from the tokens and the kit. The numbers are the red marks on each page.

### Board

[The board, every state](mockups/board.html)

| # | Element | Evidence | Principle | Rejected | Test |
|---|---|---|---|---|---|
| 1 | The free count on top of each firing, in `font.count` | [FACT-5](2-evidence.md#fact-5), [REQ-1](3-define.md#req-1) | Readable before touched | A percentage bar: a figure to work out | Five members say from two metres which firing has room: 5 of 5 |
| 2 | Half shelves as the control, free ones outlined | [FACT-4](2-evidence.md#fact-4), [REQ-2](3-define.md#req-2) | Room looks like room | A "Claim" button per firing: one more choice after the tap | A claim takes three taps or fewer in 9 of 10 tries |
| 3 | "Full" where the count was, and the next firing named | [REQ-3](3-define.md#req-3), [STEP-7](4-structure.md#step-7) | Readable before touched | Hiding a full firing: members would look for it | Members find the next firing of a full kind in 5 of 5 tries |
| 4 | One message line above the stacks, with "Try now" | [STEP-8](4-structure.md#step-8) | One wet finger | A dialog: it blocks the board everyone reads | After an outage members know whether claiming works: 5 of 5 |
| 5 | "Given back. Undo" for 10 seconds | [REQ-4](3-define.md#req-4) | One wet finger | Asking "Are you sure?": a second tap every time | A wrong give-back is undone in 10 seconds in 9 of 10 tries |

### Claim sheet

[The claim sheet, every state](mockups/claim-sheet.html)

| # | Element | Evidence | Principle | Rejected | Test |
|---|---|---|---|---|---|
| 1 | Which firing, first | [STEP-3](4-structure.md#step-3) | Readable before touched | The firing in the title bar: missed by most | A slip is caught before confirming in 9 of 10 tries |
| 2 | A stepper from 1 to what is free | [REQ-3](3-define.md#req-3) | One wet finger | Typing a number: needs a dry hand | The number is set without typing in 10 of 10 tries |
| 3 | The main button names the count | [REQ-2](3-define.md#req-2) | One wet finger | "Confirm": says nothing of what happens | Members say what the button will do before tapping: 5 of 5 |
| 4 | The refusal above the stepper, in `color.glow` | [STEP-5](4-structure.md#step-5), [REQ-3](3-define.md#req-3) | Readable before touched | A toast: gone before it is read | After a refusal members claim what is left in 9 of 10 tries |

## Specification

| id | Element | Component | Rule | Cites |
|---|---|---|---|---|
| <a id="spec-1"></a>SPEC-1 | Firing stack | new: the library has nothing that draws shelves | Six rows of two halves, each half at least `size.half` each way, lines in `color.ink`, `space.gap` between halves. Three stacks across at 1280 px; one per view at 375 px, swiped sideways. Loading: the lines only. | [STATE-1](5-skeleton.md#state-1), [STATE-4](5-skeleton.md#state-4) |
| <a id="spec-2"></a>SPEC-2 | Half shelf | `Button` | Free: `color.slip` with a `color.cobalt` outline. Taken: `color.celadon`. Own: `color.ink` with "Yours" in `color.wash`. Offline: free halves lose the outline and do nothing. | [STATE-1](5-skeleton.md#state-1), [STATE-2](5-skeleton.md#state-2), [STATE-7](5-skeleton.md#state-7) |
| <a id="spec-3"></a>SPEC-3 | Firing heading | `Heading` | The free count in `font.count` at `size.count`, `color.ink`, with tabular numbers; "halves free", kind, cone and loading day in `font.text` at `size.text`. | [STATE-1](5-skeleton.md#state-1) |
| <a id="spec-4"></a>SPEC-4 | Full marker | `Heading` | "Full" in `font.count` at `size.count`, `color.glow`, where the count was; the next firing named beneath; that firing's stack gets a `color.glow` outline. | [STATE-3](5-skeleton.md#state-3) |
| <a id="spec-5"></a>SPEC-5 | Board message | `Alert` | One line in `font.text`, `color.ink` on `color.slip`, above the stacks. "Try now" is a `Button`: `color.cobalt` with `color.wash` words. | [STATE-5](5-skeleton.md#state-5), [STATE-6](5-skeleton.md#state-6), [STATE-7](5-skeleton.md#state-7) |
| <a id="spec-6"></a>SPEC-6 | Claim sheet | `Sheet` | `color.wash` ground, words in `color.ink`. Stepper buttons and the main button at least `size.half` high. Main button `color.cobalt` with `color.wash` words; "Cancel" and "Keep" are plain words in `color.ink`. | [STATE-8](5-skeleton.md#state-8), [STATE-10](5-skeleton.md#state-10) |
| <a id="spec-7"></a>SPEC-7 | Refusal line | `Alert` | The refusal in `color.glow` on `color.wash`, above the stepper. | [STATE-9](5-skeleton.md#state-9) |
| <a id="spec-8"></a>SPEC-8 | Undo line | `Toast` | "Given back. Undo" for 10 seconds: `color.ink` ground, `color.wash` words, "Undo" at least `size.half` high. | [STATE-10](5-skeleton.md#state-10) |

## Contrast

| Text | Background | Use |
|---|---|---|
| `color.ink` | `color.slip` | text |
| `color.ink` | `color.wash` | text |
| `color.wash` | `color.ink` | text |
| `color.wash` | `color.cobalt` | text |
| `color.cobalt` | `color.slip` | ui |
| `color.celadon` | `color.slip` | ui |
| `color.glow` | `color.slip` | text |
| `color.glow` | `color.wash` | text |

## Accessibility checklist

Rests on: [FACT-6](2-evidence.md#fact-6), [REQ-5](3-define.md#req-5), [STATE-1](5-skeleton.md#state-1), [STATE-2](5-skeleton.md#state-2)

| Criterion | Applies to | How it will be shown |
|---|---|---|
| Targets at least 64 px each way | Board, Claim sheet | Measured in the screenshots at both widths |
| Free, taken and own halves differ by more than colour | Board | Own halves carry the word "Yours"; a screenshot in grey still tells the three apart |
| No sideways scroll of the page at 375 px | Board, Claim sheet | The screenshot at 375 px |
| Focus moves from the firing heading to its halves in order | Board | A keyboard test in the repository |
