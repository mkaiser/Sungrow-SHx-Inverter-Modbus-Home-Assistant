"""The hooks' side of the privacy guard: what a commit and a push are read for.

`tests/test_no_real_serials.py` and `tests/test_no_real_addresses.py` hold the
tracked tree to the rule, but only in the gate, when the commit exists. The
hooks read what is staged, the message and what a push adds; this drives them
in a repository of its own.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
import subprocess
from types import ModuleType

import pytest

REPO = Path(__file__).resolve().parent.parent
SCRIPT = REPO / "scripts" / "dev" / "check_privacy.py"

#: Built at run time, so this file carries nothing the guard would find.
SERIAL = "A" + "2468013579"
ADDRESS = ".".join(["84", "200", "7", "7"])
LONG_STAND_IN = "anon-" + "2468013579"


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=repo, capture_output=True, text=True, check=True
    ).stdout.strip()


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    _git(tmp_path, "init", "-q", "-b", "main")
    _git(tmp_path, "config", "user.email", "test@users.noreply.github.com")
    _git(tmp_path, "config", "user.name", "test")
    _git(tmp_path, "config", "core.hooksPath", "/dev/null")
    (tmp_path / "clean.txt").write_text("host 192.168.7.7, serial A123456789\n")
    _git(tmp_path, "add", "clean.txt")
    _git(tmp_path, "commit", "-q", "-m", "first")
    return tmp_path


@pytest.fixture
def script(repo: Path, monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    spec = importlib.util.spec_from_file_location("check_privacy_hooks", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(module, "REPO", repo)
    return module


def test_a_clean_tree_passes(script: ModuleType) -> None:
    assert script.main(["--all"]) == 0
    assert script.main(["--staged"]) == 0


@pytest.mark.parametrize("secret", [SERIAL, SERIAL.lower(), ADDRESS])
def test_a_staged_file_is_read_as_staged(
    script: ModuleType, repo: Path, secret: str, capsys: pytest.CaptureFixture[str]
) -> None:
    """The index is what is committed: a later fix in the worktree is not."""
    (repo / "new.txt").write_text(f"read from {secret} today\n")
    _git(repo, "add", "new.txt")
    (repo / "new.txt").write_text("fixed, but not staged\n")
    assert script.main(["--staged"]) == 1
    assert "new.txt" in capsys.readouterr().err


def test_an_unstaged_file_is_not_the_commit(script: ModuleType, repo: Path) -> None:
    (repo / "clean.txt").write_text(f"read from {SERIAL}\n")
    assert script.main(["--staged"]) == 0
    assert script.main(["--all"]) == 1


def test_a_serial_in_register_words_is_found(script: ModuleType, repo: Path) -> None:
    padded = SERIAL.encode() + b"\0"
    words = [int.from_bytes(padded[i : i + 2], "big") for i in range(0, 12, 2)]
    (repo / "fixture.py").write_text(f"WORDS = {words!r}\n")
    _git(repo, "add", "fixture.py")
    assert script.main(["--staged"]) == 1


def test_a_commit_message_is_read(script: ModuleType, tmp_path: Path) -> None:
    message = tmp_path / "COMMIT_EDITMSG"
    message.write_text("fix the reading\n\nseen at 192.168.1.5\n")
    assert script.main(["--message", str(message)]) == 0
    message.write_text(f"fix the reading\n\nseen on {SERIAL}\n")
    assert script.main(["--message", str(message)]) == 1


def test_a_push_is_read_commit_by_commit(
    script: ModuleType, repo: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A serial added and removed again is still in what the push publishes."""
    base = _git(repo, "rev-parse", "HEAD")
    _git(repo, "update-ref", "refs/remotes/origin/main", base)
    (repo / "a.txt").write_text(f"{ADDRESS}\n")
    _git(repo, "add", "a.txt")
    _git(repo, "commit", "-q", "-m", "add")
    (repo / "a.txt").write_text("192.0.2.7\n")
    _git(repo, "add", "a.txt")
    _git(repo, "commit", "-q", "-m", "and take it out again")
    head = _git(repo, "rev-parse", "HEAD")
    line = f"refs/heads/main {head} refs/heads/main {base}\n"

    assert script.pushed(f"refs/heads/gone {'0' * 40} refs/heads/gone {base}\n") == []
    names = [name for name, _data, _before in script.pushed(line)]
    assert names.count("a.txt") == 2
    monkeypatch.setattr("sys.stdin.read", lambda: line, raising=False)
    assert script.main(["--push"]) == 1


def test_a_push_reads_the_messages(script: ModuleType, repo: Path) -> None:
    base = _git(repo, "rev-parse", "HEAD")
    _git(repo, "update-ref", "refs/remotes/origin/main", base)
    _git(repo, "commit", "-q", "--allow-empty", "-m", f"seen on {SERIAL}")
    head = _git(repo, "rev-parse", "HEAD")
    found = [
        line
        for name, data, before in script.pushed(
            f"refs/heads/main {head} refs/heads/main {base}"
        )
        for line in script.findings(name, data, before=before)
    ]
    assert len(found) == 1 and "message" in found[0]


