import importlib.util
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEC = importlib.util.spec_from_file_location("installer", ROOT / "scripts" / "install.py")
installer = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(installer)


class SkillValidationTest(unittest.TestCase):
    def test_all_skills_valid(self):
        skills = installer.skill_dirs()
        self.assertGreaterEqual(len(skills), 5)
        for skill in skills:
            ok, errors = installer.validate_skill(skill)
            self.assertTrue(ok, f"{skill.name}: {errors}")

    def test_entry_frontmatter(self):
        entry = ROOT / "skills" / "hirox" / "SKILL.md"
        meta = installer.parse_frontmatter(entry.read_text(encoding="utf-8"))
        self.assertEqual(meta["name"], "hirox")
        self.assertLessEqual(len(meta["description"]), 1024)

    def test_description_limit(self):
        for skill in installer.skill_dirs():
            meta = installer.parse_frontmatter(
                (skill / "SKILL.md").read_text(encoding="utf-8"))
            self.assertLessEqual(len(meta.get("description", "")), 1024,
                                 skill.name)


class ReferenceResolutionTest(unittest.TestCase):
    """Every backticked reference path across skills/ must resolve on disk."""

    def test_all_reference_paths_resolve(self):
        skills = ROOT / "skills"
        missing = []
        for md in skills.rglob("*.md"):
            text = md.read_text(encoding="utf-8", errors="replace")
            for m in re.finditer(r"`([A-Za-z0-9_.-]+/[A-Za-z0-9_./-]+\.md)`", text):
                rel = m.group(1)
                if rel.startswith(("http", "https", "~/")) or "://" in rel:
                    continue
                # Workspace artifacts and finding package files are created at
                # runtime, not shipped.
                head = rel.split("/", 1)[0]
                if head in {"hunt", "raw", "reports", "dig", "evidence",
                            "blackboard", "sensitive", "patt"}:
                    continue
                if re.fullmatch(r"v\d+[a-z]?|vN", head):
                    continue
                # Resolve from the file's directory, its references/ dir, the
                # skill root, and the repo root.
                candidates = [md.parent / rel, md.parent / "references" / rel,
                              md.parent.parent / rel,
                              md.parent.parent / "references" / rel,
                              skills / rel, ROOT / rel]
                if not any(c.exists() for c in candidates):
                    missing.append(f"{md.relative_to(ROOT)}: {rel}")
        self.assertEqual(missing, [], "\n".join(missing[:40]))

    def test_no_shipped_skill_file_is_gitignored(self):
        """A repo .gitignore rule must never swallow a shipped skill file.

        The workspace rules (/SCOPE.md, /raw/, ...) are anchored to the repo
        root; an unanchored `SCOPE.md` once matched scope.md on a
        case-insensitive filesystem and silently kept a reference out of git.
        """
        import shutil
        if not shutil.which("git") or not (ROOT / ".git").exists():
            self.skipTest("git not available")
        skills = ROOT / "skills"
        for path in skills.rglob("*"):
            if not path.is_file():
                continue
            r = subprocess.run(
                ["git", "-C", str(ROOT), "check-ignore", "-q", str(path)],
                capture_output=True)
            self.assertNotEqual(r.returncode, 0,
                                f"{path.relative_to(ROOT)} is gitignored")

    def test_method_files_carry_precedence_banner(self):
        methods = ROOT / "skills" / "hx-hunt" / "references" / "methods"
        files = [p for p in methods.glob("*.md") if p.name != "README.md"]
        self.assertGreaterEqual(len(files), 15)
        for path in files:
            text = path.read_text(encoding="utf-8", errors="replace")
            self.assertIn("**hiroX precedence:**", text, path.name)
            self.assertGreater(text.index("**hiroX precedence:**"), text.index("-->"),
                               f"{path.name}: banner must be outside the HTML comment")

    def test_orphan_reference_files_are_linked(self):
        report = (ROOT / "skills" / "hx-report" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("references/templates.md", report)
        hunt = (ROOT / "skills" / "hx-hunt" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("references/routing.md", hunt)

    def test_hunt_stems_exist(self):
        hunt = ROOT / "skills" / "hx-hunt" / "references" / "hunting"
        stems = {p.stem for p in hunt.glob("hunt-*.md")}
        skill_text = (ROOT / "skills" / "hx-hunt" / "SKILL.md").read_text(
            encoding="utf-8")
        referenced = set(re.findall(r"`(hunt-[a-z0-9-]+)`", skill_text))
        unknown = sorted(r for r in referenced if r not in stems)
        self.assertEqual(unknown, [], f"unknown hunt stems: {unknown}")


class FrontmatterTest(unittest.TestCase):
    def test_nested_metadata_does_not_override_top_level(self):
        text = ("---\nname: demo\ndescription: top level\n"
                "metadata:\n  author: someone\n  name: nested-name\n---\n")
        meta = installer.parse_frontmatter(text)
        self.assertEqual(meta["name"], "demo")
        self.assertEqual(meta["description"], "top level")

    def test_block_scalar(self):
        text = ("---\nname: demo\ndescription: >\n  folded\n  text\n---\n")
        meta = installer.parse_frontmatter(text)
        self.assertEqual(meta["description"], "folded text")

    def test_dashes_inside_value_do_not_end_frontmatter(self):
        text = ("---\nname: demo\ndescription: covers a---b and more\n"
                "license: MIT\n---\n")
        meta = installer.parse_frontmatter(text)
        self.assertEqual(meta["description"], "covers a---b and more")
        self.assertEqual(meta["license"], "MIT")


class HarSanitizerTest(unittest.TestCase):
    """Extract the sanitize-har script embedded in evidence.md and run it."""

    @staticmethod
    def _script():
        md = (ROOT / "skills" / "hx-report" / "references" / "evidence.md").read_text(
            encoding="utf-8")
        start = md.index("```python\n") + len("```python\n")
        end = md.index("```", start)
        return md[start:end]

    def test_cookie_and_header_values_are_redacted(self):
        import json
        import subprocess
        import sys
        script = self._script()
        har = {
            "log": {"entries": [{
                "request": {
                    "url": "https://app.acme.com/login?token=abc&page=1",
                    "headers": [
                        {"name": "Cookie", "value": "JSESSIONID=SECRET1"},
                        {"name": "Authorization", "value": "Bearer SECRET2"},
                        {"name": "X-Api-Key", "value": "KEY3"},
                        {"name": "X-Normal", "value": "keep"},
                    ],
                    "cookies": [
                        {"name": "JSESSIONID", "value": "SECRET1"},
                        {"name": "PHPSESSID", "value": "SECRET4"},
                        {"name": "connect.sid", "value": "SECRET5"},
                        {"name": "csrftoken", "value": "SECRET6"},
                        {"name": "__Host-session", "value": "SECRET7"},
                        {"name": "ASP.NET_SessionId", "value": "SECRET8"},
                    ],
                    "queryString": [{"name": "token", "value": "abc"},
                                    {"name": "page", "value": "1"}],
                    "postData": {
                        "mimeType": "application/x-www-form-urlencoded",
                        "text": "email=a%40b.test&password=SECRETPW&keep=yes",
                    },
                },
                "response": {
                    "headers": [{"name": "Set-Cookie", "value": "JSESSIONID=SECRET9"}],
                    "cookies": [{"name": "laravel_session", "value": "SECRET10"}],
                },
            }]}
        }
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "in.har"
            dst = Path(tmp) / "out.har"
            src.write_text(json.dumps(har), encoding="utf-8")
            r = subprocess.run([sys.executable, "-c", script, str(src), str(dst)],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            out = json.loads(dst.read_text(encoding="utf-8"))
            raw = json.dumps(out)
            for secret in ("SECRET1", "SECRET2", "KEY3", "SECRET4", "SECRET5",
                           "SECRET6", "SECRET7", "SECRET8", "SECRET9", "SECRET10",
                           "SECRETPW"):
                self.assertNotIn(secret, raw, f"{secret} leaked")
            entry = out["log"]["entries"][0]
            self.assertEqual(entry["request"]["headers"][3]["value"], "keep")
            self.assertIn("page=1", raw)
            self.assertIn("keep=yes", raw)


class DryRunTest(unittest.TestCase):
    def run_install(self, *args):
        return subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "install.py"),
             "--dry-run", "--no-cli", *args],
            text=True, capture_output=True, cwd=ROOT)

    def test_all_targets(self):
        result = self.run_install("--target", "all", "--scope", "user")
        self.assertEqual(result.returncode, 0, result.stderr)
        for fragment in (".claude", ".agents", ".hermes"):
            self.assertIn(fragment, result.stdout)

    def test_project_scope(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = self.run_install("--target", "all", "--scope", "project",
                                      "--project", tmp)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn(".claude", result.stdout)
            self.assertIn(".agents", result.stdout)
            self.assertIn(".hermes", result.stdout)

    def test_claude_commands_are_installed(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = subprocess.run(
                [sys.executable, str(ROOT / "scripts" / "install.py"),
                 "--target", "claude", "--scope", "project", "--project", tmp,
                 "--no-cli"],
                text=True, capture_output=True, cwd=ROOT)
            self.assertEqual(result.returncode, 0, result.stderr)
            commands = Path(tmp) / ".claude" / "commands"
            self.assertTrue((commands / "hunt.md").is_file())
            self.assertTrue((commands / "hx-status.md").is_file())

    def test_summary_separates_skills_and_commands(self):
        result = self.run_install("--target", "claude", "--scope", "user")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("5 skill copies", result.stdout)
        self.assertIn("3 commands", result.stdout)

    def test_retired_skills_are_removed_on_reinstall(self):
        with tempfile.TemporaryDirectory() as tmp:
            skills_root = Path(tmp) / ".claude" / "skills"
            retired = skills_root / "hx-recon"
            retired.mkdir(parents=True)
            (retired / "SKILL.md").write_text(
                "---\nname: hx-recon\ndescription: old\n---\n# old\n",
                encoding="utf-8")
            # A folder that merely shares a name must not be deleted.
            foreign = skills_root / "hx-sweep"
            foreign.mkdir(parents=True)
            (foreign / "not-ours.txt").write_text("keep", encoding="utf-8")
            r = installer.remove_retired_skills(skills_root, dry_run=False, log=[])
            self.assertEqual(r, 1)
            self.assertFalse(retired.exists())
            self.assertTrue(foreign.exists())
            # Dry run reports without deleting.
            dry = skills_root / "hx-triage"
            dry.mkdir(parents=True)
            (dry / "SKILL.md").write_text(
                "---\nname: hx-triage\ndescription: old\n---\n", encoding="utf-8")
            log = []
            r = installer.remove_retired_skills(skills_root, dry_run=True, log=log)
            self.assertEqual(r, 1)
            self.assertTrue(dry.exists())

    def test_retired_skill_symlinks_are_unlinked(self):
        import os
        with tempfile.TemporaryDirectory() as tmp:
            skills_root = Path(tmp) / ".claude" / "skills"
            skills_root.mkdir(parents=True)
            # Live symlink to an old copy of a retired skill.
            live_target = Path(tmp) / "old-hx-recon"
            live_target.mkdir()
            (live_target / "SKILL.md").write_text(
                "---\nname: hx-recon\ndescription: old\n---\n", encoding="utf-8")
            live_link = skills_root / "hx-recon"
            # Dangling symlink pointing to the deleted repo skill dir.
            dangling_link = skills_root / "hx-access"
            # Foreign dangling symlink must not be touched.
            foreign_link = skills_root / "hx-sweep"
            try:
                os.symlink(live_target, live_link, target_is_directory=True)
                os.symlink(installer.SKILLS / "hx-access", dangling_link,
                           target_is_directory=True)
                os.symlink(Path(tmp) / "unrelated-missing", foreign_link,
                           target_is_directory=True)
            except OSError:
                self.skipTest("directory symlinks unavailable in this environment")
            r = installer.remove_retired_skills(skills_root, dry_run=False, log=[])
            self.assertEqual(r, 2)
            self.assertFalse(live_link.is_symlink())
            self.assertTrue(live_target.is_dir())  # target dir untouched
            self.assertFalse(dangling_link.is_symlink())
            self.assertTrue(foreign_link.is_symlink())

    def test_retired_skill_symlink_logic_without_os_symlink(self):
        from unittest import mock
        with tempfile.TemporaryDirectory() as tmp:
            skills_root = Path(tmp) / ".claude" / "skills"
            skills_root.mkdir(parents=True)
            dangling = skills_root / "hx-access"
            foreign = skills_root / "hx-sweep"
            unlinked = []

            def fake_is_symlink(self_path):
                return self_path in (dangling, foreign)

            def fake_readlink(p):
                if Path(p) == dangling:
                    return str(installer.SKILLS / "hx-access")
                return str(Path(tmp) / "unrelated-missing")

            def fake_unlink(self_path):
                unlinked.append(self_path)

            with mock.patch.object(Path, "is_symlink", fake_is_symlink), \
                 mock.patch.object(installer.os, "readlink", fake_readlink), \
                 mock.patch.object(Path, "unlink", fake_unlink):
                r = installer.remove_retired_skills(skills_root, dry_run=False, log=[])
            self.assertEqual(r, 1)
            self.assertEqual(unlinked, [dangling])

    def test_skill_set_is_five(self):
        names = sorted(s.name for s in installer.skill_dirs())
        self.assertEqual(names, ["hirox", "hx-arsenal", "hx-hunt",
                                 "hx-payloads", "hx-report"])

    def test_bad_target(self):
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "install.py"),
             "--target", "nope", "--dry-run"],
            text=True, capture_output=True, cwd=ROOT)
        self.assertNotEqual(result.returncode, 0)


if __name__ == "__main__":
    unittest.main()
