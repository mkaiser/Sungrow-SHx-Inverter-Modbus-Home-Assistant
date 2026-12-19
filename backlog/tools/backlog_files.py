"""Read Backlog.md task, draft and milestone files from the worktree or the git index.
Subversion has no index: there `--staged` reads the working copy (staged_mode), which is what
`svn commit` sends.

Stdlib only. The frontmatter subset Backlog.md writes: `key: value`, `key: []`,
`key: [a, b]`, and block lists (`key:` followed by `  - item` lines); values plain,
'single' or "double" quoted.
"""
import datetime
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vcs  # noqa: E402

BACKLOG = "backlog"
# The repository (or nested copy) this backlog belongs to: backlog/tools/.. /.. . Every tool
# chdirs there first, so it checks its own copy from any working directory, also a copy
# vendored in a subfolder of a larger repository (subtree, submodule).
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def chdir_root():
    os.chdir(ROOT)


def staged_mode(argv):
    """--staged asks for the git index; in an svn working copy the tools read the worktree"""
    return "--staged" in argv and vcs.kind() == "git"


def git_prefix():
    """ROOT relative to the git toplevel ('' at the top, 'sub/' in a nested copy): paths
    git takes from the toplevel (update-index --cacheinfo) need it."""
    return _git("rev-parse", "--show-prefix").strip()
SECTION = re.compile(r"<!-- SECTION:DESCRIPTION:BEGIN -->\n(.*?)\n<!-- SECTION:DESCRIPTION:END -->", re.S)


def _scalar(v):
    v = v.strip()
    if len(v) >= 2 and v[0] == v[-1] == '"':
        return json.loads(v)
    if len(v) >= 2 and v[0] == v[-1] == "'":
        return v[1:-1].replace("''", "'")
    return v


def _flow_list(v):
    inner = v.strip()[1:-1].strip()
    if not inner:
        return []
    return [_scalar(x) for x in re.findall(r'"(?:[^"\\]|\\.)*"|\'(?:[^\']|\'\')*\'|[^,]+', inner)]


# maps Backlog.md (2.0 on) keeps for itself, the only nested values it writes: no tool here reads them
CLI_MAPS = ("workflow_history", "field_updated_at")


def parse(text):
    """-> (frontmatter dict, body str). Raises ValueError on a missing frontmatter."""
    m = re.match(r"\ufeff?---\n(.*?)\n---\n?(.*)", text.replace("\r\n", "\n"), re.S)
    if not m:
        raise ValueError("no frontmatter")
    fm, key = {}, None
    for line in m.group(1).split("\n"):
        if not line.strip() or (key in CLI_MAPS and line[0] in " -"):
            continue
        item = re.match(r"^\s*-\s*(.*)$", line)
        if item and key is not None:
            fm.setdefault(key, [])
            if not isinstance(fm[key], list):
                raise ValueError(f"{key}: list item under a scalar")
            fm[key].append(_scalar(item.group(1)))
            continue
        kv = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", line)
        if not kv:
            raise ValueError(f"unparsed frontmatter line: {line!r}")
        key, val = kv.group(1), kv.group(2)
        if val == "":
            fm[key] = []
        elif val.startswith("["):
            fm[key] = _flow_list(val)
        else:
            fm[key] = _scalar(val)
    return fm, m.group(2)


def description(body):
    m = SECTION.search(body)
    return m.group(1).strip() if m else ""


def _git(*args):
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout


_STAGED = {}


def staged_entries(*pathspecs):
    """{path: (mode, text)} of every staged file under the pathspecs, in two git calls (one
    per file is far too slow on WSL). NUL-separated, so non-ASCII paths come through unquoted;
    gitlinks (submodules, mode 160000) have no blob and are skipped; a symlink's (120000) text
    is its target. Read once per process and pathspecs: the index does not change during a
    check, and check.py asks for the task files several times."""
    key = (os.environ.get("GIT_INDEX_FILE"), pathspecs)
    if key not in _STAGED:
        _STAGED[key] = _staged_entries(pathspecs)
    return dict(_STAGED[key])


