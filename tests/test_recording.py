"""The recording's records: deltas that expand back to what was read.

Synthetic readings throughout; nothing here comes from a device.
"""

from __future__ import annotations

from enum import Enum
import json

from sungrow_modbus import recording
from sungrow_modbus.recording import Recording


def _at(minute: int) -> str:
    return f"2026-11-28T{10 + minute // 60:02d}:{minute % 60:02d}:00Z"


def test_first_sample_is_whole_then_only_changes() -> None:
    rec = Recording()
    first = rec.sample(_at(0), {"power": 100, "state": "Run"})
    assert first == {"t": _at(0), "full": {"power": 100, "state": "Run"}}
    assert rec.sample(_at(1), {"power": 100, "state": "Run"}) is None
    assert rec.sample(_at(2), {"power": 250, "state": "Run"}) == {
        "t": _at(2),
        "v": {"power": 250},
    }


def test_a_reading_that_disappears_is_recorded_as_none() -> None:
    rec = Recording()
    rec.sample(_at(0), {"power": 100, "mppt": 5})
    assert rec.sample(_at(1), {"power": 100}) == {"t": _at(1), "v": {"mppt": None}}


def test_every_hour_is_whole_again() -> None:
    rec = Recording()
    rec.sample(_at(0), {"power": 1})
    assert "v" in (rec.sample(_at(59), {"power": 2}) or {})
    assert rec.sample(_at(60), {"power": 2}) == {"t": _at(60), "full": {"power": 2}}


def test_dumps_keep_changed_words_only() -> None:
    rec = Recording()
    first = rec.dump(
        _at(0),
        {
            "input": {"5000": 1, "5001": 2},
            "holding": {"5005": 207},
            "bands_not_reached": ["x"],
        },
    )
    assert first == {
        "t": _at(0),
        "dump": {"input": {"5000": 1, "5001": 2}, "holding": {"5005": 207}},
        "whole": True,
    }
    assert (
        rec.dump(_at(15), {"input": {"5000": 1, "5001": 2}, "holding": {"5005": 207}})
        is None
    )
    assert rec.dump(
        _at(30), {"input": {"5000": 1, "5001": 3}, "holding": {"5005": None}}
    ) == {
        "t": _at(30),
        "dump": {"input": {"5001": 3}, "holding": {"5005": None}},
        "whole": False,
    }


def test_expand_and_words_give_back_what_was_read() -> None:
    rec = Recording()
    reads = [
        {"power": 0, "state": "Standby"},
        {"power": 0, "state": "Standby"},
        {"power": 900, "state": "Run", "mppt1_current": 2.5},
        {"power": 900, "state": "Run"},
    ]
    dumps = [{"input": {"1": 1, "2": 2}}, {"input": {"1": 1, "2": 5}}]
    records = [rec.start(_at(0), {"device": "string_inverter"})]
    for minute, values in enumerate(reads):
        if (record := rec.sample(_at(minute), values)) is not None:
            records.append(record)
    for minute, words in zip((0, 3), dumps, strict=True):
        if (record := rec.dump(_at(minute), words)) is not None:
            records.append(record)
    records.append(rec.stop(_at(4), "stopped by the owner"))
    section = recording.document(json.loads(json.dumps(records)))

    assert section["samples"] == 3
    assert section["dumps"] == 2
    assert section["started"] == _at(0)
    rows = dict(recording.expand(section))
    assert rows[_at(2)] == {"power": 900, "state": "Run", "mppt1_current": 2.5}
    assert rows[_at(3)] == {"power": 900, "state": "Run", "mppt1_current": None}
    assert [w for _t, w in recording.words(section)] == dumps


def test_replay_resumes_where_it_stopped() -> None:
    rec = Recording()
    records = [
        rec.start(_at(0), {}),
        rec.sample(_at(0), {"power": 1}),
        rec.dump(_at(0), {"input": {"1": 1}}),
        rec.sample(_at(1), {"power": 2}),
    ]
    resumed = Recording()
    resumed.replay([r for r in records if r is not None])
    assert resumed.started == _at(0)
    assert resumed.samples == 2
    assert resumed.dumps == 1
    # Nothing changed since the last record, so nothing is written again.
    assert resumed.sample(_at(2), {"power": 2}) is None
    assert resumed.dump(_at(2), {"input": {"1": 1}}) is None


class _State(Enum):
    RUN = "Run"


def test_scalars_and_masking() -> None:
    assert recording.scalar(float("nan")) is None
    assert recording.scalar(_State.RUN) == "Run"
    assert recording.scalar(object()) is not None
    values = {
        "serial_number": "STANDIN0001",
        "label": "inverter STANDIN0001",
        "power": 5,
    }
    assert recording.masked_readings(values, ["STANDIN0001", None]) == {"power": 5}


def test_a_serial_spelled_in_words_is_blanked_in_either_byte_order() -> None:
    serial = "STANDIN1"
    high = [int.from_bytes(serial[i : i + 2].encode(), "big") for i in range(0, 8, 2)]
    low = [int.from_bytes(serial[i : i + 2].encode(), "little") for i in range(0, 8, 2)]
    dump = {
        "input": {str(100 + i): w for i, w in enumerate(high)} | {"104": 7},
        "holding": {str(200 + i): w for i, w in enumerate(low)},
        "bands_not_reached": [],
    }
    out = recording.mask_serial_words(dump, [serial])
    assert out["input"] == {
        "100": None,
        "101": None,
        "102": None,
        "103": None,
        "104": 7,
    }
    assert set(out["holding"].values()) == {None}
    assert dump["input"]["100"] == high[0]
