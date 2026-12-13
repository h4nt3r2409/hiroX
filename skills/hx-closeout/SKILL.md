---
name: hx-closeout
description: Phase 3 of hiroX, the sweep close-out. Use to audit coverage, recover stray findings from phase logs, validate report shape, release browser/OOB resources, and write the handoff the goal cycles start from.
license: MIT
metadata:
  author: hiroX
  version: "1.0.0"
---

# Phase 3: Close-out

Read `references/phase-03-closeout.md` completely and follow it. This wrapper
only states the preconditions, artifacts, gate, and next step.

## Preconditions

- Phase 2 sweep finished or forced with a written reason.
- `blackboard/coverage.jsonl`, operations, reports, and phase logs.
- A list of live resources: browser profiles, OOB listeners, temp servers.

## Produces

- `hunt/CLOSEOUT.md` with coverage, reports, blocks, and handoff.
- `hunt/RECON-NOTES.md` with untested shapes and chains not attempted.
- Recovered `REPORT-stray-*.md` for any confirmed finding left only in a log.
- Released browser profiles, OOB listeners, and temporary resources.

## Gate

`hx phase finish p03` checks the closeout, no class gaps, and report lint.

## Next

Goal cycles: `hx-browser-walk` and `hx-critical-hunt`.
