"""A master/slave cluster: asked once, and added up without double counting.

What is worth guarding: each inverter's own figures are wrong for the house
in a way that looks right. The master's load leaves the slave out, and its
consumed energy is clamped at zero once it exports the slave's production, so
neither may be summed as it stands; and a sum missing an inverter is a
plausible wrong number, so there is none.
"""

from __future__ import annotations

from typing import Any
from unittest.mock import patch

from modbus_connection.mock import MockModbusUnit
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus import cluster
from custom_components.sungrow_modbus.config_flow import SungrowConfigFlow
from custom_components.sungrow_modbus.const import (
    CONF_CLUSTER,
    CONF_EXTERNAL_PLACEMENT,
    CONF_EXTERNAL_SOURCES,
    CONF_KIND,
    CONF_UNIT_ID,
    DOMAIN,
    KIND_STRING_INVERTER,
    PLACEMENT_BEHIND_METER,
    SECTION_CLUSTER,
)
from custom_components.sungrow_modbus.diagnostics import (
    async_get_config_entry_diagnostics,
)
from custom_components.sungrow_modbus.websocket import async_register
from homeassistant.config_entries import SOURCE_USER
from homeassistant.const import CONF_HOST, CONF_NAME, CONF_PORT, STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import device_registry as dr, entity_registry as er

from .flow_helpers import (
    SERIAL_A as MASTER,
    SERIAL_B as SLAVE,
    open_search,
    patch_house,
    unit_for,
)

CLUSTER = cluster.record(MASTER, [SLAVE], [MASTER, SLAVE])
ALONE = cluster.record(None, [], [MASTER, SLAVE])

#: Protocol addresses, and whether the value is two words, low word first.
FIELDS = {
    "dc": (5016, True),
    "load": (13007, True),
    "ac": (13033, True),
    "daily_pv": (13001, False),
    "total_pv": (13002, True),
    "daily_export": (13044, False),
    "total_export": (13045, True),
    "daily_import": (13035, False),
    "total_import": (13036, True),
    "daily_charge": (13039, False),
    "total_charge": (13040, True),
    "daily_discharge": (13025, False),
    "total_discharge": (13026, True),
}
#: Noon at a house drawing 800 W. The master exports what both make, so its
#: own load and its own lifetime consumption are both negative.
MASTER_READS = {
    "dc": 3000, "load": -1600, "ac": 2900,
    "daily_pv": 100, "total_pv": 10000,
    "daily_export": 120, "total_export": 15000,
    "daily_import": 20, "total_import": 1000,
    "daily_charge": 30, "total_charge": 2000,
    "daily_discharge": 10, "total_discharge": 1800,
}  # fmt: skip
SLAVE_READS = {
    "dc": 2500, "load": 0x7FFFFFFF, "ac": 2400,
    "daily_pv": 90, "total_pv": 9000,
    "daily_export": 0, "total_export": 0,
    "daily_import": 0, "total_import": 0,
    "daily_charge": 0, "total_charge": 0,
    "daily_discharge": 0, "total_discharge": 0,
}  # fmt: skip


def _unit(serial: str, reads: dict[str, int]) -> MockModbusUnit:
    unit = unit_for(serial)
    for name, value in reads.items():
        address, wide = FIELDS[name]
        unit.input[address] = value & 0xFFFF
        if wide:
            unit.input[address + 1] = (value >> 16) & 0xFFFF
    return unit


