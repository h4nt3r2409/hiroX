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

Skills land in `~/.hermes/skills/`. Hermes indexes them as `/hirox`, `/hx-hunt`,
`/hx-payloads`, `/hx-report`, and `/hx-arsenal` slash commands and loads them
through `skill_view`. If your Hermes config uses
`skills.external_dirs`, add another root and install there.

### All three

```bash
python scripts/install.py --target all --scope user
python scripts/install.py --target all --scope user --dry-run
python scripts/install.py --target all --with-refs
```

### Upgrading from the 20-skill layout

If you installed an earlier copy that had separate `hx-recon` … `hx-duplicate-check`
skills, re-run the installer. It removes those 15 retired folders from the
skills directory (only when they are hiroX's own packages) and installs the
current five. To do it by hand, delete `hx-core`, `hx-orchestrator`, `hx-scope`,
`hx-recon`, `hx-access`, `hx-sweep`, `hx-closeout`, `hx-browser-walk`,
`hx-critical-hunt`, `hx-triage`, `hx-validate-escalate`, `hx-verify-escalate`,
`hx-pre-gate-escalation`, `hx-triage-gate`, and `hx-duplicate-check` from
`~/.claude/skills`, `~/.agents/skills`, or `~/.hermes/skills`.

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
hx workspaces                            # see existing engagements on this machine
hx init --workspace ~/hunts/acme --name acme --target acme.com \
  --platform hackerone --handle researcher
hx --workspace ~/hunts/acme scope add --allow '*.acme.com' --note 'program brief'
hx --workspace ~/hunts/acme scope add --deny 'admin.acme.com' --note 'exclusion'
hx --workspace ~/hunts/acme scope check https://app.acme.com

# Then load the hirox skill and follow the phase router:
# p00 recon -> p01 access -> p02 sweep -> p03 closeout -> ...
hx --workspace ~/hunts/acme status
hx --workspace ~/hunts/acme brief
```

Every engagement lives in its own dedicated directory (never `$HOME` or an
existing code repo). If you `cd` into the workspace, plain `hx status` finds it
from there or any subdirectory; pass `--workspace` explicitly when switching
between programs in one session.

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

The whole lifecycle lives in one skill, `hirox`, with one prompt per phase under
`skills/hirox/references/phases/`.

| Phase | Prompt | Purpose | Gate |
|---|---|---|---|
| 0 | `phase-00-recon.md` | Lightweight unauthenticated surface map | scope, hosts, operations, handoff |
| 1 | `phase-01-access.md` | Accounts and auth state; RICH / PARTIAL / UNAUTH | access mode + account record |
| 2 | `phase-02-sweep.md` | 42-class breadth sweep over every operation surface | no class gap; every op has a terminal row |
| 3 | `phase-03-closeout.md` | Coverage audit, report lint, resource release, handoff | closeout + report health |
| 4 | `phase-04-browser-walk.md` | Serial authenticated browser goal cycle | browser coverage + leads |
| 5 | `phase-05-critical-hunt.md` | Critical-impact goal cycle with 3-4 workers | confirmed findings have reports |
| 6 | `phase-06-triage.md` | So-What test, prerequisite gate, DIG/CANDIDATE/NA/MERGED | `hx report list --untriaged` empty |
| 7 | `phase-07-validate-escalate.md` | Prerequisite-first validation and escalation | every DIG has v2 |
| 8 | `phase-08-verify-escalate.md` | Independent re-proof and escalation | no finding left validated |
| 8a | `phase-08a-pre-gate.md` | One read-only pre-gate pass | result JSON |
| 9 | `phase-09-triage-gate.md` | Final live triager: PASS / NEEDS-EVIDENCE / REJECTED | submission-ready package |
| 10 | `phase-10-duplicate-check.md` | Same-program duplicate convergence | duplicate record |

The five skills:

- `hirox` — entry router and preflight, the core contract (workspace, blackboard,
  CLI, scope, evidence, worker brief, 42-class matrix), the orchestrator loop and
  gates, and every phase prompt.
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
skills/                 # 5 SKILL.md packages (hirox is the lifecycle)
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
