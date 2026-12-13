# Playbook: database

Every published incident of an agent destroying data had the same cause: the agent could reach a credential that could write to production, and the backups sat within the same reach. Instructions not to run destructive commands did not prevent any of them. So the control is what the agent can reach, not what it is told.

## The ladder

Start at rung 1. Climb only when a real task needs the next rung.

| Rung | The agent gets | Use it for |
|---|---|---|
| 1 | A local database in a container, built from migrations and seed data | all normal development; disposable containers in CI |
| 2 | A throwaway branch of a hosted database, one per pull request or session | changes that need realistic volume or shape |
| 3 | The same, with personal data masked before the agent connects | bugs that only show on production-shaped data |
| 4 | A read-only role on a replica, limited to chosen views, with a statement timeout | diagnosing production, never changing it |

There is no rung where the agent holds a production write credential.

## What setup does

1. From the detection, name the engine and the migration tool.
2. Make rung 1 work from an empty machine: a compose service (or the repository's existing one), a documented `DATABASE_URL` in `.env.example` that points at it, and one command that migrates and seeds. Add that command to the Commands table in `AGENTS.md`.
3. Add to `scripts/verify` (full mode): apply all migrations to an empty database, roll the newest one back, apply it again. A migration that cannot make that round trip fails the build.
4. On Supabase, the local database runs in Docker. So that `scripts/verify` works on a machine without it, put step 3 and these checks into the `verify` job in CI. `supabase db start` applies all migrations to an empty database, and the two commands after it fail without it:
   - `supabase issues --type security --fail-on warning` finds a table the browser can reach without row level security and a view that skips it. It passes a policy that lets everyone read (`using (true)` on `select`) and a `security definer` function the browser can call, which skips row level security too. Confirm the `--type` value with `supabase issues --help` before committing the line. An older CLI without that command has `supabase db advisors --type security --fail-on error`.
   - `supabase test db` runs the [access tests](https://supabase.com/docs/guides/database/postgres/testing-row-level-security) that cover what the lint passes. Two users have rows, and neither a signed-out caller nor the other user reads any of them, through any table, view or function the API offers. The tests name what is public on purpose.

   [Security checks](git-github.md#security-checks) has the version and the rule for the first run.
5. If the engine is Postgres, propose a migration linter (Squawk) in CI for locking and destructive operations.
6. Add `**/migrations/**` to `risk_paths` if it is not there.
7. Search tracked files for connection strings and service tokens. Report any that are not local. Do not print their values.

## Rules to write into `CODING_STANDARDS.md`

- Schema changes go expand, migrate, contract: add the new shape beside the old, move readers and writers over, and remove the old shape in a later pull request. The contract step is a high-risk change.
- A migration is reversible, or its pull request says why it cannot be.
- Tests never point at a shared or hosted database.

## Rung 4, if it is ever needed

Create a database role with `default_transaction_read_only = on`, `SELECT` on a list of views and nothing else, and a short `statement_timeout`. Point it at a replica. If it is exposed through an MCP database server, the role is the protection; a server's own read-only switch has been bypassed before and does not count.

## Protections outside the agent

Tell the user which of these are missing. They need owner rights on the hosting account.

- Deletion protection on the production database and its backups.
- Backups stored in a different account or project from the database.
- A scheduled restore drill: restore the newest backup into a scratch database and run a row-count and smoke query. A backup that has never been restored is not yet a backup.
- For infrastructure as code, `prevent_destroy` on stateful resources.

The destructive-command guard in the factory plugin stops the obvious commands (`DROP DATABASE`, `terraform destroy`, volume deletes). Treat it as a seatbelt on top of the rules above.
