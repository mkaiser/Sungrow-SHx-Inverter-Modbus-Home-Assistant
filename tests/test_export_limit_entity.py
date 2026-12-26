"""The export limit entity writes at the scale its own inverter measured.

Register 13074 multiplies a written word by ten at three houses and stores it
as handed at fwitten's pair. The library's field divides by ten for everyone,
so the entity asks the inverter once --
`sungrow_modbus.hybrid_inverter.export_scale` -- keeps the answer in the
entry, and writes the raw word itself.

The double here is the firmware as measured, not as the probe reasons about
it: the multiply happens **before** the range check, a refusal is exception
0x04 and leaves the register alone, and with feed-in limitation off a write
is ignored without an exception.
"""

from __future__ import annotations

from unittest.mock import patch

from modbus_connection import IllegalDataValueError
from modbus_connection.mock import MockModbusUnit
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus.const import (
    CONF_EXPORT_WRITE_SCALE,
    CONF_EXPORT_WRITE_SCALE_FIRMWARE,
    CONF_EXPORT_WRITE_SCALE_PROBE,
    CONF_UNIT_ID,
    DOMAIN,
)
from custom_components.sungrow_modbus.diagnosis_document import async_build
from homeassistant.components.number import (
    ATTR_VALUE,
    DOMAIN as NUMBER_DOMAIN,
    SERVICE_SET_VALUE,
)
from homeassistant.const import ATTR_ENTITY_ID, CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError

from .conftest import SERIAL, encode_string

ENTRY_DATA = {CONF_HOST: "127.0.0.1", CONF_PORT: 5020, CONF_UNIT_ID: 1}

LIMIT_ENTITY = "number.sh10rt_feed_in_limit"

# Protocol addresses, one below the specification's register numbers.
LIMIT = 13073  # reg 13074
MODE = 13086  # reg 13087
MINIMUM = 5621  # reg 5622, input, tens of watts
MAXIMUM = 5622  # reg 5623, input, tens of watts

VERSION_1 = 2581  # reg 2582, the ARM firmware version string
INVERTER_FIRMWARE = 13249  # reg 13250, the inverter firmware version string

#: The firmware every entry here runs unless a test says otherwise.
FIRMWARE = "SAPPHIRE-H_01011.95.14"
INVERTER = "SAPPHIRE-H_B001.V000.P023"

ON, OFF = 0xAA, 0x55


def _firmware(
    unit: MockModbusUnit, *, multiplies: bool, stores_while_off: bool = False
):
    """Return a `write_register` that behaves like one of the measured firmwares.

    B001 ignores a write while feed-in limitation is off; P073 stores it (#817).
    """

    async def write_register(address: int, value: int) -> None:
        if address == MODE:
            unit.holding[MODE] = value
            return
        if address != LIMIT:
            unit.holding[address] = value
            return
        if unit.holding[MODE] != ON and not stores_while_off:
            return  # ignored, and silently
        stored = value * 10 if multiplies else value
        minimum = unit.input[MINIMUM] * 10
        maximum = unit.input[MAXIMUM] * 10
        if not minimum <= stored <= maximum:
            raise IllegalDataValueError(0x04)
        unit.holding[LIMIT] = stored

    return write_register


async def _setup(
    hass: HomeAssistant,
    unit: MockModbusUnit,
    *,
    held: int,
    minimum: int,
    maximum: int,
    mode: int,
    data: dict | None = None,
    firmware: str | None = FIRMWARE,
    inverter_firmware: str | None = INVERTER,
) -> MockConfigEntry:
    """Set an entry up; a firmware string of None is left unread."""
    unit.holding[LIMIT] = held
    unit.holding[MODE] = mode
    if firmware is not None:
        unit.input[VERSION_1] = encode_string(firmware, 11)
    if inverter_firmware is not None:
        unit.input[INVERTER_FIRMWARE] = encode_string(inverter_firmware, 15)
    unit.input[MINIMUM] = minimum // 10
    unit.input[MAXIMUM] = maximum // 10
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={**ENTRY_DATA, **(data or {})},
        unique_id=SERIAL,
        title="SH10RT",
    )
    entry.add_to_hass(hass)
    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit", return_value=unit
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    return entry


async def _set(hass: HomeAssistant, value: float) -> None:
    await hass.services.async_call(
        NUMBER_DOMAIN,
        SERVICE_SET_VALUE,
        {ATTR_ENTITY_ID: LIMIT_ENTITY, ATTR_VALUE: value},
        blocking=True,
    )


