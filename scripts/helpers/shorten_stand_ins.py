#!/usr/bin/env python3
"""Cut the stand-ins of a diagnosis from an older version to today's length.

A stand-in was once as long as its serial; today's is its first six digits
(`sungrow_modbus.document_privacy.shortened`). A document made by a diagnosis
older than that change still arrives with the long form, in its text and in
its file name. The ingest runs this on such a file before committing it, the
one edit a raw document gets:

    python scripts/helpers/shorten_stand_ins.py <file> [<file> ...]

Each file is rewritten in place and renamed where its name carries a
stand-in; the new path is printed. A file with nothing to cut is left alone.
"""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from sungrow_modbus.document_privacy import shortened


def shorten(path: Path) -> Path:
    """Cut the stand-ins in one file's text and name; return where it is now."""
    text = path.read_text(encoding="utf-8")
    cut = shortened(text)
    if cut != text:
        path.write_text(cut, encoding="utf-8")
    target = path.with_name(shortened(path.name))
    if target != path:
        if target.exists():
            raise FileExistsError(f"{target} is there already")
        path.rename(target)
    return target


def main() -> int:
    """Shorten every file named on the command line."""
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("files", nargs="+", type=Path, metavar="file")
    for path in parser.parse_args().files:
        print(shorten(path))
    return 0


if __name__ == "__main__":
    sys.exit(main())
