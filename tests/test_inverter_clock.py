"""The inverter's own clock (#833): two sensors, a button, and its check."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from typing import Any
from unittest.mock import patch

from modbus_connection import (
    IllegalDataAddressError,
    ModbusTimeoutError,
    ServerDeviceFailureError,
)
from modbus_connection.mock import MockModbusUnit
import pytest

from custom_components.sungrow_modbus.const import (
    CAPABILITY_TEST_OPTIONS,
    CONF_CAPABILITY_TEST_CLOCK,
    CONF_MODE,
    DOMAIN,
    MODE_DEVICES,
)
from custom_components.sungrow_modbus.diagnosis_settings import permissions
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from sungrow_modbus import SungrowInverter, clock
from sungrow_modbus.capability_test import (
    CONFIRMED,
    INCONCLUSIVE,
    NO_EFFECT,
    REFUSED,
    SKIPPED,
    CapabilityTest,
    Options,
    unlock,
)
from sungrow_modbus.capability_test.clock_steps import CLOCK_OFFSET
from sungrow_modbus.capability_test.effects_clock import CHECK
from sungrow_modbus.capability_test.records import Snapshot
from sungrow_modbus.hybrid_inverter.capabilities import (
    Capability,
    awaiting_test,
    resolve,
)

from .conftest import REFERENCE_FIRMWARE, SERIAL, FakeClock, encode_string
from .flow_helpers import setup_inverter_entry as _setup
from .sg_helpers import ENTRY_DATA, SG_INPUT, sg_unit

#: Protocol address of register 5000, one below it.
CLOCK = 4999
INVERTER_FIRMWARE_ADDRESS = 13249
NOON = datetime(2026, 12, 1, 11, 0, 0, tzinfo=UTC).timestamp()


class House:
    """An inverter whose clock runs, `offset` seconds from UTC."""

    def __init__(self, unit: MockModbusUnit, offset: float) -> None:
        """Answer 5000-5005 from a clock, and move it where one is written."""
        self.unit, self.offset = unit, offset
        self.time = FakeClock()
        self.written: list[list[int]] = []
        self.takes = True
        self.runs = True
        self.fails: Exception | None = None
        self._plain_read = unit.read_holding_registers
        self._plain_write = unit.write_registers
        unit.read_holding_registers = self._read  # type: ignore[method-assign]
        unit.write_registers = self._write  # type: ignore[method-assign]
        self.show()

    def wall(self) -> float:
        """Return the test machine's time."""
        return NOON + self.time.now

    def show(self) -> None:
        """Put the clock's present reading into the registers."""
        now = datetime.fromtimestamp(self.wall() + self.offset, UTC)
        for i, word in enumerate(clock.encode(now)):
            self.unit.holding[CLOCK + i] = word

    async def _read(self, address: int, count: int, **kwargs: Any) -> Any:
        if self.runs:
            self.show()
        return await self._plain_read(address, count, **kwargs)

    async def _write(self, address: int, values: list[int], **kwargs: Any) -> None:
        if address != CLOCK:
            await self._plain_write(address, values, **kwargs)
            return
        self.written.append(list(values))
        if self.takes:
            to = datetime(*values, tzinfo=UTC).timestamp()  # type: ignore[arg-type,misc]
            self.offset = to - self.wall()
            self.show()
        if self.fails is not None:
            raise self.fails


async def _run(house: House, **options: Any) -> CapabilityTest:
    inverter = SungrowInverter(house.unit)
    await inverter.async_update()
    run = CapabilityTest(
        inverter, options=Options(**{"clock": True, **options}), clock=house.time
    )
    run.wall_time = house.wall
    await run._preflight()
    run.direct = True
    return run


@pytest.fixture
def house(sungrow_unit: MockModbusUnit) -> House:
    """Return an inverter an hour east of UTC, and 100 s behind."""
    return House(sungrow_unit, 3500.0)


# -- the check ---------------------------------------------------------------


async def test_a_clock_that_runs_on_from_the_written_time_confirms(
    house: House,
) -> None:
    run = await _run(house)
    [row] = await run._clock_effect()
    assert row.check == CHECK
    assert row.verdict == CONFIRMED
    assert row.during == pytest.approx(60, abs=2)
    # Back at its own offset, not at the time it showed before.
    assert house.offset == pytest.approx(3500, abs=1.5)
    assert len(house.written) == 2


