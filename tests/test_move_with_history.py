"""Setup's first answer: device-scoped ids, with the YAML package's history.

Each entity is claimed on its old id, which continues the series, and renamed
once its platform has added it. Run against a real recorder, because where a
series ends up is the whole point.
"""

from __future__ import annotations

from datetime import timedelta
from typing import Any
from unittest.mock import patch

from modbus_connection.mock import MockModbusUnit
import pytest
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.components.recorder.common import (
    async_recorder_block_till_done,
    async_wait_recording_done,
)
from pytest_homeassistant.typing import RecorderInstanceContextManager

from custom_components.sungrow_modbus import id_changes
from custom_components.sungrow_modbus.const import (
    CONF_ENTITY_IDS,
    CONF_LEGACY_SLOT,
    CONF_UNIT_ID,
    DOMAIN,
    ENTITY_IDS_MIGRATE,
    ENTITY_IDS_MOVE,
    ENTITY_IDS_NEW,
)
from custom_components.sungrow_modbus.energy_sums import _async_counters
from custom_components.sungrow_modbus.migration import (
    DESCRIPTIONS,
    all_legacy_ids,
    async_plain_slot_taken,
)
from homeassistant.components.recorder import Recorder
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er, issue_registry as ir
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util, slugify

from .conftest import SERIAL
from .test_entity_id_switch import _import_statistics, _meta, _sums
from .test_yaml_2025 import YAML_2025

KEY = "total_pv_generation"
OLD = f"sensor.{KEY}"
NEW = f"sensor.sh10rt_{KEY}"


@pytest.fixture
async def mock_recorder_before_hass(
    async_test_recorder: RecorderInstanceContextManager,
) -> None:
    """Start the recorder before hass, as recorder tests must."""


@pytest.fixture(autouse=True)
async def recorder(hass: HomeAssistant, recorder_mock: Recorder) -> None:
    await async_setup_component(hass, "sensor", {})
    await async_recorder_block_till_done(hass)


@pytest.fixture(autouse=True)
def _unit(sungrow_unit: MockModbusUnit):
    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit",
        return_value=sungrow_unit,
    ):
        yield


def _todays_package() -> list[tuple[str, str, str, str]]:
    """Return `(domain, platform, unique id, name)` of the current YAML file."""
    return [
        (domain, d.legacy_platform, d.legacy_unique_id, d.legacy_name)
        for domain, d in DESCRIPTIONS
        if d.legacy_platform and d.legacy_unique_id and d.legacy_name
    ]


PACKAGES = {
    "today": _todays_package(),
    "2025": [(d, p, uid, name) for d, p, uid, name, _ in YAML_2025],
}


async def _package_ran(
    hass: HomeAssistant,
    package: list[tuple[str, str, str, str]],
    *,
    orphans: bool = True,
    suffix: str = "",
) -> set[str]:
    """Leave a removed package's ids behind, recorded; return them."""
    registry = er.async_get(hass)
    ids = {
        registry.async_get_or_create(
            domain,
            platform,
            f"{unique_id}{suffix}",
            suggested_object_id=slugify(name + suffix.replace("_", " ")),
        ).entity_id
        for domain, platform, unique_id, name in package
    }
    for entity_id in ids:
        hass.states.async_set(entity_id, "1")
    await async_wait_recording_done(hass)
    for entity_id in ids:
        hass.states.async_remove(entity_id)
        if not orphans:
            registry.async_remove(entity_id)
    await async_wait_recording_done(hass)
    return ids


def _entry(style: str = ENTITY_IDS_MOVE, slot: str = "") -> MockConfigEntry:
    return MockConfigEntry(
        domain=DOMAIN,
        data={
            CONF_HOST: "127.0.0.1",
            CONF_PORT: 5020,
            CONF_UNIT_ID: 1,
            CONF_ENTITY_IDS: style,
            CONF_LEGACY_SLOT: slot,
        },
        unique_id=SERIAL,
        title="SH10RT",
    )


async def _load(hass: HomeAssistant, entry: MockConfigEntry) -> MockConfigEntry:
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    await async_wait_recording_done(hass)
    return entry


