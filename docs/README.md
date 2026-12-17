# Documentation map

Start here. Each page has one job, and each question below has one page that answers it.

| Question | Page |
|---|---|
| Why is the factory built this way? | [philosophy.md](philosophy.md) |
| What are the parts, and how do they connect? | [architecture.md](architecture.md) |
| What was decided, and why? | [adr/](adr/README.md) |
| Which tool does which job, at which version? What is deliberately left out? | [toolbox.md](toolbox.md) |
| What exactly does each setting, hook and script do? | [reference.md](reference.md) |
| How are issues, pull requests and comments handled? | `plugins/factory/skills/intake/sweep.md` and [decision 0018](adr/0018-sweep-the-tracker-with-a-script.md) |
| Is a product ready to launch? | `plugins/factory/skills/launch-check/SKILL.md` and [decision 0021](adr/0021-check-a-product-before-launch.md) |
| Is the setup still current? | [factory/audits/](factory/audits/) |
| Was this tool looked at before, and what was the verdict? | [factory/watchlist.md](factory/watchlist.md) |
| Which skills were measured, and did they help? | [factory/evals/](factory/evals/README.md) |
| What did setup do in this repository, and what is left for the owner? | [factory/setup-report.md](factory/setup-report.md) |
| Did a change make things better? | [factory/experiments/](factory/experiments/README.md) |
| What went wrong lately? | [factory/findings.md](factory/findings.md) |
| What was tried to improve the factory, and what worked? | [factory/lessons.md](factory/lessons.md) |
| How long do checks take, and why not less? | [factory/efficiency/](factory/efficiency/2026-12-17.md) |
| How is delivery trending? | [factory/metrics/](factory/metrics/) |
| What changed between versions? | [CHANGELOG.md](../CHANGELOG.md) |
| What do the factory's words mean? | [GLOSSARY.md](../GLOSSARY.md) |
| What standards does code follow here? | [CODING_STANDARDS.md](../CODING_STANDARDS.md) |

## How the records fit together

Each kind of event leaves one kind of record. Nothing is recorded twice.

| When this happens | It is written here | By |
|---|---|---|
| A choice is made that is hard to reverse, surprising, and a real trade-off | a decision record in `docs/adr/` | whoever makes the choice, in the same pull request |
| Something goes wrong during work | a line in `docs/factory/findings.md` | the lane that hit it, or you |
| The setup is checked against new releases | a report in `docs/factory/audits/` | `/factory:audit` |
| A tool is looked at for a job | a line in `docs/factory/watchlist.md`, whatever the verdict | `/factory:audit`, or the owner by hand |
| The eval cases are run | a file in `docs/factory/evals/` | `scripts/run_evals.py`, when the owner or an improvement cycle asks for a run |
| The factory considers a change to its own setup | a record in `docs/factory/experiments/`, whatever the verdict | `/factory:improve` |
| The owner asks for a change to the setup | the owner's words, quoted in the pull request and in the changelog entry | the lane that builds it |
| A measurement settles what works or what does not | a line in `docs/factory/lessons.md`, with the number | `/factory:improve`, or whoever measured |
| A part of the setup is found broken or wrong | a finding, then a pull request that shows the failing test or the reproduced failure | the lane that fixes it |
| Delivery numbers are collected | a snapshot in `docs/factory/metrics/` | `/factory:improve` |
| A version is released | an entry in `CHANGELOG.md` | the pull request that bumps the version |

```mermaid
flowchart LR
  work[Work in a lane] -->|something went wrong| findings[Findings]
  audit[Audit] -->|stale or redundant part| reports[Audit report]
  findings -->|same cause twice| cycle[Improvement cycle]
  reports -->|remove, replace or bump| cycle
  metrics[Metrics snapshot] -->|drift alarm| cycle
  cycle --> record[Experiment record]
  record -->|adopted| changelog[Changelog entry]
  record -->|hard to reverse| decision[Decision record]
```

## Reading order for a first visit

1. [philosophy.md](philosophy.md).
2. [architecture.md](architecture.md).
3. [adr/](adr/README.md): skim the titles, open the ones that surprise you.
4. [toolbox.md](toolbox.md): what is installed, and what was left out on purpose.
