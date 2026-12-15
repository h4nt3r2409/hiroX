# Lanes, concurrency, and isolation

The fastest way to corrupt a hunt is to let several agents share one authenticated
session. The second fastest is to let two workers mutate the same account. The
lane model prevents both.

## Lanes

| Lane | Who runs it | Concurrency | Shared state |
|---|---|---|---|
| Controller | Orchestrator / main thread | 1 | Authenticated browser, account state, multi-step flows |
| Recon | Stateless workers | up to 4-6 | Read-only HTTP, no account mutation |
| Hunt | Stateless workers | up to 4-6, minus controller needs | One intent each; copied credentials or a private profile |
| Verify | Independent worker | 1 per finding/claim | Read-only re-proof; can use a copied credential |
| Report | Orchestrator or one report worker | 1 per finding | Writes one finding package |

The controller owns the live browser. A worker must never navigate the
controller's browser profile. If a worker needs a browser, give it a fresh
profile with a finding-scoped tag, or copy the cookies into a curl session.

## Browser isolation

- One browser profile per lane, never shared.
- Tag the profile with the engagement, phase, intent, and role (e.g.
  `hx-<engagement>-p04-user-a`) so parallel engagements never share a profile.
- When running multiple engagements in parallel on one machine, give each
  engagement its own CDP/proxy port and OOB session/tag prefix.
- Close and release the profile when the worker finishes.
- Do not reuse a profile across findings if the account state could be corrupted.
- If no browser automation is available, use curl with copied cookies, or mark
  browser-only angles `blocked`. Do not pretend a curl request is a browser walk.

## Account isolation

- Accounts are scarcer than profiles. Inventory every usable account before
  scheduling.
- Read-only work (GET, IDOR reads, unauthenticated tests) can share an account
  across profiles.
- Mutating work (password change, email change, state changes, destructive
  proofs) is serialized per account. Two workers must never mutate the same
  account at once.
- IDOR/cross-tenant work needs an attacker and a victim account; assign the pair
  explicitly.
- Never use a real user's account. Researcher-owned only.

## Concurrency caps

Defaults, adjust to the harness and the target's tolerance:

- Controller: 1.
- Hunt workers: 4 on a small target, 6 on a large one. Never exceed 6 unless the
  user explicitly asks and the target can tolerate it.
- Recon workers: 4.
- Verify workers: 1 per finding; do not parallelize verification of the same
  finding.
- Report workers: 1 per finding; no shared report directory.

Respect the program's rate limits. A concurrency cap is not a permission to
flood. If the target starts returning 429/503, reduce concurrency and record it
as a constraint.

## Harness mapping

| Harness | How to run a worker |
|---|---|
| Claude Code | `Agent` tool with a general-purpose subagent; paste the worker brief; use a worktree only if the worker writes files in parallel |
| Codex | Subagent/task mechanism available in the session; otherwise run lanes sequentially and keep the brief in a file |
| Hermes Agent | Subagent or `skill_view` worker; if no subagent, run the lane serially |
| Single-agent / no subagents | Run the lane order yourself: controller -> stateless -> verify, one intent at a time. The blackboard is still required. |

Every harness uses the same worker brief and the same write-back commands. The
only difference is how the worker is spawned.

## Dispatch checklist

- [ ] Intent exists, is `proposed`, and is deduped.
- [ ] Target is in scope (`hx scope check`).
- [ ] Account assigned, and mutation conflicts resolved.
- [ ] Browser profile assigned or explicitly not needed.
- [ ] Worker brief filled with target, class, identity, constraints, stop
      conditions, evidence path, and write-back commands.
- [ ] Intent claimed by the worker (`hx intent claim`).
- [ ] Concurrency cap not exceeded.
- [ ] Orchestrator continues controller work or plans the next round while the
      worker runs.

## Collection checklist

- [ ] Intent state is `done`/`blocked` with a result.
- [ ] Coverage row or finding record exists, with evidence path.
- [ ] Evidence path resolves.
- [ ] Control case recorded for a positive result.
- [ ] New lead added as a new intent, not folded into the returned one.
- [ ] Worker's browser profile released, temporary resources cleaned up.
- [ ] Account state restored if the worker mutated anything.

## Worker failure modes

| Symptom | Likely cause | Action |
|---|---|---|
| Worker loops the same request | No stop condition in the brief | Kill, record `partial`, rewrite the brief |
| Worker returns "possible" with no evidence | Brief did not define proof | Reject; ask for the control and the exact response |
| Two workers duplicate a test | Dedupe key missing or ignored | Merge the rows; add the key |
| Account locked or state corrupted | Concurrent mutation | Stop mutating work, restore, serialize |
| Worker touched an out-of-scope host | Scope not in the brief | Stop, record the violation, do not repeat |
| Worker wrote a report with invented evidence | Report rules not briefed | Discard the report, redo with genuine capture |
| Worker returns a new Medium+ unrelated to the intent | Spin-off | Create a new finding and intent; do not fold it in |
