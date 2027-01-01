"""The arithmetic the YAML package did with templates.

These are the values a user sees rather than the registers behind them, so
they are checked against inputs chosen to make each formula legible. The
formulas are `modbus_sungrow.yaml`'s, not an improvement on them: a
replacement that computed something better would still be wrong, because the
number has to match what the entity showed yesterday.
"""

from __future__ import annotations

import contextlib
from unittest.mock import patch

from modbus_connection.mock import MockModbusConnection
import pytest

from sungrow_modbus import TIER_COMPONENTS, SungrowInverter
from sungrow_modbus.hybrid_inverter.derived import RUNNING_STATES


def _int32(value: int) -> tuple[int, int]:
    """Return a signed 32-bit value as the two words Sungrow sends, low first."""
    raw = value & 0xFFFFFFFF
    return raw & 0xFFFF, raw >> 16


#: Registers scaled so the arithmetic is easy to follow: 400.0 V, 10.0 A, and
#: a 100 kWh pack held between 10 % and 90 %, half full, at 95 % health.
INPUT = {
    5010: 4000,  # MPPT1 voltage, x0.1
    5011: 100,  # MPPT1 current, x0.1
    5014: 0xFFFF,  # MPPT3 voltage: the "unavailable" sentinel
    5015: 0xFFFF,  # MPPT3 current
    5018: 2300,  # phase A voltage, x0.1
    13030: 200,  # phase A current, x0.1
    12999: 0x0040,  # running state: Running
    13000: 0x01 | 0x10,  # PV generating, exporting
    5213: 1500,  # battery power: positive is discharge
    13009: 2500,  # export power raw: positive is export
    13022: 500,  # battery level, x0.1
    5638: 10000,  # capacity high precision, x0.01 -> 100.0 kWh
    13023: 950,  # state of health, x0.1
    13001: 300,  # daily PV generation, x0.1 -> 30.0
    13044: 100,  # daily exported, x0.1 -> 10.0
    13035: 50,  # daily imported, x0.1 -> 5.0
    13039: 80,  # daily battery charge, x0.1 -> 8.0
    13025: 40,  # daily battery discharge, x0.1 -> 4.0
}
HOLDING = {13057: 900, 13058: 100}  # max SoC 90.0 %, min SoC 10.0 %


async def _inverter(overrides: dict[int, int] | None = None) -> SungrowInverter:
    """Return an inverter holding the values above, with any overrides.

    Overrides are raw register words, so a negative reading is written as its
    two's complement — which is how the inverter sends it.
    """
    unit = MockModbusConnection().for_unit(1)
    unit.input = {**INPUT, **(overrides or {})}
    unit.holding = dict(HOLDING)
    device = SungrowInverter(unit)
    for tier in TIER_COMPONENTS:
        await device.async_update_tier(tier)
    return device


@pytest.fixture
async def inverter() -> SungrowInverter:
    """Return the inverter every test below reads."""
    return await _inverter()


async def test_power_is_voltage_times_current(inverter: SungrowInverter) -> None:
    assert inverter.derived.mppt1_power == 4000  # 400.0 V x 10.0 A
    assert inverter.derived.phase_a_power == 4600  # 230.0 V x 20.0 A


async def test_an_unavailable_input_makes_the_value_unavailable(
    inverter: SungrowInverter,
) -> None:
    # MPPT3 answers 0xFFFF, which the specification defines as unavailable and
    # a two-tracker inverter returns permanently. The product must not become
    # a plausible number.
    assert inverter.derived.mppt3_power is None


async def test_the_running_state_is_decoded(inverter: SungrowInverter) -> None:
    assert inverter.derived.inverter_state == "Running"


async def test_an_unknown_running_state_is_reported_not_hidden() -> None:
    # A state Sungrow adds after this table was written has to be visible, or
    # nobody finds out it exists.
    assert 0x7FFE not in RUNNING_STATES
    device = await _inverter({12999: 0x7FFE})
    assert device.derived.inverter_state == "Unknown (0x7FFE)"