def test_a_pushed_tag_s_message_is_read(script: ModuleType, repo: Path) -> None:
    """The message is the published release note, and the tag adds no commit."""
    head = _git(repo, "rev-parse", "HEAD")
    _git(repo, "update-ref", "refs/remotes/origin/main", head)
    _git(repo, "tag", "-a", "v1.0.0", "-m", f"fixed for {SERIAL}")
    tag = _git(repo, "rev-parse", "refs/tags/v1.0.0")
    found = [
        line
        for name, data, before in script.pushed(
            f"refs/tags/v1.0.0 {tag} refs/tags/v1.0.0 {'0' * 40}"
        )
        for line in script.findings(name, data, before=before)
    ]
    assert len(found) == 1 and "the tag v1.0.0's message" in found[0]


@pytest.mark.parametrize(
    "text", [LONG_STAND_IN, LONG_STAND_IN.upper(), "anon-12345678901" + "2"]
)
def test_a_long_stand_in_is_refused(
    script: ModuleType, repo: Path, text: str, capsys: pytest.CaptureFixture[str]
) -> None:
    """As long as a serial, a stand-in leaves one or two serials to a hasher.

    Also in a file's name, and where it only starts with the synthetic one.
    """
    (repo / "new.txt").write_text(f"sh10rt-{text}-meter.json\n")
    _git(repo, "add", "new.txt")
    assert script.main(["--staged"]) == 1
    assert "SYNTHETIC_STAND_INS" in capsys.readouterr().err
    _git(repo, "rm", "-q", "--cached", "new.txt")
    (repo / "new.txt").unlink()
    (repo / f"sh10rt-{text}.json").write_text("{}\n")
    _git(repo, "add", ".")
    assert script.main(["--staged"]) == 1
    assert script.main(["--all"]) == 1


def test_a_short_or_declared_stand_in_passes(script: ModuleType, repo: Path) -> None:
    (repo / "new.txt").write_text("anon-123456, anon-12345678901, anon-1\n")
    _git(repo, "add", "new.txt")
    assert script.main(["--staged"]) == 0


def test_a_pushed_commit_s_long_stand_in_is_history(
    script: ModuleType, repo: Path, tmp_path: Path
) -> None:
    """History keeps the long form; the tree and every new message may not."""
    base = _git(repo, "rev-parse", "HEAD")
    _git(repo, "update-ref", "refs/remotes/origin/main", base)
    (repo / "old.txt").write_text(f"{LONG_STAND_IN}\n")
    _git(repo, "add", "old.txt")
    _git(repo, "commit", "-q", "-m", "an older commit")
    head = _git(repo, "rev-parse", "HEAD")
    line = f"refs/heads/main {head} refs/heads/main {base}"
    assert [
        found
        for name, data, before in script.pushed(line)
        for found in script.findings(name, data, before=before)
    ] == []
    assert script.main(["--all"]) == 1
    message = tmp_path / "COMMIT_EDITMSG"
    message.write_text(f"renamed from {LONG_STAND_IN}\n")
    assert script.main(["--message", str(message)]) == 1


def test_a_push_counts_only_what_each_commit_adds(
    script: ModuleType, repo: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """What a file's previous version carried was read when it got there.

    Under the lists of the day: an entry taken off `FABRICATED` later must
    not block every commit that still carries it in an unchanged line.
    """
    (repo / "old.txt").write_text(f"{SERIAL}\n")
    _git(repo, "add", "old.txt")
    _git(repo, "commit", "-q", "-m", "carried before the list changed")
    base = _git(repo, "rev-parse", "HEAD")
    _git(repo, "update-ref", "refs/remotes/origin/main", base)
    (repo / "old.txt").write_text(f"{SERIAL}\nand a line more\n")
    (repo / "copy.txt").write_text(f"{SERIAL}\n")
    _git(repo, "add", ".")
    _git(repo, "commit", "-q", "-m", "an edit beside it, and a copy")
    head = _git(repo, "rev-parse", "HEAD")
    line = f"refs/heads/main {head} refs/heads/main {base}"
    found = [
        found
        for name, data, before in script.pushed(line)
        for found in script.findings(name, data, before=before)
    ]
    assert len(found) == 1 and found[0].startswith("copy.txt:")


def test_the_hooks_call_it() -> None:
    hooks = REPO / ".githooks"
    assert "check_privacy.py --staged" in (hooks / "pre-commit").read_text()
    assert "check_privacy.py --message" in (hooks / "commit-msg").read_text()
    assert "check_privacy.py --push" in (hooks / "pre-push").read_text()


def test_an_image_is_refused_until_somebody_has_looked_at_it(
    repo: Path,
    script: ModuleType,
    tmp_path_factory: pytest.TempPathFactory,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    reviewed = tmp_path_factory.mktemp("reviewed") / "reviewed_images.txt"
    reviewed.write_text("# looked at\n")
    monkeypatch.setattr(script, "REVIEWED", reviewed)
    image = repo / "shot.PNG"
    image.write_bytes(b"\x89PNG one")
    _git(repo, "add", "shot.PNG")
    assert script.main(["--staged"]) == 1
    assert "--reviewed shot.PNG" in capsys.readouterr().err

    assert script.main(["--reviewed", str(image)]) == 0
    assert script.main(["--reviewed", str(image)]) == 0
    assert reviewed.read_text().count("shot.PNG") == 1
    assert script.main(["--staged"]) == 0

    image.write_bytes(b"\x89PNG two")
    _git(repo, "add", "shot.PNG")
    assert script.main(["--staged"]) == 1
