---
paths:
  - "**/*.{tsx,jsx,vue,svelte,astro,html,css,scss}"
---
# UI rules

- Before you change how anything looks, read `docs/design/DESIGN.md` for the visual direction and `docs/design/design.tokens.json` for the design tokens.
- Use those tokens and this repository's own components instead of new colours, sizes or hand-built markup.
- If either design file does not exist, say so before you change how anything looks, and do not invent a visual direction.
- Animate only transform and opacity, and honour prefers-reduced-motion.
- Size full-height layouts with svh or dvh, never vh.
- Treat any feature that is not Baseline widely available as an enhancement the page works without.
- Never invent reviews, testimonials, client logos, statistics or promises; leave a marked gap for the owner.