def _staged_entries(pathspecs):
    entries = []
    for rec in _git("ls-files", "-s", "-z", "--", *pathspecs).split("\0"):
        if not rec:
            continue
        meta, path = rec.split("\t", 1)
        mode, obj = meta.split()[:2]
        if mode != "160000":
            entries.append((path, mode, obj))
    if not entries:
        return {}
    out = subprocess.run(["git", "cat-file", "--batch"],
                         input=("\n".join(o for _, _, o in entries) + "\n").encode(),
                         capture_output=True, check=True).stdout
    result, pos = {}, 0
    for path, mode, _ in entries:
        nl = out.index(b"\n", pos)
        size = int(out[pos:nl].split()[2])
        result[path] = (mode, out[nl + 1:nl + 1 + size].decode("utf-8", errors="replace"))
        pos = nl + 1 + size + 1
    return result


def staged_blobs(*pathspecs):
    """{path: text} of every staged file under the pathspecs (see staged_entries)"""
    return {p: t for p, (_, t) in staged_entries(*pathspecs).items()}


def read_files(subdir, staged=False):
    """{path: text} for backlog/<subdir>/*.md, from the worktree or the index
    (GIT_INDEX_FILE is honoured, so a temp-index commit sees only what it stages)."""
    prefix = f"{BACKLOG}/{subdir}/"
    out = {}
    if staged:
        for path, text in staged_blobs(prefix).items():
            if path.endswith(".md") and "/" not in path[len(prefix):]:
                out[path] = text
    else:
        d = prefix.rstrip("/")
        if os.path.isdir(d):
            for f in sorted(os.listdir(d)):
                if f.endswith(".md"):
                    with open(os.path.join(d, f), encoding="utf-8", errors="replace") as fh:
                        out[os.path.join(d, f)] = fh.read()
    return out


def load(subdir, staged=False, errors=None):
    """[(path, frontmatter, body)] for the files of one Backlog.md folder. A file that does
    not parse or has no `id` is left out: reported into `errors` (a list) if given, else on
    stderr."""
    items = []
    for path, text in read_files(subdir, staged).items():
        try:
            fm, body = parse(text)
            if not fm.get("id"):
                raise ValueError("no id in the frontmatter")
        except ValueError as e:
            msg = f"{path}: {e}"
            if errors is None:
                print(f"skipped {msg}", file=sys.stderr)
            else:
                errors.append(msg)
            continue
        items.append((path, fm, body))
    return items


def as_list(v):
    """a frontmatter value as a list (a scalar `requires: x` is one item, not its letters)"""
    if v is None or v == "":
        return []
    return list(v) if isinstance(v, list) else [v]


def config(staged=False):
    path = f"{BACKLOG}/config.yml"
    text = _git("show", f":./{path}") if staged else open(path, encoding="utf-8").read()
    cfg, key = {}, None
    for line in text.splitlines():
        kv = re.match(r"^([a-z_]+):\s*(.*)$", line)
        item = re.match(r"^\s+-\s+(.*)$", line)
        if kv:
            v = kv.group(2)
            key = kv.group(1) if v == "" else None       # a key with nothing after it may open a block list
            cfg[kv.group(1)] = _flow_list(v) if v.startswith("[") else _scalar(v)
        elif item and key:                                # block list: '  - item' lines under 'key:'
            cfg[key] = (cfg[key] if isinstance(cfg[key], list) else []) + [_scalar(item.group(1))]
        elif line.strip() and not line.lstrip().startswith("#"):
            key = None
    return cfg


def nested_copies(cfg=None):
    """`nested_copies` of config.yml: folders (relative to this copy's root) holding a copy of the
    method of their own (backlog/, .wiki/, .agents/tools/), e.g. a board revision in a monorepo.
    This copy's precommit and check.py run their checks; its mcp.py gives their wiki a server."""
    cfg = config() if cfg is None else cfg
    return [d.strip("/") for d in as_list(cfg.get("nested_copies")) if d.strip("/")]


# Files the template ships executable. core.fileMode=false (Windows checkouts) drops the bit on
# `git add`, and git then skips .githooks/pre-commit without an error; a file added to svn on
# Windows lacks svn:executable, and a Linux checkout then cannot run it.
EXECUTABLE = (".githooks/pre-commit", ".githooks/pre-push", ".agents/tools/setup.sh", ".agents/tools/mcp.py",
              ".agents/tools/devcontainer.py", ".agents/tools/guard.py", ".agents/tools/prepush.sh",
              ".agents/tools/init-host.sh", ".clinerules/hooks/PreToolUse")


