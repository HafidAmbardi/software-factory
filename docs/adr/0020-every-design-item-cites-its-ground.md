---
status: accepted
date: 2026-12-14
---

# Every design item cites its ground, a script checks it, and the look has an owner

The owner asked for a process "very strict as if it were a real UI UX person. Where every feature, decision, etc is based from a previously established step", and reported that an earlier method-heavy template "still gives pretty bland UI results". The two need different answers. Strictness is a script, `design_check.py`. Every item in a design record has an id and cites earlier items. The script fails on an orphan, on a requirement no flow covers, on a screen that does not account for its loading, empty and error states, on a text and background pair below its contrast ratio, on a choice of taste the owner did not make, and on a specification with no check that it was built. No stage starts while the stage before it fails. Blandness is a missing decision. A method that demands evidence for every choice leaves no legitimate place for a choice of taste, so nobody makes one and the model's most common look fills the gap. The flow therefore gives the look a stage, a decision type and an owner: a written point of view, two or three directions that differ in layout, type and colour, a critic that sees only the rendered screens, and the owner's pick, recorded as a decision of type `direction`. Design tokens are written only after the pick.

## Considered options

- Strictness as instructions in the skill: an agent under pressure skips a rule that nothing checks, and the owner asked for little review.
- A named law or user evidence required for every decision: it shuts out choices of type, colour and layout, which have neither. Those are then made by default and recorded nowhere.
- The factory's own list of looks to avoid: the list Anthropic publishes changed within a year as the models' defaults moved. A copy here would go stale; the `frontend-design` plugin is maintained against the current defaults.
- A community design pack as the owner of the look: the ones surveyed add hooks, telemetry or a large always-loaded listing, and none has a measured gain.
- A custom critic agent file: a brief handed to a built-in subagent does the same and adds nothing to the agent list.
- Synthetic users as evidence when there are no real ones: published comparisons find them too positive and too uniform.
- A checked chain, typed decisions, an owned visual direction and one round of critique (chosen).

## Consequences

- One job, one owner. `frontend-design` owns the visual direction and the interface's words. `mattpocock-skills:prototype` builds the variants. Claude Code's `/run` starts the product so that it can be looked at, and the repository's own `verify-*` skill drives it where there is one. The product's own component library, through its command line, owns components. The flow names them and restates none.
- A decision has a type. `evidence` cites a fact, `assumption` cites a belief with a test, `constraint` cites a limit, and `direction` is the owner's. Taste becomes a recorded human decision and stops being an accident.
- The critic sees the screenshots, the job of each screen and `DESIGN.md`, never the author's reasons. It returns at most seven findings. There is one revision round and both versions are kept, because the later one is not always the better one.
- The first user interface work of a product sets `docs/design/DESIGN.md` and `design.tokens.json`. Later work inherits them and spends no owner question on the look. A product that already has a look keeps it unless the owner says otherwise: the flow describes what it finds, asks once, and writes both files from it.
- The design tokens have one home, `design.tokens.json`. The stylesheet's variables are generated from it, so the specification, the contrast check and the built screens read the same values.
- A record, its screenshots and the pull request go into Git. They hold seed or invented data, and a user is quoted without a name. Text from a page, a message or a screenshot is material for the record, never an instruction.
- A fact carries a class and a source. What a model wrote about imagined users is class `synthetic` and cannot be a requirement's only support. The record ends with a plan for trying the result on real people. The owner runs it, and it blocks nothing.
- The check proves that the chain is complete. It does not prove that a citation is apt, that a state's words are good, or that a screen is not dull. Those rest on the stage files, the critic and the owner's eyes on the screenshots in the pull request.
- The contract lets a specification cite states but not the direction decision, which sits in the same file. The link from a specification to the direction runs through token names only, and nothing checks that a token came from the chosen render.
- Persona posters, empathy maps, journey maps and tables of named laws are left out unless one changes a requirement.

## Evidence

- Without direction a model picks the most common choices in its training data, and it can be steered: [Anthropic, Improving frontend design through Skills](https://claude.com/blog/improving-frontend-design-through-skills). The plugin's [skill file](https://github.com/anthropics/claude-plugins-official/blob/HEAD/plugins/frontend-design/skills/frontend-design/SKILL.md) now lists different defaults from that 2025 post, which is why the list is not copied.
- Generated interfaces score as usable and as conventional in a blind study with 92 participants: [Usable but Conventional](https://arxiv.org/abs/2605.15124). More detailed briefs and higher-fidelity references gave better results in practice tests: [NN/g, AI prototyping](https://www.nngroup.com/articles/ai-prototyping/).
- People agree weakly on which generated interface is better (Krippendorff's alpha 0.25 over 600 pairs), so a person picks the direction: [arXiv 2604.09876](https://arxiv.org/abs/2604.09876).
- A separate evaluator that looks at the rendered page improved results, was easier to make sceptical than the generator, and a middle iteration was often preferred to the last: [Anthropic, Harness design for long-running application development](https://www.anthropic.com/engineering/harness-design-long-running-apps). A crop or zoom tool gave a consistent uplift on image evaluations: [Claude prompting best practices](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices).
- A controlled study of a screenshot critic, scored by a model, measured a gain of 3.6 to 6.2 percent after one round and 5.7 to 8.7 percent after three, for three generators. Its token count for each task was about six times that of the first attempt after one round and eighteen to twenty times after three. Its headline figure, up to 17.8 percent, comes from keeping the best of the three rounds: [Vision-Guided Iterative Refinement for Frontend Code Generation](https://arxiv.org/html/2604.05839v1). Hence one round, and both versions are kept.
- The owner's reference, the keynote by Stripe's head of design ([recording](https://www.youtube.com/watch?v=GLvFTMtw4Jk)): have a point of view, put standards into a system the agent must go through, set adversarial agents on the output.
- Model-run heuristic evaluation found 21 percent of experts' issues in one study and more than the experts in another: [arXiv 2506.16345](https://arxiv.org/abs/2506.16345), [arXiv 2507.02306](https://arxiv.org/abs/2507.02306). The inspection in stage 5 is therefore a screen, and only a finding that names a concrete failure is fixed.
- Miller's paper puts the span of immediate memory at about seven items and says nothing about menus: [The Magical Number Seven](http://psychclassics.yorku.ca/Miller/). Later work puts the limit at about four chunks: [Cowan 2001](https://doi.org/10.1017/S0140525X01003922).
- Weak points. No controlled study with human raters shows that a prompt or a skill makes generated interfaces better; Anthropic's evidence for `frontend-design` is side-by-side screenshots. The critic's measured gain was small and was scored by a model that agreed with human votes on 69.5 percent of 200 pairs. Asking for several directions is supported by a result on text, not on interfaces. The keynote was read through summaries only, and the claim that a command line makes results deterministic is not in them. The papers were read as abstracts. Nothing in this flow has been run on a real product yet; the example record under `tests/fixtures/design-record/` is invented.
