# Stage 8: QA

After the build: show that what was specified is what was built, and look at it once more with fresh eyes.

## Builds on

SPEC rows and the built product. The lane's verify step has passed; accessibility scans, performance and behaviour tests belong to the verify command and are not repeated here.

## Steps

1. Copy `templates/8-qa.md` into the record.
2. Run the product on seed or invented data with the built-in `/run` and reach every state in `5-skeleton.md`. Where the repository has a `verify-*` skill of its own, drive the product with that. Save the screenshots: the `default` state of every screen at the narrowest and the widest width the frame's limits and the requirements name, and every other state at one width, unless a test of the repository already shows that state. Put each `default` screenshot side by side with a screenshot of the screen's mockup page in `mockups/` at the same width, in one image or one row of the page, so a difference shows at a glance.
3. Write at least one CHECK row per SPEC, and one per row of the accessibility checklist in `6-surface.md`, citing a SPEC the row applies to. `Check` says what was compared. `Evidence` starts with the path of the screenshot or the test that shows it. `Result` is `pass`, `fail` or `not-run`. Compare what a look can tell with the rule in the SPEC and with the mockup page beside it: the words, their order, the form, the colour, and which of two sizes is the larger. Say in `Check` what you compared. Do not mark a row `pass` from the code alone.
4. A `fail` goes back to the build, not to the specification, unless the build showed the specification to be wrong. Then amend `6-surface.md` first.
5. Run the critic on the `default` state of each screen at both widths, the key screen first and eight screenshots at most: [../critic.md](../critic.md). Write the date as `critiqued` in the front matter. Write what it returns as ISSUE rows; an ISSUE may cite the CHECK whose screenshot shows it. Fix severity 3 and 4 once, take new screenshots under new names, and keep the earlier ones.
6. Where the product's repository runs a design review tool that [../ui-toolbox.md](../ui-toolbox.md) names for this stage, run it on the built screens and write what it reports as ISSUE rows.
7. If the product could only be run on real data, replace every detail of a real person in the page with an invented one before the screenshot is taken. A state that cannot be shown without such a detail gets no screenshot, and a test shows it instead.
8. Write the record's index once more, as `SKILL.md` describes. Put in the pull request body: a link to the index, the screenshots of the `default` state of each screen at both widths, every ISSUE marked `accepted`, and the validation plan of `7-handoff.md`.

## Limits

- A CHECK whose evidence is a screenshot taken before the last change to that screen is `not-run`.
- One critic round. A second round is the owner's call after seeing the pull request.

## Done when

- Every state has a screenshot or a test that shows it, every screen has its `default` state at both widths, and each `Evidence` path exists.
- No CHECK is `fail` or `not-run`.
- The check in [SKILL.md](../SKILL.md#stages), with `--stage 8`, exits 0, which also means every SPEC is cited by a CHECK.

Then hand over to the full lane's review step, as `SKILL.md` describes.
