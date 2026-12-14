# Phase 2: Sweep

## Purpose

Give every eligible operation shape a terminal verdict across the 42-class matrix.
This is a coverage phase, not a bug-count phase. The goal cycles that follow chase
depth; the sweep makes sure the map says what was tried and what died.

A verdict is `tested`, `blocked`, `not_applicable`, or `partial`. `partial`
records unfinished work; it does not close the cell, and the gate still counts
it as untested. "I looked at it" is not a verdict.

## Boundaries

- Authorized, in-scope assets only; `hx scope check` before a new host.
- Non-destructive: no deletion, lockout, DoS, spam, bulk collection, or
  irreversible change.
- Researcher-owned accounts. At most three non-owned objects for a boundary
  proof; restore reversible state.
- No report for Low/Info. Record it in the phase log; promote only if it chains.
- Do not multiply every class across every static asset. Use surface eligibility.

## 1. Setup

```bash
hx phase start p02
hx status
hx brief
hx coverage gaps
hx op list
```

Read:

- `hunt/phase-01-access.md` for the access mode and identity pairs.
- `raw/scope-hosts.txt` and `raw/functional-sibling-hosts.tsv`.
- The recon handoff and any existing `hunt/phase-NN-*.md` logs.
- `hx-core/references/classes.md` for the matrix and surface eligibility.

Load the technique library on demand:

- `hx-hunt` routing table -> `references/hunting/<class>.md`
- `hx-payloads` -> cheatsheets and PATT
- `hx-report` before the first confirmed finding
- `hx-arsenal` for tools/wordlists/OOB

At most 3 class refs and 1 platform ref per intent. Reading the whole library
wastes context and does not improve coverage.

## 2. Build the work queue

For each operation in `blackboard/operations.jsonl`:

1. Read every surface the operation carries (the CLI inferred them; verify
   them). A path can be `api` and `upload` at once.
2. Find eligible classes from the matrix (any matching surface counts).
3. For each class, choose the identity set: `unauth`, `user_a`, `user_b`, both
   (cross-account). A class/identity pair is a candidate.
4. Check `hx coverage list --class <class>` and skip a pair that already has a
   terminal row for the same shape, identity, and mechanism.
5. Add the candidate as an intent with a dedupe key:

```bash
hx intent add --title "Test access-control on GET /v1/users/{id} with user_a" \
  --lane hunt --class access-control \
  --target 'https://api.example.com/v1/users/123' \
  --dedupe-key 'access-control:/v1/users/{id}:user_a' --risk high
```

Prioritize:

- unauthenticated, high-impact classes first;
- crown-jewel surfaces: auth, account, admin, billing, documents, uploads, API;
- cheap tests that can prove or kill quickly;
- classes with no terminal verdict anywhere (the matrix gate cares).

## 3. Split the lanes

### Controller-only (serial)

These need the live session, multi-step state, or a mutating flow:

- `auth-bypass`, `session`, `mfa`, `ato`, `forgot-password`, `oauth`, `saml`
- `csrf` (needs a victim session and a cross-site delivery)
- `business-logic`, `race`, `payment` (multi-step, stateful)
- browser-driven `xss`, `dom`, `html-injection` (needs a real execution context)
- session-dependent `cache` and `file-upload` (authenticated response, processing)
- anything that mutates an account you cannot isolate

### Stateless workers

These can run with copied credentials or curl, one intent each:

- `sqli`, `nosqli`, `ldap`, `ssti`, `xxe`, `deserialization`, `lfi`,
  `command-injection`, `ssrf`
- `cors`, `host-header`, `open-redirect`, `clickjacking`
- `jwt` (given a captured token), `api-misconfig`, `mass-assignment`
- `graphql`, `grpc`, `websocket` (when the session is not shared)
- `smuggling`, `secret-leak`, `infra`, `subdomain-takeover`, `cloud-misconfig`
- `file-upload` only when the worker has an isolated account and an isolated
  processing path

Cap workers at 4-6. Reduce if the target shows rate limiting. One worker, one
intent; use the worker brief from `hx-core`.

## 4. Test protocol

Every test follows the same six steps. The step that is skipped is the one that
produces a false positive.

### 4.1 Baseline and control

Capture the benign behavior first:

- the same request with a known-safe value;
- the same request as the object owner (for access control);
- the same request without the payload (for injection);
- the same request from a different identity (for authz).

The control is part of the evidence. Without it, a 200 or a 500 proves nothing.

### 4.2 Determine the context

Where does the input land?

| Context | Test shape |
|---|---|
| HTML body | tag/attribute/text injection, encoding |
| HTML attribute | quote breakout, event handler |
| JavaScript string | quote breakout, template literal |
| JSON response | type confusion, mass assignment |
| URL path | traversal, encoding, routing |
| Query parameter | SQL/NoSQL/LDAP/XPath/SSTI, HPP |
| Header | host injection, cache key, auth, smuggling |
| File name / upload | traversal, MIME, content-type, parser |
| Template | SSTI, expression injection |
| Shell / command | command injection, argument injection |
| Redirect target | open redirect, SSRF, OAuth redirect |
| XML parser | XXE, SAML, deserialization |
| Object identifier | IDOR, cross-tenant, GraphQL node |

