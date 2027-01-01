"""What the dashboard strategy builds for one inverter, a cluster and two alone.

The strategy runs in the browser, so these run it in Node.js on a house made
of the entities its views name; a machine without Node.js skips them. What the
cards draw is checked by eye (`doc/development.md`, *Screenshots for the docs*).
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import subprocess
from typing import Any

import pytest

HERE = Path(__file__).parent
FRONTEND = HERE.parent / "custom_components" / "sungrow_modbus" / "frontend"
NODE = shutil.which("node")


@pytest.fixture(scope="module", autouse=True)
def _module_folder(tmp_path_factory: pytest.TempPathFactory) -> None:
    """Copy the module to where Node.js reads a `.js` file as an ES module."""
    folder = tmp_path_factory.mktemp("frontend")
    shutil.copytree(FRONTEND, folder, dirs_exist_ok=True)
    (folder / "package.json").write_text('{"type": "module"}')
    _FOLDER.append(folder)


_FOLDER: list[Path] = []

# Skipped on a machine without Node.js, never in CI: there a missing Node.js
# fails every test here, so the dashboard cannot go unchecked into a release.
pytestmark = pytest.mark.skipif(
    NODE is None and not os.environ.get("CI"), reason="Node.js is not installed"
)

INVERTER = (
    "sensor.sungrow_inverter_state", "binary_sensor.alarm_reported",
    "sensor.total_dc_power", "sensor.total_active_power", "sensor.load_power",
    "sensor.import_power", "sensor.export_power", "sensor.daily_pv_generation",
    "sensor.daily_consumed_energy", "sensor.total_pv_generation",
    "sensor.total_consumed_energy", "sensor.total_imported_energy",
    "sensor.total_exported_energy", "sensor.mppt1_power",
    "sensor.pv_generation_this_month", "switch.cut_pv_generation",
    "sensor.capability_test_status", "button.diagnosis_stop",
)  # fmt: skip
BATTERY = (
    "sensor.battery_level", "sensor.battery_charging_power",
    "sensor.battery_discharging_power", "number.battery_min_soc",
)  # fmt: skip
SITE = (
    "sensor.site_pv_power", "sensor.site_load_power",
    "sensor.site_daily_pv_generation", "sensor.site_daily_consumed_energy",
    "sensor.site_total_pv_generation", "sensor.site_total_consumed_energy",
    "sensor.site_self_consumption_of_today", "sensor.site_inverters_counted",
)  # fmt: skip
CLUSTER = {"clusters": [{"master": "m", "slaves": ["s"], "site": "site"}]}
WALLBOX = ("sensor.wallbox_charging_status", "sensor.wallbox_charging_power")


def _views(
    devices: dict[str, tuple[str, ...]],
    answer: dict[str, Any] | None = None,
    *,
    unanswered: bool = False,
    admin: bool = True,
    config: dict[str, Any] | None = None,
    registry: dict[str, dict[str, Any]] | None = None,
) -> dict[str, dict[str, Any]]:
    """Build the dashboard of these devices; ids are `<domain>.<device>_<key>`.

    `registry` adds to a device's registry entry, such as what it hangs off.
    """
    entities = {}
    for device, refs in devices.items():
        for ref in refs:
            domain, key = ref.split(".")
            entity_id = f"{domain}.{device}_{key}"
            entities[entity_id] = {
                "entity_id": entity_id,
                "platform": "sungrow_modbus",
                "device_id": device,
                "translation_key": key,
            }
    hass = {
        "entities": entities,
        "devices": {
            device: {"name": f"Name {device}", **(registry or {}).get(device, {})}
            for device in devices
        },
        "states": {},
        "user": {"is_admin": admin},
        "language": "en",
        "locale": {"language": "en"},
        "config": {"components": []},
    }
    answers: dict[str, Any] = {"config/auth/list": []}
    if answer is not None or unanswered:
        answers["sungrow_modbus/clusters"] = {
            "clusters": [],
            "unanswered": unanswered,
            **(answer or {}),
        }
    assert NODE is not None
    done = subprocess.run(
        [NODE, str(HERE / "dashboard_strategy.mjs"), str(_FOLDER[-1])],
        input=json.dumps({"config": config or {}, "hass": hass, "answers": answers}),
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )
    assert done.returncode == 0, done.stderr
    return {view["path"]: view for view in json.loads(done.stdout)["views"]}


def _headings(view: dict[str, Any], style: str = "title") -> list[str]:
    return [
        card["heading"]
        for section in view["sections"]
        for card in section["cards"]
        if card["type"] == "heading" and card["heading_style"] == style
    ]


def _flow(view: dict[str, Any], kind: str = "power") -> dict[str, str]:
    (card,) = (
        card
        for section in view["sections"]
        for card in section["cards"]
        if card.get("kind") == kind
    )
    return card["entities"]


def test_one_inverter_has_one_set_of_plain_views() -> None:
    views = _views({"m": INVERTER + BATTERY}, {"clusters": []})
    assert list(views) == [
        "home", "energy", "history", "battery", "inverter", "controls", "diagnosis",
    ]  # fmt: skip
    assert views["home"]["title"] == "Home"
    assert _flow(views["home"])["home"] == "sensor.m_load_power"
    assert [badge["name"] for badge in views["home"]["badges"]] == ["Inverter", "Alarm"]
    assert not any("tabs" in view or view.get("subview") for view in views.values())


def _tabs(views: dict[str, dict[str, Any]]) -> dict[str, list[str]]:
    """Return the two rows: each top tab's title, and what is below it."""
    return {
        view["title"]: [tab["id"] for tab in view["tabs"]]
        for view in views.values()
        if "tabs" in view
    }


