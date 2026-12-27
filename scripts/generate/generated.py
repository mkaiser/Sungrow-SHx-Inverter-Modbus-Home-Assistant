"""Part of the generators: write one generated file, or check the committed one.

Every generator of a single file ends the same way: render, then either
compare with what is committed (`--check`, which `make gen-check` and CI run)
or write it.
"""

from __future__ import annotations

import argparse
from collections.abc import Callable
from pathlib import Path
import sys

REPO = Path(__file__).resolve().parents[2]


def main(
    description: str | None,
    script: str,
    output: Path,
    render: Callable[[], str],
    *,
    what: str | None = None,
    source: str = "the diagnoses",
    detail: Callable[[], str] | None = None,
) -> int:
    """Write `output` from `render`, or with `--check` say whether it is current.

    `script` is the generator's own path (its `__file__`), named in the
    message of a stale file. `what` names what is generated where it is part
    of a file, `source` what it is generated from, and `detail` adds to the
    line printed after writing.
    """
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()

    what = what or str(output.relative_to(REPO))
    rendered = render()
    if args.check:
        if not output.exists() or output.read_text(encoding="utf-8") != rendered:
            print(
                f"{what} is stale.\n"
                f"Run {Path(script).resolve().relative_to(REPO)} and commit the "
                "result.",
                file=sys.stderr,
            )
            return 1
        print(f"{what} matches {source}")
        return 0
    output.write_text(rendered, encoding="utf-8")
    print(f"Wrote {what}{detail() if detail else ''}")
    return 0
