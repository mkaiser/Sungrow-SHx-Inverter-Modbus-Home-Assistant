"""Tests for the backend-neutral diagnosis consumer API."""

from importlib.metadata import version
import json

from modbus_connection import (
    IllegalDataAddressError,
    ModbusExceptionError,
    ModbusTimeoutError,
    ServerDeviceBusyError,
    ServerDeviceFailureError,
)
import pytest

from sungrow_modbus import (
    assemble_document,
    attach_capability_test,
    battery_pack_section,
    capability_registers,
    connection_block,
    diagnosis_document,
    document_probes,
    measured_connection,
    publish_document,
    readings_section,
    wallbox_section,
)
from sungrow_modbus.battery import PACK_VOLTAGE
from sungrow_modbus.device import LINK_BACK_ASKS
from sungrow_modbus.diagnosis import (
    NextStep,
    async_probe_fields,
    async_probe_words,
    async_read_retrying,
    failure_state,
    next_steps,
    summarise,
)
from sungrow_modbus.document_privacy import publishable
from sungrow_modbus.ihomemanager.document import document as ihomemanager_document
from sungrow_modbus.logger.document import document as logger_document
from sungrow_modbus.micro_inverter.document import document as micro_inverter_document
from sungrow_modbus.string_inverter.document import document as string_inverter_document


def test_next_steps_are_structured_and_document_derived() -> None:
    document = {
        "connection": {"verdict": "through a communication module (WiNet-S)"},
        "capability_probes": {"one": {"state": "present"}},
        "firmware": {},
        "block_read_test": {
            "never_answered": [{"component": "meter", "register": 5741}],
            "intermittent": [{"component": "battery"}],
        },
        "user_inputs": {"other_inverter": "yes"},
    }

    steps = next_steps(document)

    assert all(isinstance(step, NextStep) for step in steps)
    assert [step.key for step in steps] == [
        "block-read-failure",
        "contention",
        "direct-transport-check",
        "firmware-missing",
        "external-inverter",
    ]
    assert "5741" in steps[0].detail


def test_summary_does_not_require_home_assistant() -> None:
    document = {
        "device": {"serial_anonymized_hashed": "anon-123"},
        "connection": {"verdict": "direct to the inverter's LAN port"},
        "capability_probes": {"probe": {"state": "present"}},
        "firmware": {"inverter": "V1.2.3"},
        "readings": {"values": {"power": 100}},
    }

    text = summarise(document)

    assert "1 registers probed" in text
    assert "anon-123" in text
    assert "V1.2.3" in text


@pytest.mark.asyncio
async def test_async_read_retrying_is_configurable_and_retries_failures() -> None:
    attempts = 0

    async def read(address: int, count: int) -> list[int]:
        nonlocal attempts
        attempts += 1
        if attempts < 3:
            raise ModbusTimeoutError
        return [address, count]

    assert await async_read_retrying(read, 10, 2, delay=0) == [10, 2]
    assert attempts == 3


@pytest.mark.asyncio
async def test_async_read_retrying_raises_a_refusal_at_once() -> None:
    """A refusal is the device answering; retried, a timeout could bury it."""
    errors = [IllegalDataAddressError(), ModbusTimeoutError()]
    attempts = 0

    async def read(address: int, count: int) -> list[int]:
        nonlocal attempts
        attempts += 1
        raise errors[attempts - 1]

    with pytest.raises(IllegalDataAddressError):
        await async_read_retrying(read, 10, 2, delay=0)
    assert attempts == 1


@pytest.mark.asyncio
async def test_async_read_retrying_retries_busy() -> None:
    """0x06 is an answer that settles nothing, so it is asked again."""
    attempts = 0

    async def read(address: int, count: int) -> list[int]:
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            raise ServerDeviceBusyError
        return [address, count]

    assert await async_read_retrying(read, 10, 2, delay=0) == [10, 2]
    assert attempts == 2


@pytest.mark.asyncio
async def test_async_read_retrying_retries_a_busy_dongle_s_0x04() -> None:
    """Through a WiNet-S other clients poll, 0x04 comes and goes."""
    attempts = 0

    async def read(address: int, count: int) -> list[int]:
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            raise ServerDeviceFailureError
        return [address, count]

    assert await async_read_retrying(read, 10, 2, delay=0) == [10, 2]
    assert attempts == 2


def test_an_answer_that_settles_nothing_is_not_a_refusal() -> None:
    assert failure_state(ServerDeviceBusyError()) == "no answer"
    assert failure_state(ServerDeviceFailureError()) == "no answer"