def unexecutable():
    """the EXECUTABLE files recorded without the executable flag (git mode 100644, svn without
    svn:executable)"""
    return vcs.unexecutable(EXECUTABLE)


# Where the method keeps what a project commits (its tools, skills, settings, agent configs), and
# the folders whose new files are its skill entries (stubs.py). A project .gitignore rule that
# matches here (`.claude/`: Claude Code's local state lives there too) keeps the method's next
# file out of every commit while the ones tracked before stay, so nothing shows it.
METHOD_PATHS = (".agents", ".claude", ".githooks", ".wiki", BACKLOG, ".devcontainer", ".codex", ".cursor",
                ".kilo", ".opencode", ".clinerules", "opencode.json", "AGENTS.md", "AGENTS.workflow.md",
                ".copier-answers.yml")
METHOD_NEW = (".agents/skills", ".claude/skills")


def ignored_method_files():
    """the method's files an ignore rule matches: tracked ones under METHOD_PATHS, untracked
    skill entries under METHOD_NEW"""
    return vcs.ignored(METHOD_PATHS, METHOD_NEW)


def ignored_new_method_files():
    """the untracked skill entries under METHOD_NEW an ignore rule matches"""
    return vcs.ignored((), METHOD_NEW)


def staged_paths():
    """the paths the commit changes (added, modified, deleted); git only, [] elsewhere"""
    if vcs.kind() != "git":
        return []
    return [p for p in _git("-c", "core.quotePath=false", "diff", "--cached", "--name-only", "-z").split("\0") if p]


STUB_BODY = re.compile(r"\A---\n.*?\n---\n\s*(?:Claude Code stub|Stub): follow `[^`]+`[^\n]*\s*\Z", re.S)


def is_stub(text):
    """True for a discovery stub (frontmatter plus one 'Stub: follow `...`' line)."""
    return bool(STUB_BODY.match(text or ""))


def skill_names(files, d):
    """names of the skills <d>/<name>/SKILL.md among files ({path: text})"""
    return sorted({p.split("/")[-2] for p in files if p.startswith(d + "/") and p.endswith("/SKILL.md")
                   and p.count("/") == d.count("/") + 2})


def own_skills(files):
    """{name: .agents/skills/<name>/SKILL.md} of the project's own skills (real, not stubs)"""
    return {n: f".agents/skills/{n}/SKILL.md" for n in skill_names(files, ".agents/skills")
            if not is_stub(files.get(f".agents/skills/{n}/SKILL.md"))}


METHOD_SKILL_PREFIX = "copier-agent-workflow-"   # the skills this template ships


def skill_canons(files, skill_dirs):
    """{name: canonical SKILL.md} of the skills of a vendored layer (each skill_dirs folder,
    in order): they get stubs in .agents/skills and .claude/skills. files: {path: text}
    holding .agents/skills and the skill_dirs folders. An entry is skipped when it is a stub
    itself, the project has a skill of that name of its own, or it is one of the method's
    skills (METHOD_SKILL_PREFIX): a layer on the method runs its own copy at its own version,
    the project's copy is the one that applies here."""
    own = own_skills(files)
    out = {}
    for d in skill_dirs:
        d = d.rstrip("/")
        for n in skill_names(files, d):
            canon = f"{d}/{n}/SKILL.md"
            if n.startswith(METHOD_SKILL_PREFIX):
                continue
            if n not in out and n not in own and not is_stub(files[canon]):
                out[n] = canon
    return out


def task_num(task_id):
    m = re.match(r"^T-(\d+)$", str(task_id), re.I)
    return int(m.group(1)) if m else None


def due(fm):
    """a task's due_date as YYYY-MM-DD; '' when it has none, None when it is no ISO date"""
    raw = str(fm.get("due_date") or "")
    if not raw:
        return ""
    try:
        return datetime.date.fromisoformat(raw[:10]).isoformat()
    except ValueError:
        return None


