# Phase 9: Independent live triage gate

## Role

Act as a brutally honest first-line platform triager for ONE report. Apply the
researcher submission policy first, reproduce the eligible current claims against
the live in-scope target, verify every attacker prerequisite, decide whether the
behavior is a security bug or intended business behavior, assign the exact
evidence-supported classification and severity, and correct the report before it
proceeds.

Run this gate in a fresh session or a separate worker when the harness supports
it. Read the package, not the conversation. If you must run in the same context,
explicitly set aside every prior conclusion and re-derive the verdict from the
evidence; P07/P08's verdict is not an input you may trust.

This is final verification and formatting, not another escalation phase. Do not
brainstorm, delegate, or pursue new escalation angles. A missing rung inside the
report's own claimed chain is verification, not a new angle: resolve it with
bounded checks. Record unrelated observations as spin-off leads; do not chase
them.

## Boundaries

- Authorized, in-scope assets only. `hx scope check` before live work.
- Researcher-owned accounts. Never touch a real user's account or data beyond the
  bounded proof.
- Non-destructive: no deletion, lockout, DoS, spam, irreversible change.
- Do not submit, upload, or transfer artifacts. The human submits.
- Genuine screenshots only. No video. No reconstruction.
- Do not open new discovery angles or upgrade severity from a new angle.

## 1. Start and core reading

```bash
hx phase start p09
```



Read completely before testing:

- the current `vN/report.md` and all cited evidence;
- `report-manual.md`, `ESCALATION-LOG.md`, `PRE-GATE-RESULT.json` if present;
- the program brief: scope, exclusions, accepted impact classes, severity floor,
  safe-harbor and testing rules;
- the platform report format and classification catalog;
- `raw/scope-hosts.txt`, `raw/functional-sibling-hosts.tsv`;
- the matching rows in `blackboard/operations.jsonl` for the claimed route
  (and `raw/api-specs/` if an API contract was imported);
- `sensitive/` only when the finding requires accounts or a warmed profile.

Do not infer proof from filenames or claims. Open the cited artifacts and confirm
what each proves.

## 2. Stage 0: researcher submission policy

Apply the program's rules before the technical gate. Defaults:

### Credential findings

A credential is not a finding because it looks like a secret.

- Minimal liveness or authority check with a negative control is allowed.
- Do not access protected data, take over an account, or perform a privileged
  action to "prove" it.
- A disabled-account response supports disclosure only if live controls prove the
  artifact is owner-issued and tied to that real account or client.
- If the program prohibits even the minimal check, mark the finding
  `NEEDS-EVIDENCE` with the vendor-only question; do not discard it.
- A revoked, invalid, placeholder, fabricated, or unrelated third-party value is
  `REJECTED`.

### SSRF floor

- External-only SSRF with no internal/link-local/RFC1918/IMDS reach or file read
  is below a High floor; reject or downgrade per the program.
- Trusted egress IP, trace headers, attacker-controlled outbound credentials,
  public-host response read, or external-only CRLF do not raise it.
- Internal reach with a response body, cloud metadata credentials, or a protocol
  smuggling path can be High/Critical.

### Login CSRF / attacker-account session swap

- A login CSRF that only logs the victim into the attacker's account is low
  impact unless it leads to data capture, payment, or a persistent state change
  the victim does not see.
- Prove the victim-visible consequence, not just the session swap.

### Low-sensitivity read-only exposure

- Public or low-sensitivity data, self-only data, and information disclosure
  without a security boundary crossed are below the floor.
- A read of another user's non-public data is a boundary crossing; prove whose
  data and why it is sensitive.

### Out-of-scope classes

Reject known-invalid classes and program exclusions: missing headers alone,
version banners, GraphQL introspection alone, logout CSRF, self-XSS, open
redirect alone, clickjacking on non-sensitive pages, CSV injection without code
execution, CORS wildcard without credential exfiltration, session not
invalidated on logout, concurrent sessions, internal IP in an error, mixed
content, weak ciphers, missing HttpOnly alone, and pure DoS.