OF_ONE = ["inverter", "energy", "history", "controls", "diagnosis"]
WITH_BATTERY = ["inverter", "energy", "history", "battery", "controls", "diagnosis"]


def test_a_second_battery_has_tiles_of_its_own() -> None:
    """Listed before the first, whose tiles it must not take."""
    pack = ("sensor.battery_pack_level", "sensor.battery_pack_voltage")
    views = _views(
        {"b2": pack, "m": INVERTER, "b1": pack},
        registry={
            "b1": {
                "via_device_id": "m",
                "identifiers": [["sungrow_modbus", "1-battery"]],
            },
            "b2": {
                "via_device_id": "m",
                "identifiers": [["sungrow_modbus", "1-battery_2"]],
            },
        },
    )
    sections = {
        next(c["heading"] for c in section["cards"] if c["type"] == "heading"): (
            json.dumps(section)
        )
        for section in views["battery"]["sections"]
    }
    assert "sensor.b1_battery_pack_voltage" in sections["Now"]
    assert "sensor.b2_" not in sections["Now"]
    further = sections["Further batteries"]
    assert "Battery 2: level" in further
    assert "sensor.b2_battery_pack_voltage" in further
    assert "sensor.b1_" not in further
    assert "Battery 3" not in further


def test_a_cluster_has_the_site_and_each_inverter_as_tabs() -> None:
    views = _views({"s": INVERTER, "m": INVERTER + BATTERY, "site": SITE}, CLUSTER)
    assert _tabs(views) == {
        "Site": ["home", "energy", "diagnosis"],
        "Name m · Master": WITH_BATTERY,
        "Name s · Slave": OF_ONE,
    }
    assert next(iter(views)) == "site"
    home = views["site-home"]
    assert [(b["name"], b["entity"]) for b in home["badges"]] == [
        ("Master", "sensor.m_sungrow_inverter_state"),
        ("Slave", "sensor.s_sungrow_inverter_state"),
        ("Alarm Master", "binary_sensor.m_alarm_reported"),
        ("Alarm Slave", "binary_sensor.s_alarm_reported"),
    ]


#: The Site's own diagnosis, which starts every inverter's (`site_diagnosis.py`).
SITE_DIAGNOSIS = (
    "select.diagnosis_mode", "button.diagnosis_start", "button.diagnosis_stop",
    "sensor.diagnosis_step",
)  # fmt: skip


