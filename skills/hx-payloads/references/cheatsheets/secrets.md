<!-- Original hiroX cheatsheet. Sources: PayloadsAllTheThings (MIT), Claude-BugHunter (CC BY 4.0). Payload strings preserved; prose original. -->
# Secrets payload cheatsheet

## When to use
Use this when the app ships build output or developer artifacts to the public web: JS bundles with source maps, exposed `.git` or `.svn`, `.env` and config files, Swagger/OpenAPI documents, package manifests, build-info endpoints, or `.DS_Store`. The signal is a 200 with source, config, or specification content, or a `sourceMappingURL` line in a bundle. Confirm the secret's scope before calling it a finding.

## Contexts and signals
| Context | Try | Proves |
|---|---|---|
| Source maps | Find `sourceMappingURL`, fetch the `.map`, read `sourcesContent` | Original source with keys, internal hosts, or auth logic |
| Version control | `/.git/HEAD`, `/.git/config`, `/.svn/entries` | `git-dumper` reconstructs history containing secrets |
| Environment and config | `/.env`, `.env.production`, `config.json`, `web.config`, `Dockerfile` | Plaintext credentials or connection strings |
| API specifications | `/swagger.json`, `/openapi.json`, `/api-docs`, `/v2/api-docs` | Undocumented internal routes and auth schemes |
| Build metadata | `/build-info.json`, `/asset-manifest.json`, `/actuator/info`, `package.json` | Commit hash, versions, bundle paths for further discovery |
| Directory sludge | `/.DS_Store`, `/.gitignore`, backup and editor files | File and directory names not linked in the UI |

## Canary
- Tag the test in your evidence, not in the secret: name captures `hxk7q2x9-<path>` and reference a fingerprint such as the first and last four characters of the key, never the full value.
- Validate a key with the smallest read-only provider call that names the account (for example `curl https://api.telegram.org/bot<TOKEN>/getMe`). The returned account handle is the canary that the key is live and belongs to the target.

## Minimal payloads
```
/.env
/.env.production
/.env.local
/.git/HEAD
/.git/config
/swagger.json
/openapi.json
/api-docs
/api/v2/swagger.json
/build-info.json
/asset-manifest.json
/.DS_Store
```
```
<!-- end of bundle -->
//# sourceMappingURL=main.abc123.js.map
```
```
AKIA[0-9A-Z]{16}
ghp_[A-Za-z0-9]{36}
xox[baprs]-[A-Za-z0-9-]+
AIza[0-9A-Za-z_-]{35}
sk_live_[0-9A-Za-z]+
-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----
```
```bash
for p in /.env /.git/HEAD /swagger.json /openapi.json; do
  curl -s -o /dev/null -w "%{http_code} $p\n" "https://target.example$p"
done
```
## Encoding and bypasses
- Bundle names are content-hashed: resolve the current hash from the live HTML on every test, never reuse an old URL.
- A `.map` 404 after a deploy is not remediation; fetch the new bundle and retry the new map name.
- Config variants: `.ENV`, `.env.bak`, `.env~`, `config.json.bak`, `settings.py.orig`, `.git/config`.
- Swagger variants: `/swagger-resources`, `/v3/api-docs`, `/q/openapi`, `/api/swagger.yaml`.
- VCS denial: a 403 on `/.git/` can still permit `/.git/HEAD`; try file paths before giving up.
- Soft 404s: compare a random path against the candidate and require a real content-type and structure.

## Confirmation
For a secret, the proof is a provider-side read that identifies the target account or resource while staying within scope, with the key redacted in evidence. For a source map, show the reconstructed source contains an internal endpoint, credential, or auth detail that is not public elsewhere. For `.git`, a clone and a history grep that surfaces a secret is the proof. Controls: a random path must return the soft-404 baseline, and the same provider call with an invalid key must fail.

## False positives and traps
- SPA or CDN soft 404: every unknown path returns the index HTML with status 200.
- Placeholder, revoked, or intentionally public keys, such as browser Firebase API keys.
- Source maps whose `sourcesContent` is empty or contains only third-party libraries.
- Swagger that documents only the public API already visible in the UI.
- Secrets already public and rotated, or excluded by the program's rules.
- `robots.txt` or `security.txt` alone, which is informational.

## Write-back
```bash
hx coverage set --class <class> --shape '<shape>' --identity <identity> \
  --verdict tested|blocked|not_applicable|partial --evidence '<path>' --note '<what died>'
```
New endpoint: `hx op add --method <M> --url '<URL>' --auth <identity>`. Confirmed Medium or above: `hx finding add --title ... --severity ... --class ... --asset ...` and `hx report new --finding <F-ID>`.
