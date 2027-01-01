"""Which releases wrote each diagnosis document schema: the first and the last.

A document carries `library_version` from 1.1.0b1 on; an older one only its
`schema`, which these ranges turn into the releases that could have written
it, for `doc/firmware_support.md`'s column key. Read from the git tags
(`SCHEMA` in `src/sungrow_modbus/diagnosis_document.py` at each `v*` tag);
`tests/test_firmware_support_versions.py` holds the table to them wherever
the tags are there. A schema still being written has no last release.

On a `SCHEMA` bump: give the schema before it its last release, and add the
new one with the version it will first ship in.
"""

from __future__ import annotations

#: schema -> (first release, last release or None while it is written).
SCHEMA_RELEASES: dict[int, tuple[str, str | None]] = {
    16: ("0.1.0a1", "0.1.0a1"),
    17: ("0.1.0a2", "0.1.0a2"),
    18: ("0.1.0a3", "0.1.0a3"),
    19: ("0.1.0a4", "0.1.0a10"),
    20: ("0.1.0a11", "0.1.0a12"),
    21: ("0.1.0a13", "0.1.0a14"),
    22: ("0.1.0a15", "0.1.0a24"),
    23: ("0.1.0a25", "0.1.0a27"),
    24: ("0.1.0a28", "0.1.0a28"),
    25: ("0.1.0a29", "0.1.0a32"),
    26: ("0.1.0a33", "0.1.0a37"),
    27: ("0.1.0a38", "0.1.0a42"),
    28: ("0.1.0a43", "0.1.0a51"),
    29: ("0.1.0a52", "0.1.61"),
    31: ("0.1.62", "0.1.66"),
    32: ("0.1.67", "0.1.72"),
    33: ("0.1.73", "0.1.86"),
    34: ("0.1.87", "1.0.11"),
    35: ("1.0.12", "1.1.0"),
    36: ("1.2.0b1", "1.2.0b1"),
    37: ("1.2.0b2", None),
}


#: A document from a schema older than the first tag, or none that a release
#: wrote: no release to name.
UNRELEASED = ("", "")


def releases_of(document: dict[str, object]) -> tuple[str, str | None]:
    """Return the oldest and newest release a document can have come from.

    `library_version` where the document has it, both ends the same; otherwise
    its schema's range, the newest None while that schema is still written.
    `UNRELEASED` for a schema older than the first tag or one no release wrote
    (a development build).
    """
    if version := document.get("library_version"):
        return str(version), str(version)
    schema = document.get("schema")
    if not isinstance(schema, int) or schema not in SCHEMA_RELEASES:
        return UNRELEASED
    return SCHEMA_RELEASES[schema]


def span(ranges: list[tuple[str, str | None]]) -> str:
    """Return the releases a column's documents came from, oldest to newest.

    "0.1.73 to 1.0.11", "1.0.12 or later" where the newest schema is still
    written, one version where they all agree; empty where none is known.
    """
    from packaging.version import Version

    known = [pair for pair in ranges if pair != UNRELEASED]
    if not known:
        return ""
    oldest = min((first for first, _ in known), key=Version)
    if any(last is None for _, last in known):
        newest = max((first for first, last in known if last is None), key=Version)
        return (
            f"{oldest} or later"
            if oldest == newest
            else f"{oldest} to {newest} or later"
        )
    newest = max((str(last) for _, last in known), key=Version)
    return oldest if oldest == newest else f"{oldest} to {newest}"
