# Reference: files, settings and script contracts

This page is the contract between the parts of the factory. Skills, hooks, scripts and tests are written against it. If a part and this page disagree, one of them has a bug.

"Factory repo" means this repository. "Product repo" means any repository that `/factory:setup` has been run in. The factory repo is also a product repo: it uses its own workflow.

## 1. Files the factory reads and writes in a product repo

| Path | Written by | Purpose |
|---|---|---|
| `.factory/config.json` | setup, then you | Settings for lanes, hooks and the improvement loop (section 2) |
| `AGENTS.md` | setup, then pull requests | Short map for agents: commands, lanes, rules that are not obvious |
| `CLAUDE.md` | setup | One line, `@AGENTS.md`, so Claude Code loads the map |
| `CODING_STANDARDS.md` | setup, then pull requests | Standards read at review time |
| `REVIEW.md` | setup, then pull requests | What the built-in `/code-review` asks when a change touches security or a call that costs money |
| `GLOSSARY.md` | upstream `domain-modeling` skill | Project words and their meaning |
| `docs/adr/NNNN-slug.md` | upstream `domain-modeling` skill, intake | Decision records |
| `docs/architecture.md` | setup, then pull requests | Diagrams and the module map |
| `docs/factory/findings.md` | intake, you | Inbox of observed problems (section 6) |
| `docs/factory/lessons.md` | improve, you | What measurements showed to work and not to work; the improvement cycle reads it before it picks a change |
| `docs/factory/audits/YYYY-MM-DD.md` | audit | Audit reports (section 6) |
| `docs/factory/experiments/NNNN-slug.md` | improve | One record per improvement cycle (section 6) |
| `docs/factory/metrics/YYYY-MM-DD.json` | improve | Metrics snapshots (section 6) |
| `docs/factory/launch/YYYY-MM-DD.md` | launch-check | What a launch check found (section 6) |
| `scripts/verify` | setup | The one command that says whether the repo is healthy. It calls `scripts/checks.py` |
| `scripts/checks.py` | setup | Runs each check once for each state of its inputs, records reviews and proof, and answers the gate (section 5) |
| `.factory/checks.json` | setup, then pull requests | The checks, the files each one reads, and which files need proof |
| `scripts/pre-push` | setup | Stops a push whose new commits hold a secret. Each run of `scripts/verify` installs it as the git hook of that clone, because git does not clone hooks |
| `.github/workflows/verify.yml` | setup | Runs `scripts/verify` on every pull request |
| `.github/pull_request_template.md` | setup | Evidence a pull request must carry, including the line `Review: <N> rounds, <F> findings fixed, <L> left open` |
| `.claude/settings.json` | setup | Deny rules that keep local secret files out of an agent's reach, and an `attribution` block with empty `commit` and `pr` texts and `sessionUrl` off, which removes Claude's lines from commits and pull requests. The block stays an object: a Claude Code older than 2.1.281 rejects `"attribution": false` and then skips the whole file, deny rules included |
| `docs/factory/setup-report.md` | setup | What setup did, and what is left for a person |
| `.claude/rules/ui.md` | setup, when the repository has a user interface | UI rules. Claude Code loads them only when a matching file is read or changed |
| `docs/design/<slug>/1-frame.md` to `8-qa.md`, `README.md` | design | The design record of one piece of user interface work, one page for each stage, and its index (section 6) |
| `docs/design/<slug>/shots/` | design | Screenshots of the mockups, the directions and the built screens. They show seed or invented data only, and a build never works from them: a screen is built from its page in `mockups/` |
| `docs/design/<slug>/mockups/` | design | The record's screens as HTML: the lo-fi layout proposals of stage 4; in stage 6 the directions on the sample screens, the tuning page, and every screen in full with its components numbered |
| `docs/design/<slug>/AGENTS.md` | design | The build's entry to the record: what to read, in what order |
| `docs/design/kit.html` | design | The component kit: every component of `DESIGN.md` in every state, from the tokens |
| `docs/design/DESIGN.md`, `docs/design/design.tokens.json` | design | The product's design system: its point of view, visual direction, principles, components, what it is built with, and its design tokens. The first design record sets them, or writes them from the look the product already has, and later records inherit them |

The factory repo adds `toolbox.json` (section 3), `docs/factory/watchlist.md` and `docs/factory/evals/YYYY-MM-DD.json` (section 6), `.claude-plugin/marketplace.json` and `plugins/factory/`.

## 2. `.factory/config.json`

Every key is optional. A missing key takes the default shown. A hook that finds no `.factory/config.json` at the project root does nothing and exits 0. Scripts run without the file and use the defaults.

```json
{
  "version": 1,
  "verify": { "quick": "scripts/verify --quick", "full": "scripts/verify" },
  "risk_paths": [".github/**", ".claude/**", ".factory/**", "AGENTS.md", "CLAUDE.md", "CODING_STANDARDS.md", "REVIEW.md", "scripts/verify", "scripts/checks.py", "scripts/pre-push", "scripts/checks/**", "eslint-rules/**", ".betterleaks*", ".gitleaks*", "zizmor.*", "**/osv-scanner.toml", "**/migrations/**", "**/auth/**", "**/billing/**", "infra/**"],
  "protected_paths": [],
  "review": { "max_rounds": 2 },
  "pull_requests": { "fast_lane": true, "gate": "" },
  "queue": { "wip_limit": 2, "max_attempts": 2 },
  "sweep": { "writes": "none", "max_items": 10, "stale_days": 14 },
  "trust_level": 0,
  "owner_approval": true,
  "routing": { "reminder": "session" },
  "hooks": { "verify_on_stop": true, "verify_timeout_seconds": 120, "max_stop_blocks": 2, "guard_bash": true },
  "guard": { "allow": [] },
  "cadence": { "audit_days": 30, "improve_days": 14 },
  "budget": { "session_start_characters": 5400, "description_characters": 350, "listed_skills": 5 },
  "scout": { "enabled": true, "max_looked_at": 5, "max_proposals": 1, "min_age_days": 90, "recheck_days": 180 },
  "improve": { "max_changes_per_cycle": 1, "min_evidence": 2, "cooldown_days": 14, "pause_after_no_change_cycles": 3, "max_cost_usd": 5 },
  "alarms": { "min_prs": 10, "first_pass_ci_rate_min": 0.7, "revert_rate_max": 0.05, "relative_drop": 0.2 }
}
```

| Key | Meaning |
|---|---|
| `verify.quick`, `verify.full` | Shell commands run from the project root. Quick is what the Stop hook runs; full is what CI runs. |
| `risk_paths` | Globs. A change that touches one always takes the full lane and needs your approval at every trust level, unless `owner_approval` is false. |
| `protected_paths` | Globs an agent must never edit to make a check pass (for example an acceptance suite). |
| `review.max_rounds` | Review rounds per change before it is handed to you, when the last one still found a blocker. |
| `pull_requests.fast_lane` | Whether fast-lane changes open a pull request or stop at a commit on a branch. |
| `pull_requests.gate` | A shell command that the guard runs, at the root of the checkout, before a pull request is opened, marked ready or merged. Empty: no gate. The template sets `python3 scripts/checks.py gate`. |
| `queue.wip_limit`, `queue.max_attempts` | Open agent pull requests allowed at once, which is also how many tickets the queue builds at once; keep it at or under the number of full verify runs the machine carries at once. Attempts per ticket before it is labelled `ready-for-human`. |
| `sweep.writes` | What a sweep of the issues and pull requests may change. `none`: it only reports. `labels`: it also sets labels from a fixed list. `judged`: it also says whether a trusted person's issue is ready to build, and may leave one comment on it. A sweep reads this block from the default branch, so a branch cannot change its own rules. |
| `sweep.max_items`, `sweep.stale_days` | Issues judged in one sweep; days without an update before an unfinished pull request is reported. |
| `trust_level` | 0: you merge everything. 1: a pull request of the fast lane may auto-merge when checks pass. 2: so may every pull request that touches no risk path. A pull request that carries an owner request waits for you at every level. Raised only by a decision record that cites metrics. |
| `owner_approval` | Whether agents wait for you. `false`: an agent merges a pull request itself once the gate passes, at every trust level and on risk paths too, and the guard asks nothing (decision 0025). What the guard blocks stays blocked. Only `false` switches it off. Yours to change, not an agent's. |
| `routing.reminder` | `session`: print the routing note at session start, and again after compaction. `prompt`: print it on every prompt. `off`: never. |
| `hooks.verify_on_stop` | Whether the Stop hook runs the quick verify command when the turn changed the work tree. Also switches off the per-prompt snapshot it relies on. |
| `hooks.verify_timeout_seconds` | Time limit for that run. |
| `hooks.max_stop_blocks` | How many times in a row the Stop hook may keep the agent working before it lets it stop and tells you. 0 means it only tells you. |
| `hooks.guard_bash` | Whether the command guard is on: destructive commands, pushes to the default branch, merges. |
| `guard.allow` | Regular expressions. A shell command in which one is found skips every rule of the guard, so anchor each at both ends. Section 4 has an example under `guard_bash.py`. |
| `cadence.audit_days`, `cadence.improve_days` | How old the newest audit or experiment record may get before the session-start note mentions it. |
| `budget.*` | What the audit accepts as always-loaded text: characters at session start, characters of one skill description, skills one plugin offers to the model (decision 0016). The settings template leaves the block out, so the values above apply. |
| `scout.*` | Limits for the audit's scouting step, which runs only in a repository that has a `toolbox.json` (decision 0017). Left out of the settings template. |
| `improve.*` | Limits for one improvement cycle (see `docs/factory/experiments/README.md`). |
| `alarms.*` | When a metrics snapshot raises a drift alarm. No alarm is raised below `min_prs` merged pull requests. |

