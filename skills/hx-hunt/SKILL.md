---
name: hx-hunt
description: Hunting technique router for hiroX. Use when a sweep or goal cycle needs the concrete playbook for a vulnerability class, framework, or platform — IDOR, XSS, SSRF, SQLi, OAuth, SAML, JWT, cache, smuggling, race, upload, GraphQL, cloud, identity providers, VPN appliances, Kubernetes, CI/CD, mobile, or Web3. Routes to the adapted technique library and enforces the write-back contract.
license: MIT
metadata:
  author: hiroX
  version: "1.0.0"
  sources: Claude-BugHunter (MIT code, CC BY 4.0 content)
---

# hiroX hunt router

The technique library is large. Do not read it all. Name the class or the
fingerprint, load at most three class refs and one platform ref, test, and record
the verdict.

## Before you test

1. `hx scope check '<target>'` — no scope, no request.
2. Pick the class from the 42-class matrix (`hirox/references/classes.md`).
3. Load the primary reference from the table below.
4. Capture a baseline/control before the payload.
5. Test the smallest family, then vary one dimension at a time.
6. Write the verdict:

   ```bash
   hx coverage set --class <class> --shape '<shape>' --host <host> --identity <identity> \
     --verdict tested|blocked|not_applicable|partial \
     --evidence '<raw/path>' --note '<what proved or why it died>'
   ```

7. If confirmed Medium+: `hx finding add` + `hx report new --finding <id>`.
8. If blocked: record `blocked` with the exact missing capability. Never label a
   blocked test as negative.

## Class -> reference

Paths are relative to `references/`.

