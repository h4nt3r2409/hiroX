# Evidence rules

Core proof standards and storage layout. For platform packaging, redaction
examples, screenshot discipline, and `sanitize-har.py`, see
`hx-report/references/evidence.md`.

Evidence is what makes a finding survive triage. A claim without a path is a
rumor. A screenshot that was reconstructed is fraud. The standard is the same
under every harness: capture the real request, the real response, and the real
visible effect; store it; cite it.

## What counts

| Claim | Minimum evidence |
|---|---|
| IDOR / broken access control | Two accounts, the exact request from attacker A, the response containing B's object, and a control request proving A's own object behaves differently |
| XSS | Payload reflected/stored with raw angle brackets, and a browser execution (console output or a DOM change) with a unique canary |
| SQLi | Error/boolean/time differential plus data extracted from a real table, or a working proof on an owned object |
| SSRF | The server-side request reached a listener you control, with the request line and source, or an internal response body |
| Open redirect | A 3xx to your domain, or a JavaScript navigation that actually leaves the site |
| Auth bypass | A request with no/attacker credentials reaching a protected object or action, plus a control showing a 401/403 without the bypass |
| Race | Concurrent requests producing a state that cannot occur serially, with timestamps and final state |
| File upload | The uploaded file rendered or executed from the target origin, not just a 200 |
| Business logic | The before/after state and the attacker's net gain (price, balance, entitlement, quantity) |
| Secret exposure | The secret plus a minimal liveness or authority check with a negative control; never use it beyond the permitted check |
| Account takeover | The exact takeover path from attacker start state to victim account access, with a control |

A status code alone is not evidence. A 200 on a request proves the request was
accepted, not that the impact exists. A 403 on one payload does not prove the
class is dead on every identity or method.

## Where to store

- Recon and sweep artifacts: `raw/responses/`, `raw/browser/`, `raw/js/`.
- Finding-specific proof: `dig/<SEVERITY>-<slug>/vN/evidence/`.
- Screenshots: `dig/<SEVERITY>-<slug>/vN/screenshots/`.
- Accounts and cookies: `sensitive/`; never in a report.
- Shared scripts and payloads: `raw/evidence/` or the finding's `evidence/`.

Name with a number and what it proves:

```
evidence/01-attacker-a-request.txt
evidence/02-victim-b-response.json
evidence/03-control-a-own-object.json
screenshots/01-cross-tenant-document.png
```

## Redaction

Before storing or citing:

- Replace `Cookie`, `Set-Cookie`, `Authorization`, and API-key values with
  `[REDACTED]`; keep only the header name. Do not keep a stable suffix that
  could identify a real session across reports.
- Redact third-party names, emails, phone numbers, addresses, and government IDs.
  Keep usernames, trace IDs, and object IDs that are needed to reproduce.
- Redact CSRF tokens and session IDs from screenshots or blur them.
- Do not store real-user data at all unless the finding requires a bounded
  boundary proof; then keep the smallest possible excerpt and redact the rest.
- Sanitize HAR files with a filter before attaching; never attach the raw HAR.

## Screenshots

- Capture only a real window showing real output the target produced.
- Never generate, paint, mock, or reconstruct a screenshot.
- Include the URL, the account label, and the action in the visible frame when
  possible.
- Reference the image in the report at the step it proves:
  `![A reads B's document](screenshots/01-cross-tenant-document.png)`.
- If a capture fails, leave a specific `[SCREENSHOT NEEDED: account, action,
  expected visible result]` placeholder and record why. Do not fabricate.
- No video. A screenshot set plus a request/response pair is the proof channel.

## Reproduction packet

The final finding package should let a triager reproduce from a clean state
without reading the chat:

```
vN/
  report.md
  report-manual.md          # optional cold-start runbook
  ESCALATION-LOG.md         # angles tested, proven/disproven/blocked
  evidence/
    01-request.txt
    02-response.json
  screenshots/
    01-impact.png
  P09-TRIAGE-GATE.md        # final gate record
```

The runbook states: preconditions, accounts and roles, exact runtime inputs,
capture steps, expected visible result, cleanup/restoration, and known
limitations. If a step needs a secret, point to `sensitive/`; do not paste it.

## Evidence integrity checklist

- [ ] Every claim has a path that exists.
- [ ] Every screenshot is a genuine capture.
- [ ] The control case is recorded.
- [ ] Cookies/tokens/keys are redacted.
- [ ] Third-party PII is redacted.
- [ ] Touched non-owned objects and restoration are recorded.
- [ ] The request/response pair is copy-pasteable.
- [ ] The report does not say "could potentially" or "may allow."
- [ ] The evidence survives a fresh session without the chat.
