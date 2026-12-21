"""`make test`'s copy must be the working tree, or a green run means nothing.

A file the copy kept after its deletion, or an edit it missed, would let the
gate pass on code nobody has. And the copy borrows the repository's objects,
so nothing in it may reach back into the checkout.
"""

from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts" / "dev"))

import run_tests  # noqa: E402


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-c", "user.name=test", "-c", "user.email=test@example.org", *args],
        cwd=repo,
        capture_output=True,
        text=True,
        check=True,
    ).stdout


@pytest.fixture
def checkout(tmp_path: Path) -> Path:
    """Return a repository with a commit and an ignored private file."""
    repo = tmp_path / "checkout"
    (repo / "sub").mkdir(parents=True)
    _git(repo, "init", "-q")
    (repo / ".gitignore").write_text("private/\nsrc/sungrow_modbus/cards/\n")
    (repo / "kept.py").write_text("before\n")
    (repo / "sub" / "gone.py").write_text("gone\n")
    (repo / "private").mkdir()
    (repo / "private" / "serial.json").write_text("{}")
    cards = repo / run_tests.CARDS
    cards.mkdir(parents=True)
    (cards / "card.js").write_text("card")
    _git(repo, "add", ".")
    _git(repo, "commit", "-q", "-m", "first")
    return repo


def test_the_copy_follows_edits_new_files_and_deletions(
    checkout: Path, tmp_path: Path
) -> None:
    copy = tmp_path / "copy"
    run_tests.sync(checkout, copy)
    assert (copy / "sub" / "gone.py").exists()

    (checkout / "kept.py").write_text("after, uncommitted\n")
    (checkout / "new.py").write_text("untracked\n")
    (checkout / "sub" / "gone.py").unlink()
    run_tests.sync(checkout, copy)

    assert (copy / "kept.py").read_text() == "after, uncommitted\n"
    assert (copy / "new.py").exists()
    assert not (copy / "sub" / "gone.py").exists()


def test_ignored_files_stay_behind_but_for_the_cards(
    checkout: Path, tmp_path: Path
) -> None:
    copy = tmp_path / "copy"
    run_tests.sync(checkout, copy)
    assert not (copy / "private").exists()
    assert (copy / run_tests.CARDS / "card.js").exists()


def test_git_answers_in_the_copy_as_in_the_checkout(
    checkout: Path, tmp_path: Path
) -> None:
    copy = tmp_path / "copy"
    (checkout / "staged.py").write_text("staged\n")
    _git(checkout, "add", "staged.py")
    run_tests.sync(checkout, copy)
    for question in (["ls-files", "--stage"], ["log", "--oneline"], ["status", "-s"]):
        assert _git(copy, *question) == _git(checkout, *question)

    _git(copy, "rm", "-q", "--cached", "kept.py")
    assert "kept.py" in _git(checkout, "ls-files")


def test_two_runs_at_once_get_a_copy_each(tmp_path: Path) -> None:
    first, lock = run_tests.claim(tmp_path)
    second, other = run_tests.claim(tmp_path)
    assert first != second
    os.close(lock)
    again, lock = run_tests.claim(tmp_path)
    assert again == first
    os.close(lock)
    os.close(other)
