# Playbook: Python

Fill these in from what `detect_repo.py` found. Prefer the tools the repository already uses. Add a tool only where a row below has nothing behind it.

## `.factory/checks.json`

`scripts/verify` runs the checks in this file, each once for each state of its inputs. [Checks](checks.md) says how to fill it.

| Mode | Runs | Target time |
|---|---|---|
| `--quick` | format check, lint, type check, unit tests that do not need services | about a minute |
| full | everything in quick, the whole test suite, import contracts, the secret scan | whatever CI allows |

A typical pair, using Ruff, a type checker and pytest:

```json
"shared": ["pyproject.toml", "uv.lock", "conftest.py"],
"checks": [
  { "name": "format", "run": "ruff format --check .", "inputs": ["**/*.py"] },
  { "name": "lint", "run": "ruff check .", "inputs": ["**/*.py"] },
  { "name": "types", "run": "mypy .", "inputs": ["**/*.py", "**/*.pyi"] },
  { "name": "unit", "run": "pytest -q -m 'not slow and not integration'", "inputs": ["src/**", "tests/**"] },
  { "name": "tests", "run": "pytest -q", "inputs": ["src/**", "tests/**"], "quick": false },
  { "name": "imports", "run": "lint-imports", "inputs": ["**/*.py"], "quick": false },
  { "name": "secrets", "run": "betterleaks git . --redact --ignore-gitleaks-allow --report-format json --report-path -", "inputs": ["**"], "varies_with": "git rev-list HEAD", "quick": false }
]
```

Swap `mypy .` for `pyright` if that is what the repository uses. Use the repository's runner (`uv run`, `poetry run`) in front of each command when it has one.

[Security checks](git-github.md#security-checks) covers the secret scan in the last line, the one before each push and the dependency audit in CI. Read that section even when the repository has no GitHub remote.

## Lint rules that carry the coding standards

Add to the Ruff `select` list in `pyproject.toml`:

| Rule | What it enforces |
|---|---|
| `ERA001` | no commented-out code |
| `FIX` | no `TODO`, `FIXME`, `XXX` or `HACK` comments; open an issue instead |
| `PGH003` | no blanket `# type: ignore`; name the error code |
| `PGH004` | no blanket `# noqa`; name the rule |
| `RUF100` | no suppression that suppresses nothing |
| `S` | the security family. It flags known risky calls: a weak random number, a hard-coded password, a broken hash or cipher, `pickle`, unsafe `yaml.load`, the standard library's XML parsers, SQL built from strings, Jinja2 without autoescape. It says nothing about CBC, `lxml` or a slow regular expression |

Turn `S101` off for the test folder under `per-file-ignores`, because pytest tests are made of `assert`. Check each rule code against the installed Ruff version before committing the config. Ruff has no custom-rule plugins, so a project-specific mistake becomes a small test or an AST script under `scripts/checks/`, added as a check.

## Types

Turn on strict mode in the type checker (`strict = true` for mypy, `typeCheckingMode = "strict"` for pyright). In an existing codebase where that produces hundreds of errors, enable it per package and list the remaining packages as tickets.

## Risk paths

Add the files that now decide a check to `risk_paths`: `**/pyproject.toml`, and `.importlinter` if the next section creates it. A new dependency then takes the full lane too.

## Architecture as import contracts

If the code has layers, state them in `.importlinter` so the build enforces them:

```ini
[importlinter]
root_package = <package>

[importlinter:contract:layers]
name = Layers point inward
type = layers
layers =
    <package>.entrypoints
    <package>.adapters
    <package>.application
    <package>.domain

[importlinter:contract:unit-tests-stay-pure]
name = Unit tests do not import adapters
type = forbidden
source_modules = tests.unit
forbidden_modules = <package>.adapters
```

Copy the same rules, in words, into the Architecture section of `CODING_STANDARDS.md` and the table in `docs/architecture.md`. If the code has no layers yet, do not invent them here; note it as a design question for the user.

## CI

In `.github/workflows/verify.yml`, before the Verify step, add a Python setup step and the install command. Pin the action to a full commit SHA: read the latest release tag with `gh api repos/actions/setup-python/releases/latest --jq .tag_name`, then its SHA with `gh api repos/actions/setup-python/git/ref/tags/<tag> --jq .object.sha`, and keep the tag as a trailing version note on the same line.

Install with lifecycle hooks off where the tool allows it, and from the lockfile only (`uv sync --frozen`, `pip install --require-hashes -r requirements.txt`).

## Dependency updates

Add a `pip` (or `uv`) entry to `.github/dependabot.yml` with a weekly interval.
