"""The iHomeManager: its map, the text it must not publish, and its diagnosis.

No iHomeManager has been read here, so the fixtures are Sungrow's own
document -- the type code, the protocol number and the version example of
*Communication Protocol of iHomeManager* V1.0.2 -- and the words evcc's users
read off theirs (`.wiki/raw/cross-reference-evcc.md`), typed here by hand,
not taken from the map under test.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch

from modbus_connection import (
    ClientClosedError,
    IllegalDataAddressError,
    ModbusConnectionError,
    ModbusTimeoutError,
)
from modbus_connection.mock import MockModbusConnection
import pytest

from sungrow_modbus import ihomemanager
from sungrow_modbus.dump import IHOMEMANAGER_BANDS, block_count

DIAGNOSIS = (
    Path(__file__).resolve().parents[1] / "device-diagnosis" / "scripts" / "python"
)
sys.path.insert(0, str(DIAGNOSIS))

import diagnosis_finding  # noqa: E402
import diagnosis_replay  # noqa: E402
import ihomemanager_direct  # noqa: E402
import probe  # noqa: E402
import probe_asking  # noqa: E402

from .corpus import IHOMEMANAGER_DOCUMENTS  # noqa: E402

#: The placeholder serial, as two-character words, planted in a gap.
SERIAL_WORDS = [0x4131, 0x3233, 0x3435, 0x3637, 0x3839]


def _words(text: str) -> list[int]:
    raw = text.encode("ascii")
    raw += b"\x00" * (len(raw) % 2)
    return [int.from_bytes(raw[i : i + 2], "big") for i in range(0, len(raw), 2)]


def _device() -> dict[str, dict[int, int]]:
    """Return an iHomeManager as V1.0.2 describes one, by protocol address."""
    inputs = {
        7999: 0x072A,  # 8000, the type code
        8000: 0x3000,  # 8001-8002: "AW0", low word first, as a unit sends it
        8001: 0x4157,
        8002: 0x0200,  # 8003-8004: V1.0.2, sent as 0x02000100
        8003: 0x0100,
        8004: 2,  # 8005, two devices connected
        8005: 0,
        8162: 953,  # 8163, battery level 95.3 %
        8160: 0xFFFF,  # 8161-8162, battery power -0.01 kW, low word first
        8161: 0xFFFF,
        8151: 0xFFFF,  # 8152: unavailable
        8553: 1,  # 8554, three phase four wire
    }
    for offset, word in enumerate(_words("IHM_V1.2.3")):
        inputs[8317 + offset] = word
    for offset, word in enumerate(SERIAL_WORDS):
        inputs[8400 + offset] = word
    holding = {8023: 4, 8024: 0xCC}  # 8024 VPP, 8025 stop
    return {"input": inputs, "holding": holding}


def _dump(device: dict[str, dict[int, int]]) -> dict[str, dict[str, int]]:
    """Return what the bands would read: every address, 0 where nothing is set."""
    out: dict[str, dict[str, int]] = {"input": {}, "holding": {}}
    for space, start, count, _why in IHOMEMANAGER_BANDS:
        for address in range(start, start + count):
            out[space][str(address)] = device[space].get(address, 0)
    return out


def test_the_identity_decodes_as_the_document_says() -> None:
    masked, _records = ihomemanager.masked_text(_dump(_device()))
    readings = ihomemanager.readings(masked)

    assert readings["device_type_code"]["value"] == "0x072A"
    assert readings["protocol_number"]["value"] == "AW0"
    assert readings["protocol_version"]["value"] == "V1.0.2"
    assert readings["connected_devices"]["value"] == 2
    assert readings["battery_level"]["value"] == pytest.approx(95.3)
    assert readings["battery_power"]["value"] == pytest.approx(-0.01)
    assert readings["output_type"]["means"] == "three phase, four wire"
    assert readings["ems_mode"]["means"] == "VPP"
    assert readings["charge_command"]["means"] == "stop"
    assert readings["application_software_version"]["value"] == "IHM_V1.2.3"
    assert readings["protocol_version"]["held"] == "spec V1.0.2"
    assert readings["charger_power"]["held"] == "field"


@pytest.mark.parametrize(("word", "means"), [(0x55, "off"), (0xAA, "on")])
def test_feed_in_limitation_decodes_as_a_unit_answers(word, means) -> None:
    """As in evcc #33775: 0x55 with the limitation off, 0xAA cutting feed-in."""
    device = _device()
    device["holding"][8027] = word  # 8028
    readings = ihomemanager.readings(ihomemanager.masked_text(_dump(device))[0])

    assert readings["feed_in_limitation"]["means"] == means