class House:
    """Two entries, each answered by its own mock inverter."""

    def __init__(self, hass: HomeAssistant) -> None:
        """Build both inverters."""
        self.hass = hass
        self.units = {
            "192.0.2.1": _unit(MASTER, MASTER_READS),
            "192.0.2.2": _unit(SLAVE, SLAVE_READS),
        }

    def _answer(self, hass: HomeAssistant, entry: Any, params: Any, *_: Any) -> Any:
        return self.units[params.host]

    async def add(self, host: str, **options: Any) -> MockConfigEntry:
        """Set one inverter's entry up."""
        serial, unit, title = {
            "192.0.2.1": (MASTER, 1, "Roof"),
            "192.0.2.2": (SLAVE, 2, "Barn"),
        }[host]
        entry = MockConfigEntry(
            domain=DOMAIN,
            data={CONF_HOST: host, CONF_PORT: 502, CONF_UNIT_ID: unit},
            options=options,
            unique_id=serial,
            title=title,
        )
        entry.add_to_hass(self.hass)
        await self.hass.config_entries.async_setup(entry.entry_id)
        await self.hass.async_block_till_done()
        return entry

    async def both(self, **options: Any) -> tuple[MockConfigEntry, MockConfigEntry]:
        """Set both up, the master first: it has to wait for the slave."""
        master = await self.add("192.0.2.1", **{CONF_CLUSTER: CLUSTER, **options})
        slave = await self.add("192.0.2.2", **{CONF_CLUSTER: CLUSTER})
        return master, slave

    def value(self, key: str) -> float:
        """Return a site sensor's reading."""
        state = self.hass.states.get(f"sensor.site_{key}")
        assert state is not None, key
        return float(state.state)


@pytest.fixture
def house(hass: HomeAssistant):
    """Return the two-inverter house, its connections patched."""
    made = House(hass)
    with patch(
        "custom_components.sungrow_modbus.async_get_unit", side_effect=made._answer
    ):
        yield made


# -- the sums ------------------------------------------------------------------


async def test_the_house_is_added_up_from_both_inverters(house: House) -> None:
    await house.both()

    assert house.value("pv_power") == 5500
    assert house.value("ac_output_power") == 5300
    # -1600 W on the master, and the 2400 W it leaves out.
    assert house.value("load_power") == 800
    assert house.value("daily_pv_generation") == pytest.approx(19.0)
    assert house.value("total_pv_generation") == pytest.approx(1900.0)
    assert house.value("inverters_counted") == 2


async def test_consumed_energy_is_one_balance_not_two_clamped_ones(
    house: House,
) -> None:
    """The master's own is clamped to 0; the slave's is its PV."""
    await house.both()

    assert float(house.hass.states.get("sensor.roof_total_consumed_energy").state) == 0
    # (10000 + 9000 + 1800 - 2000 + 1000 - 15000) / 10
    assert house.value("total_consumed_energy") == pytest.approx(480.0)
    assert house.value("daily_consumed_energy") == pytest.approx(7.0)
    # 12.0 of 19.0 kWh left the house.
    assert house.value("self_consumption_of_today") == pytest.approx(36.8, abs=0.1)


async def test_a_missing_inverter_leaves_no_partial_sum(house: House) -> None:
    master, slave = await house.both()
    await house.hass.config_entries.async_unload(slave.entry_id)
    await master.runtime_data.inverter_coordinator.async_refresh()
    for coordinator in master.runtime_data.coordinators.values():
        await coordinator.async_refresh()
    await house.hass.async_block_till_done()

    assert house.hass.states.get("sensor.site_load_power").state == STATE_UNAVAILABLE
    counted = house.hass.states.get("sensor.site_inverters_counted")
    assert (counted.state, counted.attributes["not_reporting"]) == ("1", ["Barn"])


async def test_a_slave_named_as_a_foreign_inverter_is_not_counted_twice(
    house: House,
) -> None:
    """The option is how an owner corrected the load before there was a site."""
    house.hass.states.async_set(
        "sensor.other_make", "100", {"unit_of_measurement": "W"}
    )
    await house.both(
        **{
            CONF_EXTERNAL_SOURCES: [
                "sensor.barn_total_active_power",
                "sensor.other_make",
            ],
            CONF_EXTERNAL_PLACEMENT: PLACEMENT_BEHIND_METER,
        }
    )
    assert house.value("load_power") == 900
    assert house.value("pv_power") == 5600


