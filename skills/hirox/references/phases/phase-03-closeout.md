# Phase 3: Close-out

## Purpose

The sweep is only finished when its map is honest. Close-out audits the coverage,
recovers findings that were confirmed in a phase log but never written to a
report, validates report shape, releases resources, and hands the goal cycles a
map that says what is alive and what is dead.

This is not new hunting. Do not start a new angle here.

## 1. Initialize

```bash
hx phase start p03
hx status
hx coverage gaps
hx validate
```

## 2. Coverage audit

For every operation in `blackboard/operations.jsonl`:

- Does it have at least one coverage row?
- If not, is it in `raw/orphan-exclusions.jsonl` with a reason (`hx op exclude`),
  or a documented block?
- Does every class have a terminal verdict somewhere, or a target-wide
  `not_applicable` row?
- Are `blocked` rows clearly blocked, not mislabeled as `tested`?
- Did a new identity, method, or parameter appear after the class was marked
  tested? If so, the class is not fully covered for that shape.

```bash
hx coverage list --verdict blocked
hx op list --untested access-control
hx coverage matrix --out hunt/phase-02-coverage.md
```

Write the remaining gaps into `hunt/RECON-NOTES.md` under "Untested Tier 1
shapes" and "Classes with a pending remainder." A gap that is not written down
will be silently treated as covered by the next session.

## 3. Recover stray findings

A finding can be confirmed in `hunt/phase-NN-*.md` but never get a report. Scan
the phase logs:

- `Status: CONFIRMED-*` with a `Report:` pointer that exists -> already covered.
- `Status: CONFIRMED-*` with no pointer, or a pointer to a missing file -> stray.
- `Status: IN-PROGRESS` / hypothesis / no evidence -> not a finding; leave it.

For a stray that passes the So-What test, write `reports/REPORT-stray-<slug>.md`
using the phase log as the source, then register it:

```bash
hx finding add --title '<title>' --severity HIGH --class <class> \
  --asset '<asset>' --report reports/REPORT-stray-<slug>.md \
  --evidence '<phase-log evidence path>'
```

Dedupe against every existing report, including `reports/NA-DISPROVED/`, before
creating a stray. A missing pointer does not justify a duplicate. Never edit the
phase log; logs are read-only history.

## 4. Validate report shape

For every report:

```bash
hx report lint reports/REPORT-01.md
```

The lint is strict about final evidence, including screenshots. Close-out owns
structure, not the final proof package:

- missing required headings;
- unresolved placeholders (`TODO`, `TBD`, `SCREENSHOT NEEDED`, `<...>`);
- hedging ("could potentially", "may allow") — replace with demonstrated impact;
- unredacted cookies, tokens, or third-party PII;
- severity not written as one bare uppercase word.

A missing screenshot is a P07 task, not a closeout blocker. Note it in the
closeout and move on. The phase gate uses structural lint for this reason; the
strict lint runs again at P09.

Do not rewrite a report's claims here. If the claim is weak, leave it for
triage; close-out only fixes shape and evidence integrity.

## 5. Write the closeout

`hunt/CLOSEOUT.md`:

```markdown
# Close-out — <target>

## Coverage
- Operations: <n>
- Coverage rows: <n>
- Classes with terminal verdict: <n>/42
- Untested or blocked shapes: <list>

## Reports
| Report | Finding | Severity | Class | Status |
|---|---|---|---|---|

## Report health
- Lint: <pass/fail>
- Evidence paths: <all exist / list of gaps>
- Redaction: <pass/fail>

## Blocks
- <class/surface>: <exact missing capability>
- <host>: <timeout/out of scope>

## Resources released
- Browser profiles: <names>
- OOB listeners: <ids>
- Temp servers / containers: <ids>

## Handoff for goal cycles
- Crown-jewel surfaces:
- Promising leads:
- Chains not attempted:
- Classes with a pending remainder:
```

`hunt/RECON-NOTES.md`:

```markdown
# Recon notes — <target>

## Untested Tier 1 shapes
## Classes with a pending remainder
## High-value orphan operation candidates
## Blocked, retry when conditions change
## Partial findings worth another pass
## Chains not attempted
## Notes for the goal cycles
```

## 6. Release resources

- Close and release every browser profile used by the sweep.
- Stop OOB listeners you own; keep the evidence.
- Stop temporary servers, containers, tunnels, and callbacks.
- Restore any account state you changed; verify the restoration.
- Remove temporary files that contain secrets; keep the redacted evidence.

Never kill a process by a broad name match. Stop only the exact resource you
started, and record it in the closeout.

## 7. Final validation

```bash
hx validate
hx phase finish p03
```

The gate checks the closeout, class gaps, and report lint. If it fails, fix the
artifact. If a gap is a true block, write it in the closeout and record the
coverage row as `blocked`; do not force the gate silently.

## 8. Next

Run the goal cycles in any order:

- p04 (`phases/phase-04-browser-walk.md`) for an authenticated, browser-driven
  discovery pass.
- p05 (`phases/phase-05-critical-hunt.md`) for depth on money, ATO, RCE,
  cross-tenant, or admin impact.

Then go to p06 (`phases/phase-06-triage.md`) for every report the cycles produce.

## What not to do

- Do not start new vulnerability testing here.
- Do not delete a report or a phase log.
- Do not flatten `NA-DISPROVED/`.
- Do not mark a block as tested to make the gate pass.
- Do not leave a browser profile or OOB listener running.
- Do not copy secrets into the closeout.
