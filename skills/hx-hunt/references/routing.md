# Routing quick reference

The full routing tables, fingerprints, and load budget are in `../SKILL.md`.
This file is the compact slug list for a phase prompt that already knows the
class.

## Hunting slugs

```
hunt-api-misconfig        hunt-aspnet              hunt-ato
hunt-auth-bypass          hunt-brute-force         hunt-business-logic
hunt-cache-poison         hunt-captcha-bypass      hunt-cicd
hunt-clickjacking         hunt-cloud-misconfig     hunt-cors
hunt-csrf                 hunt-deserialization     hunt-dom
hunt-exceptional-conditions hunt-file-upload      hunt-fintech-graphql
hunt-forgot-password      hunt-graphql             hunt-grpc
hunt-host-header          hunt-html-injection      hunt-http-smuggling
hunt-idor                 hunt-jwt-crypto          hunt-k8s
hunt-laravel              hunt-ldap                hunt-lfi
hunt-llm-ai               hunt-mfa-bypass          hunt-misc
hunt-nextjs               hunt-nodejs              hunt-nosqli
hunt-ntlm-info            hunt-oauth               hunt-open-redirect
hunt-race-condition       hunt-rag-vector          hunt-rce
hunt-saml                 hunt-session             hunt-shadow-api
hunt-sharepoint           hunt-source-leak         hunt-spa-api
hunt-springboot           hunt-sqli                hunt-ssrf
hunt-ssti                 hunt-subdomain           hunt-tls-network
hunt-websocket            hunt-xss                 hunt-xxe
```

## Platform slugs

```
platform/apk-redteam-pipeline      platform/cloud-iam-deep
platform/enterprise-vpn-attack     platform/ios-redteam-pipeline
platform/m365-entra-attack         platform/meme-coin-audit
platform/mid-engagement-ir-detection platform/okta-attack
platform/supply-chain-attack-recon platform/vmware-vcenter-attack
platform/web3-audit
```

## Method slugs

```
methods/bb-methodology             methods/bb-local-toolkit
methods/bugcrowd-reporting         methods/evidence-hygiene
methods/exploit-completion         methods/hunt-dispatch
methods/offensive-osint            methods/osint-methodology
methods/recon-scope-triage         methods/redteam-mindset
methods/regression-hunting         methods/report-writing
methods/security-arsenal           methods/triage-validation
methods/web2-recon
```

## Rule

One intent loads at most 3 hunting refs and 1 platform ref. If the class is in
the 42-class matrix, start with the primary ref in
`hx-core/references/classes.md`.
