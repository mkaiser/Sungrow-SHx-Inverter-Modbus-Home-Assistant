#!/usr/bin/env python3
"""Commit only the named paths from a shared worktree, one session at a time.

  python3 .agents/tools/commit.py -m <message> [options] -- <path>...
  python3 .agents/tools/commit.py -F <message file> [options] -- <path>...

  --append <path> <line>   add <line> to the end of <path> (an append-only file several
                           sessions write, a log): onto HEAD's copy in the commit, onto the
                           worktree's copy once the commit landed, so a retry never doubles it
  --blob <path> <file>     commit <file>'s content as <path> (a file holding another session's
                           uncommitted edits: HEAD's copy plus yours, AGENTS.workflow.md, Git);
                           the mode stays HEAD's
  --wait <seconds>         how long to wait for the lock (default 1800)
  --verbose                the hook's whole output also when it passed

Output: a passed hook prints only its lines that warn (they name what is owed, e.g. a wiki page),
then `git show --stat HEAD`; a failed one prints everything. An agent reads each line it gets,
so a commit costs about a hundred tokens instead of the hook's full log.

Several sessions share one worktree and one index (AGENTS.workflow.md, Git). Each commit is made
from a temp index built from HEAD, holding only its paths. Two such commits race: the hook
runs for a minute, a commit landing meanwhile makes the other fail (`cannot lock ref 'HEAD'`), or
an index read before it undoes that commit (stale_index.py refuses it). This script takes the
repository's commit lock first (an flock on <git common dir>/agent-commit.lock; the system
drops it when the holder dies, so it never goes stale), and only then reads HEAD (into a copy
of the shared index reset to HEAD, which keeps git's stat data), stages and commits through
the hooks. Parallel sessions wait in turn instead of retrying.
A commit made without the lock (a person, an old recipe) can still move HEAD while the hook
runs: `cannot lock ref` is retried from a fresh temp index, up to 5 times. Any other failure
(a check of the hook) exits 1 with git's output; nothing is committed, the shared index is
untouched: fix it and run again.

After the commit: every path it changed is reset to HEAD in the shared index (another
session's staged copy of them would revert this commit when committed) and `git show --stat HEAD` is printed.
The message is read at the start, so its file may be reused right after.

Exit 0 committed, 1 failed (nothing committed), 2 wrong arguments. Stdlib only.
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

RETRIES = 5
# a line of a passed hook's output that is still printed: everything else is the checks' chatter
WARNING = re.compile(r"warn", re.I)


def git(*args, env=None, check=True, stdin=None):
    r = subprocess.run(["git", *args], env=env, capture_output=True, text=True, input=stdin)
    if check and r.returncode != 0:
        sys.stderr.write(r.stdout + r.stderr)
        raise SystemExit(f"commit.py: git {' '.join(args[:2])} failed")
    return r


class Lock:
    """An exclusive lock on a file, held until the process ends (flock; msvcrt on Windows)."""

    def __init__(self, path):
        self.path = path
        self.f = open(path, "a+")

    def try_take(self):
        try:
            if os.name == "nt":
                import msvcrt
                self.f.seek(0)
                msvcrt.locking(self.f.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(self.f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            return True
        except OSError:
            return False

    def holder(self):
        try:
            with open(self.path) as f:
                return f.read().strip()
        except OSError:
            return ""

    def note(self, text):
        # what a waiting session prints; the lock is the flock, never this text
        if os.name != "nt":
            self.f.seek(0)
            self.f.truncate()
            self.f.write(text + "\n")
            self.f.flush()


def take_lock(lock, wait):
    start, said = time.monotonic(), None
    while not lock.try_take():
        waited = time.monotonic() - start
        if waited > wait:
            raise SystemExit(f"commit.py: no commit lock after {wait} s (held by: {lock.holder() or '?'})")
        h = lock.holder()
        if h != said:
            print(f"commit.py: waiting for the commit lock, held by: {h or '?'}", file=sys.stderr, flush=True)
            said = h
        time.sleep(1)
    if said is not None:
        print(f"commit.py: lock taken after {time.monotonic() - start:.0f} s", file=sys.stderr, flush=True)


def stage(env, args, shared_index):
    """a temp index from HEAD with the named paths, the appended lines and the blobs

    Built from a copy of the shared index reset to HEAD, not `git read-tree HEAD`: read-tree
    leaves no stat data, so git commit re-hashes every tracked file (~20 s in a large tree);
    the copy keeps it for each file HEAD has unchanged. Others' staged changes go with the reset.
    """
    if os.path.exists(shared_index):
        shutil.copyfile(shared_index, env["GIT_INDEX_FILE"])
        git("reset", "-q", env=env)
    else:
        git("read-tree", "HEAD", env=env)
    if args.paths:
        git("add", "-A", "--", *args.paths, env=env)
    for path, src in args.blob:
        cur = git("ls-files", "-s", "--", path, env=env).stdout.split()
        mode = cur[0] if cur else "100644"
        sha = git("hash-object", "-w", "--", src).stdout.strip()
        git("update-index", "--add", "--cacheinfo", f"{mode},{sha},{path}", env=env)
    appends = {}
    for path, line in args.append:
        appends.setdefault(path, []).append(line)
    for path, lines in appends.items():
        head = git("show", f"HEAD:{path}", check=False)
        text = head.stdout if head.returncode == 0 else ""
        if text and not text.endswith("\n"):
            text += "\n"
        text += "".join(line + "\n" for line in lines)
        cur = git("ls-files", "-s", "--", path, env=env).stdout.split()
        mode = cur[0] if cur else "100644"
        sha = git("hash-object", "-w", "--stdin", stdin=text).stdout.strip()
        git("update-index", "--add", "--cacheinfo", f"{mode},{sha},{path}", env=env)
    return appends


def append_worktree(root, appends):
    for path, lines in appends.items():
        full = os.path.join(root, path)
        text = ""
        if os.path.exists(full):
            with open(full, encoding="utf-8", newline="") as f:
                text = f.read()
        with open(full, "a", encoding="utf-8", newline="") as f:
            if text and not text.endswith("\n"):
                f.write("\n")
            f.write("".join(line + "\n" for line in lines))


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    m = p.add_mutually_exclusive_group(required=True)
    m.add_argument("-m", dest="message")
    m.add_argument("-F", dest="message_file")
    p.add_argument("--append", nargs=2, action="append", default=[], metavar=("PATH", "LINE"))
    p.add_argument("--blob", nargs=2, action="append", default=[], metavar=("PATH", "FILE"))
    p.add_argument("--wait", type=int, default=1800)
    p.add_argument("--verbose", action="store_true")
    p.add_argument("paths", nargs="*")
    args = p.parse_args()
    if not (args.paths or args.append or args.blob):
        p.error("nothing to commit: name the paths")
    os.environ.pop("GIT_INDEX_FILE", None)
    root = git("rev-parse", "--show-toplevel").stdout.strip()
    os.chdir(root)
    if args.message_file:
        with open(args.message_file, encoding="utf-8") as f:
            message = f.read()
    else:
        message = args.message
    if not message.strip():
        p.error("empty commit message")
    common = os.path.abspath(git("rev-parse", "--git-common-dir").stdout.strip())
    shared_index = os.path.abspath(git("rev-parse", "--git-path", "index").stdout.strip())

    tmp = tempfile.mkdtemp(prefix="commit-py.")
    try:
        msg = os.path.join(tmp, "message")
        with open(msg, "w", encoding="utf-8") as f:
            f.write(message)
        lock = Lock(os.path.join(common, "agent-commit.lock"))
        take_lock(lock, args.wait)
        subject = message.strip().splitlines()[0][:80]
        lock.note(f"pid {os.getpid()} since {time.strftime('%H:%M:%S')}: {subject}")
        env = dict(os.environ, GIT_INDEX_FILE=os.path.join(tmp, "index"))
        for attempt in range(1, RETRIES + 1):
            if os.path.exists(env["GIT_INDEX_FILE"]):
                os.remove(env["GIT_INDEX_FILE"])
            appends = stage(env, args, shared_index)
            r = subprocess.run(["git", "commit", "-q", "-F", msg], env=env, capture_output=True, text=True)
            if r.returncode == 0:
                out = r.stdout + r.stderr
                if not args.verbose:   # a passed hook: only its warnings
                    out = "".join(l for l in out.splitlines(True) if WARNING.search(l))
                sys.stderr.write(out)
                break
            if "cannot lock ref" in r.stderr and attempt < RETRIES:
                print(f"commit.py: HEAD moved during the hook (a commit outside the lock), retry {attempt}",
                      file=sys.stderr, flush=True)
                continue
            sys.stdout.write(r.stdout)
            sys.stderr.write(r.stderr)
            print("commit.py: nothing committed", file=sys.stderr)
            return 1
        append_worktree(root, appends)
        # every path the commit changed, the hook's own additions (a rendered summary) included
        changed = git("diff-tree", "--root", "--no-commit-id", "--name-only", "-r", "-z", "HEAD").stdout.split("\0")
        changed = [c for c in changed if c]
        if changed:
            git("--literal-pathspecs", "reset", "-q", "--", *changed, check=False)
        print(git("show", "--stat", "--format=%h %s", "HEAD").stdout, end="")
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
