"""The blueprints the integration ships: what each writes, in which order.

Run as a user's own script or automation is, by Home Assistant's own script
engine against the integration on a mock inverter; what a user picks is the
device and nothing else.
"""

from __future__ import annotations

from collections.abc import AsyncGenerator, Iterator
from contextlib import contextmanager
from pathlib import Path
import re
import shutil
import threading
from typing import Any
from unittest.mock import patch

from freezegun.api import FrozenDateTimeFactory
from modbus_connection import ModbusConnectionError
from modbus_connection.mock import MockModbusUnit
import pytest
from pytest_homeassistant.common import (
    MockConfigEntry,
    async_fire_time_changed,
    async_mock_service,
)

from custom_components.sungrow_modbus import modes
from custom_components.sungrow_modbus.const import (
    CONF_ENTITY_IDS,
    CONF_UNIT_ID,
    DOMAIN,
    ENTITY_IDS_MIGRATE,
)
from custom_components.sungrow_modbus.migration import (
    LEGACY_SUFFIXES,
    legacy_entity_ids,
)
from homeassistant.components import automation, persistent_notification, script
from homeassistant.components.blueprint import Blueprint
from homeassistant.const import CONF_HOST, CONF_PORT, EVENT_HOMEASSISTANT_STARTED
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.setup import async_setup_component

from .conftest import SERIAL, encode_string

BLUEPRINTS = (
    Path(__file__).parent.parent / "custom_components/sungrow_modbus/blueprints"
)
FILES = sorted(BLUEPRINTS.glob("*/*.yaml"))

# Protocol addresses, one below the specification's register numbers.
EMS = 13049
COMMAND = 13050
POWER = 13051
DISCHARGE_LIMIT = 33047  # 10 W per count
FEED_IN_LIMIT = 13073
FEED_IN_SWITCH = 13086
START_STOP = 12999

FORCED, SELF_CONSUMPTION = 2, 0
ON, OFF = 0xAA, 0x55
CHARGE, DISCHARGE, STOP = 0xAA, 0xBB, 0xCC


@pytest.fixture
async def entry(
    hass: HomeAssistant,
    full_unit: MockModbusUnit,
    tmp_path: Path,
    request: pytest.FixtureRequest,
) -> AsyncGenerator[MockConfigEntry]:
    """Set up an inverter, and the blueprints where Home Assistant reads them.

    A test's own entry data comes in as the fixture's parameter.
    """
    hass.config.config_dir = str(tmp_path)
    for kind in ("script", "automation"):
        shutil.copytree(
            BLUEPRINTS / kind, tmp_path / "blueprints" / kind / "sungrow_modbus"
        )
    full_unit.holding[EMS] = SELF_CONSUMPTION
    full_unit.holding[COMMAND] = STOP
    # The feed-in limit's write scale is asked per firmware.
    for address, words in {
        2581: encode_string("SAPPHIRE-H_01011.95.14", 15),
        13249: encode_string("SAPPHIRE-H_B001.V000.P023", 15),
    }.items():
        full_unit.input[address] = words
    full_unit.holding[FEED_IN_SWITCH] = OFF
    full_unit.holding[FEED_IN_LIMIT] = 10000
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            CONF_HOST: "127.0.0.1",
            CONF_PORT: 5020,
            CONF_UNIT_ID: 1,
            **getattr(request, "param", {}),
        },
        unique_id=SERIAL,
        title="SH10RT",
    )
    entry.add_to_hass(hass)
    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit",
        return_value=full_unit,
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        yield entry


async def _settle(hass: HomeAssistant) -> None:
    """Let everything run that can.

    Not `async_block_till_done`, which would sit out a script's own wait, and
    not `asyncio.sleep`, whose clock the tests freeze.
    """
    wait = threading.Event().wait
    for _ in range(30):
        await hass.loop.run_in_executor(None, wait, 0.005)


def _device(hass: HomeAssistant) -> str:
    return next(
        device.id
        for device in dr.async_get(hass).devices
        if (DOMAIN, SERIAL) in device.identifiers
    )


