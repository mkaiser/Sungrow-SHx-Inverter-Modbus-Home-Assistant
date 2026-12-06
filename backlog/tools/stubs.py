#!/usr/bin/env python3
"""Write the discovery entries of the skills.

Skills live in .agents/skills/<name>/SKILL.md (the Agent Skills location; Codex, Cursor,
and Gemini read it). Claude Code reads only .claude/skills/, so each skill gets an
entry there: a stub (frontmatter plus a pointer, the default) or a relative directory
symlink (`claude_skill_links: symlink` in backlog/config.yml; needs core.symlinks, so not on
plain Windows checkouts). REMOVE-WHEN(Claude Code reads .agents/skills, anthropics/claude-code#31005):
the .claude entries go once Claude Code reads .agents/skills.
Each folder of `skill_dirs` in backlog/config.yml (skills of a layer vendored into this
repository, e.g. a shared subtree: `skill_dirs: [shared/.agents/skills]`) gets stubs in
.agents/skills too (agents scan only the root's .agents/skills), unless the skill is a stub
itself or the project has a skill of that name of its own. check.py fails on a missing or
drifted entry. Runs in its own copy's root (backlog/tools/../..), from any directory.
"""
import glob
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import backlog_files as bf  # noqa: E402


def write(path, text):
    old = open(path, encoding="utf-8").read() if os.path.isfile(path) else None
    if old != text:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"wrote {path}")


def frontmatter(text):
    m = re.match(r"---\n.*?\n---\n", text, re.S)
    return m.group(0) if m else None


def clear(entry):
    """remove a .claude/skills/<name> entry that is a symlink or a folder holding only a stub"""
    if os.path.islink(entry):
        os.unlink(entry)
    elif os.path.isdir(entry):
        inside = os.listdir(entry)
        skill = os.path.join(entry, "SKILL.md")
        if inside == ["SKILL.md"] and bf.is_stub(open(skill, encoding="utf-8").read()):
            shutil.rmtree(entry)
        else:
            sys.exit(f"stubs.py: {entry} holds more than a stub: move it to .agents/skills/ first")


def claude_entry(name, canon, text, mode):
    entry = f".claude/skills/{name}"
    if mode == "symlink":
        target = os.path.relpath(os.path.dirname(canon), ".claude/skills")
        if os.path.islink(entry) and os.readlink(entry) == target:
            return
        clear(entry)
        os.makedirs(".claude/skills", exist_ok=True)
        os.symlink(target, entry)
        print(f"linked {entry} -> {target}")
    else:
        if os.path.islink(entry):
            clear(entry)
        old = f"{entry}/SKILL.md"
        if os.path.isfile(old) and not bf.is_stub(open(old, encoding="utf-8").read()):
            sys.exit(f"stubs.py: {old} is a real skill, not a stub: merge it into {canon} (or delete it), then rerun")
        write(f"{entry}/SKILL.md", frontmatter(text) + f"\nClaude Code stub: follow `{canon}`.\n")


def main():
    bf.chdir_root()
    cfg = bf.config()
    skill_dirs = [d.rstrip("/") for d in cfg.get("skill_dirs", []) or []]
    mode = cfg.get("claude_skill_links") or "stub"
    files = {}
    for d in [".agents/skills", *skill_dirs]:
        for p in glob.glob(f"{d}/*/SKILL.md"):
            with open(p, encoding="utf-8") as f:
                files[p] = f.read()
    layer = bf.skill_canons(files, skill_dirs)
    for name, canon in layer.items():
        fm = frontmatter(files[canon])
        if fm is None:
            print(f"stubs.py: {canon} has no frontmatter, skipped", file=sys.stderr)
            continue
        write(f".agents/skills/{name}/SKILL.md", fm + f"\nStub: follow `{canon}`.\n")
    for name, canon in {**bf.own_skills(files), **layer}.items():
        if frontmatter(files[canon]) is not None:
            claude_entry(name, canon, files[canon], mode)
    return 0


if __name__ == "__main__":
    sys.exit(main())
