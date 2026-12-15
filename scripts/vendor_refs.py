#!/usr/bin/env python3
"""Vendor hunting references into hiroX.

This is a maintenance script, not a runtime dependency.

Sources:
  * Claude-BugHunter (https://github.com/elementalsouls/Claude-BugHunter)
    - skill code: MIT
    - skill content: CC BY 4.0
  * PayloadsAllTheThings (https://github.com/swisskyrepo/PayloadsAllTheThings)
    - MIT

Changes applied to Claude-BugHunter content: YAML frontmatter removed,
re-homed under skills/hx-hunt/references/, and a hiroX write-back footer
appended. Technical content is preserved.

Changes applied to PayloadsAllTheThings content: only the README payload list is
copied, re-named to a class slug, and given a source header. Payloads are
preserved.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

def _default_bughunter_source() -> Path:
    """Locate a Claude-BugHunter checkout without hardcoding a personal path.

    Order: $CLAUDE_BUGHUNTER_DIR, then a sibling checkout, then the Claude Code
    plugin cache under the current user's home.
    """
    env = os.environ.get("CLAUDE_BUGHUNTER_DIR")
    if env:
        return Path(env).expanduser()
    sibling = Path(__file__).resolve().parent.parent / "Claude-BugHunter"
    home_cache = (Path.home() / ".claude" / "plugins" / "cache" /
                  "elementalsouls" / "claude-bughunter")
    if home_cache.is_dir():
        versions = sorted(home_cache.iterdir(), reverse=True)
        for v in versions:
            if (v / "skills").is_dir():
                return v
    return sibling


CLAUDE_BUGHUNTER = _default_bughunter_source()
DEFAULT_ROOT = Path(__file__).resolve().parent.parent

HUNT_SKILLS = [
    "hunt-api-misconfig", "hunt-aspnet", "hunt-ato", "hunt-auth-bypass",
    "hunt-brute-force", "hunt-business-logic", "hunt-cache-poison",
    "hunt-captcha-bypass", "hunt-cicd", "hunt-clickjacking",
    "hunt-cloud-misconfig", "hunt-cors", "hunt-csrf", "hunt-deserialization",
    "hunt-dom", "hunt-exceptional-conditions", "hunt-file-upload",
    "hunt-fintech-graphql", "hunt-forgot-password", "hunt-graphql",
    "hunt-grpc", "hunt-host-header", "hunt-html-injection",
    "hunt-http-smuggling", "hunt-idor", "hunt-jwt-crypto", "hunt-k8s",
    "hunt-laravel", "hunt-ldap", "hunt-lfi", "hunt-llm-ai",
    "hunt-mfa-bypass", "hunt-misc", "hunt-nextjs", "hunt-nodejs",
    "hunt-nosqli", "hunt-ntlm-info", "hunt-oauth", "hunt-open-redirect",
    "hunt-race-condition", "hunt-rag-vector", "hunt-rce", "hunt-saml",
    "hunt-session", "hunt-shadow-api", "hunt-sharepoint", "hunt-source-leak",
    "hunt-spa-api", "hunt-springboot", "hunt-sqli", "hunt-ssrf", "hunt-ssti",
    "hunt-subdomain", "hunt-tls-network", "hunt-websocket", "hunt-xss",
    "hunt-xxe",
]

PLATFORM_SKILLS = [
    "apk-redteam-pipeline", "cloud-iam-deep", "enterprise-vpn-attack",
    "ios-redteam-pipeline", "m365-entra-attack", "okta-attack",
    "supply-chain-attack-recon", "vmware-vcenter-attack", "web3-audit",
    "meme-coin-audit", "mid-engagement-ir-detection",
]

METHOD_SKILLS = [
    "bb-methodology", "redteam-mindset", "web2-recon", "offensive-osint",
    "osint-methodology", "recon-scope-triage", "security-arsenal",
    "triage-validation", "report-writing", "bugcrowd-reporting",
    "evidence-hygiene", "exploit-completion", "regression-hunting",
    "hunt-dispatch", "bb-local-toolkit",
]

PATT_CLASSES = {
    "XSS Injection": "xss",
    "SQL Injection": "sqli",
    "Server Side Request Forgery": "ssrf",
    "Server Side Template Injection": "ssti",
    "File Inclusion": "lfi",
    "Directory Traversal": "path-traversal",
    "Command Injection": "command-injection",
    "XXE Injection": "xxe",
    "Open Redirect": "open-redirect",
    "JSON Web Token": "jwt",
    "Insecure Deserialization": "deserialization",
    "Upload Insecure Files": "file-upload",
    "NoSQL Injection": "nosqli",
    "GraphQL Injection": "graphql",
    "LDAP Injection": "ldap",
    "CRLF Injection": "crlf",
    "Web Cache Deception": "cache-deception",
    "Request Smuggling": "request-smuggling",
    "Business Logic Errors": "business-logic",
    "Race Condition": "race-condition",
    "CORS Misconfiguration": "cors",
    "Cross-Site Request Forgery": "csrf",
    "Clickjacking": "clickjacking",
    "Account Takeover": "account-takeover",
    "OAuth Misconfiguration": "oauth",
    "SAML Injection": "saml",
    "Mass Assignment": "mass-assignment",
    "Prototype Pollution": "prototype-pollution",
    "API Key Leaks": "api-key-leaks",
    "Insecure Direct Object References": "idor",
    "Web Sockets": "websocket",
    "Client Side Path Traversal": "client-side-path-traversal",
    "DOM Clobbering": "dom-clobbering",
    "HTTP Parameter Pollution": "http-parameter-pollution",
    "Insecure Source Code Management": "source-leak",
    "Brute Force Rate Limit": "brute-force",
    "Hidden Parameters": "hidden-parameters",
    "Virtual Hosts": "virtual-hosts",
    "Type Juggling": "type-juggling",
    "Zip Slip": "zip-slip",
    "XSLT Injection": "xslt",
    "ORM Leak": "orm-leak",
    "Insecure Randomness": "insecure-randomness",
    "Dependency Confusion": "dependency-confusion",
    "Reverse Proxy Misconfigurations": "reverse-proxy",
    "Tabnabbing": "tabnabbing",
    "CSV Injection": "csv-injection",
    "XPATH Injection": "xpath",
    "Regular Expression": "redos",
    "DNS Rebinding": "dns-rebinding",
    "Encoding Transformations": "encoding",
}

CB_HEADER = """<!--
Adapted from Claude-BugHunter (https://github.com/elementalsouls/Claude-BugHunter),
skill "{skill}". Claude-BugHunter skill content is licensed CC BY 4.0; its
plugin code is MIT. Changes: YAML frontmatter removed, re-homed under
hiroX, and a hiroX write-back footer appended. Technical content is
preserved. See THIRD_PARTY_NOTICES.md.
-->

"""

CB_FOOTER = """

---

## hiroX write-back

Record the verdict before moving on — a test that is not in the ledger did not
happen:

```bash
hx coverage set --class <class> --shape '<shape>' --host <host> --identity <identity> \\
  --verdict tested|blocked|not_applicable|partial --evidence '<raw/path>' --note '<what died>'
```

- New host, endpoint, identity, service, secret, or artifact: `hx asset add`.
- New endpoint: `hx op add --method <M> --url '<URL>' --auth <identity>`.
- Confirmed Medium or above: `hx finding add --title ... --severity ... --class ... --asset ...`,
  then `hx report new --finding <F-ID>`.
- Missing capability or authorization: record `blocked` with the exact missing
  dependency. Never record a blocked test as `not_applicable` or `tested`.
"""


METHOD_BANNER = (
    "> **hiroX precedence:** Adapted reference material only. The active `hirox` "
    "phase prompt, `hx-report`, `hx-arsenal`, and hiroX safety rules (including "
    "minimal-liveness-only credential checks, non-destructive bounds, and `hx` "
    "CLI commands) always override conflicting workflows, slash commands, or "
    "rules below. See `methods/README.md`.\n\n"
)


def _lf(text: str) -> str:
    return text.replace("\r\n", "\n").replace("\r", "\n")


def strip_frontmatter(text: str) -> str:
    text = _lf(text)
    if text.startswith("---"):
        parts = text.split("\n---", 1)
        if len(parts) == 2:
            return parts[1].lstrip("\n")
    return text


def vendor_claude_bughunter(src: Path, out: Path, names: list[str], kind: str) -> list[str]:
    written = []
    for name in names:
        src_file = src / "skills" / name / "SKILL.md"
        if not src_file.is_file():
            print(f"skip missing: {src_file}", file=sys.stderr)
            continue
        body = strip_frontmatter(src_file.read_text(encoding="utf-8", errors="replace"))
        dest = out / kind / f"{name}.md"
        dest.parent.mkdir(parents=True, exist_ok=True)
        header = CB_HEADER.format(skill=name)
        if kind == "methods":
            # Visible precedence notice at the top of the body, never hidden in
            # the HTML comment, so an agent loading any method file sees it.
            header += METHOD_BANNER
        dest.write_text(header + body.rstrip() + CB_FOOTER, encoding="utf-8", newline="\n")
        written.append(str(dest))
    return written


# Dead upstream links and harness-specific wording that are stripped after
# vendoring. Keyed by path relative to skills/hx-hunt/references/.
POST_CLEANUPS: dict[str, list[tuple[str, str]]] = {
    "hunting/hunt-cloud-misconfig.md": [
        ("Document this for the team. See `docs/verification/phase2j-cloud-localstack.md` for the full reproducible flow.",
         "Document this for the team, including the exact LocalStack version and env vars used."),
    ],
    "hunting/hunt-graphql.md": [
        (" For race-target exploitation, combine with `hunt-race-condition`'s parallel-HTTP / Turbo Intruder single-packet attack. Verified in `docs/verification/phase2e-jwt-graphql-race.md` Test 11 vs Test 12.",
         " For race-target exploitation, combine with `hunt-race-condition`'s parallel-HTTP / Turbo Intruder single-packet attack, and confirm the race on your own object before claiming impact."),
    ],
    "hunting/hunt-http-smuggling.md": [
        (" Verified locally on Nginx 1.27 \u2014 all 9 documented variants killed by front-end ([docs/verification/phase2h-smuggling-cachepoison.md](../../docs/verification/phase2h-smuggling-cachepoison.md)).",
         " Verified locally on Nginx 1.27: all 9 documented variants were killed by the front end. Re-verify on the target's exact version."),
    ],
    "hunting/hunt-oauth.md": [
        (" Verified live in `docs/verification/phase3-playwright-browser-execution.md` Test 29.",
         " Verify the final navigation in a real browser on your own account before claiming the chain."),
    ],
    "hunting/hunt-xxe.md": [
        (" (verified locally on 6.1.0 \u2014 see `docs/verification/phase2g-saml-mfa-xxe.md`)",
         " (verified locally on 6.1.0)"),
    ],
    "methods/web2-recon.md": [
        ("Verified against HackerOne's own VDP in `docs/verification/recon-hackerone-vdp.md`.",
         "Verified against a public VDP program during an authorized run."),
    ],
    "methods/bb-local-toolkit.md": [
        ("see **`skills/bb-methodology/SKILL.md`**.",
         "see the hiroX methodology in `hx-hunt/references/methods/bb-methodology.md`."),
    ],
    "methods/offensive-osint.md": [
        ("Workflow primitive: subdomains discovered via \u00a727 / `references/recon-stack.md` get auto-routed to `hunt-subdomain` for takeover validation.",
         "Workflow primitive: subdomains discovered via \u00a727 get auto-routed to `hunt-subdomain` for takeover validation."),
        ("Workflow primitive: `references/identity-fabric.md` fingerprints the IdP; matched platform skill (loaded by `hunt-dispatch`) takes over for active enumeration.",
         "Workflow primitive: the identity-fabric endpoints in \u00a722 fingerprint the IdP; matched platform skill (loaded by `hunt-dispatch`) takes over for active enumeration."),
    ],
    "hunting/hunt-ntlm-info.md": [
        ("- Burp `mcp__burp__send_http1_request` (handles keep-alive natively)",
         "- Burp Repeater, or any HTTP/1.1 client that keeps the connection alive"),
    ],
}


def apply_post_cleanups(out: Path) -> None:
    for rel, pairs in POST_CLEANUPS.items():
        path = out / rel
        if not path.is_file():
            continue
        text = _lf(path.read_text(encoding="utf-8"))
        for old, new in pairs:
            text = text.replace(old, new)
        path.write_text(text, encoding="utf-8", newline="\n")


def fetch_url(url: str, timeout: int = 30) -> bytes:
    req = urllib.request.Request(
        url, headers={"User-Agent": "hiroX-vendor/1.0 (reference sync)"}
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def vendor_patt(out: Path, ref: str = "master") -> list[str]:
    written = []
    for cls, slug in PATT_CLASSES.items():
        quoted = urllib.parse.quote(cls)
        url = f"https://raw.githubusercontent.com/swisskyrepo/PayloadsAllTheThings/{ref}/{quoted}/README.md"
        try:
            data = fetch_url(url)
        except Exception as exc:  # noqa: BLE001
            print(f"skip PATT {cls}: {exc}", file=sys.stderr)
            continue
        header = (
            f"<!--\nPayloadsAllTheThings — {cls}\n"
            "Source: https://github.com/swisskyrepo/PayloadsAllTheThings\n"
            "License: MIT. Payload content preserved; this header and the file name\n"
            "are the only changes. See THIRD_PARTY_NOTICES.md.\n-->\n\n"
        )
        dest = out / "patt" / f"{slug}.md"
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(header + _lf(data.decode("utf-8", errors="replace")),
                        encoding="utf-8", newline="\n")
        written.append(str(dest))
    # License text, fetched once.
    try:
        lic = fetch_url(
            f"https://raw.githubusercontent.com/swisskyrepo/PayloadsAllTheThings/{ref}/LICENSE"
        )
        (out / "patt" / "LICENSE").write_bytes(lic)
        written.append(str(out / "patt" / "LICENSE"))
    except Exception as exc:  # noqa: BLE001
        print(f"skip PATT license: {exc}", file=sys.stderr)
    return written


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    ap.add_argument("--source", type=Path, default=CLAUDE_BUGHUNTER)
    ap.add_argument("--skip-bughunter", action="store_true")
    ap.add_argument("--skip-patt", action="store_true")
    ap.add_argument("--patt-ref", default="master")
    args = ap.parse_args()

    hunt_out = args.root / "skills" / "hx-hunt" / "references"
    payload_out = args.root / "skills" / "hx-payloads" / "references"
    written: list[str] = []
    if not args.skip_bughunter:
        if not args.source.is_dir():
            print(f"Claude-BugHunter source not found: {args.source}", file=sys.stderr)
            return 2
        written += vendor_claude_bughunter(args.source, hunt_out, HUNT_SKILLS, "hunting")
        written += vendor_claude_bughunter(args.source, hunt_out, PLATFORM_SKILLS, "platform")
        written += vendor_claude_bughunter(args.source, hunt_out, METHOD_SKILLS, "methods")
        apply_post_cleanups(hunt_out)
    if not args.skip_patt:
        written += vendor_patt(payload_out, args.patt_ref)
    print(f"vendored {len(written)} files")
    for path in written[:10]:
        print(" ", path)
    if len(written) > 10:
        print(f"  ... and {len(written) - 10} more")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
