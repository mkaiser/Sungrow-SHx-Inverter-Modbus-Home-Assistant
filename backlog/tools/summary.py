#!/usr/bin/env python3
"""Render backlog/SUMMARY.md, the committed index, from the Backlog.md task files.

  summary.py            render from the worktree into backlog/SUMMARY.md (for reading)
  summary.py --staged   render from the git index and stage the result: the commit then
                        carries an index of exactly the tasks it commits, never another
                        session's uncommitted ones (honours GIT_INDEX_FILE); Subversion has
                        no index: the same as without it, and backlog/SUMMARY.md goes into
                        the `svn commit` with the task files
  summary.py --stdout [--staged]   print the render instead

Runs in its own copy's root (backlog/tools/../..), from any directory.
"""
import os
import posixpath
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import backlog_files as bf  # noqa: E402

OUT = f"{bf.BACKLOG}/SUMMARY.md"
START_AGENT = "| Task | Priority | Actor | Section | Unblocks | What |\n|---|---|---|---|---|---|"
START_MAINTAINER = "| Task | Priority | State | Section | Unblocks | Needs |\n|---|---|---|---|---|---|"
COLUMNS = "| Task | State | Waits on | Unblocks | Claimed | Updated | Labels | What | Depends on | Needs |\n|---|---|---|---|---|---|---|---|---|---|"


def cell(text):
    return re.sub(r"\s+", " ", str(text)).replace("|", "\\|").strip()


def rebase(text):
    """Relative links in a task's text point from tasks/; SUMMARY.md sits one level up."""
    def fix(m):
        target = m.group(2)
        if re.match(r"^[a-z]+:|^#", target):
            return m.group(0)
        path, sep, frag = target.partition("#")
        # posixpath: a link is a URL path, also when SUMMARY.md is rendered on Windows
        return f"[{m.group(1)}]({posixpath.normpath(posixpath.join('tasks', path))}{sep}{frag})"
    return re.sub(r"\[([^\]]*)\]\(([^)\s]+)\)", fix, text)


ABBREVIATIONS = ("e.g.", "i.e.", "etc.", "vs.", "cf.")   # a full stop that ends no sentence


def first_sentence(text):
    text = re.sub(r"\s+", " ", text).strip()
    for m in re.finditer(r"(?<=[.?!])\s+(?=[A-Z`(\[*])", text):
        if not text[:m.start()].lower().endswith(ABBREVIATIONS):
            return text[:m.start()]
    return text


def ordinal(task):
    try:
        return float(task.get("ordinal") or 1e9)
    except (TypeError, ValueError):
        return 1e9


def ref(task):
    return f"{task['id']} ({task.get('title', '')})"


def link(path, task):
    # '/' also on Windows (relpath gives '\\' there): the link must work on GitLab / GitHub and Linux
    rel = os.path.relpath(path, bf.BACKLOG).replace(os.sep, "/").replace(" ", "%20")
    # link text: '[', ']' and '\\' would end or bend the link, '|' the table cell
    text = re.sub(r"([\[\]|\\])", r"\\\1", ref(task))
    return f"[{text}]({rel})"


