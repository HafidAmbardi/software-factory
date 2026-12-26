# Decision records

One file per decision that is hard to reverse, would surprise a later reader, and was a real trade-off. Each states the decision and its reason in a few sentences. The format is the one the upstream `domain-modeling` skill uses, so that skill can add records here.

To change a decision, add a new record that says which one it replaces, and set `status: superseded by NNNN` in the old one. The old record stays as it was. A gap in the numbers belongs to a branch that has not merged yet.

<!-- generated:adr-index:start -->
| # | Decision | Status |
|---|---|---|
| [0001](0001-keep-records-in-the-repository.md) | Keep the factory's records in the repository | accepted |
| [0002](0002-one-marketplace-repository.md) | One marketplace repository, with the project template inside the setup skill | accepted |
| [0003](0003-depend-on-maintained-upstreams.md) | Depend on maintained upstream skills and write only glue | accepted |
| [0004](0004-mattpocock-skills-as-backbone.md) | Use mattpocock-skills as the engineering backbone | accepted |
| [0005](0005-route-requests-by-lane.md) | Route every request through one intake skill with four lanes | accepted |
| [0006](0006-three-maintained-reviewers.md) | Review with up to three maintained reviewers, for at most two rounds | accepted |
| [0007](0007-comment-keep-list.md) | Delete comments except five kinds | accepted |
| [0008](0008-search-and-language-servers-first.md) | Search and language servers first; graph and memory tools only as experiments | accepted |
| [0009](0009-one-root-instruction-file.md) | One short root instruction file instead of one per directory | accepted |
| [0010](0010-measured-improvement-with-stop-rules.md) | Change the setup only on evidence, one change per cycle, with "no change" as the default | accepted |
| [0011](0011-approval-by-risk.md) | People approve by risk, on a trust ladder | accepted |
| [0012](0012-schedule-with-session-start-fallback.md) | Run maintenance on a schedule where one exists, with a session-start note as the fallback | accepted |
| [0013](0013-data-safety-by-reach.md) | Protect data by what an agent can reach, not by what it is told | accepted |
| [0014](0014-owner-requests-skip-the-loop.md) | An owner request skips the improvement loop, and the audit judges it afterwards | accepted |
| [0015](0015-defect-fixes-write-no-experiment-record.md) | A defect fix writes no experiment record | accepted |
| [0016](0016-budget-for-always-loaded-text.md) | Hold always-loaded text to a budget | accepted |
| [0017](0017-scout-by-job-and-let-candidates-wait.md) | Scout for tools by job, and let candidates wait | accepted |
| [0018](0018-sweep-the-tracker-with-a-script.md) | Sweep the tracker with a script, and keep strangers' text away from the model | accepted |
| [0019](0019-design-flow-inside-the-factory.md) | The design flow is a user-only skill in the factory plugin, and the interview is a technique inside it | accepted |
| [0020](0020-every-design-item-cites-its-ground.md) | Every design item cites its ground, a script checks it, and the look has an owner | accepted |
| [0021](0021-check-a-product-before-launch.md) | Check a product before launch with one skill that only the owner starts | accepted |
| [0022](0022-list-every-upstream-plugin-here.md) | List every upstream plugin in this marketplace | accepted |
| [0023](0023-the-designer-writes-a-record-of-fixed-sections.md) | The designer writes a record of fixed sections, in order, and stops before the build | accepted |
| [0024](0024-run-each-check-once-and-gate-the-pull-request.md) | Run each check once for each state of its inputs, and gate the pull request | accepted |
| [0025](0025-the-owner-can-switch-approval-off.md) | The owner can switch approval off | accepted |
<!-- generated:adr-index:end -->

The table is generated. Run `python3 scripts/gen_docs.py` after adding a record.
