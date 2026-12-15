# Phase 6: Strict first-line triage

## Purpose

Act like the program's first-line triager. Review every report this hunt
produced, confirm scope, dedupe, and classify it. This is not new hunting and not
report polishing; it is the gate that kills weak findings before they become
N/A submissions.

## Boundaries

- No new testing. If a report needs a check, record the exact proof gap; P07
  resolves it.
- Never delete a report. Every disposition leaves an artifact.
- Read every report in full. A title skim is not triage.
- The report's claimed severity is not authoritative. Your So-What evaluation
  is.

## 1. Build the work queue

```bash
hx phase start p06
hx finding list
hx report list --untriaged
```

In the queue: every report `hx report list --untriaged` prints. A report is
triaged once it carries a `<!-- TRIAGE -->` block or its finding has a decision;
the CLI decides, not a filename prefix. This is the authoritative queue and works
on every OS; do not substitute an OS-specific `find`.

Not in the queue (already triaged; leave untouched):

- reports with a `<!-- TRIAGE -->` block;
- `MERGED-*` on disk, anything under `reports/NA-DISPROVED/`, and files inside a
  dig tree.

If the queue is empty, print `0 new (already fully triaged)` and finish.

For each report, read it fully and open its evidence. Do not infer proof from a
filename or a claim.

## 2. The So-What test

Ask: **what does an attacker actually do with this?**

The answer must be concrete and demonstrated:

- data another user or tenant should not see;
- money moved or a financial control bypassed;
- an account taken over;
- code execution or persistent access;
- admin access or a privilege boundary crossed;
- a clean, demonstrated chain to one of those.

These fail:

- "Stack trace leaks a framework version" without a working CVE chain.
- "Cookie missing HttpOnly" without a reachable XSS.
- "GraphQL introspection enabled" without an unauth data-exfil query.
- "No rate limit on login" without a real credential or OTP guessed.
- "IDOR on /api/resource/{uuid}" where the UUID is high-entropy and the relevant
  acquisition sources are exhausted.
- "Could lead to ATO if combined with CSRF" with no CSRF demonstrated.
- "Account A might read B's data if an untested endpoint is vulnerable" with no
  authorization mechanic demonstrated.

A report that asserts CRITICAL but demonstrates only info disclosure fails. The
author's severity guess is not authority.

## 3. The prerequisite-resolution gate

Do not collapse every missing prerequisite to `NA`. Use `CANDIDATE-` only when
all five are true:

1. **Primitive proven.** The vulnerable mechanic is demonstrated against the live
   target with concrete evidence. For cross-account access, A reaches B's object
   when given B's identifier. A claimed primitive is not enough.
2. **Specific prerequisite.** Exactly one bounded attacker-delivery question, or
   one tightly coupled set, remains unresolved: a victim UUID source, a token
   leak, an input delivery path, a lower-role reach.
3. **Material conditional impact.** If the prerequisite is reachable, the proven
   mechanic plausibly reaches Medium or higher. Record the conditional severity
   as conditional.
4. **Target-discoverable path remains.** At least one concrete, in-scope
   acquisition source is genuinely untested: list, search, autocomplete, share
   UI, public profile, redirect, error, GraphQL, JS, webhook, related object, or
   predictable identifier structure.
5. **Not already disproved.** Earlier work has not exhausted the relevant sources
   and shown the prerequisite unreachable.

**Validation-constrained candidate.** Criterion 4 also passes when the primitive
is proven and the one remaining material question is exact and vendor-verifiable,
but a researcher cannot safely or permissibly settle it (an internal-only
consumer, bulk access to other users' objects, a privileged action on a third
party, a real paid transaction, or non-bypassable KYC). Name the exact consumer,
role, state, or action; explain why one yes/no answer would establish Medium+
impact; and state the safety or scope constraint. P07 records `BLOCKED`, not
`DISPROVEN`, if no bounded or in-scope route can resolve it. This is not
permission to preserve vague speculation.

