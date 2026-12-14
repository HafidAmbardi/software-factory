# Stage 2: evidence

Collect what is known and separate it from what is believed. The owner is not asked anything in this stage, except once for an xlarge record.

## Builds on

The BRIEF rows and the material listed under "Handed over" in `1-frame.md`.

## Steps

1. Copy `templates/2-evidence.md` into the record.
2. Read the repository for what the work must live with: the screens and flows that exist, the component library and how its command line lists components, the design tokens, the data model, and `docs/design/DESIGN.md`. Where that file is missing, record the look the screens have now: their typefaces, their colours and where those are set. One FACT per thing found, class `repo`, with the file and line as its source.
3. Turn each handed-over item into FACT rows. Class `users` for the words or observed acts of real users, `data` for counted numbers, `owner` for what the owner reports. The source says where the owner can find it, not who said it: "a member, support message, March 2026".
4. Look up what is public and relevant: the platform's own guidelines, the accessibility criteria that apply, how two or three products solve the same task. Class `desk`, with the URL. Record what the source says, not a summary of a field.
5. If you reason about what users might do without a source, the row is class `synthetic` and its source is "model". Write at most three such rows; they exist to raise questions for step 6.
6. Write an ASSUME row for every belief the design would rest on and no FACT settles. The `Test` cell says who would be watched or what would be counted, and which result refutes the belief. `Status` starts as `open`.
7. One fact per row. A row that needs "and" is two rows.

## What not to write

A fact that no requirement could cite. Before keeping a row, name the BRIEF row it bears on. If there is none, delete it.

## Done when

- Every BRIEF row of kind `problem`, `people` or `limit` has at least one FACT or ASSUME that bears on it.
- No row of class `users` or `data` has a model as its source.
- Every ASSUME has a test that could fail.
- The check in [SKILL.md](../SKILL.md#stages), with `--stage 2`, exits 0.