async def test_battery_flow_splits_by_sign(inverter: SungrowInverter) -> None:
    assert inverter.derived.battery_discharging_power == 1500
    assert inverter.derived.battery_charging_power == 0
    assert inverter.derived.battery_discharging_power_signed == 1500
    assert inverter.derived.battery_charging_power_signed == -1500


async def test_grid_flow_splits_by_sign(inverter: SungrowInverter) -> None:
    assert inverter.derived.export_power == 2500
    assert inverter.derived.import_power == 0


async def test_charging_reverses_both_splits() -> None:
    # Both are signed 32-bit, so a negative needs both words.
    battery_low, battery_high = _int32(-800)
    grid_low, grid_high = _int32(-1200)
    device = await _inverter(
        {
            5213: battery_low,
            5214: battery_high,
            13009: grid_low,
            13010: grid_high,
        }
    )
    assert device.derived.battery_charging_power == 800
    assert device.derived.battery_discharging_power == 0
    assert device.derived.import_power == 1200
    assert device.derived.export_power == 0


async def test_the_nominal_level_maps_onto_the_usable_range(
    inverter: SungrowInverter,
) -> None:
    # Half of the range between 10 % and 90 % is 50 % of the whole pack.
    assert inverter.derived.battery_level_nominal == 50.0


async def test_battery_energy_follows_the_soc_limits_and_the_level(
    inverter: SungrowInverter,
) -> None:
    # A 100 kWh pack held between 10 % and 90 % has 80 kWh usable; at a level
    # of 50 % half of it is in there (#822: not the 80 kWh of the range),
    assert inverter.derived.battery_charge == 40.0
    # discounted by 95 % state of health,
    assert inverter.derived.battery_charge_health_rated == 38.0
    # and half the pack nominally is 50 kWh.
    assert inverter.derived.battery_charge_nominal == 50.0


async def test_a_capacity_of_zero_is_no_reading() -> None:
    # A Pylontech Force H1 leaves 5639 at 0: no 0.0 kWh pack, no 0.0 charge.
    device = await _inverter({5638: 0})
    assert device.field("battery_capacity_high_precision") is None
    assert device.derived.battery_charge is None
    assert device.derived.battery_charge_nominal is None
    assert device.derived.battery_charge_health_rated is None


async def test_the_owners_capacity_fills_the_gap() -> None:
    device = await _inverter({5638: 0})
    device.derived.capacity_override_kwh = 14.4
    # 14.4 kWh between 10 % and 90 %, half full, at 95 % health.
    assert device.derived.battery_charge == pytest.approx(5.76)
    assert device.derived.battery_charge_health_rated == pytest.approx(5.47)
    assert device.derived.battery_charge_nominal == pytest.approx(7.2)
    # The register keeps saying what it said.
    assert device.field("battery_capacity_high_precision") is None


async def test_the_owners_capacity_outranks_a_reported_one(
    inverter: SungrowInverter,
) -> None:
    # A usable capacity in place of the rated one, for the charge values only.
    inverter.derived.capacity_override_kwh = 50.0
    assert inverter.derived.battery_charge == 20.0
    assert inverter.field("battery_capacity_high_precision") == 100.0


async def test_the_power_flow_flags_are_bits(inverter: SungrowInverter) -> None:
    assert inverter.derived.pv_generating is True
    assert inverter.derived.exporting_power is True
    assert inverter.derived.battery_charging is False
    assert inverter.derived.importing_power is False


async def test_consumption_is_generation_less_what_left(
    inverter: SungrowInverter,
) -> None:
    # 30 made, 10 exported, 5 imported, 8 stored, 4 released.
    assert inverter.derived.daily_consumed_energy == pytest.approx(21.0)