async def _script(hass: HomeAssistant, blueprint: str, **inputs: Any) -> None:
    """Make a script from a blueprint and start it."""
    config = {
        "use_blueprint": {
            "path": f"sungrow_modbus/{blueprint}.yaml",
            "input": {"inverter": _device(hass), **inputs},
        }
    }
    assert await async_setup_component(hass, "persistent_notification", {})
    assert await async_setup_component(hass, "script", {"script": {"one": config}})
    await hass.services.async_call("script", "turn_on", {"entity_id": "script.one"})
    await _settle(hass)


async def _pass(
    hass: HomeAssistant, freezer: FrozenDateTimeFactory, seconds: float
) -> None:
    freezer.tick(seconds)
    async_fire_time_changed(hass)
    await _settle(hass)


def _writes(unit: MockModbusUnit) -> list[tuple[int, int]]:
    """Return a list that fills with every register written from here on."""
    writes: list[tuple[int, int]] = []
    unit.on_write(lambda event: writes.append((event.address, event.values[0])))
    return writes


@contextmanager
def _losing(unit: MockModbusUnit, address: int, times: int) -> Iterator[None]:
    """Lose the connection on the first writes to a register."""
    left = times
    write = unit.write_register

    async def lossy(target: int, value: int) -> None:
        nonlocal left
        if target == address and left:
            left -= 1
            raise ModbusConnectionError("Connection lost")
        await write(target, value)

    with patch.object(unit, "write_register", lossy):
        yield


def _notified(hass: HomeAssistant) -> list[str]:
    kept = persistent_notification._async_get_or_create_notifications(hass)
    return [" ".join(one["message"].split()) for one in kept.values()]


def _ended(hass: HomeAssistant) -> bool:
    return hass.states.get("script.one").state == "off"


@pytest.mark.parametrize("path", FILES, ids=lambda path: path.stem)
def test_home_assistant_accepts_the_blueprint(path: Path) -> None:
    from homeassistant.components.automation.config import AUTOMATION_BLUEPRINT_SCHEMA
    from homeassistant.components.blueprint import BLUEPRINT_SCHEMA
    from homeassistant.util.yaml import load_yaml_dict

    schemas = {
        "script": BLUEPRINT_SCHEMA,
        "automation": AUTOMATION_BLUEPRINT_SCHEMA,
    }
    kind = path.parent.name
    one = Blueprint(load_yaml_dict(path), expected_domain=kind, schema=schemas[kind])
    assert one.validate() is None
    assert one.metadata["source_url"].endswith(
        path.relative_to(BLUEPRINTS.parent.parent.parent).as_posix()
    )


@pytest.mark.parametrize(
    ("mode", "written"),
    [
        ("self_consumption", [(DISCHARGE_LIMIT, 500), (COMMAND, STOP), (EMS, 0)]),
        ("hold", [(DISCHARGE_LIMIT, 1), (COMMAND, STOP), (EMS, 0)]),
        ("charge", [(POWER, 1500), (COMMAND, CHARGE), (EMS, FORCED)]),
        (
            "discharge",
            [(DISCHARGE_LIMIT, 500), (POWER, 1500), (COMMAND, DISCHARGE), (EMS, 2)],
        ),
        ("bypass", [(COMMAND, STOP), (EMS, FORCED)]),
    ],
)
async def test_a_battery_mode_writes_its_settings_once_and_the_mode_last(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    full_unit: MockModbusUnit,
    mode: str,
    written: list[tuple[int, int]],
) -> None:
    writes = _writes(full_unit)
    await _script(hass, "battery_mode", mode=mode, power=1500)
    assert writes == written
    assert _ended(hass)
    assert not _notified(hass)


async def test_more_power_than_the_battery_takes_becomes_what_it_takes(
    hass: HomeAssistant, entry: MockConfigEntry, full_unit: MockModbusUnit
) -> None:
    most = hass.states.get("number.sh10rt_battery_forced_charge_discharge_power")
    await _script(hass, "battery_mode", mode="charge", power=50000)
    assert full_unit.holding[POWER] == most.attributes["max"] < 50000


async def test_a_charge_ends_in_self_consumption(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    full_unit: MockModbusUnit,
    freezer: FrozenDateTimeFactory,
) -> None:
    await _script(hass, "battery_mode", mode="charge", duration={"hours": 1})
    assert not _ended(hass)
    await _pass(hass, freezer, 3500)
    assert full_unit.holding[EMS] == FORCED
    await _pass(hass, freezer, 200)
    assert (full_unit.holding[EMS], full_unit.holding[COMMAND]) == (0, STOP)
    assert _ended(hass)
    assert not _notified(hass)


