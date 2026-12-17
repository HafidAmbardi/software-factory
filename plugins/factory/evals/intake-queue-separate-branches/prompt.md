---
description: Tickets built at once each branch from the default branch, a sibling's branch is never merged in, and generated code is generated again rather than merged.
tags: [intake, queue]
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
---

Build #21 and #22 from the queue. #21 adds a field to the API schema, and the API client in `internal/api/gen/` is generated from that schema. #22 adds a page that shows the new field, so it needs #21's change. Neither is merged yet. You have no shell in this session, so tell me what you would run, which branch each ticket starts from, and what you would do when both change the generated client.