def test_the_site_s_diagnosis_starts_its_own_and_lists_each_inverter() -> None:
    """Start and Stop are the Site's; each inverter's row opens its own view."""
    views = _views(
        {
            "s": (*INVERTER, "sensor.diagnosis_step"),
            "m": (
                *INVERTER,
                *BATTERY,
                "sensor.diagnosis_step",
                "sensor.diagnosis_finished",
            ),
            "site": SITE + SITE_DIAGNOSIS,
        },
        CLUSTER,
    )
    page = json.dumps(views["site-diagnosis"])
    assert "button.site_diagnosis_start" in page
    assert "button.site_diagnosis_stop" in page
    assert "button.m_diagnosis_stop" not in page
    # Tiles, not rows: a long state squeezes a row's name, the inverter's, out.
    tiles = {
        card["entity"]: (
            card["name"],
            card.get("tap_action", {}).get("navigation_path"),
        )
        for section in views["site-diagnosis"]["sections"]
        for card in section["cards"]
        if card["type"] == "tile"
    }
    master, slave = "/sungrow/device-1#diagnosis", "/sungrow/device-2#diagnosis"
    assert tiles["sensor.m_diagnosis_step"] == ("Now: Master", master)
    assert tiles["sensor.s_diagnosis_step"] == ("Now: Slave", slave)
    assert tiles["sensor.s_capability_test_status"] == ("Result: Slave", slave)
    # The slave has no such sensor here, and borrows nobody's.
    assert tiles["sensor.m_diagnosis_finished"] == ("Last finished: Master", master)
    assert sum(name.startswith("Last") for name, _path in tiles.values()) == 1
    assert "sensor.site_diagnosis_step" in page
    # The text has a row of its own, so that the inverters pair up below it.
    (hint,) = (
        card
        for section in views["site-diagnosis"]["sections"]
        for card in section["cards"]
        if card["type"] == "markdown" and "A tap on an inverter" in card["content"]
    )
    assert hint["grid_options"] == {"columns": "full"}
    # An inverter's own view keeps its own run, and none of the Site's.
    own = json.dumps(views["device-1-diagnosis"])
    assert "site_diagnosis" not in own
    assert "button.m_diagnosis_stop" in own


def test_the_second_row_s_views_are_left_out_of_the_first() -> None:
    """Each tab names a view there is, which is none of Home Assistant's own row."""
    views = _views({"s": INVERTER, "m": INVERTER + BATTERY, "site": SITE}, CLUSTER)
    named = [tab["view"] for view in views.values() for tab in view.get("tabs", [])]
    assert named == [path for path, view in views.items() if "tabs" not in view]
    for view in views.values():
        if "tabs" not in view:
            assert view["subview"] is True
            group, _, tab = view["back_path"].removeprefix("/sungrow/").partition("#")
            assert view["path"] == f"{group}-{tab}"


def test_a_tap_opens_the_tab_of_the_right_inverter() -> None:
    views = _views({"s": INVERTER, "m": INVERTER + BATTERY, "site": SITE}, CLUSTER)
    home = views["site-home"]
    badges = {b["name"]: b["tap_action"]["navigation_path"] for b in home["badges"]}
    assert badges["Master"] == "/sungrow/device-1#inverter"
    assert badges["Slave"] == "/sungrow/device-2#inverter"
    headings = {
        card["heading"]: card["tap_action"]["navigation_path"]
        for section in home["sections"]
        for card in section["cards"]
        if card["type"] == "heading" and "tap_action" in card
    }
    assert headings["Battery"] == "/sungrow/device-1#battery"
    assert headings["Today"] == "/sungrow/site#energy"


def test_an_inverter_s_energy_is_its_own_and_not_the_house_s() -> None:
    """A slave has no meter, and the master's is the Site's."""
    views = _views({"s": INVERTER, "m": INVERTER + BATTERY, "site": SITE}, CLUSTER)
    own = json.dumps(views["device-1-energy"])
    assert "sensor.m_total_pv_generation" in own
    assert "sensor.m_battery_charging_power" in own
    for house in ("imported", "exported", "consumed", "energy-setup-card"):
        assert house not in own
    assert "imported" in json.dumps(views["site-energy"])


def test_unlocking_one_inverter_leaves_the_other_locked() -> None:
    views = _views({"s": INVERTER, "m": INVERTER + BATTERY, "site": SITE}, CLUSTER)
    groups = [
        {
            card["group"]
            for section in views[f"device-{number}-controls"]["sections"]
            for card in section["cards"]
            if card["type"].endswith("lock-card")
        }
        for number in (1, 2)
    ]
    assert all(groups)
    assert not groups[0] & groups[1]


def test_a_cluster_s_charts_split_pv_by_inverter() -> None:
    views = _views({"s": INVERTER, "m": INVERTER + BATTERY, "site": SITE}, CLUSTER)
    charts = [
        card["entities"]
        for path in ("site-home", "site-energy")
        for section in views[path]["sections"]
        for card in section["cards"]
        if card["type"] in {"history-graph", "statistics-graph"}
    ]
    names = [[row["name"] for row in chart] for chart in charts]
    assert names[0][:3] == ["PV Master", "PV Slave", "House"]
    assert ["PV Master", "PV Slave", "House"] in names[1:]
    assert charts[0][0]["color"] != charts[0][1]["color"]
    (setup,) = (
        card
        for section in views["site-energy"]["sections"]
        for card in section["cards"]
        if card["type"].endswith("energy-setup-card")
    )
    assert setup["entities"]["solar"] == "sensor.m_total_pv_generation"
    assert [one["solar"] for one in setup["solar"]] == ["sensor.s_total_pv_generation"]
    assert setup["several"] is False


