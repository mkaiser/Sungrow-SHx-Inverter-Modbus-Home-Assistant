#!/usr/bin/env python3
"""Build the body of the pinned issue that says which diagnoses are wanted (#786).

A GitHub issue cannot embed a file from its repository, so
`.github/workflows/diagnosis-issue.yml` writes this into the pinned issue on
every change to either source: the hand-written call for diagnoses in
`device-diagnosis/diagnosis-issue.md`, which sends each installation to an issue
of its own, then the *Most wanted* table of `device-diagnosis/devices-wanted.md`,
folded up, since most readers only want the link above it. Every relative link
becomes an absolute one and every `<img src>` a raw file URL, since a relative
path in an issue points nowhere; it ends with a link to the whole list. Prints
to stdout; connects to nothing.

    python scripts/helpers/diagnosis_issue_body.py [--repo owner/name] [--ref branch]
"""

from __future__ import annotations

import argparse
from pathlib import Path
import re

REPO_ROOT = Path(__file__).resolve().parents[2]
SOURCE = REPO_ROOT / "device-diagnosis" / "devices-wanted.md"
INTRO = REPO_ROOT / "device-diagnosis" / "diagnosis-issue.md"

#: The part of the list the issue shows; the rest stays in the file.
WANTED = "## Most wanted"
CUT = "## Not needed any more"

#: A Markdown link or image target that is relative: not a URL, not an
#: anchor, not a mail address.
RELATIVE = re.compile(r"\]\((?!https?://|#|mailto:)([^)\s]+)\)")

#: An HTML image whose source is relative.
IMAGE = re.compile(r'(<img\s[^>]*src=")(?!https?://)([^"]+)(")')


def _resolve(target: str) -> str:
    """Return `target`, relative to `device-diagnosis/`, as a repository path."""
    parts: list[str] = []
    for part in f"device-diagnosis/{target}".split("/"):
        if part == "..":
            parts.pop()
        elif part != ".":
            parts.append(part)
    return "/".join(parts)


def _absolute(text: str, repo: str, ref: str) -> str:
    """Point every relative link and image in `text` into `repo` at `ref`."""
    text = RELATIVE.sub(
        lambda m: f"](https://github.com/{repo}/blob/{ref}/{_resolve(m.group(1))})",
        text,
    )
    return IMAGE.sub(
        lambda m: (
            f"{m.group(1)}https://raw.githubusercontent.com/{repo}/{ref}/"
            f"{_resolve(m.group(2))}{m.group(3)}"
        ),
        text,
    )


def body(text: str, repo: str, ref: str, intro: str = "") -> str:
    """Return the issue body: `intro`, then the list `text`, linked into `repo`."""
    full = f"https://github.com/{repo}/blob/{ref}/device-diagnosis/devices-wanted.md"
    head = text.partition(CUT)[0]
    head = head.partition(WANTED)[2] or head
    count = len(re.findall(r"^\| \d+ \|", head, re.MULTILINE))
    head = _absolute(head, repo, ref)
    # The table's anchors point into the part that was cut off.
    head = re.sub(r"\]\(#", f"]({full}#", head)
    note = (
        "<!-- Written from device-diagnosis/diagnosis-issue.md and "
        "devices-wanted.md whenever they change: edit the files, not the issue. -->\n\n"
    )
    opening = _absolute(intro, repo, ref).rstrip() + "\n\n" if intro else ""
    return (
        note
        + opening
        + "## What is still wanted\n\n"
        + f"<details><summary>{count} devices and tests, the most useful first"
        + "</summary>\n\n"
        + head.strip()
        + "\n\n</details>\n\n"
        + f"The [whole list]({full}) also says why each one is wanted, how to make "
        + "a recording, and what is not needed any more.\n"
    )


def main() -> None:
    """Print the body."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--repo", default="mkaiser/Sungrow-SHx-Inverter-Modbus-Home-Assistant"
    )
    parser.add_argument("--ref", default="main")
    args = parser.parse_args()
    print(
        body(
            SOURCE.read_text(encoding="utf-8"),
            args.repo,
            args.ref,
            INTRO.read_text(encoding="utf-8"),
        ),
        end="",
    )


if __name__ == "__main__":
    main()
