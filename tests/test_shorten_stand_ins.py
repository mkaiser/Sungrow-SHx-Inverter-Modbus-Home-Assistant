"""`scripts/helpers/shorten_stand_ins.py` cuts an old diagnosis's stand-ins.

The ingest runs it on a contributor's raw document, the one edit such a file
gets, so a half-done edit is a raw source changed and misnamed at once.
Synthetic stand-ins only.
"""

from __future__ import annotations

from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "helpers"))

from shorten_stand_ins import shorten

LONG = "anon-12345678901"
SHORT = "anon-123456"


def test_the_text_and_the_name_are_cut(tmp_path: Path) -> None:
    path = tmp_path / f"sh10rt-{LONG}-meter.json"
    path.write_text(f'{{"serial": "{LONG}"}}', encoding="utf-8")

    moved = shorten(path)

    assert moved == tmp_path / f"sh10rt-{SHORT}-meter.json"
    assert not path.exists()
    assert moved.read_text(encoding="utf-8") == f'{{"serial": "{SHORT}"}}'


def test_a_file_with_nothing_to_cut_is_left_alone(tmp_path: Path) -> None:
    path = tmp_path / f"sh10rt-{SHORT}.json"
    path.write_text(f'{{"serial": "{SHORT}"}}', encoding="utf-8")
    before = path.stat().st_mtime_ns

    assert shorten(path) == path
    assert path.stat().st_mtime_ns == before


def test_a_taken_short_name_leaves_the_file_as_it_arrived(tmp_path: Path) -> None:
    """Refused before the text is cut, not after."""
    path = tmp_path / f"sh10rt-{LONG}.json"
    path.write_text(f'{{"serial": "{LONG}"}}', encoding="utf-8")
    (tmp_path / f"sh10rt-{SHORT}.json").write_text("{}", encoding="utf-8")

    with pytest.raises(FileExistsError):
        shorten(path)

    assert path.read_text(encoding="utf-8") == f'{{"serial": "{LONG}"}}'
