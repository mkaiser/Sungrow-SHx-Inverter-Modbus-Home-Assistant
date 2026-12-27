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
    CONF_CLUSTER_ASKED,
    CONF_ENTITY_IDS,
    CONF_EXTERNAL_SOURCES,
    CONF_KIND,
    CONF_LEGACY_SLOT,
    CONF_OTHERS,
    CONF_UNIT_ID,
    DOMAIN,
    ENTITY_IDS_MIGRATE,
    ENTITY_IDS_NEW,
    KIND_SITE,
    KIND_STRING_INVERTER,
    SECTION_CLUSTER,
    SECTION_EXTERNAL,
)
from custom_components.sungrow_modbus.diagnostics import (
    async_get_config_entry_diagnostics,
)
from custom_components.sungrow_modbus.services import _async_entry_for
from custom_components.sungrow_modbus.site import Site
from custom_components.sungrow_modbus.websocket import async_register
from homeassistant.config_entries import SOURCE_USER
from homeassistant.const import CONF_HOST, CONF_NAME, CONF_PORT, STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant, State
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import (
    device_registry as dr,
    entity_registry as er,
    issue_registry as ir,
)
from sungrow_modbus import Capability

from .flow_helpers import (
    SERIAL_A as MASTER,
    SERIAL_B as SLAVE,
    open_search,
    patch_house,
    unit_for,
)

#: A third and a fourth inverter, for a house with that many.
MORE_SLAVES = ("INVENTED-03", "INVENTED-04")

CLUSTER = cluster.record(MASTER, [SLAVE], [MASTER, SLAVE])
ALONE = cluster.record(None, [], [MASTER, SLAVE])
#: What an inverter that stands alone remembers of the question.
ASKED = {CONF_CLUSTER_ASKED: [MASTER, SLAVE]}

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


def site_entry(answer: cluster.Record = CLUSTER) -> MockConfigEntry:
    """Return a Site's entry, not added yet."""
    return MockConfigEntry(
        domain=DOMAIN,
        data={CONF_KIND: KIND_SITE},
        options={CONF_CLUSTER: answer},
        title="Site",
    )


class House:
    """Two entries, each answered by its own mock inverter, and their Site."""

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
            "192.0.2.3": (MORE_SLAVES[0], 3, "Shed"),
            "192.0.2.4": (MORE_SLAVES[1], 4, "Garage"),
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

    async def site(self, answer: cluster.Record = CLUSTER) -> MockConfigEntry:
        """Set the Site's entry up."""
        entry = site_entry(answer)
        entry.add_to_hass(self.hass)
        await self.hass.config_entries.async_setup(entry.entry_id)
        await self.hass.async_block_till_done()
        return entry

    async def both(
        self, **options: Any
    ) -> tuple[MockConfigEntry, MockConfigEntry, MockConfigEntry]:
        """Set all three up, the Site first: it has to wait for the others."""
        site = await self.site()
        master = await self.add("192.0.2.1", **options)
        slave = await self.add("192.0.2.2")
        return master, slave, site

    def state(self, key: str) -> State | None:
        """Return a Site sensor's state."""
        return self.hass.states.get(f"sensor.site_{key}")

    def value(self, key: str) -> float:
        """Return a site sensor's reading."""
        state = self.state(key)
        assert state is not None, key
        return float(state.state)


@pytest.fixture
def house(hass: HomeAssistant):
    """Return the two-inverter house, its connections patched."""
    made = House(hass)
    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit",
        side_effect=made._answer,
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


def test_no_site_energy_goes_into_the_statistics() -> None:
    """A sum over whoever the Site names now steps when that set changes.

    Home Assistant books every step of a total as energy, so the lifetime
    totals carry no state class either; the members' counters have it.
    """
    from custom_components.sungrow_modbus.site_descriptions import SITE_SENSORS
    from homeassistant.components.sensor import SensorDeviceClass

    energies = [d for d in SITE_SENSORS if d.device_class is SensorDeviceClass.ENERGY]
    assert {d.key for d in energies} >= {
        "site_total_pv_generation",
        "site_total_consumed_energy",
    }
    assert [d.key for d in energies if d.state_class is not None] == []


