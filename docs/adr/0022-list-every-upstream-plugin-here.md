---
status: accepted
date: 2026-12-14
---

# List every upstream plugin in this marketplace

`mattpocock-skills` owns fourteen jobs and was installed from Anthropic's marketplace, at the commit listed there. Decision 0003 called that commit screened by Anthropic. It is not, and the list is being cut back to Anthropic's own plugins, with no date given. So this repository's marketplace now lists the plugin, at the same commit, like the two other upstream plugins. This replaces one sentence of [decision 0003](0003-depend-on-maintained-upstreams.md). The rest of that decision stands.

## Considered options

- Wait until the plugin leaves Anthropic's list: from that day on, nobody new could install it.
- Anthropic's community marketplace: its own README calls it deprecated and says it will be deleted.
- Name the plugin as a dependency in the factory's `plugin.json`: one install command fewer. But a missing dependency stops the plugin from loading, also in an eval run, and that was not tried.
- List it here at a commit that was read (chosen).

## Consequences

- Only a reviewed pull request moves the commit. Nothing updates by itself, and the audit says when the upstream has moved on.
- All 190 files at the commit were read, the lock file only in part. No hook, server or program loads with the plugin.
- A copy from Anthropic's marketplace has to be uninstalled. Two copies would both stay enabled.
- Moving the pin to the newest commit needs two decisions first. The newer text deletes a decision record once it is replaced, where this repository keeps it. Its documentation also recommends a setting that switches off the built-in reviews the lanes use.

## Evidence

- Anthropic's checks cover the plugin folders in its repository, not the plugins hosted elsewhere, and the list is being phased out for third-party plugins. <https://github.com/anthropics/claude-plugins-official>
- The community marketplace is deprecated. <https://github.com/anthropics/claude-plugins-community>
