"""One Start on the Site runs every member's diagnosis, as each mode says.

What is worth guarding: an extended test on two members at once would let one
forced charge move what the other measures, so they must run one after
another; and a refusal on any member must come before the first is started,
or a press leaves the cluster half started.
"""

from __future__ import annotations

import asyncio
from collections.abc import Iterator
from dataclasses import dataclass, field
from typing import Any
from unittest.mock import patch

import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus import site_diagnosis as module
from custom_components.sungrow_modbus.const import (
    CONF_CLUSTER,
    CONF_KIND,
    DIAGNOSIS_MODE_EXTENDED,
    DIAGNOSIS_MODE_READ_ONLY,
    DOMAIN,
    KIND_SITE,
)
from custom_components.sungrow_modbus.site_diagnosis import SiteDiagnosis
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError

from . import test_site
from .flow_helpers import SERIAL_A as MASTER, SERIAL_B as SLAVE


@dataclass
class _State:
    running: bool = False
    extended: bool = True


@dataclass
class _Continuous:
    active: bool = False
    watching: bool = False

    def async_turn_on(self) -> None:
        self.active = True

    def async_turn_off(self, _why: str) -> None:
        self.active = False


@dataclass
class FakeRunner:
    """A member's runner: records what it was asked, and ends on demand."""

    name: str
    log: list[str]
    signal: str = "sungrow_fake"
    repeat: bool = True
    entry: Any = None
    state: _State = field(default_factory=_State)
    continuous: _Continuous = field(default_factory=_Continuous)
    done: asyncio.Event = field(default_factory=asyncio.Event)

    def async_start(self, *, capability_test: bool = False) -> bool:
        """Record the start, with or without part B."""
        self.log.append(f"start {self.name} {'B' if capability_test else 'A'}")
        self.state.running = True
        return True

    def async_announce_start(self, mode: str) -> None:
        """Record the announcement."""
        self.log.append(f"announce {self.name} {mode}")

    async def async_wait(self) -> None:
        """End when the test says so."""
        await self.done.wait()
        self.state.running = False
        self.log.append(f"ended {self.name}")

    def async_stop(self) -> None:
        """Record the stop, and end."""
        self.log.append(f"stop {self.name}")
        self.state.running = False
        self.done.set()


@pytest.fixture
def log() -> list[str]:
    return []


@pytest.fixture
def runners(log: list[str]) -> dict[str, FakeRunner]:
    return {MASTER: FakeRunner("master", log), SLAVE: FakeRunner("slave", log)}


@pytest.fixture
def site(
    hass: HomeAssistant, runners: dict[str, FakeRunner]
) -> Iterator[SiteDiagnosis]:
    """Make a Site of a master and a slave, both loaded, no check refusing."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="Site",
        data={CONF_KIND: KIND_SITE},
        options={CONF_CLUSTER: test_site.CLUSTER},
    )
    entry.add_to_hass(hass)
    members = {
        serial: MockConfigEntry(domain=DOMAIN, title=runner.name)
        for serial, runner in runners.items()
    }
    diagnosis = SiteDiagnosis(hass, entry)
    with (
        patch.object(
            diagnosis,
            "members",
            lambda: [(s, members[s], runners.get(s)) for s in diagnosis.serials()],
        ),
        patch.object(module, "async_check"),
        patch.object(module, "async_authorize"),
        patch.object(module, "async_refuse_if_unanswered"),
        patch.object(module, "refuse_while_cluster_tested"),
    ):
        yield diagnosis
    diagnosis.async_shutdown()


async def test_read_only_starts_every_member_at_once(
    site: SiteDiagnosis, log: list[str]
) -> None:
    site.mode = DIAGNOSIS_MODE_READ_ONLY
    await site.async_start(None)
    assert log == [
        "start master A",
        "announce master read_only",
        "start slave A",
        "announce slave read_only",
    ]
    assert site.running


async def test_auto_repeat_turns_on_each(
    site: SiteDiagnosis, runners: dict[str, FakeRunner]
) -> None:
    site.mode = DIAGNOSIS_MODE_EXTENDED
    await site.async_start(None)
    assert all(r.continuous.active for r in runners.values())


async def test_the_switch_reaches_the_members_at_work(
    site: SiteDiagnosis, runners: dict[str, FakeRunner]
) -> None:
    """Off, the runs in flight are the last; on, further ones follow them."""
    assert site.follows() == "nothing"
    site.mode = DIAGNOSIS_MODE_EXTENDED
    await site.async_start(None)
    assert site.follows() == "waiting"
    runners[MASTER].state.running = True
    assert site.follows() == "repeats"

    await site.async_set_repeat(None, False)
    assert not any(r.continuous.active for r in runners.values())
    assert runners[MASTER].state.running
    assert site.follows() == "last_run"

    with patch("custom_components.sungrow_modbus.diagnosis_entities.async_authorize"):
        await site.async_set_repeat(None, True)
    assert runners[MASTER].continuous.active
    assert not runners[SLAVE].continuous.active, "it runs nothing to follow"
    assert site.follows() == "repeats"


async def test_an_action_s_mode_is_run_whatever_the_select_says(
    hass: HomeAssistant, site: SiteDiagnosis, log: list[str]
) -> None:
    site.mode = DIAGNOSIS_MODE_READ_ONLY
    await site.async_start(None, DIAGNOSIS_MODE_EXTENDED)
    await hass.async_block_till_done(wait_background_tasks=False)
    assert log == ["start master B", f"announce master {DIAGNOSIS_MODE_EXTENDED}"]
    site.async_stop()


async def test_extended_runs_one_after_another_master_first(
    hass: HomeAssistant,
    site: SiteDiagnosis,
    runners: dict[str, FakeRunner],
    log: list[str],
) -> None:
    site.mode, site.repeat = DIAGNOSIS_MODE_EXTENDED, False
    await site.async_start(None)
    await hass.async_block_till_done(wait_background_tasks=False)
    assert log == ["start master B", f"announce master {DIAGNOSIS_MODE_EXTENDED}"]

    runners[MASTER].done.set()
    await asyncio.sleep(0)
    await asyncio.sleep(0)
    await asyncio.sleep(0)
    assert log[2:] == [
        "ended master",
        "start slave B",
        f"announce slave {DIAGNOSIS_MODE_EXTENDED}",
    ]

    runners[SLAVE].done.set()
    for _ in range(3):
        await asyncio.sleep(0)
    assert log[-1] == "ended slave"
    assert not site.running


async def test_a_member_reloaded_before_its_turn_runs_on_its_new_runner(
    hass: HomeAssistant,
    site: SiteDiagnosis,
    runners: dict[str, FakeRunner],
    log: list[str],
) -> None:
    """The old runner's run wrote to the inverter where no Stop reached it."""
    site.mode, site.repeat = DIAGNOSIS_MODE_EXTENDED, False
    await site.async_start(None)
    await hass.async_block_till_done(wait_background_tasks=False)
    first = runners[MASTER]
    runners[SLAVE] = FakeRunner("slave reloaded", log)

    first.done.set()
    for _ in range(3):
        await asyncio.sleep(0)

    assert "start slave reloaded B" in log
    assert "start slave B" not in log
    site.async_stop()
    assert "stop slave reloaded" in log


