"""The flows' sentences come from the translation, never from the code.

A dialog's description is translated, but a placeholder is inserted as it is,
so a sentence built in code reached a German dialog in English (found
2026-11-06). `texts.py` holds the fix: every sentence the flows choose between
is a `flow_text` entry in `strings.json`, and the generator writes its German.
These tests hold the two ends together.
"""

from __future__ import annotations

import json
from pathlib import Path
import re
from unittest.mock import patch

from modbus_connection.mock import MockModbusUnit
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus import flow_entity_ids
from custom_components.sungrow_modbus.const import (
    CONF_UNIT_ID,
    DIAGNOSIS_MODE_AUTO_REPEAT,
    DOMAIN,
)
from custom_components.sungrow_modbus.testimony import async_check
from custom_components.sungrow_modbus.texts import KEY, PREFIX, Texts, async_texts
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from sungrow_modbus.diagnosis import SUMMARY_TEXTS

from .conftest import SERIAL

COMPONENT = Path(__file__).resolve().parents[1] / "custom_components" / "sungrow_modbus"
TABLE = json.loads((COMPONENT / "strings.json").read_text(encoding="utf-8"))[
    "selector"
]["flow_text"]["options"]
GERMAN = json.loads(
    (COMPONENT / "translations" / "de.json").read_text(encoding="utf-8")
)["selector"]["flow_text"]["options"]

SOURCE = "\n".join(path.read_text(encoding="utf-8") for path in COMPONENT.glob("*.py"))

#: Every `texts("key"...)` call in the integration's code.
CALLED = set(re.findall(r"""texts\(\s*["'](\w+)["']""", SOURCE))

#: Every table key the code names anywhere, which also counts a key chosen
#: through a variable (`key = "diagnosis_direct"`) or called on the table
#: directly (the repair's `(await async_texts(hass))("...")`).
#: And the inverter diagnosis's summary, which the library composes from its
#: own keys (`diagnosis_document.summarise` asks for each as `summary_<key>`).
USED = {key for key in TABLE if f'"{key}"' in SOURCE or f"'{key}'" in SOURCE} | {
    f"summary_{key}" for key in SUMMARY_TEXTS
}


def test_every_sentence_the_code_asks_for_exists() -> None:
    assert CALLED - set(TABLE) == set()


def test_no_sentence_in_the_table_is_left_unused() -> None:
    assert set(TABLE) - USED == set()


def test_every_sentence_has_its_german() -> None:
    assert set(GERMAN) == set(TABLE)


async def test_a_german_system_gets_the_german_sentence(hass: HomeAssistant) -> None:
    hass.config.language = "de"
    texts = await async_texts(hass)

    assert texts("diagnosis_direct") == GERMAN["diagnosis_direct"]


async def test_english_answers_where_a_language_has_no_translation(
    hass: HomeAssistant,
) -> None:
    hass.config.language = "fr"
    texts = await async_texts(hass)

    assert texts("diagnosis_direct") == TABLE["diagnosis_direct"]


def test_the_yaml_question_carries_values_only() -> None:
    """Found 2026-12-23: an English dialog with a German status line.

    The dialog follows the user's profile, a placeholder sentence the system's
    language. So the question hands over values alone, and what is true on
    this instance is a translated error (`texts.py`).
    """
    shown = flow_entity_ids.entity_ids_placeholders({"sensor.a"}, "Dach")

    assert shown == {
        "count": "1",
        "example": "sensor.a",
        "new_example": "sensor.dach_total_pv_input_power",
        "migration_skill": flow_entity_ids.MIGRATION_SKILL_URL,
    }
    assert flow_entity_ids.entity_ids_warnings({"sensor.a"}, sure=False) == {
        "base": "legacy_package_still_loaded",
        "entity_ids": "ids_whose",
    }


