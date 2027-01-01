"""A pack, wallbox or EnergyBridge that missed setup is looked for again."""

from __future__ import annotations

from collections.abc import Generator
from datetime import timedelta
from unittest.mock import patch

from freezegun.api import FrozenDateTimeFactory
from modbus_connection import ModbusTimeoutError, ServerDeviceFailureError
from modbus_connection.mock import MockModbusConnection, MockModbusUnit
import pytest
from pytest_homeassistant.common import MockConfigEntry, async_fire_time_changed

from custom_components.sungrow_modbus import subdevice_retry
from custom_components.sungrow_modbus.const import DOMAIN
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr

from .conftest import SERIAL
from .flow_helpers import ENTRY_DATA
from .test_battery_entities import CELL_WORDS, PACK_WORDS
from .test_energybridge import bridge_words
from .wallbox_helpers import WORDS as WALLBOX_WORDS

UNITS = {"battery": 200, "wallbox": 3, "energybridge": 3}


class House:
    """One endpoint's units; `there` are the ones that answer beside the inverter."""

    def __init__(self, inverter: MockModbusUnit) -> None:
        """Serve the inverter alone."""
        self.inverter = inverter
        self.there: dict[int, MockModbusUnit] = {}
        self.busy: set[int] = set()
        self.asked: list[int] = []

    def get(self, _hass, _entry, _params, unit_id: int) -> MockModbusUnit:
        """Stand in for `async_get_unit`: a live view of who answers now."""
        if unit_id == 1:
            return self.inverter
        return _View(self, unit_id)  # type: ignore[return-value]

    def add(self, kind: str) -> None:
        """Let a device of this kind answer."""
        unit = MockModbusConnection().for_unit(UNITS[kind])
        unit.holding = {}
        if kind == "battery":
            unit.input = {**PACK_WORDS, **CELL_WORDS}
        elif kind == "wallbox":
            unit.input = dict(WALLBOX_WORDS["input"])
            unit.holding = dict(WALLBOX_WORDS["holding"])
        else:
            unit.input = dict(bridge_words())
        self.there[UNITS[kind]] = unit


class _View:
    """A unit that times out while nobody is there, and answers 0x04 while busy."""

    def __init__(self, house: House, unit_id: int) -> None:
        self.house, self.unit_id = house, unit_id

    async def read_input_registers(self, address: int, count: int) -> list[int]:
        self.house.asked.append(self.unit_id)
        if self.unit_id in self.house.busy:
            raise ServerDeviceFailureError(message="busy")
        if (unit := self.house.there.get(self.unit_id)) is None:
            raise ModbusTimeoutError("nobody there")
        return await unit.read_input_registers(address, count)

    async def read_holding_registers(self, address: int, count: int) -> list[int]:
        if (unit := self.house.there.get(self.unit_id)) is None:
            raise ModbusTimeoutError("nobody there")
        return await unit.read_holding_registers(address, count)

    def __getattr__(self, name: str):
        return getattr(self.house.inverter, name)


@pytest.fixture
def house(sungrow_unit: MockModbusUnit) -> Generator[House]:
    """Serve one house for the whole test, reloads included."""
    house = House(sungrow_unit)
    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit",
        side_effect=house.get,
    ):
        yield house


async def _entry(hass: HomeAssistant, knows: str | None = None) -> MockConfigEntry:
    """Set an entry up, with the device of an earlier setup where `knows` is one."""
    entry = MockConfigEntry(
        domain=DOMAIN, data=ENTRY_DATA, unique_id=SERIAL, title="SH10RT"
    )
    entry.add_to_hass(hass)
    if knows is not None:
        dr.async_get(hass).async_get_or_create(
            config_entry_id=entry.entry_id,
            identifiers={(DOMAIN, f"{SERIAL}-{knows}")},
        )
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def _later(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, minutes: float
) -> None:
    freezer.tick(timedelta(minutes=minutes, seconds=1))
    async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)


@pytest.mark.parametrize("kind", ["battery", "wallbox", "energybridge"])
async def test_a_known_device_back_later_reloads_once(
    hass: HomeAssistant, house: House, freezer: FrozenDateTimeFactory, kind: str
) -> None:
    entry = await _entry(hass, kind)
    assert subdevice_retry.missing(hass, entry) == (kind,)

    house.add(kind)
    with patch.object(
        hass.config_entries,
        "async_schedule_reload",
        wraps=hass.config_entries.async_schedule_reload,
    ) as reload:
        await _later(hass, freezer, 10)
        assert getattr(entry.runtime_data, kind) is not None
        await _later(hass, freezer, 400)

    assert reload.call_count == 1
    assert subdevice_retry.missing(hass, entry) == ()


async def test_one_never_known_is_never_asked_again(
    hass: HomeAssistant, house: House, freezer: FrozenDateTimeFactory
) -> None:
    """An inverter without an SBR drops the connection on unit 200."""
    await _entry(hass)
    house.asked.clear()

    await _later(hass, freezer, 400)

    assert house.asked == []