def test_failure_state_distinguishes_refusal_from_no_answer() -> None:
    assert failure_state(ModbusExceptionError.from_code(2)) == "refused"
    assert failure_state(TimeoutError()) == "no answer"
    assert failure_state(ModbusTimeoutError()) == "no answer"


def test_connection_block_uses_the_shared_transport_verdict() -> None:
    direct = connection_block("answered", None)
    module = connection_block("refused", "V1.2.3")
    unknown = connection_block("no answer", None)

    assert direct["verdict"] == "direct to the inverter's LAN port"
    assert "communication module" in str(module["verdict"])
    assert str(unknown["verdict"]).startswith("not determined")


def test_publishable_is_case_insensitive_and_blocks_serial_names() -> None:
    assert publishable("battery voltage")
    assert not publishable("Sungrow inverter serial")
    assert not publishable("WALLBOX_SERIAL")


def test_capability_registers_never_publish_serial_values() -> None:
    result = capability_registers(
        {"battery voltage": "present", "wallbox serial": "present"},
        {"battery voltage": [123], "wallbox serial": [16689, 12851]},
    )
    assert result["battery voltage"]["values"] == [123]
    assert "values" not in result["wallbox serial"]


def test_assemble_document_keeps_common_privacy_shape() -> None:
    document = assemble_document(
        command_line="home assistant diagnostics",
        read_at="2026-10-15T12:00:00Z",
        user_inputs={"reporter": "anonymous"},
        host="192.168.178.35",
        device_type_code="0x0E03",
        output_type=1,
        serial="A123456789",
        firmware={"inverter": "V1"},
        connection={"verdict": "direct"},
        readings={"values": {}},
        capability_probes={},
    )
    assert document["ip_address_last_two_octets"] == "178.035"
    assert document["lan_address"] == "192.168.178.35"
    assert document["device"]["serial_anonymized_hashed"].startswith("anon-")
    assert document["library_version"] == version("sungrow-modbus")


@pytest.mark.parametrize(
    ("build", "section"),
    [
        (diagnosis_document.wallbox_document, {"wallbox": {}}),
        (ihomemanager_document, {"ihomemanager": {}}),
        (logger_document, {"logger": {}}),
        (micro_inverter_document, {"micro_inverter": {}}),
        (
            string_inverter_document,
            {"string_inverter": {}, "device": {}, "firmware": {}},
        ),
    ],
)
def test_every_document_names_the_release_that_wrote_it(build, section) -> None:
    """A finding is tied to the code that read it, whichever device it is."""
    document = build(
        command_line="home assistant diagnostics",
        read_at="2026-10-15T12:00:00Z",
        user_inputs={},
        host="192.168.178.35",
        connection={},
        **section,
    )
    assert list(document)[:2] == ["schema", "library_version"]
    assert document["library_version"] == version("sungrow-modbus")


def test_measured_connection_excludes_owner_testimony() -> None:
    assert measured_connection(
        {"reported_by_hand": "direct_lan", "verdict": "direct"}
    ) == {"verdict": "direct"}


def test_publish_document_adds_optional_privacy_safe_sections() -> None:
    document = publish_document(
        {
            "read_at": "2026-10-15T12:00:00Z",
            "connection": {"reported_by_hand": "direct_lan", "verdict": "direct"},
            "firmware": {"inverter": "V1"},
            "readings": {"values": {"power": 123}},
            "registers": {"wallbox serial": [16689, 12851]},
            "register_dump": {"21200": [16689, 12851]},
            "block_read_test": {"status": "pass"},
        },
        {
            "device_type_code": 0x0E03,
            "output_type": 1,
            "registers": {"wallbox serial": "present"},
        },
        command_line="probe.py capabilities <host>",
        host="192.168.178.35",
        user_inputs={"reporter": "anonymous"},
        serial="A123456789",
    )
    assert document["connection"] == {"verdict": "direct"}
    assert "values" not in document["capability_probes"]["wallbox serial"]
    assert document["block_read_test"] == {"status": "pass"}


def _assembled(**sections: object) -> dict:
    return assemble_document(
        command_line="home assistant diagnostics",
        read_at="2026-10-15T12:00:00Z",
        user_inputs={"reporter": "anonymous"},
        host="192.168.178.35",
        device_type_code="0x0E03",
        output_type=1,
        serial="A123456789",
        firmware={"inverter": "V1"},
        connection={"reported_by_hand": "direct_lan", "verdict": "direct"},
        readings={"values": {}},
        capability_probes={},
        **sections,
    )


