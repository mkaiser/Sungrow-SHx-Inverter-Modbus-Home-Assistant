#!/usr/bin/env python3
"""Set the derived fields of every open task, from its state (backlog_files.blocked_reasons):
  - status Blocked or Ready for a task not in progress (WIP, Built and Done stay);
  - status Recurring and label `recurring` on exactly the tasks in milestone Recurring
    (bf.RECURRING): a recurring task is never Ready, WIP or Done, its column is its own;
  - label order: topic, actor, cross-cutting (the VS Code board shows the first two).
Run after changing a dependency, `requires:` or milestone, or after `backlog task create`;
check.py fails until the fields match. Runs in its own copy's root (backlog/tools/../..), from any directory.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import backlog_files as bf  # noqa: E402

DERIVED = ("Blocked", "Ready")


def main():
    bf.chdir_root()
    cfg = bf.config()
    topics, actors = cfg.get("topic_labels", []), cfg.get("actor_labels", [])
    titles = {fm["id"]: fm.get("title", "") for _, fm, _ in bf.load("milestones")}
    items = bf.load("tasks")
    tasks = {fm["id"]: fm for _, fm, _ in items}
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
        elif status in DERIVED + (bf.RECURRING_STATUS,) or status not in cfg.get("statuses", []):
            status = "Blocked" if bf.blocked_reasons(fm, tasks, titles) else "Ready"
        if labels == old_labels and status == fm.get("status"):
            continue
        with open(path, encoding="utf-8") as f:
            text = f.read()
        end = text.index("\n---\n", 4)
        head = re.sub(r"^labels:.*(\n  - .*)*$", "labels:" + "".join(f"\n  - {x}" for x in labels),
                      text[:end], count=1, flags=re.M)
        head = re.sub(r"^status: .*$", f"status: {status}", head, count=1, flags=re.M)
        with open(path, "w", encoding="utf-8") as f:
            f.write(head + text[end:])
        print(f"{fm['id']}: {fm.get('status')} -> {status}" + ("" if labels == old_labels else
              f"; labels {', '.join(labels)}"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
