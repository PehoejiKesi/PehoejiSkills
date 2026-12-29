#!/usr/bin/env python3
"""
sync_poj_skills.py — Synchronize shared POJ references, specimen data, templates,
and tools from poj-shared/ into the five POJ skills, unify .agents/.claude symlinks,
build .skill archives, and mirror into skillshare and PehoejiFont.github.io.
"""
import argparse
import os
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHARED = ROOT / "poj-shared"
DEFAULT_SKILLSHARE = Path.home() / ".config/skillshare/skills"
DEFAULT_WEB_REPO = Path(
    os.environ.get(
        "PEHOEJI_WEB_REPO",
        str(ROOT.parent.parent / "PehoejiFont" / "PehoejiFont.github.io"),
    )
)

POJ_SKILLS = {
    "poj-mark-design": {
        "tools": ["build_poj.py", "context_sweep.py", "style_check.py", "style_fit.py", "bar_from_own.py", "style_sheet.py", "sup_near.py", "mark_place.py", "dot_near.py"],
        "templates": [],
        "obsolete": [],
    },
    "poj-font-design-guideline": {
        "tools": ["prepare.py", "context_sweep.py", "style_check.py", "style_sheet.py", "sup_near.py", "mark_place.py", "dot_near.py", "report.py", "demo.py", "tofu_font.py"],
        "templates": ["report.html"],
        "obsolete": [
            "data/demo.json",
            "data/poj-guidelines.json",
            "references/poj-mark-design.md",
            "references/poj-shaping-audit.md",
        ],
    },
    "poj-shaping-audit": {
        "tools": ["context_sweep.py", "style_check.py", "sup_near.py", "mark_place.py", "dot_near.py", "prepare.py"],
        "templates": [],
        "obsolete": [],
    },
    "poj-webfont-subsetting": {
        "tools": ["sync_woff2.py", "context_sweep.py"],
        "templates": [],
        "obsolete": [],
    },
    "poj-auto-refine": {
        "tools": [
            "build_poj.py",
            "context_sweep.py",
            "style_check.py",
            "style_fit.py",
            "bar_from_own.py",
            "style_sheet.py",
            "sup_near.py",
            "mark_place.py",
            "dot_near.py",
            "prepare.py",
            "report.py",
            "demo.py",
            "tofu_font.py",
            "sync_woff2.py",
        ],
        "templates": ["report.html"],
        "obsolete": [],
    },
}

SHARED_FILES = [
    ("references/poj-knowledge-and-issues.md", "references/poj-knowledge-and-issues.md"),
    ("data/poj-specimens.json", "data/poj-specimens.json"),
]


def clean_junk(path: Path) -> None:
    if not path.exists():
        return
    for item in list(path.rglob("*")):
        if item.name == ".DS_Store" and item.is_file():
            item.unlink()
        elif item.name == "__pycache__" and item.is_dir():
            shutil.rmtree(item)


def copy_file(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)


def ensure_symlink(link_path: Path, target_rel: str) -> None:
    link_path.parent.mkdir(parents=True, exist_ok=True)
    if link_path.is_symlink():
        if os.readlink(link_path) == target_rel:
            return
        link_path.unlink()
    elif link_path.exists():
        if link_path.is_dir():
            shutil.rmtree(link_path)
        else:
            link_path.unlink()
    link_path.symlink_to(target_rel)


def mirror_tree(src_dir: Path, dst_dir: Path) -> None:
    if dst_dir.is_symlink():
        dst_dir.unlink()
    elif dst_dir.exists():
        shutil.rmtree(dst_dir)
    shutil.copytree(
        src_dir,
        dst_dir,
        symlinks=False,
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store", "examples"),
    )


def build_skill_zip(skill_dir: Path, zip_path: Path) -> None:
    if zip_path.exists():
        zip_path.unlink()
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for fp in sorted(skill_dir.rglob("*")):
            if not fp.is_file():
                continue
            rel = fp.relative_to(skill_dir)
            if ".DS_Store" in rel.parts or "__pycache__" in rel.parts or "examples" in rel.parts or fp.suffix == ".pyc":
                continue
            zf.write(fp, arcname=rel.as_posix())


def sync_all(skillshare_dir: Path | None, web_repo: Path | None) -> None:
    for name, spec in POJ_SKILLS.items():
        skill_dir = ROOT / name
        if not skill_dir.is_dir():
            raise FileNotFoundError(f"Missing skill directory: {skill_dir}")

        for rel_obs in spec["obsolete"]:
            obs = skill_dir / rel_obs
            if obs.exists():
                obs.unlink()

        for src_rel, dst_rel in SHARED_FILES:
            copy_file(SHARED / src_rel, skill_dir / dst_rel)

        # Clean tool copies managed by poj-shared while preserving skill-owned scripts
        owned_tools = {"loop_runner.py"} if name == "poj-auto-refine" else set()
        tools_dir = skill_dir / "tools"
        if tools_dir.exists():
            for existing in list(tools_dir.iterdir()):
                if (existing.is_file() or existing.is_symlink()) and existing.name not in owned_tools and existing.name not in spec["tools"]:
                    existing.unlink()
        for tool_name in spec["tools"]:
            copy_file(SHARED / "tools" / tool_name, skill_dir / "tools" / tool_name)

        tpl_dir = skill_dir / "templates"
        if not spec["templates"] and tpl_dir.exists():
            shutil.rmtree(tpl_dir)
        for tpl_name in spec["templates"]:
            copy_file(SHARED / "templates" / tpl_name, tpl_dir / tpl_name)

        clean_junk(skill_dir)

        # Unify .agents/skills and .claude/skills symlinks inside PehoejiSkills
        ensure_symlink(ROOT / ".agents" / "skills" / name, f"../../{name}")
        ensure_symlink(ROOT / ".claude" / "skills" / name, f"../../{name}")

        # Build <name>.skill zip archive
        zip_path = ROOT / f"{name}.skill"
        build_skill_zip(skill_dir, zip_path)
        print(f"Synced & packaged {name} -> {zip_path.name}")

        if skillshare_dir is not None and skillshare_dir.exists():
            mirror_tree(skill_dir, skillshare_dir / name)
            print(f"  -> skillshare: {skillshare_dir / name}")

        if web_repo is not None and web_repo.exists():
            web_agent_dst = web_repo / ".agents" / "skills" / name
            mirror_tree(skill_dir, web_agent_dst)
            ensure_symlink(web_repo / ".claude" / "skills" / name, f"../../.agents/skills/{name}")
            print(f"  -> web repo:   {web_agent_dst}")


def main():
    ap = argparse.ArgumentParser(description="Distribute poj-shared/ files and sync POJ skills.")
    ap.add_argument("--no-skillshare", action="store_true", help="Skip mirroring into ~/.config/skillshare/skills")
    ap.add_argument("--no-web", action="store_true", help="Skip mirroring into PehoejiFont.github.io")
    ap.add_argument("--skillshare-dir", type=Path, default=DEFAULT_SKILLSHARE)
    ap.add_argument("--web-repo", type=Path, default=DEFAULT_WEB_REPO)
    args = ap.parse_args()

    sync_all(
        None if args.no_skillshare else args.skillshare_dir,
        None if args.no_web else args.web_repo,
    )


if __name__ == "__main__":
    main()
