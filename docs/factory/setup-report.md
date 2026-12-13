# Setup report

Setup was run on this repository on 2026-12-14, by hand from the steps in `plugins/factory/skills/setup/SKILL.md`, because the `factory` plugin was not installed in the session that did it. This repository was built as a factory repo, so most factory files already existed.

## Files

| Result | Files | Why |
|---|---|---|
| Created | `.github/pull_request_template.md` | It was missing, and the GitHub playbook expects every pull request to carry it. |
| Identical to the template | `.claude/settings.json`, `CLAUDE.md` | |
| Left alone | `.factory/config.json`, `.github/workflows/verify.yml`, `AGENTS.md`, `CODING_STANDARDS.md`, `docs/architecture.md`, `docs/factory/findings.md`, `scripts/verify` | Each is this repository's own, filled-in version of the template. |

## GitHub settings applied

- The repository is private.
- Merge commits are the only merge method, and a merged branch is deleted. Agents stack pull requests here, and a stack breaks under squash merging. The GitHub playbook has the reason.
- The seven factory labels exist: `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`, `agent`, `risk:high`.
- CI runs `scripts/verify` on every pull request and on every push to `main`.

## What only the owner can do

1. **Protect `main`.** GitHub refused the ruleset with HTTP 403, because a private repository on a personal Free plan cannot have one. Until that changes, nothing on the server stops a direct push to `main`. The choices are to make the repository public, to upgrade the account, or to accept it. After either of the first two, this creates the ruleset the playbook describes:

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

2. **Install the plugins.** `factory` from this marketplace and `mattpocock-skills` from the official one. Until then a session here follows the lanes by hand and does the upstream skills' steps with plain judgement.
3. **Trust the plugin folder for eval runs.** `claude plugin eval` asks once, and only a person may answer. No eval case has been run yet.
4. **Choose a licence.** The repository has none. The plugin validator reports it, and nobody else may use the code until one is chosen.
5. **Merge the pull requests.** `trust_level` is 0, so nothing merges without the owner. Merge a stack from the bottom up.

## First three tickets

1. Decide how `main` is protected (item 1 above).
2. Run the eval suite once and record the result in the next baseline record.
3. Review the `mattpocock-skills` pin, which the first audit found 61 commits behind.
