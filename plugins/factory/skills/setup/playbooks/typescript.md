# Playbook: TypeScript and JavaScript

Fill these in from what `detect_repo.py` found. Prefer the tools and scripts the repository already has. Add a tool only where a row below has nothing behind it.

## `scripts/verify`

| Mode | Runs | Target time |
|---|---|---|
| `--quick` | type check, lint, unit tests | about a minute |
| full | everything in quick, the whole test suite, boundary rules, the build | whatever CI allows |

A typical pair, with the repository's package manager in place of `pnpm`:

```sh
quick() {
  pnpm exec tsc --noEmit
  pnpm exec eslint .
  pnpm exec vitest run --changed
}

full() {
  pnpm exec tsc --noEmit
  pnpm exec eslint .
  pnpm exec vitest run
  pnpm exec depcruise src
  pnpm run build
}
```

Where `package.json` already has `typecheck`, `lint` and `test` scripts, call those instead.

## Lint rules that carry the coding standards

| Rule | Plugin | What it enforces |
|---|---|---|
| `no-warning-comments` | ESLint core | no `TODO` or `FIXME` comments; open an issue instead |
| `@typescript-eslint/ban-ts-comment` with `allow-with-description` | typescript-eslint | no bare `@ts-ignore` or `@ts-expect-error` |
| `eslint-comments/no-unlimited-disable` | eslint-plugin-eslint-comments | no blanket `eslint-disable` |
| `eslint-comments/require-description` | eslint-plugin-eslint-comments | every suppression says why |
| `eslint-comments/no-unused-disable` | eslint-plugin-eslint-comments | no suppression that suppresses nothing |

Check each rule name against the installed plugin versions before committing the config. A project-specific mistake becomes a custom ESLint rule under `eslint-rules/` whose message says what is wrong, why, and what to do instead.

## Types

`"strict": true` and `"noUncheckedIndexedAccess": true` in `tsconfig.json`. In an existing codebase where that produces hundreds of errors, enable it per package and list the rest as tickets.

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
