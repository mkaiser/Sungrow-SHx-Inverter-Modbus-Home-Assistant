"""One sweep names every unit behind an endpoint by what it answers (T-349).

The layouts are measured ones: #839's WiNet-S2 forwards two SBR192 at 2 and 3
and an EB80T at 4; bigz2012's two SBR224 at 2 and 3; an AC011E-01 sat at 4.
"""

from __future__ import annotations

from collections.abc import Generator
from unittest.mock import patch

from freezegun.api import FrozenDateTimeFactory
from modbus_connection.mock import MockModbusConnection
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus import (
    async_remove_config_entry_device,
    subdevice_retry,
)
from custom_components.sungrow_modbus.const import DOMAIN
from custom_components.sungrow_modbus.route import ROUTE_WINET
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er
from sungrow_modbus.addresses import METER_DEVICE_CODE
from sungrow_modbus.prober import Prober
from sungrow_modbus.sweep import (
    ANSWERED,
    BUSY,
    ENERGYBRIDGE,
    LAST_DONGLE_UNIT,
    PACK,
    SILENT,
    WALLBOX,
    Found,
    async_sweep,
)

from .conftest import SERIAL
from .flow_helpers import ENTRY_DATA
from .test_battery_entities import CELL_WORDS, PACK_WORDS
from .test_energybridge import bridge_words
from .test_prober import (
    INVERTER,
    PACK as PACK_VOLTAGE_WORDS,
    WALLBOX as WALLBOX_NAME,
    Busy,
    Held,
)
from .test_subdevice_retry import House, _later

BRIDGE = {METER_DEVICE_CODE.address: 4212}


async def _sweep(units: dict[int, dict[int, int]], module: bool = True, **kw):
    link = Held({1: INVERTER, **units})
    return await async_sweep(Prober(link, 1), module=module, **kw), link


async def test_two_packs_and_a_bridge_behind_a_winet_s2() -> None:
    """#839: the bridge at 4, where unit 3 is the second pack."""
    found, link = await _sweep(
        {2: PACK_VOLTAGE_WORDS, 3: PACK_VOLTAGE_WORDS, 4: BRIDGE}
    )

    assert found.packs == (2, 3)
    assert (found.pack, found.energybridge, found.wallbox) == (2, 4, None)
    # 4 answered, so 5 is asked; 5 is silent, so nothing past it.
    assert 5 in link.asked
    assert not {6, 7, 200} & set(link.asked)
    assert found.describe().startswith("2 pack, 3 pack, 4 energybridge, 5 silent")


async def test_the_sweep_stops_at_the_first_silent_unit_past_4() -> None:
    """bigz2012: two packs, nothing at 4, so 5 is never asked."""
    found, link = await _sweep({2: PACK_VOLTAGE_WORDS, 3: PACK_VOLTAGE_WORDS})

    assert found.packs == (2, 3)
    assert found.energybridge is None
    assert 4 in link.asked
    assert 5 not in link.asked


async def test_2_to_4_are_asked_whatever_is_silent() -> None:
    """An AC011E-01 at 4 where nobody knows what unit 3 is."""
    found, _link = await _sweep({2: PACK_VOLTAGE_WORDS, 4: WALLBOX_NAME})

    assert (found.pack, found.wallbox) == (2, 4)
    assert found.units[3] == "silent"


async def test_a_slave_inverter_at_2_is_no_pack_and_no_bridge() -> None:
    """A slave names a device type code at 2, and serves the meter block too."""
    slave = {**PACK_VOLTAGE_WORDS, **INVERTER, **BRIDGE}
    found, _link = await _sweep({2: slave})

    assert (found.pack, found.energybridge) == (None, None)
    assert found.units[2] == "answered"


async def test_an_endpoint_that_refuses_every_unit_is_not_asked_them_all() -> None:
    found, link = await _sweep({unit: {} for unit in range(2, 248)})

    assert max(u for u in link.asked if u < 200) == LAST_DONGLE_UNIT
    assert found == type(found)(units=found.units)


async def test_over_the_cable_a_second_pack_is_asked_at_201() -> None:
    found, link = await _sweep(
        {200: PACK_VOLTAGE_WORDS, 201: PACK_VOLTAGE_WORDS}, module=False
    )

    assert found.packs == (200, 201)
    assert 202 in link.asked
    assert 203 not in link.asked


async def test_over_the_cable_the_bridge_is_asked_at_3_alone() -> None:
    found, _link = await _sweep({3: BRIDGE}, module=False)
    assert found.energybridge == 3

    found, _link = await _sweep({3: {}, 4: BRIDGE}, module=False)
    assert found.energybridge is None


