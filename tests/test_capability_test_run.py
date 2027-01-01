"""A whole capability test run: its order, over a dongle, and after earlier runs."""

from __future__ import annotations

from typing import Any

from modbus_connection import (
    IllegalDataAddressError,
    ModbusConnectionError,
    ServerDeviceBusyError,
    ServerDeviceFailureError,
)
from modbus_connection.mock import MockModbusUnit
import pytest

from sungrow_modbus import Capability, SungrowInverter
from sungrow_modbus.capability_test import (
    FORCED_EFFECT_W,
    MATCH,
    PROBES,
    CapabilityTest,
    Options,
    Sample,
)
from sungrow_modbus.capability_test.verdicts import UNRESTORABLE

from .capability_run_helpers import (
    EXPORT_LIMIT_ADDRESS,
    EXPORT_MODE_ADDRESS,
    firmware,
    runner,
    same,
)
from .conftest import FakeClock, encode_string, preflighted_run as preflighted


async def test_a_whole_run_writes_checks_and_puts_everything_back(
    full_unit: MockModbusUnit,
) -> None:
    """The procedure end to end against a device that answers correctly.

    The assertion that matters is the last one: every control the run touched is
    holding exactly the word it held before, and the run says so itself rather
    than the test having to check the registers behind its back.
    """
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    before = dict(full_unit.holding)
    run = CapabilityTest(inverter, clock=FakeClock())

    outcome = await run.async_run()

    assert {row.field for row in outcome.probes} >= {
        probe.field for probe in PROBES[:7]
    }
    assert all(
        row.verdict == MATCH for row in outcome.probes if row.written is not None
    )
    assert not outcome.findings
    assert outcome.not_restored == ()
    assert same(full_unit.holding, before)


#: 13052, the forced power, as a protocol address.
FORCED_POWER_ADDRESS = 13051


async def test_a_value_the_device_will_not_take_back_is_never_written(
    full_unit: MockModbusUnit,
) -> None:
    """At gerd's, an SH8.0RT on P022 held 10000 W in 13052; it takes 8000 W.

    Run 1 wrote over it, could not put it back (exception 0x04), and ended with
    exit 5 on a house it had changed. Now the out-of-bounds value is written
    back to itself first; refused, the control is left out of the run, every
    later write of it is refused before it reaches the wire, and nothing is
    left to restore.
    """
    full_unit.holding[FORCED_POWER_ADDRESS] = 10000
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    full_unit.fail_write(
        FORCED_POWER_ADDRESS, ServerDeviceFailureError(message="exception 0x04")
    )
    writes: list[Any] = []
    full_unit.on_write(writes.append)
    run = CapabilityTest(inverter, clock=FakeClock())

    outcome = await run.async_run()

    assert full_unit.holding[FORCED_POWER_ADDRESS] == 10000
    assert outcome.not_restored == ()
    assert "battery_forced_charge_discharge_power" in run.unrestorable
    assert any(UNRESTORABLE in note for note in run.unestablished)
    assert all(
        getattr(event, "address", None) != FORCED_POWER_ADDRESS for event in writes
    )


async def test_an_out_of_bounds_value_the_device_takes_back_is_tested(
    full_unit: MockModbusUnit,
) -> None:
    """Above the battery's bound is not enough: one step over it is stored."""
    full_unit.holding[FORCED_POWER_ADDRESS] = 8000
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = CapabilityTest(inverter, clock=FakeClock())

    outcome = await run.async_run()

    assert run.unrestorable == {}
    assert outcome.not_restored == ()
    assert full_unit.holding[FORCED_POWER_ADDRESS] == 8000


async def test_the_forced_power_is_the_stated_constant(
    full_unit: MockModbusUnit,
) -> None:
    """What the behavioural checks command is legible from one place.

    Deriving it from the battery's own ceiling would keep ten times the
    commanded power inside the pack's rating. That property is given up
    deliberately -- 10 x 1250 W is more than a small pack is rated for, and the
    inverter refuses such a value rather than attempting it -- in exchange for a
    number that can be read here instead of reconstructed from three functions.

    A derivation produced a 5800 W forced charge against a 5883 W pack at a
    real house, because it borrowed `choose_probe`, which escapes the decade
    window once earlier probes have spent it.
    """
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = CapabilityTest(inverter, clock=FakeClock())
    await run._preflight()

    power = run._forced_power()

    assert power == FORCED_EFFECT_W
    assert run.snapshot.battery_ceiling == 5000


