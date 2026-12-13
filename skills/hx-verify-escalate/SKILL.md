---
name: hx-verify-escalate
description: Phase 8 of hiroX, independent verification and escalation. Use on one v2-or-later finding to confirm scope, re-prove the finding from a clean state, push non-destructive angles, and finalize the report, evidence, and severity folder before the pre-gate and final triage gate.
license: MIT
metadata:
  author: hiroX
  version: "1.0.0"
---

# Phase 8: Verify and escalate

Read `references/phase-08-verify-escalate.md` completely and follow it. This
wrapper only states the preconditions, artifacts, gate, and next step.

## Preconditions

- A validated finding with `v2/report.md` (or later) in the current version
  folder.
- `hx-core`, `hx-orchestrator`, `hx-hunt`, `hx-payloads`, `hx-report`.

## Produces

- A re-proven finding with refreshed evidence and screenshots.
- Updated `report.md`, `report-manual.md`, `ESCALATION-LOG.md`.
- A severity folder that matches the final proven severity.
- Finding status `verified`.

## Gate

`hx phase finish p08` checks no finding is left `validated`.

## Next

`hx-pre-gate-escalation` (optional), then `hx-triage-gate`.
