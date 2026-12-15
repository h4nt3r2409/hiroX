# Phase 8a: Independent pre-gate escalation

## Purpose

One read-only pass on a verified finding, looking for proven deltas that
materially strengthen the report before the final gate. This is not a second P08
and not a new hunt. P09 is the only report writer.

The pass is independent: do not read a sibling pre-gate result, a prior
escalation branch, or P09's draft. The value comes from a fresh look.

## Setup

You run inside the finding's `vN/` folder (`dig/<SEVERITY>-<slug>/vN/`). `hx`
finds the enclosing workspace from there; `report.md` is relative to the
current folder.

```bash
hx phase start p08a
sha256sum report.md
```

## Immutable input

- Current directory is the exact `vN/` finding package.
- `report.md` and every pre-existing package file are read-only. Do not edit,
  move, rename, delete, or chmod them.
- Write only under the private pre-gate output root.
- Record `sha256sum report.md` before starting and confirm it at the end.
- Do not modify an existing PoC runtime, server, container, or deployment. Read
  them; do not restart, reconfigure, or redeploy.

## Objective

Look for missed opportunities that can escalate this specific report:

- a stronger impact from the same root cause (read -> write, single object ->
  mass, self -> cross-tenant, temporary -> persistent);
- a lower attacker prerequisite (no account, no victim click, no prior access);
- a broader affected scope (more users/tenants/records) provable without bulk
  collection;
- a cleaner reproduction or a faster proof shape;
- a material limitation that should be stated honestly;
- a chain that removes a blocker.

A result is useful only when it materially strengthens the report. Novelty alone
is not value. Mark theoretical outcomes unproven.

## Method

1. Read the report, the official evidence, and `ESCALATION-LOG.md`.
2. Understand the root cause, the current proof, the victim requirements, the
   attacker prerequisites, the honest limits, and the present severity.
3. Build an angle list tailored to this finding: prerequisite removal,
   acquisition, auth/role, tenant/object scope, alternate endpoints/versions,
   read-to-write, session/token, victim interaction, environment, impact breadth.
4. For each angle record: attacker start state, prerequisite, exact safe test,
   evidence path, and `PROVEN`, `DISPROVEN`, `BLOCKED`, or `NOT TESTED`.
5. Restore every account and target object to its starting state.
6. Recommend a report delta only when proven results materially improve the
   report. Rate the maximum demonstrated severity, not the hypothetical ceiling.

## Evidence

Store private proof under a pass directory next to the report:

```
dig/<SEVERITY>-<slug>/vN/pre-gate/
  evidence/
    01-<what>.txt
    02-<what>.png
  PRE-GATE-ASSESSMENT.md
  PRE-GATE-RESULT.json
```

If `pre-gate/` already exists from a prior pass, use `pre-gate-2/`, `pre-gate-3/`,
and so on. Do not read the prior pass; this pass must be independent.

Every evidence path cited in the result must resolve inside the owned output
root and exist. Do not cite a path you did not create.

## Output 1: assessment

`PRE-GATE-ASSESSMENT.md`:

```markdown
# Pre-gate assessment — <finding>

## Baseline
- Claim:
- Current severity:
- Current proof:
- Honest limits:

## Angles
| # | Angle | Starting state | Test | Result | Evidence |
|---|---|---|---|---|---|

## Proven results
## Disproven results
## Blocked paths
## Honest limits
## Severity assessment
## Report-strengthening recommendation
## Evidence index
## Account restoration
## Cleanup verification
```

## Output 2: result JSON

`PRE-GATE-RESULT.json`:

```json
{
  "recommendation": "revise|no_revision|blocked",
  "recommended_severity": "critical|high|medium|low|informational|none",
  "verdict_reason": "short evidence-based reason",
  "summary": "concise private technical summary",
  "tested_angles": [
    {
      "surface": "stable route or component shape",
      "risk": "access-control",
      "angle": "cross-account-read",
      "mechanism": "path-object-id substitution",
      "context": "attacker A token -> B object",
      "method_variant": "GET",
      "status": "confirmed|no_issue_found|ruled_out|needs_follow_up|blocked",
      "evidence_paths": ["evidence/proof.json"],
      "technique_refs": ["hunt-idor"],
      "reason": "short evidence-based result",
      "control": "required for ruled_out",
      "next_test": "required for needs_follow_up or blocked"
    }
  ],
  "report_delta": {
    "materially_strengthens_report": true,
    "strengthening_reason": "why this improves triage or correctness",
    "affected_sections": ["Impact"],
    "proven_additions": [
      {
        "concise_claim": "proven report-ready fact",
        "report_section": "Impact",
        "replaces": "weaker existing claim, or empty",
        "why_material": "specific severity/impact/scope/prerequisite gain",
        "evidence_paths": ["evidence/proof.json"]
      }
    ],
    "claims_to_remove": [],
    "facts_to_preserve": [],
    "public_limits": []
  },
  "cleanup": {
    "owned_account_state_restored": true,
    "browser_profiles_released": true,
    "temporary_processes_stopped": true,
    "temporary_remote_resources_removed": true,
    "existing_poc_runtime_untouched": true
  }
}
```

Rules:

- `no_revision`: `materially_strengthens_report` false and empty additions.
- `blocked`: a required test or cleanup could not finish; set cleanup facts
  honestly.
- Every proven addition needs at least one existing evidence path.
- Keep claims concise; identify the weaker wording they replace. P09 will not
  accept an additive essay.

## Validate and finish

```bash
python -c "import json;json.load(open('PRE-GATE-RESULT.json'))"
sha256sum report.md   # must match the starting hash
```

Confirm account restoration, browser profile release, process shutdown, and
remote cleanup. Print:

```text
P08A PRE-GATE: <finding> | <recommendation> | severity=<severity> | evidence=<n>
```

```bash
hx phase finish p08a
```

## Common mistakes

- Editing the report.
- Reading a sibling result or a prior escalation branch.
- Finding an unrelated bug and recommending it as this report's delta.
- Recommending a severity with no proven addition.
- Leaving an account mutated or a temporary resource running.
- Citing an evidence path outside the output root.
