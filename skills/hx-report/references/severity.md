# Severity and CVSS 3.1

Evidence first. The score describes what was demonstrated, not what might be
possible.

## CVSS 3.1 quick reference

| Metric | Values | Notes |
|---|---|---|
| Attack Vector (AV) | N, A, L, P | Network unless the attacker must be adjacent/local/physical |
| Attack Complexity (AC) | L, H | High only for a real race, non-standard config, or significant reconnaissance |
| Privileges Required (PR) | N, L, H | None / low (user) / high (admin) |
| User Interaction (UI) | N, R | Required only for a victim click/visit the report demonstrates |
| Scope (S) | U, C | Changed only when the vulnerable component affects another security authority |
| Confidentiality (C) | N, L, H | High for full object/tenant data, low for limited fields |
| Integrity (I) | N, L, H | High for arbitrary write, low for limited state change |
| Availability (A) | N, L, H | Pure DoS is out of scope for many programs |

Scores:

| Score | Rating |
|---|---|
| 9.0-10.0 | Critical |
| 7.0-8.9 | High |
| 4.0-6.9 | Medium |
| 0.1-3.9 | Low |
| 0.0 | None |

## Severity decision guide

| Demonstrated outcome | Default |
|---|---|
| Any-user ATO without interaction, RCE, SQLi with data exfil, admin auth bypass | Critical |
| Cross-tenant read of sensitive data, mass PII exfil, privilege escalation, internal SSRF with data, stored XSS for all users | High |
| IDOR on specific non-critical data, XSS on a sensitive page requiring a click, limited business-logic loss, cross-tenant read of low-sensitivity data | Medium |
| Non-sensitive information disclosure, clickjacking with no sensitive action, a low-impact open redirect with no chain | Low |
| Hardening, best practice, no demonstrated impact | Info |

## Escalation and downgrade rules

Escalate when the report proves:

- a lower prerequisite (unauthenticated instead of authenticated);
- a wider scope (all tenants, not one object);
- a stronger impact (write/delete, not just read);
- a shorter path (no victim interaction);
- persistence or a repeated effect.

Downgrade when:

- the victim must act in an unlikely way;
- the attacker needs admin or physical access;
- the data is intentionally public or low-sensitivity;
- the identifier is not obtainable;
- the effect is self-only;
- the impact is only availability.

Do not use a future "re-enablement" or a hypothetical chain to inflate.

## Program floors

Read the program's own severity definitions. Defaults:

- External-only SSRF: below High.
- Login CSRF alone: Low/Medium.
- Missing headers, version banners, GraphQL introspection alone: N/A.
- Self-XSS, logout CSRF, open redirect alone: N/A.
- Pure DoS: out of scope.

## CVSS examples

Cross-tenant read, authenticated:

```
CVSS:3.1/AV:N/AC:L/PR:L/UI:N/S:U/C:H/I:N/A:N = 6.5 (Medium)
```

If the same boundary allows write:

```
CVSS:3.1/AV:N/AC:L/PR:L/UI:N/S:U/C:H/I:H/A:N = 8.1 (High)
```

Unauthenticated cross-tenant read:

```
CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N = 7.5 (High)
```

RCE as an authenticated low-privileged user:

```
CVSS:3.1/AV:N/AC:L/PR:L/UI:N/S:U/C:H/I:H/A:H = 8.8 (High)
```

RCE unauthenticated:

```
CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H = 9.8 (Critical)
```

Use `S:C` only when the vulnerable component affects a different security
authority (for example, a container escape to the host). It is often misused to
inflate; justify it in the report.

## The severity sentence

Write one:

> "An authenticated user in tenant A can read any document in tenant B by
> substituting the document UUID; no victim interaction is required."

If you cannot write that sentence with demonstrated facts, the severity is not
settled.
