# Payload index

Paths are relative to this skill's `references/` directory unless marked PATT.
`PATT` means `$HX_PATT_ROOT`, default
`~/.hirox/refs/payloadsallthethings`.

| Class | Cheatsheet | PATT file | Hunting ref |
|---|---|---|---|
| xss | `cheatsheets/xss.md` | `patt/xss.md` | `hunt-xss` |
| sqli | `cheatsheets/sqli.md` | `patt/sqli.md` | `hunt-sqli` |
| ssrf | `cheatsheets/ssrf.md` | `patt/ssrf.md` | `hunt-ssrf` |
| ssti | `cheatsheets/ssti.md` | `patt/ssti.md` | `hunt-ssti` |
| lfi / path traversal | `cheatsheets/lfi.md` | `patt/lfi.md`, `patt/path-traversal.md` | `hunt-lfi` |
| command injection | `cheatsheets/command-injection.md` | `patt/command-injection.md` | `hunt-rce` |
| xxe | `cheatsheets/xxe.md` | `patt/xxe.md` | `hunt-xxe` |
| open redirect | `cheatsheets/open-redirect.md` | `patt/open-redirect.md` | `hunt-open-redirect` |
| jwt | `cheatsheets/jwt.md` | `patt/jwt.md` | `hunt-jwt-crypto` |
| deserialization | `cheatsheets/deserialization.md` | `patt/deserialization.md` | `hunt-deserialization` |
| file upload | `cheatsheets/file-upload.md` | `patt/file-upload.md` | `hunt-file-upload` |
| nosqli | `cheatsheets/nosqli.md` | `patt/nosqli.md` | `hunt-nosqli` |
| graphql | `cheatsheets/graphql.md` | `patt/graphql.md` | `hunt-graphql` |
| ldap / xpath | `cheatsheets/ldap.md` | `patt/ldap.md`, `patt/xpath.md` | `hunt-ldap` |
| crlf | `cheatsheets/crlf.md` | `patt/crlf.md` | `hunt-misc` |
| cache | `cheatsheets/cache.md` | `patt/cache-deception.md` | `hunt-cache-poison` |
| smuggling | `cheatsheets/smuggling.md` | `patt/request-smuggling.md` | `hunt-http-smuggling` |
| business logic | `cheatsheets/business-logic.md` | `patt/business-logic.md` | `hunt-business-logic` |
| race | `cheatsheets/race.md` | `patt/race-condition.md` | `hunt-race-condition` |
| cors | `cheatsheets/cors.md` | `patt/cors.md` | `hunt-cors` |
| csrf | `cheatsheets/csrf.md` | `patt/csrf.md` | `hunt-csrf` |
| clickjacking | `cheatsheets/clickjacking.md` | `patt/clickjacking.md` | `hunt-clickjacking` |
| ato | `cheatsheets/auth.md` | `patt/account-takeover.md` | `hunt-ato` |
| oauth | `cheatsheets/auth.md` | `patt/oauth.md` | `hunt-oauth` |
| saml | `cheatsheets/auth.md` | `patt/saml.md` | `hunt-saml` |
| auth bypass | `cheatsheets/auth.md` | `patt/type-juggling.md`, `patt/jwt.md` | `hunt-auth-bypass` |
| mass assignment | `cheatsheets/api.md` | `patt/mass-assignment.md` | `hunt-api-misconfig` |
| api misconfig | `cheatsheets/api.md` | `patt/http-parameter-pollution.md`, `patt/hidden-parameters.md` | `hunt-api-misconfig` |
| idor | `cheatsheets/api.md` | `patt/idor.md` | `hunt-idor` |
| secret leak | `cheatsheets/secrets.md` | `patt/api-key-leaks.md`, `patt/source-leak.md` | `hunt-source-leak` |
| dom | `cheatsheets/xss.md` | `patt/dom-clobbering.md` | `hunt-dom` |
| websocket | `cheatsheets/api.md` | `patt/websocket.md` | `hunt-websocket` |
| infra | `cheatsheets/infra.md` | `patt/virtual-hosts.md`, `patt/reverse-proxy.md` | `hunt-cloud-misconfig` |
| redos | `cheatsheets/infra.md` | `patt/redos.md` | `hunt-misc` |
| zip slip | `cheatsheets/lfi.md` | `patt/zip-slip.md` | `hunt-file-upload` |
| client-side path traversal | `cheatsheets/lfi.md` | `patt/client-side-path-traversal.md` | `hunt-dom` |
| hidden parameters | `cheatsheets/api.md` | `patt/hidden-parameters.md` | `hunt-api-misconfig` |
| insecure randomness | `cheatsheets/auth.md` | `patt/insecure-randomness.md` | `hunt-auth-bypass` |
| dependency confusion | `cheatsheets/infra.md` | `patt/dependency-confusion.md` | `hunt-cicd` |
| csv injection | `cheatsheets/infra.md` | `patt/csv-injection.md` | `hunt-misc` |
| xslt | `cheatsheets/xxe.md` | `patt/xslt.md` | `hunt-xxe` |
| orm leak | `cheatsheets/sqli.md` | `patt/orm-leak.md` | `hunt-sqli` |
| dns rebinding | `cheatsheets/ssrf.md` | `patt/dns-rebinding.md` | `hunt-ssrf` |
| encoding | `cheatsheets/xss.md` | `patt/encoding.md` | `hunt-dom` |
| tabnabbing | `cheatsheets/misc.md` | `patt/tabnabbing.md` | `hunt-misc` |
| brute force | `cheatsheets/auth.md` | `patt/brute-force.md` | `hunt-brute-force` |
| prototype pollution | `cheatsheets/api.md` | `patt/prototype-pollution.md` | `hunt-nodejs` |
| llm prompt injection | `cheatsheets/llm.md` | (PATT: Prompt Injection) | `hunt-llm-ai` |

## How to use a PATT file

1. Read the table of contents and the section that matches the context.
2. Copy only the payload family you need; do not dump the whole file into context.
3. Adapt the target's parameter, encoding, and delimiter.
4. Keep the canary unique.
5. Confirm the impact with a control before writing a finding.

## When the cheatsheet and PATT disagree

The cheatsheet is a triage-oriented summary; PATT is the exhaustive list. Use the
cheatsheet to choose the family, PATT to enumerate variants. Neither replaces the
hunting ref's impact and confirmation guidance.
