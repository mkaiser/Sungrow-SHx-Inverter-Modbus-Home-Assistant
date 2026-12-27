"""The diagnostics file has to answer the questions bug reports actually ask.

Nearly every report on this project starts with the same round trip: which
model, what is connected, which registers answer, and why is sensor X missing.
The integration knows all of that, so these tests pin that it says so — and
that it does not say the serial number or the host, because the file exists to
be pasted into a public issue.
"""

from __future__ import annotations

from datetime import UTC, datetime
import json
from unittest.mock import AsyncMock, patch

from modbus_connection import ModbusConnectionError
from modbus_connection.mock import MockModbusUnit
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus.const import (
    CONF_ENTITY_IDS,
    CONF_REGISTER_DUMP,
    CONF_UNIT_ID,
    CONF_WALLBOX_MANAGED_BY,
    DOMAIN,
    ENTITY_IDS_NEW,
)
from custom_components.sungrow_modbus.diagnostics import (
    NO_BLOCK_READ_TEST,
    async_get_config_entry_diagnostics,
)
from homeassistant.components.diagnostics import REDACTED
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant

from .conftest import SERIAL
from .wallbox_helpers import WALLBOX_SERIAL, setup_wallbox_entry as _setup_wallbox

ENTRY_DATA = {
    CONF_HOST: "192.168.1.50",
    CONF_PORT: 5020,
    CONF_UNIT_ID: 1,
    CONF_ENTITY_IDS: ENTITY_IDS_NEW,
}


async def _setup(
    hass: HomeAssistant, unit: MockModbusUnit, options: dict | None = None
) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        data=ENTRY_DATA,
        options=options or {},
        unique_id=SERIAL,
        title="SH10RT",
    )
    entry.add_to_hass(hass)
    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit",
        return_value=unit,
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    return entry