async def test_only_a_master_has_the_site_and_loses_it_with_the_answer(
    house: House,
) -> None:
    master, slave = await house.both()
    devices = dr.async_get(house.hass)
    identifier = (DOMAIN, f"{MASTER}_site")
    site = devices.async_get_device_by_identifier(identifier, master.entry_id)
    assert site is not None

    cluster.async_apply(house.hass, MASTER, ALONE)
    await house.hass.async_block_till_done()

    assert devices.async_get_device_by_identifier(identifier, master.entry_id) is None
    assert not [
        e
        for e in er.async_get(house.hass).entities.values()
        if "_site_" in e.unique_id and e.platform == DOMAIN
    ]
    assert slave.options[CONF_CLUSTER] == ALONE


async def test_the_ids_are_english_on_a_german_system(house: House) -> None:
    house.hass.config.language = "de"
    await house.both()
    state = house.hass.states.get("sensor.site_pv_power")
    assert state is not None
    assert state.name == "Anlage PV-Leistung"


async def test_removing_an_inverter_takes_it_out_of_the_answer(house: House) -> None:
    master, slave = await house.both()
    await house.hass.config_entries.async_remove(slave.entry_id)
    await house.hass.async_block_till_done()

    assert master.options[CONF_CLUSTER] == cluster.record(None, [], [MASTER])
    assert house.hass.states.get("sensor.site_load_power") is None


async def test_the_serials_in_the_answer_stay_out_of_the_diagnostics(
    house: House,
) -> None:
    master, _slave = await house.both()
    document = await async_get_config_entry_diagnostics(house.hass, master)
    assert SLAVE not in str(document["entry"])


# -- the answer ----------------------------------------------------------------


@pytest.mark.parametrize(
    ("master", "slaves", "expected"),
    [
        (None, [], None),
        (MASTER, [SLAVE], None),
        (None, [SLAVE], "cluster_no_master"),
        (MASTER, [], "cluster_no_slave"),
        (MASTER, [MASTER, SLAVE], "cluster_master_is_slave"),
    ],
)
def test_an_answer_that_is_no_cluster_is_refused(
    master: str | None, slaves: list[str], expected: str | None
) -> None:
    assert cluster.problem(master, slaves) == expected


def test_only_a_measured_slave_is_suggested() -> None:
    assert cluster.suggestion({MASTER: 1, SLAVE: 2}) == (MASTER, [SLAVE])
    # Two dongles: both read as 1, so nothing is known.
    assert cluster.suggestion({MASTER: 1, SLAVE: 1}) == (None, [])
    # Two inverters left beside one slave: either could be the master.
    assert cluster.suggestion({MASTER: 1, SLAVE: 2, "C": 1}) == (None, [])


async def test_a_second_cluster_leaves_the_first_alone(
    hass: HomeAssistant, no_setup: None
) -> None:
    entries = {
        serial: MockConfigEntry(
            domain=DOMAIN,
            unique_id=serial,
            data={},
            options={CONF_CLUSTER: CLUSTER} if serial in {MASTER, SLAVE} else {},
        )
        for serial in (MASTER, SLAVE, "C", "D")
    }
    for entry in entries.values():
        entry.add_to_hass(hass)
    second = cluster.record("C", ["D"], entries)
    cluster.async_apply(hass, "C", second)
    assert entries[MASTER].options[CONF_CLUSTER] == CLUSTER
    assert entries["D"].options[CONF_CLUSTER] == second

    # Taking the first one's slave dissolves the first.
    cluster.async_apply(hass, "C", cluster.record("C", ["D", SLAVE], entries))
    assert cluster.members(entries[MASTER].options[CONF_CLUSTER]) == frozenset()


# -- the dashboard --------------------------------------------------------------


def _registered(hass: HomeAssistant, serial: str, unit: int, **options: Any) -> str:
    entry = MockConfigEntry(
        domain=DOMAIN, unique_id=serial, data={CONF_UNIT_ID: unit}, options=options
    )
    entry.add_to_hass(hass)
    return (
        dr.async_get(hass)
        .async_get_or_create(
            config_entry_id=entry.entry_id, identifiers={(DOMAIN, serial)}
        )
        .id
    )


