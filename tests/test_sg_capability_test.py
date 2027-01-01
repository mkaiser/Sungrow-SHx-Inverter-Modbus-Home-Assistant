"""The SG's table on the documented-device engine, against a fake SG.

The fake answers by protocol address as SG protocol V1.1.58 describes the
words (`.wiki/raw/protocol-controls-sg-ihomemanager-logger-2026-11-28.md`). A
simulator cannot produce a finding: this checks the table and the ledger, not
what an SG does.
"""

from __future__ import annotations

import asyncio
from collections.abc import Sequence
from types import SimpleNamespace
from typing import Any

from modbus_connection import ModbusConnectionError, ServerDeviceFailureError
import pytest

from sungrow_modbus.capability_test import documented_ledger as ledger
from sungrow_modbus.capability_test.documented import (
    CONFIRMED,
    INCONCLUSIVE,
    MATCH,
    NO_EFFECT,
    SKIPPED,
    DocumentedCapabilityTest,
    Options,
)
from sungrow_modbus.string_inverter import capability_test as sg

RUN, STOP, STANDBY = 0x0000, 0x8000, 0x1400


class Clock:
    """Time that passes only when the engine sleeps."""

    def __init__(self) -> None:
        """Start at zero."""
        self.now = 0.0

    def monotonic(self) -> float:
        """Return the pretended time."""
        return self.now

    async def sleep(self, seconds: float) -> None:
        """Move time on."""
        self.now += seconds
        await asyncio.sleep(0)


