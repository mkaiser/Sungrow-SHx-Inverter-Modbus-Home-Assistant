"""The integration releases behind each firmware column (`schema_releases`)."""

from __future__ import annotations

from pathlib import Path
import re
import subprocess
import sys

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts" / "generate" / "tables"))

from schema_releases import SCHEMA_RELEASES, UNRELEASED, releases_of, span  # noqa: E402

from sungrow_modbus.diagnosis_document import SCHEMA  # noqa: E402


def _tags() -> list[str]:
    try:
        out = subprocess.run(
            ["git", "tag", "-l", "v*", "--sort=creatordate"],
            cwd=REPO,
            capture_output=True,
            text=True,
            check=True,
        ).stdout
    except (OSError, subprocess.CalledProcessError):
        return []
    return out.split()


def _schema_at(tag: str) -> int | None:
    shown = subprocess.run(
        ["git", "show", f"{tag}:src/sungrow_modbus/diagnosis_document.py"],
        cwd=REPO,
        capture_output=True,
        text=True,
    ).stdout
    if match := re.search(r"^SCHEMA *= *(\d+)", shown, re.M):
        return int(match.group(1))
    grepped = subprocess.run(
        ["git", "grep", "-h", "-E", "^SCHEMA *= *[0-9]+", tag, "--", "*.py"],
        cwd=REPO,
        capture_output=True,
        text=True,
    ).stdout
    match = re.search(r"SCHEMA *= *(\d+)", grepped)
    return int(match.group(1)) if match else None


def test_the_schema_written_now_is_in_the_table_and_still_open() -> None:
    assert SCHEMA in SCHEMA_RELEASES
    assert SCHEMA_RELEASES[SCHEMA][1] is None
    assert [s for s, (_, last) in SCHEMA_RELEASES.items() if last is None] == [SCHEMA]


def test_the_table_is_what_the_tags_say() -> None:
    """Each schema's first and last release, read from the `v*` tags.

    Only where the tags are there: CI's validate checkout is shallow, the
    release run's and a clone's are whole.
    """
    tags = _tags()
    if len(tags) < 10:
        pytest.skip("no release tags in this checkout")
    found: dict[int, list[str]] = {}
    for tag in tags:
        schema = _schema_at(tag)
        if schema is not None:
            found.setdefault(schema, [tag[1:], tag[1:]])[1] = tag[1:]
    for schema, (first, last) in found.items():
        assert schema in SCHEMA_RELEASES, f"schema {schema} ({first}) is missing"
        want_first, want_last = SCHEMA_RELEASES[schema]
        assert want_first == first, f"schema {schema} first shipped in {first}"
        if want_last is not None:
            assert want_last == last, f"schema {schema} last shipped in {last}"


@pytest.mark.parametrize(
    ("document", "expected"),
    [
        ({"library_version": "1.1.0b1", "schema": 35}, ("1.1.0b1", "1.1.0b1")),
        ({"schema": 34}, ("0.1.87", "1.0.11")),
        ({"schema": 35}, ("1.0.12", "1.1.0")),
        ({"schema": 14}, UNRELEASED),
        ({"schema": 30}, UNRELEASED),
        ({}, UNRELEASED),
    ],
)
def test_a_document_names_its_releases(document: dict, expected: tuple) -> None:
    assert releases_of(document) == expected


@pytest.mark.parametrize(
    ("ranges", "text"),
    [
        ([("0.1.73", "0.1.86"), ("0.1.87", "1.0.11")], "0.1.73 to 1.0.11"),
        ([("0.1.87", "1.0.11"), ("1.0.12", None)], "0.1.87 to 1.0.12 or later"),
        ([("1.0.12", None)], "1.0.12 or later"),
        ([("1.1.0b1", "1.1.0b1")], "1.1.0b1"),
        ([("1.0.9", "1.0.9"), ("1.0.10", "1.0.10")], "1.0.9 to 1.0.10"),
        ([UNRELEASED], ""),
    ],
)
def test_a_column_shows_its_oldest_to_newest_release(ranges: list, text: str) -> None:
    assert span(ranges) == text
