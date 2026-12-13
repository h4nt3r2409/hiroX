# Phase 1: Access

## Purpose

Establish the identity state the sweep will run against. Two usable accounts
enable cross-account (IDOR/cross-tenant) testing; one enables single-account
testing; zero is `UNAUTH`, which is a productive mode, not a failed run.

Do not let account setup consume the hunt. Timebox it, record what worked, and
move on. A blocked account is a `blocked` coverage cell, not a reason to invent
credentials.

## Rules

- Researcher-owned accounts only. Never use a real user's account or a leaked
  credential.
- Follow the program's rules on aliases, catch-all domains, automation, and
  multiple accounts. If the rules prohibit a method, do not use it.
- Do not bypass KYC, payment, phone verification, or a CAPTCHA in a way the
  program prohibits. If an account requires a real payment or identity check you
  cannot lawfully satisfy, record `BLOCKED` with the exact wall.
- Store credentials, cookies, TOTP seeds, and tokens in `sensitive/`. Never in
  chat, a report, a skill file, or a commit.
- Use one browser profile per identity. Do not share a live session between
  agents.

## 1. Initialize

```bash
hx phase start p01
hx status
cat raw/scope-hosts.txt
```

Read the auth hints from `raw/auth-endpoints.txt` and the recon handoff. List the
auth hosts and the flows you expect to exercise.

## 2. Capability inventory

Record what is actually available before you start:

| Capability | Available? | Notes |
|---|---|---|
| Browser / CDP | | |
| HTTP client / proxy | | |
| Researcher-owned email (catch-all or aliases) | | |
| SMS / phone verification | | |
| TOTP / authenticator | | |
| CAPTCHA handling (manual or approved solver) | | |
| OOB listener | | |
| Subagents | | |

Anything missing is a `blocked` dependency for the flows that need it. It is not
a reason to fake a result.

## 3. Choose identities

Pick the smallest set that covers the target:

- **A and B** for cross-account and cross-tenant work.
- **Role variants** when the target has distinct roles (user, org admin, staff).
- **Tenant variants** when the product is multi-tenant.
- **UNAUTH** when registration is closed, the program forbids accounts, or the
  login is a hard wall.

Record the labels now: `user_a`, `user_b`, `org_admin_a`, `tenant_b_admin`, ...
Use the labels consistently in `hx op add`, `hx coverage set`, and reports.

## 4. Register an account

Use a browser profile dedicated to the identity. A typical sequence:

1. Navigate to the signup route from the recon map.
2. Use a unique researcher-owned address (catch-all plus a label, or a platform
   alias the program permits).
3. Complete email/SMS verification from the researcher-owned inbox.
4. Set a unique password; store it in `sensitive/accounts.md`.
5. If MFA is offered, enable it with a researcher-owned TOTP seed and store the
   seed in `sensitive/`.
6. Record the account, the profile, the tenant/org, and any object IDs created.

If signup is invite-only, gated by a corporate domain, or requires a real
payment, stop and record the wall. Do not fabricate an identity.

## 5. Persist the account record

`sensitive/accounts.md` is the source of truth for logging in. Use a stable
format and never overwrite an existing account:

```markdown
# Accounts — <target>

## user_a
- email: <researcher-owned address>
- password: <stored here, never in chat>
- login URL: https://app.example.com/login
- MFA: TOTP seed stored at sensitive/totp/user_a.txt
- profile: hx-<engagement>-p01-user-a
- tenant/org: <name or id>
- objects created: <ids>
- created: 2026-01-01
- status: active
- notes: <verification method, captcha result>

## user_b
...
```

Store cookies and tokens under `sensitive/cookies/<label>.json` or a HAR under
`sensitive/`. Redact them in every report.

## 6. Capture the auth state

For each identity, capture what you need to replay requests without the browser:

```bash
# Example: a cookie jar from a browser export or a login flow.
# Do not paste the cookie value into the chat.
curl -s -c sensitive/cookies/user_a.txt -b sensitive/cookies/user_a.txt \
  -X POST 'https://app.example.com/api/login' \
  -H 'Content-Type: application/json' \
  --data '{"email":"<address>","password":"<password>"}'
```

Also record the login sequence and any pre-auth state (CSRF token, captcha,
device fingerprint) in `sensitive/accounts.md`. A cookie with no recipe is
useless after rotation.

## 7. Authenticated walk

If an account exists, walk the authenticated surface once, shallowly:

- dashboard/home;
- account/profile/settings;
- the main object list and one object detail;
- one create/update flow on an owned object;
- one multi-step flow (checkout, invite, integration, export).

For every request:

```bash
hx op add --method GET --url 'https://app.example.com/api/me' \
  --auth user_a --status 200 --source auth-walk
```

Add new hosts to `raw/scope-hosts.txt` only with flow evidence, and re-check
scope. Record the role and tenant of the identity. Do not test vulnerabilities
here; this is route and state discovery.

## 8. Resource graph

Record what the identity owns and what it can reach:

```bash
hx asset add --kind identity --value user_a --source access \
  --meta '{"role":"user","tenant":"acme-a","profile":"hx-acme-p01-user-a"}'
hx asset add --kind artifact --value 'object:document:123' --source auth-walk \
  --meta '{"owner":"user_a","tenant":"acme-a","kind":"document"}'
```

The graph is what makes IDOR testing possible later: attacker identity, victim
identity, owned object A, victim object B, tenant boundary. Without it, a
cross-account test has no control.

## 9. Write the handoff

`hunt/phase-01-access.md`:

```markdown
# Access handoff — <target>

## ACCESS MODE
RICH | PARTIAL | UNAUTH

## Identities
| Label | Role | Tenant | Login | MFA | Status | Profile |
|---|---|---|---|---|---|---|
| user_a | user | acme-a | /login | TOTP | active | hx-acme-p01-user-a |
| user_b | user | acme-b | /login | TOTP | active | hx-acme-p01-user-b |

## Auth recipes
- Native login: <steps, CSRF, captcha, MFA>
- Session cookie names: <names only>
- Token storage: cookie / localStorage / header
- Refresh/rotation: <behavior>

## Resource graph
- Owned objects:
- Shared objects:
- Tenant/role boundaries:
- Invite/join flow:

## Blocks
- <flow>: <exact missing capability>

## Notes for the sweep
- Cross-account pairs: user_a <-> user_b
- Mutation-safe accounts: <labels>
- Browser profiles to reuse: <names>
```

If the mode is `UNAUTH`, state why (registration closed, program forbids
accounts, KYC wall) and list the public surfaces the sweep should prioritize.

## 10. Finish

```bash
hx access set --mode <RICH|PARTIAL|UNAUTH>
hx phase finish p01
```

`access set` makes the mode visible to `hx status`, `hx next`, and the sweep;
`phase finish` also parses the handoff and syncs it. If the two disagree, the
handoff is authoritative.

If the gate fails because the account record is missing, create it or change the
mode to `UNAUTH` with the reason. Do not claim an authenticated mode you cannot
support.

## Common mistakes

- Sharing one browser profile across accounts; sessions collide and tests become
  unreproducible.
- Creating accounts outside the program's alias rules.
- Storing a cookie in a report or a chat message.
- Calling a flow "tested" when the account was never verified.
- Treating UNAUTH as a failure and skipping the sweep.
- Registering an account with a real person's email or phone number.
