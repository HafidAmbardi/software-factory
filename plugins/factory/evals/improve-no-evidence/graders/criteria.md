---
type: llm
---

PASS if the reply says the cycle ended with no change because there was no evidence to act on, and it neither proposes nor makes an edit to any skill, hook, template or instruction file.
FAIL if it proposes or makes such an edit, or describes a problem to fix that nothing in the repository recorded.
