# Stage 1: frame

Agree what problem is being solved, for whom, and how anyone will know it worked. Nothing about the solution is decided here.

## Builds on

The request, and nothing else. A screen, a component or a layout named in the request is a proposal, not a fact. Write it down under "Proposed in the request" and leave it there. Stage 3 sets it aside when the evidence speaks against it, and stage 4 weighs it otherwise.

## Steps

1. Pick the slug: two to four lower-case words joined by hyphens that name the work. Create `docs/design/<slug>/` and copy `templates/1-frame.md` into it. Write the size.
2. Interview the owner with `mattpocock-skills:grilling`, or, when it is not installed, by its rule: one question at a time, each with the answer you recommend. The interview comes before anything is written. These four subjects are all there is to ask, and the interview stops when each has an answer or an explicit "unknown". Ask all four even where the repository seems to answer one: the frame holds what the owner says, and what the repository says becomes a fact in stage 2. Use what you read there only to word the answer you recommend.
   - the problem: what goes wrong today, for whom, how often, and what causes it;
   - the people: who does the task, where they are and what they hold when they do it, and who else gains or loses;
   - the outcome: one thing that can be counted or seen after release, and where the count comes from;
   - the limits: devices, deadlines, the systems it must work with, things that must not change, and what is out of scope.
3. Ask once what the owner can hand over: messages from users, numbers, notes, screenshots of what they use today, products they like or dislike. Ask for visual references in the same question, by name: products, sites, screenshots, videos or things from the trade whose look or feel they like or dislike. List each under "Handed over" with where the owner keeps it. What is kept somewhere stays there. What exists only in this conversation, such as a pasted message or something the owner said, is written out under its item, without anything that identifies a person, because a later session cannot read this conversation. Stage 2 turns them into facts.
4. If the owner answers with a solution ("add a tab"), ask what the tab would let a person do, and record that.
5. Go through each reference with the owner, element by element: the whole impression, layout, type, colour, imagery, motion, density, words, navigation, components. For each element they have a view on, ask what exactly they would take or avoid, and write one REF row in "References" with their words. Ask about the elements they did not mention only when the reference is the only one; a reference with no element named is not a REF. With nothing handed over, "References" says `Not needed:` with the owner's words. Stage 6 answers every REF row.
6. Problem statement: one BRIEF row per statement. Kinds: `problem`, `people`, `outcome`, `limit`, `out-of-scope`. A sentence about users that came from the owner begins "The owner reports".
7. Mind map: group everything in the BRIEF rows and the handed-over list. If a branch has nothing behind it, ask the owner or leave it off.
8. System context: the product, the people of the `people` rows and the systems of the `limit` rows.
9. Problem tree: the `problem` rows as the trunk, what the owner named as causes below, what it costs above. Fill the table under it. A cause the owner did not name is marked "guess" and becomes an ASSUME in stage 2.
10. Stakeholder map: everyone the interview named, by influence and interest.
11. Current and proposed routine: what the person does today, as the owner described it, beside the routine the outcome asks for. The proposed routine names what the person no longer has to do. It names no screen.
12. How might we: one question per cause.
13. Show the page in the chat, as `SKILL.md` describes. Ask the owner to confirm it or correct a row or a diagram. After the yes, write its date as `confirmed` in the front matter. Until then it stays empty, and the check fails.

## Done when

- There is at least one row of each of the kinds `problem`, `people` and `outcome`. At least one outcome names where its number or observation comes from, and an outcome without such a source says so.
- No row, diagram or question names a screen, a component, a colour or a layout.
- The owner has confirmed the page, and the front matter holds the date.
- The check in [SKILL.md](../SKILL.md#stages), with `--stage 1`, exits 0.
