<!-- Original hiroX cheatsheet. Sources: PayloadsAllTheThings (MIT), Claude-BugHunter (CC BY 4.0). Payload strings preserved; prose original. -->
# Clickjacking payload cheatsheet

## When to use
Use this class on a sensitive state-changing page that lacks X-Frame-Options and CSP frame-ancestors: transfer or checkout confirmation, email or password change, 2FA disable, OAuth authorize, and admin actions. Missing headers only open the test. The finding needs the page to render inside a real browser frame and the action to complete while framed.

## Contexts and signals
| Context | What to try | What proves it |
|---|---|---|
| Transfer or checkout | Overlay a decoy button on confirm | Payment submits with victim cookie |
| Account settings | Frame the email or password form | Change applied to the account |
| 2FA disable | Frame the disable control | MFA removed |
| OAuth authorize | Frame the approve dialog | Attacker app authorized |
| Admin action | Frame delete or promote | Role or record changed |
| Login | Frame the login form | Victim logged into attacker account |

## Canary
Pick a reversible action with a visible marker, such as a display name `hx-cj-7f3a` or a low-value transfer between your own test accounts. Confirm through a separate authenticated read after the framed click. Avoid destructive actions and never touch another user's data.

## Minimal payloads
Transparent overlay:
```html
<style>iframe{opacity:0.1;position:absolute;top:0;left:0;width:1200px;height:900px;border:0}</style>
<h1>Win a prize, click below</h1>
<iframe src="https://target/account/transfer"></iframe>
```
Positioned decoy:
```html
<div style="position:relative;width:600px;height:400px">
  <iframe src="https://target/account/settings/email"
          style="position:absolute;top:0;left:0;width:600px;height:400px;border:0"></iframe>
  <button style="position:absolute;top:220px;left:180px">Continue</button>
</div>
```

## Encoding and bypasses
- Framebusting via `if (top !== self)`: test with JavaScript disabled, a sandbox without allow-scripts, or an onbeforeunload 204 loop.
- `sandbox="allow-scripts allow-forms"` can keep forms working while blocking top navigation.
- X-Frame-Options ALLOW-FROM is obsolete and ignored by modern browsers.
- Double framing can defeat frame busting that only compares against the immediate parent.
- Check `frame-ancestors` in both enforcing and report-only CSP; report-only does not block.
- A SameSite=Lax or Strict cookie may stop the framed request; verify the cookie travels before claiming impact.

## Confirmation
Provide a screenshot or recording of the target page rendered inside your iframe, followed by the state change observed in the victim account. Control: frame a page that sends DENY or frame-ancestors none and show it refuses to render. Also inspect the framed request and show the victim session cookie was attached; without it the click is unauthenticated and not a finding.

## False positives and traps
- Missing headers on a public marketing page with no sensitive action.
- Header absence alone with no working frame PoC.
- Framebusting or CSP that blanks the frame; the header check missed it.
- SameSite cookies that block the framed request.
- An action that requires re-auth, OTP, or a fresh password cannot complete framed.
- JSON and API endpoints are not clickjacking targets.

## Write-back
```bash
hx coverage set --class clickjacking --shape '<shape>' --identity <identity> \
  --verdict tested|blocked|not_applicable|partial --evidence '<path>' --note '<what died>'
```
New endpoint: `hx op add --method <M> --url '<URL>' --auth <identity>`.
Confirmed Medium or above: `hx finding add --title ... --severity ... --class ... --asset ...` then `hx report new --finding <F-ID>`.

Rules: authorized/in-scope only; non-destructive; no bulk exfiltration; redact secrets.
