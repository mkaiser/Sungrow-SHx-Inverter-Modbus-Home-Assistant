"""The compatibility page's row agrees with its document's name.

A Sungrow pack answers at unit 200 on the inverter's own port and at unit 2
through a WiNet-S, and a Home Assistant document reads it in its
`battery_pack` section. The filename names the pack from that evidence
(`document_label.battery_word`), so the *Sungrow battery* column takes
the same evidence, not the unit 200 probe alone.
"""

from __future__ import annotations

from pathlib import Path
import sys

import pytest

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts" / "generate"))

import generate_compatibility  # noqa: E402 -- after the path it lives on


def _cell(document: dict, column: str, monkeypatch: pytest.MonkeyPatch) -> str:
    """Render the page for one document and return one cell of its row."""
    monkeypatch.setattr(generate_compatibility, "_reports", lambda: [("row", document)])
    monkeypatch.setattr(generate_compatibility, "_sg_reports", list)
    lines = generate_compatibility.render().splitlines()
    header = next(line for line in lines if line.startswith("| Setup |"))
    row = next(line for line in lines if line.startswith("| `row` |"))
    cells = [cell.strip() for cell in row.split("|")]
    return cells[[cell.strip() for cell in header.split("|")].index(column)]


def _document(**overrides: object) -> dict:
    document: dict = {
        "device": {"device_type_code": "0x0E03"},
        "user_inputs": {"transport": "winet_lan"},
        "firmware": {"inverter": "SAPPHIRE-H_B001.V000.P023"},
        "capability_probes": {
            "unit 200 SBR battery module block": {"state": "unavailable"},
        },
    }
    document.update(overrides)
    return document


def test_a_pack_read_at_unit_2_through_a_dongle_is_a_sungrow_battery(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    document = _document(battery_pack={"unit": 2})
    assert _cell(document, "Sungrow battery", monkeypatch) == "yes"


def test_no_pack_anywhere_keeps_the_probes_answer(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    assert _cell(_document(), "Sungrow battery", monkeypatch) == "no"


def test_an_sg_block_of_nothing_but_the_unavailable_value_is_not_zeros() -> None:
    """Every word answered, none of them a reading: the document lists no value."""
    _, component, prefix = generate_compatibility.SG_COLUMNS[0]
    block = generate_compatibility.SG_COMPONENTS[component]
    words = {
        str(field.address + offset): 0xFFFF
        for name, field in block.declared_fields.items()
        if name.startswith(prefix)
        for offset in range(field.count)
    }
    document = {
        "string_inverter": {
            "register_dump": {block.register_space: words},
            "readings": {},
        }
    }

    assert words
    assert generate_compatibility._sg_mark(document, component, prefix) == "no"
