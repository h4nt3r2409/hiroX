#!/usr/bin/env python3
"""hiroX CLI - file-backed blackboard for phased bug bounty hunting.

No third-party dependencies. No network access. The workspace is the source of
truth; every command reads and writes plain JSON/JSONL under it.

Exit codes:
  0  ok
  2  scope denied / out of scope
  3  phase or finding gate failed
  4  validation error
  5  usage error
"""
from __future__ import annotations

import argparse
import contextlib
import fnmatch
import ipaddress
import json
import os
import posixpath
import re
import shutil
import sys
import tempfile
import threading
import time
import urllib.parse
import uuid
from urllib.parse import parse_qsl, urlsplit
from datetime import datetime, timezone
from pathlib import Path

SCHEMA_VERSION = "hirox/1"

# class key -> (human label, eligible surfaces)
CLASSES: dict[str, tuple[str, set[str]]] = {
    "infra": ("Infrastructure & exposure", {"host"}),
    "cors": ("CORS", {"api", "html"}),
    "csrf": ("CSRF", {"html", "auth"}),
    "clickjacking": ("Clickjacking", {"html"}),
    "open-redirect": ("Open redirect", {"redirect", "html"}),
    "host-header": ("Host header injection", {"html", "api"}),
    "cache": ("Cache poisoning / deception", {"html", "api"}),
    "smuggling": ("HTTP request smuggling", {"api"}),
    "auth-bypass": ("Auth bypass", {"auth", "api", "admin", "payment", "graphql"}),
    "session": ("Session management", {"auth", "api"}),
    "mfa": ("MFA bypass", {"auth"}),
    "ato": ("Account takeover", {"auth", "api"}),
    "forgot-password": ("Password reset", {"auth"}),
    "oauth": ("OAuth / OIDC", {"auth"}),
    "saml": ("SAML / SSO", {"auth"}),
    "jwt": ("JWT crypto", {"api", "auth"}),
    "access-control": ("Access control / IDOR",
                       {"api", "admin", "html", "payment", "upload", "graphql"}),
    "mass-assignment": ("Mass assignment", {"api"}),
    "api-misconfig": ("API misconfiguration", {"api"}),
    "graphql": ("GraphQL", {"graphql"}),
    "grpc": ("gRPC", {"api"}),
    "websocket": ("WebSocket", {"websocket"}),
    "xss": ("XSS", {"html"}),
    "dom": ("DOM XSS / clobbering / postMessage", {"html"}),
    "html-injection": ("HTML injection", {"html"}),
    "ssti": ("SSTI", {"html", "api"}),
    "sqli": ("SQL injection", {"api", "html"}),
    "nosqli": ("NoSQL injection", {"api"}),
    "ldap": ("LDAP / XPath injection", {"api", "auth"}),
    "command-injection": ("Command injection", {"api"}),
    "xxe": ("XXE", {"api", "upload"}),
    "deserialization": ("Deserialization", {"api"}),
    "lfi": ("LFI / path traversal", {"api", "html"}),
    "ssrf": ("SSRF", {"api", "upload"}),
    "file-upload": ("File upload", {"upload"}),
    "rce": ("RCE", {"api", "upload"}),
    "business-logic": ("Business logic", {"payment", "api", "html"}),
    "race": ("Race conditions", {"payment", "api"}),
    "payment": ("Payment / financial", {"payment"}),
    "secret-leak": ("Secret / source leak", {"host", "html", "artifact"}),
    "subdomain-takeover": ("Subdomain takeover", {"host"}),
    "cloud-misconfig": ("Cloud / infra misconfig", {"host", "service"}),
}

CLASS_ALIASES = {
    "idor": "access-control",
    "access": "access-control",
    "authz": "access-control",
    "directory-traversal": "lfi",
    "path-traversal": "lfi",
    "request-smuggling": "smuggling",
    "cache-deception": "cache",
    "cache-poison": "cache",
    "account-takeover": "ato",
    "password-reset": "forgot-password",
    "oauth-misconfig": "oauth",
    "saml-injection": "saml",
    "jwt-crypto": "jwt",
    "api-key-leaks": "secret-leak",
    "source-leak": "secret-leak",
    "dom-clobbering": "dom",
    "postmessage": "dom",
    "sql-injection": "sqli",
    "nosql-injection": "nosqli",
    "xpath": "ldap",
    "ldap-injection": "ldap",
    "crlf": "smuggling",
    "http-parameter-pollution": "api-misconfig",
    "hidden-parameters": "api-misconfig",
    "prototype-pollution": "api-misconfig",
    "brute-force": "auth-bypass",
    "rate-limit": "auth-bypass",
    "captcha-bypass": "auth-bypass",
    "subdomain": "subdomain-takeover",
    "takeover": "subdomain-takeover",
    "cloud": "cloud-misconfig",
    "exposure": "infra",
}


def norm_class(value: str) -> str:
    key = value.strip().lower()
    key = CLASS_ALIASES.get(key, key)
    if key not in CLASSES:
        raise BfError(f"unknown class: {value} "
                      f"(known: {', '.join(sorted(CLASSES))})")
    return key

PHASES = [
    "p00", "p01", "p02", "p03", "p04", "p05", "p06", "p07", "p08",
    "p08a", "p09", "p10",
]
PHASE_ALIASES = {
    "0": "p00", "00": "p00", "1": "p01", "01": "p01", "2": "p02", "02": "p02",
    "3": "p03", "03": "p03", "4": "p04", "04": "p04", "4b": "p04",
    "5": "p05", "05": "p05", "5b": "p05", "6": "p06", "06": "p06",
    "7": "p07", "07": "p07", "8": "p08", "08": "p08", "8a": "p08a",
    "08a": "p08a", "9": "p09", "09": "p09", "10": "p10",
}
SEVERITIES = ["CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO"]
FINDING_STATUSES = ("candidate", "dig", "validated", "verified",
                    "needs_evidence", "passed", "rejected", "duplicate")
VERDICTS = {"tested", "blocked", "not_applicable", "partial"}
# "partial" records unfinished work; it never closes a class or an operation.
TERMINAL_VERDICTS = {"tested", "blocked", "not_applicable"}
DECISIONS = {"DIG", "CANDIDATE", "NA", "MERGED"}
SURFACES = {"api", "html", "auth", "admin", "upload", "graphql", "websocket",
            "payment", "redirect", "host", "service", "artifact"}
SUPPORTED_TEMPLATES = ("generic", "hackerone", "bugcrowd", "intigriti", "immunefi")

REPORT_HEADINGS = [
    "summary", "affected asset", "severity", "prerequisites",
    "steps to reproduce", "proof of concept", "evidence", "impact",
    "remediation", "references",
]
REPORT_ALIASES = {
    "vulnerability details": "summary",
    "description": "summary",
    "reproduction steps": "steps to reproduce",
    "reproduction": "steps to reproduce",
    "business impact": "impact",
    "proof": "proof of concept",
    "affected assets": "affected asset",
    "asset": "affected asset",
    "endpoint": "affected asset",
    "severity rating": "severity",
    "impact statement": "impact",
    "remediation steps": "remediation",
}

HEDGING = [
    "could potentially", "may allow", "might allow", "possibly allow",
    "can potentially", "could possibly",
]


class BfError(Exception):
    def __init__(self, message: str, code: int = 4):
        super().__init__(message)
        self.code = code


# ---------------------------------------------------------------------------
# paths, IO, ids
# ---------------------------------------------------------------------------

def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def ws_from(args) -> Path:
    explicit = getattr(args, "workspace", None)
    if explicit:
        return Path(explicit).expanduser().resolve()
    cwd = Path.cwd().resolve()
    # Walk up from the current directory to the nearest enclosing workspace.
    # Commands then work from inside a workspace subdirectory such as
    # dig/<SEVERITY>-<slug>/vN/, raw/, hunt/, or reports/. A local workspace
    # always beats a stale $HX_WORKSPACE inherited from another program.
    for candidate in (cwd, *cwd.parents):
        if (candidate / "engagement.json").is_file():
            return candidate
    env_ws = os.environ.get("HX_WORKSPACE")
    if env_ws:
        return Path(env_ws).expanduser().resolve()
    return cwd


def ensure_ws(ws: Path) -> dict:
    path = ws / "engagement.json"
    if not path.is_file():
        raise BfError(f"not a hiroX workspace: {ws} (run `hx init`)")
    return load_json(path, {})


def load_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default
    except json.JSONDecodeError as exc:
        raise BfError(f"invalid JSON in {path}: {exc}") from exc


def _atomic_write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        dir=str(path.parent), prefix="." + path.name + ".", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as fh:
            fh.write(text)
            fh.flush()
            os.fsync(fh.fileno())
        try:
            os.replace(tmp_name, path)
        except PermissionError:
            # Windows: a reader holding the target open blocks the replace.
            # Brief retry, then a clean error instead of a traceback.
            for _ in range(20):
                time.sleep(0.05)
                try:
                    os.replace(tmp_name, path)
                    break
                except PermissionError:
                    continue
            else:
                raise BfError(
                    f"could not replace {path}: it is open in another process "
                    "(close it and retry)", 4)
    except BaseException:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def save_json(path: Path, obj) -> None:
    _atomic_write(path, json.dumps(obj, indent=2, ensure_ascii=False) + "\n")


def read_jsonl(path: Path) -> list[dict]:
    if not path.is_file():
        return []
    rows = []
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError as exc:
            raise BfError(f"{path}:{n}: invalid JSON: {exc}") from exc
    return rows


def write_jsonl(path: Path, rows: list[dict]) -> None:
    _atomic_write(
        path,
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows),
    )


