#!/usr/bin/env python3
"""Keep the LLM wiki (.wiki/) in step with the repository. Warnings only; exit code 0.

  check.py --staged   precommit: a staged doc whose source summary is not staged, and a
                      staged file a wiki page names when no .wiki page is staged at all; a
                      removed or renamed file counts (under its old name). Subversion has no
                      index: "staged" is every local change of the working copy (`svn status`)
  check.py            report pages that name a repo path which no longer exists (for the
                      copier-agent-workflow-wiki-cleanup skill); a path git stopped tracking
                      that is still on disk (made gitignored, a local settings file) exists.
                      In svn the removed paths come from the server's log: unreachable, the
                      report is skipped with a note

The version control is asked through backlog/tools/vcs.py (git or svn).
A page "names" a path when it writes it in backticks and the path is (or was) tracked; a word
without a slash only as a file in the root (`Makefile`; once removed, only with an extension and only while
no subfolder tracks a file of that name). A named file covers itself; a named folder covers the files
directly in it, not its subfolders. A renamed file and a removed folder count as removed.
The working method's own and generated files (backlog/, .agents/, .claude/, .wiki/, .githooks/,
.codex/, .cursor/, .mcp.json, AGENTS.workflow.md, .copier-answers.yml) never trigger the
staged warning, nor do files of nested copies (`nested_copies` in backlog/config.yml: they
have their own wiki), nor does a change of line endings alone (a CRLF / LF renormalization
stages hundreds of files). Summaries map to their doc through
`source_path: ../<doc>` (llmwiki writes it on ingest, relative to .wiki/; quoted or not). Runs in its own copy's root (.wiki/tools/../..), from any directory.
"""
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "backlog", "tools"))
import vcs  # noqa: E402
WIKI = ".wiki/wiki"
PAGE_DIRS = ("entities", "concepts", "sources", "queries")
TICKED = re.compile(r"`([^`\s]+)`")  # any backticked word: main() keeps those git knows as paths
SOURCE_PATH = re.compile(r"""^source_path: ["']?\.\./(.+?)["']?[ \t]*$""", re.M)
METHOD = ("backlog/", ".agents/", ".claude/", ".wiki/", ".githooks/", ".codex/", ".cursor/", ".mcp.json",
          "AGENTS.workflow.md", ".copier-answers.yml")


def nested_copies():
    try:
        import backlog_files as bf
        return bf.nested_copies()
    except (ImportError, OSError):
        return []


def pages():
    for sub in PAGE_DIRS:
        d = os.path.join(WIKI, sub)
        for name in sorted(os.listdir(d)) if os.path.isdir(d) else []:
            path = os.path.join(d, name)
            if name.endswith(".md"):
                with open(path, encoding="utf-8") as f:
                    yield path, f.read()


def named_paths(text, root_files):
    """the backticked words that can be paths: one with a slash (`src/x.py`, `docs/`), or the name
    of a file in the root (`Makefile`); a bare word is never a folder (`skills`, `wiki` are words)"""
    return {m.rstrip("/").rstrip(".,;:") for m in TICKED.findall(text)
            if "/" in m or m.rstrip(".,;:") in root_files} - {""}


def parents(paths):
    """every folder above the paths"""
    dirs = set()
    for p in paths:
        while "/" in p:
            p = p.rsplit("/", 1)[0]
            if p in dirs:
                break
            dirs.add(p)
    return dirs


def covers(named, rel):
    """a named path covers the file itself or a file directly in the named folder"""
    return rel == named or os.path.dirname(rel) == named


def main(argv):
    os.chdir(ROOT)
    tracked = set(vcs.tracked())
    exists = tracked | parents(tracked)
    root_files = {p for p in tracked if "/" not in p}
    if "--staged" in argv:
        nested = tuple(d + "/" for d in nested_copies())
        files, gone = vcs.changed()
        files = [f for f in files if not (nested and f.startswith(nested))]
        # removed, or renamed away (the old name as a deletion): a page naming it goes stale
        gone = [f for f in gone if not (nested and f.startswith(nested))]
        staged_wiki = any(f.startswith(".wiki/") for f in files + gone)
        real = vcs.content_changed()
        files = [f for f in files if f in real]
        known = exists | set(gone) | parents(set(gone))
        root_files |= {f for f in gone if "/" not in f}
        summaries, refs = {}, {}
        for path, text in pages():
            m = SOURCE_PATH.search(text)
            if m:
                summaries[m.group(1)] = path
            for p in named_paths(text, root_files):
                if p in known:
                    refs.setdefault(p, set()).add(path)
        for rel, what in [(f, "changed") for f in files] + [(f, "removed") for f in gone]:
            s = summaries.get(rel)
            if s and s not in files:
                print(f"wiki: warning: {rel} {what}, {s} not staged (.wiki/AGENTS.md)", file=sys.stderr)
            if not staged_wiki and not rel.startswith(METHOD):
                hit = set().union(*(v for k, v in refs.items() if covers(k, rel)))
                if hit:
                    print(f"wiki: warning: {rel} {what} and no .wiki page is staged; check "
                          f"{', '.join(sorted(hit)[:3])} (.wiki/AGENTS.md)", file=sys.stderr)
        return 0
    try:
        ever = vcs.removed_ever()   # a renamed file is gone under its old name
    except (OSError, subprocess.CalledProcessError) as e:
        why = getattr(e, "stderr", b"") or str(e)
        why = why.decode("utf-8", "replace") if isinstance(why, bytes) else why
        print(f"wiki: removed paths not checked, the history cannot be read: {why.strip()}", file=sys.stderr)
        return 0
    # a removed root file counts by its extension (`CLAUDE.md`, `setup.py`): a bare word that once
    # was a root entry (a submodule `wiki`, a link `workflow`) is a word in every page that writes it
    root_files |= {p for p in ever if "/" not in p and "." in p.lstrip(".")}
    ever |= parents(ever)  # a removed folder: it held deleted files and no tracked one is left in it
    # a bare name still tracked in a subfolder (`.gitlab-ci.yml` of an image folder) is that file
    elsewhere = {os.path.basename(p) for p in tracked if "/" in p}
    for path, text in pages():
        gone = sorted(p for p in named_paths(text, root_files) if p in ever and p not in exists
                      and not os.path.exists(p) and not ("/" not in p and p in elsewhere))
        if gone:
            print(f"{path}: names removed paths: {', '.join(gone)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