async def test_a_mode_chosen_meanwhile_outlives_the_charge(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    full_unit: MockModbusUnit,
    freezer: FrozenDateTimeFactory,
) -> None:
    await _script(hass, "battery_mode", mode="charge", duration={"hours": 1})
    await hass.services.async_call(
        "select",
        "select_option",
        {"entity_id": "select.sh10rt_ems_mode", "option": "external_ems"},
        blocking=True,
    )
    await _settle(hass)
    await _pass(hass, freezer, 31)
    assert _ended(hass)
    await _pass(hass, freezer, 3700)
    assert full_unit.holding[EMS] == 3


async def test_a_dongle_that_reads_the_old_mode_does_not_stop_the_clock(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    full_unit: MockModbusUnit,
    freezer: FrozenDateTimeFactory,
) -> None:
    """Through a WiNet-S a write that landed can read back as it was before."""
    writes = _writes(full_unit)
    full_unit.on_write(
        lambda event: (
            full_unit.holding.update({EMS: SELF_CONSUMPTION})
            if event.address == EMS
            else None
        )
    )
    await _script(hass, "battery_mode", mode="charge", duration={"hours": 1})
    assert writes[-1] == (EMS, FORCED)
    assert not _ended(hass)
    assert not _notified(hass)
    await _pass(hass, freezer, 61)
    await _pass(hass, freezer, 3000)
    assert writes[-1] == (EMS, FORCED)
    await _pass(hass, freezer, 600)
    assert writes[-1] == (EMS, SELF_CONSUMPTION)
    assert _ended(hass)


async def test_one_lost_write_is_written_again(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    full_unit: MockModbusUnit,
    freezer: FrozenDateTimeFactory,
) -> None:
    with _losing(full_unit, EMS, times=1):
        await _script(hass, "battery_mode", mode="charge")
        assert full_unit.holding[EMS] == SELF_CONSUMPTION
        await _pass(hass, freezer, 11)
    assert full_unit.holding[EMS] == FORCED
    assert _ended(hass)
    assert not _notified(hass)


async def test_a_mode_that_is_not_taken_is_undone_and_said(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    full_unit: MockModbusUnit,
    freezer: FrozenDateTimeFactory,
) -> None:
    with _losing(full_unit, EMS, times=3):
        await _script(hass, "battery_mode", mode="charge", duration={"hours": 1})
        for _ in range(3):
            await _pass(hass, freezer, 11)
    assert (full_unit.holding[EMS], full_unit.holding[COMMAND]) == (0, STOP)
    assert _ended(hass)
    (said,) = _notified(hass)
    assert "Charge could not be set" in said
    assert "set back to self-consumption" in said


async def test_a_charge_that_cannot_be_ended_is_said(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    full_unit: MockModbusUnit,
    freezer: FrozenDateTimeFactory,
) -> None:
    await _script(hass, "battery_mode", mode="charge", duration={"hours": 1})
    with _losing(full_unit, EMS, times=100):
        await _pass(hass, freezer, 3601)
        for _ in range(30):
            await _pass(hass, freezer, 11)
    assert _ended(hass)
    (said,) = _notified(hass)
    assert "may still be in that mode" in said


# `_2` is what Home Assistant numbered a second copy, `_inv_2` the slot of the
# YAML package's file for a second inverter.
@pytest.mark.parametrize("slot", ["_2", "_inv_2"])
async def test_the_ids_of_the_yaml_package_and_a_second_inverter_are_found(
    hass: HomeAssistant, entry: MockConfigEntry, full_unit: MockModbusUnit, slot: str
) -> None:
    registry = er.async_get(hass)
    for old, new in {
        "select.sh10rt_ems_mode": f"select.ems_mode{slot}",
        "select.sh10rt_battery_forced_charge_discharge": (
            f"select.battery_forced_charge_discharge{slot}"
        ),
        "number.sh10rt_battery_forced_charge_discharge_power": (
            f"number.battery_forced_charge_discharge_power{slot}"
        ),
        "number.sh10rt_battery_max_discharging_power": (
            f"number.battery_max_discharge_power{slot}"
        ),
    }.items():
        registry.async_update_entity(old, new_entity_id=new)
    await _settle(hass)
    await _script(hass, "battery_mode", mode="discharge")
    assert (full_unit.holding[EMS], full_unit.holding[COMMAND]) == (FORCED, DISCHARGE)


