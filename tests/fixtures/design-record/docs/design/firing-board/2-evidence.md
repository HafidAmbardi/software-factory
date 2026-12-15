# Evidence: room in the next firing

## Facts

| id | Fact | Class | Source |
|---|---|---|---|
| FACT-1 | The owner reports that members ask "is there room in the next glaze firing?" at the desk several times a day. | owner | Frame interview, 30 November 2026 |
| FACT-2 | 3 of the last 8 firings were overbooked and pieces were left out. | data | Sign-up sheets against the loading log, counted from the owner's photos |
| FACT-3 | In 5 of the last 8 firings at least one shelf went in empty. | data | The same sheets and log |
| FACT-4 | A firing has a kind (bisque or glaze), a cone, a loading time and 6 shelves. A claim is a number of half shelves. | repo | `src/schema.sql:1` |
| FACT-5 | The owner reports that the tablet runs as a kiosk with no browser buttons, and that members read it from about two metres before they walk up. | owner | Frame interview, 30 November 2026 |
| FACT-6 | WCAG 2.2 sets 24 by 24 CSS px as the smallest target and says larger targets help people who cannot point precisely. | desk | https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html |
| FACT-7 | A member would probably want a message when their firing is unloaded. | synthetic | model |
| FACT-8 | The tablet has a member picker and the phone has sign-in. No page shows firings; the home page lists one member's pieces. | repo | `src/routes.txt:2` |
| FACT-9 | The component library's command line lists five components: `Alert`, `Button`, `Heading`, `Sheet`, `Toast`. | repo | `src/components.txt:1` |
| FACT-10 | The pages that exist use the system typeface in black on white with one blue for links, set in one stylesheet. | repo | `src/app.css:1` |

## Assumptions

| id | Belief | Test | Status |
|---|---|---|---|
| ASSUME-1 | Members will trust a claim on the board enough to stop writing on the paper sheet. | Leave the sheet up for two firings. Refuted if more than a quarter of the pieces are on the sheet only. | open |
| ASSUME-2 | A 64 px target is large enough for a finger covered in clay. | Watch five members claim at the tablet. Refuted by more than one missed tap in ten claims. | open |
| ASSUME-3 | Members want to be told when their firing is unloaded. | Ask at the next members' meeting. Refuted if fewer than a third say yes. | open |
