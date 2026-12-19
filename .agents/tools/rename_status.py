#!/usr/bin/env python3
"""Rename a backlog task status in a project: `rename_status.py <old> <new>`.

copier runs it as a migration (`_migrations` in copier.yml) after `copier update` crosses the
release that renamed the status; by hand it is the same call. Idempotent: a project that already
moved is left unchanged. Stdlib only.

- backlog/config.yml `statuses`: <old> -> <new> in place, whatever the order (config.yml is
  never merged by copier: `_skip_if_exists`); <old> is dropped where <new> is listed already.
- `status: <old>` -> `status: <new>` in the frontmatter of every task and draft file, archived
  ones included.
- then SUMMARY.md is rendered again. check.py is left to the caller: inside `copier update` it
  would fail on skill entries that only setup.sh, later in the update skill, brings in sync.

Runs in its own copy's root (.agents/tools/../..), so a nested copy migrates itself when its own
`copier update` runs.
"""
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TASK_DIRS = ("tasks", "drafts", "completed", "archive/tasks", "archive/drafts")
QUOTED = r"""(?:"{0}"|'{0}'|{0})"""


def rename_statuses(text, old, new):
    """the config text with <old> renamed to <new> in `statuses` (flow or block list) and in
    `default_status`"""
    o = re.escape(old)
    text = re.sub(rf"(?m)^(default_status:[ \t]*[\"']?){o}([\"']?[ \t]*\r?)$", lambda m: m.group(1) + new + m.group(2), text)
    return rename_in_list(text, "statuses", old, new)


def rename_in_list(text, key, old, new):
    """the YAML text with <old> renamed to <new> in the top-level list <key> (flow or block list);
    <old> is dropped where <new> is listed already (rename_label.py uses it too)"""
    o = re.escape(old)
    lines = text.splitlines(keepends=True)
    for i, line in enumerate(lines):
        m = re.match(rf"^{re.escape(key)}:[ \t]*(.*?)(\r?\n)?$", line)
        if not m:
            continue
        value, eol = m.group(1), m.group(2) or ""
        if value.startswith("["):  # flow list: one line
            items = re.findall(r'"(?:[^"\\]|\\.)*"|\'(?:[^\']|\'\')*\'|[^,\[\]]+', value[1:value.rindex("]")])
            items = [x.strip() for x in items if x.strip()]
            bare = [x.strip("\"'") for x in items]
            if old not in bare:
                return text
            if new in bare:
                items = [x for x, b in zip(items, bare) if b != old]
            else:
                items = [re.sub(QUOTED.format(o), lambda mm: mm.group(0).replace(old, new), x)
                         if b == old else x for x, b in zip(items, bare)]
            lines[i] = f"{key}: [{', '.join(items)}]{eol}"
            return "".join(lines)
        # block list: `  - item` lines below
        j = i + 1
        block = []
        while j < len(lines) and re.match(r"^[ \t]*-\s", lines[j]):  # items at column 0 too
            block.append(j)
            j += 1
        bare = {k: re.sub(r"^[ \t]*-\s+", "", lines[k]).strip().strip("\"'") for k in block}
        if old not in bare.values():
            return text
        has_new = new in bare.values()
        for k in reversed(block):
            if bare[k] == old:
                if has_new:
                    del lines[k]
                else:
                    lines[k] = re.sub(QUOTED.format(o) + r"(\s*)$", lambda mm: mm.group(0).replace(old, new),
                                      lines[k])
        return "".join(lines)
    return text


def rename_task(text, old, new):
    """the task text with `status: <old>` renamed in its frontmatter only"""
    m = re.match(r"(﻿?---\r?\n)(.*?)(\r?\n---)", text, re.S)
    if not m:
        return text
    fm = re.sub(r"(?m)^(status:[ \t]*)" + QUOTED.format(re.escape(old)) + r"([ \t]*\r?)$",
                lambda mm: f"{mm.group(1)}{new}{mm.group(2)}", m.group(2))
    return text[:m.start(2)] + fm + text[m.end(2):]


def rewrite(path, fn, old, new):
    with open(path, encoding="utf-8", newline="") as fh:
        text = fh.read()
    out = fn(text, old, new)
    if out == text:
        return False
    with open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write(out)
    return True


def main(argv):
    if len(argv) != 2 or argv[0] == argv[1]:
        print("usage: rename_status.py <old status> <new status>", file=sys.stderr)
        return 2
    old, new = argv
    os.chdir(ROOT)
    changed = []
    if os.path.isfile("backlog/config.yml") and rewrite("backlog/config.yml", rename_statuses, old, new):
        changed.append("backlog/config.yml")
    for d in TASK_DIRS:
        d = os.path.join("backlog", d)
        if not os.path.isdir(d):
            continue
        for f in sorted(os.listdir(d)):
            p = os.path.join(d, f)
            if f.endswith(".md") and rewrite(p, rename_task, old, new):
                changed.append(p)
    print(f"[rename_status] {old} -> {new}: {len(changed)} file(s)" + "".join(f"\n  {p}" for p in changed))
    if not changed:
        return 0
    nxt = ("python3 backlog/tools/check.py next (inside copier update: the gate after setup.sh, which brings the"
           " skill entries in sync first)")
    if os.path.isfile("backlog/tools/summary.py"):
        r = subprocess.run([sys.executable, "backlog/tools/summary.py"], stdout=subprocess.DEVNULL, check=False)
        if r.returncode != 0:
            print(f"[rename_status] the files are renamed, but SUMMARY.md did NOT render (summary.py exit"
                  f" {r.returncode}, its error above): {nxt}", file=sys.stderr)
            return 1
    print(f"[rename_status] SUMMARY.md rendered; {nxt}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