async def test_a_renamed_entity_writes_nothing_until_it_is_chosen(
    hass: HomeAssistant, entry: MockConfigEntry, full_unit: MockModbusUnit
) -> None:
    er.async_get(hass).async_update_entity(
        "select.sh10rt_ems_mode", new_entity_id="select.cellar"
    )
    await _settle(hass)
    writes = _writes(full_unit)
    await _script(hass, "battery_mode", mode="charge")
    assert writes == []
    assert "has no EMS mode" in _notified(hass)[0]


async def test_a_renamed_entity_that_was_chosen_is_used(
    hass: HomeAssistant, entry: MockConfigEntry, full_unit: MockModbusUnit
) -> None:
    er.async_get(hass).async_update_entity(
        "select.sh10rt_ems_mode", new_entity_id="select.cellar"
    )
    await _settle(hass)
    await _script(hass, "battery_mode", mode="charge", ems_mode_entity="select.cellar")
    assert full_unit.holding[EMS] == FORCED


@pytest.mark.parametrize(
    ("limit", "stored"),
    [
        ({"limit": "no_feed_in"}, 0),
        ({"limit": "power", "power": 3000}, 3000),
        ({"limit": "power", "power": 90000}, 10000),
        ({"limit": "maximum"}, 10000),
    ],
)
async def test_the_feed_in_limit_is_switched_on_and_set(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    full_unit: MockModbusUnit,
    limit: dict[str, Any],
    stored: int,
) -> None:
    writes = _writes(full_unit)
    await _script(hass, "feed_in_limit", **limit)
    assert writes[0] == (FEED_IN_SWITCH, ON)
    assert full_unit.holding[FEED_IN_LIMIT] == stored
    assert _ended(hass)
    assert not _notified(hass)


@pytest.mark.parametrize("blueprint", ["feed_in_limit", "grid_import_limit"])
async def test_a_limit_the_inverter_lacks_is_said(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    full_unit: MockModbusUnit,
    blueprint: str,
) -> None:
    registry = er.async_get(hass)
    if registry.async_get("number.sh10rt_feed_in_limit"):
        registry.async_remove("number.sh10rt_feed_in_limit")
    writes = _writes(full_unit)
    inputs = {"limit": "no_feed_in"} if blueprint == "feed_in_limit" else {}
    await _script(hass, blueprint, **inputs)
    assert writes == []
    assert "can be set" in " ".join(_notified(hass)[0].split())


async def test_the_grid_import_limit_is_set_within_what_it_takes(
    hass: HomeAssistant, entry: MockConfigEntry
) -> None:
    """On the entity alone: this inverter's firmware has no such control."""
    calls = async_mock_service(hass, "number", "set_value")
    hass.states.async_set("number.any", "4000", {"min": 10, "max": 50000})
    await _script(hass, "grid_import_limit", power=4000, limit_entity="number.any")
    assert [call.data["value"] for call in calls] == [4000]
    assert _ended(hass)


# The integration's own id, the YAML package's, a second copy's and a second
# inverter's slot. No legacy entity carries this name, so the pattern is held
# here and not by `test_an_id_pattern_finds_every_slot_of_the_yaml_package`.
@pytest.mark.parametrize(
    "entity_id",
    [
        "number.sh10rt_grid_import_limit",
        "number.grid_import_limit",
        "number.grid_import_limit_2",
        "number.grid_import_limit_inv_2",
    ],
)
async def test_the_grid_import_limit_is_found_by_its_id(
    hass: HomeAssistant, entry: MockConfigEntry, entity_id: str
) -> None:
    registry = er.async_get(hass)
    domain, object_id = entity_id.split(".")
    for platform, name in (("sensor", object_id), (domain, object_id)):
        # The reading of the same name comes first and is not the control.
        registry.async_get_or_create(
            platform,
            DOMAIN,
            f"{SERIAL}_{platform}_import_limit_stand_in",
            suggested_object_id=name,
            config_entry=entry,
            device_id=_device(hass),
        )
    assert registry.async_get(entity_id)
    hass.states.async_set(entity_id, "5000", {"min": 10, "max": 50000})
    calls = async_mock_service(hass, "number", "set_value")
    await _script(hass, "grid_import_limit", power=4000)
    assert [(call.data["entity_id"], call.data["value"]) for call in calls] == [
        ([entity_id], 4000)
    ]
    assert not _notified(hass)


