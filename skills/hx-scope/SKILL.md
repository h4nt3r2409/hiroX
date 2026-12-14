---
name: hx-scope
description: Mandatory scope preflight for hiroX. Use before any HTTP touch to verify an asset against the program brief, record allow/deny rules, and block out-of-scope testing. Deny-wins, default-deny, first-party siblings with flow evidence only.
license: MIT
metadata:
  author: hiroX
  version: "1.0.0"
---

# Scope preflight

Read `references/scope.md` for the full contract. The short version:

1. Read the current program brief, including exclusions.
2. Record the rules:

   ```bash
   hx scope add --allow '*.example.com' --note 'program brief'
   hx scope add --deny 'admin.example.com' --note 'exclusion'
   hx scope remove --allow 'old.example.com'
   ```

3. Check every host before touching it:

   ```bash
   hx scope check https://app.example.com || exit 2
   ```

4. `hx scope add/remove` keeps `SCOPE.md` in sync. If the brief changes, update
   the rules and re-check every host discovered since.

Deny wins. No allow match means no authorization. Discovery never expands scope.
Third-party services are not in scope because the app calls them. A first-party
sibling is in scope only with flow evidence recorded in
`raw/functional-sibling-hosts.tsv`.

If the scope is ambiguous, stop and ask. Do not "test it and see."
