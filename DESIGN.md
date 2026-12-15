# hiroX design

## 1. Goals

hiroX is a portable bug bounty workflow for LLM agents. It should:

- survive context compaction and agent switches;
- make coverage explicit, not self-reported;
- separate planning from execution;
- keep the scope gate and evidence rules outside the model's judgment;
- ship a hunting and payload reference library that an agent can load on demand;
- work under Claude Code, Codex, and Hermes Agent without a server.

Non-goals: a scanner, an automated submitter, a replacement for human judgment,
or a tool that runs without authorization.

## 2. Influences and what was taken

| Source | What was taken | What was not |
|---|---|---|
| `mdpsec/bug-bounty-hunting-prompts` (MIT) | Phase numbering and boundaries, workspace split, handoff artifacts, DIG/CANDIDATE/NA/MERGED vocabulary, evidence-first gates, triage/verification pipeline | Private runner, browser fleet, RAG, helpers |
| Hartex (AGPL-3.0) | Orchestration *ideas*: goal decomposition, constraints registry, planner intents, stateless workers, blackboard graph, coverage as first-class, compaction-safe state | No code, no text, no server, no database |
| Claude-BugHunter (MIT / CC BY 4.0) | Technique playbooks, platform attack chains, validation/report method | No plugin runtime or MCP dependency; content re-homed and attributed |
| PayloadsAllTheThings (MIT) | Payload lists and class taxonomy | No full vendoring; a selected subset plus a fetch script |

## 3. Architecture

```
                    +-----------------------------+
                    |  Harness (Claude/Codex/     |
                    |  Hermes)                    |
                    +--------------+--------------+
                                   |
                    skills/ (hirox, hx-*)
                                   |
                    +--------------v--------------+
                    |  hx CLI (stdlib Python)     |
                    |  read/write the workspace   |
                    +--------------+--------------+
                                   |
     +-----------------------------+-----------------------------+
     |             |               |              |              |
  engagement    blackboard       raw/          hunt/          reports/ dig/
  scope         goals            recon         phase logs     findings + vN
                constraints      responses     coverage       evidence
                assets           JS            closeout
                operations       specs
                intents
                coverage
                findings
                events
```

The CLI is the only writer. It validates class names, IDs, scope patterns, report
shape, and gates. The agent reads the state through `hx status`, `hx brief`, and
`hx coverage gaps`, and writes through the commands.

Why a CLI and not free-form JSON:

- one schema, no drift;
- atomic writes and dedupe;
- deterministic gates;
- the same commands work in all three harnesses;
- the state can be inspected by a human with `cat` and `jq`.

## 4. Hartex mapping

| Hartex concept | hiroX equivalent |
|---|---|
| Task / exploration | `engagement.json` + one workspace |
| Goals decomposer | `hx goal add`, final results not steps |
| Constraints registry | `blackboard/constraints.jsonl`, injected into every worker brief |
| Planner | `hirox` orchestrator loop + `hx intent add` |
| Intent frontier | `blackboard/intents.jsonl` (`proposed` -> `claimed` -> `done`) |
| Worker | one subagent per intent; claims, tests, writes facts, stops |
| Asset graph | `blackboard/assets.jsonl` + `operations.jsonl` |
| Findings | `blackboard/findings.jsonl` |
| Coverage | `blackboard/coverage.jsonl` + 42-class matrix |
| Compaction | `hx brief`, phase handoffs, append-only ledgers |
| Defense/IR signals | `methods/mid-engagement-ir-detection.md`, coverage notes |

The critical difference: Hartex runs the planner and workers as a Go service.
hiroX runs the planner as the orchestrating agent and the workers as
subagents (or serial lanes when no subagents exist). The blackboard is the
service's database, implemented as files.

## 5. Phase state machine

```
p00 recon
  -> p01 access
  -> p02 sweep
  -> p03 closeout
       -> p04 browser walk (cycle)
       -> p05 critical hunt (cycle)
  -> p06 triage
  -> p07 validate/escalate
  -> p08 verify/escalate
  -> p08a pre-gate (optional)
  -> p09 triage gate
  -> p10 duplicate check
  -> human submits
```

Rules:

- p04/p05 are cycles, not a second linear pass. They can repeat.
- p06-p10 are a convergence pipeline for findings; they do not re-hunt.
- A rejected finding is archived, not deleted.
- A blocked test is recorded as blocked; it never becomes a negative.
- A phase can be force-finished, but the forced finish records what was skipped.

## 6. Coverage model

The 42-class matrix is the denominator. Each class has eligible surfaces:

