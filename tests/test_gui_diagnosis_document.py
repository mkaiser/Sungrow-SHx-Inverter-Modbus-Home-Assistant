"""A capability diagnosis produced by the integration, not by a terminal.

The evidence in `device-diagnosis/` is nine documents from four
houses, all of them the maintainer's or a friend's, because contributing one
meant running Python on a machine that can reach the inverter. This is the
same document, built by an integration that already has the connection.

Most of what is asserted here is about **not lying**. A document is published
and then reasoned from, sometimes months later by somebody who cannot go back
and check, so the interesting failures are the quiet ones: a real serial that
survived, a claim filed as a measurement, a refusal recorded as a timeout, or
a reading that says nothing was competing for the connection when Home
Assistant demonstrably was.
"""

from __future__ import annotations

import json
import re
from typing import Any
from unittest.mock import patch

from modbus_connection import (
    IllegalDataAddressError,
    ModbusConnectionError,
    ModbusTimeoutError,
)
from modbus_connection.mock import MockModbusUnit
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus.const import (
    CONF_ADD_DEVICES,
    CONF_DIAGNOSIS_BATTERY,
    CONF_DIAGNOSIS_COMMENT,
    CONF_DIAGNOSIS_POLLERS,
    CONF_DIAGNOSIS_PROXY,
    CONF_DIAGNOSIS_TRANSPORT,
    CONF_LEGACY_SLOT,
    CONF_MODE,
    CONF_PUBLISH_ADDRESS,
    CONF_REPORTER,
    CONF_UNIT_ID,
    DOMAIN,
    MODE_DEVICES,
    MODE_DIAGNOSTICS,
    SECTION_ADVANCED,
    SECTION_CAPABILITY_TEST,
    SECTION_DIAGNOSIS,
    SECTION_EXTERNAL,
    SECTION_PERMISSIONS,
    SECTION_POLLING,
)
from custom_components.sungrow_modbus.diagnosis_document import (
    _async_probe_words,
    async_build,
)
from custom_components.sungrow_modbus.diagnostics import (
    async_get_config_entry_diagnostics,
)
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from sungrow_modbus import (
    diagnosis_document as diagnosis,
    document_privacy,
    document_probes,
    document_sections,
    document_transport,
)

from .conftest import SERIAL

HOST = "192.168.178.35"
ENTRY_DATA = {CONF_HOST: HOST, CONF_PORT: 502, CONF_UNIT_ID: 1}


async def _async_probes(device: Any) -> dict[str, dict[str, Any]]:
    """Read every curated probe once, in the published shape."""
    raw, states = await _async_probe_words(device)
    return document_sections.capability_registers(states, raw)


async def _setup(
    hass: HomeAssistant,
    unit: MockModbusUnit,
    options: dict | None = None,
    mode: str = MODE_DEVICES,
) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN,
        data={**ENTRY_DATA, CONF_MODE: mode},
        options=options or {},
        unique_id=SERIAL,
        title="SH10RT",
    )
    entry.add_to_hass(hass)
    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit", return_value=unit
    ):
        await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    return entry


# -- what the document is ------------------------------------------------------


