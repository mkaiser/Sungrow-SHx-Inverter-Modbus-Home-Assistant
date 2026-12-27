"""A serial is masked wherever a device spells it, not only where it is documented.

Each package masks the block its serial is documented at. A recording has
also blanked any run of words that spells a known serial, in either byte
order; a one-shot document did not, and neither did a meter's or a wallbox's
section (T-282 (One-shot serial word mask)). No reading has shown a device
repeating its serial elsewhere: this is for the one that does.
"""

from __future__ import annotations

import json
from typing import Any

from sungrow_modbus.diagnosis_document import assemble_document
from sungrow_modbus.document_sections import meter_from_dump, wallbox_from_dump
from sungrow_modbus.dump import DUMP_MASKED, METER_MASKED
from sungrow_modbus.wallbox import SERIAL_COUNT, SERIAL_SPACE, SERIAL_START

SERIAL = "A123456789"
OTHER = "A987654321"


def _words(text: str, count: int, *, low_first: bool = False) -> list[int]:
    data = text.encode("ascii").ljust(count * 2, b"\0")
    order = "little" if low_first else "big"
    return [int.from_bytes(data[i : i + 2], order) for i in range(0, count * 2, 2)]


def _spelled(text: str, start: int, **how: Any) -> dict[str, int]:
    words = _words(text, (len(text) + 1) // 2, **how)
    return {str(start + offset): word for offset, word in enumerate(words)}


def _assembled(dump: dict[str, Any], readings: dict[str, Any]) -> dict[str, Any]:
    return assemble_document(
        command_line="test",
        read_at="2026-12-28T00:00:00Z",
        user_inputs={"reporter": "anonymous"},
        host="192.168.1.50",
        device_type_code="0x0E03",
        output_type=1,
        serial=SERIAL,
        firmware={},
        connection={"verdict": "direct"},
        readings=readings,
        capability_probes={},
        register_dump=dump,
    )


def test_a_one_shot_document_blanks_the_serial_outside_its_block() -> None:
    _space, start, count = DUMP_MASKED[0]
    documented = {str(start + i): word for i, word in enumerate(_words(SERIAL, count))}
    dump = {
        "input": {**documented, **_spelled(SERIAL, 6000), "6100": 7},
        "holding": _spelled(SERIAL, 13500, low_first=True),
    }

    document = _assembled(dump, {"values": {}})

    kept = document["register_dump"]
    assert all(kept["input"][address] is None for address in _spelled(SERIAL, 6000))
    assert set(kept["holding"].values()) == {None}
    assert kept["input"]["6100"] == 7
    assert SERIAL not in json.dumps(document)


def test_a_one_shot_document_drops_a_reading_that_holds_the_serial() -> None:
    """Whatever the field is called: a name the owner typed, an unknown text."""
    readings = {
        "values": {"device_name": f"roof {SERIAL}", "load_power": 800},
        "components_that_did_not_answer": [],
    }

    document = _assembled({}, readings)

    assert document["readings"] == {
        "values": {"load_power": 800},
        "components_that_did_not_answer": [],
    }


def test_a_meter_s_serial_is_blanked_outside_its_block() -> None:
    _space, start, count = METER_MASKED[0]
    documented = {str(start + i): word for i, word in enumerate(_words(OTHER, count))}
    dump = {"input": {**documented, **_spelled(OTHER, 4200), "4300": 3}}

    section = meter_from_dump(3, dump)

    kept = section["register_dump"]["input"]  # type: ignore[index]
    assert all(kept[address] is None for address in _spelled(OTHER, 4200))
    assert kept["4300"] == 3
    assert OTHER not in json.dumps(section)


def test_a_wallbox_s_serial_is_blanked_outside_its_block() -> None:
    documented = {
        str(SERIAL_START + i): word
        for i, word in enumerate(_words(OTHER, SERIAL_COUNT))
    }
    dump = {SERIAL_SPACE: {**documented, **_spelled(OTHER, 21900), "21950": 5}}

    section = wallbox_from_dump(3, dump)

    kept = section["register_dump"][SERIAL_SPACE]  # type: ignore[index]
    assert all(kept[address] is None for address in _spelled(OTHER, 21900))
    assert kept["21950"] == 5
    assert OTHER not in json.dumps(section)
