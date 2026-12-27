"""An SG string inverter as a Home Assistant entry: set up, read, diagnosed.

Starting, stopping and forced startup refuse; what writes is its own capability
test (`test_sg_capability_test.py`) and, on one firmware, the power limit
(`test_sg_power_limit.py`). Its sensors
exist only where its field read a value, because tracker and phase counts
differ by model. The words are Sungrow's string-inverter protocol V1.1.53 as
an SG5.0RS would answer it.
"""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import patch

from modbus_connection import (
    IllegalDataAddressError,
    ModbusTimeoutError,
    ServerDeviceBusyError,
)
from modbus_connection.mock import MockModbusConnection
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.sungrow_modbus.const import (
    CONF_KIND,
    CONF_MODE,
    CONF_UNIT_ID,
    DOMAIN,
    KIND_STRING_INVERTER,
    MODE_DEVICES,
    MODE_DIAGNOSTICS,
)
from custom_components.sungrow_modbus.diagnosis_entities import DIAGNOSIS_ENTITIES
from custom_components.sungrow_modbus.diagnostics import (
    async_get_config_entry_diagnostics,
)
from custom_components.sungrow_modbus.string_inverter_descriptions import (
    STRING_INVERTER_DESCRIPTIONS,
)
from homeassistant.config_entries import SOURCE_USER
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr, entity_registry as er
from sungrow_modbus import SungrowStringInverter

from .conftest import SERIAL
from .sg_helpers import SG_INPUT, setup_sg


def _unique_ids(hass: HomeAssistant, entry: MockConfigEntry) -> set[str]:
    registry = er.async_get(hass)
    return {
        item.unique_id
        for item in er.async_entries_for_config_entry(registry, entry.entry_id)
    }


@pytest.mark.parametrize(
    "description", STRING_INVERTER_DESCRIPTIONS, ids=lambda d: d.key
)
def test_every_description_names_a_field_that_exists(description) -> None:
    device = SungrowStringInverter(MockModbusConnection().for_unit(1))
    assert description.field in device.field_names
    assert not description.field.endswith("_raw"), "the decoded property, not the code"
    if description.field in RENAMED:
        expected = RENAMED[description.field]
    elif description.integrated:
        # A tracker's energy integrates its power, so the two share a field.
        expected = description.field.replace("_power", "_energy")
    else:
        expected = description.field
    assert description.key == f"sg_{expected}"


#: Fields whose entity is named for something other than the field: the one
#: lifetime total reads 5144, in 0.1 kWh, under the plain name.
RENAMED = {"total_pv_generation_precise": "total_pv_generation"}


def test_there_is_one_lifetime_total() -> None:
    keys = [d.key for d in STRING_INVERTER_DESCRIPTIONS]
    fields = {d.key: d.field for d in STRING_INVERTER_DESCRIPTIONS}
    assert [k for k in keys if k.startswith("sg_total_pv_generation")] == [
        "sg_total_pv_generation"
    ]
    assert fields["sg_total_pv_generation"] == "total_pv_generation_precise"


async def test_an_sg_entry_is_its_own_device_with_only_what_answered(
    hass: HomeAssistant,
) -> None:
    """The meter is the `fast` tier's only block and refuses: the entry is up.

    A refusal is the device answering; only a tier that hears nothing fails.
    """
    entry = await setup_sg(hass)

    devices = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    assert [(d.model, d.serial_number, d.sw_version) for d in devices] == [
        ("SG5.0RS", SERIAL, "ARM_TEST_V1")
    ]
    ids = _unique_ids(hass, entry)
    for answered in ("total_dc_power", "mppt2_voltage", "phase_a_voltage"):
        assert f"{SERIAL}_sg_{answered}" in ids
    for absent in ("mppt3_voltage", "phase_b_voltage", "meter_active_power"):
        assert f"{SERIAL}_sg_{absent}" not in ids, "unavailable or refused"
    # The SG's own, every entry's connection sensor, and the diagnosis, which
    # an ordinary entry carries now as a diagnostics-only one always did.
    diagnosis = {f"{SERIAL}_{key}" for _, key in DIAGNOSIS_ENTITIES}
    assert all(
        unique_id.startswith(f"{SERIAL}_sg_")
        or unique_id == f"{SERIAL}_connection"
        or unique_id in diagnosis
        for unique_id in ids
    )
    assert hass.states.get("sensor.sg5_0rs_total_pv_input_power").state == "1890"
    assert hass.states.get("sensor.sg5_0rs_running_state").state == "run"
    assert hass.states.get("binary_sensor.sg5_0rs_fault_reported").state == "off"


async def test_a_fault_code_reports_a_fault(hass: HomeAssistant) -> None:
    await setup_sg(hass, words={**SG_INPUT, 5037: 0x5500})

    assert hass.states.get("sensor.sg5_0rs_running_state").state == "fault"
    assert hass.states.get("binary_sensor.sg5_0rs_fault_reported").state == "on"


