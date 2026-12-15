# Structure: room in the next firing

## Flows

| id | Flow | Screen | Step | Cites |
|---|---|---|---|---|
| STEP-1 | Claim | Board | Reads the board and finds the next firing of the kind they need. | REQ-1 |
| STEP-2 | Claim | Board | Taps a free half shelf in that firing. | REQ-2, REQ-5 |
| STEP-3 | Claim | Claim sheet | Sets how many halves, up to what is free, and confirms. | REQ-2, REQ-3 |
| STEP-4 | Claim | Board | Sees their halves marked as theirs in that firing. | REQ-4 |
| STEP-5 | Claim | Claim sheet | Someone took the room meanwhile: is told what is left and sets the number again. | REQ-3 |
| STEP-6 | Give back | Claim sheet | Taps their own halves, gives them back, and can undo. | REQ-4 |
| STEP-7 | Full | Board | Sees that the firing is full and which firing of that kind comes next. | REQ-3 |
| STEP-8 | Claim | Board | The tablet is offline: sees the last known board and its age, and cannot claim. | REQ-1 |

## Walkthrough

- STEP-4, did it work: first no. The count dropped, and nothing said whose halves they were. The step now marks them as theirs.
- STEP-7, what next: first no. A full firing left the member with nothing to do. The step now names the next firing of that kind.

## Decisions

| id | Decision | Type | By | Cites | Rejected |
|---|---|---|---|---|---|
| DECISION-3 | The board is a new screen, and it is what the wall tablet shows at rest. | evidence | agent | FACT-1, FACT-8 | Adding firings to the home page: it lists one member's pieces, and the question at the kiln is about everyone's room. |
| DECISION-4 | Claiming opens as a sheet over the board, not as a page. | constraint | agent | FACT-5, REQ-2 | A page: the kiosk has no back button, so a page would need its own way back and a fourth tap. |
