"""A Site without a cluster: one grid meter, and generators that work on their own.

A retrofitted hybrid, another make's inverter, and one only the meter's second
clamp sees. What is worth guarding: each is counted once, and the two corrected
sensors an owner already has keep their id, so their history, when they become
the Site's and when they come back.
"""

from __future__ import annotations

from typing import Any
from unittest.mock import patch

from modbus_connection.mock import MockModbusUnit
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus import cluster
from custom_components.sungrow_modbus.const import (
    CHANNEL_2_GENERATOR,
    CHANNEL_2_LOAD,
    CHANNEL_2_MEMBER,
    CONF_CLUSTER,
    CONF_CLUSTER_ASKED,
    CONF_DIAGNOSIS_OTHER_INVERTER,
    CONF_DIAGNOSIS_OTHER_INVERTER_DETAIL,
    CONF_EXTERNAL_SOURCES,
    CONF_MAKE_SITE,
    CONF_METER_CHANNEL_2,
    CONF_OTHERS,
    DOMAIN,
    SECTION_CLUSTER,
    SECTION_DIAGNOSIS,
    SECTION_EXTERNAL,
)
from custom_components.sungrow_modbus.write_owner import cluster_busy
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er, issue_registry as ir
from sungrow_modbus import Capability
from sungrow_modbus.addresses import reg
from sungrow_modbus.diagnosis_document import OTHER_INVERTER_YES

from .test_site import MASTER, SLAVE, House, house  # noqa: F401

RETROFIT = cluster.record(MASTER, [], [MASTER, SLAVE], [SLAVE])
ALONE = cluster.record(MASTER, [], [MASTER])
OWNER, SECOND = "192.0.2.1", "192.0.2.2"
CORRECTED = "sensor.roof_load_power_corrected"
TOTAL_PV = "sensor.roof_total_site_pv_power"


def _clamp(unit: MockModbusUnit, watts: int) -> None:
    """Put `watts` on the meter's channel 2, negative while a generator makes."""
    value = watts & 0xFFFFFFFF
    unit.input[reg(13200)] = value & 0xFFFF
    unit.input[reg(13200) + 1] = value >> 16


def _sensor(hass: HomeAssistant, entity_id: str, watts: str) -> str:
    hass.states.async_set(entity_id, watts, {"unit_of_measurement": "W"})
    return entity_id


def _power(hass: HomeAssistant, entity_id: str) -> float:
    state = hass.states.get(entity_id)
    assert state is not None, entity_id
    return float(state.state)


# -- the sums --------------------------------------------------------------------


async def test_a_retrofitted_hybrid_is_added_like_a_slave(house: House) -> None:  # noqa: F811
    """Its output is what the meter's inverter leaves out, cable or no cable."""
    site = await house.site(RETROFIT)
    await house.add(OWNER)
    await house.add(SECOND)

    # The numbers of the same two inverters as master and slave (test_site.py).
    assert house.value("pv_power") == 5500
    assert house.value("load_power") == 800
    assert house.value("total_consumed_energy") == pytest.approx(480.0)
    assert house.value("inverters_counted") == 2
    (told,) = cluster.devices(house.hass)["clusters"]
    assert told["slaves"] == []
    assert len(told["independent"]) == 1
    assert site.options == {CONF_CLUSTER: RETROFIT}


async def test_a_missing_one_is_named_without_a_role_it_has_not(
    house: House,  # noqa: F811
) -> None:
    site = await house.site(RETROFIT)
    await house.add(OWNER)
    assert house.state("load_power").state == STATE_UNAVAILABLE
    issue = ir.async_get(house.hass).async_get_issue(
        DOMAIN, cluster.missing_issue_id(site)
    )
    assert issue is not None
    assert issue.translation_placeholders["missing"] == f"Inverter {SLAVE}"


async def test_the_clamp_on_a_counted_inverter_adds_nothing(
    house: House,  # noqa: F811
) -> None:
    """Whichever way round it was fitted: the inverter is read itself."""
    for watts in (-2400, 2400):
        _clamp(house.units[OWNER], watts)
        site = await house.site(RETROFIT)
        house.hass.config_entries.async_update_entry(
            site, options={**site.options, CONF_METER_CHANNEL_2: CHANNEL_2_MEMBER}
        )
        owner = await house.add(OWNER)
        second = await house.add(SECOND)
        assert house.value("load_power") == 800
        assert house.value("pv_power") == 5500
        for entry in (site, owner, second):
            await house.hass.config_entries.async_remove(entry.entry_id)
        await house.hass.async_block_till_done()