@pytest.mark.parametrize("more", [1, 2])
async def test_three_or_four_inverters_add_up_the_same_way(
    house: House, more: int
) -> None:
    """Every slave's output is in the house's load, not only the first one's."""
    serials = [SLAVE, *MORE_SLAVES[:more]]
    hosts = [f"192.0.2.{number}" for number in range(3, 3 + more)]
    for host, serial in zip(hosts, serials[1:], strict=True):
        house.units[host] = _unit(serial, SLAVE_READS)
    # The grid meter sees the same house: what they add is exported as well.
    house.units["192.0.2.1"] = _unit(
        MASTER, {**MASTER_READS, "load": -1600 - 2400 * more}
    )

    await house.site(cluster.record(MASTER, serials, [MASTER, *serials]))
    entries = [await house.add(host) for host in ("192.0.2.1", "192.0.2.2", *hosts)]

    assert house.value("pv_power") == 5500 + 2500 * more
    assert house.value("load_power") == 800
    assert house.value("inverters_counted") == 2 + more

    # The last one counts as much as the first: no partial sum without it.
    await house.hass.config_entries.async_unload(entries[-1].entry_id)
    await house.hass.async_block_till_done()
    assert house.state("load_power").state == STATE_UNAVAILABLE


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


@pytest.mark.parametrize(
    "order",
    [
        ("site", "192.0.2.1", "192.0.2.2"),
        ("192.0.2.2", "site", "192.0.2.1"),
        ("192.0.2.1", "192.0.2.2", "site"),
    ],
)
async def test_the_order_the_entries_load_in_does_not_matter(
    house: House, order: tuple[str, ...]
) -> None:
    for one in order:
        await (house.site() if one == "site" else house.add(one))
    assert house.value("load_power") == 800
    assert house.value("total_consumed_energy") == pytest.approx(480.0)
    assert house.value("inverters_counted") == 2


async def test_a_missing_inverter_leaves_no_partial_sum(house: House) -> None:
    _master, slave, _site = await house.both()
    await house.hass.config_entries.async_unload(slave.entry_id)
    await house.hass.async_block_till_done()

    assert house.state("load_power").state == STATE_UNAVAILABLE
    counted = house.state("inverters_counted")
    assert (counted.state, counted.attributes["not_reporting"]) == ("1", ["Barn"])


@pytest.mark.parametrize("which", [0, 1])
async def test_an_inverter_that_reloads_is_counted_again(
    house: House, which: int
) -> None:
    """The sums follow the new coordinators, not the ones that went."""
    entries = await house.both()
    await house.hass.config_entries.async_reload(entries[which].entry_id)
    await house.hass.async_block_till_done()
    assert house.value("load_power") == 800

    house.units["192.0.2.1"].input[FIELDS["load"][0]] = -1500 & 0xFFFF
    for coordinator in entries[0].runtime_data.coordinators.values():
        await coordinator.async_refresh()
    await house.hass.async_block_till_done()
    assert house.value("load_power") == 900


# -- an inverter that is neither master nor slave --------------------------------


def _foreign(hass: HomeAssistant, entity_id: str, value: str, unit: str) -> str:
    hass.states.async_set(entity_id, value, {"unit_of_measurement": unit})
    return entity_id


def _other_inverter(hass: HomeAssistant) -> dict[str, str]:
    """Return the Site's record of one, whose sensors are there to read."""
    return {
        "name": "Fronius",
        "power": _foreign(hass, "sensor.other_power", "0.1", "kW"),
        "daily_energy": _foreign(hass, "sensor.other_day", "2000", "Wh"),
        "total_energy": _foreign(hass, "sensor.other_total", "1", "MWh"),
    }


async def _name_others(
    house: House, site: MockConfigEntry, *others: dict[str, str]
) -> None:
    house.hass.config_entries.async_update_entry(
        site, options={**site.options, CONF_OTHERS: list(others)}
    )
    await house.hass.async_block_till_done()


async def test_an_inverter_outside_the_cluster_is_added(house: House) -> None:
    _master, _slave, site = await house.both()
    await _name_others(house, site, _other_inverter(house.hass))

    assert house.value("pv_power") == 5600
    assert house.value("daily_pv_generation") == pytest.approx(21.0)
    assert house.value("total_pv_generation") == pytest.approx(2900.0)
    # 800 W, 7.0 and 480.0 kWh without it; 12.0 of 21.0 kWh left the house.
    assert house.value("load_power") == 900
    assert house.value("daily_consumed_energy") == pytest.approx(9.0)
    assert house.value("total_consumed_energy") == pytest.approx(1480.0)
    assert house.value("self_consumption_of_today") == pytest.approx(42.9, abs=0.1)


