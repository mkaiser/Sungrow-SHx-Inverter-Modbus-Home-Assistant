"""A wallbox at its own address, found by the scan and set up as an entry.

Read over TLS at unit 248 and identified by **its own serial**: there is no
inverter beside it to borrow an identity from. Only the directly addressed
wallbox is looked for; the dongle's unit 3 stays the inverter entry's business.
"""

from __future__ import annotations

import json
from unittest.mock import patch

from modbus_connection import (
    IllegalDataAddressError,
    ModbusConnectionError,
    ModbusTimeoutError,
)
from modbus_connection.mock import MockModbusConnection, MockModbusUnit
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus import wallbox_capability_test as wbt
from custom_components.sungrow_modbus.const import (
    CONF_CAPABILITY_TEST_WALLBOX,
    CONF_NETWORK,
    CONF_REPORTER,
    CONF_WALLBOX_MAX_AMPS,
    DOMAIN,
    WALLBOX_TLS_PORT,
    WALLBOX_TLS_UNIT,
)
from custom_components.sungrow_modbus.links import wallbox_tls_params
from custom_components.sungrow_modbus.write_owner import async_test_owns_writes, holder
from homeassistant.components.modbus import async_get_unit
from homeassistant.config_entries import SOURCE_USER, ConfigEntryState
from homeassistant.const import CONF_HOST
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.util import dt as dt_util
from sungrow_modbus.wallbox import capability_test as wct

from .conftest import InstantClock
from .flow_helpers import finish_sweep
from .wallbox_helpers import (
    DATA,
    HOST,
    WALLBOX_SERIAL,
    WORDS,
    setup_wallbox_entry,
    tls_wallbox,
)


class _Unit:
    def __init__(self, unit: MockModbusUnit) -> None:
        self._unit = unit

    async def __aenter__(self) -> MockModbusUnit:
        return self._unit

    async def __aexit__(self, *args: object) -> None:
        return None


async def _scan(hass: HomeAssistant, wallbox_hosts: list[str]) -> dict:
    """Search with a sweep that finds `wallbox_hosts` on port 516 only."""

    async def sweep(network: str, *, port: int, **kwargs: object) -> list[str]:
        return wallbox_hosts if port == WALLBOX_TLS_PORT else []

    def temporary(hass, params, unit_id):
        if params.port != WALLBOX_TLS_PORT:
            raise ModbusConnectionError("not here")
        return _Unit(tls_wallbox())

    with (
        patch("custom_components.sungrow_modbus.config_flow_search.async_sweep", sweep),
        patch(
            "custom_components.sungrow_modbus.config_flow_probes.async_hostname",
            return_value=None,
        ),
        patch(
            "custom_components.sungrow_modbus.config_flow_probes.async_get_temporary_unit",
            side_effect=temporary,
        ),
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": SOURCE_USER}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"next_step_id": "search"}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_NETWORK: "192.168.1.0/24"}
        )
        return await finish_sweep(hass, result)


async def test_the_scan_offers_a_wallbox_at_its_own_address(
    hass: HomeAssistant,
) -> None:
    result = await _scan(hass, [HOST])

    assert result["step_id"] == "pick"
    values = [
        option["value"]
        for option in result["data_schema"].schema[CONF_HOST].config["options"]
    ]
    assert f"wallbox:{HOST}" in values


async def test_picking_it_makes_an_entry_of_its_own(hass: HomeAssistant) -> None:
    result = await _scan(hass, [HOST])
    with patch("custom_components.sungrow_modbus.async_setup_entry", return_value=True):
        created = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_HOST: f"wallbox:{HOST}"}
        )

    assert created["type"] is FlowResultType.CREATE_ENTRY
    assert created["data"] == DATA
    assert created["result"].unique_id == WALLBOX_SERIAL


