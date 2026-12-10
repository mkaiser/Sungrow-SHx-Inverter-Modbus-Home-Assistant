#!/usr/bin/env python3
"""Validate backlog/ beyond `backlog doctor` (duplicates, self-dependencies, cycles; skipped
where the Backlog.md CLI is not installed, as in CI, or does not run on the host).

  check.py            check the worktree
  check.py --staged   check what the commit carries (the git index; honours GIT_INDEX_FILE)

Fails on:
  - a task file that does not parse, or whose id does not match its filename; an id two open
    tasks share or an archived task holds (`backlog doctor` finds them only where the CLI runs);
  - a title over 4 words (the title is the task's brief, written `T-### (brief)`);
  - a status or milestone the config does not list; labels that are not exactly one topic
    label (`topic_labels`) first, plus any of the other configured `labels`; not exactly one
    actor label (`actor_labels`: who can do the work once unblocked) right after the topic
    (the VS Code board shows the first two labels);
  - a derived status (Ready or what the task waits on: Decision, On-demand, Go, Dependency,
    Upstream-release, Event, Hands) that disagrees with the task's state (milestone Decision,
    an open task dependency, the kinds of its `requires:` needs): run backlog/tools/derive.py;
  - config.yml `statuses` lacking one of them;
  - a dependency on an archived task (remove it) or on an unknown id;
  - `requires:` that is not a list of strings, or an entry that does not start with its kind
    (`go:`, `upstream-release:`, `event:`, `hands:`, `on-demand:`);
  - a `parent_task_id` naming no task, or an archived parent with open subtasks;
  - a label in config.yml's `topic_labels` or `actor_labels` that `labels` (Backlog.md's list
    of all labels) does not contain;
  - the label `recurring` or the status Recurring not on exactly the tasks of milestone
    Recurring (derive.py), or missing from config.yml `labels` / `statuses`;
  - a task in milestone Recurring with neither a `due_date` (time-based) nor a `requires:`
    trigger (event-based);
  - a Verify task that names no run to prove it: no `event:` or `hands:` entry in
    `requires:` and no open task in `dependencies` (an event task);
  - a reference to an open or archived task without its brief (`T-182` instead of
    `T-182 (brief)`), or in the old `T182` form, in the markdown of backlog/, the docs
    (`docs_dir`), AGENTS.md and the project's skills (.agents/skills; a vendored layer's
    `skill_dirs` refer to its own backlog) (a bare id of a task closed before the archive
    existed passes: it has no brief to show);
  - a temporary-code marker (AGENTS.workflow.md) in a tracked file that is not markdown (the
    prose that explains the forms): `REMOVE-WHEN(T-###)` naming a task that is not open (the
    code goes in the commit that archives it), or a form that is neither that, nor a fix outside
    the repo (`REMOVE-WHEN(<what ends it>, <owner>/<repo>#<n>)`: watched by the file's owner),
    nor one of the project's own (`remove_when_forms` in config.yml: prefixes of the marker's
    content, such as `k3s>`, that a project check enforces); a folder with a backlog of its own
    (a nested copy, a vendored layer such as a subtree: `*/backlog/config.yml` in git) is left
    out: its markers name its own tasks and forms, checked by its own check.py;
  - backlog/SUMMARY.md that differs from its render;
  - a skill entry missing or out of sync: every skill in .agents/skills/<name> needs a Claude
    Code entry in .claude/skills (stub or symlink), the skills of each `skill_dirs` folder
    (config.yml) a stub in .agents/skills too; an entry whose skill is gone (all written by
    backlog/tools/stubs.py);
  - a conflict marker in backlog/;
  - a milestone id defined twice, a milestone or task file that does not parse;
  - (worktree mode) `.agents/tools/mcp.py --check`: a rendered MCP file out of date;
    `.agents/tools/devcontainer.py --check`: devcontainer.json out of date with its layers;
    `.agents/tools/guard.py --check` / `--selftest`: the agent guard not registered, a guard module
    failing its CASES.
  - a file the template ships executable (`.githooks/*`, `.agents/tools/*.sh`, `mcp.py`,
    `devcontainer.py`, `guard.py`)
    recorded in git without the executable bit (core.fileMode=false drops it on `git add`; git
    then skips the hook silently): `bash .agents/tools/setup.sh` stages the bit;
  - a `nested_copies` entry (config.yml) that holds no copy of the method; (worktree mode) a
    finding of a nested copy's own check.py.
Runs in its own copy's root (backlog/tools/../..), from any directory; exits non-zero on any
finding.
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
    r = subprocess.run(["git", "show", f":./{path}"], capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else None


def check_tasks(staged, errs):
    cfg = bf.config(staged)
    statuses, labels = set(cfg.get("statuses", [])), set(cfg.get("labels", []))
    topics = set(cfg.get("topic_labels", []))
    actors = set(cfg.get("actor_labels", []))
    for key, subset in (("topic_labels", topics), ("actor_labels", actors)):
        for x in sorted(subset - labels):
            errs.append(f"backlog/config.yml: {key} names {x!r}, which `labels` lacks: add it there")
    mlist = bf.load("milestones", staged, errs)
    milestones = {fm["id"] for _, fm, _ in mlist}
    for mid in sorted(milestones):
        dup = [p for p, fm, _ in mlist if fm["id"] == mid]
        if len(dup) > 1:
            errs.append(f"backlog/milestones: {mid} defined twice ({', '.join(dup)}): keep one")
    archived = set()
    for path, text in bf.read_files("archive/tasks", staged).items():
        try:
            archived.add(bf.parse(text)[0].get("id"))
        except ValueError:
            pass
    titles = {fm["id"]: fm.get("title", "") for _, fm, _ in mlist}
    if bf.RECURRING_LABEL not in labels:
        errs.append(f"backlog/config.yml: `labels` lacks {bf.RECURRING_LABEL!r} (set by derive.py on recurring tasks)")
    if bf.RECURRING_STATUS not in statuses:
        errs.append(f"backlog/config.yml: `statuses` lacks {bf.RECURRING_STATUS!r} (set by derive.py on recurring tasks)")
    for s in bf.DERIVED:
        if s not in statuses:
            errs.append(f"backlog/config.yml: `statuses` lacks {s!r} (set by derive.py)")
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
        if re.fullmatch(r"T-\d+\.\d+", str(tid)):
            errs.append(f"{path}: id {tid!r} is a sub-id (`backlog task create -p`): create the part"
                        " without -p and add `parent_task_id:` to its frontmatter (backlog/AGENTS.md)")
        elif num is None or not fnum or int(fnum.group(1)) != num:
            errs.append(f"{path}: id {tid!r} does not match the filename")
        if tid in tasks:
            errs.append(f"{path}: id {tid!r} is also {tasks[tid][0]}: ids are never reused")
        elif tid in archived:
            errs.append(f"{path}: id {tid!r} belongs to an archived task: ids are never reused")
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
        want = bf.wait_status(why)
        if fm.get("status") in bf.DERIVED and fm.get("status") != want and all(k for k, _ in why):
            errs.append(f"{path}: status {fm.get('status')} but " + (f"{want} ({'; '.join(r for _, r in why)})"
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
        recurring = titles.get(fm.get("milestone")) == bf.RECURRING
        if recurring != (bf.RECURRING_LABEL in tl):
            errs.append(f"{path}: label {bf.RECURRING_LABEL!r} goes on exactly the tasks of milestone"
                        f" {bf.RECURRING}: run backlog/tools/derive.py")
        if recurring != (fm.get("status") == bf.RECURRING_STATUS):
            errs.append(f"{path}: status {bf.RECURRING_STATUS} goes on exactly the tasks of milestone"
                        f" {bf.RECURRING}: run backlog/tools/derive.py")
        if recurring and not (fm.get("due_date") or fm.get("requires")):
            errs.append(f"{path}: a Recurring task needs a due_date or a requires: trigger")
        if fm.get("status") == bf.VERIFY and not (
                any(bf.need_kind(r) in [bf.NEED_KINDS[k] for k in bf.VERIFY_KINDS]
                    for r in bf.as_list(fm.get("requires")))
                or any(d in tasks for d in fm.get("dependencies", []) or [])):
            errs.append(f"{path}: a Verify task names the run that proves it: a `requires:` entry"
                        " `event: …` (`hands: …` where a person runs it) or a dependency on its event task")
        parent = fm.get("parent_task_id")
        if parent and parent not in tasks:
            errs.append(f"{path}: parent {parent} " + ("is archived but this subtask is open"
                        if parent in archived else "does not exist"))
        req = fm.get("requires", [])
        if not isinstance(req, list) or not all(isinstance(r, str) and r for r in req):
            errs.append(f"{path}: requires: must be a list of non-empty strings")
        else:
            for r in req:
                if bf.need_kind(r) is None:
                    errs.append(f"{path}: requires: {r!r} needs a kind: "
                                + ", ".join(f"{k}:" for k in bf.NEED_KINDS))
    return set(tasks) | archived


def check_refs(staged, errs, known):
    REF_DIRS = [bf.BACKLOG, bf.config(staged).get("docs_dir", "doc"), ".agents/skills"]
    if staged:
        files = {p: t for p, t in bf.staged_blobs(*REF_DIRS, "AGENTS.md").items() if p.endswith(".md")}
    else:
        files = {}
        # dot folders too (a wiki in `doc/<x>/.wiki/`), as the staged run reads them from the index
        paths = [os.path.join(r, f) for d in REF_DIRS for r, _, fs in os.walk(d) for f in sorted(fs)
                 if f.endswith(".md")]
        for p in paths + (["AGENTS.md"] if os.path.isfile("AGENTS.md") else []):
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


MARKER = "REMOVE-WHEN("
REMOVE_WHEN = re.compile(r"REMOVE-WHEN\(([^()\n]*)\)")
TASK_TRIGGER = re.compile(r"T-\d{3}")
UPSTREAM_TRIGGER = re.compile(r"[^()\n]+, [\w.-]+/[\w.-]+#\d+")


def own_backlogs():
    """Folders below this copy's root with a backlog of their own (`*/backlog/config.yml` in git):
    nested copies and vendored layers. Read from git, not from `nested_copies`: a vendored layer
    is listed nowhere else."""
    r = subprocess.run(["git", "ls-files", "-z", "--", "*/backlog/config.yml"],
                       capture_output=True, text=True)
    return sorted({p[:-len("/backlog/config.yml")] for p in r.stdout.split("\0") if p})


def check_remove_when(staged, errs):
    cfg = bf.config(staged)
    own = tuple(f for f in bf.as_list(cfg.get("remove_when_forms")) if f)
    open_ids = {fm["id"] for _, fm, _ in bf.load("tasks", staged, errors=[])}
    # Markdown is prose about the forms, check.py (any copy) spells them out; a folder with a
    # backlog of its own names its own tasks and forms. A submodule is a repo with its own checks:
    # never searched, also under submodule.recurse=true (ls-files above lists it only as a gitlink).
    skip = [":!*.md", ":(exclude,glob)**/backlog/tools/check.py",
            *(f":(exclude){d}/" for d in own_backlogs())]
    r = subprocess.run(["git", "-c", "submodule.recurse=false", "grep", "-z", "-n", "-I", "-F", *(["--cached"] if staged else []),
                        MARKER, "--", ".", *skip], capture_output=True, text=True)
    if r.returncode > 1:
        errs.append(f"REMOVE-WHEN check: git grep failed: {r.stderr.strip()}")
        return
    for rec in r.stdout.splitlines():
        path, n, line = rec.split("\0", 2)
        pos = line.find(MARKER)
        while pos >= 0:
            m = REMOVE_WHEN.match(line, pos)
            what = m.group(1) if m else None
            if what is not None and TASK_TRIGGER.fullmatch(what):
                if what not in open_ids:
                    errs.append(f"{path}:{n}: REMOVE-WHEN({what}): {what} is not an open task;"
                                " the marked code goes in the commit that archives it")
            elif what is None or not (UPSTREAM_TRIGGER.fullmatch(what) or (own and what.startswith(own))):
                errs.append(f"{path}:{n}: unknown REMOVE-WHEN form {line[pos:pos + 50]!r}: use"
                            " REMOVE-WHEN(T-###), REMOVE-WHEN(<what ends it>, <owner>/<repo>#<n>)"
                            " or a form of `remove_when_forms` (backlog/config.yml)")
            pos = line.find(MARKER, pos + len(MARKER))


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
    """Skills live in .agents/skills/<name> (the project's own) and in each `skill_dirs` folder
    of config.yml (a vendored layer: a stub in .agents/skills too). Each gets a Claude Code
    entry in .claude/skills/<name>: a stub (its skill's frontmatter plus a pointer) or a
    relative symlink to the skill's folder; both are accepted. All written by stubs.py.
    Skills in `skill_dirs` are read from the worktree (a vendored layer may be a submodule,
    outside this index)."""
    skill_dirs = [d.rstrip("/") for d in bf.config(staged).get("skill_dirs", []) or []]
    files, links = {}, {}
    if staged:
        for p, (mode, t) in bf.staged_entries(".agents/skills", ".claude/skills").items():
            if mode == "120000" and p.startswith(".claude/skills/") and p.count("/") == 2:
                links[p.split("/")[2]] = t.strip()       # a symlink's blob is its target
            else:
                files[p] = t
    else:
        for p in glob.glob(".claude/skills/*"):
            if os.path.islink(p):
                links[os.path.basename(p)] = os.readlink(p)
        for p in glob.glob(".agents/skills/*/SKILL.md") + glob.glob(".claude/skills/*/SKILL.md"):
            if not os.path.islink(os.path.dirname(p)):
                with open(p, encoding="utf-8") as f:
                    files[p] = f.read()
    for d in skill_dirs:
        for p in glob.glob(f"{d}/*/SKILL.md"):
            with open(p, encoding="utf-8") as f:
                files[p] = f.read()
    layer = bf.skill_canons(files, skill_dirs)
    canon_of = {**bf.own_skills(files), **layer}
    seen = set(canon_of) | set(bf.skill_names(files, ".agents/skills")) | set(bf.skill_names(files, ".claude/skills")) | set(links)
    for name in sorted(seen):
        canon = canon_of.get(name)
        if canon is None:
            claude = files.get(f".claude/skills/{name}/SKILL.md")
            if claude is not None and not bf.is_stub(claude) and name not in links:
                errs.append(f".claude/skills/{name}/SKILL.md: a skill only Claude Code sees: move it to"
                            f" .agents/skills/{name}/ (git mv), then run backlog/tools/stubs.py")
                continue
            stale = f".agents/skills/{name}/SKILL.md"
            errs.append(f"{stale if stale in files else '.claude/skills/' + name}: entry of a skill that no longer"
                        f" exists (or is shadowed): delete .agents/skills/{name}/ (if a stub) and .claude/skills/{name}")
            continue
        want = files[canon]
        stubs = [f".agents/skills/{name}/SKILL.md"] if name in layer else []
        for stub in stubs:
            have = files.get(stub)
            if have is None or frontmatter(have) != frontmatter(want) or canon not in have:
                errs.append(f"{stub}: missing or out of sync with {canon}: run backlog/tools/stubs.py")
        if name in links:
            if os.path.normpath(os.path.join(".claude/skills", links[name])) != os.path.dirname(canon):
                errs.append(f".claude/skills/{name}: symlink to {links[name]}, not to {os.path.dirname(canon)}:"
                            " run backlog/tools/stubs.py")
            continue
        have = files.get(f".claude/skills/{name}/SKILL.md")
        if have is None or frontmatter(have) != frontmatter(want) or canon not in have:
            errs.append(f".claude/skills/{name}/SKILL.md: missing or out of sync with {canon}:"
                        " run backlog/tools/stubs.py")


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


def check_modes(errs):
    for p in bf.unexecutable():
        errs.append(f"{p}: not executable in git (core.fileMode=false drops the bit on git add; git"
                    f" skips a hook without it): bash .agents/tools/setup.sh stages the bit")


def check_nested(staged, errs):
    for d in bf.nested_copies(bf.config(staged)):
        if not os.path.isfile(os.path.join(d, "backlog", "tools", "check.py")):
            errs.append(f"backlog/config.yml: nested_copies: {d} holds no copy of the method (backlog/tools/check.py)")
        elif not staged:   # staged: precommit.sh runs the nested copy's own precommit
            r = subprocess.run([sys.executable, os.path.join(d, "backlog", "tools", "check.py")],
                               capture_output=True, text=True)
            if r.returncode != 0:
                errs += [f"{d}: {line}" for line in r.stderr.strip().splitlines()]


def main(argv):
    bf.chdir_root()
    staged = "--staged" in argv
    errs = []
    runs = None if staged or shutil.which("backlog") is None else \
        subprocess.run(["backlog", "--version"], capture_output=True, text=True)
    if not staged and runs is None:
        print("check.py: backlog doctor skipped, the Backlog.md CLI is not installed", file=sys.stderr)
    elif not staged and runs.returncode != 0:
        # installed but does not execute here (e.g. its glibc binary on musl): a host problem
        # for setup.sh and copier-agent-workflow-update to report, not a backlog finding
        why = ((runs.stderr or runs.stdout).strip().splitlines() or ["exit %d" % runs.returncode])[0]
        print(f"check.py: backlog doctor skipped, the Backlog.md CLI does not run here ({why})", file=sys.stderr)
    elif not staged:
        r = subprocess.run(["backlog", "doctor"], capture_output=True, text=True)
        if r.returncode != 0:
            errs.append("backlog doctor: " + (r.stdout + r.stderr).strip())
    if not staged and os.path.exists(".agents/tools/mcp.py"):
        r = subprocess.run([sys.executable, ".agents/tools/mcp.py", "--check"], capture_output=True, text=True)
        if r.returncode != 0:
            errs.append(r.stderr.strip() or "mcp.py --check failed")
    if not staged and os.path.exists(".agents/tools/devcontainer.py"):
        r = subprocess.run([sys.executable, ".agents/tools/devcontainer.py", "--check"], capture_output=True, text=True)
        if r.returncode != 0:
            errs.append(r.stderr.strip() or "devcontainer.py --check failed")
    if not staged and os.path.exists(".agents/tools/guard.py"):
        for arg in ("--check", "--selftest"):
            r = subprocess.run([sys.executable, ".agents/tools/guard.py", arg], capture_output=True, text=True)
            if r.returncode != 0:
                errs.append((r.stderr + r.stdout).strip() or f"guard.py {arg} failed")
    known = check_tasks(staged, errs)
    check_refs(staged, errs, known)
    check_remove_when(staged, errs)
    check_summary(staged, errs)
    check_stubs(staged, errs)
    check_conflicts(staged, errs)
    check_modes(errs)
    check_nested(staged, errs)
    for e in errs:
        print(e, file=sys.stderr)
    if errs:
        print(f"backlog/tools/check.py: {len(errs)} finding(s)", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