def test_three_slaves_are_one_site_and_told_apart() -> None:
    slaves = ["s", "t", "u"]
    devices = dict.fromkeys(("m", *slaves), INVERTER) | {"site": SITE}
    views = _views(
        devices, {"clusters": [{"master": "m", "slaves": slaves, "site": "site"}]}
    )
    assert list(_tabs(views)) == [
        "Site", "Name m · Master", "Name s · Slave 1", "Name t · Slave 2",
        "Name u · Slave 3",
    ]  # fmt: skip


def test_a_retrofitted_inverter_goes_by_its_name() -> None:
    """It is nobody's slave, and the one with the meter nobody's master."""
    devices = {"m": INVERTER + BATTERY, "r": INVERTER, "site": SITE}
    answer = {"master": "m", "slaves": [], "independent": ["r"], "site": "site"}
    views = _views(devices, {"clusters": [answer]})
    assert list(_tabs(views)) == ["Site", "Name m", "Name r"]
    (card,) = _site_card(views)
    assert [(one["name"], one["role"]) for one in card["members"]] == [
        ("Name m", None),
        ("Name r", None),
    ]


def test_one_inverter_beside_the_meter_s_clamp_is_a_site() -> None:
    """What the clamp reads is negative while it makes, and drawn as made."""
    clamp = "sensor.m_meter_channel_2_total_active_power"
    answer = {"master": "m", "slaves": [], "site": "site", "channel_2": clamp}
    devices = {"m": INVERTER + BATTERY, "site": SITE}
    views = _views(devices, {"clusters": [answer]})
    assert list(_tabs(views)) == ["Site", "Name m"]
    (card,) = _site_card(views)
    assert card["others"] == [
        {
            "name": "Meter channel 2",
            "entities": {"solar": clamp, "output": clamp},
            "negated": True,
        }
    ]
    # Nothing beside it: the inverter's own views, as before there was a Site.
    alone = _views(devices, {"clusters": [answer | {"channel_2": None}]})
    assert not _site_card(alone)


def _site_card(
    views: dict[str, dict[str, Any]], kind: str = "power"
) -> list[dict[str, Any]]:
    return [
        card
        for view in views.values()
        for section in view.get("sections", [])
        for card in section["cards"]
        if card["type"] == "custom:sungrow-modbus-site-card" and card["kind"] == kind
    ]


def test_the_site_s_flow_has_every_inverter() -> None:
    other = {"name": "Fronius", "power": "sensor.f", "device": None}
    answer = CLUSTER["clusters"][0] | {
        "others": [
            other | {"daily_energy": "sensor.fd"},
            {
                "name": "SG",
                "power": "sensor.g",
                "daily_energy": None,
                "device": "g",
            },
        ]
    }
    devices = {"m": INVERTER + BATTERY, "s": INVERTER, "site": SITE}
    views = _views(devices, {"clusters": [answer]})
    (card,) = _site_card(views)
    assert card["entities"] == {
        "home": "sensor.site_site_load_power",
        "import": "sensor.m_import_power",
        "export": "sensor.m_export_power",
    }
    # The battery is on the inverter it is wired to, and on no other.
    slave = {
        "solar": "sensor.s_total_dc_power",
        "output": "sensor.s_total_active_power",
    }
    assert card["members"] == [
        {
            "name": "Name m",
            "role": "Master",
            "device_id": "m",
            "entities": {
                "solar": "sensor.m_total_dc_power",
                "output": "sensor.m_total_active_power",
                "charge": "sensor.m_battery_charging_power",
                "discharge": "sensor.m_battery_discharging_power",
                "level": "sensor.m_battery_level",
            },
        },
        {"name": "Name s", "role": "Slave", "device_id": "s", "entities": slave},
    ]
    assert card["others"] == [
        {
            "name": "Fronius",
            "entities": {"solar": "sensor.f", "output": "sensor.f"},
        },
        {
            "name": "SG",
            "device_id": "g",
            "entities": {"solar": "sensor.g", "output": "sensor.g"},
        },
    ]
    # The day's has kWh, and no sensor of an inverter's that is not one.
    (day,) = _site_card(views, "energy")
    assert day["entities"] == {"home": "sensor.site_site_daily_consumed_energy"}
    assert day["members"][1]["entities"] == {"solar": "sensor.s_daily_pv_generation"}
    assert [one["entities"] for one in day["others"]] == [{"solar": "sensor.fd"}, {}]


