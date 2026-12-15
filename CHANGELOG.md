# Changelog

What changed in the `factory` plugin and this repository, newest first. The reasons are in [docs/adr/](docs/adr/README.md). The tests behind each change the factory proposed to itself are in [docs/factory/experiments/](docs/factory/experiments/README.md).

## 0.4.0 (2026-12-15)

The design flow becomes a UI/UX designer. It has not been run in this shape: the unit tests pass and the worked example passes the check, and nothing else was tried.

### Changed

- **The designer writes every diagram and document, in order.** The owner asked to "overhaul the UI/UX process", because "it's necessary to generate every diagram and document it so it can be used as context for future sessions", and listed the steps: "from problem statement, to mind map, to system context, to problem tree, to stakeholder map, to current routine vs proposed routine, to how might we's, to user personas, to empathy map, to a day in the users calendar, as is to be, role and scope, evidence to feature trace", then use cases, activity diagrams, process models, data models, state machines, sequence diagrams, architecture, sitemap, screen flow, navigation rules, layout proposals with a decision matrix, screens, system states, tokens, an accessibility checklist, a validation plan and the gaps. The flow now has eight stages, and stages 1 to 7 write 39 named sections. Diagrams are Mermaid in the page. See decision 0023.
- **Each step builds on the one before.** The owner asked that "each step must be done in order sequentially so each part is built upon the previous steps". The check fails when a section is missing, stands out of order, or does not name the earlier items it rests on. The layout proposals and their decision matrix now come before the sitemap, which is the map of the proposal that won. That is the one place where the order differs from the owner's list.
- **A designer you call, and a record the factory builds from.** The owner wanted it "optional, and more so like a 'UI/UX designer' that can be called to run a prompt through the docs generation process that can be passed in as context for the software factory". `/factory:design <prompt>` now stops after stage 7 with the record and a brief for the build, and builds nothing. A build starts when the owner asks, reads the brief, and ends with stage 8. Later work on the product takes over what still holds with one line, `Same as:`.
- **A design system.** The owner asked for "the creation of a design system based on the discoveries and searching online references". Stage 6 starts with visual research on pages read in that session, and after the owner's pick it builds the tokens, the list of components and the list of packages in use. `docs/design/DESIGN.md` holds them with the principles.
- **Which skill or package, and when.** The owner found the process "very UX heavy but has minimal UI parts" and asked for "an instruction set that the harness can choose from for UI and skills and guide which and when is used", from a list of libraries and design skills. `skills/design/ui-toolbox.md` names one owner for each job, seven tools that are offered only when a condition holds, and seven that were left out, each with the reason. It installs nothing: the owner agrees to each.

## 0.3.0 (2026-12-14)

The design flow. An agent followed it once on an invented product, with the author answering as the owner: about three and a half hours for four screens, and the last stage was cut short and did not pass. It has not been run on a real product, and no eval case has run.

### New

- **Design flow.** `/factory:design` takes a new or reshaped screen through seven checked stages: frame, evidence, define, structure, skeleton, surface, QA. The owner asked "how I can integrate a UI UX flow into the process if I want to (optionally I can go straight into prompting for a feature to be changed without doing the UI/UX flow)" and wanted it "very strict as if it were a real UI UX person. Where every feature, decision, etc is based from a previously established step". Every item cites earlier items, and a script stops the flow when something rests on nothing. The frame and the requirements carry the date of the owner's yes. The owner also asked that "the documentation ... must be outputted step by step to make sure every feature is based on the UX process": each stage writes one page, and an index page shows for every requirement what it rests on and what was built from it. The owner also asked whether the interview or the design process comes first: the interview is used inside the flow, once about the problem and once about trade-offs. The full lane asks about the flow once and stays silent after a no. Nothing of it is loaded until it runs. See decisions 0019 and 0020.
- **A look that is chosen.** The owner found that an earlier template "still gives pretty bland UI results". In the design flow the owner picks the visual direction from two or three that truly differ, and a critic that sees only screenshots judges them first. The owner's list said "Have a point of view" and "Set adversarial agents to critique your designs". `frontend-design`, Anthropic's maintained plugin, owns the look. A product that already has a look keeps it unless the owner says otherwise.
- **Design during the build.** The owner noted that "a lot of the design skills should be used during development". The build makes every screen with the same skill that drew the direction, from the specification and the design tokens. A rule file loads when interface files are touched. Afterwards the critic looks at what was built, and each specification needs a screenshot or a test that shows it.
- **Setup: front end.** A playbook for repositories with a user interface, and a rule file of seven lines that loads only when UI files are touched. The owner gave long lists of interface advice and libraries, and said later: "I don't know if they should be included in the final repo", and "this repo should have the essentials and not cause bloat". So one check goes into every repository with pages, three more are offered when their condition holds, and the factory names no packages: five rules cover whatever an interface adds. Decision 0019 says what was left out and why.

