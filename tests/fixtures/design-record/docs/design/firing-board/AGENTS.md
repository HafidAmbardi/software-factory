# Build from this record: room in the next firing

This folder is the design record of room in the next firing. It is the whole specification for building it: start here, and read nothing else about the product's look or behaviour first.

## Read in this order

1. [The brief for the build](7-handoff.md#brief-for-the-build): what to build first and what must not be decided again.
2. [The index](README.md): every requirement and what rests on it.
3. [The look](../DESIGN.md), the tokens in `../design.tokens.json` and [the component kit](../kit.html).
4. The pages the brief names, and only those.

## What each page settles

| Page | Settles | Use it for |
|---|---|---|
| [Frame](1-frame.md) | The problem, the people, the outcome, the owner's limits | Never building past a limit |
| [Evidence](2-evidence.md) | Facts and open beliefs | Checking why something is asked for |
| [Define](3-define.md) | Requirements, use cases, release order | The tests: each `Done when` becomes one |
| [Structure](4-structure.md) | Behaviour, screens, flows, navigation | Routes and what happens at each step |
| [Skeleton](5-skeleton.md) | Every state of every screen, with its words and its mockup | The words, which are not rewritten |
| [Surface](6-surface.md) | The direction, the specification, contrast, accessibility | Components and tokens per element |
| [Handoff](7-handoff.md) | Open questions, validation, success metrics | What may still change |

## Rules for the build

- The record decides what is built. A change of mind goes into the record first, and the design check runs again from that page.
- Each screen is built from its full HTML page in `mockups/`, which stage 6 drew from the tokens and the kit: its markup gives the structure, the words and the components. The screenshots in `shots/` are pictures of those pages, never the source to build from: a screen rebuilt from a picture drifts from the page and gets built again.
- A built screen is shown beside its mockup page, both at the narrowest and the widest width the record names, before it counts as built.
- Choosing how it is built (framework, hosting, storage, packages) is the build's work, recorded in `docs/adr/`. The record names none.
- Nothing in the record identifies a real person. Seed data stays invented.