If you cannot name the context, you are not ready to send the payload.

### 4.3 Try the smallest family

Start with the minimal payload that distinguishes vulnerable from safe. Then vary
one dimension at a time: encoding, case, whitespace, comment, alternative
delimiter, HTTP method, content type, parameter location, identity.

Stop after a bounded set. Change approach after 3 identical failures; do not
re-send the same request hoping for a different answer.

### 4.4 Confirm impact

A positive signal is not a finding until it reaches impact:

- XSS: script execution, not reflection;
- SQLi: data from a real table, not an error string;
- SSRF: an internal response or a callback, not a DNS lookup;
- IDOR: another object's data, not a 200;
- open redirect: a real cross-origin navigation, not a `Location` string alone;
- auth bypass: a protected action, not a validation error.

If the impact is not reachable, record the primitive as a lead and the test as
`partial`, not `tested`.

### 4.5 Save evidence

Store the request and response under `raw/responses/`:

```
raw/responses/2026-01-01-<class>-<shape>-<identity>-request.txt
raw/responses/2026-01-01-<class>-<shape>-<identity>-response.txt
```

Redact cookies, tokens, and third-party PII. The evidence path goes in the
coverage row and, if confirmed, the report.

### 4.6 Record the verdict

```bash
hx coverage set --class access-control --shape '/v1/users/{id}' \
  --host api.example.com --identity user_a --verdict tested \
  --evidence raw/responses/2026-01-01-access-control-users-user_a.txt \
  --note "A cannot read B; 403 by owner check. Control: A reads own object 200."
```

`coverage set` refuses a host that fails `hx scope check` (exit 2). If a
first-party sibling is genuinely in scope, add it to `raw/scope-hosts.txt` with
flow evidence and to the scope rules first. A scope denial is not a reason to
relabel the host or record the verdict against a different shape.

Negative results are valuable. Write down what died and why. A future session
must not repeat it.

## 5. UNAUTH mode

UNAUTH is productive. Prioritize:

- unauthenticated data exposure and IDOR on public objects;
- auth bypass on legacy or alternate endpoints;
- password reset and signup flows;
- open redirect, host header, cache deception, CORS with credentials;
- DOM XSS and postMessage on public pages;
- SSRF on public URL fetchers, webhooks, previews, imports;
- source/secret leakage in JS, source maps, `.git`, backups, API docs;
- subdomain takeover and cloud misconfiguration on frontier hosts.

Do not claim authenticated classes were tested. Record `blocked` with the missing
account.

## 6. Confirmed findings

For every confirmed Medium or above:

```bash
hx finding add --title '<class> in <surface> allows <actor> to <impact>' \
  --severity HIGH --class access-control \
  --asset 'https://api.example.com/v1/documents/{id}' \
  --evidence 'raw/responses/2026-01-01-doc-b.json'
hx report new --finding F-001
```

Fill the report immediately; a finding left only in a phase log dies at
compaction. Use `hx-report` for the format. Include the control and the exact
request. Do not write Low/Info reports.

If the same root cause is found on several shapes, one report with the affected
scope is better than duplicates. If the mechanism or fix differs, separate
reports.

## 7. Coverage completion

```bash
hx coverage gaps
hx coverage matrix --out hunt/phase-02-coverage.md
```

The sweep is done when:

- every operation has at least one coverage row;
- every class has at least one terminal verdict, or a reasoned `not_applicable`
  row for the whole target;
- every confirmed Medium+ has a report;
- every dead end is recorded with an evidence path.

If a class cannot be tested, record `blocked` with the exact dependency. Do not
leave it silent. If a class is genuinely inapplicable to the whole target (for
example, no gRPC surface was observed), record one target-wide row:

```bash
hx coverage set --class grpc --shape global --verdict not_applicable \
  --note "No gRPC service observed across the mapped hosts"
```

## 8. Handoff

Write `hunt/phase-02-sweep.md`:

```markdown
# Sweep summary — <target>

## Coverage
- Operations: <n>
- Coverage rows: <n> (tested / blocked / not_applicable / partial)
- Classes with a terminal verdict: <n>/42
- Gaps: <list>

## Confirmed findings
| ID | Severity | Class | Asset | Report |
|---|---|---|---|---|

## Leads for goal cycles
- <surface>: <mechanism family, why promising>

## Blocks
- <class/surface>: <missing capability>

## Next
Phase 3 closeout, then goal cycles.
```

## 9. Finish

```bash
hx phase finish p02
```

`hx coverage matrix` writes the gate artifact. If the gate fails, close the gaps
or record the blocks. Do not force it without saying what is missing.

## Common mistakes

- Testing one class across every shape and calling it coverage.
- Recording `tested` for a blocked test.
- A 200 with no impact treated as a finding.
- Forgetting the control request.
- Sharing the authenticated browser with a worker.
- Letting two workers mutate the same account.
- Not recording a dead end because "it was boring."
- Writing a report for a missing header or a version banner.
