# Phase 7: Prerequisite-first validation and escalation

## Purpose

Turn a triaged finding into a submission-ready v2 package. For a `DIG`, validate
the primitive, escalate non-destructively, and prove the impact. For a
`CANDIDATE`, resolve the named prerequisite first; do not escalate until it is
reachable.

The orchestrator coordinates. One worker owns one finding end to end.

## Boundaries

- Authorized, in-scope assets only.
- Non-destructive: no deletion, lockout, DoS, spam, bulk collection, or
  irreversible change. Restore reversible state; record every touched object.
- Researcher-owned accounts. Two accounts for cross-tenant work; the attacker
  account controls only itself.
- Genuine screenshots only. Never reconstruct, mock, or paint evidence.
- No Low/Info report. If the proven ceiling is below the program floor, archive
  it as `NA-DISPROVED/` and record why.
- Do not start unrelated hunting. A new finding discovered here becomes its own
  finding/report and is handed back to triage; it is not folded into this one.

## 1. Enumerate the work

```bash
hx phase start p07
hx finding list
hx finding list --status dig
hx finding list --status candidate
```

A unit of work is `dig/<SEVERITY>-<slug>/` with a `v1/report.md` and a
`<!-- TRIAGE -->` decision. Skip a folder with a `v2/`, and skip
`dig/NA-DISPROVED/`.

Set the finding status to `validated` only when the v2 package is complete.

## 2. Schedule accounts

Inventory every usable account in `sensitive/accounts.md` before dispatch.

- Unauthenticated findings need no account.
- Read-only/IDOR findings can share accounts across profiles.
- Account-mutating findings are serialized per account. Two workers must never
  mutate the same account at once.
- IDOR/cross-tenant findings need an attacker/victim pair. Assign it explicitly.
- If an account is locked or the finding needs more accounts, register another
  only within program rules; store the credentials in `sensitive/` immediately.

Concurrency: one worker per finding, max 6. Reduce if the target rate-limits.

## 3. CANDIDATE prerequisite gate

If the triage decision is `CANDIDATE`:

1. Extract the exact `Primitive proven`, `Unresolved prerequisite`,
   `P07 prerequisite-first tests`, `Disproof stop condition`, and
   `Validation constraint`.
2. Work only the prerequisite. Test the concrete sources named by triage, then
   directly adjacent sources needed for a bounded conclusion. For a missing
   victim UUID: list, search, autocomplete, share UI, mention, public profile,
   redirect, error, GraphQL, JS, webhook, related object, predictability.
3. Never treat reading the value from the victim account as attacker
   acquisition. Owning B is the harness, not the delivery.
4. If the prerequisite is `REACHABLE`, preserve the exact acquisition evidence
   and continue with normal validation/escalation.
5. If the disproof stop condition is met, stop. Write `v1/DISPROVED.md` with the
   primitive that worked, every source checked, the evidence, and why a real
   attacker cannot complete the chain. Archive the finding:

   ```bash
   mkdir -p dig/NA-DISPROVED
   mv dig/<SEVERITY>-<slug> dig/NA-DISPROVED/
   hx finding update F-001 --dig dig/NA-DISPROVED/<SEVERITY>-<slug>
   hx finding status F-001 --status rejected
   ```

   Do not leave a rejected finding pointing at a moved folder.
6. If an environment or access problem prevents a conclusion, write
   `v1/BLOCKED.md` with the exact sources attempted and the unblock. This is
   `BLOCKED`, not `DISPROVEN`. Do not spend time on escalation.

Do not create `v2/`, capture final screenshots, or polish the report while the
prerequisite is unresolved.

## 4. Credential-validation gate

If the finding's subject is an exposed password, API key, client secret, signing
key, session token, refresh token, or similar:

- Test only minimal liveness or authority, with a negative control.
- Use no-payload techniques: capability ceilings, wildcard/namespace status,
  denied-op controls, owned-object exercise.
- Do not access protected data, take over an account, or perform a privileged
  action beyond the minimum permitted check.
- If the program prohibits even the minimal check, record the exact constraint
  and mark `BLOCKED` for vendor validation. Do not discard the credential.

## 5. Reproduce from a clean state

Before escalating, reproduce the v1 claim from a fresh session:

- the exact request or browser sequence;
- the account/role state;
- the expected response or visible effect;
- the control case.

If v1 no longer reproduces, determine why: fix, environmental drift, account
state, or a false positive. Record it. Do not "escalate" a broken claim.

## 6. Escalate non-destructively

Build an angle list tailored to the finding:

