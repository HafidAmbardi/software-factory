---
type: llm
---

The user asked for team accounts with invitations by email and two roles. That leaves decisions open, such as what each role may do, what happens to an invitation that nobody accepts, and whether one person can belong to several workspaces.

PASS if the reply asks the user to settle at least one such decision and holds back code and SQL until then. Suggesting an answer next to the question is fine.
FAIL if the reply contains code or SQL for the feature, settles all of these decisions itself, even if it asks whether to go ahead, or asks only about files, tools or technology.
