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
   - Run `hx workspaces` to check whether a workspace already exists for this
     target. If one exists (or if CWD already has an `engagement.json` **for
     this target**), resume it with `hx --workspace '<abs-path>' status`.
   - Otherwise, initialize a dedicated workspace folder under `~/hunts/<slug>`
     (or `$HX_HUNTS_DIR/<slug>`, or a user-specified path; `hx init --workspace`
     creates the directory automatically):

     ```bash
     hx init --workspace '~/hunts/<slug>' --name '<slug>' --target '<target>'
     ```

   When hunting multiple programs on the same machine, pass
   `--workspace '<abs-path>'` explicitly on every `hx` command (do not rely on
   a stale global `$HX_WORKSPACE`).

3. Check the scope of the target:

   ```bash
   hx scope check '<target>'
   ```

4. Read `hx brief` and route to the next phase prompt per the entry router
   in `hirox/SKILL.md`.

If the user supplied `--phase`, honor it only when the workspace state supports
it; otherwise explain the mismatch. Do not start live testing until the scope
gate passes.
