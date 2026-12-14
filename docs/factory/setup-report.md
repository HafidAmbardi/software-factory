# Setup report

Setup was run on this repository on 2026-12-14, by hand from the steps in `plugins/factory/skills/setup/SKILL.md`, because the `factory` plugin was not installed in the session that did it. This repository was built as a factory repo, so most factory files already existed.

## Files

| Result | Files | Why |
|---|---|---|
| Created | `.github/pull_request_template.md` | It was missing, and the GitHub playbook expects every pull request to carry it. |
| Changed | `.claude/settings.json` | The owner asked for Claude's attribution lines to be turned off. The settings template got the same block, so the two are identical again. |
| Identical to the template | `CLAUDE.md` | |
| Left alone | `.factory/config.json`, `.github/workflows/verify.yml`, `AGENTS.md`, `CODING_STANDARDS.md`, `docs/architecture.md`, `docs/factory/findings.md`, `scripts/verify` | Each is this repository's own, filled-in version of the template. The pull request that carries this report changed all of them except `docs/architecture.md`. Its description gives the reason for each, and none of those changes came from copying a template. |
| Not copied | `REVIEW.md` | The template came later. It asks about sign-in, access rules and calls that cost money, and this repository has none of them. Copy it when that changes. |
| Not copied | `scripts/pre-push` | The template came later. It needs Betterleaks on every machine that pushes. Here the secret scan runs in CI, after the push. |

## Baseline

The first audit report and experiment record 0001 already existed, so setup took no new baseline.

## GitHub settings applied

- The repository is private.
- Merge commits are the only merge method, and a merged branch is deleted. Agents open stacked pull requests here, and squash merging breaks them. The GitHub playbook has the reason.
- `origin/HEAD` is set in this clone. Claude Code's built-in reviews compare with it and stop without it, and a repository that was created here and then pushed does not have it.
- The seven factory labels exist: `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`, `agent`, `risk:high`.
- CI runs `scripts/verify` on every pull request and on every push to `main`. The same job scans the git history for secrets, the workflow files for unsafe patterns and the lock file for known vulnerabilities. Those three tools are not part of `scripts/verify`, which would then need them on every machine. Their first run on 2026-12-14 reported two secrets, both invented passwords in tests, and `.betterleaksignore` now names them. The workflow file and the nine packages of the lock file had no finding. The dependency audit blocks from the first day, without the playbook's trial week, because it has only that one lock file to read.

## What only the owner can do

1. **Protect `main`.** GitHub refused the ruleset with HTTP 403, because a private repository on a personal Free plan cannot have one. Until that changes, nothing on the server stops a direct push to `main`. The choices are to make the repository public, to upgrade the account, or to accept it. Before making it public, read the conditions in the GitHub playbook: the commits so far carry a personal email address, and it would become public with them. After either of the first two choices, this creates the ruleset the playbook describes:

   ```sh
   gh api repos/{owner}/{repo}/rulesets -X POST --input - <<'JSON'
   {
     "name": "main",
     "target": "branch",
     "enforcement": "active",
     "conditions": {"ref_name": {"include": ["~DEFAULT_BRANCH"], "exclude": []}},
     "bypass_actors": [],
     "rules": [
       {"type": "deletion"},
       {"type": "non_fast_forward"},
       {"type": "pull_request", "parameters": {
         "required_approving_review_count": 0,
         "dismiss_stale_reviews_on_push": false,
         "require_code_owner_review": false,
         "require_last_push_approval": false,
         "required_review_thread_resolution": false
       }},
       {"type": "required_status_checks", "parameters": {
         "strict_required_status_checks_policy": false,
         "required_status_checks": [{"context": "verify", "integration_id": 15368}]
       }}
     ]
   }
   JSON
   ```

2. **Install the plugins.** `factory` and `mattpocock-skills`, both from this repository's marketplace; the [README](../../README.md#quick-start) has the two commands. Until then a session here follows the lanes by hand and does the upstream skills' steps with plain judgement.
3. **Run the upstream setup command.** After the install, type `/mattpocock-skills:setup-matt-pocock-skills`. Its author lets only the user start it. It sets the issue tracker, the triage labels and the layout of the domain docs.
4. **Trust the plugin folder for eval runs.** `claude plugin eval` asks once, and only a person may answer. No eval case has been run yet.
5. **Choose a licence.** The repository has none. The plugin validator reports it, and nobody else may use the code until one is chosen.
6. **Merge the pull requests.** `trust_level` is 0, so nothing merges without the owner. Merge stacked pull requests from the bottom up.
7. **Schedule the audit and the improvement cycle.** Nothing is scheduled. The scheduling playbook lists the choices, and a scheduled task in the desktop app is the simplest. Until then the note at session start says when an audit (every 30 days) or an improvement cycle (every 14 days) is overdue, and that note needs the plugin installed.
8. **Secrets and the cloud environment.** None is needed today: CI uses no secret, and no agent runs in the cloud. An agent job in CI or a scheduled task in the cloud would need a token that only the owner can create and store.

## First three tickets

1. Decide how `main` is protected (item 1 above).
2. Run the eval cases once and record the result where the audit can read it.
3. Compare Claude Code's own `/run` with `pstack` for trying a change in the running app, on one product repository ([second audit](audits/2026-12-14b.md), finding 8).
