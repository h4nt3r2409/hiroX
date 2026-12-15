# Method references: translation note

These files are adapted from Claude-BugHunter's method skills. They are useful
calibration material, but they were written for a different command surface.
Every method file carries the hiroX precedence notice at the top: the active
`hirox` phase prompt, `hx-report`, `hx-arsenal`, and hiroX safety rules always
override conflicting workflows, slash commands, or rules in these files.

If a file mentions a slash command such as `/hunt`, `/recon`, `/validate`,
`/report`, `/chain`, `/surface`, `/diff`, `/remember`, `/intel`, `/autopilot`,
or a `cbh` CLI command, translate it to hiroX:

| Source command | hiroX equivalent |
|---|---|
| `/hunt` | `hirox` (orchestrator + phases) |
| `/recon` | `hirox` p00 (`hirox/references/phases/phase-00-recon.md`) |
| `/validate` | `hirox` p06 then p09 (`hirox/references/phases/phase-06-triage.md`, `hirox/references/phases/phase-09-triage-gate.md`) |
| `/report` | `hx-report` |
| `/chain` | chain planning in `hirox` p05 (`hirox/references/phases/phase-05-critical-hunt.md`) |
| `/surface` | `hx coverage gaps` / `hx status` |
| `/diff` | re-run `hirox` p00 + `hx coverage gaps` |
| `/remember` | write a `hx` ledger row (`hx intent`, `hx asset`, `hx coverage`) |
| `cbh ...` | use `hx ...`; the `cbh` engine is not part of hiroX |

The current `hirox` phase prompt is authoritative. Use these files for mindset
and technique context, not for commands.
