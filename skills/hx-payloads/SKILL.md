---
name: hx-payloads
description: Payload router for hiroX. Use when a test needs concrete payload families, encoding/bypass tables, or a payload list beyond the hunting playbook — XSS, SQLi, SSRF, SSTI, LFI, command injection, XXE, JWT, deserialization, upload, NoSQL, GraphQL, LDAP, open redirect, cache, smuggling, race, auth bypass. Routes to local PayloadsAllTheThings and the hiroX cheatsheets.
license: MIT
metadata:
  author: hiroX
  version: "1.0.0"
  sources: PayloadsAllTheThings (MIT)
---

# hiroX payload router

Use this skill after `hx-hunt` has named the class and the context. The hunting
playbook tells you how to test; this skill gives you the payload families and the
bypass tables.

## Where the payloads live

- **Cheatsheets:** `references/cheatsheets/<class>.md` — short, original,
  high-signal: context, canaries, minimal payloads, bypasses, confirmation,
  false-positive traps.
- **PayloadsAllTheThings (PATT):** a local clone, default
  `~/.hirox/refs/payloadsallthethings`, or `$HX_PATT_ROOT`.
  `references/patt/` contains a selected, attributed subset (the README payload
  list for the top classes).
- **Hunting refs:** `hx-hunt/references/hunting/hunt-<class>.md` — the technique
  and impact context.

Fetch PATT:

```bash
python scripts/fetch-patt.py --dest ~/.hirox/refs/payloadsallthethings
# or
git clone --depth 1 https://github.com/swisskyrepo/PayloadsAllTheThings \
  ~/.hirox/refs/payloadsallthethings
```

If the clone is absent, use `references/patt/` first. If the class is not there,
use the cheatsheet and the hunting ref; do not block the test on a network
download.

## Use protocol

1. Name the context: HTML body, attribute, JS string, JSON, URL path, query,
   header, filename, template, shell, XML, object ID.
2. Pick the smallest payload family that distinguishes vulnerable from safe.
3. Use a unique canary (a distinctive 4+ digit number or random token) so your
   payload is distinguishable from the page's example text.
4. Vary one dimension at a time: encoding, case, whitespace, comment, delimiter,
   method, content type, parameter location, identity.
5. Confirm impact with a control. Reflection is not execution; a 200 is not a
   read; an error is not injection.
6. Record the verdict in the coverage ledger with the evidence path.
7. If the payload is blocked by a WAF, try a different family, not the same
   string a hundred times.

## Index

`references/index.md` maps class -> cheatsheet -> PATT directory -> hunting ref.
Start there.

## Rules

- Authorized, in-scope targets only.
- Non-destructive payloads. No destructive file writes, no command execution
  beyond the minimum proof, no data deletion, no DoS.
- Proof of concept, not exploitation at scale. Do not exfiltrate real user data.
- Payloads from PATT are reference material, not a license to attack. Adapt to the
  target, the program rules, and the context.
- Redact cookies, tokens, and third-party PII from every saved request/response.

## Attribution

The selected files under `references/patt/` are from PayloadsAllTheThings
(https://github.com/swisskyrepo/PayloadsAllTheThings), MIT. The cheatsheets are
original hiroX content that cites PATT and Claude-BugHunter where relevant.
See `THIRD_PARTY_NOTICES.md`.
