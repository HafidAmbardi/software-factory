# Playbook: checks and proof

`scripts/verify` runs what `.factory/checks.json` lists, through `scripts/checks.py`. A check is skipped only when the same command has already passed on the same content of all its inputs. So the list of inputs decides both speed and safety. The docstring of `scripts/checks.py` is the contract of the file.

## Fill in the checks

1. One entry for each format, lint, type, test and build command, for each package. Small checks with few inputs save more than one large check.
2. `inputs` holds every file the command reads, also those outside its package: fixtures that another language owns, a generated contract, a linked package. Look for them with a search for `../` in the tests. A test that walks the whole repository has the input `**`.
3. `shared` holds what changes every answer: tool versions and the root lockfile.
4. `inert` holds files that no listed check needs, such as notes and records. Leave out a file you are not sure of. A file that nothing names runs every check, which is slow and safe.
5. `"quick": false` goes on what takes minutes. Where the test runner can pick the tests related to a change, as `vitest run --changed` does, add it as a second check with `"quick": "only"`: the quick run takes the related tests, the full run the whole suite. "Related" follows imports only: list the tests that open another file by its path, and name them in a quick check of their own. `max_age_hours` goes on a check that asks the outside world, such as an advisory scan. `varies_with` goes on a check that compares with another commit. `"alone": true` goes on a check that writes tracked files. What writes files that git ignores and a check reads belongs in `setup`.
6. A check that passes when its tool is missing is remembered as a pass. Put a test for each such tool in `setup`, so that the run fails instead.

## Prove the inputs

Copy only the files of one check's `inputs` and `shared`, with the installed packages, to an empty folder, and run its command there. A check that fails there reads a file you did not list. Do this for each check whose `inputs` is not `**`.

Done when every check passes on its own inputs, and a second `scripts/verify` runs nothing.

## Find the waste

Run `scripts/verify` twice in a fresh worktree and read the seconds. Three things often cost more than the tests:

- A compile cache that holds the path of the checkout, so each worktree starts cold. For Go, set `GOFLAGS=-trimpath` for everybody.
- A build whose output is thrown away. `go build ./...` links every program each time, also when nothing changed. `go list -export ./...` compiles the same packages without linking.
- Whole-program checks in a commit hook. A hook keeps what reads only the staged files, and secrets. The gate covers the rest before a pull request.

## Say what needs proof

`proof.screens` lists the files that decide what a person sees. `proof.behaviour` lists those that decide what the application does without a screen. Take out tests, generated code and fixtures with `!`. Add `.factory/proof/` to `.gitignore`: the lanes keep the pictures and the review results there, and the gate judges committed files only. `pull_requests.gate` in `.factory/config.json` makes the guard refuse a pull request without its checks, its review or this proof.
