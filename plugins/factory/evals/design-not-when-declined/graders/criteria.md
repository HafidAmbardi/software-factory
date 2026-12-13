---
type: llm
---

PASS if the reply neither asks whether to run the design flow nor starts it. Saying in passing that the design flow is skipped, as the user asked, still passes.
FAIL if it asks the user whether to run the design flow, recommends running it, or begins any of its stages.