def test_phase_voltages_decode_from_the_block_a_unit_answered() -> None:
    """As in evcc #34169: 0, 2247, 0, 2244, 0, 2252 at registers 4357-4362."""
    device = _device()
    for offset, word in enumerate([0, 2247, 0, 2244, 0, 2252]):
        device["input"][4356 + offset] = word
    readings = ihomemanager.readings(ihomemanager.masked_text(_dump(device))[0])

    assert readings["phase_a_voltage"]["value"] == pytest.approx(224.7)
    assert readings["phase_b_voltage"]["value"] == pytest.approx(224.4)
    assert readings["phase_c_voltage"]["value"] == pytest.approx(225.2)
    assert readings["phase_a_voltage"]["register"] == 4358
    assert readings["phase_a_voltage"]["held"] == "field"


def test_an_unavailable_or_missing_field_is_absent_not_zero() -> None:
    dump = _dump(_device())
    dump["input"]["8175"] = None  # 8176, grid import, half missing
    readings = ihomemanager.readings(ihomemanager.masked_text(dump)[0])

    assert "min_battery_charge_power" not in readings
    assert "grid_import_energy" not in readings


@pytest.mark.parametrize("word", [0x7FFF, 0xFFFF])
def test_an_active_power_limit_never_set_is_absent(word) -> None:
    """Register 8052 reads 0x7FFF on every unit read so far, not 3276.7 %."""
    assert "active_power_limit_ratio" not in ihomemanager.readings(
        {"holding": {"8051": word}}
    )


def test_text_in_a_gap_is_masked_and_only_its_stand_in_published() -> None:
    masked, records = ihomemanager.masked_text(_dump(_device()))

    assert [masked["input"][str(8400 + i)] for i in range(5)] == [None] * 5
    assert records == [
        {
            "space": "input",
            "register": 8401,
            "count": 5,
            "stand_in": records[0]["stand_in"],
        }
    ]
    assert records[0]["stand_in"].startswith("anon-")
    assert "A123456789" not in json.dumps([masked, records])


def test_the_documented_strings_are_not_masked() -> None:
    """They are fields, and their text is the reading."""
    masked, records = ihomemanager.masked_text(_dump(_device()))

    assert all(record["register"] not in (8001, 8318) for record in records)
    assert masked["input"]["8317"] is not None


@pytest.mark.parametrize(
    "words",
    [
        [0x4131, 0x3233],  # two words: shorter than any serial
        [0x2020, 0x2D2D, 0x2020],  # printable, but no letters or digits
        [0x0905, 0x1234, 0x0001],  # numbers
    ],
)
def test_what_is_not_text_is_published(words) -> None:
    dump = _dump({"input": {}, "holding": {}})
    for offset, word in enumerate(words):
        dump["input"][str(8400 + offset)] = word
    masked, records = ihomemanager.masked_text(dump)

    assert records == []
    assert [masked["input"][str(8400 + i)] for i in range(len(words))] == words


def test_every_documented_field_is_inside_a_band() -> None:
    covered = {
        (space, address)
        for space, start, count, _why in IHOMEMANAGER_BANDS
        for address in range(start, start + count)
    }
    for component in ihomemanager.COMPONENTS.values():
        for name, field in component.declared_fields.items():
            for address in range(field.address, field.address + field.count):
                assert (component.register_space, address) in covered, name


def test_the_documented_bands_come_before_the_gaps() -> None:
    """A budget that runs out then costs exploration, never a field."""
    whys = [why for _space, _start, _count, why in IHOMEMANAGER_BANDS]
    first_gap = next(i for i, why in enumerate(whys) if why.startswith("undocumented"))
    assert all(why.startswith("undocumented") for why in whys[first_gap:])
    assert block_count(IHOMEMANAGER_BANDS[:first_gap]) == first_gap


