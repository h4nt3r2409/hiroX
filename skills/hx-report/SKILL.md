---
name: hx-report
description: Report writing and evidence packaging for hiroX. Use when a finding is confirmed Medium or above and needs a submission-ready report for HackerOne, Bugcrowd, Intigriti, Immunefi, or a generic VDP, with severity, CVSS 3.1, exact reproduction, genuine screenshots, and redacted evidence.
license: MIT
metadata:
  author: hiroX
  version: "1.0.0"
---

# hiroX report writing

A report is an argument a triager can reproduce in minutes. Every claim has a
path; every step has a control; every sentence states what was demonstrated.

## When to write

Write only for a confirmed Medium or above, or a lower finding with a proven
chain to Medium+. Low/Info stays in the phase log unless it chains.

## The shape

Full copy-pasteable templates for HackerOne, Bugcrowd, Intigriti, Immunefi, and
a generic VDP, with the `HX-FINDING` machine block and evidence naming, are in
`references/templates.md`.

```markdown
# <Class> in <Surface> allows <Actor> to <Impact>

## Summary
2-4 sentences: what is broken, who can reach it, what the attacker gains.

## Affected Asset
Exact host, path, method, parameter, version.

## Severity
HIGH

## Prerequisites
Attacker starting state, victim state, interaction, knowledge.

## Steps to Reproduce
1. Fresh session.
2. Exact request (copy-pasteable) or browser sequence.
3. Observe the exact result.

## Proof of Concept
Payload/script/steps. Include the control case.

## Evidence
- evidence/01-request.txt
- evidence/02-response.json
- screenshots/01-impact.png

## Impact
What the attacker actually does: whose data, how much, what money, what access.

## Remediation
1-3 concrete fixes.

## References
CWE, CVSS vector, program brief.
```

## Title

`[Class] in [Surface] allows [Actor] to [Impact]`

Examples:

- `IDOR in the document API allows any authenticated user to read other tenants' documents`
- `Stored XSS in the ticket subject allows a low-privileged agent to execute script in the admin console`
- `Password reset host-header injection allows an unauthenticated attacker to take over an account`

Do not use "potential", "possible", or "could". If it is not demonstrated, it is
not in the title.

## Tone

- State the demonstrated outcome, not the missing control.
- Use the exact request and the exact response excerpt.
- Quantify only what you measured. "All tenants" needs evidence of more than one.
- Include the control: what happens without the payload, or as the owner, or with
  a benign value.
- State the limitations honestly. A triager trusts a report that names its edges.
- Remove internal phase/model attribution, attempt history, and raw tool dumps.

## Platform formats

See `references/formats.md` for the per-platform field rules and severity
mapping, and `references/templates.md` for ready-to-edit templates:

- HackerOne: Summary, Steps to Reproduce, Impact, Supporting Material; CVSS 3.1.
- Bugcrowd: VRT leaf, P1-P5 mapping, description, reproduction, impact,
  remediation; severity-request paragraph if the VRT default underrates it.
- Intigriti: description, reproduction, impact, remediation, CVSS.
- Immunefi: smart-contract impact, proof of concept, affected code, mitigation.
- Generic VDP: the same shape without a platform-specific taxonomy.

## Severity and CVSS

See `references/severity.md`. Evidence first, score second. The vector must match
the demonstrated prerequisites and impact. Do not inflate a score to force a
priority; do not deflate a real boundary crossing.

## Evidence

See `references/evidence.md` and `hirox/references/evidence.md`.

- Genuine screenshots only; no reconstruction.
- Redact cookies, tokens, API keys, and third-party PII.
- Every cited path must exist.
- The report must survive a fresh session: a triager who was not in the chat can
  reproduce it.

## Create and lint

```bash
hx finding add --title '<title>' --severity HIGH --class access-control \
  --asset '<asset>' --evidence '<path>'
hx report new --finding F-001
hx report lint reports/REPORT-01.md
hx finding gate F-001
```

`hx report new` writes a template with a `<!-- HX-FINDING ... -->` block and the
required headings. Fill it; do not leave placeholders.

## The 7-Question Gate

Before submission, answer all seven in the p09 triage gate
(`hirox/references/phases/phase-09-triage-gate.md`) or
`hx-hunt/references/methods/triage-validation.md`. One wrong answer kills the
finding, not the engagement.

## Common mistakes

- "Cookie missing HttpOnly" with no XSS.
- "GraphQL introspection enabled" with no data exfil.
- "No rate limit" with no successful guess.
- "IDOR" where the identifier is high-entropy and the acquisition path is
  assumed.
- A screenshot of a 200 with no body difference.
- A report that says "could potentially" because the impact was not proven.
- An unredacted cookie or a real user's data in the evidence.
