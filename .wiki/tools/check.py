#!/usr/bin/env python3
"""Keep the LLM wiki (.wiki/) in step with the repository. Warnings only; exit code 0.

  check.py --staged   precommit: a staged doc whose source summary is not staged, and a
                      staged file a wiki page names when no .wiki page is staged at all
  check.py            report pages that name a repo path which no longer exists (for the
                      wiki-cleanup skill)

A page "names" a path when it writes it in backticks and the path is (or was) tracked.
Summaries map to their doc through `source_path: ../<doc>`. Run from the repository root.
"""
import os
import re
import subprocess
import sys

WIKI = ".wiki/wiki"
TICKED = re.compile(r"`([^`\s]+/[^`\s]*)`")


def git(*args):
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout


def pages():
    for sub in ("entities", "concepts", "sources"):
        d = os.path.join(WIKI, sub)
        for name in sorted(os.listdir(d)) if os.path.isdir(d) else []:
            path = os.path.join(d, name)
            with open(path, encoding="utf-8") as f:
                yield path, f.read()


def named_paths(text):
    return {m.rstrip("/").rstrip(".,;:") for m in TICKED.findall(text)}


def main(argv):
    tracked = set(git("ls-files").splitlines())
    dirs = {os.path.dirname(p) for p in tracked}
    while "" not in dirs and dirs:
        more = {os.path.dirname(d) for d in dirs} - dirs
        if not more:
            break
        dirs |= more
    exists = tracked | dirs
    if "--staged" in argv:
        files = [f for f in git("diff", "--cached", "--name-only", "--diff-filter=ACMR").splitlines() if f]
        staged_wiki = any(f.startswith(".wiki/") for f in files)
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
            if not staged_wiki and not rel.startswith(".wiki/"):
                hit = set().union(*(v for k, v in refs.items() if rel == k or rel.startswith(k + "/")))
                if hit:
                    print(f"wiki: warning: {rel} changed and no .wiki page is staged; check "
                          f"{', '.join(sorted(hit)[:3])} (.wiki/AGENTS.md)", file=sys.stderr)
        return 0
    ever = set(git("log", "--all", "--format=", "--name-only", "--diff-filter=D").splitlines())
    for path, text in pages():
        gone = sorted(p for p in named_paths(text) if p in ever and p not in exists)
        if gone:
            print(f"{path}: names removed paths: {', '.join(gone)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
