# The blackboard

Seven working ledgers plus the append-only audit log (`events.jsonl`), each
with one job. All are plain JSON or JSONL. Use `hx` commands; do not hand-edit
except to repair a malformed line. The CLI writes atomically.

## 1. Goals — `blackboard/goals.json`

A goal is a **final result**, not a step. "Find cross-tenant read access in the
document API" is a goal. "Run ffuf on /api" is not. Hartex calls this goal
decomposition; the point is that the planner can always ask "is the deliverable
done?" instead of "did I run the tool?"

```json
{"schema": "hirox/goals/v1", "goals": [
  {"id": "G-001", "text": "Find cross-tenant read access in the document API",
   "class": "access-control", "status": "open", "evidence": [],
   "created_at": "2026-01-01T00:00:00Z"}
]}
```

Status: `open`, `done`, `blocked`, `dropped`. A done goal needs evidence.
Use `hx goal add`, `hx goal close`, `hx goal block`.

## 2. Constraints — `blackboard/constraints.jsonl`

Operational rules extracted from the program brief, not from discovery. A
constraint is self-contained and names the concrete target.

```json
{"id": "C-001", "type": "deny", "text": "No brute force against login",
 "source": "program brief", "created_at": "..."}
```

`type` is `deny` or `allow`. Inject every constraint into every worker brief.
When unsure, use `deny`.

## 3. Assets — `blackboard/assets.jsonl`

The asset graph's nodes. Deduplicated by `(kind, value)`.

```json
{"id": "A-001", "kind": "host", "value": "api.acme.com",
 "source": "recon", "meta": {"tech": "nginx"}, "created_at": "..."}
```

Kinds: `host`, `endpoint`, `identity`, `service`, `secret`, `artifact`.
`secret` records that a secret-shaped value exists and where it lives; it never
stores the value. `identity` records a researcher-owned account by label, not by
password.

## 4. Operations — `blackboard/operations.jsonl`

The endpoint catalog. Deduplicated by `(method, host, shape, auth)`.

```json
{"id": "O-001", "method": "GET", "url": "https://api.acme.com/v1/users/123",
 "shape": "/v1/users/{id}", "auth": "user_a", "status": 200,
 "surface": "api", "source": "browser", "created_at": "...", "last_seen": "..."}
```

`shape` replaces UUIDs, numbers, and long hex IDs with `{id}`, and keeps query
parameter names with `{x}` placeholders (`/search?q={x}&sort={x}`), so different
parameters are different coverage cells. `surface` is inferred (`api`, `html`, `auth`, `admin`, `upload`, `graphql`, `websocket`,
`payment`, `host`, `service`, `artifact`). Use `hx op shape <url>` to preview.

The operation catalog is the denominator for coverage. If an endpoint is not in
it, the sweep cannot claim it was tested.

## 5. Intents — `blackboard/intents.jsonl`

The planner's frontier. One intent = one bounded unit of work that a worker can
claim and finish without further planning.

```json
{"id": "I-001", "title": "Test IDOR on GET /v1/users/{id} with user_a",
 "goal": "G-001", "lane": "hunt", "class": "access-control",
 "target": "https://api.acme.com/v1/users/123", "risk": "high",
 "dedupe_key": "access-control:/v1/users/{id}:user_a", "state": "proposed",
 "owner": "", "result": "", "evidence": [], "created_at": "...", "updated_at": "..."}
```

States: `proposed` -> `claimed` -> `done` | `blocked` | `dropped` (the CLI
also accepts `running` as a claimed-and-active spelling; `hx intent` sets
`claimed` on claim).
Deduplicate on `dedupe_key` before adding. A worker claims exactly one intent,
finishes it, writes facts back, and stops. It does not invent new directions;
that is the orchestrator's job.

## 6. Coverage — `blackboard/coverage.jsonl`

The class-by-shape ledger. One row per test, not one row per class verdict.

```json
{"id": "CV-001", "class": "access-control", "shape": "/v1/users/{id}",
 "host": "api.acme.com", "identity": "user_a", "verdict": "tested",
 "evidence": "raw/responses/2026-01-01-idor-user-a.json",
 "note": "A cannot read B; 403 by object owner check", "created_at": "..."}
```

Verdicts:
- `tested` — the class was exercised on this shape and identity; evidence path
  points to the request/response.
- `blocked` — the test could not run (missing account, OOB, authorization,
  capability). State the exact missing dependency. Never call it `tested`.
- `not_applicable` — the class cannot apply to this surface, with a one-line
  reason (static asset, no object reference, no HTML rendering, ...).
- `partial` — some mechanisms were tested, others remain; note what is left.
  `partial` records progress but does not close the cell: `coverage gaps` and the
  phase gate still treat the shape as untested until a terminal row exists.

A prior `tested` does not close a new identity, method, parameter, or mechanism.
Record each one separately.

## 7. Findings — `blackboard/findings.jsonl`

```json
{"id": "F-001", "title": "Cross-tenant document read via object id swap",
 "severity": "HIGH", "class": "access-control",
 "asset": "https://api.acme.com/v1/documents/{id}",
 "status": "candidate", "report": "reports/REPORT-01.md",
 "evidence": ["raw/responses/doc-b.json"], "dig": "",
 "triage": {"decision": "DIG", "severity": "HIGH", "reason": "..."},
 "created_at": "...", "updated_at": "..."}
```

Status: `candidate` -> `dig` (or `candidate` for a prerequisite-first finding)
-> `validated` -> `verified` -> `passed`; `needs_evidence` when a verified/phased
finding has a recorded proof gap; terminal `rejected`, `duplicate`.
The report is the human artifact; the finding record is the machine index.

## 8. Events — `blackboard/events.jsonl`

Append-only audit trail. Every CLI mutation writes one. Do not edit. It is how a
fresh session reconstructs what happened without replaying the chat.

## Write-back matrix

| What happened | Command |
|---|---|
| New host / service / identity / secret location | `hx asset add --kind ... --value ...` |
| New endpoint shape | `hx op add --method ... --url ...` |
| New hypothesis worth a worker | `hx intent add --title ... --dedupe-key ...` |
| Test completed (positive or negative) | `hx coverage set --class ... --shape ... --host ... --verdict ...` |
| Confirmed Medium+ | `hx finding add` then `hx report new --finding <id>` |
| Triage decision | `hx finding triage <id> --decision ... --severity ...` |
| Phase handoff | write `hunt/phase-*.md`, then `hx phase finish` |
| Operational blocker | `hx intent block` or `hx coverage set ... --verdict blocked` |

## The compaction test

After any long run, a fresh agent should be able to read `hx brief` and answer:
what is the target, what are the constraints, what is done, what is open, what
was tested and died, what findings exist, and what should happen next. If it
cannot, the blackboard is incomplete. Fix the ledger before continuing.
