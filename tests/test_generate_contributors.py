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
    reporter: str | None, stand_in: str = "", part: str = "device"
) -> dict[str, Any]:
    document: dict[str, Any] = {"user_inputs": {"reporter": reporter}}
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


def test_the_committed_list_is_current() -> None:
    assert generate_contributors.render() == generate_contributors.OUTPUT.read_text(
        encoding="utf-8"
    )
