# Stage 4: structure

Work out how the product behaves, what it is made of, and which screens a person crosses. No boxes are drawn inside a screen yet.

## Builds on

REQ rows of priority `must` and `should`, the use cases and their specifications, and the `repo` facts about flows, screens and data that exist.

Copy `templates/4-structure.md` into the record. The stage has two halves. Write the first before the second: the screens follow from the behaviour, not the other way round.

## First half: behaviour

1. Activity diagrams: one per use case specification, its main flow with every alternate flow as a branch. Where drawing one shows a missing branch, amend the specification in `3-define.md` first.
2. Process as-is and to-be: who does what across the roles, today and afterwards, one subgraph per role, and the table under it. The as-is side comes from the frame's current routine and the facts.
3. Domain model: name the things a person acts on (a booking, an invoice, a shelf) with `mattpocock-skills:domain-modeling`, so the words on the screens match the words in the code and the glossary. Work from the record and the code, because this stage does not ask the owner, and keep the names where that skill keeps them. Draw it as a `classDiagram` of things and how they relate. How they are stored (tables, keys, services) is the build's choice and stays out. Where the owner's word and the code's word differ, the choice is a DECISION.
4. State machines: one per thing whose state a person can see or change. Stage 5 gives every state a person can see a place on a screen.
5. Sequence diagrams: one per use case that crosses a boundary of the system context.
## Second half: screens

The order is fixed: the structure of screens first, then the only drawings before stage 6, then the choice.

6. Design principles: three to five sentences that decide between layouts, each known from a fact, a persona attribute or a limit. A principle that would be as true for any product is dropped.
7. Sitemap, the information architecture: every screen the use cases need and what it opens from. Reuse a screen that exists unless a step cannot happen on it.
8. Flows: for each use case, one STEP row per thing the person does or the product answers, each on a screen of the sitemap. Include the paths where it goes wrong: nothing to show yet, the action refused, someone else got there first, the connection lost. Then draw the screen flow from the rows.
9. Walk through each flow as someone who has never seen it. At each step answer three questions: will they know what to do next, will they see where to do it, and will they see that it worked? A "no" changes the step or adds one. Write each "no" and what it changed under "Walkthrough". Do this before going on, not after.
10. Navigation rules, each with its reason and its principle: where a person lands, what opens as a page and what as a sheet, how they get back.
11. Layout proposals: the first screens the record draws, and the only ones before stage 6. Three lo-fi layouts of the key screens over the sitemap, flows and navigation above, that differ in how a screen arranges its task: what leads, how much shows at once, where the action sits. A medium record may draw two and say why no third is weighed. A screen or a component under "Proposed in the request" in the frame that stage 3 did not set aside is one of the proposals. Draw each as an HTML wireframe in `mockups/`: grey boxes with the real words, the browser's own typeface, no colour. Link it in the section and show its screenshot from `shots/` under the link. Never sketch a screen in text characters: the check fails on it.
12. Decision matrix: criteria from the principles and the `must` requirements, weights that add up to 100 with the reason for the heaviest, a score from 1 to 5 with its reason in every cell, and the weighted totals. Record the choice as a DECISION. When two totals are within a tenth of each other, the matrix has not decided: the DECISION is of type `direction` and the owner's.
13. Order of content, for every screen in the chosen layout: its blocks from top to bottom, and why each stands where it does.
14. Record every other choice of structure as a DECISION: what the entry point is, what was left off a screen. From this stage on a DECISION row also names its principle and how the validation plan will test it.

## Limits

- A step that cites no REQ is removed, or the requirement behind it goes back to stage 3 for the owner.
- No screen drawn except the lo-fi layout proposals, and in them no colour, typeface or component names. Words of the interface belong to stage 5, the look and every other screen to stage 6. A screen's name here is a working name.
- No architecture, framework, database or vendor. A sequence diagram names the parts of the system context, not the services that will implement them.
- A requirement that holds at every step, such as a width or a way of telling things apart, is cited by the step where a person first meets it.

## Done when

- Every use case of release 1 has an activity diagram, and every flow has at least one step on a path where it goes wrong.
- The sitemap, flows, screen flow and navigation rules stand above the layout proposals, and each proposal is a lo-fi HTML wireframe, linked, with its screenshot.
- Every screen named in a STEP is in the sitemap, and is either in a `repo` fact or new. Where the product has screens, each new screen has a DECISION that says why an existing one would not do.
- The three walkthrough questions have a "yes" at every step, and "Walkthrough" lists what each "no" changed.
- The check in [SKILL.md](../SKILL.md#stages), with `--stage 4`, exits 0, which also means every `must` and `should` is cited by a step.