async def test_the_picker_s_rows_are_german_on_a_german_system(
    hass: HomeAssistant,
) -> None:
    """The maintainer's dialog, 2026-11-20: a German summary over English rows.

    The rows are built in code, so they follow the summary into the system's
    language rather than staying English beneath it.
    """
    from custom_components.sungrow_modbus.config_flow_schemas import _described

    from .flow_helpers import CABLE, PROXY, identified_address

    hass.config.language = "de"
    texts = await async_texts(hass)
    described = _described(
        {
            PROXY: identified_address(PROXY, direct=True, mac=None),
            CABLE: identified_address(CABLE, direct=True),
        },
        {PROXY},
        texts=texts,
    )

    proxy, cable = described[PROXY]["label"], described[CABLE]["label"]
    assert GERMAN["row_proxy_local"] in proxy
    assert GERMAN["row_route_direct"] in cable
    assert "Seriennummer" in cable
    for english in ("own LAN port", "same inverter", "serial"):
        assert english not in proxy + cable


async def test_a_notification_is_german_on_a_german_system(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """Written from a callback, so from the texts the setup loaded."""
    hass.config.language = "de"
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={CONF_HOST: "127.0.0.1", CONF_PORT: 5020, CONF_UNIT_ID: 1},
        unique_id=SERIAL,
        title="SH10RT",
    )
    entry.add_to_hass(hass)
    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit",
        return_value=sungrow_unit,
    ):
        await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    with patch(
        "homeassistant.components.persistent_notification.async_create"
    ) as notify:
        async_check(hass, entry)
        asked = notify.call_args
        entry.runtime_data.diagnosis.async_announce_start(DIAGNOSIS_MODE_AUTO_REPEAT)
        started = notify.call_args

    assert "Wie dieser Wechselrichter angebunden ist" in asked.args[1]
    assert asked.kwargs["title"] == "Fragen der Diagnose unbeantwortet: SH10RT"
    assert started.args[1].startswith(GERMAN["notice_start_auto_repeat"])
    assert started.kwargs["title"] == "Diagnose gestartet: SH10RT"


def test_a_wallbox_manager_finding_says_the_same_in_all_three_places() -> None:
    """The notification's sentence, the repair and the options-page warning.

    Three copies, because a repair and a form error are translated by the
    frontend and a notification is not (`texts.py`); none may drift. A form
    error is plain text, so it has no emphasis.
    """
    for document, table in (
        (COMPONENT / "strings.json", TABLE),
        (COMPONENT / "translations" / "de.json", GERMAN),
    ):
        strings = json.loads(document.read_text(encoding="utf-8"))
        for key in (key for key in table if key.startswith("wallbox_manager_")):
            assert strings["issues"][key]["description"] == table[key]
            assert strings["options"]["error"][key] == table[key].replace("**", "")


def _placeholders_from_texts() -> set[str]:
    """Return every placeholder the code fills with something `texts` made.

    Read from the source: the keys of each dict handed over as
    `description_placeholders` or `translation_placeholders` whose value
    mentions `texts` at all, called or passed on to a helper. A sentence
    stored in a variable first escapes it, so the convention is to build it
    in place.
    """
    import ast

    found: set[str] = set()
    for path in COMPONENT.glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if not isinstance(node, ast.keyword) or node.arg not in (
                "description_placeholders",
                "translation_placeholders",
            ):
                continue
            if not isinstance(node.value, ast.Dict):
                continue
            for key, value in zip(node.value.keys, node.value.values, strict=True):
                if isinstance(key, ast.Constant) and any(
                    isinstance(name, ast.Name) and name.id == "texts"
                    for name in ast.walk(value)
                ):
                    found.add(key.value)
    return found


def test_a_sentence_in_a_placeholder_is_its_text_s_whole() -> None:
    """Found 2026-12-23: an English dialog with a German line inside it.

    The frontend translates a description into the profile's language and
    inserts a placeholder as it is, and `texts` speaks the system's. So a
    placeholder filled from `texts` may only be a description on its own --
    the whole block in one language -- never part of a translated one.
    """
    strings = (COMPONENT / "strings.json").read_text(encoding="utf-8")
    texts_of = [
        value for value in re.findall(r'"((?:[^"\\]|\\.)*)"', strings) if "{" in value
    ]
    placeholders = _placeholders_from_texts()

    assert placeholders, "the scan found nothing: it no longer reads the code"
    for name in placeholders:
        inside = [text for text in texts_of if "{" + name + "}" in text]
        assert inside, name
        assert all(text == "{" + name + "}" for text in inside), (name, inside)