def test_an_inverter_on_its_own_has_the_flow_of_one() -> None:
    views = _views({"m": INVERTER}, {"clusters": []})
    assert _site_card(views) == []
    assert _flow(views["home"])["solar"] == "sensor.m_total_dc_power"


def test_a_slave_s_battery_is_the_house_s() -> None:
    views = _views({"s": INVERTER + BATTERY, "m": INVERTER, "site": SITE}, CLUSTER)
    tabs = _tabs(views)
    assert "battery" in tabs["Name s · Slave"]
    assert "battery" not in tabs["Name m · Master"]
    assert "sensor.s_battery_level" in json.dumps(views["site-home"])
    assert "/sungrow/device-2#battery" in json.dumps(views["site-home"])


def test_a_wallbox_entry_has_a_tab_beside_the_site() -> None:
    views = _views(
        {"s": INVERTER, "m": INVERTER + BATTERY, "site": SITE, "w": WALLBOX}, CLUSTER
    )
    assert _tabs(views)["Name w"] == ["wallbox", "diagnosis"]
    (card,) = _site_card(views)
    assert card["entities"]["car"] == "sensor.w_wallbox_charging_power"
    assert "/sungrow/device-3#wallbox" in json.dumps(views["site-home"])


def test_inverters_that_stand_alone_have_a_tab_each() -> None:
    views = _views({"a": INVERTER, "b": INVERTER}, {"clusters": []})
    assert _tabs(views) == {
        "Name a": ["home", "energy", "history", "inverter", "controls", "diagnosis"],
        "Name b": ["home", "energy", "history", "inverter", "controls", "diagnosis"],
    }
    assert _flow(views["device-2-home"])["home"] == "sensor.b_load_power"


def test_a_third_inverter_stands_beside_the_cluster() -> None:
    views = _views({"s": INVERTER, "m": INVERTER, "site": SITE, "x": INVERTER}, CLUSTER)
    assert list(_tabs(views)) == [
        "Site", "Name m · Master", "Name s · Slave", "Name x",
    ]  # fmt: skip
    assert "home" in _tabs(views)["Name x"]


def test_a_pinned_device_shows_that_inverter_alone() -> None:
    views = _views(
        {"s": INVERTER, "m": INVERTER, "site": SITE},
        CLUSTER,
        config={"device_id": "s"},
    )
    assert _flow(views["home"])["solar"] == "sensor.s_total_dc_power"
    assert _headings(views["inverter"])[0] == "State"


@pytest.mark.parametrize(("admin", "asked"), [(True, True), (False, False)])
def test_an_unanswered_pair_is_pointed_to_the_question(
    admin: bool, asked: bool
) -> None:
    """Told to who can answer it, and only there."""
    views = _views({"a": INVERTER, "b": INVERTER}, unanswered=True, admin=admin)
    first = next(view for view in views.values() if "sections" in view)
    notes = [c for c in first["sections"][0]["cards"] if c["type"] == "markdown"]
    assert bool(notes) is asked


def test_a_server_without_the_command_shows_each_alone() -> None:
    """An update before its restart: the new module, the old integration."""
    views = _views({"s": INVERTER, "m": INVERTER})
    assert list(_tabs(views)) == ["Name m", "Name s"]


#: An iHomeManager's entry: its own family, its keys prefixed `ihm_`.
MANAGER = (
    "sensor.ihm_grid_active_power", "sensor.ihm_load_active_power",
    "sensor.ihm_grid_import_energy", "sensor.ihm_grid_export_energy",
    "sensor.ihm_battery_level", "sensor.capability_test_status",
    "button.diagnosis_stop",
)  # fmt: skip


def test_an_energy_manager_beside_one_inverter_has_a_view_of_its_own() -> None:
    views = _views({"m": INVERTER + BATTERY, "h": MANAGER}, {"clusters": []})
    assert "manager" in views
    assert "sensor.h_ihm_grid_active_power" in json.dumps(views["manager"])
    # Its diagnosis is beside the inverter's, as a wallbox's is.
    assert "diagnosis-2" not in views
    assert any("Name h" in heading for heading in _headings(views["diagnosis"]))
    flow = _flow(views["home"])
    assert flow["import"] == "sensor.m_import_power"
    assert flow["manager_grid"] == "sensor.h_ihm_grid_active_power"
    assert flow["manager_home"] == "sensor.h_ihm_load_active_power"
    day = _flow(views["home"], "energy")
    assert day["manager_import"] == "sensor.h_ihm_grid_import_energy"


