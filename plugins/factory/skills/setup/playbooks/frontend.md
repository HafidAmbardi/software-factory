# Playbook: front end

Fill these in when the repository has a user interface. Prefer the tools the repository already runs. Each job below has one owner; do not add a second tool for a job that already has one.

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

The template writes `.claude/rules/ui.md`. Its `paths` front matter makes Claude Code load it only when a matching file is read, written or edited, so a session that never touches UI files pays nothing. Keep every glob quoted: if the front matter does not parse, the rule loads in every session. When a check starts to cover a line of the rule, delete the line.

The rule's first three lines point at `docs/design/DESIGN.md` and `docs/design/design.tokens.json`. The design flow writes those, not this playbook. If they do not exist yet, list them as a manual step in the setup report.

## Checks, one owner per job

Lint runs in `scripts/verify --quick`. Playwright, axe and Lighthouse CI run in the full form and in CI.

| Job | Owner and settings | Required | Does not catch |
|---|---|---|---|
| Accessibility of rendered pages and states | `@axe-core/playwright` (axe-core 4.14.1, MPL-2.0), `AxeBuilder` with tags `wcag2a`, `wcag2aa`, `wcag21a`, `wcag21aa`, `wcag22aa`. Repeat the scan with `colorScheme: 'dark'` and with dialogs and sheets open | yes | axe finds 57% of WCAG issues on average by its own figure; many need a manual test. It does not judge whether alt text is any good. Not verified: that the `wcag22aa` tag turns on the `target-size` rule |
| Performance and SEO of built pages | Lighthouse CI 0.17.0 (bundles Lighthouse 13.8.0, needs Node 22 and a built site). Categories performance, SEO and best practices; the accessibility category stays off because axe owns that job. Assert named audits, not a preset: `unsized-images`, `image-delivery-insight`, `lcp-discovery-insight`, `font-display-insight`, `cls-culprits-insight`, `dom-size-insight`, `non-composited-animations`, `cache-insight`, `bf-cache`, `document-title`, `meta-description`, `is-crawlable`, `robots-txt`, `crawlable-anchors`, `link-text`, `http-status-code`, `canonical`. Start each at `warn` for one cycle, then raise the ones that hold to `error`. Three runs for each URL | yes, where the repository builds pages it can serve | States behind a click, behaviour, uniqueness of titles across pages. `meta-description` fails only on a missing or empty tag. Not verified: whether Lighthouse CI assertions accept the Lighthouse 13 insight audit ids |
| Platform support of CSS | `@eslint/css` 2.0.1, rule `use-baseline`. It skips anything inside a matching `@supports` and can be set to `newly` or to a year | yes, where ESLint runs | Script APIs, and utility classes written in markup |
| Two text bans | A text check in `scripts/verify`: no `100vh` and no full-screen-height utility class for layout height; no `transition: all`. Where Stylelint already runs, use `declaration-property-unit-disallowed-list` and `declaration-property-value-disallowed-list` instead | yes | Anything else. Not verified: which Tailwind class maps to `100vh` |
| Behaviour | Playwright specs written with the change: out-of-order search responses; a double submit creates one record; optimistic rollback on failure; undo restores state; a sheet has a close button and closes on Escape; a sticky bar never fully covers the focused element; one-time-code attributes; reduced motion; forced colours | yes, one spec per behaviour the change adds | Only what a spec was written for |
| Marketing hygiene | One Playwright spec over the sitemap: an unknown URL returns 404; titles and descriptions are unique; Open Graph tags are present and the image loads; a privacy link on every page resolves; JSON-LD has its required fields; no rating markup about the site's own business; main call to action inside a phone viewport, as a warning only | optional, for marketing pages | Whether the content is true or any good |
| Static accessibility lint | The linter the repository already runs: Biome's accessibility group, or eslint-plugin-jsx-a11y on ESLint 9 or earlier | optional | Anything that needs a rendered page. eslint-plugin-jsx-a11y 6.10.2 is from October 2024 and its peer range ends at ESLint 9 |

## Screenshot tests

Optional. Playwright's screenshot assertion makes a reference on the first run and compares later runs with pixelmatch. Rendering varies with operating system, version, settings and hardware, so make the baselines and compare them in CI or one pinned container only. A baseline made on a laptop fails in CI for rendering differences alone. Use a maximum number of differing pixels and a stylesheet that hides volatile elements. A screenshot test says whether something changed, not whether it is good: it protects a design the owner already approved and does nothing for a first build.

## Packages for a new React and Tailwind repository

A starting point, not a requirement for an existing repository. These are proposals from the research, not verified outcomes.