A `CANDIDATE-` is an internal P07 work order, not a finding verdict. The triage
note must say: valid only if the named prerequisite is proven. P07 tests that
prerequisite first and records `BLOCKED` (not `DISPROVEN`) if the environment
prevents a conclusion.

## 4. The owned-test-account trap

Owning A and B is a test harness, not an attacker capability. A real attacker
controls one account and does not have the victim's credentials, email, session,
or opaque identifiers. A cross-tenant finding has two independent preconditions:

1. **Authorization is broken:** A can reach B's resource given its identifier.
   Owning A+B proves this.
2. **Identifier is obtainable:** an attacker who controls only their own account
   (or nothing) can learn a victim's identifier.

Valid sources for (2): sequential or predictable IDs an attacker can enumerate;
an ID leaked in a list, search, profile, autocomplete, JS bundle, error, redirect,
public page, or sharing UI. Reading the victim's ID out of the victim account
because you own it is not a source.

A report that proves (1) but assumes (2) fails the So-What test. Route it to
`CANDIDATE-` if the five criteria hold; otherwise `NA-`.

## 5. Rate-limit / brute-force gate

A missing or bypassable brute-force control is a hardening miss, not a finding,
until the report carries the brute force to an outcome:

- a real credential, reset OTP, 2FA code, or token actually guessed;
- a real account actually taken over; or
- a working account-enumeration oracle run against a real population that
  produces a usable target list.

These do not bridge the gap:

- "No lockout / no CAPTCHA / unlimited attempts" with no valid secret guessed.
- "Rate limit keyed on X-Forwarded-For, bypassable" with no account brute-forced.
- A brute force that cannot start because no valid target is enumerable.

Exception: a low-entropy secret that itself carries value (a gift-card,
voucher, coupon, or redeemable code) with a demonstrated unthrottled guessing
path and a real hit can be `DIG-`; the missing control is the whole exploit.

## 6. Exposed credential exception

A secret-shaped string alone is not a finding.

- `DIG-` requires minimal liveness or authentication evidence with a negative
  control. Do not access protected data or take over an account to prove it.
- Untested but credible credential material from an in-scope first-party source
  is `CANDIDATE-`; the unresolved prerequisite is liveness. P07 resolves it
  first.
- A disabled-account or disabled-client response supports disclosure only when
  live controls prove the artifact is owner-issued and tied to that real account
  or client. Account-state handling before secret verification does not prove
  authentication.
- A confirmed revoked, invalid, placeholder, fabricated, or unrelated
  third-party value is `NA-`; state the negative control.
- If program rules prohibit even minimal validation, use `CANDIDATE-` with the
  exact constraint. P07 records `BLOCKED`, not `DISPROVEN`.

## 7. SSRF routing

- An SSRF whose tested ceiling is fetching arbitrary external hosts, with
  internal/link-local/RFC1918/IMDS reach and file read already tested and not
  shown, is `NA-` under an external-only SSRF exclusion. Trusted egress IP,
  trace headers, attacker-controlled outbound credentials, public-host response
  read, or external-only CRLF do not raise it.
- If the server-side request primitive is proven but a specific plausible
  internal reach, internal-response, protocol smuggling, or file-read path is
  genuinely untested, it may be `CANDIDATE-`. Name the exact prerequisite.
- `DIG-` requires the material path to be demonstrated.

## 8. Buckets

| Bucket | Use when | Action |
|---|---|---|
| `DIG-` | In scope, passes the So-What test with concrete evidence, or a demonstrated P4/P5 with a real escalation path into P1/P2 | Record `DIG`, copy to dig tree |
| `CANDIDATE-` | In scope, primitive proven, conditional impact Medium+, one specific prerequisite unresolved, concrete acquisition paths untested or a documented validation constraint | Record `CANDIDATE`, copy to dig tree for prerequisite-first P07 |
| `NA-` | Out of scope, Low/Info with no chain, unproven/theoretical, or prerequisite already disproved/too vague | Move to `reports/NA-DISPROVED/` |
| `MERGED-` | Same root cause and operation as another report (duplicate or subset) | Prefix the file `MERGED-`, point to canonical, fold unique evidence |