async def test_a_generator_only_the_clamp_sees_is_added_once(
    house: House,  # noqa: F811
) -> None:
    """Power, and no kWh: the clamp counts none."""
    _clamp(house.units[OWNER], -2400)
    site = await house.site(ALONE)
    house.hass.config_entries.async_update_entry(
        site, options={**site.options, CONF_METER_CHANNEL_2: CHANNEL_2_GENERATOR}
    )
    await house.add(OWNER)

    assert house.value("load_power") == 800
    assert house.value("pv_power") == 5400
    assert house.value("daily_pv_generation") == pytest.approx(10.0)
    (told,) = cluster.devices(house.hass)["clusters"]
    assert told["channel_2"] == "sensor.roof_meter_channel_2_total_active_power"


async def test_an_idle_clamp_is_still_there_after_a_restart_at_night(
    house: House,  # noqa: F811
) -> None:
    """0 W reads as no channel to the probe; the Site's answer keeps it."""
    _clamp(house.units[OWNER], 0)
    site = await house.site(ALONE)
    house.hass.config_entries.async_update_entry(
        site, options={**site.options, CONF_METER_CHANNEL_2: CHANNEL_2_GENERATOR}
    )
    owner = await house.add(OWNER)
    assert Capability.METER_CHANNEL_2 in owner.runtime_data.capabilities
    assert house.value("load_power") == -1600


# -- what the inverter's own options said ------------------------------------------


@pytest.mark.parametrize(
    ("answer", "said", "on_site"),
    [
        (RETROFIT, CHANNEL_2_GENERATOR, CHANNEL_2_MEMBER),
        (RETROFIT, CHANNEL_2_LOAD, CHANNEL_2_LOAD),
        (ALONE, CHANNEL_2_GENERATOR, CHANNEL_2_GENERATOR),
    ],
)
async def test_the_answer_about_the_clamp_moves_to_the_site_and_back(
    house: House,  # noqa: F811
    answer: cluster.Record,
    said: str,
    on_site: str,
) -> None:
    """It used to stay on the inverter, out of sight and out of the sums."""
    _clamp(house.units[OWNER], -2400)
    owner = await house.add(OWNER, **{CONF_METER_CHANNEL_2: said})
    await house.add(SECOND)
    site = await house.site(answer)
    assert CONF_METER_CHANNEL_2 not in owner.options
    assert site.options[CONF_METER_CHANNEL_2] == on_site
    assert house.hass.states.get("sensor.roof_load_power") is not None

    await house.hass.config_entries.async_remove(site.entry_id)
    await house.hass.async_block_till_done()
    assert owner.options[CONF_METER_CHANNEL_2] == said


async def test_the_corrected_sensors_keep_their_ids_there_and_back(
    house: House,  # noqa: F811
) -> None:
    """An entity id is what history and dashboards hang on."""
    hass = house.hass
    registry = er.async_get(hass)
    named = _sensor(hass, "sensor.other_power", "100")
    owner = await house.add(OWNER, **{CONF_EXTERNAL_SOURCES: [named]})
    assert _power(hass, CORRECTED) == -1500
    assert _power(hass, TOTAL_PV) == 3100
    registry.async_update_entity(CORRECTED, name="The house")

    site = await house.site(ALONE)
    await hass.async_block_till_done()
    for entity_id in (CORRECTED, TOTAL_PV):
        row = registry.async_get(entity_id)
        assert row is not None
        assert row.config_entry_id == site.entry_id
        assert row.device_id is not None
    assert registry.async_get(CORRECTED).name == "The house"
    assert _power(hass, CORRECTED) == -1500
    assert _power(hass, TOTAL_PV) == 3100
    # One row each: none of the Site's usual ids beside them.
    assert hass.states.get("sensor.site_load_power") is None
    assert hass.states.get("sensor.site_daily_pv_generation") is not None
    assert hass.states.get("sensor.roof_load_power") is not None

    await hass.config_entries.async_remove(site.entry_id)
    await hass.async_block_till_done()
    for entity_id in (CORRECTED, TOTAL_PV):
        row = registry.async_get(entity_id)
        assert row is not None
        assert row.config_entry_id == owner.entry_id
    assert registry.async_get(CORRECTED).name == "The house"
    assert _power(hass, CORRECTED) == -1500
    assert hass.states.get("sensor.site_daily_pv_generation") is None