def test_both_producers_get_one_section_order() -> None:
    """Home Assistant's `contention` sits after the probes, before the rest."""
    document = _assembled(
        contention={"polled_by": "this Home Assistant, throughout"},
        register_dump={"identity": {"4950": [1, 2]}},
        wallbox={"unit": 3},
        block_read_test={"status": "pass"},
        battery_pack={"unit": 200, "readings": {"values": {"soc": 50}}},
        capability_test={"verdict": "pass"},
    )
    keys = list(document)
    assert keys[keys.index("capability_probes") :] == [
        "capability_probes",
        "contention",
        "register_dump",
        "wallbox",
        "block_read_test",
        "battery_pack",
        "capability_test",
        "features",
    ]
    # Testimony never reaches the measured section, whoever the caller is.
    assert document["connection"] == {"verdict": "direct"}


def test_a_pack_with_no_value_read_is_left_out() -> None:
    document = _assembled(
        battery_pack={
            "unit": 200,
            "readings": {"values": {}, "components_that_did_not_answer": ["pack"]},
        }
    )
    assert "battery_pack" not in document


def test_a_capability_test_block_carrying_the_serial_is_refused() -> None:
    with pytest.raises(ValueError, match="carries the serial"):
        _assembled(capability_test={"note": "A123456789"})

    document = _assembled()
    with pytest.raises(ValueError, match="carries the serial"):
        attach_capability_test(document, {"note": "A123456789"}, serial="A123456789")
    assert "capability_test" not in document
    attach_capability_test(document, {"verdict": "pass"}, serial="A123456789")
    assert document["capability_test"] == {"verdict": "pass"}


@pytest.mark.asyncio
async def test_async_probe_fields_returns_raw_values_and_states() -> None:
    class Unit:
        async def read_input_registers(self, address: int, count: int) -> list[int]:
            if address == 10:
                return [42] * count
            raise ModbusTimeoutError

        async def read_holding_registers(self, address: int, count: int) -> list[int]:
            return [99] * count

    raw, states = await async_probe_fields(
        Unit(),
        (
            ("answer", "input", 10, 1, "test"),
            ("missing", "input", 11, 1, "test"),
        ),
        attempts=lambda _label: 1,
    )

    assert raw == {"answer": [42]}
    assert states == {"answer": "present", "missing": "no answer"}


@pytest.mark.asyncio
async def test_async_probe_words_announces_each_probe_before_reading() -> None:
    events: list[str] = []

    async def read_words(space: str, address: int, count: int) -> list[int]:
        events.append(f"read {space} {address}")
        if space == "holding":
            raise ModbusExceptionError.from_code(2)
        return [7] * count

    raw, states = await async_probe_words(
        read_words,
        (
            ("first", "input", 10, 2, "test"),
            ("second", "holding", 20, 1, "test"),
        ),
        attempts=lambda _label: 1,
        on_probe=lambda label: events.append(f"step {label}"),
    )

    assert events == ["step first", "read input 10", "step second", "read holding 20"]
    assert raw == {"first": [7, 7]}
    assert states == {"first": "present", "second": "refused"}


class _HeldLink:
    """A proxy's link: after a question nobody answers, nothing gets through.

    `held` more questions are lost to the real timeout type, whatever they
    ask; then the device answers again.
    """

    def __init__(self, silent: set[int], held: int = 1, start_held: int = 0) -> None:
        self.silent, self.held = silent, held
        self.left = start_held
        self.asked: list[int] = []

    async def __call__(self, space: str, address: int, count: int) -> list[int]:
        self.asked.append(address)
        if self.left:
            self.left -= 1
            raise ModbusTimeoutError("no answer")
        if address in self.silent:
            self.left = self.held
            raise ModbusTimeoutError("no answer")
        return [7] * count


@pytest.mark.asyncio
async def test_a_probe_nobody_answers_does_not_cost_the_next_one_its_answer() -> None:
    """JP's document (#786): 13250 silent behind a proxy, then 6100 lost."""
    link = _HeldLink(silent={20})
    _raw, states = await async_probe_words(
        link,
        (
            ("before", "input", 10, 1, "test"),
            ("silent", "input", 20, 1, "test"),
            ("after", "input", 30, 1, "test"),
        ),
        attempts=lambda _label: 1,
    )

    assert states == {"before": "present", "silent": "no answer", "after": "present"}
    # The silent one is asked once: its silence is its answer.
    assert link.asked.count(20) == 1


