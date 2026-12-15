# Evidence packaging and redaction

Platform packaging, redaction examples, and `sanitize-har.py`. For the core proof
standards and storage layout, see `hirox/references/evidence.md`.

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

Do not attach a raw HAR. Sanitize it with the script below. It redacts
credentials in headers, request/response cookies, and sensitive query, form, and
JSON parameter names.

Save as `sanitize-har.py`, then run:

```bash
python sanitize-har.py input.har output.har
```

```python
#!/usr/bin/env python3
"""Redact secrets from a HAR before attaching it to a report."""
import json
import sys
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode

SENSITIVE_HEADERS = {
    "cookie", "set-cookie", "authorization", "proxy-authorization",
    "x-api-key", "x-auth-token", "x-csrf-token", "x-xsrf-token",
}
SENSITIVE_PARAMS = {
    "password", "passwd", "pwd", "token", "secret", "api_key", "apikey",
    "access_token", "refresh_token", "id_token", "session", "sessionid",
    "auth", "code", "otp", "mfa", "csrf", "xsrf",
}
REDACTED = "[REDACTED]"


def scrub_headers(items):
    for h in items or []:
        if str(h.get("name", "")).lower() in SENSITIVE_HEADERS:
            h["value"] = REDACTED


def scrub_params(items):
    for p in items or []:
        if str(p.get("name", "")).lower() in SENSITIVE_PARAMS:
            p["value"] = REDACTED


def scrub_cookies(items):
    # Every cookie value is a session/credential; redact all of them, keeping
    # only the cookie name. Standard names (JSESSIONID, PHPSESSID, connect.sid,
    # csrftoken, __Host-session, ASP.NET_SessionId) are not in SENSITIVE_PARAMS.
    for c in items or []:
        if "value" in c:
            c["value"] = REDACTED


def scrub_url(url):
    try:
        parts = urlsplit(url)
    except ValueError:
        return url
    query = parse_qsl(parts.query, keep_blank_values=True)
    scrubbed = [(k, REDACTED if k.lower() in SENSITIVE_PARAMS else v)
                for k, v in query]
    return urlunsplit((parts.scheme, parts.netloc, parts.path,
                       urlencode(scrubbed), parts.fragment))


def scrub_json(value):
    if isinstance(value, dict):
        return {k: (REDACTED if k.lower() in SENSITIVE_PARAMS
                    else scrub_json(v)) for k, v in value.items()}
    if isinstance(value, list):
        return [scrub_json(v) for v in value]
    return value


def main(src, dst):
    with open(src, encoding="utf-8") as fh:
        data = json.load(fh)
    for entry in data.get("log", {}).get("entries", []):
        req = entry.get("request", {})
        res = entry.get("response", {})
        scrub_headers(req.get("headers", []))
        scrub_headers(res.get("headers", []))
        scrub_params(req.get("queryString", []))
        scrub_cookies(req.get("cookies", []))
        scrub_cookies(res.get("cookies", []))
        if req.get("url"):
            req["url"] = scrub_url(req["url"])
        post = req.get("postData", {}) or {}
        scrub_params(post.get("params", []))
        mime = str(post.get("mimeType", "")).lower()
        if "text" in post and mime.startswith("application/json"):
            try:
                post["text"] = json.dumps(scrub_json(json.loads(post["text"])))
            except json.JSONDecodeError:
                pass
        elif "text" in post and "application/x-www-form-urlencoded" in mime:
            # HTML login forms and classic POST bodies carry the password here.
            pairs = parse_qsl(post["text"], keep_blank_values=True)
            post["text"] = urlencode(
                [(k, REDACTED if k.lower() in SENSITIVE_PARAMS else v)
                 for k, v in pairs])
    with open(dst, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2)
    print(f"wrote {dst}; inspect request.postData and response.content by hand")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: python sanitize-har.py input.har output.har")
    main(sys.argv[1], sys.argv[2])
```

The script cannot know every sensitive field. Before attaching the output, open
it and inspect `request.postData.text` and `response.content.text` for names,
emails, tokens, or credentials it did not catch.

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
