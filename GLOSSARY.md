# Software factory

The words this repository uses for its own parts. Skills, docs and code use these words and avoid the alternatives listed.

## Language

### The parts

**Factory**:
The `factory` plugin, the **Upstream** tools it relies on, and the records in this repository, taken together.
_Avoid_: harness, framework, system

**Factory repo**:
This repository, where the **Factory** is built and its records are kept.
_Avoid_: template repo, plugin repo

**Product repo**:
A repository in which **Setup** has been run. The **Factory repo** is also one.
_Avoid_: target repo, consuming repo, project

**Toolbox**:
The list of every tool the **Factory** relies on and the **Job** each one does, kept in `toolbox.json`.
_Avoid_: stack, dependency list

**Job**:
One thing the **Factory** needs done. Exactly one tool in the **Toolbox** owns it.
_Avoid_: capability, feature

**Upstream**:
A tool that someone else maintains and that the **Factory** installs instead of copying.
_Avoid_: vendor, third party, dependency

**Pin**:
The exact commit of an **Upstream** that was last reviewed.
_Avoid_: version lock

### Doing work

**Check**:
One command in `.factory/checks.json`, with the files it reads. It runs once for each state of those files.
_Avoid_: step, job, task

**Proof**:
Pictures or output of the running application that show a change working, with a page that says what was done and seen.
_Avoid_: demo, evidence pack

**Gate**:
The command that the guard runs before a pull request opens. It is closed while a **Check**, the review or the **Proof** is missing.
_Avoid_: blocker, checkpoint

**Intake**:
The step that reads a request, picks a **Lane** and runs it.
_Avoid_: router, dispatcher, triage

**Lane**:
One of four fixed routes a request takes: fast, bug, full or queue. The lane sets how much ceremony a change gets.
_Avoid_: mode, track, pipeline

**Setup**:
The one-time step that makes a repository a **Product repo**.
_Avoid_: bootstrap, init, onboarding

**Verify command**:
The single command, `scripts/verify`, that says whether a repository is healthy. It has a quick form and a full form.
_Avoid_: checks script, CI script

**Gate**:
A check that a machine runs and that blocks a change when it fails.
_Avoid_: guardrail, quality check

**Risk path**:
A file pattern whose changes always take the full **Lane** and always need the owner's approval.
_Avoid_: sensitive file, critical path

**Protected path**:
A file pattern an agent must never edit to make a **Gate** pass.
_Avoid_: locked file

**Trust level**:
A number from 0 to 2 that says how much may merge without the owner. It rises only through a **Decision record** that cites metrics.
_Avoid_: autonomy level

**Stacked pull requests**:
Pull requests whose branches are each cut from the one before, so they merge in order from the bottom up.
_Avoid_: stack, chain, train

### Designing a screen

**Design flow**:
The work of the UI/UX designer: seven checked stages that take a prompt from the problem statement to a design system and a brief for the build, and an eighth that checks the built screens. The `design` skill runs it, and only when the owner wants it. Its result is a design record, which a build in the full **Lane** reads as its context.
_Avoid_: design track, design lane, design pipeline, UX process

**Design record**:
The folder `docs/design/<slug>/` in a **Product repo**, with one page for each stage of the **Design flow** and an index. Every item in it has an id and cites the earlier items it rests on.
_Avoid_: design doc, design spec, design log

**Visual direction**:
The look the owner picked for a product: its layout idea, its typefaces and what each colour means. It is kept in `docs/design/DESIGN.md` and `docs/design/design.tokens.json`.
_Avoid_: theme, style guide, look and feel, aesthetic

**Critic**:
A subagent in a fresh context that sees only rendered screenshots, the job of each screen and the product's point of view, and returns at most seven **Design issues**.
_Avoid_: design reviewer, judge, evaluator

**Design issue**:
A flaw that the inspection of the skeleton or the **Critic** found in a design. It is an `ISSUE` row in the **Design record**, with a severity from 0 to 4.
_Avoid_: finding (that is a line in the factory's inbox), bug, defect
### Before a launch

**Launch check**:
A look at a **Product repo** before a launch: legal pages, store rules, attacks and the basics of a marketing page. The owner starts it, and it ends in a report that says whether to launch and what blocks it.
_Avoid_: compliance audit, pre-flight, go-live review

### Keeping the factory honest

**Finding**:
One written observation of something that went wrong during work.
_Avoid_: issue, lesson, learning

**Audit**:
A periodic check of the **Factory** against new Claude Code releases and new **Upstream** versions. It reports and proposes; it changes nothing.
_Avoid_: health check, review

**Sweep**:
One pass over a repository's open issues and pull requests that gives each its next step, or says what it waits for. A script decides, and text from people without write access stays out of it.
_Avoid_: triage (the upstream skill that only the owner starts, and that reads anybody's text), tracker scan

**Scouting**:
The step of an **Audit** that looks for a better owner for a **Job**. It starts from the **Watchlist** and from a few quiet sources, never from what is popular.
_Avoid_: tool discovery, research sweep

**Watchlist**:
One line for every tool that was looked at for a **Job**, with the verdict, the reason and the date to look again.
_Avoid_: backlog, wishlist, radar

**Improvement cycle**:
One run of the loop that tests at most one change to the **Factory** against evidence. Its default verdict is no change.
_Avoid_: optimisation run, self-improvement pass

**Experiment record**:
The file an **Improvement cycle** leaves behind, whatever its verdict.
_Avoid_: test log, trial

**Owner request**:
A change to the **Factory** that the owner asked for in their own words. It needs no **Experiment record**. The pull request and the changelog entry quote the words, and the **Audit** judges the result afterwards.
_Avoid_: capability, feature request

**Defect fix**:
The repair of a part of the **Factory** that breaks its own contract, states something false or cannot be followed as written. It needs no **Experiment record**, and it leaves what the part is meant to do unchanged.
_Avoid_: hotfix, patch, improvement

**Release**:
A version of the **Factory**: the pull request that bumps the plugin's version and moves the unreleased changelog entries under it.
_Avoid_: upgrade, rollout

**Metrics snapshot**:
A dated file of delivery numbers for the last 30 days.
_Avoid_: report, dashboard

**Drift alarm**:
A signal from a **Metrics snapshot** that delivery got worse. It prompts an **Improvement cycle**; it does not prove what caused the change.
_Avoid_: alert, regression

**Fingerprint**:
A hash of the instruction files, skills and hooks. Two **Metrics snapshots** with the same fingerprint were taken under the same setup.
_Avoid_: config version

**Decision record**:
A short file in `docs/adr/` that states one decision and its reason.
_Avoid_: design doc, RFC
