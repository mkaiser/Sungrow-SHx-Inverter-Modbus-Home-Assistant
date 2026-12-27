"""The iHomeManager's table on the documented-device engine, and its entry.

The fake answers by protocol address, as V1.0.2 table 4 and the one unit read
here describe the words. A simulator cannot produce a finding: this checks
the table, its refusals and the entry's wiring, not what an iHomeManager does.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any
from unittest.mock import patch

from modbus_connection import (
    IllegalDataAddressError,
    IllegalDataValueError,
    ServerDeviceFailureError,
)
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus.const import (
    CONF_KIND,
    CONF_TLS,
    CONF_UNIT_ID,
    DOMAIN,
    KIND_IHOMEMANAGER,
    KIND_LOGGER,
)
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from sungrow_modbus.capability_test.documented import (
    CONFIRMED,
    INCONCLUSIVE,
    MATCH,
    NO_EFFECT,
    OFF_BY,
    REFUSED,
    SKIPPED,
    DocumentedCapabilityTest,
    Options,
)
from sungrow_modbus.ihomemanager import capability_test as ihm

from .conftest import FakeClock
from .unit_247_helpers import HOST, setup_unit_247, unit_247

#: Protocol addresses, one below the document's registers.
FEED_IN = 8027  # 8028
FEED_IN_RATIO = 8030  # 8031
ACTIVE = 8050  # 8051
ACTIVE_RATIO = 8051  # 8052


class FakeIHomeManager:
    """Holds its settings as the unit read on 2026-11-10 did, and takes writes."""

    fresh = False

    def __init__(self) -> None:
        """Start as the unit read here: feed-in off, the active limitation unset."""
        self.holding = {
            FEED_IN: 0x55,
            FEED_IN_RATIO: 0,
            ACTIVE: 0,
            ACTIVE_RATIO: 0x7FFF,
        }
        #: A 10 kW system: what it makes, what the house uses and what it
        #: would export unlimited. Export reads negative at 8157 here.
        self.rated_w = 10_000
        self.inverter_w = 6_000
        self.load_w = 1_000
        self.ignores_cap = False
        #: As every unit so far: 8031 refused with 0x04 while 8028 is off.
        self.ratio_needs_switch = False
        self.writes: list[tuple[int, int]] = []

    def _grid_w(self) -> int:
        surplus = self.inverter_w - self.load_w
        if self.holding[FEED_IN] in (0xAA, 1) and not self.ignores_cap:
            surplus = min(surplus, self.holding[FEED_IN_RATIO] * self.rated_w // 1000)
        return -surplus

    def _inputs(self) -> dict[int, int]:
        """Input 8145-8160 by protocol address: U32 and S32, low word first."""

        def words(value: int, scale: int) -> tuple[int, int]:
            raw = (value // scale) & 0xFFFFFFFF
            return raw & 0xFFFF, raw >> 16

        out = dict.fromkeys(range(8144, 8160), 0)
        for at, value, scale in (
            (8144, self.rated_w, 100),
            (8154, self.inverter_w, 10),
            (8156, self._grid_w(), 10),
            (8158, self.load_w, 10),
        ):
            out[at], out[at + 1] = words(value, scale)
        return out

    async def read(self, space: str, address: int, count: int) -> list[int]:
        """Answer from the registers it holds; refuse the rest, as a device does."""
        table = self.holding if space == "holding" else self._inputs()
        if any(a not in table for a in range(address, address + count)):
            raise IllegalDataAddressError(message="illegal data address")
        return [table[a] for a in range(address, address + count)]

    async def read_fresh(self, space: str, address: int, count: int) -> list[int]:
        """Answer as `read`: one connection."""
        return await self.read(space, address, count)

    async def write(self, address: int, words: Sequence[int]) -> None:
        """Take a write, refusing a ratio past 100 % as a device would."""
        if address == ACTIVE_RATIO and words[0] > 1000:
            raise IllegalDataValueError(message="exception 0x03")
        if (
            self.ratio_needs_switch
            and address == FEED_IN_RATIO
            and self.holding[FEED_IN] not in (0xAA, 1)
            and words[0] != self.holding[FEED_IN_RATIO]
        ):
            raise ServerDeviceFailureError(message="exception 0x04")
        for offset, word in enumerate(words):
            self.writes.append((address + offset, word))
            self.holding[address + offset] = word


async def _run(
    fake: FakeIHomeManager, checks: frozenset[str] = ihm.READBACK_CHECKS
) -> Any:
    async def keep(_snapshot: dict[str, Any]) -> None:
        return None

    return await DocumentedCapabilityTest(
        fake,
        ihm.TABLE,
        Options(leave=True, checks=checks),
        clock=FakeClock(),
        on_snapshot=keep,
    ).async_run()


def _steps(outcome: Any) -> dict[str, Any]:
    return {step.name: step for step in outcome.steps}


async def test_the_feed_in_limitation_is_read_back_in_both_orders() -> None:
    """Value first, then enable; enable first, then value. The ratio goes back first."""
    fake = FakeIHomeManager()
    before = dict(fake.holding)

    outcome = await _run(fake)

    steps = _steps(outcome)
    assert steps["feed_in_limitation_readback"].verdict == MATCH
    assert steps["feed_in_limitation_readback_switch_first"].verdict == MATCH
    feed_in = [w for w in fake.writes if w[0] in (FEED_IN, FEED_IN_RATIO)]
    assert feed_in == [
        # value first, then enable
        (FEED_IN_RATIO, 1000),
        (FEED_IN, 0xAA),
        (FEED_IN_RATIO, 0),
        (FEED_IN, 0x55),
        # enable first, then value
        (FEED_IN, 0xAA),
        (FEED_IN_RATIO, 1000),
        (FEED_IN_RATIO, 0),
        (FEED_IN, 0x55),
    ]
    assert fake.holding == before
    assert outcome.code != 5


async def test_a_ratio_refused_while_off_is_taken_switch_first() -> None:
    """What the units did: 0x04 for 8031 while 8028 is off. The house goes back."""
    fake = FakeIHomeManager()
    fake.ratio_needs_switch = True
    before = dict(fake.holding)

    outcome = await _run(fake)

    steps = _steps(outcome)
    assert steps["feed_in_limitation_readback"].verdict == REFUSED
    assert steps["feed_in_limitation_readback_switch_first"].verdict == MATCH
    assert fake.holding == before
    assert outcome.code == 3
    assert not outcome.not_restored


async def test_an_undocumented_state_is_not_written() -> None:
    """The unit read here: 8051 = 0 and 8052 = 0x7FFF, neither documented."""
    fake = FakeIHomeManager()

    outcome = await _run(fake)

    step = _steps(outcome)["active_power_limitation_readback"]
    assert step.verdict == SKIPPED
    assert step.tried, "the device's own state, not the moment: three and done"
    assert all(a not in (ACTIVE, ACTIVE_RATIO) for a, _ in fake.writes)


async def test_a_limitation_that_is_on_is_never_lifted() -> None:
    """A site's feed-in cap is not this test's to lift, even to 100 %."""
    fake = FakeIHomeManager()
    fake.holding[FEED_IN] = 0xAA
    fake.holding[FEED_IN_RATIO] = 600

    outcome = await _run(fake)

    assert _steps(outcome)["feed_in_limitation_readback"].verdict == SKIPPED
    assert all(a not in (FEED_IN, FEED_IN_RATIO) for a, _ in fake.writes)


async def test_the_documents_encoding_is_written_where_the_device_reads_it() -> None:
    fake = FakeIHomeManager()
    fake.holding[FEED_IN] = 0  # V1.0.2's off

    outcome = await _run(fake)

    assert _steps(outcome)["feed_in_limitation_readback"].verdict == MATCH
    assert (FEED_IN, 1) in fake.writes
    assert fake.holding[FEED_IN] == 0


async def test_a_ratio_already_at_100_is_written_99() -> None:
    """So the readback shows a change, still limiting nothing."""
    fake = FakeIHomeManager()
    fake.holding[ACTIVE] = 0x55
    fake.holding[ACTIVE_RATIO] = 1000

    outcome = await _run(fake)

    assert _steps(outcome)["active_power_limitation_readback"].verdict == MATCH
    assert (ACTIVE_RATIO, 990) in fake.writes
    assert fake.holding[ACTIVE_RATIO] == 1000


async def test_export_follows_the_cap_and_the_sign_is_recorded() -> None:
    fake = FakeIHomeManager()
    before = dict(fake.holding)

    outcome = await _run(fake, ihm.EFFECT_CHECKS)

    step = _steps(outcome)["feed_in_limitation_effect"]
    assert step.verdict == CONFIRMED, step.detail
    assert "export reads negative" in step.detail
    # 5 kW of export: a cap near half of it, 25 % of 10 kW, set after the
    # switch is on; the ratio goes back first.
    assert fake.writes == [
        (FEED_IN, 0xAA),
        (FEED_IN_RATIO, 250),
        (FEED_IN_RATIO, 0),
        (FEED_IN, 0x55),
    ]
    assert fake.holding == before


async def test_the_cap_works_where_the_ratio_needs_the_switch_on() -> None:
    fake = FakeIHomeManager()
    fake.ratio_needs_switch = True
    before = dict(fake.holding)

    outcome = await _run(fake, ihm.EFFECT_CHECKS)

    assert _steps(outcome)["feed_in_limitation_effect"].verdict == CONFIRMED
    assert fake.holding == before
    assert outcome.code == 0


async def test_a_cap_that_changes_nothing_is_no_effect() -> None:
    fake = FakeIHomeManager()
    fake.ignores_cap = True

    outcome = await _run(fake, ihm.EFFECT_CHECKS)

    assert _steps(outcome)["feed_in_limitation_effect"].verdict == NO_EFFECT


async def test_export_that_stays_down_after_the_restore_is_not_the_cap() -> None:
    """A cloud while the cap was on: under it, and still under it once lifted."""

    class Cloud(FakeIHomeManager):
        async def write(self, address: int, words: Sequence[int]) -> None:
            await super().write(address, words)
            if address == FEED_IN and words[0] == 0xAA:
                self.inverter_w = 1_500

    fake = Cloud()
    before = dict(fake.holding)

    outcome = await _run(fake, ihm.EFFECT_CHECKS)

    step = _steps(outcome)["feed_in_limitation_effect"]
    assert step.verdict == INCONCLUSIVE
    assert "after the restore" in step.detail
    assert fake.holding == before


async def test_drawing_from_the_grid_is_not_export_of_the_same_size() -> None:
    """The house switched 11 kW on: 5 kW of import is not a cap without effect."""

    class Oven(FakeIHomeManager):
        async def write(self, address: int, words: Sequence[int]) -> None:
            await super().write(address, words)
            if address == FEED_IN and words[0] == 0xAA:
                self.load_w = 11_000

    outcome = await _run(Oven(), ihm.EFFECT_CHECKS)

    assert _steps(outcome)["feed_in_limitation_effect"].verdict == INCONCLUSIVE


async def test_no_export_is_not_a_try_and_writes_nothing() -> None:
    """A night, or a house using what it makes: the moment, not the device."""
    fake = FakeIHomeManager()
    fake.inverter_w = 800

    outcome = await _run(fake, ihm.EFFECT_CHECKS)

    step = _steps(outcome)["feed_in_limitation_effect"]
    assert step.verdict == INCONCLUSIVE
    assert not step.tried
    assert fake.writes == []


async def test_the_cap_is_never_written_over_a_limitation_that_is_on() -> None:
    fake = FakeIHomeManager()
    fake.holding[FEED_IN] = 0xAA
    fake.holding[FEED_IN_RATIO] = 700

    outcome = await _run(fake, ihm.EFFECT_CHECKS)

    assert _steps(outcome)["feed_in_limitation_effect"].verdict == SKIPPED
    assert fake.writes == []


async def test_an_unavailable_reading_is_none_not_a_figure() -> None:
    """0xFFFFFFFF and 0x7FFFFFFF are the document's "unavailable", not watts."""

    class Unavailable:
        async def read(self, space: str, address: int, count: int) -> list[int]:
            words = [0] * count
            words[0:2] = [0xFFFF, 0xFFFF]  # rated power, U32
            words[12:14] = [0xFFFF, 0x7FFF]  # grid power, S32, low word first
            words[14:16] = [0x2710, 0]  # load: 10000 * 10 W
            return words

    sample = await ihm.sample(Unavailable())  # type: ignore[arg-type]
    assert sample["rated_w"] is None
    assert sample["grid_w"] is None
    assert sample["load_w"] == 100000
    assert ihm._exporting(sample) == "the system's power did not read"


