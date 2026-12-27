"""The InfluxDB helper prints artefacts; it must never do anything else.

Home Assistant's recorder follows a renamed entity and nothing outside it
does, so this script exists to hand InfluxDB and Grafana users the text they
need. Its value is entirely in being correct and inert: a wrong object id
produces a regex matching nothing, and a `sed` that is not anchored rewrites
the wrong series.
"""

from __future__ import annotations

import json
from pathlib import Path
import shlex
import subprocess
import sys

import pytest

sys.path.insert(0, "scripts/helpers")

from influx_migration import (
    Pair,
    flux,
    grafana,
    influxql,
    pairs,
    pairs_from_download,
    reversed_pairs,
)

ROWS = pairs("SH10RT")


def test_every_entity_is_covered() -> None:
    """Everything the migration claims, the controls included."""
    from custom_components.sungrow_modbus.migration import DESCRIPTIONS

    expected = {
        (domain, d.key)
        for domain, d in DESCRIPTIONS
        if d.legacy_name and not getattr(d, "legacy_only", False)
    }
    assert {(pair.domain, pair.why) for pair in ROWS} == expected
    assert ("select", "ems_mode") in expected


def test_an_entity_the_new_ids_do_not_have_gets_no_pair() -> None:
    """A copy to an id nothing will ever write is a series nobody reads."""
    from influx_migration import replaced

    gone = dict(replaced())
    assert gone["sensor.backup_mode_raw"] == "switch.backup_mode"
    assert "backup_mode_raw" not in {pair.old for pair in ROWS}
    assert all(gone.values())


def test_it_maps_object_ids_not_entity_ids() -> None:
    """The InfluxDB integration tags points with the object id.

    Emitting `sensor.total_dc_power` would produce a filter matching nothing,
    and the mistake is invisible until somebody's dashboard stays empty.
    """
    for pair in ROWS:
        assert "." not in pair.old
        assert "." not in pair.new


def test_the_modern_id_carries_the_device_prefix() -> None:
    lookup = {pair.why: (pair.old, pair.new) for pair in ROWS}
    assert lookup["total_dc_power"] == ("total_dc_power", "sh10rt_total_pv_input_power")


def test_a_device_in_an_area_gets_the_area_in_front() -> None:
    """Home Assistant puts the area before the device name in a new id."""
    lookup = {pair.why: pair.new for pair in pairs("SH10RT", area="Garage")}
    assert lookup["total_dc_power"] == "garage_sh10rt_total_pv_input_power"


def test_no_two_entities_map_to_the_same_id() -> None:
    # A collision either way would silently merge two series.
    assert len({(pair.domain, pair.old) for pair in ROWS}) == len(ROWS)
    assert len({(pair.domain, pair.new) for pair in ROWS}) == len(ROWS)


def test_the_grafana_regex_matches_both_names_and_nothing_else() -> None:
    import re

    text = grafana(ROWS)
    line = next(x for x in text.splitlines() if x.startswith("/^(total_dc_power|"))
    pattern = re.compile(line.split("    #")[0].strip().strip("/"))
    assert pattern.fullmatch("total_dc_power")
    assert pattern.fullmatch("sh10rt_total_pv_input_power")
    # Anchored, so it must not swallow a longer id that merely contains it.
    assert not pattern.fullmatch("total_dc_power_2")


def test_the_sed_commands_are_anchored_on_the_tag() -> None:
    """An unanchored rewrite would catch any id this one is a prefix of."""
    text = influxql(ROWS, database="homeassistant")
    for line in text.splitlines():
        if line.startswith("sed "):
            assert "(,domain=" in line
            assert ",entity_id=" in line
            assert "\\([, ]\\)/" in line, line


