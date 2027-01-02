"""Talk to Sungrow inverters, batteries and wallboxes over Modbus.

A backend-neutral device library built on ``modbus-connection``: it is given a
``ModbusUnit`` and knows nothing about Home Assistant, so it can be used from
any Python program and tested without a network. The hybrid and string
inverters, the SBR battery and the wallbox each have a package of their own,
because no address means the same thing on two of them.
"""

from .battery import (
    FALLBACK_W,
    MODELS,
    BatteryModel,
    is_sungrow_capacity,
    model_for_capacity,
    power_from_bms,
)
from .const import DEVICE_TYPES, MANUFACTURER, model_for
from .device import Device, Inverter, MappedDevice
from .diagnosis import (
    CapabilityDiagnosis,
    DiagnosisSource,
    NextStep,
    Step,
    async_capability_diagnosis,
    async_decoded_readings,
    async_probe_fields,
    async_probe_siblings,
    async_probe_words,
    async_read_6100,
    async_read_field_by_field,
    async_read_firmware,
    async_read_retrying,
    failure_state,
    next_steps,
    summarise,
    word_reader,
)
from .diagnosis_document import (
    assemble_document,
    attach_capability_test,
    publish_document,
    wallbox_document,
)
from .discovery import (
    DEFAULT_PORT,
    IDENTIFY_UNITS,
    MAX_HOSTS,
    Identity,
    NetworkTooLarge,
    async_hostname,
    async_identify,
    async_sweep,
    hosts_in,
    network_of,
)
from .document_label import label_for, wallbox_label_for
from .document_probes import (
    battery_pack_unit,
    further_pack_units,
    meter_unit,
    wallbox_unit,
)
from .document_sections import (
    battery_pack_section,
    battery_readings,
    capability_registers,
    device_block,
    firmware_section,
    meter_from_dump,
    readings_section,
    wallbox_from_dump,
    wallbox_section,
)
from .document_transport import connection_block, measured_connection
from .hybrid_inverter.capabilities import (
    Capability,
    Family,
    family_for,
    known_absent,
    resolve,
)
from .hybrid_inverter.components import InverterControl
from .hybrid_inverter.derived import RUNNING_STATES, Derived
from .hybrid_inverter.device import SungrowInverter
from .hybrid_inverter.registers import COMPONENTS, DEFAULT_INTERVALS, TIER_COMPONENTS
from .identity import InverterIdentity, InverterKind, inverter_kind, inverter_model
from .model import RegisterValue, UpdateReport, present
from .string_inverter import SungrowStringInverter

__all__ = [
    "COMPONENTS",
    "DEFAULT_INTERVALS",
    "DEFAULT_PORT",
    "DEVICE_TYPES",
    "FALLBACK_W",
    "IDENTIFY_UNITS",
    "MANUFACTURER",
    "MAX_HOSTS",
    "MODELS",
    "RUNNING_STATES",
    "TIER_COMPONENTS",
    "BatteryModel",
    "Capability",
    "CapabilityDiagnosis",
    "Derived",
    "Device",
    "DiagnosisSource",
    "Family",
    "Identity",
    "Inverter",
    "InverterControl",
    "InverterIdentity",
    "InverterKind",
    "MappedDevice",
    "NetworkTooLarge",
    "NextStep",
    "RegisterValue",
    "Step",
    "SungrowInverter",
    "SungrowStringInverter",
    "UpdateReport",
    "assemble_document",
    "async_capability_diagnosis",
    "async_decoded_readings",
    "async_hostname",
    "async_identify",
    "async_probe_fields",
    "async_probe_siblings",
    "async_probe_words",
    "async_read_6100",
    "async_read_field_by_field",
    "async_read_firmware",
    "async_read_retrying",
    "async_sweep",
    "attach_capability_test",
    "battery_pack_section",
    "battery_pack_unit",
    "battery_readings",
    "capability_registers",
    "connection_block",
    "device_block",
    "failure_state",
    "family_for",
    "firmware_section",
    "further_pack_units",
    "hosts_in",
    "inverter_kind",
    "inverter_model",
    "is_sungrow_capacity",
    "known_absent",
    "label_for",
    "measured_connection",
    "meter_from_dump",
    "meter_unit",
    "model_for",
    "model_for_capacity",
    "network_of",
    "next_steps",
    "power_from_bms",
    "present",
    "publish_document",
    "readings_section",
    "resolve",
    "summarise",
    "wallbox_document",
    "wallbox_from_dump",
    "wallbox_label_for",
    "wallbox_section",
    "wallbox_unit",
    "word_reader",
]
