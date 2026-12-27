#!/usr/bin/env python3
"""Fail when PyPI already has this version with other files than the build's.

An upload is immutable and the release's upload skips what PyPI already has,
so a release run of a version that is already there publishes nothing: a tag
moved to another commit, or a second tag of one version, would end in a GitHub
release whose code is not the code `pip` installs. The build is reproducible
(hatchling stamps a fixed date), so the same commit gives the same bytes, and
a difference says the commit is another one.

    check_published_files.py 1.2.3 dist/a.whl dist/a.tar.gz

- the version is not on PyPI: nothing to compare, exit 0;
- every file PyPI has is among the given ones with the same SHA-256: exit 0
  (a file PyPI lacks is what a re-run after a partial upload completes);
- a file differs, or PyPI has one the build has not: exit 1;
- PyPI gave no clear answer: exit 2. No answer is not "not published".

A newer build backend can change the bytes of an old commit. Then the
difference is real but harmless, and nothing needs publishing: PyPI has the
version already.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys
import urllib.error
import urllib.request

DISTRIBUTION = "sungrow-modbus"
PYPI = "https://pypi.org/pypi/{name}/{version}/json"


def published(version: str) -> dict[str, str] | None:
    """Return PyPI's files of one version by name with their SHA-256.

    None when PyPI has no such version. Raises `LookupError` on anything else
    that is not an answer.
    """
    url = PYPI.format(name=DISTRIBUTION, version=version)
    try:
        with urllib.request.urlopen(url, timeout=30) as answer:
            release = json.load(answer)
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return None
        raise LookupError(f"PyPI answered {error.code} for {version}") from error
    except (OSError, ValueError) as error:  # no network, DNS, TLS; not JSON
        raise LookupError(f"could not ask PyPI: {error}") from error
    try:
        return {f["filename"]: f["digests"]["sha256"] for f in release["urls"]}
    except (KeyError, TypeError) as error:
        raise LookupError(f"PyPI's answer for {version} has no file list") from error


def differences(theirs: dict[str, str], built: list[Path]) -> list[str]:
    """Return what PyPI has that the build does not reproduce."""
    ours = {path.name: path for path in built}
    found = []
    for name, digest in sorted(theirs.items()):
        if name not in ours:
            found.append(f"{name}: on PyPI, not among the built files")
            continue
        mine = hashlib.sha256(ours[name].read_bytes()).hexdigest()
        if mine != digest:
            found.append(f"{name}: PyPI has sha256 {digest}, the build {mine}")
    return found


def main(argv: list[str] | None = None) -> int:
    """Compare; the exit codes are the module docstring's."""
    args = sys.argv[1:] if argv is None else argv
    if len(args) < 2:
        print(__doc__, file=sys.stderr)
        return 2
    version, built = args[0], [Path(name) for name in args[1:]]
    try:
        theirs = published(version)
    except LookupError as error:
        print(f"check_published_files: {error}", file=sys.stderr)
        return 2
    if theirs is None:
        print(f"{DISTRIBUTION} {version} is not on PyPI yet: nothing to compare")
        return 0
    found = differences(theirs, built)
    if found:
        print(
            f"{DISTRIBUTION} {version} is on PyPI already, and not as built here:",
            file=sys.stderr,
        )
        for line in found:
            print(f"  {line}", file=sys.stderr)
        print(
            "  PyPI keeps what it has. If the tag moved or the version was\n"
            "  tagged twice, release a new version; do not publish this one.",
            file=sys.stderr,
        )
        return 1
    print(f"{DISTRIBUTION} {version} is on PyPI already, with these files' bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
