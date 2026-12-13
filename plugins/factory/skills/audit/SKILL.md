---
name: audit
description: Audit the factory setup for stale, obsolete and redundant parts. Compares it with Claude Code's release notes and with each upstream skill's latest version, and writes a dated report with proposed actions. Use when the user asks to audit or check the factory setup, or when a scheduled run asks for it.
---

# Audit

An audit reports and proposes. It changes nothing except the report file it writes.

## 1. Gather facts

Run `python3 "${CLAUDE_SKILL_DIR}/scripts/audit_facts.py" --repo .` and read the JSON. Every finding in the report must point at a fact from this output, a changelog entry, or a line in an upstream diff. A finding with no such evidence is left out.

## 2. Platform changes

Read Claude Code's changelog from the version recorded in `last_audit.claude_code_version` to the installed version (`gh api -H "Accept: application/vnd.github.raw" repos/anthropics/claude-code/contents/CHANGELOG.md`). With no earlier audit, read the last ten releases.

Keep only entries that touch something this setup uses: plugins, skills, hooks, subagents, evals, instruction files, permissions, scheduled tasks, code review. For each, decide: no action, update a named file, or a built-in now does a job that a custom part does. The last case is a `replace` finding.

## 3. Upstream changes

For each entry in `upstreams` with `behind` above zero, read the diff of the files this setup uses (`gh api repos/<repo>/compare/<pinned_sha>...<head_sha>`). Report renamed or removed skills, a changed licence, and anything that adds a hook, an MCP server, a network call or a downloaded script. Those last four make the finding high risk. Propose `bump`, `hold` or `drop`.

A `pin_mismatch` is always a finding.

## 4. Redundancy

Report each of these as a finding:
- a job with two owners (`jobs.duplicates`);
- a custom skill or hook whose job a built-in or an upstream skill now covers;
- a skill with no eval case, or whose last eval run showed no gain over running without it;
- a skill that `/skill-doctor` shows as never used, when that report is available.

## 5. Staleness

Report dead references, instruction files over budget, descriptions over the limit, configuration errors, and anything `overdue`.

Then check that the metrics can still read Claude Code's transcripts, whose format is not a documented interface. Run `python3 "${CLAUDE_SKILL_DIR}/../improve/scripts/collect_metrics.py" --repo-dir . --no-network --no-write`. A `sessions` block that is null, or that counts no prompts or no tokens for a window in which the repository was worked on, is a high-risk finding: the numbers the improvement loop compares would be wrong.

## 6. Write the report

Copy [report-template.md](report-template.md) to `docs/factory/audits/<today>.md` and fill it in. Rank findings by risk, then by effort saved. At most ten findings; say how many were left out.

Each finding gets one verdict: `keep`, `update`, `replace`, `remove`, `bump`, `hold` or `drop`.

"No findings" is a valid audit. Say so plainly and still write the report, because the next audit reads its front matter.

## 7. Hand over

Tell the user the three findings that matter most and where the report is. Apply nothing. A finding becomes a change only through `/factory:improve` or the user's own request.
