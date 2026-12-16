# Skills and packages for the look

Which tool does which job when the design flow reaches the look, and when each is offered. Stage 6 reads this once, and so does a build that makes a screen. A package is offered at the build, never in the design record, which chooses no technology; the one exception is Leonardo, which only computes colours for the token file. One job has one owner: where the product already has a tool for a job, that tool keeps it.

Nothing here is installed by the factory. A row marked "offer" is put to the owner once, when its condition holds, with its install command from its own page and what it costs. What the owner takes is written into "Packages and skills in use" in `docs/design/DESIGN.md`, and a later session uses what stands there without asking again. The five rules for adding a package are in [../setup/playbooks/frontend.md](../setup/playbooks/frontend.md): among them, read the licence of the exact version and pin the version. Read a skill's files before it is installed, because a skill runs with the session's rights.

## Always

| Job | Owner | Used in |
|---|---|---|
| The look, the interface's words, and building each screen | `frontend-design`, Anthropic's plugin | Stage 5 for the words, stage 6 for the directions, the build for every screen |
| Judging a rendered screen | The flow's own critic, [critic.md](critic.md), which sees screenshots only | Stages 6 and 8 |
| Contrast of every text and background pair | `design_check.py` | Stages 6 to 8 |
| Accessibility of rendered pages | `@axe-core/playwright`, set up by the front-end playbook | The verify command |

## Offer when the condition holds

| Job | Tool | Offer when | Step | Know before offering |
|---|---|---|---|---|
| Components and their source | shadcn/ui | A React product with no component library, or one that already has `components.json` | The build, for the theme variables and the components | It writes a default theme. Replace every value of it with the tokens, or the product looks like every other one built this way. Its skill and its MCP server run `shadcn@latest`: use the command line at the version the repository pins. |
| A colour scale from one brand colour | Adobe Leonardo, `@adobe/leonardo-contrast-colors` | The owner hands over a brand colour, or a direction needs more than six colours | Stage 6 step 9, as a script that writes the token file | It builds colours to a target contrast ratio. The check still computes every pair. |
| A second look at built screens for the marks of generated design | Impeccable: `npx impeccable detect`, then `/impeccable critique` | The owner wants a second opinion after the critic, or the critic found nothing on a screen the owner calls bland | Stage 8 step 6 | Install it by copying the skill, not with its installer, which adds hooks that run on every edit. Use its review commands only: `frontend-design` builds. |
| Long text: a landing page, onboarding, help, an email | Humanizer | The work holds prose longer than a label or a message | The build, after the text is written | It edits prose. The words of buttons, headings and messages stay with `frontend-design`. |
| An animated gradient, grain or a liquid-metal mark | Paper Shaders, `@paper-design/shaders-react` | The chosen direction's one bold element is such a surface | The build | Version 0.0.x: pin it exactly. Stop it under `prefers-reduced-motion`. |
| A real 3D scene | React Three Fiber | The chosen direction's one bold element is a 3D object a person turns or enters | The build | Load it only on the screen that shows it. |
| Stills and short demos of the product for its own marketing page | Stageshow | The work includes a marketing page that shows the product | The build | Its licence sits in its own folder. It draws the product, so run it after the screens exist. |

The bold element is decided in stage 6, by the owner's pick. A package never comes first: no direction is chosen because a library could draw it.

## Not taken

Looked at and left out. `docs/factory/watchlist.md` holds the date and the source for each named project, and when it is looked at again.

| Candidate | Why not |
|---|---|
| Unslop | The critic has this job, and one second opinion is on offer already. Its licence asks for credit in every copy. |
| Hallmark | It builds whole pages from its own themes, which is the job `frontend-design` has here. |
| shadergradient | Five packages for what Paper Shaders does with one, and no licence file. |
| liquid-logo | A demo under a non-compete licence. The effect ships in Paper Shaders. |
| Liquid-glass libraries | `backdrop-filter` in CSS does it without a package, and the best-known ones are no longer maintained. |
| feralui gradients | A page in a browser with no package, so a session cannot use it, and its terms do not cover use in a product. |
| A colour picker with a screen | A session cannot use one. Leonardo does the job as code. |
