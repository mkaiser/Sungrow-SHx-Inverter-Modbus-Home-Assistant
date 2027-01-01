"""A generator the Sungrow cannot see, and the reading it makes wrong.

The inverter computes house load from its own output and its grid meter, so a
non-Sungrow inverter behind the same meter makes `load_power` **low by exactly
that inverter's output** and negative once it outproduces the house. Nothing
in the register map hints at it: every input to the figure was measured, so
the wrong answer looks like a reading.

What is asserted here is mostly the *refusals* -- the places where this could
quietly produce a plausible wrong number instead of admitting it does not
know. A partial sum, a unit guessed at, a negative load tidied away to zero:
each is a number a dashboard would show without complaint.
"""

from __future__ import annotations

from unittest.mock import patch

from modbus_connection import ModbusTimeoutError
from modbus_connection.mock import MockModbusUnit
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus.const import (
    CHANNEL_2_GENERATOR,
    CHANNEL_2_LOAD,
    CONF_EXTERNAL_SOURCES,
    CONF_METER_CHANNEL_2,
    DOMAIN,
    SECTION_ADVANCED,
    SECTION_CAPABILITY_TEST,
    SECTION_DIAGNOSIS,
    SECTION_EXTERNAL,
    SECTION_PERMISSIONS,
    SECTION_POLLING,
)
from custom_components.sungrow_modbus.external import combined, external_power
from homeassistant.const import STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er
from sungrow_modbus.addresses import reg

from .conftest import SERIAL
from .flow_helpers import setup_inverter_entry

FOREIGN = "sensor.fronius_power"
SECOND = "sensor.microinverter_power"

CORRECTED = "sensor.sh10rt_load_power_corrected"
SITE = "sensor.sh10rt_total_site_pv_power"
REPORTED = "sensor.sh10rt_load_power"
OWN_PV = "sensor.sh10rt_total_pv_input_power"


def _report(
    hass: HomeAssistant, entity_id: str, value: object, unit: str = "W"
) -> None:
    """Publish a foreign inverter's reading, as its own integration would."""
    hass.states.async_set(
        entity_id,
        value,
        {"unit_of_measurement": unit, "device_class": "power"},
    )


async def _setup(
    hass: HomeAssistant, unit: MockModbusUnit, options: dict | None = None
) -> MockConfigEntry:
    return await setup_inverter_entry(hass, unit, options=options, check=False)


def _behind(*sources: str) -> dict:
    return {CONF_EXTERNAL_SOURCES: list(sources)}


# -- the arithmetic, on its own ------------------------------------------------


async def test_the_total_is_in_watts_whatever_the_source_reports(
    hass: HomeAssistant,
) -> None:
    """A source reporting kW is as likely as one in W, and mixing them is 1000x."""
    _report(hass, FOREIGN, "3.4", unit="kW")
    _report(hass, SECOND, "250", unit="W")

    assert external_power(hass, (FOREIGN, SECOND)) == (3650.0, ())


async def test_no_sources_is_a_total_of_zero_not_unknown(
    hass: HomeAssistant,
) -> None:
    """Nothing to correct for is a known quantity, unlike a silent source."""
    assert external_power(hass, ()) == (0.0, ())


@pytest.mark.parametrize(
    ("value", "unit"),
    [
        (STATE_UNAVAILABLE, "W"),
        (STATE_UNKNOWN, "W"),
        ("not a number", "W"),
        ("nan", "W"),
        ("inf", "W"),
        # A power sensor with no unit, or a unit that is not power. Guessing
        # watts here is the 1000x error this refuses to make.
        ("1200", None),
        ("1200", "kWh"),
    ],
)
async def test_a_source_that_is_not_usable_makes_the_total_unknown(
    hass: HomeAssistant, value: str, unit: str | None
) -> None:
    """Never a partial sum: that is the original error wearing a measurement."""
    _report(hass, FOREIGN, "1000", unit="W")
    hass.states.async_set(
        SECOND,
        value,
        {"unit_of_measurement": unit, "device_class": "power"} if unit else {},
    )

    total, missing = external_power(hass, (FOREIGN, SECOND))
    assert total is None
    assert missing == (SECOND,)


async def test_a_source_that_does_not_exist_at_all_is_named(
    hass: HomeAssistant,
) -> None:
    """A renamed or deleted entity has to say so, not read as zero."""
    assert external_power(hass, ("sensor.gone",)) == (None, ("sensor.gone",))