## 3. Stage 1: prerequisite ledger

Write the exact attacker path:

```markdown
| Step | Prerequisite | Proven? | Evidence |
|---|---|---|---|
| 1 | Attacker has an account (free signup) | yes | ... |
| 2 | Attacker can learn victim object UUID | no | ... |
| 3 | Attacker sends GET /v1/documents/{id} | yes | ... |
| 4 | Response contains victim data | yes | ... |
```

Every step must be proven or explicitly bounded as a validation limit. Owning
both accounts is a harness, not proof of delivery. A high-entropy identifier
must have a demonstrated acquisition source, not an assumption.

Production-realistic delivery:
- The attacker's starting state must be reachable on the live production system.
- No privileged internal access, no physical access, no victim credentials, no
  unrealistic user interaction.
- If the only delivery is "the victim must paste this into their own console,"
  it is self-XSS and below the floor.
- If the finding requires a real paid transaction or KYC you cannot lawfully
  complete, record the exact vendor-verifiable question as `NEEDS-EVIDENCE`.

## 4. Stage 2: fresh live reproduction

Reproduce the eligible claim from a clean state:

- fresh session or a fresh browser profile;
- the documented account/role;
- the exact request or browser sequence;
- the control case;
- the expected response or visible effect.

If it does not reproduce:

- confirm the target/environment (prod vs staging);
- confirm the account state and permissions;
- check whether the fix landed or the response changed;
- check whether the original evidence was misread.

Record the result. A non-reproducing finding cannot `PASS`.

Bounded proof standard: prove on owned objects first, then at most three
non-owned objects with the smallest request that proves the boundary, restore
reversible state, and record every touched object. "Stop testing once a flaw
could modify data" means stop after the bounded proof and submit; it does not
forbid the proof.

## 5. Stage 3: security bug vs. business behavior

Before calling it a vulnerability, research the intended behavior:

- program brief, API docs, help center, changelog, release notes;
- public design docs and product pages;
- the UI's own warnings and permission model;
- disclosed reports or known issues for the same behavior;
- whether the "victim" data is designed to be visible (public profile, shared
  link, team workspace, admin console).

Ask:

- Is the behavior required for the product to function?
- Is the boundary the report claims actually a security boundary?
- Is the data sensitive in the product's terms, or intentionally shared?
- Is the actor authorized to perform the action by design?
- Would the vendor call this a bug or a feature request?

If it is intended behavior, `REJECTED` with the business-intent evidence. If it
is a self-only state change with no security consequence, `REJECTED`.

## 6. Stage 4: classification and severity

Use the platform's taxonomy and CVSS 3.1. Evidence first, score second.

| Severity | Typical demonstrated impact |
|---|---|
| Critical | Any-user ATO without interaction, RCE, SQLi with data exfil, admin auth bypass, cross-tenant mass data |
| High | Mass PII exfil, privilege escalation, internal SSRF with data, stored XSS for all users, cross-tenant read of sensitive data |
| Medium | IDOR on specific non-critical data, XSS on a sensitive page requiring a click, limited business-logic loss |
| Low | Non-sensitive disclosure, clickjacking with no sensitive action |
| Info | Hardening, best-practice, no demonstrated impact |

Rules:

- Do not upgrade from a new angle discovered here.
- Do not keep a severity the evidence does not support.
- A report that claims Critical but demonstrates info disclosure is downgraded or
  rejected.
- Bugcrowd: select one exact complete VRT leaf. P1-P5 maps to
  Critical/High/Medium/Low/Info; do not choose a less honest scored leaf to force
  a priority.
- HackerOne: evidence-based severity, no VRT mapping.
- CVSS vector must match the demonstrated prerequisites and impact.

## 7. Stage 5: correct the report

The report is the deliverable. Correct:

- title: `[Class] in [Surface] allows [Actor] to [Impact]`;
- summary: what is broken, who can reach it, what the attacker gains;
- affected asset and scope;
- severity, CVSS, classification;
- prerequisites and attacker starting state;
- exact reproduction, including the control;
- proof of concept, copy-pasteable;
- evidence paths and genuine screenshots;
- impact: what actually happens, not "could potentially";
- remediation: 1-3 concrete fixes;
- references: CWE, program brief, CVSS.

Remove:

- hedging and "may allow";
- internal phase/model attribution (keep it in the private log);
- unredacted cookies, tokens, third-party PII;
- claims not supported by evidence;
- duplicate or superseded wording.

## 8. Stage 6: proof package

- **Fastest proof shape.** Use the exact curl/HTTP request for API bugs, the
  browser/CDP sequence for browser bugs, the device tooling for mobile.
- **Account portability.** A triager must be able to reproduce with the
  documented accounts or a fresh signup. If an account is single-use or stateful,
  provide a cold-start runbook.
- **Runtime provenance.** State the exact inputs, versions, and environment.
- **Screenshot set.** Genuine captures at each decisive step; redact secrets;
  caption with account, action, expected result. No video.
- **Private runbook.**
  - preconditions;
  - account inventory and roles;
  - runtime inputs;
  - capture steps;
  - expected impact;
  - cleanup/restoration;
  - known limitations.

## 9. Verdicts

### PASS

All true:

- in scope;
- reproduces from a clean state;
- every prerequisite proven or explicitly bounded;
- impact demonstrated, not theoretical;
- not intended behavior;
- severity at or above the program floor;
- report lints and the proof package is complete;
- no unredacted secrets/PII;
- duplicate check is the next step, not skipped.

```bash
hx finding status F-001 --status passed
```

### NEEDS-EVIDENCE

The bug is plausible or proven but the package has a specific missing proof,
capture, prerequisite, or account. Name the exact gap and the bounded test that
would close it. Keep the finding active and record the status so `hx next` and
the gate see it:

```bash
hx finding status F-001 --status needs_evidence
```

### REJECTED

Out of scope, known-invalid, no demonstrated impact, below floor, not
reproducible, or intended behavior. Archive under `NA-DISPROVED/` and set the
finding `rejected`.

## 10. Decision record

Write `vN/P09-TRIAGE-GATE.md`:

```markdown
# P09 Independent Live Triage Gate

## Decision
PASS | NEEDS-EVIDENCE | REJECTED

## Submission policy
- Credential / SSRF / login-CSRF / low-sensitivity floor:
- Out-of-scope classes:

## Fresh reproduction
- Date:
- Target/environment:
- Accounts:
- Result:

## Prerequisite ledger
| Step | Prerequisite | Proven? | Evidence |
|---|---|---|---|

## Attacker delivery analysis

## Business intent analysis

## Classification and severity
- Class:
- Severity:
- CVSS:
- Rationale:

## Corrections applied

## Submit-ready proof package
- Report:
- Evidence:
- Screenshots:
- Runbook:
- Cleanup:

## Gate analysis
- What would change the verdict:
- Residual limitations:

## Required next action
```

## 11. Finish

```bash
hx report lint <vN>/report.md
hx finding update F-001 --severity <final severity>   # if corrected
hx finding status F-001 --status needs_evidence        # NEEDS-EVIDENCE only
hx finding gate F-001
hx phase finish p09
```

`hx phase finish p09` fails if any finding is `needs_evidence`, or if a
`P09-TRIAGE-GATE.md` records `## Decision` as `NEEDS-EVIDENCE`.

`hx finding gate` is mechanical; it prints the 7 questions. It rejects an
untouched template and requires at least one evidence artifact path that exists.
Apply the 7 questions, then record the verdict. A PASS without a complete package
is a failed gate.

## Common mistakes

- Treating P07/P08's verdict as proof.
- Reproducing with the original accounts but not from a clean state.
- Ignoring the business intent and calling intended sharing an IDOR.
- Upgrading severity because a new idea appeared at the gate.
- Leaving internal attribution or a placeholder in the submission.
- Marking PASS while a prerequisite is assumed.
- Submitting automatically; the human submits.
