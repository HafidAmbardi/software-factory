---
name: launch-check
description: Check a product before launch against legal pages, store rules, 24 attack items and marketing-page basics. Changes no product code, and writes a dated report that says whether to launch, what blocks it, what the owner decides and what needs a lawyer.
disable-model-invocation: true
---

# Launch check

Run by hand before a launch, from the product repo's root. The launch check installs nothing, changes no product code and writes one file, `docs/factory/launch/YYYY-MM-DD.md`.

It is not legal advice. The rules in the reference files were read on 14 December 2026, and several were changing on that date.

## 1. Detect what the product is

If the folder holds no product, tell the owner so, add that this is not legal advice and that nothing was changed, and stop. Report no finding.

Read the repository: manifests, routes, templates, Xcode and Gradle files, migrations, environment examples and infrastructure code. Decide for each signal whether it is present, absent or unknown, and name the file that shows it:

- a web front end with or without public marketing pages, an iOS or Android app;
- accounts and sign-in, payments or subscriptions, a database (Supabase in particular);
- trackers: analytics, ads, embeds, remote fonts or script hosts;
- sending of email or text messages, calls to paid APIs, user content, an AI chat;
- users in the EU, the UK, California, Illinois or Germany.

Ask the owner only what the files cannot answer, at most five questions in one message. The usual ones: where the users are; whether the product is aimed at children or likely used by them; whether the business is under the size thresholds in [legal.md](legal.md); whether it sells to consumers; and whether a production address may be checked.

Done when each area below is marked applies, does not apply, or unknown, with its evidence. Read a reference file only when its area applies.

| Area | Applies when | Read |
|---|---|---|
| Legal pages, consumer rules, cookies, accessibility, names | any web front end or mobile app, or anything that sends messages | [legal.md](legal.md) |
| Store rules | an iOS or Android app | [stores.md](stores.md) |
| Security | always | [security.md](security.md) |
| Marketing page | public web pages | [page.md](page.md) |

## 2. Run the machine checks

Answer every check that the reference files list for the areas that apply, by reading the code or opening the page. A tool shortens that work and its result is one input. Where a tool is missing, answer the check without it. Run:

- the product's own verify command, full form;
- the pinned `security-audit` skill from this marketplace and the built-in `/security-review`, as [security.md](security.md) says;
- the scanners that [security.md](security.md) and [legal.md](legal.md) name, only where the product repo already has them configured;
- searches of the repository for the signals each reference file names.

A running site is checked through the built-in `/run` where the product can be started locally. Make no request to a production site unless the owner gave the address and said to check it. A rate-limit burst only ever targets the owner's own local or staging copy, with the provider stubbed or in its test mode, never with live keys.

When the rules were read more than 90 days ago, open the source of a rule again before you report a line that rests on it. If it does not open, the line says so.

Done when every check in every area that applies is `pass`, `fail` or `not run`. A `pass` or `fail` names its evidence: the command, the file and line, or the request. `not run` is for what neither the code nor a local copy can show, and names the reason.

## 3. Collect what only the owner or a lawyer can decide

Copy the owner questions of each area that applies, filled with the facts found in step 2. Copy the lawyer questions the same way.

Check the stop signs in [legal.md](legal.md): a product aimed at children, biometric or health data, marketing texts or calls, or payments in a regulated field. A stop sign found or left unknown goes under "needs a lawyer" with the files that show it.

Done when every owner and lawyer question names the fact it rests on.

## 4. Write the report

Write `docs/factory/launch/YYYY-MM-DD.md` with today's date. If the file exists, add a suffix rather than replace it.

- First line: whether to launch, in one sentence, then `This is not legal advice.` The answer is "not yet" while anything blocks or a stop sign is open.
- `## Blocks the launch`: each `fail` that exposes data, accounts or money, breaks a law or a store rule, or keeps people from finding or using the product. Worst first.
- `## Can wait`: every other `fail`.
- `## For the owner to decide`: one line per question, and one line for all missing tools.
- `## Needs a lawyer`: the stop signs first, then one line per question.
- `## Not checked`: each `not run` with its reason.
- `## Checked`: the commit, the areas that applied and why, the date the rules were read, then one line per `pass`.

One fault is one line, however many checks it fails. The line stands alone as a ticket title: what is wrong, where, and each rule it breaks.

If the repository has a remote that is public, or one you cannot tell about, open security faults stay out of the file and out of tickets, where strangers would read them. Give them to the owner directly and offer a draft [security advisory](https://docs.github.com/en/code-security/concepts/vulnerability-reporting-and-management/repository-security-advisories), which is private until published, or on GitLab a [confidential issue](https://docs.gitlab.com/user/project/issues/confidential_issues/). The file says only that the owner has them.

Done when the file exists and every line in it points at evidence or a source.

## 5. Hand over

Tell the owner whether to launch, what blocks it, every stop sign found, how many lines the other lists have, and where the report is.

Offer to open one ticket per fault in the issue tracker the repository uses. Open none until the owner says yes. A fix is a separate request that starts at `factory:intake`.
