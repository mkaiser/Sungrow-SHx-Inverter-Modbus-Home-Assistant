#!/usr/bin/env python3
"""The version control that holds this copy (git or Subversion), and what the method's tools ask it.

Asked at runtime, never taken from the copier answer `vcs` (which only chooses what is rendered):
the copy belongs to the nearer working copy of `git rev-parse --show-toplevel` and `svn info
--show-item wc-root` (a git clone inside an svn working copy, or the reverse, is its own).
Paths in and out are relative to ROOT, '/'-separated.

  kind()               'git' | 'svn'; SystemExit when neither holds ROOT
  tracked()            the versioned files (git: the index; svn: the working copy, `svn add`ed ones
                       included, `svn rm`ed ones left out)
  changed()            (changed, removed): git the staged changes (A, C, M, R / D: the commit),
                       svn the working copy's (A, M, R / D, missing counts as removed)
  content_changed()    of changed()'s paths, those whose change is more than line endings
  unexecutable(files)  of the files, those versioned without the executable flag
                       (git mode 100644; svn without svn:executable)
  grep(regex, excludes, staged)  [(path, line number, line)] of the tracked text files matching an
                       extended regex, case-insensitive; excludes: folders ('d/') and patterns whose
                       * matches '/' too ('*.md': every markdown file)
  ignored(paths, new)  git: of the files under paths, the tracked ones an ignore rule matches, and
                       of those under new, the untracked ones it hides (`git add` skips both
                       kinds of new file); svn: [] (svn:ignore never hides a versioned file)
  removed_ever()       every path the history deleted (renamed away counts)
  out_of_date()        svn: the paths with incoming changes (`svn status -u`, needs the server);
                       raises OSError when the server cannot be reached; git: []

  vcs.py kind          print the kind (for precommit.sh and setup.sh)
  vcs.py uptodate      svn: exit 1 with the list when `svn update` is due; exit 0 for git
Stdlib only.
"""
import fnmatch
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_KIND = None


def _run(*cmd, check=True, input=None):
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, input=input)
    if check and r.returncode != 0:
        raise subprocess.CalledProcessError(r.returncode, cmd, r.stdout, r.stderr)
    return r


def _root_of(*cmd):
    try:
        r = _run(*cmd, check=False)
    except FileNotFoundError:   # the tool is not installed
        return None
    out = r.stdout.decode("utf-8", "replace").strip()
    return os.path.realpath(out) if r.returncode == 0 and out else None


def kind():
    global _KIND
    if _KIND is None:
        roots = {"git": _root_of("git", "rev-parse", "--show-toplevel"),
                 "svn": _root_of("svn", "info", "--show-item", "wc-root", ".")}
        found = {k: r for k, r in roots.items() if r}
        if not found:
            raise SystemExit(f"vcs.py: {ROOT} is in no git or svn working copy")
        _KIND = max(found, key=lambda k: len(found[k]))   # the nearer one
    return _KIND


def _git_z(*args):
    return [p for p in _run("git", "-c", "core.quotePath=false", *args, "-z").stdout.decode("utf-8", "replace")
            .split("\0") if p]


def _svn_xml(*args, check=True):
    r = _run("svn", *args, "--xml", check=check)
    return ET.fromstring(r.stdout) if r.stdout.strip() else None


def _rel(path):
    """an svn path (relative to ROOT or absolute) as ROOT-relative, '/'-separated"""
    if os.path.isabs(path):
        path = os.path.relpath(path, ROOT)
    return path.replace(os.sep, "/")


def _svn_status(*args):
    """[(path, wc item, repos item or None)]: `svn status --xml` without the unversioned noise"""
    tree = _svn_xml("status", *args)
    out = []
    for e in tree.iter("entry"):
        w, r = e.find("wc-status"), e.find("repos-status")
        out.append((_rel(e.get("path")), w.get("item") if w is not None else "none",
                    r.get("item") if r is not None else None))
    return out


def tracked():
    if kind() == "git":
        return _git_z("ls-files")
    return sorted(p for p, item, _ in _svn_status("-v")
                  if item not in ("unversioned", "ignored", "deleted", "missing", "external", "none")
                  and os.path.isfile(os.path.join(ROOT, p)))


def changed():
    if kind() == "git":
        files = _git_z("diff", "--cached", "--relative", "--name-only", "--diff-filter=ACMR")
        gone = _git_z("diff", "--cached", "--relative", "--name-only", "--no-renames", "--diff-filter=D")
        return files, gone
    files, gone = [], []
    for p, item, _ in _svn_status():
        if item in ("added", "modified", "replaced") and os.path.isfile(os.path.join(ROOT, p)):
            files.append(p)
        elif item in ("deleted", "missing"):
            gone.append(p)
    return sorted(files), sorted(gone)


