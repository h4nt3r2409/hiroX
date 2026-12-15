# Orchestrator loop

## Roles

| Role | Owns | Must not |
|---|---|---|
| Orchestrator | Goals, constraints, plan, intent frontier, dispatch, aggregation, phase gate | Run a session-bound exploit and a planning loop at the same time |
| Controller | The authenticated browser, account state, multi-step flows, mutating proofs | Hand its live session to a worker |
| Recon worker | One stateless discovery angle (host, JS, API spec, artifact) | Test vulnerabilities or write reports |
| Hunt worker | One intent: one class, one shape, one identity | Invent a second angle or mutate a shared account |
| Verify worker | Adversarial re-proof of one finding or one claim | Edit the report or start a new hunt |
| Report worker | One finding's report, evidence, and gate record | Test new angles outside the finding |

The orchestrator is a role, not necessarily a separate agent. On a single-agent
harness, you play it: plan in the main thread, dispatch subagents when available,
and keep the controller work serial.

## The loop

### 1. Observe

```bash
hx status
hx brief
hx coverage gaps
hx intent next --n 10
hx finding list
```

Read the last phase handoff (`hunt/phase-*.md`, `hunt/CLOSEOUT.md`) if this is a
fresh session. Do not infer state from memory.

### 2. Plan

- Read the current goal(s). If none, write one final result per independent
  deliverable (`hx goal add`).
- Generate candidate intents from the gaps:
  - an operation with no coverage row;
  - a class with no terminal verdict;
  - a lead from the browser walk;
  - a finding that needs prerequisite work or verification.
- For each candidate, write a `dedupe_key` and check the ledger. Drop duplicates.
- Rank by expected impact and cost. Prefer the cheapest test that can prove or
  kill the hypothesis.
- Cap the round at 5 new intents. A frontier larger than the concurrency cap is
  just a backlog; write it down and dispatch in waves.

### 3. Dispatch

- Controller-only work first if it unblocks workers (auth state, a fresh
  endpoint, a leaked identifier).
- Stateless workers next. Use the worker brief (`references/worker-brief.md`).
- One worker per intent. Set the owner and the intent state before dispatch.
- Include the exact scope hosts, the constraints, the accounts, the evidence
  path, and the structured return schema.
- Do not dispatch a worker to "look around." Give it a target, a class, and a
  stop condition.

### 4. Record

Accept a worker's result only after checking:

- the intent is `done`/`blocked` with a result;
- the coverage row exists (or the finding record exists) with an evidence path;
- the evidence path resolves;
- the control case is recorded for a positive result;
- a new lead was added as a new intent, not bolted onto the returned one.

Then update the goal if the deliverable is done.

### 5. Re-plan

Repeat until a stop condition. Re-read `hx brief`; do not trust the previous
round's context. If a worker returned a surprising negative, check whether it
was a real negative or a blocked test mislabeled as negative.

## Phase routing

| State | Next phase prompt |
|---|---|
| No workspace | `hx init`, then `references/workspace.md` |
| No recon handoff | p00 (`phases/phase-00-recon.md`) |
| Recon done, no access mode | p01 (`phases/phase-01-access.md`) |
| Access recorded, no closeout | p02 (`phases/phase-02-sweep.md`), then p03 (`phases/phase-03-closeout.md`) |
| Closeout done | p04 / p05 goal cycles (`phases/phase-04-browser-walk.md`, `phases/phase-05-critical-hunt.md`) |
| Untriaged reports (`hx report list --untriaged`) | p06 (`phases/phase-06-triage.md`) |
| DIG/CANDIDATE with no v2 | p07 (`phases/phase-07-validate-escalate.md`) |
| Validated finding | p08 (`phases/phase-08-verify-escalate.md`) |
| Verified finding | p08a (`phases/phase-08a-pre-gate.md`, optional), then p09 (`phases/phase-09-triage-gate.md`) |
| Passed finding | p10 (`phases/phase-10-duplicate-check.md`), then submit |
| Re-testing a known target | re-run p00 recon, then p05 |

## Context compaction

The conversation will be summarized. The blackboard will not. Before a long
phase, and after every worker wave:

```bash
hx coverage matrix --out hunt/phase-02-coverage.md
hx export --format md
```

Write the phase log as you go, one angle per file, before testing. A phase log
that is written after the fact loses the dead ends, and dead ends are the most
valuable compaction artifact.

## Handling blocks

A block is not a negative. It is a missing capability. Record it:

```bash
hx coverage set --class ssrf --shape '/api/fetch' --host api.example.com --identity user_a \
  --verdict blocked --note "No OOB listener; cannot confirm server-side request"
hx intent block I-004 --reason "No second tenant account"
```

Then keep going on other angles. At closeout, list every block with the exact
missing dependency. A future run with the dependency can resume from the ledger.

## Handling spin-offs

A new Medium+ discovered while working a different finding gets its own finding
record and report. Do not fold it into the current report unless it is the same
root cause and the same fix. Add a `hx intent add` for the follow-up and note the
relationship in both phase logs.

## Stop conditions

- **Goal satisfied:** the deliverable is proven and has a report or a documented
  negative.
- **Coverage exhausted:** every eligible shape has a terminal verdict and every
  class has a terminal verdict.
- **Budget/deadline:** write back what exists, mark open intents `blocked` or
  `dropped` with `--reason` (and record unfinished coverage as `partial` in the
  coverage ledger), then record the stop reason.
- **Hard block:** scope ambiguity, missing authorization, or a safety boundary.
  Stop and ask; do not guess.

## The one-sentence test

At any point, the orchestrator should be able to say: "The current goal is X, the
next intent is Y because Z is untested, and the evidence will land at P." If it
cannot, it needs to read the blackboard, not spawn another worker.