@pytest.mark.parametrize(("kind", "unit"), [(PACK, 3), (WALLBOX, 4), (ENERGYBRIDGE, 4)])
async def test_a_look_for_one_kind_asks_for_that_kind_alone(kind, unit) -> None:
    units = {2: {}, 3: PACK_VOLTAGE_WORDS, 4: BRIDGE | WALLBOX_NAME}
    found, _link = await _sweep(units, kinds=(kind,))

    assert found.unit_of(kind) == unit
    for other in {PACK, WALLBOX, ENERGYBRIDGE} - {kind}:
        assert found.unit_of(other) is None


async def test_a_unit_answering_only_busy_is_not_walked_past() -> None:
    """T-366 (Busy answer in sweep): 4 busy says nothing of 5, so 5 is not asked."""
    link = Busy({1: INVERTER, 2: PACK_VOLTAGE_WORDS, 3: {}, 4: BRIDGE}, {4: 99})
    prober = Prober(link, 1)
    found = await async_sweep(prober, module=True)

    assert found.units[4] == BUSY
    assert 5 not in link.asked
    assert 4 not in prober.silent
    # A pack at 2, nothing found at 4: the wallbox and the bridge stay open.
    assert found.unsettled == (WALLBOX, ENERGYBRIDGE)


async def test_a_busy_unit_found_on_its_second_ask_is_named() -> None:
    """The bridge at 4 answered 0x04 once: asked again, it is the bridge."""
    link = Busy({1: INVERTER, 2: PACK_VOLTAGE_WORDS, 3: {}, 4: BRIDGE}, {4: 1})
    found = await async_sweep(Prober(link, 1), module=True)

    assert found.energybridge == 4
    assert found.unsettled == ()


async def test_a_pack_busy_at_2_is_no_pack_and_asked_again_later() -> None:
    """Still busy after the second ask: the unit is busy; no bridge is ever at 2."""
    link = Busy({1: INVERTER, 2: PACK_VOLTAGE_WORDS}, {2: 99})
    found = await async_sweep(Prober(link, 1), module=True)

    assert found.pack is None
    assert found.units[2] == BUSY
    assert found.unsettled == (PACK, WALLBOX)


async def test_over_the_cable_a_busy_wallbox_unit_is_kept_busy() -> None:
    """The cable's wallbox units are named only where found; a busy one is named too."""
    link = Busy({1: INVERTER, 3: WALLBOX_NAME}, {3: 99})
    found = await async_sweep(Prober(link, 1), module=False, kinds=(WALLBOX,))

    assert found.wallbox is None
    assert found.units[3] == BUSY
    assert found.unsettled == (WALLBOX,)


@pytest.fixture
def house(sungrow_unit) -> Generator[House]:
    """Serve one house through a WiNet-S for the whole test."""
    house = House(sungrow_unit)

    async def route(_inverter: object) -> str:
        return ROUTE_WINET

    with (
        patch(
            "custom_components.sungrow_modbus.entry_setup.async_get_unit",
            side_effect=house.get,
        ),
        patch("custom_components.sungrow_modbus.async_route", route),
    ):
        yield house


def _at(house: House, unit_id: int, words: dict[int, int]) -> None:
    unit = MockModbusConnection().for_unit(unit_id)
    unit.input, unit.holding = dict(words), {}
    house.there[unit_id] = unit


