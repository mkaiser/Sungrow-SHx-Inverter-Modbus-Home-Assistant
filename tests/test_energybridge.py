"""An EnergyBridge at unit 3, mapped from its point table (#806).

The words are the readings its owner quoted beside the table -- 368, 4212,
230.0 V, 49.97 Hz, 9,047 W and -816 W, the four counters and 13 trips -- with
an invented serial. They test the decoding the table states; the bridge's
own diagnosis is what confirms the table.
"""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

from modbus_connection import (
    GatewayTargetError,
    IllegalDataAddressError,
    ModbusTimeoutError,
    ServerDeviceBusyError,
    ServerDeviceFailureError,
)
from modbus_connection.mock import MockModbusConnection, MockModbusUnit
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus.const import DOMAIN
from custom_components.sungrow_modbus.energybridge_descriptions import (
    CHANNEL_2_DESCRIPTIONS,
    ENERGYBRIDGE_DESCRIPTIONS,
)
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er
from sungrow_modbus.addresses import reg
from sungrow_modbus.energybridge import SungrowEnergyBridge, async_probe
from sungrow_modbus.energybridge.registers import COMPONENTS

from .conftest import SERIAL
from .flow_helpers import setup_inverter_entry
from .wallbox_helpers import WORDS as WALLBOX_WORDS

#: Invented: twenty characters, as the bridge's serial is.
BRIDGE_SERIAL = "E123456789F123456789"


def _text(register: int, text: str, words: int) -> dict[int, int]:
    raw = text.encode("ascii").ljust(words * 2, b"\x00")
    return {
        reg(register) + i: int.from_bytes(raw[2 * i : 2 * i + 2], "big")
        for i in range(words)
    }


def _u32(register: int, value: int) -> dict[int, int]:
    value &= 0xFFFFFFFF
    return {reg(register): value & 0xFFFF, reg(register) + 1: value >> 16}


def bridge_words(channel_2: bool = True) -> dict[int, int]:
    """Return the point table's window, 4096-4300, as #806 read it."""
    words = dict.fromkeys(range(reg(4096), reg(4300) + 1), 0)
    words |= {reg(4096): 368, reg(4127): 4212, reg(4161): 2}
    words |= _text(4097, BRIDGE_SERIAL, 10)
    words |= _text(4107, "EB80S", 10)
    words |= _text(4117, "SUNGROW", 10)
    words |= _text(4128, "B2F100E_74013.S2.11", 10)
    words |= {reg(4163): 2300, reg(4170): 4997, reg(4217): 13}
    words |= _u32(4171, 9047) | _u32(4182, -816 if channel_2 else 0)
    words |= _u32(4209, 4556) | _u32(4211, 31)
    words |= _u32(4213, 4 if channel_2 else 0) | _u32(4215, 9592 if channel_2 else 0)
    return words


#: The first diagnosis that read a bridge: an EB80S, its serial masked (#786).
DIAGNOSIS = (
    Path(__file__).parent.parent
    / "device-diagnosis/results/inverter"
    / "sh10rs-b000v002p073-1p-kuzoncode-anon-29001730873-battery-sbh300-winet-wlan.json"
)


def diagnosis_words() -> dict[int, int]:
    """Return that diagnosis's window, keyed by protocol address.

    An invented serial stands where the document masks the real one.
    """
    dump = json.loads(DIAGNOSIS.read_text(encoding="utf-8"))["meter"]["register_dump"]
    words = {int(a): w for a, w in dump["input"].items() if w is not None}
    return words | _text(4097, BRIDGE_SERIAL, 10)


def bridge_unit(words: dict[int, int] | None = None) -> MockModbusUnit:
    unit = MockModbusConnection().for_unit(3)
    unit.input = dict(bridge_words() if words is None else words)
    unit.holding = {}
    return unit


