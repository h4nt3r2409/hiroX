# Tool matrix and safe defaults

Check what is installed; do not assume. `command -v` first. If a tool is absent,
use curl or record the capability as blocked.

## Recon

| Tool | Use | Safe default |
|---|---|---|
| `subfinder` | Passive subdomain enumeration | `-silent`, cap 200 for probing |
| `assetfinder` | Alternate passive source | `--subs-only`, dedupe |
| `amass` | Deeper enumeration for later cycles | not run in p00; p00 is bounded passive enumeration |
| `dnsx` | Resolve/probe DNS | bounded list |
| `httpx` | Live host probe, tech, title, status | `-silent -status-code -title -tech-detect -follow-redirects` |
| `katana` | Crawl | `-silent -depth 3 -jc`, in-scope only |
| `gau` / `waybackurls` | Historical URLs | in-scope filter, dedupe |
| `whatweb` / `wafw00f` | Fingerprint | one host at a time |

## Content discovery

| Tool | Use | Safe default |
|---|---|---|
| `ffuf` | Path/param fuzzing | small wordlist, `-rate 20`, stop on 429 |
| `feroxbuster` | Recursive discovery | `--rate-limit 20`, in-scope only |
| `gobuster` | Dir/DNS | small list, no wildcard explosion |
| `dirsearch` | Dir discovery | `--max-time`, small list |

Do not run a 10k-word list against a production app without a reason. Start with
the target's own observed paths and a 50-100 word list.

## Vulnerability confirmation

| Tool | Use | Safe default |
|---|---|---|
| `nuclei` | Known CVE/template checks | `-severity medium,high,critical -rate-limit 20`; never as proof alone |
| `dalfox` | XSS payload delivery | `--deep-domxss` only on a confirmed sink; verify in a browser |
| `sqlmap` | SQLi confirmation | `--batch --level 1 --risk 1 --technique B`, no `--dump` |
| `ghauri` | SQLi alternate | bounded |
| `commix` | Command injection | only with explicit proof target |
| `interactsh-client` | OOB | one session per run, tagged payloads |
| `trufflehog` | Secret scanning | local repo/artifact only |
| `jq` | Parse JSON evidence | deterministic, redact |

A scanner hit is a lead, not a finding. Reproduce it manually, capture the
control, and prove impact.

## Browser and proxy

| Capability | Use | Notes |
|---|---|---|
| Chrome/Chromium + CDP | Authenticated walk, DOM XSS, postMessage | one profile per identity |
| Playwright | Scripted flows | isolate storage state per account |
| Burp / ZAP | Intercept, replay, compare | export redacted request/response |
| `mitmproxy` | Traffic capture | sanitize flows before sharing |
| DevTools console | DOM XSS confirmation | unique canary, clear output |

## Evidence capture

- Terminal: use the terminal's copy/screenshot; redact before saving.
- Browser: full-window or region capture that shows the URL and the impact.
- Console: capture the command and output with the canary visible.
- Mail: capture the received message with the recipient and the link.
- Never synthesize. If a capture tool fails, leave a specific placeholder.

## Safe defaults

- One request at a time for login, OTP, payment, and state-changing endpoints.
- Stop on 429/503 and reduce concurrency.
- No default-credential checks, password spraying, or brute force unless the
  program explicitly permits it and the target is a researcher-owned account.
- No file deletion, no data modification beyond the bounded proof, no DoS.
- No out-of-scope hosts, even for a "quick check."
- Clean up listeners, containers, tunnels, and temp files.

## Tool failure handling

| Failure | Action |
|---|---|
| Tool not installed | Use curl/browser or record `blocked` |
| Tool crashes | Record the command and error; try an alternative |
| WAF blocks the tool | Slow down; use a manual request; do not rotate proxies to evade without program permission |
| Rate limit | Stop, reduce, record |
| Tool output ambiguous | Verify manually; never report a tool's guess |
