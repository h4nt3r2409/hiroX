# Hunting references: translation note

These playbooks are adapted from Claude-BugHunter. They retain the original
technique detail and payloads. Where a file refers to `/hunt`, `hunt-dispatch`,
or another skill/command from the source bundle, use the hiroX equivalent:

- The `hirox` phase prompt decides what to test (e.g.
  `hirox/references/phases/phase-02-sweep.md`,
  `phase-04-browser-walk.md`, `phase-05-critical-hunt.md`).
- `hx-hunt` (this skill) routes to the class file.
- `hx-payloads` provides the payload families.
- Record every verdict with `hx coverage set` and the evidence path.

The attribution header at the top of each file names the source and the changes.
The write-back footer is hiroX-specific; follow it.