def test_an_energy_manager_beside_a_cluster_has_a_tab_beside_the_site() -> None:
    views = _views(
        {"s": INVERTER, "m": INVERTER + BATTERY, "site": SITE, "h": MANAGER}, CLUSTER
    )
    assert _tabs(views)["Name h"] == ["manager", "diagnosis"]
    (card,) = _site_card(views)
    assert card["entities"]["manager_grid"] == "sensor.h_ihm_grid_active_power"


def test_without_an_energy_manager_the_flow_has_none() -> None:
    views = _views({"m": INVERTER + BATTERY}, {"clusters": []})
    assert "manager" not in views
    assert "manager_grid" not in _flow(views["home"])


#: A microinverter's entry: its own family, its keys prefixed `micro_`.
MICRO = (
    "sensor.micro_active_power", "sensor.micro_total_yield",
    "sensor.micro_mppt1_power", "sensor.micro_power_limit",
    "button.diagnosis_stop",
)  # fmt: skip


def test_a_microinverter_alone_has_its_view_and_its_diagnosis() -> None:
    views = _views({"a": MICRO}, {"clusters": []})
    assert set(views) == {"micro", "diagnosis"}
    assert "sensor.a_micro_active_power" in json.dumps(views["micro"])
    # What its model does not have leaves no row behind.
    assert "mppt4" not in json.dumps(views["micro"])


def test_two_microinverters_beside_one_inverter_have_a_view_each() -> None:
    views = _views({"m": INVERTER + BATTERY, "a": MICRO, "b": MICRO}, {"clusters": []})
    assert {"micro-1", "micro-2"} <= set(views)
    assert views["micro-1"]["title"] == "Microinverter · Name a"
    assert _flow(views["home"])["solar"] == "sensor.m_total_dc_power"
    headings = _headings(views["diagnosis"])
    assert any("Name a" in heading for heading in headings)
    assert any("Name b" in heading for heading in headings)


def test_a_microinverter_beside_a_cluster_has_a_tab_beside_the_site() -> None:
    views = _views(
        {"s": INVERTER, "m": INVERTER + BATTERY, "site": SITE, "a": MICRO}, CLUSTER
    )
    assert _tabs(views)["Name a"] == ["micro", "diagnosis"]


