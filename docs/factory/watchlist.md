# Watchlist

Tools that were looked at for a job, one line per candidate, showing the newest look. The audit's scouting step writes these lines, and the owner may add or correct one by hand. The audit does not look at a candidate again before the date in its line, so a declined tool is not proposed on every run. The rules are in [scout.md](../../plugins/factory/skills/audit/scout.md).

Format: `- YYYY-MM-DD | candidate | job | verdict | look again | why`

A link at the end of a line is the source of its deciding fact. It is left out when the candidate's own repository shows that fact.

Verdicts:

- `watch`: looked at and recorded, not proposed.
- `proposed`: an audit finding with the verdict `replace`; an improvement cycle or the owner decides.
- `rejected`: turned down for the reason given, until the look-again date.
- `adopted`: owns a job in `toolbox.json`.

## Watching

- 2026-12-14 | DietrichGebert/ponytail | scope-discipline | watch | 2027-03-14 | An outside test found it about 10 percent cheaper over 80 paired tasks; worth one improvement cycle as a single rule line, never the plugin with its three hooks. <https://capitalandcompute.net/blog/does-ponytail-cut-claude-code-costs/>
- 2026-12-14 | anthropics/claude-plugins-official plugins/security-guidance | edit-security-warnings | watch | 2027-03-14 | It has to be installed first, spends plan usage on a review at each stop and commit, and shares the stop event with verify-before-stop.
- 2026-12-14 | anthropics/claude-plugins-official plugins/claude-security | deep-security-audit | watch | 2027-03-14 | Anthropic's own multi-agent security scan; worth comparing with the current owner on one repository snapshot.
- 2026-12-14 | anthropics/claude-plugins-official plugins/session-report | usage-measurement | watch | 2027-03-14 | Reports tokens by project, skill and prompt from local transcripts, which could measure experiments; overlaps skill-doctor and may overlap the built-in usage view.
- 2026-12-14 | upstash/context7 | library-docs | watch | 2027-03-14, or when findings show failures from out-of-date library knowledge | Its tools and a forceful instruction block load in every session, its hosted server can change that text without a release, and the only measurements found are its maker's own.
- 2026-12-14 | microsoft/playwright-mcp | real-app-verification-skill | watch | 2027-03-14, or when sessions without a browser pane must verify a running app | Claude Code now loads its tools only when they are needed, so it costs little while idle, but real-app verification already has an owner. <https://code.claude.com/docs/en/mcp#scale-with-mcp-tool-search>
- 2026-12-14 | pbakaus/impeccable | design-critique | watch | 2027-03-14 | Its detector and critique are worth a later experiment, but its three hooks run on the factory's own events and can download a prebuilt engine at the first edit.
- 2026-12-14 | hyperframes@claude-plugins-official | launch-video | watch | 2027-03-14, or when a product needs a launch video | Recommended as optional, installed only where a video is needed; Apache-2.0 and deterministic rendering, with its telemetry to be turned off.
- 2026-12-14 | shadcn-ui/ui skills/shadcn | component-implementation | watch | 2027-03-14 | Its skill allows only `npx shadcn@latest`, and its MCP server is configured the same way, so both run whatever was published last; it stays out until it can run the version a repository pins. <https://github.com/shadcn-ui/ui/blob/main/skills/shadcn/SKILL.md>
- 2026-12-14 | emilkowalski/skills | motion-skills | watch | 2027-03-14, or when a product repository needs real motion work | Optional loose skills per repository; the whole plugin lists about 2,237 tokens, and no measurement of its benefit was found.
- 2026-12-14 | blader/humanizer | prose-cleanup | watch | 2027-03-14 | Our reading of "Humanify" in the owner's list; it edits long prose, not interface copy, and its one small blind test used AI judges only.
- 2026-12-14 | benjitaylor/skills stageshow | product-stills | watch | 2027-03-14 | Optional loose skill for faux product stills; its licence sits in its own folder, not at repository level, and no evidence of benefit was found.
- 2026-12-15 | adobe/leonardo | colour-scale | watch | 2027-03-15, or when a product derives its colours from a brand colour | Apache-2.0, builds colours to a target contrast ratio from code; last pushed in July 2026, and not run here.
- 2026-12-15 | vercel-labs/agent-skills web-design-guidelines | design-critique | watch | 2027-03-15 | A rules pass over interface code; it overlaps the axe check and the critic, and its repository has no licence file.
- 2026-12-14 | shadcn-ui/ui | component-library | watch | 2027-03-14, or when a new React product is set up | Recommended default for a new React product on Base UI; MIT, maintained, and the code it adds is owned by the repository.
- 2026-12-14 | pmndrs/react-three-fiber | three-d-scene | watch | 2027-03-14, or when a product needs a 3D scene | MIT and maintained; recommended only as a lazy-loaded add-on when a 3D scene is needed.
- 2026-12-14 | paper-design/shaders | animated-gradient | watch | 2027-03-14, or when a product needs an animated gradient or grain | Apache-2.0 with no outside packages, but still at version 0.0.x, so it needs an exact pin.
- 2026-12-14 | motiondivision/motion | animation-library | watch | 2027-03-14, or when a product needs gestures, springs or shared-element motion | MIT, but every major browser now runs scroll-driven animation in plain CSS, so platform CSS comes first. <https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/Properties/animation-timeline>
- 2026-12-14 | greensock/GSAP | animation-library | watch | 2027-03-14, or when a product needs timeline or scroll-scrubbed animation | Free of charge but not open source: its licence bars tools that compete with Webflow and can be ended if its terms are broken, so each use needs the owner. <https://gsap.com/standard-license>
- 2026-12-14 | coreyhaines31/marketingskills skills/copywriting | marketing-copy | watch | 2027-03-14, or when a product needs marketing copy | No recorded result shows better copy with it than without it; the skill is text only and MIT, but the plugin around it brings 53 skills and a compiled file.

