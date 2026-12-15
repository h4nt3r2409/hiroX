# hiroX workspace

One workspace is one engagement, in its own dedicated directory (default
`~/hunts/<slug>`, never directly inside `$HOME` or an existing code repository).
It is private: `hx init` writes a `.gitignore` that excludes `engagement.json`,
`SCOPE.md`, `STATE.md`, `STATE.json`, `sensitive/`, `raw/`, `dig/`,
`blackboard/`, `reports/`, `hunt/`, and `evidence/`.

For multi-program hunting on one machine:
- `hx init` registers the workspace in `~/.hirox/workspaces.json` (`$HX_HOME`).
  Run `hx workspaces` from any directory to find active engagements (`--prune`
  drops deleted ones).
- Locks live per workspace (`blackboard/.lock`), so parallel engagements never
  block each other.
- Resolution order is `--workspace <dir>` → the current directory or nearest
  ancestor containing `engagement.json` → `$HX_WORKSPACE` → CWD. `hx` therefore
  works from inside a workspace subdirectory (`dig/.../vN/`, `raw/`, `hunt/`).
  `hx init` always targets `--workspace` or the current directory directly and
  never walks up. Pass `--workspace <abs-path>` explicitly when working across
  multiple programs from one terminal.
- Namespace browser profiles (`hx-<engagement>-...`), OOB tags
  (`<engagement>-...`), and local proxy/CDP ports per engagement.

## Layout

```
<workspace>/
  engagement.json
  SCOPE.md
  .gitignore
  blackboard/
    goals.json
    constraints.jsonl
    assets.jsonl
    operations.jsonl
    intents.jsonl
    coverage.jsonl
    findings.jsonl
    events.jsonl
  raw/
    subdomains-all.txt
    probe-hosts.txt
    live-hosts-context.txt
    live-hosts.txt
    scope-hosts.txt
    functional-sibling-hosts.tsv
    js-urls.txt
    js-analysis.txt
    auth-endpoints.txt
    js/
    responses/
    api-specs/
    evidence/
    browser/
  hunt/
    phase-00-recon.md
    phase-01-access.md
    phase-02-coverage.md
    CLOSEOUT.md
    RECON-NOTES.md
    phase-NN-<slug>.md
  reports/
    REPORT-01.md
    NA-DISPROVED/
  dig/
    HIGH-example-finding/
      v1/report.md
      v2/report.md
      v2/evidence/
      v2/screenshots/
  sensitive/
    accounts.md
    cookies/
  evidence/
```

## `engagement.json`

```json
{
  "schema": "hirox/1",
  "name": "acme",
  "target": "acme.com",
  "target_norm": "acme.com",
  "display": "Acme",
  "platform": "hackerone",
  "handle": "researcher",
  "mode": "bug-bounty",
  "phase": "p00",
  "phase_status": "in_progress",
  "access_mode": "UNKNOWN",
  "workspace": "D:/hunts/acme",
  "created_at": "2026-01-01T00:00:00Z",
  "updated_at": "2026-01-01T00:00:00Z",
  "scope": {
    "allow": [{"pattern": "*.acme.com", "note": "program brief"}],
    "deny": [{"pattern": "admin.acme.com", "note": "excluded"}]
  },
  "limits": {"soft_deadline": null, "hard_deadline": null, "max_workers": 4}
}
```

`access_mode` is `RICH` (two or more usable identities), `PARTIAL` (one), or
`UNAUTH` (zero). `UNKNOWN` means phase 1 (access) has not run.

## Phase state

| Phase | Prompt | Purpose | Gate |
|---|---|---|---|
| p00 | `phases/phase-00-recon.md` | Lightweight unauthenticated surface map | scope + hosts + operations + handoff |
| p01 | `phases/phase-01-access.md` | Accounts, auth state, ACCESS MODE | valid access mode; account record if authenticated |
| p02 | `phases/phase-02-sweep.md` | Breadth: every eligible shape gets a class verdict | no class gap; every operation has a coverage row |
| p03 | `phases/phase-03-closeout.md` | Coverage audit, report lint, resource release, handoff | closeout exists; reports lint; no silent gap |
| p04 | `phases/phase-04-browser-walk.md` | Serial authenticated browser goal cycle | soft (CLI always passes); agent records coverage and leads |
| p05 | `phases/phase-05-critical-hunt.md` | Critical-impact goal cycle with workers | soft (CLI always passes); confirmed findings have reports |
| p06 | `phases/phase-06-triage.md` | Strict first-line triage | every report triaged; every DIG/CANDIDATE has a dig folder |
| p07 | `phases/phase-07-validate-escalate.md` | Prerequisite-first validation and escalation | every DIG has v2 |
| p08 | `phases/phase-08-verify-escalate.md` | Independent verification | no finding left `validated` |
| p08a | `phases/phase-08a-pre-gate.md` | Read-only pre-gate pass | soft; result JSON exists |
| p09 | `phases/phase-09-triage-gate.md` | Final live triage gate | report lint + gate record |
| p10 | `phases/phase-10-duplicate-check.md` | Same-program duplicate convergence | duplicate check record |

Phases are not a straight line after p03: p04 and p05 are goal cycles that can
run repeatedly in any order. p06-p10 are a convergence pipeline for findings, not
a second hunt.

## `SCOPE.md`

Human-readable mirror of `engagement.json.scope`. The JSON is authoritative for
`hx scope check`; `SCOPE.md` is the review artifact. Replace `SCOPE.md` whenever
the program brief changes, and update the JSON with `hx scope add`.

## Naming

- Phase logs: `hunt/phase-NN-<slug>.md`, one angle per file.
- Reports: `reports/REPORT-NN.md`, next free number. Never reuse a number.
- Dig folders: `dig/<SEVERITY>-<kebab-slug>/vN/`.
- Evidence: `raw/evidence/<finding-or-angle>/NN-<what>.<ext>`; finding-specific
  proof in `dig/.../vN/evidence/` and `dig/.../vN/screenshots/`.
- Screenshots: `NN-<what>.png` with a caption that states the account, action,
  and expected visible result.

## What not to store

- Passwords, cookies, API keys, OTP seeds, real-user PII, private keys.
- Unredacted HAR files, flow captures, or proxy dumps.
- Screenshots of other users' data without redaction.
- Generated or reconstructed evidence of any kind.

If a proof needs a secret to be reproducible, store it in `sensitive/` and
reference it; never paste it into a report or a skill file.