async def test_the_owners_battery_ceiling_bounds_the_run(
    full_unit: MockModbusUnit,
) -> None:
    """An owner's configured battery power bounds the run, not just the slider.

    `battery.ceiling` is shared between the number entities and this test so
    that the two cannot disagree -- its docstring says a disagreement "would
    show up as the test writing a value the entity would have refused". The
    entity feeds it the owner's `battery_max_power`; before this was fixed the
    preflight did not, so an owner who capped their pack's power got a capped
    slider and an uncapped run.

    That figure is also the only thing bounding a manufactured charge or
    discharge, so a pack whose owner asked for gentle treatment could still be
    worked at the full BMS ceiling by a run nobody was watching.
    """
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()

    unbounded = CapabilityTest(inverter, clock=FakeClock())
    await unbounded._preflight()

    bounded = CapabilityTest(
        inverter,
        clock=FakeClock(),
        options=Options(configured_battery_w=1200),
    )
    await bounded._preflight()

    assert unbounded.snapshot.battery_ceiling == 5000
    assert bounded.snapshot.battery_ceiling == 1200
    assert bounded._forced_power() <= 1200


async def test_the_limits_are_probed_up_to_the_sh_rt_datasheet(
    full_unit: MockModbusUnit,
) -> None:
    """The run's bounds are the entities': the limits' 7500 and 6000 W, forced 5000."""
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = CapabilityTest(
        inverter, clock=FakeClock(), options=Options(configured_battery_w=9000)
    )
    await run._preflight()

    bounds = run.snapshot.bounds
    assert bounds["battery_max_charge_power"][1] == 7500
    assert bounds["battery_max_discharge_power"][1] == 6000
    assert bounds["battery_forced_charge_discharge_power"][1] == 5000


async def test_the_commanded_power_is_clamped_to_what_the_pack_can_take(
    full_unit: MockModbusUnit,
) -> None:
    """A constant must not become a value the register would refuse.

    The register's own bounds are read live, so a pack too small for 1250 W gets
    what it can take rather than an exception 0x04 -- which would be reported as
    a refusal and say nothing about anything.
    """
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = CapabilityTest(inverter, clock=FakeClock())
    await run._preflight()
    run.snapshot.bounds["battery_forced_charge_discharge_power"] = [0.0, 800.0]

    power = run._forced_power()

    assert power == 800.0, "clamped to the ceiling, not refused by it"


async def test_a_crowded_window_no_longer_changes_what_is_commanded(
    full_unit: MockModbusUnit,
) -> None:
    """The regression the constant closes, kept as the reason it is a constant.

    `_forced_power` borrowed `choose_probe`, which falls back from the decade
    window to the whole range once the window's values are taken. Correct for a
    readback, where the number is only written and read; wrong here, where it is
    commanded. By the time this runs, the readback phase has spent most of the
    window -- and at a house with a 5883 W ceiling that resolved a 5800 W forced
    charge, at night, which is 5.8 kW bought from the grid.

    A stated constant cannot depend on what earlier probes took, and this test
    is what says so.
    """
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = CapabilityTest(inverter, clock=FakeClock())
    await run._preflight()

    before = run._forced_power()
    run._taken.extend([400.0, 300.0, 200.0, 600.0, 60.0, 80.0, 100.0, 500.0])
    after = run._forced_power()

    assert before == after == FORCED_EFFECT_W


async def test_a_dry_run_writes_nothing_at_all(full_unit: MockModbusUnit) -> None:
    """The first thing anybody should run, and the reason it is safe to.

    It resolves every bound and picks every probe value, so the whole procedure
    can be reviewed before any of it is at risk.
    """
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    before = dict(full_unit.holding)
    run = CapabilityTest(inverter, options=Options(dry_run=True), clock=FakeClock())

    outcome = await run.async_run()

    assert same(full_unit.holding, before)
    assert all(row.written is not None for row in outcome.probes)


async def test_a_stopped_inverter_is_refused_before_anything_is_written(
    full_unit: MockModbusUnit,
) -> None:
    """A guard is the only protection a button press has, so it runs first."""
    full_unit.input[12999] = 0x0008  # standby
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    before = dict(full_unit.holding)
    run = CapabilityTest(inverter, clock=FakeClock())

    outcome = await run.async_run()

    assert outcome.code == 2
    assert "Standby" in run.conditions["refused"]
    assert same(full_unit.holding, before)