### Fixed

- **Verify.** `scripts/verify` runs the test files of this repository side by side. The quick check had grown to about 120 seconds, which is the time limit of the stop hook. Run by hand, the hook then reported a failure where nothing was broken. On a machine with ten processors the check now takes about 40 seconds.
- **README.** The quick start says what to do if you have only the desktop app. The app brings no `claude` command to the terminal, so the first step failed.

### Removed

- **Repeated text.** The owner asked: "Can you make sure that everything isn't becoming too bloated, and there isn't a lot of redundancy", and "some are repository specific and can cause bloat instead". Text that stood in two places now stands in one, and the other place links to it: the plugin README, a stale row in the architecture table, a rule stated twice in the coding standards template, and two sentences in the setup playbooks. Two rules that only a repository with a database needs, the schema change rule and the restore drill, no longer go into every repository.

## 0.2.0 (2026-12-14)

The first release built with the factory's own workflow. It has not run in a live session, and no eval case has run.

### New

- **Sweep.** Ask for a sweep, and one report tells you for each open issue and pull request whether it needs you, an agent can build it, or it only waits. In a large tracker it looks at the 300 oldest. The owner asked for it: "this repo should also support scanning whichever repo this project is used on (in this case it's itself but could be other projects later on), but basically it can scan issues, comments, PRs, MRs, and handle each accordingly". A script reads the items with their comments and decides from labels, permissions, checks and dates. It shows the model no text that an account without write access wrote or edited. Out of the box it only reports; the `sweep.writes` setting allows labels, and then one comment on a trusted person's issue. Merging, closing and answering strangers stay with the owner. On GitLab it reports only. The Queue lane now builds the issues you name, or else those that the sweep finds ready, in place of every ticket with the label. A later comment by a person with write access holds a ticket back, and the `AGENTS_ENABLED` switch stops the lane. See decision 0018.
- **Launch check.** Type `/factory:launch-check` before a launch to check a product for legal pages, store rules, 24 known attacks and the basics of a marketing page. The report says whether to launch, what blocks it, what you decide and what needs a lawyer. It changes no product code and is not legal advice. The owner sent the lists "20 (pen-test level) ways a stranger hacks your vibecoded app", "10 Ways Your Vibecoded App Could Get Sued or Exploited" and "20 things to ask Claude so your site doesn't get sued", and asked to "analyze to see if it's already present in the software factory process and use your best judgement to replace anything, add on, or decide not to, also based on data and research". See decision 0021.
- **Security checks from setup.** Setup adds what a program can check from the same lists: a scan for secrets in the history and before each push, a scan of workflow files, a dependency audit, the Supabase lint for row level security, and security rules in Ruff and ESLint. `REVIEW.md` asks the reviewer for the rest. A push stops until Betterleaks is installed. Three of the scanners ran on this repository: two false alarms in tests, nothing else. The Supabase command and the lint rules have not run yet.
- **Scouting.** The audit looks for better tools for the jobs the factory has. The owner asked that it "also search online for any new skills that could be useful / replaces existing skills (have a list of principles or stuff that are searched for)". The ten principles are in `skills/audit/scout.md`. `docs/factory/watchlist.md` has a verdict on every tool in the owner's list, with its source. Scouting starts from a job, not from what is popular. That narrowing is the factory's choice. See decision 0017.
- **A budget for prompt text.** The audit measures the text that loads into every session, and reports what is over its limit and which skills read alike. The owner asked to "be very aware of preventing prompt bloating, so make sure unused skills etc aren't being added to the prompt needlessly, and we keep redundancy to an absolute minimum". The routing note is now printed once per session, so every prompt went from 293 added characters to 0. A repository with `"reminder": "prompt"` in its settings keeps the old way. See decision 0016.
- **Eval records.** The audit knows which skills were measured. `scripts/run_evals.py` runs the eval cases and keeps the result in `docs/factory/evals/`. The owner asked that audits be "balancing leanness and accuracy (and it's based on data)".
- **Command guard.** Claude Code asks you before a session pushes to the default branch or merges a pull request. Until now that was only a written rule. The guard asks about all 16 tested ways to do it, and replaying 1,890 real commands raised no needless question. A script or an alias still gets past it. An entry in `guard.allow` switches off every rule for a command, so the reference shows a narrow one. See [experiment 0002](docs/factory/experiments/0002-guard-default-branch-and-merges.md).
- **README.** Both README files are new. The owner asked: "I hope you make the readme very pretty, similar to other very popular and well documented open source repos".

