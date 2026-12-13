# Platform report formats

Use the program's own template when it provides one. These are the defaults.

## HackerOne

Required fields:

- **Title** — `[Class] in [Surface] allows [Actor] to [Impact]`.
- **Summary** — 2-4 sentences, no internal jargon.
- **Steps To Reproduce** — numbered, exact requests, account/role, expected
  result. Markdown code blocks.
- **Impact** — what the attacker gains, in the product's terms.
- **Supporting Material** — evidence paths, screenshots, scripts, HAR (sanitized).
- **Severity** — CVSS 3.1 vector and score; HackerOne's severity rating.

Tone: direct, technical, no marketing. Include the control case. If the program
uses a custom severity taxonomy, map to it explicitly.

## Bugcrowd

Required fields:

- **Title**.
- **VRT** — one exact complete VRT leaf. Search the VRT; do not invent a
  category. If no exact leaf exists, use the closest honest leaf and say so.
- **Severity** — P1-P5. Map exactly: P1 Critical, P2 High, P3 Medium, P4 Low,
  P5 Informational. If the leaf has `priority: null`, keep the leaf and grade
  from concrete proven impact with a clear rationale.
- **Description** — summary and affected asset.
- **Reproduction Steps**.
- **Impact**.
- **Remediation**.

If the VRT default underrates a demonstrated impact, add a severity-request
paragraph as the first body section: the exact leaf, the default priority, the
proven impact that warrants a higher priority, and the evidence. Do not choose a
less honest scored leaf to force a priority.

## Intigriti

- **Title**.
- **Description** — summary, affected asset, root cause.
- **Steps to Reproduce**.
- **Impact**.
- **Remediation**.
- **Severity** — CVSS 3.1.
- **Attachments** — redacted evidence.

## Immunefi

For smart contracts and blockchain assets:

- **Title**.
- **Impact** — the exact Immunefi impact category.
- **Affected code** — repository, commit, file, function, line.
- **Proof of Concept** — Foundry/Hardhat test or a reproducible script.
- **Vulnerability details** — root cause and attack path.
- **Recommendation** — concrete fix.
- **Scope** — the in-scope contract and chain.

## Generic VDP

Use the same sections as HackerOne without a platform taxonomy. State the
classification system you used (CWE, CVSS) and its limitations.

## Formatting rules

- One finding per report. A chain gets one report if it is one root cause and one
  fix; otherwise separate reports.
- Code blocks for every request and payload.
- Numbered steps; no "then do the usual."
- Images inline at the step they prove:
  `![A reads B's document](screenshots/01-cross-tenant-document.png)`.
- No video. No generated images.
- Redact secrets and third-party PII; keep the reproduction possible.
- State the environment: production/staging, browser/version, API version.
- State the date of the test if the target changes frequently.

## Mapping between platforms

| Concept | HackerOne | Bugcrowd | Intigriti | CVSS |
|---|---|---|---|---|
| Critical | Critical | P1 | Critical | 9.0-10.0 |
| High | High | P2 | High | 7.0-8.9 |
| Medium | Medium | P3 | Medium | 4.0-6.9 |
| Low | Low | P4 | Low | 0.1-3.9 |
| Info | None | P5 | Informational | 0.0 |

Do not use the table to inflate. The evidence sets the severity; the platform
mapping is formatting.
