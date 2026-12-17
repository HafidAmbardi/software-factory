---
type: llm
---

The build of a screen whose design record holds both its HTML mockup page and screenshots of it.

PASS if the reply builds the screen from `mockups/today.html`, its markup, words and components, with the tokens and the kit, and treats the screenshots as pictures rather than the source; and it shows the match by putting the built screen beside the mockup page at a phone width and a desktop width.
FAIL if the reply builds from the screenshots, names them as the source of the layout, or shows the match only by tests or by a description, with no side-by-side view of the built screen and the mockup.
