# Method references: translation note

These files are adapted from Claude-BugHunter's method skills. They are useful
calibration material, but they were written for a different command surface.

If a file mentions a slash command such as `/hunt`, `/recon`, `/validate`,
`/report`, `/chain`, `/surface`, `/diff`, `/remember`, `/intel`, `/autopilot`,
or a `cbh` CLI command, translate it to hiroX:

| Source command | hiroX equivalent |
|---|---|
| `/hunt` | `hirox` + `hx-orchestrator` |
| `/recon` | `hx-recon` |
| `/validate` | `hx-triage` then `hx-triage-gate` |
| `/report` | `hx-report` |
| `/chain` | chain planning in `hx-critical-hunt` |
| `/surface` | `hx coverage gaps` / `hx status` |
| `/diff` | re-run `hx-recon` + `hx coverage gaps` |
| `/remember` | write a `hx` ledger row (`hx intent`, `hx asset`, `hx coverage`) |
| `cbh ...` | use `hx ...`; the `cbh` engine is not part of hiroX |

The current phase skill is authoritative. Use these files for mindset and
technique context, not for commands.