@pytest.mark.parametrize(
    ("house", "multiplies", "held", "minimum", "maximum", "mode", "asked", "factor"),
    [
        # bar12, 2026-10-10: limitation off, limit at the 10 kW maximum, so
        # the probe may lift the mode for its one write. Refused: times ten.
        ("bar12", True, 10000, 0, 10000, OFF, 9000, 10),
        # fwitten's slave, 2026-09-25: limitation on, cluster-sized bounds.
        ("fwitten slave", False, 11880, 11880, 24990, ON, 12000, 1),
    ],
)
async def test_the_first_write_measures_and_then_sets_what_was_asked(
    hass: HomeAssistant,
    sungrow_unit: MockModbusUnit,
    house,
    multiplies,
    held,
    minimum,
    maximum,
    mode,
    asked,
    factor,
) -> None:
    """The register holds what was asked, on either firmware.

    At fwitten the constant divide sends a tenth of the asked word, which that
    firmware stores as a tenth of the watts -- or refuses outright against an
    11880 W minimum. That is what this exists to stop.
    """
    entry = await _setup(
        hass, sungrow_unit, held=held, minimum=minimum, maximum=maximum, mode=mode
    )
    if mode == OFF:
        # The register ignores writes while limitation is off; the user
        # switches it on, as they would to use the limit at all.
        sungrow_unit.holding[MODE] = ON
    with (
        patch.object(
            type(sungrow_unit),
            "write_register",
            side_effect=_firmware(sungrow_unit, multiplies=multiplies),
        ),
        patch.object(hass.config_entries, "async_reload") as reload,
    ):
        await _set(hass, asked)
        await hass.async_block_till_done()

    assert entry.data[CONF_EXPORT_WRITE_SCALE] == factor, house
    # Measured on both strings, so a change in either measures again.
    assert entry.data[CONF_EXPORT_WRITE_SCALE_FIRMWARE] == [FIRMWARE, INVERTER]
    assert sungrow_unit.holding[LIMIT] == asked, house
    assert float(hass.states.get(LIMIT_ENTITY).state) == asked
    # Storing the factor is an entry update, and the update listener reloads
    # on those -- which here would tear the entity down under its own write.
    reload.assert_not_called()


@pytest.mark.parametrize(
    ("multiplies", "asked", "lands", "factor"),
    [
        # Above a tenth of the maximum the limit asked for is itself the probe.
        (False, 15000, 15000, 1),
        (False, 1510, 1510, 1),
        (True, 15000, 15000, 10),
        # At a tenth or less both firmwares take the word: P023 is measured to
        # multiply (`WRITE_SCALE_ON_FIRMWARE`), so it divides.
        (False, 1500, 150, None),
        (True, 1500, 1500, None),
    ],
)
async def test_a_limit_set_from_zero_is_asked_with_itself(
    hass: HomeAssistant,
    sungrow_unit: MockModbusUnit,
    multiplies: bool,
    asked: int,
    lands: int,
    factor: int | None,
) -> None:
    """A house held at 0 W has no word that changes nothing (T-230)."""
    entry = await _setup(hass, sungrow_unit, held=0, minimum=0, maximum=15000, mode=ON)
    with (
        patch.object(
            type(sungrow_unit),
            "write_register",
            side_effect=_firmware(sungrow_unit, multiplies=multiplies),
        ),
        patch("sungrow_modbus.hybrid_inverter.export_scale.ASK_PAUSE", 0),
    ):
        await _set(hass, asked)
        await hass.async_block_till_done()

    assert sungrow_unit.holding[LIMIT] == lands
    assert entry.data.get(CONF_EXPORT_WRITE_SCALE) == factor