## 3. `toolbox.json` (factory repo only)

Every tool the factory relies on, the jobs it does, where it comes from and the version last reviewed. A job may be claimed by exactly one tool. `scripts/check_repo.py` fails when two tools claim one job.

```json
{
  "version": 1,
  "upstream": [
    {
      "name": "mattpocock-skills",
      "what": "one line on what the tool is",
      "repo": "mattpocock/skills",
      "tracking": "pinned",
      "pinned_sha": "49dd158d1076134a641b33efb035946536778336",
      "paths": ["skills/engineering", "skills/productivity", ".claude-plugin"],
      "license": "MIT",
      "required": true,
      "install": "claude plugin install mattpocock-skills@software-factory",
      "jobs": ["clarify"],
      "last_reviewed": "2026-12-13",
      "review_scope": "what was actually read"
    }
  ],
  "builtin": [ { "name": "code-review", "jobs": ["review-bugs"] } ],
  "local": [ { "name": "factory:intake", "jobs": ["route"] } ]
}
```

`upstream` lists tools maintained by someone else: plugins, and the command-line tools that a setup playbook installs in a product repo. Linters such as Ruff, ESLint and their plugins get no entry, because the lockfile of the product pins them. `builtin` lists what ships with Claude Code or is published by Anthropic, where there is nothing to pin; an entry that needs installing carries an `install` command. `local` lists the parts this repository maintains.

`tracking` is `pinned` (this repo's `marketplace.json` holds the pin and it must equal `pinned_sha`) or `playbook` (a setup playbook names the release and says how to install it; `pinned_sha` is the commit of that release's tag, no marketplace holds a pin, and the entry has no `install`).

## 4. Hooks (`plugins/factory/hooks/`)

Four hooks are registered in `hooks/hooks.json` as Python 3 commands. Each reads one JSON object on stdin. Each resolves the project root from the `CLAUDE_PROJECT_DIR` environment variable, falling back to the `cwd` field of the input. Each is a no-op without `.factory/config.json`. A hook must never raise an unhandled exception: on any internal error it exits 0 silently, because a broken hook must not block work.

Two modules beside the hook scripts hold what the hooks share, and the scripts import them:

- `hook_context.py`: reading the input, resolving the project root, loading the config, reading one setting with its default, and the text of the routing note.
- `turn_state.py`: the work-tree fingerprint and the per-session state described below.

### `turn_state.py` (shared module, not a hook)

- Fingerprint: sha256 over, taken at the git top-level directory, the output of `git rev-parse --verify -q HEAD` (empty with no commits), `git status --porcelain=v1 -z`, `git diff --no-color --no-ext-diff --binary HEAD` (without `HEAD` when there are no commits), and the path and content hash of every untracked, non-ignored file. An untracked file larger than 1 MB contributes its size and modification time instead of its content, and so does every untracked file once 32 MB of content have been hashed, which keeps the hooks fast in a repository with a large untracked folder. Every git call runs with `GIT_OPTIONAL_LOCKS=0`, so a hook never holds git's index lock while another git command runs.
- State: one JSON file per project and session, in the directory named by `CLAUDE_PLUGIN_DATA` if set, else `<system temp dir>/software-factory-hooks/`. File name: `turn-<first 12 hex of sha1(real path of the project root)>-<session id>.json`. Characters of the session id outside `[A-Za-z0-9_.-]` become `_`; a missing id becomes `unknown`.
- Fields: `turn_start_fingerprint`, `passed_fingerprint`, `released_fingerprint`, `blocked_fingerprint`, `consecutive_blocks`.
- A missing or unreadable file reads as no state. A write replaces the file in one step (temporary file, then rename).
- Closing a turn clears `turn_start_fingerprint` and `blocked_fingerprint` and resets `consecutive_blocks`, so the next prompt takes a fresh snapshot and the block limit counts per turn.
- Pruning: deletes state files in that directory that have not been modified for 30 days.

### `on_prompt.py` (UserPromptSubmit)

- Input fields used: `prompt`, `session_id`.
- Routing note: when `routing.reminder` is `prompt` and the prompt, after leading whitespace, does not start with `/`, prints the note to stdout (plain text, at most 250 characters). The note states facts, not orders: that a new request which will change files starts with the `factory:intake` skill, which picks a lane (fast, bug, full or queue), and that a question, a read-only request or a reply inside a running task needs none.
- Turn snapshot: when `hooks.verify_on_stop` is not false, the project is inside a git work tree, and the session's state has no `turn_start_fingerprint`, stores the current fingerprint there. The Stop hook compares against it to see whether the turn changed anything. A prompt that arrives while a turn is still open does not replace the snapshot.
- The note is written and flushed before the snapshot is taken, so a slow repository cannot lose the note.
- Always exits 0.

### `session_start.py` (SessionStart)

- Input field used: `source`.
- When `routing.reminder` is `session`, the default, prints the routing note, whatever the `source`. Claude Code starts this hook again after a resume, a clear and a compaction, so the note is back when the old one is gone.
- When `source` is `startup` and something is overdue, prints one header line saying that what follows is a note to pass on to the user and not a task to start, then one line per overdue item: what it is, the date of the last one (or that none is recorded), and the command that runs one (`/factory:audit`, `/factory:improve`). Nothing is run.
  - audit: the newest file in `docs/factory/audits/` whose name starts with a `YYYY-MM-DD` date is older than `cadence.audit_days`, or no such file exists;
  - improve: the newest `opened:` date in the front matter of `docs/factory/experiments/NNNN-*.md` is older than `cadence.improve_days`, or no record with a valid date exists.
  - "Older than N days" means more than N whole days lie between that date and today.
- At every session start, whatever the `source`, prunes old state files (see `turn_state.py`).

### `verify_on_stop.py` (Stop)

Keeps the agent from stopping while the quick verify command fails. It acts only on changes made during the turn, and it never loops forever.

- Exits 0 at once when `hooks.verify_on_stop` is false, when the project is not inside a git work tree, or when `verify.quick` is empty.
- The input field `stop_hook_active` is not used. The hook bounds its own loop with `consecutive_blocks` and `blocked_fingerprint`, which work whether or not Claude Code sets that field.
- It computes the current fingerprint and takes the first case that applies:
  1. The fingerprint equals `turn_start_fingerprint`: the turn changed nothing. Closes the turn, exits 0. A question asked in a repository with failing work in progress is therefore never blocked.
  2. The fingerprint equals `passed_fingerprint` or `released_fingerprint`: this exact state already passed, or was already handed to a person. Closes the turn, exits 0.
  3. There is no `turn_start_fingerprint` (the prompt hook did not run for this turn) and the work tree is clean: exits 0.
  4. The fingerprint equals `blocked_fingerprint`: nothing changed since the last block, so verify would fail the same way. Releases (see below).
  5. The program in `verify.quick`, which is its first word that is not a `NAME=value` assignment, contains a `/` and names no file (a relative path is looked up under the project root): prints a JSON object `{"systemMessage": "..."}` saying the verify command is missing and that `/factory:setup` creates it, closes the turn, exits 0.
  6. Otherwise runs `verify.quick` through the shell from the project root. The limit is `hooks.verify_timeout_seconds`, capped at 240 because the hook itself is registered with a 300 second limit; a value that is not a positive number means 120. On timeout the whole process group is killed.
     After a run, "the fingerprint" means that of the work tree as the run left it, because a verify command may write files.
     - Pass: stores the fingerprint as `passed_fingerprint`, closes the turn, exits 0.
     - Exit status 127 or a timeout: an environment failure, which no change to the code fixes. Exit status 127 means the shell could not find a program, most often a tool that a manager such as mise or asdf puts on the PATH of an interactive shell only. A timeout most often comes from the size of the check or the load on the machine. Stores the fingerprint as `released_fingerprint`, closes the turn, prints a `systemMessage` that names the cause, says the agent was allowed to stop and a person should look, and ends with the last 500 characters of the output. Exits 0. It never blocks.
     - Any other failure, with `consecutive_blocks` below `hooks.max_stop_blocks`: increments the counter, stores the fingerprint as `blocked_fingerprint`, writes the block message to stderr and exits 2. Exit 2 keeps the agent working. The turn stays open.
     - Any other failure at the limit: releases.
