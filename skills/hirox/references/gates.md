# Gates and definitions of done

A gate is a machine-checkable "is this phase actually finished?" It is not a
vibe. `hx phase finish` runs it; `hx phase finish --force` records a forced
finish but does not pretend the gate passed.

## Phase gates

| Phase | Gate checks | If it fails |
|---|---|---|
| p00 | scope allow rules; `raw/scope-hosts.txt` non-empty; operations recorded; `hunt/phase-00-recon.md` exists | Finish the host map or record the block |
| p01 | `hunt/phase-01-access.md` has `## ACCESS MODE` with RICH/PARTIAL/UNAUTH; authenticated mode has `sensitive/accounts.md` | Record UNAUTH honestly or get an account |
| p02 | every class has a terminal verdict; every operation has a coverage row; coverage matrix rendered and not older than the coverage ledger; every report lints | Close the gaps; re-run `hx coverage matrix`; do not fake a verdict |
| p03 | `hunt/CLOSEOUT.md` exists; no class gaps; reports lint | Write the closeout; fix reports; document excluded/blocked gaps |
| p04 | soft: browser coverage and leads recorded; confirmed Medium+ has reports | Write the phase log and leads |
| p05 | soft: approaches/leads recorded; confirmed Medium+ has reports | Same |
| p06 | every report has a triage block; every DIG/CANDIDATE has a dig folder | Triage the stragglers; never delete a report |
| p07 | every DIG has `v2/report.md`; every CANDIDATE has v2, BLOCKED, or DISPROVED; untriaged candidates (no dig folder) fail | Run p06 triage first; finish validation or record BLOCKED |
| p08 | no finding left `validated` | Run independent verification |
| p08a | soft: `PRE-GATE-RESULT.json` exists | Run the pass or record skipped |
| p09 | verified findings have `P09-TRIAGE-GATE.md` and a PASS decision; reports lint; no finding is `needs_evidence` | Close the evidence gap (`hx finding status <id> --status needs_evidence` routes back to p07/p08) |
| p10 | passed findings have `DUPLICATE-CHECK.md` | Run the duplicate pass |

The p04, p05, and p08a gates are soft: the CLI always passes them. Their real gate is
the phase prompt's artifact checklist and the orchestrator's review. A soft gate
still needs its artifact; "soft" means it does not block a goal cycle from
continuing, not that the artifact is optional. `--force` is accepted on any phase
but is only meaningful where the CLI gate can fail.

## Finding gates

A finding passes to submission only when all of these are true:

1. **In scope.** The affected asset passes `hx scope check` and the program brief
   accepts the class.
2. **Reproducible from a clean state.** The report has the exact request or
   browser steps, the accounts/roles, and the expected result.
3. **Impact demonstrated.** The report shows what an attacker actually does, not
   that a control is missing.
4. **Prerequisite proven.** Every required account, identifier, interaction, or
   delivery step is demonstrated or explicitly bounded as a validation limit.
5. **Control recorded.** The benign case behaves differently.
6. **Evidence genuine and redacted.** Real captures, no reconstruction, no
   unredacted secrets or third-party PII.
7. **Report lints.** Required sections, bare severity, no placeholders, no
   hedging, evidence paths exist.
8. **Not a known-invalid class.** The always-rejected list and the program's
   exclusions are checked.
9. **Duplicate check done.** For a passed finding, P10 compares against the
   candidate manifest.
10. **Severity at or above the program floor.** Low/Informational is archived,
    not submitted, unless the program explicitly pays for it.

`hx finding gate <id>` checks 1 (partially), 6 (mechanically), 7, and 10, then
prints the 7 questions. The prompt and the researcher judge the rest.

## The 7-Question Gate

Ask in order. One wrong answer kills the finding, not the engagement.

1. Can an attacker use this right now, step by step? Write the exact request.
2. Is the impact on the program's accepted impact list?
3. Is the root cause in an in-scope asset?
4. Does it require privileged access an attacker cannot realistically get?
5. Is this already known or accepted behavior?
6. Is impact proven beyond "technically possible"?
7. Is this a known-invalid bug class without a chain?

If Q1 cannot be written as a real HTTP request or a real browser sequence, stop.
A validation error does not prove auth bypass; re-test with a well-formed body.
A 200 does not prove impact; show the data or the state change.

## Submission floors

Use the program's floor when it is stricter. Defaults:

- Critical: any-user ATO without interaction, RCE, SQLi with data exfil, admin
  auth bypass.
- High: mass PII exfil, privilege escalation, internal SSRF with data, stored
  XSS for all users.
- Medium: IDOR on specific non-critical data, XSS on a sensitive page requiring a
  click.
- Low/Info: non-sensitive disclosure, clickjacking with no sensitive action.

An external-only SSRF with no internal reach, a missing header alone, a version
banner, a GraphQL introspection alone, a logout CSRF, or a self-XSS is not a
finding without a proven chain.

## Verdicts

| Verdict | Meaning | Next |
|---|---|---|
| `PASS` | Valid, in scope, reproduced, impact demonstrated, severity at floor, package ready | P10 duplicate check, then submit |
| `NEEDS-EVIDENCE` | The bug is plausible or proven but the package has a missing proof, capture, or prerequisite | Fix the exact gap; do not submit yet |
| `REJECTED` | Out of scope, known-invalid, no demonstrated impact, below floor, or not reproducible | Archive under `NA-DISPROVED/`; record why |

A rejected finding is not a failed hunt. It is a dead end recorded so the next
run does not repeat it.

## Forced finishes and skips

If a phase cannot pass because a capability is missing:

```bash
hx phase finish p02 --force
```

and write in the phase log:

```
Gate: forced
Reason: no OOB listener; SSRF confirmation blocked on 3 hosts
Coverage impact: ssrf rows recorded blocked, not tested
```

A skipped phase is recorded as skipped, never as tested. A blocked angle is
recorded as blocked, never as negative. This is the difference between an honest
map and a false one.
