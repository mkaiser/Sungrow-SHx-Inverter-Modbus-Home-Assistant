"""What the dashboard strategy builds for one inverter, a cluster and two alone.

The strategy runs in the browser, so these run it in Node.js on a house made
of the entities its views name; a machine without Node.js skips them. What the
cards draw is checked by eye (`doc/development.md`, *Screenshots for the docs*).
"""

from __future__ import annotations

import json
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

pytestmark = pytest.mark.skipif(NODE is None, reason="Node.js is not installed")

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
) -> dict[str, dict[str, Any]]:
    """Build the dashboard of these devices; ids are `<domain>.<device>_<key>`."""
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
        "devices": {device: {"name": f"Name {device}"} for device in devices},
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
    assert "Inverters" not in _headings(views["home"])


def test_a_cluster_is_one_house() -> None:
    """One set of tabs: the site's figures, the master's grid and battery."""
    views = _views({"s": INVERTER, "m": INVERTER + BATTERY, "site": SITE}, CLUSTER)
    assert list(views) == [
        "home", "energy", "history", "battery", "inverter", "controls", "diagnosis",
    ]  # fmt: skip
    home = views["home"]
    assert home["title"] == "Home"
    flow = _flow(home)
    assert flow["solar"] == "sensor.site_site_pv_power"
    assert flow["home"] == "sensor.site_site_load_power"
    assert flow["import"] == "sensor.m_import_power"
    assert flow["charge"] == "sensor.m_battery_charging_power"
    assert _flow(home, "energy")["home"] == "sensor.site_site_daily_consumed_energy"
    assert [(b["name"], b["entity"]) for b in home["badges"]] == [
        ("Master", "sensor.m_sungrow_inverter_state"),
        ("Slave", "sensor.s_sungrow_inverter_state"),
        ("Alarm Master", "binary_sensor.m_alarm_reported"),
        ("Alarm Slave", "binary_sensor.s_alarm_reported"),
    ]
    assert "Inverters" in _headings(home)
    assert _headings(home, "subtitle") == ["Master", "Slave"]


def test_a_cluster_s_charts_split_pv_by_inverter() -> None:
    views = _views({"s": INVERTER, "m": INVERTER + BATTERY, "site": SITE}, CLUSTER)
    charts = [
        card["entities"]
        for path in ("home", "energy")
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
        for section in views["energy"]["sections"]
        for card in section["cards"]
        if card["type"].endswith("energy-setup-card")
    )
    assert setup["entities"]["solar"] == "sensor.m_total_pv_generation"
    assert [one["solar"] for one in setup["solar"]] == ["sensor.s_total_pv_generation"]
    assert setup["several"] is False


def test_a_cluster_s_other_views_have_a_part_for_each() -> None:
    views = _views({"s": INVERTER, "m": INVERTER + BATTERY, "site": SITE}, CLUSTER)
    assert _headings(views["inverter"]) == ["Master", "Slave"]
    assert views["inverter"]["max_columns"] == 2
    assert all(h.endswith("· Master") for h in _headings(views["battery"]))
    assert {h.split(" · ")[1] for h in _headings(views["controls"])} == {
        "Master", "Slave",
    }  # fmt: skip
    # Unlocking one inverter's controls leaves the other's locked.
    groups = [
        card["group"]
        for section in views["controls"]["sections"]
        for card in section["cards"]
        if card["type"].endswith("lock-card")
    ]
    assert groups[0] == "controls-1"
    assert groups[-1] == "controls-2"
    assert {h.split(" · ")[1] for h in _headings(views["diagnosis"])} == {
        "Master", "Slave",
    }  # fmt: skip


def test_three_slaves_are_one_house_and_told_apart() -> None:
    slaves = ["s", "t", "u"]
    devices = dict.fromkeys(("m", *slaves), INVERTER) | {"site": SITE}
    views = _views(
        devices, {"clusters": [{"master": "m", "slaves": slaves, "site": "site"}]}
    )
    assert list(views) == list(
        _views({"m": INVERTER, "s": INVERTER, "site": SITE}, CLUSTER)
    )
    shown = {heading for view in views.values() for heading in _headings(view)}
    assert {"Master", "Slave 1", "Slave 2", "Slave 3"} <= shown


def _site_card(views: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        card
        for section in views["home"]["sections"]
        for card in section["cards"]
        if card["type"] == "custom:sungrow-modbus-site-card"
    ]


def test_home_draws_how_the_site_is_wired() -> None:
    other = {"name": "Fronius", "power": "sensor.f", "device": None}
    answer = CLUSTER["clusters"][0] | {
        "others": [
            other | {"own_meter": False},
            {"name": "SG", "power": "sensor.g", "device": "g", "own_meter": True},
        ]
    }
    devices = {"m": INVERTER + BATTERY, "s": INVERTER, "site": SITE}
    (card,) = _site_card(_views(devices, {"clusters": [answer]}))
    assert card["home"] == "sensor.site_site_load_power"
    assert (card["import"], card["export"]) == (
        "sensor.m_import_power",
        "sensor.m_export_power",
    )
    # The battery is on the inverter it is wired to, and on no other.
    assert card["members"] == [
        {
            "name": "Name m",
            "device_id": "m",
            "power": "sensor.m_total_active_power",
            "level": "sensor.m_battery_level",
        },
        {"name": "Name s", "device_id": "s", "power": "sensor.s_total_active_power"},
    ]
    assert card["others"] == [
        {"name": "Fronius", "power": "sensor.f", "own_meter": False},
        {"name": "SG", "power": "sensor.g", "device_id": "g", "own_meter": True},
    ]


def test_an_inverter_on_its_own_has_no_wiring_to_draw() -> None:
    assert _site_card(_views({"m": INVERTER}, {"clusters": []})) == []


def test_a_slave_s_battery_is_the_house_s() -> None:
    views = _views({"s": INVERTER + BATTERY, "m": INVERTER, "site": SITE}, CLUSTER)
    assert _flow(views["home"])["level"] == "sensor.s_battery_level"
    assert all(h.endswith("· Slave") for h in _headings(views["battery"]))


def test_a_wallbox_entry_is_a_cluster_s_guest() -> None:
    views = _views(
        {"s": INVERTER, "m": INVERTER + BATTERY, "site": SITE, "w": WALLBOX}, CLUSTER
    )
    assert "wallbox" in views
    assert "home-1" not in views
    assert _flow(views["home"])["car"] == "sensor.w_wallbox_charging_power"


def test_inverters_that_stand_alone_keep_their_tabs_named() -> None:
    views = _views({"a": INVERTER, "b": INVERTER}, {"clusters": []})
    assert views["home-1"]["title"] == "Home · Name a"
    assert views["home-2"]["title"] == "Home · Name b"
    assert views["home-2"]["show_icon_and_title"] is True


def test_a_third_inverter_stands_beside_the_cluster() -> None:
    views = _views({"s": INVERTER, "m": INVERTER, "site": SITE, "x": INVERTER}, CLUSTER)
    assert [views[p]["title"] for p in ("home-1", "home-2")] == [
        "Home · Name m", "Home · Name x",
    ]  # fmt: skip
    assert "home-3" not in views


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
    first = next(iter(views.values()))
    notes = [c for c in first["sections"][0]["cards"] if c["type"] == "markdown"]
    assert bool(notes) is asked


def test_a_server_without_the_command_shows_each_alone() -> None:
    """An update before its restart: the new module, the old integration."""
    views = _views({"s": INVERTER, "m": INVERTER})
    assert {"home-1", "home-2"} <= set(views)
