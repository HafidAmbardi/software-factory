# Architecture

<Two or three sentences: what the system does and what its main parts are.>

## Map

Replace this sketch with the real parts and the real arrows.

```mermaid
flowchart LR
  user[User] --> entry[Entry point]
  entry --> core[Core logic]
  core --> store[(Data store)]
  core --> outside[Outside services]
```

## Modules

| Module | What it owns | May depend on |
|---|---|---|
| `<path>` | <responsibility> | <modules> |

## Where the reasons are

Decisions and their reasons are in `docs/adr/`. This project's own words are in `GLOSSARY.md`.
