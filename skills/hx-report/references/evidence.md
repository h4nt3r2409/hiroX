# Evidence packaging and redaction

## The proof set

For a submission-ready finding:

```
vN/
  report.md
  report-manual.md
  ESCALATION-LOG.md
  evidence/
    01-attacker-request.txt
    02-victim-response.json
    03-control-own-object.json
  screenshots/
    01-cross-tenant-document.png
    02-control-own-document.png
  P09-TRIAGE-GATE.md
```

Every cited path must exist. `hx report lint` checks image paths; `hx validate`
checks finding evidence paths.

## Request/response capture

- Save the raw request line, headers, and body.
- Save the response status, headers, and the smallest body excerpt that proves
  the impact.
- Keep the control next to the exploit so a triager can compare.
- Include the date and the environment in the filename or the first line.
- Do not dump a whole page when one field proves the boundary.

## Cookie and token redaction

Replace values, keep names:

```
Cookie: session=[REDACTED]; csrftoken=[REDACTED]
Authorization: Bearer [REDACTED]
Set-Cookie: session=[REDACTED]; HttpOnly; Secure
```

Keep enough to show the mechanism: the header name, the cookie name, the token
type. Do not keep a stable suffix that could identify a real session.

For screenshots:

- blur or mask the cookie/token values in DevTools;
- hide the request body when it contains another user's PII;
- show only the fields that prove the impact;
- caption the account, action, and expected result.

## Third-party PII

Redact names, emails, phone numbers, addresses, government IDs, and faces. Keep
usernames, object IDs, and trace IDs only when needed to reproduce. If the proof
requires another user's data, take the smallest excerpt and redact the rest.

## HAR files

Do not attach a raw HAR. Sanitize it:

```bash
python - <<'PY'
import json, sys
src, dst = sys.argv[1], sys.argv[2]
data = json.load(open(src, encoding="utf-8"))
for entry in data.get("log", {}).get("entries", []):
    for h in entry.get("request", {}).get("headers", []):
        if h.get("name", "").lower() in ("cookie", "authorization", "set-cookie"):
            h["value"] = "[REDACTED]"
    for h in entry.get("response", {}).get("headers", []):
        if h.get("name", "").lower() in ("set-cookie",):
            h["value"] = "[REDACTED]"
json.dump(data, open(dst, "w", encoding="utf-8"), indent=2)
PY
```

Prefer a small request/response pair over a HAR. A HAR is bulky and leaks more
than the proof needs.

## Screenshot discipline

- Capture the real window; never reconstruct.
- Show the URL, account label, and action.
- Use one screenshot per decisive step.
- Reference it at the step it proves.
- If a capture fails, leave a specific placeholder and record why; P08 retries.
- No video, no title cards, no generated images.

## Runtime provenance

Record:

- target host and environment (production/staging);
- account labels and roles;
- API version / client version;
- browser and OS version for browser bugs;
- exact payload/script path;
- date of the test;
- any rate limit or state change caused.

## Cleanup

- Restore every account and object to its starting state.
- Remove temporary files, uploads, tokens, and listeners.
- Record what was touched and what was restored.
- Do not leave a persistent backdoor, webhook, or scheduled task.

## Final checklist

- [ ] Every claim has an evidence path.
- [ ] The control is recorded.
- [ ] Cookies/tokens/keys are redacted.
- [ ] Third-party PII is redacted.
- [ ] Screenshots are genuine.
- [ ] The report reproduces from a clean state.
- [ ] Cleanup is complete.
- [ ] No video, no generated image, no reconstructed response.
