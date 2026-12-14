"""A one-off battery charge the inverter ends by itself (#808).

External EMS (13050 = 3) with a charge command (13051 = 0xAA) at a power
(13052), under a heartbeat (13080) of the duration. Watched on the
maintainer's SH10RT on P020: 1000 W asked, 1000 W charged, 13080 took 900,
and at 0 the inverter returned to self-consumption and cleared the command
and its power itself (wiki: register-13080). What is held here: the words and
their order, and every refusal -- each is a house that would otherwise come
back to something its owner did not set.
"""

from __future__ import annotations

from typing import Any
from unittest.mock import patch

from modbus_connection.mock import MockModbusUnit
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus.const import CONF_UNIT_ID, DOMAIN
from homeassistant.const import ATTR_DEVICE_ID, CONF_HOST, CONF_PORT
from homeassistant.core import Context, HomeAssistant
from homeassistant.exceptions import ServiceValidationError, Unauthorized
from homeassistant.helpers import device_registry as dr

from .conftest import SERIAL, encode_string

ENTRY_DATA = {CONF_HOST: "127.0.0.1", CONF_PORT: 5020, CONF_UNIT_ID: 1}

#: Protocol addresses, one below the registers 13050, 13051, 13052 and 13080.
EMS, COMMAND, POWER, HEARTBEAT = 13049, 13050, 13051, 13079
#: Protocol address of 13250, the firmware string the action is granted by.
INVERTER_FIRMWARE_ADDRESS = 13249
WATCHED = "SAPPHIRE-H_B001.V000.P020"
UNWATCHED = "SAPPHIRE-H_B001.V000.P023"


async def _setup(
    hass: HomeAssistant, unit: MockModbusUnit, firmware: str = WATCHED
) -> MockConfigEntry:
    unit.input[INVERTER_FIRMWARE_ADDRESS] = encode_string(firmware, 15)
    unit.holding |= {EMS: 0, COMMAND: 0xCC, POWER: 0, HEARTBEAT: 0}
    entry = MockConfigEntry(
        domain=DOMAIN, data=ENTRY_DATA, unique_id=SERIAL, title="SH10RT"
    )
    entry.add_to_hass(hass)
    with patch("custom_components.sungrow_modbus.async_get_unit", return_value=unit):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    return entry


def _device_id(hass: HomeAssistant, entry: MockConfigEntry) -> str:
    device = dr.async_get(hass).async_get_device_by_identifier(
        (DOMAIN, SERIAL), entry.entry_id
    )
    assert device is not None
    return device.id


async def _charge(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    context: Context | None = None,
    **data: Any,
) -> None:
    await hass.services.async_call(
        DOMAIN,
        "charge_battery",
        {
            ATTR_DEVICE_ID: _device_id(hass, entry),
            "power": 1000,
            "duration": {"minutes": 15},
            **data,
        },
        blocking=True,
        context=context,
    )


async def test_the_charge_is_written_as_watched(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """Power and command before the mode, the heartbeat last, as on P020."""
    entry = await _setup(hass, sungrow_unit)
    written: list[tuple[int, int]] = []
    sungrow_unit.on_write(
        lambda event: written.extend(
            (event.address + i, word) for i, word in enumerate(event.values)
        )
    )

    await _charge(hass, entry)

    assert [w for w in written if w[0] in (EMS, COMMAND, POWER, HEARTBEAT)] == [
        (POWER, 1000),
        (COMMAND, 0xAA),
        (EMS, 3),
        (HEARTBEAT, 900),
    ]


async def test_ending_it_leaves_one_second(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """The inverter then ends it as it ends any: self-consumption, cleared."""
    entry = await _setup(hass, sungrow_unit)
    await _charge(hass, entry)

    await hass.services.async_call(
        DOMAIN,
        "end_battery_charge",
        {ATTR_DEVICE_ID: _device_id(hass, entry)},
        blocking=True,
    )

    assert sungrow_unit.holding[HEARTBEAT] == 1


async def test_ending_without_a_charge_writes_nothing(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    entry = await _setup(hass, sungrow_unit)

    await hass.services.async_call(
        DOMAIN,
        "end_battery_charge",
        {ATTR_DEVICE_ID: _device_id(hass, entry)},
        blocking=True,
    )

    assert sungrow_unit.holding[HEARTBEAT] == 0


async def test_an_energy_manager_s_external_ems_is_left_alone(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """External EMS this Home Assistant did not start is not its to end."""
    entry = await _setup(hass, sungrow_unit)
    sungrow_unit.holding |= {EMS: 3, HEARTBEAT: 600}
    await entry.runtime_data.coordinators["fast_holding"].async_refresh()

    with pytest.raises(ServiceValidationError) as raised:
        await hass.services.async_call(
            DOMAIN,
            "end_battery_charge",
            {ATTR_DEVICE_ID: _device_id(hass, entry)},
            blocking=True,
        )

    assert raised.value.translation_key == "charge_not_ours"
    assert sungrow_unit.holding[HEARTBEAT] == 600


async def test_only_from_self_consumption(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """The inverter falls back to self-consumption, not to a forced mode."""
    entry = await _setup(hass, sungrow_unit)
    sungrow_unit.holding[EMS] = 2
    await entry.runtime_data.coordinators["fast_holding"].async_refresh()

    with pytest.raises(ServiceValidationError) as raised:
        await _charge(hass, entry)

    assert raised.value.translation_key == "charge_needs_self_consumption"
    assert sungrow_unit.holding[COMMAND] == 0xCC


async def test_not_on_firmware_nobody_watched(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    entry = await _setup(hass, sungrow_unit, UNWATCHED)

    with pytest.raises(ServiceValidationError) as raised:
        await _charge(hass, entry)

    assert raised.value.translation_key == "timed_charge_unconfirmed"
    assert sungrow_unit.holding[EMS] == 0


@pytest.mark.parametrize("duration", [{"seconds": 5}, {"seconds": 1001}])
async def test_the_duration_is_the_heartbeat_s_range(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit, duration: dict
) -> None:
    """Up to 1000 s, the range V1.1.17 gives 13080."""
    entry = await _setup(hass, sungrow_unit)

    with pytest.raises(Exception, match=r"duration|value"):
        await _charge(hass, entry, duration=duration)

    assert sungrow_unit.holding[EMS] == 0


async def test_a_read_only_user_may_not(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit, hass_read_only_user: Any
) -> None:
    """Whoever may change this device's settings may; a read-only login not."""
    entry = await _setup(hass, sungrow_unit)

    with pytest.raises(Unauthorized):
        await _charge(hass, entry, context=Context(user_id=hass_read_only_user.id))

    assert sungrow_unit.holding[EMS] == 0
