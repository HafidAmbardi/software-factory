# Coding standards

Reviewers check every change against this file. Where a tool enforces a rule, the tool is named, so the machine catches it first. Add a rule here only when no tool can enforce it.

## Comments

Delete a comment unless it is one of these five kinds:

1. A legal or licence header.
2. An explanation of behaviour forced on this code by something it cannot change: an outside dependency, a platform, a vendor or a protocol. A surprise in our own code gets no comment. The code is renamed, extracted, typed or redesigned until the surprise is gone.
3. A formatter or linter suppression that names the rule and gives the reason. Suppress a rule only when it is wrong for that line, never because it is inconvenient.
4. A doc comment that defines the contract of a public interface. In this repository that means the module docstring of a script or hook, which states its command line or its hook contract.
5. A link to an issue or a specification that explains a constraint the code cannot express.

When unsure whether a comment qualifies, delete it. `TODO` comments are not on the list: open an issue.

Before deleting a comment that says "do not change this" or "keep in sync with", turn it into something a machine checks: a type, a test or a lint rule.

This list follows the comment rule in Lauren Tan's pstack. [Decision 0007](docs/adr/0007-comment-keep-list.md) has the evidence.

## Python

- Python 3.9-compatible, standard library only, `from __future__ import annotations` first, type hints on every function, `argparse` for command lines.
- A script prints one JSON object to stdout. Findings go in the JSON; the exit status says only whether the script ran, unless `docs/reference.md` says otherwise for that script.
- A script never prints an absolute path that contains a home directory, a token, or the content of an environment variable.
- Every `subprocess` call has a timeout and takes its arguments as a list. There are three exceptions. The verify command and the gate are shell strings by design, so are the commands in `.factory/checks.json`, and the `claude plugin eval` call in `scripts/run_evals.py` has no time limit, because it waits for a person.
- A hook never lets an exception escape. A broken hook exits 0 in silence, because it must not block work.
- Internal helpers have no docstring. Their names say what they do.

## Skills

- The description says what the skill does and when to use it, in at most 1,536 characters together with `when_to_use`. `scripts/check_repo.py` enforces the limit.
- `SKILL.md` stays under 500 lines. Detail that only some runs need goes in a sibling file the skill links to.
- Each step ends with a completion test: "Done when ...".
- A skill names the upstream skill that does a step. It does not restate that skill's method.
- Instructions state facts and reasons in plain sentences, without capital letters for emphasis.
- Text that a hook adds to a session is worded as facts about the repository, not as orders.

## Architecture

- `docs/reference.md` is the contract between skills, hooks, scripts and tests. Code and contract change in the same pull request.
- Each fact has one implementation. `scripts/check_repo.py` reads shared facts from `audit_facts.py` instead of computing them again.
- Scripts that ship in the plugin work in any product repo. Scripts under `scripts/` are for this repository only.
- One job has one owner in `toolbox.json`. `scripts/check_repo.py` enforces it.

## Tests

- Test behaviour through the public interface: the command line of a script, or the stdin and exit status of a hook.
- A bug fix starts with a test that fails because of the bug.
- Tests use `unittest`, build their fixtures in temporary directories and never touch the network.
- Never change a test only to make it pass. If the expected behaviour changed, say so in the pull request.

## Writing

- Docs use the words in `GLOSSARY.md`.
- Plain declarative sentences. Say what a thing does and why, once, in the place a reader would look for it.

## Changes

- One purpose per pull request.
- A change in behaviour comes with a changelog entry and a version bump. Stacked pull requests that land together share one bump, in the last of them. Until then their entries sit under `## Unreleased`.
- A change to the setup also comes with an experiment record, unless it is an owner request or a defect fix. `AGENTS.md` has the rule.
- A new upstream tool needs a row in `toolbox.json` with the commit that was read and what was read.
