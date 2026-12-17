# Toolbox

Every tool the factory relies on, and the jobs each one does. One job has one owner: `scripts/check_repo.py` fails the build when two tools claim the same job.

The two tables are generated from [toolbox.json](../toolbox.json). Edit that file, then run `python3 scripts/gen_docs.py`.

## Tools and their jobs

<!-- generated:toolbox-tools:start -->
| Tool | Kind | What it is | Jobs |
|---|---|---|---|
| `mattpocock-skills` | upstream | Matt Pocock's engineering skills: the interview, spec, ticket, test-first build and two-axis review flow. | clarify, glossary-and-decision-records, spec, tickets, build-test-first, diagnose-bug, review-spec-and-standards, pull-request-body, session-retro, module-design, architecture-survey, plan-oversized-work, prototype, tracker-conventions |
| `pstack` | upstream | Lauren Tan's skills, Claude Code build: generates a per-repo skill that drives the real app, and sweeps comments. | real-app-verification-skill, comment-sweep |
| `security-audit` | upstream | Cloudflare's multi-agent security audit skill, for scheduled deep audits. | deep-security-audit |
| `betterleaks` | upstream | Scans the git history, the commits about to be pushed and a built bundle for secrets. | secret-scan |
| `zizmor` | upstream | Checks GitHub workflow files for unsafe patterns. | workflow-lint |
| `osv-scanner` | upstream | Google's check of dependencies against the known vulnerabilities in OSV.dev. | dependency-audit |
| `supabase-cli` | upstream | Supabase's command line. Its lint finds tables and views without row level security in the local database. | database-lint |
| `code-review` | built-in | Claude Code's built-in diff review for bugs, with effort levels. | review-bugs |
| `security-review` | built-in | Claude Code's built-in security review of the branch's changes. | review-security |
| `/run` | built-in | Claude Code's own way to start the app of a product repo. The launch check runs its page checks on that local copy, and the design flow takes its screenshots there. | start-the-app |
| `plugin-eval` | built-in | `claude plugin eval`: runs eval cases with and without a plugin and reports the difference. | skill-evals |
| `/steward` | built-in | Claude Code's own watch over one open pull request: failing checks, conflicts, review comments. The owner starts it in a session on the branch. | keep-pull-request-green |
| `scheduled tasks` | built-in | Claude Code's desktop and cloud schedules. | run-on-a-schedule |
| `skill-doctor` | built-in | `/skill-doctor`: per-skill context cost and recent use. | skill-usage-report |
| `doctor-prompt-audit` | built-in | `/doctor prompt-audit`: finds conflicting or outdated lines in instruction files. | instruction-audit |
| `auto-memory` | built-in | Claude Code's built-in memory of corrections, plus written rules. | remember-corrections |
| `built-in search` | built-in | Grep, glob, read and the Explore agent. | code-search |
| `language-server plugins` | built-in | Anthropic's official language-server plugins: exact definitions, references and type errors, one plugin per language. | code-navigation |
| `skill-creator` | built-in | Anthropic's plugin for writing a skill, testing whether its description triggers, and comparing versions. | skill-authoring |
| `frontend-design` | built-in | Anthropic's plugin for the look of a user interface and its words, maintained against the models' current defaults. For a repository with a user interface. | visual-direction, interface-copy |
| `factory:intake` | local | Picks a lane for each request and runs it. Sweeps the open issues and pull requests. | route, tracker-sweep |
| `factory:setup` | local | Makes a new or existing repository ready for agents. Its check runner runs each check once for each state of its inputs. | repo-setup, run-checks-once |
| `factory:audit` | local | Finds stale, obsolete and redundant parts of the setup. | staleness-audit |
| `factory:improve` | local | Runs one measured improvement cycle. | improvement-loop |
| `factory:design` | local | The UI/UX designer: takes a prompt through seven checked stages of diagrams and documents to a design system and a brief for the build, with a critic that sees only screenshots, and checks the built screens in an eighth. | design-flow, design-record-check, design-critique |
| `factory:launch-check` | local | Checks a product before a launch: legal pages, store rules, 24 attack items and the basics of a marketing page. Reports, and changes no product code. | launch-check |
| `factory hooks` | local | Routing note, overdue note, verify before stopping, guard against destructive commands, pushes to the default branch, merges, and pull requests that are not checked, reviewed and proven. | routing-note, overdue-note, verify-before-stop, destructive-command-guard, pull-request-gate |
<!-- generated:toolbox-tools:end -->

## Upstream versions

<!-- generated:toolbox-upstreams:start -->
| Upstream | Source | Version tracking | Reviewed pin | Licence | Required | Last reviewed |
|---|---|---|---|---|---|---|
| mattpocock-skills | mattpocock/skills | pinned | `49dd158` | MIT | yes | 2026-12-14 |
| pstack | cursor/plugins | pinned | `67f6abc` | MIT | no | 2026-12-13 |
| security-audit | cloudflare/security-audit-skill | pinned | `b76cf16` | MIT | no | 2026-12-13 |
| betterleaks | betterleaks/betterleaks | playbook | `39d5bdc` | MIT | no | 2026-12-14 |
| zizmor | zizmorcore/zizmor | playbook | `0af0be9` | MIT | no | 2026-12-14 |
| osv-scanner | google/osv-scanner | playbook | `02f96a4` | Apache-2.0 | no | 2026-12-14 |
| supabase-cli | supabase/cli | playbook | `24b49f2` | MIT | no | 2026-12-14 |
<!-- generated:toolbox-upstreams:end -->

"Version tracking" says who moves the version.

- `pinned`: this repository's marketplace file holds the commit. Only a reviewed pull request moves it, after the audit has read what changed.
- `playbook`: a [setup playbook](../plugins/factory/skills/setup/playbooks/git-github.md#security-checks) names the release, and the pin shown is the commit of that release. A product repository installs the tool itself and holds its hash.

## Deliberately not used

Ideas and kinds of tool that were decided against. Each row says what would change the answer. Single tools that were looked at, with their verdicts and the date to look again, are in the [watchlist](factory/watchlist.md).

| Tool or idea | Why it is left out | What would bring it in |
|---|---|---|
| A session-memory tool | In the one outside test found, typing the rule again did as well for about half the tokens. Claude Code's built-in memory and written rules cover the rest. | Recorded findings that built-in memory and written rules failed to prevent |
| A code-graph tool | In the one large test a graph cost less than plain search, in a codebase of about 400,000 lines, but was not clearly more accurate. It is one more index to keep fresh. | A repository past about 100,000 lines, or findings that show repeated multi-file regressions; then one tool, as an experiment |
| An instruction file in every directory | Nested files load unpredictably in Claude Code, and context files raise cost without raising success in the published tests. | A directory that truly differs: another toolchain, generated code, migrations, infrastructure |
| Custom reviewer agents | Three maintained reviewers already ask the three questions that matter. | A class of defect that all three miss, recorded at least twice |
| A reviewer from another model vendor | The owner's plan covers Claude models only. | A plan change |
| UI and UX skills | Deferred by the owner. | The owner's decision |
| A separate template repository | It would drift from the plugin and cannot update a project made from it. | Nothing foreseen |

The reasons and sources are in the decision records: [0003](adr/0003-depend-on-maintained-upstreams.md), [0006](adr/0006-three-maintained-reviewers.md), [0008](adr/0008-search-and-language-servers-first.md) and [0009](adr/0009-one-root-instruction-file.md).
