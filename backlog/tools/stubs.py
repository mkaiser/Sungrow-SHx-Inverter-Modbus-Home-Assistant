#!/usr/bin/env python3
"""Write the discovery stubs of the backlog's skills.

The skills live in backlog/skills/<name>/SKILL.md, so the backlog stays one folder. Agents
find skills only in fixed places, so each gets a stub there with the same frontmatter and a
pointer: .agents/skills/<name>/SKILL.md (Agent Skills: Codex, Cursor, Gemini) and
.claude/skills/<name>/SKILL.md (Claude Code). check.py fails on a missing or drifted stub.
Run from the repository root after adding or changing a skill's frontmatter, and once after
copying backlog/ into another project.
"""
import glob
import os
import re
import sys

STUB_DIRS = (".agents/skills", ".claude/skills")


def main():
    for canon in sorted(glob.glob("backlog/skills/*/SKILL.md")):
        name = canon.split("/")[-2]
        with open(canon, encoding="utf-8") as f:
            fm = re.match(r"---\n.*?\n---\n", f.read(), re.S).group(0)
        for d in STUB_DIRS:
            stub = f"{d}/{name}/SKILL.md"
            text = fm + f"\nStub: follow `{canon}`.\n"
            old = open(stub, encoding="utf-8").read() if os.path.exists(stub) else None
            if old != text:
                os.makedirs(os.path.dirname(stub), exist_ok=True)
                with open(stub, "w", encoding="utf-8") as f:
                    f.write(text)
                print(f"wrote {stub}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
