#!/usr/bin/env python3
"""Validate backlog/ beyond `backlog doctor` (duplicates, self-dependencies, cycles; skipped
where the Backlog.md CLI is not installed, as in CI).

  check.py            check the worktree
  check.py --staged   check what the commit carries (the git index; honours GIT_INDEX_FILE)

Fails on:
  - a task file that does not parse, or whose id does not match its filename;
  - a title over 4 words (the title is the task's brief, written `T-### (brief)`);
  - a status or milestone the config does not list; labels that are not exactly one topic
    label (`topic_labels`) first, plus any of the other configured `labels`; not exactly one
    actor label (`actor_labels`: who can do the work once unblocked) right after the topic
    (the VS Code board shows the first two labels);
  - status Blocked or Ready that disagrees with the task's state (an open task dependency, a
    `requires:` need, or milestone Blocker/Decision): run backlog/tools/derive.py;
  - a dependency on an archived task (remove it) or on an unknown id;
  - `requires:` that is not a list of strings;
  - a `parent_task_id` naming no task, or an archived parent with open subtasks;
  - a label in config.yml's `topic_labels` or `actor_labels` that `labels` (Backlog.md's list
    of all labels) does not contain;
  - a task in milestone Recurrent with neither a `due_date` (time-based) nor a `requires:`
    trigger (event-based);
  - a reference to an open or archived task without its brief (`T-182` instead of
    `T-182 (brief)`), or in the old `T182` form, in backlog/ and the docs (`docs_dir`) markdown (a bare id of a
    task closed before the archive existed passes: it has no brief to show);
  - backlog/SUMMARY.md that differs from its render;
  - a skill stub missing or out of sync: backlog/skills/<name> needs stubs in .agents/skills
    and .claude/skills (backlog/tools/stubs.py), .agents/skills/<name> one in .claude/skills;
  - a conflict marker in backlog/.
Run from the repository root; exits non-zero on any finding.
"""
import glob
import os
import re
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import backlog_files as bf  # noqa: E402
import summary  # noqa: E402


# A reference: T-### followed by " (" is fine; a bare T-### or an old T### is not. Ranges
# written "T-077–T-086" need each end briefed too.
BARE_REF = re.compile(r"(?<![\w/-])(T-\d{3})(?!\d)(?! \()|(?<![\w/-])(T\d{3})(?![\d\w])")
FENCE = re.compile(r"```.*?```", re.S)
CODE = re.compile(r"`[^`\n]*`")