async def test_setup_finds_the_bridge_after_two_packs(
    hass: HomeAssistant, house: House
) -> None:
    """#839 in Home Assistant: the pack at 2 read, the bridge at 4 its own device."""
    _at(house, 2, {**PACK_WORDS, **CELL_WORDS})
    _at(house, 3, {**PACK_WORDS, **CELL_WORDS})
    _at(house, 4, bridge_words())
    entry = MockConfigEntry(
        domain=DOMAIN, data=ENTRY_DATA, unique_id=SERIAL, title="SH25T"
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    runtime = entry.runtime_data
    assert runtime.battery is not None
    assert runtime.battery.device.unit_id == 2
    assert runtime.energybridge is not None
    assert runtime.energybridge.device.unit_id == 4
    assert [pack.device.unit_id for pack in runtime.further_packs] == [3]


async def test_home_assistants_diagnosis_reads_the_second_pack(
    hass: HomeAssistant, house: House
) -> None:
    """Read-only and unconditional, as the terminal diagnosis does (T-347)."""
    from custom_components.sungrow_modbus.diagnosis_document import async_build

    _at(house, 2, {**PACK_WORDS, **CELL_WORDS})
    _at(house, 3, {**PACK_WORDS, **CELL_WORDS})
    entry = MockConfigEntry(
        domain=DOMAIN, data=ENTRY_DATA, unique_id=SERIAL, title="SH25T"
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    section = (await async_build(hass, entry))["battery_pack"]

    assert section["unit"] == 2
    (second,) = section["further_packs"]
    assert second["unit"] == 3
    assert second["readings"]["values"]["voltage"] is not None


@pytest.mark.parametrize(
    ("units", "packs", "trusted"),
    [
        ({2: PACK, 3: PACK, 4: SILENT}, (2, 3), (2, 3)),
        ({2: SILENT, 3: PACK, 4: SILENT}, (3,), ()),
        ({2: PACK, 3: BUSY, 4: PACK}, (2, 4), (2,)),
        # An inverter, a wallbox or a bridge in between is no lost stack.
        ({2: ANSWERED, 3: PACK, 4: SILENT}, (3,), (3,)),
        ({2: PACK, 3: WALLBOX, 4: PACK}, (2, 4), (2, 4)),
        # Over the cable: a bridge asked for at 3 is no gap in a row from 200.
        ({200: PACK, 201: PACK, 202: SILENT, 3: SILENT}, (200, 201), (200, 201)),
    ],
)
def test_a_stack_past_a_silent_unit_has_no_place_in_the_row(
    units: dict[int, str], packs: tuple[int, ...], trusted: tuple[int, ...]
) -> None:
    assert Found(packs, units=units).without_gap().packs == trusted


#: bigz2012's two SBR224 through a WiNet-S2, 2027-01-01: 458.3 V and 11401.1 kWh
#: charged at unit 3, where unit 2 had other counters.
SECOND_WORDS = {**PACK_WORDS, 10740: 4583, 10745: 48475, 10746: 1}


def _battery(hass: HomeAssistant, kind: str) -> dr.DeviceEntry | None:
    entry = next(iter(hass.config_entries.async_entries(DOMAIN)))
    return dr.async_get(hass).async_get_device_by_identifier(
        (DOMAIN, f"{SERIAL}-{kind}"), entry.entry_id
    )


def _reading(hass: HomeAssistant, key: str) -> str | None:
    entity_id = er.async_get(hass).async_get_entity_id(
        "sensor", DOMAIN, f"{SERIAL}_{key}"
    )
    state = hass.states.get(entity_id) if entity_id else None
    return state.state if state else None


async def _two_stacks(hass: HomeAssistant, house: House) -> MockConfigEntry:
    _at(house, 2, PACK_WORDS)
    _at(house, 3, SECOND_WORDS)
    entry = MockConfigEntry(
        domain=DOMAIN, data=ENTRY_DATA, unique_id=SERIAL, title="SH10RS"
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def test_the_second_stack_is_a_device_of_its_own(
    hass: HomeAssistant, house: House
) -> None:
    """Its own readings under its own ids; the first one's are as they were."""
    await _two_stacks(hass, house)

    first, second = _battery(hass, "battery"), _battery(hass, "battery_2")
    assert first is not None
    assert second is not None
    assert second.name == "Battery 2"
    # 5639 is the sum of both, which names neither.
    assert second.model == "Battery"
    assert second.via_device_id == first.via_device_id
    assert _reading(hass, "battery_pack_voltage") == "200.0"
    assert _reading(hass, "battery_2_pack_voltage") == "458.3"
    assert _reading(hass, "battery_2_pack_total_charge") == "11401.1"
    entity_id = er.async_get(hass).async_get_entity_id(
        "sensor", DOMAIN, f"{SERIAL}_battery_2_pack_voltage"
    )
    assert entity_id == "sensor.battery_2_pack_voltage"


async def test_the_second_stack_never_takes_the_first_ones_place(
    hass: HomeAssistant, house: House
) -> None:
    """Unit 2 silent at one start: 3 would go on in the first one's counters."""
    entry = await _two_stacks(hass, house)
    lost = house.there.pop(2)
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()

    assert entry.runtime_data.battery is None
    assert entry.runtime_data.further_packs == ()
    assert subdevice_retry.missing(hass, entry) == ("battery", "battery_2")
    prober = Prober(lambda unit: house.get(None, None, None, unit), 1)
    assert not await subdevice_retry.async_answers(
        "battery",
        lambda unit: house.get(None, None, None, unit),
        prober,
        ROUTE_WINET,
        {"battery", "battery_2"},
    )

    house.there[2] = lost
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert _reading(hass, "battery_pack_voltage") == "200.0"
    assert _reading(hass, "battery_2_pack_voltage") == "458.3"


async def test_a_second_stack_missed_at_setup_is_looked_for_again(
    hass: HomeAssistant, house: House, freezer: FrozenDateTimeFactory
) -> None:
    entry = await _two_stacks(hass, house)
    lost = house.there.pop(3)
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.runtime_data.battery is not None
    assert subdevice_retry.missing(hass, entry) == ("battery_2",)

    house.there[3] = lost
    await _later(hass, freezer, 10)
    assert [pack.kind for pack in entry.runtime_data.further_packs] == ["battery_2"]


async def test_a_stack_in_use_is_not_deletable(
    hass: HomeAssistant, house: House
) -> None:
    entry = await _two_stacks(hass, house)
    second = _battery(hass, "battery_2")
    assert second is not None
    assert not await async_remove_config_entry_device(hass, entry, second)