async def test_a_sensor_the_owner_disabled_stays_disabled(
    house: House,  # noqa: F811
) -> None:
    hass = house.hass
    registry = er.async_get(hass)
    named = _sensor(hass, "sensor.other_power", "100")
    await house.add(OWNER, **{CONF_EXTERNAL_SOURCES: [named]})
    registry.async_update_entity(CORRECTED, disabled_by=er.RegistryEntryDisabler.USER)
    await hass.async_block_till_done()
    site = await house.site(ALONE)
    await hass.async_block_till_done()
    row = registry.async_get(CORRECTED)
    assert row.config_entry_id == site.entry_id
    assert row.disabled_by is er.RegistryEntryDisabler.USER


# -- the pages ---------------------------------------------------------------------


async def _page(
    hass: HomeAssistant, entry: MockConfigEntry
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Open an inverter's options, and return an answer that changes nothing."""
    result = await hass.config_entries.options.async_init(entry.entry_id)
    sections = {
        str(key): value.schema({}) if str(key) != SECTION_CLUSTER else {}
        for key, value in result["data_schema"].schema.items()
        if hasattr(value, "schema")
    }
    return result, sections


async def test_the_owner_of_one_hybrid_can_ask_for_a_site(
    house: House,  # noqa: F811
) -> None:
    hass = house.hass
    named = _sensor(hass, "sensor.other_power", "100")
    owner = await house.add(OWNER, **{CONF_EXTERNAL_SOURCES: [named]})

    result, answer = await _page(hass, owner)
    answer[SECTION_EXTERNAL] = {CONF_EXTERNAL_SOURCES: [], CONF_MAKE_SITE: True}
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], answer
    )
    assert result["errors"] == {"base": "site_needs_generator"}
    answer[SECTION_EXTERNAL] = {CONF_EXTERNAL_SOURCES: [named], CONF_MAKE_SITE: True}
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], answer
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()

    (site,) = cluster.site_entries(hass)
    assert site.options[CONF_CLUSTER] == ALONE
    assert [one["power"] for one in site.options[CONF_OTHERS]] == [named]
    assert CONF_MAKE_SITE not in owner.options
    assert CONF_EXTERNAL_SOURCES not in owner.options
    assert _power(hass, CORRECTED) == -1500
    assert er.async_get(hass).async_get(CORRECTED).config_entry_id == site.entry_id
    # A second hybrid set up later is still asked about.
    assert cluster.known_answer(hass, SLAVE) is None


async def test_a_page_closed_after_asking_leaves_no_site(
    house: House,  # noqa: F811
) -> None:
    """The answer is kept where the options are written, not on the way.

    A follow-up page can be closed, and the options are then never saved: a
    Site made before it would stand beside an inverter that still corrects
    its own load from the same sensor.
    """
    hass = house.hass
    named = _sensor(hass, "sensor.other_power", "100")
    owner = await house.add(OWNER, **{CONF_EXTERNAL_SOURCES: [named]})
    before = dict(owner.options)

    result, answer = await _page(hass, owner)
    answer[SECTION_EXTERNAL] = {CONF_EXTERNAL_SOURCES: [named], CONF_MAKE_SITE: True}
    answer[SECTION_DIAGNOSIS] = {
        **answer[SECTION_DIAGNOSIS],
        CONF_DIAGNOSIS_OTHER_INVERTER: OTHER_INVERTER_YES,
    }
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], answer
    )
    assert result["step_id"] == "other_inverter"
    await hass.async_block_till_done()
    assert cluster.site_entries(hass) == []

    hass.config_entries.options.async_abort(result["flow_id"])
    await hass.async_block_till_done()
    assert cluster.site_entries(hass) == []
    assert dict(owner.options) == before

    # Answered to the end, the same page makes it.
    result, answer = await _page(hass, owner)
    answer[SECTION_EXTERNAL] = {CONF_EXTERNAL_SOURCES: [named], CONF_MAKE_SITE: True}
    answer[SECTION_DIAGNOSIS] = {
        **answer[SECTION_DIAGNOSIS],
        CONF_DIAGNOSIS_OTHER_INVERTER: OTHER_INVERTER_YES,
    }
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], answer
    )
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_DIAGNOSIS_OTHER_INVERTER_DETAIL: "another make, 5 kW"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    (site,) = cluster.site_entries(hass)
    assert site.options[CONF_CLUSTER] == ALONE