async def test_a_dark_inverter_is_refused_unless_the_run_was_told_to_expect_it(
    full_unit: MockModbusUnit,
) -> None:
    """Half the procedure is meaningless at night; the other half is not."""
    full_unit.input[5016] = [0, 0]
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = CapabilityTest(inverter, clock=FakeClock())

    assert (await run.async_run()).code == 2

    allowed = CapabilityTest(
        inverter, options=Options(allow_dark=True), clock=FakeClock()
    )
    assert (await allowed.async_run()).code != 2


async def test_a_restart_alone_runs_in_the_dark(full_unit: MockModbusUnit) -> None:
    """A restart writes no control, so it needs no sun to mean something."""
    full_unit.input[5016] = [0, 0]
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = CapabilityTest(
        inverter,
        options=Options(restart=True, restart_only=True),
        clock=FakeClock(),
    )

    outcome = await run.async_run()
    assert "refused" not in run.conditions, run.conditions
    assert outcome.code != 2


async def test_a_state_of_charge_probe_never_climbs_towards_the_battery(
    full_unit: MockModbusUnit,
) -> None:
    """The one guard with a bill attached.

    A minimum state of charge raised above where the battery actually sits is an
    instruction to charge, and a hybrid allowed to charge from the grid obeys it
    with somebody's money.
    """
    full_unit.input[13022] = 40  # 4.0 %, so 3 % is no longer a safe probe
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = CapabilityTest(inverter, clock=FakeClock())

    outcome = await run.async_run()

    minimum = next(row for row in outcome.probes if row.field == "battery_min_soc")
    assert minimum.written is None
    assert minimum.verdict == "not run"


# -- what a dongle costs the readback legs ----------------------------------


async def test_a_dongle_endpoint_says_its_readbacks_cannot_be_believed(
    full_unit: MockModbusUnit,
) -> None:
    """Leg A is "write it, read it back", and a WiNet-S breaks the second half.

    It forwards the write and then answers the old value -- measured at gerd,
    where the cable and the dongle disagreed about 33047 before anything was
    written, and a write sent over the dongle arrived while the dongle kept
    reporting the previous figure. So through one, `UNCHANGED` cannot tell a
    dropped write from a cache and `MATCH` is only as good as that cache.

    Four registers at bar12 were written up as dropped writes on exactly this
    evidence, and that conclusion had to be withdrawn hours later.

    The refusal here is an `IllegalDataAddressError` rather than a bare
    `ModbusError`, and the difference is the whole point of the probe: a
    dongle **answers**, with exception 0x02. A bare transport failure is a
    different question with a different answer, in the test below.
    """
    # 6100 is the direct-only block; refusing it is what a dongle does.
    full_unit.fail_read(
        6099, IllegalDataAddressError(message="exception 0x02"), register_type="input"
    )
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = runner(full_unit)

    await run._preflight()

    assert run.direct is False
    assert run.conditions["direct_connection"] is False
    assert any("WiNet-S" in note for note in run.unestablished)


async def test_a_cable_endpoint_claims_nothing_extra(
    full_unit: MockModbusUnit,
) -> None:
    """Where 6100 answers, the readback legs mean what they say."""
    full_unit.input[6099] = 1234
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = runner(full_unit)

    await run._preflight()

    assert run.direct is True
    assert not any("WiNet-S" in note for note in run.unestablished)


async def test_a_lost_read_is_undetermined_rather_than_a_dongle(
    full_unit: MockModbusUnit,
) -> None:
    """A link that drops the question has not answered it.

    A `_detect_transport` that read 6100 once and took *any* failure for a
    dongle was measured wrong on 2026-09-20 on the reference SH10RT -- a
    cable, no communication module fitted at all -- where a run made while
    Home Assistant was polling produced one document
    whose diagnosis half said "direct to the inverter's LAN port" and whose
    capability test said dongle, and which therefore stamped its own readback
    table "not evidence". That table carried the 13074 result the whole
    procedure exists to produce.

    Wrong in the expensive direction, and likelier the worse the link: this
    project has measured 10-second timeouts over a VPN against milliseconds
    elsewhere. So a transport failure gets `None`, and `None` must not read as
    `False` anywhere.
    """
    full_unit.fail_read(
        6099,
        ModbusConnectionError("Connection lost before response was received"),
        register_type="input",
    )
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = runner(full_unit)

    await run._preflight()

    assert run.direct is None
    assert run.conditions["direct_connection"] is None
    # It must not claim a dongle, which is what discards legs A and B.
    assert not any("WiNet-S" in note for note in run.unestablished)
    assert any("could not be settled" in note for note in run.unestablished)


