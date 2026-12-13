---
name: hx-duplicate-check
description: Phase 10 of hiroX, same-program duplicate convergence. Use on one P09-passed report to compare it against a candidate manifest, decide duplicate identity by root cause/component/remediation rather than title similarity, and record material contribution. Read-only.
license: MIT
metadata:
  author: hiroX
  version: "1.0.0"
---

# Phase 10: Duplicate check

Read `references/phase-10-duplicate-check.md` completely and follow it. This
wrapper only states the preconditions, artifacts, and next step.

## Preconditions

- A P09-passed report (`finding.status = passed`).
- A candidate manifest: previously submitted reports and/or other passed reports
  from the same program.
- No network, browser, or vulnerability tooling.

## Produces

- `dug/<SEVERITY>-<slug>/DUPLICATE-CHECK.md`.
- `output/result.json` with one row per manifest candidate.
- A recommendation: submit, strengthen the canonical, or treat as a regression.

## Gate

`hx phase finish p10` checks every passed finding has a duplicate-check record.

## Next

The researcher submits through the program's channel, or the finding is
archived/merged.