| Class | File | Load also |
|---|---|---|
| access-control / IDOR | `hunting/hunt-idor.md` | `hunt-spa-api`, `hunt-shadow-api` |
| auth-bypass | `hunting/hunt-auth-bypass.md` | `hunt-jwt-crypto`, `hunt-saml`, `hunt-oauth` |
| ato | `hunting/hunt-ato.md` | `hunt-forgot-password`, `hunt-mfa-bypass`, `hunt-session` |
| session | `hunting/hunt-session.md` | `hunt-jwt-crypto` |
| mfa | `hunting/hunt-mfa-bypass.md` | `hunt-ato` |
| forgot-password | `hunting/hunt-forgot-password.md` | `hunt-ato`, `hunt-host-header` |
| oauth | `hunting/hunt-oauth.md` | `hunt-open-redirect`, `hunt-ato` |
| saml | `hunting/hunt-saml.md` | `hunt-auth-bypass` |
| jwt | `hunting/hunt-jwt-crypto.md` | `hunt-auth-bypass` |
| csrf | `hunting/hunt-csrf.md` | `hunt-session` |
| clickjacking | `hunting/hunt-clickjacking.md` | `hunt-csrf` |
| open-redirect | `hunting/hunt-open-redirect.md` | `hunt-oauth`, `hunt-ssrf` |
| host-header | `hunting/hunt-host-header.md` | `hunt-cache-poison`, `hunt-forgot-password` |
| cache | `hunting/hunt-cache-poison.md` | `hunt-host-header`, `hunt-http-smuggling` |
| smuggling | `hunting/hunt-http-smuggling.md` | `hunt-cache-poison` |
| cors | `hunting/hunt-cors.md` | `hunt-api-misconfig` |
| xss | `hunting/hunt-xss.md` | `hunt-dom`, `hunt-html-injection` |
| dom | `hunting/hunt-dom.md` | `hunt-xss` |
| html-injection | `hunting/hunt-html-injection.md` | `hunt-xss` |
| ssti | `hunting/hunt-ssti.md` | `hunt-rce` |
| sqli | `hunting/hunt-sqli.md` | `hunt-nosqli`, `hunt-ldap` |
| nosqli | `hunting/hunt-nosqli.md` | `hunt-sqli` |
| ldap | `hunting/hunt-ldap.md` | `hunt-sqli` |
| command-injection | `hunting/hunt-rce.md` | `hunt-ssti`, `hunt-lfi` |
| rce | `hunting/hunt-rce.md` | `hunt-deserialization`, `hunt-ssti` |
| xxe | `hunting/hunt-xxe.md` | `hunt-deserialization`, `hunt-file-upload` |
| deserialization | `hunting/hunt-deserialization.md` | `hunt-rce` |
| lfi | `hunting/hunt-lfi.md` | `hunt-file-upload`, `hunt-rce` |
| ssrf | `hunting/hunt-ssrf.md` | `hunt-cloud-misconfig` |
| file-upload | `hunting/hunt-file-upload.md` | `hunt-xxe`, `hunt-lfi`, `hunt-rce` |
| business-logic | `hunting/hunt-business-logic.md` | `hunt-race-condition`, `hunt-fintech-graphql` |
| race | `hunting/hunt-race-condition.md` | `hunt-business-logic` |
| payment | `hunting/hunt-business-logic.md` | `hunt-fintech-graphql`, `hunt-race-condition` |
| graphql | `hunting/hunt-graphql.md` | `hunt-fintech-graphql`, `hunt-idor` |
| grpc | `hunting/hunt-grpc.md` | `hunt-api-misconfig` |
| websocket | `hunting/hunt-websocket.md` | `hunt-csrf` |
| api-misconfig | `hunting/hunt-api-misconfig.md` | `hunt-shadow-api`, `hx-payloads` reference `patt/mass-assignment.md` |
| mass-assignment | `hunting/hunt-api-misconfig.md` | `hunt-fintech-graphql` |
| secret-leak | `hunting/hunt-source-leak.md` | `hunt-spa-api`, `hunt-cicd` |
| infra | `hunting/hunt-cloud-misconfig.md` | `hunt-tls-network`, `hunt-subdomain` |
| subdomain-takeover | `hunting/hunt-subdomain.md` | `hunt-cloud-misconfig` |
| cloud-misconfig | `hunting/hunt-cloud-misconfig.md` | `platform/cloud-iam-deep` |
| captcha bypass | `hunting/hunt-captcha-bypass.md` | `hunt-brute-force` |
| brute force / rate limit | `hunting/hunt-brute-force.md` | `hunt-captcha-bypass` |
| exceptional conditions | `hunting/hunt-exceptional-conditions.md` | `hunt-api-misconfig` |
| LLM / RAG | `hunting/hunt-llm-ai.md` | `hunt-rag-vector` |
| misc | `hunting/hunt-misc.md` | the closest specific class |

## Fingerprint -> reference

| Observed signal | Reference |
|---|---|
| `__NEXT_DATA__`, `/_next/`, `buildId` | `hunting/hunt-nextjs.md` |
| `X-Powered-By: Express`, Node stack | `hunting/hunt-nodejs.md` |
| `laravel_session`, Ignition, Telescope | `hunting/hunt-laravel.md` |
| `/actuator`, Whitelabel | `hunting/hunt-springboot.md` |
| `VIEWSTATE`, `.aspx`, `elmah.axd` | `hunting/hunt-aspnet.md` |
| SharePoint | `hunting/hunt-sharepoint.md` |
| `:6443`, `:10250`, `kubectl` | `hunting/hunt-k8s.md` |
| GitHub Actions, Jenkins, GitLab CI | `hunting/hunt-cicd.md` |
| `rO0A`, `rememberMe`, Java serialization | `hunting/hunt-deserialization.md` |
| `socket.io`, `ws://` | `hunting/hunt-websocket.md` |
| `.js.map`, `swagger.json`, exposed `.env` | `hunting/hunt-source-leak.md` |
| `api.` or SPA bundle-only API | `hunting/hunt-spa-api.md` |
| Undocumented/old API versions | `hunting/hunt-shadow-api.md` |
| NTLM challenge on IIS/Exchange | `hunting/hunt-ntlm-info.md` |
| GraphQL endpoint | `hunting/hunt-graphql.md` |
| Fintech GraphQL mutations | `hunting/hunt-fintech-graphql.md` |
| `?redirect=`, `?next=`, `?return=`, `?url=` | `hunting/hunt-open-redirect.md` |
| OTP, `/verify`, `/2fa` | `hunting/hunt-brute-force.md` |
| `postMessage`, `dangerouslySetInnerHTML` | `hunting/hunt-dom.md` |
| `Set-Cookie: session`, `PHPSESSID` | `hunting/hunt-session.md` |

