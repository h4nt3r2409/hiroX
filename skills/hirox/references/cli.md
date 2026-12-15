# `hx` command reference

`hx` is a stdlib-only Python CLI shipped with hiroX. It never makes network
requests and never reads the contents of `sensitive/`.

Global flags: `--workspace PATH`, `--json`. Workspace resolution order:
explicit `--workspace`, then the current directory or nearest ancestor that
contains `engagement.json`, then `$HX_WORKSPACE`, then the current directory.
So `hx` works from inside a workspace subdirectory (`dig/<SEVERITY>-<slug>/vN/`,
`raw/`, `hunt/`, `reports/`). `hx init` is the exception: it targets
`--workspace` or the current directory directly and never walks up, so it cannot
overwrite an enclosing engagement.
Exit codes: `0` ok, `2` scope denied, `3` gate failed, `4` validation/state
error, `5` usage.

## Workspace

```bash
hx workspaces
hx workspaces --prune
hx init --workspace ~/hunts/acme --name acme --target acme.com --platform hackerone --handle researcher
hx init --workspace ~/hunts/acme --name acme --target acme.com --scope-file scope.txt --force
hx status
hx brief
hx next
hx validate
hx export --format json
```

`init` creates the workspace directory (if needed), the directory tree,
`.gitignore`, `SCOPE.md`, empty ledgers, and one allow rule for the target host
(a URL target is normalized to its host), and registers the workspace in
`~/.hirox/workspaces.json` (override with `$HX_HOME`). Without `--force`,
`init` refuses to initialize directly inside `$HOME` or an existing git
repository so target data cannot spill into a code repo. Replace the starter
allow rule with the real program scope before testing. `hx workspaces` lists
all registered engagements with live phase/access state; `--prune` removes
entries whose directory no longer exists.

## Scope

```bash
hx scope add --allow '*.acme.com' --note 'program brief'
hx scope add --deny 'admin.acme.com' --note 'excluded'
hx scope remove --allow '*.acme.com'   # also rewrites SCOPE.md
hx scope list
hx scope check https://api.acme.com/v1/users
hx scope check api.acme.com --json
```

Patterns: exact host, `*.apex` (subdomains only), glob, CIDR, `regex:...`,
`!pattern` (negation), and a URL prefix.

A URL-prefix rule is path-scoped: scheme, host, and effective port must match
exactly, and the target path must equal the rule path or sit beneath it after
normalization. `https://acme.com` does **not** authorize
`https://acme.com.evil.com`, `http://acme.com`, or `https://acme.com:8443`, and
`https://app.acme.com/app` does **not** authorize `.../app-admin`, `.../app/../admin`,
or encoded forms such as `.../app/%2e%2e/admin`, `.../app/..%2fadmin`, and
`.../app/..;/admin`. Matched paths are checked conservatively: `;`, backslashes,
encoded separators, and `..` segments are denied.

Deny wins. No allow rule match means exit 2. `scope add` and `scope remove`
rewrite `SCOPE.md` from `engagement.json`, so the two never drift; do not
hand-edit either.

## Access mode

```bash
hx access set --mode RICH|PARTIAL|UNAUTH
hx access show
```

`phase finish p01` also parses `hunt/phase-01-access.md` and syncs the mode.

## Phases

```bash
hx phase start p00
hx phase finish p00
hx phase gate p02
hx phase status
hx phase finish p02 --force   # records forced: true; fixes nothing
```

`phase finish` runs the phase gate. Read the failure list; it is the work queue.

## Goals and constraints

```bash
hx goal add "Find cross-tenant read access in the document API" --class access-control
hx goal list
hx goal close G-001 --evidence raw/responses/doc-b.json
hx goal block G-001 --reason "No second tenant available"

hx constraint add --type deny --text "No brute force against login" --source "program brief"
hx constraint add --type allow --text "Only acme.com and *.acme.com" --source "scope"
hx constraint list
```

## Intents

```bash
hx intent add --title "Test IDOR on GET /v1/users/{id} with user_a" \
  --goal G-001 --lane hunt --class access-control \
  --target https://api.acme.com/v1/users/123 \
  --dedupe-key 'access-control:/v1/users/{id}:user_a' --risk high
hx intent list --state proposed
hx intent next --n 5
hx intent claim I-001 --owner worker-1
hx intent done I-001 --result "403 for non-owner; no finding" \
  --evidence raw/responses/idor-user-a.json
hx intent block I-001 --reason "OOB listener unavailable"
hx intent drop I-001 --reason "Superseded by I-004"
```

## Assets and operations

```bash
hx asset add --kind host --value api.acme.com --source recon --meta '{"tech":"nginx"}'
hx asset add --kind identity --value user_a --source access
hx asset list --kind host

hx op add --method GET --url 'https://api.acme.com/v1/users/123' \
  --auth user_a --status 200 --source browser
hx op add --method GET --url 'https://acme.com/' --surface host
hx op shape 'https://api.acme.com/v1/users/123'   # -> /v1/users/{id}
hx op list --host api.acme.com
hx op list --untested access-control
hx op exclude --shape '/health' --reason 'static health check, no security surface'
```

