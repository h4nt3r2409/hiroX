---
name: hx-critical-hunt
description: Phase 5 of hiroX, the critical-impact goal cycle. Use to hunt money, account takeover, RCE, cross-tenant data, or admin access with one serial authenticated browser walk plus up to 3-4 stateless workers on server-side leads. Reports every confirmed Medium or above.
license: MIT
metadata:
  author: hiroX
  version: "1.0.0"
---

# Phase 5: Critical hunt

Read `references/phase-05-critical-hunt.md` completely and follow it. This
wrapper only states the preconditions, artifacts, and next step.

## Preconditions

- Closeout complete; access mode known; accounts in `sensitive/`.
- Threat model, operations, leads, and the 42-class coverage matrix.
- `hx-core`, `hx-orchestrator`, `hx-hunt`, `hx-payloads`, `hx-report`.

## Produces

- `raw/approaches.jsonl` (search portfolio) and `raw/leads.jsonl`.
- `hunt/phase-05-*.md` angle logs.
- New coverage rows, findings, and reports for every confirmed Medium+.
- An independent adversarial verdict for every claimed critical.

## Gate

Soft: the approach/lead ledgers exist; confirmed findings have reports; claimed
criticals have an adversarial verification record.

## Next

`hx-triage` when the goal count, timebox, or coverage is exhausted.