## Platform -> reference

| Platform | Reference |
|---|---|
| Okta / Auth0 / Ping | `platform/okta-attack.md` |
| Microsoft 365 / Entra ID | `platform/m365-entra-attack.md` |
| Citrix / Fortinet / Pulse / Cisco ASA | `platform/enterprise-vpn-attack.md` |
| VMware vCenter | `platform/vmware-vcenter-attack.md` |
| AWS / Azure / GCP IAM | `platform/cloud-iam-deep.md` |
| GitHub / package namespace | `platform/supply-chain-attack-recon.md` |
| Android APK | `platform/apk-redteam-pipeline.md` |
| iOS IPA | `platform/ios-redteam-pipeline.md` |
| Smart contracts | `platform/web3-audit.md` |
| Meme coins / tokens | `platform/meme-coin-audit.md` |
| SOC / IR detection during testing | `platform/mid-engagement-ir-detection.md` |

## Method references

These files are **optional supplementary reading**, subordinate to `hirox`
(phase prompts and safety rules), `hx-report`, and `hx-arsenal`. Each file opens
with the same precedence notice; if a method file conflicts with a hiroX rule
(for example a credential check that would read protected data, or a slash
command that does not exist here), the hiroX rule wins. `bb-local-toolkit.md` and
`osint-methodology.md` are large external references and are not required for
standard phases.

| Need | Reference |
|---|---|
| Hunting mindset | `methods/redteam-mindset.md` |
| Non-linear workflow | `methods/bb-methodology.md` |
| Recon pipeline | `methods/web2-recon.md` |
| OSINT | `methods/offensive-osint.md`, `methods/osint-methodology.md` |
| Ownership triage | `methods/recon-scope-triage.md` |
| Tools and payload tables | `methods/security-arsenal.md` |
| 7-Question Gate | `methods/triage-validation.md` |
| Report writing | `methods/report-writing.md` |
| Bugcrowd reporting | `methods/bugcrowd-reporting.md` |
| Evidence hygiene | `methods/evidence-hygiene.md` |
| Finishing an exploit | `methods/exploit-completion.md` |
| Regression hunts | `methods/regression-hunting.md` |
| Dispatch/taxonomy | `methods/hunt-dispatch.md` |
| External tool-path reference (upstream skill, mapping note first) | `methods/bb-local-toolkit.md` |

A compact slug list for every hunting, platform, and method file is in
`references/routing.md` when you only need the exact filename.

## Load budget

- At most 3 class refs and 1 platform ref per intent.
- Prefer the most specific class ref. Add a second only when the mechanism spans
  classes (XSS + cache, SSRF + cloud, upload + XXE).
- Do not load a ref just because the technology matches; load it because the
  intent's mechanism needs it.
- If the ref does not answer the question, record the gap and continue with the
  closest method. Do not wander the library.

## Attribution

The technique files under `references/hunting/`, `references/platform/`, and
`references/methods/` are adapted from Claude-BugHunter
(https://github.com/elementalsouls/Claude-BugHunter). Its code is MIT; its
content is CC BY 4.0. The files were re-homed, their frontmatter was removed, and
a hiroX write-back footer was added. Technical content is preserved. See
`THIRD_PARTY_NOTICES.md` at the repository root.
