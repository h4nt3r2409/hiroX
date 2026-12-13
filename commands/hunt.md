---
description: Start or resume a hiroX hunt on an authorized target.
argument-hint: <target> [--phase p00..p10]
---

Load the `hirox` skill, then `hx-core` and `hx-orchestrator`.

Run the preflight:

1. Confirm the program authorization and the complete scope, including
   exclusions.
2. Split a `--phase` token off the arguments, if present. The remainder is the
   target. Initialize or resume the workspace:

   ```bash
   hx status || hx init --name '<slug>' --target '<target>'
   ```

3. Check the scope of the target:

   ```bash
   hx scope check '<target>'
   ```

4. Read `hx brief` and route to the next phase skill per the entry router.

If the user supplied `--phase`, honor it only when the workspace state supports
it; otherwise explain the mismatch. Do not start live testing until the scope
gate passes.