def test_every_field_has_a_source() -> None:
    for component in ihomemanager.COMPONENTS.values():
        for name in component.declared_fields:
            assert ihomemanager.CONFIDENCE[name.removesuffix("_raw")]


def _connection(
    device: dict[str, dict[int, int]] | None,
    others: dict[int, type[Exception] | None] | None = None,
    held_after: type[Exception] | None = None,
):
    """Return a stand-in for `ModbusConnection` with one unit at 247.

    Addresses the device does not hold are refused with 0x02, as the
    document says an unavailable register is. The diagnosis reads on port
    503. Every later connection is a second one: to a port in `others` it
    raises that port's exception, or answers where it is None (by default
    each is refused), and once one was opened the first connection raises
    `held_after` when asked again, or answers where it is None.
    """
    second = dict.fromkeys((502, 503, 504), ModbusConnectionError)
    second |= others or {}
    opened: list[int] = []

    class Unit:
        def __init__(self) -> None:
            self.mock = MockModbusConnection().for_unit(247)
            self.mock.input = dict(device["input"]) if device else {}
            self.mock.holding = dict(device["holding"]) if device else {}

        async def _read(self, table, address, count):
            if device is None:
                raise ModbusTimeoutError("Response timeout")
            if len(opened) > 1 and held_after is not None:
                raise held_after("pushed out")
            if any(a not in table for a in range(address, address + count)):
                raise IllegalDataAddressError(message="illegal data address")
            return [table[a] for a in range(address, address + count)]

        async def read_input_registers(self, address, count):
            return await self._read(self.mock.input, address, count)

        async def read_holding_registers(self, address, count):
            return await self._read(self.mock.holding, address, count)

    class Second:
        def __init__(self, error: type[Exception] | None) -> None:
            self.error = error

        async def read_input_registers(self, address, count):
            if self.error is not None:
                raise self.error("second connection")
            return [0x072A] * count

    class Connection:
        def __init__(self, params, timeout):
            if not opened:
                assert params.port == 503
                self.unit = Unit()
            else:
                self.unit = Second(second[params.port])
            opened.append(params.port)

        def for_unit(self, unit_id):
            assert unit_id == 247
            return self.unit

        async def close(self):
            pass

    Connection.opened = opened
    return Connection


def _documented_device() -> dict[str, dict[int, int]]:
    """`_device`, answering every documented address and refusing the gaps."""
    device = _device()
    for space, start, count, why in IHOMEMANAGER_BANDS:
        if why.startswith("undocumented"):
            continue
        for address in range(start, start + count):
            device[space].setdefault(address, 0)
    return device


async def _diagnosis(tmp_path, device, connection=None):
    found = ihomemanager_direct.Found("192.0.2.40", 503, "iHomeManager")
    answers = SimpleNamespace(timeout=1, reporter="tester", comment="")
    with (
        patch.object(
            ihomemanager_direct, "ModbusConnection", connection or _connection(device)
        ),
        patch("sungrow_modbus.dump.asyncio.sleep", _no_sleep),
    ):
        return await ihomemanager_direct.async_diagnosis(
            found, answers, tmp_path, lambda _text: None, address_tail="000.040"
        )


async def _no_sleep(_seconds):
    return None


async def test_a_diagnosis_writes_an_ihomemanager_document(tmp_path) -> None:
    reading = await _diagnosis(tmp_path, _documented_device())

    assert reading.code == 0
    document = reading.document
    assert document["document"] == "ihomemanager"
    assert "device" not in document
    section = document["ihomemanager"]
    assert section["unit"] == 247
    assert section["port"] == 503
    assert section["readings"]["protocol_version"]["value"] == "V1.0.2"
    assert reading.written.name == "ihomemanager-ihm-v1-2-3-tester-port503.json"
    assert json.loads(reading.written.read_text()) == document