class FakeSG:
    """A 5 kW SG making `pv` W, limited while 5007 is 0xAA."""

    def __init__(self) -> None:
        """Start at 4 kW, the limitation on at 100 % as the diagnoses read."""
        self.holding = {5005: 0xCF, 5006: 0xAA, 5007: 1000}
        self.state = RUN
        self.pv = 4000
        self.ignores_limit = False
        #: The sun falls to this when a limit is written, and stays there.
        self.cloud_with_the_limit: int | None = None
        self.rated_hw = 50
        self.writes: list[tuple[int, list[int]]] = []
        #: Another writer's limit, set once while a written limit is watched.
        self.other_writer: int | None = None

    def power(self) -> int:
        """Return the output now."""
        if self.state != RUN:
            return 0
        if self.holding[5006] == 0xAA and not self.ignores_limit:
            return min(self.pv, 5000 * self.holding[5007] // 1000)
        return self.pv

    async def read(self, space: str, address: int, count: int) -> list[int]:
        """Answer the holding words, or the live input words."""
        if space == "holding":
            return [self.holding[a] for a in range(address, address + count)]
        if self.other_writer is not None and self.holding[5007] < 1000:
            self.holding[5007], self.other_writer = self.other_writer, None
        live = {
            5030: self.power() & 0xFFFF,
            5031: self.power() >> 16,
            5037: self.state,
            5000: self.rated_hw,
        }
        return [live[a] for a in range(address, address + count)]

    async def write(self, address: int, words: Sequence[int]) -> None:
        """Take a write as the document describes it."""
        self.writes.append((address, list(words)))
        for offset, word in enumerate(words):
            self.holding[address + offset] = word
        if address == 5005:
            self.state = STOP if words[0] == 0xCE else RUN
        if address == 5007 and words[0] < 1000 and self.cloud_with_the_limit:
            self.pv = self.cloud_with_the_limit


async def _run(fake: FakeSG, checks: frozenset[str]) -> Any:
    kept: list[dict[str, Any]] = []

    async def keep(snapshot: dict[str, Any]) -> None:
        kept.append(snapshot)

    return await DocumentedCapabilityTest(
        fake,
        sg.TABLE,
        Options(leave=True, checks=checks),
        clock=Clock(),
        on_snapshot=keep,
    ).async_run()


def _verdicts(outcome: Any) -> dict[str, str]:
    return {step.name: step.verdict for step in outcome.steps}


async def test_every_check_runs_and_the_sg_is_left_as_it_was() -> None:
    fake = FakeSG()
    before = dict(fake.holding)
    outcome = await _run(fake, sg.LIMITATION_CHECKS | sg.START_STOP_CHECKS)
    assert _verdicts(outcome) == {
        "power_limitation_readback": MATCH,
        "power_limitation_effect": CONFIRMED,
        "start_stop": CONFIRMED,
    }
    assert outcome.code == 0
    assert fake.holding == before
    assert fake.state == RUN
    # The setting goes back while the switch still allows it, then the switch.
    effect_writes = [a for a, _w in fake.writes]
    assert effect_writes.count(5007) >= 2


async def test_only_the_documented_registers_are_written() -> None:
    fake = FakeSG()
    await _run(fake, sg.LIMITATION_CHECKS | sg.START_STOP_CHECKS)
    # Protocol addresses of 5006, 5007 and 5008; never the export limit, the
    # clock, reactive power or overload.
    assert {address for address, _ in fake.writes} <= {5005, 5006, 5007}


async def test_the_effect_waits_for_daylight() -> None:
    fake = FakeSG()
    fake.pv = 300
    outcome = await _run(fake, sg.LIMITATION_CHECKS)
    assert _verdicts(outcome)["power_limitation_effect"] == INCONCLUSIVE
    assert _verdicts(outcome)["power_limitation_readback"] == MATCH


async def test_an_sg_that_ignores_its_limit_is_no_effect() -> None:
    fake = FakeSG()
    fake.ignores_limit = True
    outcome = await _run(fake, frozenset({"power_limitation_effect"}))
    assert _verdicts(outcome)["power_limitation_effect"] == NO_EFFECT
    assert fake.holding[5007] == 1000


async def test_a_limit_another_writer_moved_is_not_judged() -> None:
    """An automation set 26 % during the watch, as at bleughb: not NO_EFFECT."""
    fake = FakeSG()
    fake.pv = 1300
    fake.other_writer = 260
    outcome = await _run(fake, frozenset({"power_limitation_effect"}))
    step = next(s for s in outcome.steps if s.name == "power_limitation_effect")
    assert step.verdict == INCONCLUSIVE
    assert "another writer" in step.detail
    assert fake.holding[5007] == 1000


async def test_a_winter_day_is_enough_to_judge_the_limit() -> None:
    # 700 W of a 5 kW rating: 14 %, which the old floor of a fifth refused.
    fake = FakeSG()
    fake.pv = 700
    outcome = await _run(fake, frozenset({"power_limitation_effect"}))
    assert _verdicts(outcome)["power_limitation_effect"] == CONFIRMED
    limits = [w[0] for a, w in fake.writes if a == 5007]
    assert limits[0] == 70  # 7 %, half of what it made
    assert fake.holding[5007] == 1000


async def test_a_cloud_that_falls_with_the_limit_is_not_the_limit() -> None:
    fake = FakeSG()
    fake.pv = 1000
    fake.cloud_with_the_limit = 150
    outcome = await _run(fake, frozenset({"power_limitation_effect"}))
    step = next(s for s in outcome.steps if s.name == "power_limitation_effect")
    assert step.verdict == INCONCLUSIVE
    assert "after the restore" in step.detail
    assert fake.holding == {5005: 0xCF, 5006: 0xAA, 5007: 1000}


async def test_a_large_sg_waits_until_half_its_output_can_be_written() -> None:
    # 15 kW: the lowest limit, 2 %, is 300 W, so 500 W cannot be halved.
    fake = FakeSG()
    fake.rated_hw = 150
    fake.pv = 500
    outcome = await _run(fake, frozenset({"power_limitation_effect"}))
    assert _verdicts(outcome)["power_limitation_effect"] == INCONCLUSIVE
    assert all(a != 5007 for a, _ in fake.writes)
    assert ledger.due(
        [],
        sg.NEEDS,
        sg.LIMITATION_CHECKS,
        {
            "state": RUN,
            "power": 500,
            "rated_w": 15000,
        },
    ) == ["power_limitation_readback"]


async def test_start_stop_needs_its_own_consent() -> None:
    fake = FakeSG()
    outcome = await _run(fake, sg.LIMITATION_CHECKS)
    assert _verdicts(outcome)["start_stop"] == SKIPPED
    assert all(address != 5005 for address, _ in fake.writes)


async def test_start_stop_is_not_tried_in_standby() -> None:
    fake = FakeSG()
    fake.state = STANDBY
    outcome = await _run(fake, sg.START_STOP_CHECKS)
    assert _verdicts(outcome)["start_stop"] == INCONCLUSIVE
    assert fake.writes == []


async def test_the_ledger_folds_runs_per_check() -> None:
    sunny = await _run(FakeSG(), sg.LIMITATION_CHECKS)
    dark = FakeSG()
    dark.pv = 100
    cloudy = await _run(dark, sg.LIMITATION_CHECKS)
    runs = [
        ledger.block(
            outcome,
            Options(leave=True, checks=sg.LIMITATION_CHECKS),
            device="SG",
            firmware="0x2606/ARM/DSP",
            read_at=at,
        )
        for outcome, at in (
            (cloudy, "2026-11-28T08:00:00Z"),
            (sunny, "2026-11-28T12:00:00Z"),
        )
    ]
    assert ledger.established(runs) == frozenset(
        {"power_limitation_readback", "power_limitation_effect"}
    )
    section = ledger.document(runs)
    assert section["checks"]["power_limitation_effect"]["last"] == CONFIRMED
    assert not section["left_changed"]


def test_a_contradiction_keeps_a_check_open() -> None:
    runs = [
        {"read_at": "a", "steps": [{"check": "x", "verdict": CONFIRMED}]},
        {"read_at": "b", "steps": [{"check": "x", "verdict": NO_EFFECT}]},
    ]
    row = ledger.checks(runs)["x"]
    assert not row["established"]
    assert row["open"]


@pytest.mark.parametrize(
    ("code", "expected"),
    [(0x2606, "0x2606/ARM_X/DSP_X"), (None, "unknown/ARM_X/DSP_X")],
)
def test_the_firmware_key_is_type_code_arm_and_dsp(code, expected) -> None:
    device = SimpleNamespace(
        device_type_code=code,
        identity=SimpleNamespace(arm_software="ARM_X ", dsp_software="DSP_X"),
    )
    assert sg.firmware_key(device) == expected


# -- in Home Assistant ----------------------------------------------------------


async def test_an_sg_entry_runs_its_extended_test_and_keeps_the_runs(hass) -> None:
    """Part B on an SG entry: the documented checks, put back, kept, published.

    The mock SG holds its controls and takes writes; its output never moves,
    so the limit's effect is NO_EFFECT, and start/stop is not consented. Started
    by the action, which runs what *Diagnosis: start* runs.
    """
    from unittest.mock import patch

    from modbus_connection import IllegalDataAddressError
    from pytest_homeassistant.common import MockConfigEntry

    from custom_components.sungrow_modbus import documented_capability_test as dct
    from custom_components.sungrow_modbus.const import DOMAIN, MODE_DIAGNOSTICS
    from homeassistant.helpers import device_registry as dr

    from .capability_test_helpers import ANSWERED
    from .conftest import SERIAL
    from .sg_helpers import ENTRY_DATA, SG_INPUT, sg_unit

    unit = sg_unit(SG_INPUT)
    holding = {5005: 0xCF, 5006: 0xAA, 5007: 1000}
    unit.holding = dict(holding)

    async def answer(address: int, count: int) -> list[int]:
        # The dump asks the whole holding band; only the controls answer.
        if any(a not in unit.holding for a in range(address, address + count)):
            raise IllegalDataAddressError(message="illegal data address")
        return [unit.holding[a] for a in range(address, address + count)]

    unit.read_holding_registers = answer  # type: ignore[method-assign]
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={**ENTRY_DATA, "mode": MODE_DIAGNOSTICS},
        options=ANSWERED,
        unique_id=SERIAL,
        title="SG5.0RS",
    )
    entry.add_to_hass(hass)
    with (
        patch(
            "custom_components.sungrow_modbus.entry_setup.async_get_unit",
            return_value=unit,
        ),
        patch("sungrow_modbus.capability_test.documented.RealClock", Clock),
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        runner = entry.runtime_data.diagnosis
        device = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)[
            0
        ]
        await hass.services.async_call(
            DOMAIN, "run_capability_test", {"device_id": device.id}, blocking=True
        )
        await hass.async_block_till_done()
        await runner._task

    state = runner.state
    assert state.error is None
    section = state.document[dct.DOCUMENT_KEY]
    verdicts = {s["check"]: s["verdict"] for s in section["runs"][-1]["steps"]}
    assert verdicts["power_limitation_readback"] == MATCH
    assert verdicts["power_limitation_effect"] == NO_EFFECT
    assert verdicts["start_stop"] == SKIPPED
    assert not section["left_changed"]
    assert {a: unit.holding[a] for a in holding} == holding
    assert await dct.async_leftover(hass, entry) is None
    assert (
        len(await dct.async_ledger_runs(hass, entry, section["runs"][-1]["firmware"]))
        == 1
    )
    assert SERIAL not in str(section)

    # Download diagnostics carries the kept runs too, and still does after a
    # restart, when the run's own document is gone: a reload alone keeps it
    # (`diagnosis.KEPT_STATES`), so what a restart empties is emptied here.
    from custom_components.sungrow_modbus.diagnosis import KEPT_STATES
    from custom_components.sungrow_modbus.diagnostics import (
        async_get_config_entry_diagnostics,
    )

    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit", return_value=unit
    ):
        assert await hass.config_entries.async_unload(entry.entry_id)
        hass.data.pop(KEPT_STATES, None)
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        assert entry.runtime_data.diagnosis.state.document is None
        report = await async_get_config_entry_diagnostics(hass, entry)
    assert report["diagnosis"][dct.DOCUMENT_KEY]["runs"] == section["runs"]
    assert SERIAL not in str(report["diagnosis"])

    # The device page shows the kept run, from the SG's own ledger
    # (T-181 (SG auto repeat status)).
    # Kept across the reload: auto repeat decides by them
    # (`DocumentedRuns.async_load_documented_runs`).
    assert entry.runtime_data.diagnosis.documented_runs == section["runs"]
    states = {s.entity_id: s for s in hass.states.async_all("sensor")}
    runs = next(v for k, v in states.items() if k.endswith("_diagnosis_test_runs"))
    status = next(v for k, v in states.items() if k.endswith("_diagnosis_test_summary"))
    assert runs.state == "1"
    assert "1 runs" in status.state
    assert status.attributes["runs"] == 1
    assert "power_limitation_readback" in status.attributes["checks"]
    assert any(k.endswith("_diagnosis_next_attempt") for k in states)
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_home_assistant_s_stop_ends_an_sg_run_at_its_next_check(hass) -> None:
    """Home Assistant stopping mid-run: the run ends at its next check, all back.

    Core closes every connection once its shutdown jobs are done or 20 s have
    passed, so the run's shutdown job asks it to end, and the restore runs on
    the link still open (`documented_capability_test.async_run`). The check
    under way, the readback, finishes; the effect check is left out, and no
    try, so auto repeat asks for it again.
    """
    from unittest.mock import patch

    from modbus_connection import IllegalDataAddressError
    from pytest_homeassistant.common import MockConfigEntry

    from custom_components.sungrow_modbus import documented_capability_test as dct
    from custom_components.sungrow_modbus.const import DOMAIN, MODE_DIAGNOSTICS
    from sungrow_modbus.capability_test.documented import STOPPED_BEFORE

    from .capability_test_helpers import ANSWERED, async_run_shutdown_jobs
    from .conftest import SERIAL
    from .sg_helpers import ENTRY_DATA, SG_INPUT, sg_unit

    unit = sg_unit(SG_INPUT)
    holding = {5005: 0xCF, 5006: 0xAA, 5007: 1000}
    unit.holding = dict(holding)

    async def answer(address: int, count: int) -> list[int]:
        if any(a not in unit.holding for a in range(address, address + count)):
            raise IllegalDataAddressError(message="illegal data address")
        return [unit.holding[a] for a in range(address, address + count)]

    unit.read_holding_registers = answer  # type: ignore[method-assign]
    real_write = unit.write_register
    stopping: list[asyncio.Task[None]] = []

    async def write(address: int, value: int) -> None:
        await real_write(address, value)
        if not stopping:
            stopping.append(hass.async_create_task(async_run_shutdown_jobs(hass)))

    unit.write_register = write  # type: ignore[method-assign]
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={**ENTRY_DATA, "mode": MODE_DIAGNOSTICS},
        options=ANSWERED,
        unique_id=SERIAL,
        title="SG5.0RS",
    )
    entry.add_to_hass(hass)
    with (
        patch(
            "custom_components.sungrow_modbus.entry_setup.async_get_unit",
            return_value=unit,
        ),
        patch("sungrow_modbus.capability_test.documented.RealClock", Clock),
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        runner = entry.runtime_data.diagnosis
        assert runner.async_start(capability_test=True)
        await runner._task
        assert stopping
        await stopping[0]

    section = runner.state.document[dct.DOCUMENT_KEY]
    run = section["runs"][-1]
    steps = {s["check"]: s for s in run["steps"]}
    assert steps["power_limitation_readback"]["verdict"] == MATCH
    effect = steps["power_limitation_effect"]
    assert (effect["verdict"], effect["detail"], effect["tried"]) == (
        SKIPPED,
        STOPPED_BEFORE,
        False,
    )
    assert run["conditions"]["stopped"] is True
    assert not section["left_changed"]
    assert {a: unit.holding[a] for a in holding} == holding
    assert await dct.async_leftover(hass, entry) is None
    assert await hass.config_entries.async_unload(entry.entry_id)


def _sg_with_a_leftover(hass, refused: frozenset[int] = frozenset()):
    """Return an SG entry, not yet set up, whose last run left two settings changed.

    Left by the test: the limitation on at 45 %, where the owner had 100 %.
    A write to an address in ``refused`` is answered with an exception.
    """
    from modbus_connection import IllegalDataAddressError
    from pytest_homeassistant.common import MockConfigEntry

    from custom_components.sungrow_modbus.const import DOMAIN, MODE_DIAGNOSTICS

    from .conftest import SERIAL
    from .sg_helpers import ENTRY_DATA, SG_INPUT, sg_unit

    unit = sg_unit(SG_INPUT)
    unit.holding = {5005: 0xCF, 5006: 0xAA, 5007: 450}
    written: list[int] = []

    async def answer(address: int, count: int) -> list[int]:
        if any(a not in unit.holding for a in range(address, address + count)):
            raise IllegalDataAddressError(message="illegal data address")
        return [unit.holding[a] for a in range(address, address + count)]

    real_write = unit.write_register

    async def write(address: int, value: int) -> None:
        written.append(address)
        if address in refused:
            raise IllegalDataAddressError(message="illegal data address")
        await real_write(address, value)

    unit.read_holding_registers = answer  # type: ignore[method-assign]
    unit.write_register = write  # type: ignore[method-assign]
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={**ENTRY_DATA, "mode": MODE_DIAGNOSTICS},
        unique_id=SERIAL,
        title="SG5.0RS",
    )
    entry.add_to_hass(hass)
    return entry, unit, written