async def test_the_snapshot_holds_the_offset_before_the_write(house: House) -> None:
    run = await _run(house)
    kept: list[tuple[dict[str, Any], int]] = []

    async def keep(snapshot: Snapshot) -> None:
        kept.append((snapshot.to_dict(), len(house.written)))

    run._on_snapshot = keep
    await run._clock_effect()
    first, writes_before = kept[0]
    assert writes_before == 0
    assert first["values"][CLOCK_OFFSET] == pytest.approx(3500, abs=1.5)
    assert CLOCK_OFFSET in first["touched"]
    assert CLOCK_OFFSET in first["moved"]


async def test_no_snapshot_no_write(house: House) -> None:
    run = await _run(house)

    async def keep(_snapshot: Snapshot) -> None:
        raise OSError("disk full")

    run._on_snapshot = keep
    with pytest.raises(OSError, match="disk full"):
        await run._clock_effect()
    assert house.written == []


async def test_without_leave_nothing_is_written(house: House) -> None:
    run = await _run(house, clock=False)
    assert await run._clock_effect() == []
    assert house.written == []


async def test_a_dry_run_writes_nothing(house: House) -> None:
    run = await _run(house, dry_run=True)
    [row] = await run._clock_effect()
    assert row.verdict == SKIPPED
    assert house.written == []


@pytest.mark.parametrize("hours", [12.5, 13.5])
async def test_not_around_the_inverters_midnight(
    sungrow_unit: MockModbusUnit, hours: float
) -> None:
    house = House(sungrow_unit, hours * 3600)
    run = await _run(house)
    assert await run._clock_effect() == []
    assert house.written == []
    assert any(note.startswith("no inverter clock check") for note in run.unestablished)


@pytest.mark.parametrize(
    ("direct", "verdict"), [(True, NO_EFFECT), (None, INCONCLUSIVE)]
)
async def test_a_clock_that_ignores_the_write(
    house: House, direct: bool | None, verdict: str
) -> None:
    house.takes = False
    run = await _run(house)
    run.direct = direct
    [row] = await run._clock_effect()
    assert row.verdict == verdict


async def test_a_clock_that_stands_still_is_not_confirmed(house: House) -> None:
    run = await _run(house)
    house.runs = False
    [row] = await run._clock_effect()
    assert row.verdict == INCONCLUSIVE


@pytest.mark.parametrize(
    ("error", "verdict"),
    [
        (ServerDeviceFailureError("no"), REFUSED),
        (ModbusTimeoutError("lost"), INCONCLUSIVE),
    ],
)
async def test_a_failed_write_that_landed_is_put_back(
    house: House, error: Exception, verdict: str
) -> None:
    """An answer that never came says nothing about whether the clock moved."""
    run = await _run(house)
    house.fails = error
    [row] = await run._clock_effect()
    assert row.verdict == verdict
    assert house.offset == pytest.approx(3500, abs=1.5)


# -- the restore -------------------------------------------------------------


async def test_a_leftover_goes_back_by_offset_hours_later(house: House) -> None:
    """A run that died after its write: a repair later gives the offset back."""
    run = await _run(house)
    run.snapshot.values[CLOCK_OFFSET] = 3500.0
    await run._write_clock(3560.0)
    left = Snapshot.from_dict(run.snapshot.to_dict()).narrowed()
    assert list(left.values) == [CLOCK_OFFSET]

    house.time.now += 5 * 3600
    later = CapabilityTest(SungrowInverter(house.unit), clock=house.time)
    later.wall_time = house.wall
    [row] = await later.async_restore(left)
    assert row.field == CLOCK_OFFSET
    assert row.restored
    assert house.offset == pytest.approx(3500, abs=1.5)


async def test_a_clock_that_will_not_go_back_is_code_5(house: House) -> None:
    run = await _run(house)
    run.snapshot.values[CLOCK_OFFSET] = 3500.0
    await run._write_clock(3560.0)
    house.takes = False
    house.fails = ServerDeviceFailureError("no")
    rows = {row.field: row for row in await run.async_restore()}
    assert not rows[CLOCK_OFFSET].restored
    assert run.code == 5


async def test_a_whole_run_leaves_the_clock_where_it_was(house: House) -> None:
    inverter = SungrowInverter(house.unit)
    await inverter.async_update()
    run = CapabilityTest(inverter, options=Options(clock=True), clock=house.time)
    run.wall_time = house.wall
    outcome = await run.async_run()
    assert house.offset == pytest.approx(3500, abs=1.5)
    assert all(row.restored for row in outcome.restores if row.field == CLOCK_OFFSET)