async def test_one_never_known_at_a_unit_left_busy_is_asked_again(
    hass: HomeAssistant, house: House, freezer: FrozenDateTimeFactory
) -> None:
    """T-366 (Busy answer in sweep): 0x04 twice at 3 settled nothing; asked later."""
    house.add("wallbox")
    house.busy.add(UNITS["wallbox"])
    entry = await _entry(hass)
    assert entry.runtime_data.wallbox is None
    assert "wallbox" in subdevice_retry.missing(hass, entry, ("wallbox",))

    house.busy.clear()
    await _later(hass, freezer, 10)

    assert entry.runtime_data.wallbox is not None
    assert entry.runtime_data.wallbox.device.unit_id == UNITS["wallbox"]


async def test_a_device_gone_for_good_is_asked_less_and_less(
    hass: HomeAssistant, house: House, freezer: FrozenDateTimeFactory
) -> None:
    """After 10, 20, 40 minutes and so on, at most every six hours; no reload."""
    entry = await _entry(hass, "battery")
    runtime = entry.runtime_data
    for wait in (10, 20, 40, 80, 160, 320, 360, 360):
        house.asked.clear()
        await _later(hass, freezer, wait - 1)
        assert house.asked == [], wait
        await _later(hass, freezer, 1)
        assert 200 in house.asked, wait
    assert entry.runtime_data is runtime


async def test_a_probe_that_answers_without_a_read_does_not_reload(
    hass: HomeAssistant, house: House, freezer: FrozenDateTimeFactory
) -> None:
    """Setup would skip it again, and the next look would reload again."""
    entry = await _entry(hass, "battery")
    runtime = entry.runtime_data
    house.add("battery")
    with patch(
        "custom_components.sungrow_modbus.subdevice_retry.SungrowBattery.async_update",
        side_effect=ModbusTimeoutError("no answer"),
    ):
        await _later(hass, freezer, 10)
    assert entry.runtime_data is runtime


async def test_nothing_is_asked_while_a_run_holds_the_link(
    hass: HomeAssistant, house: House, freezer: FrozenDateTimeFactory
) -> None:
    entry = await _entry(hass, "battery")
    runtime = entry.runtime_data
    house.add("battery")
    house.asked.clear()
    async with runtime.async_paused():
        await _later(hass, freezer, 10)
        assert house.asked == []
        assert entry.runtime_data is runtime

    # Not put off further for it: the next look is ten minutes on, not twenty.
    await _later(hass, freezer, 10)
    assert entry.runtime_data.battery is not None


async def test_a_run_that_begins_during_the_look_is_not_ended_by_a_reload(
    hass: HomeAssistant, house: House, freezer: FrozenDateTimeFactory
) -> None:
    entry = await _entry(hass, "battery")
    runtime = entry.runtime_data

    async def answers(_kind, *_rest) -> bool:
        runtime.polling_paused = True
        return True

    with patch.object(subdevice_retry, "async_answers", answers):
        await _later(hass, freezer, 10)
    assert entry.runtime_data is runtime


@pytest.mark.parametrize("gone", ["deleted", "disabled"])
async def test_a_device_the_owner_deleted_or_disabled_is_left_alone(
    hass: HomeAssistant, house: House, freezer: FrozenDateTimeFactory, gone: str
) -> None:
    entry = await _entry(hass, "battery")
    registry = dr.async_get(hass)
    device = registry.async_get_device_by_identifier(
        (DOMAIN, f"{SERIAL}-battery"), entry.entry_id
    )
    assert device is not None
    if gone == "deleted":
        registry.async_remove_device(device.id)
    else:
        registry.async_update_device(device.id, disabled_by=dr.DeviceEntryDisabler.USER)
    house.asked.clear()

    await _later(hass, freezer, 10)

    assert house.asked == []


async def test_a_wallbox_with_an_entry_of_its_own_is_not_missing(
    hass: HomeAssistant, house: House
) -> None:
    entry = await _entry(hass, "wallbox")
    assert subdevice_retry.missing(hass, entry) == ("wallbox",)
    entry.runtime_data.wallbox_elsewhere = "elsewhere"
    assert subdevice_retry.missing(hass, entry) == ()


async def test_unloading_ends_the_looks(
    hass: HomeAssistant, house: House, freezer: FrozenDateTimeFactory
) -> None:
    entry = await _entry(hass, "battery")
    assert await hass.config_entries.async_unload(entry.entry_id)
    house.asked.clear()

    await _later(hass, freezer, 10)

    assert house.asked == []


async def test_each_look_starts_with_another_kind(
    hass: HomeAssistant, house: House, freezer: FrozenDateTimeFactory
) -> None:
    """A silent unit blocks the link for the questions after it."""
    entry = await _entry(hass, "battery")
    dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id, identifiers={(DOMAIN, f"{SERIAL}-wallbox")}
    )
    asked: list[str] = []

    async def answers(kind, *_rest) -> bool:
        asked.append(kind)
        return False

    with patch.object(subdevice_retry, "async_answers", answers):
        await _later(hass, freezer, 10)
        await _later(hass, freezer, 20)

    assert asked == ["battery", "wallbox", "wallbox", "battery"]
