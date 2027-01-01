"""The InfluxDB copier copies, only before the cut-off, and only with --write.

A copy that runs past the new series' first point overwrites points the new
series already holds; one that drops the `domain` tag mixes two entities that
share an object id; one that writes an integer field as a float is refused by
InfluxDB for the rest of the shard. Each is invisible until somebody's
history is wrong, so each is held here against a small in-memory InfluxDB 1.x
that understands just the statements the copier sends. Synthetic values only.
"""

from __future__ import annotations

from datetime import timedelta
import io
import json
from pathlib import Path
import re
import sys
from typing import Any
import urllib.parse
import urllib.request

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "helpers"))

from influx_copy import (
    V1,
    V2,
    Pair,
    Plan,
    delete_statements,
    iso,
    line,
    load_plans,
    pairs_from_download,
    save_plans,
    split_series_key,
)

S = 1_000_000_000  # one second in nanoseconds
DAY = 86_400 * S


class FakeInflux:
    """InfluxDB 1.x, in memory: the statements `V1` sends, and /write."""

    def __init__(self) -> None:
        """Start empty."""
        #: (measurement, tags, fields, ns)
        self.points: list[tuple[str, dict[str, str], dict[str, Any], int]] = []
        self.kinds = {
            "W": {"value": "float", "friendly_name_str": "string"},
            "state": {"state": "string"},
            "V": {"value": "float"},
            "A": {"value": "float"},
        }
        self.writes = 0
        self.day_queries: list[tuple[str, str]] = []

    def add(
        self,
        measurement: str,
        entity: str,
        ns: int,
        domain: str = "sensor",
        **fields: Any,
    ) -> None:
        """Store one point."""
        self.points.append(
            (measurement, {"domain": domain, "entity_id": entity}, fields, ns)
        )

    # -- the HTTP side -------------------------------------------------------

    def __call__(self, request: urllib.request.Request) -> io.BytesIO:
        """Answer one HTTP request."""
        url = urllib.parse.urlparse(request.full_url)
        params = dict(urllib.parse.parse_qsl(url.query))
        if url.path == "/write":
            self.writes += 1
            for text in request.data.decode().splitlines():
                self.points.append(self.parse_line(text))
            return io.BytesIO(b"")
        return io.BytesIO(json.dumps({"results": [self.run(params["q"])]}).encode())

    @staticmethod
    def parse_line(text: str) -> tuple[str, dict[str, str], dict[str, Any], int]:
        """Parse one line of line protocol."""
        key, fields_text, ns = re.match(
            r"^((?:[^ \\]|\\.)+) (.+) (\d+)$", text
        ).groups()
        measurement, tags = split_series_key(key)
        fields: dict[str, Any] = {}
        for name, value in re.findall(
            r'([^=,]+)=("(?:[^"\\]|\\.)*"|[^,]+)', fields_text
        ):
            if value.startswith('"'):
                fields[name] = json.loads(value)
            elif value.endswith("i"):
                fields[name] = int(value[:-1])
            else:
                fields[name] = float(value)
        return measurement, tags, fields, int(ns)

    def select(
        self, where: str, measurement: str | None = None
    ) -> list[tuple[str, dict[str, str], dict[str, Any], int]]:
        """Return one entity's points that match a WHERE."""
        entity = re.search(r"\"entity_id\" = '([^']*)'", where).group(1)
        domain = re.search(r"\"domain\" = '([^']*)'", where).group(1)
        rows = [
            p
            for p in self.points
            if p[1]["entity_id"] == entity and p[1]["domain"] == domain
        ]
        if measurement is not None:
            rows = [p for p in rows if p[0] == measurement]
        if m := re.search(r"time >= (\d+)", where):
            rows = [p for p in rows if p[3] >= int(m.group(1))]
        if m := re.search(r"time < (\d+)", where):
            rows = [p for p in rows if p[3] < int(m.group(1))]
        return sorted(rows, key=lambda p: p[3])

    def run(self, q: str) -> dict[str, Any]:
        """Run one statement the copier sends."""
        if m := re.match(r"SHOW SERIES WHERE (.+)$", q):
            keys = sorted(
                {
                    line(p[0], p[1], {"x": "1"}, 0).split(" ")[0]
                    for p in self.select(m.group(1))
                }
            )
            return (
                {"series": [{"columns": ["key"], "values": [[k] for k in keys]}]}
                if keys
                else {}
            )
        if m := re.match(r'SHOW FIELD KEYS FROM "([^"]+)"', q):
            return {
                "series": [
                    {
                        "columns": ["fieldKey", "fieldType"],
                        "values": list(self.kinds[m.group(1)].items()),
                    }
                ]
            }
        m = re.match(
            r'SELECT (\*|COUNT\(\*\)) FROM "([^"]+)" WHERE (.+?)'
            r"( ORDER BY time (ASC|DESC) LIMIT 1| GROUP BY \*| GROUP BY time\(1d\))?$",
            q,
        )
        assert m, q
        what, measurement, where, tail, order = m.groups()
        rows = self.select(where, measurement)
        if what == "COUNT(*)" and tail == " GROUP BY time(1d)":
            self.day_queries.append((measurement, where))
            start = int(re.search(r"time >= (\d+)", where).group(1)) // DAY * DAY
            stop = int(re.search(r"time < (\d+)", where).group(1))
            names = sorted(self.kinds[measurement])
            values = []
            for day in range(start, stop, DAY):
                inside = [p for p in rows if day <= p[3] < day + DAY]
                values.append(
                    [day, *(sum(1 for p in inside if n in p[2]) or None for n in names)]
                )
            columns = ["time", *(f"count_{n}" for n in names)]
            return {"series": [{"columns": columns, "values": values}]}
        if what == "COUNT(*)":
            names = sorted(self.kinds[measurement])
            counts = [sum(1 for p in rows if name in p[2]) for name in names]
            return (
                {
                    "series": [
                        {
                            "columns": ["time", *(f"count_{n}" for n in names)],
                            "values": [[0, *counts]],
                        }
                    ]
                }
                if rows
                else {}
            )
        if tail and "LIMIT 1" in tail:
            rows = rows[:1] if order == "ASC" else rows[-1:]
            if not rows:
                return {}
            return {"series": [{"columns": ["time"], "values": [[rows[0][3]]]}]}
        # GROUP BY *: one series per tag set, fields as columns
        series = []
        for tags in {json.dumps(p[1], sort_keys=True) for p in rows}:
            group = [p for p in rows if json.dumps(p[1], sort_keys=True) == tags]
            names = sorted(self.kinds[measurement])
            series.append(
                {
                    "tags": json.loads(tags),
                    "columns": ["time", *names],
                    "values": [[p[3], *(p[2].get(n) for n in names)] for p in group],
                }
            )
        return {"series": series}