async def test_a_wallbox_already_set_up_follows_its_new_address(
    hass: HomeAssistant,
) -> None:
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={**DATA, CONF_HOST: "192.168.1.99"},
        unique_id=WALLBOX_SERIAL,
    )
    entry.add_to_hass(hass)
    result = await _scan(hass, [HOST])
    with patch("custom_components.sungrow_modbus.async_setup_entry", return_value=True):
        done = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_HOST: f"wallbox:{HOST}"}
        )

    assert done["type"] is FlowResultType.ABORT
    assert done["reason"] == "already_configured"
    assert entry.data[CONF_HOST] == HOST


async def test_an_address_that_is_not_a_wallbox_is_not_offered(
    hass: HomeAssistant,
) -> None:
    """Port 516 open is not a wallbox: only a name over TLS makes one."""

    def temporary(hass, params, unit_id):
        raise ModbusConnectionError("a TLS service that is not a wallbox")

    async def sweep(network: str, *, port: int, **kwargs: object) -> list[str]:
        return [HOST] if port == WALLBOX_TLS_PORT else []

    with (
        patch("custom_components.sungrow_modbus.config_flow_search.async_sweep", sweep),
        patch(
            "custom_components.sungrow_modbus.config_flow_probes.async_get_temporary_unit",
            side_effect=temporary,
        ),
    ):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": SOURCE_USER}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"next_step_id": "search"}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_NETWORK: "192.168.1.0/24"}
        )
        result = await finish_sweep(hass, result)

    assert result["step_id"] == "nothing_found"


async def test_a_run_shares_the_link_the_entry_opened(hass: HomeAssistant) -> None:
    """Core's shared connection refuses a second user with other settings.

    The entry's data says nothing of TLS, and a run that took that for plain
    TCP was refused before its first read: 1.0.10 could run no wallbox test and
    put no leftover of one back. Core's own check, not a stand-in for it.
    """
    entry = await setup_wallbox_entry(hass)
    async_get_unit(hass, entry, wallbox_tls_params(HOST), WALLBOX_TLS_UNIT)

    async with async_test_owns_writes([entry], entry.title):
        assert holder(entry.runtime_data) is not None
    assert holder(entry.runtime_data) is None


async def test_the_entry_is_the_wallbox_and_nothing_else(hass: HomeAssistant) -> None:
    entry = await setup_wallbox_entry(hass)

    assert entry.state is ConfigEntryState.LOADED
    device = dr.async_get(hass).async_get_device_by_identifier(
        (DOMAIN, f"{WALLBOX_SERIAL}-wallbox"), entry.entry_id
    )
    assert device is not None
    assert device.via_device_id is None
    assert device.serial_number == WALLBOX_SERIAL
    entities = er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
    assert entities
    readings = [
        e for e in entities if e.unique_id.startswith(f"{WALLBOX_SERIAL}_wallbox_")
    ]
    assert readings
    assert all(e.unique_id.startswith(f"{WALLBOX_SERIAL}_") for e in entities)
    assert {e.domain for e in readings} <= {"sensor", "binary_sensor"}
    # Beside the readings, the diagnosis and its capability test; no control.
    diagnosis = {e.unique_id.removeprefix(f"{WALLBOX_SERIAL}_") for e in entities}
    assert {
        "diagnosis_start",
        "diagnosis_stop",
        "diagnosis_progress",
        "diagnosis_mode",
        "capability_test_status",
        "clear_capability_test_history",
        "clear_capability_test_readings",
        "skip_established_capability_tests",
    } <= diagnosis
    controls = [e for e in entities if e.domain in ("number", "switch", "select")]
    assert {e.unique_id for e in controls} == {
        f"{WALLBOX_SERIAL}_diagnosis_mode",
        f"{WALLBOX_SERIAL}_diagnosis_continuous",
        f"{WALLBOX_SERIAL}_skip_established_capability_tests",
        f"{WALLBOX_SERIAL}_diagnosis_recording",
    }


async def test_another_wallbox_at_the_address_is_not_adopted(
    hass: HomeAssistant,
) -> None:
    """The entry's own wallbox moved; the one answering now is not set up as it."""
    entry = MockConfigEntry(domain=DOMAIN, data=DATA, unique_id="W000000001")
    entry.add_to_hass(hass)
    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit",
        return_value=tls_wallbox(),
    ):
        assert not await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.SETUP_RETRY
    assert WALLBOX_SERIAL not in str(entry.reason)
    assert er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id) == []
    assert dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id) == []


