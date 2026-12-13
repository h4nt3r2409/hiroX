---
name: hx-arsenal
description: Tool, wordlist, and out-of-band reference for hiroX. Use when a phase needs the exact tool for recon, probing, crawling, fuzzing, payload delivery, OOB confirmation, browser/CDP, or evidence capture, plus safe defaults and cleanup rules.
license: MIT
metadata:
  author: hiroX
  version: "1.0.0"
---

# hiroX arsenal

Tools are optional. The workflow works with curl and a browser. When a tool is
present, use it with the safe defaults here; when it is absent, record the
capability as `blocked`, not as tested.

## Read

- `references/tools.md` — tool matrix, safe defaults, evidence capture.
- `references/wordlists.md` — wordlist sources and selection rules.
- `references/oob.md` — OOB listener setup, tagging, polling, cleanup.

## The defaults

- Scope check before every new host.
- Rate-limit everything. One request at a time for state-changing endpoints.
- No blind mass scanning, no default-credential spraying, no destructive fuzzing.
- Save the exact command and the response for every finding.
- Clean up listeners, containers, and temp files.

## Attribution

Tool guidance is original hiroX content. Technique references under
`hx-hunt` are adapted from Claude-BugHunter (MIT/CC BY 4.0). Wordlist licenses
follow their upstream projects (SecLists, jhaddix, etc.).
