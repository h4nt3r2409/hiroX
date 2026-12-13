---
name: hx-validate-escalate
description: Phase 7 of hiroX, prerequisite-first validation and escalation. Use on every DIG and CANDIDATE in the dig tree to resolve the named prerequisite, reproduce from a clean state, push to maximum non-destructive impact, and produce a v2 report with genuine evidence. One worker per finding.
license: MIT
metadata:
  author: hiroX
  version: "1.0.0"
---

# Phase 7: Validate and escalate

Read `references/phase-07-validate-escalate.md` completely and follow it. This
wrapper only states the preconditions, artifacts, gate, and next step.

## Preconditions

- A triaged dig tree: `dig/<SEVERITY>-<slug>/v1/report.md`.
- Researcher-owned accounts and the resource inventory.
- `hx-core`, `hx-orchestrator`, `hx-hunt`, `hx-payloads`, `hx-report`.

## Produces

- `dig/<SEVERITY>-<slug>/v2/report.md`, `report-manual.md`,
  `ESCALATION-LOG.md`, `evidence/`, `screenshots/`.
- For a CANDIDATE: `REACHABLE`, `DISPROVED`, or `BLOCKED.md` with the exact
  prerequisite outcome.
- Finding status `validated` (or `rejected` on disproof).

## Gate

`hx phase finish p07` checks every DIG has a v2 report.

## Next

`hx-verify-escalate`.