async def test_a_number_of_another_name_is_not_the_grid_import_limit(
    hass: HomeAssistant, entry: MockConfigEntry
) -> None:
    er.async_get(hass).async_get_or_create(
        "number",
        DOMAIN,
        f"{SERIAL}_import_limit_stand_in",
        suggested_object_id="sh10rt_grid_import_limit_ramp",
        config_entry=entry,
        device_id=_device(hass),
    )
    calls = async_mock_service(hass, "number", "set_value")
    await _script(hass, "grid_import_limit", power=4000)
    assert calls == []
    assert "can be set" in " ".join(_notified(hass)[0].split())


async def _price(hass: HomeAssistant, value: float) -> None:
    hass.states.async_set("sensor.price", str(value))
    await _settle(hass)


async def _watch_the_price(hass: HomeAssistant, **inputs: Any) -> None:
    config = {
        "use_blueprint": {
            "path": "sungrow_modbus/negative_export_price.yaml",
            "input": {
                "inverter": _device(hass),
                "price": "sensor.price",
                **inputs,
            },
        }
    }
    await _price(hass, 5)
    assert await async_setup_component(hass, "persistent_notification", {})
    assert await async_setup_component(hass, "automation", {"automation": [config]})
    await _settle(hass)


async def test_nothing_is_fed_in_below_the_price_and_the_limit_comes_back(
    hass: HomeAssistant, entry: MockConfigEntry, full_unit: MockModbusUnit
) -> None:
    await _watch_the_price(hass, normal_limit=6000)
    assert full_unit.holding[FEED_IN_LIMIT] == 10000
    await _price(hass, -1)
    assert full_unit.holding[FEED_IN_LIMIT] == 0
    writes = _writes(full_unit)
    await _price(hass, -2)
    assert writes == []
    await _price(hass, 0)
    assert writes == []
    await _price(hass, 1)
    assert full_unit.holding[FEED_IN_LIMIT] == 6000


async def test_a_start_leaves_a_switched_off_feed_in_limitation_off(
    hass: HomeAssistant, entry: MockConfigEntry, full_unit: MockModbusUnit
) -> None:
    await _watch_the_price(hass)
    writes = _writes(full_unit)
    hass.bus.async_fire(EVENT_HOMEASSISTANT_STARTED)
    await _settle(hass)
    assert writes == []
    assert full_unit.holding[FEED_IN_SWITCH] == OFF


async def test_a_start_sets_a_limit_below_the_maximum_though_it_was_off(
    hass: HomeAssistant, entry: MockConfigEntry, full_unit: MockModbusUnit
) -> None:
    await _watch_the_price(hass, normal_limit=6000)
    hass.bus.async_fire(EVENT_HOMEASSISTANT_STARTED)
    await _settle(hass)
    assert full_unit.holding[FEED_IN_SWITCH] == ON
    assert full_unit.holding[FEED_IN_LIMIT] == 6000


async def test_the_inverter_stops_below_the_price_and_starts_above_it(
    hass: HomeAssistant, entry: MockConfigEntry, full_unit: MockModbusUnit
) -> None:
    full_unit.on_write(
        lambda event: (
            full_unit.input.update({12999: 1 if event.values[0] == 0xCE else 0})
            if event.address == START_STOP
            else None
        )
    )
    await _watch_the_price(hass, reaction="stop")
    await _price(hass, -1)
    assert full_unit.holding[START_STOP] == 0xCE
    assert hass.states.get("sensor.sh10rt_running_state").state.lower() == "stop"
    await _price(hass, 1)
    assert full_unit.holding[START_STOP] == 0xCF
    assert not _notified(hass)


