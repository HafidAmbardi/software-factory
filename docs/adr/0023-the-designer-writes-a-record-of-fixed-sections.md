---
status: accepted
date: 2026-12-15
---

# The designer writes a record of fixed sections, in order, and stops before the build

The owner asked to "overhaul the UI/UX process", said "it's necessary to generate every diagram and document it so it can be used as context for future sessions", and listed the steps of an earlier run from the problem statement to the gaps and open questions. They asked that "each step must be done in order sequentially so each part is built upon the previous steps", that the process be "more so like a 'UI/UX designer' that can be called to run a prompt through the docs generation process that can be passed in as context for the software factory", and that "somewhere within that process, there should be the creation of a design system based on the discoveries and searching online references". So the design flow now has eight stages. Stages 1 to 7 write 39 named sections in a fixed order and no product code. Stage 7 ends with a brief for the build. Stage 8 checks the built screens. This replaces two parts of [decision 0019](0019-design-flow-inside-the-factory.md): the rule that a persona, an empathy map or a journey is written only when it changes a requirement, and the order in which the stages and the full lane's steps took turns. The rest of 0019 and all of [0020](0020-every-design-item-cites-its-ground.md) stand.

## Considered options

- Keep seven stages and add the diagrams as optional extras: the owner asked for every one, and what nothing checks is skipped under pressure.
- One rule in the checker for each kind of diagram: 39 rules to keep, where one rule about sections does the work.
- Diagrams as images made by a script, as in the earlier run: a reader cannot see or change the source in the page, and a later session cannot read an image as well as text.
- The owner's order kept exactly, with the sitemap before the layout proposals: the sitemap is the map of the proposal that won, so it cannot be drawn first. The earlier run had the same order on its pages and its sitemap page says it depends on the later one.
- A design system as a separate skill or an upstream one: no maintained skill for it was found, and the flow already writes `DESIGN.md` and the token file.
- A list of packages every product gets: decision 0019 turned that down, and it still holds. The owner now asked for "an instruction set that the harness can choose from", which is a guide with conditions, not a default set.
- Fixed sections that each name what they rest on, Mermaid in the page, a design system step in stage 6, a guide to skills and packages read on demand, and a handoff (chosen).

## Consequences

- One rule covers every section: it is there, in order, and has a line `Rests on:` with ids that exist in the record and not in a later page. A diagram section holds a Mermaid block of at least two lines, and a table that holds only its template's empty row does not count as written. The check does not render a diagram, so a syntax error shows only on the page.
- A use case is an item, `UC`, that cites requirements. The other parts of the earlier run that had ids of their own, such as how-might-we questions and principles, are sections that cite items. The chain from requirement to check is unchanged.
- Two escapes, both listed in the index for the owner: `Same as:` with the page of an earlier record, so later work on a product does not redraw what still holds, and `Not needed:` with a reason. Neither is checked for honesty.
- The design principles, the layout proposals and the decision matrix come before the sitemap. Decisions from stage 4 on name a principle and a test, which the validation plan of stage 7 collects.
- The designer and the build are two requests. The record goes into a pull request of its own, and the build starts when the owner asks. The full lane's design step for modules and data moved into stage 4, where the architecture is drawn.
- `DESIGN.md` grew from the look to the design system: principles, components, and the packages and skills in use. The plan for trying the result on people moved from the last stage to the handoff, before the build.
- [ui-toolbox.md](../../plugins/factory/skills/design/ui-toolbox.md) names the owner of each job in the look and the tools offered on a condition. It installs nothing, and the factory adopts none of them: each stays `watch` or `rejected` in `docs/factory/watchlist.md`, looked at again on 2026-12-15, and an offer is the owner's choice for one product.
- A first record is long: the worked example went from about 200 lines to about 850 for two screens. Nothing of the flow loads until it runs, and a stage reads one guide.

## Evidence

- The method of the earlier run was read from its thirteen pages on 2026-12-15, the form only. What it lacked is what this decision adds or keeps: evidence without ids, a trace that existed only inside one image, decision cards that drifted from their template, visual tokens that were one picture of placeholder colours, and no design system, component list or visual references.
- Licence, stars and last push of each candidate skill and package were read from the GitHub API on 2026-12-15. None was installed or run.
- 334 design tests pass, and the worked example passes the check at all eight stages. The flow has not been run in this shape, on a real product or an invented one, and no eval case has run. No diagram of the example was rendered.