async def test_a_read_that_misses_once_is_retried_before_concluding(
    full_unit: MockModbusUnit,
) -> None:
    """One missed read is what contention looks like, not what a dongle is.

    `SNAPSHOT_PAUSE` already carries this lesson for the before-state reads --
    "on a link somebody else is polling the first one can simply miss" -- and
    the transport probe simply never had it.
    """
    full_unit.input[6099] = 1234
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = runner(full_unit)

    attempts = 0
    original = run.inverter.async_read

    async def flaky(where: Any) -> Any:
        nonlocal attempts
        if where.address == 6099:  # register 6100, from the specification
            attempts += 1
            if attempts == 1:
                raise ModbusConnectionError("lost")
        return await original(where)

    run.inverter.async_read = flaky  # type: ignore[method-assign]

    assert await run._detect_transport() is True
    assert attempts == 2


async def test_a_busy_device_is_retried_rather_than_called_a_dongle(
    full_unit: MockModbusUnit,
) -> None:
    """Exception 0x06 means ask me later, not there is no such register.

    It is the one exception *response* that is not evidence about the address,
    and a Sungrow with too many sessions open is exactly where it turns up.
    """
    full_unit.input[6099] = 1234
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = runner(full_unit)

    attempts = 0
    original = run.inverter.async_read

    async def busy_once(where: Any) -> Any:
        nonlocal attempts
        if where.address == 6099:  # register 6100, from the specification
            attempts += 1
            if attempts == 1:
                raise ServerDeviceBusyError(message="exception 0x06")
        return await original(where)

    run.inverter.async_read = busy_once  # type: ignore[method-assign]

    assert await run._detect_transport() is True
    assert attempts == 2


async def test_the_export_probe_lifts_the_mode_only_when_it_is_allowed(
    full_unit: MockModbusUnit,
) -> None:
    """Leg B on 13074 needs feed-in limitation on, and most houses have it off.

    The register ignores writes entirely while 13087 is off -- no exception, no
    change -- so the probe reports `UNCHANGED` and the one leg that can catch a
    cap read a decade *too large* is simply not performed. Leg C cannot cover
    for it: a cap ten times too big leaves the export where it was, which is
    indistinguishable from the write doing nothing.

    So the register carrying the only firmware quirk this project has found was
    also the one whose readback was routinely unavailable. It is lifted only
    with the owner's leave, because switching it on curtails a real house.
    """
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    probe = next(row for row in PROBES if row.field == "export_power_limit")

    refused = CapabilityTest(inverter, clock=FakeClock())
    await refused._preflight()
    assert await refused._lift_export_mode(probe) is False, "no leave, no lift"

    allowed = CapabilityTest(
        inverter, options=Options(enable_export_limit=True), clock=FakeClock()
    )
    await allowed._preflight()
    assert await allowed._lift_export_mode(probe) is True
    assert full_unit.holding[EXPORT_MODE_ADDRESS] == 0xAA

    # And never for a field that is not the export limit.
    other = next(row for row in PROBES if row.field == "battery_min_soc")
    assert await allowed._lift_export_mode(other) is False


async def test_a_house_cap_below_the_command_is_commanded_under(
    full_unit: MockModbusUnit,
) -> None:
    """800 W of allowed discharge: the check runs at 800 W, and says why."""
    run = await preflighted(full_unit)
    run.snapshot.values["battery_max_discharge_power"] = 800.0

    power = run._under_cap("battery_max_discharge_power", FORCED_EFFECT_W, "discharge")

    assert power == 800.0
    assert any("under the house's own" in note for note in run.unestablished)


async def test_a_house_cap_too_low_to_measure_skips_the_check_and_names_it(
    full_unit: MockModbusUnit,
) -> None:
    """Korsberg's 10 W: the inverter obeys its owner, and that is not a finding."""
    run = await preflighted(full_unit)
    run.snapshot.values["battery_max_charge_power"] = 10.0

    power = run._under_cap("battery_max_charge_power", FORCED_EFFECT_W, "charge")

    assert power is None
    assert any("battery_max_charge_power at 10 W" in note for note in run.unestablished)