async def test_a_start_of_home_assistant_starts_an_inverter_left_in_key_stop(
    hass: HomeAssistant, entry: MockConfigEntry, full_unit: MockModbusUnit
) -> None:
    # An SH10RT reads Key stop after the stop command, not Stop (wiki: register 13000).
    full_unit.on_write(
        lambda event: (
            full_unit.input.update({12999: 0x0002 if event.values[0] == 0xCE else 0})
            if event.address == START_STOP
            else None
        )
    )
    await _watch_the_price(hass, reaction="stop")
    await _price(hass, -1)
    assert hass.states.get("sensor.sh10rt_running_state").state == "key_stop"
    # The price comes back while Home Assistant is down.
    await hass.services.async_call(
        "automation", "turn_off", {"entity_id": "all"}, blocking=True
    )
    await _price(hass, 1)
    await hass.services.async_call(
        "automation", "turn_on", {"entity_id": "all"}, blocking=True
    )
    hass.bus.async_fire(EVENT_HOMEASSISTANT_STARTED)
    await _settle(hass)
    assert full_unit.holding[START_STOP] == 0xCF


# The device's name in front, the id the YAML package gave the state and a
# second inverter's slot of it: the ids an entry that migrated has.
@pytest.mark.parametrize(
    "entry", [{CONF_ENTITY_IDS: ENTITY_IDS_MIGRATE}], indirect=True
)
@pytest.mark.parametrize(
    "state_id",
    [
        "sensor.sh10rt_running_state",
        "sensor.sungrow_inverter_state",
        "sensor.sungrow_inverter_state_inv_2",
    ],
)
async def test_a_start_starts_an_inverter_whose_state_is_the_yaml_packages_text(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    full_unit: MockModbusUnit,
    state_id: str,
) -> None:
    if state_id != "sensor.sh10rt_running_state":
        er.async_get(hass).async_update_entity(
            "sensor.sh10rt_running_state", new_entity_id=state_id
        )
        await _settle(hass)
    full_unit.on_write(
        lambda event: (
            full_unit.input.update({12999: 0x0002 if event.values[0] == 0xCE else 0})
            if event.address == START_STOP
            else None
        )
    )
    await _watch_the_price(hass, reaction="stop")
    await _price(hass, -1)
    assert hass.states.get(state_id).state == "Key stop"
    await hass.services.async_call(
        "automation", "turn_off", {"entity_id": "all"}, blocking=True
    )
    await _price(hass, 1)
    await hass.services.async_call(
        "automation", "turn_on", {"entity_id": "all"}, blocking=True
    )
    hass.bus.async_fire(EVENT_HOMEASSISTANT_STARTED)
    await _settle(hass)
    assert full_unit.holding[START_STOP] == 0xCF


async def test_a_second_inverters_feed_in_limit_is_found(
    hass: HomeAssistant, entry: MockConfigEntry, full_unit: MockModbusUnit
) -> None:
    registry = er.async_get(hass)
    for old, new in {
        "number.sh10rt_feed_in_limit": "number.export_power_limit_inv_2",
        "switch.sh10rt_feed_in_limit_mode": "switch.export_power_limit_inv_2",
    }.items():
        registry.async_update_entity(old, new_entity_id=new)
    await _settle(hass)
    await _script(hass, "feed_in_limit", limit="power", power=3000)
    assert not _notified(hass)
    assert full_unit.holding[FEED_IN_LIMIT] == 3000


@pytest.mark.parametrize("path", FILES, ids=lambda path: path.stem)
def test_an_id_pattern_finds_every_slot_of_the_yaml_package(path: Path) -> None:
    """Each id a blueprint looks for is found in a second inverter's slot too."""
    patterns = re.findall(r"select\('match', '([^']+)'\)", path.read_text())
    assert patterns
    for pattern in patterns:
        for suffix in LEGACY_SUFFIXES:
            assert sum(
                bool(re.match(pattern, entity_id))
                for entity_id in legacy_entity_ids(suffix)
            ) == sum(
                bool(re.match(pattern, entity_id)) for entity_id in legacy_entity_ids()
            ), (pattern, suffix)


# -- installing them, and the scripts the dashboard makes ------------------------


