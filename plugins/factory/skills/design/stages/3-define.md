# Stage 3: define

Turn the evidence into a numbered list of requirements, and let the owner settle the trade-offs with the evidence in front of them.

## Builds on

BRIEF, FACT and ASSUME rows. A requirement that cites none of them does not exist yet: find the fact, write the assumption, or drop it.

## Steps

1. Copy `templates/3-define.md` into the record.
2. Write each REQ as something a person can do or see, never as a part of the interface. "A member can see how much room is left" is a requirement. "A progress bar" is not.
3. Give each a priority: `must`, `should`, `could` or `out`. Whatever the request asked for and the evidence does not support is written down as `out`, with the reason, so the owner sees it was heard.
4. Fill `Done when` with a result someone can observe in the running product. The build turns it into a test.
5. List the trade-offs: places where two requirements pull apart, where a requirement rests on assumptions only, or where the evidence contradicts the request. For an xlarge record with no `users` or `data` fact, say so first.
6. Interview the owner on those trade-offs with `mattpocock-skills:grilling`. For each, show the facts by id, recommend one side and give the reason in one sentence.
7. Write each settled trade-off as a DECISION row: the choice, its type, who made it, what it cites, and the alternative that lost with the reason it lost.
8. Show the final REQ table and ask the owner to agree to it.

## Asking

Only decisions go to the owner. A question the evidence answers is not a trade-off: answer it and cite the fact. Do not ask about screens, layout or look here.

## Done when

- Every `must` cites at least one FACT that is not `synthetic`, or the owner has accepted in a DECISION of type `assumption` that it rests on a belief.
- Every row of kind `outcome` in the frame is cited by at least one REQ.
- Every DECISION names a rejected alternative.
- The owner has agreed to the table.
- `python3 "${CLAUDE_SKILL_DIR}/scripts/design_check.py" --dir docs/design/<slug> --stage 3` exits 0.