def content_changed():
    """git: --numstat leaves out a file whose diff is empty under --ignore-cr-at-eol; binary files show
    as '-' and stay. svn: `svn diff -x --ignore-eol-style` names no file whose change is only that,
    a binary one gets its Index header too."""
    if kind() == "git":
        out = _run("git", "diff", "--cached", "--relative", "--no-renames", "--ignore-cr-at-eol", "--numstat",
                   "-z").stdout.decode("utf-8", "replace")
        hit = set()
        for rec in out.split("\0"):
            parts = rec.split("\t", 2)
            if len(parts) == 3 and parts[:2] != ["0", "0"]:
                hit.add(parts[2])
        return hit
    out = _run("svn", "diff", "-x", "--ignore-eol-style").stdout.decode("utf-8", "replace")
    return {_rel(m.rstrip("\r")) for m in re.findall(r"^Index: (.+)$", out, re.M)}


def unexecutable(files):
    files = [f for f in files if os.path.isfile(os.path.join(ROOT, f))]
    if not files:
        return []
    if kind() == "git":
        out = []
        for line in _run("git", "ls-files", "-s", "--", *files).stdout.decode().splitlines():
            meta, path = line.split("\t", 1)
            if meta.split()[0] == "100644":
                out.append(path)
        return out
    versioned = set(tracked()) & set(files)
    tree = _svn_xml("propget", "svn:executable", *sorted(versioned), check=False)   # exit 1: some lack it
    has = {_rel(t.get("path")) for t in tree.iter("target")} if tree is not None else set()
    return sorted(versioned - has)


def ignored(paths, new=()):
    if kind() != "git":
        return []
    paths = [p for p in paths if os.path.exists(os.path.join(ROOT, p))]
    new = [p for p in new if os.path.exists(os.path.join(ROOT, p))]
    out = _git_z("ls-files", "-c", "-i", "--exclude-standard", *paths) if paths else []
    if new:
        out += _git_z("ls-files", "-o", "-i", "--exclude-standard", *new)
    return sorted(set(out))


def grep(regex, excludes=(), staged=False):
    """[(path, line number, line)]: git grep -E -i -I (the index with staged); svn: the tracked files
    read here, a file with a NUL byte in its first 8000 counts as binary (git's rule)"""
    def excluded(p):
        return any(p.startswith(e) if e.endswith("/") else fnmatch.fnmatch(p, e) for e in excludes)
    if kind() == "git":
        # a plain pathspec's * matches '/' too, as fnmatch's does
        skip = [f":(exclude){e}" for e in excludes]
        r = _run("git", "-c", "submodule.recurse=false", "grep", "-z", "-n", "-I", "-i", "-E",
                 *(["--cached"] if staged else []), regex, "--", ".", *skip, check=False)
        if r.returncode > 1:
            raise OSError(f"git grep failed: {r.stderr.decode('utf-8', 'replace').strip()}")
        hits = []
        # bytes, split at \n only: a cp1252 file decodes with replacements, and a form feed or
        # U+2028 inside a line (str.splitlines breaks there) ends no record
        for rec in r.stdout.decode("utf-8", "replace").split("\n"):
            if rec.count("\0") >= 2:
                path, n, line = rec.split("\0", 2)
                hits.append((path, int(n), line))
        return hits
    pat = re.compile(regex, re.I)
    hits = []
    for p in tracked():
        if excluded(p):
            continue
        try:
            with open(os.path.join(ROOT, p), "rb") as f:
                data = f.read()
        except OSError:
            continue
        if b"\0" in data[:8000]:
            continue
        for n, line in enumerate(data.decode("utf-8", "replace").split("\n"), 1):
            if pat.search(line):
                hits.append((p, n, line.rstrip("\r")))
    return hits


def removed_ever():
    if kind() == "git":
        # --no-renames: a renamed file is gone under its old name (git reports it as R, not D, otherwise)
        return set(_git_z("log", "--all", "--relative", "--no-renames", "--format=", "--name-only", "--diff-filter=D"))
    base = _run("svn", "info", "--show-item", "relative-url", ".").stdout.decode().strip()   # ^/sub/dir
    prefix = base[1:].rstrip("/") + "/"                                                   # /sub/dir/
    tree = _svn_xml("log", "-v", "-q", "-r", "HEAD:1", ".")
    out = set()
    for p in tree.iter("path"):
        if p.get("action") in ("D", "R") and (p.text or "").startswith(prefix):
            out.add(p.text[len(prefix):])
    return out


def out_of_date():
    if kind() == "git":
        return []
    try:
        entries = _svn_status("-u")
    except subprocess.CalledProcessError as e:
        raise OSError(e.stderr.decode("utf-8", "replace").strip()) from None
    return sorted(p for p, _, repos in entries if repos not in (None, "none", "normal"))


def main(argv):
    if argv == ["kind"]:
        print(kind())
        return 0
    if argv in (["uptodate"], ["uptodate", "--warn"]):
        warn = "--warn" in argv
        try:
            stale = out_of_date()
        except OSError as e:
            print(f"vcs.py: cannot ask the svn server whether the working copy is current: {e}", file=sys.stderr)
            return 0 if warn else 1
        if stale:
            print(f"vcs.py: the working copy is behind the repository ({len(stale)} path(s), e.g. "
                  f"{', '.join(stale[:3])}): run `svn update`, then check again", file=sys.stderr)
            return 0 if warn else 1
        return 0
    print("usage: vcs.py kind | uptodate [--warn]", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
