---
name: hx-browser-walk
description: Phase 4 of hiroX, the authenticated browser-walk goal cycle. Use to drive one real session through every menu, form, upload, and multi-step flow, discover browser-driven bugs (DOM XSS, postMessage, CSRF, OAuth/SAML, UI-reachable IDOR), and record coverage and leads. Serial, not fan-out.
license: MIT
metadata:
  author: hiroX
  version: "1.0.0"
---

# Phase 4: Browser walk

Read `references/phase-04-browser-walk.md` completely and follow it. This wrapper
only states the preconditions, artifacts, and next step.

## Preconditions

- Closeout complete; access mode RICH or PARTIAL.
- A browser or CDP session, plus the account recipes in `sensitive/`.
- `hx-core`, `hx-orchestrator`, `hx-hunt`, and `hx-payloads` available.

## Produces

- `raw/browser/coverage.jsonl` with pending and terminal events.
- New operations, assets, identities, and coverage rows.
- `hunt/phase-04-*.md` angle logs and `raw/leads.jsonl`.
- Reports for every confirmed Medium+.

## Gate

Soft: the walk artifact and leads exist; confirmed findings have reports.

## Next

`hx-critical-hunt` for the server-side leads, or `hx-triage` when the goals are
satisfied.