async def test_an_sg5_0rs_gets_no_phase_or_tracker_it_lacks_from_their_zeros(
    hass: HomeAssistant,
) -> None:
    """Measured on two SG5.0RS (`results/string_inverter/`): B, C and MPPT3 read 0.

    Not the unavailable value the source promises, so a value alone would make
    entities that never move; the output type and the tracker count decide.
    """
    zeros = {5014: 0, 5015: 0, 5019: 0, 5020: 0, 5022: 0, 5023: 0}
    entry = await setup_sg(hass, words={**SG_INPUT, **zeros})

    ids = _unique_ids(hass, entry)
    assert f"{SERIAL}_sg_phase_a_voltage" in ids
    for phase in ("b", "c"):
        for quantity in ("voltage", "current"):
            assert f"{SERIAL}_sg_phase_{phase}_{quantity}" not in ids
    assert f"{SERIAL}_sg_mppt2_voltage" in ids
    assert f"{SERIAL}_sg_mppt3_voltage" not in ids, "an SG5.0RS has two trackers"


async def test_a_diagnostics_entry_diagnoses_an_sg_into_its_own_document(
    hass: HomeAssistant,
) -> None:
    entry = await setup_sg(hass, MODE_DIAGNOSTICS)
    ids = _unique_ids(hass, entry)
    assert f"{SERIAL}_diagnosis_start" in ids
    # Its own test has established checks to leave out, as a hybrid's does.
    assert f"{SERIAL}_skip_established_capability_tests" in ids
    mode = hass.states.get("select.sg5_0rs_diagnosis_mode")
    assert mode is not None
    # Its own documented test, once or repeated (`continuous._documented_tick`).
    assert mode.attributes["options"] == [
        "read_only",
        "extended",
        "extended_auto_repeat",
    ]

    device = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)[0]
    await hass.services.async_call(
        DOMAIN, "run_diagnosis", {"device_id": device.id}, blocking=True
    )
    await hass.async_block_till_done()
    # A background task, which `async_block_till_done` does not wait for.
    await entry.runtime_data.diagnosis._task

    state = entry.runtime_data.diagnosis.state
    assert state.error is None
    document = state.document
    assert document["document"] == "string_inverter"
    assert document["device"]["device_type"] == "SG5.0RS"
    assert document["firmware"] == {"arm": "ARM_TEST_V1", "dsp": "DSP_TEST_V1"}
    assert SERIAL not in str(document)
    dump = document["string_inverter"]["register_dump"]["input"]
    assert all(dump.get(str(4989 + i)) is None for i in range(10))
    assert state.fields_read == len(document["string_inverter"]["readings"]) > 0


@pytest.mark.parametrize(
    ("action", "data"),
    [
        ("start_inverter", {}),
        ("stop_inverter", {}),
        ("run_capability_test", {"forced_startup": True}),
    ],
)
async def test_an_action_on_a_hybrids_registers_refuses_an_sg(
    hass: HomeAssistant, action, data
) -> None:
    entry = await setup_sg(hass, MODE_DIAGNOSTICS)
    device = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)[0]

    with pytest.raises(HomeAssistantError) as raised:
        await hass.services.async_call(
            DOMAIN, action, {"device_id": device.id, **data}, blocking=True
        )
    assert raised.value.translation_key == "not_on_string_inverter"


async def test_the_diagnostics_download_carries_the_sg_document(
    hass: HomeAssistant,
) -> None:
    entry = await setup_sg(hass)
    report = await async_get_config_entry_diagnostics(hass, entry)

    assert report["entry"]["kind"] == KIND_STRING_INVERTER
    assert report["device"]["model"] == "SG5.0RS"
    assert report["diagnosis"]["document"] == "string_inverter"
    assert SERIAL not in str(report)


async def test_the_config_flow_records_an_sg_and_skips_the_battery(
    hass: HomeAssistant,
) -> None:
    """Typed by hand: the identity probe answers, and the type code is an SG's."""
    probed = SimpleNamespace(serial_number=SERIAL, device_type_code=0x2606, model=None)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "manual"}
    )
    with (
        patch(
            "custom_components.sungrow_modbus.config_flow_probes.async_probe",
            return_value=(probed, True, None),
        ),
        patch(
            "custom_components.sungrow_modbus.config_flow_probes.async_probe_unit_247",
            return_value=None,
        ),
        # The entry is created by this same call now, so setup has to be held
        # off here rather than a step later.
        patch("custom_components.sungrow_modbus.async_setup_entry", return_value=True),
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_HOST: "192.0.2.50", CONF_PORT: 502, CONF_UNIT_ID: 1},
        )
        await hass.async_block_till_done()
    # Straight to the entry: an SG was never in the YAML package, so there
    # are no ids to take over and nothing left to ask.
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "SG5.0RS"
    assert result["data"][CONF_KIND] == KIND_STRING_INVERTER
    assert result["data"][CONF_MODE] == MODE_DEVICES


@pytest.mark.parametrize(
    ("errors", "nothing"),
    [
        ((IllegalDataAddressError(message="undocumented block"),), False),
        ((ServerDeviceBusyError(message="busy"),), True),
        (
            (
                IllegalDataAddressError(message="x"),
                ServerDeviceBusyError(message="busy"),
            ),
            True,
        ),
        ((ModbusTimeoutError("no answer"),), True),
    ],
)
def test_a_tier_that_heard_only_busy_answers_heard_nothing(
    errors: tuple[Exception, ...], nothing: bool
) -> None:
    """A refusal is an answer; 0x06, ask me later, is not one about the block."""
    from modbus_connection.model.device import UpdateReport

    from custom_components.sungrow_modbus.coordinator import nothing_answered

    # The SG's and the iHomeManager's coordinators both ask this.
    report = UpdateReport(failed={f"block{i}": e for i, e in enumerate(errors)})
    assert nothing_answered(report) is nothing
