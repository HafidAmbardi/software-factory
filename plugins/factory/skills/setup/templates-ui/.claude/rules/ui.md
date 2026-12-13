---
paths:
  - "**/*.{tsx,jsx,vue,svelte,astro,html,css,scss}"
---
# UI rules

- Before you change how anything looks, read `docs/design/DESIGN.md` for the visual direction and `docs/design/design.tokens.json` for the design tokens.
- Use those tokens and this repository's own components instead of new colours, sizes or hand-built markup.
- If either design file does not exist, say so before you change how anything looks, and do not invent a visual direction.

- Run `scripts/verify` before you call UI work done, because it owns images, fonts, contrast, alt text, Baseline support and SEO.
- Commit an action on click or pointer up, never on pointer down, which may only show a pressed state or start a prefetch.
- Give anything done by swipe, drag, hover or shortcut a visible button or tap path as well.
- Do a reversible action at once and offer an undo that stays reachable after the toast goes.
- Confirm an irreversible action before you do it.
- Update optimistically only when the change can be rolled back, and on failure restore the old state and say so.
- Give a write that can be retried one idempotency key per user intent, reused on every retry.
- For search as you type, debounce, abort the previous request, and never render a response older than the latest query.
- Show no loading indicator for a response within 1 second, then a skeleton for a whole view or a spinner for a part, and progress past 10 seconds.
- Animate only transform and opacity.
- Use CSS transitions for any animation the user can reverse mid-way.
- Honour prefers-reduced-motion.
- Size full-height layouts with svh or dvh, never vh.
- Make fixed bars respect env(safe-area-inset-*) and never cover the focused element.
- Make touch targets at least 24 by 24 CSS px (44 pt on iOS, 48 dp on Android) by growing the hit area, not the icon.
- Give a one-time code input type=text, inputmode=numeric and autocomplete=one-time-code, never type=number.
- Set tabular-nums on numbers that change or sit in columns.
- Set text-wrap: balance on headings.
- Treat any feature that is not Baseline widely available as an enhancement the page works without.
- Never prefetch or prerender a link that changes state.
- Use this repository's menu, dialog and sheet components instead of hand-rolling hover menus, focus traps or swipe gestures.
- Never invent reviews, testimonials, client logos, statistics or promises; leave a marked gap for the owner.