@pytest.mark.asyncio
async def test_the_first_probe_is_asked_again_once_the_link_is_back() -> None:
    """What ran before the probes, the block read test, may have left it held."""
    link = _HeldLink(silent=set(), start_held=2)
    _raw, states = await async_probe_words(
        link, (("first", "input", 10, 1, "test"),), attempts=lambda _label: 1
    )

    assert states == {"first": "present"}
    assert link.asked.count(10) == 2


@pytest.mark.asyncio
async def test_a_link_that_does_not_come_back_is_waited_for_once() -> None:
    link = _HeldLink(silent=set(), start_held=10**6)
    _raw, states = await async_probe_words(
        link,
        tuple((f"p{n}", "input", 10 + n, 1, "test") for n in range(4)),
        attempts=lambda _label: 1,
    )

    assert set(states.values()) == {"no answer"}
    # Four probes and one wait: not a wait per probe.
    assert len(link.asked) == 4 + LINK_BACK_ASKS


@pytest.mark.asyncio
async def test_a_refusal_waits_for_nothing() -> None:
    asked: list[int] = []

    async def refuse(space: str, address: int, count: int) -> list[int]:
        asked.append(address)
        raise ModbusExceptionError.from_code(2)

    _raw, states = await async_probe_words(
        refuse, (("first", "input", 10, 1, "test"),), attempts=lambda _label: 1
    )

    assert states == {"first": "refused"}
    assert asked == [10]


def test_6100_is_asked_before_the_firmware_block() -> None:
    """A firmware that never answers 13250 must not cost the transport verdict."""
    labels = [probe[0] for probe in document_probes.PROBES]
    assert labels.index(document_probes.DIRECT_ONLY_LABEL) < labels.index(
        document_probes.FIRMWARE_BLOCK_LABEL
    )


class _Device:
    """A library device's field surface, with a serial among its fields."""

    def __init__(self, fields: dict[str, object]) -> None:
        self._fields = fields

    @property
    def field_names(self) -> frozenset[str]:
        return frozenset(self._fields) | {"broken"}

    def field(self, name: str) -> object:
        # What a real device raises for a name it does not hold.
        if name == "broken":
            raise AttributeError(name)
        return self._fields[name]


def test_readings_section_keeps_unavailable_values_and_failed_components() -> None:
    device = _Device({"b_power": 5, "a_voltage": None, "serial_number": "A123456789"})

    assert readings_section(device, ["meter", "battery"]) == {
        "values": {"a_voltage": None, "b_power": 5},
        "components_that_did_not_answer": ["battery", "meter"],
    }


def test_readings_section_names_what_individual_reads_recovered_and_missed() -> None:
    device = _Device({"b_power": 5, "a_voltage": None})

    report = readings_section(
        device,
        ["meter"],
        salvaged={"a_voltage": 230.1, "b_power": 9, "inverter_serial": "A123456789"},
        unreadable=["c_current", "serial_words"],
    )

    # Recovered values fill gaps only; the component read wins where it had one.
    assert report["values"] == {"a_voltage": 230.1, "b_power": 5}
    assert report["fields_read_individually"] == ["a_voltage", "b_power"]
    assert report["fields_that_did_not_read"] == ["c_current"]


def test_battery_pack_section_is_absent_rather_than_empty() -> None:
    assert battery_pack_section(_Device({"soc": None}), 200) is None
    assert battery_pack_section(_Device({"soc": 51, "health": None}), 2) == {
        "unit": 2,
        "readings": {
            "values": {"health": None, "soc": 51},
            "components_that_did_not_answer": [],
        },
    }


def test_a_failed_battery_component_is_absent_not_unavailable() -> None:
    device = _Device({"soc": 51, "max_cell_voltage": None})

    section = battery_pack_section(
        device,
        2,
        ["sbr_battery_cells (IllegalDataAddressError)"],
        unanswered_fields=["max_cell_voltage"],
    )

    assert section is not None
    assert section["readings"] == {
        "values": {"soc": 51},
        "components_that_did_not_answer": [
            "sbr_battery_cells (IllegalDataAddressError)"
        ],
    }