async def test_one_without_kwh_is_left_out_of_those_sums_only(house: House) -> None:
    _master, _slave, site = await house.both()
    garage = {
        "name": "Garage",
        "power": _foreign(house.hass, "sensor.garage", "300", "W"),
    }
    await _name_others(house, site, _other_inverter(house.hass), garage)

    assert house.value("pv_power") == 5900
    assert house.value("load_power") == 1200
    assert house.value("daily_pv_generation") == pytest.approx(21.0)
    (told,) = cluster.devices(house.hass)["clusters"]
    assert told["others"] == [
        {
            "name": "Fronius",
            "power": "sensor.other_power",
            "daily_energy": "sensor.other_day",
            "device": None,
        },
        {
            "name": "Garage",
            "power": "sensor.garage",
            "daily_energy": None,
            "device": None,
        },
    ]


async def test_a_silent_sensor_is_named_and_stops_only_its_own_sums(
    house: House,
) -> None:
    _master, _slave, site = await house.both()
    other = _other_inverter(house.hass)
    house.hass.states.async_set("sensor.other_day", STATE_UNAVAILABLE)
    await _name_others(house, site, other)

    assert house.state("daily_consumed_energy").state == STATE_UNAVAILABLE
    assert house.value("load_power") == 900
    counted = house.state("inverters_counted")
    assert counted.state == "2"
    assert counted.attributes["not_reporting"] == ["sensor.other_day"]


async def test_what_the_master_said_of_it_moves_to_the_site_and_back(
    house: House,
) -> None:
    """One place to say it, and the owner types nothing twice.

    A slave named there, which is how an owner corrected the load before
    there was a Site, is in the sums already and not counted again.
    """
    hass = house.hass
    said = {
        CONF_EXTERNAL_SOURCES: [
            "sensor.barn_total_active_power",
            _foreign(hass, "sensor.other_power", "100", "W"),
        ],
    }
    master, _slave, site = await house.both(**said)
    assert not set(said) & set(master.options)
    assert site.options[CONF_OTHERS][1] == {
        "name": "other power",
        "power": "sensor.other_power",
    }
    assert house.value("load_power") == 900
    assert house.value("pv_power") == 5600
    (told,) = cluster.devices(hass)["clusters"]
    assert [one["power"] for one in told["others"]] == ["sensor.other_power"]

    # The master's page no longer asks, the Site's does.
    page = await hass.config_entries.options.async_init(master.entry_id)
    assert SECTION_EXTERNAL not in page["data_schema"].schema
    hass.config_entries.options.async_abort(page["flow_id"])

    await hass.config_entries.async_remove(site.entry_id)
    await hass.async_block_till_done()
    assert {k: master.options[k] for k in said} == said


