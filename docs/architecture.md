# Architecture

The factory is one Claude Code plugin that sits between your prompt and a set of maintained tools. The plugin decides how much process a request needs and keeps a few safety nets in place. The tools do the engineering. The product repo holds the instructions, the checks and the records.

## The parts

```mermaid
flowchart TB
  you([You]) -->|a prompt| session[Claude Code session]

  subgraph plugin [factory plugin: the glue]
    hooks[Hooks: routing note, overdue note, verify before stopping, command guard]
    intake[intake: picks a lane and runs it, sweeps issues and pull requests]
    setup[setup: makes a repository ready]
    audit[audit: finds stale and redundant parts, scouts for better ones]
    improve[improve: one measured change per cycle]
    design[design: the UI/UX designer, eight checked stages]
    launch[launch-check: looks at a product before a launch]
  end

  subgraph tools [Maintained tools: the method]
    backbone[mattpocock-skills: clarify, design, test-first build, review of spec and standards]
    builtin[Built into Claude Code: code review, security review, plugin evals]
    optional[Optional: pstack, security-audit, language servers]
  end

  subgraph repo [Product repo: instructions, checks, records]
    instructions[AGENTS.md, CODING_STANDARDS.md, .factory/config.json]
    verify[scripts/verify and CI]
    records[docs/adr, GLOSSARY.md, docs/factory]
  end

  session --> hooks
  session --> intake
  intake --> backbone
  intake --> builtin
  intake --> verify
  intake -->|when you want it| design
  design --> records
  launch --> records
  setup --> instructions
  setup --> verify
  audit --> records
  improve --> records
  verify --> pr[Pull request with evidence]
  pr -->|you approve what is risky| main[(Default branch)]
```

| Part | Where it lives | Its job |
|---|---|---|
| `intake` skill | `plugins/factory/skills/intake/` | Pick one of four lanes for a request, say which, and run its steps; go through the open issues and pull requests when asked |
| `setup` skill | `plugins/factory/skills/setup/` | Detect a repository's stack and write the factory files, the verify command and CI |
| `audit` skill | `plugins/factory/skills/audit/` | Compare the setup with new Claude Code releases and upstream versions, count the text this repository loads into every session, look for a better owner of each job, and report |
| `improve` skill | `plugins/factory/skills/improve/` | Test at most one change per cycle and record the verdict |
| `design` skill | `plugins/factory/skills/design/` | The UI/UX designer: take a prompt through seven checked stages to a design record, and check the built screens in an eighth, when the owner wants it; the full lane reads it, and no session loads it otherwise |
| `launch-check` skill | `plugins/factory/skills/launch-check/` | Check a product before a launch and report whether to launch, what blocks it, what the owner decides and what needs a lawyer; only the owner starts it |
| Hooks | `plugins/factory/hooks/` | Remind, verify before stopping, block destructive commands, ask before a push to the default branch or a merge unless `owner_approval` is off, note overdue maintenance |
| Toolbox | `toolbox.json` | Name the one tool that owns each job |
| Check runner | `scripts/checks.py` in each product repo | Run each check once for each state of its inputs, remember reviews and proof, answer the gate |
| Verify command | `scripts/verify` in each product repo | Say whether the repository is healthy; CI runs the same command |
| Records | `docs/adr/`, `docs/factory/` | Keep the reasons and the results |

## The path of one request

```mermaid
flowchart TD
  prompt[Your prompt] --> changes{Will it change files?}
  changes -- no --> answer[Answered directly, no lane]
  changes -- yes --> lane{intake picks a lane}

  lane -- fast --> f1[Make the change] --> f2[Quick verify] --> f3[Bug review, low effort] --> prove
  lane -- bug --> b1[Reproduce with a failing test] --> b2[Fix the cause] --> b4[Bug review] --> prove
  lane -- full --> c1[Clarify: questions, glossary, decisions] --> c2[Design check] --> size{Fits one session?}
  size -- yes --> build[Build test-first]
  size -- no --> typed[You type three commands: spec, tickets, implement] --> build
  build --> c6[Reviewers: bugs, spec and standards, security on risk paths] --> prove
  prove[Walk through the running app, with pictures] --> once[Full verify, once] --> gate{Checked, reviewed and proven?}
  gate -- no --> prove
  gate -- yes --> pr
  lane -- queue --> q1[Tickets the sweep finds ready, or you name] --> q2[One worktree per ticket] -- each gets a lane --> lane

  pr[Pull request with evidence] --> trust{Does the trust level let it merge, or is owner approval off?}
  trust -- no --> human[You approve and merge]
  trust -- yes --> auto[Merges when checks pass]
```