async def test_stop_ends_the_sequence_before_the_next_member(
    site: SiteDiagnosis, log: list[str]
) -> None:
    site.mode, site.repeat = DIAGNOSIS_MODE_EXTENDED, False
    await site.async_start(None)
    await asyncio.sleep(0)
    site.async_stop()
    for _ in range(3):
        await asyncio.sleep(0)
    assert "stop master" in log
    assert not any(line.startswith("start slave") for line in log)
    assert not site.running


async def test_a_refusal_on_the_slave_starts_nobody(
    site: SiteDiagnosis, log: list[str]
) -> None:
    """The slave's missing permission is found before the master starts."""
    calls: list[Any] = []

    async def refuse(hass: Any, context: Any, entry: Any, permission: str) -> None:
        calls.append(entry.title)
        if entry.title == "slave":
            raise HomeAssistantError("not allowed")

    site.mode = DIAGNOSIS_MODE_EXTENDED
    with (
        patch.object(module, "async_authorize", refuse),
        pytest.raises(HomeAssistantError),
    ):
        await site.async_start(None)
    assert calls == ["master", "slave"]
    assert log == []


async def test_read_only_asks_no_permission(site: SiteDiagnosis) -> None:
    site.mode = DIAGNOSIS_MODE_READ_ONLY
    with patch.object(module, "async_authorize") as authorize:
        await site.async_start(None)
    authorize.assert_not_called()


async def test_refused_while_a_member_runs(
    site: SiteDiagnosis, runners: dict[str, FakeRunner], log: list[str]
) -> None:
    runners[SLAVE].state.running = True
    with pytest.raises(ServiceValidationError) as err:
        await site.async_start(None)
    assert err.value.translation_key == "site_diagnosis_running"
    assert log == []


async def test_refused_with_no_member_loaded(
    site: SiteDiagnosis, runners: dict[str, FakeRunner]
) -> None:
    runners.clear()
    with pytest.raises(ServiceValidationError) as err:
        await site.async_start(None)
    assert err.value.translation_key == "site_no_inverter_loaded"
    assert site.step() == "master: not loaded; slave: not loaded"


def test_the_review_sheets_list_every_entity_the_site_makes(
    site: SiteDiagnosis,
) -> None:
    """Every entity the Site's diagnosis makes is in `SITE_DIAGNOSIS_ENTITIES`.

    The name and id sheets list the Site from it: one added without it would
    be missing from both.
    """
    made = [
        cls(site, None)
        for cls in (
            module.SiteDiagnosisModeSelect,
            module.SiteDiagnosisStartButton,
            module.SiteDiagnosisStopButton,
            module.SiteDiagnosisStepSensor,
            module.SiteDiagnosisContinuousSwitch,
            module.SiteDiagnosisFollowsSensor,
        )
    ]
    domains = {
        "Select": "select",
        "Button": "button",
        "Sensor": "sensor",
        "Switch": "switch",
    }
    assert {
        (
            next(d for s, d in domains.items() if type(e).__name__.endswith(s)),
            e.translation_key,
        )
        for e in made
    } == set(module.SITE_DIAGNOSIS_ENTITIES)
    # Every entity class of the module is among them.
    classes = {
        obj
        for obj in vars(module).values()
        if isinstance(obj, type)
        and issubclass(obj, module.SiteDiagnosisEntity)
        and obj is not module.SiteDiagnosisEntity
    }
    assert classes == {type(e) for e in made}
