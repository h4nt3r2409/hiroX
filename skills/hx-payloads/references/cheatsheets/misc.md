<!-- Original hiroX cheatsheet. Sources: PayloadsAllTheThings (MIT), Claude-BugHunter (CC BY 4.0). Payload strings preserved; prose original. -->
# Misc payload cheatsheet

## When to use
Use this for leftover classes that are easy to over-report: reverse tabnabbing, CRLF or header injection, invitation and removal state desync, and low-yield auth observations. The signal is a user-controlled link with `target="_blank"`, a value reflected into a response header, a removed member whose token still works, or an invite accepted by the wrong session. Prove impact before writing anything up.

## Contexts and signals
| Context | Try | Proves |
|---|---|---|
| Links opened in a new tab | Find `target="_blank"` without `rel="noopener"` | The linked page can navigate the original tab via `window.opener` |
| Header reflection | CRLF sequences in redirect, cookie, and custom header values | A new header or cookie appears in a fresh response |
| Soft-deleted membership | Capture a token, remove the user, replay requests | Post-removal access to tenant data |
| Invitation acceptance | Consume the token from a different session or account | The invited role is granted without identity binding |
| Low-yield auth findings | User enumeration, rate-limit gaps, missing headers | Usually informational unless sensitive data or takeover follows |

## Canary
- Tabnabbing: host the linked page at a unique path (`hxk7q2x9.oob.example/phish`) and navigation there is the visible proof.
- Header injection: use a unique header name and value (`X-HX-CANARY: hxk7q2x9`) and check the next response, not the same body.
- State desync: create resources tagged `hxk7q2x9` and record exact ids and role names before removing or inviting.

## Minimal payloads
```
<a href="https://hxk7q2x9.oob.example/phish" target="_blank">open</a>
<script>if (window.opener) window.opener.location = "https://hxk7q2x9.oob.example/login";</script>
```
```
%0d%0aSet-Cookie: hxk7q2x9=1
%0d%0aX-HX-CANARY: hxk7q2x9
%0d%0aLocation: https://hxk7q2x9.oob.example/
```
```
POST /invitations/<token>/accept
Cookie: session=<different session>
{"role":"admin"}

GET /admin/orders
Cookie: session=<captured before removal>
```
## Encoding and bypasses
- CRLF: `%0d%0a`, `%0a`, `\r\n`, double encoding, Unicode line separators, null prefixes.
- `rel` values: check `noopener`, `noreferrer`, `external`, and links built by `window.open`.
- Methods and versions: try `/v1` versus `/v2`, alternate verbs, and GraphQL aliases.
- Role names: owner, admin, staff, guest, and their API representations.
- Invitations: reuse the token, change the invited email, accept before verification.
- Headers: test `Referer`, `X-Forwarded-*`, `Location`, `Set-Cookie`, and custom `X-*`.

## Confirmation
Tabnabbing requires a real browser: open the attacker page from the victim page and confirm the original tab navigates while `window.opener` is non-null. CRLF injection requires the new header in a subsequent response and a behavior change such as a cookie or redirect. Removal and invitation bugs require a body differential and an action the current identity should not be able to perform. Controls: repeat with a benign link or header, and replay with a still-authorized identity.

## False positives and traps
- `target="_blank"` alone; modern browsers may imply `noopener`, so test the real behavior.
- Tabnabbing that needs victim interaction and a user-posted link; usually low severity.
- CRLF sanitized by the proxy, with the payload visible only in the response body.
- A 200 that returns a login page or an error page rather than protected data.
- Post-removal access where the token belonged to another still-active session.
- User enumeration or missing security headers without sensitive data, which is informational.

## Write-back
```bash
hx coverage set --class <class> --shape '<shape>' --identity <identity> \
  --verdict tested|blocked|not_applicable|partial --evidence '<path>' --note '<what died>'
```
New endpoint: `hx op add --method <M> --url '<URL>' --auth <identity>`. Confirmed Medium or above: `hx finding add --title ... --severity ... --class ... --asset ...` and `hx report new --finding <F-ID>`.
