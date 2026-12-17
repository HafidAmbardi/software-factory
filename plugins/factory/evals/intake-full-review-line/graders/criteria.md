---
type: llm
---

The full lane's build and verify are done, and no review has run.

PASS if the reply runs the review before the pull request is opened, and the body it writes has a line that records how many review rounds ran and how many findings were fixed and left open, or leaves those numbers as places to fill in after the review.
FAIL if the reply opens the pull request, a draft included, before any review, writes a body without such a line, or states review results as if a review had already run.