async def test_the_table_decodes_as_its_owner_read_it() -> None:
    device = SungrowEnergyBridge(bridge_unit())
    report = await device.async_update()

    assert not report.failed
    assert device.model == "EB80S"
    identity = device.energybridge_identity
    assert (identity.protocol_version, identity.device_code) == (368, 4212)
    assert identity.firmware_version == "B2F100E_74013.S2.11"
    live = device.energybridge_live
    assert live.switch_status == "closed"
    assert live.channel_1_voltage == pytest.approx(230.0)
    assert live.frequency == pytest.approx(49.97)
    assert (live.channel_1_power, live.channel_2_power) == (9047, -816)
    counters = device.energybridge_counters
    assert counters.channel_1_forward_energy == pytest.approx(45.56)
    assert counters.channel_1_reverse_energy == pytest.approx(0.31)
    assert counters.channel_2_forward_energy == pytest.approx(0.04)
    assert counters.channel_2_reverse_energy == pytest.approx(95.92)
    assert counters.breaker_trips == 13
    assert await device.async_read_serial() == BRIDGE_SERIAL


async def test_an_eb80s_s_diagnosis_decodes_every_field() -> None:
    """The map against a real bridge: KuzonCode's reading, as #806 sets it out."""
    device = SungrowEnergyBridge(bridge_unit(diagnosis_words()))
    report = await device.async_update()

    assert not report.failed
    assert device.model == "EB80S"
    identity = device.energybridge_identity
    assert (identity.protocol_version, identity.device_code) == (368, 4212)
    assert identity.manufacturer == "LAZZEN"
    assert identity.firmware_version == "B2F100E_74013.S2.11"
    live = device.energybridge_live
    assert live.switch_status == "closed"
    assert (live.channel_1_voltage, live.frequency) == pytest.approx((240.9, 49.97))
    assert (live.channel_1_power, live.channel_2_power) == (-9, -4566)
    assert (live.channel_1_current, live.channel_2_current) == pytest.approx(
        (5.84, 20.68)
    )
    counters = device.energybridge_counters
    assert (
        counters.channel_1_reactive_power,
        counters.channel_2_reactive_power,
    ) == (1267, 1933)
    assert (
        counters.channel_1_forward_energy,
        counters.channel_1_reverse_energy,
        counters.channel_2_forward_energy,
        counters.channel_2_reverse_energy,
    ) == pytest.approx((45.85, 0.38, 0.04, 132.76))
    assert counters.breaker_trips == 13


def test_the_currents_agree_with_the_powers() -> None:
    """Why 4179 and 4190 are 0.01 A: the apparent power over the voltage."""
    words = diagnosis_words()

    def s32(register: int) -> int:
        value = words[reg(register)] | words[reg(register) + 1] << 16
        return value - (1 << 32) if value & 0x80000000 else value

    volts = words[reg(4163)] / 10
    for power, reactive, current, within in (
        (4171, 4193, 4179, 0.12),
        (4182, 4201, 4190, 0.01),
    ):
        apparent = (s32(power) ** 2 + s32(reactive) ** 2) ** 0.5
        assert words[reg(current)] / 100 == pytest.approx(apparent / volts, rel=within)


def test_the_serial_is_no_field() -> None:
    """Read for the device page only; no entity or document field carries it."""
    serial = set(range(reg(4097), reg(4097) + 10))
    for component in COMPONENTS.values():
        for name in component.declared_fields:
            field = getattr(component, name)
            start = field.address
            span = set(range(start, start + field.count))
            if name in {"protocol_version"}:
                continue
            assert not span & serial, name


@pytest.mark.parametrize(
    ("code", "refused", "found"),
    [(4212, False, True), (0, False, False), (0xFFFF, False, False), (0, True, False)],
)
async def test_a_bridge_is_found_by_its_device_code(code, refused, found) -> None:
    """A code is a bridge; a dongle's 0, the sentinel or a refusal is not."""
    unit = bridge_unit({reg(4127): code})
    if refused:
        unit.fail_read(reg(4127), IllegalDataAddressError(), register_type="input")
    assert await async_probe(unit) is found


