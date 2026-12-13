# Platform references: translation note

These platform attack chains are adapted from Claude-BugHunter. They are
technique references, not workflow commands. Use them when a target fingerprint
matches the platform (Okta, M365/Entra, SSL-VPN, vCenter, cloud IAM, supply
chain, APK, iOS, smart contracts).

hiroX rules still apply:

- Scope gate before any host.
- Non-destructive, researcher-owned proof only.
- Credential findings get minimal liveness/authority validation, nothing more.
- Record the verdict with `hx coverage set` and a real evidence path.
- A platform chain is a hypothesis; do not report it without a demonstrated
  impact on the in-scope target.

The attribution header names the source and the changes. The write-back footer is
hiroX-specific.