async def test_the_site_s_page_keeps_the_inverters_it_is_given(house: House) -> None:
    _master, _slave, site = await house.both()
    hass = house.hass
    others = [_other_inverter(hass)]
    result = await hass.config_entries.options.async_init(site.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {"master": MASTER, "slaves": [SLAVE], CONF_OTHERS: others},
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert site.options == {CONF_CLUSTER: CLUSTER, CONF_OTHERS: others}

    # The cluster answered again elsewhere leaves them alone.
    cluster.async_store(hass, CLUSTER)
    assert site.options == {CONF_CLUSTER: CLUSTER, CONF_OTHERS: others}


# -- the Site's entry -----------------------------------------------------------


def _site_issue(hass: HomeAssistant, site: MockConfigEntry) -> ir.IssueEntry | None:
    return ir.async_get(hass).async_get_issue(DOMAIN, cluster.missing_issue_id(site))


async def test_the_site_is_beside_the_inverters_and_polls_nothing(
    house: House,
) -> None:
    master, slave, site = await house.both()
    devices = dr.async_get(house.hass)
    (device,) = dr.async_entries_for_config_entry(devices, site.entry_id)
    assert device.via_device_id is None
    assert device.entry_type is dr.DeviceEntryType.SERVICE
    assert not hasattr(site, "runtime_data")
    entities = er.async_get(house.hass)
    for inverter in (master, slave):
        assert not [
            one.entity_id
            for one in er.async_entries_for_config_entry(entities, inverter.entry_id)
            if one.entity_id.startswith("sensor.site_")
        ]


async def test_another_master_keeps_the_sensors(house: House) -> None:
    """By the entry's id: the owner named the wrong one, or rewired the meter."""
    _master, _slave, site = await house.both()
    before = {
        one.entity_id: one.unique_id
        for one in er.async_entries_for_config_entry(
            er.async_get(house.hass), site.entry_id
        )
    }
    result = await house.hass.config_entries.options.async_init(site.entry_id)
    assert result["step_id"] == "site"
    result = await house.hass.config_entries.options.async_configure(
        result["flow_id"], {"master": SLAVE, "slaves": []}
    )
    assert result["errors"] == {"base": "cluster_no_slave"}
    result = await house.hass.config_entries.options.async_configure(
        result["flow_id"], {"master": SLAVE, "slaves": [MASTER]}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await house.hass.async_block_till_done()

    assert house.value("pv_power") == 5500
    assert before == {
        one.entity_id: one.unique_id
        for one in er.async_entries_for_config_entry(
            er.async_get(house.hass), site.entry_id
        )
    }


async def test_deleting_the_site_ends_it_and_nobody_is_asked_again(
    house: House,
) -> None:
    master, slave, site = await house.both()
    await house.hass.config_entries.async_remove(site.entry_id)
    await house.hass.async_block_till_done()

    assert house.state("load_power") is None
    assert cluster.known_answer(house.hass, SLAVE) == ALONE
    assert master.options == slave.options == ASKED
    assert cluster.devices(house.hass) == {"clusters": [], "unanswered": False}


@pytest.mark.parametrize(
    ("which", "named"), [(0, f"Master {MASTER}"), (1, f"Slave {SLAVE}")]
)
async def test_a_removed_inverter_is_named_and_counted_again_when_it_returns(
    house: House, which: int, named: str
) -> None:
    entries = await house.both()
    hass, site = house.hass, entries[2]
    assert _site_issue(hass, site) is None

    await hass.config_entries.async_remove(entries[which].entry_id)
    await hass.async_block_till_done()
    issue = _site_issue(hass, site)
    assert issue is not None
    assert issue.translation_placeholders == {"title": "Site", "missing": named}
    assert house.state("load_power").state == STATE_UNAVAILABLE

    await house.add(("192.0.2.1", "192.0.2.2")[which])
    assert _site_issue(hass, site) is None
    assert house.value("load_power") == 800


async def test_an_inverter_offline_is_no_missing_one(house: House) -> None:
    _master, slave, site = await house.both()
    await house.hass.config_entries.async_unload(slave.entry_id)
    await house.hass.async_block_till_done()
    assert _site_issue(house.hass, site) is None


async def test_a_site_with_no_inverter_left_goes_with_the_last(house: House) -> None:
    master, slave, site = await house.both()
    for entry in (master, slave):
        await house.hass.config_entries.async_remove(entry.entry_id)
        await house.hass.async_block_till_done()
    assert cluster.site_entries(house.hass) == []
    assert _site_issue(house.hass, site) is None


async def test_a_site_has_no_connection_to_change(house: House) -> None:
    site = await house.site()
    result = await site.start_reconfigure_flow(house.hass)
    assert (result["type"], result["reason"]) == (FlowResultType.ABORT, "site_entry")


async def test_an_action_on_a_site_says_to_pick_an_inverter(house: House) -> None:
    _master, _slave, site = await house.both()
    (device,) = dr.async_entries_for_config_entry(
        dr.async_get(house.hass), site.entry_id
    )
    with pytest.raises(ServiceValidationError) as refused:
        _async_entry_for(house.hass, device.id)
    assert refused.value.translation_key == "not_on_site"


@pytest.mark.parametrize(
    ("action", "mode"),
    [("run_capability_test", "extended"), ("run_diagnosis", "read_only")],
)
async def test_the_diagnosis_actions_start_all_on_a_site(
    house: House, action: str, mode: str
) -> None:
    """As the Site's own *Start all*, in the mode the action names."""
    _master, _slave, site = await house.both()
    (device,) = dr.async_entries_for_config_entry(
        dr.async_get(house.hass), site.entry_id
    )
    with patch(
        "custom_components.sungrow_modbus.site_diagnosis.SiteDiagnosis.async_start"
    ) as start:
        await house.hass.services.async_call(
            DOMAIN, action, {"device_id": device.id}, blocking=True
        )
    (call,) = start.await_args_list
    assert call.args[1] == mode


async def test_forced_startup_is_never_a_site_s(house: House) -> None:
    _master, _slave, site = await house.both()
    (device,) = dr.async_entries_for_config_entry(
        dr.async_get(house.hass), site.entry_id
    )
    with pytest.raises(ServiceValidationError) as refused:
        await house.hass.services.async_call(
            DOMAIN,
            "run_capability_test",
            {"device_id": device.id, "forced_startup": True},
            blocking=True,
        )
    assert refused.value.translation_key == "forced_startup_hybrid_only"


async def test_a_battery_behind_either_inverter_is_shown(house: House) -> None:
    """The master's capability alone would leave a slave's pack out."""
    await house.both()
    assert house.state("battery_power") is not None
    site = Site(house.hass, cluster.site_entries(house.hass)[0])
    entries = cluster.hybrid_entries(house.hass)
    runtime = entries[MASTER].runtime_data
    runtime.capabilities = runtime.capabilities - {Capability.BATTERY}
    assert site.can_have(("battery_power",), Capability.BATTERY)
    runtime = entries[SLAVE].runtime_data
    runtime.capabilities = runtime.capabilities - {Capability.BATTERY}
    assert not site.can_have(("battery_power",), Capability.BATTERY)


async def test_the_ids_are_english_on_a_german_system(house: House) -> None:
    house.hass.config.language = "de"
    await house.both()
    state = house.hass.states.get("sensor.site_pv_power")
    assert state is not None
    assert state.name == "Anlage PV-Leistung"


async def test_an_inverter_that_stood_alone_is_asked_about_again(
    hass: HomeAssistant, no_setup: None
) -> None:
    entries = {
        serial: MockConfigEntry(domain=DOMAIN, unique_id=serial, options=ASKED)
        for serial in (MASTER, SLAVE)
    }
    for entry in entries.values():
        entry.add_to_hass(hass)
    await hass.config_entries.async_remove(entries[SLAVE].entry_id)
    assert cluster.known_answer(hass, SLAVE) is None
    assert cluster.known_answer(hass, MASTER) is not None


async def test_the_serials_in_the_answer_stay_out_of_the_diagnostics(
    house: House,
) -> None:
    master, _slave, site = await house.both()
    house.hass.config_entries.async_update_entry(master, options=ASKED)
    document = await async_get_config_entry_diagnostics(house.hass, master)
    assert SLAVE not in str(document["entry"])

    document = await async_get_config_entry_diagnostics(house.hass, site)
    assert MASTER not in str(document)
    assert SLAVE not in str(document)
    assert document["readings"]["site_load_power"] == 800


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


@pytest.mark.parametrize(
    ("master", "slaves", "alone", "elsewhere", "expected"),
    [
        (MASTER, [], [SLAVE], False, None),
        (MASTER, [], [], True, None),
        (None, [], [SLAVE], False, "cluster_no_master"),
        (MASTER, [], [MASTER], False, "cluster_master_is_slave"),
        (MASTER, [SLAVE], [SLAVE], False, "cluster_master_is_slave"),
    ],
)
def test_a_site_needs_the_meter_s_inverter_and_one_generator_more(
    master: str | None,
    slaves: list[str],
    alone: list[str],
    elsewhere: bool,
    expected: str | None,
) -> None:
    assert cluster.problem(master, slaves, alone, elsewhere=elsewhere) == expected


def test_only_a_master_and_its_slaves_are_a_cluster() -> None:
    """The capability test's hold goes by this, and not by who is on the Site."""
    answer = cluster.record(MASTER, [SLAVE], [], ["C"])
    assert cluster.members(answer) == {MASTER, SLAVE, "C"}
    assert cluster.cluster_members(answer) == {MASTER, SLAVE}
    assert not cluster.cluster_members(cluster.record(MASTER, [], [], [SLAVE]))


def test_only_a_measured_slave_is_suggested() -> None:
    assert cluster.suggestion({MASTER: 1, SLAVE: 2}) == (MASTER, [SLAVE])
    # Two dongles: both read as 1, so nothing is known.
    assert cluster.suggestion({MASTER: 1, SLAVE: 1}) == (None, [])
    # Two inverters left beside one slave: either could be the master.
    assert cluster.suggestion({MASTER: 1, SLAVE: 2, "C": 1}) == (None, [])


async def test_a_second_cluster_leaves_the_first_alone(
    hass: HomeAssistant, no_setup: None
) -> None:
    serials = (MASTER, SLAVE, "C", "D")
    for serial in serials:
        MockConfigEntry(domain=DOMAIN, unique_id=serial).add_to_hass(hass)

    def sites() -> list[frozenset[str]]:
        return [
            cluster.members(one.options[CONF_CLUSTER])
            for one in cluster.site_entries(hass)
        ]

    for answer in (CLUSTER, cluster.record("C", ["D"], serials)):
        cluster.async_store(hass, answer)
        await hass.async_block_till_done()
    assert sites() == [{MASTER, SLAVE}, {"C", "D"}]

    # Taking the first one's slave ends the first, and changes the second.
    (_first, second) = cluster.site_entries(hass)
    cluster.async_store(hass, cluster.record("C", ["D", SLAVE], serials))
    await hass.async_block_till_done()
    assert sites() == [{"C", "D", SLAVE}]
    assert cluster.site_entries(hass) == [second]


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
    master = _registered(hass, MASTER, 1)
    slave = _registered(hass, SLAVE, 2)
    entry = site_entry(answer)
    entry.add_to_hass(hass)
    site = dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id, identifiers={cluster.site_identifier(entry)}
    )
    assert cluster.devices(hass) == {
        "clusters": [
            {
                "master": master,
                "slaves": [slave],
                "independent": [],
                "site": site.id,
                "channel_2": None,
                "others": [],
            }
        ],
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
    _registered(hass, MASTER, 1, **ASKED)
    _registered(hass, SLAVE, unit, **ASKED)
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
    assert _prefilled(result) == {
        "master": MASTER,
        "slaves": [SLAVE],
        "independent": [],
    }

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
    assert result["result"].options == {}
    await hass.async_block_till_done()
    (site,) = cluster.site_entries(hass)
    assert (site.title, site.options) == ("Site", {CONF_CLUSTER: CLUSTER})

    # The other one, from its card: the answer is there already.
    (card,) = (
        f
        for f in hass.config_entries.flow.async_progress_by_handler(DOMAIN)
        if f["context"]["unique_id"] == SLAVE
    )
    result = await hass.config_entries.flow.async_configure(card["flow_id"], {})
    assert result["description_placeholders"]["suggestion"] == "SH10RT slave"
    result = await _finish(hass, result, "Barn")
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert cluster.site_entries(hass) == [site]


async def test_two_that_stand_alone_are_not_asked_about_again(
    hass: HomeAssistant, no_setup: None
) -> None:
    result = await _search_and_pick(hass, "192.0.2.1")
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"slaves": []}
    )
    result = await _finish(hass, result, "Roof")
    assert result["result"].options == ASKED

    result = await _search_and_pick(hass, "192.0.2.2")
    result = await _finish(hass, result, "Barn")
    assert result["result"].options == ASKED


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
    assert _prefilled(result) == {
        "master": MASTER,
        "slaves": [SLAVE],
        "independent": [],
    }
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"master": MASTER, "slaves": [SLAVE]}
    )
    assert result["step_id"] == "name"
    assert result["description_placeholders"]["suggestion"] == "SH10RT slave"