- Release: stores the fingerprint as `released_fingerprint`, closes the turn, prints a `systemMessage` saying verify still fails, that the agent was allowed to stop and that a person should look, and exits 0.
- Block message: one line naming the command and its exit status; one line saying to fix what this turn's changes broke and, if the failure comes from work that is not the agent's or the fix needs the person's answer, to say so and stop without more edits (case 4 then lets it stop); then the last 4,000 characters of the command's combined output.
- `hooks.max_stop_blocks` of 0 means the hook never blocks: a failure only produces the release message.
- If the shell cannot be launched, prints a `systemMessage` saying so, closes the turn and exits 0.

### `guard_bash.py` (PreToolUse, `Bash` and the tools that open or merge a pull request)

A seatbelt against destructive shell commands, and against a session that pushes to the default branch or merges a pull request on its own. It is not the control that protects production or the default branch; keeping production write credentials out of reach is (see the database playbook), and so is a ruleset on the server (see the GitHub playbook).

- Input fields used: `tool_name`, `tool_input.command`, `cwd`.
- Exits 0 with no output when `hooks.guard_bash` is false, when the tool is not `Bash`, or when the command matches any regular expression in `guard.allow`. An invalid expression in `guard.allow` is skipped.
- Deny list (the command never runs): `terraform destroy`, `terraform apply` with `-destroy`, `tofu destroy`, `pulumi destroy`; recursive forced `rm` of `/`, `/*`, `~`, `~/*`, `$HOME` or `.git`; SQL `DROP DATABASE`; `gh repo delete`; a force push (`--force`, `-f`, `--force-with-lease`) that names `main` or `master`; `aws rds delete-db-instance` and `delete-db-cluster`; `gcloud sql instances delete`; `supabase db reset --linked`; `railway` volume, environment or service delete; `fly` or `flyctl` apps or volumes destroy; `kubectl delete namespace` (or `ns`).
- Not ready: `gh pr create`, `gh pr new` and `gh pr ready`, drafts included, the same through `gh api`, a merge as defined below, and a connector's tool named `create_pull_request`, `pull_request_create`, `merge_pull_request` or `pull_request_merge` are denied when `pull_requests.gate` exits 1 in a checkout they name, and when a git command that moves `HEAD`, such as `git commit`, stands before them in the same command. The first line of the reason is one sentence; the lines after it are what the gate printed. Any other failure, or no answer within 20 seconds, asks a person. `--help`, `--dry-run` and `--undo` pass. The command is split as for a push, so a mention passes, and the misses listed below hold here too. The gate judges the checkout the command runs in: whether that is the branch of the pull request that a merge names is not checked. A connector's merge that passes the gate is not asked about.
- Ask list (a person must confirm): SQL `DROP TABLE`, `DROP SCHEMA`, `TRUNCATE`; `git reset --hard`; `git clean` with `-f`; any other force push; `git branch -D`; `prisma migrate reset`; `alembic downgrade base`; `rails db:drop` and `db:reset`; `dropdb`.
- Also on the ask list, since experiment 0002: a merge on GitHub and a `git push` that reaches the default branch.
  - A merge is `gh pr merge`, `gh api` with the method `PUT` and a path that ends in `pulls/<number>/merge`, or `gh api graphql` in a command that names the mutation `mergePullRequest` or `enablePullRequestAutoMerge`. With `--help` or `--disable-auto`, `gh pr merge` passes.
  - The default branch is `main`, `master` or the branch that `origin/HEAD` points to. A push reaches it when a refspec names it as the destination, alone or through a `*`, when the push carries `--all`, `--branches` or `--mirror`, or when it names no branch (or `HEAD`) while the current branch is the default one. A push with `--dry-run` passes, and so does a push of tags alone.
  - The current branch is that of the checkout the push would run in: `cwd`, or the folder that `git -C` or an earlier `cd` in the same command leads to. An earlier `git checkout`, `git switch` or `gh pr checkout` in the same command counts: `-` leads back to the branch before, and `-b` or `-c` with the name of a branch that exists changes nothing. Three substitutions read as `HEAD`: `git branch --show-current`, `git rev-parse --abbrev-ref HEAD` and `git symbolic-ref --short HEAD`.
  - These two rules look only at what a shell would run. They split the command as a shell does and find a push or a merge after any separator, in loops, conditions, functions, `( )`, `$( )` and backticks, and behind `command`, `env`, `exec`, `nohup`, `sudo`, `time`, `timeout` and `xargs`. Everything else is a mention and passes: quoted text, a comment, the body of a here-document.
  - The guard asks git at most once per checkout for each fact. When git is missing or has no answer, the current branch is unknown: a push that names no branch passes, and one that names `main` or `master` still asks. When following the command takes more than 3 seconds, or a here-document in it has no end, the guard asks.
- With `owner_approval` false nobody is asked. A merge, a plain push to the default branch and everything on the ask list pass. The deny list and the gate stay. Three questions become denials: a push that overwrites or deletes the default branch, a gate that does not answer, and a command that takes too long to follow or has a here-document without an end. The known misses below then pass unseen where the ask list used to catch them, such as `git push -f` to a branch named by a variable. The gate judges the checkout and not the pull request that a merge names, so only the lanes' rule keeps an agent from merging another one.
- Aliases and option orders of the listed commands match too: `fly ... delete`, `rake db:drop`, `git -C dir reset --hard`, `kubectl --context x delete ns`. A flag counts only inside the same shell segment as its command, so nothing after `;`, `&`, `|` or a newline is attached to it, unless a backslash ends the line.
- SQL keywords match case-insensitively. `TRUNCATE` matches only when an identifier follows, so the shell command `truncate -s 0 file` passes.
- Matching runs over the whole command string, so a statement inside `psql -c "..."` is caught. The price is a false positive on a command that only mentions a pattern: `grep "DROP TABLE" docs/` asks, and `echo terraform destroy` is denied. `guard.allow` is the way out.
- Known misses, all of which pass:
  - unusual spellings of the `rm` flags, a shortened git option such as `--del`, and a force push of another branch that is written as `+branch`;
  - a push or a merge that the command does not show: `bash -c "..."`, `eval`, `ssh`, a here-document fed to a shell, a script (also one that the same command writes), a GraphQL query in a file, an alias of git or `gh`, a wrapper program other than those above, a tool other than the shell;
  - three spellings: `function f { ... }`, a `case` pattern that begins with `(`, and `{main,dev}` for two branches;
  - a branch or a folder that the command leaves open: a variable, any other substitution, a name that arrives through a pipe, a folder that the same command creates, a `cd` that fails;
  - a push that git's configuration sends to the default branch from a branch with another name;
  - other ways to change the default branch on the server: `gh api` on refs, contents or merges, `gh repo create --push`, `git subtree push`, `curl`, `glab`.
- A force push to `main` asks, and is not denied, when the `+` of `+main` takes the place of a flag, when the branch is in quotes, or when no branch is named.
- `guard.allow` switches off every rule for the whole command, so a pattern must leave no room for a second command. To let a session turn on auto-merge from trust level 1 on, the owner adds `^gh pr merge --auto --merge( [0-9]+)?$`, with the repository's merge method. Without the anchors the same pattern would let `git push --force origin main && gh pr merge --auto --merge` through.
- Claude Code gives the hook 30 seconds, 20 of them for the gate, and runs the command when they are over. The rules that search the whole string need at most 0.7 seconds for 400 KB, and the guard follows a push or a merge for at most 3 seconds before it asks.
- The reason is one sentence. A denial names the rule that matched and says that a person can run the command themselves. A question about the default branch says whether the command pushes to it, overwrites it or deletes it, or that the guard could not tell, and what to do instead. One about a merge says to leave the pull request open. Any other question names the rule that matched and says that work or data may be lost. A question that became a denial, with `owner_approval` false, keeps the wording of the question after "because it". No reason mentions `guard.allow`: the way around the guard is the owner's to use, not the agent's.
- On a match prints, and exits 0:

```json
{
  "hookSpecificOutput": {
    "hookEventName": "PreToolUse",
    "permissionDecision": "deny",
    "permissionDecisionReason": "one sentence: what matched and what to do instead"
  }
}
```

  with `"ask"` in place of `"deny"` for the ask list. With no match it prints nothing and exits 0.

## 5. Scripts

All scripts are Python 3.9-compatible, standard library only, and print JSON to stdout unless noted. Exit status 0 means the script ran; findings are in the JSON, not the exit status, unless noted.

### `skills/setup/scripts/detect_repo.py`

`detect_repo.py [--repo PATH] [--github]`

Reads the repository and reports facts. It never writes. Without `--github` it makes no network call. A `--repo` that is not a directory exits 2 with `{ "error": "..." }`. Manifests, lockfiles and compose files are read at the given root only, so in a monorepo it is run once per package. Dockerfiles and the migration, Terraform and Kubernetes signals come from a walk four levels deep that skips dependency and build folders. Output keys:

- `root`: directory name only (never the absolute path).
- `git`: `is_repo`, `default_branch`, `has_commits`, `remote_host` (`github`, `gitlab`, `bitbucket`, `other`, or null), `remote_slug` (the path part of the remote: `owner/name`, or longer for nested groups; null without a remote; credentials in the URL are never printed), `dirty`. Outside a git repository `has_commits` is false and `dirty` is null. `default_branch` is the branch `origin/HEAD` points at; without that, a local `main`, then a local `master`, then the branch that is checked out.
- `github`: present only with `--github` and a GitHub remote. Keys: `gh_available`, `gh_authenticated`, `rulesets` (count), `branch_protection` (bool), `labels` (list of names), `actions_enabled`. A value that cannot be read is null. `branch_protection` false can also mean the account lacks admin rights, because GitHub answers "not found" in both cases.
- `languages`: list of `{ "name", "evidence" }`, names in lower case (`python`, `javascript`, `typescript`, `go`, `rust`, `java`, `kotlin`, `ruby`, `php`, `csharp`), from manifest files (`package.json`, `pyproject.toml`, `requirements.txt`, `go.mod`, `Cargo.toml`, `pom.xml`, `build.gradle`, `Gemfile`, `composer.json`, `*.csproj`). `typescript` is added when `tsconfig.json` or a `typescript` dependency is present.
- `package_managers`: tool names (`npm`, `pnpm`, `yarn`, `bun`, `uv`, `poetry`, `pipenv`), from lockfiles.
- `tooling`: `test` (for example `pytest`, `vitest`, `jest`), `lint` (`ruff`, `eslint`, `biome`), `typecheck` (`mypy`, `pyright`, `tsc`), `format` (`ruff format`, `black`, `prettier`), each a list, read from manifests and config files.
- `scripts`: `{ "package_json": [script names], "makefile": [target names] }`.
- `ci`: workflow file names under `.github/workflows/`.
- `containers`: `dockerfiles` (paths), `compose_services` (names), `compose_databases` (services whose image name contains postgres, mysql, mariadb, mongo or redis).
- `database`: `signals`, a list drawn from: `prisma`, `drizzle`, `alembic`, `django-migrations`, `rails-migrations`, `supabase`, `sql-migrations-dir`, `database-url-in-env-example`.
- `deploy`: `signals` from: `vercel`, `fly`, `cloudflare-workers`, `render`, `railway`, `terraform`, `kubernetes`, `procfile`, `docker`.
- `observability`: `signals` from dependency names: `posthog`, `sentry`, `opentelemetry`, `datadog`.
- `agent_files`: booleans for `AGENTS.md`, `CLAUDE.md`, `.claude/`, `.claude/settings.json`, `.mcp.json`, `.cursor/`, `CODING_STANDARDS.md`, `GLOSSARY.md`, `docs/adr/`, `.factory/config.json`, `scripts/verify`; plus `agents_md_lines` and `claude_md_lines`.
- `secrets_hygiene`: `env_file_tracked` (a `.env` or `.env.*` file other than an example, sample or template is tracked by git), `gitignore_covers_env`. Both null outside a git repository.
- `size`: `tracked_files`, and `lines_by_extension`, a map from extension (for example `".py"`) to line count for the ten most common extensions among tracked text files under 2 MB. Null and empty outside a git repository.

### `skills/setup/scripts/apply_templates.py`

`apply_templates.py --target PATH [--templates DIR] [--var NAME=VALUE ...] [--dry-run]`

Copies the template tree into the target. `--templates` defaults to the `templates` directory beside the script's parent directory (`skills/setup/templates`). `.DS_Store`, `__pycache__` and `*.pyc` are never copied.

- A placeholder is `__NAME__`. NAME starts with a capital letter, holds capitals, digits and single underscores, and does not end in an underscore. The placeholder must not touch a letter, digit or underscore on either side. So `__PROJECT_NAME__` is a placeholder, and `__init__` and `x__FOO__` are not.
- Placeholders are replaced in file contents, not in file names. A file that is not valid UTF-8 is copied byte for byte.
- Every placeholder found in any template must be given with `--var`; otherwise the script writes nothing, lists the missing names under `missing_vars`, leaves the other lists empty and exits 2. Templates must therefore avoid other capitalised double-underscore names such as `__FILE__`.
- A target file that does not exist is created (parents too) with the executable bit preserved. A target file that exists is never changed.
- Output: `{ "created": [], "identical": [], "differs": [], "missing_vars": [] }`, paths relative to the target. `differs` lists existing files whose content is not what the template would produce, and templates whose parent path is taken by a file. Merging those is a judgement call for the skill.
- With `--dry-run` the same report is produced and nothing is written.
- A missing target or templates directory, or a malformed `--var`, exits 2 with an `error` key beside the four empty lists. A write failure exits 1 with `error`.

### `skills/intake/scripts/sweep.py`

`sweep.py plan --repo-dir PATH [--format json|report]`
`sweep.py plan --repo-dir PATH [--action NAME] [--item N]`
`sweep.py label --repo-dir PATH --all`
`sweep.py judge --repo-dir PATH --item N --verdict ready|needs-info|handback --generated-at ISO8601 [--body-file PATH]`

Plans and carries out one sweep of the open issues and pull requests (decision 0018), so that a model reads its output and never the tracker. Every command takes `--host github|gitlab`, for an `origin` whose address does not say which of the two it is, and `--now ISO8601` for tests. After a rename the script works under the repository's present name, whatever `origin` says. Exit status 0 when done, 1 when a guard refused and nothing was written, 2 for a usage or environment error. The module docstring lists the keys of the output; this section holds the rules.

What it trusts:

- An account is trusted when it has write or admin permission, or on GitLab the Developer role or a higher one. A bot never is. A lookup that fails is not kept, and the item it was needed for is only reported.
- A text is trusted when its author is, and everybody else who edited it by GitHub's own history. An issue that holds GitHub's line "Originally posted by" is not, because it was made from another post, and neither is a text that came by mail, because it holds the mail that it answers. Only a trusted title, body or comment is printed.
- A trusted text can repeat somebody else's. So `[quoted text left out]` stands in place of each run of lines that begin with `>`, and a pull request's title is not printed when it is `Revert` or `Reapply` with another title in quotation marks.
- The rest of the output is numbers, the names of the repository, the viewer and trusted authors, the factory's own labels and the script's own words.
- `sweep.*` comes from the file on the default branch, never from the checkout. A missing file or a value that is not valid means the default, with a note.

Each open item gets one action: `none`, `report`, `queue`, `judge-readiness` or `set-label:<label>`. For an issue it follows from the state label. These are the default names of the upstream triage skills, and neither the sweep nor the Queue lane knows others.

| Label | Action |
|---|---|
| none | `judge-readiness` when the issue's text is trusted, else `set-label:needs-triage`. |
| `needs-info` | `none` until the reporter writes something new. Then `judge-readiness`, or `set-label:ready-for-human` when the sweep has looked twice. `report` when the issue's text or the reply is not trusted. |
| `ready-for-agent` | `queue` when a trusted account set the label, no open issue blocks it, no open pull request closes it, there is a trusted text to build from, and no trusted account has commented since. `none` while it waits for an issue or a pull request. Else `report`. |
| `needs-triage`, `ready-for-human` | `report` |
| `wontfix` | `none`. The sweep never changes such an item. |
| more than one | `set-label` with the newest when a trusted account set it, else `report`. Always `report` when one of them is `wontfix`, or when the two newest were set within 60 seconds of each other. |

- An issue with sub-issues is a spec, and the sub-issues are its tickets. Without a state label, or with `ready-for-agent`, it gets a `report` that says how many there are or that all are closed.
- At most `sweep.max_items` issues are judged in one sweep, the oldest first. The others are deferred.
- The text to build from is the newest trusted agent brief, which is a comment with the heading "Agent Brief" or with a line that begins with "Agent brief:". Without one it is the body. `build_from` and the report name it. When the author is trusted, `replies` holds what they wrote after that text and after the last question: the one in `question` when the sweep asked it, or else the moment when somebody set `needs-info`. An issue is judged by these same texts.
- A comment by a trusted account after the label and after the newest brief, such as "Hold this", holds an issue back with a `report`. Setting the label again or writing a new brief releases it. The sweep's own comment does not count, and nobody else's does, because otherwise anybody could stall the queue.
- An issue is blocked while GitHub counts an open issue that blocks it, or while the text to build from names an open one after "Blocked by" at the beginning of a line. The numbers stand on that line, or else in the first paragraph and the list below it. What begins with "No", "None" or "Nothing" names no blocker.
- An open pull request closes an issue when GitHub links the two and it comes from a branch of this repository or from a trusted account. GitHub does not link one that is stacked on another, so a closing word with the number in a trusted account's description counts too.

On a pull request `needs-triage`, `ready-for-human`, `wontfix` and a double label mean the same as on an issue. Without them, one from a fork or from an account without write access gets `set-label:needs-triage`, or `report` while it carries `needs-info`. Any other, also one by a bot, gets the first of these as a `report`, or `none`:

1. It has a merge conflict.
2. Checks failed or were cancelled.
3. Trusted accounts commented since the last push, in the conversation, in a review or on a line. The sweep's own comment does not count, nor does what the author answered inside a review thread.
4. A trusted reviewer's request for changes stands.
5. Its checks are done. The reason says that only the owner's merge is missing, or what GitHub still asks for, and which pull request merges first when this one goes into a branch other than the default one. A draft counts only with the label `agent`.
6. It had no update for more than `sweep.stale_days` days.

The output:

- `plan` never writes. It looks at the 300 oldest open items. With `--format report` it prints what a sweep reads first: the counts, then the setting in force or every reason why no write is allowed, then each item once, under "Needs you", "Will do", "Ready for the queue", "Deferred" or "Waiting". The last holds every `none` with what it waits for, and the ready issues while the switch is off. An item with a title has its own line, and the others share one when they are alike. A section has at most 20 lines and a line at most 20 numbers.
- Without `--format` it prints one object, with one item on each line, and the texts of the issues to judge. `--action NAME` keeps the items that have this action and are allowed. `--item N` looks at one open item only and prints the trusted texts of any issue, so that the builder of a ticket fetches its own and no other session holds them. An issue without `build_from` has none.
- When a call about one item fails, or an issue has more than 100 comments, that item becomes a `report`. When GitHub answers that there were too many requests, with HTTP 403 or 429 or with the words "rate limit", the run ends. A list of open items that takes longer than 180 seconds, at about 20,000 of them, ends it too, and the message says so.

The writes:

- `sweep.writes`, the viewer's permission and the repository variable `AGENTS_ENABLED` decide what is allowed. The values `false`, `0`, `off` and `no` stop every write and the queue, and so does a variable that cannot be read. Without the variable nothing is stopped.
- `label --all` takes each allowed `set-label` action of a fresh plan, at most 50 in one run. It prints `added` (a count for each label), `refused` (each item with the reason) and `left`. A refused item does not change the exit status. The run ends early when no write is allowed any more.
- Before each write, `label` and `judge` build the entry of that item again from live data, and refuse unless it is open and has exactly that action. Nothing merges, approves, closes or pushes.
- A state label is added before the others are removed. If the run stops in between, the next sweep settles the two.
- `judge` refuses an issue that changed at or after `--generated-at`, which is the `generated_at` of the plan that the verdict rests on. Otherwise it would count a reply as read that nobody has read.
- `judge` keeps at most one comment on an issue, edits it in place and then sets the label. The comment ends with `<!-- factory-sweep v1 {"looks":N,"last_comment":ID} -->`, which counts only as the last line of a comment by a trusted account.

GitHub is read with `gh`, GitLab with `glab`. On GitLab the script plans and reports, and refuses every write. It does not read comments, reviews, edits, sub-issues, the label history or the switch there, so it prints no title and no text, queues nothing and never says that only the merge is missing. That part has never run against a live GitLab server: it was written from GitLab's documentation and tested with made-up answers.

### `skills/design/scripts/design_check.py`

`design_check.py --dir PATH [--stage N] [--repo PATH] [--json | --index | --links]`

Checks a design record (decision 0020). It writes only with `--links`, and makes no network call. Exit status 0 with no problem, 1 with problems, 2 for a usage error. Each problem is one line, `<file>:<line>: <message>`. Every value it prints from the record or the token file has its non-printable characters escaped, so a value cannot add lines that look like the check's own.

The module docstring is the one list of the rules and of the columns the check reads. This section holds only what other parts rely on.

- `--stage N` checks the record as if it must be complete up to stage N. Without it the check goes up to the highest stage whose file exists. Stage N+1 starts only when stage N passes.
- The text report ends with a summary. Stage 6 takes the key screen from its line "screens by must requirements".
- `--index` prints the record's index as a Markdown page: the stage pages with the dates of the owner's yes, of the inspection and of the critiques; one row for each requirement with what it rests on and the steps, states, specifications and checks built from it; and what is still open. The flow saves it as `README.md` in the record folder. The check does not read that file.
- `--json` prints one object with `stage`, `size`, `problems` and `summary`. The tests read it.
- A path in the record that leaves the repository or the record folder, through a link too, is refused.
- Each stage file holds its sections in a fixed order (decision 0023). A section names the items it rests on; one marked as a diagram holds a Mermaid block. `Same as:` with a path takes a section over from an earlier record, and `Not needed:` with a reason leaves one out. The summary and the index list both.
- `--links` writes the record's links before it checks: an anchor on every item row, and a link to its row for every id the record names. The check fails on a citation that is not such a link, and on an id named anywhere in a stage file that no row defines.
- From stage 6 every STATE names its HTML mockup in `mockups/`, every screen has a table of its numbered components whose numbers match the `data-mark` badges on its page, and `docs/design/kit.html` shows every component of `DESIGN.md` in every state; from stage 7 the record holds `AGENTS.md`, the build's entry. The check opens these files.
- At every stage, an image in the record folder fails when its file name holds a space, when its bytes are those of another image there, or when no `.md`, `.html`, `.css` or `.js` file of the record, or of the folder above it, names it. These are the leftovers of a screenshot saved twice.
- It proves that the chain is complete and that every section is there, not that the design is good or that a diagram renders.

### `skills/audit/scripts/audit_facts.py`

`audit_facts.py [--repo PATH] [--offline] [--claude-bin PATH]`

Gathers facts for an audit. It never writes. With `--offline` it makes no network call. Network calls use the `gh` command only, with a 20-second limit each; when `gh` is missing or fails, the affected entry carries an `error` string and the script continues. Error strings never contain `gh` output. Paths in the output are relative to the repository. Output keys:

