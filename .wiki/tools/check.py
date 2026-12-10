#!/usr/bin/env python3
"""Keep the LLM wiki (.wiki/) in step with the repository. Warnings only; exit code 0.

  check.py --staged   precommit: a staged doc whose source summary is not staged, and a
                      staged file a wiki page names when no .wiki page is staged at all
  check.py            report pages that name a repo path which no longer exists (for the
                      copier-agent-workflow-wiki-cleanup skill); a path git stopped tracking
                      that is still on disk (made gitignored, a local settings file) exists

A page "names" a path when it writes it in backticks and the path is (or was) tracked. A
named file covers itself; a named folder covers the files directly in it, not its subfolders.
The working method's own and generated files (backlog/, .agents/, .claude/, .wiki/, .githooks/,
.codex/, .cursor/, .mcp.json, AGENTS.workflow.md, .copier-answers.yml) never trigger the
staged warning, nor do files of nested copies (`nested_copies` in backlog/config.yml: they
have their own wiki), nor does a change of line endings alone (a CRLF / LF renormalization
stages hundreds of files). Summaries map to their doc through
`source_path: ../<doc>`. Runs in its own copy's root (.wiki/tools/../..), from any directory.
"""
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WIKI = ".wiki/wiki"
PAGE_DIRS = ("entities", "concepts", "sources", "queries")
TICKED = re.compile(r"`([^`\s]+/[^`\s]*)`")
METHOD = ("backlog/", ".agents/", ".claude/", ".wiki/", ".githooks/", ".codex/", ".cursor/", ".mcp.json",
          "AGENTS.workflow.md", ".copier-answers.yml")


def nested_copies():
    try:
        sys.path.insert(0, os.path.join(ROOT, "backlog", "tools"))
        import backlog_files as bf
        return bf.nested_copies()
    except (ImportError, OSError):
        return []


def git(*args):
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout


def content_changed():
    """staged paths whose change is more than line endings: --numstat leaves out a file whose diff is empty under
    --ignore-cr-at-eol (--name-only would list it); binary files show as '-' and stay"""
    out = git("diff", "--cached", "--relative", "--no-renames", "--ignore-cr-at-eol", "--numstat", "-z")
    paths = set()
    for rec in out.split("\0"):
        parts = rec.split("\t", 2)
        if len(parts) == 3 and parts[:2] != ["0", "0"]:
            paths.add(parts[2])
    return paths


def pages():
    for sub in PAGE_DIRS:
        d = os.path.join(WIKI, sub)
        for name in sorted(os.listdir(d)) if os.path.isdir(d) else []:
            path = os.path.join(d, name)
            if name.endswith(".md"):
                with open(path, encoding="utf-8") as f:
                    yield path, f.read()


def named_paths(text):
    return {m.rstrip("/").rstrip(".,;:") for m in TICKED.findall(text)}


def covers(named, rel):
    """a named path covers the file itself or a file directly in the named folder"""
    return rel == named or os.path.dirname(rel) == named


def main(argv):
    os.chdir(ROOT)
    tracked = set(git("ls-files").splitlines())
    dirs = {os.path.dirname(p) for p in tracked}
    while "" not in dirs and dirs:
        more = {os.path.dirname(d) for d in dirs} - dirs
        if not more:
            break
        dirs |= more
    exists = tracked | dirs
    if "--staged" in argv:
        nested = tuple(d + "/" for d in nested_copies())
        files = [f for f in git("diff", "--cached", "--relative", "--name-only",
                                "--diff-filter=ACMR").splitlines() if f and not (nested and f.startswith(nested))]
        staged_wiki = any(f.startswith(".wiki/") for f in files)
        real = content_changed()
        files = [f for f in files if f in real]
        summaries, refs = {}, {}
        for path, text in pages():
            m = re.search(r"^source_path: \.\./(\S+)$", text, re.M)
            if m:
                summaries[m.group(1)] = path
            for p in named_paths(text):
                if p in exists:
                    refs.setdefault(p, set()).add(path)
        for rel in files:
            s = summaries.get(rel)
            if s and s not in files:
                print(f"wiki: warning: {rel} changed, {s} not staged (.wiki/AGENTS.md)", file=sys.stderr)
            if not staged_wiki and not rel.startswith(METHOD):
                hit = set().union(*(v for k, v in refs.items() if covers(k, rel)))
                if hit:
                    print(f"wiki: warning: {rel} changed and no .wiki page is staged; check "
                          f"{', '.join(sorted(hit)[:3])} (.wiki/AGENTS.md)", file=sys.stderr)
        return 0
    ever = set(git("log", "--all", "--relative", "--format=", "--name-only", "--diff-filter=D").splitlines())
    for path, text in pages():
        gone = sorted(p for p in named_paths(text) if p in ever and p not in exists and not os.path.exists(p))
        if gone:
            print(f"{path}: names removed paths: {', '.join(gone)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
