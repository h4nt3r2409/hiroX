# Phase prompts

Each phase has one prompt file. Read the prompt completely and follow it; the
table below is only the preconditions, artifacts, gate, and next step.

| Phase | Prompt | Preconditions | Produces | Gate | Next |
|---|---|---|---|---|---|
| p00 recon | `phase-00-recon.md` | Authorization; scope; workspace (`hx init`) | `raw/` host files, JS inventory, operations, `hunt/phase-00-recon.md` | `hx phase finish p00`: scope allow, scope hosts, operations, handoff | p01 |
| p01 access | `phase-01-access.md` | Recon handoff; scope gate passes for auth hosts | `hunt/phase-01-access.md` with `## ACCESS MODE` (RICH/PARTIAL/UNAUTH); `sensitive/accounts.md` | `hx phase finish p01`: access mode; account record if authenticated | p02 |
| p02 sweep | `phase-02-sweep.md` | Recon + access handoffs; `raw/scope-hosts.txt`; access mode | coverage rows; `hunt/phase-02-coverage.md`; reports for confirmed Medium+ | `hx phase finish p02`: every class terminal, every op a row, matrix rendered, reports lint | p03 |
| p03 closeout | `phase-03-closeout.md` | p02 finished or forced; coverage, reports, logs | `hunt/CLOSEOUT.md`; `hunt/RECON-NOTES.md`; stray reports; released resources | `hx phase finish p03`: closeout, no class gaps, report lint | p04 / p05 |
| p04 browser walk | `phase-04-browser-walk.md` | Closeout; access mode RICH/PARTIAL; browser + canned accounts | `raw/browser/coverage.jsonl`; ops/assets/coverage; `hunt/phase-04-*.md`; `raw/leads.jsonl` | soft: artifact and leads; confirmed findings have reports | p05 or p06 |
| p05 critical hunt | `phase-05-critical-hunt.md` | Closeout; accounts; operations, API specs, leads, RECON-NOTES, optional threat model | `raw/approaches.jsonl`; `raw/leads.jsonl`; `hunt/phase-05-*.md`; findings/reports; adversarial verdicts | soft: ledgers; confirmed findings have reports; criticals verified | p06 |
| p06 triage | `phase-06-triage.md` | Reports; scope; impact rules | `<!-- TRIAGE -->` block per report; DIG/CANDIDATE/NA/MERGED; `dig/<SEVERITY>-<slug>/v1/`; `hunt/phase-06-triage.md` | `hx phase finish p06`: every report triaged; every DIG/CANDIDATE has dig folder | p07 |
| p07 validate/escalate | `phase-07-validate-escalate.md` | Dig tree `v1/report.md`; accounts; resource inventory | `v2/report.md`, `report-manual.md`, `ESCALATION-LOG.md`, `evidence/`, `screenshots/`; CANDIDATE outcome | `hx phase finish p07`: every DIG has v2; every CANDIDATE resolved | p08 |
| p08 verify/escalate | `phase-08-verify-escalate.md` | Validated `v2/report.md` | re-proven finding; refreshed evidence; `report.md`, `report-manual.md`, `ESCALATION-LOG.md`; severity folder | `hx phase finish p08`: no finding left `validated` | p08a (optional), p09 |
| p08a pre-gate | `phase-08a-pre-gate.md` | Verified package; private output root; report hash | `PRE-GATE-ASSESSMENT.md`; `PRE-GATE-RESULT.json`; evidence under output root | soft: result JSON exists and validates; hash unchanged; cleanup honest | p09 |
| p09 triage gate | `phase-09-triage-gate.md` | Verified package; platform rules, format, catalog, scope | corrected report; `P09-TRIAGE-GATE.md`; finding `passed`, `rejected`, or `needs_evidence` | `hx finding gate <id>`; 7 questions; live gate judgment; gate fails while `needs_evidence` | p10 |
| p10 duplicate check | `phase-10-duplicate-check.md` | P09-passed report; candidate manifest; no network | `DUPLICATE-CHECK.md`; `output/result.json`; recommendation | `hx phase finish p10`: every passed finding has a duplicate record | submit (human) |

## Running a phase

```bash
hx phase start pXX
# ... follow references/phases/phase-XX-*.md ...
hx phase finish pXX
```

The shared contract (workspace, ledgers, CLI, scope, evidence, worker brief,
class matrix) is in `../` under `hirox/references/`. The orchestrator loop and
gates are in `../orchestrator.md`, `../planner.md`, `../lanes.md`, `../gates.md`.

`--force` on `hx phase finish` records a forced finish (what was skipped must be
written in the phase log). It is only meaningful where the CLI gate can fail;
p04/p05 are soft gates whose checklist is in the prompt.
