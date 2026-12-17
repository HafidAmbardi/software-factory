---
paths:
  - "**/*.{tsx,jsx,vue,svelte,astro,html,css,scss}"
---
# UI rules

- Before you change how anything looks, read `docs/design/DESIGN.md` for the visual direction and `docs/design/design.tokens.json` for the design tokens.
- Use those tokens and this repository's own components instead of new colours, sizes or hand-built markup.
- If either design file does not exist, say so before you change how anything looks, and do not invent a visual direction.
- A screen that a design record in `docs/design/` draws is built from its HTML page in the record's `mockups/`, never from a screenshot, and shown beside that page at a phone and a desktop width.
- Animate only transform and opacity, and honour prefers-reduced-motion.
- Size full-height layouts with svh or dvh, never vh.
- Treat any feature that is not Baseline widely available as an enhancement the page works without.
- Never invent reviews, testimonials, client logos, statistics or promises; leave a marked gap for the owner.
