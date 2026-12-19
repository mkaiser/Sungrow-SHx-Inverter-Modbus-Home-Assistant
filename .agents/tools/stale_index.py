#!/usr/bin/env python3
"""Refuse a commit that puts a file back to what a recent commit changed it from.

The trap it closes: a session builds a temp index (`git read-tree HEAD`, AGENTS.workflow.md,
Git), then waits (its gate, a test run) before `git commit`. Another session commits meanwhile.
The commit still lands on the new HEAD, but its tree is the old one: every file the other
commit changed goes back, silently. git sees no conflict and the hook's checks pass, because the
old files were valid too.

The check: for each staged path, the commits of the last 24 hours that changed it (at most
200, newest first). The path is flagged when its staged copy equals one of those commits'
BEFORE copy (absent counts: an added file deleted, a deleted file back) AND differs from the
worktree's: the worktree holds the newer copy the other session wrote, the stale index the old
one. A deliberate undo edits the worktree too (`git rm`, an edit back, `git checkout <rev> --`)
and passes. Generated backlog/SUMMARY.md files are left out (the hook renders them from the
staged tasks).

  python3 .agents/tools/stale_index.py      from precommit.sh

Fix: commit with .agents/tools/commit.py, which reads HEAD only under the commit lock (by hand:
rebuild the temp index from HEAD, `git read-tree HEAD`, `git add` your paths again, commit).
An undo staged on purpose without the worktree following names the commits it undoes:
STALE_INDEX_OK=<sha>[,<sha>...] in the environment of `git commit` (7 or more characters).

Runs only in the repository's top copy: a nested copy (backlog/config.yml nested_copies) sees
the same staged changes. Exit 1 when a commit would undo another, else 0. Stdlib only.
"""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SINCE = "24.hours"
MAX_COMMITS = 200


def git(*args, stdin=None):
    # Paths as they are: no quoting of unusual names, no pathspec magic in a file name.
    r = subprocess.run(["git", "-C", ROOT, "-c", "core.quotePath=false", "--literal-pathspecs", *args],
                       input=stdin, capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f"stale_index: git {' '.join(args[:2])}: {r.stderr.strip()}")
    return r.stdout


def worktree_blob(path, gitlink=False):
    """The object id the worktree's copy would get (git's filters applied), None when absent;
    of a submodule (gitlink) the commit it has checked out."""
    full = os.path.join(ROOT, path)
    if gitlink:
        r = subprocess.run(["git", "-C", full, "rev-parse", "-q", "--verify", "HEAD"], capture_output=True, text=True)
        return r.stdout.strip() if r.returncode == 0 and os.path.exists(os.path.join(full, ".git")) else None
    if not os.path.lexists(full) or os.path.isdir(full):
        return None
    if os.path.islink(full):
        return git("hash-object", "--stdin", stdin=os.readlink(full)).strip()
    return git("hash-object", f"--path={path}", "--", full).strip()


def main():
    top = os.path.realpath(git("rev-parse", "--show-toplevel").strip())
    if top != os.path.realpath(ROOT):
        return 0  # a nested copy: the top copy checks the commit
    if subprocess.run(["git", "-C", ROOT, "rev-parse", "-q", "--verify", "HEAD"],
                      capture_output=True).returncode != 0:
        return 0  # the first commit undoes nothing
    staged = [p for p in git("diff", "--cached", "--no-renames", "--name-only", "-z", "HEAD").split("\0")
              if p and not p.endswith("backlog/SUMMARY.md")]
    if not staged:
        return 0
    # the whole index, filtered here: thousands of staged paths do not fit on one command line
    wanted, index, gitlinks = set(staged), {}, set()
    for line in git("ls-files", "-s", "-z").split("\0"):
        if line:
            meta, path = line.split("\t", 1)
            if path in wanted:
                index[path] = meta.split()[1]
                if meta.startswith("160000"):
                    gitlinks.add(path)
    # Newest first: the commits that changed each staged path, with its id before and after
    # (from the commit's own diff, so a submodule pointer counts: its object is not in this store).
    touched, cur = {}, None
    for line in git("log", f"--since={SINCE}", f"-n{MAX_COMMITS}", "--no-renames", "--raw", "--no-abbrev",
                    "--format=@@%H %s", "HEAD").splitlines():
        if line.startswith("@@"):
            cur = line[2:]
        elif line.startswith(":") and "\t" in line and cur:
            meta, path = line.split("\t", 1)
            if path in wanted:
                before, after = (None if set(x) == {"0"} else x for x in meta.split()[2:4])
                touched.setdefault(path, []).append((cur, before, after))
    ok = [s.strip().lower() for s in os.environ.get("STALE_INDEX_OK", "").split(",") if len(s.strip()) >= 7]
    findings = []
    for p in staged:
        mine = index.get(p)  # None: the commit deletes it
        for c, before, after in touched.get(p, []):
            sha, subject = c.split(" ", 1) if " " in c else (c, "")
            if before != after and mine == before and mine != worktree_blob(p, p in gitlinks):
                if not any(sha.startswith(o) for o in ok):
                    findings.append((p, sha, subject))
                break
    if not findings:
        return 0
    print("ERROR: this commit undoes what recent commits changed:", file=sys.stderr)
    for p, sha, subject in findings:
        print(f"  {p}: back to its copy before {sha[:9]} ({subject})", file=sys.stderr)
    print("  A temp index read before those commits landed (git read-tree HEAD, then a wait).\n"
          "  Commit with python3 .agents/tools/commit.py -m <message> -- <paths> (it reads HEAD under\n"
          "  the commit lock); by hand: git read-tree HEAD, git add your paths again, commit.\n"
          "  A deliberate undo: STALE_INDEX_OK=<sha>[,<sha>...] git commit ...", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