async def test_the_dashboard_is_told_the_devices(hass: HomeAssistant) -> None:
    """Device ids and no serial; a slave not set up is left out."""
    answer = cluster.record(MASTER, [SLAVE, "later"], [MASTER, SLAVE, "later"])
    master = _registered(hass, MASTER, 1, **{CONF_CLUSTER: answer})
    slave = _registered(hass, SLAVE, 2, **{CONF_CLUSTER: answer})
    assert cluster.devices(hass) == {
        "clusters": [{"master": master, "slaves": [slave], "site": None}],
        "unanswered": False,
    }


async def test_a_pair_never_asked_about_is_said_to_look_like_one(
    hass: HomeAssistant, hass_ws_client: Any
) -> None:
    _registered(hass, MASTER, 1)
    assert cluster.devices(hass)["unanswered"] is False
    _registered(hass, SLAVE, 2)
    async_register(hass)
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "sungrow_modbus/clusters"})
    answer = await client.receive_json()
    assert answer["result"] == {"clusters": [], "unanswered": True}


@pytest.mark.parametrize("unit", [1, 2])
async def test_an_answer_of_neither_is_an_answer(
    hass: HomeAssistant, unit: int
) -> None:
    _registered(hass, MASTER, 1, **{CONF_CLUSTER: ALONE})
    _registered(hass, SLAVE, unit, **{CONF_CLUSTER: ALONE})
    assert cluster.devices(hass) == {"clusters": [], "unanswered": False}


# -- the question --------------------------------------------------------------


def _found(host: str, serial: str, unit: int) -> dict[str, Any]:
    return {
        CONF_HOST: host, CONF_PORT: 502, CONF_UNIT_ID: unit, "serial": serial,
        "model": "SH10RT", "kind": {}, "hostname": None, "direct": True,
        "battery": None, "label": f"SH10RT at {host}",
    }  # fmt: skip


async def _search_and_pick(hass: HomeAssistant, host: str) -> dict:
    async def sweep(self: SungrowConfigFlow) -> None:
        self._found = {
            "192.0.2.1": _found("192.0.2.1", MASTER, 1),
            "192.0.2.2": _found("192.0.2.2", SLAVE, 2),
        }

    with patch.object(SungrowConfigFlow, "_async_sweep_and_identify", sweep):
        result = await open_search(hass)
    return await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_HOST: host}
    )


def _prefilled(result: dict) -> dict[str, Any]:
    return {
        str(key): (key.description or {}).get("suggested_value")
        if str(key) == "master"
        else key.default()
        for key in result["data_schema"].schema
    }


async def _finish(hass: HomeAssistant, result: dict, name: str) -> dict:
    assert result["step_id"] == "name", result
    return await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_NAME: name}
    )


async def test_the_question_is_asked_once_for_both(
    hass: HomeAssistant, no_setup: None
) -> None:
    result = await _search_and_pick(hass, "192.0.2.1")
    assert result["step_id"] == "cluster"
    assert _prefilled(result) == {"master": MASTER, "slaves": [SLAVE]}

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"slaves": [SLAVE]}
    )
    assert result["errors"] == {"base": "cluster_no_master"}
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"master": MASTER, "slaves": [SLAVE]}
    )
    assert result["description_placeholders"]["suggestion"] == "SH10RT master"
    result = await _finish(hass, result, "Roof")
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["result"].options[CONF_CLUSTER] == CLUSTER

    # The other one, from its card: the answer is there already.
    (card,) = (
        f
        for f in hass.config_entries.flow.async_progress_by_handler(DOMAIN)
        if f["context"]["unique_id"] == SLAVE
    )
    result = await hass.config_entries.flow.async_configure(card["flow_id"], {})
    assert result["description_placeholders"]["suggestion"] == "SH10RT slave"
    result = await _finish(hass, result, "Barn")
    assert result["result"].options[CONF_CLUSTER] == CLUSTER


async def test_two_that_stand_alone_are_not_asked_about_again(
    hass: HomeAssistant, no_setup: None
) -> None:
    result = await _search_and_pick(hass, "192.0.2.1")
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"slaves": []}
    )
    result = await _finish(hass, result, "Roof")
    assert result["result"].options[CONF_CLUSTER] == ALONE

    result = await _search_and_pick(hass, "192.0.2.2")
    result = await _finish(hass, result, "Barn")
    assert result["result"].options[CONF_CLUSTER] == ALONE


