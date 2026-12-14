# hiroX

**A phased, evidence-first bug bounty workflow for Claude Code, Codex, and Hermes
Agent.** One skill pack, one file-backed blackboard, one CLI. Built for authorized
security research.

```
recon -> access -> sweep -> closeout -> browser walk / critical hunt
      -> triage -> validate -> verify -> pre-gate -> triage gate -> duplicate check
```

hiroX is not a scanner and not a chat prompt. It is a lifecycle: every step
has a workspace, a ledger, an evidence path, and a gate. A long hunt survives
context compaction because the state is on disk, not in the conversation.

## Why it exists

Most agent bug-bounty workflows fail in the same four places:

1. **State dies with the context.** A finding discussed in chat is lost at the
   next compaction.
2. **Coverage is self-reported.** "I tested IDOR" with no record of what shape,
   identity, or evidence.
3. **Agents fan out without a plan.** Ten workers on ten guesses, ten unrecorded
   dead ends.
4. **Weak findings reach submission.** Missing controls and theoretical chains
   become N/A reports.

hiroX fixes those with a blackboard (goals, constraints, intents, assets,
operations, coverage, findings), a strict scope gate, a worker contract, and a
triage/verification pipeline that kills weak findings before a human submits.

The orchestration model is inspired by Hartex: goals are final results, a planner
emits intents, stateless workers claim one intent and write facts back, and the
graph accumulates. No Hartex code or text is used.

## Install

The skills are portable `SKILL.md` directories. Install into any harness, or use
a plugin marketplace where supported.

### Claude Code (plugin)

```text
/plugin marketplace add h4nt3r2409/hiroX
/plugin install hirox@hirox
```

Or copy install:

```bash
python scripts/install.py --target claude --scope user
```

Skills land in `~/.claude/skills/`. Restart the session or rescan skills.

### Codex

```bash
python scripts/install.py --target codex --scope user
```

Skills land in `~/.agents/skills/`, which Codex scans as a user skill root. For a
repository-scoped install, use `--scope project`; Codex scans
`<repo>/.agents/skills` from the working directory to the repo root.

### Hermes Agent

```bash
python scripts/install.py --target hermes --scope user
```

Skills land in `~/.hermes/skills/`. Hermes indexes them as `/hx-*` slash commands
and loads them through `skill_view`. If your Hermes config uses
`skills.external_dirs`, add another root and install there.

### All three

```bash
python scripts/install.py --target all --scope user
python scripts/install.py --target all --scope user --dry-run
python scripts/install.py --target all --with-refs
```

`--with-refs` fetches PayloadsAllTheThings into
`~/.hirox/refs/payloadsallthethings` (optional; the repo already includes a
selected subset).

Some harnesses run a security scanner over installed skills. A skill pack for
authorized offensive testing can produce a caution/warn verdict because it
contains payload and exploit technique references. Review the finding; the
content is for authorized testing and includes the scope/safety contract. Do not
disable a scanner blindly.

### CLI

The installer writes `hx` (`hx.cmd`/`hx.bat` on Windows) to
`~/.hirox/bin/`. Add that directory to `PATH`. For development:

```bash
python scripts/hx.py --help
./scripts/hx --help        # POSIX
scripts\hx.cmd --help      # Windows
```

## Quickstart

```bash
mkdir acme && cd acme
hx init --name acme --target acme.com --platform hackerone --handle researcher
hx scope add --allow '*.acme.com' --note 'program brief'
hx scope add --deny 'admin.acme.com' --note 'exclusion'
hx scope remove --allow 'acme.com'      # drop the starter rule; syncs SCOPE.md
hx scope check https://app.acme.com

# Then ask the agent for the phase, or load the skill by name:
# hx-recon -> hx-access -> hx-sweep -> hx-closeout -> ...
hx status
hx brief
```

A minimal cycle:

```bash
hx phase start p00
# ... recon work ...
hx phase finish p00

hx phase start p02
hx op add --method GET --url 'https://api.acme.com/v1/users/123' --auth user_a
hx coverage set --class access-control --shape '/v1/users/{id}' \
  --host api.acme.com --identity user_a --verdict tested \
  --evidence raw/responses/idor-a.json
hx finding add --title 'IDOR in the user API allows cross-tenant read' \
  --severity HIGH --class access-control --asset 'https://api.acme.com/v1/users/{id}'
hx report new --finding F-001
hx finding gate F-001
```

## The phases

| Phase | Skill | Purpose | Gate |
|---|---|---|---|
| 0 | `hx-recon` | Lightweight unauthenticated surface map | scope, hosts, operations, handoff |
| 1 | `hx-access` | Accounts and auth state; RICH / PARTIAL / UNAUTH | access mode + account record |
| 2 | `hx-sweep` | 42-class breadth sweep over every operation surface | no class gap; every op has a terminal row |
| 3 | `hx-closeout` | Coverage audit, report lint, resource release, handoff | closeout + report health |
| 4 | `hx-browser-walk` | Serial authenticated browser goal cycle | browser coverage + leads |
| 5 | `hx-critical-hunt` | Critical-impact goal cycle with 3-4 workers | confirmed findings have reports |
| 6 | `hx-triage` | So-What test, prerequisite gate, DIG/CANDIDATE/NA/MERGED | `hx report list --untriaged` empty |
| 7 | `hx-validate-escalate` | Prerequisite-first validation and escalation | every DIG has v2 |
| 8 | `hx-verify-escalate` | Independent re-proof and escalation | no finding left validated |
| 8a | `hx-pre-gate-escalation` | One read-only pre-gate pass | result JSON |
| 9 | `hx-triage-gate` | Final live triager: PASS / NEEDS-EVIDENCE / REJECTED | submission-ready package |
| 10 | `hx-duplicate-check` | Same-program duplicate convergence | duplicate record |