_SG_LEFTOVER = {
    "raw": {"power_limitation_switch": 0xAA, "power_limitation_setting": 1000},
    "touched": ["power_limitation_switch", "power_limitation_setting"],
    "stopped_at": None,
}


async def test_a_leftover_is_reported_at_setup_and_put_back_by_the_repair(
    hass,
) -> None:
    """A run that died leaves a snapshot: Repairs says so, setup writes nothing."""
    from unittest.mock import patch

    from custom_components.sungrow_modbus import documented_capability_test as dct
    from custom_components.sungrow_modbus.const import DOMAIN
    from custom_components.sungrow_modbus.repairs import documented_issue_id
    from homeassistant.helpers import issue_registry as ir

    entry, unit, written = _sg_with_a_leftover(hass)
    await dct.snapshot_store(hass, entry).async_save(_SG_LEFTOVER)
    with (
        patch(
            "custom_components.sungrow_modbus.entry_setup.async_get_unit",
            return_value=unit,
        ),
        patch("sungrow_modbus.capability_test.documented.RealClock", Clock),
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        issues = ir.async_get(hass)
        assert issues.async_get_issue(DOMAIN, documented_issue_id(entry)) is not None
        assert written == []

        assert await dct.async_restore_leftover(hass, entry)
    assert unit.holding[5007] == 1000
    assert issues.async_get_issue(DOMAIN, documented_issue_id(entry)) is None
    assert await dct.async_leftover(hass, entry) is None
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_a_repair_that_puts_back_one_of_two_keeps_only_the_other(
    hass,
) -> None:
    """What went back is not listed again, nor written again by the next try."""
    from unittest.mock import patch

    from custom_components.sungrow_modbus import documented_capability_test as dct
    from custom_components.sungrow_modbus.const import DOMAIN
    from custom_components.sungrow_modbus.repairs import documented_issue_id
    from homeassistant.helpers import issue_registry as ir

    entry, unit, _written = _sg_with_a_leftover(hass, refused=frozenset({5007}))
    await dct.snapshot_store(hass, entry).async_save(_SG_LEFTOVER)
    with (
        patch(
            "custom_components.sungrow_modbus.entry_setup.async_get_unit",
            return_value=unit,
        ),
        patch("sungrow_modbus.capability_test.documented.RealClock", Clock),
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

        assert not await dct.async_restore_leftover(hass, entry)

    leftover = await dct.async_leftover(hass, entry)
    assert leftover is not None
    assert leftover["touched"] == ["power_limitation_setting"]
    assert unit.holding[5006] == 0xAA
    issue = ir.async_get(hass).async_get_issue(DOMAIN, documented_issue_id(entry))
    assert issue is not None
    assert "switch" not in str(issue.translation_placeholders)
    assert await hass.config_entries.async_unload(entry.entry_id)


# -- auto repeat -------------------------------------------------------------------

#: What the scheduler judges `sg.NEEDS` against: a 5 kW SG at night, and at noon.
NIGHT = {"state": STANDBY, "power": 0, "rated_w": 5000}
NOON = {"state": RUN, "power": 4000, "rated_w": 5000}


def _kept(*steps: tuple[str, str, bool]) -> list[dict[str, Any]]:
    """Return one kept run per step: (check, verdict, whether it was tried)."""
    return [
        {
            "read_at": f"t{i}",
            "steps": [{"check": check, "verdict": verdict, "tried": tried}],
        }
        for i, (check, verdict, tried) in enumerate(steps)
    ]


async def test_a_check_stopped_by_its_gate_did_not_run() -> None:
    """INCONCLUSIVE either way; only `tried` tells a cloud from a night."""
    fake = FakeSG()
    fake.pv = 300
    outcome = await _run(fake, sg.LIMITATION_CHECKS)
    tried = {step.name: step.tried for step in outcome.steps}
    assert tried["power_limitation_effect"] is False
    assert tried["power_limitation_readback"] is True
    assert tried["start_stop"] is False  # not consented


@pytest.mark.parametrize(("error", "tried"), [("refused", True), ("lost", False)])
async def test_a_control_the_sg_refuses_to_read_is_a_try(
    error: str, tried: bool
) -> None:
    """A refused read ends auto repeat's wait after three runs; a lost one does not.

    An SG15RT-P2 through a WiNet-S2 refused 5007 and 5008 with 0x04 on all
    of 19 runs in 26 hours, and each run counted as no try.
    """
    fake = FakeSG()
    original = fake.read

    async def read(space: str, address: int, count: int) -> list[int]:
        if space == "holding" and address in (5006, 5007):
            if error == "refused":
                raise ServerDeviceFailureError(message="Modbus Exception 0x04")
            raise ModbusConnectionError("lost")
        return await original(space, address, count)

    fake.read = read  # type: ignore[method-assign]
    outcome = await _run(fake, sg.LIMITATION_CHECKS)
    steps = {step.name: step for step in outcome.steps}
    for name in sg.LIMITATION_CHECKS:
        assert steps[name].verdict == SKIPPED
        assert steps[name].tried is tried
    assert fake.writes == []


async def test_a_check_established_before_is_left_out_and_says_so() -> None:
    fake = FakeSG()
    fake.pv = 300  # the effect is gated, so nothing at all is written

    async def keep(_snapshot: dict[str, Any]) -> None:
        return None

    outcome = await DocumentedCapabilityTest(
        fake,
        sg.TABLE,
        Options(
            leave=True,
            checks=sg.LIMITATION_CHECKS,
            skip=frozenset({"power_limitation_readback"}),
        ),
        clock=Clock(),
        on_snapshot=keep,
    ).async_run()
    step = next(s for s in outcome.steps if s.name == "power_limitation_readback")
    assert step.verdict == SKIPPED
    assert step.detail == "established by an earlier run"
    assert fake.writes == []


def test_auto_repeat_waits_on_what_is_allowed_and_not_established() -> None:
    allowed = sg.LIMITATION_CHECKS
    assert [name for name, _ in ledger.awaited([], sg.NEEDS, allowed)] == sorted(
        allowed
    )
    runs = _kept(("power_limitation_readback", MATCH, True))
    assert [name for name, _ in ledger.awaited(runs, sg.NEEDS, allowed)] == [
        "power_limitation_effect"
    ]
    # Start/stop is never waited on without its own consent.
    assert "start_stop" not in dict(ledger.awaited([], sg.NEEDS, allowed))


def test_auto_repeat_gives_up_on_a_check_after_three_tries() -> None:
    allowed = frozenset({"power_limitation_effect"})
    tried = ("power_limitation_effect", INCONCLUSIVE, True)
    twice = _kept(tried, tried)
    assert ledger.awaited(twice, sg.NEEDS, allowed)
    assert ledger.awaited(_kept(tried, tried, tried), sg.NEEDS, allowed) == []
    # Nights the gate turned it away are not tries.
    gated = ("power_limitation_effect", INCONCLUSIVE, False)
    assert ledger.awaited(_kept(gated, gated, gated, tried), sg.NEEDS, allowed)


async def test_a_check_given_up_on_is_not_written_again() -> None:
    """Three tries in vain: a run started for another check leaves it out."""
    tried = ("power_limitation_readback", NO_EFFECT, True)
    runs = _kept(tried, tried, tried)
    assert ledger.given_up(runs) == {"power_limitation_readback"}
    assert ledger.given_up(_kept(tried, tried)) == frozenset()

    fake = FakeSG()
    fake.pv = 300  # the effect is gated too, so nothing is written

    async def keep(_snapshot: dict[str, Any]) -> None:
        return None

    outcome = await DocumentedCapabilityTest(
        fake,
        sg.TABLE,
        Options(
            leave=True,
            checks=sg.LIMITATION_CHECKS,
            futile=ledger.given_up(runs),
        ),
        clock=Clock(),
        on_snapshot=keep,
    ).async_run()
    step = next(s for s in outcome.steps if s.name == "power_limitation_readback")
    assert step.verdict == SKIPPED
    assert step.tried is False
    assert fake.writes == []


def test_a_check_is_due_only_while_the_sg_can_answer_it() -> None:
    allowed = sg.LIMITATION_CHECKS | sg.START_STOP_CHECKS
    assert ledger.due([], sg.NEEDS, allowed, NIGHT) == []
    assert set(ledger.due([], sg.NEEDS, allowed, NOON)) == allowed
    dim = {**NOON, "power": 300}  # running, under 400 W
    assert ledger.due([], sg.NEEDS, allowed, dim) == ["power_limitation_readback"]
    unpolled = {"state": None, "power": None, "rated_w": None}
    assert ledger.due([], sg.NEEDS, allowed, unpolled) == []


async def test_auto_repeat_starts_an_sg_run_when_due_and_ends_when_settled(
    hass,
) -> None:
    """The hybrid's scheduler, on the SG's own ledger (`_documented_tick`)."""
    from unittest.mock import patch

    from custom_components.sungrow_modbus.const import MODE_DIAGNOSTICS

    from .sg_helpers import setup_sg

    entry = await setup_sg(hass, MODE_DIAGNOSTICS)
    runner = entry.runtime_data.diagnosis
    started: list[dict[str, Any]] = []

    def start(**kwargs: Any) -> bool:
        started.append(kwargs)
        return True

    with (
        patch.object(runner, "async_start", side_effect=start),
        patch(
            "custom_components.sungrow_modbus.documented_capability_test.polled_sample",
            return_value=NIGHT,
        ),
    ):
        runner.continuous.async_turn_on()
        assert started == []
        assert "waiting for" in runner.continuous.waiting

    with (
        patch.object(runner, "async_start", side_effect=start),
        patch(
            "custom_components.sungrow_modbus.documented_capability_test.polled_sample",
            return_value=NOON,
        ),
    ):
        runner.continuous.async_turn_off()
        runner.continuous.async_turn_on()
        assert started == [{"capability_test": True}]
        assert runner.continuous.waiting.startswith("running for")

    runner.documented_runs = _kept(
        ("power_limitation_readback", MATCH, True),
        ("power_limitation_effect", CONFIRMED, True),
    )
    runner.continuous.async_turn_off()
    runner.continuous.async_turn_on()
    assert not runner.continuous.active
    assert runner.continuous.waiting.startswith("nothing left")
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_an_sg_check_no_run_makes_does_not_repeat_for_ever(hass) -> None:
    """A step a run leaves out is no try, so it stayed due, as on a hybrid."""
    from datetime import timedelta
    from unittest.mock import patch

    from custom_components.sungrow_modbus.const import MODE_DIAGNOSTICS
    from custom_components.sungrow_modbus.continuous import MAX_STARTS
    from homeassistant.util import dt as dt_util

    from .sg_helpers import setup_sg

    entry = await setup_sg(hass, MODE_DIAGNOSTICS)
    runner = entry.runtime_data.diagnosis
    now = dt_util.utcnow()
    starts: list[Any] = []

    def start(**_: Any) -> bool:
        starts.append(now)
        return True

    check = ("power_limitation_effect", "a running SG feeding the grid")
    with (
        patch.object(runner, "documented_awaited", return_value=[check]),
        patch.object(runner, "documented_due", return_value=[check[0]]),
        patch.object(runner, "async_start", side_effect=start),
    ):
        runner.continuous.async_turn_on()
        for _ in range(3 * 24 * 60):
            now += timedelta(minutes=1)
            runner.continuous._async_tick(now)
    assert len(starts) == MAX_STARTS
    assert not runner.continuous.active
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_skip_completed_tests_governs_an_sg_single_run(hass) -> None:
    """On, a single run leaves out what is established; off, it does it all."""
    from custom_components.sungrow_modbus.const import MODE_DIAGNOSTICS

    from .sg_helpers import setup_sg

    entry = await setup_sg(hass, MODE_DIAGNOSTICS)
    runner = entry.runtime_data.diagnosis
    runner.documented_runs = _kept(("power_limitation_readback", MATCH, True))

    runner.skip_established = True
    assert runner._documented_established() == {"power_limitation_readback"}
    runner.skip_established = False
    assert runner._documented_established() == frozenset()
    assert await hass.config_entries.async_unload(entry.entry_id)


# -- revisions, disputes and what the card shows --------------------------------


def _run_of(
    check: str, verdict: str, *, tried: bool = True, revision: int | None = None
) -> dict[str, Any]:
    run: dict[str, Any] = {
        "device": "SG",
        "read_at": "2026-12-01T12:00:00+00:00",
        "steps": [{"check": check, "verdict": verdict, "detail": "", "tried": tried}],
    }
    if revision is not None:
        run["revisions"] = {check: revision}
    return run


EFFECT = "power_limitation_effect"


def test_every_revision_names_a_check_of_its_table() -> None:
    from sungrow_modbus.ihomemanager import capability_test as ihm

    tables = {table.device: table for table in (sg.TABLE, ihm.TABLE)}
    for device, revisions in ledger.CHECK_REVISIONS.items():
        names = {check.name for check in tables[device].checks}
        assert set(revisions) <= names, device
        assert all(number > 1 for number in revisions.values())


def test_a_run_says_which_revision_judged_each_check() -> None:
    outcome = SimpleNamespace(
        code=0,
        steps=[
            SimpleNamespace(name=EFFECT, verdict=CONFIRMED, detail="", tried=True),
            SimpleNamespace(
                name="start_stop", verdict=CONFIRMED, detail="", tried=True
            ),
        ],
        restores=[],
        not_restored=[],
        conditions={},
    )
    block = ledger.block(
        outcome,
        SimpleNamespace(leave=True, checks=frozenset()),
        device="SG",
        firmware="x",
        read_at="now",
    )
    assert block["revisions"] == {
        EFFECT: ledger.CHECK_REVISIONS["SG"][EFFECT],
        "start_stop": 1,
    }


def test_a_verdict_of_an_older_revision_neither_settles_nor_disputes() -> None:
    """A kept NO_EFFECT from before the judging changed stayed a dispute for ever."""
    now = ledger.CHECK_REVISIONS["SG"][EFFECT]
    old = _run_of(EFFECT, NO_EFFECT)  # from before the table: revision 1
    row = ledger.checks([old])[EFFECT]
    assert not row["established"] and not row["open"] and row["attempts"] == 0
    assert row["last"] == NO_EFFECT, "still shown until this revision has spoken"

    row = ledger.checks([old, _run_of(EFFECT, CONFIRMED, revision=now)])[EFFECT]
    assert row["established"] and not row["open"]
    assert row["last"] == CONFIRMED

    stale = _run_of(EFFECT, CONFIRMED)
    assert not ledger.checks([stale])[EFFECT]["established"]
    assert EFFECT in dict(ledger.awaited([stale], sg.NEEDS, {EFFECT}))


def test_a_disputed_check_is_given_up_after_three_tries() -> None:
    """One NO_EFFECT and any number of CONFIRMED were asked again without end."""
    now = ledger.CHECK_REVISIONS["SG"][EFFECT]
    runs = [
        _run_of(EFFECT, NO_EFFECT, revision=now),
        _run_of(EFFECT, CONFIRMED, revision=now),
    ]
    row = ledger.checks(runs)[EFFECT]
    assert row["open"] and row["attempts"] == 2
    assert EFFECT in dict(ledger.awaited(runs, sg.NEEDS, {EFFECT}))

    runs.append(_run_of(EFFECT, CONFIRMED, revision=now))
    assert ledger.checks(runs)[EFFECT]["attempts"] == 3
    assert ledger.awaited(runs, sg.NEEDS, {EFFECT}) == []
    assert ledger.given_up(runs) == {EFFECT}


def test_a_confirmed_check_alone_is_no_try() -> None:
    runs = [_run_of("start_stop", CONFIRMED)] * 4
    row = ledger.checks(runs)["start_stop"]
    assert row["established"] and row["attempts"] == 0


def test_a_run_that_left_a_check_out_does_not_unsay_it() -> None:
    """CONFIRMED, then skipped as established: the card read "not run"."""
    runs = [
        _run_of("start_stop", CONFIRMED) | {"read_at": "first"},
        _run_of("start_stop", SKIPPED, tried=False) | {"read_at": "second"},
    ]
    row = ledger.fold(runs)["summary"]["start_stop"]
    assert row["verdict"] == CONFIRMED
    assert row["read_at"] == "first"
    assert row["established"]
