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

The rule's first three lines point at `docs/design/DESIGN.md` and `docs/design/design.tokens.json`. The design flow writes those, not this playbook. If they do not exist yet, list them as a manual step in the setup report. Add `docs/design/DESIGN.md` to `risk_paths` in `.factory/config.json`, and `components.json` where the repository uses shadcn, so that a change of the look or a new registry waits for the owner.

## Checks, one owner per job

Lint runs in `scripts/verify --quick`. Playwright, axe and Lighthouse CI run in the full form and in CI.

| Job | Owner and settings | Required | Does not catch |
|---|---|---|---|
| Accessibility of rendered pages and states | `@axe-core/playwright` (axe-core 4.14.1, MPL-2.0), `AxeBuilder` with tags `wcag2a`, `wcag2aa`, `wcag21a`, `wcag21aa`, `wcag22aa`. Repeat the scan with `colorScheme: 'dark'` and with dialogs and sheets open | yes | axe finds 57% of WCAG issues on average by its own figure; many need a manual test. It does not judge whether alt text is any good. The `target-size` rule is off by default and runs only because the tag list names `wcag22aa` |
| Performance and SEO of built pages | Lighthouse CI, the package `@lhci/cli` 0.17.0 as an exact devDependency (bundles Lighthouse 13.8.0, needs Node 22.19 and a built site). Never run `npx lhci` without it: npm's package `lhci` is a stranger's placeholder with the same command. Categories performance, SEO and best practices; the accessibility category stays off because axe owns that job. Assert named audits, not a preset: `unsized-images`, `image-delivery-insight`, `lcp-discovery-insight`, `font-display-insight`, `cls-culprits-insight`, `dom-size-insight`, `non-composited-animations`, `cache-insight`, `bf-cache`, `document-title`, `meta-description`, `is-crawlable`, `robots-txt`, `crawlable-anchors`, `link-text`, `http-status-code`, `canonical`. Start each at `warn` for one cycle, then raise the ones that hold to `error`. Three runs for each URL | yes, where the repository builds pages it can serve | States behind a click, behaviour, uniqueness of titles across pages. `meta-description` fails only on a missing or empty tag |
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
| Components | shadcn/ui on Base UI (`@base-ui/react`); `--base aria` when accessibility or localisation needs are firm. Choose the base once and record it. Install its CLI, the package `shadcn`, as an exact devDependency (4.24.1 when this was written) and run it as `npx shadcn`. Its docs say `npx shadcn@latest`, which runs whatever was published last | Ready-made sections: Magic UI or coss ui from the shadcn index, read with `shadcn view` first |
| Class helpers | `class-variance-authority` and `cn`, installed by shadcn | |
| Motion | `tw-animate-css`, CSS transitions, `@starting-style`, React `<ViewTransition>` | `motion` with `LazyMotion` for gestures, layout motion and springs; `gsap` for timelines and SVG morphing, with owner approval each time; `@lottiefiles/dotlottie-react` or Rive only for a designer's file |
| Icons | `lucide-react`, imported per icon | |
| Font | one variable family, self-hosted by `next/font` or one `@fontsource-variable/*` package | A second family for display type when the direction in `docs/design/DESIGN.md` names one, self-hosted the same way |
| Colour and tokens | `docs/design/design.tokens.json`, in the Design Tokens format 2025.10, is the one source. Terrazzo (`@terrazzo/cli` and `@terrazzo/plugin-css`, exact versions, 2.11.0 when this was written) generates the CSS variables from it. One person maintains it, so commit the generated file: the tool can then be dropped without loss. Let `scripts/verify` fail when a fresh build differs from that file. shadcn reads plain names such as `--background` and `--primary` under `:root` and `.dark`, so name the tokens that way. The theme that `shadcn init` writes is a placeholder: the tokens replace every value of it | Style Dictionary 5 where iOS or Android need the tokens too; its docs say it does not fully support the 2025.10 format yet |
| Backgrounds | generated files committed to the repository | `@paper-design/shaders-react`, lazy-loaded with a static fallback and an exact version (it is 0.0.x); frosted glass with CSS `backdrop-filter` only |
| 3D and charts | none | `three` with `@react-three/fiber` and named imports from `@react-three/drei`, lazy-loaded; Recharts v3 through `shadcn add chart` |

