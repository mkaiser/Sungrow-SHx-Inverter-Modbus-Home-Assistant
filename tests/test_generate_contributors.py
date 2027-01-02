"""The README's list of diagnosis contributors: one line per person.

What it must not do is name somebody who chose to stay anonymous, or list
one person twice because they typed their name two ways.
"""

from __future__ import annotations

from pathlib import Path
import sys
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts" / "generate"))

import generate_contributors


def _document(
    reporter: str | None,
    stand_in: str = "",
    part: str = "device",
    read_at: str = "",
) -> dict[str, Any]:
    document: dict[str, Any] = {"user_inputs": {"reporter": reporter}}
    if read_at:
        document["read_at"] = read_at
    if stand_in:
        document[part] = {"serial_anonymized_hashed": stand_in}
    return document


def test_one_line_per_person_and_nobody_anonymous(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    documents = [
        _document("Omar", "anon-1"),
        _document("omar", "anon-2"),
        _document("Omar", "anon-1", part="wallbox"),
        # A typo of the name beside it: the same device.
        _document("swo14", "anon-3"),
        _document("swo14", "anon-3"),
        _document("sw14", "anon-3"),
        _document("anonymous", "anon-4"),
        _document("", "anon-5"),
        _document(None),
        _document("mkaiser", "anon-6"),
        # The maintainer's device under an anonymous document stays unnamed.
        _document("anonymous", "anon-6"),
        _document("Daniel J"),
    ]
    monkeypatch.setattr(generate_contributors, "_documents", lambda: documents)

    assert generate_contributors.contributors() == [
        ("Daniel J", 1),
        ("Omar", 3),
        ("swo14", 3),
    ]


def test_a_tie_goes_to_the_name_given_first(monkeypatch: pytest.MonkeyPatch) -> None:
    """One device, one document under each name: the first name stays.

    Alphabetical order would list the owner by the label typed later
    (``WR1`` after ``Stefan``).
    """
    documents = [
        _document("WR1", "anon-1", read_at="2027-01-02T10:00:00Z"),
        _document("Stefan", "anon-1", read_at="2026-12-30T08:00:00Z"),
    ]
    monkeypatch.setattr(generate_contributors, "_documents", lambda: documents)

    assert generate_contributors.contributors() == [("Stefan", 2)]