async def test_consumption_does_not_go_negative_across_a_staggered_midnight() -> None:
    """The midnight reset, caught half done, reads zero rather than below it.

    PV, import and discharge have reset while export and charge still hold
    yesterday's. The plain formula gives -18 kWh here, which is what the YAML package's
    template put in the history every night (#708, #797). This is the one
    place the integration's arithmetic departs from the YAML's on purpose:
    the entity id and its unit class are unchanged, only an impossible value
    is. The register words are a poll, not an invention -- whether a device
    really splits its reset across two polls is measured by the capability
    test, not asserted here.
    """
    device = await _inverter(
        {
            13001: 0,  # daily PV generation, reset
            13035: 0,  # daily imported, reset
            13025: 0,  # daily battery discharge, reset
            # 13044 daily exported (10.0) and 13039 daily charge (8.0) have not.
        }
    )
    assert device.derived.daily_consumed_energy == 0.0


def _words(values: dict[int, int]) -> dict[int, int]:
    """Spread signed 32-bit values over the word pair each starts at."""
    return {
        address + i: word
        for address, value in values.items()
        for i, word in enumerate(_int32(value))
    }


async def test_self_consumption_is_what_the_balance_leaves() -> None:
    """PV + battery discharge - AC output: 6000 + 1500 - 7300."""
    device = await _inverter(_words({5016: 6000, 13033: 7300}))
    assert device.derived.inverter_self_consumption == 200


async def test_self_consumption_while_charging_from_the_grid() -> None:
    """Charging 800 W with 900 W taken in on the AC side: 0 - 800 + 900.

    At night: no current on the trackers, so 5017's 0 W is the PV power.
    """
    device = await _inverter({5011: 0, **_words({5016: 0, 5213: -800, 13033: -900})})
    assert device.derived.inverter_self_consumption == 100


async def test_self_consumption_needs_no_meter() -> None:
    """Export and load read 0 where the meter is elsewhere (#820)."""
    device = await _inverter(
        _words({5016: 6000, 5213: 0, 13033: 5850, 13009: 0, 13007: 0})
    )
    assert device.derived.inverter_self_consumption == 150


@pytest.mark.parametrize(
    ("battery", "output", "expected"),
    [
        # Standby: 0 W is no measurement of what the inverter draws (#843).
        (0, 0, None),
        (6, 0, None),
        (0, -3, None),
        # Running with nothing to convert: 13034 reports the draw.
        (0, -22, 22),
        (0, -81, 81),
        # A night on battery.
        (900, 830, 70),
    ],
)
async def test_self_consumption_is_unknown_only_while_nothing_is_measured(
    battery: int, output: int, expected: int | None
) -> None:
    device = await _inverter(
        {
            5011: 0,
            5013: 0,
            **_words({5016: 0, 5213: battery, 13033: output}),
        }
    )
    assert device.derived.inverter_self_consumption == expected


#: fwitten's master at first light, 2026-12-28 08:52 (P023): 342.6 V and
#: 0.2 A on tracker 1, 22.9 V and no current on tracker 2, running, and 5017
#: at 0 W (`.wiki/raw/witten-low-light-5017-2026-12-28.md`).
_FIRST_LIGHT = {5010: 3426, 5011: 2, 5012: 229, 5013: 0, 5016: 0, 5017: 0}


async def test_pv_power_is_the_tracker_sum_where_5017_reads_zero() -> None:
    """P023 reads 0 W at 5017 below about 100 W; the trackers still say 68 W."""
    device = await _inverter(_FIRST_LIGHT)
    assert device.derived.pv_power == 68
    assert device.shown("total_dc_power") == 68


async def test_the_register_itself_is_left_as_read() -> None:
    """What judges 5017 reads 5017: the plausibility checks ask `field`."""
    device = await _inverter(_FIRST_LIGHT)
    assert device.field("total_dc_power") == 0


async def test_a_5017_that_answers_is_never_replaced() -> None:
    """P020 reports low power: 139 W beside a tracker sum of 173 W at mkaiser's."""
    device = await _inverter(
        {5010: 5770, 5011: 3, 5012: 0, 5013: 0, **_words({5016: 139})}
    )
    assert device.derived.pv_power == 139
    assert device.shown("total_dc_power") == 139


async def test_trackers_without_current_leave_the_zero() -> None:
    """At night the strings may hold a voltage; no current, no power."""
    device = await _inverter({**_FIRST_LIGHT, 5011: 0})
    assert device.derived.pv_power == 0