def test_the_cap_waits_for_export_on_the_last_poll() -> None:
    needs = ihm.NEEDS["feed_in_limitation_effect"][1]
    exporting = {"rated_w": 10_000, "inverter_w": 6_000, "load_w": 1_000}
    assert needs({**exporting, "grid_w": -5_000})
    assert needs({**exporting, "grid_w": 5_000}), "whichever sign export has"
    assert not needs({**exporting, "grid_w": -200})
    assert not needs({**exporting, "inverter_w": 900, "grid_w": 3_000})
    assert not needs({})


# -- the forced charge and discharge -----------------------------------------------

EMS_MODE = 8023  # 8024
COMMAND = 8024  # 8025
POWER = 8025  # 8026, low word first


class FakeForced(FakeIHomeManager):
    """A system whose battery follows 8025/8026 in compulsory mode.

    `battery_w` is positive on discharge, as the units read so far suggest;
    `sign` turns that round, because no document gives it.
    """

    def __init__(self) -> None:
        """Start as the second unit read did: self-consumption, stop, 0 kW."""
        super().__init__()
        self.holding.update(dict.fromkeys(range(EMS_MODE, EMS_MODE + 10), 0))
        self.holding.update({EMS_MODE: 1, COMMAND: 0xCC, FEED_IN: 0x55, 8032: 600})
        self.pv_w = 3_000
        self.idle_w = 300
        self.level = 55.0
        self.charge_limit_w = 7_600
        self.discharge_limit_w = 5_000
        self.sign = 1
        self.obeys = True
        self.lets_go = True
        self.live = False
        self._forced = 0

    def _battery_w(self) -> int:
        if self.obeys and self.holding[EMS_MODE] == 5:
            asked = self.holding[POWER] * 100
            self._forced = {0xAA: -asked, 0xBB: asked}.get(self.holding[COMMAND], 0)
            return self._forced
        return self.idle_w if self.lets_go or not self._forced else self._forced

    def _inputs(self) -> dict[int, int]:
        battery = self._battery_w()
        self.inverter_w = self.pv_w + battery
        out = super()._inputs()
        raw = (self.sign * battery // 10) & 0xFFFFFFFF
        return out | {
            8150: self.charge_limit_w // 100,
            8151: 2,
            8152: self.discharge_limit_w // 100,
            8153: 2,
            8160: raw & 0xFFFF,
            8161: raw >> 16,
            8162: round(self.level * 10),
        }

    async def write(self, address: int, words: Sequence[int]) -> None:
        """Take a write; a live pair outside compulsory mode ignores it."""
        if self.live and address in (COMMAND, POWER) and self.holding[EMS_MODE] != 5:
            self.writes.extend((address + i, w) for i, w in enumerate(words))
            return
        await super().write(address, words)


async def _force(fake: FakeForced, *checks: str) -> Any:
    async def keep(_snapshot: dict[str, Any]) -> None:
        return None

    return await DocumentedCapabilityTest(
        fake,
        ihm.TABLE,
        Options(leave=True, checks=frozenset(checks) or ihm.FORCED_CHARGE_CHECKS),
        clock=FakeClock(),
        on_snapshot=keep,
    ).async_run()


@pytest.mark.parametrize("sign", [1, -1])
async def test_a_forced_charge_and_discharge_are_followed_and_put_back(
    sign: int,
) -> None:
    fake = FakeForced()
    fake.sign = sign
    before = dict(fake.holding)

    outcome = await _force(fake)

    steps = _steps(outcome)
    assert steps["forced_charge"].verdict == CONFIRMED, steps["forced_charge"].detail
    assert steps["forced_discharge"].verdict == CONFIRMED
    assert "heartbeat 600 s" in steps["forced_charge"].detail
    assert fake.holding == before
    assert outcome.code == 0


async def test_the_mode_is_written_last_and_put_back_first() -> None:
    fake = FakeForced()

    await _force(fake, "forced_charge")

    assert fake.writes == [
        (POWER, 20),
        (POWER + 1, 0),
        (COMMAND, 0xAA),
        (EMS_MODE, 5),
        (EMS_MODE, 1),
        (COMMAND, 0xCC),
        (POWER, 0),
        (POWER + 1, 0),
    ]


async def test_a_live_command_pair_never_reaches_compulsory_mode() -> None:
    """If 8025/8026 mirror the battery, their readback fails before the mode."""
    fake = FakeForced()
    fake.live = True

    outcome = await _force(fake)

    assert all(address != EMS_MODE for address, _ in fake.writes)
    assert _steps(outcome)["forced_charge"].verdict == OFF_BY
    assert outcome.code != 5


@pytest.mark.parametrize(
    ("register", "word"), [(EMS_MODE, 4), (EMS_MODE, 5), (COMMAND, 0xBB), (COMMAND, 0)]
)
async def test_nothing_is_forced_unless_the_system_is_at_rest(
    register: int, word: int
) -> None:
    """The first unit read here held discharge in self-consumption."""
    fake = FakeForced()
    fake.holding[register] = word
    fake.obeys = False

    outcome = await _force(fake)

    assert fake.writes == []
    assert {s.verdict for s in outcome.steps} == {SKIPPED}


@pytest.mark.parametrize(
    ("field", "value", "why"),
    [
        ("level", 10.0, "at 10 %"),
        ("level", 95.0, "at 95 %"),
        ("charge_limit_w", 900, "allows 900 W"),
        ("idle_w", -1_500, "1500 W already"),
    ],
)
async def test_the_wrong_moment_writes_nothing(
    field: str, value: float, why: str
) -> None:
    fake = FakeForced()
    setattr(fake, field, value)

    outcome = await _force(fake, "forced_charge")

    step = _steps(outcome)["forced_charge"]
    assert step.verdict == INCONCLUSIVE
    assert not step.tried
    assert why in step.detail
    assert fake.writes == []


async def test_a_battery_that_ignores_the_command_is_no_effect() -> None:
    fake = FakeForced()
    fake.obeys = False

    outcome = await _force(fake)

    steps = _steps(outcome)
    assert {steps[name].verdict for name in ihm.FORCED_CHARGE_CHECKS} == {NO_EFFECT}
    assert fake.holding[EMS_MODE] == 1


async def test_a_battery_that_stays_forced_is_not_confirmed() -> None:
    fake = FakeForced()
    fake.lets_go = False

    outcome = await _force(fake, "forced_charge")

    step = _steps(outcome)["forced_charge"]
    assert step.verdict == INCONCLUSIVE
    assert "after the restore" in step.detail


def test_a_battery_that_goes_the_other_way_is_not_confirmed() -> None:
    """Its size alone is right either way; the inverters' output is not."""
    verdict = ihm._followed(-1)(
        [{"battery_w": 0, "inverter_w": 1_000}],
        [{"battery_w": 2_000, "inverter_w": 3_000, "ems_mode": 5}],
        {"charge_power": 20},
    )
    assert verdict.verdict == INCONCLUSIVE


def test_a_mode_that_lapses_is_said() -> None:
    verdict = ihm._followed(-1)(
        [{"battery_w": 0, "inverter_w": 1_000, "heartbeat_s": 600}],
        [{"battery_w": 0, "inverter_w": 1_000, "ems_mode": 1, "heartbeat_s": 0}],
        {"charge_power": 20},
    )
    assert verdict.verdict == INCONCLUSIVE
    assert "did not hold" in verdict.detail


async def test_a_refused_battery_block_leaves_the_other_checks_alone() -> None:
    fake = FakeIHomeManager()  # answers no battery block and no 8024
    outcome = await _run(fake, ihm.READBACK_CHECKS | ihm.FORCED_CHARGE_CHECKS)

    steps = _steps(outcome)
    assert steps["feed_in_limitation_readback"].verdict == MATCH
    assert steps["forced_charge"].verdict != CONFIRMED
    assert all(address != EMS_MODE for address, _ in fake.writes)


def test_auto_repeat_waits_for_a_battery_that_can_be_forced() -> None:
    needs = ihm.NEEDS["forced_discharge"][1]
    ready = {
        "inverter_w": 500,
        "battery_w": 300,
        "battery_level": 55.0,
        "discharge_limit_w": 5_000,
    }
    assert needs(ready)
    assert not needs({**ready, "battery_level": 10.0})
    assert not needs({**ready, "discharge_limit_w": 0})
    assert not needs({})


# -- the charger's mode ------------------------------------------------------------

CHARGER_MODE = 8047  # 8048
CHARGER_STATUS = 8551  # 8552 (input)


class FakeCharger(FakeIHomeManager):
    """A unit beside a wallbox: 8048 in holding, 8552 in input."""

    def __init__(self, mode: int = 0xA0, status: int | None = 1) -> None:
        """Start with the charger's mode and status as given."""
        super().__init__()
        self.holding[CHARGER_MODE] = mode
        self.status = status

    def _inputs(self) -> dict[int, int]:
        out = super()._inputs()
        if self.status is not None:
            out[CHARGER_STATUS] = self.status
        return out


async def test_the_charger_mode_is_read_back_and_put_back() -> None:
    fake = FakeCharger(mode=0xA0)
    outcome = await _run(fake, ihm.CHARGER_CHECKS)

    assert _steps(outcome)["charger_mode_readback"].verdict == MATCH
    assert fake.writes == [(CHARGER_MODE, 0xA1), (CHARGER_MODE, 0xA0)]
    assert fake.holding[CHARGER_MODE] == 0xA0
    assert outcome.code == 0


async def test_eco_is_switched_to_fast_and_back() -> None:
    fake = FakeCharger(mode=0xA1)
    await _run(fake, ihm.CHARGER_CHECKS)

    assert fake.writes == [(CHARGER_MODE, 0xA0), (CHARGER_MODE, 0xA1)]


@pytest.mark.parametrize(
    ("mode", "status"),
    [
        (0xA0, 2),  # a car plugged in
        (0xA0, 3),  # charging
        (0xA7, 1),  # a mode no document names, read beside a finished session
        (0xA0, None),  # the status refused
    ],
)
async def test_the_charger_mode_is_not_written_unless_documented_and_unplugged(
    mode: int, status: int | None
) -> None:
    fake = FakeCharger(mode=mode, status=status)
    outcome = await _run(fake, ihm.CHARGER_CHECKS)

    assert _steps(outcome)["charger_mode_readback"].verdict != MATCH
    assert fake.writes == []


async def test_the_charger_mode_is_not_written_without_its_leave() -> None:
    fake = FakeCharger()
    await _run(fake, ihm.READBACK_CHECKS)

    assert all(address != CHARGER_MODE for address, _ in fake.writes)


def test_auto_repeat_waits_for_an_unplugged_charger() -> None:
    needs = ihm.NEEDS["charger_mode_readback"][1]
    assert needs({"charger_status": 1})
    assert not needs({"charger_status": 2})
    assert not needs({})


# -- the cap with the battery held ---------------------------------------------------

BATTERY_CAP = "feed_in_limitation_effect_battery"


async def test_no_pv_the_battery_discharges_for_the_cap_and_all_goes_back() -> None:
    """Night: the battery covers 300 W of a 1 kW house; nothing is exported."""
    fake = FakeForced()
    fake.pv_w = 0
    fake.ratio_needs_switch = True
    before = dict(fake.holding)

    outcome = await _force(fake, BATTERY_CAP)

    step = _steps(outcome)[BATTERY_CAP]
    assert step.verdict == CONFIRMED, step.detail
    assert step.detail.startswith("battery discharging 3000 W")
    assert fake.writes == [
        # the load and 2 kW, the command, then the mode
        (POWER, 30),
        (POWER + 1, 0),
        (COMMAND, 0xBB),
        (EMS_MODE, 5),
        # 2 kW exported: the switch on, then a cap of 10 % of 10 kW
        (FEED_IN, 0xAA),
        (FEED_IN_RATIO, 100),
        # the cap lifted while the battery still discharges, the ratio first
        (FEED_IN_RATIO, 0),
        (FEED_IN, 0x55),
        # then the battery, the mode first
        (EMS_MODE, 1),
        (COMMAND, 0xCC),
        (POWER, 0),
        (POWER + 1, 0),
    ]
    assert fake.holding == before
    assert outcome.code == 0


@pytest.mark.parametrize("sign", [1, -1])
async def test_pv_charging_the_battery_is_paused_for_the_cap(sign: int) -> None:
    """2.5 kW of sun, 2 kW of it into the battery: paused, it reaches the grid."""
    fake = FakeForced()
    fake.sign = sign
    fake.pv_w = 2_500
    fake.idle_w = -2_000
    fake.load_w = 400
    before = dict(fake.holding)

    outcome = await _force(fake, BATTERY_CAP)

    step = _steps(outcome)[BATTERY_CAP]
    assert step.verdict == CONFIRMED, step.detail
    assert step.detail.startswith("battery paused")
    # Stop and its power are held already: only the mode is written for it.
    assert fake.writes == [
        (EMS_MODE, 5),
        (FEED_IN, 0xAA),
        (FEED_IN_RATIO, 105),
        (FEED_IN_RATIO, 0),
        (FEED_IN, 0x55),
        (EMS_MODE, 1),
    ]
    assert fake.holding == before


async def test_a_held_battery_that_brings_no_export_writes_no_cap() -> None:
    fake = FakeForced()
    fake.pv_w = 0
    fake.obeys = False
    before = dict(fake.holding)

    outcome = await _force(fake, BATTERY_CAP)

    step = _steps(outcome)[BATTERY_CAP]
    assert step.verdict == INCONCLUSIVE
    assert step.tried
    assert "with the battery held" in step.detail
    assert all(address not in (FEED_IN, FEED_IN_RATIO) for address, _ in fake.writes)
    assert fake.holding == before
    assert outcome.code == 3


@pytest.mark.parametrize(
    ("changes", "why"),
    [
        ({}, "exports already"),
        ({"pv_w": 0, "load_w": 4_000}, "6000 W"),
        ({"pv_w": 0, "level": 15.0}, "at 15 %"),
        ({"pv_w": 0, "discharge_limit_w": 2_000}, "2000 W the battery"),
    ],
)
async def test_the_wrong_moment_for_a_held_cap_writes_nothing(
    changes: dict[str, Any], why: str
) -> None:
    fake = FakeForced()
    for field, value in changes.items():
        setattr(fake, field, value)

    outcome = await _force(fake, BATTERY_CAP)

    step = _steps(outcome)[BATTERY_CAP]
    assert step.verdict == INCONCLUSIVE
    assert not step.tried
    assert why in step.detail
    assert fake.writes == []


async def test_a_held_cap_is_never_tried_away_from_rest() -> None:
    fake = FakeForced()
    fake.pv_w = 0
    fake.holding[EMS_MODE] = 4  # VPP: someone else steers the battery

    outcome = await _force(fake, BATTERY_CAP)

    assert _steps(outcome)[BATTERY_CAP].verdict == SKIPPED
    assert fake.writes == []


def test_a_mode_that_lapses_under_the_cap_is_no_cap() -> None:
    """Export that fell because the discharge stopped is not the cap's doing."""
    verdict = ihm._capped_held(
        [{"grid_w": -2_000, "rated_w": 10_000}],
        [{"grid_w": 0, "ems_mode": 1}],
        {"charge_command": 0xBB, "charge_power": 30, "feed_in_limitation_ratio": 100},
    )
    assert verdict.verdict == INCONCLUSIVE
    assert "did not hold" in verdict.detail


def test_auto_repeat_waits_for_a_battery_that_can_bring_export() -> None:
    needs = ihm.NEEDS[BATTERY_CAP][1]
    night = {
        "rated_w": 10_000,
        "inverter_w": 300,
        "load_w": 1_000,
        "grid_w": 700,
        "battery_w": 300,
        "battery_level": 55.0,
        "discharge_limit_w": 5_000,
    }
    assert needs(night)
    assert needs({**night, "battery_level": 10.0, "battery_w": -2_000}), "a charge"
    assert not needs({**night, "battery_level": 10.0})
    assert not needs({**night, "inverter_w": 4_000, "grid_w": -3_000}), "exporting"
    assert not needs({})


# -- the entry ---------------------------------------------------------------------


async def test_an_ihomemanager_entry_offers_its_test_and_auto_repeat(
    hass: HomeAssistant,
) -> None:
    entry = await setup_unit_247(hass, KIND_IHOMEMANAGER)
    mode = next(
        state
        for state in hass.states.async_all("select")
        if state.entity_id.endswith("diagnosis_mode")
    )
    assert mode.attributes["options"] == [
        "read_only",
        "extended",
        "extended_auto_repeat",
    ]
    assert any(
        state.entity_id.endswith("diagnosis_skip_completed_tests")
        for state in hass.states.async_all("switch")
    )
    assert entry.runtime_data.diagnosis.documented_tests
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_a_logger_entry_still_only_reads(hass: HomeAssistant) -> None:
    entry = await setup_unit_247(hass, KIND_LOGGER)
    assert not hass.states.async_all("select")
    runner = entry.runtime_data.diagnosis
    assert not runner.documented_tests
    assert not runner.async_start(capability_test=True)
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_an_extended_run_writes_the_table_and_puts_it_back(
    hass: HomeAssistant,
) -> None:
    from custom_components.sungrow_modbus import documented_capability_test as dct

    unit = unit_247(KIND_IHOMEMANAGER)
    unit.holding[FEED_IN] = 0x55
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            CONF_HOST: HOST,
            CONF_PORT: 502,
            CONF_UNIT_ID: 247,
            CONF_KIND: KIND_IHOMEMANAGER,
            CONF_TLS: False,
        },
        unique_id=f"{KIND_IHOMEMANAGER}-{HOST}-502",
        title="iHomeManager",
    )
    entry.add_to_hass(hass)
    before = dict(unit.holding)
    with (
        patch(
            "custom_components.sungrow_modbus.entry_setup.async_get_unit",
            return_value=unit,
        ),
        patch("sungrow_modbus.capability_test.documented.RealClock", FakeClock),
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        runner = entry.runtime_data.diagnosis
        assert runner.async_start(capability_test=True)
        await hass.async_block_till_done()
        await runner._task

    state = runner.state
    assert state.error is None
    section = state.document[dct.IHOMEMANAGER.document_key]
    verdicts = {s["check"]: s["verdict"] for s in section["runs"][-1]["steps"]}
    assert verdicts["feed_in_limitation_readback"] == MATCH
    # The mock holds 0 in 8051 and 8052: 0 is no documented switch word.
    assert verdicts["active_power_limitation_readback"] == SKIPPED
    assert unit.holding == before
    assert await dct.async_leftover(hass, entry) is None
    assert runner.documented_runs == section["runs"]
    # The mock exports nothing, so the cap was not tried.
    assert verdicts["feed_in_limitation_effect"] == INCONCLUSIVE
    # Auto repeat waits on what is not settled: the active limitation, the
    # cap until the house exports, and the battery's checks until it can.
    assert [name for name, _ in runner.documented_awaited()] == [
        "active_power_limitation_readback",
        "feed_in_limitation_effect",
        "feed_in_limitation_effect_battery",
        "forced_charge",
        "forced_discharge",
    ]

    # The download still carries the kept runs after a restart, which empties
    # the document held in memory.
    from custom_components.sungrow_modbus.diagnostics import (
        async_get_config_entry_diagnostics,
    )

    key = dct.IHOMEMANAGER.document_key
    report = await async_get_config_entry_diagnostics(hass, entry)
    assert report["diagnosis"][key]["runs"] == section["runs"]
    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit", return_value=unit
    ):
        assert await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()
        report = await async_get_config_entry_diagnostics(hass, entry)
    assert report["diagnosis"] is None
    assert report[key]["runs"] == section["runs"]
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_auto_repeat_runs_an_ihomemanager_at_any_hour(
    hass: HomeAssistant,
) -> None:
    """Its needs ask nothing of the moment: a run starts as soon as it is on."""
    entry = await setup_unit_247(hass, KIND_IHOMEMANAGER)
    runner = entry.runtime_data.diagnosis
    started: list[dict[str, Any]] = []

    def start(**kwargs: Any) -> bool:
        started.append(kwargs)
        return True

    with patch.object(runner, "async_start", side_effect=start):
        runner.continuous.async_turn_on()
    assert started == [{"capability_test": True}]
    assert runner.continuous.waiting.startswith("running for")
    runner.continuous.async_turn_off()
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_the_options_page_sets_what_the_test_may_do(hass: HomeAssistant) -> None:
    from custom_components.sungrow_modbus import documented_capability_test as dct
    from custom_components.sungrow_modbus.const import (
        CONF_CAPABILITY_TEST_IHM_CHARGER,
        CONF_CAPABILITY_TEST_IHM_FEED_IN,
        CONF_CAPABILITY_TEST_IHM_FORCED,
        CONF_CAPABILITY_TEST_IHM_READBACK,
        CONF_REPORTER,
        SECTION_CAPABILITY_TEST,
        SECTION_DIAGNOSIS,
    )
    from homeassistant.data_entry_flow import FlowResultType

    entry = await setup_unit_247(hass, KIND_IHOMEMANAGER)
    # Every check is allowed until switched off, the charger's off until on;
    # the held cap needs both the cap's and the forced charge's.
    assert dct.consented(entry) == (
        ihm.READBACK_CHECKS
        | ihm.EFFECT_CHECKS
        | ihm.FORCED_CHARGE_CHECKS
        | ihm.BATTERY_EFFECT_CHECKS
    )

    form = await hass.config_entries.options.async_init(entry.entry_id)
    assert form["type"] is FlowResultType.FORM
    assert form["step_id"] == "ihomemanager"
    done = await hass.config_entries.options.async_configure(
        form["flow_id"],
        {
            SECTION_CAPABILITY_TEST: {
                CONF_CAPABILITY_TEST_IHM_READBACK: True,
                CONF_CAPABILITY_TEST_IHM_FEED_IN: False,
                CONF_CAPABILITY_TEST_IHM_FORCED: True,
                CONF_CAPABILITY_TEST_IHM_CHARGER: True,
            },
            SECTION_DIAGNOSIS: {CONF_REPORTER: "stand-in"},
        },
    )
    assert done["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options[CONF_REPORTER] == "stand-in"
    assert dct.consented(entry) == (
        ihm.READBACK_CHECKS | ihm.FORCED_CHARGE_CHECKS | ihm.CHARGER_CHECKS
    )
    assert await hass.config_entries.async_unload(entry.entry_id)
