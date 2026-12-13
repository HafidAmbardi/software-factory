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

On a personal account, private repositories need GitHub Pro for rulesets and branch protection. On the Free plan GitHub answers the ruleset request with HTTP 403. Nothing on the server then stops a direct push to the default branch. What is left is the lane rules and the command guard, which asks a person before a session pushes to the default branch or merges a pull request, but is a seatbelt and not a replacement for the ruleset. Say so in the setup report and let the user choose: make the repository public, upgrade, or accept it. Going public is more than a pricing choice. Before it, check with the user that no commit in the history holds a secret, that the author email on the commits is one they are willing to show, and that agent work starts only from tickets a trusted account labelled. On a public repository anyone can write an issue or a comment, and that text is untrusted input. Merge queues need an organisation. Required reviewers on environments work only on public repositories for Free and Pro accounts, so gate a production deploy on a private repository with a manually started workflow instead.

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
| 1 | pull requests that touch no risk path, once checks pass | a decision record citing at least 20 merged agent pull requests, a first-pass CI rate of 80% or more, and no revert in 30 days |
| 2 | everything except risk paths | a decision record citing three months at level 1 with no revert traced to a missing check |

The thresholds are this factory's own starting values, not published standards. Auto-merge itself is GitHub's feature: enable it in the repository settings, and have a small workflow label a pull request `risk:high` when its changed files match `risk_paths`, so only unlabelled ones get `gh pr merge --auto` with the repository's merge method.

## Evidence that makes a change defensible later

Each pull request carries: the linked issue, the lane, the risk label, the verify output, the reviewers' results, and a rollback note. The pull request template asks for these. Check logs are kept 90 days by default; export them if you need longer. Change-control standards ask that a change is authorised, tested, approved and recorded. They do not say a person must read every line, but keep a person approving high-risk changes.

## Workflow hardening

Apply to every workflow file:

- `permissions` defaults to read; grant more per job.
- No workflow checks out or runs pull-request code under `pull_request_target`.
- No issue title, pull request title, body or branch name is interpolated into a shell step or a prompt.
- Agent jobs run only for owners and collaborators, never automatically for forks.
- Every action is pinned to a full commit SHA.
- Agent jobs get no deploy secrets.
- A repository variable named `AGENTS_ENABLED` gates every agent job, so one switch stops them all.

## Local git settings

- `.gitignore` covers `.env` and every local secrets file. If `detect_repo.py` reports a tracked `.env`, stop and tell the user: the secret must be rotated, not just untracked.
- Agent pull requests carry the `agent` label. The metrics script uses it to tell them apart. The settings template turns Claude's own attribution lines off (`"attribution": {"commit": "", "pr": "", "sessionUrl": false}`), so no `Co-Authored-By:` line is there to rely on. Keep the object form. A Claude Code older than 2.1.281 rejects `"attribution": false` and then skips the whole settings file, deny rules included.
