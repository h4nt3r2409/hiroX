#!/usr/bin/env python3
"""Fetch PayloadsAllTheThings for local hiroX reference use.

Default: a shallow, sparse clone of the high-value payload classes.
`--full`: the complete repository (larger).
Fallback: if git is unavailable, fetch the selected README files with urllib.

PayloadsAllTheThings is MIT-licensed.
Source: https://github.com/swisskyrepo/PayloadsAllTheThings
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import urllib.parse
import urllib.request
from pathlib import Path

REPO = "https://github.com/swisskyrepo/PayloadsAllTheThings.git"
SELECTED = [
    "XSS Injection", "SQL Injection", "Server Side Request Forgery",
    "Server Side Template Injection", "File Inclusion", "Directory Traversal",
    "Command Injection", "XXE Injection", "Open Redirect", "JSON Web Token",
    "Insecure Deserialization", "Upload Insecure Files", "NoSQL Injection",
    "GraphQL Injection", "LDAP Injection", "CRLF Injection",
    "Web Cache Deception", "Request Smuggling", "Business Logic Errors",
    "Race Condition", "CORS Misconfiguration", "Cross-Site Request Forgery",
    "Clickjacking", "Account Takeover", "OAuth Misconfiguration",
    "SAML Injection", "Mass Assignment", "Prototype Pollution",
    "API Key Leaks", "Insecure Direct Object References", "Web Sockets",
    "Client Side Path Traversal", "DOM Clobbering", "HTTP Parameter Pollution",
    "Insecure Source Code Management", "Brute Force Rate Limit",
    "Hidden Parameters", "Virtual Hosts", "Type Juggling", "Zip Slip",
    "XSLT Injection", "ORM Leak", "Insecure Randomness", "Dependency Confusion",
    "Reverse Proxy Misconfigurations", "Tabnabbing", "CSV Injection",
    "XPATH Injection", "Regular Expression", "DNS Rebinding",
    "Encoding Transformations", "Prompt Injection",
]


def run(cmd: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=cwd, text=True, capture_output=True)


def fetch_fallback(dest: Path) -> int:
    dest.mkdir(parents=True, exist_ok=True)
    ok = 0
    for cls in SELECTED:
        url = ("https://raw.githubusercontent.com/swisskyrepo/"
               f"PayloadsAllTheThings/master/{urllib.parse.quote(cls)}/README.md")
        try:
            req = urllib.request.Request(
                url, headers={"User-Agent": "hiroX-fetch/1.0"})
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = resp.read()
            out = dest / cls / "README.md"
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(data)
            ok += 1
        except Exception as exc:  # noqa: BLE001
            print(f"skip {cls}: {exc}", file=sys.stderr)
    print(f"fetched {ok}/{len(SELECTED)} README files into {dest}")
    return 0 if ok else 1


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dest", type=Path,
                    default=Path.home() / ".hirox" / "refs" / "payloadsallthethings")
    ap.add_argument("--ref", default="master")
    ap.add_argument("--full", action="store_true", help="clone the whole repository")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--force", action="store_true", help="replace an existing clone")
    args = ap.parse_args()
    dest = args.dest.expanduser()

    if args.dry_run:
        print(f"would clone {REPO} ({'full' if args.full else 'sparse'}) into {dest}")
        if not args.full:
            print("would sparse-checkout: " + ", ".join(SELECTED[:8]) + ", ...")
        return 0

    if dest.exists() and any(dest.iterdir()):
        if not args.force:
            print(f"destination exists: {dest} (use --force to replace)")
            return 2
        shutil.rmtree(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)

    if shutil.which("git"):
        cmd = ["git", "clone", "--depth", "1", "--branch", args.ref,
               "--filter=blob:none"]
        if not args.full:
            cmd += ["--sparse"]
        cmd += [REPO, str(dest)]
        result = run(cmd)
        if result.returncode != 0:
            print(result.stderr.strip(), file=sys.stderr)
            print("git clone failed; using README fallback", file=sys.stderr)
            return fetch_fallback(dest)
        if not args.full:
            sparse = run(["git", "sparse-checkout", "set", *SELECTED], cwd=dest)
            if sparse.returncode != 0:
                print(sparse.stderr.strip(), file=sys.stderr)
                return sparse.returncode
            # License is at the root and may be excluded by sparse checkout.
            lic = run(["git", "sparse-checkout", "add", "LICENSE"], cwd=dest)
            if lic.returncode != 0:
                print(lic.stderr.strip(), file=sys.stderr)
        print(f"cloned PayloadsAllTheThings into {dest}")
        print("set HX_PATT_ROOT to this path if it is not the default")
        return 0

    print("git not found; using README fallback", file=sys.stderr)
    return fetch_fallback(dest)


if __name__ == "__main__":
    raise SystemExit(main())
