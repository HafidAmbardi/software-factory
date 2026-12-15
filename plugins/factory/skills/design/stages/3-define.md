# Stage 3: define

Turn the evidence into numbered requirements and use cases, and let the owner settle the trade-offs with the evidence in front of them.

## Builds on

BRIEF, FACT and ASSUME rows, the personas and the journeys. A requirement that cites none of the items does not exist yet: find the fact, write the assumption, or drop it.

## Steps

1. Copy `templates/3-define.md` into the record.
2. Roles and scope: one row per persona and per other role of the stakeholder map that will use the product: what it sees, what it does, and what is left out for it.
3. Requirements, the trace from evidence to feature. Write each REQ as something a person can do or see, never as a part of the interface. "A member can see how much room is left" is a requirement. "A progress bar" is not. The one exception is a row of priority `out` that repeats what the request proposed. Every pain of the journey table and every "How might we" question ends in a requirement or in a row of priority `out`.
4. Give each a priority: `must`, `should`, `could` or `out`. Whatever the request asked for and the evidence does not support is written down as `out`, so the owner sees it was heard. Its `Done when` says "Not built" and the reason.
5. Fill `Done when` with a result someone can observe in the running product. The build turns it into a test.
6. Actors: the roles, and the systems of the system context that take part.
7. Use case diagram, then the use case inventory: one UC row per goal an actor has with the product, citing the requirements it serves. Every `must` and `should` requirement is served by a use case. `Release` is 1 for what the first release needs.
8. Release timeline: the inventory by release.
9. Use case specifications: one block per use case of release 1, with every field of the template's list. Main-flow steps alternate between what the person does and what the product answers. An alternate flow is numbered after the step it leaves: 4a. A rule names the item it comes from, or says "proposed" and becomes a trade-off for step 11.
10. List the trade-offs: places where two requirements pull apart, where a requirement rests on assumptions only, where a rule is only proposed, or where the evidence contradicts the request. For an xlarge record with no `users` or `data` fact, say so first.
11. Interview the owner on those trade-offs with `mattpocock-skills:grilling`, and show the facts behind each by id.
12. Write each settled trade-off as a DECISION row: the choice, its type, who made it, what it cites, and the alternative that lost with the reason it lost. When the owner accepts that a requirement rests on a belief, the row is of type `assumption` and cites the requirement and the ASSUME.
13. Show the REQ table, the inventory and the timeline, and ask the owner to agree to them. After the yes, write its date as `confirmed` in the front matter.

## Asking

A question the evidence answers is not a trade-off: answer it and cite the fact. Do not ask about screens, layout or look here.

## Done when

- Every `must` cites a BRIEF row or a FACT that is not `synthetic`. A `must` that cites assumptions only is cited by a DECISION of type `assumption` that the owner made.
- Every row of kind `outcome` in the frame is cited by at least one REQ.
- Every use case of release 1 has a specification with no field left out.
- Every DECISION names a rejected alternative.
- The owner has agreed, and the front matter holds the date.
- The check in [SKILL.md](../SKILL.md#stages), with `--stage 3`, exits 0.