### Changed

- **Source of the upstream skills.** `mattpocock-skills` installs from this repository's marketplace, at the same commit as before. Anthropic is cutting its own marketplace back to its own plugins. The files at that commit were read. If you have the copy from `claude-plugins-official`, uninstall it. See decision 0022.
- **Lanes.** The Full lane commits before each review, because two of its three reviewers read commits only and could pass a change they had not seen. It also stops the upstream review from starting itself again. The lanes now say what to do without a remote, and how to create `origin/HEAD`. Claude Code's security review does not start without it. In the Queue lane each ticket gets its own lane. Before, a ticket on a risk path could go through the fast one.
- **Attribution.** Claude adds no line to commits or pull requests, and no session link. The owner asked: "claude attribution should also be turned off in settings please". The setting is written as an object, because a Claude Code older than 2.1.281 rejects `"attribution": false` and then skips the whole file, deny rules included. An agent's pull request carries the label `agent`.
- **Owner requests.** A change the owner asks for in their own words skips the improvement loop, and the audit judges it afterwards. The factory chose this rule under the owner's "use your best judgement". See decision 0014.
- **Defect fixes.** A repair of a part that breaks its own contract, says something false or cannot be followed needs no experiment record, only the failure it repairs. The factory chose this rule. See decision 0015.
- **Risk paths.** In this repository every skill, eval case, test and script waits for the owner. In a product, so do `REVIEW.md`, the check scripts and the files that configure a scanner or a lint rule.
- **Review instructions.** The `REVIEW.md` template asks that a request sent twice takes effect once. "Idempotency keys" was on the owner's list.
- **GitHub playbook.** It says what to do when GitHub refuses rulesets, what to check before a repository is made public, and why stacked pull requests need merge commits. Runs from GitHub Actions on a personal plan are no longer called an open question.

### Fixed

- **Audit.** An agent that followed the skill word for word met steps that led nowhere. The audit now finds the Claude Code it runs in, follows up the last report's findings, reads up to the newest release, and says what each verdict leads to.
- **Eval cases.** Four cases counted a line that only the plugin prints, so they would always have shown a gain. They now judge the work.
- **Trust levels.** Level 1 now lets only pull requests of the fast lane merge by themselves. The playbook gave levels 1 and 2 the same set.
- **Metrics.** The metrics script reads pull requests again. It had asked GitHub for too many at once, so no drift alarm could fire. The first-pass CI rate now reads the first push. Before, it read the first commit, which has no result when several are pushed together.
- **Verify.** `scripts/verify` checks the manifests in CI and in the desktop app too. Before, it skipped them without a `claude` command on `PATH`.
- **Checks.** `check_repo.py` and the audit leave `.claude/worktrees/` alone, so another agent's unfinished branch does not fail this one.
- **Improvement loop.** A new finding lifts the loop's pause, as its rules always said. A cycle's change is reviewed like any other, and you merge it.
- **Scheduled runs.** Each prompt starts with the `AGENTS_ENABLED` switch. Until now only the sweep read it.

## 0.1.0 (2026-12-14)

First version.

- **Intake.** `factory:intake` routes a request that changes files to one of four lanes (fast, bug, full, queue) and runs it with upstream skills.
- **Setup.** `/factory:setup` detects a repository's stack, copies the factory files without overwriting anything, and follows playbooks for Python, TypeScript, GitHub, databases, scheduling and connectors.
- **Audit.** `factory:audit` compares the setup with Claude Code's release notes and each upstream's newest commit, and writes a dated report of what is stale, obsolete or redundant.
- **Improvement loop.** `factory:improve` runs one measured cycle with a default verdict of no change, and `collect_metrics.py` writes a metrics snapshot with drift alarms.
- **Hooks.** A routing note on each prompt, an overdue note at session start, a verify run before the agent stops, for changes made during the turn and for at most two blocks in a row, and a guard against destructive shell commands.
- **Toolbox.** `toolbox.json` lists every tool and the job it owns. `mattpocock-skills` is the backbone, from Anthropic's official marketplace. `pstack` and Cloudflare's `security-audit` are listed in this marketplace at reviewed commits.
- **Records.** Thirteen decision records, the documentation map, the philosophy and architecture pages, and the first audit report.