PAIR = Pair(
    "moved_from_yaml",
    "sensor",
    "total_dc_power",
    "garage_sh10rt_total_pv_input_power",
    "2026-01-10T12:00:00+00:00",
)


@pytest.fixture
def influx() -> FakeInflux:
    fake = FakeInflux()
    for day in range(10):  # the YAML package: days 0..9
        fake.add(
            "W",
            "total_dc_power",
            day * DAY,
            value=float(day),
            friendly_name_str="Total DC Power",
        )
    for day in range(7, 12):  # the integration, started on day 7: overlap 7..9
        fake.add(
            "W", "garage_sh10rt_total_pv_input_power", day * DAY + S, value=100.0 + day
        )
    # Another entity sharing the object id in another domain: never touched.
    fake.add("W", "total_dc_power", 3 * DAY, domain="number", value=-1.0)
    return fake


def test_the_plan_cuts_at_the_new_series_first_point_and_names_the_overlap(
    influx: FakeInflux,
) -> None:
    (plan,) = V1("http://influx", "ha", influx).plan(PAIR)
    assert plan.cutoff_ns == 7 * DAY + S
    assert plan.to_copy == 8  # days 0..7 of the old series are older than the cut-off
    assert plan.overlap


def test_a_dry_run_writes_nothing(
    influx: FakeInflux, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    client = V1("http://influx", "ha", influx)
    client.plan(PAIR)
    assert influx.writes == 0


def test_the_copy_keeps_the_old_series_and_never_touches_the_new_ones(
    influx: FakeInflux,
) -> None:
    client = V1("http://influx", "ha", influx)
    (plan,) = client.plan(PAIR)
    before = list(influx.points)
    written = client.copy(plan, timedelta(days=3), lambda _text: None)

    assert written == 8
    assert all(p in influx.points for p in before)  # nothing removed
    copied = influx.points[len(before) :]
    assert {p[1]["entity_id"] for p in copied} == {PAIR.new}
    assert {p[1]["domain"] for p in copied} == {"sensor"}  # the number entity stays out
    assert max(p[3] for p in copied) < plan.cutoff_ns
    assert copied[0][2] == {"value": 0.0, "friendly_name_str": "Total DC Power"}
    # The new series' own points in the overlap are still the only ones there.
    after_cutoff = [
        p
        for p in influx.points
        if p[1]["entity_id"] == PAIR.new and p[3] >= plan.cutoff_ns
    ]
    assert len(after_cutoff) == 5
    assert client.count("W", PAIR, PAIR.new, plan.cutoff_ns) == 8


def test_an_interrupted_copy_resumes_by_the_saved_cut_off(
    influx: FakeInflux, tmp_path: Path
) -> None:
    """InfluxDB killed half-way: the same command again finishes the copy.

    Planning afresh cannot: the copied points moved the new series' first
    point back to the old series' start, so it finds nothing to copy.
    """
    client = V1("http://influx", "ha", influx)
    plans = client.plan(PAIR)
    save_plans(tmp_path / "plan.json", plans)

    def dies_on_the_second_write(request: urllib.request.Request) -> io.BytesIO:
        if "/write?" in request.full_url and influx.writes == 1:
            raise ConnectionResetError("killed")
        return influx(request)

    with pytest.raises(ConnectionResetError):
        V1("http://influx", "ha", dies_on_the_second_write).copy(
            plans[0], timedelta(days=3), lambda _text: None
        )
    assert client.plan(PAIR)[0].cutoff_ns == 0  # afresh: the cut-off moved

    (plan,) = load_plans(tmp_path / "plan.json")
    assert plan == plans[0]
    found = client.copy(plan, timedelta(days=3), lambda _text: None)
    assert found == 8
    copied = sorted(p[3] for p in influx.points if p[1]["entity_id"] == PAIR.new)
    assert len(copied) == len(set(copied))  # the finished window was not written twice


def test_a_finished_copy_writes_nothing_again(influx: FakeInflux) -> None:
    client = V1("http://influx", "ha", influx)
    (plan,) = client.plan(PAIR)
    client.copy(plan, timedelta(days=3), lambda _text: None)
    writes = influx.writes
    assert client.copy(plan, timedelta(days=3), lambda _text: None) == 8
    assert influx.writes == writes


def test_an_empty_new_series_is_cut_at_the_id_change(influx: FakeInflux) -> None:
    pair = PAIR._replace(new="garage_sh10rt_unused")
    (plan,) = V1("http://influx", "ha", influx).plan(pair)
    assert plan.new_first_ns is None
    assert iso(plan.cutoff_ns).startswith("2026-01-10T12:00:00")


def test_field_types_are_written_as_the_database_holds_them() -> None:
    from influx_copy import lp_field

    assert lp_field(5, "integer") == "5i"
    assert lp_field(5, "float") == "5.0"
    assert lp_field('a "b"', "string") == '"a \\"b\\""'
    assert lp_field(None, "float") is None


def test_tags_with_spaces_and_commas_survive_the_round_trip() -> None:
    text = line(
        "m 1", {"entity_id": "a,b", "friendly_name": "x y=z"}, {"value": "1.0"}, 5
    )
    measurement, tags = split_series_key(text.rsplit(" ", 2)[0])
    assert measurement == "m 1"
    assert tags == {"entity_id": "a,b", "friendly_name": "x y=z"}


def test_only_read_statements_are_sent_as_queries(influx: FakeInflux) -> None:
    with pytest.raises(ValueError):
        V1("http://influx", "ha", influx).query("DROP SERIES FROM W")


def test_the_flux_copy_stops_at_the_cut_off() -> None:
    plan = Plan(PAIR, "*", 7 * DAY + S, 8, 7 * DAY + S, 9 * DAY)
    script = V2("http://influx", "home", "Home Assistant").copy_script(plan)
    assert "range(start: 0, stop: 1970-01-08T00:00:01.000000000Z)" in script
    assert 'r.domain == "sensor" and r.entity_id == "total_dc_power"' in script
    assert (
        'set(key: "entity_id", value: "garage_sh10rt_total_pv_input_power")' in script
    )
    assert script.rstrip().endswith('to(bucket: "Home Assistant")')


def test_the_pairs_carry_the_time_of_the_change(tmp_path: Path) -> None:
    path = tmp_path / "download.json"
    path.write_text(
        json.dumps(
            {
                "data": {
                    "id_changes": [
                        {
                            "old": "sensor.total_dc_power",
                            "new": "sensor.garage_sh10rt_total_pv_input_power",
                            "why": "moved_from_yaml",
                            "at": "2026-01-10T12:00:00+00:00",
                        }
                    ]
                }
            }
        )
    )
    assert pairs_from_download(path) == [PAIR]


def test_listed_lines_add_the_ids_changed_before_the_integration_kept_them(
    tmp_path: Path,
) -> None:
    """An options switch before 0.1.72 is in no download (gerd, 2026-12-25)."""
    listed = tmp_path / "listed.txt"
    listed.write_text(
        "# from influx_migration.py --format table\n"
        "sensor.meter_active_power_2  ->  sensor.garage_sh10rt_meter_active_power\n"
        "\n"
        "switch.backup_mode -> switch.garage_sh10rt_backup_mode\n"
    )
    download = tmp_path / "download.json"
    download.write_text(
        json.dumps(
            {
                "data": {
                    "id_changes": [
                        {
                            "old": "sensor.meter_active_power",
                            "new": "sensor.garage_sh10rt_meter_active_power",
                            "why": "fresh_beside_yaml",
                            "at": "2026-12-25T20:46:12+00:00",
                        }
                    ]
                }
            }
        )
    )
    found = pairs_from_download(listed, download)
    assert {(p.domain, p.old, p.new, p.why) for p in found} == {
        (
            "sensor",
            "meter_active_power_2",
            "garage_sh10rt_meter_active_power",
            "listed",
        ),
        ("switch", "backup_mode", "garage_sh10rt_backup_mode", "listed"),
        (
            "sensor",
            "meter_active_power",
            "garage_sh10rt_meter_active_power",
            "fresh_beside_yaml",
        ),
    }


def test_a_line_that_is_no_pair_is_refused(tmp_path: Path) -> None:
    listed = tmp_path / "listed.txt"
    listed.write_text(
        "sensor.total_dc_power sensor.garage_sh10rt_total_pv_input_power\n"
    )
    with pytest.raises(SystemExit, match="not an `old -> new` line"):
        pairs_from_download(listed)


def test_every_pair_is_copied_in_a_window_before_the_next_window() -> None:
    """One old shard hot at a time: pair after pair killed a 4 GB host's InfluxDB."""
    influx = FakeInflux()
    other = PAIR._replace(old="total_pv_generation", new="garage_sh10rt_pv_generation")
    for pair in (PAIR, other):
        for day in range(20):
            influx.add("W", pair.old, day * DAY + S, value=1.0)
        influx.add("W", pair.new, 21 * DAY, value=2.0)
    client = V1("http://influx", "ha", influx)
    plans = client.plan(PAIR) + client.plan(other)
    before = len(influx.points)

    found = client.copy_all(plans, timedelta(days=7), lambda _text: None)

    written = influx.points[before:]
    weeks = [ns // (7 * DAY) for *_, ns in written]
    assert weeks == sorted(weeks)
    assert {tags["entity_id"] for _m, tags, _f, ns in written if ns < 7 * DAY} == {
        PAIR.new,
        other.new,
    }
    assert found == [20, 20]


class WatchedInflux(FakeInflux):
    """The fake, keeping each statement and answering /debug/vars from a list."""

    def __init__(self, heaps: list[float] | None = None) -> None:
        """Start empty; `heaps` are the MB `/debug/vars` reports, one per call."""
        super().__init__()
        self.statements: list[str] = []
        self.heaps = heaps or []

    def __call__(self, request: urllib.request.Request) -> io.BytesIO:
        """Answer one HTTP request."""
        url = urllib.parse.urlparse(request.full_url)
        if url.path == "/debug/vars":
            heap = self.heaps.pop(0) if self.heaps else 0
            stats = {"memstats": {"HeapInuse": int(heap * 2**20)}}
            return io.BytesIO(json.dumps(stats).encode())
        if url.path == "/query":
            self.statements.append(dict(urllib.parse.parse_qsl(url.query))["q"])
        return super().__call__(request)


def test_a_start_date_spares_the_server_the_first_point_queries() -> None:
    """Each asks for a series' whole history; 189 in a row killed a small server."""
    influx = WatchedInflux()
    for day in range(10):
        influx.add("W", PAIR.old, day * DAY + S, value=1.0)
    influx.add("W", PAIR.new, 11 * DAY, value=2.0)
    client = V1("http://influx", "ha", influx)
    plans = client.plan(PAIR)
    influx.statements.clear()

    found = client.copy_all(plans, timedelta(days=7), lambda _text: None, since=0)

    assert found == [10]
    assert not [q for q in influx.statements if "FIRST(" in q.upper()]


def test_a_full_server_is_waited_for_before_the_next_window(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    influx = WatchedInflux(heaps=[1500, 1200, 400, 400])
    for day in range(10):
        influx.add("W", PAIR.old, day * DAY + S, value=1.0)
    influx.add("W", PAIR.new, 11 * DAY, value=2.0)
    client = V1("http://influx", "ha", influx)
    plans = client.plan(PAIR)
    slept: list[float] = []
    monkeypatch.setattr("influx_copy.time.sleep", slept.append)
    said: list[str] = []

    client.copy_all(plans, timedelta(days=7), said.append, since=0, max_heap_mb=800)

    assert slept == [30, 30]
    assert said[:2] == [
        "  waiting: the server holds 1500 MB",
        "  waiting: the server holds 1200 MB",
    ]


def test_a_changed_unit_moves_the_copy_into_the_new_measurement() -> None:
    """A YAML current in V: the integration's points are in A, and so is the copy."""
    influx = FakeInflux()
    pair = PAIR._replace(old="phase_a_current", new="garage_sh10rt_phase_a_current")
    for day in range(10):
        influx.add("V", "phase_a_current", day * DAY, value=1.0)
    for day in range(7, 9):
        influx.add("A", "garage_sh10rt_phase_a_current", day * DAY + S, value=2.0)
    client = V1("http://influx", "ha", influx)
    (plan,) = client.plan(pair)
    assert (plan.measurement, plan.into) == ("V", "A")
    assert (
        plan.cutoff_ns == 7 * DAY + S
    )  # the new series' start, from the other measurement
    assert plan.to_copy == 8
    client.copy(plan, timedelta(days=30), lambda _text: None)
    assert client.count("A", pair, pair.new, plan.cutoff_ns) == 8
    assert client.count("V", pair, pair.new, plan.cutoff_ns) == 0


def test_a_window_holding_both_units_is_complete_only_with_both() -> None:
    """Old points under V, then under A: both copies land in A.

    Counted alone, the A plan would find the V plan's copies in its window,
    take them for its own and skip it.
    """
    influx = FakeInflux()
    pair = PAIR._replace(old="phase_a_current", new="garage_sh10rt_phase_a_current")
    for day in range(5):
        influx.add("V", "phase_a_current", day * DAY, value=1.0)
    for day in range(5, 10):
        influx.add("A", "phase_a_current", day * DAY, value=1.5)
    for day in range(7, 9):
        influx.add("A", "garage_sh10rt_phase_a_current", day * DAY + S, value=2.0)
    client = V1("http://influx", "ha", influx)
    by_unit = {plan.measurement: plan for plan in client.plan(pair)}
    assert {p.into for p in by_unit.values()} == {"A"}
    sources = ("V", "A")

    client.copy(by_unit["V"], timedelta(days=30), lambda _text: None, 0, sources)
    found = client.copy(
        by_unit["A"], timedelta(days=30), lambda _text: None, 0, sources
    )

    assert found == by_unit["V"].to_copy + by_unit["A"].to_copy == 5 + 3
    writes = influx.writes
    client.copy(by_unit["A"], timedelta(days=30), lambda _text: None, 0, sources)
    assert influx.writes == writes  # complete now: nothing written again


def test_a_window_of_no_days_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Dividing a time range by it would raise in the middle of a copy."""
    import influx_copy

    monkeypatch.setattr(
        sys,
        "argv",
        [
            "influx_copy.py",
            "--pairs",
            str(tmp_path / "none.json"),
            "--url",
            "http://influx",
            "--database",
            "ha",
            "--chunk-days",
            "0",
        ],
    )
    with pytest.raises(SystemExit) as stopped:
        influx_copy.main()
    assert stopped.value.code == 2
    assert "above 0" in capsys.readouterr().err


@pytest.mark.parametrize(
    "flag", [["--pause", "30"], ["--since", "2024-01-01"], ["--max-heap-mb", "700"]]
)
def test_the_pacing_flags_are_refused_on_2x(
    flag: list[str],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    """They pace the 1.x copy alone; silently ignored, they would promise it."""
    import influx_copy

    monkeypatch.setattr(
        "sys.argv",
        [
            "influx_copy.py",
            "--pairs",
            str(tmp_path / "none.json"),
            "--url",
            "http://influx",
            "--org",
            "home",
            "--bucket",
            "Home Assistant",
            *flag,
        ],
    )
    with pytest.raises(SystemExit) as stopped:
        influx_copy.main()
    assert stopped.value.code == 2
    assert "1.x copy only" in capsys.readouterr().err


def _download(tmp_path: Path) -> Path:
    """Return a diagnostics download holding PAIR's change."""
    path = tmp_path / "diagnostics.json"
    path.write_text(
        json.dumps(
            {
                "data": {
                    "id_changes": [
                        {
                            "old": f"sensor.{PAIR.old}",
                            "new": f"sensor.{PAIR.new}",
                            "why": PAIR.why,
                            "at": PAIR.at,
                        }
                    ]
                }
            }
        ),
        encoding="utf-8",
    )
    return path


def _main(monkeypatch: pytest.MonkeyPatch, *args: str) -> int:
    import influx_copy

    monkeypatch.setattr(
        sys,
        "argv",
        ["influx_copy.py", "--url", "http://influx", "--database", "ha", *args],
    )
    return influx_copy.main()


def test_an_only_that_names_no_pair_is_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """A typo would otherwise report 0 points to copy, as if nothing were split."""
    download = _download(tmp_path)
    with pytest.raises(SystemExit) as stopped:
        _main(monkeypatch, "--pairs", str(download), "--only", "totl_dc_power")
    assert stopped.value.code == 2
    assert "totl_dc_power: no pair" in capsys.readouterr().err


def test_an_only_with_the_domain_in_front_finds_its_pair(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    import influx_copy

    planned: list[Pair] = []
    monkeypatch.setattr(
        influx_copy.V1, "plan", lambda _self, pair: planned.append(pair) or []
    )
    monkeypatch.chdir(tmp_path)
    download = _download(tmp_path)
    assert (
        _main(monkeypatch, "--pairs", str(download), "--only", f"sensor.{PAIR.old}")
        == 0
    )
    assert planned == [PAIR]


def test_a_stopped_copy_says_the_same_command_resumes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Ctrl-C during the copy: no traceback, and the plan file is named."""
    import influx_copy

    plan = Plan(PAIR, "W", 7 * DAY, 8, 7 * DAY, 9 * DAY)
    monkeypatch.setattr(influx_copy.V1, "plan", lambda _self, _pair: [plan])

    def interrupted(*_args: Any, **_kwargs: Any) -> list[int]:
        raise KeyboardInterrupt

    monkeypatch.setattr(influx_copy.V1, "copy_all", interrupted)
    monkeypatch.chdir(tmp_path)
    download = _download(tmp_path)
    assert _main(monkeypatch, "--pairs", str(download), "--write") == 130
    err = capsys.readouterr().err
    assert "same command" in err
    assert "influx_copy_plan.json" in err
    assert load_plans(tmp_path / "influx_copy_plan.json") == [plan]


def test_the_delete_is_bounded_by_the_plans_cut_off_not_the_new_first_point(
    influx: FakeInflux,
) -> None:
    """After the copy the new series starts at the oldest copied point.

    A DELETE bounded by that point matches nothing; the plan's cut-off is the
    bound. The statement keeps the domain and has no FROM, so every
    measurement of the old id goes and the number entity of the same name
    stays.
    """
    client = V1("http://influx", "ha", influx)
    (plan,) = client.plan(PAIR)
    client.copy(plan, timedelta(days=3), lambda _text: None)
    assert client.edge("W", PAIR, PAIR.new, first=True) == 0  # the copied start

    (statement,) = delete_statements(client, [plan])
    assert statement == (
        "DELETE WHERE \"entity_id\" = 'total_dc_power' AND \"domain\" = 'sensor' "
        f"AND time < '{iso(plan.cutoff_ns)}'"
    )
    assert " FROM " not in statement


def test_no_delete_is_offered_for_a_copy_that_is_not_complete(
    influx: FakeInflux,
) -> None:
    client = V1("http://influx", "ha", influx)
    (plan,) = client.plan(PAIR)
    (statement,) = delete_statements(client, [plan])
    assert statement.startswith("# sensor.total_dc_power: the copy is not complete")


def test_delete_statements_need_the_plan_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Planned afresh after a copy, every cut-off would be the old series' start."""
    monkeypatch.chdir(tmp_path)
    download = _download(tmp_path)
    with pytest.raises(SystemExit) as stopped:
        _main(monkeypatch, "--pairs", str(download), "--delete-statements")
    assert stopped.value.code == 2
    assert "cannot be read back" in capsys.readouterr().err


def took_turns() -> FakeInflux:
    """Return the YAML package's id on days 0..20, the new one on 7..9 and 14..20.

    #836: the two ids took turns, so the new series has a gap on days 10..13.
    """
    fake = FakeInflux()
    for day in range(21):
        fake.add("W", "total_dc_power", day * DAY, value=float(day))
    for day in [*range(7, 10), *range(14, 21)]:
        fake.add(
            "W", "garage_sh10rt_total_pv_input_power", day * DAY + S, value=100.0 + day
        )
    return fake


def test_a_gap_in_the_new_series_is_filled_from_the_old_one() -> None:
    """Days 10..13 copied, edge to edge with the new series; nothing it holds."""
    influx = took_turns()
    client = V1("http://influx", "ha", influx)
    (plan,) = client.plan(PAIR)
    assert plan.gaps == ((9 * DAY + S + 1, 14 * DAY + S),)
    assert plan.to_copy == 8 + 5  # days 0..7, then 10..14 inside the gap

    (found,) = client.copy_all([plan], timedelta(days=7), lambda _: None)

    new = sorted(
        (p[3], p[2]["value"]) for p in influx.points if p[1]["entity_id"] == PAIR.new
    )
    copied = [ns // DAY for ns, value in new if value < 100.0]
    assert copied == [0, 1, 2, 3, 4, 5, 6, 7, 10, 11, 12, 13, 14]
    # The new series' own points, untouched and not doubled.
    own = [ns for ns, value in new if value >= 100.0]
    assert own == [day * DAY + S for day in [*range(7, 10), *range(14, 21)]]
    assert found == plan.to_copy
    assert client.copy_all([plan], timedelta(days=7), lambda _: None) == [13]
    assert sum(1 for p in influx.points if p[1]["entity_id"] == PAIR.new) == 23


def test_a_series_without_a_gap_copies_as_before(influx: FakeInflux) -> None:
    (plan,) = V1("http://influx", "ha", influx).plan(PAIR)
    assert plan.gaps == ()
    assert plan.to_copy == 8


def test_the_gaps_are_counted_a_week_per_query() -> None:
    """Never a series whole: the copy once took a Raspberry Pi down."""
    influx = took_turns()
    V1("http://influx", "ha", influx).plan(PAIR)
    assert influx.day_queries
    for _measurement, where in influx.day_queries:
        start = int(re.search(r"time >= (\d+)", where).group(1))
        stop = int(re.search(r"time < (\d+)", where).group(1))
        assert stop - start <= 7 * DAY


def test_the_plan_file_keeps_the_gaps(tmp_path: Path) -> None:
    (plan,) = V1("http://influx", "ha", took_turns()).plan(PAIR)
    path = tmp_path / "plan.json"
    save_plans(path, [plan])
    assert load_plans(path) == [plan]


def test_a_copy_with_gaps_is_complete_for_the_delete() -> None:
    """The delete stays bounded by the cut-off; the gaps' old points stay."""
    influx = took_turns()
    client = V1("http://influx", "ha", influx)
    (plan,) = client.plan(PAIR)
    client.copy_all([plan], timedelta(days=7), lambda _: None)
    (statement,) = delete_statements(client, [plan])
    assert statement.startswith("DELETE WHERE")
    assert iso(plan.cutoff_ns) in statement


def test_a_changed_unit_with_a_gap_is_counted_whole_by_its_last_plan() -> None:
    """The old unit's plan has no gap of its own, the new unit's has one.

    `main` checks each pair's copy by its last plan landing in one
    measurement. Counted over its own windows only, the old unit's plan missed
    the gap the other filled and reported a complete copy as a mismatch.
    """
    influx = FakeInflux()
    pair = PAIR._replace(old="phase_a_current", new="garage_sh10rt_phase_a_current")
    for day in range(5):
        influx.add("V", "phase_a_current", day * DAY, value=1.0)
    for day in range(5, 21):
        influx.add("A", "phase_a_current", day * DAY, value=1.5)
    for day in [*range(7, 10), *range(14, 21)]:
        influx.add("A", pair.new, day * DAY + S, value=2.0)
    client = V1("http://influx", "ha", influx)
    by_unit = {plan.measurement: plan for plan in client.plan(pair)}
    assert by_unit["A"].gaps
    assert by_unit["V"].gaps == ()
    plans = [by_unit["A"], by_unit["V"]]

    found = client.copy_all(plans, timedelta(days=7), lambda _: None)

    assert found[-1] == sum(plan.to_copy for plan in plans) == 5 + 3 + 5