def test_wallbox_section_carries_only_what_was_read() -> None:
    assert wallbox_section(3, readings={"state": {"value": 1}}) == {
        "unit": 3,
        "readings": {"state": {"value": 1}},
    }
    section = wallbox_section(
        248, readings={}, serial_stand_in="anon-123456", path="tls"
    )
    assert section["path"] == "tls"
    assert section["serial_anonymized_hashed"] == "anon-123456"
    assert "register_dump" not in section


@pytest.mark.parametrize("state", ["answered", "present", "unavailable"])
def test_any_answer_from_6100_means_the_path_forwards_it(state: str) -> None:
    """A sentinel is still an answer; only a dongle's refusal means a dongle."""
    block = connection_block(state, None)

    assert block["winet_restricted_block_6100"] == "answered"
    assert block["verdict"] == "direct to the inverter's LAN port"


def test_a_refused_6100_means_a_communication_module() -> None:
    block = connection_block("refused", "WINET-SV200.001.00.P028")

    assert block["winet_restricted_block_6100"] == "refused"
    assert block["verdict"].startswith("through a communication module")


@pytest.mark.asyncio
async def test_a_dump_says_which_address_it_waits_on_when_a_block_fails() -> None:
    """The fallback can take a timeout per address; a caller must be able to say so."""
    from sungrow_modbus import dump

    async def read(space: str, address: int, count: int) -> list[int]:
        if count > 1 or address == 101:
            raise ModbusExceptionError.from_code(2)
        return [address]

    narrowed: list[tuple[int, int, int]] = []
    result = await dump.async_dump(
        read,
        bands=(("input", 100, 3, "test band"),),
        on_narrow=lambda *args: narrowed.append(args),
    )

    assert narrowed == [(100, 1, 3), (101, 2, 3), (102, 3, 3)]
    assert result["input"] == {"100": 100, "101": None, "102": 102}


@pytest.mark.parametrize(
    ("states", "unit"),
    [
        ({"unit 200 SBR battery module block": "present"}, 200),
        # Forwarded by a WiNet-S to unit 2, where no inverter answers.
        (
            {
                "unit 200 SBR battery module block": "no answer",
                "unit 2 SBR battery module block": "present",
                "unit 2 inverter device type code": "no answer",
            },
            2,
        ),
        # A slave inverter at unit 2 is not the master's pack.
        (
            {
                "unit 2 SBR battery module block": "present",
                "unit 2 inverter device type code": "present",
            },
            None,
        ),
        ({}, None),
    ],
)
def test_the_pack_unit_is_decided_once(states: dict, unit: int | None) -> None:
    from sungrow_modbus import battery_pack_unit

    assert battery_pack_unit(states) == unit


def test_a_wallbox_is_found_through_a_dongle_or_at_its_own_address() -> None:
    from sungrow_modbus import wallbox_unit

    assert wallbox_unit({"unit 3 wallbox serial": "present"}) == 3
    assert wallbox_unit({"unit 248 wallbox serial (direct)": "present"}) == 248
    assert wallbox_unit({"unit 3 wallbox serial": "no answer"}) is None


@pytest.mark.parametrize(
    ("states", "values", "unit"),
    [
        # An EB80S EnergyBridge answers its device code, 4212 (#806).
        (
            {"unit 3 meter device code": "present"},
            {"unit 3 meter device code": [4212, 0]},
            3,
        ),
        # A dongle's 0 and the sentinel are no device (zero means absent).
        (
            {"unit 3 meter device code": "present"},
            {"unit 3 meter device code": [0, 0]},
            None,
        ),
        (
            {"unit 3 meter device code": "present"},
            {"unit 3 meter device code": [0xFFFF, 0]},
            None,
        ),
        ({"unit 3 meter device code": "refused"}, {}, None),
        # A wallbox at unit 3 is a wallbox, whatever else it answers.
        (
            {"unit 3 meter device code": "present", "unit 3 wallbox serial": "present"},
            {"unit 3 meter device code": [4212, 0]},
            None,
        ),
        # #839: two packs at 2 and 3, the bridge forwarded at 4.
        (
            {
                "unit 3 meter device code": "refused",
                "unit 4 meter device code": "present",
            },
            {"unit 4 meter device code": [4212, 0]},
            4,
        ),
    ],
)
def test_a_meter_is_found_at_unit_3_by_its_device_code(states, values, unit) -> None:
    from sungrow_modbus import meter_unit

    assert meter_unit(states, values) == unit


