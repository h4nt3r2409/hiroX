# Phase 8: Independent verification and escalation

## Purpose

A report is not ready because P07 says so. This pass independently confirms that
the finding is in scope, still reproduces from a clean state, and has the maximum
demonstrable impact. It then finalizes the report and evidence.

One finding per worker. Do not verify several findings in one context; the
independence is the point.

## Boundaries

- The current `vN/` is authoritative. `v1/` is the starting point and raw
  evidence store, not the current finding.
- Do not trust P07's verdict. Re-prove the claim.
- Do not start unrelated hunting. This is verification and escalation of this
  finding only.
- Non-destructive, in-scope, researcher-owned accounts.
- Genuine screenshots only. No video. No reconstructed evidence.

## 1. Announce and load

You run inside the finding's `vN/` folder (`dig/<SEVERITY>-<slug>/vN/`). `hx`
finds the enclosing workspace from there; `report.md` and the evidence are
relative to the current folder.

```bash
hx phase start p08
pwd
cat report.md
cat ESCALATION-LOG.md
ls evidence screenshots
```

State the finding you own: `p08 working on: <absolute vN path>`.

Read:

- `report.md` — the authoritative report;
- `report-manual.md` — the cold-start capture script;
- `ESCALATION-LOG.md` — angles already tried;
- `../v1/evidence/` — raw artifacts you may reuse;
- the finding's `P09`/`P08` records if they exist.

## 2. Scope check before testing

```bash
hx scope check '<affected asset>'
```

If the asset is out of scope, stop and record it. Do not "confirm" an
out-of-scope finding. If the asset is a first-party sibling with flow evidence,
it may be in scope; check `raw/functional-sibling-hosts.tsv` and the program
brief.

## 3. Re-prove from a clean state

Reproduce the exact claim:

- fresh session / fresh browser profile;
- the documented account and role;
- the exact request or browser sequence;
- the control case;
- the expected response or visible effect.

If it does not reproduce, determine why:

- the target was fixed;
- the account state changed;
- the environment differs (prod vs staging);
- the original evidence was misread.

Record the outcome. A non-reproducing finding is `NEEDS-EVIDENCE` or a
disproof, not a verified finding.

## 4. Escalate

Build an angle list independent of P07's log. Use the same families:

- prerequisite removal and attacker delivery;
- acquisition of the victim identifier or token;
- auth, role, session, and client differences;
- tenant/object scope and impact breadth;
- alternate endpoints, API versions, methods, batch operations;
- read-to-write chains;
- victim interaction reduction;
- production vs staging vs sibling assets;
- persistence and cleanup.

For each angle: attacker start state, prerequisite, exact safe test, evidence
path, and `PROVEN` / `DISPROVEN` / `BLOCKED` / `NOT TESTED`. Theoretical outcomes
are unproven.

Stop when an angle no longer changes severity or clarity. Do not chase a new
class outside the finding.

## 5. Verdict before handoff

Write a short precondition verdict in the escalation log:

```markdown
## P08 precondition verdict
- Claim: <one sentence>
- Reproduces: yes/no
- Control: <path>
- Prerequisites proven: <list>
- Prerequisites unresolved: <list>
- Honest impact ceiling: <severity + what is demonstrated>
- Submission floor: <program floor>
- Verdict: PASS | NEEDS-EVIDENCE | REJECT
```

If the ceiling is below the program floor (Low/Info), archive the finding rather
than polishing it. If the claim is unproven, mark `NEEDS-EVIDENCE` with the exact
gap.

## 6. Update the package

- `report.md`: correct any claim that the re-proof changed. Replace weaker
  wording; do not append a diary.
- `report-manual.md`: update the runbook to match the working steps.
- `ESCALATION-LOG.md`: add the P08 angles, evidence, and counterevidence.
- `screenshots/`: re-capture anything whose steps changed.
- Severity folder: if the proven severity changed, rename it and repoint the
  finding in the same step:

  Run from the workspace root (the folder with `engagement.json`; from
  `dig/<SEVERITY>-<slug>/vN/` that is `cd ../../..`):

  ```bash
  cd ../../..
  OLD=dig/<OLD-SEVERITY>-<slug>
  NEW=dig/<NEW-SEVERITY>-<slug>
  mv "$OLD" "$NEW"
  hx finding update <F-ID> --severity <NEW-SEVERITY> --dig "$NEW"
  ```

  A rename without the `hx finding update` leaves a dangling `dig` path.

Preserve the origin provenance from v1. Do not put internal phase/model
attribution into the platform-facing report; keep it in the private log.

## 7. Scope and floor check

| Check | Fail action |
|---|---|
| Affected asset in scope | Reject or record out-of-scope |
| Class accepted by the program | Reject or reframe with evidence |
| Reproduces from clean state | NEEDS-EVIDENCE |
| Impact demonstrated | NEEDS-EVIDENCE |
| Control recorded | NEEDS-EVIDENCE |
| Evidence genuine and redacted | Fix or NEEDS-EVIDENCE |
| Severity at/above floor | Archive Low/Info |
| Duplicate candidate | Note for P10 |

## 8. Handoff

```bash
hx finding status F-001 --status verified       # or needs_evidence when a proof gap remains
hx report lint <vN>/report.md
```

When the scope/floor table above fails for a missing proof, capture, or control
(not a rejection), record `hx finding status F-001 --status needs_evidence`
instead of `verified`. `hx next` routes `needs_evidence` back to the evidence
gap; a `rejected` finding is archived under `NA-DISPROVED/`.

Write in the escalation log:

```markdown
## P08 result
- Status: VERIFIED | NEEDS-EVIDENCE | REJECTED
- Final severity: <severity>
- Evidence: <paths>
- Screenshots: <paths>
- Open limitations:
- Next: pre-gate (optional) -> P09
```

Then `hx phase finish p08`.

## Common mistakes

- Trusting P07 and skipping the re-proof.
- Using the P07 browser session or a shared profile.
- Reusing a screenshot whose steps changed.
- Escalating into a new class and calling it the same finding.
- Leaving the old severity folder name.
- Putting internal attribution in the platform report.
- Marking `VERIFIED` while a prerequisite is still assumed.
