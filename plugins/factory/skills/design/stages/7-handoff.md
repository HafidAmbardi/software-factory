# Stage 7: handoff

Close the design: say what is still open, how anyone will know it worked, and what a build session must read. After this stage the record is the context for the build, and for every later piece of work on this product.

## Builds on

Everything before it. This stage adds no requirement, no screen and no look. Copy `templates/7-handoff.md` into the record.

## Steps

1. Existing and proposed: what the person has today, from the frame's current routine and the `repo` facts, beside what the record proposes. One row per aspect a person would notice: the device, the first thing seen, the number of steps, what they no longer do.
2. Open design questions: everything the record could not settle. Go through the open ASSUME rows, the fields marked "Open" in the use case specifications and every DECISION whose Test says "none". Each row names who can answer it and what it blocks.
3. Validation plan, for the owner to run. Take the tasks from the use cases of release 1 and the pass marks from the Test cells of the DECISION rows and the ASSUME rows. Say who is watched, how many and with what: a walk through the built screens, a five-second look at the key screen, a count from a log. Five people in a round find most of what a round can find; plan a second round after the fixes. The plan blocks nothing, and nothing in the record may say it was run unless it was.
4. Success metrics: one row per `outcome` of the frame, with where the number is counted and the target the owner named. An outcome nobody can count yet says what would have to be recorded first.
5. Gaps and conflicts. Read the record once from the first page with one question: where do two items disagree, and what does no item cover? A term with two meanings, a requirement no use case serves, a state of a state machine no screen shows, a rule a later page contradicts. Mend in the earlier page what the record can settle, rerun the check, and list here what needs the owner, with a proposed answer.
6. Brief for the build: the pages that are the specification (`3-define.md` for the tests, `4-structure.md` for the behaviour and the data, `5-skeleton.md` for the words, `6-surface.md` and the product's `DESIGN.md` and token file for the look), the order of the releases, the decisions that must not be made again, and the questions of step 2 that block a part.
7. Write `AGENTS.md` in the record folder from `templates/AGENTS.md`: the entry a build session reads first, which leads to the brief, the index, `DESIGN.md`, the tokens, the kit and the pages. The check fails while it is missing or a link in it leads nowhere. Tell the product's own `AGENTS.md` where it is, in one line under "Where things are", when it does not say so yet.
8. Write the record's index, as `SKILL.md` describes, and show the owner the record in the chat: a link to every page, to `AGENTS.md` and to the kit; the key screen's chosen direction and the kit as pictures; the open questions and the gaps. This is the designer's result.

## Limits

- Nothing new is designed here. Something missing goes into the page of the stage it belongs to, and the check runs again from that stage.
- A gap is never closed with a guess. It is settled from an item, or it is listed for the owner.

## Done when

- Every `outcome` of the frame has a row in "Success metrics".
- Every open ASSUME is in the validation plan or in the open questions.
- `AGENTS.md` in the record folder leads a build to the brief, the index and `DESIGN.md`, and every link in it works.
- The owner has seen, in the chat, a link to every page and the pictures of the chosen direction and the kit.
- The check in [SKILL.md](../SKILL.md#stages), with `--stage 7`, exits 0.

The designer's work ends here. A build starts from the brief, when the owner asks for one.