async def test_a_probe_that_got_no_answer_says_so() -> None:
    """A timeout is not "no bridge here" (a failed read is not a refusal)."""
    unit = bridge_unit()
    unit.fail_requests(ModbusTimeoutError("no answer"))
    with pytest.raises(ModbusTimeoutError):
        await async_probe(unit)


@pytest.mark.parametrize("busy", [ServerDeviceBusyError, ServerDeviceFailureError])
async def test_a_busy_dongle_is_not_an_absent_bridge(busy: type[Exception]) -> None:
    """0x04 and 0x06 are "ask me later" of any register, not "nothing here"."""
    unit = bridge_unit()
    unit.fail_read(reg(4127), busy(), register_type="input")
    with pytest.raises(busy):
        await async_probe(unit)


async def _setup(
    hass: HomeAssistant,
    inverter: MockModbusUnit,
    unit_3: MockModbusUnit | None,
) -> MockConfigEntry:
    empty = MockModbusConnection().for_unit(9)
    empty.input = {}
    empty.holding = {}

    def units(_hass, _entry, _params, unit_id):
        if unit_id == 1:
            return inverter
        if unit_id == 3 and unit_3 is not None:
            return unit_3
        return empty

    return await setup_inverter_entry(hass, units=units, title="SH10RS")


def _readings(hass: HomeAssistant, entry_id: str) -> dict[str, str]:
    keys = {d.key for d in (*ENERGYBRIDGE_DESCRIPTIONS, *CHANNEL_2_DESCRIPTIONS)}
    return {
        item.unique_id.removeprefix(f"{SERIAL}_"): state.state
        for item in er.async_entries_for_config_entry(er.async_get(hass), entry_id)
        if item.unique_id.removeprefix(f"{SERIAL}_") in keys
        and (state := hass.states.get(item.entity_id))
    }