- `generated_at` (UTC ISO 8601), `repo` (directory name).
- `claude_code`: `installed_version`, or null. Claude Code is looked up as `scripts/verify` does it, with `--claude-bin` in place of `CLAUDE_BIN`.
- `last_audit`: from the newest `docs/factory/audits/YYYY-MM-DD*.md`, by the date in its name: `file`, `date` (front matter `date`, else the file name date), `claude_code_version`, `upstream_shas` (a name to sha map). Null if there is no such file.
- `days_since_last_audit`: a top-level key; days from `last_audit.date` to today, or null. "Today" here and in `overdue` is the local date, the same one the session-start hook uses, because people and agents date their records by it.
- `upstreams` (only when `toolbox.json` exists): for each upstream, always all of `name`, `tracking`, `pinned_sha`, `head_sha`, `behind` (commits between pin and head), `changed_paths` (at most 50, limited to the entry's `paths`), `license_now`, `license_changed`, `marketplace_pin`, `pin_mismatch`, `error`. Fields that need the network are null with `--offline`.
  - `marketplace_pin` is the `sha` of the plugin entry with the same name in this repo's `.claude-plugin/marketplace.json`. A `playbook` entry has none. A `tracking` value other than `pinned` and `playbook` is an `error`, and its pin is compared all the same.
  - `pin_mismatch` is true when `marketplace_pin` differs from `pinned_sha` or is missing, and null for a `playbook` entry.
  - `license_changed` is null unless both `license_now` and the recorded `license` are known.
  - GitHub's comparison names at most 300 changed files. When it reaches that number, `error` says so, because `changed_paths` can then miss some.
  - Several problems in one entry are joined with `; ` in `error`.
- `jobs`: `duplicates`, a list of `{ "job", "tools" }` for each job claimed by more than one tool across `upstream`, `builtin` and `local`.
- `skills`: for each `SKILL.md` under `plugins/*/skills/`, outside any `templates/` folder, and for each `.claude/skills/<folder>/SKILL.md`: `name` (front matter, else the folder name), `path`, `description_chars` (length of `description` plus `when_to_use`; without a `description` the first line of the body counts, as it does in Claude Code), `body_lines` (lines after the front matter), `model_invocable` (false when `disable-model-invocation` is true), `has_evals` (an eval case directory named after the skill, or whose name starts with the skill name and a hyphen, exists under the plugin's `evals/`; always false for `.claude/skills/`), `hash` (a sha256 over the names and the bytes of the files in the skill's folder; caches and files whose own name starts with a dot are left out).
- `description_budget`: `limit_per_skill` (1536), `over_limit` (names of skills whose `description_chars` exceeds it).
- `instructions`: one entry per file, `AGENTS.md` and `CLAUDE.md` at the root, that exists: `path`, `lines`, `over_budget` (more than 150 lines).
- `dead_references`: a list of `{ "file", "line", "target" }`. Files that git ignores are not read. A target that starts with `/` and has no file extension is the address of a page and not listed.
  - Relative Markdown links, inline or reference style, whose target does not exist. `http(s)` and other scheme links, `#anchors` and the anchor part of a link are ignored. Links inside fenced code blocks and inline code are not checked.
  - Mentions of `/factory:<skill>` for a skill that does not exist under `plugins/factory/skills/`. Mentions are checked everywhere, including inside code.
  - Scans `*.md` outside `reports/` and `research_notes/` at the root, `.claude/worktrees/`, any `templates/` directory, `.git`, `node_modules`, virtual environments and caches.
- `config`: `present`, `errors` (unknown keys and wrong types, at the top level and one level down, such as `hooks.max_stop_blocks`; or one line when the file is not a JSON object).
- `overdue`: `audit`, `improve` (booleans, by the cadence settings; true when there is no record, as in section 4).
- `prompt_budget`: the text this repository and its plugins put in front of the agent whether or not it is needed, in characters. It follows Claude Code's documentation on [instruction files](https://code.claude.com/docs/en/memory.md) and [skills](https://code.claude.com/docs/en/skills.md), for a session that starts in the root of the repository. Each file counts once, by its real path.
  - `instruction_characters`: the files that load at session start, each with its `path` and `characters`.
    - `CLAUDE.md`, `.claude/CLAUDE.md` and `CLAUDE.local.md`, or `AGENTS.md` and `.claude/AGENTS.md` when there is none of those three.
    - The rules in `.claude/rules/` that have no `paths`.
    - What any of these import with `@path`, up to four hops away.
    - The front matter of a rule and an HTML comment on lines of its own do not count, because Claude Code removes them.
  - `listed`: for each plugin with a manifest, how many skills the model may start and the `characters` of their names, `description` and `when_to_use`, of which at most 1536 count for one skill. The project's own skills and commands, in `.claude/skills/` and `.claude/commands/`, are one entry with a null `plugin`. Skills that only the user may start are left out, as Claude Code leaves them out. A skill with `paths` counts, because the documentation does not say whether it is listed before a file matches.
  - `hook_notes`: for each plugin with a `ROUTING_NOTE`, its length under `per_prompt_characters` or `session_start_characters`, by `routing.reminder`. Both are 0 without a config file, because the hooks then print nothing.
  - `session_start_characters` and `per_prompt_characters`: the sums.
  - `similar_descriptions`: pairs of model-started skills whose descriptions share at least half of their words, with the `overlap`.
  - `limits`: the `budget` settings in force. `over`: one sentence for each limit that is passed, and one when anything is added to every prompt.
  - Not counted: installed plugins, which in a product repository include the factory; files outside the repository; linked folders of rules and commands; the descriptions of subagents; MCP servers; settings that hide a file or a skill; and Claude Code's own text. A listing that is too long for Claude Code loses descriptions, and here it counts in full. `/context` and `/skill-doctor` show what a live session holds.
- `evals`: what was measured.
  - `cases` (a count) and `by_skill`. A case covers a skill when its folder has the skill's name or starts with it and a hyphen, or when the skill is in the case's `tags`. A case goes by the `name` in its `prompt.md`, else by the name of its folder, as it does in the result of `claude plugin eval`.
  - `results`: for each case, the newest `docs/factory/evals/YYYY-MM-DD.json` that holds it: `file`, and `delta`, which is null when the record has no number there. A run of one case on a new day leaves the results of the others as they were.
  - `skills_without_case`, and `unmeasured`: a skill with its `reason`. A skill is measured when at least one of its cases has a number as its `delta` and the skill's `hash` is still the recorded one. Otherwise the reason is `no eval case`, or says for its cases which of these it was: `no recorded result`, `no difference recorded: the run was cut short or had no baseline`, `changed since it was measured`. A record that cannot be read and a case whose name is not text never count, and the reason names the file.
  - `no_gain`: skills whose every case is measured in that sense, with a `delta` of zero or less.
- `handled_by_pull_request`: from `docs/factory/findings.md`, the handled lines that end in ` -> pull request #N`: `total`, `since_last_audit`, and `areas` with a count for each area since the last audit. `counted_by` says how the lines since the last audit were told apart:
  - `commit`: they were not yet handled at the commit that added the newest report.
  - `date`: they are dated after that report. This is used without git, in a shallow clone, and while the report is not committed. It misses a fix for an older finding, because a line carries the date of the finding.
  - null: there is no report, so every line counts.

### `skills/audit/scripts/scout_facts.py`

`scout_facts.py --repo PATH [--offline] [--fixtures DIR] [--today YYYY-MM-DD]`
`scout_facts.py --repo PATH --candidate OWNER/REPO[@SHA] [--path SUBDIR] [--offline] [--fixtures DIR] [--today YYYY-MM-DD]`

Gathers facts for the scouting step of an audit and prints one JSON object. It never writes. Its only network program is `gh`, with a 20-second limit for each call. A failed call becomes a line in `errors`, the facts it would have given are null, and the script goes on. Exit status 0 whenever the script ran, 2 for a usage error. The module docstring lists every key and every call; this section holds what other parts rely on.

- The first form answers "what should this audit look at?". `to_look_at` holds the watchlist lines whose look-again date has come, cut to `scout.max_looked_at`, and `skipped` counts the rest. `feeds` holds what was added, removed and renamed in the official marketplace and in `anthropics/skills` since the day before the last audit. An addition has its name and description, and the list of additions is never cut. `owners` holds, for each job of each upstream, any doubt about its present owner: `archived`, `no push in 90 days`, `no licence detected`. `watchlist.errors` holds the lines that do not fit the format.
- The second form gives facts about one candidate. `checks` takes up six questions of the scorecard: `original`, `age`, `licence`, `maintained`, `no_opaque_code` and `nothing_fetched_at_run_time`. An answer is `pass`, `fail`, `unknown` when a fact is missing, or `read` when the agent has to read before it can answer. The script never passes what nobody has read, so `original` and the last two never say `pass`.
- `to_read` lists every file in the paths used that is not known to be inert, `opaque` those that cannot be read, and `leads` places to start. A `--path` that holds no file is an error.
- Text from a candidate's repository is untrusted. Of its files the output holds shas, sizes and paths, never a line. A path with a character other than a letter, a digit or `._/-` is null, with `path_withheld` true, and the agent reads every file by its sha, so that no file name can run as part of a command. The output holds no star, download or install count, because popularity is no evidence here (decision 0017).
- `--fixtures DIR` answers every call from a file, and `--today` replaces the date. Both exist for tests.

### `skills/improve/scripts/collect_metrics.py`

`collect_metrics.py [--repo-dir PATH] [--github OWNER/NAME] [--days N] [--out-dir DIR] [--transcripts-dir DIR] [--no-network] [--no-write]`

Prints one metrics snapshot (section 6) and writes it to `<out-dir>/<YYYY-MM-DD>.json` (local date, like the other records; `generated_at` inside is UTC). `--out-dir` defaults to `docs/factory/metrics` under the repo and is created when needed. A snapshot from the same day is overwritten. With `--no-write` nothing is written. `--days` defaults to 30.

- `--github` defaults to the GitHub slug of the origin remote. With `--no-network`, without a slug, or when `gh` fails, the `pull_requests` block is null and a note says why. Network calls use `gh` only, with a 20-second limit each. A call that fails is made once more after three seconds, unless GitHub's hourly limit is used up; a note says so.
- Pull requests come from `gh pr list --state merged --limit 200 --search "merged:>=<window start>"`. The commits of at most 100 of them, with the state of their checks, take one more call for each. Where the first state is not a pass, one more call reads the checks of that commit. The checks are not part of the call for the commits, because GitHub would charge about a hundred calls for it. They are not part of the list call, because GitHub refuses a list that asks for the commits of 50 or more pull requests at once. A note is added when the list hits 200, when only the first 100 were looked up, and when some lookups fail; those pull requests are left out of the rate, and `agent_merged` is null when it depends on one of them (section 6).
- Without `--transcripts-dir`, the folders read are `~/.claude/projects/<slug>` for the repository and for each of its git worktrees: folders whose name is the repository's slug followed by `--claude-worktrees-`, and the folders of the paths `git worktree list` prints. The slug is the absolute path with every `/` and `.` replaced by `-`; when that folder does not exist, the path with every character other than a letter or digit replaced by `-` is tried. With `--transcripts-dir`, only that folder is read. If no folder exists the `sessions` block is null. The worktree folder names follow Claude Code's naming as observed for the main checkout; they have not been checked against a real worktree session.
- Every `*.jsonl` file in those folders and below them is read, which includes the transcripts of subagents. Files last modified before the window are skipped, and so are lines whose `timestamp` is before the window. Lines without a timestamp count.
- Transcript files are not a documented interface, so every field read from them is optional, a malformed line is skipped and a parse failure yields null, never an error.
- Without `.factory/config.json` the default alarm settings are used and a note says so.
- The previous snapshot for the alarms is the newest other `YYYY-MM-DD.json` file in the out directory.
- Notes never contain a path, a token or `gh` output.

The module exposes pure functions that the tests call with canned data: `summarize_pull_requests(prs, first_check_conclusions, now, days)` returns the `pull_requests` block, `summarize_transcripts(records)` the `sessions` block, `summarize_findings(text, now, days)` the `findings` block, `compute_fingerprint(repo_dir)` the `fingerprint` block, and `evaluate_alarms(snapshot, previous, alarms_config)` a tuple `(alarms, notes)` of two lists of strings. All network access goes through one function, `run_gh(args)`, which tests replace.

### `scripts/checks.py` (a template, runs in the product repo)

The docstring is the contract: the form of `.factory/checks.json`, the commands `run`, `plan`, `record` and `gate`, and the exit status. Decision 0024 has the reasons.

- The content of a file is its git blob and mode, taken from the work tree for `run` and `plan` and from `HEAD` for `gate`. Files that git ignores are not inputs.
- Passes, reviews and proof are kept in `factory-checks/` in the common git directory, so every worktree of a clone shares them and none is committed. Entries older than 30 days are deleted.
- Proof belongs to the branch's own change to the files under `proof`: merging the default branch keeps it, and another edit to one of those files ends it.
- Known limits: git hides an edit to a file marked `skip-worktree`, so the script does not see it. A later commit needs a review only when the commits after the last reviewed one add and delete more than `unreviewed_lines` lines together, so a short fix that was not reviewed passes. The evidence is checked for being there, being newer than the change and having no failed step. Whether a picture shows the right thing is for the reader.

### `scripts/verify` (factory repo)

`scripts/verify [--quick | --manifests]`. With no option it runs `check_repo.py`, the unit tests and then the manifest step. The test files run side by side, except `tests/test_hooks.py`, which runs alone after them: it measures how fast the hooks answer, and the other files slow the machine down. `--quick` leaves the manifest step out. `--manifests` runs only that step: `claude plugin validate --strict` on the repository root and on every folder under `plugins/` that has a manifest. Every file named `test*.py` under `tests/` runs in a process of its own and has to hold a test: from Python 3.12 on, a file without one fails the check.

The step looks for Claude Code in this order: `CLAUDE_BIN`; then `CLAUDE_CODE_EXECPATH`, which Claude Code sets in the sessions it starts and which is not a documented interface; then `claude` on `PATH`. When `CLAUDE_BIN` is set, nothing else is tried. A path or a command that exists but cannot run counts as not found. When no command is found the step fails with exit 1. It never skips, because a skipped check reads as a passed one. CI installs the version pinned in `.github/claude-code/package-lock.json`. `npm ci` checks every package against the hash in that file and runs no install script, and the workflow then runs by name the one script of the Claude Code package that puts the binary in place. To move to a newer version, change the version in `.github/claude-code/package.json` and write the lock file again with `npm install --package-lock-only --ignore-scripts`.

### `scripts/run_evals.py` (factory repo)

`scripts/run_evals.py [--plugin DIR] [--case GLOB] [--runs N] [--max-cost-usd N] [--out-dir DIR] [--from-json FILE]`

Runs the built-in `claude plugin eval` on the plugin (default `plugins/factory`, at most 5 dollars at list price) and writes `docs/factory/evals/<YYYY-MM-DD>.json` (section 6). Every run spends the user's plan usage, so an agent runs it only when the user or an improvement cycle asks for it. Claude Code asks once for each folder whether it is trusted, and that answer is the user's. The script passes no flag that gives it. Until the folder is trusted, a run without a terminal is refused.

- Claude Code is looked up as `scripts/verify` does it.
- The command keeps the terminal, so that the user can read and answer its questions. That is why this script, unlike the others, prints lines instead of JSON and sets no time limit on that call.
- The full result, with excerpts and local paths, stays in `<plugin>/evals/results/<timestamp>/`, which git ignores. The script prints the path of its `report.html`.
- Each recorded case names the skills it covers and the `hash` each one had. Both come from `audit_facts.py --offline`, so each fact has one implementation. The script asks it before the run, so a skill that is edited during the run does not count as measured. If it fails, no case is run.
- `--from-json` turns an existing result into a record and runs nothing. The hashes are then those of that moment, so record a result before its skills change.
- When today's record exists, a case that ran again replaces the one of the same name and the others stay. The totals are then null, because the totals of one run do not describe a merged list.
- The exit status is that of the command. When no record is written, one line on stderr says why and the status is not 0.

### `scripts/check_repo.py` (factory repo)

`check_repo.py [--repo PATH]`

`--repo` defaults to the parent of the script's directory. Prints one `path: problem` line per problem and exits 1 if there are any; otherwise prints one line with the number of checks that ran and exits 0. A check whose input file does not exist is skipped, except `.claude-plugin/marketplace.json` and `CHANGELOG.md`, which are required.

Shared facts come from running `plugins/factory/skills/audit/scripts/audit_facts.py`, located relative to `check_repo.py`, with `--repo <repo> --offline`, so each fact has one implementation. Each of these becomes a problem: a duplicate job, a skill whose `description_chars` exceeds 1,536, a skill body over 500 lines, an instruction file over budget, a dead reference, a config error, and an upstream whose `pin_mismatch` is true.

Its own checks:

- Every `*.json` file parses, outside `.git`, `node_modules`, `reports`, `research_notes`, `.claude/worktrees` and any `results` folder under an `evals` folder.
- `.claude-plugin/marketplace.json` has `name`, `owner.name` and a `plugins` list. Each plugin has `name` and `source`. A string source starts with `./`, exists, and holds `.claude-plugin/plugin.json`. An object source has a `source` kind, a `repo` or `url`, and a `sha` of 40 lowercase hex characters.
- Each `plugins/*/.claude-plugin/plugin.json` has a kebab-case `name`, a `version` of the form N.N.N and a non-empty `description`.
- Each `SKILL.md` under `plugins/*/skills/`, outside any `templates/` folder, has front matter with `name` and `description`, and the name equals its folder name.
- Each `plugins/*/hooks/hooks.json` parses, and every `${CLAUDE_PLUGIN_ROOT}/...` path named in a `command` exists in that plugin.
- Every `toolbox.json` `local` entry whose name has the form `<plugin>:<skill>` names an existing folder `plugins/<plugin>/skills/<skill>/`. Other names are skipped.
- Every folder directly under `plugins/*/evals/` other than `results` has a `prompt.md` and at least one `*.md` file in `graders/`.
- For each plugin, `CHANGELOG.md` has a line that starts with `## <version>` for its `plugin.json` version, not followed by another digit or dot.
- `scripts/gen_docs.py --repo <repo> --check`, located beside `check_repo.py`, passes. When it exits non-zero, each of its output lines is a problem.

All subprocesses run with the current Python interpreter and a 120-second limit.

### `scripts/gen_docs.py` (factory repo)

`gen_docs.py [--repo PATH] [--check]`

`--repo` defaults to the parent of the script's directory. Regenerates the text between `<!-- generated:NAME:start -->` and `<!-- generated:NAME:end -->` markers:

| Block | File | Content |
|---|---|---|
| `adr-index` | `docs/adr/README.md` | Table `\| # \| Decision \| Status \|`, one row per `docs/adr/NNNN-*.md` (four digits), sorted by number. `#` links the file, such as `[0001](0001-record-decisions.md)`. Decision is the first `# ` heading, else the slug. Status is the front matter `status:` value, else `accepted`. |
| `experiment-index` | `docs/factory/experiments/README.md` | Table `\| # \| Experiment \| Status \| Opened \| Closed \|` from the front matter keys `id`, `title`, `status`, `opened`, `closed` of each `docs/factory/experiments/NNNN-*.md`, sorted by number, the number (`id`, else the file number) linked to the file. With no records, the single line `No experiments recorded yet.` |
| `toolbox-tools` | `docs/toolbox.md` | Table `\| Tool \| Kind \| What it is \| Jobs \|`, one row per `toolbox.json` entry in file order (`upstream`, `builtin`, `local`). Tool is the name in backticks, Kind is `upstream`, `built-in` or `local`, What it is is `what` (empty when absent), Jobs are joined with `, `. |
| `toolbox-upstreams` | `docs/toolbox.md` | Table `\| Upstream \| Source \| Version tracking \| Reviewed pin \| Licence \| Required \| Last reviewed \|`. Source is `repo`, Reviewed pin is the first 7 characters of `pinned_sha` in backticks, Required is `yes` or `no`. |
| `upstream-plugins` | `plugins/factory/skills/setup/upstream-plugins.md` | Table `\| Plugin \| Needed \| Install command \| Used for \|`: every `upstream` entry (Needed is `required` or `optional`) except those with `tracking` `playbook`, which are not plugins, then every `builtin` entry with an `install` key (Needed is `recommended`). The install command is in backticks; Used for is the jobs joined with `, `. |

- `|` inside cell text is escaped as `\|` and runs of whitespace become one space. Output is deterministic.
- A missing target file, a target without its marker pair, or a missing or unreadable `toolbox.json` is a problem. It is printed as `path: problem` and the exit status is 1 in both modes.
- With `--check` nothing is written. Each file whose blocks would change is printed as a `path: problem` line and the exit status is 1; otherwise 0.
- Without `--check` only files whose content changes are rewritten, each with one `wrote path` line.

## 6. Record formats

Front matter is a block of `key: value` lines between two `---` lines at the top of the file. Values are plain strings; lists are comma-separated.

**Audit report**, `docs/factory/audits/YYYY-MM-DD.md`. A second report on the same day gets a letter after the date, `YYYY-MM-DDb.md`, and counts as the newer one:

```
---
date: 2026-12-13
claude_code_version: 2.1.345
upstream_shas: mattpocock-skills=49dd158d1076134a641b33efb035946536778336, pstack=67f6abcbeaa4b549c30f7fd7074424b3f747dcab
findings: 3
---
```

**Experiment record**, `docs/factory/experiments/NNNN-slug.md`:

```
---
id: 0001
title: Short name of the change
status: proposed
opened: 2026-12-13
closed:
touches: plugins/factory/skills/intake/SKILL.md
---
```

`status` is one of `proposed`, `running`, `adopted`, `rejected`, `inconclusive`, `no-change`. A cycle that finds nothing worth changing still writes a record, with status `no-change`.

**Design record**, `docs/design/<slug>/` (product repo): eight files, one for each stage, copied from `plugins/factory/skills/design/templates/`. `1-frame.md` starts with `size: medium`, `large` or `xlarge`, and `6-surface.md` with `direction: new` or `inherited`. `1-frame.md` and `3-define.md` each hold `confirmed: YYYY-MM-DD`, the date of the owner's yes to that table. `5-skeleton.md` holds `inspected: YYYY-MM-DD`, the date a subagent in a fresh context inspected the skeleton. `6-surface.md` holds `critiqued: YYYY-MM-DD` when its direction is `new`, the date the critic looked at the rendered directions, and `8-qa.md` holds it for the critic's look at the built screens. `7-handoff.md` ends with the brief for the build, and `AGENTS.md` beside the pages leads a build session to it. `mockups/` holds the screens as HTML; every STATE row names its mockup. `README.md` is the record's index, printed by the check with `--index` after each stage and never edited by hand. The folder `shots/` beside them holds the screenshots. Nothing in a record identifies a real person. `tests/fixtures/design-record/` holds a complete, invented example, and a test runs the check on it.
**Launch report**, `docs/factory/launch/YYYY-MM-DD.md` (product repo): written by the `launch-check` skill. The first line says whether to launch and that this is not legal advice. Six headings follow: `## Blocks the launch`, `## Can wait`, `## For the owner to decide`, `## Needs a lawyer`, `## Not checked` and `## Checked`. The last one names the commit, the areas that applied and the date the rules were read. A second report on the same day gets a suffix.

**Findings inbox**, `docs/factory/findings.md`: two headings, `## Open` and `## Handled`, each a list of lines in the form `- YYYY-MM-DD | area | what happened | where it happened | caught by`. Caught by is `check`, `review`, `walkthrough`, `owner` or `after merge`: the step that found the fault. Lines written before 0.7.0 have no such field. A handled line ends with ` -> experiment NNNN`, ` -> pull request #N` when a defect fix or an owner request settled it, or ` -> dropped: reason`.

**Watchlist**, `docs/factory/watchlist.md` (factory repo only): three headings, `## Watching`, `## Rejected` and `## Closed`, each a list of lines in the form `- YYYY-MM-DD | candidate | job | verdict | look again | why`. The verdict is `watch` or `proposed` under Watching, `rejected` under Rejected and `adopted` under Closed. Look again is `never`, a date, or a date followed by `, or when <condition>`. `plugins/factory/skills/audit/scout.md` says who writes a line and when.

**Eval result**, `docs/factory/evals/YYYY-MM-DD.json` (factory repo only): written by `scripts/run_evals.py` (section 5). It holds names, numbers and hashes only: `schemaVersion`, `claudeVersion`, `partial`, `partialReason`, `costUsd`, `aggregates` (`overallScore`, `casesPassed`, `casesTotal`, `meanDelta`) and `cases`, each with its `name`, its `score` and `delta` under `aggregates`, and `skills`, which maps each skill the case covers to the `hash` it had when it was measured. A `delta` is the score with the plugin minus the score without it. A field the result did not give is null. So are `score` and `delta` when the run was cut short or the cost ceiling skipped one of the case's judges, because [such results are not comparable](https://code.claude.com/docs/en/plugin-evals.md).

**Metrics snapshot**, `docs/factory/metrics/YYYY-MM-DD.json`:

```json
{
  "schema": 1,
  "generated_at": "2026-12-13T21:00:00Z",
  "window_days": 30,
  "fingerprint": { "config_hash": "sha256 hex", "files": 12, "factory_version": "0.1.0" },
  "pull_requests": {
    "merged": 0, "agent_merged": 0,
    "first_pass_ci_rate": null, "first_pass_rated": 0, "median_hours_to_merge": null,
    "reverts": 0, "revert_rate": null,
    "lines_added": 0, "lines_deleted": 0,
    "reviews": { "recorded": 0, "median_rounds": null, "most_rounds": null }
  },
  "findings": { "open": 0, "handled": 0, "caught_by": { "check": 0, "review": 0, "walkthrough": 0, "owner": 0, "after merge": 0, "not said": 0 } },
  "sessions": { "sessions": 0, "user_prompts": 0, "input_tokens": 0, "output_tokens": 0, "cache_read_tokens": 0, "cache_creation_tokens": 0, "by_branch": {} },
  "per_merged_pr": { "user_prompts": null, "output_tokens": null },
  "alarms": [],
  "notes": []
}
```

- `fingerprint.config_hash` is a sha256 over the sorted relative paths and content hashes of, when present: `AGENTS.md`, `CLAUDE.md`, `CODING_STANDARDS.md`, `.factory/config.json`, `toolbox.json`, `.claude-plugin/marketplace.json` (the last two hold the upstream pins), everything under `.claude/`, and everything under `plugins/*/skills/` and `plugins/*/hooks/`. Files named `settings.local.json` or `.DS_Store`, `*.pyc` files, `__pycache__` folders and `.claude/worktrees/` are left out. `files` is the number of files hashed. Two snapshots with the same hash were taken under the same setup.
- `factory_version` is the `version` in `plugins/factory/.claude-plugin/plugin.json` when the repo contains it, else null.
- Only pull requests merged within `window_days` before `generated_at` count.
- An agent pull request is one labelled `agent`, or with a `Co-Authored-By:` line naming Claude in the message of one of its first 100 commits. The settings template turns that line off, so in a repository the factory set up the label is the only signal.
- `agent_merged` is null, with a note, when a merged pull request has no such label and its commits were not read, because the lookup failed or was not made. A number that is too low would be worse than none.
- `first_pass_ci_rate` is the share of merged pull requests whose first push passed every check. The first push is the oldest of the first 100 commits with a check result, because a lane commits several times before it pushes. A result other than `SUCCESS` counts as not passing, unless every check that did not pass was cancelled or is a GitHub Actions job without a single step, which is how a job that never started looks. A commit with 50 checks or more is taken at its word. Such a result says nothing about the code. That pull request is left out of the rate, and so is one with no result on those commits. A note gives the number of the first kind. `first_pass_rated` is the number of pull requests in the rate.
- `reviews` reads the line `Review: <N> rounds` in the description of the merged pull requests. `recorded` is the number that have it.
- `findings` is null without a findings inbox. `open` and `handled` count every line; `caught_by` counts the lines of both headings dated within the window, by their last field.
- A revert is a merged pull request whose title starts with `Revert` or whose body contains `This reverts commit`.
- Rates are null when their denominator is zero. Rates are rounded to 4 decimals; `median_hours_to_merge` and `per_merged_pr` values to 2.
- In `sessions`, every `*.jsonl` file in the transcript folder and below it is read, so the token counters include what subagents used. Assistant usage counts once per `requestId` (one API response can span several lines), falling back to `message.id`. When several lines share one, the largest value of each counter is kept.
- A user prompt is a message a person typed in the main conversation: a `user` line whose message content is non-empty text, or a list with a `text` item and no `tool_result` item. Lines marked `isMeta`, `isSidechain` (a subagent's brief) or `isCompactSummary` do not count. Nor do lines whose `origin.kind` is anything but `human`, or whose text starts with `[Request interrupted` or `<task-notification`. The transcript format is Claude Code's own and not a documented interface, so the audit checks that these rules still fit.
- `sessions` counts distinct `sessionId` values. `by_branch` maps each `gitBranch` value to the same counters; lines without a branch count only in the totals.
- `per_merged_pr.user_prompts` and `per_merged_pr.output_tokens` are the session totals divided by `pull_requests.merged`. They are null when either block is null or no pull request was merged.
- `evaluate_alarms` returns no alarm, and one note, when the `pull_requests` block is null or `merged` is below `alarms.min_prs`. Otherwise it raises one alarm string for each of: `first_pass_ci_rate` below `first_pass_ci_rate_min`; `revert_rate` above `revert_rate_max`; `first_pass_ci_rate` lower than the previous snapshot's by more than `relative_drop` as a fraction of the previous value. The drop alarm needs a previous snapshot with at least `min_prs` merged pull requests and a non-null, non-zero `first_pass_ci_rate`. The two alarms on the rate also need `first_pass_rated` to be at least `alarms.min_prs`. The config hashes need not match.
