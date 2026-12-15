---
description: Start or resume a hiroX hunt on an authorized target.
argument-hint: <target> [--phase p00..p10]
---

Load the `hirox` skill; it contains the core contract, scope gate,
orchestrator, and all phase prompts.

Run the preflight:

1. Confirm the program authorization and the complete scope, including
   exclusions.
2. Split a `--phase` token off the arguments, if present. The remainder is the
   target. Keep every engagement in its own dedicated directory — never run
   `hx init` directly in `$HOME`, an existing code repository, or a shared
   parent folder.
   - If an `engagement.json` already exists in the current directory (or
     `$HX_WORKSPACE`) **for this target**, resume it with `hx status`.
   - Otherwise, initialize a dedicated workspace folder (`hx init --workspace`
     creates the directory automatically):

     ```bash
     hx init --workspace './<slug>' --name '<slug>' --target '<target>'
     ```

   Pass `--workspace '<abs-path>'` (or set `HX_WORKSPACE`) on subsequent `hx`
   commands unless the shell persists `cd` into that folder.

3. Check the scope of the target:

   ```bash
   hx scope check '<target>'
   ```

4. Read `hx brief` and route to the next phase prompt per the entry router
   in `hirox/SKILL.md`.

If the user supplied `--phase`, honor it only when the workspace state supports
it; otherwise explain the mismatch. Do not start live testing until the scope
gate passes.