## Rejected

- 2026-12-14 | Claude Code /ship | pull-request-body | rejected | 2027-06-12, or when a lane may start it | It commits, opens a pull request, reviews it and watches it, but only a typed command starts it. <https://code.claude.com/docs/en/commands>
- 2026-12-14 | Claude Code /simplify | cleanup | rejected | 2027-06-12, or when findings show needless code passing review | No lane calls it, and the reviewer for spec and standards already looks for needless code.
- 2026-12-14 | mattpocock/skills triage | tracker-sweep | rejected | 2027-06-12 | It reads the text of any issue, where the sweep keeps strangers' text away from the model.
- 2026-12-14 | obra/superpowers | workflow-backbone | rejected | 2027-06-12, or when mattpocock-skills fails as the backbone | A second backbone whose session hook is a second router; in an outside test of eight setups it did not beat plain Claude Code on any of three tasks. <https://claude-tool-benchmark.pages.dev/preview/paper>
- 2026-12-14 | multica-ai/andrej-karpathy-skills | coding-guidelines | rejected | 2027-06-12 | One page of always-on text with no licence file and no push since April 2026.
- 2026-12-14 | affaan-m/ECC | workflow-backbone | rejected | 2027-06-12 | Its 328 skill descriptions come to about 25,000 tokens, far over the one percent of the context window that Claude Code allows for all skills. <https://code.claude.com/docs/en/skills#skill-descriptions-are-cut-short>
- 2026-12-14 | garrytan/gstack | workflow-backbone | rejected | 2027-06-12 | Our reading of an unclear name in the owner's list; its 65 skills duplicate jobs that already have owners, and its published evals stay useful as evidence, not as an install.
- 2026-12-14 | gastownhall/gastown | parallel-sessions | rejected | 2027-06-12 | The other tool that the same unclear name could mean; it runs 20 to 30 agents of several companies at once and keeps their work in beads, which is rejected below.
- 2026-12-14 | JuliusBrussee/caveman | token-reduction | rejected | 2027-06-12 | An outside test found only about 8.5 percent fewer output tokens, and terse output works against readable records.
- 2026-12-14 | Graphify-Labs/graphify | code-graph | rejected | 2027-06-12, or when a repository passes about 100,000 lines or findings show repeated multi-file regressions | Users who tested it got answers at least as good from plain search for fewer tokens, and decision 0008 puts search first. <https://github.com/Graphify-Labs/graphify/issues/985>
- 2026-12-14 | thedotmack/claude-mem | remember-corrections | rejected | 2027-06-12, or when findings show built-in memory and written rules failed | In the one outside test found, with three runs each, typing the rule again did as well for about half the tokens, and it hooks nine session events. <https://hackernoon.com/claude-mem-tested-perfect-recall-but-at-a-cost-of-5200-tokens-per-request>
- 2026-12-14 | OthmanAdi/planning-with-files | plan-oversized-work | rejected | 2027-06-12, or when findings show plans lost across sessions | It hooks six events, including every prompt and the stop event that verify-before-stop already uses, for jobs that already have owners.
- 2026-12-14 | wshobson/agents | specialist-agents | rejected | 2027-06-12 | A catalogue of 199 agents and 186 skills, and the factory has already decided against custom reviewer agents.
- 2026-12-14 | ComposioHQ/awesome-claude-skills | tool-scouting | rejected | never | A list is not a tool and never a scouting source; it added nothing beyond the other list.
- 2026-12-14 | hesreallyhim/awesome-claude-code | tool-scouting | rejected | never | A list is not a tool and never a scouting source.
- 2026-12-14 | yamadashy/repomix | code-search | rejected | 2027-06-12 | Packs a whole repository into the context, against the small-context rule, and had five security advisories this year.
- 2026-12-14 | oraios/serena | code-navigation | rejected | 2027-06-12 | Its instructions load every tool at once and bar the built-in Edit, and most use of Read, on code files; it also had three serious advisories this year.
- 2026-12-14 | firecrawl/firecrawl | web-reading | rejected | 2027-06-12 | Built-in web tools and the browser pane already read the web; its cloud sends each request to an outside company, and its local version is one more program to run.
- 2026-12-14 | gastownhall/beads | tickets | rejected | 2027-06-12 | A second source of truth for tickets that edits AGENTS.md and adds one to two thousand tokens at each session start.
- 2026-12-14 | BloopAI/vibe-kanban | parallel-sessions | rejected | 2027-06-12 | The company behind it closed in April 2026, and seven security advisories came out in one week, three of them critical. <https://www.vibekanban.com/blog/shutdown>
- 2026-12-14 | github/github-mcp-server | github-access | rejected | 2027-06-12, or when a session has no gh command | A second owner for GitHub access beside gh, and by default its sign-in asks for more permissions than gh does.
- 2026-12-14 | punkpeye/awesome-mcp-servers | tool-scouting | rejected | never | A list is not a tool and never a scouting source; any server it named belongs to a product repository's setup, not the factory.
- 2026-12-14 | musistudio/claude-code-router | model-routing | rejected | never | It exists to send requests to other model companies, and this factory runs on Claude only.
- 2026-12-14 | farion1231/cc-switch | model-routing | rejected | never | It switches between model providers, and a Claude subscription does not pass through its routing.
- 2026-12-14 | jarrodwatts/claude-hud | status-display | rejected | 2027-06-12 | A terminal status line that fills no job, and users report that the desktop app does not run a configured status line. <https://github.com/anthropics/claude-code/issues/41456>
- 2026-12-14 | rtk-ai/rtk | token-reduction | rejected | 2027-06-12, or when an independent measurement shows lower total usage at equal success | An outside test found no saving in cost, the maker's own rerun came out neutral, and it had a permission-gate bypass this year. <https://www.rtk-ai.app/blog/rtk-on-skillsbench/>
- 2026-12-14 | headroomlabs-ai/headroom | token-reduction | rejected | 2027-06-12, or when an independent measurement shows lower total usage at equal success | A local proxy that reads the subscription token, with a usage beacon on by default and only its own numbers.
- 2026-12-14 | Piebald-AI/claude-code-system-prompts | instruction-audit | rejected | 2027-06-12 | Not a tool to install; kept as a reading source for what the built-in prompt already says.
- 2026-12-14 | Leonxlnx/taste-skill | visual-direction | rejected | 2027-06-12, or when the factory builds public marketing sites | A stop hook with a ten-minute timeout, network fetches, and in one small test about the same score as no skill for twice the tokens. <https://www.thetoolnerd.com/p/best-claude-skills-ui-ux-design>
- 2026-12-14 | nextlevelbuilder/ui-ux-pro-max-skill | visual-direction | rejected | 2027-06-12 | Seven skills for one job, with scripts that call other companies' models and a starter project that runs three servers at an unpinned version.
- 2026-12-14 | Nutlope/hallmark | visual-direction | rejected | 2027-06-12 | Made mainly for new pages, needs Chrome for its rendered checks, and ships a script for its maker's image service.
- 2026-12-14 | heydamir/unslop | design-critique | rejected | 2027-06-12, or when a measurement of its benefit appears | Created on 2026-10-29 with no measurement, and its CC-BY-4.0 licence requires credit in copies.
- 2026-12-14 | mankidev/antialgorithm | visual-direction | rejected | 2027-06-12, or when a measurement of its benefit appears | Created on 2026-11-14, a very broad trigger, and its showcase was picked from about a dozen runs.
- 2026-12-14 | remotion-dev/skills | launch-video | rejected | 2027-06-12 | No licence file on the skills repository, and Remotion itself needs a paid licence for companies with more than three employees. <https://github.com/remotion-dev/remotion/blob/main/LICENSE.md>
- 2026-12-14 | figma@claude-plugins-official | design-handoff | rejected | 2027-06-12, or when the owner works in Figma with a paid seat | About 1,800 tokens of always-on text and call limits tied to the Figma seat.
- 2026-12-14 | anthropics/knowledge-work-plugins design | design-critique | rejected | 2027-06-12 | Made mainly for Cowork, it wires nine servers, and its critique is a checklist for a design you hand it, not a look at the running page.
- 2026-12-14 | ruucm/shadergradient | animated-gradient | rejected | 2027-06-12, or when a product already ships React Three Fiber | No licence file, and it needs five packages including three.js where Paper Shaders needs one.
- 2026-12-14 | paper-design/liquid-logo | animated-gradient | rejected | 2027-06-12, or when it is relicensed | PolyForm Shield, a non-compete licence; the same effect ships in Paper Shaders under Apache-2.0.
- 2026-12-14 | liquid-glass libraries | glass-effect | rejected | 2027-06-12 | CSS backdrop-filter gives frosted glass in every major browser without a library, and two of these projects, rdev/liquid-glass-react and dashersw/liquid-glass-js, have had no push since June 2025. <https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/Properties/backdrop-filter>
- 2026-12-14 | feralui gradients | background-assets | rejected | 2027-06-12 | A browser generator with no package to install; its terms do not say whether free exports may be used in a product, and a commercial licence is sold with its paid version. <https://feralui.dev/terms>

## Closed

- 2026-12-14 | frontend-design@claude-plugins-official | visual-direction | adopted | never | Owns the look and the interface copy in the design flow (decision 0020). First-party and text only, about 51 tokens in the skill list; its pages scored higher in 10 of 15 pairs and lower in 2 in an outside test. Not measured in this factory yet. <https://www.rams.ai/guides/claude-frontend-design-skill>
- 2026-12-14 | mattpocock/skills | clarify | adopted | never | Already owns the jobs from interview to review in toolbox.json; the audit's upstream step watches its pin.
- 2026-12-14 | anthropics/skills | skill-authoring | adopted | never | Its skill-creator is already the owner in toolbox.json; its frontend-design skill is judged on its own line.
- 2026-12-14 | anthropics/claude-plugins-official | code-navigation | adopted | never | Two recommended tools install from this marketplace and every audit reads its additions; its README says the list is being cut back to Anthropic's own plugins.
