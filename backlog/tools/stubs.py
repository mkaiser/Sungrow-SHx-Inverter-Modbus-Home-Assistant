#!/usr/bin/env python3
"""Write the discovery stubs of the backlog's skills.

The skills live in backlog/skills/<name>/SKILL.md, so the backlog stays one folder. Agents
find skills only in fixed places, so each gets a stub there with the same frontmatter and a
pointer: .agents/skills/<name>/SKILL.md (Agent Skills: Codex, Cursor, Gemini) and
.claude/skills/<name>/SKILL.md (Claude Code). check.py fails on a missing or drifted stub.
A skill of its own in .agents/skills/<name>/SKILL.md (the template's recurring ones, a
project's) gets its Claude Code stub in .claude/skills/<name>/SKILL.md the same way.
Run from the repository root after adding or changing a skill's frontmatter, and once after
copying backlog/ into another project.
"""
import glob
import os
import re
import sys

STUB_DIRS = (".agents/skills", ".claude/skills")


def write(stub, text):
    old = open(stub, encoding="utf-8").read() if os.path.exists(stub) else None
    if old != text:
        os.makedirs(os.path.dirname(stub), exist_ok=True)
        with open(stub, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"wrote {stub}")


def frontmatter(path):
    with open(path, encoding="utf-8") as f:
        text = f.read()
    m = re.match(r"---\n.*?\n---\n", text, re.S)
    return (m.group(0) if m else None), text


def main():
    backlog = set()
    for canon in sorted(glob.glob("backlog/skills/*/SKILL.md")):
        name = canon.split("/")[-2]
        backlog.add(name)
        fm, _ = frontmatter(canon)
        for d in STUB_DIRS:
            write(f"{d}/{name}/SKILL.md", fm + f"\nStub: follow `{canon}`.\n")
    for canon in sorted(glob.glob(".agents/skills/*/SKILL.md")):
        name = canon.split("/")[-2]
        fm, text = frontmatter(canon)
        if name in backlog or fm is None:
            continue
        write(f".claude/skills/{name}/SKILL.md", fm + f"\nClaude Code stub: follow `{canon}`.\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
