# Phase 0: Lightweight surface map

## Purpose

Build the minimum unauthenticated map that Phase 1 (access) and Phase 2 (sweep)
need. This is reconnaissance: do not hunt vulnerabilities, validate secrets, run
nuclei, fuzz wordlists, or write reports. A small accurate map beats an
exhaustive wildcard inventory.

## Boundaries

- Authorized, in-scope assets only. `hx scope check` before every new host.
- No state-changing requests.
- No vulnerability claims. A suspicious response is a candidate for Phase 2, not
  a finding.
- No `reports/` or `dig/` writes.
- Record what you could not do as `blocked`, not as `tested`.

> **Shell portability.** The snippets below assume bash (WSL, Git Bash, or a
> POSIX host). On Windows PowerShell, translate them with the `hx` equivalents
> where one exists (`hx status`, `hx brief`), and keep the same file names under
> `raw/` if you script the rest in PowerShell or Python.

## 1. Initialize and stamp the phase

Run `hx workspaces` first so you do not create a duplicate workspace for an
existing engagement. If none exists, create a dedicated directory for this
engagement under `~/hunts/<slug>` (or `$HX_HUNTS_DIR/<slug>`, or a
user-specified path; never directly inside `$HOME`, an existing git repo, or a
shared parent folder). `hx init --workspace` creates the folder automatically:

```bash
hx init --workspace '~/hunts/<slug>' --name '<slug>' --target '<target>' \
  --platform '<platform>' --handle '<handle>'
```

Use `--workspace <abs-path>` (or `cd` into the workspace folder if your shell
persists working directory) for every command below. Then:

```bash
hx phase start p00
hx scope list
hx scope check '<target>'
```

Write the phase log as you go, not at the end. A map that exists only in the
conversation is lost at the next compaction.

## 2. Bounded host map

The target is either an exact host (`app.example.com`) or a wildcard
(`*.example.com`). The program brief decides; do not infer a wildcard from a
discovered subdomain.

### Exact target

```bash
printf '%s\n' '<target>' > raw/subdomains-all.txt
printf '%s\n' '<target>' > raw/probe-hosts.txt
```

### Wildcard target

Use the runner's prepared inventory when one exists. Otherwise:

```bash
command -v subfinder >/dev/null && \
  timeout 120 subfinder -d '<apex>' -silent > raw/subdomains-all.txt || true
```

Prioritize the hosts that can carry the application (cap the probe list at 200):

```bash
awk 'BEGIN{IGNORECASE=1}
  $0 ~ /(^|\.)(app|api|auth|account|accounts|id|login|portal|dashboard|console|admin|www)\./ {print "1 " $0; next}
  {print "2 " $0}' raw/subdomains-all.txt \
  | sort -k1,1 -k2,2 -u | head -200 | awk '{print $2}' > raw/probe-hosts.txt
```

Do not run amass, naabu, gau, dnsx, nuclei, GitHub scanning, default-credential
checks, or broad wordlist fuzzing in this phase.

## 3. Probe live hosts

Use `httpx` when available; otherwise a bounded curl loop. Record status, title,
tech, and content length. Follow redirects so identity-provider and CDN signals
are visible.

```bash
HTTPX=$(command -v httpx || true)
if [ -n "$HTTPX" ]; then
  timeout 180 "$HTTPX" -l raw/probe-hosts.txt -silent \
    -H 'User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/154.0.0.0 Safari/537.36' \
    -status-code -title -tech-detect -content-length -follow-redirects \
    -o raw/live-hosts-context.txt || true
else
  : > raw/live-hosts-context.txt
  while read -r host; do
    [ -z "$host" ] && continue
    code=$(curl -skL -m 12 -o /dev/null -w '%{http_code} %{size_download}' "https://$host" || true)
    printf '%s %s\n' "$code" "$host" >> raw/live-hosts-context.txt
  done < raw/probe-hosts.txt
fi
```

From the context file, build the operational host list. Prefer hosts that
redirect to the application or serve a real page over hosts that return a CDN
error or a parked page.

```bash
awk '{u=$1; h=u; sub(/^https?:\/\//,"",h); sub(/\/.*/,"",h); sub(/:[0-9]+$/,"",h);
  p=(tolower(h) ~ /(^|\.)(app|api|auth|account|accounts|id|login|portal|dashboard|console|admin|www)(\.|$)/)?1:2;
  print p,u,h}' raw/live-hosts-context.txt \
  | sort -k1,1 -k3,3 -u | head -10 | awk '{print $2}' > raw/live-hosts.txt
awk '{h=$1; sub(/^https?:\/\//,"",h); sub(/\/.*/,"",h); sub(/:[0-9]+$/,"",h); print tolower(h)}' \
  raw/live-hosts.txt | sort -u > raw/scope-hosts.txt
printf '%s\n' '<target>' | cat - raw/scope-hosts.txt | sort -u > raw/scope-hosts.tmp
mv raw/scope-hosts.tmp raw/scope-hosts.txt
```

Every host in `raw/scope-hosts.txt` must pass the scope gate:

```bash
while read -r host; do
  hx scope check "$host" || echo "OUT OF SCOPE: $host" >> hunt/phase-00-recon.md
done < raw/scope-hosts.txt
```

If a host is out of scope, remove it from the operational list. Do not test it
"to see."

## 4. Shallow route map

Visit 3-6 routes per live host, prioritizing the application root, signup, login,
reset, account, and API entry point. Use a browser or a plain HTTP client. This
is route discovery, not vulnerability testing.