# -- the gate ----------------------------------------------------------------


def test_only_the_devices_own_test_unlocks_it() -> None:
    answered = frozenset({Capability.CLOCK})
    assert Capability.CLOCK_CONTROL not in resolve(1, answered)
    here = frozenset({unlock.CONFIRMS[CHECK]})
    assert Capability.CLOCK_CONTROL in resolve(1, answered, confirmed_here=here)
    assert Capability.CLOCK_CONTROL not in resolve(1, frozenset(), confirmed_here=here)


def test_a_firmware_it_was_watched_on_has_it_and_the_others_await_it() -> None:
    answered = frozenset({Capability.CLOCK})
    assert Capability.CLOCK_CONTROL in resolve(1, answered, REFERENCE_FIRMWARE)
    assert Capability.CLOCK_CONTROL not in awaiting_test(answered, REFERENCE_FIRMWARE)
    assert Capability.CLOCK_CONTROL in awaiting_test(answered, None)


async def test_it_is_promised_only_where_the_test_would_try_it(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """The check is off by default, and then a test unlocks no clock."""
    entry = await _setup(hass, sungrow_unit)
    runtime = entry.runtime_data
    runtime.capabilities = frozenset({Capability.CLOCK})
    runtime.firmware = (None, "SAPPHIRE-H_B001.V000.P999")
    assert runtime.diagnosis.awaiting_test() == frozenset()
    hass.config_entries.async_update_entry(
        entry, options={**entry.options, CONF_CAPABILITY_TEST_CLOCK: True}
    )
    assert runtime.diagnosis.awaiting_test() == {Capability.CLOCK_CONTROL}


def test_the_permission_is_off_until_switched_on() -> None:
    assert not permissions({})["clock"]
    assert permissions({CONF_CAPABILITY_TEST_CLOCK: True})["clock"]
    assert CONF_CAPABILITY_TEST_CLOCK in CAPABILITY_TEST_OPTIONS


# -- in Home Assistant -------------------------------------------------------


def _show(unit: MockModbusUnit, when: datetime) -> None:
    for i, word in enumerate(clock.encode(when)):
        unit.holding[CLOCK + i] = word


@contextmanager
def _at(when: datetime) -> Iterator[None]:
    """Read every clock block at `when`."""
    with patch("sungrow_modbus.clock.time.time", return_value=when.timestamp()):
        yield


async def _enabled(hass: HomeAssistant, keys: tuple[str, ...]) -> dict[str, str]:
    """Enable the entities as an owner does before setup; return their ids."""
    registry = er.async_get(hass)
    return {
        key: registry.async_get_or_create(
            platform, DOMAIN, f"{SERIAL}_{key}", disabled_by=None
        ).entity_id
        for platform, key in (
            ("sensor", "inverter_clock"),
            ("sensor", "inverter_clock_offset"),
        )
        if key in keys
    }


async def test_the_offset_is_shown_and_the_time_is_disabled_until_enabled(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    _show(sungrow_unit, datetime(2026, 12, 1, 12, 0, 0, tzinfo=UTC))
    await _setup(hass, sungrow_unit)
    registry = er.async_get(hass)
    for key, disabled in (("inverter_clock", True), ("inverter_clock_offset", False)):
        entity_id = registry.async_get_entity_id("sensor", DOMAIN, f"{SERIAL}_{key}")
        assert entity_id is not None
        assert (registry.async_get(entity_id).disabled_by is not None) is disabled
    assert not registry.async_get_entity_id(
        "button", DOMAIN, f"{SERIAL}_set_inverter_clock"
    )


async def test_the_time_and_the_offset(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    await hass.config.async_set_time_zone("Europe/Berlin")
    ids = await _enabled(hass, ("inverter_clock", "inverter_clock_offset"))
    # 12:00 in Berlin, and the inverter 96 s behind.
    _show(sungrow_unit, datetime(2026, 12, 1, 11, 58, 24, tzinfo=UTC))
    with _at(datetime(2026, 12, 1, 11, 0, 0, 500000, tzinfo=UTC)):
        await _setup(hass, sungrow_unit)
    shown = hass.states.get(ids["inverter_clock"])
    assert dt_util.parse_datetime(shown.state) == datetime(
        2026, 12, 1, 10, 58, 24, tzinfo=UTC
    )
    offset = hass.states.get(ids["inverter_clock_offset"])
    assert float(offset.state) == -96
    assert offset.attributes["unit_of_measurement"] == "s"


async def test_a_missed_change_to_summer_time_is_an_hour(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    await hass.config.async_set_time_zone("Europe/Berlin")
    ids = await _enabled(hass, ("inverter_clock_offset",))
    _show(sungrow_unit, datetime(2026, 7, 1, 11, 0, 0, tzinfo=UTC))
    with _at(datetime(2026, 7, 1, 10, 0, 0, 500000, tzinfo=UTC)):
        await _setup(hass, sungrow_unit)
    assert float(hass.states.get(ids["inverter_clock_offset"]).state) == -3600


async def test_the_button_sets_home_assistants_time(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    _show(sungrow_unit, dt_util.now() - timedelta(minutes=5))
    written: list[list[int]] = []
    plain = sungrow_unit.write_registers

    async def write(address: int, values: list[int], **kwargs: Any) -> None:
        if address == CLOCK:
            written.append(list(values))
        await plain(address, values, **kwargs)

    sungrow_unit.write_registers = write  # type: ignore[method-assign]
    # The firmware its write was watched on.
    sungrow_unit.input[INVERTER_FIRMWARE_ADDRESS] = encode_string(
        REFERENCE_FIRMWARE, 15
    )
    await _setup(hass, sungrow_unit)
    entity_id = er.async_get(hass).async_get_entity_id(
        "button", DOMAIN, f"{SERIAL}_set_inverter_clock"
    )
    assert entity_id is not None
    assert written == []  # Setup writes nothing.
    await hass.services.async_call(
        "button", "press", {"entity_id": entity_id}, blocking=True
    )
    [words] = written
    local = dt_util.now().replace(tzinfo=None)
    assert abs((datetime(*words) - local).total_seconds()) <= 2  # type: ignore[arg-type,misc]  # noqa: DTZ001


async def test_setting_the_clock_drops_it_from_a_leftover(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """A repair later must not undo what the owner set."""
    from custom_components.sungrow_modbus.capability_test import (
        async_keep,
        async_leftover,
    )
    from custom_components.sungrow_modbus.write_owner import async_owner_wrote

    entry = await _setup(hass, sungrow_unit)
    await async_keep(
        hass,
        entry,
        Snapshot(
            taken_at=0.0,
            values={CLOCK_OFFSET: 3500.0},
            touched=[CLOCK_OFFSET],
            moved=[CLOCK_OFFSET],
        ),
    )
    await async_owner_wrote(hass, entry, "clock", [(CLOCK, 2026)])
    assert await async_leftover(hass, entry) is None


async def _sg_sensors(hass: HomeAssistant, words: dict[int, int]) -> list[str]:
    """Set up an SG holding `words`; return the clock sensors it got."""
    unit = sg_unit(
        {
            **SG_INPUT,
            **dict(enumerate(encode_string("LCD_BERYL-S_V11_V01_A", 15), start=4953)),
        }
    )
    unit.holding = dict(words)

    async def answer(address: int, count: int) -> list[int]:
        if any(a not in words for a in range(address, address + count)):
            raise IllegalDataAddressError(message="illegal data address")
        return [words[a] for a in range(address, address + count)]

    unit.read_holding_registers = answer  # type: ignore[method-assign]
    await _setup(hass, unit, data={**ENTRY_DATA, CONF_MODE: MODE_DEVICES})
    return sorted(
        item.unique_id.removeprefix(f"{SERIAL}_")
        for item in er.async_get(hass).entities.values()
        if item.unique_id.endswith(("inverter_clock", "inverter_clock_offset"))
    )


async def test_an_sg_has_the_sensors_and_no_button(hass: HomeAssistant) -> None:
    now = clock.encode(dt_util.now())
    words = dict(enumerate(now, start=CLOCK))
    assert await _sg_sensors(hass, words) == ["inverter_clock", "inverter_clock_offset"]


async def test_an_sg_missing_a_clock_word_has_none(hass: HomeAssistant) -> None:
    now = clock.encode(dt_util.now())
    words = dict(enumerate(now, start=CLOCK)) | {CLOCK + 1: 0xFFFF}
    assert await _sg_sensors(hass, words) == []
