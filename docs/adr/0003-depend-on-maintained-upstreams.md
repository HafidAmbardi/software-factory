---
status: accepted
date: 2026-12-13
---

# Depend on maintained upstream skills and write only glue

The owner prefers skills that have maintainers to private copies that go stale. The factory therefore installs upstream plugins and limits its own code to what no upstream provides: routing, setup, audit, the improvement loop and four hooks. The first research report recommended copying patterns and installing almost nothing. This decision replaces that advice.

Third-party code that runs with an agent's permissions is a supply-chain risk, so each upstream is tied to a reviewed commit. This repository's marketplace lists each plugin at the commit recorded in `toolbox.json`, and only a reviewed pull request moves it.

## Considered options

- Copy and adapt the skills: full control, but every upstream improvement has to be ported by hand, and the copies age without anyone noticing.
- Install upstreams unpinned: always current, but a compromised or careless release runs at once.
- Install upstreams pinned, with an audit that reports what changed upstream (chosen).

## Consequences

- Upstream changes arrive through `/factory:audit`. It reads the difference between the pin and the newest commit and proposes to bump, hold or remove it.
- Three stages of the full lane are started by the user, because their author allows only the user to start them. The factory keeps that lock and does not work around it.
- If an upstream removes or renames a skill that the lanes use, the lanes fall back to plain judgement and say which plugin is missing.
- `toolbox.json` records, for each upstream, exactly what was read before it was trusted. The first review read only part of each. `mattpocock-skills` has since been read in full.
- Corrected on 14 December 2026: this record used to say that Anthropic screens the commit of `mattpocock-skills` in its own marketplace. Anthropic's checks do not cover plugins hosted elsewhere, and third-party plugins are leaving that list. So the plugin moved into this repository's marketplace, at the same commit.

## Evidence

- Snyk, "ToxicSkills" (February 2026): of 3,984 skills scanned in two public registries, 534 had a critical issue and 76 were confirmed malicious. About a fifth of the malicious ones fetched content at run time, so their behaviour could change after a review. <https://snyk.io/blog/toxicskills-malicious-ai-agent-skills-clawhub/>
- Anthropic says of its own marketplace repository that its checks cover the plugin folders there, not the plugins hosted in other repositories, and that the list will shrink to Anthropic's own plugins. <https://github.com/anthropics/claude-plugins-official>
- Claude Code updates plugins from official marketplaces automatically and leaves third-party ones alone by default. A commit `sha` in a marketplace entry wins over a branch or tag.
