---
name: hx-pre-gate-escalation
description: Phase 8a of hiroX, one read-only independent escalation pass before the final triage gate. Use on a verified finding to look for proven deltas that materially strengthen severity, impact, exploitability, scope, or clarity, and return a structured JSON result without editing the report.
license: MIT
metadata:
  author: hiroX
  version: "1.0.0"
---

# Phase 8a: Pre-gate escalation

Read `references/phase-08a-pre-gate.md` completely and follow it. This wrapper
only states the preconditions, artifacts, and next step.

## Preconditions

- A verified finding package with `report.md` and official evidence.
- A private output root for this pass; the report hash is recorded before
  starting.
- `hx-core`, `hx-hunt`, `hx-payloads`, `hx-report`.

## Produces

- `PRE-GATE-ASSESSMENT.md` with baseline, angles, proven/disproven/blocked
  results, limits, and recommendation.
- `PRE-GATE-RESULT.json` with the structured delta and cleanup facts.
- Evidence under the private output root only.

## Gate

Soft: the result JSON exists and validates; the report hash is unchanged; the
account/state cleanup facts are honest.

## Next

`hx-triage-gate`.