For each observed request, record it in the catalog and in a flat file the JS
step can read:

```bash
hx op add --method GET --url 'https://app.example.com/login' \
  --auth unauth --status 200 --source shallow-map
hx asset add --kind host --value app.example.com --source probe \
  --meta '{"tech":"nextjs","role":"app"}'
printf 'GET %s\n' 'https://app.example.com/login' >> raw/recon-endpoints.txt
```

The flat file format is `METHOD URL`, one request per line. The JS inventory
step reads the second column.

Also capture:

- redirects and their `Location` targets;
- form actions and methods;
- XHR/fetch/WebSocket URLs;
- visible links to other paths or sibling hosts;
- signup/login/reset/account/API entry points;
- `Set-Cookie` names (not values), security headers, and obvious framework
  markers (`__NEXT_DATA__`, `laravel_session`, `VIEWSTATE`, `/actuator`).

Write the route summary to `raw/recon-routes.txt` and the endpoint list to
`blackboard/operations.jsonl` via `hx op add`. Do not explore every menu.

## 5. Functional siblings

From the route map, identify first-party hosts the application directly uses for
signup, login, account management, application UI, API, or billing. Add only
evidence-backed siblings:

```
host<TAB>role<TAB>flow evidence
api.example.com<TAB>api<TAB>XHR from app.example.com/settings (2026-01-01)
```

Write `raw/functional-sibling-hosts.tsv`, then merge the first column into
`raw/scope-hosts.txt` and re-check scope. Ignore analytics, captcha, CDN,
payment, support SaaS, and identity providers. An explicit program exclusion
overrides.

## 6. Minimal JS inventory

Download at most 20 in-scope JavaScript files observed in the shallow flow. Do
not run source-map expansion or secret validation.

```bash
awk '$2 ~ /^https?:\/\// && $2 ~ /\.m?js([?#]|$)/ {print $2}' \
  raw/recon-endpoints.txt 2>/dev/null | sort -u | head -20 > raw/js-urls.txt
while read -r url; do
  [ -z "$url" ] && continue
  name=$(printf '%s' "$url" | sha256sum | cut -c1-16)
  curl -fsSL --max-time 20 \
    -A 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36' \
    "$url" -o "raw/js/$name.js" || true
done < raw/js-urls.txt
strings -n 8 raw/js/*.js 2>/dev/null \
  | grep -Ei '(https?://|wss?://|/api/|/graphql|login|sign.?up|register|forgot|reset|oauth|saml|sso|upload|billing|subscription|tenant|role)' \
  | head -1000 > raw/js-analysis.txt || true
grep -Ei '(login|sign.?in|sign.?up|register|forgot|reset|oauth|saml|sso)' \
  raw/js-analysis.txt 2>/dev/null | sort -u > raw/auth-endpoints.txt || true
```

Extract only auth, API, GraphQL, WebSocket, upload, billing, role, and route
hints. Add concrete endpoints to `hx op add` with `--source js`. Do not turn a
string in a bundle into a finding.

## 7. Optional API contract import

If an OpenAPI, Swagger, or Postman contract is already visible in a page link or
a JS URL, save it under `raw/api-specs/` and add its operations to the catalog.
Fetch at most three exact, in-scope contract URLs with a 10 MiB cap and a
20-second timeout. Do not guess or enumerate documentation paths.

An API contract is a discovery source, not proof that an endpoint exists or is
vulnerable. A contract never expands scope.

## 8. Handoff

Write `hunt/phase-00-recon.md`:

```markdown
# Recon handoff — <target>

## Status
COMPLETE | PARTIAL (reason)

## Surface
- Apex / wildcard:
- Scope hosts: <count> (raw/scope-hosts.txt)
- Functional siblings: <count> (raw/functional-sibling-hosts.tsv)
- Live hosts: <count>
- Observed operations: <count> (blackboard/operations.jsonl)

## Application map
| Host | Role | Tech | Auth entry | API style | Notes |
|---|---|---|---|---|---|

## Candidate surfaces for Phase 2
- <host/path>: <why it is interesting>
- ...

## Auth hints
- Login/signup/reset paths:
- OAuth/SAML/SSO providers:
- MFA/CAPTCHA/anti-bot signals:

## JS/API findings (hypotheses, not findings)
- ...

## Gaps and blocks
- <host>: timed out / out of scope / no response
- <capability>: missing (browser, OOB, account)

## Next
Phase 1 access. Prioritize: <hosts/paths>.
```

## 9. Finish

```bash
hx phase finish p00
```

Do not render `hunt/phase-02-coverage.md` in Phase 0. It is produced and
re-rendered in Phase 2 (`hx coverage matrix --out hunt/phase-02-coverage.md`),
and the Phase 2 gate rejects a matrix older than the coverage ledger.

If the gate fails, fix the listed artifacts. Do not force it unless the missing
item is a documented block; a forced finish must say what was skipped.

## Rules and common mistakes

- Do not enumerate a wildcard when the target is an exact host.
- Do not treat a 200 from an SPA shell as a real route. Capture a baseline for a
  bogus path and compare body hashes before calling a route "found."
- Do not turn a JS string into an endpoint without a request that confirms it.
- Do not include third-party services in `scope-hosts.txt`.
- Do not write findings. A leak-shaped string is a Phase 2 candidate.
- Do not skip the handoff. The next phase reads it, not your chat.
