# Stage 1: frame

Agree what problem is being solved, for whom, and how anyone will know it worked. Nothing about the solution is decided here.

## Builds on

The request, and nothing else. A screen, a component or a layout named in the request is a proposal for stage 4, not a fact. Write it down under "Proposed in the request" and leave it there.

## Steps

1. Pick the slug: two to four lower-case words joined by hyphens that name the work. Create `docs/design/<slug>/` and copy `templates/1-frame.md` into it. Write the size.
2. Interview the owner with `mattpocock-skills:grilling`. Keep to four subjects and stop when each has an answer or an explicit "unknown":
   - the problem: what goes wrong today, for whom, and how often;
   - the people: who does the task, where they are and what they hold when they do it;
   - the outcome: one thing that can be counted or seen after release, and where the count comes from;
   - the limits: devices, deadlines, things that must not change, and what is out of scope.
3. Ask once what the owner can hand over: messages from users, numbers, notes, screenshots of what they use today, products they like or dislike. List each under "Handed over". Stage 2 turns them into facts.
4. If the owner answers with a solution ("add a tab"), ask what the tab would let a person do, and record that.
5. Write one BRIEF row per statement. Kinds: `problem`, `people`, `outcome`, `limit`, `out-of-scope`. A statement about users that came from the owner begins "The owner reports".
6. Show the table. Ask the owner to confirm it or correct a row.

## Asking

One question at a time. Offer the answer you would give from the request and the code, and say why in one sentence. Do not ask what the code or the repository's docs can answer.

## Done when

- There is at least one row of each of the kinds `problem`, `people` and `outcome`, and the outcome names where its number or observation comes from.
- No row names a screen, a component, a colour or a layout.
- The owner has confirmed the table.
- `python3 "${CLAUDE_SKILL_DIR}/scripts/design_check.py" --dir docs/design/<slug> --stage 1` exits 0.