def _german() -> Texts:
    """Return the sentences as a German Home Assistant holds them."""
    component = Path(__file__).resolve().parents[1] / "custom_components/sungrow_modbus"

    def table(name: str) -> dict[str, str]:
        options = json.loads((component / name).read_text(encoding="utf-8"))
        return {
            PREFIX + key: text
            for key, text in options["selector"][KEY]["options"].items()
        }

    return Texts(table("translations/de.json"), table("strings.json"))


def test_a_devices_summary_and_a_repairs_stop_are_in_the_owners_language() -> None:
    """A notification or a repair is not German around an English sentence."""
    from custom_components.sungrow_modbus import device_diagnosis, repairs

    german = _german()
    wallbox = device_diagnosis.wallbox_summary(german, {"wallbox": {"readings": {}}})
    micro = device_diagnosis.micro_inverter_summary(
        german, {"micro_inverter": {"unit": 1, "masked_text": ["a"]}}
    )
    logger = device_diagnosis.unit_247_summary(
        german, {"document": "logger", "logger": {"port": 502}}
    )
    stopped = repairs.documented_settings(
        german, {"raw": {}, "touched": [], "stopped_at": 1.0}
    )

    assert "Platzhalter" in wallbox
    assert "Unit 1" in micro
    assert "1 weitere Textfelder" in micro
    assert "**Logger** an Unit 247, Port 502" in logger
    assert stopped == "- Start/Stopp: Das Gerät ist möglicherweise noch gestoppt"
    for text in (wallbox, micro, logger, stopped):
        assert "serial number" not in text
        assert "stopped" not in text


def _every_summary_line() -> dict:
    """Return an inverter document that brings every kind of summary line."""
    return {
        "device": {"serial_anonymized_hashed": "anon-123456"},
        "connection": {"verdict": "direct to the inverter's LAN port"},
        "capability_probes": {"one": {"state": "present"}},
        "firmware": {"inverter": "SAPPHIRE-H_B001.V000.P020"},
        "readings": {"values": {"power": 1}},
        "user_inputs": {"other_inverter": "yes", "other_inverter_detail": "Fronius"},
        "register_dump": {"5000": [1]},
        "block_read_test": {
            "answered": [1],
            "never_answered": [2],
            "intermittent": [3],
        },
        "battery_pack": {"readings": {"values": {"soc": 1}}},
        "wallbox": {"readings": {}},
        "features": [
            {"feature": "pv_cut", "name": "Cut PV generation", "state": "readable"},
            {"feature": "clock", "name": "Inverter clock", "state": "not read"},
        ],
    }


def test_the_inverters_summary_is_in_the_owners_language() -> None:
    """The bullets of a finished diagnosis read in the paragraphs' language."""
    from custom_components.sungrow_modbus.diagnosis_document import summarise
    from sungrow_modbus.diagnosis import summarise as in_english

    document = _every_summary_line()
    german = summarise(_german(), document)

    assert "Direkt über den LAN-Anschluss" in german
    assert "lesbar: PV-Erzeugung abschalten" in german
    assert "nicht gelesen: Uhr des Wechselrichters" in german
    assert "`anon-123456`" in german
    assert "Fronius" in german
    # The firmware line is the same in both: a version and a word both share.
    shared = set(in_english(document).splitlines()) & set(german.splitlines())
    assert shared == {"- Firmware `SAPPHIRE-H_B001.V000.P020`."}


def test_the_summarys_english_is_the_terminals() -> None:
    """Home Assistant's English summary is the terminal diagnosis's, word for word.

    The library holds the terminal's sentences; `strings.json` holds Home
    Assistant's. One wording changed in only one of them would tell the same
    reading two ways.
    """
    assert {key: TABLE.get(f"summary_{key}") for key in SUMMARY_TEXTS} == (
        SUMMARY_TEXTS
    )