Never a second component library, styling tool, icon set or chart library in one repository.

Rules for adding a package:

1. Show the default set cannot do it: one sentence in the pull request naming what was tried.
2. One job, one owner. If the job has an owner already, the request is a replacement and goes to the owner.
3. Check the licence file of the exact version, not the npm field or a badge. MIT, ISC, BSD, Apache-2.0, Zlib, CC0, and OFL for fonts, need no approval. Neither does MPL-2.0 for a tool that only runs in tests and is neither changed nor shipped, which is how axe is used here: its duties start when a copy is passed on ([Mozilla's FAQ](https://www.mozilla.org/en-US/MPL/2.0/FAQ/)). Anything else needs the owner.
4. Paste a maintenance check into the pull request: a release in the last 12 months, not archived, and more than one maintainer or wide use. For a shadcn registry, add its health status.
5. Note the gzip size of what is imported and whether it loads lazily. Anything that opens a WebGL or WebGPU context, or exceeds about 50 kB gzip, loads lazily with a static fallback.
6. Registry items are code written by others. The allow-list is the `registries` map in `components.json`, and only the owner adds a name to it. The CLI does not hold to it: it adds any of the 653 registries in [shadcn's index](https://ui.shadcn.com/r/registries.json) by itself and installs from a GitHub address without setup. So never run `add` with a namespace or address that the map does not hold, read the item with `shadcn view` first, and treat each package it adds under rules 1 to 5.
7. Hide decorative canvases from assistive technology, respect reduced motion, and take interactive parts from the chosen primitive layer.
8. Read a package's agent docs on demand. Never load its llms.txt or skill as standing rules, and never connect to its hosted MCP server without the owner's approval. shadcn's own skill and MCP server both run `shadcn@latest`, so they stay out until they can run the pinned version.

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
| Wrong as listed | Acting on pointer down fails [WCAG 2.5.2](https://www.w3.org/WAI/WCAG22/Understanding/pointer-cancellation.html); the rule says the opposite. Miller's [paper](http://psychclassics.yorku.ca/Miller/) puts the span of immediate memory at about seven items, and [later work](https://doi.org/10.1017/S0140525X01003922) at about four chunks. Both are about what people keep in mind for a moment, and neither is a reason to cut a list |
| Out of date | FAQ markup for rich results ([retired by Google in 2026](https://developers.google.com/search/updates)); the font-preload and third-party-facade audits (removed in Lighthouse 13); eslint-plugin-jsx-a11y as a default (no release since October 2024) |
| A check owns it | Modern image formats and sizes, font loading, long lists (`dom-size-insight`), cache lifetimes, alt text, robots.txt, titles, meta descriptions, the 404 page, share images, internal links, local business schema, the privacy link |
| Taste or convention | Blur placeholders, blurred icon swaps, multiply blending, alpha borders, matched icon weight, masked edges, OKLCH palettes, depth in dark mode, a parallax scene made from a 3D video, and the concentric corner radius, which a pair of design tokens can carry. The look belongs in the design files |
| Not yet safe defaults | Speculation rules, prerendering, view transitions across pages, `corner-shape` squircles, `text-wrap: pretty`. Each is allowed as an enhancement through the Baseline line |
| Library or platform | Showing cached data first while it is refreshed is what the data library does, so it is chosen with the stack; the safe triangle for nested menus comes from the menu library; predictive back applies to Android apps only; a rule for native apps is out of scope for now |
| The owner's call | Command menu, shortcut hints, sticky mobile call to action, call to action above the fold, case studies, FAQ content, a response-time promise, reviews, a team photo, privacy policy text, the choice of analytics, thank-you page, breadcrumbs, maps |

Nothing here was run by the research behind it. Versions, licences and the behaviour of the shadcn command line were read at their sources on 14 December 2026. Each check added to `scripts/verify` is a suggestion for the product repo's owner to try and keep only if it holds.
