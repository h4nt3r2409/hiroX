---
name: hx-triage
description: Phase 6 of hiroX, strict first-line triage. Use on every unprefixed REPORT-*.md to apply the So-What test and prerequisite-resolution gate, dedupe on root cause, classify DIG/CANDIDATE/NA/MERGED, and copy pursued findings into the dig tree. Not new hunting.
license: MIT
metadata:
  author: hiroX
  version: "1.0.0"
---

# Phase 6: Triage

Read `references/phase-06-triage.md` completely and follow it. This wrapper only
states the preconditions, artifacts, gate, and next step.

## Preconditions

- Reports from the sweep and goal cycles.
- Program scope, impact rules, and excluded classes.
- `hx-core`, `hx-orchestrator`, `hx-scope`, and `hx-report`.

## Produces

- A `<!-- TRIAGE -->` block on every processed report.
- A disposition recorded in the triage block and finding record; NA moves
  to `NA-DISPROVED/` and MERGED is prefixed on disk.
- `dig/<SEVERITY>-<slug>/v1/` for every DIG and CANDIDATE.
- `hunt/phase-06-triage.md` with the queue, decisions, and stray recovery.

## Gate

`hx phase finish p06` checks every unprefixed report has a triage block and every
DIG/CANDIDATE has a dig folder.

## Next

`hx-validate-escalate`.
