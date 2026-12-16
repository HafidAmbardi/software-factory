# Stage 2: evidence

Collect what is known, separate it from what is believed, and describe the people from it. The owner is not asked anything in this stage: stage 1 asked what they can hand over.

## Builds on

The BRIEF rows, the diagrams of the frame and the material listed under "Handed over" in `1-frame.md`.

## Steps

1. Copy `templates/2-evidence.md` into the record.
2. Read the repository for what the work must live with: the screens and flows that exist, the component library and how its command line lists components, the design tokens, the data model, and `docs/design/DESIGN.md`. Where that file is missing, record the look the screens have now: their typefaces, their colours and where those are set. One FACT per thing found, class `repo`, with the file and line as its source. Where the repository has none of them, one row says so, and its source is the file that shows it.
3. Turn each handed-over item into FACT rows. Class `users` for the words or observed acts of real users and `data` for counted numbers, both only when you read the material yourself. What the owner tells you about material you did not read, or says from memory, is class `owner`, and its source is the interview and its date. For the other classes the source says where the owner can find the item, not who said it: "a member, support message, March 2026". Do not write a BRIEF row again as a fact: a later row cites the BRIEF row itself.
4. Look up what is public and relevant: the platform's own guidelines, the accessibility criteria that apply, how two or three products solve the same task. Class `desk`, with the URL. Record what the source says, not a summary of a field. Read the page in this session. What you only remember is an ASSUME whose test is to read the source.
5. If you reason about what users might do without a source, the row is class `synthetic` and its source is "model". Write at most three such rows; they exist to raise questions for step 6.
6. Write an ASSUME row for every belief the design would rest on and no FACT settles, and for every "guess" of the frame's problem tree and stakeholder map. The `Test` cell says who would be watched or what would be counted, and which result refutes the belief. `Status` starts as `open`. When a later stage settles the belief, change the status and add to `Test` what settled it and when.
7. One fact per row. A row that needs "and" is two rows.
8. Personas: one for each kind of person in the `people` rows, the one the work serves first on top. Each attribute (role, goal, frustration, where and on what they use it) names the item it is known from. An attribute known from nothing is an ASSUME, and the cell says so. Give a persona a role as its name, never a person's name, and no quote unless a `users` fact holds the words.
9. Empathy map, for the first persona, from the same rows.
10. A day in the calendar: the first persona's day or week as a Mermaid `journey`, with the moments the problem touches. Scores are guesses until a `users` fact backs them. Keep each task and section label to 24 characters or fewer, because longer labels overlap when the diagram is drawn; the detail goes in a table under it. The check counts them.
11. Journey as-is and to-be: two `journey` diagrams over the same stages, and the table under them. The to-be column says what must be true, not how a screen does it.

## What not to write

A fact that no later stage could cite. Before keeping a row, find the BRIEF row it bears on. If there is none, delete it. The exception is what the owner likes or dislikes in other products: stage 6 builds on it.

## Done when

- For every BRIEF row of kind `problem` or `people` you can point to a FACT or an ASSUME that bears on it. Where no fact does, an ASSUME says what would have to be true. A limit is the owner's to set and needs none.
- No row of class `users` or `data` has a model as its source, and none repeats what somebody said about material you did not read.
- Every ASSUME has a test that could fail.
- Every persona attribute and every pain in the journey table names an item.
- The check in [SKILL.md](../SKILL.md#stages), with `--stage 2`, exits 0.