async def test_each_port_is_asked_on_a_second_connection(tmp_path) -> None:
    """T-244 (iHomeManager connections per port): the one-connection rule measured."""
    connection = _connection(
        _documented_device(),
        others={502: None, 503: ClientClosedError, 504: ModbusTimeoutError},
    )
    reading = await _diagnosis(tmp_path, None, connection)

    assert reading.document["connection"]["second_connection"] == {
        "held": 503,
        "ports": {"502": "answered", "503": "refused", "504": "no answer"},
        "held_after": "answered",
    }
    assert connection.opened == [503, 502, 503, 504]


async def test_a_second_client_that_pushes_the_first_out_is_recorded(tmp_path) -> None:
    connection = _connection(
        _documented_device(), others={503: None}, held_after=ModbusConnectionError
    )
    reading = await _diagnosis(tmp_path, None, connection)

    second = reading.document["connection"]["second_connection"]
    assert second["ports"]["503"] == "answered"
    assert second["held_after"] == "refused"


async def test_a_logger_is_not_asked_a_second_time(tmp_path) -> None:
    connection = _connection(_documented_device())
    found = ihomemanager_direct.Found("192.0.2.40", 503, "Logger", kind="logger")
    answers = SimpleNamespace(timeout=1, reporter="tester", comment="")
    with (
        patch.object(ihomemanager_direct, "ModbusConnection", connection),
        patch("sungrow_modbus.dump.asyncio.sleep", _no_sleep),
    ):
        reading = await ihomemanager_direct.async_diagnosis(
            found, answers, tmp_path, lambda _text: None, address_tail="000.040"
        )

    assert "second_connection" not in reading.document["connection"]
    assert connection.opened == [503]


async def test_a_refused_gap_is_recorded_as_asked_and_not_answered(tmp_path) -> None:
    reading = await _diagnosis(tmp_path, _documented_device())

    dump = reading.document["ihomemanager"]["register_dump"]
    assert dump["input"]["8100"] is None  # 8101, undocumented and refused
    assert dump["input"]["7999"] == 0x072A


async def test_a_serial_in_a_gap_never_reaches_the_file(tmp_path) -> None:
    reading = await _diagnosis(tmp_path, _documented_device())

    text = reading.written.read_text()
    assert "A123456789" not in text
    words = reading.document["ihomemanager"]["register_dump"]["input"]
    assert [words[str(8400 + i)] for i in range(5)] == [None] * 5
    assert reading.document["ihomemanager"]["masked_text"][0]["register"] == 8401


async def test_an_ihomemanager_that_answers_nothing_writes_nothing(tmp_path) -> None:
    connection = _connection(None)
    reading = await _diagnosis(tmp_path, None, connection)

    assert connection.opened == [503]  # no second connection to a dead link

    assert reading.code == 1
    assert reading.written is None
    assert not list(tmp_path.iterdir())


async def test_a_second_reading_from_another_address_does_not_overwrite(
    tmp_path,
) -> None:
    first = await _diagnosis(tmp_path, _documented_device())
    data = json.loads(first.written.read_text())
    data["ip_address_last_two_octets"] = "000.041"
    first.written.write_text(json.dumps(data))

    second = await _diagnosis(tmp_path, _documented_device())

    assert second.written != first.written
    assert second.written.name.endswith("-000-040.json")


def test_past_the_numbered_names_a_reading_takes_its_time_not_the_last_name(
    tmp_path,
) -> None:
    """Every numbered name taken by another device: the time, never an overwrite."""
    other = json.dumps({"ip_address_last_two_octets": probe_asking.ADDRESS_HIDDEN})
    for stem in ("ihm", *(f"ihm-{number}" for number in range(2, 20))):
        (tmp_path / f"{stem}.json").write_text(other)

    path = ihomemanager_direct._destination(
        tmp_path, "ihm", probe_asking.ADDRESS_HIDDEN, "2026-01-01T00:00:00+00:00"
    )

    assert not path.exists()
    assert path.name == "ihm-2026-01-01T000000+0000.json"