async def test_no_house_cap_leaves_the_command_alone(
    full_unit: MockModbusUnit,
) -> None:
    run = await preflighted(full_unit)
    run.snapshot.values.pop("battery_max_charge_power", None)

    assert (
        run._under_cap("battery_max_charge_power", FORCED_EFFECT_W, "charge")
        == FORCED_EFFECT_W
    )


async def test_capped_houses_get_no_forced_check_that_could_only_say_nothing(
    full_unit: MockModbusUnit,
) -> None:
    """With both caps at 10 W, neither forced check is bracketed at all."""
    run = await preflighted(full_unit)
    run.snapshot.values["battery_max_charge_power"] = 10.0
    run.snapshot.values["battery_max_discharge_power"] = 10.0
    run.conditions["soc_percent"] = 50.0
    bracketed: list[str] = []

    async def bracket(check, *_args, **_kwargs):
        bracketed.append(check)

    async def nothing():
        return []

    run._bracket = bracket  # type: ignore[method-assign]
    run._soc_ceiling_effect = nothing  # type: ignore[method-assign]
    run._export_effect = nothing  # type: ignore[method-assign]
    run._pv_cut_effect = nothing  # type: ignore[method-assign]

    await run._effects()

    assert bracketed == []
    assert run.code == 3


async def test_no_forced_discharge_under_the_packs_own_floor(
    full_unit: MockModbusUnit,
) -> None:
    """A minimum of 0 % does not make 8.8 % something to discharge.

    The maintainer's SH10RT: 13058 at 0 %, the pack idle under a 2 kW load at
    8.8 %, and a forced discharge bracketed there read "nothing measurable
    happened" and was kept as the answer.
    """
    run = await preflighted(full_unit)
    run.snapshot.values["battery_min_soc"] = 0.0
    run.conditions["soc_percent"] = 8.8
    bracketed: list[str] = []

    async def bracket(check, *_args, **_kwargs):
        bracketed.append(check)

    async def nothing():
        return []

    run._bracket = bracket  # type: ignore[method-assign]
    run._soc_ceiling_effect = nothing  # type: ignore[method-assign]
    run._export_effect = nothing  # type: ignore[method-assign]
    run._pv_cut_effect = nothing  # type: ignore[method-assign]

    await run._effects()

    assert "forced discharge" not in bracketed
    assert any("nothing to discharge" in note for note in run.unestablished)

    run.conditions["soc_percent"] = 59.0
    bracketed.clear()
    await run._effects()

    assert "forced discharge" in bracketed


@pytest.mark.parametrize(
    ("pv", "tried"), [(9814.0, False), (3500.0, True), (8750.0, True), (8751.0, False)]
)
async def test_a_discharge_without_room_on_the_ac_side_is_not_commanded(
    full_unit: MockModbusUnit, pv: float, tried: bool
) -> None:
    """bigz2012's SH10RS: 9814 W of PV on its 10 kW rating left 1250 W no room.

    It gave 174.5 W there and 1256 W at 3.5 kW of PV, the first judged a
    decade off: the check measured the rating, not the setting.
    """
    full_unit.input[5000] = 100  # 5001: 10 kW
    run = await preflighted(full_unit)
    run.snapshot.values["battery_min_soc"] = 5.0
    run.conditions["soc_percent"] = 60.0
    run.conditions["pv_w"] = pv
    bracketed: list[str] = []

    async def bracket(check, *_args, **_kwargs):
        bracketed.append(check)

    async def nothing():
        return []

    run._bracket = bracket  # type: ignore[method-assign]
    for later in ("_soc_ceiling_effect", "_export_effect", "_pv_cut_effect"):
        setattr(run, later, nothing)

    await run._effects()

    assert ("forced discharge" in bracketed) is tried
    assert any("no room" in note for note in run.unestablished) is not tried