async def test_the_document_leads_with_what_it_is_and_who_said_what(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """The same five leading keys the committed documents carry, in order.

    `user_inputs` first among the substantive sections is the whole point of
    the format: the boundary between what a device said and what a person
    claimed is structural, rather than something a reader has to know.
    """
    entry = await _setup(hass, sungrow_unit)
    document = await async_build(hass, entry)

    assert list(document)[:5] == [
        "schema",
        "command_line",
        "read_at",
        "user_inputs",
        "ip_address_last_two_octets",
    ]
    assert document["schema"] == diagnosis.SCHEMA


async def test_a_step_the_link_lost_is_named_in_the_document(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """A section lost to the link must not read as nothing to report.

    peter_sm's tenth reading lost its pack's section after a capability test and
    said nothing, so a Sungrow SBR160 was named `battery-thirdparty`.
    """
    from modbus_connection import ModbusConnectionError

    entry = await _setup(hass, sungrow_unit)
    document = await async_build(hass, entry)
    assert "steps_lost" not in document

    with patch(
        "custom_components.sungrow_modbus.diagnosis_document._async_battery_pack",
        side_effect=ModbusConnectionError("Connection lost"),
    ):
        document = await async_build(hass, entry)

    assert document["steps_lost"] == {"battery": "ModbusConnectionError"}
    assert "battery_pack" not in document


async def test_it_says_a_tool_made_it_rather_than_printing_a_command(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """`command_line` exists to repeat a reading, and this one cannot be.

    Printing a plausible invocation would invite somebody to run it and then
    wonder why the output differs -- a scan from a terminal is taken on an
    idle inverter and this one is not.
    """
    entry = await _setup(hass, sungrow_unit)
    document = await async_build(hass, entry)

    assert document["command_line"].startswith(diagnosis.COLLECTED_BY_INTEGRATION)
    assert "probe.py" not in document["command_line"]
    assert "sungrow_diagnosis.py" not in document["command_line"]


# -- what must never be in it --------------------------------------------------


async def test_the_serial_is_a_stand_in_and_the_real_one_is_nowhere(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """The rule the whole format is built around, asserted over the text.

    Over the serialised document rather than the one field, because moving
    fields around is exactly the change that reintroduces a serial somewhere
    else -- it has reached `fields_read_individually` and a capability
    probe's raw words before now.
    """
    entry = await _setup(hass, sungrow_unit)
    document = await async_build(hass, entry)
    text = json.dumps(document)

    assert SERIAL not in text
    stand_in = document["device"]["serial_anonymized_hashed"]
    assert stand_in == document_privacy.stand_in(SERIAL)
    assert stand_in.startswith(document_privacy.STAND_IN_PREFIX)
    # `anon-` cannot occur in a Sungrow serial, which is what makes the value
    # self-describing wherever somebody copies it to.
    assert not re.search(r"\bA[0-9A-Z]{10}\b", text)


async def test_the_address_is_withheld_unless_its_owner_agreed(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """Asked for, never taken -- and a refusal is a complete document.

    The third octet is what separates one contributor's network from
    another's, which is why it is the half that gets asked about.
    """
    entry = await _setup(hass, sungrow_unit)
    document = await async_build(hass, entry)

    assert document["ip_address_last_two_octets"] == "xxx.xxx"
    assert HOST not in json.dumps(document)
    assert not re.search(r"\b\d{1,3}(\.\d{1,3}){3}\b", json.dumps(document))


async def test_the_address_tail_appears_once_permission_is_given(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """And then only the tail: two octets, never the whole address."""
    entry = await _setup(hass, sungrow_unit, {CONF_PUBLISH_ADDRESS: True})
    document = await async_build(hass, entry)

    # Zero-filled, as every terminal document is, so tails sort as text.
    assert document["ip_address_last_two_octets"] == "178.035"
    assert HOST not in json.dumps(document)


async def test_the_6100_signal_uses_the_terminal_diagnoses_words(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """`answered` or a failure, never a probe state such as `present`.

    The corpus says `answered`, and `doc/compatibility.md` groups by the
    verdict this decides -- so a sentinel answer read as "not reached" put a
    cable-connected inverter behind a dongle.
    """
    entry = await _setup(hass, sungrow_unit)
    connection = (await async_build(hass, entry))["connection"]

    assert connection["winet_restricted_block_6100"] in {
        "answered",
        "refused",
        "no answer",
    }


async def test_readings_mean_what_they_mean_in_a_terminal_diagnosis(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """One key, one meaning, whichever producer wrote the document.

    The committed corpus is the terminal diagnosis's: an unavailable field is a
    None *in* `values`, and `fields_that_did_not_read` is reserved for fields
    that failed a read of their own -- which the integration never makes.
    """
    entry = await _setup(hass, sungrow_unit)
    readings = (await async_build(hass, entry))["readings"]

    assert set(readings) == {"values", "components_that_did_not_answer"}
    device = next(iter(entry.runtime_data.coordinators.values())).device
    assert set(readings["values"]) == {
        name for name in device.field_names if document_privacy.publishable(name)
    }


async def test_a_probe_that_names_a_serial_publishes_no_words(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """The failure that actually happened, kept from happening again.

    A wallbox's serial reached a published document as raw words, the first
    four characters of it. The state of a probe is what a capability needs;
    the value never was.
    """
    entry = await _setup(hass, sungrow_unit)
    device = next(iter(entry.runtime_data.coordinators.values())).device

    with patch.object(
        document_probes,
        "PROBES",
        (("wallbox serial", "input", 4989, 2, "model"),),
    ):
        probes = await _async_probes(device)

    assert probes["wallbox serial"]["state"] == "present"
    assert "values" not in probes["wallbox serial"]


# -- what an answer means ------------------------------------------------------


async def test_a_refusal_and_a_timeout_are_recorded_differently() -> None:
    """The distinction this project puts in `layout.py` decisions.

    An exception 0x02 is the device saying the register is not there. A
    timeout says only that nothing came back -- from this end a silent
    inverter and a tunnel that lost the answer look identical -- so it is
    evidence about the link and not about the register. Collapsing the two
    would put a guess into the layout table.
    """

    class Device:
        """Answers, refuses and times out, one probe each."""

        async def async_read_words(self, space, address, count):
            if address == 4999:
                return [0x0E00] * count
            if address == 5014:
                raise IllegalDataAddressError(message="no such register")
            raise ModbusTimeoutError("Response timeout after 10.0 seconds")

    with patch.object(
        document_probes,
        "PROBES",
        (
            ("device type code (5000)", "input", 4999, 1, "model"),
            ("MPPT3 voltage", "input", 5014, 1, "mppt"),
            ("meter phase A voltage (5741)", "input", 5740, 1, "meter"),
        ),
    ):
        probes = await _async_probes(Device())

    assert probes["device type code (5000)"]["state"] == "present"
    assert probes["MPPT3 voltage"]["state"] == "refused"
    assert probes["meter phase A voltage (5741)"]["state"] == "no answer"


async def test_a_download_does_not_ask_what_the_firmware_never_answers(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """13250 on 51.05 costs a proxy its timeout, and the running poll with it (#813)."""
    label = document_probes.FIRMWARE_BLOCK_LABEL
    entry = await _setup(hass, sungrow_unit)
    document = (await async_get_config_entry_diagnostics(hass, entry))["diagnosis"]
    assert label in document["capability_probes"]

    device = entry.runtime_data.coordinator_for("fast_input").device
    device.slowest_input.sungrow_version_1 = "SAPPHIRE-H_01011.51.05"
    asked: list[int] = []
    read = sungrow_unit.read_input_registers

    async def recording(address: int, count: int) -> list[int]:
        asked.append(address)
        return await read(address, count)

    with patch.object(sungrow_unit, "read_input_registers", recording):
        document = (await async_get_config_entry_diagnostics(hass, entry))["diagnosis"]
    assert asked
    assert 13249 not in asked
    # Absent, which says the question was not asked; not "no answer".
    assert label not in document["capability_probes"]


async def test_the_unavailable_sentinel_is_not_a_reading(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """0xFFFF is the specification saying the measuring point is not there."""

    class Device:
        async def async_read_words(self, space, address, count):
            return [0xFFFF] * count

    with patch.object(
        document_probes, "PROBES", (("MPPT4 voltage", "input", 5114, 1, "mppt"),)
    ):
        probes = await _async_probes(Device())

    assert probes["MPPT4 voltage"]["state"] == "unavailable"


async def test_every_curated_probe_is_attempted(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """All of them, with a state each.

    The labels are part of the published format -- `doc/compatibility.md` is
    keyed on them -- so a missing one silently unrelates this reading from
    every earlier one rather than showing up as an error.
    """
    entry = await _setup(hass, sungrow_unit)
    document = await async_build(hass, entry)

    probes = document["capability_probes"]
    assert set(probes) == {label for label, *_ in document_probes.PROBES}
    known = {state.value for state in document_probes.State}
    assert all(entry["state"] in known for entry in probes.values())


async def test_the_transport_verdict_follows_the_6100_probe(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """Register 6100 is the only reliable transport signal there is.

    And no round-trip time beside it: that describes the path from whoever
    read, not how the inverter is attached.
    """
    entry = await _setup(hass, sungrow_unit)
    document = await async_build(hass, entry)

    answered = document["capability_probes"]["PV power of today (6100, direct-only)"][
        "state"
    ]
    module = document["connection"]["communication_module_firmware"]
    assert document["connection"]["verdict"] == document_transport.transport_verdict(
        answered_6100=answered == "present", module_named=bool(module)
    )
    assert (
        document["connection"]["wifi_or_ethernet"]
        == document_transport.WIFI_OR_ETHERNET
    )
    assert "latency_ms" not in document["connection"]


# -- honesty about the circumstances -------------------------------------------


async def test_it_admits_home_assistant_was_polling_throughout(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """Because it was, and a silent document would read as an idle machine.

    This project *discards* readings taken under contention -- four were
    thrown away for it -- so a document that did not say would be worth less
    than one that does, not more.
    """
    entry = await _setup(hass, sungrow_unit)
    document = await async_build(hass, entry)

    contention = document["contention"]
    assert "Home Assistant" in contention["polled_by"]
    assert contention["components"] > 0
    assert contention["coordinators_paused"] is False
    assert "not run" in contention["block_read_test"]
    # The download never runs it: somebody is waiting on that button.
    assert "block_read_test" not in document


async def test_the_contention_note_is_a_measurement_not_testimony(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """It is filed outside `user_inputs`, where the readings live.

    The integration knows what it was doing; nobody typed it. Putting it in
    the claims section would be the mirror image of the mistake the section
    exists to prevent.
    """
    entry = await _setup(hass, sungrow_unit)
    document = await async_build(hass, entry)

    assert "contention" not in document["user_inputs"]
    assert "contention" in document


async def test_the_testimony_defaults_to_empty_rather_than_to_a_guess(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """Empty means the question was not put, which is a real answer.

    Distinct from `unknown`, where it was put and the owner did not know --
    the format has kept those apart since schema 7 and collapsing them would
    turn silence into testimony.
    """
    entry = await _setup(hass, sungrow_unit)
    document = await async_build(hass, entry)

    claims = document["user_inputs"]
    assert claims["reporter"] == "anonymous"
    assert claims["transport"] == ""
    assert claims["modbus_proxy"] == ""
    assert claims["battery"] == ""
    assert claims["other_pollers"] == ""


async def test_the_testimony_is_published_when_it_is_given(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """And the values are the format's own keys, not their labels.

    `doc/compatibility.md` groups readings by these keys, so a document
    storing the human wording would not be comparable with any other.
    """
    entry = await _setup(
        hass,
        sungrow_unit,
        {
            CONF_REPORTER: "somebody",
            CONF_DIAGNOSIS_TRANSPORT: "winet_lan",
            CONF_DIAGNOSIS_PROXY: "no",
            CONF_DIAGNOSIS_BATTERY: "SBR096",
            CONF_DIAGNOSIS_POLLERS: "nothing else",
            CONF_DIAGNOSIS_COMMENT: "a cluster of two",
        },
    )
    document = await async_build(hass, entry)

    assert document["user_inputs"] == {
        "reporter": "somebody",
        "comment": "a cluster of two",
        "battery": "SBR096",
        "transport": "winet_lan",
        "modbus_proxy": "no",
        "other_pollers": "nothing else",
        # Empty because this entry was never asked. The format has always
        # kept that apart from an answer, and a new field arriving must not
        # turn every older entry's silence into a "no".
        "other_inverter": "",
        "other_inverter_detail": "",
    }
    assert document["user_inputs"]["transport"] in document_transport.TRANSPORT_CLAIMS
    assert document["user_inputs"]["modbus_proxy"] in document_transport.PROXY_CLAIMS


async def test_the_firmware_block_carries_all_five_names(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """Named as the format names them, so two documents can be compared."""
    entry = await _setup(hass, sungrow_unit)
    document = await async_build(hass, entry)

    assert set(document["firmware"]) == {
        name for name, *_ in document_probes.FIRMWARE_STRINGS
    }


# -- delivery ------------------------------------------------------------------


async def test_diagnostics_carries_the_document(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """The delivery mechanism, which is a button that already exists."""
    entry = await _setup(hass, sungrow_unit)
    report = await async_get_config_entry_diagnostics(hass, entry)

    assert report["diagnosis"]["schema"] == diagnosis.SCHEMA
    assert SERIAL not in json.dumps(report["diagnosis"])


async def test_diagnostics_survives_a_diagnosis_that_raises(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """Diagnostics is what you download when things are already broken.

    A diagnosis that failed and took the whole report with it would remove the
    thing the user came for at exactly the moment they need it.
    """
    entry = await _setup(hass, sungrow_unit)

    with patch(
        "custom_components.sungrow_modbus.diagnostics.async_build",
        side_effect=ModbusConnectionError("the link went away"),
    ):
        report = await async_get_config_entry_diagnostics(hass, entry)

    assert "the link went away" in report["diagnosis"]["error"]
    # The rest of the report is still there, which is the point.
    assert report["capabilities"]["resolved"]
    assert report["polling"]


ANSWERS = {
    CONF_REPORTER: "a contributor",
    CONF_DIAGNOSIS_TRANSPORT: "direct_lan",
    CONF_DIAGNOSIS_PROXY: "no",
    CONF_DIAGNOSIS_POLLERS: "",
    CONF_DIAGNOSIS_BATTERY: "",
    CONF_DIAGNOSIS_COMMENT: "",
    CONF_PUBLISH_ADDRESS: False,
}


@pytest.mark.parametrize(
    "field", ["schema", "device", "firmware", "connection", "readings"]
)
async def test_the_sections_a_reader_needs_are_all_present(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit, field: str
) -> None:
    """Each one answers a question the others cannot."""
    entry = await _setup(hass, sungrow_unit)
    document = await async_build(hass, entry)

    assert field in document


# -- the diagnostics-only entry ------------------------------------------------


async def test_the_flow_opens_on_the_wiring(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """It does not ask what the entry is for: there is only one answer.

    Kept here, where the diagnostics entry is tested, because this is the
    file that would notice that question coming back -- `tests/
    test_one_setup_path.py` owns the rest of that story.
    """
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": "user"}
    )

    assert result["type"] is FlowResultType.MENU
    assert set(result["menu_options"]) == {"search", "manual"}


async def test_a_diagnostics_entry_creates_no_entities(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """The whole point: connected and identified, with nothing added.

    A contributor who wants to send a reading has not asked for 198 entities
    in their registry, and creating them would also make the entry a
    migration question in disguise.
    """
    entry = await _setup(hass, sungrow_unit, mode=MODE_DIAGNOSTICS)

    assert entry.state is ConfigEntryState.LOADED
    assert not [
        state
        for state in hass.states.async_all()
        if state.entity_id.endswith("_load_power")
    ]
    assert hass.states.get("sensor.sh10rt_total_pv_input_power") is None
    # But it is polling, which is what a diagnosis needs.
    assert entry.runtime_data.coordinators


async def test_a_diagnostics_entry_still_produces_a_document(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """Which is the only reason it exists.

    The diagnostics download hangs off the config entry rather than off any
    entity, so having none costs nothing here.
    """
    entry = await _setup(hass, sungrow_unit, mode=MODE_DIAGNOSTICS)
    report = await async_get_config_entry_diagnostics(hass, entry)

    assert report["diagnosis"]["schema"] == diagnosis.SCHEMA
    assert report["diagnosis"]["capability_probes"]


# --- the options page, which only collects testimony -----------------------
#
# The diagnosis runs from the device page, so what is asserted here is narrow:
# the page saves what a person typed, and it says what has already been
# measured so nobody answers a question the integration answered itself.


def _options(**sections: dict) -> dict:
    """Build a full options submission, overriding one section at a time."""
    payload: dict = {
        SECTION_POLLING: {},
        SECTION_PERMISSIONS: {},
        SECTION_EXTERNAL: {},
        SECTION_ADVANCED: {},
        SECTION_DIAGNOSIS: {},
        SECTION_CAPABILITY_TEST: {},
    }
    payload.update(sections)
    return payload


async def test_the_options_page_records_the_testimony(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """Reachable after setup, because a contributor decides to help later."""
    entry = await _setup(hass, sungrow_unit)

    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "init"

    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit",
        return_value=sungrow_unit,
    ):
        result = await hass.config_entries.options.async_configure(
            result["flow_id"], _options(diagnosis=ANSWERS)
        )
        await hass.async_block_till_done()

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options[CONF_REPORTER] == "a contributor"
    assert entry.options[CONF_DIAGNOSIS_TRANSPORT] == "direct_lan"


async def test_saving_the_page_does_not_read_the_inverter(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """Submitting testimony is not the same act as producing a document.

    Conflating them costs the contributor the choice: on a slow link, saving
    three text fields would take a quarter of an hour behind a modal that
    cannot be left. The page saves; the button reads.
    """
    entry = await _setup(hass, sungrow_unit)

    result = await hass.config_entries.options.async_init(entry.entry_id)
    with (
        patch(
            "custom_components.sungrow_modbus.entry_setup.async_get_unit",
            return_value=sungrow_unit,
        ),
        patch(
            "custom_components.sungrow_modbus.diagnosis.DiagnosisRunner.async_start"
        ) as run,
    ):
        await hass.config_entries.options.async_configure(
            result["flow_id"], _options(diagnosis=ANSWERS)
        )
        await hass.async_block_till_done()

    assert not run.called


async def test_the_page_says_what_has_already_been_measured(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """So nobody is asked a question the integration answered itself.

    Cable against dongle is settled by register 6100, 9 times out of 9. What
    the owner adds is the half no register reaches.
    """
    entry = await _setup(hass, sungrow_unit)

    result = await hass.config_entries.options.async_init(entry.entry_id)

    measured = result["description_placeholders"]["diagnosis"]
    assert "SH10RT" in measured
    assert "6100" in measured


async def test_a_fitted_dongle_is_not_read_as_a_dongle_in_the_path(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """A house can have a dongle screwed to the wall *and* a cable in use.

    This page keyed the question on register 13265 -- the communication
    module's firmware version -- while its own docstring claimed 6100. 13265
    names the module that is **fitted**; only 6100 says which path this
    endpoint is, because Sungrow does not forward that block through a
    dongle.

    gerd's committed diagnosis is the counter-example and it is in this
    repository: `transport: direct_lan`, `6100: answered` and
    `WINET-SV200.001.00.P043`, all in one document, with the owner's note
    saying "it reports the module that is fitted, not the module in use".
    Keyed on 13265 this page told him he was behind a dongle -- and it is
    this prose that steers `diagnosis_transport`, which is published and feeds
    `doc/compatibility.md`.
    """
    # A dongle is fitted and names itself, and 6100 answers: a cable.
    for offset, word in enumerate([0x5749, 0x4E45, 0x542D, 0x5356, 0x3230]):
        sungrow_unit.input[13264 + offset] = word
    sungrow_unit.input[6099] = 1234
    sungrow_unit.input[6100] = 0

    entry = await _setup(hass, sungrow_unit)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    measured = result["description_placeholders"]["diagnosis"]

    assert "its own LAN port" in measured
    # The fitted module is still reported -- an owner who can see a dongle on
    # the wall needs to know we can see it too, or a correct answer reads as
    # a mistake -- but as a separate fact, not as the route.
    assert "is fitted" in measured
    assert "is in the path" not in measured


async def test_a_refused_6100_is_a_dongle_and_a_lost_read_is_neither(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """Same three answers as the capability test's probe, for the same reason.

    A refusal is the transport answering. A dropped read is not, and saying
    "dongle" on one puts a guess into a published field.
    """
    from modbus_connection import IllegalDataAddressError, ModbusConnectionError

    entry = await _setup(hass, sungrow_unit)

    sungrow_unit.fail_read(
        6099, IllegalDataAddressError(message="exception 0x02"), register_type="input"
    )
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert "WiNet-S" in result["description_placeholders"]["diagnosis"]

    sungrow_unit.fail_read(
        6099, ModbusConnectionError("Connection lost"), register_type="input"
    )
    result = await hass.config_entries.options.async_init(entry.entry_id)
    measured = result["description_placeholders"]["diagnosis"]
    assert "could not be measured" in measured
    assert "WiNet-S" not in measured


async def test_every_sections_evidence_is_on_the_one_page(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """One form has one set of placeholders, and the sections share them.

    Each section's description quotes the measurement that makes it
    answerable -- the tier table, the load reading, the transport, the
    battery maximum. Losing one to the consolidation would leave a section
    asking for a number with nothing to check it against.
    """
    entry = await _setup(hass, sungrow_unit)

    result = await hass.config_entries.options.async_init(entry.entry_id)

    placeholders = result["description_placeholders"]
    # Each section's whole paragraph, the measurement inside it (`texts.py`).
    assert set(placeholders) >= {"polling", "external", "diagnosis", "advanced"}


async def test_a_diagnostics_entry_is_offered_a_way_to_become_a_full_one(
    hass: HomeAssistant,
    sungrow_unit: MockModbusUnit,
) -> None:
    """Otherwise it is a dead end, and the page says so first.

    It is also where the entity-ids question finally gets put -- the one
    decision the diagnostics path skipped, and the only irreversible one, so
    it is asked on a page of its own rather than folded into a section.
    """
    entry = await _setup(hass, sungrow_unit, mode=MODE_DIAGNOSTICS)

    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert CONF_ADD_DEVICES in str(result["data_schema"].schema)

    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit",
        return_value=sungrow_unit,
    ):
        await hass.config_entries.options.async_configure(
            result["flow_id"], _options(**{CONF_ADD_DEVICES: True})
        )
        await hass.async_block_till_done()

    assert entry.data[CONF_MODE] == MODE_DEVICES
    # And now the entities exist.
    assert hass.states.get("sensor.sh10rt_total_pv_input_power") is not None


async def test_promotion_with_an_undetermined_slot_explains_and_claims_nothing(
    hass: HomeAssistant,
    sungrow_unit: MockModbusUnit,
) -> None:
    """A numbered YAML slot existed and this serial matches none.

    Promotion goes ahead with device-scoped ids, after a page saying why the
    YAML package's ids are not offered, and the entry stores the slot as
    undetermined rather than as the first inverter's.
    """
    from homeassistant.helpers import entity_registry as er

    registry = er.async_get(hass)
    for suffix in ("", "_inv_2"):
        registry.async_get_or_create(
            "sensor",
            "modbus",
            f"sg_total_pv_generation{suffix}",
            suggested_object_id=f"total_pv_generation{suffix}",
        )
    entry = await _setup(hass, sungrow_unit, mode=MODE_DIAGNOSTICS)

    result = await hass.config_entries.options.async_init(entry.entry_id)
    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit",
        return_value=sungrow_unit,
    ):
        result = await hass.config_entries.options.async_configure(
            result["flow_id"], _options(**{CONF_ADD_DEVICES: True})
        )
        assert result["step_id"] == "slot_unknown"
        await hass.config_entries.options.async_configure(result["flow_id"], {})
        await hass.async_block_till_done()

    assert entry.data[CONF_MODE] == MODE_DEVICES
    assert entry.data[CONF_LEGACY_SLOT] is None
    assert hass.states.get("sensor.total_pv_generation") is None
    assert hass.states.get("sensor.sh10rt_total_pv_generation") is not None


async def test_promotion_keeps_what_was_typed_beside_the_checkbox(
    hass: HomeAssistant,
    sungrow_unit: MockModbusUnit,
) -> None:
    """Options are written when a flow *ends*, and promotion ends it elsewhere.

    So a contributor who fills in their name and ticks "add the devices" in
    one visit must not lose the name. The collected options travel to the
    promotion step and are saved by it.
    """
    entry = await _setup(hass, sungrow_unit, mode=MODE_DIAGNOSTICS)

    result = await hass.config_entries.options.async_init(entry.entry_id)
    with patch(
        "custom_components.sungrow_modbus.entry_setup.async_get_unit",
        return_value=sungrow_unit,
    ):
        await hass.config_entries.options.async_configure(
            result["flow_id"],
            _options(diagnosis=ANSWERS, **{CONF_ADD_DEVICES: True}),
        )
        await hass.async_block_till_done()

    assert entry.data[CONF_MODE] == MODE_DEVICES
    assert entry.options[CONF_REPORTER] == "a contributor"


async def test_an_ordinary_entry_is_not_offered_the_promotion(
    hass: HomeAssistant, sungrow_unit: MockModbusUnit
) -> None:
    """A checkbox that would do nothing is worse than no checkbox."""
    entry = await _setup(hass, sungrow_unit)

    result = await hass.config_entries.options.async_init(entry.entry_id)

    assert CONF_ADD_DEVICES not in str(result["data_schema"].schema)