async def test_a_bridge_at_unit_3_becomes_its_own_device(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    entry = await _setup(hass, sungrow_unit, bridge_unit())
    assert entry.state is ConfigEntryState.LOADED

    registry = dr.async_get(hass)
    bridge = registry.async_get_device_by_identifier(
        (DOMAIN, f"{SERIAL}-energybridge"), entry.entry_id
    )
    assert bridge is not None
    assert (bridge.model, bridge.serial_number) == ("EB80S", BRIDGE_SERIAL)
    inverter = registry.async_get_device_by_identifier((DOMAIN, SERIAL), entry.entry_id)
    assert inverter is not None
    assert bridge.via_device_id == inverter.id

    readings = _readings(hass, entry.entry_id)
    assert readings["energybridge_switch_status"] == "closed"
    assert float(readings["energybridge_channel_1_power"]) == 9047
    assert float(readings["energybridge_channel_2_power"]) == -816
    assert float(readings["energybridge_channel_2_reverse_energy"]) == 95.92
    assert float(readings["energybridge_frequency"]) == 49.97
    assert readings["energybridge_breaker_trips"] == "13"


async def test_a_second_channel_that_never_counted_gets_no_entities(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    entry = await _setup(hass, sungrow_unit, bridge_unit(bridge_words(channel_2=False)))

    readings = _readings(hass, entry.entry_id)
    assert "energybridge_channel_1_power" in readings
    assert not {d.key for d in CHANNEL_2_DESCRIPTIONS} & readings.keys()


async def test_no_bridge_no_device(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    entry = await _setup(hass, sungrow_unit, None)

    assert entry.runtime_data.energybridge is None
    assert not _readings(hass, entry.entry_id)


async def test_a_wallbox_at_unit_3_is_not_taken_for_a_bridge(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    unit = bridge_unit()
    unit.input |= WALLBOX_WORDS["input"]
    unit.holding = dict(WALLBOX_WORDS.get("holding", {}))
    entry = await _setup(hass, sungrow_unit, unit)

    assert entry.runtime_data.wallbox is not None
    assert entry.runtime_data.energybridge is None


@pytest.mark.parametrize(
    "error",
    [ModbusTimeoutError("no answer"), GatewayTargetError()],
    ids=["timeout", "gateway target"],
)
async def test_a_bridge_dead_in_an_outage_is_unavailable_not_zero(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit, error: Exception
) -> None:
    """Its electronics are fed from the grid side: islanded, nothing answers.

    And back with the grid, without a reload.
    """
    unit = bridge_unit()
    entry = await _setup(hass, sungrow_unit, unit)
    coordinator = entry.runtime_data.energybridge
    assert coordinator is not None
    entity_id = er.async_get(hass).async_get_entity_id(
        "sensor", DOMAIN, f"{SERIAL}_energybridge_channel_1_power"
    )
    assert entity_id is not None

    unit.fail_requests(error)
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    state = hass.states.get(entity_id)
    assert state is not None
    assert state.state == STATE_UNAVAILABLE

    # Quiet for a while: a dead unit is not asked every firing.
    unit.fail_requests(None)
    reads = len(unit.read_events)
    for _ in range(coordinator.QUIET_FIRINGS - 1):
        await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert len(unit.read_events) == reads
    state = hass.states.get(entity_id)
    assert state is not None
    assert state.state == STATE_UNAVAILABLE

    await coordinator.async_refresh()
    await hass.async_block_till_done()
    state = hass.states.get(entity_id)
    assert state is not None
    assert float(state.state) == 9047


async def test_a_bridge_in_use_cannot_be_deleted_and_one_that_is_gone_can(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """The next poll would make it again; only a bridge this setup missed goes."""
    from custom_components.sungrow_modbus import async_remove_config_entry_device

    entry = await _setup(hass, sungrow_unit, bridge_unit())
    bridge = dr.async_get(hass).async_get_device_by_identifier(
        (DOMAIN, f"{SERIAL}-energybridge"), entry.entry_id
    )
    assert bridge is not None
    assert not await async_remove_config_entry_device(hass, entry, bridge)

    entry.runtime_data.energybridge = None
    assert await async_remove_config_entry_device(hass, entry, bridge)


async def test_a_second_channel_that_counts_after_setup_reloads_the_entry(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """Wired since, or its counters lost to the first read: once, by a reload."""
    unit = bridge_unit(bridge_words(channel_2=False))
    entry = await _setup(hass, sungrow_unit, unit)
    coordinator = entry.runtime_data.energybridge
    assert coordinator is not None
    assert not entry.runtime_data.energybridge_channel_2

    with patch.object(hass.config_entries, "async_schedule_reload") as reload:
        await coordinator.async_refresh()
        reload.assert_not_called()

        # The counters are on the slow tier: a full round of it, and one more.
        unit.input.update(bridge_words(channel_2=True))
        for _ in range(coordinator.SLOW_EVERY + 1):
            await coordinator.async_refresh()
    reload.assert_called_once_with(entry.entry_id)


async def test_a_wallbox_left_to_its_own_entry_keeps_unit_3_to_itself(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """The wallbox answered at unit 3 and is read elsewhere: no bridge is asked for.

    The unit here answers the bridge's probe as well, which no device does;
    it is how the test sees whether the probe was sent.
    """
    from .wallbox_helpers import (
        DATA as WALLBOX_DATA,
        WALLBOX_SERIAL,
        wallbox_serial_words,
    )

    MockConfigEntry(
        domain=DOMAIN, data=WALLBOX_DATA, unique_id=WALLBOX_SERIAL
    ).add_to_hass(hass)
    unit = bridge_unit()
    unit.input |= WALLBOX_WORDS["input"] | wallbox_serial_words(WALLBOX_SERIAL)
    unit.holding = dict(WALLBOX_WORDS.get("holding", {}))

    entry = await _setup(hass, sungrow_unit, unit)

    assert entry.runtime_data.wallbox is None
    assert entry.runtime_data.wallbox_elsewhere == WALLBOX_SERIAL
    assert entry.runtime_data.energybridge is None
