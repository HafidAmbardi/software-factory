# Playbook: git and GitHub

The goal: machines decide whether a change is healthy, and a person approves only what carries real risk. Everything below needs owner rights on the repository, so propose each step and let the user run or confirm it.

## Branch rules

Create one ruleset for the default branch (`gh api repos/<owner>/<repo>/rulesets`):

- changes arrive by pull request;
- the `verify` check must pass;
- force pushes and branch deletion are blocked;
- nobody bypasses the rules, the owner included.

Required approvals stay at zero for a solo developer. GitHub does not let you approve your own pull request, so a required approval would block every change an agent opens under your account. At trust level 0, you merging the pull request is the approval.

To get a true second-party approval, agent pull requests must come from another identity: the Claude GitHub App in CI, or a machine account. Then add a `CODEOWNERS` file that names you for the paths in `risk_paths`, and require code-owner review in the ruleset. Test this on a scratch repository first; the combination of zero approvals and code-owner review on some paths has not been verified.

On a personal account, private repositories need GitHub Pro for rulesets and branch protection. On the Free plan GitHub answers the ruleset request with HTTP 403. Nothing on the server then stops a direct push to the default branch. What is left is the lane rules and the command guard, which asks a person before a session pushes to the default branch or merges a pull request (not when `owner_approval` is `false`), but is a seatbelt and not a replacement for the ruleset. Say so in the setup report and let the user choose: make the repository public, upgrade, or accept it. Going public is more than a pricing choice. Before it, check with the user that no commit in the history holds a secret, that the author email on the commits is one they are willing to show, and that agent work starts only from tickets a trusted account labelled. On a public repository anyone can write an issue or a comment, and that text is untrusted input. Merge queues need an organisation. Required reviewers on environments work only on public repositories for Free and Pro accounts, so gate a production deploy on a private repository with a manually started workflow instead.

## Merge method

Squash merging suits pull requests that each start from the default branch. It breaks stacked pull requests, where each branch is cut from the one before: once the lower pull request is squashed, the ones above it no longer share its commits, and they conflict on every file both touched. Where agents open stacked pull requests, allow merge commits, turn squash and rebase merging off, and turn on deletion of merged branches, so that GitHub points the next pull request at the default branch. Merge commits also keep the bug lane's failing-test commit visible on the default branch.

## Labels

Create these if they do not exist. The first five are the triage vocabulary the upstream skills use.

| Label | Meaning |
|---|---|
| `needs-triage` | arrived raw, not yet looked at |
| `needs-info` | waiting on the reporter |
| `ready-for-agent` | has acceptance criteria and a verify command; an agent may take it |
| `ready-for-human` | an agent tried and stopped, or the work needs a person |
| `wontfix` | closed on purpose |
| `agent` | pull request opened by an agent |
| `risk:high` | touches a path in `risk_paths` |

## Trust levels and auto-merge

`trust_level` in `.factory/config.json` says how much merges without you.

| Level | What merges without you | What it takes to get there |
|---|---|---|
| 0 | nothing | the starting point |
| 1 | pull requests of the fast lane, once checks pass | a decision record citing at least 20 merged agent pull requests, a first-pass CI rate of 80% or more, and no revert in 30 days |
| 2 | every pull request that touches no risk path, once checks pass | a decision record citing three months at level 1 with no revert traced to a missing check |

The thresholds are this factory's own starting values, not published standards. Auto-merge itself is GitHub's feature: enable it in the repository settings, and have a small workflow label a pull request `risk:high` when its changed files match `risk_paths`, so only unlabelled ones get `gh pr merge --auto` with the repository's merge method, and at level 1 only those whose description says `Lane: fast`. A change to the factory setup that you asked for waits for you at every level.

`owner_approval: false` switches the ladder off: an agent merges every pull request itself once the gate passes, risk paths included, and the guard asks nothing. A sweep still merges nothing. It is the owner's choice and needs no numbers. Never propose it.

## Evidence that makes a change defensible later

Each pull request carries: the linked issue, the lane, whether it touches a risk path, the verify output, the reviewers' results, and a rollback note. The pull request template asks for these. Check logs are kept 90 days by default; export them if you need longer. Change-control standards ask that a change is authorised, tested, approved and recorded. They do not say a person must read every line, but keep a person approving high-risk changes.

## Security checks

Four upstream tools, all free: osv-scanner is under Apache-2.0, the others under MIT.

