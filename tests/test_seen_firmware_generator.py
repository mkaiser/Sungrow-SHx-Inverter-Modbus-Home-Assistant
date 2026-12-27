"""The firmware strings of the diagnoses, written into a module that ships.

A diagnosis is a contributor's file. What it calls a firmware string becomes
a line of Python in the wheel, so it is written as a literal and never pasted.
"""

from __future__ import annotations

import json
from pathlib import Path
import sys

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts" / "generate"))

import generate_seen_firmware  # noqa: E402


def _module(tmp_path: Path, *values: str) -> dict[str, object]:
    for index, value in enumerate(values):
        (tmp_path / f"{index}.json").write_text(
            json.dumps({"readings": {"values": {"sungrow_version_1": value}}}),
            encoding="utf-8",
        )
    scope: dict[str, object] = {}
    exec(generate_seen_firmware.render(tmp_path), scope)
    return scope


def test_a_string_with_a_quote_stays_a_string(tmp_path: Path) -> None:
    hostile = 'A", "B'
    scope = _module(tmp_path, hostile, "back\\slash", "SAPPHIRE-H_B001.V000.P005")

    assert scope["SEEN_FIRMWARE"] == {
        hostile,
        "back\\slash",
        "SAPPHIRE-H_B001.V000.P005",
    }


def test_what_is_not_printable_ascii_is_no_firmware_string(tmp_path: Path) -> None:
    scope = _module(tmp_path, "P005\nimport os", "P00\u00e9", "P006\0tail")

    assert scope["SEEN_FIRMWARE"] == {"P006"}
