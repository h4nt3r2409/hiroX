---
name: hx-sweep
description: Phase 2 of hiroX, the broad endpoint and vulnerability-class sweep. Use after access to give every eligible operation shape a terminal verdict across the 42-class matrix, delegate stateless tests to workers, keep session-bound work serial, and file every confirmed Medium or above.
license: MIT
metadata:
  author: hiroX
  version: "1.0.0"
---

# Phase 2: Sweep

Read `references/phase-02-sweep.md` completely and follow it. This wrapper only
states the preconditions, artifacts, gate, and next step.

## Preconditions

- Recon and access handoffs; `raw/scope-hosts.txt`; access mode recorded.
- `hx-core`, `hx-orchestrator`, `hx-hunt`, and `hx-payloads` available.
- Researcher-owned accounts in `sensitive/` if the mode is authenticated.

## Produces

- Coverage rows for every tested shape/class/identity in
  `blackboard/coverage.jsonl`.
- `hunt/phase-02-coverage.md` rendered by `hx coverage matrix`.
- Reports and finding records for every confirmed Medium+.
- Phase logs for dead ends, blocked tests, and leads worth another cycle.

## Gate

`hx phase finish p02` checks that every class has a terminal verdict, every
operation has a coverage row, the matrix is rendered, and every report lints.

## Next

`hx-closeout`.