async def test_two_of_one_model_read_apart_in_the_question(
    hass: HomeAssistant, no_setup: None
) -> None:
    """The model is the same for both, so address and serial are with it."""

    def options(result: dict) -> list[str]:
        schema = result["data_schema"].schema
        return [option["label"] for option in schema["master"].config["options"]]

    result = await _search_and_pick(hass, "192.0.2.1")
    assert options(result) == [
        f"SH10RT · 192.0.2.1 · {MASTER}",
        f"SH10RT · 192.0.2.2 · {SLAVE}",
    ]

    # Set up already: the name its owner gave the device, not the entry's.
    entry = MockConfigEntry(
        domain=DOMAIN, unique_id=MASTER, title="SH10RT", data={CONF_HOST: "192.0.2.1"}
    )
    entry.add_to_hass(hass)
    assert cluster.entry_label(hass, entry) == f"SH10RT · 192.0.2.1 · {MASTER}"
    registry = dr.async_get(hass)
    device = registry.async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, MASTER)},
        name="SH10RT",
    )
    registry.async_update_device(device.id, name_by_user="Roof")
    assert cluster.entry_label(hass, entry) == f"Roof · 192.0.2.1 · {MASTER}"


async def test_an_address_typed_in_is_asked_for_a_name_beside_another(
    hass: HomeAssistant, no_setup: None
) -> None:
    """Two of one model would get `_2` ids, however the second was found."""
    MockConfigEntry(
        domain=DOMAIN,
        unique_id=MASTER,
        title="SH10RT",
        data={CONF_HOST: "192.0.2.1", CONF_PORT: 502, CONF_UNIT_ID: 1},
    ).add_to_hass(hass)
    with patch_house({"192.0.2.2": {2: SLAVE}}):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": SOURCE_USER}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"next_step_id": "manual"}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_HOST: "192.0.2.2", CONF_PORT: 502, CONF_UNIT_ID: 2},
        )
    assert result["step_id"] == "cluster"
    assert _prefilled(result) == {"master": MASTER, "slaves": [SLAVE]}
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"master": MASTER, "slaves": [SLAVE]}
    )
    assert result["step_id"] == "name"
    assert result["description_placeholders"]["suggestion"] == "SH10RT slave"


async def test_an_sg_beside_a_hybrid_is_not_a_cluster(
    hass: HomeAssistant, no_setup: None
) -> None:
    MockConfigEntry(
        domain=DOMAIN, unique_id="SG", data={CONF_KIND: KIND_STRING_INVERTER}
    ).add_to_hass(hass)
    assert cluster.hybrid_entries(hass) == {}


async def test_the_options_page_answers_for_both_entries(house: House) -> None:
    """How a house set up before the question existed gets its site."""
    slave = await house.add("192.0.2.2")
    master = await house.add("192.0.2.1")
    hass = house.hass

    result = await hass.config_entries.options.async_init(master.entry_id)
    schema = result["data_schema"].schema
    section = next(v for k, v in schema.items() if str(k) == SECTION_CLUSTER)
    assert section.options["collapsed"] is False
    shown = {"data_schema": section.schema}
    assert _prefilled(shown) == {"master": MASTER, "slaves": [SLAVE]}

    sections = {
        str(key): value.schema({}) if str(key) != SECTION_CLUSTER else {}
        for key, value in schema.items()
        if hasattr(value, "schema")
    }
    answer = {**sections, SECTION_CLUSTER: {"master": MASTER, "slaves": []}}
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], answer
    )
    assert result["errors"] == {"base": "cluster_no_slave"}
    answer[SECTION_CLUSTER] = {"master": MASTER, "slaves": [SLAVE]}
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], answer
    )
    await hass.async_block_till_done()

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert slave.options[CONF_CLUSTER] == master.options[CONF_CLUSTER] == CLUSTER
    assert house.value("load_power") == 800
