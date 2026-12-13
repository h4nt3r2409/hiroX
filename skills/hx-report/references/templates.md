# Report templates

## Generic / HackerOne

```markdown
<!-- HX-FINDING
id: F-001
title: <Class> in <Surface> allows <Actor> to <Impact>
severity: HIGH
class: access-control
asset: https://api.example.com/v1/documents/{id}
status: candidate
-->

# <Class> in <Surface> allows <Actor> to <Impact>

## Summary

<2-4 sentences: what is broken, who can reach it, what the attacker gains.>

## Affected Asset

`https://api.example.com/v1/documents/{id}` (production, API v1)

## Severity

HIGH

## Prerequisites

- Attacker: any authenticated user with a free account.
- Victim: any user with a document.
- Interaction: none.
- Knowledge: the victim's document UUID, obtained from `<source>`.

## Steps to Reproduce

1. Sign in as attacker A (`user_a`) and capture the session cookie.
2. Create an owned document and record its id `<A-DOC>`.
3. Sign in as victim B (`user_b`) and record B's document id `<B-DOC>`.
4. Send:

```http
GET /v1/documents/<B-DOC> HTTP/1.1
Host: api.example.com
Cookie: session=[REDACTED]
```

5. Observe the 200 response containing B's document body.
6. Control: the same request for `<A-DOC>` returns A's document; A's token for a
   random UUID returns 403.

## Proof of Concept

<Exact payload/script, or the browser sequence. Include the control.>

## Evidence

- `evidence/01-attacker-request.txt`
- `evidence/02-victim-response.json`
- `evidence/03-control-own-document.json`
- `screenshots/01-cross-tenant-document.png`

## Impact

An authenticated attacker can read any tenant's document by substituting the
document UUID. The response includes `<fields>`, which are private to the owning
tenant. `<N>` documents were reachable in the bounded test; bulk collection was
not performed.

## Remediation

1. Enforce an object-level authorization check that scopes the lookup to the
   caller's tenant.
2. Return 404 for objects outside the caller's tenant.
3. Add a regression test for cross-tenant object access.

## References

- CWE-639: Authorization Bypass Through User-Controlled Key
- CVSS 3.1: `CVSS:3.1/AV:N/AC:L/PR:L/UI:N/S:U/C:H/I:N/A:N` (6.5)
- Program brief: <link>
```

## Bugcrowd

Add the VRT leaf and the severity-request paragraph when needed:

```markdown
## Severity Request

VRT: `broken_access_control.idor` (P3, default)
Requested: P2
Reason: The demonstrated read crosses a tenant boundary and exposes `<sensitive
fields>` for every document, not just one object. Evidence: `evidence/02-...`.
```

## Intigriti

Use the generic template minus the `HX-FINDING` block if the platform rejects
HTML comments in the description; keep the machine block in the local copy and
paste the body.

## Immunefi

```markdown
# <Impact category> in <Contract>

## Impact

<Exact Immunefi impact category and the funds/state at risk.>

## Affected code

- Repository:
- Commit:
- File/function/line:

## Proof of Concept

```solidity
// Foundry test
```

## Vulnerability details

<Root cause, attack path, preconditions.>

## Recommendation

<Concrete fix.>
```

## Evidence naming

```
evidence/
  01-request.txt
  02-response.json
  03-control.json
screenshots/
  01-impact.png
  02-control.png
```

## Machine block

`hx report new` writes:

```markdown
<!-- HX-FINDING
id: F-001
title: ...
severity: HIGH
class: ...
asset: ...
status: candidate
-->
```

Keep it in the local copy. Strip it from the platform submission if the platform
renders HTML comments visibly.