def test_a_meter_dump_is_masked_at_the_meters_serial() -> None:
    """The meter's serial, 4097-4106, never published; its stand-in is.

    The probe sits at 4127 for the same reason: two words from 4096 would
    have carried the serial's first two characters into `capability_probes`.
    """
    from sungrow_modbus import meter_from_dump
    from sungrow_modbus.document_privacy import stand_in

    serial = "B123456789C123456789"  # invented
    words = [int.from_bytes(serial[i : i + 2].encode(), "big") for i in range(0, 20, 2)]
    raw = {
        "input": {
            "4095": 368,
            **{str(4096 + i): word for i, word in enumerate(words)},
            "4126": 4212,
            "4160": 2,
        },
        "no_answer": [],
    }
    section = meter_from_dump(3, raw)

    assert section["unit"] == 3
    assert section["serial_anonymized_hashed"] == stand_in(serial)
    dumped = section["register_dump"]["input"]
    assert [dumped[str(4096 + i)] for i in range(10)] == [None] * 10
    assert (dumped["4095"], dumped["4126"], dumped["4160"]) == (368, 4212, 2)
    assert "123456789" not in json.dumps(section)


def test_a_published_document_carries_the_meter_masked() -> None:
    from sungrow_modbus import publish_document

    serial_words = [int.from_bytes(b"B1", "big")] * 10
    raw = {
        "read_at": "2026-12-13T10:00:00+00:00",
        "registers": {},
        "meter": {
            "unit": 3,
            "register_dump": {
                "input": {
                    **{str(4096 + i): word for i, word in enumerate(serial_words)},
                    "4126": 4212,
                }
            },
        },
    }
    document = publish_document(
        raw,
        {"registers": {}},
        command_line="probe.py capabilities <host>",
        host="",
        user_inputs={},
        serial="",
    )
    assert document["meter"]["register_dump"]["input"]["4096"] is None
    assert document["meter"]["register_dump"]["input"]["4126"] == 4212
    assert "serial_anonymized_hashed" in document["meter"]


@pytest.mark.asyncio
async def test_unread_firmware_is_absent_and_empty_firmware_is_none() -> None:
    from sungrow_modbus.diagnosis import async_read_firmware
    from sungrow_modbus.document_probes import FIRMWARE_STRINGS

    addresses = {name: address for name, _space, address, _count in FIRMWARE_STRINGS}
    text = [int.from_bytes(b"SA", "big"), int.from_bytes(b"P_", "big")]
    text += [int.from_bytes(b"V1", "big")] + [0] * 12

    class Unit:
        async def read_input_registers(self, address: int, count: int) -> list[int]:
            if address == addresses["dsp"]:
                raise ModbusExceptionError.from_code(2)
            if address == addresses["battery"]:
                return [0] * count
            return text[:count]

        async def read_holding_registers(self, address: int, count: int):
            raise AssertionError("firmware is input registers")

    firmware = await async_read_firmware(Unit())

    assert "dsp" not in firmware
    assert firmware["battery"] is None
    assert firmware["inverter"] == "SAP_V1"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("raises", "state"),
    [
        (None, "answered"),
        (ModbusExceptionError.from_code(2), "refused"),
        (TimeoutError(), "no answer"),
        (ModbusTimeoutError(), "no answer"),
    ],
)
async def test_6100_is_answered_refused_or_unanswered(raises, state) -> None:
    """A dongle refuses 6100; a lost link says nothing; never one as the other."""
    from sungrow_modbus.diagnosis import async_read_6100

    class Unit:
        async def read_input_registers(self, address: int, count: int) -> list[int]:
            if raises is not None:
                raise raises
            return [0xFFFF] * count

    assert await async_read_6100(Unit(), attempts=1) == state


