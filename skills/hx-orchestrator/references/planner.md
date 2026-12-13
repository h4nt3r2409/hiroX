# Planner

The planner is the only intent generator. Workers do not add directions. This
keeps the frontier deduplicated and the search portfolio deliberate.

## 1. Decompose goals

Extract operational constraints first, then final results.

**Constraints** (self-contained, concrete target):

- `deny`: no brute force against login; no destructive writes on production; do
  not touch `admin.acme.com`; no mobile app testing; no real paid transactions.
- `allow`: only `*.acme.com`; passive recon only; read-only on the billing flow.

Record with `hx constraint add`. When unsure, use `deny`. Never invent a
constraint the brief does not state, but do extract the ones it emphasizes.

**Goals** are deliverables, not steps:

| Bad goal (a step) | Good goal (a deliverable) |
|---|---|
| Scan the API with ffuf | Find an unauthenticated data exposure in the public API |
| Test IDOR | Prove cross-tenant read or write on a document, invoice, or user object |
| Check the password reset | Prove account takeover through the reset flow |
| Look at the admin panel | Prove a non-admin can reach an admin action |
| Test SSRF | Prove server-side reach to an internal service or cloud metadata |

A goal has a class when it maps cleanly to one; leave it empty for a
reconnaissance or business-logic deliverable. Do not invent goals the user did
not state.

## 2. Build the candidate set

For each goal, enumerate the surfaces that can satisfy it:

- operations from `blackboard/operations.jsonl`;
- assets from `blackboard/assets.jsonl`;
- leads from `hunt/` and `raw/leads.jsonl`;
- findings that need prerequisite, escalation, or verification work.

For each surface, use the class matrix to find eligible classes. A candidate is
`(goal, surface, class, identity)`.

## 3. Dedupe

A `dedupe_key` is:

```
<class>:<shape>:<identity>[:<mechanism>]
```

Examples:

```
access-control:/v1/documents/{id}:user_a
xss:/search:unauth:reflected-html-context
ssrf:/api/fetch:user_a:redirect-follow
```

Before adding an intent:

```bash
hx intent add --title ... --dedupe-key '...'
```

The CLI refuses an open duplicate. Also check `hx coverage list --class <c>` for
a terminal row on the same shape and identity. A terminal `tested` row means the
mechanism was exercised; a new mechanism is a new key. A `blocked` row is not a
tested row; it is a candidate for a retry when the blocker is resolved.

## 4. Prioritize

Score each candidate on four axes, 0-3:

| Axis | 0 | 1 | 2 | 3 |
|---|---|---|---|---|
| Impact if true | info | low | high | critical / money / ATO / RCE |
| Reachability | needs admin | needs account | authenticated user | unauthenticated |
| Evidence cost | multi-day | hours | minutes | one request |
| Novelty | already tested | variant | new shape | new class on a crown-jewel surface |

Dispatch order: highest impact and reachability first, cheapest evidence first
within a tier. A cheap high-impact test beats an expensive theoretical one.

## 5. Maintain the search portfolio

Do not let every worker converge on one mechanism family. Track families in
`raw/approaches.jsonl`:

```json
{"family": "access-control", "mechanism": "object-id substitution",
 "surface": "documents API", "status": "active", "evidence": "...",
 "blocker": "", "next_test": "..."}
```

Families: access control, authentication/session, injection, client-side,
file handling, business logic, infrastructure, cloud, supply chain, mobile.
When two workers are on the same family, redirect the next one to an underexplored
family with a plausible surface.

A stalled family is `blocked`, not dead. Reopen it only with a materially new
mechanism, input path, consumer, or chain.

## 6. Plan a worker's session

A good intent includes:

- exact target (URL, field, header, file);
- class and mechanism family;
- identity and account state;
- baseline/control to capture first;
- the smallest payload family to try, in order;
- what would count as proof;
- the disproof stop condition;
- the evidence path;
- the write-back commands.

If the intent needs more than one sentence to state the target and the class, it
is too big. Split it.

## 7. Chain planning

For a primitive that does not yet reach impact, plan the chain explicitly:

1. Primitive: what is proven now.
2. Missing link: the acquisition, delivery, or privilege step.
3. Candidate sources for the missing link: list, search, public profile,
   redirect, error, JS, webhook, related object, predictable ID, cache, email.
4. One bounded test per source.
5. Stop when the link is proven or every source is exhausted.

Do not label the chain "Critical" before the missing link is proven. Record it as
`CANDIDATE` with the exact prerequisite.

## 8. Re-plan triggers

Re-plan when:

- a worker returns `confirmed`, `blocked`, or an unexpected negative;
- a new host, endpoint, identity, or secret-shaped artifact appears;
- a goal closes;
- coverage crosses a threshold (for example, a class is fully covered);
- the browser walk exposes a new family;
- a phase gate fails.

Do not re-plan on every message. Batch the results of a worker wave, then run one
planning round.