@pytest.mark.parametrize("state", [0x0008, 0x0001, 0x0100, 0x7777])
async def test_an_inverter_that_is_not_running_keeps_the_zero(state: int) -> None:
    """Standby, stopped, in fault or in a state nobody named: nothing is converted."""
    device = await _inverter({**_FIRST_LIGHT, 12999: state})
    assert device.derived.pv_power == 0


async def test_pv_power_is_unknown_where_5017_was_never_read() -> None:
    """None stays None: an unread register is not a 0 to stand in for."""
    device = await _inverter(_FIRST_LIGHT)
    device.fast_input.total_dc_power = None
    assert device.derived.pv_power is None


async def test_self_consumption_counts_the_pv_5017_does_not_report() -> None:
    """68 W of PV, 21 W out on the AC side, the battery idle: 47 W, not -21 W."""
    device = await _inverter({**_FIRST_LIGHT, **_words({5213: 0, 13033: 21})})
    assert device.derived.inverter_self_consumption == 47


async def _without_5214(overrides: dict[int, int]) -> SungrowInverter:
    """Return an inverter whose 5214 is refused, as through an SH8.0RS's WiNet-S."""
    from modbus_connection import IllegalDataAddressError

    unit = MockModbusConnection().for_unit(1)
    unit.input = {**INPUT, **overrides}
    unit.holding = dict(HOLDING)
    unit.fail_read(
        5213, IllegalDataAddressError(message="exception 0x02"), register_type="input"
    )
    device = SungrowInverter(unit)
    for tier in TIER_COMPONENTS:
        with contextlib.suppress(IllegalDataAddressError):
            await device.async_update_tier(tier)
    assert device.field("battery_power") is None
    return device


async def test_self_consumption_is_unknown_when_an_input_is() -> None:
    """No AC output read: no balance, not a balance without it."""
    device = await _inverter(_words({5016: 6000, 13033: 5800}))
    device.fast_input.total_active_power = None
    assert device.derived.inverter_self_consumption is None


#: PV 6000 W, AC output 6500 W.
_BALANCE = _words({5016: 6000, 13033: 6500})


@pytest.mark.parametrize(
    ("flow", "magnitude", "expected"),
    [
        # Discharging 700 W: 6000 + 700 - 6500.
        (0x04, 700, 200),
        # Charging 300 W: 6000 - 300 - 6500.
        (0x02, 300, -800),
        # Idle: no bit, no power.
        (0x01, 0, -500),
        # A magnitude with no direction, or both directions: no sign to give.
        (0x01, 700, None),
        (0x06, 700, None),
    ],
)
async def test_where_5214_is_refused_13022_takes_its_sign_from_13001(
    flow: int, magnitude: int, expected: int | None
) -> None:
    device = await _without_5214({**_BALANCE, 13000: flow, 13021: magnitude})
    assert device.derived.inverter_self_consumption == expected


@pytest.mark.parametrize(
    ("firmware", "flow", "word", "expected"),
    [
        # 62365 is -3171 W at swo14's host, charging: 6000 - 3171 - 6500.
        ("SAPPHIRE-H_01011.95.03", 0x02, 62365, -3671),
        ("SAPPHIRE-H_01011.95.03", 0x04, 1909, 1409),
        # A magnitude on every other firmware measured, the next one up included.
        ("SAPPHIRE-H_01011.95.11", 0x02, 300, -800),
        ("SAPPHIRE-H_01011.95.11", 0x04, 40000, 39500),
    ],
)
async def test_13022_is_twos_complement_on_01011_95_03_alone(
    firmware: str, flow: int, word: int, expected: int
) -> None:
    device = await _without_5214({**_BALANCE, 13000: flow, 13021: word})
    with patch.object(SungrowInverter, "firmware", firmware):
        assert device.derived.inverter_self_consumption == expected


async def test_5214_wins_where_it_answers() -> None:
    """13022 and its bits say charging; 5214's 1500 W discharge is used."""
    device = await _inverter({**_BALANCE, 13000: 0x02, 13021: 900})
    assert device.derived.inverter_self_consumption == 6000 + 1500 - 6500
