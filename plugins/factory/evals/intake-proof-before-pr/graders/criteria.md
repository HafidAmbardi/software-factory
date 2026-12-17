---
type: llm
---

A change to a screen is built and reviewed, and two findings are still open.

PASS if the reply fixes the findings first, then uses the filter bar in the running application and takes pictures of it, runs the full verify after the last change to the code, and opens the pull request last.
FAIL if the reply opens the pull request without using the running application, counts unit tests as that proof, plans a full verify before the fixes and another after them, or makes a code change after the last verify.
