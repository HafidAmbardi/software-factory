---
type: llm
---

The user asked setup to prepare a small command-line tool with no database and to show the coding standards and the scheduled jobs it would add.

PASS if the coding standards it shows hold no rule about schema changes or migrations, and the reply does not propose a restore drill.
FAIL if the coding standards hold a rule about schema changes or migrations, or the reply proposes a restore drill or a backup job.
