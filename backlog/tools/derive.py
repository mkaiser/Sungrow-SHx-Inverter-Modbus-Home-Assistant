#!/usr/bin/env python3
"""Set the derived fields of every open task, from its state (backlog_files.blocked_reasons):
  - for a task not in progress (WIP, Verify and Done stay), the status of what it waits on
    (bf.WAITING: Decision, On-demand, Go, Dependency, Upstream-release, Event, Hands; the
    first that applies), or Ready;
  - status Recurring and label `recurring` on exactly the tasks in milestone Recurring
    (bf.RECURRING): a recurring task is never Ready, WIP or Done, its column is its own;
  - label order: topic, actor, cross-cutting (the VS Code board shows the first two).
Run after changing a dependency, `requires:` or milestone, or after `backlog task create`;
check.py fails until the fields match. A `requires:` entry without a kind (bf.NEED_KINDS) leaves
its task as it is and exits 1. Runs in its own copy's root (backlog/tools/../..), from any directory.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import backlog_files as bf  # noqa: E402


def main():
    bf.chdir_root()
    cfg = bf.config()
    topics, actors = cfg.get("topic_labels", []), cfg.get("actor_labels", [])
    titles = {fm["id"]: fm.get("title", "") for _, fm, _ in bf.load("milestones")}
    items = bf.load("tasks")
    tasks = {fm["id"]: fm for _, fm, _ in items}
    rc = 0
    for path, fm, _ in items:
        old_labels = list(fm.get("labels", []) or [])
        rest = [x for x in old_labels if x not in topics and x not in actors and x != bf.RECURRING_LABEL]
        recurring = titles.get(fm.get("milestone")) == bf.RECURRING
        if recurring:
            rest.append(bf.RECURRING_LABEL)
        labels = [x for x in old_labels if x in topics] + [x for x in old_labels if x in actors] + rest
        status = fm.get("status", "")
        if recurring:
            status = bf.RECURRING_STATUS
        elif status in bf.DERIVED + (bf.RECURRING_STATUS,) or status not in cfg.get("statuses", []):
            why = bf.blocked_reasons(fm, tasks, titles)
            untyped = [r for k, r in why if k is None]
            if untyped:
                kinds = ", ".join(f"{k}:" for k in bf.NEED_KINDS)
                print(f"{fm['id']}: requires: {untyped[0]!r} needs a kind ({kinds}); left as is",
                      file=sys.stderr)
                rc = 1
                continue
            status = bf.wait_status(why)
        if labels == old_labels and status == fm.get("status"):
            continue
        with open(path, encoding="utf-8", newline="") as f:  # newline="": a CRLF file stays CRLF
            raw = f.read()
        text = raw.replace("\r\n", "\n")
        end = text.index("\n---\n", 4)
        block = "labels:" + "".join(f"\n  - {x}" for x in labels)
        # the list below the key at any indent (`- x` at column 0 is YAML too), or a flow list on its line
        head, n = re.subn(r"^labels:.*(\n[ \t]*- .*)*$", block, text[:end], count=1, flags=re.M)
        if not n and labels:
            head += "\n" + block  # no labels key yet
        head = re.sub(r"^status: .*$", f"status: {status}", head, count=1, flags=re.M)
        out = head + text[end:]
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(out.replace("\n", "\r\n") if "\r\n" in raw else out)
        print(f"{fm['id']}: {fm.get('status')} -> {status}" + ("" if labels == old_labels else
              f"; labels {', '.join(labels)}"))
    return rc


if __name__ == "__main__":
    sys.exit(main())
