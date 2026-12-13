---
name: hx-triage-gate
description: Phase 9 of hiroX, the final live triage gate. Use on one verified report to act as a brutally honest platform triager — reproduce, verify prerequisites and attacker delivery, distinguish security bug from intended behavior, assign evidence-based severity and classification, correct the report, and return PASS, NEEDS-EVIDENCE, or REJECTED. Also works standalone on a draft report.
license: MIT
metadata:
  author: hiroX
  version: "1.0.0"
---

# Phase 9: Final triage gate

Read `references/phase-09-triage-gate.md` completely and follow it. This wrapper
only states the preconditions, artifacts, gate, and next step.

## Preconditions

- One verified finding package (`v2/` or later) with evidence and screenshots.
- Platform rules, report format, classification catalog, and scope.
- `hx-core`, `hx-orchestrator`, `hx-scope`, `hx-report`, `hx-hunt`.

## Produces

- A corrected, submission-ready report.
- `P09-TRIAGE-GATE.md` with the decision record.
- Finding status `passed` or `rejected`; `NEEDS-EVIDENCE` keeps it active.

## Gate

`hx finding gate <id>` checks report lint, triage, severity floor, and dig
folder; then the 7 questions and the live gate judgment.

## Standalone use

If you have only a draft report and no finding record, create one so the gate can
track it:

```bash
hx finding add --title '<title>' --severity <SEV> --class <class> \
  --asset '<asset>' --report <report path>
```

Then follow the prompt. If the workspace does not exist, `hx report lint <path>`
and the prompt's judgment still work; record the result in the report and tell
the user what is missing.

## Next

`hx-duplicate-check` for a passed finding. A rejected finding is archived; a
needs-evidence finding returns to P07/P08 with the exact gap.
