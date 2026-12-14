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

    def test_bad_target(self):
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "install.py"),
             "--target", "nope", "--dry-run"],
            text=True, capture_output=True, cwd=ROOT)
        self.assertNotEqual(result.returncode, 0)


if __name__ == "__main__":
    unittest.main()
