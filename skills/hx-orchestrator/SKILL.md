---
name: hx-orchestrator
description: Hartex-inspired orchestration loop for hiroX. Use when running a multi-step hunt, decomposing goals, planning and dispatching worker intents, managing browser/account lanes, compacting context, or deciding what to do next. Turns the blackboard into a plan-execute-record loop instead of an unstructured chat.
license: MIT
metadata:
  author: hiroX
  version: "1.0.0"
---

# hiroX orchestrator

A hunt is a loop, not a prompt. The orchestrator owns the loop:

```
observe -> plan -> dispatch -> record -> re-plan
```

The blackboard is the memory. Goals are final results. Constraints are a
separate registry. Intents are the frontier. Workers claim one intent, write
facts back, and stop. Coverage is first-class. Gates decide when a phase is
actually done.

This is the hartex idea translated to files and skills: a goal decomposer, an
event-driven planner, stateless workers, and a graph that accumulates facts. No
hartex code or text is used; only the orchestration model.

## Load order

1. `references/orchestrator.md` — the full loop, roles, and stop conditions.
2. `references/planner.md` — goal decomposition, intent generation, dedupe.
3. `references/lanes.md` — controller vs. worker lanes, browser and account
   isolation, concurrency caps.
4. `references/gates.md` — phase and finding gates, what "done" means.
5. `hx-core` if you have not loaded it: workspace, blackboard, CLI, scope,
   evidence, worker brief.

## The five rules

1. **The orchestrator plans; workers execute.** A worker that starts inventing
   directions is a second planner and will duplicate work. Give it one intent.
2. **One intent, one owner, one write-back.** No shared mutable session. No two
   workers mutating the same account at once.
3. **Every result becomes a ledger row before the next plan.** A worker's prose
   return is not a fact; the coverage/finding/asset row is.
4. **Dedupe before dispatch.** Check `dedupe_key` and the existing coverage
   ledger. A repeated test is worse than an untested one because it burns time
   and creates false confidence.
5. **Stop on evidence, not vibes.** A goal is done when its deliverable is
   proven. A phase is done when its gate passes. A hunt is done when the goals,
   coverage, or budget are exhausted — not when the first wave fails.

## Start here

```bash
hx status
hx brief
hx next
```

If the workspace is empty, run `hx-recon` first. If the phase is p02, load
`hx-sweep`. If the phase is p06-p10, load the convergence skill for the finding
status. Do not re-plan from scratch; read the blackboard.

## Output of a planning round

A planning round produces at most 5 new intents. Each is:

- bounded to one target, one class, one identity;
- testable by one worker in one session;
- deduped against the ledger;
- linked to a goal and a phase;
- assigned a risk and a stop condition.

If you cannot write the intent as a single sentence with a target and a class,
it is a goal, not an intent. Decompose it further.

## Anti-patterns

- **Chat as state.** A finding discussed but not written to `blackboard/` is lost.
- **Fan-out without a plan.** Ten workers on ten guesses produce ten unrecorded
  dead ends. Plan first, then dispatch.
- **Controller parallelization.** The authenticated browser, the account state,
  and any mutating flow are serial. Only stateless work fans out.
- **Class multiplication.** Testing all 42 classes on a static asset is noise.
  Use surface eligibility.
- **Premature escalation.** Do not push a finding to Critical before the
  primitive and the delivery path are both proven.
- **Silent truncation.** If you cap coverage or skip a phase, write it in the
  closeout as skipped/blocked. Never let a skipped test read as tested.
