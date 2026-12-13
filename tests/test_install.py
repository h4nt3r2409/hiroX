import importlib.util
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
        self.assertGreaterEqual(len(skills), 20)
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

    def test_bad_target(self):
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "install.py"),
             "--target", "nope", "--dry-run"],
            text=True, capture_output=True, cwd=ROOT)
        self.assertNotEqual(result.returncode, 0)


if __name__ == "__main__":
    unittest.main()
