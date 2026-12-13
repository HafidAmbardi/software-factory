# Coding standards

Reviewers check every change against this file. Where a linter enforces a rule, the rule is named, so the machine catches it first. Add a rule here only when no tool can enforce it.

## Comments

Delete a comment unless it is one of these five kinds:

1. A legal or licence header.
2. An explanation of behaviour forced on this code by something it cannot change: an outside dependency, a platform, a vendor or a protocol. A surprise in our own code gets no comment. The code is renamed, extracted, typed or redesigned until the surprise is gone.
3. A formatter or linter suppression that names the rule and gives the reason. Suppress a rule only when it is wrong for that line, never because it is inconvenient.
4. A doc comment that defines the contract of a public interface.
5. A link to an issue or a specification that explains a constraint the code cannot express.

When unsure whether a comment qualifies, delete it. `TODO` comments are not on the list: open an issue.

Before deleting a comment that says "do not change this" or "keep in sync with", turn it into something a machine checks: a type, a test or a lint rule.

This list follows the comment rule in Lauren Tan's pstack. Studies of coding agents back it: a correct comment helps a little, and a wrong or stale one hurts more than no comment at all.

## Suppressions

- Every lint or type suppression names its rule and says why.
- A suppression that no longer suppresses anything is removed.

## Architecture

<State the layers or modules and which way dependencies may point. Where a tool enforces this, name its config file.>

- A module shows a small interface and hides the rest.
- Code that talks to an outside service lives in one adapter per service.

## Tests

- Test behaviour through the public interface, not through private functions.
- A bug fix starts with a test that fails because of the bug.
- A test never needs the network or a shared database.
- Never change a test only to make it pass. If the expected behaviour changed, say so in the pull request.

## Changes

- One purpose per pull request.
- A schema change goes expand, migrate, contract, in separate pull requests.
- A new dependency needs a reason in the pull request.
