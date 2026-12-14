---
name: hirox
description: Entry point for hiroX, a phased evidence-first bug bounty workflow for Claude Code, Codex, and Hermes Agent. Use when starting or resuming an authorized hunt, when asked what to do next, or when routing to recon, access, sweep, closeout, browser walk, critical hunt, triage, validation, verification, the triage gate, or duplicate check.
license: MIT
metadata:
  author: hiroX
  version: "1.0.0"
  homepage: https://github.com/h4nt3r2409/hiroX
---

# hiroX

A hunt is a lifecycle, not a chat. hiroX gives every step a phase, a
workspace, a ledger, and a gate so a long engagement survives context
compaction, multiple agents, and a switch between Claude Code, Codex, and Hermes
Agent.

## Preflight (once per engagement)

1. **Authorization.** Confirm an active program or written authorization and get
   the complete current scope, including exclusions. The program brief is
   authoritative; discovery never expands scope.
2. **Workspace.** Create or resume one:

   ```bash
   hx init --name <slug> --target <host> --platform <platform> --handle <handle>
   hx status
   ```

   If a workspace exists, read `hx brief` before doing anything. Do not infer
   state from the conversation.
3. **Scope.** Replace the starter allow rule with the real brief. `hx scope
   remove --allow <starter>` deletes it; `hx scope add/remove` rewrites
   `SCOPE.md`:

   ```bash
   hx scope add --allow '*.example.com' --note 'program brief'
   hx scope add --deny 'admin.example.com' --note 'exclusion'
   hx scope check https://app.example.com
   ```

4. **Contract.** Load `hx-core` and `hx-orchestrator`. They define the
   blackboard, the CLI, the scope gate, evidence, the worker brief, the 42-class
   matrix, and the plan-execute-record loop.
5. **Capabilities.** Note what you actually have: HTTP client, browser/CDP,
   proxy, OOB listener, test accounts, subagents. Missing capability = `blocked`,
   never `tested`.
6. **Human gate.** Keep a human review step before state-changing or externally
   hosted actions unless the user explicitly sets a narrower rule.

## Phase router

Read the workspace first, then pick the phase:

| Workspace state | Phase skill |
|---|---|
| No workspace | `hx-core`, `hx init` |
| No `hunt/phase-00-recon.md` | `hx-recon` |
| Recon exists, no access mode | `hx-access` |
| Access recorded, no `hunt/CLOSEOUT.md` | `hx-sweep`, then `hx-closeout` |
| Closeout exists | `hx-browser-walk` and/or `hx-critical-hunt` goal cycles |
| Untriaged reports (`hx report list --untriaged`) | `hx-triage` |
| DIG/CANDIDATE with no `v2/` | `hx-validate-escalate` |
| Validated finding | `hx-verify-escalate` |
| Verified finding | `hx-pre-gate-escalation` (optional), then `hx-triage-gate` |
| Passed finding | `hx-duplicate-check`, then submit |

The phase table is in `hx-core/references/workspace.md`. The gates are in
`hx-orchestrator/references/gates.md`. If a skill is not loaded, load it by name.

## What "next" means

```bash
hx next
```

The CLI returns rule-based suggestions. Use them as input, not authority. The
orchestrator decides based on goals, coverage, findings, and the user's budget.

## The lifecycle

```
p00 recon -> p01 access -> p02 sweep -> p03 closeout
                                      -> p04 browser walk (goal cycle)
                                      -> p05 critical hunt (goal cycle)
p06 triage -> p07 validate/escalate -> p08 verify/escalate
           -> p08a pre-gate (optional) -> p09 triage gate -> p10 duplicate check
```

p04/p05 are depth cycles, not a second linear phase. p06-p10 are a convergence
pipeline for findings, not a new hunt.

## Hunting references

- `hx-hunt` routes a class or technology signal to the technique library
  (`skills/hx-hunt/references/hunting/` and `platform/`).
- `hx-payloads` routes to PayloadsAllTheThings and the payload cheatsheets.
- `hx-report` handles report formats, CVSS, and evidence hygiene.
- `hx-arsenal` covers tools, wordlists, and OOB setup.
- `hx-scope` is the standalone scope preflight.

Load the class reference before testing. Do not read the whole library; load at
most three class refs and one platform ref per intent.

## Harness notes

| Harness | Install | Subagents |
|---|---|---|
| Claude Code | `/plugin marketplace add ...` or `install.py --target claude` | Agent tool |
| Codex | `.agents/plugins/marketplace.json` or `install.py --target codex` | Session subagents, or run lanes serially |
| Hermes Agent | `install.py --target hermes`; skills live in `~/.hermes/skills` | Subagents or serial lanes |

The workflow is harness-agnostic because state is files and commands are `hx`.
If subagents are unavailable, run the lanes yourself in order. The blackboard
and gates still apply.

## Safety

- Authorized, in-scope assets only. `hx scope check` before every new host.
- Non-destructive proofs. No deletion, lockout, DoS, spam, or bulk collection.
- Researcher-owned accounts. At most three non-owned objects for a boundary
  proof; restore reversible state.
- No secrets in reports, skills, or chat. `sensitive/` only.
- Genuine evidence only. Never reconstruct a screenshot or a response.
- Report through the program's responsible disclosure channel. Do not submit
  automatically.
