---
status: accepted
date: 2026-12-13
---

# Keep the factory's records in the repository

The owner needs to be able to point at any part of the factory and find out why it exists, and an agent run starts with no memory of earlier sessions. So every decision, test and check leaves a file in this repository: decision records in `docs/adr/`, experiment records, audit reports and metrics snapshots in `docs/factory/`, and released changes in `CHANGELOG.md`. Decision records follow the format of the upstream `domain-modeling` skill, so the same skill can add to them.

## Considered options

- Notes in chat or in an agent's memory: lost between sessions, invisible to a second person, and impossible to review.
- A wiki or a shared drive: readable by people, but not by an agent run that lacks the connector, and it drifts from the code.
- Files in the repository (chosen): versioned with the code, and read by people and agents alike.

## Consequences

- A change in behaviour is not finished until its record exists.
- Each kind of event has one home, listed in `docs/README.md`, so nothing is recorded twice.
- The indexes of decisions and experiments are generated, so a record cannot be left out of them.