DECISION = "Decision"              # the milestone of open questions for the maintainer
RECURRING = "Recurring"            # the milestone of recurring work (skill + trigger)
RECURRING_LABEL = "recurring"      # set by derive.py on exactly its tasks
RECURRING_STATUS = "Recurring"     # their status (derive.py): a board column of its own
VERIFY = "Verify"                  # in the repo, awaiting the live run that proves it
VERIFY_KINDS = ("event", "hands")  # the `requires:` kinds that name that run
# A `requires:` entry starts with its kind, which names the status it gives the task.
NEED_KINDS = {
    "go": "Go",                              # the maintainer's OK or a time slot; the answer is known
    "upstream-release": "Upstream-release",  # an upstream release or a dependency bump
    "event": "Event",                        # something that happens in the running system
    "hands": "Hands",                        # a person, hardware, an account, lab time
    "on-demand": "On-demand",                # a need that may never come
}
DEPENDENCY = "Dependency"          # an open task in `dependencies`
# What a task waits on, most fundamental first: a task with several reasons takes the first.
# Decision and On-demand may cancel the task; a dependency comes before what waits outside;
# hands last, as they are of use only once the rest is there.
WAITING = ("Decision", "On-demand", "Go", "Dependency", "Upstream-release", "Event", "Hands")
DERIVED = WAITING + ("Ready",)     # the statuses derive.py sets from the task's state
NEED = re.compile(r"^([a-z-]+):\s*(\S.*)$", re.S)
# The maintainer's queue: what waits on their answer, OK, time slot or hands (a waiting
# status), and the open tasks whose `requires:` still names one (a WIP or Verify task).
MAINTAINER_WAITING = ("Decision", "Go", "Hands")
MAINTAINER_KINDS = ("go", "hands")
# Backlog.md's `priority` field, highest first: the rating every open task outside milestone
# Recurring carries (check.py); it orders SUMMARY.md's *Start now*.
PRIORITIES = ("high", "medium", "low")


def priority(fm):
    """The task's priority, lower-cased; "" when unset."""
    return str(fm.get("priority", "") or "").strip().lower()


def priority_rank(fm):
    """Sort key: high 0, medium 1, low 2, unset or unknown last."""
    p = priority(fm)
    return PRIORITIES.index(p) if p in PRIORITIES else len(PRIORITIES)


def need_kind(entry):
    """The status a `requires:` entry gives, or None for an entry without a known kind."""
    m = NEED.match(str(entry).strip())
    return NEED_KINDS.get(m.group(1)) if m else None


def blocked_reasons(fm, tasks, milestone_titles):
    """Why a task is not ready to tackle (empty = ready): [(status, reason)] for each open task
    dependency, each `requires:` need (status None: the entry lacks a kind) and milestone
    Decision. tasks: {id: frontmatter} of the open tasks; milestone_titles: {milestone id: title}."""
    why = [(DEPENDENCY, d) for d in fm.get("dependencies", []) or []
           if d in tasks and tasks[d].get("status") != "Done"]
    why += [(need_kind(r), r) for r in as_list(fm.get("requires"))]
    if milestone_titles.get(fm.get("milestone"), "") == DECISION:
        why.append((DECISION, f"milestone {DECISION}"))
    return why


def reason_text(kind, reason, tasks):
    """A blocked_reasons() entry for people: a dependency as `T-### (brief)`."""
    if kind == DEPENDENCY and reason in tasks:
        return f"{reason} ({tasks[reason].get('title', '')})"
    return reason


def wait_status(why):
    """The derived status for blocked_reasons(): the first of WAITING it names, else Ready
    (also when only untyped needs are left: check.py fails on those)."""
    return next((s for s in WAITING if any(k == s for k, _ in why)), "Ready")


def _closure(start, edges):
    seen, todo = set(), list(edges.get(start, ()))
    while todo:
        n = todo.pop()
        if n not in seen and n != start:
            seen.add(n)
            todo.extend(edges.get(n, ()))
    return seen


def waits_on(tid, tasks):
    """Open tasks that must be done before `tid`, through the whole dependency chain."""
    edges = {t: [d for d in fm.get("dependencies", []) or []
                 if d in tasks and tasks[d].get("status") != "Done"] for t, fm in tasks.items()}
    return _closure(tid, edges)


def unblocks(tid, tasks):
    """Open tasks that wait on `tid`, directly or through others."""
    rev = {}
    for t, fm in tasks.items():
        for d in fm.get("dependencies", []) or []:
            rev.setdefault(d, []).append(t)
    return _closure(tid, rev)


if __name__ == "__main__":
    # `backlog_files.py nested`: the nested copies, one per line (for .agents/tools/precommit.sh)
    chdir_root()
    if sys.argv[1:] == ["nested"]:
        for d in nested_copies():
            print(d)
