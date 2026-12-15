---
status: accepted
date: 2026-12-14
---

# Check a product before launch with one skill that only the owner starts

The owner listed legal pages, consent, store rules, 24 ways an app gets attacked and the basics of a marketing page, and asked to "analyze to see if it's already present in the software factory process" and to "replace anything, add on, or decide not to, also based on data and research". Most of it was not present. It matters at one moment, before a launch, and not while a feature is built. So it is one skill, `/factory:launch-check`, that only the owner can start. Its description stays out of every other session, and each of its four lists is read only when its area applies to the product.

## Considered options

- Put the lists in the instruction file or in the reviewers' prompts: about a hundred lines that nearly every change would carry for nothing.
- One skill for each area: four entries for one moment, and the owner would have to know which to start.
- Leave it to a paid policy generator such as Termly or iubenda: it writes policy text from a questionnaire and supplies a cookie banner. It does not read the product's code, and neither one's terms promise that the product complies. The launch check names both as something the owner can choose.
- Build on the "App store compliance playbook" from the owner's list. The list gave no link; the project of that name is [mjmirza/app-store-compliance](https://github.com/mjmirza/app-store-compliance), a guide with a scanner. One person maintains it, it says itself that a clean scan is no approval, and its licence asks a royalty from companies above USD 20 million a year. The launch check reads the stores' own pages instead. The scanner was not tried, and an owner can run it by hand.
- One skill with a page for each area, read on demand (chosen).

## Where each part of the list went

- What a program can check on every change went into the setup playbooks: secrets, risky patterns in the linters, known holes in dependencies, and database rules.
- What a reviewer has to ask is a short block in `REVIEW.md`, which setup copies into a product repo. It points at OWASP ASVS 5.0 and does not repeat it.
- What belongs to a launch is in the launch check.
- What only the owner or a lawyer can settle is listed as a question, with the fact it rests on.

## Consequences

- The report opens with whether to launch and with the sentence that it is not legal advice. Then come what blocks the launch, what can wait, what the owner decides, what needs a lawyer and what was not checked. On a public repository the open security faults go to the owner and not into the report.
- Each of the 24 attack items is answered by reading the code. A lint that names an item sees only a part of it, so a clean lint is no pass, and a missing one is no excuse.
- The skill installs nothing. It changes no product code and opens a ticket only after the owner says yes.
- The rules were read on 14 December 2026 and will go out of date. Each has its source, and the report says when they were read. The scheduled audit does not read them again. After 90 days the launch check opens the source of a rule again before it reports a line that rests on it.
- The rules for the United States, the European Union, the United Kingdom and Germany were read, not those of every country. Health data and regulated payments were not researched, so they go straight to the list for a lawyer.
- One eval case covers it, and it has not been run: the owner starts the launch check in a folder with no product. A run is a `claude -p` session, where [a prompt can start such a skill](https://code.claude.com/docs/en/headless.md), but the page on `claude plugin eval` does not say so. The first run has to show it.

## Evidence

- All 24 attack items map to a known weakness class, and all but two (cache poisoning and look-alike Unicode names) to a requirement of ASVS 5.0. Level 1 alone leaves out 17 of them, so Level 2 is the one to name. <https://github.com/OWASP/ASVS/tree/v5.0.0_release>
- Nothing in the factory looked for secrets, vulnerable dependencies or row level security before this. The built-in security review runs only on a change that touches a risk path, and reads only the change.
- Tried on an invented shop with 17 planted faults and 6 things that only look like one. The first text, followed word for word, found 12 and wrongly flagged 3 of the 6. It missed the five worst holes, because a missing scanner ended the check. A fresh agent found all 17 with that text, but only by going beyond it, and flagged 1 of the 6. With the rewritten text another fresh agent found all 17 and flagged none of the 6, in 23 minutes and with about 326,000 tokens. That is one run on one small product, without any scanner. Three sentences of the text changed after it, and it was not repeated.
