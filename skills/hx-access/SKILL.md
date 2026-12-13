---
name: hx-access
description: Phase 1 of hiroX, account setup and authenticated access. Use to determine whether the hunt has two identities (RICH), one (PARTIAL), or none (UNAUTH), persist researcher-owned credentials safely, and record the auth recipes and resource graph the sweep needs.
license: MIT
metadata:
  author: hiroX
  version: "1.0.0"
---

# Phase 1: Access

Read `references/phase-01-access.md` completely and follow it. This wrapper only
states the preconditions, artifacts, gate, and next step.

## Preconditions

- Recon handoff (`hunt/phase-00-recon.md`) and `raw/scope-hosts.txt`.
- `hx-core` loaded; scope gate passes for every auth host.
- Program rules on account creation, aliases, MFA, and automation.

## Produces

- `hunt/phase-01-access.md` with `## ACCESS MODE` (RICH / PARTIAL / UNAUTH).
- `sensitive/accounts.md` with researcher-owned identities and auth state, or a
  documented UNAUTH/blocked reason.
- Auth recipes, resource graph, and any browser profile/session notes.
- New operations and assets from the authenticated walk.

## Gate

`hx phase finish p01` checks a valid access mode and an account record when the
mode is authenticated. Secrets never leave `sensitive/`.

## Next

`hx-sweep`.
