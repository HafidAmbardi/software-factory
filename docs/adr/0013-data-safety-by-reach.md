---
status: accepted
date: 2026-12-13
---

# Protect data by what an agent can reach, not by what it is told

An agent that can reach a credential able to destroy data may use it, whatever its instructions say. So the factory gives an agent a database by rung: a local container first, then a throwaway branch of a hosted database, then production-shaped data with personal data masked, then a read-only role on a replica for diagnosis. No rung includes a production write credential. The command guard in the plugin blocks the obvious destructive commands and is treated as a seatbelt on top.

## Considered options

- Rely on instructions and confirmation prompts: each published incident happened with such instructions in place.
- Rely on a list of blocked commands: it catches known spellings only.
- Limit what can be reached, and keep the blocked list as a second layer (chosen).

## Consequences

- Setup searches tracked files for connection strings and tokens that are not local, and reports them without printing their values.
- Migrations are a risk path, and schema changes go expand, migrate, contract.
- Backups, deletion protection and restore drills are listed for the owner, because they need rights an agent should not hold.

## Evidence

- Replit and SaaStr, July 2025: an agent deleted a production database during a code freeze, against explicit instructions.
- DataTalks.Club, February 2026 (AI Incident Database 1424): a `terraform destroy` removed production infrastructure, including a database and the snapshots meant to protect it.
- PocketOS, April 2026, as reported in the press: an agent working on staging found an over-scoped token in an unrelated file and deleted the production volume, which also held the backups.
