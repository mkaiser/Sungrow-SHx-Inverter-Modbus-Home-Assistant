"""No real device serial may reach the tracked tree.

The diagnosis documents were designed around this: every published one
carries a **stand-in**, `serial_anonymized_hashed`, and no un-redacted copy
is written at all: the real serial reaches only the run's transcript, which
stays in the gitignored `.testdata/`.

None of that covered the **source tree**, and that gap nearly published six
of them. Over one session, real serials from four houses -- three of them
other people's -- arrived in test fixtures and in docstrings illustrating a
bug, and were about to be pushed to a public repository. Every one was a
fixture or an example; not one needed to be real.

So this asserts the property directly, over every file git tracks. It embeds
no real serial -- doing that would be the thing it is preventing -- and
instead matches the **shape** of one and requires each hit to be on a list of
strings known to be fabricated. A new serial in a test therefore fails until
somebody adds it to the list deliberately, which is the moment to ask whether it is
real.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
import subprocess

import pytest

REPO = Path(__file__).resolve().parent.parent

# The shapes and the list of invented serials are the hooks' too, which is why
# they live in the script the hooks call.
_spec = importlib.util.spec_from_file_location(
    "check_privacy", REPO / "scripts" / "dev" / "check_privacy.py"
)
assert _spec is not None and _spec.loader is not None
check_privacy = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(check_privacy)

FABRICATED = check_privacy.FABRICATED


def _tracked() -> list[Path]:
    """Return every file git tracks, which is exactly what a push publishes."""
    out = subprocess.run(
        ["git", "ls-files", "-z"],
        capture_output=True,
        text=True,
        cwd=REPO,
        check=True,
    ).stdout
    return [REPO / name for name in out.split("\0") if name]


def _tracked_id(path: Path) -> str:
    """Name a test by the whole path: basenames repeat across folders."""
    return path.relative_to(REPO).as_posix()


@pytest.mark.parametrize("path", _tracked(), ids=_tracked_id)
def test_no_unrecognised_serial_shaped_string_is_tracked(path: Path) -> None:
    """Every serial-shaped string in the tree is one we know we invented."""
    try:
        text = path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        pytest.skip("not readable as text")

    unknown = sorted(check_privacy.unknown_serials(text))
    assert not unknown, (
        f"{path.relative_to(REPO)} contains {', '.join(unknown)}, which looks "
        "like a device serial and is not on the fabricated list in "
        "scripts/dev/check_privacy.py.\n\n"
        "If it came off real hardware it must not be committed: the real "
        "serial belongs in .testdata/, and a diagnosis publishes the "
        "stand-in instead. If you invented it, add it to FABRICATED with a "
        "note saying what it is for."
    )


@pytest.mark.parametrize("path", _tracked(), ids=_tracked_id)
def test_no_serial_is_tracked_as_register_words(path: Path) -> None:
    """The same rule for a serial written as the words a device answered.

    The string check cannot see `[16689, 12851, ...]`, and that is the form
    a real wallbox serial took in two test fixtures, published for a month:
    "the words this wallbox actually answered". Decoded, those words are the
    serial, so they are decoded here and held to the same list.
    """
    try:
        text = path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        pytest.skip("not readable as text")

    unknown = sorted(check_privacy.unknown_serials_in_words(text))
    assert not unknown, (
        f"{path.relative_to(REPO)} holds register words that spell "
        f"{', '.join(unknown)}, which looks like a device serial and is not on "
        "the fabricated list. If the words came off a device, replace them "
        "with the words of an invented serial (A123456789 is "
        "16689, 12851, 13365, 13879, 14393, 0)."
    )


def test_the_word_decoder_reads_a_serial_the_way_a_device_sends_it() -> None:
    """Eleven characters in words, as a list, keyed by address or in hex, decode back.

    Built at run time, so this file carries no serial-shaped literal of its
    own for the string check to find.
    """
    expected = "A" + "1234567890"
    padded = expected.encode() + b"\0"
    words = [int.from_bytes(padded[i : i + 2], "big") for i in range(0, 12, 2)]
    as_list = repr(words)
    as_dict = repr({str(21200 + i): word for i, word in enumerate(words)})
    as_hex = ", ".join(f"0x{word:04X}" for word in words)
    for form in (as_list, as_dict, as_hex):
        assert check_privacy.serial_shaped(check_privacy.words_as_text(form)) == {
            expected
        }


def test_the_fabricated_list_has_no_dead_entries() -> None:
    """An entry left behind by a rename would stop guarding anything.

    And worse than nothing: it would sit there looking like an assurance that
    some string is accounted for, when nothing uses it any more.
    """
    tracked = " ".join(
        path.read_text(encoding="utf-8", errors="ignore")
        for path in _tracked()
        if path.is_file()
    )
    tracked = tracked.upper()  # one of them is written in lower case
    dead = sorted(serial for serial in FABRICATED if serial not in tracked)
    assert not dead, f"no longer used anywhere: {', '.join(dead)}"


def test_no_long_stand_in_is_tracked() -> None:
    """A stand-in as long as a serial stays in history, not in the tree.

    One test over every tracked file's name and content, and each declared
    synthetic one is still used, like `FABRICATED`'s entries.
    """
    texts = {
        path.relative_to(REPO).as_posix(): path.read_text(
            encoding="utf-8", errors="ignore"
        )
        for path in _tracked()
        if path.is_file()
    }
    found = sorted(
        f"{name}: {', '.join(sorted(long))}"
        for name, text in texts.items()
        if (long := check_privacy.unknown_long_stand_ins(f"{name}\n{text}"))
    )
    assert not found, "\n".join(found)
    tracked = " ".join(texts.values())
    dead = sorted(s for s in check_privacy.SYNTHETIC_STAND_INS if s not in tracked)
    assert not dead, f"no longer used anywhere: {', '.join(dead)}"


def test_the_published_documents_carry_stand_ins_and_nothing_else() -> None:
    """The documents' own rule, restated where the tree-wide one lives.

    `test_diagnosis_document_label.py` asserts this per document as part of the
    publishing gate. Repeated here because this file is where somebody will
    look after a near-miss, and the two halves belong together: a stand-in in
    the document, and nothing serial-shaped in the source. An iHomeManager's
    document names no serial at all, so it is held to the second half alone.
    """
    root = REPO / "device-diagnosis" / "results"
    documents = sorted(root.glob("*/*.json"))
    kinds = {path.parent.name for path in documents}
    assert {"inverter", "string_inverter", "wallbox"} <= kinds
    for path in documents:
        text = path.read_text(encoding="utf-8")
        if path.parent.name != "ihomemanager":
            assert "serial_anonymized_hashed" in text, path.name
        unknown = sorted(check_privacy.unknown_serials(text))
        assert not unknown, f"{path.name} carries {unknown}"


def _serial(*, lower: bool = False) -> str:
    """Build a serial-shaped string no list knows, so this file holds none."""
    serial = "A" + "2468013579"
    return serial.lower() if lower else serial


@pytest.mark.parametrize(
    ("text", "found"),
    [
        ("serial {s} read", True),
        ("serial_{s}_x", True),  # glued by underscores, which a word border cannot see
        ("sn{s}x", True),  # glued to lower-case letters
        ("serial {lower}", True),
        ("{s}7", False),  # twelve characters: not the shape
        ("X_ACKNOWLEDGE_Y", False),  # eleven letters after an underscore: a word
        ("abbreviated", False),
        ("f3a2468013579e", False),  # inside a hash
    ],
)
def test_what_counts_as_serial_shaped(text: str, found: bool) -> None:
    filled = text.format(s=_serial(), lower=_serial(lower=True))
    assert bool(check_privacy.unknown_serials(filled)) is found
