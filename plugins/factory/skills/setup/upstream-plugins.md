# Upstream plugins

The plugins the factory expects to find, and what each is for. Setup compares this list with what is installed.

The table is generated from `toolbox.json` in the factory repository. Do not edit it by hand.

<!-- generated:upstream-plugins:start -->
| Plugin | Needed | Install command | Used for |
|---|---|---|---|
| mattpocock-skills | required | `claude plugin install mattpocock-skills@software-factory` | clarify, glossary-and-decision-records, spec, tickets, build-test-first, diagnose-bug, review-spec-and-standards, pull-request-body, session-retro, module-design, architecture-survey, plan-oversized-work, prototype, tracker-conventions |
| pstack | optional | `claude plugin install pstack@software-factory` | real-app-verification-skill, comment-sweep |
| security-audit | optional | `claude plugin install security-audit@software-factory` | deep-security-audit |
| language-server plugins | recommended | `claude plugin install pyright-lsp@claude-plugins-official (Python) or typescript-lsp@claude-plugins-official (TypeScript)` | code-navigation |
| skill-creator | recommended | `claude plugin install skill-creator@claude-plugins-official` | skill-authoring |
| frontend-design | recommended | `claude plugin install frontend-design@claude-plugins-official (only with a user interface)` | visual-direction, interface-copy |
<!-- generated:upstream-plugins:end -->

The first three install from the `software-factory` marketplace, which holds each at one commit. A copy of one of them from another marketplace may move to a commit nobody here has read, so ask the user to uninstall that copy first. If `claude plugin marketplace list` does not show that marketplace, add it first with `claude plugin marketplace add` and the location of the factory repository: a local path, or its owner and name on GitHub.

Built into Claude Code, with nothing to install: `/code-review`, `/security-review`, `/run`, `claude plugin eval`, `/skill-doctor` and `/doctor prompt-audit`.