async def test_the_probe_lifts_the_mode_only_for_its_write_and_puts_it_back(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """bar12's case exactly: off, at the maximum, and left off afterwards."""
    entry = await _setup(
        hass, sungrow_unit, held=10000, minimum=0, maximum=10000, mode=OFF
    )
    writes: list[tuple[int, int]] = []
    firmware = _firmware(sungrow_unit, multiplies=True)

    async def recording(address: int, value: int) -> None:
        writes.append((address, value))
        await firmware(address, value)

    with patch.object(type(sungrow_unit), "write_register", side_effect=recording):
        await _set(hass, 10000)

    assert entry.data[CONF_EXPORT_WRITE_SCALE] == 10
    assert sungrow_unit.holding[MODE] == OFF
    # Lift, the probe's held word (refused, and asked three times before
    # that is believed), put the mode back, then the user's own write --
    # which the inverter ignores, because the user has left limitation off.
    # The entity does not switch it on for them.
    assert writes == [
        (MODE, ON),
        (LIMIT, 10000),
        (LIMIT, 10000),
        (LIMIT, 10000),
        (MODE, OFF),
        (LIMIT, 1000),
    ]
    assert sungrow_unit.holding[LIMIT] == 10000


async def test_a_measured_factor_is_used_without_asking_again(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """One probe per inverter: the second write is one write."""
    await _setup(
        hass,
        sungrow_unit,
        held=11880,
        minimum=11880,
        maximum=24990,
        mode=ON,
        data={
            CONF_EXPORT_WRITE_SCALE: 1,
            CONF_EXPORT_WRITE_SCALE_FIRMWARE: [FIRMWARE, INVERTER],
        },
    )
    writes: list[tuple[int, int]] = []
    firmware = _firmware(sungrow_unit, multiplies=False)

    async def recording(address: int, value: int) -> None:
        writes.append((address, value))
        await firmware(address, value)

    with patch.object(type(sungrow_unit), "write_register", side_effect=recording):
        await _set(hass, 20000)

    assert writes == [(LIMIT, 20000)]
    assert sungrow_unit.holding[LIMIT] == 20000


async def test_an_unanswered_probe_writes_at_its_firmwares_factor_and_asks_next_time(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """A zero-export house: no word tells the firmwares apart, so none is sent.

    P023 is measured to multiply (`export_scale.WRITE_SCALE_ON_FIRMWARE`), so
    the write divides; the factor is not stored, so a later write -- with a
    held value that allows asking -- gets the device's own answer.
    """
    entry = await _setup(hass, sungrow_unit, held=0, minimum=0, maximum=10000, mode=ON)
    writes: list[tuple[int, int]] = []
    firmware = _firmware(sungrow_unit, multiplies=True)

    async def recording(address: int, value: int) -> None:
        writes.append((address, value))
        await firmware(address, value)

    with patch.object(type(sungrow_unit), "write_register", side_effect=recording):
        await _set(hass, 1000)

    assert writes == [(LIMIT, 100)]
    assert sungrow_unit.holding[LIMIT] == 1000
    assert CONF_EXPORT_WRITE_SCALE not in entry.data


async def test_a_failed_read_writes_nothing_and_says_so(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """Guessing a factor when the bounds cannot be read would be guessing at a house."""
    entry = await _setup(
        hass, sungrow_unit, held=10000, minimum=0, maximum=10000, mode=ON
    )
    writes: list[tuple[int, int]] = []

    async def recording(address: int, value: int) -> None:
        writes.append((address, value))

    with (
        patch(
            "sungrow_modbus.hybrid_inverter.export_scale._word",
            side_effect=IllegalDataValueError(0x02),
        ),
        patch.object(type(sungrow_unit), "write_register", side_effect=recording),
        pytest.raises(HomeAssistantError, match="write scale"),
    ):
        await _set(hass, 5000)

    assert writes == []
    assert CONF_EXPORT_WRITE_SCALE not in entry.data


async def test_a_factor_from_other_firmware_is_measured_again(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """#763: a firmware update changed how this register is written.

    Stored as 1:1 on 95.03, running 95.14 now, and 95.14 multiplies: trusting
    the stored factor would set ten times what was asked.
    """
    entry = await _setup(
        hass,
        sungrow_unit,
        held=10000,
        minimum=0,
        maximum=10000,
        mode=ON,
        data={
            CONF_EXPORT_WRITE_SCALE: 1,
            CONF_EXPORT_WRITE_SCALE_FIRMWARE: ["SAPPHIRE-H_01011.95.03", INVERTER],
        },
        firmware="SAPPHIRE-H_01011.95.14",
    )
    with (
        patch.object(
            type(sungrow_unit),
            "write_register",
            side_effect=_firmware(sungrow_unit, multiplies=True),
        ),
        patch.object(hass.config_entries, "async_reload") as reload,
    ):
        await _set(hass, 600)
        await hass.async_block_till_done()

    assert entry.data[CONF_EXPORT_WRITE_SCALE] == 10
    assert entry.data[CONF_EXPORT_WRITE_SCALE_FIRMWARE] == [
        "SAPPHIRE-H_01011.95.14",
        INVERTER,
    ]
    assert sungrow_unit.holding[LIMIT] == 600
    reload.assert_not_called()


async def test_a_change_in_13250_alone_measures_again(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """The two strings move independently, and times ten follows 13250's B001.

    2582 unchanged, 13250 updated from 95.03's 1:1 to a B001 that multiplies:
    keyed on 2582 alone, the stored 1 would set ten times what was asked.
    """
    entry = await _setup(
        hass,
        sungrow_unit,
        held=10000,
        minimum=0,
        maximum=10000,
        mode=ON,
        data={
            CONF_EXPORT_WRITE_SCALE: 1,
            CONF_EXPORT_WRITE_SCALE_FIRMWARE: [FIRMWARE, "SAPPHIRE-H_03011.95.03"],
        },
    )
    with (
        patch.object(
            type(sungrow_unit),
            "write_register",
            side_effect=_firmware(sungrow_unit, multiplies=True),
        ),
        patch.object(hass.config_entries, "async_reload"),
    ):
        await _set(hass, 600)
        await hass.async_block_till_done()

    assert entry.data[CONF_EXPORT_WRITE_SCALE] == 10
    assert entry.data[CONF_EXPORT_WRITE_SCALE_FIRMWARE] == [FIRMWARE, INVERTER]
    assert sungrow_unit.holding[LIMIT] == 600


async def test_a_factor_stored_without_its_firmware_is_measured_again(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """Nothing says which firmware it was measured on, so it is asked once more."""
    entry = await _setup(
        hass,
        sungrow_unit,
        held=10000,
        minimum=0,
        maximum=10000,
        mode=ON,
        data={CONF_EXPORT_WRITE_SCALE: 1},
    )
    with (
        patch.object(
            type(sungrow_unit),
            "write_register",
            side_effect=_firmware(sungrow_unit, multiplies=True),
        ),
        patch.object(hass.config_entries, "async_reload"),
    ):
        await _set(hass, 600)
        await hass.async_block_till_done()

    assert entry.data[CONF_EXPORT_WRITE_SCALE] == 10
    assert entry.data[CONF_EXPORT_WRITE_SCALE_FIRMWARE] == [FIRMWARE, INVERTER]
    assert sungrow_unit.holding[LIMIT] == 600


@pytest.mark.parametrize(
    ("firmware", "inverter_firmware"),
    [(None, INVERTER), (FIRMWARE, None), (None, None)],
)
@pytest.mark.parametrize("stored", [None, 1])
async def test_an_unread_firmware_refuses_the_write(
    hass: HomeAssistant,
    sungrow_unit: MockModbusUnit,
    firmware: str | None,
    inverter_firmware: str | None,
    stored: int | None,
) -> None:
    """Neither a stored factor nor a probe is trusted while a string is unread.

    A stored one cannot be compared, a new one could not be stored against
    the firmware it holds on, and a guessed one is a decade off at a house.
    """
    data = {} if stored is None else {CONF_EXPORT_WRITE_SCALE: stored}
    entry = await _setup(
        hass,
        sungrow_unit,
        held=10000,
        minimum=0,
        maximum=10000,
        mode=ON,
        data=data,
        firmware=firmware,
        inverter_firmware=inverter_firmware,
    )
    writes: list[tuple[int, int]] = []

    async def recording(address: int, value: int) -> None:
        writes.append((address, value))

    with (
        patch.object(type(sungrow_unit), "write_register", side_effect=recording),
        pytest.raises(HomeAssistantError) as raised,
    ):
        await _set(hass, 5000)

    assert raised.value.translation_key == "firmware_not_read_yet"
    assert writes == []
    assert entry.data.get(CONF_EXPORT_WRITE_SCALE) == stored
    assert CONF_EXPORT_WRITE_SCALE_FIRMWARE not in entry.data


@pytest.mark.parametrize(
    "firmware",
    ["SAPPHIRE-H_01011.95.03", "SAPPHIRE-H_01011.71.21", "PEARL-H_01011.01.30"],
)
async def test_firmware_without_13250_writes_on_2582_alone(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit, firmware: str
) -> None:
    """On firmware measured not to have 13250, 2582 is the whole identity (#802).

    fwitten's pair stores the word as handed; before this every write there
    was refused as "firmware not read yet", because 13250 never is.
    """
    entry = await _setup(
        hass,
        sungrow_unit,
        held=11880,
        minimum=11880,
        maximum=24990,
        mode=ON,
        firmware=firmware,
        inverter_firmware=None,
    )
    with (
        patch.object(
            type(sungrow_unit),
            "write_register",
            side_effect=_firmware(sungrow_unit, multiplies=False),
        ),
        patch.object(hass.config_entries, "async_reload"),
    ):
        await _set(hass, 12000)
        await hass.async_block_till_done()

    assert sungrow_unit.holding[LIMIT] == 12000
    assert entry.data[CONF_EXPORT_WRITE_SCALE] == 1
    assert entry.data[CONF_EXPORT_WRITE_SCALE_FIRMWARE] == [
        firmware,
        None,
    ]


async def test_a_diagnosis_document_carries_the_write_that_measured_the_scale(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """The block the terminal merges with `--export-scale`, from the entry."""
    entry = await _setup(
        hass, sungrow_unit, held=11880, minimum=11880, maximum=24990, mode=ON
    )
    with (
        patch.object(
            type(sungrow_unit),
            "write_register",
            side_effect=_firmware(sungrow_unit, multiplies=False),
        ),
        patch.object(hass.config_entries, "async_reload"),
    ):
        await _set(hass, 12000)
        await hass.async_block_till_done()

    block = (await async_build(hass, entry))["export_scale"]

    assert block == entry.data[CONF_EXPORT_WRITE_SCALE_PROBE]
    assert block["write_units_per_count"] == 1
    assert block["held_w"] == 11880
    assert block["left_changed"] is False
    assert "read_on" in block


async def test_a_diagnosis_document_leaves_out_a_scale_measured_on_other_firmware(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """A firmware update is what changes the answer; the block would mislead."""
    entry = await _setup(
        hass,
        sungrow_unit,
        held=10000,
        minimum=0,
        maximum=10000,
        mode=ON,
        data={
            CONF_EXPORT_WRITE_SCALE: 1,
            CONF_EXPORT_WRITE_SCALE_FIRMWARE: ["SAPPHIRE-H_01011.95.03", INVERTER],
            CONF_EXPORT_WRITE_SCALE_PROBE: {"write_units_per_count": 1},
        },
        firmware="SAPPHIRE-H_01011.95.14",
    )

    assert "export_scale" not in await async_build(hass, entry)


async def test_a_new_firmware_discards_the_record_with_the_factor(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """The record describes the write that measured the factor, so it goes too."""
    entry = await _setup(
        hass,
        sungrow_unit,
        held=10000,
        minimum=0,
        maximum=10000,
        mode=ON,
        data={
            CONF_EXPORT_WRITE_SCALE: 1,
            CONF_EXPORT_WRITE_SCALE_FIRMWARE: ["SAPPHIRE-H_01011.95.03", INVERTER],
            CONF_EXPORT_WRITE_SCALE_PROBE: {"write_units_per_count": 1},
        },
        firmware="SAPPHIRE-H_01011.95.14",
    )
    with (
        patch.object(
            type(sungrow_unit),
            "write_register",
            side_effect=_firmware(sungrow_unit, multiplies=True),
        ),
        patch.object(hass.config_entries, "async_reload"),
    ):
        await _set(hass, 600)
        await hass.async_block_till_done()

    assert entry.data[CONF_EXPORT_WRITE_SCALE_PROBE]["write_units_per_count"] == 10


async def test_limitation_off_writes_as_handed_where_the_firmware_stores_it(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """#817: an SH25T on P073, limitation off, 10600 W asked and 1060 W set.

    The probe declines while the mode is off and the held limit caps
    something; on unmeasured firmware the word goes out as handed, which a
    multiplying firmware ignores while off and this one stores.
    """
    entry = await _setup(
        hass,
        sungrow_unit,
        held=1070,
        minimum=0,
        maximum=25000,
        mode=OFF,
        firmware="PEARL-H_01011.01.99",
        inverter_firmware="PEARL-H_B000.V000.P099",
    )
    writes: list[tuple[int, int]] = []
    firmware = _firmware(sungrow_unit, multiplies=False, stores_while_off=True)

    async def recording(address: int, value: int) -> None:
        writes.append((address, value))
        await firmware(address, value)

    with patch.object(type(sungrow_unit), "write_register", side_effect=recording):
        await _set(hass, 10600)

    assert writes == [(LIMIT, 10600)]
    assert sungrow_unit.holding[LIMIT] == 10600
    assert sungrow_unit.holding[MODE] == OFF
    assert CONF_EXPORT_WRITE_SCALE not in entry.data


async def test_an_unmeasured_firmware_with_limitation_on_refuses_a_guess(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """An unmeasured firmware with no safe word refuses the write.

    Held at 0 W, limitation on, a tenth of the maximum asked: either factor
    sets a live limit, and nothing measured this firmware, so nothing is sent.
    """
    await _setup(
        hass,
        sungrow_unit,
        held=0,
        minimum=0,
        maximum=10000,
        mode=ON,
        firmware="SAPPHIRE-H_01011.95.99",
        inverter_firmware="SAPPHIRE-H_B001.V000.P099",
    )
    writes: list[tuple[int, int]] = []

    async def recording(address: int, value: int) -> None:
        writes.append((address, value))

    with (
        patch.object(type(sungrow_unit), "write_register", side_effect=recording),
        pytest.raises(HomeAssistantError, match="write scale is not known"),
    ):
        await _set(hass, 1000)

    assert writes == []
    assert sungrow_unit.holding[LIMIT] == 0
