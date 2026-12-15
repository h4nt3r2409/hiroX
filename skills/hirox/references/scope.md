# Scope: the authorization boundary

Scope is an authorization boundary, not a discovery suggestion. The program brief
is the only source of scope. Enumeration, certificate transparency, JS bundles,
DNS, and "it looks like theirs" are discovery, not authorization. Discovery never
expands scope.

## Before the first request

1. Read the current program brief, including exclusions and program rules.
2. Record the full scope in `engagement.json`:

   ```bash
   hx scope add --allow '*.acme.com' --note 'program brief 2026-01'
   hx scope add --allow 'acme.com'
   hx scope add --deny 'admin.acme.com' --note 'explicit exclusion'
   ```

3. Remove or replace stale rules with `hx scope remove`; `hx scope add/remove`
   rewrites `SCOPE.md`, so the review artifact never drifts from the authority.
4. Run the gate against every host before touching it:

   ```bash
   hx scope check https://api.acme.com || exit 2
   ```

5. Keep `SCOPE.md` in sync. If the brief changes, update the rules and re-check
   every host created or discovered since.

`hx scope check` is deny-wins and default-deny. A host is in scope only when an
allow rule matches and no deny rule matches. No allow list means no
authorization, not "everything." It returns `0` for allow and `2` for
deny/no-match; a deny rule always wins, even if an allow rule also matches.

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

Add the host to `raw/scope-hosts.txt` and re-check. Do not add a sibling from a
passive DNS name, certificate transparency, or "it resolves." Third-party
identity providers, captcha, analytics, CDNs, support SaaS, and payment
processors remain external. An explicit named exclusion wins over the sibling
rule.

## Third parties

Not in scope because the application calls them:

- identity providers (Okta, Auth0, Microsoft, Google);
- captcha, analytics, CDN, WAF;
- support SaaS, payment processors;
- email/SMS providers;
- status pages and marketing sites outside the brief.

If a finding depends on a third-party behavior, report the in-scope application's
misconfiguration, not the third party's service.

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

## Ambiguity

Stop and ask when:

- the brief lists a brand but not a host;
- a sibling has no flow evidence but looks first-party;
- a wildcard could include a third-party-hosted subdomain;
- the program's exclusion text conflicts with the display scope;
- testing requires a paid transaction, KYC, or a real user's data.

Record the exact question in the phase log and wait.

## Out-of-scope contact

If a test accidentally reaches an out-of-scope asset:

1. Stop.
2. Record the exact request and the rule it violated.
3. Do not repeat it.
4. Do not include the out-of-scope data in a report.
5. Report only the in-scope behavior, if any.

## Third-party data and real users

- Use researcher-owned accounts and objects first.
- At most three non-owned objects for a boundary proof, with the smallest
  request that proves the boundary.
- No bulk collection, scraping, or enumeration of real users.
- Redact third-party PII and credentials in every artifact.
- Restore reversible state; record every touched object.

## Scope changes

When the brief changes mid-engagement:

```bash
hx scope add --allow '<new>' --note '<brief revision/date>'
hx scope add --deny '<removed>' --note '<brief revision/date>'
hx scope check '<each operational host>'
```

Update `SCOPE.md` (`hx scope add/remove` does it), re-check every host in
`raw/scope-hosts.txt`, and record the change in the phase log. A host that was
in scope yesterday is not in scope today if the brief removed it.

## Scope checklist

- [ ] Active program or written authorization confirmed.
- [ ] Program brief read in full, including exclusions and testing rules.
- [ ] Allow/deny rules recorded in `engagement.json`.
- [ ] `SCOPE.md` matches the JSON.
- [ ] Every host in `raw/scope-hosts.txt` passes `hx scope check`.
- [ ] First-party siblings have flow evidence.
- [ ] Third-party services are excluded.
- [ ] Test accounts are researcher-owned and recorded in `sensitive/accounts.md`.
- [ ] Human review gate exists for state-changing or externally hosted actions.
- [ ] If scope is ambiguous, the question is recorded and work is paused, not
      guessed.
