# Scope contract

Scope is an authorization boundary, not a discovery suggestion. The program
brief is authoritative. Discovery never expands scope.

## Before the first request

1. Read the current program brief, including exclusions and program rules.
2. Record the full scope in `engagement.json`:

   ```bash
   hx scope add --allow '*.acme.com' --note 'program brief 2026-01'
   hx scope add --allow 'acme.com'
   hx scope add --deny 'admin.acme.com' --note 'explicit exclusion'
   ```

3. Remove or replace stale rules with `hx scope remove`; it rewrites `SCOPE.md`
   so the review artifact never drifts from the authority.

4. Run the gate against every host before touching it:

   ```bash
   hx scope check https://api.acme.com || exit 2
   ```

5. Keep `SCOPE.md` in sync. `hx scope add/remove` does it for you. If the brief
   changes, update the rules and re-check every host created or discovered since.

`hx scope check` is deny-wins and default-deny. A host is in scope only when an
allow rule matches and no deny rule matches. No allow list means no
authorization, not "everything."

## Pattern grammar

| Pattern | Matches |
|---|---|
| `acme.com` | exact host only |
| `*.acme.com` | any subdomain, not the apex |
| `*acme.com` | glob |
| `10.0.0.0/8` | CIDR |
| `https://acme.com/app` | URL prefix: exact scheme, host, port, and path boundary; encoded separators and `..` are denied |
| `regex:^api\d+\.acme\.com$` | regular expression over the full target |
| `!admin.acme.com` in the allow list | negation; treat as deny |

Use the narrowest rule that reflects the brief. `*.acme.com` is not a license to
test every subdomain if the brief limits the program to `app.acme.com`.

## First-party siblings

An application may route normal product traffic through `account.acme.com`,
`auth.acme.com`, `api.acme.com`, or `billing.acme.com` while the brief names
`www.acme.com`. If the listed application directly uses the sibling for signup,
login, account management, application UI, API, or billing, it is part of the
target surface. Record the flow evidence in
`raw/functional-sibling-hosts.tsv`:

```
host<TAB>role<TAB>flow evidence
api.acme.com<TAB>api<TAB>XHR from app.acme.com/settings (HAR 2026-01-01)
```

Do not broaden from passive subdomain names, certificate transparency, or
"it resolves." Third-party identity providers, captcha, analytics, CDNs, support
SaaS, and payment processors remain external. An explicit named exclusion wins
over the sibling rule.

## Targets vs. discovery

| Source | In scope? |
|---|---|
| Program brief host or wildcard | Yes, within the wildcard |
| First-party sibling with flow evidence | Yes |
| Subdomain found only by enumeration | Only if it matches an allow rule |
| Third-party service the app calls | No |
| IP, bucket, or host referenced in JS | Only if explicitly in scope |
| Staging/dev environment | Only if explicitly in scope |
| Mobile app, API, or repo | Only if the brief includes it |

When unsure, stop and record the question. Do not "test it and see." An
out-of-scope request is a scope violation even if it finds nothing.

## Out-of-scope findings

If a test accidentally reaches an out-of-scope asset, stop, record the exact
request and the scope rule it violated, and do not repeat it. Do not include the
out-of-scope data in a report. Report only the in-scope behavior.

## Third-party data and real users

- Use researcher-owned accounts and objects first.
- At most three non-owned objects for a boundary proof, with the smallest
  request that proves the boundary.
- No bulk collection, scraping, or enumeration of real users.
- Redact third-party PII and credentials in every artifact.
- Restore reversible state; record every touched object.

## Scope checklist

- [ ] Program brief read, including exclusions and rules.
- [ ] Allow/deny rules recorded in `engagement.json`.
- [ ] `SCOPE.md` matches the JSON.
- [ ] Every host in `raw/scope-hosts.txt` passes `hx scope check`.
- [ ] First-party siblings have flow evidence.
- [ ] Third-party services are excluded.
- [ ] Test accounts are researcher-owned and recorded in `sensitive/accounts.md`.
- [ ] Human review gate exists for state-changing or externally hosted actions.
- [ ] If scope is ambiguous, the question is recorded and work is paused, not
      guessed.