| Tool and version | Finds | Runs in | Command | Network |
|---|---|---|---|---|
| [Betterleaks](https://github.com/betterleaks/betterleaks) 1.10.1 | secrets in the git history, except in the changes of a merge commit | a check of the full verify, and `scripts/pre-push` for new commits | `betterleaks git . --redact --ignore-gitleaks-allow --report-format json --report-path -` | none |
| [zizmor](https://docs.zizmor.sh/usage/) 1.33.1 | unsafe workflow files | a check of the full verify | `zizmor --offline --strict-collection --collect=workflows .` | none |
| [osv-scanner](https://google.github.io/osv-scanner/usage/) 2.7.1 | dependencies with a known vulnerability | a CI step | `osv-scanner scan -r .` | sends package names and versions to OSV.dev |
| [Supabase CLI](https://github.com/supabase/cli/blob/v3.6.0/apps/cli/docs/supabase/issues.md) 3.6.0 | tables and views without row level security | CI steps, on Supabase only | in [database.md](database.md) | reads the local database; the CLI sends usage data unless `DO_NOT_TRACK=1` is set |

A hit in the full verify fails the verify command, and so blocks the merge. The factory has run the first three only on its own small repository, where Betterleaks raised two false alarms, both invented passwords in tests. It has not run the Supabase command or the security lint rules in the stack playbooks. So the first run on a repository is a trial: drop a rule that is mostly noise there before the setup is committed, and say in the setup report which rules were kept. A clean run is not proof: each rule knows the simple cases, and `REVIEW.md` asks the reviewer for the rest.

- `scripts/pre-push` scans the commits that the remote you push to does not have yet. A hit stops the push, and so does a missing Betterleaks. Git does not clone hooks, so every run of `scripts/verify` puts this one in place, and each lane runs that before its push. It does not cover a push with `--no-verify`, a commit made on GitHub, or a clone where `scripts/verify` has not run or may not write to `.git/hooks`. On a branch from before setup, and in a push from outside the working folder, it says that nothing was scanned. In all these cases the scan in CI sees a secret first, after the push.
- A pre-push hook that is there already stays. Call `scripts/pre-push "$@"` from it with a copy of its standard input, which Git LFS reads too. Where a hook manager installs that hook, also delete the `--install` line in `scripts/verify`. If the user does not want Betterleaks on their machine, delete that line and the file.
- CI installs each tool in a step before Verify: the Linux file of its GitHub release, at the version above. Write the SHA-256 of that file into the step and check the download against it with `sha256sum -c`. `gh api repos/<owner>/<repo>/releases/tags/v<version> --jq '.assets[] | .name + " " + .digest'` prints the values. The checksum file of the release proves little, because osv-scanner and the Supabase CLI publish releases that can still be changed, that file included.
- Every other machine, the cloud environment included, needs Betterleaks to push and zizmor for the full verify command. Ask the user before installing them, and add the install commands to the Commands table in `AGENTS.md`.
- Set `fetch-depth: 0` on the checkout step. By default it fetches one commit, and the secret scan sees no more than that.
- Handle a real secret like a tracked `.env` file under Local git settings. Once it is rotated, put its `Fingerprint` from the report in `.betterleaksignore`. A false alarm goes there too, without the commit id in front, because a rebase or a squash merge changes that id. The file is a risk path, and `--ignore-gitleaks-allow` closes the other way out, a comment on the line itself. `--disable-rule <id>` drops a noisy rule. Confirm the file and the flags with `betterleaks --help` before using them.
- Never add `-v` to a Betterleaks command. Version 1 then prints the source line and masks only one secret on it. Version 2, which `brew install betterleaks` may bring one day, sends each key it finds to its provider to test it. The commands in these playbooks stop there with an error, because version 2 has dropped their flags.
- The dependency audit is a step of the `verify` job and not a line in `scripts/verify`, because its answer changes whenever an advisory is published. For its first week it only reports: give the step `continue-on-error: true`, put the end date in the setup report, and open a ticket to remove that line. From then on a hit blocks the merge. The command exits with 1 on a hit and with 128 when it finds no packages. An advisory that does not apply goes in [`osv-scanner.toml`](https://google.github.io/osv-scanner/configuration/) with a reason and an end date.
- In the repository settings, switch on Dependabot alerts and Dependabot security updates. They are [free on private repositories too](https://docs.github.com/en/code-security/getting-started/github-security-features). Dependabot opens the pull request with the fix; the audit stops a merge that goes ahead without it.

## Workflow hardening

Add the zizmor line as a check, with the input `.github/**`. It reports issue text, pull request text or a branch name that reaches a shell step, an action that is not pinned to a full commit SHA, and the triggers `pull_request_target`, `workflow_run` and `issue_comment`. An agent job that answers comments needs the last one. Mark that line `# zizmor: ignore[dangerous-triggers]` and add the reason.

That mark silences the rule for every trigger in the file. zizmor also passes whatever `permissions` a job lists for itself, and the list at the top of a file with one job. So apply all of these to every workflow file by hand:

- `permissions` defaults to read; grant more per job.
- No workflow checks out or runs pull-request code under `pull_request_target`.
- No issue title, pull request title, body or branch name is interpolated into a prompt.
- Agent jobs run only for owners and collaborators, never automatically for forks.
- Agent jobs get no deploy secrets.
- A repository variable named `AGENTS_ENABLED` gates every agent job, so one switch stops them all.

## Local git settings

- `.gitignore` covers `.env` and every local secrets file. If `detect_repo.py` reports a tracked `.env`, stop and tell the user: the secret must be rotated, not just untracked.
- Agent pull requests carry the `agent` label. The metrics script uses it to tell them apart. The settings template turns Claude's own attribution lines off (`"attribution": {"commit": "", "pr": "", "sessionUrl": false}`), so no `Co-Authored-By:` line is there to rely on. Keep the object form; the [reference](https://github.com/HafidAmbardi/software-factory/blob/main/docs/reference.md#1-files-the-factory-reads-and-writes-in-a-product-repo) says why.
