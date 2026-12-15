# Changelog

All notable changes to hiroX. The format follows Keep a Changelog, and versions
use Semantic Versioning.

## [Unreleased]

Remediation of the review backlog in `REVIEW_FEEDBACK.md` (P0-P2). P3 is not
applied; it needs explicit sign-off because it changes the public skill count.

### Fixed

#### P0 - safety, concurrency, coverage

- **URL-prefix scope bypass.** A rule like `https://acme.com` no longer matches
  `https://acme.com.evil.com`, a different scheme, a non-default port, or a path
  outside the rule's boundary (`/app` no longer matches `/app-admin` or
  `/app/../admin`). Matching now requires equal scheme, hostname, effective port,
  and a normalized path boundary (`_url_matches_rule`).
- **`hx init` target normalization.** A URL target is stored as its host, so
  `hx scope check acme.com` passes after `hx init --target https://acme.com`.
- **Scope drift.** `SCOPE.md` is regenerated from `engagement.json` on every
  `scope add`, `scope remove`, and `init`.
- **Missing `hx scope remove`.** Added; it fails with exit 4 when the rule is
  absent. `hirox/SKILL.md` and the scope docs now use it instead of telling the
  agent to hand-edit state.
- **Concurrent writers.** A cross-platform `workspace_lock` guards every
  read-modify-write command, and `save_json`/`write_jsonl` write to unique
  temporary files before `os.replace`. Concurrent `coverage set`/`op add` no
  longer lose rows or duplicate IDs.
- **Exclusive intent claims.** `hx intent claim` refuses to reassign an intent
  already claimed by a different owner (exit 4).
- **Multi-surface operations.** Operations now carry a surface list
  (`/v1/documents/123` is `api` + `upload`; `/v1/orders/456` is `api` +
  `payment`; `/graphql` is `graphql` + `api`). `access-control` is eligible on
  `api`, `admin`, `html`, `payment`, `upload`, and `graphql`, and `auth-bypass`
  adds `payment` and `graphql`. IDOR/SQLi are no longer hidden on document,
  order, and GraphQL endpoints.
- **`--surface` override.** `hx op add --surface host` (comma-separated) lets an
  agent tag `host`, `service`, `artifact`, or `redirect` explicitly, so
  `infra`, `subdomain-takeover`, and `cloud-misconfig` are no longer permanently
  ineligible.
- **`partial` semantics.** `partial` remains a valid recorded verdict but no
  longer closes a class or operation gap; the sweep gate treats it as untested.
- **Matrix truncation.** `hx coverage matrix` renders every operation by default
  and prints a visible count when `--limit` truncates.

#### P1 - workflow consistency

- **Untriaged queue.** `hx report list --untriaged` is the authoritative queue
  (report without a triage block and finding without a decision). The router,
  orchestrator, and P06 prompt use it instead of a filename-prefix convention the
  CLI never implemented.
- **Report numbering.** Numbers are never reused after `MERGED-` renames or
  `NA-DISPROVED/` moves; the next number is the lowest unused integer across
  `reports/` recursively.
- **Template selection.** `hx report new` defaults to the engagement's
  `--platform` template and supports `immunefi`.
- **Duplicate report guard.** `hx report new --finding` refuses to create a
  second report for a finding that already has one.
- **Severity-folder rename.** P07 and P08 now pair the `mv` with
  `hx finding update --severity --dig`, so a severity rename cannot leave a
  dangling `dig` path.
- **Report lint.** JWT detection no longer aborts the remaining redaction checks,
  unredacted header detection accepts a leading list marker, and strict evidence
  requires at least one local artifact path that exists (remote image links no
  longer satisfy it).

#### P2 - references, installer, portability

- **HAR sanitizer.** Replaced the broken `python -` invocation with a working
  `sanitize-har.py` that redacts sensitive headers, request/response cookies, and
  sensitive query/form/JSON parameter names, and tells the operator to inspect
  `postData` and `content` by hand.
- **Broken references.** Fixed `hunt-smuggling` -> `hunt-http-smuggling`, removed
  the nonexistent `hunt-mass-assignment`, dropped dead `references/recon-stack.md`
  and `references/identity-fabric.md` links, cleaned upstream
  `docs/verification/*` paths, and replaced the Burp MCP tool name with a
  harness-agnostic instruction.
- **Doc contradictions.** Reconciled `amass` (not run in P00) and the token-suffix
  redaction rule (no stable suffix).
- **Reference checker.** `tests/test_install.py` now verifies every backticked
  markdown reference path resolves and every `hunt-*` stem exists.
- **Installer.** Installs Claude Code `commands/` into `.claude/commands`,
  honors `--link` for the CLI, and parses top-level frontmatter keys only
  (nested `metadata:` no longer overwrites `name`/`description`; `>` and `|`
  block scalars are folded).
- **Vendoring.** `scripts/vendor_refs.py` no longer hardcodes a personal path;
  it reads `CLAUDE_BUGHUNTER_DIR`, then a sibling checkout, then the plugin cache.
- **Portability.** P06/P07 use `hx` listing commands instead of POSIX-only
  `find`, and P00 states that its shell snippets assume bash.

### Added

- Regression tests for URL-prefix boundaries, scope remove/sync, concurrent
  writers, exclusive claims, multi-surface eligibility, `partial` gaps, surface
  override, matrix truncation, untriaged queue, report numbering, platform
  templates, lint regressions, reference resolution, and frontmatter parsing.
- Repository URLs now point at `https://github.com/h4nt3r2409/hiroX`.

### Fixed (audit round 2)

An adversarial re-review of the first remediation found ten further gaps; all are
fixed with regression coverage.