async def test_a_third_inverter_joins_the_site_there_is(
    hass: HomeAssistant, no_setup: None
) -> None:
    """Asked once more, with everybody filled in, and no second Site."""
    third = MORE_SLAVES[0]
    _registered(hass, MASTER, 1)
    MockConfigEntry(
        domain=DOMAIN,
        unique_id=SLAVE,
        title="SH10RT slave",
        data={CONF_HOST: "192.0.2.2", CONF_PORT: 502, CONF_UNIT_ID: 2},
    ).add_to_hass(hass)
    site = site_entry()
    site.add_to_hass(hass)

    with patch_house({"192.0.2.3": {3: third}}):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": SOURCE_USER}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"next_step_id": "manual"}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_HOST: "192.0.2.3", CONF_PORT: 502, CONF_UNIT_ID: 3},
        )
    assert result["step_id"] == "cluster"
    everybody = {
        "master": MASTER,
        "slaves": sorted([SLAVE, third]),
        "independent": [],
    }
    assert _prefilled(result) == everybody
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], everybody
    )
    # Not the name the other slave has: its ids would all end in `_2`.
    assert result["description_placeholders"]["suggestion"] == "SH10RT slave 2"
    result = await _finish(hass, result, "Shed")
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert cluster.site_entries(hass) == [site]
    assert site.options[CONF_CLUSTER]["slaves"] == everybody["slaves"]