async def test_it_identifies_the_hardware(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    entry = await _setup(hass, sungrow_unit)
    report = await async_get_config_entry_diagnostics(hass, entry)

    assert report["device"]["model"] == "SH10RT"
    # The raw code as well as the name: a code this library does not know is
    # the whole point of some reports.
    assert report["device"]["device_type_code"] == "0x0E03"
    assert report["device"]["output_type"] == "three phase 3P4L"
    assert report["device"]["firmware"]["arm"].startswith("SAPPHIRE")


async def test_an_entry_that_never_set_up_still_downloads(hass: HomeAssistant) -> None:
    """An entry in setup retry has no runtime data; the download says why (#813)."""
    entry = MockConfigEntry(
        domain=DOMAIN, data=ENTRY_DATA, unique_id=SERIAL, title="SH10RT"
    )
    entry.add_to_hass(hass)

    report = await async_get_config_entry_diagnostics(hass, entry)

    assert report["state"] == "not_loaded"
    assert report["entry"][CONF_HOST] == REDACTED
    assert report["entry"][CONF_PORT] == 5020
    assert SERIAL not in str(report)


async def test_a_setup_error_is_downloaded_without_where_the_inverter_is(
    hass: HomeAssistant,
) -> None:
    """The reason is a link error's text, and that names host and port."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={**ENTRY_DATA, CONF_HOST: "inverter.example.lan"},
        unique_id=SERIAL,
        state=ConfigEntryState.SETUP_RETRY,
        reason="Could not reach SH10RT: inverter.example.lan:5020, then 192.0.2.5:502",
    )
    entry.add_to_hass(hass)

    report = await async_get_config_entry_diagnostics(hass, entry)

    assert report["reason"].startswith("Could not reach SH10RT: <host>:5020")
    assert "192.0.2.5" not in str(report)
    assert "example.lan" not in str(report)


async def test_the_serial_and_host_are_redacted(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """The file is written to be pasted into a public issue."""
    entry = await _setup(hass, sungrow_unit)
    report = await async_get_config_entry_diagnostics(hass, entry)

    assert report["device"]["serial_number"] != SERIAL
    assert report["entry"][CONF_HOST] != "192.168.1.50"
    # Redacting must not hide what is being diagnosed.
    assert report["entry"][CONF_PORT] == 5020
    assert report["entry"][CONF_UNIT_ID] == 1

    # And nowhere else in the document either: the serial not at all, the
    # address once, as the LAN address the diagnosis document carries.
    assert SERIAL not in str(report)
    assert report["diagnosis"]["lan_address"] == "192.168.1.50"
    assert str(report).count("192.168.1.50") == 1


async def test_it_says_why_an_entity_does_not_exist(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """The most common report on this project, answered in the file itself."""
    entry = await _setup(hass, sungrow_unit)
    report = await async_get_config_entry_diagnostics(hass, entry)

    not_created = report["entities"]["not_created"]
    assert {"mppt3_voltage", "mppt3_power"} <= set(not_created["requires mppt3"])
    assert report["entities"]["created"] > 100


async def test_it_shows_how_each_capability_was_decided(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """Not just the result: the sources, so a wrong table shows as a conflict."""
    entry = await _setup(hass, sungrow_unit)
    capabilities = (await async_get_config_entry_diagnostics(hass, entry))[
        "capabilities"
    ]

    assert "three_phase" in capabilities["resolved"]
    assert "mppt3" in capabilities["absent_for_this_model"]
    # An SH10RT's table and its registers agree, so there is nothing to report.
    assert capabilities["table_contradicted_by_device"] == []


async def test_it_separates_unavailable_registers_from_failed_blocks(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """A 0xFFFF sentinel and a block that did not answer are different faults."""
    entry = await _setup(hass, sungrow_unit)
    report = await async_get_config_entry_diagnostics(hass, entry)

    assert "mppt3_voltage" in report["readings"]["reported_unavailable"]
    assert report["readings"]["values"]["total_dc_power"] is not None

    polling = report["polling"]
    assert polling["healthy"] == polling["of"] > 0
    assert polling["problems"] == []
    assert polling["interval_seconds"]["fast"] == 10


async def test_poll_health_lists_only_what_did_not_answer(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """A healthy component is a count; one that failed keeps its whole row.

    The components of one tier share a coordinator, so a failed poll is every
    component of that tier.
    """
    entry = await _setup(hass, sungrow_unit)
    coordinators = entry.runtime_data.coordinators
    failed = coordinators["fast_input"]
    failed.last_update_success = False
    tier = sorted(name for name, c in coordinators.items() if c is failed)

    polling = (await async_get_config_entry_diagnostics(hass, entry))["polling"]

    assert polling["healthy"] == polling["of"] - len(tier)
    assert [row["component"] for row in polling["problems"]] == tier
    assert all(row["last_poll_succeeded"] is False for row in polling["problems"])


async def test_the_register_dump_is_off_unless_asked_for(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """It costs a second full read of the map, so it is opt-in."""
    entry = await _setup(hass, sungrow_unit)
    assert "register_dump" not in await async_get_config_entry_diagnostics(hass, entry)


async def test_the_register_dump_is_included_when_enabled(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    entry = await _setup(hass, sungrow_unit, options={CONF_REGISTER_DUMP: True})
    report = await async_get_config_entry_diagnostics(hass, entry)

    dump = report["register_dump"]
    # Every component, keyed by address space then address, as the register
    # document is. Addresses are strings so the file survives a JSON round
    # trip unchanged.
    assert {"fast_input", "energy_input", "identity"} <= set(dump)
    assert "13002" in dump["energy_input"]["input"]  # total_pv_generation
    assert dump["fast_input"]["input"]["5014"] == 0xFFFF  # MPPT3, absent

    # The serial number's registers are dropped: a dump is words, not
    # strings, so redacting keys never reaches it.
    assert not any(
        str(address) in space
        for component in dump.values()
        for space in component.values()
        if isinstance(space, dict)
        for address in range(4989, 4999)
    )


async def test_the_block_read_test_is_carried_from_the_last_diagnosis(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """The download hands on the diagnosis's measurement rather than running one.

    The test reads every block several times -- minutes through a dongle --
    and a download is something somebody waits on.
    """
    entry = await _setup(hass, sungrow_unit)
    report = await async_get_config_entry_diagnostics(hass, entry)
    assert report["block_read_test"] == NO_BLOCK_READ_TEST

    measured = {"rounds": 3, "blocks": []}
    entry.runtime_data.diagnosis._set(
        document={"block_read_test": measured},
        finished=datetime(2026, 10, 17, 12, 0, tzinfo=UTC),
    )
    report = await async_get_config_entry_diagnostics(hass, entry)

    assert report["block_read_test"] == {
        "measured_at": "2026-10-17T12:00:00+00:00",
        **measured,
    }


async def test_the_capability_test_is_carried_into_the_diagnosis(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """The download is the link that never lapses, so it holds part B too.

    The notification says Download diagnostics carries the same document. A
    download only reads, so the last run's capability test has to be carried,
    or that promise fails for the run that is hardest to repeat.
    """
    entry = await _setup(hass, sungrow_unit)
    report = await async_get_config_entry_diagnostics(hass, entry)
    assert "capability_test" not in report["diagnosis"]

    # The kept runs, folded, as a run or the setup's load leaves them.
    block = {"verdict": "pass", "controls": []}
    entry.runtime_data.diagnosis._folded = block
    report = await async_get_config_entry_diagnostics(hass, entry)

    assert report["diagnosis"]["capability_test"] == block


async def test_a_wallbox_entry_reads_its_diagnosis_for_the_download(
    hass: HomeAssistant,
) -> None:
    """A wallbox entry's download reads the wallbox, with no run before it.

    Its entry has *Diagnosis: start*, a capability test of its own and a
    notification that says to use Download diagnostics once the run's own link
    has lapsed (`wallbox_diagnosis.WallboxDiagnosisRunner`). The run's document
    is held in memory, so a report that only served that one carried nothing
    at all after a restart -- and an upgrade is a restart. The inverter's
    download builds its document; this one does too.
    """
    entry = await _setup_wallbox(hass)
    report = await async_get_config_entry_diagnostics(hass, entry)

    # Nothing has run, and the download still holds the wallbox's own document.
    assert report["diagnosis"]["document"] == "wallbox"
    assert report["diagnosis"]["wallbox"]["readings"]
    assert report["device"]["serial_number"] != WALLBOX_SERIAL
    assert WALLBOX_SERIAL not in json.dumps(report)


async def test_a_wallbox_that_gives_only_its_serial_is_no_reading(
    hass: HomeAssistant,
) -> None:
    """One masked word is not a document: the download says the read failed.

    Seen once: a wallbox answered its serial's first word and then nothing,
    and the download looked whole. What needs no read still comes along, and
    the entry's own polling is held off while the read runs.
    """
    entry = await _setup_wallbox(hass)
    runtime = entry.runtime_data
    held: list[bool] = []

    async def lost(space: str, address: int, count: int) -> list[int]:
        held.append(runtime.polling_paused)
        if (space, address, count) == ("input", 21200, 1):
            return [0x4131]
        raise ModbusConnectionError("the link was lost")

    with (
        patch.object(runtime.wallbox.device, "async_read_words", lost),
        patch("sungrow_modbus.dump.asyncio.sleep", AsyncMock()),
    ):
        report = await async_get_config_entry_diagnostics(hass, entry)

    document = report["diagnosis"]
    assert document["error"].startswith("NoLink: the wallbox gave no reading")
    assert "wallbox" not in document
    assert document["network_names"]
    assert held and all(held)
    assert not runtime.polling_paused


async def test_the_managing_inverters_serial_is_redacted(hass: HomeAssistant) -> None:
    """The wallbox's *managed by* option holds an inverter's serial."""
    entry = await _setup_wallbox(hass)
    hass.config_entries.async_update_entry(
        entry, options={CONF_WALLBOX_MANAGED_BY: SERIAL}
    )
    await hass.async_block_till_done()
    report = await async_get_config_entry_diagnostics(hass, entry)

    assert report["entry"]["options"][CONF_WALLBOX_MANAGED_BY] == REDACTED
    assert SERIAL not in json.dumps(report)


async def test_a_wallbox_run_in_flight_keeps_the_download_off_the_wire(
    hass: HomeAssistant,
) -> None:
    """While a run is writing to the wallbox, the download serves what it left.

    A run holds the entry's polling off and watches what a car does; a read
    from a download in the middle of it is not worth the risk, and the
    document the run has already left says the same things.
    """
    entry = await _setup_wallbox(hass)
    document = {"document": "wallbox", "readings": {"values": {"model": "AC22E-01"}}}
    entry.runtime_data.diagnosis._set(
        document=document,
        running=True,
        finished=datetime(2026, 11, 18, 9, 0, tzinfo=UTC),
    )

    report = await async_get_config_entry_diagnostics(hass, entry)

    assert report["diagnosis"] == document
