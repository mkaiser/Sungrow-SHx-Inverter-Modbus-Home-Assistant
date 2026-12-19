#!/usr/bin/env python3
"""What to start next, from the open Backlog.md tasks (live; uses today's date).

  next.py [--actor <actor label>] [--all]
  next.py --waiting <status> [--actor <actor label>]

--waiting lists instead the tasks with one waiting status (Decision, On-demand, Go, Dependency,
Upstream-release, Event, Hands; any case) and what each waits on: e.g. `hands` to plan a lab
day, `upstream-release` before a round of dependency updates, `decision` for a decision session.

Prints, in order:
  1. Ready tasks in milestone Next, by priority (ordinal);
  2. Recurring tasks (status Recurring) whose due_date has passed and that nothing blocks;
  3. Recurring tasks triggered by an event (`requires:` holds only `event:` needs), with the
     event: the tool cannot know whether it happened, the reader can;
  4. tasks whose due_date is no date (check.py fails them);
  5. with --all: Ready tasks elsewhere (Future …), candidates to move to Next, most-unblocking
     first.
Each line: id (title), actor, how many tasks it unblocks. An epic with open subtasks is not
listed (its parts are). Runs in its own copy's root (backlog/tools/../..), from any directory.
"""
import argparse
import datetime
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import backlog_files as bf  # noqa: E402


def main(argv):
    bf.chdir_root()
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--actor")
    ap.add_argument("--all", action="store_true", help="also Ready tasks outside Next")
    ap.add_argument("--waiting", metavar="STATUS", help="list the tasks with this waiting status")
    args = ap.parse_args(argv)
    if args.waiting:
        status = next((s for s in bf.WAITING if s.lower() == args.waiting.lower()), None)
        if status is None:
            ap.error(f"--waiting: one of {', '.join(bf.WAITING)}")
    actors = bf.config().get("actor_labels", [])
    titles = {fm["id"]: fm.get("title", "") for _, fm, _ in bf.load("milestones")}
    tasks = {fm["id"]: fm for _, fm, _ in bf.load("tasks")}
    today = datetime.date.today().isoformat()

    def actor(t):
        return next((x for x in t.get("labels", []) or [] if x in actors), "?")

    epics = {t.get("parent_task_id") for t in tasks.values()}
    ready = [t for t in tasks.values() if t.get("status") == "Ready" and t["id"] not in epics
             and (not args.actor or actor(t) == args.actor)]

    def line(t, extra=""):
        n = len(bf.unblocks(t["id"], tasks))
        return (f"  {t['id']} ({t.get('title')})  [{actor(t)}]" + (f"  unblocks {n}" if n else "")
                + extra)

    def ordinal(t):
        return float(t.get("ordinal", 1e9) or 1e9)

    if args.waiting:
        items = sorted((t for t in tasks.values() if t.get("status") == status
                        and (not args.actor or actor(t) == args.actor)), key=lambda t: bf.task_num(t["id"]) or 0)
        print(f"{status}:")
        print("\n".join(line(t, "  " + "; ".join(bf.reason_text(k, r, tasks)
                                                for k, r in bf.blocked_reasons(t, tasks, titles)))
                        for t in items) if items else "  (none)")
        return 0
    groups = [
        ("Next, by priority", sorted((t for t in ready if titles.get(t.get("milestone")) == "Next"),
                                     key=ordinal), lambda t: ""),
        ("Recurring, due", sorted((t for t in tasks.values() if t.get("status") == bf.RECURRING_STATUS
                                   and (not args.actor or actor(t) == args.actor)
                                   and not bf.blocked_reasons(t, tasks, titles)
                                   and "" < (bf.due(t) or "") <= today),
                                  key=bf.due),
         lambda t: f"  due {bf.due(t)}"),
    ]
    bad = sorted((t for t in tasks.values() if bf.due(t) is None and (not args.actor or actor(t) == args.actor)),
                 key=lambda t: bf.task_num(t["id"]) or 0)
    if bad:
        groups.append(("Bad due_date (no YYYY-MM-DD: never due until fixed)", bad,
                       lambda t: f"  due_date {t.get('due_date')!r}"))
    events = []
    for t in tasks.values():
        why = bf.blocked_reasons(t, tasks, titles)
        if (t.get("status") == bf.RECURRING_STATUS and why and all(k == "Event" for k, _ in why)
                and (not args.actor or actor(t) == args.actor)):
            events.append((t, "; ".join(r for _, r in why)))
    if events:
        on = dict((t["id"], r) for t, r in events)
        groups.append(("Recurring, on event (run it when the event happened)",
                       sorted((t for t, _ in events), key=lambda t: bf.task_num(t["id"]) or 0),
                       lambda t: f"  {on[t['id']]}"))
    if args.all:
        groups.append(("Ready elsewhere (move to Next to schedule)",
                       sorted((t for t in ready if titles.get(t.get("milestone")) not in ("Next", "Recurring")),
                              key=lambda t: (-len(bf.unblocks(t["id"], tasks)), ordinal(t))),
                       lambda t: f"  ({titles.get(t.get('milestone'))})"))
    for title, items, extra in groups:
        print(f"{title}:")
        print("\n".join(line(t, extra(t)) for t in items) if items else "  (none)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