An operation has one or more **surfaces**. The CLI infers them from the URL
(`/v1/documents/123` is `api` + `upload`; `/v1/orders/456` is `api` + `payment`;
`/graphql` is `graphql` + `api`). Pass `--surface` (comma-separated) to override
when inference is wrong, for example `--surface host` for an apex page.

On Git Bash, a bare `--shape /v1/users/{id}` is rewritten to a Windows path.
Quote it as `--shape 'v1/users/{id}'` or set `MSYS_NO_PATHCONV=1`. The CLI
repairs the unmistakable `C:/Program Files/Git/...` artifact, but do not rely on
it.

## Coverage

```bash
hx coverage set --class access-control --shape '/v1/users/{id}' \
  --host api.example.com --identity user_a --verdict tested \
  --evidence raw/responses/2026-01-01-idor-user-a.json \
  --note "A cannot read B; 403 by owner check"
hx coverage set --class xss --shape '/search' --host app.example.com \
  --identity unauth --verdict not_applicable \
  --note "JSON-only response, no HTML sink"
hx coverage list --class access-control
hx coverage gaps
hx coverage matrix --out hunt/phase-02-coverage.md
hx coverage matrix --limit 0 --out hunt/phase-02-coverage.md   # no truncation
```

Verdicts are `tested`, `blocked`, `not_applicable`, and `partial`. `partial`
records unfinished work and does **not** close the cell: the gap and the phase
gate still count it as untested. The matrix shows every operation by default;
`--limit N` truncates with a visible note.

`coverage set` requires `--host` (or a matching operation) and refuses a target
that fails the scope gate (exit 2); it never records an unchecked row. The scope
check is exact about scheme: an `http://` rule does not authorize `https://`
coverage. `--shape global` is the one host-free form, for a target-wide
`not_applicable` row.

Class keys and aliases are in `classes.md`. `idor` is accepted and normalized to
`access-control`; `path-traversal` to `lfi`; `request-smuggling` to `smuggling`.

Pass `--host` whenever a shape exists on more than one host; coverage is matched
per host and shape. If `--host` is omitted, the CLI infers it from the first
operation with that shape, which is wrong on a multi-host target.

## Findings and reports

```bash
hx finding add --title "Cross-tenant document read via id swap" \
  --severity HIGH --class access-control \
  --asset 'https://api.acme.com/v1/documents/{id}' \
  --evidence raw/responses/doc-b.json
hx finding list
hx report new --finding F-001
hx report new --title "..." --severity HIGH --class xss --asset https://...
hx report lint reports/REPORT-01.md
hx finding triage F-001 --decision DIG --severity HIGH \
  --reason "Concrete cross-tenant read demonstrated with owned accounts"
hx finding triage F-002 --decision CANDIDATE --severity MEDIUM \
  --reason "Primitive proven; victim id acquisition unresolved" \
  --primitive-proven "A reads B's document given its UUID" \
  --prerequisite "Attacker-visible source for victim document UUID" \
  --p07-tests "list, search, share UI, public profile, GraphQL node(id:)" \
  --disproof-stop "All listed sources fail" --validation-constraint NONE
hx report list --untriaged                # the p06 triage queue
hx finding status F-001 --status validated
hx finding status F-001 --status needs_evidence   # P09/P08 gap: route back to p07/p08
hx finding update F-001 --severity HIGH   # after a corrected gate assessment
hx finding gate F-001
hx finding path F-001
```

Finding statuses: `candidate`, `dig`, `validated`, `verified`, `needs_evidence`,
`passed`, `rejected`, `duplicate`. `needs_evidence` records a proof gap; the p09
gate fails while any finding is `needs_evidence` or its `P09-TRIAGE-GATE.md`
decision is `NEEDS-EVIDENCE`, and `hx next` routes it back to the evidence gap.

`finding triage` rewrites the `<!-- TRIAGE -->` block, creates
`dig/<SEVERITY>-<slug>/v1/report.md` for DIG/CANDIDATE, moves NA reports to
`reports/NA-DISPROVED/`, and prefixes MERGED reports.

`finding gate` is mechanical: report lint + triage + severity floor + dig folder.
It then prints the 7 questions. It does not judge the answers; the P09 prompt and
the researcher do.

## Validation and export

```bash
hx validate          # JSON integrity, duplicate ids, dangling paths, lint
hx export --format md
hx export --format json
hx selftest
```

## Common failure messages

| Message | Meaning | Fix |
|---|---|---|
| `not a hiroX workspace` | no `engagement.json` in cwd or ancestors | `hx init --workspace <dir>`, or check `hx workspaces` |
| `scope file not found` | bad `--scope-file` path | use an absolute path or place it in the workspace |
| `unknown class` | class key not in the matrix | use a key or alias from `classes.md` |
| `phase ... gate FAIL` | missing artifacts | read the list, finish them, re-run |
| `report ... FAIL` | lint issue | fix headings/placeholders/evidence paths |
| `dedupe: an open intent already has key` | duplicate work | update the existing intent instead |
