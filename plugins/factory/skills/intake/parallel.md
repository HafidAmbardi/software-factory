# Tickets built side by side

The Queue lane builds several tickets at once, each in its own worktree. These rules keep one ticket's work out of another's, and keep the machine able to run the checks. They come from the first large run of the factory: 26 tickets, 5 to 7 agents at once on one laptop with 10 cores.

## Branches

- Branch every ticket from the default branch as it stands on the remote, after `git fetch`. Never start a ticket from another ticket's branch, and never merge a sibling ticket's branch into it. When the run stacked branches and merged them into each other, one failing test that a ticket inherited was fixed three times, once in each branch.
- A ticket that needs another ticket's change waits until that change is merged, then branches from the default branch again. It is handed back as blocked, not built on top of the other branch.
- To bring in the default branch's later work, rebase on it or merge it in. Nothing else goes into a ticket's branch.

## Generated files

- Never merge generated code by hand. On a conflict in a generated file, take the default branch's version, then run the repository's generator from the merged sources and commit what it writes. The generator's inputs (a schema, a specification, the queries) are what gets merged.

## Verify

- The full verify command runs once per pull request: in step 5 of the Full lane, before the review. Fixes from the review are checked with the quick command. The merge gate in CI runs the full command again, so a second local run before the pull request opens adds nothing but load. In the run, a full verify took about 35 minutes under load and ran two or three times per pull request.

## How many at once

- `queue.wip_limit` stays at or under the number of full verify runs the machine can carry at once with its load average below its core count. In the run, more than 4 agents on 10 cores drove the load to 15 to 20, and every check slowed. With no measurement, start at 2, the default.
