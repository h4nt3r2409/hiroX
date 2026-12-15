# The 42-class coverage matrix

Coverage is recorded per `(class, shape, identity)`. The matrix is the denominator
for the sweep; the goal cycles go deep on what looks promising.

## Class keys and surface eligibility

An operation can have several surfaces at once: `/v1/documents/123` is `api` and
`upload`, `/v1/orders/456` is `api` and `payment`, `/graphql` is `graphql` and
`api`. A class is eligible when **any** of the operation's surfaces is in the
class's set. This keeps access control and injection eligible on the endpoints
where IDOR and SQLi actually live. A `-` cell means no surface applies; an empty
cell is untested.

Override inference with `hx op add --surface <list>` when the URL is misleading
(for example, an apex page that is really a `host` surface).

| Class key | Label | Eligible surfaces | Primary reference |
|---|---|---|---|
| `infra` | Infrastructure & exposure | host | `hunt-cloud-misconfig`, `hunt-tls-network` |
| `cors` | CORS | api, html | `hunt-cors` |
| `csrf` | CSRF | html, auth | `hunt-csrf` |
| `clickjacking` | Clickjacking | html | `hunt-clickjacking` |
| `open-redirect` | Open redirect | redirect, html | `hunt-open-redirect` |
| `host-header` | Host header injection | html, api | `hunt-host-header` |
| `cache` | Cache poisoning / deception | html, api | `hunt-cache-poison` |
| `smuggling` | HTTP request smuggling | api | `hunt-http-smuggling` |
| `auth-bypass` | Auth bypass | auth, api, admin, payment, graphql | `hunt-auth-bypass` |
| `session` | Session management | auth, api | `hunt-session` |
| `mfa` | MFA bypass | auth | `hunt-mfa-bypass` |
| `ato` | Account takeover | auth, api | `hunt-ato` |
| `forgot-password` | Password reset | auth | `hunt-forgot-password` |
| `oauth` | OAuth / OIDC | auth | `hunt-oauth` |
| `saml` | SAML / SSO | auth | `hunt-saml` |
| `jwt` | JWT crypto | api, auth | `hunt-jwt-crypto` |
| `access-control` | Access control / IDOR | api, admin, html, payment, upload, graphql | `hunt-idor` |
| `mass-assignment` | Mass assignment | api | `hunt-api-misconfig` |
| `api-misconfig` | API misconfiguration | api | `hunt-api-misconfig` |
| `graphql` | GraphQL | graphql | `hunt-graphql`, `hunt-fintech-graphql` |
| `grpc` | gRPC | api | `hunt-grpc` |
| `websocket` | WebSocket | websocket | `hunt-websocket` |
| `xss` | XSS | html | `hunt-xss` |
| `dom` | DOM XSS / clobbering / postMessage | html | `hunt-dom` |
| `html-injection` | HTML injection | html | `hunt-html-injection` |
| `ssti` | SSTI | html, api | `hunt-ssti` |
| `sqli` | SQL injection | api, html | `hunt-sqli` |
| `nosqli` | NoSQL injection | api | `hunt-nosqli` |
| `ldap` | LDAP / XPath injection | api, auth | `hunt-ldap` |
| `command-injection` | Command injection | api | `hunt-rce` |
| `xxe` | XXE | api, upload | `hunt-xxe` |
| `deserialization` | Deserialization | api | `hunt-deserialization` |
| `lfi` | LFI / path traversal | api, html | `hunt-lfi` |
| `ssrf` | SSRF | api, upload | `hunt-ssrf` |
| `file-upload` | File upload | upload | `hunt-file-upload` |
| `rce` | RCE | api, upload | `hunt-rce` |
| `business-logic` | Business logic | payment, api, html | `hunt-business-logic` |
| `race` | Race conditions | payment, api | `hunt-race-condition` |
| `payment` | Payment / financial | payment | `hunt-business-logic` |
| `secret-leak` | Secret / source leak | host, html, artifact | `hunt-source-leak`, `hunt-spa-api` |
| `subdomain-takeover` | Subdomain takeover | host | `hunt-subdomain` |
| `cloud-misconfig` | Cloud / infra misconfig | host, service | `hunt-cloud-misconfig` |

## Surface inference

`hx op add` infers the surface from the URL; `hx coverage matrix` uses it. To
override inference, pass `hx op add ... --surface <list>` (comma-separated, for
example `--surface host` or `--surface api,payment`). Do not silently change the
matrix in prose.

| Surface | Trigger |
|---|---|
| `upload` | path has `upload`, `avatar`, `import`, `attachment`, `file`, `media`, `document`, `image` |
| `auth` | path has `login`, `signin`, `signup`, `register`, `reset`, `forgot`, `oauth`, `saml`, `sso`, `mfa`, `otp`, `verify`, `token`, `session` |
| `admin` | path or host has `admin`, `internal`, `manage`, `console`, `dashboard`, `staff` |
| `graphql` | path has `graphql` or `graphiql` |
| `websocket` | scheme `ws`/`wss`, or path has `socket.io`/`websocket` |
| `payment` | path has `pay`, `checkout`, `billing`, `subscription`, `invoice`, `coupon`, `cart`, `order`, `refund`, `wallet`, `transfer` |
| `api` | path has `/api/`, `/vN/`, or the host starts with `api.` |
| `redirect` | path or query has `redirect`, `next=`, `return=`, `returnurl`, `callback`, `continue=`, `url=` |
| `html` | everything else dynamic |
| `host` | a host asset with no operation |
| `service` | cloud/service asset |
| `artifact` | JS, source map, backup, repository |

