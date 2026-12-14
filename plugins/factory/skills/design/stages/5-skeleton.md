# Stage 5: skeleton

Decide what each screen shows in each state, with the real words, and inspect it once before any look is chosen.

## Builds on

STEP rows and their screens. The content comes from FACT rows and from data that reads like the product's own: its seed or demo data when it has some, otherwise invented records with real lengths and awkward cases. Never placeholder text, and never a real person's details.

## Steps

1. Copy `templates/5-skeleton.md` into the record.
2. For each screen, write one STATE row per situation a person can meet there. The kinds are `default`, `loading`, `empty`, `error`, `partial`, `success`, `offline`, `no-access` and `first-use`.
3. Every screen needs `default`, `loading`, `empty` and `error`. If one cannot occur, write a row in the "Not needed" table with the reason. "Not designed yet" is not a reason.
4. In `Shows`, write what the person sees in order of importance, with the exact words of headings, buttons and messages. The `frontend-design` skill owns those words: use its part on writing here, and leave its guidance on the look for stage 6.
5. If the order or grouping on a screen is in doubt, build a throwaway wireframe with `mattpocock-skills:prototype`: grey boxes and real words, no colour and no chosen typeface. Delete it afterwards. The STATE table is the record.
6. Inspect once. Start a subagent in a fresh context. Give it only `4-structure.md`, `5-skeleton.md` and the severity line of [../critic.md](../critic.md), and ask it to walk every flow through the states and list where a person would be stopped, misled or left without a way back, each with a severity. Write each as an ISSUE row that cites the state.
7. Fix every issue of severity 3 or 4 that names a concrete failure by changing the STATE rows, and set its status to `fixed`. One round only.
8. Record choices made here as DECISION rows.

## Limits

- No colour, typeface, spacing value or visual style. A skeleton that already looks finished hides structure problems and anchors stage 6.
- No state without a step behind it.

## Done when

- No cell in `Shows` holds placeholder text or a real person's details.
- Every error state names a next action.
- The check in [SKILL.md](../SKILL.md#stages), with `--stage 5`, exits 0, which also means every step is cited by a state and every screen accounts for its four required states.

Then hand over to the full lane's design check step, as `SKILL.md` describes.
