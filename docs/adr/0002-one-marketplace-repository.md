---
status: accepted
date: 2026-12-13
---

# One marketplace repository, with the project template inside the setup skill

The factory has to start new projects and also fit into existing ones. A separate template repository does only the first, and drifts from the plugin. So the template files live inside the `factory:setup` skill, and one repository holds everything: the marketplace file, the plugin and the records. A new project is `git init` followed by `/factory:setup`. An existing project runs the same command, and nothing in it is overwritten.

## Considered options

- A GitHub template repository plus a plugin repository: two sources of truth, and a template cannot update a project that was created from it.
- A scaffolding tool such as Copier or Cookiecutter: one more tool to install and maintain, for about ten files.
- Templates inside the setup skill (chosen).

## Consequences

- There is no "Use this template" button.
- Running setup again after a factory update shows which files differ from the current templates. A person decides what to merge.
- Templates use only two placeholders, which keeps the copy script small enough to test fully.
