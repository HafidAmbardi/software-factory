---
name: setup
description: Make this repository ready for agent-driven work. Detects the stack, writes the factory files, wires the verify command and CI, and lists what only a person can do. Run once in a new or existing repository, and again after a factory update.
disable-model-invocation: true
---

# Setup

Run from the repository root. Setup never overwrites a file. Where a file already exists and differs from the template, it proposes a merge and the user decides.

## 1. Detect

Run `python3 "${CLAUDE_SKILL_DIR}/scripts/detect_repo.py" --github` and read the JSON. The script reads manifests at the root only, so in a monorepo run it again with `--repo <package directory>` for each package that has its own manifest.

Done when you can state the languages, the remote, the default branch, and which factory files already exist.

## 2. Show the plan

Print one table with a row for each area: instructions, verify command, CI, coding standards, safety rules, database, scheduling, upstream plugins. Columns: what exists now, what setup will add, what stays manual. Wait for the user to agree. They may strike rows.

## 3. Ask only what detection cannot see

One question at a time, each with a recommended answer. Skip any question the detection already answers.

- Should a small change open a pull request, or stop at a commit on a branch? Recommend a pull request.
- Which paths are high risk here, beyond authentication, billing, migrations, infrastructure, and the files that instruct agents or decide a check?
- If a database was detected: which rung of the ladder in [playbooks/database.md](playbooks/database.md) fits today?

## 4. Write the files

Run `python3 "${CLAUDE_SKILL_DIR}/scripts/apply_templates.py" --target . --var PROJECT_NAME=<name> --var DEFAULT_BRANCH=<branch> --dry-run`, show the report, then run it again without `--dry-run`.

For each path the report lists under `differs`, show the difference between the existing file and the template and propose the smallest merge. Never replace the file.

The templates for a user interface are in `templates-ui`. They are copied in step 5 by the front-end playbook, and only when the repository has a user interface.

Done when the report lists nothing under `missing_vars` and every `differs` path is merged or explicitly left alone.

## 5. Fill in what is specific to this repository

Read only the playbooks that match the detection.

| Detected | Playbook | What it fills in |
|---|---|---|
| Python | [playbooks/python.md](playbooks/python.md) | `scripts/verify`, lint and comment rules, type strictness, import contracts, CI steps |
| TypeScript or JavaScript | [playbooks/typescript.md](playbooks/typescript.md) | the same, for that toolchain |
| A GitHub remote | [playbooks/git-github.md](playbooks/git-github.md) | branch rules, labels, code owners, workflow hardening |
| A user interface | [playbooks/frontend.md](playbooks/frontend.md) | the UI rule, the checks on rendered pages, and the design files the design flow will write |
| Always | [playbooks/checks.md](playbooks/checks.md) | `.factory/checks.json`: the checks, the files each one reads, and what needs proof |
| Any database signal | [playbooks/database.md](playbooks/database.md) | how the agent gets a database, and what it must never hold |
| Always | [playbooks/scheduling.md](playbooks/scheduling.md) | how audits, improvement cycles and the queue run on a schedule |
| Docs or tickets that live outside the repository | [playbooks/connectors.md](playbooks/connectors.md) | which connectors to use and how their content reaches the repository |

For any other language, fill `.factory/checks.json` from the repository's own format, lint, typecheck and test commands, and say that no playbook exists yet. [Security checks](playbooks/git-github.md#security-checks) apply there too.

Then replace every `<angle-bracket placeholder>` in `AGENTS.md`, `CODING_STANDARDS.md` and `docs/architecture.md` with facts from this repository. `AGENTS.md` stays under 150 lines.

Done when `scripts/verify --quick` and `scripts/verify` run real checks, a second `scripts/verify` runs none, and no placeholder remains.

## 6. Upstream plugins

Run `claude plugin list --json` and compare it with [upstream-plugins.md](upstream-plugins.md). For each plugin that is missing, show its install command and what it is for, and ask before running it. Required plugins come first. Leave out a plugin whose job this repository does not have: `frontend-design` is for a repository with a user interface.

Then tell the user to type `/mattpocock-skills:setup-matt-pocock-skills`. Its author allows only the user to start it. It sets the issue tracker, the triage labels and the layout of the domain docs. Tell them to keep the five default label names, because the sweep and the Queue lane know no others.

## 7. Prove it

Run the full verify command on the code as it is. It must pass before setup counts as finished. If it fails for a reason that predates setup, add one line per failure to `docs/factory/findings.md` and tell the user. Do not weaken the check.

## 8. Take the baseline

Use the `factory:audit` skill once, then the `factory:improve` skill once. The audit records the Claude Code version this setup was made on. The improvement cycle has no findings yet, so it records a `no-change` cycle and the first metrics snapshot. Later audits and cycles compare against these two records.

Done when `docs/factory/audits/` and `docs/factory/experiments/` each hold one record.

## 9. Report

Write `docs/factory/setup-report.md` with: files created, files merged, files left alone and why; the manual steps that remain (repository settings that need owner rights, secrets, the cloud environment); and the first three tickets you would open.

Leave the work uncommitted on a branch named `factory/setup` unless the user asked for a pull request.