The design flow, when you want it, runs inside the full lane and has [a diagram of its own](#the-design-flow).

Three things hold on every path. The verify command decides whether work is done. Review stops after two rounds. A change to a risk path waits for you, unless you set `owner_approval` to `false`.

## The design flow

It is for a new or reshaped screen, and you can always skip it. The grey steps are the full lane's own. Each stage builds on items of the stages before it, and a script stops the flow when something rests on nothing.

```mermaid
flowchart TD
  request[A request that adds or reshapes a screen] --> want{Do you want the design flow?}
  want -- no --> clarify[Clarify] --> check[Design check: data model, modules] --> build
  want -- yes --> s1[1 Frame: problem statement, mind map, context, problem tree, stakeholders, routine. You answer]
  s1 --> s2[2 Evidence: facts with a source, beliefs with a test, personas, journeys]
  s2 --> s3[3 Define: requirements, use cases and trade-offs. You answer]
  s3 --> s4[4 Structure: behaviour, data, architecture, layout proposals, sitemap, flows]
  s4 --> s5[5 Skeleton: every state of every screen, in words]
  s5 --> s6[6 Surface: visual research, directions, a critic, you pick, the design system]
  s6 --> s7[7 Handoff: open questions, validation plan, gaps, brief for the build]
  s7 --> ask{You ask for the build}
  ask --> build[Build test-first]
  build --> qa{Is there a design record?}
  qa -- yes --> s8[8 QA: each specification shown on the built screen] --> review
  qa -- no --> review[Review, proof, full verify, pull request]
  class clarify,check,build,review lane
  classDef lane fill:#e5e7eb,stroke:#6b7280,color:#111827
```

The interview comes first and comes back once: about the problem before any evidence exists, and about trade-offs after it does. The designer stops after stage 7, and its record is the context of the build and of later work on the product. The build makes each screen with the same skill that drew the direction. Work that is split into tickets runs stage 8 once, as its last ticket. Decisions [0019](adr/0019-design-flow-inside-the-factory.md) and [0023](adr/0023-the-designer-writes-a-record-of-fixed-sections.md) have the reasons and the sources.

## The improvement loop

```mermaid
flowchart TD
  work[Normal work] --> findings[Findings inbox]
  work --> metrics[Metrics snapshot]
  auditreport[Audit report] --> evidence
  findings --> evidence{Evidence? Two findings with one cause, a drift alarm, or an audit verdict}
  metrics --> evidence

  evidence -- no --> nochange[Record: no change]
  nochange --> paused{Three such cycles in a row?}
  paused -- yes --> sleep[Loop pauses until an alarm or a new finding]
  paused -- no --> work

  evidence -- yes --> plan[Write the record first: hypothesis, metric, decision rule]
  plan --> change[One small change on a branch]
  change --> test[Test it: eval cases with and without, or a check failing then passing]
  test --> rule{Did it meet the rule written beforehand?}
  rule -- yes --> adopt[Adopted: pull request and changelog entry]
  rule -- no --> reject[Rejected or inconclusive: reverted and recorded]
  adopt --> work
  reject --> work
```

The loop is built to stop. It needs evidence to start, changes one thing, and treats an unclear result as a rejection. [Decision 0010](adr/0010-measured-improvement-with-stop-rules.md) explains why, and [the experiments page](factory/experiments/README.md) has the rules.

## Where the exact behaviour is written

[reference.md](reference.md) is the contract: every setting, every hook's inputs and outputs, every script's command line and output, and the format of each record.