def test_the_sed_commands_rewrite_the_tag_wherever_it_sits(tmp_path: Path) -> None:
    """Rewrite `entity_id` whether a comma or a space ends it.

    Line protocol sorts tags by key: with Home Assistant's own tags only,
    `entity_id` is the last one and a space ends it.
    """
    text = influxql(ROWS, database="homeassistant")
    command = next(
        line.split("    #")[0]
        for line in text.splitlines()
        if line.startswith("sed ") and "entity_id=total_dc_power\\" in line
    )
    export = tmp_path / "ha-export.lp"
    export.write_text(
        "W,domain=sensor,entity_id=total_dc_power value=1 1\n"
        "W,domain=sensor,editable=no,entity_id=total_dc_power,source=ha value=2 2\n"
        "W,domain=sensor,entity_id=total_dc_power_2 value=3 3\n"
        "W,domain=switch,entity_id=total_dc_power value=4 4\n"
    )
    subprocess.run(
        [*shlex.split(command.replace("/tmp/ha-export.lp", str(export)))],
        check=True,
    )
    assert export.read_text() == (
        "W,domain=sensor,entity_id=sh10rt_total_pv_input_power value=1 1\n"
        "W,domain=sensor,editable=no,entity_id=sh10rt_total_pv_input_power,source=ha"
        " value=2 2\n"
        "W,domain=sensor,entity_id=total_dc_power_2 value=3 3\n"
        "W,domain=switch,entity_id=total_dc_power value=4 4\n"
    )


def test_the_destructive_steps_are_present_but_commented_out() -> None:
    """Nobody has ever regretted keeping the old series a week longer."""
    recipe = influxql(ROWS, database="homeassistant")
    assert "# DROP DATABASE homeassistant" in recipe
    assert "\nDROP DATABASE" not in recipe

    queries = flux(ROWS, bucket="homeassistant")
    assert "deleting the old series is deliberately not written out" in queries.lower()
    # A copy, not a move: `to()` writes the new tag and leaves the old series.
    assert queries.count("|> to(bucket:") == len(ROWS)


@pytest.mark.parametrize("reverse", [False, True])
def test_both_directions_are_offered(reverse: bool) -> None:
    """The migration is reversible, so its helper has to be too."""
    text = grafana(reversed_pairs(ROWS) if reverse else ROWS)
    source = "sh10rt_total_pv_input_power" if reverse else "total_dc_power"
    target = "total_dc_power" if reverse else "sh10rt_total_pv_input_power"
    assert f"/^({source}|{target})$/" in text


def test_two_domains_that_share_an_id_go_their_own_ways() -> None:
    """The YAML's export limit is a sensor, a number and a switch on one id.

    The sensor has no pair: the number shows the value in the new ids.
    """
    news = {p.domain: p.new for p in ROWS if p.old == "export_power_limit"}
    assert set(news) == {"number", "switch"}
    assert news["switch"] != news["number"]
    queries = flux(ROWS, bucket="homeassistant")
    assert (
        'r["domain"] == "switch" and r["entity_id"] == "export_power_limit"' in queries
    )


def _download(path: Path, *steps: dict[str, str]) -> Path:
    changes = [
        {"old": old, "new": new, "why": "switch", "at": str(at)}
        for at, step in enumerate(steps)
        for old, new in step.items()
    ]
    path.write_text(json.dumps({"data": {"id_changes": changes}}))
    return path


def test_every_id_an_entity_had_leads_to_its_last_one(tmp_path: Path) -> None:
    """Switched to modern ids, renamed by its owner, one entity dropped."""
    path = _download(
        tmp_path / "download.json",
        {"sensor.z_old": "sensor.middle", "sensor.gone": "sensor.gone_new"},
        {"sensor.middle": "sensor.a_last", "sensor.gone_new": ""},
    )
    assert pairs_from_download(path) == [
        Pair("switch", "sensor", "middle", "a_last", "1"),
        Pair("switch", "sensor", "z_old", "a_last", "1"),
    ]


def test_a_switch_and_its_way_back_leave_the_first_id(tmp_path: Path) -> None:
    path = _download(
        tmp_path / "download.json",
        {"sensor.old": "sensor.new"},
        {"sensor.new": "sensor.old"},
    )
    assert pairs_from_download(path) == [Pair("switch", "sensor", "new", "old", "1")]


def test_an_id_another_entity_took_over_is_refused(tmp_path: Path) -> None:
    path = _download(
        tmp_path / "download.json", {"sensor.a": "sensor.b", "sensor.b": "sensor.c"}
    )
    with pytest.raises(SystemExit, match=r"sensor\.a -> sensor\.b"):
        pairs_from_download(path)
