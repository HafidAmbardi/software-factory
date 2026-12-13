# Findings

Things that went wrong while working in this repository: a bug that a check should have caught, a correction you had to give an agent, a review that needed extra rounds. One line each.

The improvement cycle (`/factory:improve`) reads this file. It acts on a cause only when the cause shows up at least twice, so write a finding down even when it looks like a one-off.

Format: `- YYYY-MM-DD | area | what happened | where it happened`

## Open

- 2026-12-14 | review | the first draft of the owner-request rule contradicted `CODING_STANDARDS.md`, used a word on the glossary's avoid list and clashed with decision 0008; reviewers found all three, no check compares a new rule with the standing ones | pull request #1
- 2026-12-14 | review | the second review round of the owner-request rule found five more places where standing text disagreed with it (who merges, a step described as existing, the pause, decision 0001, the endings of a handled finding); the round limit was reached, so the fixes went in without a third round | pull request #1
- 2026-12-14 | risk paths | the reference, the rules of the loop and the decision records are not risk paths, so above trust level 0 a change to them could merge without the owner; a reviewer of pull request #2 noted it | .factory/config.json
- 2026-12-14 | review | the second review round of pull request #2 found five more gaps (a bare command name that cannot run, two sentences that still stated the old rule, a promise nothing tracked, a wrong count in the setup report, tests missing from the risk paths); the round limit was reached, so the fixes went in without a third round | pull request #2

## Handled

- 2026-12-14 | github setup | GitHub refused the branch ruleset with HTTP 403, because a private repository on a personal Free plan cannot have one; nothing on the server stops a direct push to main | docs/factory/setup-report.md -> experiment 0002
- 2026-12-14 | guard | nothing stops a session from pushing to the default branch or merging its own pull request: the bash guard denies only force pushes, and the server has no ruleset; a reviewer of pull request #2 found it | plugins/factory/hooks/guard_bash.py -> experiment 0002
- 2026-12-14 | metrics | the metrics script never read a pull request: GitHub refuses a list that asks for the commits of 50 or more at once, and the only sign was a note beside a null block, so no drift alarm could fire; found by taking a snapshot for an improvement cycle, the tests' stand-in for `gh` did not know the limit | plugins/factory/skills/improve/scripts/collect_metrics.py -> pull request #3
- 2026-12-14 | improvement loop | a paused loop stops in step 1 of the improve skill unless a drift alarm fires, so it would never read a new finding or an audit verdict, although rule 9 says a new finding lifts the pause; two reviewers of pull request #1 found it, no check covers it | plugins/factory/skills/improve/SKILL.md step 1 -> pull request #3
- 2026-12-14 | audit | eval results are not tracked, so the audit cannot tell a measured skill from an unmeasured one and has nothing to judge a new skill by; three reviewers of pull request #1 found it | plugins/factory/skills/audit/SKILL.md step 4 -> pull request #3
- 2026-12-14 | audit | decision 0015 relies on the audit to count defect fixes and read what they changed, and the audit has no such step yet; a reviewer of pull request #2 found it | plugins/factory/skills/audit/SKILL.md -> pull request #3
- 2026-12-14 | checks | `check_repo.py` and the audit walked into `.claude/worktrees/`, so another agent's half-written branch failed this branch's verify; seen while five builders worked at once, no test covered it | scripts/check_repo.py, plugins/factory/skills/audit/scripts/audit_facts.py -> pull request #3
- 2026-12-14 | ci | CI installed Claude Code with no hash check, and the binary worked only because of an install script that npm on the runner already reports as not approved; two reviewers of pull request #2 found it | .github/workflows/verify.yml -> pull request #2
- 2026-12-14 | review | pull request #2 fixed three defects in the setup with no experiment record, and no rule said a defect fix may arrive without one; a reviewer found it | docs/adr/0015-defect-fixes-write-no-experiment-record.md -> pull request #2
- 2026-12-14 | setup | the first setup report called the settings file identical to its template although setup had changed both, and it left out the schedule, the secrets and the upstream setup command that the setup skill asks for; a reviewer found it | docs/factory/setup-report.md -> pull request #2
- 2026-12-14 | settings | `"attribution": false` makes a Claude Code older than 2.1.281 skip the whole settings file, deny rules included; two reviewers of pull request #2 found it, and no check runs an older version | .claude/settings.json and its template -> pull request #2
- 2026-12-14 | verify | under dash the script accepted a Claude Code path that exists but cannot run and ended with status 126; a reviewer of pull request #2 found it, and the tests ran under one shell only | scripts/verify -> pull request #2
- 2026-12-14 | verify | the manifest validation was skipped in CI and in sessions started by the desktop app, because no claude command is on PATH there, and the only sign was one log line in a green run | scripts/verify, .github/workflows/verify.yml -> pull request #2
- 2026-12-14 | github setup | the playbook told every repository to squash, but stacked pull requests conflict after the first squash | plugins/factory/skills/setup/playbooks/git-github.md -> pull request #2
- 2026-12-14 | setup | running setup on this repository showed it had no pull request template, although the playbook says every pull request carries one | .github/pull_request_template.md -> pull request #2
- 2026-12-13 | hook design | the first design of the Stop hook never verified committed work, and it read an input flag that would have limited it to one block; the worker that implemented it found both, no check did | docs/reference.md section 4 -> experiment 0001
- 2026-12-13 | script contracts | the first contracts for the four scripts left output shapes and error cases undefined, so each implementer had to choose and report back (44 deviations in all) | docs/reference.md section 5 -> experiment 0001
- 2026-12-14 | hook design | the Stop hook would have blocked an agent that was only asked a question in a repository with failing work in progress, and pushed it to edit work that was not its own; found by reading the code, no test covered it | plugins/factory/hooks/verify_on_stop.py -> experiment 0001
- 2026-12-14 | metrics | the metrics script skipped subagent transcripts and counted system notices as typed prompts, so both cost numbers were wrong; found by comparing its output with the transcripts, no test covered it | plugins/factory/skills/improve/scripts/collect_metrics.py -> experiment 0001
- 2026-12-14 | review | one `/code-review` round found ten defects in the hooks and scripts that the unit tests had passed, among them a verify command wrongly reported as missing and a default branch read from the checked-out branch | plugins/factory/hooks, plugins/factory/skills -> experiment 0001
