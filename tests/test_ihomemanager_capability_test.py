"""The iHomeManager's table on the documented-device engine, and its entry.

The fake answers by protocol address, as V1.0.2 table 4 and the one unit read
here describe the words. A simulator cannot produce a finding: this checks
the table, its refusals and the entry's wiring, not what an iHomeManager does.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any
from unittest.mock import patch

from modbus_connection import IllegalDataValueError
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
    MATCH,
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
        self.input = dict.fromkeys(range(8154, 8158), 0)
        self.writes: list[tuple[int, int]] = []

    async def read(self, space: str, address: int, count: int) -> list[int]:
        """Answer from the registers it holds."""
        table = self.holding if space == "holding" else self.input
        return [table[a] for a in range(address, address + count)]

    async def read_fresh(self, space: str, address: int, count: int) -> list[int]:
        """Answer as `read`: one connection."""
        return await self.read(space, address, count)

    async def write(self, address: int, words: Sequence[int]) -> None:
        """Take a write, refusing a ratio past 100 % as a device would."""
        if address == ACTIVE_RATIO and words[0] > 1000:
            raise IllegalDataValueError("exception 0x03")
        for offset, word in enumerate(words):
            self.writes.append((address + offset, word))
            self.holding[address + offset] = word


async def _run(fake: FakeIHomeManager) -> Any:
    async def keep(_snapshot: dict[str, Any]) -> None:
        return None

    return await DocumentedCapabilityTest(
        fake,
        ihm.TABLE,
        Options(leave=True, checks=ihm.LIMITATION_CHECKS),
        clock=FakeClock(),
        on_snapshot=keep,
    ).async_run()


def _steps(outcome: Any) -> dict[str, Any]:
    return {step.name: step for step in outcome.steps}


async def test_the_feed_in_limitation_reads_back_and_goes_back_switch_first() -> None:
    fake = FakeIHomeManager()
    before = dict(fake.holding)

    outcome = await _run(fake)

    assert _steps(outcome)["feed_in_limitation_readback"].verdict == MATCH
    feed_in = [w for w in fake.writes if w[0] in (FEED_IN, FEED_IN_RATIO)]
    # 100 % first, so the switch never limits anything; then on in the
    # device's own encoding. Put back switch first, then the ratio.
    assert feed_in == [
        (FEED_IN_RATIO, 1000),
        (FEED_IN, 0xAA),
        (FEED_IN, 0x55),
        (FEED_IN_RATIO, 0),
    ]
    assert fake.holding == before
    assert outcome.code != 5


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
        patch("custom_components.sungrow_modbus.async_get_unit", return_value=unit),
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
    # Auto repeat waits on what is not settled: the active limitation only.
    assert [name for name, _ in runner.documented_awaited()] == [
        "active_power_limitation_readback"
    ]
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
