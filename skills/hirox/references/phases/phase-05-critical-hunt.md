# Phase 5: Critical-impact hunt

## Purpose

Depth, not breadth. The sweep mapped the surface; this cycle chases the
mechanisms that can produce critical impact: money movement, account takeover,
code execution, cross-tenant data access, and admin access.

The method is a serial authenticated browser walk for discovery plus up to 3-4
stateless workers for server-side leads. You browse; workers dig; you keep
browsing. The orchestrator owns the loop.

## Goal

Write the cycle goal before starting:

```bash
hx goal add "Find <N> new critical-impact findings on <target>" --class <class>
# or
hx goal add "Run a <duration> critical-impact cycle on <target>"
```

A goal is a final deliverable, not a step. If the user gave a number, use it. If
not, agree a timebox or a coverage target. Do not stop because the first wave
failed; stop when the goal, coverage, or budget is exhausted.

## 1. Setup

```bash
hx phase start p05
hx status
hx brief
cat hunt/CLOSEOUT.md
```

Read:

- `blackboard/operations.jsonl` (every recorded operation, with auth/surface).
- `raw/api-specs/` contract imports and `raw/leads.jsonl` from the browser walk.
- `hunt/RECON-NOTES.md` for untested shapes and chains not attempted.
- `hunt/phase-01-access.md` for identities and tenants.
- Optional, only if you created them yourself outside the phases:
  `raw/threat-model.json` (attacker state, trust boundaries, object ownership).

Load the `hirox` contract (`../orchestrator.md`, `../lanes.md`,
`../worker-brief.md`) and the techniques for the goal class. At most
3 class refs and 1 platform ref per intent.

## 2. Search portfolio

Maintain `raw/approaches.jsonl`, one line per mechanism family:

```json
{"family": "access-control", "mechanism": "object-id substitution",
 "surface": "documents API", "status": "active", "evidence": "",
 "blocker": "", "next_test": "swap UUID in GET /v1/documents/{id}"}
```

Status: `unexplored`, `active`, `blocked`, `partial`, `confirmed`. Families:

- access control and tenancy;
- authentication and session;
- injection and parser differentials;
- client-side and browser state;
- file handling and processing;
- business logic and money;
- infrastructure and cloud;
- supply chain and source leakage;
- mobile/API clients;
- cache and proxy behavior.

Keep at least two incompatible families alive across rounds. If every worker
converges on one family, redirect the next available worker to an underexplored
one.

## 3. Stage A: serial browser walk

Drive one authenticated session. Walk every menu, form, upload, settings page,
integration, and multi-step flow. Confirm browser-driven classes yourself:

- UI-reachable IDOR and privilege boundaries;
- OAuth/SAML/SSO flows;
- DOM XSS, postMessage, CSRF;
- upload handling and rendering;
- session and account-state changes.

Maintain `raw/browser/coverage.jsonl` with `pending` and terminal events. Do not
delegate a browser class to a worker that cannot share the live session; confirm
it yourself or record it `blocked`.

## 4. Stage B: fan out on sighting

When the walk exposes a stateless server-side lead, add an intent and dispatch a
worker immediately. Delegate only work that does not need your live session:

- SSRF on URL, webhook, import, image-fetch, or integration fields;
- injection (SQL/NoSQL/command/LDAP/XPath/SSTI) on a parameter or JSON field;
- open redirect, deserialization, template or image-processor RCE;
- infrastructure: cloud metadata, admin/staging hosts, secrets in JS/source
  maps, exposed `.git`/`.env`/backups, CSP/cookie misconfig;
- upload follow-through: thumbnail/AV/converter/pandoc/ffmpeg processing,
  rendering-origin XSS;
- business logic reproducible over the API: races on money/counter/claim flows,
  idempotency abuse, plan/entitlement bypass.

Multi-step UI bypasses stay with you.

Worker rules:

- One intent per worker.
- Copied credentials or a private profile; never the controller's browser.
- Cap 3-4 concurrent workers. Reduce on rate limiting.
- The worker returns a structured verdict, not a report. You write the report.
- The worker must write the coverage row and evidence path before returning.

## 5. Stage C: chain analysis

For every primitive, identify:

- the attacker-controlled value and its lifetime;
- the trust boundary it crosses;
- the object, tenant, or role it affects;
- the downstream consumer (cache, queue, parser, callback, privileged action);
- the acquisition path for any missing identifier.

A primitive without impact is a `CANDIDATE`, not a critical. Plan the missing
link explicitly: list, search, public profile, redirect, error, JS, webhook,
related object, predictable ID, cache, email, invite, export.

Do not upgrade a finding to Critical on a hypothetical chain. Prove the link or
record the conditional severity and the exact prerequisite.

## 6. Adversarial verification

Before calling a finding `CONFIRMED-CRITICAL`, hand it to an independent worker
whose only job is to refute it:

- Is the starting state realistic for an attacker?
- Is the prerequisite actually reachable, or only true because you own both
  accounts?
- Does the impact require a real victim action that the report does not show?
- Is the response actually from the target, not a CDN/WAF edge?
- Is the effect reproducible from a clean session?
- Is the affected asset in scope?
- Would the same request work without the claimed bypass?

Record the verdict and the evidence. If the refutation succeeds, downgrade or
drop the finding. If it fails, cite the failed refutation in the report.

## 7. Report rules

Write a report for every confirmed Medium or above, not just criticals.
Critical-impact findings are the goal; Medium/High are still real.

```bash
hx finding add --title '<title>' --severity HIGH --class <class> \
  --asset '<asset>' --evidence '<path>'
hx report new --finding <F-ID>
```

- One report per root cause and fix. A new endpoint with the same root cause is
  an affected-scope addition, not a new report.
- The report must show what the attacker actually does: whose data, how much,
  what money, what persistence.
- Deduplicate against every existing report before writing.
- Capture genuine screenshots and request/response pairs. Redact secrets.
- No Low/Info reports. Log them; promote only if they chain.

## 8. Stop conditions

- The goal count is reached with distinct, dedup-checked findings.
- The timebox/budget is exhausted; write back the state.
- Every approach family is `confirmed`, `blocked`, or `dead` and no new
  mechanism remains.
- A hard scope/authorization boundary is reached.

Do not stop because browser coverage is complete if strong leads remain. Do not
continue because a lead "feels close" after the evidence is exhausted.

## 9. Finish

Write `hunt/phase-05-critical-hunt.md`:

- goal and status;
- approaches and their status;
- confirmed findings and reports;
- leads still open;
- blockers;
- account/browser cleanup.

```bash
hx phase finish p05   # soft gate; record the outcome in the phase log
```

Then p06 (`phase-06-triage.md`) for every report.

## Skip list

- CORS: low yield unless a credentialed read of real secrets is demonstrated.
- Low-impact oracles: username/email enumeration, account existence, timing
  side channels. Note one only if it directly enables ATO or mass data exposure.
- Android/iOS apps: separate pipeline, not this cycle.
- Smart contracts: separate pipeline.
- Pure DoS: out of scope for submission.

## Common mistakes

- Ten workers on ten guesses with no ledger.
- Calling a scanner hit a confirmed critical.
- Owning both accounts and treating the victim identifier as attacker-obtainable.
- Reporting a missing control instead of a demonstrated outcome.
- Forgetting to dedupe against reports written earlier in the same cycle.
- Leaving a lead `pending` when the phase ends.