- **Encoded path escapes.** URL-prefix rules now deny paths whose decoded form
  contains an encoded separator, a matrix/param `;`, a backslash, or a `..`
  segment (`/app/%2e%2e/admin`, `/app/..%2fadmin`, `/app/..;/admin`).
- **Scheme confusion in `coverage set`.** Coverage checks the operation's own
  URL and scheme; an http-only rule no longer authorizes https coverage.
- **Scope-gate skip.** `coverage set` now requires a host or a matching
  operation and never records an unchecked row (exit 4 otherwise). Target-wide
  `global` rows remain allowed.
- **Lock deadline and ownership.** The timeout applies on every branch; a stale
  lock is reclaimed instead of spinning; the lock is released only while it
  still carries this process's token, so a POSIX stale reclaim cannot delete the
  reclaimer's lock.
- **Windows reader lock.** `_atomic_write` retries `os.replace` briefly and then
  raises a clean `BfError` (exit 4) instead of a traceback when a reader holds
  the target open.
- **Websocket ports.** `wss` defaults to 443 and `ws` to 80 in scope rules.
- **Legacy surface labels.** A stored free-form `surface` value (for example
  `profile`) no longer crashes read commands; unknown labels are ignored unless
  the user typed them via `--surface`.
- **Triage rerun.** Re-applying `NA`/`MERGED` to the same finding is a no-op;
  report names can no longer become `NA-NA-…` or `MERGED-MERGED-…`.
- **Frontmatter split.** The installer ends frontmatter only on a `---` line, so
  `---` inside a value or block scalar no longer truncates the description.
- **Missing `reports/`.** `hx report new` recreates the directory instead of
  crashing and leaving an orphan finding.

### Fixed (audit round 3)

Second adversarial review (R2-1 to R2-5); all fixed with regression coverage.

- **Encoded path scope bypass.** Path normalization now decodes iteratively
  until stable, rejects unresolved percent-escapes, and `check_scope` fails
  closed on any unsafe target path before evaluating rules. A path-scoped DENY
  can no longer be bypassed by a broader host ALLOW, and double-encoded
  traversals are denied against URL-prefix ALLOW rules.
- **Coverage scope bypass.** When an operation has a URL, only that URL is
  checked; a more specific deny is never overridden by a coarser candidate.
  Coverage set reads state inside one lock.
- **HAR sanitizer cookies.** Every cookie value is redacted unconditionally
  (JSESSIONID, PHPSESSID, connect.sid, csrftoken, __Host-session,
  ASP.NET_SessionId), and form-urlencoded POST bodies are scrubbed.
- **Intent claims and lock tokens.** Claiming a done/dropped intent or
  claiming someone else's intent without the matching owner fails with exit 4;
  lock tokens include pid, thread id, and a uuid.
- **Polish.** Duplicate report ownership is rejected on `finding add` and
  `finding update`; NA/MERGED triage prefixes no longer stack and MERGED always
  lands under `reports/`; the Immunefi template no longer duplicates Summary
  and has consistent spacing; the last stale brand reference is renamed; the
  installer summary reports skills and commands separately.

### Fixed (silently ignored scope.md)

- **Anchored workspace ignore rules.** The repo `.gitignore` had unanchored
  workspace patterns (`SCOPE.md`, `raw/`, ...). On a case-insensitive filesystem
  `SCOPE.md` matched `skills/hirox/references/scope.md`, so the merged scope
  reference was never committed while `scope-contract.md` was deleted. The
  workspace rules are now anchored to the repo root, `scope.md` is tracked, and
  `tests/test_install.py` asserts no shipped skill file is gitignored.

### Fixed (follow-up nits)

- **Unsafe-shape fallback in `coverage set`.** `_scope_candidate_check` now stops
  on a fail-closed refusal (`denied: ...`) as well as an explicit deny rule, so
  `hx coverage set --host api.acme.com --shape '/admin/../admin/secret'` with
  no matching operation can no longer fall through to the bare host and exit 0.
- **Scope docs merged.** `scope-contract.md` and `scope.md` (about 90%
  overlapping) are one file, `hirox/references/scope.md`; the duplicate is gone
  and the load order lists it once.
- **Write-back ordering.** Confirmed Medium+ is now written as
  `hx finding add`, then `hx report new --finding <id>` (the non-duplicating
  order) in `hirox/SKILL.md` and the vendored write-back footer. The dead-path
  cleanups are now part of `scripts/vendor_refs.py` post-processing so a
  re-vendor keeps them.
- **Upgrade cleanup.** `install.py` removes the 15 retired skill folders
  (`hx-core`, `hx-orchestrator`, `hx-scope`, and the 12 phase wrappers) from a
  target skills directory when they are hiroX's own packages (matched by
  `SKILL.md` `name`), and README has an upgrade note for manual removal.

### Changed (P3, approved)

- **Skill consolidation: 20 skills -> 5.** `hx-core`, `hx-orchestrator`,
  `hx-scope`, and the 12 phase wrapper skills are merged into `hirox`, which now
  carries the entry router, core contract, orchestrator files, scope, and every
  phase prompt under `references/phases/`. `hx-hunt`, `hx-payloads`, `hx-report`,
  and `hx-arsenal` are unchanged. Always-on skill-description footprint drops
  from ~5,858 to ~1,708 characters (about 71%).
- Phase prompts are still one file each; they moved to
  `skills/hirox/references/phases/phase-NN-*.md`, with a summary table in
  `references/phases/README.md`.
- Cross-references, README, DESIGN, commands, CLI `hx next` hints, and tests
  updated to the 5-skill layout. The installer summary now reports 5 skill
  copies and 3 commands.