@pytest.mark.parametrize(
    ("mode", "soc", "tried"),
    [(0xAA, 60.0, False), (0xAA, 70.0, True), (0x55, 60.0, True)],
)
async def test_the_backup_reserve_is_a_floor_while_backup_mode_is_on(
    full_unit: MockModbusUnit, mode: int, soc: float, tried: bool
) -> None:
    """At the reserve a forced discharge reads 0 W, and is not judged.

    Mike Grant's SH15T at 60 % with a 60 % reserve: "nothing measurable
    happened", kept as the answer about the firmware
    (`.wiki/wiki/entities/register-13100.md`).
    """
    full_unit.holding[13074] = mode
    run = await preflighted(full_unit)
    run.snapshot.values["battery_min_soc"] = 5.0
    run.snapshot.values["battery_reserved_soc_for_backup"] = 60.0
    run.conditions["soc_percent"] = soc
    bracketed: list[str] = []

    async def bracket(check, *_args, **_kwargs):
        bracketed.append(check)

    async def nothing():
        return []

    run._bracket = bracket  # type: ignore[method-assign]
    for later in ("_soc_ceiling_effect", "_export_effect", "_pv_cut_effect"):
        setattr(run, later, nothing)

    await run._effects()
    assert ("forced discharge" in bracketed) is tried

    # The export it would manufacture needs the same discharge.
    run.unestablished.clear()
    sample = Sample(at=0.0, pv=0.0, battery=0.0, export=0.0, load=400.0, soc=soc)
    await run._force_export(sample)
    refused = any("floor of 60%" in note for note in run.unestablished)
    assert refused is not tried


async def test_the_discharge_bound_is_the_bms_discharge_current(
    full_unit: MockModbusUnit,
) -> None:
    """7 A of charge, 39 A of discharge: 33048 is probed under its own bound.

    Floored to the 100 W step, as the number entities have it.
    """
    full_unit.input.update({5627: 150, 5634: 7, 5635: 39, 13019: 2890})
    run = await preflighted(full_unit)

    assert run.snapshot.battery_ceiling == 2000
    assert run.snapshot.battery_discharge_ceiling == 11200
    assert run.snapshot.bounds["battery_max_charge_power"][1] == 2000
    assert run.snapshot.bounds["battery_max_discharge_power"][1] == 11200
    assert run.snapshot.bounds["battery_forced_charge_discharge_power"][1] == 2000


async def test_an_sbh_is_probed_under_its_live_limit(
    full_unit: MockModbusUnit,
) -> None:
    """The datasheet's 11880 W is no bound for a probe: an SH-T may refuse it.

    P041 refused 1550 W over a live 1450 W, and a refused restore is exit 5.
    """
    full_unit.input.update({5627: 150, 5634: 7, 5635: 39, 13019: 2890, 5638: 2027})
    full_unit.input[13279] = encode_string("SBHBCU-S_22011.04.09", 15)
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = CapabilityTest(inverter, clock=FakeClock(), sungrow_pack=True)
    await run._preflight()

    assert Capability.SUNGROW_BATTERY in run.capabilities
    assert run.snapshot.battery_ceiling == 2000
    assert run.snapshot.battery_discharge_ceiling == 11200


async def test_a_zero_cap_is_not_a_cap(full_unit: MockModbusUnit) -> None:
    """A dongle answers 0 for what it does not forward; that limits nothing."""
    run = await preflighted(full_unit)
    run.snapshot.values["battery_max_charge_power"] = 0.0

    assert (
        run._under_cap("battery_max_charge_power", FORCED_EFFECT_W, "charge")
        == FORCED_EFFECT_W
    )


async def test_a_house_discharge_cap_limits_the_manufactured_export(
    full_unit: MockModbusUnit,
) -> None:
    """The export check discharges to make an export; the house's cap binds it."""
    full_unit.input[13022] = 800
    run = await preflighted(full_unit)
    run.snapshot.values["battery_max_discharge_power"] = 10.0
    sample = Sample(at=0.0, pv=0.0, battery=0.0, export=0.0, load=400.0, soc=80.0)

    assert await run._force_export(sample) is None
    assert any(
        "battery_max_discharge_power at 10 W" in note for note in run.unestablished
    )


# -- leaving out what earlier runs established -------------------------------


async def test_a_skipped_check_is_neither_written_nor_reported(
    full_unit: MockModbusUnit,
) -> None:
    """A run told to skip writes nothing for it, says so, and still restores.

    No row and no note, so a fold keeps the earlier run's verdict rather than
    reading this run as a check that could not be established.
    """
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    before = dict(full_unit.holding)
    skip = frozenset({"battery_min_soc", "battery_max_soc", "forced charge"})
    run = CapabilityTest(inverter, options=Options(skip=skip), clock=FakeClock())

    outcome = await run.async_run()

    assert not {row.field for row in outcome.probes} & skip
    assert "forced charge" not in {row.check for row in outcome.effects}
    assert "battery_max_charge_power" in {row.field for row in outcome.probes}
    assert set(outcome.conditions["skipped_established"]) == skip
    assert not [note for note in outcome.unestablished if "forced charge" in note]
    assert outcome.not_restored == ()
    assert same(full_unit.holding, before)