async def test_a_wallbox_with_no_readable_serial_is_not_ready(
    hass: HomeAssistant,
) -> None:
    unit = MockModbusConnection().for_unit(WALLBOX_TLS_UNIT)
    unit.input = {k: v for k, v in WORDS["input"].items() if not 21201 <= k <= 21206}
    unit.holding = dict(WORDS["holding"])
    entry = MockConfigEntry(domain=DOMAIN, data=DATA, unique_id=WALLBOX_SERIAL)
    entry.add_to_hass(hass)
    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit", return_value=unit
    ):
        assert not await hass.config_entries.async_setup(entry.entry_id)

    assert entry.state is ConfigEntryState.SETUP_RETRY


async def _set_up_losing(
    hass: HomeAssistant, error: Exception, lost: int
) -> tuple[MockConfigEntry, list[int]]:
    """Set the entry up on a link whose first `lost` input reads raise `error`."""
    unit = tls_wallbox()
    answer = unit.read_input_registers
    asked: list[int] = []

    async def read(address: int, count: int) -> list[int]:
        asked.append(address)
        if len(asked) <= lost:
            raise error
        return await answer(address, count)

    entry = MockConfigEntry(domain=DOMAIN, data=DATA, unique_id=WALLBOX_SERIAL)
    entry.add_to_hass(hass)
    with (
        patch.object(unit, "read_input_registers", read),
        patch(
            "custom_components.sungrow_modbus.entry_setup.async_get_unit",
            return_value=unit,
        ),
    ):
        await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    return entry, asked


LOST = [ModbusConnectionError("refused"), ModbusTimeoutError("no answer")]


@pytest.mark.parametrize("error", LOST)
async def test_a_dead_link_is_named_and_not_asked_for_the_rest(
    hass: HomeAssistant, error: Exception
) -> None:
    """Not "the serial did not read", which a dead link once looked like (#786)."""
    entry, asked = await _set_up_losing(hass, error, 99)

    assert entry.state is ConfigEntryState.SETUP_RETRY
    assert str(error) in str(entry.reason)
    assert asked == [21200, 21200]


@pytest.mark.parametrize("error", LOST)
async def test_one_lost_serial_read_does_not_fail_the_setup(
    hass: HomeAssistant, error: Exception
) -> None:
    entry, _ = await _set_up_losing(hass, error, 1)

    assert entry.state is ConfigEntryState.LOADED


async def test_a_refused_serial_read_is_not_repeated(hass: HomeAssistant) -> None:
    """An exception response is an answer."""
    entry, asked = await _set_up_losing(hass, IllegalDataAddressError(), 99)

    assert entry.state is ConfigEntryState.SETUP_RETRY
    assert asked == [21200]


async def test_its_options_are_the_capability_tests_leave_and_the_report(
    hass: HomeAssistant,
) -> None:
    entry = await setup_wallbox_entry(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)

    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "wallbox"
    done = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            "capability_test": {
                CONF_CAPABILITY_TEST_WALLBOX: True,
                CONF_WALLBOX_MAX_AMPS: 16,
            },
            "diagnosis": {CONF_REPORTER: "someone"},
        },
    )
    await hass.async_block_till_done()

    assert done["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options[CONF_CAPABILITY_TEST_WALLBOX] is True
    assert entry.options[CONF_WALLBOX_MAX_AMPS] == 16
    assert entry.options[CONF_REPORTER] == "someone"

    # An empty cap is a cap taken back; the leave can be given back too.
    result = await hass.config_entries.options.async_init(entry.entry_id)
    await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            "capability_test": {CONF_CAPABILITY_TEST_WALLBOX: False},
            "diagnosis": {},
        },
    )
    await hass.async_block_till_done()
    assert CONF_WALLBOX_MAX_AMPS not in entry.options
    assert entry.options[CONF_CAPABILITY_TEST_WALLBOX] is False


