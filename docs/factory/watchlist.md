# Watchlist

Tools that were looked at for a job, one line per candidate, showing the newest look. The audit's scouting step writes these lines, and the owner may add or correct one by hand. The audit does not look at a candidate again before the date in its line, so a declined tool is not proposed on every run. The rules are in [scout.md](../../plugins/factory/skills/audit/scout.md).

Format: `- YYYY-MM-DD | candidate | job | verdict | look again | why`

Verdicts:

- `watch`: looked at and recorded, not proposed.
- `proposed`: an audit finding with the verdict `replace`; an improvement cycle or the owner decides.
- `rejected`: turned down for the reason given, until the look-again date.
- `adopted`: owns a job in `toolbox.json`.

## Watching

- 2026-12-14 | DietrichGebert/ponytail | scope-discipline | watch | 2027-03-14 | The only listed tool with an independent measured gain, about 10 percent lower cost; worth one improvement cycle as a single rule line, never the plugin with its three hooks.
- 2026-12-14 | anthropics/claude-plugins-official plugins/security-guidance | edit-security-warnings | watch | 2027-03-14 | Said to ship enabled by default, it spends plan usage on each stop and commit and shares the stop event with verify-before-stop; first find out whether it is on.
- 2026-12-14 | anthropics/claude-plugins-official plugins/claude-security | deep-security-audit | watch | 2027-03-14 | Anthropic's own multi-agent security scan; worth comparing with the current owner on one repository snapshot.
- 2026-12-14 | anthropics/claude-plugins-official plugins/session-report | usage-measurement | watch | 2027-03-14 | Could measure plan usage per session for experiments; overlaps skill-doctor and may overlap the built-in usage view.
- 2026-12-14 | upstash/context7 | library-docs | watch | 2027-03-14, or when findings show failures from out-of-date library knowledge | Its tools and a forceful instruction block load in every session, the hosted text changes remotely, and all evidence of benefit is its own.
- 2026-12-14 | microsoft/playwright-mcp | real-app-verification-skill | watch | 2027-03-14, or when sessions without a browser pane must verify a running app | Idle cost is now small, but real-app verification already has an owner.
- 2026-12-14 | pbakaus/impeccable | design-critique | watch | 2027-03-14 | Its detector and critique are worth a later experiment, but it ships a binary engine that cannot be read, three hooks on the factory's events, and telemetry on by default.
- 2026-12-14 | frontend-design@claude-plugins-official | visual-direction | proposed | 2027-03-14 | First-party text-only skill of about 51 tokens that never scored below the no-skill run in three small tests; recommended for repositories with a user interface after one experiment.
- 2026-12-14 | hyperframes@claude-plugins-official | launch-video | watch | 2027-03-14, or when a product needs a launch video | Recommended as optional, installed only where a video is needed; Apache-2.0 and deterministic rendering, with its telemetry to be turned off.
- 2026-12-14 | shadcn-ui/ui skills/shadcn | component-implementation | watch | 2027-03-14 | Recommended per repository, but its text has not been read at a commit and it runs the shadcn command line at an unpinned latest version.
- 2026-12-14 | emilkowalski/skills | motion-skills | watch | 2027-03-14, or when a product repository needs real motion work | Optional loose skills per repository; the whole plugin lists about 2,237 tokens and no motion pack has evidence.
- 2026-12-14 | blader/humanizer | prose-cleanup | watch | 2027-03-14 | An optional skill the user starts for long prose, not interface copy; no evidence found.
- 2026-12-14 | benjitaylor/skills stageshow | product-stills | watch | 2027-03-14 | Optional loose skill for faux product stills; no licence at repository level and no evidence found.
- 2026-12-14 | shadcn-ui/ui | component-library | watch | 2027-03-14, or when a new React product is set up | Recommended default for a new React product on Base UI; MIT, maintained, and the code it adds is owned by the repository.
- 2026-12-14 | pmndrs/react-three-fiber | three-d-scene | watch | 2027-03-14, or when a product needs a 3D scene | MIT and maintained; recommended only as a lazy-loaded add-on when a 3D scene is needed.
- 2026-12-14 | paper-design/shaders | animated-gradient | watch | 2027-03-14, or when a product needs an animated gradient or grain | Apache-2.0 with no outside packages, but still at version 0.0.x, so it needs an exact pin.
- 2026-12-14 | motiondivision/motion | animation-library | watch | 2027-03-14, or when a product needs gestures, springs or shared-element motion | MIT; the one general animation add-on the notes allow, and platform CSS covers most motion first.
- 2026-12-14 | greensock/GSAP | animation-library | watch | 2027-03-14, or when a product needs timeline or scroll-scrubbed animation | Free of charge but not open source, and the licence can be withdrawn, so each use needs the owner.
- 2026-12-14 | coreyhaines31/marketingskills skills/copywriting | marketing-copy | watch | 2027-03-14, or when a product needs marketing copy | No recorded result shows better copy with it than without it; the skill is text only and MIT, but the plugin around it brings 53 skills and a compiled file.

