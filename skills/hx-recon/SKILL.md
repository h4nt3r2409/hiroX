---
name: hx-recon
description: Phase 0 of hiroX, the lightweight unauthenticated surface map. Use to build the minimum host, route, operation, and JS map that access and sweep need. No vulnerability testing, no reports, no broad scanning.
license: MIT
metadata:
  author: hiroX
  version: "1.0.0"
---

# Phase 0: Recon

Read `references/phase-00-recon.md` completely and follow it. This wrapper only
states the preconditions, artifacts, gate, and next step.

## Preconditions

- Active program or written authorization; complete scope including exclusions.
- A hiroX workspace (`hx init`) and `hx-core` loaded.
- A target that is an exact host or a wildcard asset.

## Produces

- `raw/subdomains-all.txt`, `probe-hosts.txt`, `live-hosts-context.txt`,
  `live-hosts.txt`, `scope-hosts.txt`.
- `raw/functional-sibling-hosts.tsv` with flow evidence.
- `raw/js-urls.txt`, `raw/js-analysis.txt`, `raw/auth-endpoints.txt`.
- `blackboard/assets.jsonl` and `blackboard/operations.jsonl` seeded.
- `hunt/phase-00-recon.md` with the map, candidates, and gaps.

## Gate

`hx phase finish p00` checks: scope allow rules, scope hosts, operations, and
the recon handoff. It does not check for findings.

## Next

`hx-access`.