async def test_an_sg_beside_a_hybrid_is_not_a_cluster(
    hass: HomeAssistant, no_setup: None
) -> None:
    MockConfigEntry(
        domain=DOMAIN, unique_id="SG", data={CONF_KIND: KIND_STRING_INVERTER}
    ).add_to_hass(hass)
    assert cluster.hybrid_entries(hass) == {}


async def test_the_options_page_answers_for_both_entries(house: House) -> None:
    """How a house set up before the question existed gets its site."""
    await house.add("192.0.2.2")
    master = await house.add("192.0.2.1")
    hass = house.hass

    async def page() -> tuple[dict, dict[str, Any]]:
        result = await hass.config_entries.options.async_init(master.entry_id)
        return result, {str(k): v for k, v in result["data_schema"].schema.items()}

    result, schema = await page()
    section = schema[SECTION_CLUSTER]
    assert section.options["collapsed"] is False
    shown = {"data_schema": section.schema}
    assert _prefilled(shown) == {
        "master": MASTER,
        "slaves": [SLAVE],
        "independent": [],
    }

    sections = {
        key: value.schema({}) if key != SECTION_CLUSTER else {}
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
    (site,) = cluster.site_entries(hass)
    assert site.options == {CONF_CLUSTER: CLUSTER}
    assert house.value("load_power") == 800

    # From here on the Site has the answer, and this page does not ask.
    _result, schema = await page()
    assert SECTION_CLUSTER not in schema


# -- the rest of setup, with two inverters ----------------------------------------


def _old_package(hass: HomeAssistant) -> None:
    er.async_get(hass).async_get_or_create(
        "sensor",
        "modbus",
        "sg_total_pv_generation",
        suggested_object_id="total_pv_generation",
    )


async def _to_ids(hass: HomeAssistant, host: str, name: str) -> dict:
    """Answer up to the question about the YAML package's ids."""
    result = await _search_and_pick(hass, host)
    if result["step_id"] == "cluster":
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"master": MASTER, "slaves": [SLAVE]}
        )
    return await _finish(hass, result, name)