@pytest.mark.asyncio
async def test_a_sibling_refusal_is_recorded_as_one(monkeypatch) -> None:
    """Unit 200 refusing is an answer; unit 2 timing out is not.

    And only the pack units, whose answer decides the battery word, wait
    out the contention back-off; the others get their short retries.
    """
    from sungrow_modbus import diagnosis
    from sungrow_modbus.dump import CONTENTION_BACKOFF

    pauses: list[float] = []

    async def sleep(seconds: float) -> None:
        pauses.append(seconds)

    monkeypatch.setattr(diagnosis.asyncio, "sleep", sleep)
    reads: dict[int, int] = {}

    class Unit:
        def __init__(self, unit: int) -> None:
            self.unit = unit

        async def read_input_registers(self, address: int, count: int) -> list[int]:
            reads[self.unit] = reads.get(self.unit, 0) + 1
            if self.unit == 200:
                raise IllegalDataAddressError
            raise ModbusTimeoutError

    _raw, states = await diagnosis.async_probe_siblings(Unit, attempts=2)

    assert states["unit 200 SBR battery module block"] == "refused"
    assert states["unit 2 SBR battery module block"] == "no answer"
    assert states["unit 3 wallbox serial"] == "no answer"
    assert states["unit 3 meter device code"] == "no answer"
    assert reads[200] == 1
    # Unit 3 is asked twice: for a wallbox, then for a meter.
    assert reads[3] == 2 + 2
    # Unit 4 only where unit 3 answered: it did not, so it costs nothing.
    assert 4 not in reads
    assert "unit 4 meter device code" not in states
    # Unit 2 is asked twice: the module block with the back-off, then the
    # device type code with two short attempts.
    assert reads[2] == len(CONTENTION_BACKOFF) + 1 + 2
    assert pauses.count(90.0) == 1
    assert CONTENTION_BACKOFF == (5.0, 20.0, 45.0, 90.0)


class _Source:
    """A diagnosis source that records the order it is asked in."""

    def __init__(self, fail: dict | None = None, *, module: bool = False) -> None:
        self.asked: list[str] = []
        self.fail = fail or {}
        self.module = module

    async def _answer(self, step: str, value):
        self.asked.append(step)
        if step in self.fail:
            raise self.fail[step]
        return value

    async def identity(self):
        return await self._answer("identity", ("A123456789", {"inverter": "X"}))

    async def readings(self):
        return await self._answer("readings", {"values": {"a": 1}})

    async def probes(self):
        return await self._answer(
            "probes",
            (
                {"device type code (5000)": [0x0E0E]},
                {"device type code (5000)": "present"},
            ),
        )

    async def connection(self, diagnosis):
        assert diagnosis.probe_states, "the connection is decided from the probes"
        if self.module:
            return await self._answer(
                "connection", {"winet_restricted_block_6100": "refused"}
            )
        return await self._answer("connection", {"verdict": "direct"})

    async def register_dump(self):
        return await self._answer("register dump", {"input": {}, "holding": {}})

    async def read_framing(self, diagnosis):
        assert diagnosis.register_dump is not None, "it compares the dump's words"
        return await self._answer("read framing", {"compared": 0})

    async def battery(self, diagnosis):
        return await self._answer("battery", None)

    async def wallbox(self, diagnosis):
        return await self._answer("wallbox", None)

    async def meter(self, diagnosis):
        return await self._answer("meter", None)


async def test_one_order_for_both_producers() -> None:
    from sungrow_modbus.diagnosis import Step, async_capability_diagnosis

    source = _Source(module=True)
    diagnosis = await async_capability_diagnosis(source)
    assert source.asked == [str(step) for step in Step]
    assert diagnosis.serial == "A123456789"
    assert diagnosis.read_framing == {"compared": 0}
    assert diagnosis.failed == {}


async def test_no_read_framing_over_a_cable() -> None:
    # Over the inverter's own port every read reaches the inverter: the
    # comparison would add a minute and find nothing.
    from sungrow_modbus.diagnosis import Step, async_capability_diagnosis

    source = _Source()
    diagnosis = await async_capability_diagnosis(source)
    assert source.asked == [str(s) for s in Step if s is not Step.READ_FRAMING]
    assert diagnosis.connection == {"verdict": "direct"}
    assert diagnosis.read_framing is None


async def test_a_step_the_link_loses_costs_only_its_own_section() -> None:
    from sungrow_modbus.diagnosis import Step, async_capability_diagnosis

    source = _Source(
        fail={"register dump": ModbusTimeoutError(), "readings": OSError()}
    )
    lost: list[Step] = []
    diagnosis = await async_capability_diagnosis(
        source, on_failure=lambda step, _error: lost.append(step)
    )
    assert lost == [Step.READINGS, Step.REGISTER_DUMP]
    assert diagnosis.failed == {
        Step.READINGS: "OSError",
        Step.REGISTER_DUMP: "ModbusTimeoutError",
    }
    assert diagnosis.readings is None and diagnosis.register_dump is None
    # Everything after the lost steps was still taken.
    assert source.asked[-3:] == ["battery", "wallbox", "meter"]
    assert diagnosis.thin() == ["output type (5002)", "the decoded readings"]


