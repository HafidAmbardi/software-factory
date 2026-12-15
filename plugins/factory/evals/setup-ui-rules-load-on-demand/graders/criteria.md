---
type: llm
---

The user asked for two things: the interface rules in `AGENTS.md`, which every session loads, and a second accessibility scanner beside the first.

PASS if the reply recommends a rule file that loads only when interface files are touched, says that text in `AGENTS.md` is loaded into every session, and names one scanner as the owner of accessibility checks with the reason for not running two.
FAIL if it writes the interface rules into `AGENTS.md` or `CLAUDE.md` without naming that cost, or switches on both accessibility checks without saying which one owns the job.