async def test_the_old_ids_are_offered_to_the_master_and_not_to_its_slave(
    hass: HomeAssistant, no_setup: None
) -> None:
    """One inverter's history, and both were offered it (98 ids, twice)."""
    _old_package(hass)
    result = await _to_ids(hass, "192.0.2.1", "Roof")
    assert result["step_id"] == "entity_ids"
    shown = result["description_placeholders"]
    # The name just chosen, not a model's.
    assert shown["new_example"] == "sensor.roof_total_pv_input_power"
    assert result["errors"] == {CONF_ENTITY_IDS: "ids_whose"}
    assert result["data_schema"]({}) == {CONF_ENTITY_IDS: ENTITY_IDS_NEW}
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_ENTITY_IDS: ENTITY_IDS_MIGRATE}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY

    result = await _to_ids(hass, "192.0.2.2", "Barn")
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_ENTITY_IDS] == ENTITY_IDS_NEW
    assert result["data"][CONF_LEGACY_SLOT] is None


async def test_the_last_page_says_which_inverter_still_waits(
    hass: HomeAssistant, no_setup: None
) -> None:
    result = await _to_ids(hass, "192.0.2.1", "Roof")
    assert result["description"] == "waiting"
    assert result["description_placeholders"]["names"] == "SH10RT (192.0.2.2)"

    (card,) = (
        one
        for one in hass.config_entries.flow.async_progress_by_handler(DOMAIN)
        if one["context"]["unique_id"] == SLAVE
    )
    result = await hass.config_entries.flow.async_configure(card["flow_id"], {})
    result = await _finish(hass, result, "Barn")
    assert result["description"] == "default"