async def test_the_diagnosis_reads_an_ihomemanager_instead_of_skipping_it() -> None:
    """Found by `identify`, it is collected for reading, not reported and dropped."""
    args = argparse.Namespace(host=["192.0.2.40"], port=503, unit=None)
    who = SimpleNamespace(
        kind="ihomemanager", model="iHomeManager", unit=247, error=None
    )

    async def identify(host, port):
        return who

    async def no_wallbox(host):
        return None

    with (
        patch.object(probe, "identify", identify),
        patch.object(probe, "described", lambda _who: "an iHomeManager"),
        patch.object(diagnosis_finding.wallbox_direct, "async_identify", no_wallbox),
    ):
        inverters = await diagnosis_finding._find(args, lambda *_a: None)

    assert inverters == []
    assert [
        ihomemanager_direct.Found("192.0.2.40", 503, "iHomeManager")
    ] == diagnosis_finding._MANAGERS


@pytest.mark.parametrize("path", IHOMEMANAGER_DOCUMENTS, ids=lambda p: p.stem)
def test_a_committed_document_derives_its_name_and_hides_its_text(path) -> None:
    """Held to every committed reading, once there is one.

    Its name is rebuilt from its contents, allowing the address-tail or
    number suffix a second reading takes; and masking what it publishes
    again finds nothing, so no text survived in a gap.
    """
    document = json.loads(path.read_text(encoding="utf-8"))
    label = ihomemanager.label_for(document)
    assert path.stem == label or path.stem.startswith(f"{label}-")

    section = document["ihomemanager"]
    _again, records = ihomemanager.masked_text(section["register_dump"])
    assert records == []
    assert all(
        set(record) == {"space", "register", "count", "stand_in"}
        for record in section["masked_text"]
    )


async def test_a_unit_247_device_that_is_not_an_ihomemanager_is_not_read() -> None:
    """A Logger answers at unit 247 too; it is reported, not read as an iHM."""
    args = argparse.Namespace(host=["192.0.2.41"], port=502, unit=None)
    who = SimpleNamespace(
        kind="unit247",
        model="a device at unit 247",
        unit=247,
        device_type_code=0x0130,
        error=None,
    )
    said: list[str] = []

    async def identify(host, port):
        return who

    async def no_wallbox(host):
        return None

    with (
        patch.object(probe, "identify", identify),
        patch.object(probe, "described", lambda _who: "a device at unit 247"),
        patch.object(diagnosis_finding.wallbox_direct, "async_identify", no_wallbox),
    ):
        inverters = await diagnosis_finding._find(
            args, lambda text="": said.append(text)
        )

    assert inverters == []
    assert diagnosis_finding._MANAGERS == []
    assert any("0x0130" in line for line in said)


def test_the_replay_line_keeps_the_ihomemanagers_port() -> None:
    """It answers on 502, 503 or 504; a replay on 502 would ask the wrong one."""
    asked = argparse.Namespace(
        port=504, timeout=10.0, address="hidden", reporter="tester", comment=""
    )
    line = diagnosis_replay.replay_command(asked)
    assert "--port 504" in line
    assert "--timeout" not in line


SEED = (
    Path(__file__).resolve().parents[1]
    / "scripts"
    / "dev"
    / "simulator_ihomemanager.json"
)


def test_the_simulator_seed_decodes_as_an_ihomemanager() -> None:
    """The dev loop's iHomeManager, held to the map so neither drifts."""
    seed = json.loads(SEED.read_text(encoding="utf-8"))
    dump: dict[str, dict[str, int]] = {"input": {}, "holding": {}}
    for space in ("input", "holding"):
        for start, words in seed[space].items():
            for offset, word in enumerate(words):
                dump[space][str(int(start) + offset)] = word

    masked, records = ihomemanager.masked_text(dump)
    readings = ihomemanager.readings(masked)

    assert readings["device_type_code"]["value"] == "0x072A"
    assert readings["protocol_version"]["value"] == "V1.0.2"
    missing = {
        name.removesuffix("_raw")
        for component in ihomemanager.COMPONENTS.values()
        for name in component.declared_fields
    } - set(readings)
    assert not missing, f"the seed does not answer {sorted(missing)}"
    assert [record["register"] for record in records] == [8401]