async def test_its_diagnosis_reads_it_and_publishes_only_a_stand_in(
    hass: HomeAssistant,
) -> None:
    entry = await setup_wallbox_entry(hass)
    runner = entry.runtime_data.diagnosis
    with patch(
        "custom_components.sungrow_modbus.wallbox_diagnosis.persistent_notification"
    ) as notification:
        assert runner.async_start()
        # The run is a background task, which a plain block does not wait for.
        await hass.async_block_till_done(wait_background_tasks=True)

    state = runner.state
    assert state.error is None, state.error
    document = state.document
    assert document["document"] == "wallbox"
    section = document["wallbox"]
    assert section["path"] == "tls"
    assert section["readings"]["model_name"]["value"] == "AC22E-01"
    assert section["serial_anonymized_hashed"].startswith("anon-")
    # Dumped where TLS answers: a read starts only on a data point's first word.
    from sungrow_modbus.dump import WALLBOX_TLS_BANDS

    dumped = {
        (space, int(address))
        for space, values in section["register_dump"].items()
        if isinstance(values, dict)
        for address in values
    }
    assert dumped == {
        (space, address)
        for space, start, count, _why in WALLBOX_TLS_BANDS
        for address in range(start, start + count)
    }
    # The serial's words are masked; the real one appears nowhere.
    assert WALLBOX_SERIAL not in json.dumps(document)
    assert notification.async_create.called

    from custom_components.sungrow_modbus.download import _filename

    assert _filename(document).startswith("ac22e01-")


# -- its own capability test ---------------------------------------------------


@pytest.fixture
def no_waiting(monkeypatch: pytest.MonkeyPatch) -> None:
    """Pass every wait of the wallbox procedure at once."""
    monkeypatch.setattr(wct, "RealClock", InstantClock)


def _testable(*, charging: bool, setting: int = 160) -> MockModbusUnit:
    """Return the wallbox with the registers its capability test reads."""
    unit = tls_wallbox()
    unit.input[wct.RATED_CURRENT] = 320
    unit.input[wct.CHARGING_STATUS_ADDRESS] = 3 if charging else 1
    for address in (wct.PHASE_A_CURRENT, wct.PHASE_B_CURRENT, wct.PHASE_C_CURRENT):
        unit.input[address] = 100 if charging else 0
    unit.input[wct.AVAILABLE_CURRENT] = setting
    unit.holding[wct.OUTPUT_CURRENT] = setting if charging else 0
    unit.holding[wct.START_STOP] = 0
    unit.holding[wct.ENABLED] = 1
    unit.holding[wct.PHASE_SETPOINT] = 0
    return unit


async def _setup_with(
    hass: HomeAssistant, unit: MockModbusUnit, **options: object
) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN, data=DATA, options=options, unique_id=WALLBOX_SERIAL
    )
    entry.add_to_hass(hass)
    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit", return_value=unit
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    return entry


