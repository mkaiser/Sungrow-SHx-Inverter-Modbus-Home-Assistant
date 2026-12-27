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

from document_route import Route, route_of  # noqa: E402 -- after the path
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


# -- the transport: measured first (T-306 (Measured transport first)) ---------------

REFUSED_6100 = "through a communication module (6100 was refused)"
DIRECT = "direct to the inverter (6100 answered)"


def _reached(said: str, verdict: str) -> dict:
    return {
        "user_inputs": {"transport": said},
        "connection": {"verdict": verdict},
    }


@pytest.mark.parametrize(
    ("said", "verdict", "route"),
    [
        # The owner adds what no register says, where the wire agrees.
        ("winet_wlan", REFUSED_6100, Route("module", "winet_wlan", "")),
        ("rs485", DIRECT, Route("direct", "rs485", "")),
        # Or where it concluded nothing.
        ("winet_lan", "not determined", Route("module", "winet_lan", "")),
        # Contradicted, the wire stands and the answer is kept as that.
        ("direct_lan", REFUSED_6100, Route("module", "", "direct_lan")),
        ("winet", DIRECT, Route("direct", "", "winet")),
        # Unsure and unsaid outrank nothing.
        ("unsure", REFUSED_6100, Route("module", "", "")),
        ("", DIRECT, Route("direct", "", "")),
        ("", "", Route(None, "", "")),
    ],
)
def test_the_measurement_decides_and_the_owner_adds(
    said: str, verdict: str, route: Route
) -> None:
    assert route_of(_reached(said, verdict)) == route


def test_an_answer_from_before_schema_5_is_read_where_it_was_kept() -> None:
    document = {"connection": {"verdict": REFUSED_6100, "reported_by_hand": "winet"}}
    assert route_of(document) == Route("module", "winet", "")


def test_a_dongle_called_direct_keeps_its_dongle_mark(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """6100 refused while the owner said direct: its zeros are a dongle's.

    The mark came from the cell's words, so "direct LAN port (reported)" took
    it off, and a tracker the inverter does not have read "yes".
    """
    document = _document(
        user_inputs={"transport": "direct_lan"},
        connection={"verdict": REFUSED_6100},
        capability_probes={"MPPT3 voltage": {"state": "present", "values": [0]}},
    )
    assert _cell(document, "Connection", monkeypatch) == (
        "direct LAN port (reported); measured: WiNet-S / Logger"
    )
    assert _cell(document, "MPPT3", monkeypatch).startswith(
        generate_compatibility.UNTRUSTWORTHY
    )


def test_a_cable_called_direct_is_believed(monkeypatch: pytest.MonkeyPatch) -> None:
    document = _document(
        user_inputs={"transport": "direct_lan"},
        connection={"verdict": DIRECT},
        capability_probes={"MPPT3 voltage": {"state": "present", "values": [0]}},
    )
    assert _cell(document, "Connection", monkeypatch) == "direct LAN port (reported)"
    assert _cell(document, "MPPT3", monkeypatch) == "yes"


def test_a_contradicted_reading_is_compared_as_what_it_measured() -> None:
    """Pooled with cable readings, its zeros would be a firmware difference."""
    document = _document(
        user_inputs={"transport": "direct_lan"}, connection={"verdict": REFUSED_6100}
    )
    assert generate_compatibility._comparable(document)[1] == "module (measured)"