def append_jsonl(path: Path, row: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")


@contextlib.contextmanager
def _file_lock(lock_path: Path, timeout: float = 30.0):
    """Cross-platform exclusive lockfile using O_CREAT|O_EXCL."""
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    start = time.monotonic()
    delay = 0.01
    fd = None
    token = f"{os.getpid()}:{threading.get_ident()}:{uuid.uuid4().hex}"
    while fd is None:
        if time.monotonic() - start > timeout:
            raise BfError(
                f"timed out waiting for workspace lock: {lock_path} "
                "(another hx command may be stuck; delete the lock if no process is active)",
                4,
            )
        try:
            fd = os.open(str(lock_path), os.O_CREAT | os.O_EXCL | os.O_RDWR)
        except (FileExistsError, PermissionError):
            # PermissionError on Windows means another writer is mid-unlink of
            # the lock; treat it as contention, not failure.
            try:
                age = time.time() - lock_path.stat().st_mtime
            except FileNotFoundError:
                continue
            if age > timeout:
                try:
                    lock_path.unlink()
                except (FileNotFoundError, PermissionError):
                    pass
            time.sleep(delay)
            delay = min(delay * 2, 0.25)
    try:
        try:
            os.write(fd, token.encode("ascii", "replace"))
            os.fsync(fd)
        except OSError:
            pass
        yield
    finally:
        try:
            os.close(fd)
        except OSError:
            pass
        try:
            # Release only while this creator still owns the file. On POSIX a
            # stale reclaim can swap it; deleting another owner's lock would
            # let a third writer in.
            if lock_path.read_text(encoding="ascii", errors="replace") == token:
                lock_path.unlink()
        except (FileNotFoundError, PermissionError, OSError):
            pass


@contextlib.contextmanager
def workspace_lock(ws: Path, timeout: float = 30.0):
    """Cross-platform exclusive lock for a workspace's mutating commands."""
    with _file_lock(ws / "blackboard" / ".lock", timeout=timeout):
        yield


def _registry_path() -> Path:
    base = Path(os.environ.get("HX_HOME") or (Path.home() / ".hirox")).expanduser()
    return base / "workspaces.json"


def register_workspace(ws: Path, eng: dict) -> None:
    """Record a workspace in ~/.hirox/workspaces.json (best-effort)."""
    reg_path = _registry_path()
    try:
        with _file_lock(reg_path.parent / ".registry.lock", timeout=10.0):
            data = load_json(reg_path, {"schema": "hirox/workspaces/v1", "workspaces": []})
            entries = data.setdefault("workspaces", [])
            norm_ws = os.path.normcase(str(ws.resolve()))
            entries = [
                e for e in entries
                if os.path.normcase(str(Path(e.get("workspace", "")).resolve())) != norm_ws
            ]
            entries.append({
                "name": eng.get("name", ""),
                "target": eng.get("target", ""),
                "platform": eng.get("platform", ""),
                "workspace": str(ws.resolve()),
                "updated_at": now(),
            })
            data["workspaces"] = entries
            save_json(reg_path, data)
    except (OSError, BfError):
        return


def next_id(rows: list[dict], prefix: str) -> str:
    top = 0
    for row in rows:
        rid = str(row.get("id", ""))
        m = re.fullmatch(re.escape(prefix) + r"-(\d+)", rid)
        if m:
            top = max(top, int(m.group(1)))
    return f"{prefix}-{top + 1:03d}"


def event(ws: Path, etype: str, message: str, **data) -> None:
    eng = load_json(ws / "engagement.json", {})
    append_jsonl(ws / "blackboard" / "events.jsonl", {
        "ts": now(),
        "phase": eng.get("phase", ""),
        "type": etype,
        "message": message,
        "data": data,
    })


def norm_phase(value: str) -> str:
    v = value.strip().lower()
    if v in PHASES:
        return v
    if v in PHASE_ALIASES:
        return PHASE_ALIASES[v]
    raise BfError(f"unknown phase: {value}", 5)


def slugify(text: str, limit: int = 48) -> str:
    s = re.sub(r"[^a-zA-Z0-9]+", "-", text.lower()).strip("-")
    return (s[:limit].rstrip("-") or "finding")


def clean_shape(value: str) -> str:
    """Undo MSYS/Git-Bash path conversion of URL-path arguments on Windows.

    Git Bash rewrites a bare `/v1/users/{id}` argument into a Windows path such
    as `C:/Program Files/Git/v1/users/{id}`. Shapes are URL paths, never local
    paths, so recover the suffix when the artifact is unmistakable.
    """
    s = str(value).strip()
    m = re.match(r"^[A-Za-z]:[\\/].*?[\\/]Git[\\/](.+)$", s)
    if m:
        return "/" + m.group(1).replace("\\", "/").lstrip("/")
    if not s or s in ("global", "*"):
        return s
    if s.startswith(("/", "?", "**")) or "://" in s:
        return s
    return "/" + s


# ---------------------------------------------------------------------------
# scope
# ---------------------------------------------------------------------------

def parse_scope_file(path: Path) -> tuple[list[dict], list[dict]]:
    allow, deny = [], []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        low = line.lower()
        if low.startswith(("allow:", "in:")):
            allow.append({"pattern": line.split(":", 1)[1].strip(), "note": ""})
        elif low.startswith(("deny:", "out:", "exclude:")):
            deny.append({"pattern": line.split(":", 1)[1].strip(), "note": ""})
        elif line.startswith("+"):
            allow.append({"pattern": line[1:].strip(), "note": ""})
        elif line.startswith("-"):
            deny.append({"pattern": line[1:].strip(), "note": ""})
        else:
            allow.append({"pattern": line, "note": ""})
    return allow, deny


def _host_of(target: str) -> tuple[str, str]:
    t = target.strip()
    if "://" in t:
        rest = t.split("://", 1)[1]
        host = rest.split("/", 1)[0].split("?", 1)[0].split("#", 1)[0]
        if "@" in host:
            host = host.rsplit("@", 1)[1]
        if host.startswith("["):
            host = host.split("]", 1)[0].lstrip("[")
        else:
            host = host.split(":", 1)[0]
        return host.lower(), t
    host = t.split("/", 1)[0].split(":", 1)[0].lower()
    return host, t


def host_of_url(url: str) -> str:
    return _host_of(url)[0]


def _url_parts(value: str):
    """Parse a value as a URL. Returns None when it has no scheme."""
    v = value.strip()
    if "://" not in v:
        return None
    try:
        parts = urlsplit(v)
    except ValueError:
        return None
    if not parts.scheme or not parts.hostname:
        return None
    return parts


_PATH_ENCODED_SEP = re.compile(r"%2f|%5c|%2e", re.I)
_PERCENT_ESCAPE = re.compile(r"%[0-9a-fA-F]{2}")


def _safe_url_path(path: str) -> str:
    """Decode and normalize a URL path for boundary comparison.

    A path is rejected outright when its decoded form contains an encoded
    separator, a matrix/param separator (`;`), a backslash, a `..` segment,
    or an encoding layer that keeps changing after repeated decoding. That is
    deliberately conservative: a scope check must not authorize a path the
    origin might resolve somewhere else.
    """
    raw = path or "/"
    current = raw
    for _ in range(5):
        if "\\" in current or ";" in current:
            raise ValueError("unsafe path separator")
        if re.search(r"(^|/)\.\.($|/)", current):
            raise ValueError("path traversal")
        if _PATH_ENCODED_SEP.search(current):
            raise ValueError("encoded path metacharacter")
        decoded = urllib.parse.unquote(current)
        if decoded == current:
            break
        current = decoded
    else:
        raise ValueError("path encoding did not stabilize")
    # Anything still looking like a percent-escape is unresolvable; reject it
    # rather than guess how the origin will interpret it.
    if _PERCENT_ESCAPE.search(current):
        raise ValueError("unresolved percent escape")
    normalized = posixpath.normpath("/" + current.lstrip("/"))
    return "/" if normalized == "/." else normalized


def _normalized_path(path: str):
    try:
        return _safe_url_path(path)
    except ValueError:
        return None


def _url_matches_rule(rule: str, target: str) -> bool:
    """A URL-prefix scope rule matches a target only when scheme, host, port,
    and a normalized path boundary all match.

    `https://acme.com` does NOT authorize `https://acme.com.evil.com`.
    `https://app.acme.com/app` does NOT authorize `.../app-admin` or
    `.../app/../admin`.
    """
    rule_parts = _url_parts(rule)
    target_parts = _url_parts(target)
    if rule_parts is None or target_parts is None:
        return False
    if rule_parts.scheme.lower() != target_parts.scheme.lower():
        return False
    rule_host = (rule_parts.hostname or "").lower()
    target_host = (target_parts.hostname or "").lower()
    if rule_host != target_host:
        return False
    default_ports = {"http": 80, "https": 443, "ws": 80, "wss": 443}
    try:
        rule_port = rule_parts.port or default_ports.get(rule_parts.scheme.lower(), 80)
        target_port = target_parts.port or default_ports.get(target_parts.scheme.lower(), 80)
    except ValueError:
        return False
    if rule_port != target_port:
        return False
    rule_path = _normalized_path(rule_parts.path)
    target_path = _normalized_path(target_parts.path)
    if rule_path is None or target_path is None:
        return False
    if rule_path == "/":
        return True
    return target_path == rule_path or target_path.startswith(rule_path.rstrip("/") + "/")


def _match_one(pattern: str, host: str, target: str) -> bool:
    p = pattern.strip()
    if not p:
        return False
    if p.startswith("regex:"):
        try:
            return re.search(p[6:], target, re.I) is not None
        except re.error:
            return False
    if p.startswith("!"):
        return False
    if "://" in p:
        # A URL-prefix rule is a path-scoped authorization: scheme, host, port,
        # and normalized path boundary must all match.
        return _url_matches_rule(p, target)
    if "/" in p and re.fullmatch(r"[0-9a-fA-F:.]+/\d+", p):
        try:
            net = ipaddress.ip_network(p, strict=False)
            return ipaddress.ip_address(host) in net
        except ValueError:
            return False
    if p.startswith("*."):
        apex = p[2:].lower()
        return host.endswith("." + apex) and host != apex
    if "*" in p or "?" in p or "[" in p:
        return fnmatch.fnmatch(host, p.lower())
    return host == p.lower()


def check_scope(eng: dict, target: str) -> tuple[bool, str, dict | None]:
    scope = eng.get("scope", {})
    allow = scope.get("allow", [])
    deny = scope.get("deny", [])
    host, full = _host_of(target)
    # Fail closed on unsafe URL paths before any rule is evaluated. Otherwise a
    # path-scoped DENY rule returns False for a path it cannot normalize, and a
    # broader host ALLOW rule would authorize the request.
    parts = _url_parts(full)
    if parts is not None and _normalized_path(parts.path) is None:
        return False, "denied: unsafe path in target", None
    for rule in deny:
        pat = str(rule.get("pattern", ""))
        if pat.startswith("!"):
            continue
        if _match_one(pat, host, full):
            return False, f"denied by rule: {pat}", rule
    for rule in allow:
        pat = str(rule.get("pattern", ""))
        if pat.startswith("!"):
            if _match_one(pat[1:], host, full):
                return False, f"denied by negated allow rule: {pat}", rule
            continue
        if _match_one(pat, host, full):
            return True, f"allowed by rule: {pat}", rule
    if not allow:
        return False, "no allow rules (default deny)", None
    return False, "no allow rule matched (default deny)", None


def render_scope_md(ws: Path, eng: dict) -> None:
    scope = eng.get("scope", {})
    lines = ["# Scope - " + str(eng.get("name") or eng.get("target") or "target"), ""]
    lines += [f"Target: `{eng.get('target', '')}`", ""]
    lines.append("## In scope")
    allow = scope.get("allow", [])
    lines += [f"- `{r.get('pattern', '')}`" + (f" - {r['note']}" if r.get("note") else "")
              for r in allow] or ["- (none)"]
    lines += ["", "## Out of scope"]
    deny = scope.get("deny", [])
    lines += [f"- `{r.get('pattern', '')}`" + (f" - {r['note']}" if r.get("note") else "")
              for r in deny] or ["- (none)"]
    lines += ["", "_Generated by `hx`; authoritative rules live in "
              "`engagement.json`. Use `hx scope add|remove` to change them._", ""]
    (ws / "SCOPE.md").write_text("\n".join(lines), encoding="utf-8")


def _persist_scope(ws: Path, eng: dict, etype: str, message: str, **data) -> None:
    eng["updated_at"] = now()
    save_json(ws / "engagement.json", eng)
    render_scope_md(ws, eng)
    event(ws, etype, message, **data)


def cmd_scope(args) -> int:
    ws = ws_from(args)
    eng = ensure_ws(ws)
    if args.scope_cmd == "add":
        with workspace_lock(ws):
            eng = ensure_ws(ws)
            scope = eng.setdefault("scope", {"allow": [], "deny": []})
            bucket = "allow" if args.allow else "deny"
            pat = (args.allow or args.deny).strip()
            if any(r.get("pattern") == pat for r in scope.setdefault(bucket, [])):
                print(f"already present in {bucket}: {pat}")
                return 0
            scope[bucket].append({"pattern": pat, "note": args.note or ""})
            _persist_scope(ws, eng, "scope", f"scope {bucket} added", pattern=pat)
        print(f"added {bucket}: {pat}")
        print("scope synced to SCOPE.md")
        return 0
    if args.scope_cmd == "remove":
        with workspace_lock(ws):
            eng = ensure_ws(ws)
            scope = eng.setdefault("scope", {"allow": [], "deny": []})
            bucket = "allow" if args.allow else "deny"
            pat = (args.allow or args.deny).strip()
            before = scope.setdefault(bucket, [])
            after = [r for r in before if r.get("pattern") != pat]
            if len(after) == len(before):
                raise BfError(f"rule not present in {bucket}: {pat}", 4)
            scope[bucket] = after
            _persist_scope(ws, eng, "scope", f"scope {bucket} removed", pattern=pat)
        print(f"removed {bucket}: {pat}")
        print("scope synced to SCOPE.md")
        return 0
    if args.scope_cmd == "list":
        scope = eng.get("scope", {})
        print("ALLOW")
        for r in scope.get("allow", []) or ["(none)"]:
            print("  " + (r.get("pattern", "") if isinstance(r, dict) else str(r)))
        print("DENY")
        for r in scope.get("deny", []) or ["(none)"]:
            print("  " + (r.get("pattern", "") if isinstance(r, dict) else str(r)))
        return 0
    if args.scope_cmd == "check":
        ok, reason, rule = check_scope(eng, args.target)
        if args.json:
            print(json.dumps({"target": args.target, "in_scope": ok, "reason": reason,
                              "rule": rule}, indent=2))
        else:
            print(f"{'ALLOW' if ok else 'DENY'}  {args.target}  ({reason})")
        return 0 if ok else 2
    raise BfError("scope subcommand required", 5)


# ---------------------------------------------------------------------------
# init / status / brief
# ---------------------------------------------------------------------------

WORKSPACE_DIRS = [
    "blackboard", "raw", "raw/js", "raw/responses", "raw/api-specs",
    "raw/evidence", "raw/browser", "hunt", "reports", "dig", "sensitive",
    "evidence",
]
WORKSPACE_FILES = {
    "goals.json": {"schema": "hirox/goals/v1", "goals": []},
}
WORKSPACE_JSONL = [
    "constraints.jsonl", "assets.jsonl", "operations.jsonl", "intents.jsonl",
    "coverage.jsonl", "findings.jsonl", "events.jsonl",
]

GITIGNORE = """# hiroX workspace - target data is private.
engagement.json
SCOPE.md
STATE.md
STATE.json
sensitive/
raw/
dig/
blackboard/
reports/
hunt/
evidence/
*.har
*.flow
*.pcap
"""


def cmd_init(args) -> int:
    # `init` targets --workspace or the current directory directly. It never
    # walks up to an ancestor workspace, so initializing inside a subfolder of
    # an existing workspace cannot mutate the parent engagement.
    explicit = getattr(args, "workspace", None)
    ws = Path(explicit).expanduser().resolve() if explicit else Path.cwd().resolve()
    eng_path = ws / "engagement.json"
    if eng_path.exists() and not args.force:
        raise BfError(f"workspace already initialized: {ws} (use --force to overwrite)")
    if not args.force:
        if ws == Path.home().resolve():
            raise BfError(
                f"refusing to initialize a hiroX workspace directly in home directory: {ws} "
                f"(pass `--workspace <dir>` to create a dedicated engagement folder, "
                f"or `--force` to override)")
        if (ws / ".git").exists() and not eng_path.exists():
            raise BfError(
                f"refusing to initialize a hiroX workspace inside an existing git repository: {ws} "
                f"(pass `--workspace <dir>` to create a dedicated engagement folder, "
                f"or `--force` to override)")
    for d in WORKSPACE_DIRS:
        (ws / d).mkdir(parents=True, exist_ok=True)
    for name, default in WORKSPACE_FILES.items():
        p = ws / "blackboard" / name
        if not p.exists() or args.force:
            save_json(p, default)
    for name in WORKSPACE_JSONL:
        p = ws / "blackboard" / name
        if not p.exists() or args.force:
            p.write_text("", encoding="utf-8")
    if not (ws / ".gitignore").exists() or args.force:
        (ws / ".gitignore").write_text(GITIGNORE, encoding="utf-8")

    allow, deny = [], []
    if args.scope_file:
        sp = Path(args.scope_file)
        if not sp.is_absolute():
            sp = ws / sp
        if not sp.is_file():
            raise BfError(f"scope file not found: {sp}")
        allow, deny = parse_scope_file(sp)
        shutil.copyfile(sp, ws / "SCOPE.md")
    target_norm = host_of_url(args.target) or args.target.strip().lower()
    parsed_target = _url_parts(args.target)
    if parsed_target is not None:
        # A root URL becomes a host rule; a URL with a real path keeps the path
        # so `hx init --target https://acme.com/app` does not broaden scope.
        if _normalized_path(parsed_target.path) != "/":
            target_norm = args.target.strip()
    if not allow and not deny:
        allow = [{"pattern": target_norm, "note": "initial target; expand from the program brief"}]
    eng = {
        "schema": SCHEMA_VERSION,
        "name": args.name,
        "target": args.target,
        "target_norm": target_norm,
        "display": args.display or args.target,
        "platform": args.platform or "",
        "handle": args.handle or "",
        "mode": args.mode or "bug-bounty",
        "phase": "p00",
        "phase_status": "not_started",
        "access_mode": "UNKNOWN",
        "workspace": str(ws),
        "created_at": now(),
        "updated_at": now(),
        "scope": {"allow": allow, "deny": deny},
        "limits": {"soft_deadline": None, "hard_deadline": None, "max_workers": 4},
    }
    save_json(eng_path, eng)
    # `hx init` always mirrors the starter scope; later edits go through
    # `hx scope add/remove`, which re-sync. A custom --scope-file is copied above
    # and re-rendered here from the parsed rules.
    render_scope_md(ws, eng)
    register_workspace(ws, eng)
    event(ws, "init", "workspace initialized", target=args.target)
    print(f"initialized hiroX workspace: {ws}")
    print(f"target: {args.target}  scope rules: {len(allow)} allow / {len(deny)} deny")
    print("next: review SCOPE.md, then `hx phase start p00`")
    return 0


def coverage_gaps(ws: Path) -> dict:
    ops = read_jsonl(ws / "blackboard" / "operations.jsonl")
    rows = read_jsonl(ws / "blackboard" / "coverage.jsonl")
    exclusions = read_jsonl(ws / "raw" / "orphan-exclusions.jsonl")
    terminal = [r for r in rows if r.get("verdict") in TERMINAL_VERDICTS]
    classes_seen = {r.get("class") for r in terminal}
    class_gaps = [c for c in CLASSES if c not in classes_seen]

    def op_host(op: dict) -> str:
        return str(op.get("host") or host_of_url(str(op.get("url", "")))).lower()

    def op_shape(op: dict) -> str:
        return str(op.get("shape") or op.get("url", ""))

    def covers(row: dict, host: str, shape: str) -> bool:
        if row.get("shape") != shape:
            return False
        row_host = str(row.get("host") or "").lower()
        return row_host in ("", host)

    def excluded(op: dict) -> bool:
        host, shape = op_host(op), op_shape(op)
        for ex in exclusions:
            if str(ex.get("shape") or "") != shape:
                continue
            ex_host = str(ex.get("host") or "").lower()
            if ex_host in ("", host):
                return True
        return False

    untested_ops = []
    for op in ops:
        if excluded(op):
            continue
        if not any(covers(r, op_host(op), op_shape(op)) for r in terminal):
            untested_ops.append(op)
    strict_cells = []
    for op in ops:
        if excluded(op):
            continue
        op_surfaces = infer_surfaces(op)
        host, shape = op_host(op), op_shape(op)
        for cls, (_, surfaces) in CLASSES.items():
            eligible = [s for s in op_surfaces if s in surfaces]
            if not eligible:
                continue
            hit = any(
                r.get("class") == cls and covers(r, host, shape)
                for r in terminal
            )
            if not hit:
                strict_cells.append({"class": cls, "host": host,
                                     "shape": shape,
                                     "surface": ",".join(eligible)})
    return {
        "class_gaps": class_gaps,
        "untested_ops": untested_ops,
        "strict_cells": strict_cells,
        "operations": len(ops),
        "coverage_rows": len(rows),
        "terminal_rows": len(terminal),
    }


def cmd_access(args) -> int:
    ws = ws_from(args)
    eng = ensure_ws(ws)
    if args.access_cmd == "set":
        mode = args.mode.upper()
        if mode not in ("RICH", "PARTIAL", "UNAUTH"):
            raise BfError("mode must be RICH, PARTIAL, or UNAUTH")
        with workspace_lock(ws):
            eng = ensure_ws(ws)
            eng["access_mode"] = mode
            eng["updated_at"] = now()
            save_json(ws / "engagement.json", eng)
            event(ws, "access", "access mode recorded", mode=mode)
        print(f"access mode: {mode}")
        return 0
    print(eng.get("access_mode", "UNKNOWN"))
    return 0


def cmd_status(args) -> int:
    ws = ws_from(args)
    eng = ensure_ws(ws)
    gate_phase = norm_phase(args.phase) if args.phase else eng.get("phase", "p00")
    gate_fails = GATES.get(gate_phase, lambda w, e: [])(ws, eng)
    goals = load_json(ws / "blackboard" / "goals.json", {}).get("goals", [])
    intents = read_jsonl(ws / "blackboard" / "intents.jsonl")
    findings = read_jsonl(ws / "blackboard" / "findings.jsonl")
    gaps = coverage_gaps(ws)
    open_intents = [i for i in intents if i.get("state") in ("proposed", "claimed", "running")]
    data = {
        "target": eng.get("target"),
        "name": eng.get("name"),
        "phase": eng.get("phase"),
        "phase_status": eng.get("phase_status"),
        "access_mode": eng.get("access_mode"),
        "scope": {
            "allow": len(eng.get("scope", {}).get("allow", [])),
            "deny": len(eng.get("scope", {}).get("deny", [])),
        },
        "goals": {"total": len(goals), "done": sum(1 for g in goals if g.get("status") == "done")},
        "intents": {"open": len(open_intents), "total": len(intents)},
        "operations": gaps["operations"],
        "coverage": {"terminal_rows": gaps["terminal_rows"], "class_gaps": len(gaps["class_gaps"])},
        "findings": {
            s: sum(1 for f in findings if f.get("status") == s)
            for s in FINDING_STATUSES
        },
        "gate": {"phase": gate_phase, "pass": not gate_fails, "failures": gate_fails},
    }
    if args.json:
        print(json.dumps(data, indent=2))
        return 0
    print(f"hiroX - {data['name']} ({data['target']})")
    print(f"phase      {data['phase']} ({data['phase_status']})   access {data['access_mode']}")
    print(f"scope      {data['scope']['allow']} allow / {data['scope']['deny']} deny")
    print(f"goals      {data['goals']['done']}/{data['goals']['total']} done")
    print(f"intents    {data['intents']['open']} open / {data['intents']['total']} total")
    print(f"surface    {data['operations']} operations, {data['coverage']['terminal_rows']} coverage rows")
    print(f"coverage   {data['coverage']['class_gaps']} classes with no terminal verdict")
    fs = ", ".join(f"{k}={v}" for k, v in data["findings"].items() if v) or "none"
    print(f"findings   {fs}")
    if args.phase:
        print(f"gate {gate_phase}  {'PASS' if not gate_fails else 'FAIL'}")
        for f in gate_fails:
            print("  - " + f)
    return 0


def next_actions(ws: Path, eng: dict) -> list[str]:
    actions = []
    scope = eng.get("scope", {})
    if not scope.get("allow"):
        actions.append("Add scope rules: `hx scope add --allow '<pattern>'`")
    ops = read_jsonl(ws / "blackboard" / "operations.jsonl")
    if not ops:
        actions.append("Run phase p00 recon: `hirox` phase-00-recon (no operations recorded yet)")
    access_known = eng.get("access_mode", "UNKNOWN") != "UNKNOWN"
    if not access_known:
        actions.append("Record access mode: run phase p01 access (`hirox`) (RICH / PARTIAL / UNAUTH)")
    gaps = coverage_gaps(ws)
    if ops and gaps["class_gaps"]:
        sample = ", ".join(gaps["class_gaps"][:8])
        actions.append(f"Close coverage classes with no verdict: {sample}")
    coverage_complete = bool(ops) and not gaps["class_gaps"] and not gaps["untested_ops"]
    if (coverage_complete and access_known
            and not (ws / "hunt" / "CLOSEOUT.md").is_file()):
        actions.append("Run phase p03 closeout: write hunt/CLOSEOUT.md and release resources (hirox phase-03-closeout)")

    findings = read_jsonl(ws / "blackboard" / "findings.jsonl")
    untriaged_reports = _untriaged_reports(ws)
    untriaged_findings = [f for f in findings
                          if f.get("status") == "candidate"
                          and not f.get("dig") and not f.get("triage")]
    if untriaged_reports or untriaged_findings:
        n = max(len(untriaged_reports), len(untriaged_findings))
        actions.append(f"{n} untriaged finding(s)/report(s): run phase p06 triage "
                       "(hirox phase-06-triage; see `hx report list --untriaged`)")

    triaged_candidates = [f for f in findings
                          if f.get("status") == "candidate"
                          and (f.get("dig") or f.get("triage"))]
    dig_findings = [f for f in findings if f.get("status") == "dig"]
    if triaged_candidates or dig_findings:
        actions.append(f"{len(triaged_candidates) + len(dig_findings)} finding(s) at "
                       "dig/candidate (triaged): validate and escalate "
                       "(hirox phase 07 validate-escalate)")
    for status, hint in (
        ("validated", "Independently verify (hirox phase 08 verify-escalate)"),
        ("needs_evidence", "Close the recorded evidence gap and re-verify (hirox phases 07/08)"),
        ("verified", "Run the pre-gate pass and final gate (hirox phases 08a and 09)"),
        ("passed", "Run duplicate convergence (hirox phase 10)"),
    ):
        group = [f for f in findings if f.get("status") == status]
        if group:
            actions.append(f"{len(group)} finding(s) at {status}: {hint}")
    if not actions:
        actions.append("No blocking gap. Continue the current phase or open a new goal cycle.")
    return actions


def cmd_next(args) -> int:
    ws = ws_from(args)
    eng = ensure_ws(ws)
    for i, action in enumerate(next_actions(ws, eng), 1):
        print(f"{i}. {action}")
    return 0


def cmd_brief(args) -> int:
    ws = ws_from(args)
    eng = ensure_ws(ws)
    goals = load_json(ws / "blackboard" / "goals.json", {}).get("goals", [])
    constraints = read_jsonl(ws / "blackboard" / "constraints.jsonl")
    intents = read_jsonl(ws / "blackboard" / "intents.jsonl")
    findings = read_jsonl(ws / "blackboard" / "findings.jsonl")
    events = read_jsonl(ws / "blackboard" / "events.jsonl")
    gaps = coverage_gaps(ws)
    lines = [
        f"# hiroX brief - {eng.get('name')}",
        "",
        f"- target: `{eng.get('target')}`",
        f"- platform: {eng.get('platform') or 'n/a'}  handle: {eng.get('handle') or 'n/a'}",
        f"- phase: **{eng.get('phase')}** ({eng.get('phase_status')})",
        f"- access: **{eng.get('access_mode')}**",
        f"- scope: {len(eng.get('scope', {}).get('allow', []))} allow / "
        f"{len(eng.get('scope', {}).get('deny', []))} deny",
        "",
        "## Constraints",
    ]
    if constraints:
        lines += [f"- [{c.get('type')}] {c.get('text')}" for c in constraints]
    else:
        lines.append("- (none recorded; add operational limits with `hx constraint add`)")
    lines += ["", "## Goals (final results, not steps)"]
    if goals:
        for g in goals:
            lines.append(f"- {g.get('id')} [{g.get('status')}] {g.get('text')}")
    else:
        lines.append("- (none; add with `hx goal add`)")
    lines += ["", "## Open intents"]
    open_intents = [i for i in intents if i.get("state") in ("proposed", "claimed", "running")]
    if open_intents:
        for i in open_intents[-20:]:
            lines.append(f"- {i.get('id')} [{i.get('state')}] {i.get('title')} "
                         f"(lane={i.get('lane', 'hunt')}, class={i.get('class', '')})")
    else:
        lines.append("- (none)")
    lines += ["", "## Coverage"]
    lines.append(f"- operations: {gaps['operations']}, terminal coverage rows: {gaps['terminal_rows']}")
    lines.append(f"- classes with no terminal verdict: {', '.join(gaps['class_gaps']) or 'none'}")
    if gaps["untested_ops"]:
        lines.append("- operations with no coverage row (first 15):")
        for op in gaps["untested_ops"][:15]:
            host = op.get("host") or host_of_url(str(op.get("url", "")))
            lines.append(f"  - {op.get('method', 'GET')} {host}{op.get('shape') or ''}")
    lines += ["", "## Findings"]
    if findings:
        for f in findings:
            lines.append(f"- {f.get('id')} [{f.get('status')}] {f.get('severity')} "
                         f"{f.get('title')} - {f.get('report') or 'no report'}")
    else:
        lines.append("- (none)")
    gate_phase = norm_phase(args.phase) if args.phase else eng.get("phase", "p00")
    gate_fails = GATES.get(gate_phase, lambda w, e: [])(ws, eng)
    lines += ["", f"## Gate {gate_phase}",
              "- " + ("PASS" if not gate_fails else "FAIL")]
    lines += [f"  - {f}" for f in gate_fails]
    lines += ["", "## Recent events"]
    for e in events[-10:]:
        lines.append(f"- {e.get('ts')} {e.get('type')}: {e.get('message')}")
    lines += ["", "## Suggested next actions"]
    lines += [f"{i}. {a}" for i, a in enumerate(next_actions(ws, eng), 1)]
    print("\n".join(lines))
    return 0


# ---------------------------------------------------------------------------
# phase gates
# ---------------------------------------------------------------------------

def _report_files(ws: Path) -> list[Path]:
    reports = ws / "reports"
    if not reports.is_dir():
        return []
    return sorted(reports.glob("REPORT-*.md"))


def _untriaged_reports(ws: Path) -> list[Path]:
    """Reports at reports/ root with no triage block and no finding decision."""
    findings_by_report = {}
    for f in read_jsonl(ws / "blackboard" / "findings.jsonl"):
        rel = f.get("report")
        if rel:
            findings_by_report[str((ws / rel).resolve())] = f
    out = []
    for p in _report_files(ws):
        text = p.read_text(encoding="utf-8", errors="replace")
        finding = findings_by_report.get(str(p.resolve()))
        if "<!-- TRIAGE -->" in text or (finding and finding.get("triage")):
            continue
        out.append(p)
    return out


def latest_report(ws: Path, finding: dict) -> Path | None:
    """Return the highest vN/report.md for a dig finding, else its intake report."""
    dig = finding.get("dig")
    if dig:
        base = ws / dig
        versions = sorted(
            (p for p in base.glob("v*/report.md") if p.is_file()),
            key=lambda p: int(re.search(r"v(\d+)", p.parent.name).group(1))
            if re.search(r"v(\d+)", p.parent.name) else 0,
        )
        if versions:
            return versions[-1]
    report = finding.get("report")
    if report:
        return ws / report
    return None


def _lint_report(path: Path, ws: Path, strict: bool = True) -> tuple[list[str], list[str]]:
    errors, warnings = [], []
    text = path.read_text(encoding="utf-8", errors="replace")
    headings = []
    for line in text.splitlines():
        if line.startswith("## "):
            h = line[3:].strip().lower()
            headings.append(REPORT_ALIASES.get(h, h))
    for required in REPORT_HEADINGS:
        if required not in headings:
            errors.append(f"missing heading: ## {required.title()}")
    template_markers = (
        "One paragraph: what is broken",
        "Attacker starting state:\n",
        "- Victim state:\n",
        "- Required interaction:\n",
        "- Required knowledge:\n",
        "Exact payload, script, or browser steps. Copy-pasteable.",
        "What the attacker actually does: whose data",
        "1-3 concrete fixes: authorization check",
        "METHOD /path HTTP/1.1",
    )
    for token in ("<YOUR", "<INSERT", "<TARGET", "TODO", "TBD", "SCREENSHOT NEEDED"):
        if token in text:
            errors.append(f"unresolved placeholder: {token}")
    for marker in template_markers:
        if marker in text:
            errors.append(f"unfilled template text: {marker.splitlines()[0][:60]}")
    if strict:
        candidates = []
        for m in re.finditer(r"!\[[^\]]*\]\(([^)]+)\)", text):
            candidates.append(m.group(1).strip())
        for m in re.finditer(r"`((?:evidence|screenshots|raw|dig)/[^`]+)`", text):
            candidates.append(m.group(1).strip())
        # Only a local, existing artifact satisfies the evidence requirement.
        # A remote image link is not evidence I captured and must not pass.
        existing = False
        for target in candidates:
            if target.startswith(("http://", "https://", "data:")):
                continue
            if (path.parent / target).exists() or (ws / target).exists():
                existing = True
                break
        if not existing:
            errors.append("no local evidence artifact path that exists "
                          "(image or evidence/raw/dig path)")
    for phrase in HEDGING:
        if phrase in text.lower():
            errors.append(f"hedging phrase (give concrete demonstrated impact): {phrase}")
    jwt_flagged = False
    for line in text.splitlines():
        low = line.strip().lower()
        if (re.match(r"^[-*]?\s*(cookie|set-cookie|authorization)\s*:", low)
                and "redacted" not in low):
            errors.append("unredacted cookie/authorization value in report")
        if (not jwt_flagged
                and re.search(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}", line)):
            errors.append("JWT-shaped value in report; redact it")
            jwt_flagged = True
    severity_line = ""
    m = re.search(r"(?im)^##\s+severity\s*$\s*(?:\n\s*)+([A-Za-z]+)", text)
    if m:
        severity_line = m.group(1).upper()
        if severity_line not in SEVERITIES:
            errors.append(f"severity must be one of {SEVERITIES}, got {severity_line}")
    else:
        errors.append("no bare severity word under ## Severity")
    # Evidence images are a final-package requirement. Early phase gates use
    # strict=False so a report can exist before P07 captures the screenshots.
    if strict:
        for m in re.finditer(r"!\[[^\]]*\]\(([^)]+)\)", text):
            target = m.group(1).strip()
            if target.startswith(("http://", "https://", "data:")):
                continue
            candidates = [path.parent / target, ws / target]
            if not any(c.exists() for c in candidates):
                errors.append(f"evidence image path does not exist: {target}")
    return errors, warnings


def gate_p00(ws: Path, eng: dict) -> list[str]:
    fails = []
    if not eng.get("scope", {}).get("allow"):
        fails.append("no allow rules in scope")
    hosts = ws / "raw" / "scope-hosts.txt"
    if not hosts.is_file() or not hosts.read_text(encoding="utf-8").strip():
        fails.append("raw/scope-hosts.txt missing or empty")
    if not read_jsonl(ws / "blackboard" / "operations.jsonl"):
        fails.append("no operations recorded (hx op add)")
    if not (ws / "hunt" / "phase-00-recon.md").is_file():
        fails.append("hunt/phase-00-recon.md missing")
    return fails


def gate_p01(ws: Path) -> list[str]:
    fails = []
    p = ws / "hunt" / "phase-01-access.md"
    if not p.is_file():
        return ["hunt/phase-01-access.md missing"]
    text = p.read_text(encoding="utf-8", errors="replace")
    m = re.search(r"##\s+ACCESS MODE\s*\n+\s*(RICH|PARTIAL|UNAUTH)", text, re.I)
    if not m:
        fails.append("## ACCESS MODE with RICH|PARTIAL|UNAUTH not found")
    elif m.group(1).upper() != "UNAUTH":
        accounts = ws / "sensitive" / "accounts.md"
        if not accounts.is_file():
            fails.append("access mode is authenticated but sensitive/accounts.md is missing")
    return fails


def gate_p02(ws: Path) -> list[str]:
    fails = []
    gaps = coverage_gaps(ws)
    if not gaps["operations"]:
        fails.append("no operations recorded")
    if gaps["class_gaps"]:
        fails.append("classes with no terminal verdict: " + ", ".join(gaps["class_gaps"]))
    if gaps["untested_ops"]:
        fails.append(f"{len(gaps['untested_ops'])} operation(s) have no coverage row")
    matrix = ws / "hunt" / "phase-02-coverage.md"
    if not matrix.is_file():
        fails.append("hunt/phase-02-coverage.md missing (run `hx coverage matrix --out ...`)")
    else:
        cov = ws / "blackboard" / "coverage.jsonl"
        try:
            if cov.is_file() and cov.stat().st_mtime > matrix.stat().st_mtime + 0.001:
                fails.append("hunt/phase-02-coverage.md is older than the coverage ledger "
                             "(re-run `hx coverage matrix --out hunt/phase-02-coverage.md`)")
        except OSError:
            pass
    for report in _report_files(ws):
        errors, _ = _lint_report(report, ws, strict=False)
        if errors:
            fails.append(f"{report.name} fails lint: {errors[0]}")
    return fails


def gate_p03(ws: Path) -> list[str]:
    fails = []
    closeout = ws / "hunt" / "CLOSEOUT.md"
    if not closeout.is_file():
        fails.append("hunt/CLOSEOUT.md missing")
    gaps = coverage_gaps(ws)
    if gaps["class_gaps"]:
        fails.append("coverage still has class gaps: " + ", ".join(gaps["class_gaps"]))
    for report in _report_files(ws):
        errors, _ = _lint_report(report, ws, strict=False)
        if errors:
            fails.append(f"{report.name}: {errors[0]}")
    return fails


def gate_p06(ws: Path) -> list[str]:
    fails = []
    for report in _report_files(ws):
        text = report.read_text(encoding="utf-8", errors="replace")
        if "<!-- TRIAGE -->" not in text:
            fails.append(f"{report.name} has no triage block")
    for finding in read_jsonl(ws / "blackboard" / "findings.jsonl"):
        if finding.get("status") in ("dig", "candidate"):
            dig = finding.get("dig")
            if not dig or not (ws / dig).is_dir():
                fails.append(f"{finding.get('id')} has no dig folder")
    return fails


def gate_p07(ws: Path) -> list[str]:
    fails = []
    for finding in read_jsonl(ws / "blackboard" / "findings.jsonl"):
        status = finding.get("status")
        if status not in ("dig", "candidate"):
            continue
        dig_rel = (finding.get("dig") or "").strip()
        if not dig_rel:
            fails.append(f"{finding.get('id')} has no dig folder "
                         "(untriaged candidate; run phase p06 triage first)")
            continue
        dig = ws / dig_rel
        if status == "dig":
            if not (dig / "v2" / "report.md").is_file():
                fails.append(f"{finding.get('id')} missing v2/report.md")
        else:  # candidate
            resolved = any([
                (dig / "v2" / "report.md").is_file(),
                (dig / "v1" / "BLOCKED.md").is_file(),
                (dig / "v1" / "DISPROVED.md").is_file(),
            ])
            if not resolved:
                fails.append(f"{finding.get('id')} candidate has no v2, BLOCKED, or DISPROVED outcome")
    return fails


def gate_p08(ws: Path) -> list[str]:
    fails = []
    for finding in read_jsonl(ws / "blackboard" / "findings.jsonl"):
        if finding.get("status") == "validated":
            fails.append(f"{finding.get('id')} still validated; independent P08 not recorded")
    return fails


def _gate_decision(gate_path: Path) -> str:
    """Return PASS / NEEDS-EVIDENCE / REJECTED from a P09 gate record, or ''."""
    try:
        text = gate_path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""
    m = re.search(
        r"(?im)^##\s+Decision\s*$\s*(?:\n\s*)+(?:[-*>`_\s]*?)"
        r"(PASS|NEEDS-EVIDENCE|REJECTED)\b", text)
    if not m:
        return ""
    return m.group(1).strip().upper()


def gate_p09(ws: Path) -> list[str]:
    fails = []
    for finding in read_jsonl(ws / "blackboard" / "findings.jsonl"):
        status = finding.get("status")
        if status == "needs_evidence":
            fails.append(f"{finding.get('id')} is needs_evidence; "
                         "close the evidence gap before finishing p09")
            continue
        if status not in ("verified", "passed"):
            continue
        report = latest_report(ws, finding)
        gate_dir = report.parent if report else ws / (finding.get("dig") or "")
        gate = gate_dir / "P09-TRIAGE-GATE.md"
        if not gate.is_file():
            fails.append(f"{finding.get('id')} missing {gate.relative_to(ws)}")
            continue
        decision = _gate_decision(gate)
        if decision == "NEEDS-EVIDENCE":
            fails.append(f"{finding.get('id')} P09 decision is NEEDS-EVIDENCE; "
                         "close the evidence gap before finishing p09")
        if report and report.is_file():
            errors, _ = _lint_report(report, ws)
            if errors:
                fails.append(f"{finding.get('id')} report lint: {errors[0]}")
    return fails


def gate_p10(ws: Path) -> list[str]:
    fails = []
    for finding in read_jsonl(ws / "blackboard" / "findings.jsonl"):
        if finding.get("status") == "passed":
            dup = ws / (finding.get("dig") or "") / "DUPLICATE-CHECK.md"
            if not dup.is_file():
                fails.append(f"{finding.get('id')} missing DUPLICATE-CHECK.md")
    return fails


GATES = {
    "p00": lambda ws, eng: gate_p00(ws, eng),
    "p01": lambda ws, eng: gate_p01(ws),
    "p02": lambda ws, eng: gate_p02(ws),
    "p03": lambda ws, eng: gate_p03(ws),
    "p04": lambda ws, eng: [],
    "p05": lambda ws, eng: [],
    "p06": lambda ws, eng: gate_p06(ws),
    "p07": lambda ws, eng: gate_p07(ws),
    "p08": lambda ws, eng: gate_p08(ws),
    "p08a": lambda ws, eng: [],
    "p09": lambda ws, eng: gate_p09(ws),
    "p10": lambda ws, eng: gate_p10(ws),
}


def cmd_phase(args) -> int:
    ws = ws_from(args)
    eng = ensure_ws(ws)
    if args.phase_cmd == "status":
        phase = eng.get("phase", "p00")
        fails = GATES[phase](ws, eng)
        print(f"phase {phase} ({eng.get('phase_status')})")
        print("gate: " + ("PASS" if not fails else "FAIL"))
        for f in fails:
            print("  - " + f)
        return 0
    phase = norm_phase(args.phase)
    if args.phase_cmd == "start":
        with workspace_lock(ws):
            eng = ensure_ws(ws)
            eng["phase"] = phase
            eng["phase_status"] = "in_progress"
            eng["updated_at"] = now()
            save_json(ws / "engagement.json", eng)
            event(ws, "phase", "phase started", phase=phase)
        print(f"phase {phase} started")
        return 0
    if args.phase_cmd == "finish":
        fails = GATES[phase](ws, eng)
        if fails and not args.force:
            print(f"phase {phase} gate FAIL")
            for f in fails:
                print("  - " + f)
            print("fix the failures or re-run with --force to record a forced finish")
            return 3
        with workspace_lock(ws):
            eng = ensure_ws(ws)
            if phase == "p01":
                handoff = ws / "hunt" / "phase-01-access.md"
                if handoff.is_file():
                    m = re.search(r"##\s+ACCESS MODE\s*\n+\s*(RICH|PARTIAL|UNAUTH)",
                                  handoff.read_text(encoding="utf-8", errors="replace"), re.I)
                    if m:
                        eng["access_mode"] = m.group(1).upper()
            eng["phase"] = phase
            eng["phase_status"] = "done"
            eng["updated_at"] = now()
            save_json(ws / "engagement.json", eng)
            event(ws, "phase", "phase finished", phase=phase, forced=bool(args.force),
                  failures=fails)
        print(f"phase {phase} finished" + (" (forced)" if args.force and fails else ""))
        return 0
    if args.phase_cmd == "gate":
        fails = GATES[phase](ws, eng)
        for f in fails:
            print("  - " + f)
        print("PASS" if not fails else "FAIL")
        return 0 if not fails else 3
    raise BfError("phase subcommand required", 5)


# ---------------------------------------------------------------------------
# goals, constraints, intents
# ---------------------------------------------------------------------------

def cmd_goal(args) -> int:
    ws = ws_from(args)
    ensure_ws(ws)
    path = ws / "blackboard" / "goals.json"
    data = load_json(path, {"schema": "hirox/goals/v1", "goals": []})
    goals = data.setdefault("goals", [])
    if args.goal_cmd == "add":
        with workspace_lock(ws):
            data = load_json(path, {"schema": "hirox/goals/v1", "goals": []})
            goals = data.setdefault("goals", [])
            gid = args.id or next_id(goals, "G")
            if any(g.get("id") == gid for g in goals):
                raise BfError(f"goal already exists: {gid}")
            goal = {"id": gid, "text": args.text, "class": args.cls or "",
                    "status": "open", "evidence": [], "created_at": now()}
            goals.append(goal)
            save_json(path, data)
            event(ws, "goal", "goal added", goal=gid, text=args.text)
        print(f"added {gid}: {args.text}")
        return 0
    if args.goal_cmd == "list":
        if args.json:
            print(json.dumps(goals, indent=2))
        else:
            for g in goals:
                print(f"{g.get('id')} [{g.get('status')}] {g.get('text')}")
        return 0
    if args.goal_cmd in ("close", "block"):
        with workspace_lock(ws):
            data = load_json(path, {"schema": "hirox/goals/v1", "goals": []})
            goals = data.setdefault("goals", [])
            goal = next((g for g in goals if g.get("id") == args.id), None)
            if not goal:
                raise BfError(f"goal not found: {args.id}")
            goal["status"] = "done" if args.goal_cmd == "close" else "blocked"
            goal["updated_at"] = now()
            if args.goal_cmd == "close" and args.evidence:
                goal.setdefault("evidence", []).append(args.evidence)
            if args.goal_cmd == "block":
                goal["reason"] = args.reason or ""
            save_json(path, data)
            event(ws, "goal", f"goal {goal['status']}", goal=args.id)
        print(f"{args.id} -> {goal['status']}")
        return 0
    raise BfError("goal subcommand required", 5)


def cmd_constraint(args) -> int:
    ws = ws_from(args)
    ensure_ws(ws)
    path = ws / "blackboard" / "constraints.jsonl"
    if args.constraint_cmd == "add":
        with workspace_lock(ws):
            rows = read_jsonl(path)
            row = {"id": next_id(rows, "C"), "type": args.type, "text": args.text,
                   "source": args.source or "", "created_at": now()}
            append_jsonl(path, row)
            event(ws, "constraint", "constraint added", id=row["id"], type=row["type"])
        print(f"added {row['id']} [{row['type']}] {row['text']}")
        return 0
    rows = read_jsonl(path)
    for r in rows:
        print(f"{r.get('id')} [{r.get('type')}] {r.get('text')}  ({r.get('source')})")
    return 0


def cmd_intent(args) -> int:
    ws = ws_from(args)
    ensure_ws(ws)
    path = ws / "blackboard" / "intents.jsonl"
    rows = read_jsonl(path)
    if args.intent_cmd == "add":
        with workspace_lock(ws):
            rows = read_jsonl(path)
            if args.dedupe_key and any(
                r.get("dedupe_key") == args.dedupe_key
                and r.get("state") not in ("dropped", "done", "blocked")
                for r in rows
            ):
                print(f"dedupe: an open intent already has key {args.dedupe_key}")
                return 0
            iid = next_id(rows, "I")
            row = {
                "id": iid, "title": args.title, "goal": args.goal or "",
                "lane": args.lane or "hunt", "class": args.cls or "",
                "target": args.target or "", "risk": args.risk or "medium",
                "dedupe_key": args.dedupe_key or "", "state": "proposed",
                "owner": "", "result": "", "evidence": [], "created_at": now(),
                "updated_at": now(),
            }
            append_jsonl(path, row)
            event(ws, "intent", "intent proposed", id=iid, title=args.title)
        print(f"added {iid}: {args.title}")
        return 0
    if args.intent_cmd == "list":
        state = args.state
        for r in rows:
            if state and r.get("state") != state:
                continue
            print(f"{r.get('id')} [{r.get('state')}] {r.get('title')} "
                  f"(lane={r.get('lane')}, class={r.get('class')}, risk={r.get('risk')})")
        return 0
    if args.intent_cmd == "next":
        live = [r for r in rows if r.get("state") == "proposed"]
        order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
        live.sort(key=lambda r: order.get(r.get("risk", "medium"), 2))
        for r in live[: args.n]:
            print(f"{r.get('id')} [{r.get('risk')}] {r.get('title')} "
                  f"(class={r.get('class')}, target={r.get('target')})")
        if not live:
            print("no proposed intents")
        return 0
    if args.intent_cmd in ("claim", "done", "block", "drop"):
        with workspace_lock(ws):
            rows = read_jsonl(path)
            intent = next((r for r in rows if r.get("id") == args.id), None)
            if not intent:
                raise BfError(f"intent not found: {args.id}")
            mapping = {"claim": "claimed", "done": "done",
                       "block": "blocked", "drop": "dropped"}
            # A claim is a compare-and-set: never hand one intent to two workers,
            # reopen a terminal intent, or let an empty --owner steal a claim.
            if args.intent_cmd == "claim":
                state = intent.get("state")
                if state in ("done", "dropped"):
                    raise BfError(
                        f"intent {args.id} is already {state}; cannot claim", 4)
                if state in ("claimed", "running"):
                    owner = intent.get("owner") or ""
                    if not args.owner or args.owner != owner:
                        raise BfError(
                            f"intent {args.id} is already claimed by {owner or '(unknown)'}", 4)
            intent["state"] = mapping[args.intent_cmd]
            intent["updated_at"] = now()
            if args.intent_cmd == "claim":
                intent["owner"] = args.owner or ""
            elif args.intent_cmd == "done":
                intent["result"] = args.result or ""
                if args.evidence:
                    intent.setdefault("evidence", []).append(args.evidence)
            elif args.intent_cmd in ("block", "drop"):
                intent["reason"] = args.reason or ""
            write_jsonl(path, rows)
            event(ws, "intent", f"intent {intent['state']}", id=args.id)
        print(f"{args.id} -> {intent['state']}")
        return 0
    raise BfError("intent subcommand required", 5)


# ---------------------------------------------------------------------------
# assets and operations
# ---------------------------------------------------------------------------

def parse_surfaces(value, strict: bool = False) -> list[str]:
    """Parse a surface label or list.

    Stored ledger rows may carry free-form labels from older workspaces
    (`surface: "profile"`). Those must not break read commands, so unknown
    labels are dropped unless `strict` is set (the user typed them).
    """
    if value is None:
        return []
    if isinstance(value, str):
        parts = re.split(r"[,\s]+", value)
    else:
        parts = list(value)
    out = []
    for part in parts:
        part = str(part).strip().lower()
        if not part:
            continue
        if part not in SURFACES:
            if strict:
                raise BfError(f"unknown surface: {part} "
                              f"(known: {', '.join(sorted(SURFACES))})")
            continue
        if part not in out:
            out.append(part)
    return out


def infer_surfaces(op: dict) -> list[str]:
    """Return every surface an operation belongs to.

    An operation can be several things at once: `/v1/documents/123` is both
    `api` and `upload`, `/v1/orders/456` is `api` and `payment`, `/graphql` is
    `graphql` and `api`. A single label would make access control and injection
    ineligible on the most common IDOR endpoints.
    """
    explicit = parse_surfaces(op.get("surfaces") or op.get("surface"),
                              strict=False)
    if explicit:
        return explicit
    url = str(op.get("url", "")).lower()
    path = url.split("://", 1)[-1]
    surfaces: list[str] = []
    if url.startswith(("ws://", "wss://")) or re.search(r"(socket\.io|/websocket|/ws\b)", path):
        surfaces.append("websocket")
    if re.search(r"(graphql|graphiql)", path):
        surfaces.extend(["graphql", "api"])
    if re.search(r"(upload|avatar|import|attachment|file|media|document|image)", path):
        surfaces.append("upload")
    if re.search(r"(login|signin|signup|register|reset|forgot|oauth|saml|sso|mfa|otp|verify|token|session)", path):
        surfaces.append("auth")
    if re.search(r"(admin|internal|manage|console|dashboard|staff)", path):
        surfaces.append("admin")
    if re.search(r"(pay|checkout|billing|subscription|invoice|coupon|cart|order|refund|wallet|transfer)", path):
        surfaces.append("payment")
    if re.search(r"(redirect|next=|return=|returnurl|callback|continue=|url=)", path):
        surfaces.append("redirect")
    if (re.search(r"(/api/|/api\b|/v\d+/)", path)
            or path.startswith("api.")
            or re.search(r"([?&](format|json|api)=)", path)):
        surfaces.append("api")
    if not surfaces:
        surfaces.append("html")
    # An API path is always also api-eligible, even if it carries other labels.
    if "api" not in surfaces and re.search(r"(/api/|/v\d+/)", path):
        surfaces.append("api")
    return surfaces


def surface_labels(op: dict) -> str:
    return ",".join(infer_surfaces(op))


def shape_of(url: str) -> str:
    u = url.split("://", 1)[-1].split("#", 1)[0]
    path, _, query = u.partition("?")
    parts = path.split("/")
    out = []
    for part in parts:
        if re.fullmatch(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}", part):
            out.append("{id}")
        elif re.fullmatch(r"\d+", part):
            out.append("{id}")
        elif re.fullmatch(r"[0-9a-fA-F]{16,}", part):
            out.append("{id}")
        else:
            out.append(part)
    shape = "/" + "/".join(out[1:]) if len(out) > 1 else "/"
    # Keep query parameter names in the shape so /search?q= and /search?sort=
    # are separate coverage cells. Values are placeholders.
    names = sorted({k for k, _ in parse_qsl(query, keep_blank_values=True) if k})
    if names:
        shape += "?" + "&".join(f"{n}={{x}}" for n in names[:10])
    return shape


def cmd_asset(args) -> int:
    ws = ws_from(args)
    eng = ensure_ws(ws)
    path = ws / "blackboard" / "assets.jsonl"
    rows = read_jsonl(path)
    if args.asset_cmd == "add":
        if args.kind == "host":
            ok, reason, _ = check_scope(eng, args.value)
            if not ok:
                print(f"WARNING: {args.value} is out of scope ({reason}); recorded anyway for triage")
        meta = {}
        if args.meta:
            try:
                meta = json.loads(args.meta)
            except json.JSONDecodeError as exc:
                raise BfError(f"--meta is not valid JSON: {exc}") from exc
        with workspace_lock(ws):
            rows = read_jsonl(path)
            existing = next((r for r in rows
                             if r.get("kind") == args.kind
                             and r.get("value") == args.value), None)
            if existing:
                print(f"exists: {existing.get('id')} {args.kind} {args.value}")
                return 0
            row = {"id": next_id(rows, "A"), "kind": args.kind, "value": args.value,
                   "source": args.source or "", "meta": meta, "created_at": now()}
            append_jsonl(path, row)
            event(ws, "asset", "asset added", id=row["id"], kind=args.kind)
        print(f"added {row['id']} {args.kind}: {args.value}")
        return 0
    for r in rows:
        if args.kind and r.get("kind") != args.kind:
            continue
        print(f"{r.get('id')} {r.get('kind')}: {r.get('value')}")
    return 0


def cmd_op(args) -> int:
    ws = ws_from(args)
    eng = ensure_ws(ws)
    path = ws / "blackboard" / "operations.jsonl"
    rows = read_jsonl(path)
    if args.op_cmd == "shape":
        print(shape_of(args.url))
        return 0
    if args.op_cmd == "add":
        shape = clean_shape(args.shape) if args.shape else shape_of(args.url)
        auth = args.auth or "unauth"
        host = host_of_url(args.url)
        explicit = parse_surfaces(args.surface, strict=True)
        ok, reason, _ = check_scope(eng, args.url)
        if not ok:
            print(f"WARNING: {host} is out of scope ({reason}); recorded anyway for triage")
        with workspace_lock(ws):
            rows = read_jsonl(path)
            existing = next((r for r in rows
                             if r.get("method") == args.method.upper()
                             and r.get("shape") == shape and r.get("auth") == auth
                             and str(r.get("host") or host_of_url(str(r.get("url", "")))).lower() == host), None)
            if existing:
                existing["last_seen"] = now()
                if explicit:
                    existing["surfaces"] = explicit
                    existing.pop("surface", None)
                write_jsonl(path, rows)
                print(f"exists: {existing.get('id')} {args.method.upper()} {shape} ({auth})")
                return 0
            surfaces = explicit or infer_surfaces({"url": args.url})
            row = {
                "id": next_id(rows, "O"), "method": args.method.upper(), "url": args.url,
                "host": host, "shape": shape, "auth": auth, "status": args.status,
                "source": args.source or "", "surfaces": surfaces,
                "created_at": now(), "last_seen": now(),
            }
            append_jsonl(path, row)
            event(ws, "operation", "operation added", id=row["id"], shape=shape)
        print(f"added {row['id']} {row['method']} {host}{shape} "
              f"({auth}, {','.join(surfaces)})")
        return 0
    if args.op_cmd == "exclude":
        with workspace_lock(ws):
            path = ws / "raw" / "orphan-exclusions.jsonl"
            append_jsonl(path, {"shape": clean_shape(args.shape), "host": args.host or "",
                                "reason": args.reason, "created_at": now()})
            event(ws, "operation", "operation excluded", shape=args.shape)
        print(f"excluded {args.host or '*'} {clean_shape(args.shape)}")
        return 0
    if args.op_cmd == "list":
        for r in rows:
            if args.host and args.host.lower() not in str(r.get("url", "")).lower():
                continue
            if args.untested:
                cls = norm_class(args.untested)
                host = str(r.get("host") or host_of_url(str(r.get("url", "")))).lower()
                shape = r.get("shape")
                hit = any(c.get("class") == cls
                          and c.get("shape") == shape
                          and str(c.get("host") or "").lower() in ("", host)
                          and c.get("verdict") in TERMINAL_VERDICTS
                          for c in read_jsonl(ws / "blackboard" / "coverage.jsonl"))
                if hit:
                    continue
            print(f"{r.get('id')} {r.get('method')} {r.get('shape')} "
                  f"({r.get('auth')}, {surface_labels(r)})")
        return 0
    raise BfError("op subcommand required", 5)


# ---------------------------------------------------------------------------
# coverage
# ---------------------------------------------------------------------------

def _scope_candidate_check(eng: dict, candidates: list[str]):
    """Evaluate scope candidates with deny-wins semantics.

    An explicit deny (a matching deny rule or a negated allow rule) on any
    candidate rejects the whole request, so a coarser candidate can never
    override a more specific deny. Only when no candidate is denied and at
    least one is allowed does the check pass.
    """
    last_reason = "no allow rule matched (default deny)"
    allowed_reason = None
    for candidate in candidates:
        if not candidate:
            continue
        ok, reason, rule = check_scope(eng, candidate)
        if ok:
            if allowed_reason is None:
                allowed_reason = reason
            continue
        # An explicit deny (matching rule or negated allow) OR a fail-closed
        # refusal (unsafe/encoded path, "denied: ...") stops the fallback to a
        # coarser candidate such as the bare host.
        if rule is not None or reason.startswith("denied"):
            return False, reason
        last_reason = reason
    if allowed_reason is not None:
        return True, allowed_reason
    return False, last_reason


def cmd_coverage(args) -> int:
    ws = ws_from(args)
    eng = ensure_ws(ws)
    path = ws / "blackboard" / "coverage.jsonl"
    rows = read_jsonl(path)
    if args.coverage_cmd == "set":
        vulnclass = norm_class(args.vulnclass)
        if args.verdict not in VERDICTS:
            raise BfError(f"unknown verdict: {args.verdict}")
        shape = clean_shape(args.shape)
        host = (args.host or "").lower()
        with workspace_lock(ws):
            eng = ensure_ws(ws)
            ops = read_jsonl(ws / "blackboard" / "operations.jsonl")
            op = None
            if not host:
                op = next((o for o in ops if o.get("shape") == shape), None)
                if op:
                    host = str(op.get("host") or host_of_url(str(op.get("url", "")))).lower()
            else:
                op = next((o for o in ops
                           if o.get("shape") == shape
                           and str(o.get("host") or host_of_url(str(o.get("url", "")))).lower() == host),
                          None)
            if shape not in ("global", "*"):
                if not host:
                    raise BfError(
                        "coverage set needs --host (or a matching operation) so the "
                        "scope gate can check the target", 4)
                op_url = str(op.get("url", "")) if op else ""
                if op_url:
                    # The operation has a URL: check that exact URL and nothing
                    # coarser. A path-scoped deny rule on it must not be bypassed
                    # by falling back to the bare host.
                    candidates = [op_url]
                else:
                    path_part = shape.split("?", 1)[0] if shape.startswith("/") else ""
                    candidates = []
                    if path_part:
                        candidates += [f"https://{host}{path_part}",
                                       f"http://{host}{path_part}"]
                    candidates.append(host)
                ok, reason = _scope_candidate_check(eng, candidates)
                if not ok:
                    raise BfError(f"scope denied for {host}: {reason}", 2)
            rows = read_jsonl(path)
            row = {
                "id": next_id(rows, "CV"), "class": vulnclass, "shape": shape,
                "host": host, "identity": args.identity or "unauth",
                "verdict": args.verdict, "evidence": args.evidence or "",
                "note": args.note or "", "created_at": now(),
            }
            append_jsonl(path, row)
            event(ws, "coverage", "coverage recorded", id=row["id"],
                  cls=vulnclass, verdict=args.verdict)
        print(f"recorded {row['id']} {vulnclass} / {host or '*'} {shape} -> {args.verdict}")
        if args.verdict == "partial":
            print("note: 'partial' records unfinished work; it does not close this cell")
        return 0
    if args.coverage_cmd == "list":
        cls_filter = norm_class(args.vulnclass) if args.vulnclass else ""
        for r in rows:
            if cls_filter and r.get("class") != cls_filter:
                continue
            if args.verdict and r.get("verdict") != args.verdict:
                continue
            print(f"{r.get('id')} {r.get('class')} {r.get('shape')} "
                  f"[{r.get('verdict')}] {r.get('evidence')}")
        return 0
    if args.coverage_cmd == "gaps":
        gaps = coverage_gaps(ws)
        print(f"operations: {gaps['operations']}  coverage rows: {gaps['coverage_rows']}  "
              f"terminal: {gaps['terminal_rows']}")
        print("classes with no terminal verdict:")
        for c in gaps["class_gaps"]:
            print(f"  - {c} ({CLASSES[c][0]})")
        if not gaps["class_gaps"]:
            print("  (none)")
        print("operations with no coverage row:")
        for op in gaps["untested_ops"]:
            host = op.get("host") or host_of_url(str(op.get("url", "")))
            print(f"  - {op.get('method')} {host}{op.get('shape')} ({op.get('auth')})")
        if not gaps["untested_ops"]:
            print("  (none)")
        print(f"strict eligible cells untested: {len(gaps['strict_cells'])}")
        return 0
    if args.coverage_cmd == "matrix":
        gaps = coverage_gaps(ws)
        ops = read_jsonl(ws / "blackboard" / "operations.jsonl")
        rows = read_jsonl(ws / "blackboard" / "coverage.jsonl")
        total_ops = len(ops)
        limit = args.limit if args.limit and args.limit > 0 else total_ops
        shown = ops[:limit]

        def op_host(op: dict) -> str:
            return str(op.get("host") or host_of_url(str(op.get("url", "")))).lower()

        def op_label(op: dict) -> str:
            return f"{op_host(op)}{op.get('shape') or ''}"[:34]

        def covers(row: dict, host: str, shape: str) -> bool:
            return (row.get("shape") == shape
                    and str(row.get("host") or "").lower() in ("", host))

        lines = ["# Phase 02 coverage matrix", "",
                 "`-` = not eligible for any of this operation's surfaces; "
                 "`untested` = no terminal row; any other value is the recorded verdict.",
                 "`partial` counts as untested for gate purposes.", ""]
        if len(shown) < total_ops:
            lines += [f"> Showing {len(shown)} of {total_ops} operations. "
                      f"Re-run with `--limit 0` for the full matrix.", ""]
        lines += ["| Class | " + " | ".join(op_label(op) for op in shown) + " |",
                  "|---" * (len(shown) + 1) + "|"]
        for cls, (label, surfaces) in CLASSES.items():
            cells = []
            for op in shown:
                if not any(s in surfaces for s in infer_surfaces(op)):
                    cells.append("-")
                    continue
                host = op_host(op)
                shape = op.get("shape")
                hit = next((r for r in rows
                            if r.get("class") == cls and covers(r, host, shape)
                            and r.get("verdict") in TERMINAL_VERDICTS), None)
                cells.append(hit.get("verdict") if hit else "untested")
            lines.append(f"| {cls} | " + " | ".join(cells) + " |")
        out = Path(args.out) if args.out else Path("hunt/phase-02-coverage.md")
        if not out.is_absolute():
            out = ws / out
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"wrote {out} ({len(CLASSES)} classes x {len(shown)} of {total_ops} operations)")
        print(f"strict eligible cells untested: {len(gaps['strict_cells'])}")
        return 0
    raise BfError("coverage subcommand required", 5)


# ---------------------------------------------------------------------------
# findings and reports
# ---------------------------------------------------------------------------

def _report_owned_by_other(ws: Path, rows: list[dict], report_rel: str,
                           own_id: str = "") -> str:
    if not report_rel:
        return ""
    target = str((ws / report_rel).resolve())
    for row in rows:
        if row.get("id") == own_id:
            continue
        rel = row.get("report")
        if rel and str((ws / rel).resolve()) == target:
            return str(row.get("id"))
    return ""


def cmd_finding(args) -> int:
    ws = ws_from(args)
    ensure_ws(ws)
    path = ws / "blackboard" / "findings.jsonl"
    rows = read_jsonl(path)
    if args.finding_cmd == "add":
        sev = args.severity.upper()
        if sev not in SEVERITIES:
            raise BfError(f"severity must be one of {SEVERITIES}")
        with workspace_lock(ws):
            rows = read_jsonl(path)
            fid = args.id or next_id(rows, "F")
            if any(f.get("id") == fid for f in rows):
                raise BfError(f"finding already exists: {fid}")
            if args.report:
                owner = _report_owned_by_other(ws, rows, args.report)
                if owner:
                    raise BfError(
                        f"report already owned by {owner}: {args.report}", 4)
            row = {
                "id": fid, "title": args.title, "severity": sev,
                "class": args.cls or "", "asset": args.asset or "",
                "status": "candidate", "report": args.report or "",
                "evidence": [args.evidence] if args.evidence else [],
                "dig": "", "created_at": now(), "updated_at": now(),
            }
            append_jsonl(path, row)
            event(ws, "finding", "finding added", id=fid, title=args.title)
        print(f"added {fid}: {args.title} [{sev}]")
        return 0
    fid_arg = getattr(args, "id", None)
    finding = next((f for f in rows if f.get("id") == fid_arg), None) if fid_arg else None
    if args.finding_cmd == "list":
        for f in rows:
            if args.status and f.get("status") != args.status:
                continue
            print(f"{f.get('id')} [{f.get('status')}] {f.get('severity')} "
                  f"{f.get('title')} -> {f.get('report') or '-'}")
        return 0
    if args.finding_cmd == "path":
        if not finding:
            raise BfError(f"finding not found: {args.id}")
        path = latest_report(ws, finding)
        print(path.relative_to(ws) if path and path.is_absolute() else path or "")
        return 0 if path else 4
    if args.finding_cmd == "status":
        if args.status not in FINDING_STATUSES:
            raise BfError("invalid finding status")
        with workspace_lock(ws):
            rows = read_jsonl(path)
            finding = next((f for f in rows if f.get("id") == args.id), None)
            if not finding:
                raise BfError(f"finding not found: {args.id}")
            finding["status"] = args.status
            finding["updated_at"] = now()
            write_jsonl(path, rows)
            event(ws, "finding", "finding status", id=args.id, status=args.status)
        print(f"{args.id} -> {args.status}")
        return 0
    if args.finding_cmd == "update":
        with workspace_lock(ws):
            rows = read_jsonl(path)
            finding = next((f for f in rows if f.get("id") == args.id), None)
            if not finding:
                raise BfError(f"finding not found: {args.id}")
            if args.severity:
                sev = args.severity.upper()
                if sev not in SEVERITIES:
                    raise BfError(f"severity must be one of {SEVERITIES}")
                finding["severity"] = sev
            if args.report:
                owner = _report_owned_by_other(ws, rows, args.report, own_id=args.id)
                if owner:
                    raise BfError(
                        f"report already owned by {owner}: {args.report}", 4)
            for field in ("title", "asset", "report", "dig"):
                value = getattr(args, field, None)
                if value:
                    finding[field] = value
            finding["updated_at"] = now()
            write_jsonl(path, rows)
            event(ws, "finding", "finding updated", id=args.id)
        print(f"updated {args.id}")
        return 0
    if args.finding_cmd == "triage":
        decision = args.decision.upper()
        if decision not in DECISIONS:
            raise BfError(f"decision must be one of {sorted(DECISIONS)}")
        sev = args.severity.upper()
        if sev not in SEVERITIES:
            raise BfError(f"severity must be one of {SEVERITIES}")
        with workspace_lock(ws):
            rows = read_jsonl(path)
            finding = next((f for f in rows if f.get("id") == args.id), None)
            if not finding:
                raise BfError(f"finding not found: {args.id}")
            report_rel = finding.get("report")
            if not report_rel:
                raise BfError(f"{args.id} has no report path; set it with hx finding status/add")
            report = ws / report_rel
            if not report.is_file():
                raise BfError(f"report not found: {report}")
            previous = (finding.get("triage") or {}).get("decision")
            if previous in ("NA", "MERGED") and previous == decision:
                print(f"{args.id} already triaged {decision}; nothing to do")
                return 0
            text = report.read_text(encoding="utf-8", errors="replace")
            text = re.sub(r"<!-- TRIAGE -->.*?<!-- /TRIAGE -->\n?", "", text, flags=re.S)
            dig_rel = ""
            if decision in ("DIG", "CANDIDATE"):
                if finding.get("dig"):
                    dig_rel = str(finding["dig"])
                else:
                    slug = slugify(finding.get("title", "finding"))
                    base = f"dig/{sev}-{slug}"
                    dig_rel = base
                    n = 2
                    while (ws / dig_rel).exists():
                        dig_rel = f"{base}-{n}"
                        n += 1
            block = [
                "<!-- TRIAGE -->",
                f"Decision: {decision}",
                f"Severity: {sev}",
                f"Reason: {args.reason}",
            ]
            if decision == "CANDIDATE":
                if args.primitive_proven:
                    block.append(f"Primitive proven: {args.primitive_proven}")
                if args.prerequisite:
                    block.append(f"Unresolved prerequisite: {args.prerequisite}")
                if args.p07_tests:
                    block.append(f"P07 prerequisite-first tests: {args.p07_tests}")
                if args.disproof_stop:
                    block.append(f"Disproof stop condition: {args.disproof_stop}")
                block.append(f"Validation constraint: {args.validation_constraint or 'NONE'}")
            elif args.prerequisite:
                block.append(f"Unresolved prerequisite: {args.prerequisite}")
            if dig_rel:
                block.append(f"Dig path: {dig_rel}/v1/report.md")
            if args.merged_into:
                block.append(f"Merged into: {args.merged_into}")
            block.append("<!-- /TRIAGE -->")
            report.write_text("\n".join(block) + "\n\n" + text.lstrip(), encoding="utf-8")
            finding["severity"] = sev
            finding["triage"] = {
                "decision": decision, "severity": sev, "reason": args.reason,
                "prerequisite": args.prerequisite or "",
                "primitive_proven": args.primitive_proven or "",
                "p07_tests": args.p07_tests or "",
                "disproof_stop": args.disproof_stop or "",
                "validation_constraint": args.validation_constraint or "",
                "merged_into": args.merged_into or "", "at": now(),
            }
            if decision in ("DIG", "CANDIDATE"):
                dig = ws / dig_rel
                (dig / "v1").mkdir(parents=True, exist_ok=True)
                shutil.copyfile(report, dig / "v1" / "report.md")
                finding["dig"] = dig_rel
                finding["status"] = "dig" if decision == "DIG" else "candidate"
            elif decision == "NA":
                dest_dir = ws / "reports" / "NA-DISPROVED"
                dest_dir.mkdir(parents=True, exist_ok=True)
                base = re.sub(r"^(?:NA-|MERGED-)+", "", report.name)
                dest = dest_dir / ("NA-" + base)
                shutil.move(str(report), str(dest))
                finding["status"] = "rejected"
                finding["dig"] = ""
                finding["report"] = str(dest.relative_to(ws)).replace("\\", "/")
            elif decision == "MERGED":
                # A MERGED report always lives directly under reports/, never
                # inside NA-DISPROVED/, and prefixes never stack.
                base = re.sub(r"^(?:NA-|MERGED-)+", "", report.name)
                dest = ws / "reports" / ("MERGED-" + base)
                dest.parent.mkdir(parents=True, exist_ok=True)
                if report.resolve() != dest.resolve():
                    shutil.move(str(report), str(dest))
                finding["status"] = "duplicate"
                finding["dig"] = ""
                finding["report"] = str(dest.relative_to(ws)).replace("\\", "/")
            finding["updated_at"] = now()
            write_jsonl(path, rows)
            event(ws, "finding", "finding triaged", id=args.id, decision=decision,
                  severity=sev)
        print(f"triaged {args.id}: {decision} [{sev}]")
        return 0
    if args.finding_cmd == "gate":
        if not finding:
            raise BfError(f"finding not found: {args.id}")
        report_path = latest_report(ws, finding)
        if not report_path or not report_path.is_file():
            print("FAIL: no report")
            return 3
        errors, _ = _lint_report(report_path, ws)
        text = report_path.read_text(encoding="utf-8", errors="replace")
        if not finding.get("triage") and "<!-- TRIAGE -->" not in text:
            errors.append("no triage decision on the finding and no triage block")
        if finding.get("severity") == "LOW" or finding.get("severity") == "INFO":
            errors.append("severity below the Medium submission floor")
        if not finding.get("dig"):
            errors.append("no dig folder")
        if errors:
            print("FAIL")
            for e in errors:
                print("  - " + e)
        else:
            print("PASS (mechanical checks only)")
            print("Now answer the 7 questions in the finding record before submitting.")
        print("\n7-Question Gate:")
        for q in (
            "1. Can an attacker use this right now, step by step (exact request)?",
            "2. Is the impact on the program's accepted impact list?",
            "3. Is the root cause in an in-scope asset?",
            "4. Does it require privileged access an attacker cannot realistically get?",
            "5. Is this already known or accepted behavior?",
            "6. Is impact proven beyond 'technically possible'?",
            "7. Is this a known-invalid bug class without a chain?",
        ):
            print("  " + q)
        return 0 if not errors else 3
    raise BfError("finding subcommand required", 5)


def _platform_section(platform: str) -> str:
    if platform == "bugcrowd":
        return """## VRT

Select one exact complete VRT leaf here. Map P1-P5 to
Critical/High/Medium/Low/Info. If the leaf has no priority, keep it and grade
from the demonstrated impact.

## Severity Request

Only if the VRT default underrates the proven impact: state the leaf, the default
priority, the proven impact that warrants a higher priority, and the evidence.

"""
    if platform == "hackerone":
        return """## Supporting Material

Link the redacted request/response pairs, screenshots, and any sanitized HAR.
HackerOne severity is evidence-based; include the CVSS 3.1 vector.

"""
    if platform == "intigriti":
        return """## Classification

State the CWE and CVSS 3.1 vector, and the platform severity that follows from
the demonstrated impact.

"""
    if platform == "immunefi":
        return """## Impact Category

State the exact Immunefi impact category and the funds or state at risk.

## Affected Code

- Repository:
- Commit:
- File/function/line:

## Root Cause and Attack Path

Root cause and the full attack path, including preconditions.

## Recommendation

Concrete fix, and any migration or monitoring step.

"""
    return ""


def _template(platform: str, finding: dict) -> str:
    title = finding.get("title", "")
    sev = finding.get("severity", "MEDIUM")
    asset = finding.get("asset", "")
    cls = finding.get("class", "")
    host = host_of_url(asset) if asset else "<host>"
    platform_section = _platform_section(platform)
    return f"""<!-- HX-FINDING
id: {finding.get('id')}
title: {title}
severity: {sev}
class: {cls}
asset: {asset}
status: {finding.get('status', 'candidate')}
-->

# {title}

## Summary

One paragraph: what is broken, who can reach it, and what an attacker gains.
No hedging, no control-missing framing.

## Affected Asset

`{asset}`

## Severity

{sev}

## Prerequisites

- Attacker starting state:
- Victim state:
- Required interaction:
- Required knowledge:

## Steps to Reproduce

1. Start from a fresh session.
2. Send the exact request:

```http
METHOD /path HTTP/1.1
Host: {host}
...
```

3. Observe the exact response/state shown in Evidence.

## Proof of Concept

Exact payload, script, or browser steps. Copy-pasteable.

## Evidence

- `evidence/01-request.txt` - the request
- `evidence/02-response.txt` - the response, with secrets redacted
- `screenshots/01-impact.png` - genuine capture of the demonstrated impact

![Impact](screenshots/01-impact.png)

![Control](screenshots/02-control.png)

## Impact

What the attacker actually does: whose data, how much, what action, what money,
what persistence. State what was demonstrated, not what might be possible.

## Remediation

1-3 concrete fixes: authorization check, server-side validation, token binding.

{platform_section}## References

- Program brief / scope:
- CWE:
- CVSS 3.1 vector:
"""


def cmd_report(args) -> int:
    ws = ws_from(args)
    if args.report_cmd == "lint":
        p = Path(args.path)
        if not p.is_absolute():
            # Prefer the path as given relative to the current directory (an
            # agent inside dig/<SEV>/vN/ runs `hx report lint report.md`);
            # otherwise resolve it against the workspace root.
            cwd_path = p.resolve()
            p = cwd_path if cwd_path.is_file() else (ws / p)
        if not p.is_file():
            raise BfError(f"report not found: {p}")
        errors, warnings = _lint_report(p, ws)
        for w in warnings:
            print("WARN " + w)
        for e in errors:
            print("FAIL " + e)
        print("PASS" if not errors else f"FAIL ({len(errors)} errors)")
        return 0 if not errors else 3
    ensure_ws(ws)
    if args.report_cmd == "list":
        reports = _untriaged_reports(ws) if args.untriaged else _report_files(ws)
        for p in reports:
            print(p.relative_to(ws))
        return 0
    if args.report_cmd == "new":
        eng = ensure_ws(ws)
        template = args.template
        if not template:
            candidate = str(eng.get("platform", "")).strip().lower()
            template = candidate if candidate in SUPPORTED_TEMPLATES else "generic"
        if template not in SUPPORTED_TEMPLATES:
            raise BfError(f"unknown template: {template} "
                          f"(known: {', '.join(SUPPORTED_TEMPLATES)})")
        with workspace_lock(ws):
            findings = read_jsonl(ws / "blackboard" / "findings.jsonl")
            finding = None
            if args.finding:
                finding = next((f for f in findings if f.get("id") == args.finding), None)
                if not finding:
                    raise BfError(f"finding not found: {args.finding}")
                existing_report = finding.get("report")
                if existing_report and (ws / existing_report).is_file():
                    raise BfError(
                        f"{finding['id']} already has a report: {existing_report} "
                        "(edit it or use `hx report lint`)")
            else:
                if not (args.title and args.severity and args.asset):
                    raise BfError("provide --finding, or --title --severity --asset --class")
                sev = args.severity.upper()
                if sev not in SEVERITIES:
                    raise BfError(f"severity must be one of {SEVERITIES}")
                fid = next_id(findings, "F")
                finding = {"id": fid, "title": args.title, "severity": sev,
                           "class": args.cls or "", "asset": args.asset,
                           "status": "candidate", "report": "", "evidence": [],
                           "dig": "", "created_at": now(), "updated_at": now()}
                append_jsonl(ws / "blackboard" / "findings.jsonl", finding)
            # Number against every report-like file under reports/, including
            # MERGED-/NA- prefixes and reports moved to NA-DISPROVED/, so a
            # renamed or archived report's number is never reused.
            reports_dir = ws / "reports"
            used = set()
            for p in reports_dir.rglob("*REPORT-*.md"):
                m = re.search(r"REPORT-(\d+)\.md$", p.name)
                if m:
                    used.add(int(m.group(1)))
            n = 1
            while n in used:
                n += 1
            rel = f"reports/REPORT-{n:02d}.md"
            path = ws / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(_template(template, finding), encoding="utf-8")
            # update finding record
            all_rows = read_jsonl(ws / "blackboard" / "findings.jsonl")
            for row in all_rows:
                if row.get("id") == finding["id"]:
                    row["report"] = rel
                    row["updated_at"] = now()
            write_jsonl(ws / "blackboard" / "findings.jsonl", all_rows)
            event(ws, "report", "report created", path=rel, finding=finding["id"])
        print(f"created {rel} for {finding['id']}")
        print("fill every section; no placeholders in the final package")
        return 0
    raise BfError("report subcommand required", 5)


# ---------------------------------------------------------------------------
# validate / export
# ---------------------------------------------------------------------------

def cmd_validate(args) -> int:
    ws = ws_from(args)
    eng = ensure_ws(ws)
    errors, warnings = [], []
    if eng.get("schema") != SCHEMA_VERSION:
        warnings.append(f"engagement schema is {eng.get('schema')!r}")
    ids = {}
    for name in WORKSPACE_JSONL:
        try:
            rows = read_jsonl(ws / "blackboard" / name)
        except BfError as exc:
            errors.append(str(exc))
            continue
        if name == "events.jsonl":
            # The audit log is append-only and intentionally has no id field.
            continue
        for row in rows:
            rid = row.get("id")
            if not rid:
                errors.append(f"{name}: row without id")
                continue
            if rid in ids:
                errors.append(f"duplicate id {rid} in {name} and {ids[rid]}")
            ids[rid] = name
    for f in read_jsonl(ws / "blackboard" / "findings.jsonl"):
        for key in ("report", "dig"):
            rel = f.get(key)
            if rel and not (ws / rel).exists():
                errors.append(f"finding {f.get('id')} {key} path missing: {rel}")
        for ev in f.get("evidence", []) or []:
            if not (ws / ev).exists():
                warnings.append(f"finding {f.get('id')} evidence missing: {ev}")
    # Skip an intake report once the finding has a newer vN report. The intake
    # copy is historical; the latest package is the authoritative one.
    superseded = set()
    for finding in read_jsonl(ws / "blackboard" / "findings.jsonl"):
        intake = finding.get("report")
        latest = latest_report(ws, finding)
        if intake and latest:
            intake_path = (ws / intake).resolve()
            if intake_path != latest.resolve():
                superseded.add(intake_path)
    for report in _report_files(ws):
        if report.resolve() in superseded:
            continue
        errs, _ = _lint_report(report, ws, strict=False)
        errors.extend(f"{report.name}: {e}" for e in errs)
    for op in read_jsonl(ws / "blackboard" / "operations.jsonl"):
        if not op.get("shape"):
            warnings.append(f"operation {op.get('id')} has no shape")
    print(f"validated {ws}")
    for w in warnings:
        print("WARN " + w)
    for e in errors:
        print("ERROR " + e)
    print("OK" if not errors else f"FAIL ({len(errors)} errors)")
    return 0 if not errors else 4


def all_state(ws: Path) -> dict:
    eng = ensure_ws(ws)
    return {
        "engagement": eng,
        "goals": load_json(ws / "blackboard" / "goals.json", {}),
        "constraints": read_jsonl(ws / "blackboard" / "constraints.jsonl"),
        "assets": read_jsonl(ws / "blackboard" / "assets.jsonl"),
        "operations": read_jsonl(ws / "blackboard" / "operations.jsonl"),
        "intents": read_jsonl(ws / "blackboard" / "intents.jsonl"),
        "coverage": read_jsonl(ws / "blackboard" / "coverage.jsonl"),
        "findings": read_jsonl(ws / "blackboard" / "findings.jsonl"),
        "events": read_jsonl(ws / "blackboard" / "events.jsonl"),
    }


def cmd_export(args) -> int:
    ws = ws_from(args)
    state = all_state(ws)
    if args.format == "json":
        out = ws / "STATE.json"
        save_json(out, state)
        print(f"wrote {out}")
    else:
        out = ws / "STATE.md"
        lines = [f"# hiroX state - {state['engagement'].get('name')}", ""]
        for key in ("goals", "constraints", "assets", "operations", "intents",
                    "coverage", "findings"):
            lines.append(f"## {key}")
            rows = state[key]
            if isinstance(rows, dict):
                rows = rows.get("goals", [])
            for row in rows:
                lines.append(f"- `{json.dumps(row, ensure_ascii=False)}`")
            if not rows:
                lines.append("- (none)")
            lines.append("")
        out.write_text("\n".join(lines), encoding="utf-8")
        print(f"wrote {out}")
    return 0


def cmd_workspaces(args) -> int:
    reg_path = _registry_path()
    pruned = 0
    if args.prune and reg_path.is_file():
        with _file_lock(reg_path.parent / ".registry.lock", timeout=10.0):
            data = load_json(reg_path, {"schema": "hirox/workspaces/v1", "workspaces": []})
            before = data.get("workspaces", [])
            kept = [e for e in before
                    if (Path(e.get("workspace", "")) / "engagement.json").is_file()]
            pruned = len(before) - len(kept)
            data["workspaces"] = kept
            save_json(reg_path, data)
    data = load_json(reg_path, {"schema": "hirox/workspaces/v1", "workspaces": []})
    out = []
    for entry in data.get("workspaces", []):
        ws_path = Path(entry.get("workspace", ""))
        eng_file = ws_path / "engagement.json"
        if eng_file.is_file():
            try:
                eng = load_json(eng_file, {})
            except BfError:
                eng = {}
            out.append({
                "name": eng.get("name", entry.get("name", "")),
                "target": eng.get("target", entry.get("target", "")),
                "platform": eng.get("platform", entry.get("platform", "")),
                "phase": eng.get("phase", ""),
                "phase_status": eng.get("phase_status", ""),
                "access_mode": eng.get("access_mode", ""),
                "workspace": str(ws_path),
                "exists": True,
            })
        else:
            out.append({
                "name": entry.get("name", ""),
                "target": entry.get("target", ""),
                "platform": entry.get("platform", ""),
                "phase": "",
                "phase_status": "missing",
                "access_mode": "",
                "workspace": str(ws_path),
                "exists": False,
            })
    if args.json:
        print(json.dumps({"registry": str(reg_path), "pruned": pruned,
                          "workspaces": out}, indent=2))
        return 0
    if pruned:
        print(f"pruned {pruned} missing workspace(s)")
    if not out:
        print("no registered workspaces (create one with `hx init --workspace ~/hunts/<slug> ...`)")
        return 0
    for row in out:
        if row["exists"]:
            print(f"{row['name']} ({row['target']})  {row['phase']} ({row['phase_status']})  "
                  f"access={row['access_mode']}  {row['workspace']}")
        else:
            print(f"{row['name']} ({row['target']})  [missing]  {row['workspace']}")
    return 0


def cmd_selftest(args) -> int:
    # Lightweight smoke test that works without a temp filesystem: validate the
    # embedded class table and the scope matcher.
    assert len(CLASSES) >= 40, "class table too small"
    assert check_scope({"scope": {"allow": [{"pattern": "*.example.com"}], "deny": []}},
                       "https://api.example.com/x")[0]
    assert not check_scope({"scope": {"allow": [{"pattern": "*.example.com"}], "deny": []}},
                           "https://example.com")[0]
    assert not check_scope({"scope": {"allow": [{"pattern": "*.example.com"}],
                                      "deny": [{"pattern": "admin.example.com"}]}},
                           "https://admin.example.com")[0]
    print(f"selftest OK ({len(CLASSES)} classes)")
    return 0


# ---------------------------------------------------------------------------
# parser
# ---------------------------------------------------------------------------

def add_ws(parser: argparse.ArgumentParser) -> None:
    # SUPPRESS keeps a value given before the subcommand from being overwritten
    # by the subparser's default.
    parser.add_argument("--workspace", default=argparse.SUPPRESS,
                        help="workspace directory (default: $HX_WORKSPACE or cwd)")
    parser.add_argument("--json", action="store_true", default=argparse.SUPPRESS,
                        help="machine-readable output")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="hx", description="hiroX - file-backed bug bounty blackboard")
    p.add_argument("--version", action="version", version="hiroX 1.0.0")
    p.add_argument("--workspace", default=None,
                   help="workspace directory (default: $HX_WORKSPACE or cwd)")
    p.add_argument("--json", action="store_true", help="machine-readable output")
    sub = p.add_subparsers(dest="cmd", required=True)

    ip = sub.add_parser("init", help="create a workspace")
    add_ws(ip)
    ip.add_argument("--name", required=True)
    ip.add_argument("--target", required=True)
    ip.add_argument("--display", default="")
    ip.add_argument("--platform", default="")
    ip.add_argument("--handle", default="")
    ip.add_argument("--mode", default="bug-bounty")
    ip.add_argument("--scope-file", default="")
    ip.add_argument("--force", action="store_true")
    ip.set_defaults(func=cmd_init)

    sp = sub.add_parser("scope", help="manage the authorization boundary")
    add_ws(sp)
    ssub = sp.add_subparsers(dest="scope_cmd", required=True)
    sa = ssub.add_parser("add")
    add_ws(sa)
    g = sa.add_mutually_exclusive_group(required=True)
    g.add_argument("--allow")
    g.add_argument("--deny")
    sa.add_argument("--note", default="")
    sr = ssub.add_parser("remove")
    add_ws(sr)
    gr = sr.add_mutually_exclusive_group(required=True)
    gr.add_argument("--allow")
    gr.add_argument("--deny")
    sl = ssub.add_parser("list")
    add_ws(sl)
    sc = ssub.add_parser("check")
    add_ws(sc)
    sc.add_argument("target")
    sp.set_defaults(func=cmd_scope)

    ac = sub.add_parser("access", help="record or show ACCESS MODE")
    add_ws(ac)
    acs = ac.add_subparsers(dest="access_cmd", required=True)
    acset = acs.add_parser("set")
    add_ws(acset)
    acset.add_argument("--mode", required=True)
    acshow = acs.add_parser("show")
    add_ws(acshow)
    ac.set_defaults(func=cmd_access)

    stp = sub.add_parser("status")
    add_ws(stp)
    stp.add_argument("--phase", default="")
    stp.set_defaults(func=cmd_status)

    br = sub.add_parser("brief")
    add_ws(br)
    br.add_argument("--phase", default="")
    br.set_defaults(func=cmd_brief)

    nx = sub.add_parser("next")
    add_ws(nx)
    nx.set_defaults(func=cmd_next)

    ph = sub.add_parser("phase")
    add_ws(ph)
    phs = ph.add_subparsers(dest="phase_cmd", required=True)
    for name in ("start", "finish", "gate"):
        q = phs.add_parser(name)
        add_ws(q)
        q.add_argument("phase")
        if name == "finish":
            q.add_argument("--force", action="store_true")
    ps = phs.add_parser("status")
    add_ws(ps)
    ph.set_defaults(func=cmd_phase)

    gp = sub.add_parser("goal")
    add_ws(gp)
    gs = gp.add_subparsers(dest="goal_cmd", required=True)
    ga = gs.add_parser("add")
    add_ws(ga)
    ga.add_argument("text")
    ga.add_argument("--class", dest="cls", default="")
    ga.add_argument("--id", default="")
    gl = gs.add_parser("list")
    add_ws(gl)
    for name in ("close", "block"):
        q = gs.add_parser(name)
        add_ws(q)
        q.add_argument("id")
        q.add_argument("--evidence", default="")
        q.add_argument("--reason", default="")
    gp.set_defaults(func=cmd_goal)

    cp = sub.add_parser("constraint")
    add_ws(cp)
    cs = cp.add_subparsers(dest="constraint_cmd", required=True)
    ca = cs.add_parser("add")
    add_ws(ca)
    ca.add_argument("--type", choices=["deny", "allow"], required=True)
    ca.add_argument("--text", required=True)
    ca.add_argument("--source", default="")
    cl = cs.add_parser("list")
    add_ws(cl)
    cp.set_defaults(func=cmd_constraint)

    ipn = sub.add_parser("intent")
    add_ws(ipn)
    isub = ipn.add_subparsers(dest="intent_cmd", required=True)
    ia = isub.add_parser("add")
    add_ws(ia)
    ia.add_argument("--title", required=True)
    ia.add_argument("--goal", default="")
    ia.add_argument("--lane", default="hunt",
                    choices=["recon", "hunt", "verify", "report", "browser"])
    ia.add_argument("--class", dest="cls", default="")
    ia.add_argument("--target", default="")
    ia.add_argument("--dedupe-key", default="")
    ia.add_argument("--risk", default="medium",
                    choices=["low", "medium", "high", "critical"])
    il = isub.add_parser("list")
    add_ws(il)
    il.add_argument("--state", default="")
    inn = isub.add_parser("next")
    add_ws(inn)
    inn.add_argument("--n", type=int, default=5)
    for name in ("claim", "done", "block", "drop"):
        q = isub.add_parser(name)
        add_ws(q)
        q.add_argument("id")
        q.add_argument("--owner", default="")
        q.add_argument("--result", default="")
        q.add_argument("--evidence", default="")
        q.add_argument("--reason", default="")
    ipn.set_defaults(func=cmd_intent)

    ap = sub.add_parser("asset")
    add_ws(ap)
    asub = ap.add_subparsers(dest="asset_cmd", required=True)
    aa = asub.add_parser("add")
    add_ws(aa)
    aa.add_argument("--kind", required=True,
                    choices=["host", "endpoint", "identity", "service", "secret", "artifact"])
    aa.add_argument("--value", required=True)
    aa.add_argument("--source", default="")
    aa.add_argument("--meta", default="")
    al = asub.add_parser("list")
    add_ws(al)
    al.add_argument("--kind", default="")
    ap.set_defaults(func=cmd_asset)

    op = sub.add_parser("op")
    add_ws(op)
    osub = op.add_subparsers(dest="op_cmd", required=True)
    oa = osub.add_parser("add")
    add_ws(oa)
    oa.add_argument("--method", required=True)
    oa.add_argument("--url", required=True)
    oa.add_argument("--auth", default="")
    oa.add_argument("--status", type=int, default=0)
    oa.add_argument("--source", default="")
    oa.add_argument("--shape", default="")
    oa.add_argument("--surface", default="",
                    help="comma-separated surface override; repeatable in spirit")
    ol = osub.add_parser("list")
    add_ws(ol)
    ol.add_argument("--host", default="")
    ol.add_argument("--untested", default="")
    osh = osub.add_parser("shape")
    add_ws(osh)
    osh.add_argument("url")
    oe = osub.add_parser("exclude")
    add_ws(oe)
    oe.add_argument("--shape", required=True)
    oe.add_argument("--host", default="")
    oe.add_argument("--reason", required=True)
    op.set_defaults(func=cmd_op)

    cv = sub.add_parser("coverage")
    add_ws(cv)
    csub = cv.add_subparsers(dest="coverage_cmd", required=True)
    cs_ = csub.add_parser("set")
    add_ws(cs_)
    cs_.add_argument("--class", dest="vulnclass", required=True)
    cs_.add_argument("--shape", required=True)
    cs_.add_argument("--host", default="")
    cs_.add_argument("--identity", default="")
    cs_.add_argument("--verdict", required=True,
                     choices=sorted(VERDICTS))
    cs_.add_argument("--evidence", default="")
    cs_.add_argument("--note", default="")
    cl_ = csub.add_parser("list")
    add_ws(cl_)
    cl_.add_argument("--class", dest="vulnclass", default="")
    cl_.add_argument("--verdict", default="")
    cg = csub.add_parser("gaps")
    add_ws(cg)
    cm = csub.add_parser("matrix")
    add_ws(cm)
    cm.add_argument("--out", default="")
    cm.add_argument("--limit", type=int, default=0,
                    help="max operations to show (0 = all)")
    cv.set_defaults(func=cmd_coverage)

    fp = sub.add_parser("finding")
    add_ws(fp)
    fsub = fp.add_subparsers(dest="finding_cmd", required=True)
    fa = fsub.add_parser("add")
    add_ws(fa)
    fa.add_argument("--title", required=True)
    fa.add_argument("--severity", required=True)
    fa.add_argument("--class", dest="cls", default="")
    fa.add_argument("--asset", default="")
    fa.add_argument("--report", default="")
    fa.add_argument("--evidence", default="")
    fa.add_argument("--id", default="")
    fl = fsub.add_parser("list")
    add_ws(fl)
    fl.add_argument("--status", default="")
    for name in ("path", "gate"):
        q = fsub.add_parser(name)
        add_ws(q)
        q.add_argument("id")
    fst = fsub.add_parser("status")
    add_ws(fst)
    fst.add_argument("id")
    fst.add_argument("--status", required=True)
    fu = fsub.add_parser("update")
    add_ws(fu)
    fu.add_argument("id")
    fu.add_argument("--severity", default="")
    fu.add_argument("--title", default="")
    fu.add_argument("--asset", default="")
    fu.add_argument("--report", default="")
    fu.add_argument("--dig", default="")
    ft = fsub.add_parser("triage")
    add_ws(ft)
    ft.add_argument("id")
    ft.add_argument("--decision", required=True)
    ft.add_argument("--severity", required=True)
    ft.add_argument("--reason", required=True)
    ft.add_argument("--prerequisite", default="")
    ft.add_argument("--primitive-proven", default="")
    ft.add_argument("--p07-tests", default="")
    ft.add_argument("--disproof-stop", default="")
    ft.add_argument("--validation-constraint", default="")
    ft.add_argument("--merged-into", default="")
    fp.set_defaults(func=cmd_finding)

    rp = sub.add_parser("report")
    add_ws(rp)
    rsub = rp.add_subparsers(dest="report_cmd", required=True)
    rn = rsub.add_parser("new")
    add_ws(rn)
    rn.add_argument("--finding", default="")
    rn.add_argument("--title", default="")
    rn.add_argument("--severity", default="")
    rn.add_argument("--class", dest="cls", default="")
    rn.add_argument("--asset", default="")
    rn.add_argument("--template", default=None,
                    choices=list(SUPPORTED_TEMPLATES))
    rl = rsub.add_parser("list")
    add_ws(rl)
    rl.add_argument("--untriaged", action="store_true")
    rlint = rsub.add_parser("lint")
    add_ws(rlint)
    rlint.add_argument("path")
    rp.set_defaults(func=cmd_report)

    va = sub.add_parser("validate")
    add_ws(va)
    va.set_defaults(func=cmd_validate)

    ex = sub.add_parser("export")
    add_ws(ex)
    ex.add_argument("--format", choices=["json", "md"], default="md")
    ex.set_defaults(func=cmd_export)

    wsp = sub.add_parser("workspaces", help="list or prune registered engagement workspaces")
    add_ws(wsp)
    wsp.add_argument("--prune", action="store_true",
                     help="remove entries whose workspace directory no longer exists")
    wsp.set_defaults(func=cmd_workspaces)

    st = sub.add_parser("selftest")
    add_ws(st)
    st.set_defaults(func=cmd_selftest)

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args) or 0)
    except BfError as exc:
        print(f"hx: {exc}", file=sys.stderr)
        return exc.code
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