@pytest.fixture
async def bare(hass: HomeAssistant, tmp_path: Path) -> Path:
    """Return the blueprint folder of a Home Assistant that has none of ours."""
    hass.config.config_dir = str(tmp_path)
    assert await async_setup_component(hass, "script", {"script": {}})
    assert await async_setup_component(hass, "automation", {})
    await hass.async_block_till_done()
    return tmp_path / "blueprints"


def _installed(folder: Path) -> set[str]:
    return {
        path.relative_to(folder).as_posix()
        for path in folder.glob("*/sungrow_modbus/*.yaml")
    }


ALL = {f"{path.parent.name}/sungrow_modbus/{path.name}" for path in FILES}


async def test_nothing_is_written_until_it_is_asked_for(
    hass: HomeAssistant, bare: Path
) -> None:
    await modes.async_refresh(hass)
    assert _installed(bare) == set()
    await modes.async_install(hass)
    assert _installed(bare) == ALL
    for kind in (script, automation):
        found = await kind.async_get_blueprints(hass).async_get_blueprints()
        ours = {p: one for p, one in found.items() if p.startswith("sungrow_modbus/")}
        assert ours
        assert all(isinstance(one, Blueprint) for one in ours.values()), ours


async def test_an_update_refreshes_what_is_unchanged_and_nothing_else(
    hass: HomeAssistant, bare: Path, tmp_path: Path
) -> None:
    await modes.async_install(hass)
    folder = bare / "script" / "sungrow_modbus"
    current = (folder / "battery_mode.yaml").read_text(encoding="utf-8")
    edited = (folder / "feed_in_limit.yaml").read_text(encoding="utf-8") + "\n# mine\n"
    (folder / "feed_in_limit.yaml").write_text(edited, encoding="utf-8")
    (folder / "grid_import_limit.yaml").unlink()

    # The next version, with another text in each.
    newer = tmp_path / "newer"
    shutil.copytree(BLUEPRINTS, newer)
    for path in newer.glob("*/*.yaml"):
        text = path.read_text(encoding="utf-8")
        path.write_text(text.replace("author: mkaiser", "author: newer"), "utf-8")
    with patch.object(modes, "DIRECTORY", newer):
        await modes.async_refresh(hass)

    refreshed = (folder / "battery_mode.yaml").read_text(encoding="utf-8")
    assert refreshed == current.replace("author: mkaiser", "author: newer")
    assert (folder / "feed_in_limit.yaml").read_text(encoding="utf-8") == edited
    assert not (folder / "grid_import_limit.yaml").exists()

    await modes.async_install(hass)
    assert (folder / "grid_import_limit.yaml").exists()
    assert (folder / "feed_in_limit.yaml").read_text(encoding="utf-8") == edited


async def test_the_dashboard_sees_this_inverters_scripts_alone(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    hass_ws_client: Any,
    hass_read_only_access_token: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def made(device: str, folder: str = "sungrow_modbus") -> dict[str, Any]:
        return {
            "use_blueprint": {
                "path": f"{folder}/battery_mode.yaml",
                "input": {"inverter": device, "mode": "hold"},
            }
        }

    config = Path(hass.config.config_dir) / "blueprints" / "script"
    shutil.copytree(config / "sungrow_modbus", config / "mkaiser")
    device = _device(hass)
    scripts = {
        "ours": made(device),
        "imported": made(device, "mkaiser"),
        "elsewhere": made("another"),
        "plain": {"sequence": []},
    }
    assert await async_setup_component(hass, "script", {"script": scripts})
    assert await async_setup_component(hass, "config", {})
    await hass.async_block_till_done()
    ask = {"type": "sungrow_modbus/modes", "device_id": device}

    # Asked on the event loop, where listing a folder blocks Home Assistant.
    monkeypatch.setattr(modes, "DIRECTORY", None)
    client = await hass_ws_client(hass)
    await client.send_json_auto_id(ask)
    result = (await client.receive_json())["result"]
    assert result["available"]
    assert [one["id"] for one in result["scripts"]] == ["ours", "imported"]
    assert result["scripts"][0]["inputs"]["mode"] == "hold"

    plain = await hass_ws_client(hass, hass_read_only_access_token)
    for kind in ("sungrow_modbus/modes", "sungrow_modbus/modes/install"):
        await plain.send_json_auto_id({**ask, "type": kind})
        assert (await plain.receive_json())["error"]["code"] == "unauthorized"
