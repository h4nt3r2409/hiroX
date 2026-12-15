# Phase 4: Authenticated browser walk

## Purpose

Use one real authenticated session to discover what HTTP-only testing cannot see:
the application's actual flows, client-side sinks, cross-origin behavior, upload
handling, and UI-reachable authorization boundaries.

This is a serial discovery cycle. Do not fan out. The browser is the single
source of truth; parallel navigation corrupts the session and the evidence.

## Goal

Walk every reachable menu, form, upload, settings page, integration, and
multi-step flow end to end. For each surface, decide whether a browser-driven bug
class applies, test it, and record the verdict. Hand server-side leads to
p05 (`phase-05-critical-hunt.md`).

## 1. Setup

```bash
hx phase start p04
hx status
cat hunt/CLOSEOUT.md
cat hunt/phase-01-access.md
```

Load:

- the `hirox` contract (`../worker-brief.md`, `../orchestrator.md`).
- `hx-hunt` routing for browser classes: `xss`, `dom`, `csrf`, `oauth`, `saml`,
  `session`, `access-control`, `file-upload`, `cache`, `open-redirect`.
- `hx-payloads` for XSS/DOM payloads.

Acquire one browser profile dedicated to this cycle. If your harness has no
browser automation, use a manual browser and copy the requests into evidence; if
no browser is available at all, mark browser-only classes `blocked`, not tested.

## 2. Browser coverage ledger

Before testing a surface, append a `pending` event. After the verdict, append a
terminal event. The ledger survives compaction.

`raw/browser/coverage.jsonl`:

```json
{"url": "https://app.example.com/settings/profile", "surface": "profile",
 "auth_state": "user_a", "actions": ["open", "edit", "upload"], "status": "pending"}
{"url": "https://app.example.com/settings/profile", "surface": "profile",
 "auth_state": "user_a", "actions": ["open", "edit", "upload"], "status": "tested",
 "verdict": "no_issue", "evidence": "raw/browser/2026-01-01-profile-upload.txt"}
```

Statuses: `pending`, `tested`, `blocked`. A `pending` row is a to-do; a walk with
pending rows is not finished.

## 3. Walk order

Prioritize the surfaces that carry the highest impact:

1. Login, signup, password reset, MFA, OAuth/SAML/SSO.
2. Account settings: email change, password change, MFA reset, sessions,
   connected accounts, API keys.
3. Organization/tenant settings: members, roles, invitations, billing,
   integrations.
4. The main object lifecycle: list -> detail -> create -> edit -> share ->
   delete -> restore.
5. Uploads: avatar, profile picture, documents, attachments, imports, exports.
6. Admin or staff surfaces if the account has a role that can reach them.
7. Public/share pages and any cross-origin embed or postMessage consumer.

For each: read the flow, note every request, then test the browser-driven classes
that apply.

## 4. What to test here

### DOM XSS and HTML injection

- Identify sources: URL fragment/query, `postMessage`, `localStorage`,
  `document.referrer`, `window.name`, server-rendered data.
- Identify sinks: `innerHTML`, `outerHTML`, `insertAdjacentHTML`, `eval`,
  `Function`, `setTimeout(string)`, `document.write`, jQuery `.html()`,
  `dangerouslySetInnerHTML`, template engines.
- Confirm execution with a unique canary in a browser console or a DOM change.
  Reflection without execution is not XSS.

### postMessage

- Enumerate `message` listeners. Check `event.origin` validation and the
  `targetOrigin` of `postMessage`.
- Test from a cross-origin page you control (or a local file): can you send a
  message that reaches a sensitive sink, changes state, or leaks data?
- Record the origin, the message shape, the handler behavior, and the impact.

### CSRF

- Identify state-changing requests with cookie auth.
- Check for a CSRF token, `SameSite`, `Origin`/`Referer` validation.
- Build a cross-site proof that actually changes state on the victim's account.
  A missing token alone is not a finding; the state change is.

### UI-reachable IDOR / access control

- Change object IDs in the browser or in a replayed request.
- Test the UI route directly without the navigation guard (the API is the real
  boundary, but the UI may reveal hidden routes).
- Use the attacker/victim pair from Phase 1. Prove both the authorization break
  and the identifier acquisition path.

### OAuth / SAML / SSO

- Walk the full flow: initiate, consent, callback, token exchange, account link.
- Check `state`, `nonce`, `redirect_uri` validation, PKCE, audience, issuer,
  signature, and account-linking behavior.
- A login CSRF or account-link CSRF needs a real victim-session proof.

### Uploads

For every upload surface:

- oversize / truncated file;
- wrong MIME and wrong extension;
- double extension (`x.php.png`, `x.svg.html`);
- path-traversal filename;
- SVG/HTML content rendered from the target origin;
- metadata/EXIF injection;
- server-side processing (thumbnail, AV, converter) with an OOB or error probe.

A 200 upload is not a finding. The finding is execution, rendering, traversal, or
processing impact.

### Cache

- Authenticated response cached and served to an unauthenticated user.
- Path normalization / extension confusion (`/account/profile.css`).
- Cache key missing a header that changes the response.

Confirm with two identities or two sessions and a real body difference.

## 5. Log as you go

One angle per file, written before testing:

`hunt/phase-04-<slug>.md`:

```markdown
# <angle>

## Hypothesis
## Surface / account
## Tried
- request/response paths
## Result
## Status
DEAD | PARTIAL | CONFIRMED-MEDIUM | CONFIRMED-HIGH | CONFIRMED-CRITICAL
```

Also maintain `raw/leads.jsonl` for server-side leads:

```json
{"id": "L-001", "surface": "import URL field", "url": "...",
 "class": "ssrf", "status": "queued", "evidence": "..."}
```

## 6. Hand off server-side leads

The moment the walk exposes a server-side lead (URL fetcher, webhook, import,
template, SQL-backed search, upload processor, cloud metadata path), add an
intent and either:

- dispatch a worker with the worker brief (if subagents are available), or
- queue it for p05 (`phase-05-critical-hunt.md`).

Do not chase it in the browser and lose the walk. A promising lead does not
excuse unfinished browser coverage.

## 7. Confirm and report

For every confirmed Medium+:

```bash
hx finding add --title '<title>' --severity HIGH --class <class> \
  --asset '<asset>' --evidence '<path>'
hx report new --finding <F-ID>
```

Capture genuine screenshots at the step they prove. Reference them inline.
Redact cookies and third-party PII. No video.

## 8. Finish

Write `hunt/phase-04-browser-walk.md` with:

- coverage count: surfaces walked, pending, blocked;
- confirmed findings;
- leads and their status;
- account state and restoration;
- browser profile release.

```bash
hx phase finish p04   # soft gate: record pending/blocked in the phase log
```

Then run p05 if leads remain, or p06 (`phase-06-triage.md`) if the goal
is satisfied.

## Common mistakes

- Parallel navigation on one session.
- Exploring menus forever without testing a sink.
- Calling reflection an XSS.
- Reporting a missing CSRF token without a state-change proof.
- Testing a UI route and concluding the API is safe, or vice versa.
- Forgetting to log a dead angle.
- Leaving the browser profile or an upload artifact behind.
