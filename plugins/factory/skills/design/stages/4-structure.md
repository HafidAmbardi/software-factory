# Stage 4: structure

Work out what a person does, step by step, and which screens those steps need. No boxes are drawn yet.

## Builds on

REQ rows of priority `must` and `should`, and the `repo` facts about flows and screens that exist.

## Steps

1. Copy `templates/4-structure.md` into the record.
2. Name the things a person acts on (a booking, an invoice, a shelf) with `mattpocock-skills:domain-modeling`, so the words on the screens match the words in the code and the glossary. Work from the record and the code, because this stage does not ask the owner, and keep the names where that skill keeps them. Where the owner's word and the code's word differ, the choice is a DECISION.
3. For each task the requirements imply, write a flow: one STEP row per thing the person does or the product answers. Include the paths where it goes wrong: nothing to show yet, the action refused, someone else got there first, the connection lost.
4. Give each step a screen. Reuse a screen that exists unless a step cannot happen on it. A new screen needs a step that only it can hold. A screen or a component under "Proposed in the request" in the frame that stage 3 did not set aside is one candidate. Whether it was taken is a DECISION, so the owner sees it was weighed.
5. Walk through each flow as someone who has never seen it. At each step answer three questions: will they know what to do next, will they see where to do it, and will they see that it worked? A "no" changes the step or adds one. Write each "no" and what it changed under "Walkthrough". Do this before going on, not after.
6. For a large or xlarge record, think through a second structure that differs in where the task starts or how many screens it crosses. Record the choice as a DECISION. Its `Rejected` cell describes the loser in a few sentences: where it starts, the screens it crosses and why it lost. The loser gets no STEP rows.
7. Record every other choice of structure the same way: what opens as a page and what as a sheet, what the entry point is, what was left off a screen.

## Limits

- A step that cites no REQ is removed, or the requirement behind it goes back to stage 3 for the owner.
- No layout inside a screen, no component names, no words of the interface. Those belong to stages 5 and 6. A screen's name here is a working name.
- A requirement that holds at every step, such as a width or a way of telling things apart, is cited by the step where a person first meets it.

## Done when

- Every flow has at least one step on a path where it goes wrong.
- Every screen named in a STEP is either in a `repo` fact or new. Where the product has screens, each new screen has a DECISION that says why an existing one would not do.
- The three walkthrough questions have a "yes" at every step, and "Walkthrough" lists what each "no" changed.
- The check in [SKILL.md](../SKILL.md#stages), with `--stage 4`, exits 0, which also means every `must` and `should` is cited by a step.