def render(staged=False):
    tasks, paths = {}, {}
    for path, fm, body in bf.load("tasks", staged):
        fm["_desc"] = bf.description(body)
        tasks[fm["id"]] = fm
        paths[fm["id"]] = path
    milestones = sorted(((fm["id"], fm.get("title", fm["id"])) for _, fm, _ in bf.load("milestones", staged)),
                        key=lambda m: (int(re.sub(r"\D", "", m[0]) or 0), m[0]))
    drafts = bf.load("drafts", staged)
    archived = [fm for _, fm, _ in bf.load("archive/tasks", staged)]
    cfg = bf.config(staged)
    topics = cfg.get("topic_labels", [])
    actors = cfg.get("actor_labels", [])
    person = actors[-1] if actors else None  # the last actor label: a person (backlog/AGENTS.md)

    def topic(t):
        return next((x for x in t.get("labels", []) or [] if x in topics), "")

    def row(tid):
        t = tasks[tid]
        state = t.get("status", "")
        deps = ", ".join(ref(tasks[d]) if d in tasks else d for d in t.get("dependencies", []))
        needs = "; ".join(bf.as_list(t.get("requires")))
        due = str(t.get("due_date", "") or "")[:10]
        if due:
            state += f", due {due}"
        parts = [i for i, x in tasks.items() if x.get("parent_task_id") == tid]
        parts_done = sum(1 for x in archived if x.get("parent_task_id") == tid)
        if parts or parts_done:
            state += f", parts {parts_done}/{len(parts) + parts_done}"
        if t.get("parent_task_id") in tasks:
            state += f", part of {t['parent_task_id']}"
        waits, unbl = len(bf.waits_on(tid, tasks)), len(bf.unblocks(tid, tasks))
        return "| " + " | ".join([
            link(paths[tid], t), cell(state), str(waits or ""), str(unbl or ""),
            cell(", ".join(t.get("assignee", []) or [])),
            cell(str(t.get("updated_date", t.get("created_date", "")))[:10]),
            cell(", ".join(t.get("labels", []) or [])),
            cell(rebase(first_sentence(t["_desc"]))), cell(deps), cell(rebase(needs))]) + " |"

    def order(tids):
        return sorted(tids, key=lambda i: (ordinal(tasks[i]), bf.task_num(i) or 0))

    titles = dict(milestones)
    epics = {t.get("parent_task_id") for t in tasks.values()}

    def actor(t):
        return next((x for x in t.get("labels", []) or [] if x in actors), "")

    def maintainer_needs(t):
        """What the maintainer gives, or None: a waiting status of MAINTAINER_WAITING, a Ready
        task of a person, a WIP or Verify task whose `requires:` names a go: or hands: need."""
        if t.get("status") in bf.MAINTAINER_WAITING:
            return "; ".join("the maintainer's answer" if k == bf.DECISION else r
                             for k, r in bf.blocked_reasons(t, tasks, titles) if k in bf.MAINTAINER_WAITING)
        if t.get("status") == "Ready" and actor(t) == person:
            return f"a person does it: {first_sentence(t['_desc'])}"
        own = [r for r in bf.as_list(t.get("requires"))
               if bf.need_kind(r) in [bf.NEED_KINDS[k] for k in bf.MAINTAINER_KINDS]]
        # a derived status other than the maintainer's waits on something else first
        return "; ".join(own) if own and t.get("status") not in bf.DERIVED + (bf.RECURRING_STATUS,) else None

    def start_order(tids):
        return sorted(tids, key=lambda i: (bf.priority_rank(tasks[i]), -len(bf.unblocks(i, tasks)),
                                           titles.get(tasks[i].get("milestone")) != "Next",
                                           ordinal(tasks[i]), bf.task_num(i) or 0))

    def start_row(tid, last):
        t = tasks[tid]
        return "| " + " | ".join([
            link(paths[tid], t), cell(bf.priority(t) or "unset"), cell(last[0]),
            cell(titles.get(t.get("milestone"), "")), str(len(bf.unblocks(tid, tasks)) or ""),
            cell(rebase(last[1]))]) + " |"

    agent_now = [i for i, t in tasks.items() if t.get("status") == "Ready" and i not in epics
                 and actor(t) != person]
    maintainer = {i: n for i, t in tasks.items() if i not in epics and (n := maintainer_needs(t)) is not None}
    waiting = {s: order([i for i, t in tasks.items() if t.get("status") == s]) for s in bf.WAITING}
    counts = ", ".join(f"{s} {len(w)}" for s, w in waiting.items() if w)
    out = [
        "# Backlog",
        "",
        "GENERATED by `backlog/tools/summary.py` from `backlog/tasks/`: never edit it by hand.",
        "Rules: [AGENTS.md](AGENTS.md). Board: `backlog browser`, `backlog board`, or the VS Code",
        "extension. What to start next: [Start now](#start-now), `python3 backlog/tools/next.py`.",
        "",
        f"Open tasks: {len(tasks)}. Drafts (the maintainer's incoming items): {len(drafts)}.",
        "",
    ]
    if counts:
        out += [f"Waiting (see [Waiting](#waiting)): {counts}.", ""]
    if drafts:
        out += ["## Drafts", ""]
        out += [f"- {fm['id']} ({cell(fm.get('title', ''))})" for _, fm, _ in sorted(drafts, key=lambda d: d[0])]
        out += [""]
    out += ["## Start now", "",
            "By `priority` (unset last), then how many tasks each unblocks, then Next first. "
            "An epic stands by its parts.", "",
            f"### Agent ({len(agent_now)})", "",
            "Ready, and an agent can do it (actor label).", "", START_AGENT]
    out += [start_row(i, (actor(tasks[i]), first_sentence(tasks[i]["_desc"]))) for i in start_order(agent_now)]
    out += ["", f"### Maintainer ({len(maintainer)})", "",
            "Waits on the maintainer: an answer (Decision), an OK or a time slot (Go), hands, an "
            "account or hardware (Hands), or a person does it.", "", START_MAINTAINER]
    out += [start_row(i, (tasks[i].get("status", ""), maintainer[i])) for i in start_order(maintainer)]
    out += [""]
    for mid, mtitle in milestones:
        in_m = [i for i, t in tasks.items() if t.get("milestone") == mid]
        if not in_m:
            continue
        out += [f"## {mtitle}", ""]
        if mtitle == "Next":
            out += [COLUMNS] + [row(i) for i in order(in_m)] + [""]
            continue
        for p in topics + sorted({topic(tasks[i]) for i in in_m} - set(topics)):
            in_p = [i for i in in_m if topic(tasks[i]) == p]
            if in_p:
                out += [f"### {p or '(no topic)'}", "", COLUMNS] + [row(i) for i in order(in_p)] + [""]
    loose = [i for i, t in tasks.items() if t.get("milestone") not in {m for m, _ in milestones}]
    if loose:
        out += ["## Without a section", "", COLUMNS] + [row(i) for i in order(loose)] + [""]
    if counts:
        out += ["## Waiting", "",
                "What each waiting task waits on, by status (what unblocks it); a task with several "
                "reasons stands under the first (`backlog/AGENTS.md`). Decision: the milestone's section.", ""]
        for s, w in waiting.items():
            if not w or s == bf.DECISION:
                continue
            out += [f"### {s} ({len(w)})", ""]
            for i in w:
                why = "; ".join(bf.reason_text(k, r, tasks) for k, r in bf.blocked_reasons(tasks[i], tasks, titles))
                out += [f"- {link(paths[i], tasks[i])}, {titles.get(tasks[i].get('milestone'), 'no section')}: {cell(rebase(why))}"]
            out += [""]
    return "\n".join(out).rstrip("\n") + "\n"


def stage(text):
    with tempfile.NamedTemporaryFile("w", delete=False, encoding="utf-8") as f:
        f.write(text)
    blob = subprocess.run(["git", "hash-object", "-w", f.name], check=True, capture_output=True,
                          text=True).stdout.strip()
    os.unlink(f.name)
    subprocess.run(["git", "update-index", "--add", "--cacheinfo", f"100644,{blob},{bf.git_prefix()}{OUT}"], check=True)


def main(argv):
    bf.chdir_root()
    staged = bf.staged_mode(argv)
    text = render(staged)
    if "--stdout" in argv:
        sys.stdout.write(text)
    elif staged:
        stage(text)
    else:
        with open(OUT, "w", encoding="utf-8") as f:
            f.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
