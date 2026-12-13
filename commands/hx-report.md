---
description: Draft or lint a hiroX finding report.
argument-hint: <finding-id> | <report-path>
---

Load the `hx-report` skill.

If the argument is a finding id:

```bash
hx report new --finding '$ARGUMENTS'
```

If it is a report path:

```bash
hx report lint '$ARGUMENTS'
hx finding gate <id>
```

Fill every required section from evidence that exists. Do not invent a request,
response, screenshot, or impact. If the report is not supported by evidence, say
which proof is missing instead of polishing the prose.