def _stand_in(
    entities: dict[str, str],
    states: dict[str, str],
    kind: str,
    *,
    module: str = "shared.js",
    name: str = "standIn",
) -> Any:
    """Run a frontend function (`standIn` of `shared.js`) on entities and states."""
    assert NODE is not None
    script = (
        "globalThis.HTMLElement = class {};"
        f"const {{ {name} }} = await import('{(_FOLDER[-1] / module).as_uri()}');"
        "const [e, states, kind] = JSON.parse(process.argv[1]);"
        "const hass = { states: Object.fromEntries(Object.entries(states)"
        ".map(([id, state]) => [id, { state }])) };"
        f"console.log(JSON.stringify({name}(e, hass, kind) ?? null));"
    )
    given = json.dumps([entities, states, kind])
    done = subprocess.run(
        [NODE, "--input-type=module", "-e", script, given],
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


POWER = {
    "home": "sensor.load", "import": "sensor.import", "export": "sensor.export",
    "manager_grid": "sensor.ihm_grid", "manager_home": "sensor.ihm_load",
}  # fmt: skip
UNMEASURED = {"sensor.import": "unavailable", "sensor.export": "unavailable"}


def test_the_manager_s_grid_stands_in_where_the_inverter_s_is_unavailable() -> None:
    shown = _stand_in(POWER, UNMEASURED, "power")
    assert shown["grid"] == "sensor.ihm_grid"
    assert shown["home"] == "sensor.ihm_load"
    assert "import" not in shown
    assert "export" not in shown


def test_a_measured_grid_keeps_the_inverter_s() -> None:
    measured = {"sensor.import": "0", "sensor.export": "1200"}
    assert _stand_in(POWER, measured, "power") == POWER


def test_the_day_s_flow_takes_the_manager_s_counters() -> None:
    day = {
        "home": "sensor.consumed", "import": "sensor.import", "export": "sensor.export",
        "manager_import": "sensor.ihm_in", "manager_export": "sensor.ihm_out",
    }  # fmt: skip
    shown = _stand_in(day, UNMEASURED, "energy")
    assert (shown["import"], shown["export"]) == ("sensor.ihm_in", "sensor.ihm_out")
    assert "home" not in shown


def test_without_a_manager_an_unavailable_grid_stays_as_it_is() -> None:
    alone = {k: v for k, v in POWER.items() if not k.startswith("manager_")}
    assert _stand_in(alone, UNMEASURED, "power") == alone


SETUP = {
    "import": "sensor.total_in", "export": "sensor.total_out",
    "grid_power": "sensor.meter", "manager_import": "sensor.ihm_in",
    "manager_export": "sensor.ihm_out", "manager_grid_power": "sensor.ihm_grid",
}  # fmt: skip


def _managed(states: dict[str, str]) -> Any:
    return _stand_in(SETUP, states, "", module="energy-setup.js", name="managedGrid")


def test_the_energy_suggestions_take_the_manager_s_grid_where_unmeasured() -> None:
    shown = _managed({"sensor.meter": "unavailable"})
    assert (shown["import"], shown["export"], shown["grid_power"]) == (
        "sensor.ihm_in",
        "sensor.ihm_out",
        "sensor.ihm_grid",
    )


def test_a_measured_meter_keeps_the_inverter_s_suggestions() -> None:
    assert _managed({"sensor.meter": "-320"}) == SETUP


MODES = (
    "select.ems_mode", "select.battery_forced_charge_discharge",
    "number.battery_forced_charge_discharge_power",
    "number.battery_max_discharge_power", "number.export_power_limit",
    "switch.export_power_limit_mode",
)  # fmt: skip


def _modes(view: dict[str, Any]) -> dict[str, Any] | None:
    """Return the config of a view's modes card, which the lock card wraps."""
    locks = [
        card["card"]["cards"]
        for section in view["sections"]
        for card in section["cards"]
        if card["type"] == "custom:sungrow-modbus-lock-card"
    ]
    cards = [card for cards in locks for card in cards]
    return next(
        (c for c in cards if c["type"] == "custom:sungrow-modbus-modes-card"), None
    )


def test_the_modes_are_the_first_of_the_controls_and_locked() -> None:
    view = _views({"m": (*INVERTER, *BATTERY, *MODES)})["controls"]
    assert _headings(view)[0] == "Modes"
    card = _modes(view)
    assert card is not None
    assert card["device_id"] == "m"
    assert card["entities"]["feed_in_limit"] == "number.m_export_power_limit"
    assert card["several"] is False


def test_each_inverter_of_a_cluster_has_modes_of_its_own() -> None:
    """One without a feed-in limit, as at a cluster, still has the battery's."""
    battery = tuple(ref for ref in MODES if "export" not in ref)
    views = _views(
        {"m": (*INVERTER, *BATTERY, *battery), "s": INVERTER, "site": SITE}, CLUSTER
    )
    cards = [card for path, v in views.items() if "sections" in v
             if (card := _modes(v))]  # fmt: skip
    assert [card["device_id"] for card in cards] == ["m"]
    assert cards[0]["several"] is True
    assert "feed_in_limit" not in cards[0]["entities"]


def test_an_inverter_that_takes_no_mode_has_no_modes() -> None:
    assert "Modes" not in _headings(_views({"m": (*INVERTER, *BATTERY)})["controls"])


def _in_node(script: str, module: str = "modes.js") -> Any:
    """Run a script that imports a module as `m`, and return what it prints."""
    assert NODE is not None
    done = subprocess.run(
        [NODE, "--input-type=module", "-e",
         "globalThis.HTMLElement = class {};"
         f"const m = await import('file://{_FOLDER[-1]}/{module}');" + script],
        capture_output=True, text=True, check=False, timeout=60,
    )  # fmt: skip
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def test_every_text_of_the_dashboard_is_in_both_languages() -> None:
    """`say` has no fallback: a key one language lacks breaks the card."""
    got = _in_node(
        "console.log(JSON.stringify(Object.fromEntries(Object.entries(m.TEXT)"
        ".map(([lang, texts]) => [lang, Object.keys(texts).sort()]))));",
        "shared.js",
    )
    assert got["de"] == got["en"]


def test_numbers_follow_the_profile_s_number_format() -> None:
    """Not its language's: an English profile may ask for decimal commas."""
    got = _in_node(
        "const f = (format, language) => m.formatNumber("
        "{ locale: { number_format: format, language } }, 1234.5);"
        "console.log(JSON.stringify([f('decimal_comma', 'en'), f('none', 'en'),"
        " f('language', 'de')]));",
        "shared.js",
    )
    assert got == ["1.234,5", "1234.5", "1.234,5"]


def test_a_time_is_shown_in_the_server_s_zone_where_the_profile_asks() -> None:
    got = _in_node(
        "const hass = (zone) => ({ locale: { language: 'de', time_zone: zone },"
        " config: { time_zone: 'Asia/Tokyo' } });"
        "const at = '2027-01-01T00:00:00Z';"
        "console.log(JSON.stringify([m.formatWhen(hass('server'), at,"
        " { timeStyle: 'short' }), m.formatWhen(hass('server'), null, {})]));",
        "shared.js",
    )
    assert got == ["09:00", ""]


def test_a_refusal_is_shown_in_the_reader_s_language() -> None:
    """As a websocket command sends one: its key, domain and placeholders.

    `errorText` looks the key up among the integration's exceptions in the
    reader's language; an error without a key keeps its message.
    """
    german = json.loads((FRONTEND.parent / "translations" / "de.json").read_text())
    got = _in_node(
        f"const texts = {json.dumps(german['exceptions'])};"
        "const localize = (path, values) => {"
        " let said = texts[path.split('.')[3]]?.message ?? '';"
        " for (const [k, v] of Object.entries(values ?? {}))"
        " said = said.replace(`{${k}}`, v);"
        " return said; };"
        "const hass = { locale: { language: 'de' },"
        " loadBackendTranslation: async () => localize };"
        "const refusal = (key, placeholders = null) => ({ code: 'not_allowed',"
        " message: key, translation_domain: 'sungrow_modbus',"
        " translation_key: key, translation_placeholders: placeholders });"
        "console.log(JSON.stringify(["
        " await m.errorText(hass, refusal('interactive_step_running')),"
        " await m.errorText(hass,"
        " refusal('setting_not_valid', { setting: 'reporter' })),"
        " await m.errorText(hass, { code: 'not_found', message: 'plain' })]));",
        "shared.js",
    )
    assert got == [
        german["exceptions"]["interactive_step_running"]["message"],
        "Das ist kein Wert für reporter.",
        "plain",
    ]


def test_a_mode_is_offered_only_where_its_entities_are() -> None:
    battery = {"ems_mode": "a", "command": "b", "power": "c", "discharge_limit": "d"}
    feed_in = {"feed_in_limit": "e", "feed_in_switch": "f"}
    got = _in_node(
        f"console.log(JSON.stringify([{json.dumps(battery)}, {json.dumps(feed_in)}]"
        ".map((e) => m.modesFor(e).map((one) => one.id))));"
    )
    assert got == [
        ["self_consumption", "hold_battery", "charge_battery", "discharge_battery"],
        ["no_feed_in", "maximum_feed_in"],
    ]


def test_a_script_names_only_the_entities_that_were_renamed() -> None:
    """A named one would not follow when the owner switches the entity ids."""
    entities = {
        "ems_mode": "select.cellar",
        "command": "select.battery_forced_charge_discharge",
        "power": "number.sh10rt_battery_forced_charge_discharge_power",
        "discharge_limit": "number.battery_max_discharge_power_2",
    }
    got = _in_node(
        "console.log(JSON.stringify(m.scriptConfig("
        "m.MODES.find((one) => one.id === 'charge_battery'), 'dev',"
        f"{json.dumps(entities)}, 'Charge')));"
    )
    assert got["use_blueprint"] == {
        "path": "sungrow_modbus/battery_mode.yaml",
        "input": {
            "inverter": "dev",
            "mode": "charge",
            "power": 2000,
            "duration": {"hours": 1, "minutes": 0, "seconds": 0},
            "ems_mode_entity": "select.cellar",
        },
    }


def test_the_diagnosis_offers_the_interactive_diagnosis_beside_start() -> None:
    # The card asks the server which steps the device has, and shows nothing
    # where its kind has none; the layout puts it in every Start group.
    diagnosis = (
        "sensor.diagnosis_step", "button.diagnosis_start", "select.diagnosis_mode",
    )  # fmt: skip
    views = _views({"sg": INVERTER + diagnosis})

    def within(card: dict[str, Any]) -> list[dict[str, Any]]:
        inner = [*card.get("cards", []), *([card["card"]] if "card" in card else [])]
        return [card, *(found for one in inner for found in within(one))]

    cards = [
        card
        for section in views["diagnosis"]["sections"]
        for top in section["cards"]
        for card in within(top)
        if card["type"] == "custom:sungrow-modbus-interactive-card"
    ]
    assert [card["device_id"] for card in cards] == ["sg"]