Supporting skills:

- `hirox` — entry router and preflight.
- `hx-core` — workspace, blackboard, CLI, scope, evidence, worker brief, class
  matrix.
- `hx-orchestrator` — plan-execute-record loop, lanes, gates.
- `hx-scope` — standalone scope preflight.
- `hx-hunt` — 57 class playbooks + `hunt-dispatch` + platform attack chains.
- `hx-payloads` — payload cheatsheets + PayloadsAllTheThings router.
- `hx-report` — platform formats, CVSS, evidence hygiene.
- `hx-arsenal` — tools, wordlists, OOB.

## Workspace

```
engagement.json
SCOPE.md
blackboard/
  goals.json          # final results, not steps
  constraints.jsonl   # deny/allow operational rules
  assets.jsonl        # hosts, identities, services, secrets, artifacts
  operations.jsonl    # endpoint catalog (method, shape, auth, surface)
  intents.jsonl       # planner frontier
  coverage.jsonl      # class x shape x identity verdicts
  findings.jsonl      # finding records and status
  events.jsonl        # append-only audit trail
raw/                  # recon, JS, responses, API specs, browser, evidence
hunt/                 # phase logs, coverage matrix, closeout, handoffs
reports/              # REPORT-*.md, NA-DISPROVED/
dig/<SEVERITY>-<slug>/v1, v2, ...
sensitive/            # accounts and tokens; never committed
```

`hx init` writes a `.gitignore` that excludes target data. The workspace is
private by design.

## The contract

- **Scope first.** `hx scope check` before every new host. Deny wins;
  default-deny. Discovery never expands scope.
- **Write it down.** New host/endpoint/test/finding -> a `hx` command. Chat is not
  memory.
- **Evidence is a path.** Real request/response, genuine screenshot, control
  case, redacted secrets.
- **Non-destructive.** No deletion, lockout, DoS, spam, bulk collection, or
  irreversible change. Researcher-owned accounts; at most three non-owned objects
  for a boundary proof; restore state.
- **Impact, not missing controls.** A 200 is not a finding. A missing header is
  not a finding. The So-What test and the 7-Question Gate decide.
- **Blocked is not negative.** A missing capability is recorded as `blocked`,
  never as `tested`.

## Hunting and payload references

- `skills/hx-hunt/references/hunting/` — 57 adapted playbooks: IDOR, XSS, SSRF,
  SQLi, SSTI, XXE, deserialization, upload, OAuth, SAML, JWT, cache, smuggling,
  race, GraphQL, gRPC, Kubernetes, CI/CD, mobile, Web3, and more.
- `skills/hx-hunt/references/platform/` — Okta, M365/Entra, SSL-VPN, vCenter,
  cloud IAM, supply chain, APK, iOS, smart contracts.
- `skills/hx-payloads/references/cheatsheets/` — original high-signal payload
  cheat sheets.
- `skills/hx-payloads/references/patt/` — selected PayloadsAllTheThings lists,
  attributed.
- Fetch the full PATT corpus:

  ```bash
  python skills/hx-payloads/scripts/fetch-patt.py
  ```

## Safety and authorization

Use only against systems you own or are explicitly authorized to test. Read the
program brief, stay inside scope, follow the program's rules, and report through
its responsible disclosure channel. Do not submit automatically. Do not collect
or retain real user data. Do not use this to attack, harass, or gain unauthorized
access.

The prompts include a human review gate before state-changing or externally
hosted actions; keep it unless your engagement explicitly sets a narrower rule.

## Changelog

See [CHANGELOG.md](CHANGELOG.md) for the review remediation (scope boundaries,
locking, multi-surface coverage, triage queue, installer).

## Development

```bash
python -m unittest discover -s tests -v
python scripts/hx.py selftest
python scripts/install.py --target all --dry-run
```

Layout:

```
skills/                 # 20 SKILL.md packages
scripts/hx.py           # blackboard CLI (stdlib only)
scripts/install.py      # multi-harness installer
scripts/vendor_refs.py  # maintenance: re-vendor reference content
commands/               # Claude Code slash commands
tests/                  # unittest
```

## License and attribution

hiroX code and original text: MIT. See `LICENSE`.

- Phase/workspace structure inspired by
  [mdpsec/bug-bounty-hunting-prompts](https://github.com/mdpsec/bug-bounty-hunting-prompts)
  (MIT).
- Hunting technique content adapted from
  [elementalsouls/Claude-BugHunter](https://github.com/elementalsouls/Claude-BugHunter)
  (code MIT, content CC BY 4.0).
- Payload lists from
  [swisskyrepo/PayloadsAllTheThings](https://github.com/swisskyrepo/PayloadsAllTheThings)
  (MIT).
- Orchestration ideas inspired by [Hartex](https://github.com/h4nt3r2409/hartex)
  (AGPL-3.0; no code or text copied).

See `THIRD_PARTY_NOTICES.md` for the exact attribution and changes.
