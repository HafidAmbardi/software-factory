---
status: accepted
date: 2026-12-14
---

# The design flow is a user-only skill in the factory plugin, and the interview is a technique inside it

The owner asked for a user interface flow that can be used or skipped: "think about how I can integrate a UI UX flow into the process if I want to (optionally I can go straight into prompting for a feature to be changed without doing the UI/UX flow)". The flow is one more skill in the `factory` plugin, named `design`, with `disable-model-invocation: true`. Claude Code keeps such a skill out of the session's skill list, so a repository that never designs a screen pays no prompt text for it. The owner starts it with `/factory:design`, or the full lane reaches it by reading its file when a change adds or reshapes a screen and the owner agrees. The fast and bug lanes never mention it. The owner also asked which of the interview and the design process comes first: "I imagine the grill me might supersede the UI UX process or the other way around". Neither replaces the other. The interview is used twice inside the flow: first about the problem, the people and the outcome, and again about trade-offs once the evidence is collected. The stages run frame, evidence, define, structure, skeleton, then the lane's design check, then surface, then the lane's build, then QA, then the lane's review. The owner also noted that "a lot of the design skills should be used during development". So the skill that owns the look is used twice, to draw the directions and again to build every screen, and the critic looks once more at what was built.

## Considered options

- A separate repository or a second plugin for design: it adds an install step and a second version to keep in step, and saves no prompt text, because a user-only skill already costs nothing until it is started.
- A fifth lane: the flow is not an alternative to the full lane. It needs the lane's build, verify and review steps, and a lane of its own would copy them.
- A skill the model may start by itself: its description would sit in every session of every product repo, and the owner asked for "unused skills etc aren't being added to the prompt needlessly".
- The interview first and complete, then design: the interview would settle the solution before any fact was looked up, and the stages after it would only decorate it.
- The flow in place of the interview: nobody would ask the owner for goals, limits and trade-offs, which only the owner holds.
- One user-only skill, stage files read one at a time, the interview inside stages 1 and 3 (chosen).

## Consequences

- The full lane gains one condition and one step. With the flow on, stages 1 to 5 take the place of the lane's clarify step, so the interview is not run twice.
- The lane's design check comes after the skeleton and before the surface, because a flow can force a change to the data model and the look should wait for that.
- The model cannot start a user-only skill, so the lane reads `SKILL.md` as a file. In that case `${CLAUDE_SKILL_DIR}` is not filled in, and the file says what it means. This has not been exercised in a session.
- The lane asks about the flow once, in one sentence. A "no" costs the owner one line and is not asked again for that work.
- Design skills work during the build, not only before it. The build makes every screen with `frontend-design`, with `DESIGN.md` and the design tokens as its brief. The UI rule file that setup writes loads by itself when an interface file is touched. Stage 7 puts the built screens in front of the critic.
- The owner's lists of interface advice and of libraries were checked item by item, and most of it stays out of a product repository. The owner said later: "I just was giving a whole bunch of stuff to check for but I don't know if they should be included in the final repo", and "some are repository specific and can cause bloat instead". The rule file holds seven lines: what applies to any interface and no check catches. One check goes into every repository with pages, the accessibility scan, and three more are offered when their condition holds. The factory names no packages; five rules cover whatever an interface adds. Taste, such as blur placeholders, alpha borders, the concentric corner radius or a parallax scene, belongs to a product's design files. Behaviour that only some products have, such as one-time codes, optimistic updates, undo or a command menu, is designed in the flow's states when a product has it. One item was wrong as listed: acting on pointer down fails [WCAG 2.5.2](https://www.w3.org/WAI/WCAG22/Understanding/pointer-cancellation.html). A line enters the rule file when the agent got the same thing wrong twice in that repository.
- Work that is split into tickets runs stage 7 once, as a last ticket that all the others block. A ticket alone cannot pass it, because the check wants every specification shown as built.
- Small changes and bugs skip the flow. The three sizes are set by counting screens. No source gives those thresholds; they are this factory's choice.
- The owner answers at three points: the frame, the trade-offs and the visual direction. A later stage that changes a row they confirmed goes back to them. That fits an owner who wants few questions. It also means every other choice is the flow's, so each choice between alternatives is written down with who made it.
- Stage files and templates are read one at a time. A session that never designs a screen loads nothing of the flow. The full lane's file holds one paragraph about it, 651 characters, which is read when that lane is chosen. A repository with a user interface that installs `frontend-design` also carries that plugin's line in the skill list of every session, about 51 tokens.

## Evidence

- A user-only skill is not listed and nothing of it loads until it is started: [Claude Code skills](https://code.claude.com/docs/en/skills.md).
- Stakeholder interviews belong at the start, give goals, measures and limits, and give only second-hand information about users: [NN/g, Stakeholder Interviews 101](https://www.nngroup.com/articles/stakeholder-interviews/). When time is short, spend it on understanding the problem first: [NN/g, UX Research Cheat Sheet](https://www.nngroup.com/articles/ux-research-cheat-sheet/).
- ISO 9241-210:2019 orders the activities as context of use, requirements, design solutions, evaluation, and says that needs emerge during development, so earlier outputs are amended. The Design Council's double diamond and Garrett's planes (strategy, scope, structure, skeleton, surface) put structure before layout and layout before the look. The stage names follow Garrett.
- Effort follows risk: GitLab's product flow skips validation for bug fixes and well-understood small changes, and ISO 9241-210 says each activity applies "to a greater or lesser extent".
- Weak points. The size thresholds, the placement of the lane's design check and the three owner points are inferences from these sources, not prescriptions found in them. Only parts of the ISO text and of Garrett's book were read. No test shows that this order gives better screens in this factory. Three of the eval cases added with this record test routing: that the lane asks once, and that it stays silent for a small change or after a refusal. One tests the first stage: asked for a tab, the flow asks about the problem before it designs anything. No case reaches stages 2 to 7. One trial on an invented product did; decision 0020 says what it showed.
