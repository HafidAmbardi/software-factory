---
status: accepted
date: 2026-12-14
---

# Check a product before launch with one skill that only the owner starts

The owner listed legal pages, consent, store rules, 24 ways an app gets attacked and the basics of a marketing page, and asked to "analyze to see if it's already present in the software factory process" and to "replace anything, add on, or decide not to, also based on data and research". Most of it was not present. It matters at one moment, before a release, and not while a feature is built. So it is one skill, `/factory:launch-check`, that only the owner can start. Its description stays out of every other session, and each of its four lists is read only when its area applies to the product.

## Considered options

- Put the lists in the instruction file or in the reviewers' prompts: about a hundred lines that nearly every change would carry for nothing.
- One skill for each area: four entries for one moment, and the owner would have to know which to start.
- Leave it to a paid policy generator such as Termly or iubenda: it writes policy text from a questionnaire and supplies a cookie banner. It does not read the product's code and does not make the product comply, and its own terms say so. The launch check names both as something the owner can choose.
- One skill with a page for each area, read on demand (chosen).

## Where each part of the list went

- What a program can check on every change went into the setup playbooks: secrets, risky patterns in the linters, known holes in dependencies, database rules, and how the interface is built.
- What a reviewer has to ask is a short block in `REVIEW.md`, which setup copies into a product repo. It points at OWASP ASVS 5.0 and does not repeat it.
- What belongs to a release is in the launch check.
- What only the owner or a lawyer can settle is listed as a question, with the fact it rests on.

## Consequences

- The report has three lists: checked by machine, for the owner to decide, needs a lawyer. It begins with the sentence that it is not legal advice.
- The skill runs other people's tools and installs none. It changes no product code and opens a ticket only after the owner says yes.
- The rules were read on 14 December 2026 and will go out of date. Each has its source, and the report says when they were read. The scheduled audit does not read them again, so a launch long after that date needs a fresh look at the sources.
- The rules for the United States, the European Union, the United Kingdom and Germany were read, not those of every country. Health data and regulated payments were not researched, so they go straight to the list for a lawyer.
- No eval case covers it. How to test a skill that only the user can start is not documented for `claude plugin eval`, so the audit lists it as unmeasured.

## Evidence

- All 24 attack items map to a known weakness class, and all but two (cache poisoning and look-alike Unicode names) to a requirement of ASVS 5.0. Level 1 alone leaves out 17 of them, so Level 2 is the one to name. <https://github.com/OWASP/ASVS/tree/v5.0.0_release>
- Nothing in the factory looked for secrets, vulnerable dependencies or row level security before this. The built-in security review runs only on a change that touches a risk path, and reads only the change.
- Not tested: the skill has not been run on a product, and none of the scanners has been run by the factory.