## Aliases

`hx coverage set` accepts these and normalizes them:

`idor`, `access`, `authz` -> `access-control`; `directory-traversal`,
`path-traversal` -> `lfi`; `request-smuggling`, `crlf` -> `smuggling`;
`cache-deception`, `cache-poison` -> `cache`; `account-takeover` -> `ato`;
`password-reset` -> `forgot-password`; `oauth-misconfig` -> `oauth`;
`saml-injection` -> `saml`; `jwt-crypto` -> `jwt`; `api-key-leaks`,
`source-leak` -> `secret-leak`; `dom-clobbering`, `postmessage` -> `dom`;
`sql-injection` -> `sqli`; `nosql-injection` -> `nosqli`; `xpath`,
`ldap-injection` -> `ldap`; `http-parameter-pollution`, `hidden-parameters`,
`prototype-pollution` -> `api-misconfig`; `brute-force`, `rate-limit`,
`captcha-bypass` -> `auth-bypass`; `subdomain`, `takeover` ->
`subdomain-takeover`; `cloud` -> `cloud-misconfig`; `exposure` -> `infra`.

## Class -> technique reference map

The full library is `skills/hx-hunt/references/hunting/`. Load the primary
reference first; load a second only when the mechanism genuinely spans classes.

| Class | Also load |
|---|---|
| `access-control` | `hunt-spa-api`, `hunt-shadow-api` for hidden API surface |
| `auth-bypass` | `hunt-jwt-crypto`, `hunt-saml`, `hunt-oauth` as applicable |
| `ato` | `hunt-forgot-password`, `hunt-mfa-bypass`, `hunt-session`, `hunt-oauth` |
| `sqli` | `hunt-nosqli`, `hunt-ldap` for the same parameter |
| `xss` | `hunt-dom`, `hunt-html-injection`, `hunt-cache-poison` for stored/cached |
| `ssrf` | `hunt-cloud-misconfig` for metadata reach |
| `file-upload` | `hunt-xxe`, `hunt-lfi`, `hunt-rce` for the processing chain |
| `business-logic` | `hunt-race-condition`, `hunt-fintech-graphql` for money flows |
| `secret-leak` | `hunt-source-leak`, `hunt-spa-api`, `hunt-cicd` |
| `infra` | `hunt-tls-network`, `hunt-subdomain`, `hunt-ntlm-info` |
| `cloud-misconfig` | `cloud-iam-deep`, `hunt-k8s` |

## Framework and platform signals

| Signal | Reference |
|---|---|
| Next.js (`__NEXT_DATA__`, `/_next/`) | `hunt-nextjs` |
| Node/Express (`X-Powered-By: Express`) | `hunt-nodejs` |
| Laravel (`laravel_session`, Ignition) | `hunt-laravel` |
| Spring Boot (`/actuator`, Whitelabel) | `hunt-springboot` |
| ASP.NET (`VIEWSTATE`, `.aspx`, `elmah.axd`) | `hunt-aspnet` |
| SharePoint | `hunt-sharepoint` |
| Kubernetes (`:6443`, `:10250`, `kubectl`) | `hunt-k8s` |
| CI/CD (GitHub Actions, Jenkins, GitLab CI) | `hunt-cicd` |
| Okta / Auth0 / Ping | `platform/okta-attack` |
| Microsoft 365 / Entra | `platform/m365-entra-attack` |
| Citrix / Fortinet / Pulse / Cisco ASA | `platform/enterprise-vpn-attack` |
| VMware vCenter | `platform/vmware-vcenter-attack` |
| AWS / Azure / GCP IAM | `platform/cloud-iam-deep` |
| Android / iOS app | `platform/apk-redteam-pipeline`, `platform/ios-redteam-pipeline` |
| Smart contracts | `platform/web3-audit`, `platform/meme-coin-audit` |
| LLM features / RAG | `hunt-llm-ai`, `hunt-rag-vector` |

## The sweep's completion rule

The sweep is done when:

1. Every operation in `blackboard/operations.jsonl` has at least one coverage
   row (tested, blocked, or not_applicable) for at least one eligible class.
2. Every class in this matrix has at least one terminal verdict somewhere on the
   target (unless the class is genuinely inapplicable to the entire surface; then
   record one `not_applicable` row with `--shape global` and the reason).
3. Every confirmed Medium+ has a report and a finding record.
4. `hunt/phase-02-coverage.md` is rendered from the ledger, not hand-written.

`hx coverage gaps` is the authority. Do not declare the sweep done from prose.
