# Philosophy

Nine principles decide how the factory is built. Each one names the decision record that holds its evidence.

## 1. Machines check, people decide

A type checker, a linter, a test suite and CI decide whether a change is healthy. They are fast, they give the same answer twice, and an agent can run them without you. A person decides what to build and approves what carries real risk. Reading every line of every pull request is not on that list. It does not scale past a few changes a day, and it is not what makes a change safe.

In practice: `scripts/verify` is the definition of done, an agent that changed files is kept working while it fails, and a change to a risk path waits for you, unless you switched `owner_approval` off, at every trust level. At level 0, where you start, every change does. See [decision 0011](adr/0011-approval-by-risk.md).

## 2. Use maintained tools and write only glue

A skill with a maintainer keeps improving. A private copy starts ageing the day it is made. The factory installs upstream skills and writes only what none of them provides: routing, the sweep, setup, the audit, the improvement loop, the launch check, the design flow and four hooks. Third-party skills run with an agent's permissions, so each one is tied to one commit, and `toolbox.json` says what was read of it. See decisions [0003](adr/0003-depend-on-maintained-upstreams.md) and [0004](adr/0004-mattpocock-skills-as-backbone.md).

## 3. One job, one tool

Two tools that do the same job give two answers, cost context twice, and leave nobody sure which is in charge. `toolbox.json` names one owner for each job, and the build fails if a second tool claims it. The audit looks for jobs that a built-in feature has taken over, so that custom parts can be deleted. See [the toolbox](toolbox.md).

## 4. Keep the always-loaded context small

Everything in an instruction file is paid for on every request. The published tests found that longer context files raise cost without raising success. So a product repo gets one short root file, and detail lives where it loads only when needed: in skills, in path-scoped rules and in the docs. See [decision 0009](adr/0009-one-root-instruction-file.md).

## 5. Code that explains itself

Agents treat comments as facts. A wrong or stale comment misleads them more than a missing one, and agents like to add comments that restate the code. So most comments are deleted, and the reason moves into a name, a type or a test, which a machine keeps true. Five kinds of comment stay. See [decision 0007](adr/0007-comment-keep-list.md).

## 6. Measure first, and expect to change nothing

A setup that edits itself on every hunch drifts, grows and overfits. The factory changes itself only when there is evidence of a problem, one small change at a time, with the test and the rule for deciding written before the change is made. Most cycles end with "no change", and after three of those in a row the loop pauses itself. See [decision 0010](adr/0010-measured-improvement-with-stop-rules.md).

What you ask for is handled differently. An owner request skips the loop. It is built in its lane, with a decision record for a new job and an eval case for each skill it adds or changes, and then has to earn its place in the same audit as everything else. See [decision 0014](adr/0014-owner-requests-skip-the-loop.md). A part that is simply broken is fixed like any bug, with the failing test as its evidence ([decision 0015](adr/0015-defect-fixes-write-no-experiment-record.md)).

## 7. Keep dangerous things out of reach

Every published case of an agent destroying data had the same cause: the agent could reach a credential that could do the damage. Instructions did not stop any of them. So the protection is what an agent can reach: a local database, a throwaway branch, a read-only role. The command guard is a seatbelt on top. See [decision 0013](adr/0013-data-safety-by-reach.md).

## 8. Write it down once, where the work is

An agent run starts with no memory, and you should be able to point at any part of the factory and find out why it is there. Decisions, tests, audits and changes each leave one file in the repository, and each kind of record has one home. See [decision 0001](adr/0001-keep-records-in-the-repository.md) and [the documentation map](README.md).

## 9. Earn automation one step at a time

At the start, nothing merges without you. Low-risk changes may merge by themselves only after the numbers show the checks can be trusted, and taking that step is itself a recorded decision. Automatic triggers are added one at a time, with a week of results before the next. See decisions [0011](adr/0011-approval-by-risk.md) and [0012](adr/0012-schedule-with-session-start-fallback.md).