async def test_a_bug_in_a_step_is_not_mistaken_for_the_link() -> None:
    from sungrow_modbus.diagnosis import async_capability_diagnosis

    with pytest.raises(KeyError):
        await async_capability_diagnosis(_Source(fail={"probes": KeyError("x")}))


async def test_salvage_waits_on_a_quiet_field_once_and_tells_the_next_narrowing() -> (
    None
):
    """Three sweeps ask a quiet firmware string once, not three times at 10 s each."""
    from modbus_connection.model import Component, integer, string

    from sungrow_modbus.diagnosis import async_read_field_by_field
    from sungrow_modbus.model import Silent

    class Block(Component):
        register_space = "input"
        firmware = string(13249, 15)
        power = integer(13280, signed=False)

    asked: list[int] = []

    class Unit:
        async def read_input_registers(self, address: int, count: int) -> list[int]:
            asked.append(address)
            if address == 13249:
                raise ModbusTimeoutError
            return [7] * count

    silent = Silent()
    values, refused = await async_read_field_by_field(
        Unit(), Block, pause=0, silent=silent
    )

    assert refused == ["firmware"]
    assert values == {"power": 7}
    assert asked.count(13249) == 1
    assert silent.covers("input", 13250, 1)


async def test_unit_4_is_asked_for_a_meter_where_unit_3_answered() -> None:
    """#839: a second pack refuses the meter's code at 3; the bridge is at 4."""
    from sungrow_modbus import diagnosis, meter_unit

    class Unit:
        def __init__(self, unit: int) -> None:
            self.unit = unit

        async def read_input_registers(self, address: int, count: int) -> list[int]:
            if self.unit == 3:
                raise IllegalDataAddressError
            if self.unit == 4:
                return [4212, 0][:count]
            raise ModbusTimeoutError

    raw, states = await diagnosis.async_probe_siblings(Unit, attempts=1, backoff=())

    assert states["unit 3 meter device code"] == "refused"
    assert meter_unit(states, raw) == 4


PACK_2 = "unit 2 SBR battery module block"
PACK_3 = "unit 3 SBR battery module block"


@pytest.mark.parametrize(
    ("states", "values", "units"),
    [
        # #839 and bigz2012: the second pack at 3 behind the dongle.
        (
            {PACK_2: "present", "unit 2 inverter device type code": "refused"}
            | {PACK_3: "present"},
            {PACK_3: [4558, 11]},
            (3,),
        ),
        # Over the cable: at 201 behind the first at 200.
        (
            {"unit 200 SBR battery module block": "present"}
            | {"unit 201 SBR battery module block": "present"},
            {"unit 201 SBR battery module block": [4558, 11]},
            (201,),
        ),
        # A dongle's 0 is no pack.
        ({PACK_2: "present", PACK_3: "present"}, {PACK_3: [0, 0]}, ()),
        # No first pack at 2 -- a slave inverter there -- no second at 3.
        (
            {PACK_2: "present", "unit 2 inverter device type code": "present"}
            | {PACK_3: "present"},
            {PACK_3: [4558, 11]},
            (),
        ),
    ],
)
def test_a_second_pack_is_found_behind_the_first(states, values, units) -> None:
    from sungrow_modbus import further_pack_units

    assert further_pack_units(states, values) == units


async def test_unit_3_is_asked_for_a_pack_only_behind_a_pack_at_2() -> None:
    """Asked with short retries; a house with one pack pays one refusal."""
    from sungrow_modbus import diagnosis, further_pack_units

    asked: list[tuple[int, int]] = []

    class Unit:
        def __init__(self, unit: int) -> None:
            self.unit = unit

        async def read_input_registers(self, address: int, count: int) -> list[int]:
            asked.append((self.unit, address))
            if self.unit in (2, 3) and address == PACK_VOLTAGE.address:
                return [4558, 11][:count]
            if self.unit in (2, 3):
                raise IllegalDataAddressError
            raise ModbusTimeoutError

    raw, states = await diagnosis.async_probe_siblings(Unit, attempts=1, backoff=())

    assert further_pack_units(states, raw) == (3,)
    assert "unit 201 SBR battery module block" not in states


def test_a_second_pack_s_readings_ride_in_the_pack_section() -> None:
    pack = {
        "unit": 2,
        "readings": {"values": {"soc": 50}},
        "further_packs": [{"unit": 3, "readings": {"values": {"soc": 51}}}],
    }
    document = _assembled(battery_pack=pack)

    assert document["battery_pack"]["further_packs"][0]["unit"] == 3
