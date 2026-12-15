import contextlib
import importlib.util
import io
import json
import os
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEC = importlib.util.spec_from_file_location("hx", ROOT / "scripts" / "hx.py")
hx = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(hx)


def run(*args):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = hx.main([str(a) for a in args])
    return code, out.getvalue(), err.getvalue()


class WorkspaceTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home_tmp = tempfile.TemporaryDirectory()
        self._old_hx_home = os.environ.get("HX_HOME")
        os.environ["HX_HOME"] = self.home_tmp.name
        self.ws = Path(self.tmp.name)
        code, out, err = run("--workspace", self.ws, "init",
                             "--name", "acme", "--target", "acme.com")
        self.assertEqual(code, 0, err)
        run("--workspace", self.ws, "scope", "add", "--allow", "*.acme.com")

    def tearDown(self):
        if self._old_hx_home is None:
            os.environ.pop("HX_HOME", None)
        else:
            os.environ["HX_HOME"] = self._old_hx_home
        self.tmp.cleanup()
        self.home_tmp.cleanup()

    def test_init_tree(self):
        for rel in ("engagement.json", "SCOPE.md", "blackboard/goals.json",
                    "blackboard/operations.jsonl", "raw", "hunt", "reports",
                    "dig", "sensitive"):
            self.assertTrue((self.ws / rel).exists(), rel)
        eng = json.loads((self.ws / "engagement.json").read_text())
        self.assertEqual(eng["target"], "acme.com")
        self.assertEqual(eng["phase"], "p00")

    def test_scope_allow_deny(self):
        self.assertEqual(run("--workspace", self.ws, "scope", "add",
                             "--allow", "*.acme.com")[0], 0)
        self.assertEqual(run("--workspace", self.ws, "scope", "add",
                             "--deny", "admin.acme.com")[0], 0)
        self.assertEqual(run("--workspace", self.ws, "scope", "check",
                             "https://api.acme.com/v1")[0], 0)
        self.assertEqual(run("--workspace", self.ws, "scope", "check",
                             "https://admin.acme.com")[0], 2)
        self.assertEqual(run("--workspace", self.ws, "scope", "check",
                             "https://other.example")[0], 2)

    def test_scope_cidr_and_regex(self):
        run("--workspace", self.ws, "scope", "add", "--allow", "10.0.0.0/24")
        run("--workspace", self.ws, "scope", "add", "--allow",
            "regex:^api[0-9]+\\.acme\\.com$")
        self.assertEqual(run("--workspace", self.ws, "scope", "check",
                             "http://10.0.0.5")[0], 0)
        self.assertEqual(run("--workspace", self.ws, "scope", "check",
                             "api12.acme.com")[0], 0)
        self.assertEqual(run("--workspace", self.ws, "scope", "check",
                             "10.0.1.5")[0], 2)

    def test_url_prefix_scope_is_path_scoped(self):
        run("--workspace", self.ws, "scope", "add", "--allow",
            "https://app.other.test/special")
        self.assertEqual(run("--workspace", self.ws, "scope", "check",
                             "https://app.other.test/special/settings")[0], 0)
        self.assertEqual(run("--workspace", self.ws, "scope", "check",
                             "https://app.other.test/other")[0], 2)

    def test_op_and_coverage(self):
        code, out, _ = run("--workspace", self.ws, "op", "add",
                           "--method", "GET", "--url",
                           "https://api.acme.com/v1/users/123",
                           "--auth", "user_a")
        self.assertEqual(code, 0)
        self.assertIn("/v1/users/{id}", out)
        code, _, _ = run("--workspace", self.ws, "coverage", "set",
                         "--class", "idor", "--shape", "v1/users/{id}",
                         "--identity", "user_a", "--verdict", "tested",
                         "--evidence", "raw/responses/x.json")
        self.assertEqual(code, 0)
        code, out, _ = run("--workspace", self.ws, "coverage", "list")
        self.assertIn("access-control", out)

    def test_multi_host_is_not_deduped(self):
        run("--workspace", self.ws, "op", "add", "--method", "GET",
            "--url", "https://api.acme.com/v1/users/1", "--auth", "user_a")
        code, out, _ = run("--workspace", self.ws, "op", "add", "--method", "GET",
                           "--url", "https://api2.acme.com/v1/users/1",
                           "--auth", "user_a")
        self.assertEqual(code, 0)
        self.assertIn("O-002", out)
        code, out, _ = run("--workspace", self.ws, "op", "list")
        self.assertEqual(out.count("/v1/users/{id}"), 2)
        # Coverage on one host must not close the other host.
        run("--workspace", self.ws, "coverage", "set", "--class", "idor",
            "--shape", "v1/users/{id}", "--host", "api.acme.com",
            "--identity", "user_a", "--verdict", "tested",
            "--evidence", "raw/x.json")
        code, out, _ = run("--workspace", self.ws, "coverage", "gaps")
        self.assertIn("api2.acme.com", out)

    def test_candidate_triage_fields(self):
        # `report new --title` creates F-001 and points it at REPORT-01.
        code, out, err = run("--workspace", self.ws, "report", "new",
                             "--title", "Cross-tenant read needs identifier",
                             "--severity", "MEDIUM", "--class", "access-control",
                             "--asset", "https://api.acme.com/v1/documents/{id}")
        self.assertEqual(code, 0, err)
        code, out, err = run("--workspace", self.ws, "finding", "triage",
                             "F-001", "--decision", "CANDIDATE",
                             "--severity", "MEDIUM", "--reason", "primitive proven",
                             "--primitive-proven", "A reads B with UUID",
                             "--prerequisite", "victim UUID source",
                             "--p07-tests", "list, search",
                             "--disproof-stop", "all sources fail",
                             "--validation-constraint", "NONE")
        self.assertEqual(code, 0, err)
        text = (self.ws / "reports" / "REPORT-01.md").read_text()
        self.assertIn("Primitive proven: A reads B with UUID", text)
        self.assertIn("P07 prerequisite-first tests: list, search", text)
        self.assertIn("Dig path: dig/MEDIUM-", text)

    def test_report_lint_and_triage(self):
        code, out, err = run("--workspace", self.ws, "report", "new",
                             "--title", "Cross-tenant document read",
                             "--severity", "HIGH", "--class", "access-control",
                             "--asset", "https://api.acme.com/v1/documents/{id}")
        self.assertEqual(code, 0, err)
        report = self.ws / "reports" / "REPORT-01.md"
        self.assertTrue(report.exists())
        # Fill the template with concrete content; an untouched template must
        # fail lint because it has no real evidence.
        report.write_text("""# Cross-tenant document read

## Summary
A can read B's document by id.

## Affected Asset
https://api.acme.com/v1/documents/{id}

## Severity

HIGH

## Prerequisites
- Attacker starting state: any user
- Victim state: any user
- Required interaction: none
- Required knowledge: the document id

## Steps to Reproduce
1. Send the exact request.

## Proof of Concept
GET /v1/documents/2

## Evidence
![impact](screenshots/01-impact.png)
![control](screenshots/02-control.png)

## Impact
A reads B's document body.

## Remediation
Enforce tenant scoping.

## References
CWE-639
""", encoding="utf-8")
        code, _, _ = run("--workspace", self.ws, "report", "lint",
                         str(report))
        self.assertEqual(code, 3)  # missing evidence image files
        (self.ws / "reports" / "screenshots").mkdir()
        (self.ws / "reports" / "screenshots" / "01-impact.png").write_bytes(b"x")
        (self.ws / "reports" / "screenshots" / "02-control.png").write_bytes(b"x")
        code, out, _ = run("--workspace", self.ws, "report", "lint",
                           str(report))
        self.assertEqual(code, 0, out)
        # `report new` already created F-001 and linked it to REPORT-01.
        code, out, err = run("--workspace", self.ws, "finding", "triage",
                             "F-001", "--decision", "DIG", "--severity", "HIGH",
                             "--reason", "Concrete cross-tenant read")
        self.assertEqual(code, 0, err)
        text = report.read_text()
        self.assertIn("<!-- TRIAGE -->", text)
        self.assertIn("Decision: DIG", text)
        self.assertTrue((self.ws / "dig" / "HIGH-cross-tenant-document-read"
                         / "v1" / "report.md").exists())

    def test_phase_p00_gate(self):
        code, _, _ = run("--workspace", self.ws, "phase", "finish", "p00")
        self.assertEqual(code, 3)
        (self.ws / "raw" / "scope-hosts.txt").write_text("acme.com\n")
        (self.ws / "hunt" / "phase-00-recon.md").write_text("# Recon\n")
        run("--workspace", self.ws, "op", "add", "--method", "GET",
            "--url", "https://acme.com/")
        code, out, _ = run("--workspace", self.ws, "phase", "finish", "p00")
        self.assertEqual(code, 0, out)

    def test_validate_and_export(self):
        code, _, _ = run("--workspace", self.ws, "validate")
        self.assertEqual(code, 0)
        code, _, _ = run("--workspace", self.ws, "export", "--format", "md")
        self.assertEqual(code, 0)
        self.assertTrue((self.ws / "STATE.md").exists())

    def test_clean_shape(self):
        self.assertEqual(
            hx.clean_shape("C:/Program Files/Git/v1/users/{id}"),
            "/v1/users/{id}")
        self.assertEqual(hx.clean_shape("/v1/users/{id}"), "/v1/users/{id}")
        self.assertEqual(hx.clean_shape("v1/users/{id}"), "/v1/users/{id}")
        self.assertEqual(hx.clean_shape("global"), "global")

    def test_coverage_refuses_out_of_scope_host(self):
        code, out, _ = run("--workspace", self.ws, "coverage", "set",
                           "--class", "idor", "--shape", "/x",
                           "--host", "evil.example",
                           "--verdict", "tested", "--evidence", "raw/x")
        self.assertEqual(code, 2)

    def test_p07_candidate_gate_does_not_crash(self):
        (self.ws / "blackboard" / "findings.jsonl").write_text(
            '{"id": "F-001", "status": "candidate", "dig": "dig/MEDIUM-x",'
            ' "title": "x"}\n', encoding="utf-8")
        (self.ws / "dig" / "MEDIUM-x" / "v1").mkdir(parents=True)
        fails = hx.gate_p07(self.ws)
        self.assertTrue(any("candidate" in f for f in fails))

    def test_p09_gate_reads_version_folder(self):
        dig = self.ws / "dig" / "HIGH-x"
        (dig / "v2").mkdir(parents=True)
        (dig / "v2" / "report.md").write_text("# x\n", encoding="utf-8")
        (self.ws / "blackboard" / "findings.jsonl").write_text(
            '{"id": "F-001", "status": "verified", "dig": "dig/HIGH-x",'
            ' "report": "reports/REPORT-01.md", "severity": "HIGH"}\n',
            encoding="utf-8")
        self.assertTrue(any("P09-TRIAGE-GATE" in f for f in hx.gate_p09(self.ws)))
        (dig / "v2" / "P09-TRIAGE-GATE.md").write_text("# gate\n", encoding="utf-8")
        # The report is a one-line stub, so lint still fails; the missing-file
        # check must no longer be the failure.
        fails = hx.gate_p09(self.ws)
        self.assertFalse(any("missing" in f and "P09" in f for f in fails))

    # ---------------- P0-1: URL-prefix scope boundaries ----------------

    def test_url_prefix_denies_host_suffix_and_scheme(self):
        # A fresh workspace with no host-level rule, so only the URL rule can match.
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            run("--workspace", ws, "init", "--name", "x", "--target", "other.test")
            run("--workspace", ws, "scope", "add", "--allow", "https://acme.com")
            self.assertEqual(run("--workspace", ws, "scope", "check",
                                 "https://acme.com/x")[0], 0)
            self.assertEqual(run("--workspace", ws, "scope", "check",
                                 "https://acme.com.evil.com/x")[0], 2)
            self.assertEqual(run("--workspace", ws, "scope", "check",
                                 "http://acme.com/x")[0], 2)
            self.assertEqual(run("--workspace", ws, "scope", "check",
                                 "https://acme.com:8443/x")[0], 2)

    def test_url_prefix_denies_path_boundary_sibling(self):
        run("--workspace", self.ws, "scope", "add", "--allow",
            "https://app.other.test/app")
        self.assertEqual(run("--workspace", self.ws, "scope", "check",
                             "https://app.other.test/app")[0], 0)
        self.assertEqual(run("--workspace", self.ws, "scope", "check",
                             "https://app.other.test/app/settings")[0], 0)
        self.assertEqual(run("--workspace", self.ws, "scope", "check",
                             "https://app.other.test/app-admin")[0], 2)
        self.assertEqual(run("--workspace", self.ws, "scope", "check",
                             "https://app.other.test/app/../admin")[0], 2)

    def test_init_target_url_stores_host(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            code, _, err = run("--workspace", ws, "init", "--name", "x",
                               "--target", "https://acme.com")
            self.assertEqual(code, 0, err)
            eng = json.loads((ws / "engagement.json").read_text())
            self.assertEqual(eng["target_norm"], "acme.com")
            self.assertEqual(run("--workspace", ws, "scope", "check",
                                 "acme.com")[0], 0)

    # ---------------- P0-2: scope remove + SCOPE.md sync ----------------

    def test_scope_remove_and_md_sync(self):
        run("--workspace", self.ws, "scope", "add", "--allow", "api.acme.com")
        md = (self.ws / "SCOPE.md").read_text()
        self.assertIn("api.acme.com", md)
        code, _, _ = run("--workspace", self.ws, "scope", "remove",
                         "--allow", "api.acme.com")
        self.assertEqual(code, 0)
        md = (self.ws / "SCOPE.md").read_text()
        self.assertNotIn("api.acme.com", md)
        eng = json.loads((self.ws / "engagement.json").read_text())
        pats = [r["pattern"] for r in eng["scope"]["allow"]]
        self.assertNotIn("api.acme.com", pats)
        # Removing a rule that is not present fails cleanly.
        code, _, _ = run("--workspace", self.ws, "scope", "remove",
                         "--allow", "api.acme.com")
        self.assertEqual(code, 4)

    # ---------------- P0-3: concurrent writers ----------------

    def test_concurrent_writes_do_not_duplicate_ids(self):
        import threading
        errors = []

        def work(i):
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    code, _, err = run("--workspace", self.ws, "coverage", "set",
                                       "--class", "xss", "--shape", f"/p{i}",
                                       "--host", "api.acme.com",
                                       "--verdict", "tested", "--evidence", "raw/x")
                if code != 0:
                    errors.append(err)
            except Exception as exc:  # noqa: BLE001
                errors.append(str(exc))

        # redirect_stdout is process-global; keep the whole run covered so
        # worker prints cannot leak into the test report.
        with contextlib.redirect_stdout(io.StringIO()):
            threads = [threading.Thread(target=work, args=(i,)) for i in range(12)]
            for t in threads:
                t.start()
            for t in threads:
                t.join()
        self.assertEqual(errors, [])
        rows = [json.loads(line) for line in
                (self.ws / "blackboard" / "coverage.jsonl").read_text().splitlines()
                if line.strip()]
        self.assertEqual(len(rows), 12)
        self.assertEqual(len({r["id"] for r in rows}), 12)
        code, _, _ = run("--workspace", self.ws, "validate")
        self.assertEqual(code, 0)

    def test_intent_claim_is_exclusive(self):
        run("--workspace", self.ws, "intent", "add", "--title", "t",
            "--class", "xss", "--risk", "low")
        code, _, _ = run("--workspace", self.ws, "intent", "claim", "I-001",
                         "--owner", "w1")
        self.assertEqual(code, 0)
        code, _, err = run("--workspace", self.ws, "intent", "claim", "I-001",
                           "--owner", "w2")
        self.assertEqual(code, 4)
        self.assertIn("already claimed", err)

    def test_concurrent_finding_add_does_not_duplicate_ids(self):
        import threading
        errors = []

        def work(i):
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    code, _, err = run("--workspace", self.ws, "finding", "add",
                                       "--title", f"F{i}", "--severity", "HIGH",
                                       "--class", "xss",
                                       "--asset", "https://acme.com/")
                if code != 0:
                    errors.append(err)
            except Exception as exc:  # noqa: BLE001
                errors.append(str(exc))

        with contextlib.redirect_stdout(io.StringIO()):
            threads = [threading.Thread(target=work, args=(i,)) for i in range(8)]
            for t in threads:
                t.start()
            for t in threads:
                t.join()
        self.assertEqual(errors, [])
        rows = [json.loads(line) for line in
                (self.ws / "blackboard" / "findings.jsonl").read_text().splitlines()
                if line.strip()]
        self.assertEqual(len(rows), 8)
        self.assertEqual(len({r["id"] for r in rows}), 8)
        code, _, _ = run("--workspace", self.ws, "validate")
        self.assertEqual(code, 0)

    # ---------------- audit round 2: scope encodings / schemes ----------------

    def test_scope_denies_encoded_path_escapes(self):
        run("--workspace", self.ws, "scope", "add", "--allow",
            "https://app.other.test/app")
        for target in ("https://app.other.test/app/%2e%2e/admin",
                       "https://app.other.test/app/..%2fadmin",
                       "https://app.other.test/app/..;/admin",
                       "https://app.other.test/app/%2e%2e%2fadmin"):
            self.assertEqual(run("--workspace", self.ws, "scope", "check",
                                 target)[0], 2, target)

    def test_scope_websocket_default_port(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            run("--workspace", ws, "init", "--name", "x", "--target", "other.test")
            run("--workspace", ws, "scope", "add", "--allow", "wss://acme.com/ws")
            self.assertEqual(run("--workspace", ws, "scope", "check",
                                 "wss://acme.com:443/ws")[0], 0)
            self.assertEqual(run("--workspace", ws, "scope", "check",
                                 "wss://acme.com:80/ws")[0], 2)

    def test_coverage_scheme_must_match_rule(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            run("--workspace", ws, "init", "--name", "x", "--target", "other.test")
            run("--workspace", ws, "scope", "add", "--allow", "http://acme.com/app")
            run("--workspace", ws, "op", "add", "--method", "GET",
                "--url", "https://acme.com/app/x")
            code, _, _ = run("--workspace", ws, "coverage", "set",
                             "--class", "xss", "--shape", "/app/x",
                             "--host", "acme.com", "--verdict", "tested",
                             "--evidence", "raw/x")
            self.assertEqual(code, 2)

    def test_coverage_requires_host_or_operation(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            run("--workspace", ws, "init", "--name", "x", "--target", "other.test")
            run("--workspace", ws, "scope", "add", "--allow", "https://acme.com/app")
            code, _, err = run("--workspace", ws, "coverage", "set",
                               "--class", "access-control",
                               "--shape", "/admin/users/{id}",
                               "--verdict", "tested", "--evidence", "raw/none")
            self.assertEqual(code, 4)
            self.assertIn("--host", err)

    def test_legacy_freeform_surface_does_not_break_reads(self):
        run("--workspace", self.ws, "op", "add", "--method", "GET",
            "--url", "https://api.acme.com/settings/profile")
        path = self.ws / "blackboard" / "operations.jsonl"
        rows = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
        rows[0]["surface"] = "profile"
        rows[0].pop("surfaces", None)
        path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
        for cmd in (("status",), ("brief",), ("next",), ("op", "list"),
                    ("coverage", "gaps")):
            code, _, err = run("--workspace", self.ws, *cmd)
            self.assertEqual(code, 0, f"{cmd}: {err}")

    def test_triage_na_rerun_is_idempotent(self):
        run("--workspace", self.ws, "report", "new", "--title", "A", "--severity",
            "LOW", "--class", "xss", "--asset", "https://acme.com/")
        run("--workspace", self.ws, "finding", "triage", "F-001", "--decision",
            "NA", "--severity", "LOW", "--reason", "low")
        run("--workspace", self.ws, "finding", "triage", "F-001", "--decision",
            "NA", "--severity", "LOW", "--reason", "low")
        names = [p.name for p in (self.ws / "reports" / "NA-DISPROVED").iterdir()]
        self.assertEqual(names, ["NA-REPORT-01.md"])

    def test_report_new_creates_reports_dir(self):
        import shutil as _shutil
        _shutil.rmtree(self.ws / "reports")
        code, out, err = run("--workspace", self.ws, "report", "new",
                             "--title", "A", "--severity", "HIGH",
                             "--class", "xss", "--asset", "https://acme.com/")
        self.assertEqual(code, 0, err)
        self.assertTrue((self.ws / "reports" / "REPORT-01.md").is_file())

    def test_lock_timeout_with_stale_lock(self):
        import time as _time
        lock = self.ws / "blackboard" / ".lock"
        lock.write_text("other-owner", encoding="ascii")
        old = _time.time() - 3600
        os.utime(lock, (old, old))
        # A stale lock is reclaimed immediately, not spun on.
        with hx.workspace_lock(self.ws, timeout=1):
            self.assertTrue(lock.exists())

    def test_lock_deadline_and_ownership(self):
        import time as _time
        lock = self.ws / "blackboard" / ".lock"
        # A fresh held lock must time out, not spin forever.
        lock.write_text("held-by-other", encoding="ascii")
        start = _time.monotonic()
        with self.assertRaises(hx.BfError):
            with hx.workspace_lock(self.ws, timeout=0.5):
                pass
        self.assertLess(_time.monotonic() - start, 3.0)
        # Release only deletes the lock while it is still ours.
        lock.unlink()
        with hx.workspace_lock(self.ws, timeout=1):
            lock.write_text("replacement-owner", encoding="ascii")
        self.assertTrue(lock.exists())
        self.assertEqual(lock.read_text(encoding="ascii"), "replacement-owner")
        lock.unlink()

    def test_atomic_write_reports_busy_target(self):
        from unittest import mock
        goals = self.ws / "blackboard" / "goals.json"
        real_replace = os.replace
        calls = {"n": 0}

        def flaky(src, dst):
            calls["n"] += 1
            if calls["n"] <= 2:
                raise PermissionError("busy")
            return real_replace(src, dst)

        with mock.patch.object(hx.os, "replace", side_effect=flaky):
            code, _, err = run("--workspace", self.ws, "goal", "add", "x")
        self.assertEqual(code, 0, err)  # bounded retry succeeds

        def always_busy(src, dst):
            raise PermissionError("busy")

        with mock.patch.object(hx.os, "replace", side_effect=always_busy):
            code, _, err = run("--workspace", self.ws, "goal", "add", "y")
        self.assertEqual(code, 4)
        self.assertIn("open in another process", err)

    # ---------------- nit: unsafe shape must not fall through to bare host -------

    def test_coverage_unsafe_shape_does_not_fall_back_to_host(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            run("--workspace", ws, "init", "--name", "x", "--target", "other.test")
            run("--workspace", ws, "scope", "add", "--allow", "*.acme.com")
            # No matching operation: only --host + shape. The unsafe shape must
            # not be allowed by falling back to the bare host candidate.
            code, _, _ = run("--workspace", ws, "coverage", "set",
                             "--class", "access-control",
                             "--shape", "/admin/../admin/secret",
                             "--host", "api.acme.com",
                             "--verdict", "tested", "--evidence", "raw/x")
            self.assertEqual(code, 2)
            # A safe shape on the same host still works.
            code, _, _ = run("--workspace", ws, "coverage", "set",
                             "--class", "access-control", "--shape", "/api/ok",
                             "--host", "api.acme.com",
                             "--verdict", "tested", "--evidence", "raw/x")
            self.assertEqual(code, 0)

    # ---------------- R4-1: next routing + untriaged gate_p07 ----------------

    def test_next_routes_untriaged_finding_to_p06_not_p07(self):
        run("--workspace", self.ws, "report", "new", "--title", "IDOR in docs",
            "--severity", "HIGH", "--class", "access-control",
            "--asset", "https://api.acme.com/v1/docs/{id}")
        code, out, err = run("--workspace", self.ws, "next")
        self.assertEqual(code, 0, err)
        self.assertIn("p06", out.lower())
        self.assertIn("triage", out.lower())
        self.assertNotIn("phase 07", out.lower())

    def test_next_routes_triaged_candidate_to_p07(self):
        run("--workspace", self.ws, "report", "new", "--title", "IDOR candidate",
            "--severity", "MEDIUM", "--class", "access-control",
            "--asset", "https://api.acme.com/v1/docs/{id}")
        run("--workspace", self.ws, "finding", "triage", "F-001", "--decision",
            "CANDIDATE", "--severity", "MEDIUM", "--reason", "primitive proven",
            "--prerequisite", "victim id")
        code, out, err = run("--workspace", self.ws, "next")
        self.assertEqual(code, 0, err)
        self.assertIn("phase 07", out.lower())

    def test_gate_p07_untriaged_candidate_without_dig(self):
        (self.ws / "blackboard" / "findings.jsonl").write_text(
            '{"id": "F-001", "status": "candidate", "dig": "", "title": "x"}\n',
            encoding="utf-8")
        # A decoy v2 at workspace root must not satisfy the gate.
        (self.ws / "v2").mkdir()
        (self.ws / "v2" / "report.md").write_text("# decoy\n", encoding="utf-8")
        fails = hx.gate_p07(self.ws)
        self.assertTrue(any("no dig folder" in f and "p06" in f for f in fails), fails)

    def test_next_recommends_p03_when_coverage_closed_and_no_closeout(self):
        (self.ws / "raw" / "scope-hosts.txt").write_text("acme.com\n")
        (self.ws / "hunt" / "phase-00-recon.md").write_text("# Recon\n")
        run("--workspace", self.ws, "op", "add", "--method", "GET",
            "--url", "https://api.acme.com/v1/x/1", "--auth", "user_a")
        run("--workspace", self.ws, "access", "set", "--mode", "UNAUTH")
        for cls in hx.CLASSES:
            run("--workspace", self.ws, "coverage", "set", "--class", cls,
                "--shape", "global", "--verdict", "not_applicable",
                "--note", "synthetic")
        run("--workspace", self.ws, "coverage", "set", "--class", "access-control",
            "--shape", "/v1/x/{id}", "--host", "api.acme.com",
            "--identity", "user_a", "--verdict", "tested",
            "--evidence", "raw/x")
        code, out, err = run("--workspace", self.ws, "next")
        self.assertEqual(code, 0, err)
        self.assertIn("p03", out.lower())
        self.assertIn("closeout", out.lower())

    # ---------------- R4-2: ancestor workspace discovery ----------------

    def test_ws_from_walks_up_from_subdirectory(self):
        from unittest import mock
        ws_a = self.ws
        other = Path(self.tmp.name) / "other-ws"
        run("--workspace", other, "init", "--name", "other", "--target", "o.example")
        deep = ws_a / "dig" / "HIGH-foo" / "v2"
        deep.mkdir(parents=True)
        prev = os.getcwd()
        try:
            os.chdir(deep)
            with mock.patch.dict(os.environ, {"HX_WORKSPACE": str(other)}):
                code, out, err = run("status")
                self.assertEqual(code, 0, err)
                self.assertIn("acme (acme.com)", out)
                self.assertNotIn("other (o.example)", out)
        finally:
            os.chdir(prev)

    def test_init_in_subdirectory_does_not_mutate_parent_workspace(self):
        ws = self.ws
        before = (ws / "engagement.json").read_text(encoding="utf-8")
        sub = ws / "dig" / "HIGH-foo" / "v2"
        sub.mkdir(parents=True)
        prev = os.getcwd()
        try:
            os.chdir(sub)
            code, out, err = run("init", "--name", "child", "--target", "child.example")
            # The nested subfolder already has a parent workspace; init targets
            # cwd directly and must not overwrite the parent engagement.
            self.assertEqual(code, 0, err)
            self.assertTrue((sub / "engagement.json").is_file())
            self.assertEqual((ws / "engagement.json").read_text(encoding="utf-8"), before)
        finally:
            os.chdir(prev)

    # ---------------- R4-4: p02 matrix freshness + p09 needs_evidence ----------

    def test_gate_p02_rejects_stale_matrix(self):
        import time as _time
        (self.ws / "raw" / "scope-hosts.txt").write_text("acme.com\n")
        run("--workspace", self.ws, "op", "add", "--method", "GET",
            "--url", "https://api.acme.com/v1/x/1", "--auth", "user_a")
        for cls in hx.CLASSES:
            run("--workspace", self.ws, "coverage", "set", "--class", cls,
                "--shape", "global", "--verdict", "not_applicable", "--note", "synthetic")
        run("--workspace", self.ws, "coverage", "set", "--class", "access-control",
            "--shape", "/v1/x/{id}", "--host", "api.acme.com", "--identity", "user_a",
            "--verdict", "tested", "--evidence", "raw/x")
        run("--workspace", self.ws, "coverage", "matrix")
        self.assertEqual(hx.gate_p02(self.ws), [])
        # Touch the coverage ledger so the matrix is older.
        _time.sleep(0.01)
        (self.ws / "blackboard" / "coverage.jsonl").write_text(
            (self.ws / "blackboard" / "coverage.jsonl").read_text(encoding="utf-8"),
            encoding="utf-8")
        fails = hx.gate_p02(self.ws)
        self.assertTrue(any("older than" in f for f in fails), fails)

    def test_p09_needs_evidence_status_and_gate(self):
        run("--workspace", self.ws, "report", "new", "--title", "x", "--severity",
            "HIGH", "--class", "xss", "--asset", "https://acme.com/")
        run("--workspace", self.ws, "finding", "triage", "F-001", "--decision",
            "DIG", "--severity", "HIGH", "--reason", "ok")
        code, _, err = run("--workspace", self.ws, "finding", "status", "F-001",
                           "--status", "needs_evidence")
        self.assertEqual(code, 0, err)
        rows = [json.loads(l) for l in
                (self.ws / "blackboard" / "findings.jsonl").read_text().splitlines()
                if l.strip()]
        self.assertEqual(rows[0]["status"], "needs_evidence")
        fails = hx.gate_p09(self.ws)
        self.assertTrue(any("needs_evidence" in f for f in fails), fails)
        # next routes needs_evidence back to the evidence-gap step
        code, out, _ = run("--workspace", self.ws, "next")
        self.assertEqual(code, 0)
        self.assertIn("evidence gap", out.lower())

    def test_p09_gate_fails_when_decision_is_needs_evidence(self):
        row = {"id": "F-001", "status": "verified", "dig": "dig/HIGH-x",
               "report": "reports/REPORT-01.md", "severity": "HIGH"}
        (self.ws / "blackboard" / "findings.jsonl").write_text(
            json.dumps(row) + "\n", encoding="utf-8")
        dig = self.ws / "dig" / "HIGH-x" / "v2"
        dig.mkdir(parents=True)
        (dig / "report.md").write_text("# x\n", encoding="utf-8")
        (dig / "P09-TRIAGE-GATE.md").write_text(
            "# P09\n\n## Decision\nNEEDS-EVIDENCE\n", encoding="utf-8")
        fails = hx.gate_p09(self.ws)
        self.assertTrue(any("NEEDS-EVIDENCE" in f for f in fails), fails)

    # ---------------- R2-1: encoded/traversal/double-encoded paths ----------------

    def test_deny_rule_survives_encoded_and_traversal_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            run("--workspace", ws, "init", "--name", "x", "--target", "other.test")
            run("--workspace", ws, "scope", "add", "--allow", "app.acme.com")
            run("--workspace", ws, "scope", "add", "--deny", "https://app.acme.com/admin")
            for bad in ("https://app.acme.com/admin/%2e/users",
                        "https://app.acme.com/admin/foo%2fbar",
                        "https://app.acme.com/admin/..;/users",
                        "https://app.acme.com/admin/../admin/users",
                        "https://app.acme.com/admin;jsessionid=1/users"):
                self.assertEqual(run("--workspace", ws, "scope", "check", bad)[0], 2, bad)
            self.assertEqual(run("--workspace", ws, "scope", "check",
                                 "https://app.acme.com/public")[0], 0)

    def test_allow_rule_denies_double_encoded_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            run("--workspace", ws, "init", "--name", "x", "--target", "other.test")
            run("--workspace", ws, "scope", "add", "--allow", "https://app.acme.com/app")
            for bad in ("https://app.acme.com/app/%252e%252e/admin",
                        "https://app.acme.com/app/test%252f..%252fadmin"):
                self.assertEqual(run("--workspace", ws, "scope", "check", bad)[0], 2, bad)
            self.assertEqual(run("--workspace", ws, "scope", "check",
                                 "https://app.acme.com/app/ok")[0], 0)

    # ---------------- R2-2: coverage must not bypass path-scoped deny ----------------

    def test_coverage_respects_path_scoped_deny(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            run("--workspace", ws, "init", "--name", "x", "--target", "other.test")
            run("--workspace", ws, "scope", "add", "--allow", "*.acme.com")
            run("--workspace", ws, "scope", "add", "--deny", "https://api.acme.com/admin")
            run("--workspace", ws, "op", "add", "--method", "GET",
                "--url", "https://api.acme.com/admin/users/1")
            self.assertEqual(run("--workspace", ws, "scope", "check",
                                 "https://api.acme.com/admin/users/1")[0], 2)
            code, _, _ = run("--workspace", ws, "coverage", "set",
                             "--class", "idor", "--shape", "/admin/users/{id}",
                             "--host", "api.acme.com", "--verdict", "tested",
                             "--evidence", "raw/x")
            self.assertEqual(code, 2)

    # ---------------- R2-4: intent claim is exclusive ----------------

    def test_intent_claim_without_owner_and_after_done_fails(self):
        run("--workspace", self.ws, "intent", "add", "--title", "t", "--class", "xss")
        self.assertEqual(run("--workspace", self.ws, "intent", "claim", "I-001",
                             "--owner", "w1")[0], 0)
        code, _, err = run("--workspace", self.ws, "intent", "claim", "I-001")
        self.assertEqual(code, 4)
        self.assertIn("already claimed", err)
        rows = [json.loads(l) for l in
                (self.ws / "blackboard" / "intents.jsonl").read_text().splitlines()
                if l.strip()]
        self.assertEqual(rows[0]["owner"], "w1")
        # Self-reclaim is idempotent.
        self.assertEqual(run("--workspace", self.ws, "intent", "claim", "I-001",
                             "--owner", "w1")[0], 0)
        run("--workspace", self.ws, "intent", "done", "I-001", "--result", "r")
        code, _, err = run("--workspace", self.ws, "intent", "claim", "I-001",
                           "--owner", "w2")
        self.assertEqual(code, 4)
        self.assertIn("already done", err)

    # ---------------- R2-5: polish ----------------

    def test_cross_disposition_triage_does_not_stack_prefixes(self):
        run("--workspace", self.ws, "report", "new", "--title", "A", "--severity",
            "MEDIUM", "--class", "xss", "--asset", "https://acme.com/")
        run("--workspace", self.ws, "finding", "triage", "F-001", "--decision",
            "NA", "--severity", "LOW", "--reason", "low")
        run("--workspace", self.ws, "finding", "triage", "F-001", "--decision",
            "MERGED", "--severity", "MEDIUM", "--reason", "dup",
            "--merged-into", "reports/REPORT-09.md")
        self.assertTrue((self.ws / "reports" / "MERGED-REPORT-01.md").is_file())
        names = [p.name for p in (self.ws / "reports").rglob("*REPORT-01.md")]
        self.assertEqual(sorted(names), ["MERGED-REPORT-01.md"])

    def test_immunefi_template_sections(self):
        code, _, err = run("--workspace", self.ws, "report", "new", "--title", "T",
                           "--severity", "HIGH", "--class", "xss",
                           "--asset", "https://acme.com/", "--template", "immunefi")
        self.assertEqual(code, 0, err)
        text = (self.ws / "reports" / "REPORT-01.md").read_text()
        self.assertIn("## Root Cause and Attack Path", text)
        self.assertNotIn("## Vulnerability Details", text)
        self.assertIn("monitoring step.\n\n## References", text)

    # ---------------- P0-4: multi-surface eligibility ----------------

    def test_idor_endpoints_are_eligible_for_access_control(self):
        for url in ("https://api.acme.com/v1/documents/123",
                    "https://api.acme.com/v1/orders/456",
                    "https://api.acme.com/graphql"):
            run("--workspace", self.ws, "op", "add", "--method", "GET",
                "--url", url, "--auth", "user_a")
        gaps = hx.coverage_gaps(self.ws)
        ac_cells = {c["shape"] for c in gaps["strict_cells"]
                    if c["class"] == "access-control"}
        self.assertIn("/v1/documents/{id}", ac_cells)
        self.assertIn("/v1/orders/{id}", ac_cells)
        self.assertIn("/graphql", ac_cells)

    def test_partial_verdict_does_not_close_gap(self):
        run("--workspace", self.ws, "op", "add", "--method", "GET",
            "--url", "https://api.acme.com/v1/things/1", "--auth", "user_a")
        run("--workspace", self.ws, "coverage", "set", "--class", "access-control",
            "--shape", "/v1/things/{id}", "--host", "api.acme.com",
            "--identity", "user_a", "--verdict", "partial", "--evidence", "raw/x")
        gaps = hx.coverage_gaps(self.ws)
        self.assertIn("access-control", gaps["class_gaps"])
        self.assertTrue(gaps["untested_ops"])

    def test_surface_override_and_matrix_limit(self):
        code, out, _ = run("--workspace", self.ws, "op", "add", "--method", "GET",
                           "--url", "https://acme.com/", "--surface", "host")
        self.assertEqual(code, 0)
        self.assertIn("host", out)
        gaps = hx.coverage_gaps(self.ws)
        # A host-only surface makes infra/subdomain classes eligible.
        host_cells = {c["class"] for c in gaps["strict_cells"]}
        self.assertIn("infra", host_cells)
        for i in range(25):
            run("--workspace", self.ws, "op", "add", "--method", "GET",
                "--url", f"https://api.acme.com/p{i}")
        out_path = self.ws / "hunt" / "matrix.md"
        run("--workspace", self.ws, "coverage", "matrix", "--out", str(out_path))
        text = out_path.read_text()
        # 26 ops: no silent truncation and a visible header count.
        self.assertIn("/p24", text)

    # ---------------- P1-1: untriaged queue ----------------

    def test_untriaged_queue_empties_after_triage(self):
        run("--workspace", self.ws, "report", "new", "--title", "A", "--severity",
            "HIGH", "--class", "xss", "--asset", "https://acme.com/")
        run("--workspace", self.ws, "report", "new", "--title", "B", "--severity",
            "MEDIUM", "--class", "xss", "--asset", "https://acme.com/")
        code, out, _ = run("--workspace", self.ws, "report", "list", "--untriaged")
        self.assertEqual(code, 0)
        self.assertIn("REPORT-01.md", out)
        self.assertIn("REPORT-02.md", out)
        run("--workspace", self.ws, "finding", "triage", "F-001", "--decision",
            "DIG", "--severity", "HIGH", "--reason", "ok")
        run("--workspace", self.ws, "finding", "triage", "F-002", "--decision",
            "CANDIDATE", "--severity", "MEDIUM", "--reason", "ok")
        code, out, _ = run("--workspace", self.ws, "report", "list", "--untriaged")
        self.assertEqual(code, 0)
        self.assertNotIn("REPORT-01.md", out)
        self.assertNotIn("REPORT-02.md", out)
        self.assertEqual(hx.gate_p06(self.ws), [])

    # ---------------- P1-2: report numbering after rename/archive ----------------

    def test_report_numbering_not_reused_after_rename_or_archive(self):
        run("--workspace", self.ws, "report", "new", "--title", "A", "--severity",
            "HIGH", "--class", "xss", "--asset", "https://acme.com/")
        run("--workspace", self.ws, "report", "new", "--title", "B", "--severity",
            "MEDIUM", "--class", "xss", "--asset", "https://acme.com/")
        # NA moves REPORT-01 into NA-DISPROVED/; MERGED renames REPORT-02.
        run("--workspace", self.ws, "finding", "triage", "F-001", "--decision",
            "NA", "--severity", "LOW", "--reason", "low impact")
        run("--workspace", self.ws, "finding", "triage", "F-002", "--decision",
            "MERGED", "--severity", "MEDIUM", "--reason", "dup",
            "--merged-into", "reports/REPORT-01.md")
        code, out, _ = run("--workspace", self.ws, "report", "new", "--title", "C",
                           "--severity", "HIGH", "--class", "xss",
                           "--asset", "https://acme.com/")
        self.assertEqual(code, 0)
        self.assertIn("REPORT-03.md", out)

    # ---------------- P1-3: platform template ----------------

    def test_report_template_defaults_to_platform(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            run("--workspace", ws, "init", "--name", "x", "--target", "acme.com",
                "--platform", "bugcrowd")
            run("--workspace", ws, "scope", "add", "--allow", "*.acme.com")
            code, out, _ = run("--workspace", ws, "report", "new", "--title", "T",
                               "--severity", "HIGH", "--class", "xss",
                               "--asset", "https://acme.com/")
            self.assertEqual(code, 0)
            text = (ws / "reports" / "REPORT-01.md").read_text()
            self.assertIn("## VRT", text)
            code, _, _ = run("--workspace", ws, "report", "new",
                             "--title", "U", "--severity", "HIGH", "--class", "xss",
                             "--asset", "https://acme.com/", "--template", "immunefi")
            self.assertEqual(code, 0)
            text = (ws / "reports" / "REPORT-02.md").read_text()
            self.assertIn("## Impact Category", text)

    def test_duplicate_finding_report_ownership_rejected(self):
        run("--workspace", self.ws, "report", "new", "--title", "A", "--severity",
            "HIGH", "--class", "xss", "--asset", "https://acme.com/")
        # A second finding must not claim a report another finding owns.
        code, _, err = run("--workspace", self.ws, "finding", "add", "--title", "B",
                           "--severity", "HIGH", "--class", "xss",
                           "--asset", "https://acme.com/",
                           "--report", "reports/REPORT-01.md")
        self.assertEqual(code, 4)
        self.assertIn("already owned by F-001", err)
        # `report new --finding` must not create a second report either.
        code, _, err = run("--workspace", self.ws, "report", "new",
                           "--finding", "F-001")
        self.assertEqual(code, 4)
        self.assertIn("already has a report", err)
        # `finding update --report` is guarded the same way.
        run("--workspace", self.ws, "finding", "add", "--title", "C",
            "--severity", "HIGH", "--class", "xss", "--asset", "https://acme.com/")
        code, _, err = run("--workspace", self.ws, "finding", "update", "F-002",
                           "--report", "reports/REPORT-01.md")
        self.assertEqual(code, 4)
        self.assertIn("already owned by F-001", err)

    # ---------------- P1-5: lint regressions ----------------

    def _filled_report(self, extra: str = "") -> Path:
        report = self.ws / "reports" / "REPORT-09.md"
        report.write_text("# T\n\n## Summary\nS\n\n## Affected Asset\nA\n\n"
                          "## Severity\n\nHIGH\n\n## Prerequisites\n- a\n\n"
                          "## Steps to Reproduce\n1. x\n\n## Proof of Concept\np\n\n"
                          "## Evidence\n- `evidence/01.txt`\n\n## Impact\nI\n\n"
                          "## Remediation\nR\n\n## References\nCWE-1\n" + extra,
                          encoding="utf-8")
        (self.ws / "reports" / "evidence").mkdir(parents=True, exist_ok=True)
        (self.ws / "reports" / "evidence" / "01.txt").write_text("x")
        return report

    def test_lint_reports_jwt_and_later_authorization(self):
        jwt = "eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.abcdefghijklmnop"
        report = self._filled_report(
            f"\n- token {jwt}\n- Authorization: Bearer abcdef\n")
        errors, _ = hx._lint_report(report, self.ws)
        self.assertTrue(any("JWT" in e for e in errors))
        self.assertTrue(any("unredacted" in e for e in errors))

    def test_lint_rejects_remote_only_evidence(self):
        report = self._filled_report()
        (self.ws / "reports" / "evidence" / "01.txt").unlink()
        text = report.read_text().replace("`evidence/01.txt`", "")
        text += "\n![x](https://example.com/fake.png)\n"
        report.write_text(text, encoding="utf-8")
        errors, _ = hx._lint_report(report, self.ws)
        self.assertTrue(any("local evidence" in e for e in errors))

    def test_shape_keeps_query_param_names(self):
        self.assertEqual(
            hx.shape_of("https://acme.com/search?q=x&sort=asc"),
            "/search?q={x}&sort={x}")
        self.assertEqual(
            hx.shape_of("https://acme.com/search?sort=asc&q=x"),
            "/search?q={x}&sort={x}")

    def test_report_lint_from_inside_vn_folder(self):
        self.ws = self.ws
        run("--workspace", self.ws, "report", "new", "--title", "A", "--severity",
            "HIGH", "--class", "xss", "--asset", "https://acme.com/")
        dig = self.ws / "dig" / "HIGH-a" / "v2"
        dig.mkdir(parents=True)
        # A fully filled, valid report inside v2 with local evidence.
        (dig / "evidence").mkdir()
        (dig / "evidence" / "01.txt").write_text("x", encoding="utf-8")
        (dig / "report.md").write_text(
            "# A\n\n## Summary\nS\n\n## Affected Asset\nA\n\n## Severity\n\nHIGH\n\n"
            "## Prerequisites\n- a\n\n## Steps to Reproduce\n1. x\n\n"
            "## Proof of Concept\np\n\n## Evidence\n- `evidence/01.txt`\n\n"
            "## Impact\nI\n\n## Remediation\nR\n\n## References\nCWE-1\n", encoding="utf-8")
        import os as _os
        prev = _os.getcwd()
        try:
            _os.chdir(dig)
            code, out, err = run("report", "lint", "report.md")
        finally:
            _os.chdir(prev)
        self.assertEqual(code, 0, out + err)
        self.assertIn("PASS", out)

    def test_gate_decision_tolerates_markdown_decoration(self):
        p = self.ws / "GATE.md"
        for text, want in (
            ("## Decision\n**NEEDS-EVIDENCE**\n", "NEEDS-EVIDENCE"),
            ("## Decision\n- NEEDS-EVIDENCE\n", "NEEDS-EVIDENCE"),
            ("## Decision\n- **PASS**\n", "PASS"),
            ("## Decision\n> REJECTED\n", "REJECTED"),
            ("## Decision\nNEEDS-EVIDENCE\n", "NEEDS-EVIDENCE"),
        ):
            p.write_text(text, encoding="utf-8")
            self.assertEqual(hx._gate_decision(p), want, text)

    def test_hx_workspace_expands_tilde(self):
        from unittest import mock
        with tempfile.TemporaryDirectory() as home:
            ws = Path(home) / "hunts" / "tilde-env"
            with mock.patch.dict(os.environ, {"HOME": home, "USERPROFILE": home,
                                              "HX_HOME": str(Path(home) / ".hirox")}):
                code, _, err = run("--workspace", ws, "init", "--name", "te",
                                   "--target", "te.example")
                self.assertEqual(code, 0, err)
                with mock.patch.dict(os.environ, {"HX_WORKSPACE": "~/hunts/tilde-env"}):
                    code, out, err = run("status")
                    self.assertEqual(code, 0, err)
                    self.assertIn("te (te.example)", out)

    def test_init_expands_tilde_workspace(self):
        from unittest import mock
        with tempfile.TemporaryDirectory() as home:
            with mock.patch.dict(os.environ, {"HOME": home, "USERPROFILE": home,
                                              "HX_HOME": str(Path(home) / ".hirox")}):
                with mock.patch.object(hx.Path, "home", return_value=Path(home)):
                    code, _, err = run("init", "--workspace", "~/hunts/tilde",
                                       "--name", "tilde", "--target", "t.example")
            self.assertEqual(code, 0, err)
            self.assertTrue((Path(home) / "hunts" / "tilde" / "engagement.json").is_file())

    def test_init_creates_workspace_dir_and_honors_env(self):
        from unittest import mock
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / "engagements" / "beta"
            code, _, err = run("--workspace", ws, "init", "--name", "beta",
                               "--target", "beta.example")
            self.assertEqual(code, 0, err)
            self.assertTrue((ws / "engagement.json").is_file())
            gitignore = (ws / ".gitignore").read_text(encoding="utf-8")
            self.assertIn("engagement.json", gitignore)
            self.assertIn("SCOPE.md", gitignore)
            with mock.patch.dict(os.environ, {"HX_WORKSPACE": str(ws)}):
                code, out, err = run("status")
                self.assertEqual(code, 0, err)
                self.assertIn("beta (beta.example)", out)

    def test_init_refuses_existing_git_repo_and_home(self):
        from unittest import mock
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "existing-repo"
            (repo / ".git").mkdir(parents=True)
            code, _, err = run("--workspace", repo, "init", "--name", "x",
                               "--target", "x.example")
            self.assertEqual(code, 4)
            self.assertIn("git repository", err)
            # Initializing in a dedicated subfolder works cleanly.
            sub = repo / "x-hunt"
            code, _, err = run("--workspace", sub, "init", "--name", "x",
                               "--target", "x.example")
            self.assertEqual(code, 0, err)
            # Refuses home directory unless --force is passed.
            fake_home = Path(tmp) / "fake-home"
            fake_home.mkdir()
            with mock.patch.object(hx.Path, "home", return_value=fake_home):
                code, _, err = run("--workspace", fake_home, "init",
                                   "--name", "h", "--target", "h.example")
                self.assertEqual(code, 4)
                self.assertIn("home directory", err)

    def test_cwd_workspace_beats_stale_hx_workspace_env(self):
        from unittest import mock
        with tempfile.TemporaryDirectory() as tmp:
            ws_a = Path(tmp) / "prog-a"
            ws_b = Path(tmp) / "prog-b"
            run("--workspace", ws_a, "init", "--name", "prog-a", "--target", "a.example")
            run("--workspace", ws_b, "init", "--name", "prog-b", "--target", "b.example")
            prev = os.getcwd()
            try:
                os.chdir(ws_b)
                with mock.patch.dict(os.environ, {"HX_WORKSPACE": str(ws_a)}):
                    # CWD is a valid workspace, so it beats stale HX_WORKSPACE.
                    code, out, err = run("status")
                    self.assertEqual(code, 0, err)
                    self.assertIn("prog-b (b.example)", out)
                    # Explicit --workspace still wins over CWD.
                    code, out, err = run("--workspace", ws_a, "status")
                    self.assertEqual(code, 0, err)
                    self.assertIn("prog-a (a.example)", out)
            finally:
                os.chdir(prev)

    def test_workspaces_registry_list_and_prune(self):
        import shutil as _shutil
        with tempfile.TemporaryDirectory() as tmp:
            ws_a = Path(tmp) / "alpha"
            ws_b = Path(tmp) / "beta"
            run("--workspace", ws_a, "init", "--name", "alpha",
                "--target", "alpha.example", "--platform", "hackerone")
            run("--workspace", ws_b, "init", "--name", "beta",
                "--target", "beta.example", "--platform", "bugcrowd")
            run("--workspace", ws_b, "phase", "start", "p02")
            code, out, err = run("workspaces", "--json")
            self.assertEqual(code, 0, err)
            data = json.loads(out)
            by_name = {w["name"]: w for w in data["workspaces"]}
            self.assertIn("alpha", by_name)
            self.assertIn("beta", by_name)
            self.assertEqual(by_name["beta"]["phase"], "p02")
            self.assertTrue(by_name["beta"]["exists"])
            # Delete alpha on disk; prune removes it and keeps beta.
            _shutil.rmtree(ws_a)
            code, out, err = run("workspaces", "--prune", "--json")
            self.assertEqual(code, 0, err)
            data = json.loads(out)
            self.assertGreaterEqual(data["pruned"], 1)
            names = {w["name"] for w in data["workspaces"]}
            self.assertNotIn("alpha", names)
            self.assertIn("beta", names)


class ScopeFileTest(unittest.TestCase):
    def test_scope_file(self):
        from unittest import mock
        with tempfile.TemporaryDirectory() as tmp, \
             tempfile.TemporaryDirectory() as hx_home:
            ws = Path(tmp)
            scope = ws / "scope.txt"
            scope.write_text(
                "# comment\nallow: *.acme.com\ndeny: admin.acme.com\n",
                encoding="utf-8")
            with mock.patch.dict(os.environ, {"HX_HOME": hx_home}):
                code, _, err = run("--workspace", ws, "init", "--name", "acme",
                                   "--target", "acme.com",
                                   "--scope-file", str(scope))
            self.assertEqual(code, 0, err)
            eng = json.loads((ws / "engagement.json").read_text())
            self.assertEqual(len(eng["scope"]["allow"]), 1)
            self.assertEqual(len(eng["scope"]["deny"]), 1)


if __name__ == "__main__":
    unittest.main()