async def _extended(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    runner = entry.runtime_data.diagnosis
    with patch(
        "custom_components.sungrow_modbus.wallbox_diagnosis.persistent_notification"
    ):
        assert runner.async_start(capability_test=True)
        assert runner._task is not None
        await runner._task
        await hass.async_block_till_done()


async def test_without_leave_an_extended_run_reads_and_writes_nothing(
    hass: HomeAssistant, no_waiting: None
) -> None:
    unit = _testable(charging=True)
    entry = await _setup_with(hass, unit)
    before = dict(unit.holding)
    writes: list[tuple[int, int]] = []
    real = unit.write_register

    async def watching(address: int, value: int) -> object:
        writes.append((address, value))
        return await real(address, value)

    with patch.object(unit, "write_register", watching):
        await _extended(hass, entry)

    runner = entry.runtime_data.diagnosis
    assert runner.state.error is None, runner.state.error
    assert writes == []
    assert unit.holding == before
    assert runner.state.document["document"] == "wallbox"
    assert "wallbox_capability_test" not in runner.state.document
    assert "switch it on" in runner._summary(runner.state.document)


async def test_with_leave_an_extended_run_tests_keeps_and_puts_back(
    hass: HomeAssistant, no_waiting: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    """As on a wallbox no inverter manages, which the entry cannot yet say."""
    monkeypatch.setattr(wbt, "declared_standalone", lambda _entry: True)
    unit = _testable(charging=True)
    entry = await _setup_with(
        hass,
        unit,
        **{CONF_CAPABILITY_TEST_WALLBOX: True, CONF_WALLBOX_MAX_AMPS: 10},
    )
    original = dict(unit.holding)
    paused: list[bool] = []
    real = unit.write_register

    async def watching(address: int, value: int) -> object:
        paused.append(entry.runtime_data.polling_paused)
        return await real(address, value)

    with patch.object(unit, "write_register", watching):
        await _extended(hass, entry)

    runner = entry.runtime_data.diagnosis
    assert runner.state.error is None, runner.state.error
    # It wrote, only with polling held off, and every register is back.
    assert paused and all(paused)
    assert not entry.runtime_data.polling_paused
    assert {k: unit.holding[k] for k in original} == original
    assert await wbt.async_leftover(hass, entry) is None
    # The run is kept, in the document and on the counters.
    block = runner.state.document["wallbox_capability_test"]
    assert block["runs"] == 1
    assert runner._wallbox_folded is not None
    assert runner._wallbox_folded["runs"] == 1
    tests = runner.tests
    assert tests is not None
    assert any("output current" in name for name in tests["summary"])
    # Counted on the status sensor, as an inverter entry's runs are.
    assert len(tests["runs"]) == 1
    assert tests["runs"][0]["read_at"]
    # Its path is the wallbox's own address, never the dongle.
    runs = await wbt.async_ledger_runs(hass, entry, wbt.firmware_of(_device(entry)))
    assert runs and runs[-1]["transport"] == "tls"
    # And it never published the serial.
    assert WALLBOX_SERIAL not in json.dumps(runner.state.document)


def _device(entry: MockConfigEntry) -> object:
    return entry.runtime_data.wallbox.device


async def test_the_kept_runs_survive_a_reload(
    hass: HomeAssistant, no_waiting: None
) -> None:
    unit = _testable(charging=True)
    entry = await _setup_with(
        hass,
        unit,
        **{CONF_CAPABILITY_TEST_WALLBOX: True, CONF_WALLBOX_MAX_AMPS: 10},
    )
    await _extended(hass, entry)
    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit", return_value=unit
    ):
        assert await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()

    runner = entry.runtime_data.diagnosis
    assert runner._wallbox_folded is not None
    assert runner._wallbox_folded["runs"] == 1


async def test_clearing_the_history_forgets_the_wallbox_runs(
    hass: HomeAssistant, no_waiting: None
) -> None:
    unit = _testable(charging=True)
    entry = await _setup_with(
        hass,
        unit,
        **{CONF_CAPABILITY_TEST_WALLBOX: True, CONF_WALLBOX_MAX_AMPS: 10},
    )
    await _extended(hass, entry)
    runner = entry.runtime_data.diagnosis
    await runner.async_clear_ledger()

    assert runner._wallbox_folded is None
    assert (
        await wbt.async_ledger_runs(hass, entry, wbt.firmware_of(_device(entry))) == []
    )


@pytest.fixture
def standalone(monkeypatch: pytest.MonkeyPatch) -> None:
    """Run as on a wallbox declared standalone, which no option can say yet."""
    monkeypatch.setattr(wbt, "declared_standalone", lambda _entry: True)


@pytest.mark.usefixtures("standalone")
async def test_auto_repeat_starts_a_wallbox_run_with_no_inverter_to_ask(
    hass: HomeAssistant, no_waiting: None
) -> None:
    unit = _testable(charging=True)
    entry = await _setup_with(
        hass,
        unit,
        **{CONF_CAPABILITY_TEST_WALLBOX: True, CONF_WALLBOX_MAX_AMPS: 10},
    )
    runner = entry.runtime_data.diagnosis
    assert runner.wallbox_due()
    with patch("custom_components.sungrow_modbus.diagnosis.persistent_notification"):
        runner.continuous.async_turn_on()
        assert runner.state.running
        assert runner._task is not None
        await runner._task
        await hass.async_block_till_done()

    assert runner.state.error is None, runner.state.error
    assert runner.continuous.runs_started == 1
    assert runner._wallbox_folded is not None
    runner.continuous.async_turn_off("test over")


async def test_auto_repeat_waits_while_no_car_charges(
    hass: HomeAssistant, no_waiting: None
) -> None:
    unit = _testable(charging=False)
    entry = await _setup_with(
        hass,
        unit,
        **{CONF_CAPABILITY_TEST_WALLBOX: True, CONF_WALLBOX_MAX_AMPS: 10},
    )
    runner = entry.runtime_data.diagnosis
    before = dict(unit.holding)
    runner.continuous.async_turn_on()
    await hass.async_block_till_done()

    # Idle, the output current reads 0 and the procedure refuses to write, so
    # nothing is due: auto repeat waits and says for what.
    assert runner.wallbox_due() == []
    assert not runner.state.running
    assert "wallbox" in runner.continuous.waiting
    assert unit.holding == before
    runner.continuous.async_turn_off("test over")


@pytest.mark.usefixtures("standalone")
async def test_auto_repeat_spaces_wallbox_runs_by_its_own_shorter_slot(
    hass: HomeAssistant, no_waiting: None
) -> None:
    from custom_components.sungrow_modbus import continuous

    unit = _testable(charging=True)
    entry = await _setup_with(
        hass,
        unit,
        **{CONF_CAPABILITY_TEST_WALLBOX: True, CONF_WALLBOX_MAX_AMPS: 10},
    )
    runner = entry.runtime_data.diagnosis
    assert runner.wallbox_interval == continuous.WALLBOX_ALONE_INTERVAL
    assert continuous.WALLBOX_ALONE_INTERVAL < continuous.INTERVAL
    scheduler = runner.continuous
    with patch("custom_components.sungrow_modbus.diagnosis.persistent_notification"):
        scheduler.async_turn_on()
        assert runner._task is not None
        await runner._task
        await hass.async_block_till_done()
    assert scheduler.runs_started == 1
    started = scheduler.started_at
    assert started is not None

    # The next run waits for the next 15-minute slot, not the next half hour.
    assert scheduler.next_start(started) == started + continuous.WALLBOX_ALONE_INTERVAL
    later = started + continuous.WALLBOX_ALONE_INTERVAL + continuous.QUIET
    assert scheduler._wallbox_slot(later) == 1
    scheduler.async_turn_off("test over")


def test_an_inverter_entry_keeps_the_half_hour() -> None:
    from custom_components.sungrow_modbus import continuous
    from custom_components.sungrow_modbus.diagnosis import DiagnosisRunner

    assert DiagnosisRunner.wallbox_interval == continuous.INTERVAL


async def test_a_wallbox_update_starts_its_tests_again_while_loaded(
    hass: HomeAssistant, no_waiting: None
) -> None:
    """No restart of Home Assistant in between: the next tick notices it."""
    unit = _testable(charging=True)
    entry = await _setup_with(
        hass,
        unit,
        **{CONF_CAPABILITY_TEST_WALLBOX: True, CONF_WALLBOX_MAX_AMPS: 10},
    )
    await _extended(hass, entry)
    runner = entry.runtime_data.diagnosis
    assert runner._wallbox_folded is not None

    with patch(
        "custom_components.sungrow_modbus.diagnosis.wallbox_firmware_of",
        return_value="",
    ):
        runner._async_observe_tick(dt_util.utcnow())
        await hass.async_block_till_done()
    assert runner._wallbox_folded is not None  # unread is no update

    with (
        patch(
            "custom_components.sungrow_modbus.diagnosis.wallbox_firmware_of",
            return_value="NEWER",
        ),
        patch(
            "custom_components.sungrow_modbus.wallbox_diagnosis.firmware_of",
            return_value="NEWER",
        ),
    ):
        runner._async_observe_tick(dt_util.utcnow())
        await hass.async_block_till_done()
    assert runner._wallbox_folded is None
    assert runner._wallbox_firmware == "NEWER"
