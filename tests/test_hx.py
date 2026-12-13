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
        self.ws = Path(self.tmp.name)
        code, out, err = run("--workspace", self.ws, "init",
                             "--name", "acme", "--target", "acme.com")
        self.assertEqual(code, 0, err)
        run("--workspace", self.ws, "scope", "add", "--allow", "*.acme.com")

    def tearDown(self):
        self.tmp.cleanup()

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
        run("--workspace", self.ws, "report", "new",
            "--title", "Cross-tenant read needs identifier", "--severity",
            "MEDIUM", "--class", "access-control", "--asset",
            "https://api.acme.com/v1/documents/{id}")
        run("--workspace", self.ws, "finding", "add",
            "--title", "Cross-tenant read needs identifier", "--severity",
            "MEDIUM", "--class", "access-control", "--asset",
            "https://api.acme.com/v1/documents/{id}",
            "--report", "reports/REPORT-01.md")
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
        # create the finding, then triage
        code, _, _ = run("--workspace", self.ws, "finding", "add",
                         "--title", "Cross-tenant document read",
                         "--severity", "HIGH", "--class", "access-control",
                         "--asset", "https://api.acme.com/v1/documents/{id}",
                         "--report", "reports/REPORT-01.md")
        self.assertEqual(code, 0)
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

    def test_shape_keeps_query_param_names(self):
        self.assertEqual(
            hx.shape_of("https://acme.com/search?q=x&sort=asc"),
            "/search?q={x}&sort={x}")
        self.assertEqual(
            hx.shape_of("https://acme.com/search?sort=asc&q=x"),
            "/search?q={x}&sort={x}")


class ScopeFileTest(unittest.TestCase):
    def test_scope_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            scope = ws / "scope.txt"
            scope.write_text(
                "# comment\nallow: *.acme.com\ndeny: admin.acme.com\n",
                encoding="utf-8")
            code, _, err = run("--workspace", ws, "init", "--name", "acme",
                               "--target", "acme.com",
                               "--scope-file", str(scope))
            self.assertEqual(code, 0, err)
            eng = json.loads((ws / "engagement.json").read_text())
            self.assertEqual(len(eng["scope"]["allow"]), 1)
            self.assertEqual(len(eng["scope"]["deny"]), 1)


if __name__ == "__main__":
    unittest.main()