def staged_text(path):
    r = subprocess.run(["git", "show", f":{path}"], capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else None


def check_tasks(staged, errs):
    cfg = bf.config(staged)
    statuses, labels = set(cfg.get("statuses", [])), set(cfg.get("labels", []))
    topics = set(cfg.get("topic_labels", []))
    actors = set(cfg.get("actor_labels", []))
    for key, subset in (("topic_labels", topics), ("actor_labels", actors)):
        for x in sorted(subset - labels):
            errs.append(f"backlog/config.yml: {key} names {x!r}, which `labels` lacks: add it there")
    milestones = {fm["id"] for _, fm, _ in bf.load("milestones", staged)}
    archived = set()
    for path, text in bf.read_files("archive/tasks", staged).items():
        try:
            archived.add(bf.parse(text)[0].get("id"))
        except ValueError:
            pass
    titles = {fm["id"]: fm.get("title", "") for _, fm, _ in bf.load("milestones", staged)}
    tasks = {}
    for path, text in bf.read_files("tasks", staged).items():
        try:
            fm, _ = bf.parse(text)
        except ValueError as e:
            errs.append(f"{path}: {e}")
            continue
        tid = fm.get("id", "")
        num = bf.task_num(tid)
        fnum = re.match(r"t-(\d+) - ", os.path.basename(path))
        if num is None or not fnum or int(fnum.group(1)) != num:
            errs.append(f"{path}: id {tid!r} does not match the filename")
        tasks[tid] = (path, fm)
    for tid, (path, fm) in tasks.items():
        title = str(fm.get("title", ""))
        if not title or len(title.split()) > 4:
            errs.append(f"{path}: title {title!r} must be a brief of 1-4 words")
        if fm.get("status") not in statuses:
            errs.append(f"{path}: status {fm.get('status')!r} not in config statuses")
        if fm.get("milestone") not in milestones:
            errs.append(f"{path}: milestone {fm.get('milestone')!r} unknown (backlog/milestones/)")
        tl = fm.get("labels", []) or []
        if len([x for x in tl if x in topics]) != 1:
            errs.append(f"{path}: needs exactly one topic label of {sorted(topics)}, has {tl}")
        for x in tl:
            if x not in labels:
                errs.append(f"{path}: label {x!r} not in config labels")
        if tl and tl[0] not in topics:
            errs.append(f"{path}: the topic label comes first")
        why = bf.blocked_reasons(fm, {t: f for t, (_, f) in tasks.items()}, titles)
        if fm.get("status") in ("Blocked", "Ready") and fm.get("status") != ("Blocked" if why else "Ready"):
            errs.append(f"{path}: status {fm.get('status')} but " + (f"blocked ({'; '.join(why)})"
                        if why else "nothing blocks it") + ": run backlog/tools/derive.py")
        acts = [x for x in tl if x in actors]
        if len(acts) != 1:
            errs.append(f"{path}: needs exactly one actor label of {sorted(actors)}, has {acts}")
        elif tl.index(acts[0]) != 1:
            errs.append(f"{path}: the actor label goes right after the topic label (derive.py)")
        for dep in fm.get("dependencies", []) or []:
            if dep in archived:
                errs.append(f"{path}: depends on archived {dep}: remove the dependency")
            elif dep not in tasks:
                errs.append(f"{path}: depends on unknown {dep}")
        if titles.get(fm.get("milestone")) == "Recurrent" and not (fm.get("due_date") or fm.get("requires")):
            errs.append(f"{path}: a Recurrent task needs a due_date or a requires: trigger")
        parent = fm.get("parent_task_id")
        if parent and parent not in tasks:
            errs.append(f"{path}: parent {parent} " + ("is archived but this subtask is open"
                        if parent in archived else "does not exist"))
        req = fm.get("requires", [])
        if not isinstance(req, list) or not all(isinstance(r, str) and r for r in req):
            errs.append(f"{path}: requires: must be a list of non-empty strings")
    return set(tasks) | archived


def check_refs(staged, errs, known):
    REF_DIRS = [bf.BACKLOG, bf.config(staged).get("docs_dir", "doc")]
    if staged:
        files = {p: t for p, t in bf.staged_blobs(*REF_DIRS).items() if p.endswith(".md")}
    else:
        files = {}
        for d in REF_DIRS:
            for p in glob.glob(f"{d}/**/*.md", recursive=True):
                with open(p, encoding="utf-8") as fh:
                    files[p] = fh.read()
    for path, text in files.items():
        if text is None or path == summary.OUT:
            continue
        body = re.sub(r"\A---\n.*?\n---\n", lambda m: "\n" * m.group(0).count("\n"), text, flags=re.S)
        body = FENCE.sub(lambda m: "\n" * m.group(0).count("\n"), body)
        body = CODE.sub("", body)
        for n, line in enumerate(body.split("\n"), 1):
            for m in BARE_REF.finditer(line):
                if m.group(1) and m.group(1) not in known:
                    continue
                errs.append(f"{path}:{n}: task reference {m.group(0)!r} needs the form `T-### (brief)`")


def check_summary(staged, errs):
    want = summary.render(staged)
    have = staged_text(summary.OUT) if staged else (
        open(summary.OUT, encoding="utf-8").read() if os.path.exists(summary.OUT) else None)
    if have != want:
        errs.append(f"{summary.OUT} differs from its render: run backlog/tools/summary.py"
                    + (" --staged" if staged else ""))


def frontmatter(text):
    m = re.match(r"---\n(.*?)\n---", text or "", re.S)
    return m.group(1) if m else None


def check_stubs(staged, errs):
    """Canonical skills: backlog/skills/<name> (stubs in .agents/skills and .claude/skills,
    written by stubs.py) and .agents/skills/<name> (stub in .claude/skills). A stub carries
    its skill's frontmatter and points to it."""
    globs = ("backlog/skills/*/SKILL.md", ".agents/skills/*/SKILL.md", ".claude/skills/*/SKILL.md")
    if staged:
        files = bf.staged_blobs("backlog/skills", ".agents/skills", ".claude/skills")
    else:
        files = {}
        for g in globs:
            for p in glob.glob(g):
                with open(p, encoding="utf-8") as f:
                    files[p] = f.read()
    names = lambda d: {p.split("/")[-2] for p in files if p.startswith(d + "/") and p.endswith("/SKILL.md")}  # noqa: E731
    backlog_skills = names("backlog/skills")
    for name in sorted(names("backlog/skills") | names(".agents/skills") | names(".claude/skills")):
        if name in backlog_skills:
            canon, stubs = f"backlog/skills/{name}/SKILL.md", [f".agents/skills/{name}/SKILL.md",
                                                             f".claude/skills/{name}/SKILL.md"]
        else:
            canon, stubs = f".agents/skills/{name}/SKILL.md", [f".claude/skills/{name}/SKILL.md"]
        want = files.get(canon)
        if want is None:
            errs.append(f"{name}: stub without a skill (backlog/skills/ or .agents/skills/)")
            continue
        for stub in stubs:
            have = files.get(stub)
            if have is None or frontmatter(have) != frontmatter(want) or canon not in have:
                errs.append(f"{stub}: missing or out of sync with {canon}: run backlog/tools/stubs.py"
                            if name in backlog_skills else
                            f"{stub}: missing or out of sync with {canon}")


def check_conflicts(staged, errs):
    if staged:
        files = bf.staged_blobs(bf.BACKLOG)
    else:
        files = {}
        for p in glob.glob(f"{bf.BACKLOG}/**/*", recursive=True):
            if os.path.isfile(p):
                with open(p, encoding="utf-8", errors="replace") as fh:
                    files[p] = fh.read()
    for path, text in files.items():
        if re.search(r"^(<{7}|>{7}) ", text, re.M) or re.search(r"^={7}$", text, re.M):
            errs.append(f"{path}: conflict marker")


def main(argv):
    staged = "--staged" in argv
    errs = []
    if not staged and shutil.which("backlog") is None:
        print("check.py: backlog doctor skipped, the Backlog.md CLI is not installed", file=sys.stderr)
    elif not staged:
        r = subprocess.run(["backlog", "doctor"], capture_output=True, text=True)
        if r.returncode != 0:
            errs.append("backlog doctor: " + (r.stdout + r.stderr).strip())
    known = check_tasks(staged, errs)
    check_refs(staged, errs, known)
    check_summary(staged, errs)
    check_stubs(staged, errs)
    check_conflicts(staged, errs)
    for e in errs:
        print(e, file=sys.stderr)
    if errs:
        print(f"backlog/tools/check.py: {len(errs)} finding(s)", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