## Rejected

- 2026-12-14 | obra/superpowers | workflow-backbone | rejected | 2027-06-12, or when mattpocock-skills fails as the backbone | A second backbone whose session hook is a second router; no measured gain over the current owner.
- 2026-12-14 | multica-ai/andrej-karpathy-skills | coding-guidelines | rejected | 2027-06-12 | One page of always-on text with no measurement, no licence file and no push for eight months.
- 2026-12-14 | affaan-m/ECC | workflow-backbone | rejected | 2027-06-12 | Its skill listing alone overflows the budget about four times over, and its own tracker documents the cost.
- 2026-12-14 | garrytan/gstack | workflow-backbone | rejected | 2027-06-12 | A 65-skill set that duplicates owned jobs; its published evals stay useful as evidence, not as an install.
- 2026-12-14 | JuliusBrussee/caveman | token-reduction | rejected | 2027-06-12 | An outside test found about 8.5 percent fewer output tokens, not 65, and terse output works against readable records.
- 2026-12-14 | Graphify-Labs/graphify | code-graph | rejected | 2027-06-12, or when a repository passes about 100,000 lines or findings show repeated multi-file regressions | Plain search ties on small repositories, as decision 0008 records.
- 2026-12-14 | thedotmack/claude-mem | remember-corrections | rejected | 2027-06-12, or when findings show built-in memory and written rules failed | Its measured benefit equals a written rule at about half the tokens, and it hooks almost every session event.
- 2026-12-14 | OthmanAdi/planning-with-files | plan-oversized-work | rejected | 2027-06-12, or when findings show plans lost across sessions | Six hook events, including text on every prompt and a second stop gate, for jobs that already have owners.
- 2026-12-14 | wshobson/agents | specialist-agents | rejected | 2027-06-12 | A catalogue of 199 agents and 186 skills, and the factory already decided against custom specialist agents.
- 2026-12-14 | ComposioHQ/awesome-claude-skills | tool-scouting | rejected | never | A list is not a tool and never a scouting source; it added nothing beyond the other list.
- 2026-12-14 | hesreallyhim/awesome-claude-code | tool-scouting | rejected | never | A list is not a tool and never a scouting source; the entries it led to are judged on their own lines.
- 2026-12-14 | yamadashy/repomix | code-search | rejected | 2027-06-12 | Packs a whole repository into the context, against the small-context rule, and had five security advisories this year.
- 2026-12-14 | oraios/serena | code-navigation | rejected | 2027-06-12 | Its instructions load every tool at once and forbid the built-in Read and Edit, and it had three serious advisories this year.
- 2026-12-14 | firecrawl/firecrawl | web-reading | rejected | 2027-06-12 | A paid scraping service that sends queries to an outside company; built-in web tools and the browser pane already read the web.
- 2026-12-14 | gastownhall/beads | tickets | rejected | 2027-06-12 | A second source of truth for tickets that edits AGENTS.md and adds one to two thousand tokens at each session start.
- 2026-12-14 | BloopAI/vibe-kanban | parallel-sessions | rejected | 2027-06-12 | The company behind it closed, and seven security advisories came out in two weeks, three of them critical.
- 2026-12-14 | github/github-mcp-server | github-access | rejected | 2027-06-12, or when a session has no gh command | A second owner for GitHub access beside gh, and a second credential with wider reach.
- 2026-12-14 | punkpeye/awesome-mcp-servers | tool-scouting | rejected | never | A list is not a tool and never a scouting source; any server it named belongs to a product repository's setup, not the factory.
- 2026-12-14 | musistudio/claude-code-router | model-routing | rejected | never | It exists to send requests to other model companies, and this factory runs on Claude only.
- 2026-12-14 | farion1231/cc-switch | model-routing | rejected | never | It switches between model providers, and a Claude subscription does not pass through its routing.
- 2026-12-14 | jarrodwatts/claude-hud | status-display | rejected | 2027-06-12 | A terminal status line that fills no job, and the desktop app reportedly does not run a configured status line.
- 2026-12-14 | rtk-ai/rtk | token-reduction | rejected | 2027-06-12, or when an independent measurement shows lower total usage at equal success | The only independent measurement found no saving, and it had a permission-gate bypass this year.
- 2026-12-14 | headroomlabs-ai/headroom | token-reduction | rejected | 2027-06-12, or when an independent measurement shows lower total usage at equal success | A local proxy that reads the subscription token, with a usage beacon on by default and only its own numbers.
- 2026-12-14 | Piebald-AI/claude-code-system-prompts | instruction-audit | rejected | 2027-06-12 | Not a tool to install; kept as a reading source for what the built-in prompt already says.
- 2026-12-14 | Leonxlnx/taste-skill | visual-direction | rejected | 2027-06-12, or when the factory builds public marketing sites | A stop hook with a ten-minute timeout, network fetches, and no better than no skill in two of three tests.
- 2026-12-14 | nextlevelbuilder/ui-ux-pro-max-skill | visual-direction | rejected | 2027-06-12 | Seven skills, unpinned servers and pointers to other model companies, and worse than no skill on detector findings in one test.
- 2026-12-14 | Nutlope/hallmark | visual-direction | rejected | 2027-06-12 | New marketing pages only, needs Chrome, and ships a script for another company's image service.
- 2026-12-14 | heydamir/unslop | design-critique | rejected | 2027-06-12, or when a measurement of its benefit appears | Created on 2026-10-29 with no measurement, and its CC-BY-4.0 licence requires credit in copies.
- 2026-12-14 | mankidev/antialgorithm | visual-direction | rejected | 2027-06-12, or when a measurement of its benefit appears | Created on 2026-11-14, a very broad trigger, and its showcase was picked from about a dozen runs.
- 2026-12-14 | remotion-dev/skills | launch-video | rejected | 2027-06-12 | No licence file on the skills repository, and Remotion itself needs a paid licence above three employees.
- 2026-12-14 | figma@claude-plugins-official | design-handoff | rejected | 2027-06-12, or when the owner works in Figma with a paid seat | About 2,335 tokens of always-on text and limits tied to the Figma seat.
- 2026-12-14 | anthropics/knowledge-work-plugins design | design-critique | rejected | 2027-06-12 | Written for Cowork, wires nine servers, and its critique is a text checklist with no screenshots.
- 2026-12-14 | ruucm/shadergradient | animated-gradient | rejected | 2027-06-12, or when a product already ships React Three Fiber | No licence file, and it needs five packages including three.js where Paper Shaders needs one.
- 2026-12-14 | paper-design/liquid-logo | animated-gradient | rejected | 2027-06-12, or when it is relicensed | PolyForm Shield, a non-compete licence; the same effect ships in Paper Shaders under Apache-2.0.
- 2026-12-14 | liquid-glass libraries | glass-effect | rejected | 2027-06-12 | Each is a single-maintainer project with thin use, two have not been pushed since June 2025, and CSS backdrop-filter covers frosted glass.
- 2026-12-14 | feralui gradients | background-assets | rejected | 2027-06-12 | A browser generator with no repository or licence; its exported files may be committed, but it is not a package to install.

## Closed

- 2026-12-14 | mattpocock/skills | clarify | adopted | never | Already the owner of fifteen jobs in toolbox.json; the audit's upstream step watches its pin.
- 2026-12-14 | anthropics/skills | skill-authoring | adopted | never | Its skill-creator is already the owner in toolbox.json; the other skills serve jobs the factory does not have.