| Job | Default | Add-on, one per need, with its condition |
|---|---|---|
| Styling | Tailwind CSS v4 | |
| Components | shadcn/ui through its CLI, on Base UI (`@base-ui/react`); `--base aria` when accessibility or localisation needs are firm. Choose the base once and record it | Ready-made sections: Magic UI or coss ui from the shadcn index, read with `shadcn view` first |
| Class helpers | `class-variance-authority` and `cn`, installed by shadcn | |
| Motion | `tw-animate-css`, CSS transitions, `@starting-style`, React `<ViewTransition>` | `motion` with `LazyMotion` for gestures, layout motion and springs; `gsap` for timelines and SVG morphing, with owner approval each time; `@lottiefiles/dotlottie-react` or Rive only for a designer's file |
| Icons | `lucide-react`, imported per icon | |
| Font | one variable family, self-hosted by `next/font` or one `@fontsource-variable/*` package | |
| Colour and tokens | shadcn preset code and the OKLCH CSS variables file | Style Dictionary or Terrazzo with the DTCG format for two or more platforms; check 2025.10 support first |
| Backgrounds | generated files committed to the repository | `@paper-design/shaders-react`, lazy-loaded with a static fallback and an exact version (it is 0.0.x); frosted glass with CSS `backdrop-filter` only |
| 3D and charts | none | `three` with `@react-three/fiber` and named imports from `@react-three/drei`, lazy-loaded; Recharts v3 through `shadcn add chart` |

Never a second component library, styling tool, icon set or chart library in one repository.

Rules for adding a package:

1. Show the default set cannot do it: one sentence in the pull request naming what was tried.
2. One job, one owner. If the job has an owner already, the request is a replacement and goes to the owner.
3. Check the licence file of the exact version, not the npm field or a badge. MIT, ISC, BSD, Apache-2.0, Zlib, CC0, and OFL for fonts, need no approval; anything else needs the owner.
4. Paste a maintenance check into the pull request: a release in the last 12 months, not archived, and more than one maintainer or wide use. For a shadcn registry, add its health status.
5. Note the gzip size of what is imported and whether it loads lazily. Anything that opens a WebGL or WebGPU context, or exceeds about 50 kB gzip, loads lazily with a static fallback.
6. Registry items are code written by others: install only from registries on a short allow-list, read the item first, and treat each package it adds under rules 1 to 5.
7. Hide decorative canvases from assistive technology, respect reduced motion, and take interactive parts from the chosen primitive layer.
8. Read a package's agent docs on demand. Never load its llms.txt or skill as standing rules, and never connect to its hosted MCP server without the owner's approval.

| Licence trap | What the easy signal hides |
|---|---|
| `gsap` | Proprietary licence that its owner can terminate; the npm field is a link, not an SPDX id |
| Remix Icon | Own licence since January 2026 while the npm field still says Apache-2.0 |
| PrimeVue 5 | Commercial licence with a free tier and a licence key; the GitHub file still reads MIT |
| shadergradient | README says MIT; the repository has no licence file |
| liquid-logo | PolyForm Shield, a non-compete licence; Paper Shaders' Liquid Metal is the Apache-2.0 equivalent |
| React Bits, Animate UI | MIT plus Commons Clause: fine in a product, wrong in anything redistributed |

## What the rule leaves out, and why

| Reason | Items |
|---|---|
| Wrong as listed | Acting on pointer down fails [WCAG 2.5.2](https://www.w3.org/WAI/WCAG22/Understanding/pointer-cancellation.html); the rule says the opposite. Miller's "seven items" is not what the [paper](http://psychclassics.yorku.ca/Miller/) says; the modern figure is about four chunks and is never a reason to cut a list |
| Out of date | FAQ markup for rich results ([retired by Google in 2026](https://developers.google.com/search/updates)); the font-preload and third-party-facade audits (removed in Lighthouse 13); eslint-plugin-jsx-a11y as a default (no release since October 2024) |
| A check owns it | Modern image formats and sizes, font loading, long lists (`dom-size-insight`), cache lifetimes, alt text, robots.txt, titles, meta descriptions, the 404 page, share images, internal links, local business schema, the privacy link |
| Taste or convention | Blur placeholders, blurred icon swaps, multiply blending, alpha borders, matched icon weight, masked edges, OKLCH palettes, depth in dark mode, and the concentric corner radius, which a pair of design tokens can carry. The look belongs in the design files |
| Not yet safe defaults | Speculation rules, prerendering, view transitions across pages, `corner-shape` squircles, `text-wrap: pretty`. Each is allowed as an enhancement through the Baseline line |
| Library or platform | The safe triangle for nested menus comes from the menu library; predictive back applies to Android apps only; a rule for native apps is out of scope for now |
| The owner's call | Command menu, shortcut hints, sticky mobile call to action, call to action above the fold, case studies, FAQ content, a response-time promise, reviews, a team photo, privacy policy text, the choice of analytics, thank-you page, breadcrumbs, maps |

Nothing here was run by the research behind it. Each check added to `scripts/verify` is a suggestion for the product repo's owner to try and keep only if it holds.
