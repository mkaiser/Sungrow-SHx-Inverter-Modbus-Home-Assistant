"""The register dump option's text names the sweep the code runs.

Its address count and band count are written out by hand in both languages,
so a band added to `DUMP_BANDS` must change them too.
"""

import json
from pathlib import Path

from sungrow_modbus.dump import DUMP_BANDS

ROOT = Path(__file__).resolve().parents[1]
KEY = "diagnosis_register_dump"

NUMBER_WORDS = {
    "en": {17: "seventeen", 18: "eighteen", 19: "nineteen", 20: "twenty"},
    "de": {17: "siebzehn", 18: "achtzehn", 19: "neunzehn", 20: "zwanzig"},
}


def _text(language: str) -> str:
    path = ROOT / "custom_components/sungrow_modbus/translations" / f"{language}.json"
    sections = json.loads(path.read_text())["options"]["step"]["init"]["sections"]
    return sections["diagnosis"]["data_description"][KEY]


def test_sweep_text_names_the_bands_the_code_reads() -> None:
    addresses = sum(count for _table, _start, count, _what in DUMP_BANDS)
    for language, words in NUMBER_WORDS.items():
        text = _text(language)
        assert str(addresses) in text, language
        assert words[len(DUMP_BANDS)] in text, language