`NA-` reasons must say which case: out-of-scope, low-impact, unproven-mechanic,
or prerequisite-disproved.

`MERGED-` requires the same root cause and the same fix, not a similar endpoint.
A merge cannot upgrade a CANDIDATE to DIG unless the combined evidence proves the
prerequisite.

## 9. Triage note block

Use `hx finding triage`, which writes the block, records the finding status, and creates the dig copy. It does not rename a DIG/CANDIDATE intake report; the triage block and finding record are the disposition. NA moves the file to `NA-DISPROVED/`; MERGED renames it with the `MERGED-` prefix:

```bash
hx finding triage F-001 --decision DIG --severity HIGH \
  --reason "Concrete cross-tenant read demonstrated with owned accounts"

hx finding triage F-002 --decision CANDIDATE --severity MEDIUM \
  --reason "Primitive proven; victim document UUID acquisition unresolved" \
  --primitive-proven "A can read B's document when given its UUID; evidence/02" \
  --prerequisite "Attacker-visible source for victim document UUID" \
  --p07-tests "list, search, share UI, public profile, GraphQL node(id:)" \
  --disproof-stop "All five sources return no victim UUID to A" \
  --validation-constraint "NONE"

hx finding triage F-003 --decision NA --severity LOW \
  --reason "Hardening miss: missing CSP header, no demonstrated impact"

hx finding triage F-004 --decision MERGED --severity HIGH \
  --reason "Same root cause and fix as the F-001 cross-tenant read" \
  --merged-into reports/REPORT-01.md
```

The block format:

```markdown
<!-- TRIAGE -->
Decision: DIG
Severity: HIGH
Reason: <1-2 sentences>
Primitive proven: <CANDIDATE only>
Unresolved prerequisite: <CANDIDATE only>
P07 prerequisite-first tests: <CANDIDATE only>
Disproof stop condition: <CANDIDATE only>
Validation constraint: <CANDIDATE only, or NONE>
Dig path: dig/HIGH-<slug>/v1/report.md
Merged into: <MERGED only>
<!-- /TRIAGE -->
```

For a CANDIDATE, also write in the report (or the triage note) the exact bounded
sources P07 must test and the evidence that would end the work.

## 10. Stray findings

Scan `hunt/phase-*.md` for `Status: CONFIRMED-*` with no `Report:` pointer, or a
pointer to a missing file. Treat the phase log as a report and run the So-What
test.

- Passes: write `reports/REPORT-stray-<slug>.md`, register it, triage it.
- Fails: write the same report, classify `CANDIDATE-` only if the five criteria
  hold; otherwise `NA-` and move it.
- Dedupe against every existing disposition, including `NA-DISPROVED/`, before
  creating a stray. A missing pointer is not a new finding.
- Never edit the phase log.

## 11. Idempotency

A rerun processes only what `hx report list --untriaged` returns. A report with a
`<!-- TRIAGE -->` block or a finding decision is already done; `NA-DISPROVED/`
and files inside a dig tree are off-limits. If the queue is empty, print
`0 new (already fully triaged)` and finish.

## 12. Finish

Write `hunt/phase-06-triage.md` with the queue, one line per processed report
(bucket, reason, dig path), and the bucket counts:

```markdown
# Triage — <target>
- DIG: <n>   CANDIDATE: <n>   NA: <n>   MERGED: <n>
- Strays recovered: <n>
| Report | Decision | Severity | Reason | Dig path |
|---|---|---|---|---|
```

Then finish:

```bash
hx phase finish p06
```

The gate checks every report has a triage block and every DIG/CANDIDATE has a dig
folder. Fix the stragglers; never force a triage gate with an untriaged report.

## Common mistakes

- Treating a 200 as proof.
- Calling a missing header a vulnerability.
- Upgrading a CANDIDATE to DIG because it "looks exploitable."
- Merging two reports that share a surface but not a root cause.
- Forgetting the owned-test-account trap.
- Marking a blocked test as a negative.
- Writing a new report for a stray already represented in `NA-DISPROVED/`.