async def test_none_of_them_is_remembered_with_the_page(
    house: House,  # noqa: F811
) -> None:
    """Written on this entry a line before its options are: both must hold."""
    hass = house.hass
    owner = await house.add(OWNER)
    await house.add(SECOND)

    result, answer = await _page(hass, owner)
    # The page suggests the second one as a slave; the owner clears it.
    answer[SECTION_CLUSTER] = {"slaves": [], "independent": []}
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], answer
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()

    assert cluster.site_entries(hass) == []
    assert owner.options[CONF_CLUSTER_ASKED] == sorted([MASTER, SLAVE])
    assert cluster.known_answer(hass, MASTER) is not None


async def test_without_asking_nothing_becomes_a_site(house: House) -> None:  # noqa: F811
    hass = house.hass
    named = _sensor(hass, "sensor.other_power", "100")
    owner = await house.add(OWNER)
    result, answer = await _page(hass, owner)
    answer[SECTION_EXTERNAL] = {CONF_EXTERNAL_SOURCES: [named]}
    await hass.config_entries.options.async_configure(result["flow_id"], answer)
    await hass.async_block_till_done()
    assert cluster.site_entries(hass) == []
    assert _power(hass, CORRECTED) == -1500
    assert CONF_MAKE_SITE not in owner.options


async def test_the_options_page_takes_a_retrofitted_inverter(
    house: House,  # noqa: F811
) -> None:
    """Firetribe's house: the clamp said first, then the inverter itself."""
    hass = house.hass
    _clamp(house.units[OWNER], -2400)
    owner = await house.add(OWNER, **{CONF_METER_CHANNEL_2: CHANNEL_2_GENERATOR})
    await house.add(SECOND)
    assert _power(hass, CORRECTED) == 800

    result, answer = await _page(hass, owner)
    # Its device address is 2, so the page suggests it as a slave.
    answer[SECTION_CLUSTER] = {
        "master": MASTER,
        "slaves": [],
        "independent": [SLAVE],
    }
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], answer
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()

    (site,) = cluster.site_entries(hass)
    assert site.options == {
        CONF_CLUSTER: RETROFIT,
        CONF_METER_CHANNEL_2: CHANNEL_2_MEMBER,
    }
    # The corrected load went on as the Site's, counted once.
    assert _power(hass, CORRECTED) == 800
    assert _power(hass, TOTAL_PV) == 5500


async def test_the_site_s_page_asks_what_the_clamp_is_on(
    house: House,  # noqa: F811
) -> None:
    hass = house.hass
    site = await house.site(RETROFIT)
    owner = await house.add(OWNER)
    await house.add(SECOND)

    async def fields() -> tuple[dict[str, Any], set[str]]:
        result = await hass.config_entries.options.async_init(site.entry_id)
        return result, {str(key) for key in result["data_schema"].schema}

    _result, shown = await fields()
    assert CONF_METER_CHANNEL_2 not in shown
    _clamp(house.units[OWNER], -2400)
    await hass.config_entries.async_reload(owner.entry_id)
    await hass.async_block_till_done()
    result, shown = await fields()
    assert CONF_METER_CHANNEL_2 in shown

    # Taking the second inverter out leaves the clamp, which is enough; with
    # nothing on the clamp either there is nothing to add up.
    answer = {"master": MASTER, "slaves": [], "independent": [], CONF_OTHERS: []}
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], answer | {CONF_METER_CHANNEL_2: CHANNEL_2_LOAD}
    )
    assert result["errors"] == {"base": "cluster_no_slave"}
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], answer | {CONF_METER_CHANNEL_2: CHANNEL_2_GENERATOR}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert house.value("load_power") == 800
    assert house.value("pv_power") == 5400


# -- the capability test's hold ------------------------------------------------------


@pytest.mark.parametrize(("slaves", "held"), [([SLAVE], True), ([], False)])
async def test_an_independent_inverter_is_not_held_by_the_owner_s_run(
    house: House,  # noqa: F811
    slaves: list[str],
    held: bool,
) -> None:
    """33500 decides who is in a cluster; being on one Site does not."""
    alone = [] if slaves else [SLAVE]
    await house.site(cluster.record(MASTER, slaves, [MASTER, SLAVE], alone))
    owner = await house.add(OWNER)
    second = await house.add(SECOND)
    for entry in (owner, second) if slaves else (owner,):
        runtime = entry.runtime_data
        runtime.capabilities = runtime.capabilities | {Capability.CLUSTER_MEMBER}
    with patch(
        "custom_components.sungrow_modbus.write_owner.holder",
        side_effect=lambda runtime: runtime is owner.runtime_data or None,
    ):
        busy = cluster_busy(house.hass, second)
    assert (busy is owner) is held
