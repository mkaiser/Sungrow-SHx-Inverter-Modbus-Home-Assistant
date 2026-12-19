#!/usr/bin/env python3
"""Rename a backlog label in a project: `rename_label.py <old> <new>`.

For a label answer changed after the first copy (`topic_labels`, `actor_labels`, `cross_labels`):
copier never rewrites backlog/config.yml (`_skip_if_exists`) nor the tasks, so a renamed label
would leave every task carrying the old one. copier runs it as a migration when a release renames
a default label; by hand it is the same call. Idempotent: a project that already moved is left
unchanged. Stdlib only.

- backlog/config.yml: <old> -> <new> in `labels`, `topic_labels`, `actor_labels` and
  `cross_labels`, in place; <old> is dropped where <new> is listed already.
- the `labels:` list in the frontmatter of every task and draft file, archived ones included.
- then SUMMARY.md is rendered again; check.py is left to the caller (as rename_status.py).

Runs in its own copy's root (.agents/tools/../..).
"""
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rename_status import ROOT, TASK_DIRS, rename_in_list, rewrite  # noqa: E402

CONFIG_KEYS = ("labels", "topic_labels", "actor_labels", "cross_labels")


def rename_config(text, old, new):
    for key in CONFIG_KEYS:
        text = rename_in_list(text, key, old, new)
    return text


def rename_task(text, old, new):
    """the task text with <old> renamed in its frontmatter `labels:` only"""
    m = re.match(r"(﻿?---\r?\n)(.*?)(\r?\n---)", text, re.S)
    if not m:
        return text
    # the block list's last item has no newline of its own inside the match: give it one
    fm = rename_in_list(m.group(2) + "\n", "labels", old, new)[:-1]
    return text[:m.start(2)] + fm + text[m.end(2):]


def main(argv):
    if len(argv) != 2 or argv[0] == argv[1]:
        print("usage: rename_label.py <old label> <new label>", file=sys.stderr)
        return 2
    old, new = argv
    os.chdir(ROOT)
    changed = []
    if os.path.isfile("backlog/config.yml") and rewrite("backlog/config.yml", rename_config, old, new):
        changed.append("backlog/config.yml")
    for d in TASK_DIRS:
        d = os.path.join("backlog", d)
        if not os.path.isdir(d):
            continue
        for f in sorted(os.listdir(d)):
            p = os.path.join(d, f)
            if f.endswith(".md") and rewrite(p, rename_task, old, new):
                changed.append(p)
    print(f"[rename_label] {old} -> {new}: {len(changed)} file(s)" + "".join(f"\n  {p}" for p in changed[:20])
          + (f"\n  … {len(changed) - 20} more" if len(changed) > 20 else ""))
    if not changed:
        return 0
    if os.path.isfile("backlog/tools/summary.py"):
        r = subprocess.run([sys.executable, "backlog/tools/summary.py"], stdout=subprocess.DEVNULL, check=False)
        if r.returncode != 0:
            print(f"[rename_label] the files are renamed, but SUMMARY.md did NOT render (summary.py exit"
                  f" {r.returncode}, its error above)", file=sys.stderr)
            return 1
    print("[rename_label] SUMMARY.md rendered; python3 backlog/tools/check.py next")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