- `access-control` applies to `api`, `admin`, `html`, `payment`, `upload`,
  `graphql`;
- `file-upload` applies to `upload`;
- `xss` applies to `html`;
- ...

An operation can carry several surfaces. `/v1/documents/123` is `api` and
`upload`, `/v1/orders/456` is `api` and `payment`, and `/graphql` is `graphql`
and `api`, so access control and injection stay eligible on those endpoints. An
operator can override inference with `hx op add --surface`.

The CLI renders a matrix. A cell is `-` (no surface applies), `untested`, or a
terminal verdict. `partial` is a recorded-but-unfinished verdict and does **not**
close a cell. The sweep gate requires:

- every operation has at least one terminal coverage row;
- every class has at least one terminal verdict somewhere, or a target-wide
  `not_applicable` row with a reason.

This is deliberately coarser than "every class on every operation" (which would
be thousands of noise cells) and stricter than "I tested the app" prose.

## 7. Orchestration

The orchestrator loop:

1. **Observe** — `hx status`, `hx brief`, `hx coverage gaps`, `hx intent next`.
2. **Plan** — decompose goals, generate candidates, dedupe by
   `(class, shape, identity, mechanism)`, prioritize by impact/reach/cost/novelty,
   cap the round.
3. **Dispatch** — controller work serial; stateless work to workers; one intent
   each; concurrency caps; account isolation.
4. **Record** — accept a result only after the coverage/finding row and evidence
   path exist.
5. **Re-plan** — batch results, then one planning round.

Stop conditions: goal satisfied, coverage exhausted, budget/deadline, hard block.

## 8. Scope and safety

- Deny-wins, default-deny scope matcher.
- First-party siblings only with flow evidence.
- Researcher-owned accounts; mutation serialized per account.
- Non-destructive proof standard: owned objects first, at most three non-owned
  objects for a boundary proof, restore state, record touched objects.
- Genuine evidence only; no reconstruction.
- Human review before state-changing or externally hosted actions.
- No automatic submission.

The CLI cannot enforce the network behavior; the prompts and the gates do. The
scope check is the mechanical part, and every phase says to run it.

## 9. Multi-harness packaging

- **Claude Code:** `.claude-plugin/plugin.json` + marketplace; skills under
  `skills/`; slash commands under `commands/`.
- **Codex:** root `plugin.json` + `.agents/plugins/marketplace.json`; install to
  `~/.agents/skills` or `<repo>/.agents/skills`.
- **Hermes Agent:** install to `~/.hermes/skills`; the SKILL.md format is
  compatible with the agentskills.io standard.

The skill bodies avoid harness-specific tools. Where a capability differs
(subagents, browser), the prompt says "use your harness's equivalent, or run the
lane serially."

## 10. Reference library

- 57 hunting playbooks, 11 platform chains, 15 method references (including
  `hunt-dispatch`), adapted from
  Claude-BugHunter. Each file has an attribution header and a write-back footer.
- 28 original payload cheatsheets, plus 51 selected PATT lists.
- `hx-hunt` routes by class and fingerprint; `hx-payloads` routes by payload
  family. Load budget: 3 class refs + 1 platform ref per intent.
- Five skills total: `hirox` carries the lifecycle (router, core contract,
  orchestrator, scope, and the 12 phase prompts under `references/phases/`);
  `hx-hunt`, `hx-payloads`, `hx-report`, and `hx-arsenal` carry the reference
  libraries. This keeps the always-on skill-description footprint small.

## 11. Known limitations

- The CLI does not test anything. It records and gates.
- Surface inference is heuristic; override it with a coverage note when wrong.
- The phase gates are mechanical where possible and advisory where judgment is
  required (e.g. P09 severity).
- The workspace is only as private as the machine and the repository settings;
  do not commit it.
- The reference library is technique guidance, not proof. A payload that works
  in a lab may be blocked, patched, or out of scope on the target.
- The workflow assumes a human submits. It will not file reports for you.

## 12. Extension points

- Add a class: update `CLASSES` in `scripts/hx.py` and
  `skills/hirox/references/classes.md`; add a routing row in `hx-hunt`.
- Add a phase: add a `PHASES` entry, a gate function, a prompt under
  `skills/hirox/references/phases/`, and a router row in `hirox/SKILL.md`.
- Add a platform: add a reference under `hx-hunt/references/platform/` and a
  fingerprint row.
- Add a report format: add a template and a section in `hx-report/references/`.
- Replace the blackboard: keep the CLI contract and write a different backend
  (SQLite, a service) behind the same commands.