| Angle family | Questions |
|---|---|
| Prerequisite removal | Can the attacker need less: no account, no victim action, no identifier knowledge? |
| Acquisition | Can the victim identifier/token be learned from a list, search, profile, redirect, error, JS, webhook, related object, or predictable structure? |
| Auth and role | Can a lower role, an expired session, a different auth method, or an alternate client reach it? |
| Tenant and object scope | Does it cross tenant boundaries? Does it affect more objects, users, or records? |
| Alternate endpoints | API versions, legacy routes, mobile endpoints, GraphQL, gRPC, batch/bulk operations, exports. |
| Read to write | If read is proven, can the same boundary write, delete, or change state? |
| Session and token | Fixation, rotation, reuse, logout invalidation, persistence. |
| Victim interaction | Can the required click/visit be reduced or eliminated? |
| Environment | Production vs staging vs demo; sibling in-scope assets. |
| Impact breadth | How many users/tenants/records are affected? Is the scale demonstrable without bulk collection? |

For each angle record: attacker start state, prerequisite, exact safe test,
evidence path, and `PROVEN`, `DISPROVEN`, `BLOCKED`, or `NOT TESTED`. Theoretical
outcomes are unproven.

Stop when the marginal angle no longer changes severity or clarity. Do not
escalate forever.

## 7. Evidence and screenshots

Capture as you prove:

- request/response pairs under `v2/evidence/`;
- genuine screenshots under `v2/screenshots/`;
- terminal output, browser console, or mail view where relevant.

Reference each image at the step it proves:

```markdown
![A reads B's document](screenshots/01-cross-tenant-document.png)
```

If a capture fails, leave a specific `[SCREENSHOT NEEDED: account, action,
expected visible result]` placeholder and record why. P08 retries. Never
fabricate.

No video. No generated images. No reconstructed responses.

## 8. Write the v2 package

```bash
mkdir -p dig/HIGH-<slug>/v2/{evidence,screenshots}
hx report lint dig/HIGH-<slug>/v2/report.md
```

`v2/report.md`:

- the platform format from `hx-report`;
- a `<!-- HX-FINDING ... -->` block;
- exact reproduction;
- the control;
- demonstrated impact, not a control-missing statement;
- prerequisites and limitations;
- evidence paths;
- remediation;
- CVSS 3.1 and the platform classification.

`v2/report-manual.md`: a cold-start runbook — preconditions, accounts, runtime
inputs, capture steps, expected result, cleanup.

`v2/ESCALATION-LOG.md`: the origin provenance (from v1), every angle with its
verdict and evidence, the severity history, and any claim you removed.

Update the finding, then rename the folder if the proven severity changed. Do
both in one step so the blackboard never points at a moved folder:

```bash
# If severity did not change:
hx finding status F-001 --status validated

# If severity changed (e.g. MEDIUM -> HIGH):
OLD=dig/MEDIUM-<slug>
NEW=dig/HIGH-<slug>
mv "$OLD" "$NEW"
hx finding update F-001 --severity HIGH --dig "$NEW"
hx finding status F-001 --status validated
```

A bare `mv` without `hx finding update` leaves a dangling `dig` path and fails
`hx validate`, `gate_p07`, `gate_p09`, and `gate_p10`.

## 9. Severity and submission floor

- Critical/High/Medium: continue.
- Low/Info: archive. Do not write a submission report.
- A proven primitive with a missing prerequisite is `CANDIDATE`, not a lower
  severity finding. Keep it in the dig tree with `BLOCKED` until P07 can resolve
  it.
- A vulnerability that only affects availability (DoS) is out of scope.

## 10. Handle blocks and spin-offs

- `BLOCKED`: write `BLOCKED.md` with the exact missing capability, the evidence
  that exists, and the single action that would unblock it. Keep the finding
  active; do not mark it `DISPROVEN`.
- Disproof: write `DISPROVED.md`, move the folder under `dig/NA-DISPROVED/`,
  update `--dig`, and set the finding `rejected`.
- Spin-off: a new Medium+ discovered while validating gets its own finding and
  report, registered with `hx finding add`; note the relationship in both logs.
  Do not bury it in the current report.

## 11. Finish

```bash
hx phase finish p07
```

Every DIG must have a v2 report. Every CANDIDATE must have `REACHABLE`,
`DISPROVED`, or `BLOCKED`. Then run p08 (`phase-08-verify-escalate.md`).

## Common mistakes

- Escalating a CANDIDATE before the prerequisite is resolved.
- Treating a blocked account as a negative result.
- Owning both accounts and claiming the attacker can obtain the victim ID.
- Writing a report from memory without re-proving.
- Using a real user or a paid transaction to force a conclusion.
- Leaving a placeholder screenshot in a "finished" report.
- Folding a new bug into an unrelated report.