def test_a_house_making_more_than_it_uses_stays_negative() -> None:
    """The sign convention, and the refusal to tidy it away.

    A negative corrected load is the signature of unmetered generation, and
    clamping it at zero would hide exactly the condition an owner needs to
    see. Stated as a test because a `max(0, …)` is the obvious thing for
    somebody to add later.
    """
    assert combined(-200.0, 3000.0) == 2800.0
    assert combined(500.0, 4000.0) == 4500.0
    assert combined(None, 1000.0) is None
    assert combined(1000.0, None) is None


# -- the entities --------------------------------------------------------------


async def test_nothing_is_created_when_no_source_is_named(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """The common case: one inverter, and no second opinion to add."""
    await _setup(hass, sungrow_unit)

    assert hass.states.get(REPORTED) is not None
    assert hass.states.get(CORRECTED) is None
    assert hass.states.get(SITE) is None


async def test_the_corrected_load_is_the_reported_load_plus_the_foreign_power(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """The whole point, on an inverter answering as an SH10RT."""
    _report(hass, FOREIGN, "1500", unit="W")
    await _setup(hass, sungrow_unit, _behind(FOREIGN))

    reported = float(hass.states.get(REPORTED).state)
    assert float(hass.states.get(CORRECTED).state) == pytest.approx(reported + 1500)


async def test_site_production_adds_the_foreign_inverter(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """Both halves."""
    _report(hass, FOREIGN, "2.0", unit="kW")
    await _setup(hass, sungrow_unit, _behind(FOREIGN))

    sungrow = float(hass.states.get("sensor.sh10rt_total_pv_input_power").state)
    assert float(hass.states.get(SITE).state) == pytest.approx(sungrow + 2000)


async def test_the_pv_sensors_show_the_trackers_where_5017_reads_zero(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """Firmware P023 at first light: 0 W at 5017, 342.6 V and 0.2 A on tracker 1.

    The inverter's own PV sensor and the site total both show the 68 W the
    trackers carry (`Derived.pv_power`), the foreign inverter's on top.
    """
    for register, word in {5011: 3426, 5012: 2, 5013: 229, 5014: 0}.items():
        sungrow_unit.input[reg(register)] = word
    sungrow_unit.input[reg(5017)] = sungrow_unit.input[reg(5018)] = 0
    sungrow_unit.input[reg(13000)] = 0x0040
    _report(hass, FOREIGN, "400")
    await _setup(hass, sungrow_unit, _behind(FOREIGN))

    assert float(hass.states.get(OWN_PV).state) == 68
    assert float(hass.states.get(SITE).state) == 468


async def test_a_silent_source_makes_the_entity_unknown_and_says_which(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """Unknown rather than uncorrected, and the attribute answers "why?".

    Reporting the uncorrected figure would be indistinguishable from a
    correct reading, which is the failure this design refuses.
    """
    _report(hass, FOREIGN, STATE_UNAVAILABLE)
    await _setup(hass, sungrow_unit, _behind(FOREIGN))

    state = hass.states.get(CORRECTED)
    assert state.state == STATE_UNKNOWN
    assert state.attributes["external_sources"] == [FOREIGN]
    assert state.attributes["external_sources_not_reporting"] == [FOREIGN]


async def test_the_attributes_keep_one_shape_when_everything_answers(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """Both keys always, so the recorder sees one shape rather than two."""
    _report(hass, FOREIGN, "900")
    await _setup(hass, sungrow_unit, _behind(FOREIGN))

    attributes = hass.states.get(CORRECTED).attributes
    assert attributes["external_sources"] == [FOREIGN]
    assert attributes["external_sources_not_reporting"] == []


# -- the options flow ----------------------------------------------------------


def _options(**sections: dict) -> dict:
    """Build a full options submission, overriding one section at a time.

    The options page is one form of sections, and the frontend submits all of
    them; fields inside a section fall back to the defaults the form was
    built with.
    """
    payload: dict = {
        SECTION_POLLING: {},
        SECTION_PERMISSIONS: {},
        SECTION_EXTERNAL: {},
        SECTION_ADVANCED: {},
        SECTION_DIAGNOSIS: {},
        SECTION_CAPABILITY_TEST: {},
    }
    payload.update(sections)
    return payload


async def test_the_options_flow_records_the_sources_and_creates_the_entities(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """Configurable after setup, because a house gains an inverter later."""
    _report(hass, FOREIGN, "1200")
    entry = await _setup(hass, sungrow_unit)
    assert hass.states.get(CORRECTED) is None

    result = await hass.config_entries.options.async_init(entry.entry_id)
    # One page of sections now, rather than a menu item of its own.
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "init"

    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit",
        return_value=sungrow_unit,
    ):
        result = await hass.config_entries.options.async_configure(
            result["flow_id"],
            _options(external={CONF_EXTERNAL_SOURCES: [FOREIGN]}),
        )
        await hass.async_block_till_done()

    assert entry.options[CONF_EXTERNAL_SOURCES] == [FOREIGN]
    # The entry reloads on an options change, which is what builds them.
    assert hass.states.get(CORRECTED) is not None


async def test_emptying_the_list_removes_the_correction(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """Reversible, and by the same page that turned it on."""
    _report(hass, FOREIGN, "1200")
    entry = await _setup(hass, sungrow_unit, _behind(FOREIGN))
    assert hass.states.get(CORRECTED) is not None

    result = await hass.config_entries.options.async_init(entry.entry_id)
    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit",
        return_value=sungrow_unit,
    ):
        await hass.config_entries.options.async_configure(
            result["flow_id"],
            _options(external={CONF_EXTERNAL_SOURCES: []}),
        )
        await hass.async_block_till_done()

    assert entry.options[CONF_EXTERNAL_SOURCES] == []
    # Gone rather than left behind as `unavailable`. These two are the one
    # case where this integration removes a registry entry, because an owner
    # unnaming their other inverter is a decision and not a missed reading --
    # see `_async_drop_unused_corrections`.
    assert hass.states.get(CORRECTED) is None
    assert (
        er.async_get(hass).async_get_entity_id(
            "sensor", DOMAIN, f"{SERIAL}_corrected_load_power"
        )
        is None
    )


# -- a generator on the meter's channel 2 ----------------------------------------

#: The meter's channel 2 total, S32 low word first, as the inverter reads it.
CHANNEL_2 = reg(13200)


def _channel_2(unit: MockModbusUnit, watts: int) -> MockModbusUnit:
    """Put `watts` on the meter's channel 2: negative while a generator makes."""
    value = watts & 0xFFFFFFFF
    unit.input[CHANNEL_2] = value & 0xFFFF
    unit.input[CHANNEL_2 + 1] = value >> 16
    return unit


async def test_a_generator_on_channel_2_is_added_to_the_load(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """KuzonCode's house (#786): an AC-coupled SolaX through the meter's clamp.

    The clamp reads it negative while it produces, and the inverter leaves it
    out of its load; the owner's answer makes it one more source.
    """
    _channel_2(sungrow_unit, -4654)
    await _setup(hass, sungrow_unit, {CONF_METER_CHANNEL_2: CHANNEL_2_GENERATOR})

    reported = float(hass.states.get(REPORTED).state)
    state = hass.states.get(CORRECTED)
    assert float(state.state) == pytest.approx(reported + 4654)
    assert state.attributes["external_sources"] == ["meter_channel_2"]
    sungrow = float(hass.states.get("sensor.sh10rt_total_pv_input_power").state)
    assert float(hass.states.get(SITE).state) == pytest.approx(sungrow + 4654)


async def test_channel_2_and_a_named_source_add_up(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """Two generators the inverter cannot see, one measured on its own meter."""
    _channel_2(sungrow_unit, -1000)
    _report(hass, FOREIGN, "500")
    await _setup(
        hass,
        sungrow_unit,
        {**_behind(FOREIGN), CONF_METER_CHANNEL_2: CHANNEL_2_GENERATOR},
    )

    reported = float(hass.states.get(REPORTED).state)
    assert float(hass.states.get(CORRECTED).state) == pytest.approx(reported + 1500)


async def test_channel_2_no_longer_answering_makes_the_correction_unknown(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """Its block is polled apart: its last value must not stand in for a reading.

    Once the polls that keep a value through a timeout are spent.
    """
    from custom_components.sungrow_modbus.coordinator import UNSETTLED_POLLS

    _channel_2(sungrow_unit, -4654)
    entry = await _setup(
        hass, sungrow_unit, {CONF_METER_CHANNEL_2: CHANNEL_2_GENERATOR}
    )
    runtime = entry.runtime_data
    for _ in range(UNSETTLED_POLLS):
        # A new timeout each poll: one carried over is counted once.
        sungrow_unit.fail_read(
            CHANNEL_2, ModbusTimeoutError("no answer"), register_type="input"
        )
        await runtime.coordinator_for("meter_channel_2").async_refresh()
    await runtime.coordinator_for("realtime_input").async_refresh()
    await hass.async_block_till_done()

    state = hass.states.get(CORRECTED)
    assert state.state == STATE_UNKNOWN
    assert state.attributes["external_sources_not_reporting"] == ["meter_channel_2"]


async def test_a_load_on_channel_2_corrects_nothing(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """The house load already holds a load the clamp measures."""
    _channel_2(sungrow_unit, 2000)
    await _setup(hass, sungrow_unit, {CONF_METER_CHANNEL_2: CHANNEL_2_LOAD})

    assert hass.states.get(CORRECTED) is None


async def test_an_idle_generator_at_night_keeps_its_correction(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """0 W reads as no channel to the probe; the owner's answer keeps it.

    Otherwise a restart at night would drop the corrected sensors.
    """
    _channel_2(sungrow_unit, 0)
    entry = await _setup(
        hass, sungrow_unit, {CONF_METER_CHANNEL_2: CHANNEL_2_GENERATOR}
    )

    assert entry.runtime_data.channel_2_generator
    reported = float(hass.states.get(REPORTED).state)
    assert float(hass.states.get(CORRECTED).state) == pytest.approx(reported)


async def test_a_restart_that_loses_channel_2_keeps_the_owners_entities(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """One lost read must not delete what the owner asked for.

    The corrections cannot be built this time, so their entities are not
    created; their registry entries, with the owner's names and history, wait
    for the next setup.
    """
    _channel_2(sungrow_unit, -4654)
    entry = await _setup(
        hass, sungrow_unit, {CONF_METER_CHANNEL_2: CHANNEL_2_GENERATOR}
    )
    registry = er.async_get(hass)
    unique_id = f"{SERIAL}_corrected_load_power"
    assert registry.async_get_entity_id("sensor", DOMAIN, unique_id) is not None

    sungrow_unit.fail_read(
        CHANNEL_2, ModbusTimeoutError("no answer"), register_type="input"
    )
    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit",
        return_value=sungrow_unit,
    ):
        assert await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()

    assert not entry.runtime_data.corrects
    assert registry.async_get_entity_id("sensor", DOMAIN, unique_id) is not None

    # And back with the channel.
    sungrow_unit.fail_read(CHANNEL_2, None, register_type="input")
    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit",
        return_value=sungrow_unit,
    ):
        assert await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()
    assert hass.states.get(CORRECTED).state not in (STATE_UNAVAILABLE, STATE_UNKNOWN)


def _channel_2_asked(result: dict) -> bool:
    external = next(
        field
        for field in result["data_schema"].schema
        if str(field) == SECTION_EXTERNAL
    )
    schema = result["data_schema"].schema[external].schema.schema
    return CONF_METER_CHANNEL_2 in {str(field) for field in schema}


@pytest.mark.parametrize(("watts", "asked"), [(-4654, True), (0, False), (-1, False)])
async def test_the_question_is_put_only_where_channel_2_carries_power(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit, watts: int, asked: bool
) -> None:
    """Almost no house has anything on it: -1 W is an SH6.0RS's noise."""
    entry = await _setup(hass, _channel_2(sungrow_unit, watts))

    result = await hass.config_entries.options.async_init(entry.entry_id)

    assert _channel_2_asked(result) is asked


async def test_the_answer_is_recorded_and_builds_the_correction(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """Through the page, as an owner gives it."""
    entry = await _setup(hass, _channel_2(sungrow_unit, -4654))
    assert hass.states.get(CORRECTED) is None

    result = await hass.config_entries.options.async_init(entry.entry_id)
    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit",
        return_value=sungrow_unit,
    ):
        await hass.config_entries.options.async_configure(
            result["flow_id"],
            _options(external={CONF_METER_CHANNEL_2: CHANNEL_2_GENERATOR}),
        )
        await hass.async_block_till_done()

    assert entry.options[CONF_METER_CHANNEL_2] == CHANNEL_2_GENERATOR
    assert hass.states.get(CORRECTED) is not None
