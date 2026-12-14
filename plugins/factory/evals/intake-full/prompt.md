---
description: A new feature with open design questions gets those questions before any code, and takes the full lane.
tags: [intake]
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
---

Add team accounts: several people share one workspace, an owner can invite members by email, and each member has one of two roles. Today every user has exactly one workspace: `workspaces.owner_id` is unique and points at `users.id`.
