---
description: Show the hiroX blackboard state and the next recommended actions.
argument-hint: [--phase pXX]
---

Run:

```bash
hx status $ARGUMENTS
hx brief $ARGUMENTS
hx next
```

Summarize for the user:

- target, phase, access mode, scope counts;
- goals and open intents;
- coverage gaps (classes with no terminal verdict, operations with no row);
- findings by status;
- the next three actions.

Do not start a new test from this command. If the state is empty, point to
`/hunt`.
