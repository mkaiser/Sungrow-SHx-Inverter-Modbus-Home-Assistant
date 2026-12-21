#!/usr/bin/env python3
"""Run pytest, from a copy on the container's own disk where that is faster.

`make test` and `make check` call it; its arguments are pytest's. A checkout
bind-mounted from a Windows drive (9p) answers every file access through the
host, which doubles a test's time and more. There, this syncs the working
tree as it is, uncommitted and new files included, to the container's disk
and runs pytest in that copy. Anywhere else pytest runs in the checkout.

There is nothing to look after: the sync happens on every run and carries
deletions too, the exit code is pytest's, and paths in its output are
relative, so they fit the checkout. Each run holds its copy's lock, so
parallel sessions get a copy each and an edit made during a run cannot reach
it. A sync that fails runs the tests in the checkout and says so. The copies
are a cache: delete `~/.cache/sungrow-modbus-tests` at any time.

Ignored files stay behind (`.testdata/`, a contributor's diagnoses), but for
the dashboard cards, which the package carries. A test that writes into the
repository writes into the copy.

    python3 scripts/dev/run_tests.py -q -k migration
"""

from __future__ import annotations

import fcntl
import os
from pathlib import Path
import subprocess
import sys
import time

REPO = Path(__file__).resolve().parents[2]
CACHE = Path.home() / ".cache" / "sungrow-modbus-tests"
#: Ignored by git, but part of the package the tests read.
CARDS = "src/sungrow_modbus/cards"
#: What git needs to list the copy's files; the objects are borrowed.
GIT_STATE = ("HEAD", "config", "index", "info", "packed-refs", "refs")
#: Left in a copy between runs, beside the files the sync puts there.
KEPT = {".git", "__pycache__", ".pytest_cache"}


def _filesystem(path: Path) -> str:
    """Return the name of the file system `path` is on."""
    return subprocess.run(
        ["stat", "-f", "-c", "%T", str(path)],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=repo, capture_output=True, text=True, check=True
    ).stdout


def files(repo: Path) -> set[str]:
    """Return the working tree's files: tracked, new, and the cards."""
    present = set(_git(repo, "ls-files", "-z", "-co", "--exclude-standard").split("\0"))
    present -= set(_git(repo, "ls-files", "-z", "-d").split("\0"))
    present |= {
        str(path.relative_to(repo))
        for path in (repo / CARDS).glob("*")
        if path.is_file()
    }
    return present - {""}


def _rsync(source: Path, target: Path, names: set[str]) -> None:
    result = subprocess.run(
        ["rsync", "-a", "--from0", "--files-from=-", f"{source}/", f"{target}/"],
        input="\0".join(sorted(names)),
        capture_output=True,
        text=True,
        check=False,
    )
    # 24: a file went away while it was read, which another session may do.
    if result.returncode not in (0, 24):
        raise OSError(result.stderr.strip())


def sync(repo: Path, copy: Path) -> None:
    """Make `copy` the working tree of `repo`, with a git index of its own."""
    wanted = files(repo)
    copy.mkdir(parents=True, exist_ok=True)
    _rsync(repo, copy, wanted)
    for folder, subfolders, names in os.walk(copy):
        subfolders[:] = [name for name in subfolders if name not in KEPT]
        for name in names:
            path = Path(folder, name)
            if str(path.relative_to(copy)) not in wanted:
                path.unlink()

    # A linked worktree's index is its own; the rest is the repository's.
    common = (repo / _git(repo, "rev-parse", "--git-common-dir").strip()).resolve()
    own = (repo / _git(repo, "rev-parse", "--git-dir").strip()).resolve()
    git = copy / ".git"
    (git / "objects" / "info").mkdir(parents=True, exist_ok=True)
    (git / "refs").mkdir(exist_ok=True)
    (git / "objects" / "info" / "alternates").write_text(f"{common / 'objects'}\n")
    for name in GIT_STATE:
        source = own if name in ("HEAD", "index") else common
        if (source / name).exists():
            subprocess.run(
                ["rsync", "-a", "--delete", str(source / name), f"{git}/"],
                capture_output=True,
                check=True,
            )


def claim(cache: Path) -> tuple[Path, int]:
    """Return the first copy no other run holds, and its lock's descriptor."""
    cache.mkdir(parents=True, exist_ok=True)
    number = 1
    while True:
        lock = os.open(cache / f"{number}.lock", os.O_RDWR | os.O_CREAT, 0o644)
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            os.close(lock)
            number += 1
        else:
            return cache / str(number), lock


def main() -> None:
    """Replace this process by pytest, in the copy or in the checkout."""
    arguments = sys.argv[1:]
    where = REPO
    if _filesystem(REPO) == "v9fs":
        started = time.monotonic()
        try:
            copy, lock = claim(CACHE)
            sync(REPO, copy)
        except (OSError, subprocess.CalledProcessError) as error:
            print(f"Testing in the checkout, the copy failed: {error}", flush=True)
        else:
            # pytest inherits the lock, so it lasts exactly as long as the run.
            os.set_inheritable(lock, True)
            where = copy
            arguments = [name.replace(str(REPO), str(copy)) for name in arguments]
            print(
                f"Testing in {copy}, synced in {time.monotonic() - started:.0f} s",
                flush=True,
            )
    os.chdir(where)
    # Ahead of the editable install, which is the checkout's.
    path = [str(where / "src"), os.environ.get("PYTHONPATH", "")]
    os.environ["PYTHONPATH"] = os.pathsep.join(filter(None, path))
    os.execvp(sys.executable, [sys.executable, "-m", "pytest", *arguments])


if __name__ == "__main__":
    main()
