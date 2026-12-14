# Stage 6: surface

Give the look an owner and a decision of its own, then specify every state in design tokens. The look is not what is left over when the reasoning is done.

## Builds on

STATE rows, the facts about people and place, and `docs/design/DESIGN.md` when it exists. Copy `templates/6-surface.md` into the record.

Three cases set `direction`. On a resumed record, keep the value the file already holds.

- `docs/design/DESIGN.md` exists: `inherited`. Write "The job of each screen" and go to step 7.
- It does not exist, and the product has screens with a look of their own: describe that look to the owner from the `repo` facts and ask one question: keep it, or choose a new one for the whole product? Recommend keeping it, unless the request is about the look. Record the answer as a DECISION of type `direction`, `By` owner. After "keep": write `DESIGN.md` from `templates/DESIGN.md` and the tokens file from the values in use, set `inherited`, and go to step 7. After "new": set `new`, start at step 1, and say that the screens that exist will take the new look, which is work of its own.
- No screen exists yet: `new`. Start at step 1.

## Steps

1. Write the point of view in `docs/design/DESIGN.md`, from `templates/DESIGN.md`: who it is for, citing the frame; what the product must never look like; and references. The references are two or three things the owner likes and dislikes, each for one named quality. Take them from the facts of stage 2 when the owner handed some over. Ask only for what is missing, and propose candidates first. At least one reference comes from the subject's own world (its tools, paper forms, signs, instruments) and not from other software. A quality the owner has not named, or a reference they have not answered, is your reading: mark it as yours and ask at the pick.
2. In `6-surface.md`, write the one job of each screen in a sentence, and name the key screen: the first in the check's line "screens by must requirements".
3. Describe two or three directions in the Directions table. Any two must differ in layout idea, in typeface and in dominant colour. One layout in three palettes is one direction. Each names one bold element and keeps everything else quiet. In `Wrong for another product because`, finish the sentence for a named rival or a product in another field. If nothing would be wrong, discard the direction. Name only typefaces the product may serve to its users, and say in the Type cell where their files come from. A typeface that is only installed on this machine does not count.
4. Render each direction on the key screen, in the `default` state a person meets first, at the narrowest and the widest width the frame's limits and the requirements name, with the words and the data of `5-skeleton.md`. Use the `frontend-design` skill for the craft, with the point of view as its brief. It holds the current list of looks to avoid, so the record does not copy one. Use `mattpocock-skills:prototype` to build the variants, and look at each with the built-in `/run`. Fold none of them into the product's code: the build comes after the tokens. Save one screenshot of each direction at each width: the first screen, at the height of a device of that width.
5. Run the critic: [../critic.md](../critic.md), and write the date as `critiqued` in the front matter. Write what it returns as ISSUE rows, each beginning with the direction it is about. Revise a direction once for its issues of severity 3 or 4, and save the revised screenshots beside the first under new names. Keep both, because the later one is not always the better one. When an issue of severity 3 or 4 is the layout idea itself, do not revise: mark it `accepted`, and the direction falls. A fallen direction stays in the table and in front of the owner, and you do not recommend it.
6. Ask the owner to pick, showing the point of view, the screenshots in both versions and the issues. Recommend one and give the reason as requirement ids. The owner may pick the earlier version, mix two, or reject all; a rejection returns to step 3 once. Record the pick as a DECISION of type `direction`, `By` owner, which cites every issue of severity 3 or 4 that was accepted and not fixed, and write the chosen direction into `DESIGN.md`. Then mark each issue that is only about a direction they did not pick `accepted` with that reason. The open issues of the picked one are settled in the specification.
7. Write `docs/design/design.tokens.json` in the Design Tokens format 2025.10, where a colour is an object with `colorSpace` and `components`, and a size is an object with `value` and `unit`. For a new direction, take every value from the chosen render. Where the render holds values that differ by little, reduce them to a few steps first: the build follows the tokens, not the sketch. There is no starter file and no default value: a token exists because a specification uses it. For an inherited direction, add a token only when a specification needs one that is missing, and record it as a DECISION. The stylesheet takes its values from this file through a generated file, and no value is typed in two places. If the repository has no step that generates it, adding one is part of this work; the front-end playbook of the `setup` skill names a tool.
8. Write one SPEC row per element a state needs: the component, the rule, and the states it serves. Name the component as the product's component library lists it through its command line, or write `new` with the reason. Where the product has no library, name the HTML element. Refer to colour, type, space and radius by token name only. For an element that no render has shown, give the component and its tokens and no measure or position: the build settles those and amends the row.
9. List every pair of text and background the specifications use in the contrast table. `ui` is for a line or a shape that a person needs in order to find a control or read a state; a line that only decorates is not a pair. The check computes the ratios.

## Limits

- No token before the owner's pick. No screen beyond the key screen before the tokens.
- A rule in a SPEC that holds a raw colour or a pixel size the tokens could carry is rewritten to use the token.
- For an inherited direction the owner is not asked about the look. A wish to change it is new work with `direction: new`.

## Done when

- With `direction: new`: `DESIGN.md` has no empty heading, the Directions table has at least two rows that differ in all three columns, both screenshots of each revised direction exist, the front matter holds the date of the critique, and the pick is recorded.
- Every token is used by a SPEC or a contrast pair, and no SPEC holds a hex colour.
- The check in [SKILL.md](../SKILL.md#stages), with `--stage 6`, exits 0, which also means every state is cited by a SPEC and every pair meets its contrast ratio.

Then hand over to the full lane's size and build steps, as `SKILL.md` describes.
