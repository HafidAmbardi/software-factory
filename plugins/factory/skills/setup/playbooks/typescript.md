# Playbook: TypeScript and JavaScript

Fill these in from what `detect_repo.py` found. Prefer the tools and scripts the repository already has. Add a tool only where a row below has nothing behind it.

## `.factory/checks.json`

`scripts/verify` runs the checks in this file, each once for each state of its inputs. [Checks](checks.md) says how to fill it.

| Mode | Runs | Target time |
|---|---|---|
| `--quick` | type check, lint, unit tests | about a minute |
| full | everything in quick, the whole test suite, boundary rules, the secret scan, the build and a scan of its output | whatever CI allows |

A typical pair, with the repository's package manager in place of `pnpm`:

```json
"shared": ["package.json", "pnpm-lock.yaml", "tsconfig.json", "vite.config.*"],
"setup": ["pnpm install --frozen-lockfile --silent"],
"checks": [
  { "name": "types", "run": "pnpm exec tsc --noEmit", "inputs": ["src/**", "tests/**"] },
  { "name": "lint", "run": "pnpm exec eslint .", "inputs": ["src/**", "tests/**", "eslint.config.*"] },
  { "name": "related", "run": "pnpm exec vitest run --changed origin/main", "inputs": ["src/**", "tests/**", "vitest.config.*"], "varies_with": "git rev-parse origin/main", "quick": "only" },
  { "name": "unit", "run": "pnpm exec vitest run", "inputs": ["src/**", "tests/**", "vitest.config.*"], "quick": false },
  { "name": "boundaries", "run": "pnpm exec depcruise src", "inputs": ["src/**"], "quick": false },
  { "name": "secrets", "run": "betterleaks git . --redact --ignore-gitleaks-allow --report-format json --report-path -", "inputs": ["**"], "varies_with": "git rev-list HEAD", "quick": false },
  { "name": "build", "run": "pnpm run build && test -d dist && betterleaks dir dist --redact --ignore-gitleaks-allow --report-format json --report-path -", "inputs": ["src/**", "public/**"], "quick": false }
]
```

Where `package.json` already has `typecheck`, `lint` and `test` scripts, call those instead.

[Security checks](git-github.md#security-checks) covers the two `betterleaks` lines, the scan before each push and the dependency audit in CI. Read that section even when the repository has no GitHub remote.

Put the folder the build writes in place of `dist`. A key in an untracked `.env` file that a public prefix such as `VITE_` copies into the bundle is never in git, so only the second scan sees it, and only on a machine that builds with the real values. `test -d` is there because Betterleaks passes a folder that does not exist. Confirm `betterleaks dir` with `betterleaks --help` before committing that line.

A key that is meant for the browser can be reported too. Its fingerprint holds the file name and the line in the bundle, and both change with the build, so `.betterleaksignore` is no help. Allow the value itself in `.betterleaks.toml`, and add `--config .betterleaks.toml` to every `betterleaks` command, the one in `scripts/pre-push` included. Do not use `--disable-rule` for this: one rule matches both the public `anon` key of Supabase and its `service_role` key, which skips row level security.

```toml
[extend]
useDefault = true

[[allowlists]]
regexes = ['''^<the public value>$''']
```

## Lint rules that carry the coding standards

| Rule | Plugin | What it enforces |
|---|---|---|
| `no-warning-comments` | ESLint core | no `TODO` or `FIXME` comments; open an issue instead |
| `@typescript-eslint/ban-ts-comment` with `allow-with-description` | typescript-eslint | no bare `@ts-ignore` or `@ts-expect-error` |
| `eslint-comments/no-unlimited-disable` | eslint-plugin-eslint-comments | no blanket `eslint-disable` |
| `eslint-comments/require-description` | eslint-plugin-eslint-comments | every suppression says why |
| `eslint-comments/no-unused-disable` | eslint-plugin-eslint-comments | no suppression that suppresses nothing |
| `regexp/no-super-linear-backtracking`, `regexp/no-super-linear-move` | eslint-plugin-regexp | the simplest cases of a regular expression that crafted input can make very slow |
| `security/detect-unsafe-regex` | eslint-plugin-security | the same, by a cruder test; the first to drop if it is noisy |
| `security/detect-possible-timing-attacks` | eslint-plugin-security | no `if` that compares a variable called `token`, `secret`, `password`, `hash` or the like with `===`; use a constant-time comparison instead. It misses `return a === b`, `req.token` and a variable called `signature` |
| `security/detect-eval-with-expression` | eslint-plugin-security | no `eval` of anything but a fixed string |

eslint-plugin-regexp 3.3.3 (MIT, for ESLint 9.38 or later) and eslint-plugin-security 4.2.1 (Apache-2.0) are free and need no network. The lockfile pins them. Set their rules to `error`, because the recommended config of eslint-plugin-security only warns. Leave `security/detect-object-injection` off: it reports every `object[key]` with a variable key, and how much of that is noise on real code is not known.

Check each rule name against the installed plugin versions before committing the config. A project-specific mistake becomes a custom ESLint rule under `eslint-rules/` whose message says what is wrong, why, and what to do instead.

## Types

`"strict": true` and `"noUncheckedIndexedAccess": true` in `tsconfig.json`. In an existing codebase where that produces hundreds of errors, enable it per package and list the rest as tickets.

## Risk paths

Add the files that now decide a check to `risk_paths`: `**/eslint.config.*`, `**/tsconfig*.json`, and `.dependency-cruiser.*` if the next section creates it.

## Architecture as boundary rules

If the code has layers, state them so the build enforces them, with dependency-cruiser (`.dependency-cruiser.cjs`) or eslint-plugin-boundaries. The minimum set:

- domain code imports nothing from adapters or entry points;
- only the adapter for a service imports that service's client library;
- unit tests do not import adapters.

Copy the same rules, in words, into the Architecture section of `CODING_STANDARDS.md` and the table in `docs/architecture.md`. If the code has no layers yet, do not invent them here; note it as a design question for the user.

## CI

In `.github/workflows/verify.yml`, before the Verify step, add a Node setup step and the install command. Pin the action to a full commit SHA: read the latest release tag with `gh api repos/actions/setup-node/releases/latest --jq .tag_name`, then its SHA with `gh api repos/actions/setup-node/git/ref/tags/<tag> --jq .object.sha`, and keep the tag as a trailing version note on the same line.

Install from the lockfile with lifecycle scripts off (`pnpm install --frozen-lockfile --ignore-scripts`, `npm ci --ignore-scripts`). If a dependency needs its install script, allow that one package by name.

## Dependency updates

Add an `npm` entry to `.github/dependabot.yml` with a weekly interval.