async def test_a_futile_check_is_left_out_and_recorded_apart(
    full_unit: MockModbusUnit,
) -> None:
    """Left out like an established one, but not called established."""
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    futile = frozenset({"forced charge", "battery_min_soc"})
    run = CapabilityTest(inverter, options=Options(futile=futile), clock=FakeClock())

    outcome = await run.async_run()

    assert "forced charge" not in {row.check for row in outcome.effects}
    assert "battery_min_soc" not in {row.field for row in outcome.probes}
    assert set(outcome.conditions["skipped_futile"]) == futile
    assert "skipped_established" not in outcome.conditions
    assert outcome.not_restored == ()


@pytest.mark.parametrize("left_out_as", ["skip", "futile"])
async def test_the_export_scale_is_asked_while_the_export_check_still_writes(
    full_unit: MockModbusUnit, left_out_as: str
) -> None:
    """The readback of 13074 left out and its behavioural check not: still asked.

    Written at the wrong factor, the check would land a decade off on half the
    firmwares. Left out as established or as futile, alike.
    """
    inverter = SungrowInverter(full_unit)
    await inverter.async_update()
    run = CapabilityTest(
        inverter,
        options=Options(**{left_out_as: frozenset({"export_power_limit"})}),
        clock=FakeClock(),
    )
    asked: list[bool] = []
    original = run._measure_export_scale

    async def measure() -> None:
        asked.append(True)
        await original()

    run._measure_export_scale = measure  # type: ignore[method-assign]

    outcome = await run.async_run()

    assert "export_power_limit" not in {row.field for row in outcome.probes}
    assert asked == [True]


@pytest.mark.parametrize(("multiplies", "factor"), [(False, 1), (True, 10)])
@pytest.mark.parametrize("leave", [True, False])
async def test_a_skipped_readback_still_lifts_the_mode_to_ask_the_export_scale(
    *, multiplies: bool, factor: int, leave: bool
) -> None:
    """With feed-in limitation off the probe declines, so the mode is lifted.

    At swo14 on 2026-11-24 a second run skipped the established readback, so
    nothing lifted the mode, the scale was not determined, and the export
    check wrote 125 for 1250 W on a firmware that stores the word as handed.
    Without leave the mode stays as it was found, and nothing is asked.
    """
    from modbus_connection.mock import MockModbusConnection

    from .conftest import SH10RT_HOLDING_REGISTERS, SH10RT_INPUT_REGISTERS

    unit = MockModbusConnection().for_unit(1)
    unit.input = dict(SH10RT_INPUT_REGISTERS)
    unit.holding = dict(SH10RT_HOLDING_REGISTERS)
    unit.input[5621] = 0
    unit.input[5622] = 1000
    unit.holding[EXPORT_LIMIT_ADDRESS] = 10000
    unit.holding[EXPORT_MODE_ADDRESS] = 0x55
    firmware(unit, multiplies=multiplies)
    modes: list[int] = []
    plain = unit.write_register

    async def write_register(address: int, value: int) -> None:
        if address == EXPORT_MODE_ADDRESS:
            modes.append(value)
        await plain(address, value)

    unit.write_register = write_register  # type: ignore[method-assign]
    inverter = SungrowInverter(unit)
    await inverter.async_update()
    run = CapabilityTest(
        inverter,
        options=Options(
            skip=frozenset({"export_power_limit"}), enable_export_limit=leave
        ),
        clock=FakeClock(),
    )
    await run._preflight()

    rows = await run._readback()

    assert "export_power_limit" not in {row.field for row in rows}
    assert run.export_write_scale == (factor if leave else None)
    assert modes == ([0xAA, 0x55] if leave else [])
    assert unit.holding[EXPORT_LIMIT_ADDRESS] == 10000
    assert unit.holding[EXPORT_MODE_ADDRESS] == 0x55

    if leave:
        # What the export check then writes lands at the watts it means.
        unit.holding[EXPORT_MODE_ADDRESS] = 0xAA
        export = next(row for row in PROBES if row.field == "export_power_limit")
        assert await run._write(export, 1250.0) is None
        assert unit.holding[EXPORT_LIMIT_ADDRESS] == 1250