async def _reload(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    await async_wait_recording_done(hass)


def _where(hass: HomeAssistant, key: str = KEY) -> str | None:
    return er.async_get(hass).async_get_entity_id("sensor", DOMAIN, f"{SERIAL}_{key}")


async def _pairs(hass: HomeAssistant, entry: MockConfigEntry) -> dict[str, Any]:
    changes = (await id_changes.async_load(hass, entry))["changes"]
    return {change["old"]: (change["new"], change["why"]) for change in changes}


@pytest.mark.parametrize("orphans", [True, False], ids=["orphans", "deleted"])
@pytest.mark.parametrize("package", PACKAGES)
async def test_every_entity_moves_and_its_series_with_it(
    hass: HomeAssistant,
    caplog: pytest.LogCaptureFixture,
    package: str,
    orphans: bool,
) -> None:
    old_ids = await _package_ran(hass, PACKAGES[package], orphans=orphans)
    await _import_statistics(hass, OLD, 1000.0)
    entry = await _load(hass, _entry())

    ours = er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
    assert not {e.entity_id for e in ours} & old_ids
    assert all(e.entity_id.split(".")[1].startswith("sh10rt_") for e in ours)
    pairs = await _pairs(hass, entry)
    # Every entity the package also had is among them, none skipped quietly.
    had = {
        (platform, f"{SERIAL}_{d.key}")
        for platform, d in DESCRIPTIONS
        if old_ids & set(all_legacy_ids(platform, d))
    }
    assert {new for new, _ in pairs.values()} == {
        e.entity_id for e in ours if (e.domain, e.unique_id) in had
    }
    meta = _meta(hass)
    for old, (new, why) in pairs.items():
        assert why == id_changes.WHY_MOVED
        assert old in old_ids
        # The recorder follows: the series is at the new id, and only there.
        assert old not in meta
        assert new in meta or hass.states.get(new) is None
    assert _where(hass) == NEW
    assert _sums(hass, NEW) == [1000.0]
    assert _sums(hass, OLD) == []
    assert "Cannot rename statistic_id" not in caplog.text


async def test_it_is_told_once_and_a_restart_moves_nothing_more(
    hass: HomeAssistant,
) -> None:
    await _package_ran(hass, PACKAGES["today"])
    entry = await _load(hass, _entry())
    issue = ir.async_get(hass).async_get_issue(DOMAIN, id_changes.issue_id(entry))
    assert issue is not None
    before = await id_changes.async_load(hass, entry)
    assert before["moving"] == []

    await _reload(hass, entry)

    assert await id_changes.async_load(hass, entry) == before


async def test_a_setup_that_stopped_halfway_is_finished_by_the_next(
    hass: HomeAssistant,
) -> None:
    await _package_ran(hass, PACKAGES["today"])
    await _import_statistics(hass, OLD, 1000.0)
    with patch.object(id_changes, "async_finish_move"):
        entry = await _load(hass, _entry())
    # On its old id, whole: history and entity are together.
    assert _where(hass) == OLD

    await _reload(hass, entry)

    assert _where(hass) == NEW
    assert _sums(hass, NEW) == [1000.0]
    assert (await id_changes.async_load(hass, entry))["moving"] == []


async def test_an_entity_that_first_appears_later_brings_its_history(
    hass: HomeAssistant,
) -> None:
    """A register that did not answer at the first setup, a battery asleep."""
    await _package_ran(hass, PACKAGES["today"])
    await _import_statistics(hass, OLD, 1000.0)
    from custom_components.sungrow_modbus.coordinator import SungrowRuntimeData

    serves = SungrowRuntimeData.serves
    with patch.object(
        SungrowRuntimeData,
        "serves",
        lambda self, d: getattr(d, "key", None) != KEY and serves(self, d),
    ):
        entry = await _load(hass, _entry())
    assert _where(hass) is None

    await _reload(hass, entry)

    assert _where(hass) == NEW
    assert _sums(hass, NEW) == [1000.0]


async def test_an_id_the_owner_put_back_is_left_there(hass: HomeAssistant) -> None:
    await _package_ran(hass, PACKAGES["today"])
    entry = await _load(hass, _entry())
    er.async_get(hass).async_update_entity(NEW, new_entity_id=OLD)
    await hass.async_block_till_done()

    await _reload(hass, entry)

    assert _where(hass) == OLD


async def test_history_already_at_the_new_id_is_kept_aside(
    hass: HomeAssistant, caplog: pytest.LogCaptureFixture
) -> None:
    """Started fresh first, then deleted and added again to bring the history."""
    await _package_ran(hass, PACKAGES["today"])
    await _import_statistics(hass, OLD, 1000.0)
    first = await _load(hass, _entry(ENTITY_IDS_NEW))
    await _import_statistics(hass, NEW, 7.0)
    assert await hass.config_entries.async_remove(first.entry_id)
    await hass.async_block_till_done()
    await async_wait_recording_done(hass)

    await _load(hass, _entry())

    assert _where(hass) == NEW
    assert _sums(hass, NEW) == [1000.0]
    assert _sums(hass, f"{NEW}_archive") == [7.0]


async def test_a_second_inverter_moves_its_own(hass: HomeAssistant) -> None:
    first = await _package_ran(hass, PACKAGES["today"])
    await _package_ran(hass, PACKAGES["today"], suffix="_inv_2")
    await _import_statistics(hass, OLD, 1000.0)
    await _import_statistics(hass, f"{OLD}_inv_2", 2000.0)

    await _load(hass, _entry(slot="_inv_2"))

    assert _sums(hass, NEW) == [2000.0]
    assert _sums(hass, OLD) == [1000.0]
    registry = er.async_get(hass)
    assert all(registry.async_get(entity_id).platform != DOMAIN for entity_id in first)


async def test_what_is_left_of_the_package_is_still_that_inverter_s(
    hass: HomeAssistant,
) -> None:
    """The raw sensors do not move, and no other inverter is offered them."""
    await _package_ran(hass, PACKAGES["today"])
    entry = await _load(hass, _entry())
    raw = next(
        all_legacy_ids(platform, d)[0]
        for platform, d in DESCRIPTIONS
        if getattr(d, "legacy_only", False)
    )
    assert raw in _meta(hass)
    assert async_plain_slot_taken(hass)
    assert not async_plain_slot_taken(hass, entry.entry_id)


async def test_a_restarted_sum_is_looked_for_where_the_counter_is_now(
    hass: HomeAssistant,
) -> None:
    await _package_ran(hass, PACKAGES["today"])
    entry = await _load(hass, _entry())

    counters = await _async_counters(hass, entry, SERIAL)

    assert dt_util.utcnow() - counters[NEW] < timedelta(hours=2)


async def test_the_options_page_can_still_change_it(hass: HomeAssistant) -> None:
    """Shown as device-scoped, and a way back to the old ids, history along."""
    from .test_entity_id_switch import _ask, _submission

    await _package_ran(hass, PACKAGES["today"])
    await _import_statistics(hass, OLD, 1000.0)
    entry = await _load(hass, _entry())
    page = await hass.config_entries.options.async_init(entry.entry_id)
    shown = {
        str(key): key.default()
        for key in page["data_schema"].schema
        if str(key) == CONF_ENTITY_IDS
    }
    assert shown == {CONF_ENTITY_IDS: ENTITY_IDS_NEW}
    result = await hass.config_entries.options.async_configure(
        page["flow_id"], _submission(ENTITY_IDS_NEW)
    )
    assert result["type"] == "create_entry"

    confirm = await _ask(hass, entry, ENTITY_IDS_MIGRATE)
    await hass.config_entries.options.async_configure(confirm["flow_id"], {})
    await hass.async_block_till_done()
    await async_wait_recording_done(hass)

    assert entry.data[CONF_ENTITY_IDS] == ENTITY_IDS_MIGRATE
    assert _where(hass) == OLD
    assert _sums(hass, OLD) == [1000.0]


async def test_a_package_put_back_later_takes_nothing_back(
    hass: HomeAssistant,
) -> None:
    """It records on its old ids again; what moved stays, history whole."""
    await _package_ran(hass, PACKAGES["today"])
    await _import_statistics(hass, OLD, 1000.0)
    entry = await _load(hass, _entry())
    assert _where(hass) == NEW
    before = await id_changes.async_load(hass, entry)

    await _package_ran(hass, PACKAGES["today"])
    await _reload(hass, entry)

    assert _where(hass) == NEW
    assert _sums(hass, NEW) == [1000.0]
    assert f"{NEW}_archive" not in _meta(hass)
    assert await id_changes.async_load(hass, entry) == before
