#!/usr/bin/env python3
"""Install hiroX skills into Claude Code, Codex, and Hermes Agent.

Examples:
  python scripts/install.py --target all --dry-run
  python scripts/install.py --target claude --scope user
  python scripts/install.py --target codex --scope project --project .
  python scripts/install.py --target hermes --link
  python scripts/install.py --target all --with-refs

The installer copies each skill directory (SKILL.md plus references/scripts/
assets) into the harness's skills directory. It validates the SKILL.md
frontmatter before copying. It never copies target data; the repository has none.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / "skills"

TARGETS = {
    "claude": {
        "user": lambda: Path.home() / ".claude" / "skills",
        "project": lambda project: project / ".claude" / "skills",
        "label": "Claude Code",
    },
    "codex": {
        "user": lambda: Path.home() / ".agents" / "skills",
        "project": lambda project: project / ".agents" / "skills",
        "label": "Codex",
    },
    "hermes": {
        "user": lambda: Path.home() / ".hermes" / "skills",
        "project": lambda project: project / ".hermes" / "skills",
        "label": "Hermes Agent",
    },
}


class InstallError(Exception):
    pass


# Skills that existed in the 20-skill layout and were merged into `hirox`.
# A copy install leaves their folders behind; remove them so the skill list is
# just the current five and no retired wrapper shadows `hirox`.
RETIRED_SKILLS = [
    "hx-core", "hx-orchestrator", "hx-scope",
    "hx-recon", "hx-access", "hx-sweep", "hx-closeout",
    "hx-browser-walk", "hx-critical-hunt", "hx-triage",
    "hx-validate-escalate", "hx-verify-escalate",
    "hx-pre-gate-escalation", "hx-triage-gate", "hx-duplicate-check",
]


def _is_our_skill_dir(path: Path, name: str) -> bool:
    """Only touch a retired folder that is one of our SKILL.md packages."""
    skill = path / "SKILL.md"
    if not skill.is_file():
        return False
    text = skill.read_text(encoding="utf-8", errors="replace")
    return bool(re.search(r"(?m)^name:\s*['\"]?" + re.escape(name) + r"['\"]?\s*$", text))


def _is_retired_symlink(path: Path, name: str) -> bool:
    """True when a symlink points to one of our retired skill packages (live or dangling)."""
    if not path.is_symlink():
        return False
    if path.exists():
        return _is_our_skill_dir(path, name)
    try:
        target = Path(os.readlink(path))
    except OSError:
        return False
    expected = (SKILLS / name).resolve()
    try:
        resolved = target if target.is_absolute() else (path.parent / target)
        return resolved.resolve() == expected
    except OSError:
        return False


def remove_retired_skills(dest_root: Path, dry_run: bool, log: list[str]) -> int:
    if not dest_root.is_dir():
        return 0
    removed = 0
    for name in RETIRED_SKILLS:
        d = dest_root / name
        is_link = d.is_symlink()
        if is_link:
            if not _is_retired_symlink(d, name):
                continue
        elif not d.is_dir() or not _is_our_skill_dir(d, name):
            continue
        if dry_run:
            log.append(f"would remove retired skill: {d}")
            removed += 1
            continue
        if is_link:
            d.unlink()
        else:
            shutil.rmtree(d)
        log.append(f"removed retired skill: {d}")
        removed += 1
    return removed


def parse_frontmatter(text: str) -> dict:
    """Parse top-level YAML frontmatter keys.

    Only 0-indent keys are captured, so nested `metadata:` blocks cannot
    overwrite a top-level key. A `>` or `|` block scalar is folded into one
    string.
    """
    if not text.startswith("---"):
        return {}
    # Split only on a line that is exactly `---`, never on `---` inside a value.
    lines_all = text.splitlines()
    if not lines_all or lines_all[0].strip() != "---":
        return {}
    end = None
    for idx in range(1, len(lines_all)):
        if lines_all[idx].strip() == "---":
            end = idx
            break
    if end is None:
        return {}
    body = "\n".join(lines_all[1:end])
    meta: dict[str, str] = {}
    lines = body.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        i += 1
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line[0] in (" ", "\t") or ":" not in line:
            continue
        key, value = line.split(":", 1)
        key = key.strip()
        value = value.strip()
        if value in (">", "|", ">-", "|-", ">+", "|+"):
            block = []
            while i < len(lines) and (not lines[i].strip()
                                      or lines[i][0] in (" ", "\t")):
                block.append(lines[i].strip())
                i += 1
            sep = " " if value.startswith(">") else "\n"
            value = sep.join(x for x in block if x)
            meta[key] = value
            continue
        meta[key] = value.strip('"').strip("'")
    return meta


def validate_skill(skill_dir: Path) -> tuple[bool, list[str]]:
    errors = []
    skill = skill_dir / "SKILL.md"
    if not skill.is_file():
        return False, ["missing SKILL.md"]
    meta = parse_frontmatter(skill.read_text(encoding="utf-8", errors="replace"))
    name = meta.get("name", "")
    desc = meta.get("description", "")
    if name != skill_dir.name:
        errors.append(f"name {name!r} does not match directory {skill_dir.name!r}")
    if not name:
        errors.append("missing frontmatter name")
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name or ""):
        errors.append(f"invalid name {name!r}: lowercase letters, digits, hyphens")
    if len(name) > 64:
        errors.append("name exceeds 64 characters")
    if not desc:
        errors.append("missing frontmatter description")
    if len(desc) > 1024:
        errors.append(f"description is {len(desc)} chars (max 1024)")
    return not errors, errors


def skill_dirs() -> list[Path]:
    return sorted(
        p for p in SKILLS.iterdir()
        if p.is_dir() and (p / "SKILL.md").is_file()
    )


def copy_skill(src: Path, dest_root: Path, link: bool, force: bool,
               dry_run: bool, log: list[str]) -> str:
    dest = dest_root / src.name
    if dest.exists():
        if not force:
            log.append(f"skip existing: {dest} (use --force)")
            return "skipped"
        if dest.is_symlink() or dest.is_file():
            dest.unlink()
        else:
            shutil.rmtree(dest)
    if dry_run:
        log.append(f"would install: {src.name} -> {dest} ({'link' if link else 'copy'})")
        return "would"
    dest_root.mkdir(parents=True, exist_ok=True)
    if link:
        try:
            os.symlink(src, dest, target_is_directory=True)
        except OSError as exc:
            log.append(f"link failed for {src.name} ({exc}); copying instead")
            shutil.copytree(src, dest)
    else:
        shutil.copytree(src, dest)
    log.append(f"installed: {src.name} -> {dest}")
    return "installed"


def install_cli(link: bool, dry_run: bool, log: list[str]) -> None:
    home = Path.home() / ".hirox"
    bin_dir = home / "bin"
    lib_dir = home / "lib"
    hx_py = ROOT / "scripts" / "hx.py"
    if not hx_py.is_file():
        log.append("warning: scripts/hx.py missing; CLI not installed")
        return
    if dry_run:
        log.append(f"would install CLI: {hx_py} -> {bin_dir / 'hx'} "
                   f"({'link' if link else 'copy'})")
        return
    bin_dir.mkdir(parents=True, exist_ok=True)
    lib_dir.mkdir(parents=True, exist_ok=True)
    hx_path = lib_dir / "hx.py"
    if hx_path.exists() or hx_path.is_symlink():
        hx_path.unlink()
    if link:
        try:
            os.symlink(hx_py, hx_path)
        except OSError as exc:
            log.append(f"CLI link failed ({exc}); copying instead")
            shutil.copy2(hx_py, hx_path)
    else:
        shutil.copy2(hx_py, hx_path)
    posix = bin_dir / "hx"
    posix.write_text(
        "#!/bin/sh\n"
        f'exec "{sys.executable}" "{hx_path}" "$@"\n',
        encoding="utf-8",
    )
    posix.chmod(0o755)
    cmd = bin_dir / "hx.cmd"
    cmd.write_text(
        "@echo off\r\n"
        f'"{sys.executable}" "{hx_path}" %*\r\n',
        encoding="utf-8",
    )
    bat = bin_dir / "hx.bat"
    bat.write_text(
        "@echo off\r\n"
        f'"{sys.executable}" "{hx_path}" %*\r\n',
        encoding="utf-8",
    )
    log.append(f"installed CLI: {posix} and {cmd}")
    log.append(f"add to PATH: {bin_dir}")


COMMANDS = ROOT / "commands"


def install_commands(target: str, scope: str, project: Path, force: bool,
                     dry_run: bool, log: list[str]) -> int:
    """Install Claude Code slash commands into <root>/commands/."""
    if target != "claude" or not COMMANDS.is_dir():
        return 0
    base = (Path.home() / ".claude") if scope == "user" else (project / ".claude")
    dest_root = base / "commands"
    installed = 0
    for src in sorted(COMMANDS.glob("*.md")):
        dest = dest_root / src.name
        if dest.exists() and not force:
            log.append(f"skip existing command: {dest} (use --force)")
            continue
        if dry_run:
            log.append(f"would install command: {src.name} -> {dest}")
            installed += 1
            continue
        dest_root.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dest)
        log.append(f"installed command: {src.name} -> {dest}")
        installed += 1
    return installed


def install_refs(dry_run: bool, log: list[str]) -> None:
    script = ROOT / "skills" / "hx-payloads" / "scripts" / "fetch-patt.py"
    if dry_run:
        log.append("would fetch PayloadsAllTheThings via fetch-patt.py")
        return
    if not script.is_file():
        log.append("warning: fetch-patt.py missing; refs not fetched")
        return
    result = subprocess.run([sys.executable, str(script)], text=True)
    if result.returncode == 0:
        log.append("fetched PayloadsAllTheThings")
    else:
        log.append("warning: PATT fetch failed; use references/patt/ subset")


def resolve_targets(target: str) -> list[str]:
    if target == "all":
        return ["claude", "codex", "hermes"]
    if target not in TARGETS:
        raise InstallError(f"unknown target: {target}")
    return [target]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", default="all",
                    choices=["all", "claude", "codex", "hermes"])
    ap.add_argument("--scope", default="user", choices=["user", "project"])
    ap.add_argument("--project", type=Path, default=Path.cwd())
    ap.add_argument("--link", action="store_true",
                    help="symlink instead of copy (may need privileges on Windows)")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--with-refs", action="store_true",
                    help="fetch PayloadsAllTheThings into ~/.hirox/refs")
    ap.add_argument("--no-cli", action="store_true", help="skip the hx CLI install")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    log: list[str] = []
    skills = skill_dirs()
    if not skills:
        print("no skills found under skills/", file=sys.stderr)
        return 2

    invalid = []
    for skill in skills:
        ok, errors = validate_skill(skill)
        if not ok:
            invalid.append((skill.name, errors))
    if invalid:
        for name, errors in invalid:
            print(f"invalid skill {name}:", file=sys.stderr)
            for err in errors:
                print(f"  - {err}", file=sys.stderr)
        return 2
    log.append(f"validated {len(skills)} skills")

    project = args.project.resolve()
    installed_skills = 0
    installed_commands = 0
    for target in resolve_targets(args.target):
        info = TARGETS[target]
        dest_root = (info["user"]() if args.scope == "user"
                     else info["project"](project))
        log.append(f"\n[{info['label']}] {dest_root}")
        for skill in skills:
            result = copy_skill(
                skill, dest_root, args.link, args.force, args.dry_run, log)
            if result in ("installed", "would"):
                installed_skills += 1
        remove_retired_skills(dest_root, args.dry_run, log)
        n_cmd = install_commands(target, args.scope, project, args.force,
                                 args.dry_run, log)
        if n_cmd:
            installed_commands += n_cmd
        if target == "hermes" and args.scope == "user":
            log.append("Hermes: ensure ~/.hermes/skills is enabled in config.yaml "
                       "(skills.external_dirs can add other roots)")

    if not args.no_cli:
        install_cli(args.link, args.dry_run, log)
    if args.with_refs:
        install_refs(args.dry_run, log)

    if args.json:
        print(json.dumps({"installed_skills": installed_skills,
                          "installed_commands": installed_commands,
                          "log": log}, indent=2))
    else:
        print("\n".join(log))
        summary = (f"{'would install' if args.dry_run else 'installed'} "
                   f"{installed_skills} skill copies")
        if installed_commands:
            summary += f" and {installed_commands} commands"
        print("\n" + summary)
        if not args.dry_run:
            print("restart the agent session (or rescan skills) to pick them up")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except InstallError as exc:
        print(f"install: {exc}", file=sys.stderr)
        raise SystemExit(2)
