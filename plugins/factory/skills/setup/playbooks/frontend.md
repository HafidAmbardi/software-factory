# Playbook: front end

Fill these in when the repository has a user interface. Prefer the tools the repository already runs. Each job has one owner; do not add a second tool for a job that has one.

This playbook is short on purpose. A rule or a check is added to a repository when a review or a bug shows that it was missing, not because it might be useful.

## Does the repository have a user interface?

`detect_repo.py` has no key for this, so read three things.

- `languages` lists `javascript` or `typescript`, and the `dependencies` in `package.json` name a UI library such as `react`, `vue`, `svelte` or `astro`.
- `size.lines_by_extension` shows `.tsx`, `.jsx`, `.vue`, `.svelte`, `.astro`, `.html`, `.css` or `.scss`. It lists only the ten most common extensions, so also search the file tree for component files with those extensions outside `node_modules` and build folders.
- `tooling.test` lists `playwright` when `@playwright/test` is installed. The checks below build on it.

A repository that serves only an API or a command line has none of these. Skip this playbook there.

## Copy the rule

```sh
python3 "${CLAUDE_SKILL_DIR}/scripts/apply_templates.py" --target . --templates "${CLAUDE_SKILL_DIR}/templates-ui" --dry-run
```

Show the report, then run it again without `--dry-run`. Treat `differs` as in step 4 of the setup skill.

The template writes `.claude/rules/ui.md`. Its `paths` front matter makes Claude Code load it only when a matching file is read, written or edited, so a session that never touches UI files pays nothing. Keep every glob quoted: if the front matter does not parse, the rule loads in every session ([Claude Code docs](https://code.claude.com/docs/en/memory)).

The rule holds seven lines: what applies to any interface and no check catches. Add a line when the agent got the same thing wrong twice in this repository, and delete a line when a check starts to cover it.

Its first three lines point at `docs/design/DESIGN.md` and `docs/design/design.tokens.json`. The design flow writes those, not this playbook. If they do not exist yet, list them as a manual step in the setup report. Add `docs/design/DESIGN.md` and `docs/design/design.tokens.json` to `risk_paths` in `.factory/config.json`, and `components.json` where the repository uses shadcn, so that a change of the look or a new registry waits for the owner.

## Checks

One check belongs in every repository that renders pages. Offer each of the others only when its condition holds, and let the owner strike it.

| Job | Owner | Add it when | Does not catch |
|---|---|---|---|
| Accessibility of rendered pages and states | `@axe-core/playwright`: `AxeBuilder` with the tags `wcag2a`, `wcag2aa`, `wcag21a`, `wcag21aa` and `wcag22aa`, in the full form of `scripts/verify` and in CI. Scan dark mode and open dialogs too | always | axe finds about 57% of WCAG issues by [its own figure](https://github.com/dequelabs/axe-core). The rest needs a person, and it does not judge whether alt text is any good |
| Load time and search of built pages | Lighthouse CI, with its accessibility category off because axe owns that job. Assert a few named audits, not a preset, and start each as a warning | the repository builds public pages where load time or search matters | States behind a click, and behaviour |
| Platform support of CSS | `@eslint/css`, rule `use-baseline` | ESLint already runs and the product must work in browsers older than the newest | Script APIs, and utility classes written in markup |
| A design that must not drift | Playwright's screenshot assertion, with baselines made and compared in CI only, because rendering differs between machines | the owner has approved the built screens | Whether a screen is good: it says only that something changed |

## Design tokens and fonts

`docs/design/design.tokens.json` is the one source of colour, type, space and radius. The stylesheet's variables are generated from it, the generated file is committed, and `scripts/verify` fails when a fresh build differs from that file. Use the generator the stack already has. Where it has none, a short script in the repository does the job, or Terrazzo (`@terrazzo/cli` with `@terrazzo/plugin-css`). With the generated file committed, either can be replaced without loss.

With shadcn, name the tokens as its theme names them, such as `--background` and `--primary`, and replace every value of the theme that `shadcn init` writes. That theme is the look every such product starts with.

Fonts are served by the product itself, through the framework's own font loader or a `@fontsource` package, not by a link to a font service.

## Adding a package

The factory names no set of packages. The stack and the owner decide. Five rules hold for anything an interface adds:

1. One job, one owner: never a second component library, styling tool, icon set, animation library or chart library. A request for one is a replacement and goes to the owner.
2. Read the licence file of the exact version, not the npm field or a badge, which can say something else. MIT, ISC, BSD, Apache-2.0, Zlib, CC0, OFL for fonts, and MPL-2.0 for a tool that only runs in tests, need no approval. Anything else needs the owner.
3. Install a command-line tool as a development dependency at an exact version, and run that. A command with `@latest` runs whatever was published last, and a short name may belong to a stranger: npm's [`lhci`](https://www.npmjs.com/package/lhci) is not Lighthouse CI, which is `@lhci/cli`.
4. A component registry holds code written by others. Only the owner adds a registry to the allow-list, which for shadcn is the `registries` map in `components.json`. Read an item before adding it.
5. Read a package's own agent docs on demand. Never load its `llms.txt` or its skill as standing rules, and never connect to its hosted MCP server without the owner's approval.

None of these checks was run by the research behind this playbook. Each is a suggestion to try and to keep only if it holds.
