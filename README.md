<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/banner-dark.svg">
  <img src="docs/assets/banner-light.svg" alt="Software factory: an engineering drawing of one change in exploded view, with request, plan, test, code and review as parts on one axis." width="100%">
</picture>

# Software factory

A Claude Code plugin that turns a request into a checked, reviewed pull request, with more steps for riskier changes.

[![Status of the verify workflow on main](https://github.com/HafidAmbardi/software-factory/actions/workflows/verify.yml/badge.svg?branch=main)](https://github.com/HafidAmbardi/software-factory/actions/workflows/verify.yml)
Version 0.8.0, a pre-release: unit-tested, and used on one product, whose first large run shaped this version. The [audit reports](docs/factory/audits/) say what was checked and what was not.

It is for people who already use Claude Code in a real repository. It is the wrong tool if you want an agent that merges its own work from the first day.

Three terms to know. A **lane** sets how many steps a change gets. A **risk path** is a file pattern whose changes always take the longest lane. `scripts/verify` runs your lint, types and tests, and its quick form skips the slow ones.

An illustrative session:

```text
you     Fix the typo "recieve" in the README.
claude  Lane: fast. One word changes, and the result is not in doubt.
        Quick verify passes. The review found nothing. Pull request #41 is open.

you     Keep people signed in for 30 days instead of 7.
claude  Lane: full. It is one line, but src/auth/ is a risk path.
        One question first: should open sessions keep their 7 days?
you     Yes.
claude  Built test-first. Full verify passes. Three reviewers ran: bugs, spec
        and standards, security. Pull request #42 waits for you to merge.
```

## Why

- **A typo skips the ceremony of a migration.** Each change takes one of four lanes, which sets how much process it gets. ([decision 0005](docs/adr/0005-route-requests-by-lane.md))
- **"Done" means the checks pass.** An agent that changed files keeps working while your quick checks fail, for at most two rounds. Then you are told. ([hook tests](tests/test_hooks.py))
- **You decide what merges.** At first, everything waits for you. Files under `auth/`, `billing/`, `migrations/` and `.github/` always do, and you add your own paths. To stop being asked, set `owner_approval` to `false`. ([decision 0011](docs/adr/0011-approval-by-risk.md), [0025](docs/adr/0025-the-owner-can-switch-approval-off.md))
- **The setup changes on evidence.** An improvement cycle tests at most one change, by a rule written beforehand. Its default verdict is no change. ([decision 0010](docs/adr/0010-measured-improvement-with-stop-rules.md))

> [!NOTE]
> [No eval run is recorded yet](docs/factory/evals/README.md), so nothing here shows that the factory beats Claude Code alone.

## Quick start

You need Claude Code 2.1.333 or newer, Python 3.9 or newer, git, and the GitHub CLI for the pull request steps. If you have only the desktop app, your terminal has no `claude` command, so [install the command line tool](https://code.claude.com/docs/en/setup#install-claude-code) first. The app's local sessions use the plugins you install with it. The scripts are tested on macOS and Linux.

1. **Install.** In a terminal:

   ```bash
   claude plugin install factory --marketplace HafidAmbardi/software-factory
   claude plugin install mattpocock-skills@software-factory
   ```

   The last line adds Matt Pocock's skills, which the lanes use to clarify requests, build test-first and debug. If you have them from Anthropic's marketplace, remove that copy first: `claude plugin uninstall mattpocock-skills@claude-plugins-official`.

2. **Set up.** Start Claude Code in your own repository and type:

   ```text
   /factory:setup
   ```

   Setup shows a plan and waits for your yes. Then it writes its files on a branch, runs your checks and lists what only you can do. One item on that list is to install [Betterleaks](https://github.com/betterleaks/betterleaks): setup adds a secret scan before every push, and without that program the push stops.

3. **Ask.** Say what you want in plain words:

   ```text
   The CSV export lost its header row last week. Please fix it.
   ```

   Before any work, the answer names the lane: `Lane: bug. The header row was there before last week.` If you disagree, name another lane.

### Just the designer

To use only the UI/UX designer on software you already have, skip setup. In a terminal, inside your project:

```bash
claude plugin install factory --marketplace HafidAmbardi/software-factory --scope local
claude plugin install mattpocock-skills@software-factory --scope local
claude plugin install frontend-design@claude-plugins-official --scope local
```

`--scope local` switches the plugins on for this project only. Then start Claude Code there and name what to design:

```text
/factory:design Redesign the checkout page so people can finish it on a phone
```

The result is a design record in `docs/design/`, and no product code until you ask for it. Start with one or two screens: a few take some hours, and the designer has not run on a real product yet.

Without setup the hooks do nothing, but Claude may still sort an ordinary code request into a lane. When you are not designing, switch the plugin off with `claude plugin disable factory@software-factory --scope local`, and on again with `enable`.

## How a request flows

A question is answered directly. A request that changes files goes to intake, which picks the lane.

| Lane | For | What happens | Checked by |
|---|---|---|---|
| **fast** | a small change with a clear result | the change, test first if behaviour changes | one reviewer, full verify |
| **bug** | something that worked and is now broken | a failing test, then the fix | one reviewer, full verify |
| **full** | new behaviour, a refactor, unclear requirements or a risk path | questions, a design check, a test-first build | two or three reviewers, full verify |
| **queue** | tickets that the sweep finds ready, or that you name | a worktree, a lane and a draft pull request per ticket | the checks of that lane |

Every lane ends the same way: a review runs for at most two rounds, the change is shown working in the running application, `scripts/verify` passes once, and a pull request opens with its evidence. The guard refuses the pull request while one of these is missing. You merge it, unless you set `owner_approval` to `false`. Once the factory has earned your trust, you can let GitHub merge low-risk changes by itself. The [GitHub playbook](plugins/factory/skills/setup/playbooks/git-github.md) says when and how.

```mermaid
flowchart LR
  accTitle: The path of one request
  accDescr: Intake sends a request that changes files to the fast, bug, full or queue lane. Every lane ends in a review, proof from the running application, the verify command and a pull request, which you merge.
  request([Your request]) --> intake{Intake}
  intake -- fast --> fast[Make the change]
  intake -- bug --> bug[Failing test, then the fix]
  intake -- full --> full[Questions, design check, tests first]
  intake -- queue --> queue[One worktree per ticket]
  fast --> review[Review]
  bug --> review
  full --> review
  queue --> review
  review --> proof[Walk through the app] --> verify[scripts/verify, once] --> pr[Pull request] --> you([You merge])
```

The [full diagram](docs/architecture.md#the-path-of-one-request) has every step, and the [glossary](GLOSSARY.md) defines the words.

**The design flow** is optional. It works as a UI/UX designer you call with a prompt, and when a change adds or reshapes a screen, the full lane asks once whether to run it. Seven stages take the prompt from the problem statement to a design system and a brief for the build, and write every diagram and document on the way, one page for each stage. Nothing is built until you ask, and an eighth stage then checks the built screens against their specification. Every item cites what it rests on, a script stops the flow when something rests on nothing, and an index page shows for every requirement what it rests on and what was built from it. You pick the look from two or three directions that differ. It is thorough and slow: a few screens take some hours, so skip it when you only want a change built. ([decisions 0019](docs/adr/0019-design-flow-inside-the-factory.md), [0020](docs/adr/0020-every-design-item-cites-its-ground.md) and [0023](docs/adr/0023-the-designer-writes-a-record-of-fixed-sections.md))

**The sweep** is not a lane. A script goes through the open issues and pull requests and gives each its next step from labels, permissions, checks and dates. Text by people without write access never reaches the model. A sweep changes no code, and nothing on GitHub until you allow it. On GitLab it only reports. ([decision 0018](docs/adr/0018-sweep-the-tracker-with-a-script.md))

## What you can type

Intake starts by itself. Only you can start setup, the design flow and the launch check. The audit and the improvement cycle also start on a plain request or on a schedule.

| You type | What happens |
|---|---|
| `/factory:setup` | Makes a repository ready. Run it once, then after each factory update. |
| `/factory:design` | The UI/UX designer: takes a prompt through seven checked stages of diagrams and documents, ends with a design system and a brief for the build, and checks the built screens in an eighth. The full lane offers it too. |
| `/factory:launch-check` | Checks legal pages, store rules, security and marketing pages before a launch. It is not legal advice. |
| `/factory:audit` | Reports what is stale or redundant in the setup, and applies nothing. |
| `/factory:improve` | Runs one improvement cycle and records the verdict. |
| "Go through our open issues and pull requests" | Runs a sweep and puts what needs you first. |

The marketplace also lists two optional upstream plugins, `pstack` and `security-audit`. The [toolbox](docs/toolbox.md) says what each is for.

## What it changes, and what it will not do

- **Files.** Setup adds `AGENTS.md`, `CLAUDE.md`, `CODING_STANDARDS.md`, `REVIEW.md`, `scripts/verify`, `scripts/pre-push` (a secret scan before each push), a CI workflow, a pull request template, `.factory/config.json`, `.claude/settings.json` and pages under `docs/`. It turns Claude's attribution lines off and never overwrites a file. ([every file](docs/reference.md#1-files-the-factory-reads-and-writes-in-a-product-repo))
- **Hooks.** Four run, only where `.factory/config.json` exists: a note at session start, a work-tree snapshot at each prompt, the guard before a shell command, and your quick checks when the agent stops.
- **Guard.** It blocks commands such as `terraform destroy`, and asks you before `git reset --hard`, a push to the default branch or a merge, unless `owner_approval` is `false`. A script or an alias gets past it. ([both lists](docs/reference.md#guard_bashpy-pretooluse-matcher-bash))
- **Left to you.** Unless `owner_approval` is `false`, the skills tell Claude to leave merging to you. They always leave closing issues and answering strangers to you, and tell Claude to ask before it installs a plugin or changes a GitHub setting. The guard enforces only the part about merges and pushes to the default branch.
- **Network and privacy.** The hooks make no network call of their own. The scripts reach GitHub, and GitLab when your repository is there. The metrics count prompts and tokens in your local Claude Code transcripts, and write the totals and the branch names to a file in your repository. The dependency audit that setup adds to CI sends the names of your packages to OSV.dev. There is no telemetry.
- **Settings, updates, removal.** Settings are in `.factory/config.json`. `claude plugin update factory@software-factory` updates the plugin, and `claude plugin uninstall factory@software-factory` removes it. The same works for `mattpocock-skills@software-factory`. The files that setup wrote stay, and so does the git hook `.git/hooks/pre-push`, until you delete them.

## Status and evidence

On 14 December 2026:

- **Checked.** Unit tests for the hooks and scripts, the repository checks and Claude Code's plugin validator run on every pull request. ([workflow](.github/workflows/verify.yml))
- **Measured.** The guard asks before all 16 tested ways to push to the default branch or merge. Before, it asked before none. Replaying 1,890 real shell commands, seven of them pushes, raised no needless question. ([experiment 0002](docs/factory/experiments/0002-guard-default-branch-and-merges.md))
- **Not done yet.** A live session with the plugin installed, an eval run, a launch check on a product, a design flow on a real product, a sweep on GitLab. ([first audit report](docs/factory/audits/2026-12-14.md), [decision 0021](docs/adr/0021-check-a-product-before-launch.md))

## Documentation

| If you want to know | Read |
|---|---|
| Why it is built this way | [Philosophy](docs/philosophy.md) |
| How the parts connect | [Architecture](docs/architecture.md) |
| What was decided, and why | [Decision records](docs/adr/README.md) |
| What each setting, hook and script does | [Reference](docs/reference.md) |
| Anything else | [Documentation map](docs/README.md) |

## Contributing and licence

Its owner maintains this repository. If something is unclear or broken, [open an issue](https://github.com/HafidAmbardi/software-factory/issues). Outside contributions are not accepted yet. Work on the factory itself starts with [AGENTS.md](AGENTS.md).

The licence is [MIT](LICENSE). The upstream plugins in the marketplace keep their own licences.
