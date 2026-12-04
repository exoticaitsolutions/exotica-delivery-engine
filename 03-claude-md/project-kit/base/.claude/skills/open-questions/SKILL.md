---
name: open-questions
description: Use whenever the spec, CLAUDE.md or requirements are unclear, missing or contradictory, before deciding how to fill the gap. Explains which gaps you may decide yourself (record in DECISIONS.md) and which you must not guess (record in OPEN_QUESTIONS.md).
---

# Handling gaps in the spec

This session runs unattended, so you can't ask anyone. That doesn't mean you
should invent answers. Sort every gap into one of two kinds.

## You decide: technical choices

Library choice within the standard stack, file layout, naming, internal helper
design, test structure, pagination defaults, log wording.

1. Choose the simpler option that fits the standard stack.
2. Add an entry to `DECISIONS.md`:

```markdown
## D-007: Offset pagination on /orders
- Context: API contract lists /orders without a pagination scheme.
- Decision: offset pagination, default limit 20, max 100.
- Alternatives: cursor pagination (more work, not needed at expected volume).
```

## You must not decide: business, data, security and money

Pricing and discount rules, who may see or change which records, data
retention, what counts as "done" for a workflow, external systems or
credentials, anything legal or contractual, anything that contradicts the
approved requirements.

1. Don't guess. Add an entry to `OPEN_QUESTIONS.md` at the repo root:

```markdown
## Q-003: Can a driver see other drivers' deliveries?
- Where: app/api/endpoints/deliveries.py, GET /deliveries
- Why it matters: decides the authorisation filter; wrong answer leaks data.
- What I built meanwhile: the endpoint returns only the caller's own records
  (the most restrictive option) and is marked TODO(Q-003).
- Options: (a) own records only, (b) all records in the same depot.
```

2. Build the rest of the feature. Where the answer is needed, take the most
   restrictive safe option (deny access, reject the input, skip the side
   effect) and leave a `TODO(Q-003)` comment at that spot.
3. Write a test that pins the restrictive behaviour, so changing it later is a
   visible, reviewed change.

`OPEN_QUESTIONS.md` is read at the review gate. An empty file means "no
business questions", so only create it when you have at least one entry.
