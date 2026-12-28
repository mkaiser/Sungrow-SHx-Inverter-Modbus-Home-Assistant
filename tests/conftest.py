"""Shared fixtures for the Sungrow SHx tests."""

from __future__ import annotations

import asyncio
from collections.abc import Generator
import logging
from typing import TYPE_CHECKING, Any
from unittest.mock import patch

from modbus_connection.mock import MockModbusConnection, MockModbusUnit
import pytest

if TYPE_CHECKING:
    from sungrow_modbus.capability_test import CapabilityTest

SERIAL = "A123456789"

# Home Assistant's pytest plugin logs every SQL statement, a quarter of a
# recorder test's time.
logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)


def english_texts():
    """Return the flows' sentences in English, read from `strings.json`.

    For tests that call a label builder directly, without a flow to fetch
    the translation through.
    """
    import json
    from pathlib import Path

    from custom_components.sungrow_modbus.texts import KEY, PREFIX, Texts

    strings = Path(__file__).resolve().parents[1] / (
        "custom_components/sungrow_modbus/strings.json"
    )
    options = json.loads(strings.read_text(encoding="utf-8"))["selector"][KEY][
        "options"
    ]
    table = {PREFIX + key: text for key, text in options.items()}
    return Texts(table, table)


def encode_string(text: str, registers: int) -> list[int]:
    """Encode an ASCII string into null-padded 16-bit registers."""
    raw = text.encode("ascii").ljust(registers * 2, b"\x00")
    return [int.from_bytes(raw[i : i + 2], "big") for i in range(0, registers * 2, 2)]


#: An inverter answering like an SH10RT producing 7 kW.
#:
#: Two of these entries are the difference between a plausible double and a
#: misleading one, and both were found by a test that expected the hardware's
#: behaviour and got the mock's:
#:
#: * **5001 (register 5002) is the output type**, and an SH10RT is 3P4L. Left
#:   unseeded it reads 0, which is "single phase" — so the double contradicted
#:   its own model code, and every test silently exercised the single-phase
#:   path.
#: * **An unseeded address reads 0, but a real inverter sends 0xFFFF** for a
#:   measuring point it does not have. Without the sentinels below, MPPT3 and
#:   MPPT4 probe as *present* on a two-tracker inverter, and the capability
#:   gating this project is built around is never exercised at all.
#: * **A zero is not always a value, either.** Some hardware reports absent
#:   hardware as zeros rather than as the sentinel -- a slave inverter in a
#:   master/slave cluster does exactly that for its battery block -- so the
#:   battery probe reads all-zero as absence. An unseeded battery therefore
#:   makes this double a battery-less inverter, which is not what it is.
SH10RT_INPUT_REGISTERS: dict[int, int | list[int]] = {
    4951: [0x0002, 0x0000],
    4953: encode_string("SAPPHIRE-H_01011.95.12", 15),
    4968: encode_string("SAPPHIRE-H_03011.95.12", 15),
    4989: encode_string(SERIAL, 10),
    4999: 0x0E03,
    5000: 100,
    5001: 1,  # reg 5002: 3P4L, which is what an SH10RT is
    5014: 0xFFFF,  # MPPT3 voltage: absent, as the specification spells it
    5015: 0xFFFF,  # MPPT3 current
    5016: [0x1B58, 0x0000],
    5114: 0xFFFF,  # MPPT4 voltage
    5115: 0xFFFF,  # MPPT4 current
    # The reference machine has a battery, so the double must answer like one.
    # Unseeded these read 0, and zeros are how a battery-less inverter in a
    # master/slave cluster reports itself -- so the battery probed as absent
    # and every battery entity, `number.battery_min_soc` included, vanished.
    13019: 1992,  # reg 13020: battery voltage, 199.2 V
    13022: 500,  # reg 13023: battery level, 50.0 %
}

#: Holding registers, for the same reason as the sentinels above: an SH10RT is
#: an RT, and the specification says PV power limitation (reg 13018) is
#: supported "Only SHT". The reference machine answers 0xFFFF, and a double
#: that answered a value instead would report the family table as contradicted
#: by hardware -- which is a real signal, and must not be raised by a fixture.
SH10RT_HOLDING_REGISTERS: dict[int, int | list[int]] = {
    13017: 0xFFFF,  # reg 13018: PV power limitation, SHT only
    # reg 31211: PV generation cut. The reference machine runs P020, which
    # answers the sentinel; P022 and later answer 0x55.
    31210: 0xFFFF,
}


class FakeClock:
    """A clock that agrees to anything, so a ten-minute budget costs no time.

    The capability tests' `clock`: time passes only when somebody sleeps.
    """

    def __init__(self) -> None:
        """Start at an arbitrary origin."""
        self.now = 0.0

    def monotonic(self) -> float:
        """Return the current fake time."""
        return self.now

    async def sleep(self, seconds: float) -> None:
        """Advance instead of waiting."""
        self.now += seconds


class InstantClock(FakeClock):
    """A `FakeClock` that still yields to the loop, for runs inside Home Assistant.

    Patched in as a driver's `RealClock`, so the integration builds its
    runner as it does in a house and every wait passes at once.
    """

    async def sleep(self, seconds: float) -> None:
        """Advance instead of waiting, and let Home Assistant run meanwhile."""
        self.now += seconds
        await asyncio.sleep(0)


#: The reference SH10RT's firmware string at register 13250.
REFERENCE_FIRMWARE = "SAPPHIRE-H_B001.V000.P020"

#: Protocol address of the export power limit (register 13074).
EXPORT_LIMIT_ADDRESS = 13073


@pytest.fixture
def sungrow_unit() -> MockModbusUnit:
    """Return a mock unit answering like an SH10RT.

    Including the one place this firmware does not behave like a register.
    **13074 multiplies a write by ten before storing it** -- measured six times
    on the reference machine and replicated at a second house on a different
    model through a dongle -- so a double that stored the word it was handed
    would be a device nobody owns, and writing at the factor `export_scale`
    measures would look like a bug here and be correct on a roof.

    What is deliberately *not* modelled: the register only behaves this way
    while feed-in limitation is on, and ignores writes entirely while it is
    off. Modelling that would turn every write in the suite into a silent
    no-op, because the mode register is unseeded here -- so the multiply is
    unconditional and the mode-dependence is tested where it belongs, against
    hardware and in the capability test's `UNCHANGED` verdict.
    """
    unit = MockModbusConnection().for_unit(1)
    unit.input = dict(SH10RT_INPUT_REGISTERS)
    unit.holding = dict(SH10RT_HOLDING_REGISTERS)

    def decuple_the_export_limit(event: Any) -> None:
        if event.address == EXPORT_LIMIT_ADDRESS:
            unit.holding[event.address] = event.values[0] * 10

    unit.on_write(decuple_the_export_limit)
    return unit


@pytest.fixture
def no_setup() -> Generator[None]:
    """Stop a created or reloaded entry from reaching for the network."""
    with patch("custom_components.sungrow_modbus.async_setup_entry", return_value=True):
        yield


@pytest.fixture
def ready_unit(sungrow_unit: MockModbusUnit) -> MockModbusUnit:
    """Return an inverter that is running, generating, and states its limits.

    What a capability test needs before it writes; `tests/
    test_capability_test_repairs.py` overrides it with a leftover instead.
    """
    sungrow_unit.input[12999] = 0x0000  # running -- and note that zero means running
    sungrow_unit.input[5621] = 0
    sungrow_unit.input[5622] = 1000
    sungrow_unit.input[5627] = 50
    return sungrow_unit


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(request: pytest.FixtureRequest) -> None:
    """Load custom_components/ in every test that uses Home Assistant.

    `enable_custom_integrations` starts a `hass`, so asking for it in every
    test would boot Home Assistant for thousands of pure text checks too.
    """
    if "hass" in request.fixturenames:
        request.getfixturevalue("enable_custom_integrations")


@pytest.fixture(autouse=True)
def _no_export_scale_pause(monkeypatch: pytest.MonkeyPatch) -> None:
    """Drop the write-scale probe's pause between asks, which is for hardware."""
    from sungrow_modbus.hybrid_inverter import export_scale

    monkeypatch.setattr(export_scale, "ASK_PAUSE", 0.0)


@pytest.fixture(autouse=True)
def _no_probe_pause(monkeypatch: pytest.MonkeyPatch) -> None:
    """Drop the pause before a silent unit's second ask, which is for hardware."""
    from sungrow_modbus import prober

    monkeypatch.setattr(prober, "RETRY_PAUSE", 0.0)


@pytest.fixture(autouse=True)
def _entries_stand_for_devices(
    request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Keep the suite's entries from counting as the development simulator.

    They carry the placeholder serial on 127.0.0.1, both of which mark a
    simulator (`sungrow_modbus.simulated`), and stand for devices all the
    same: stamped, every run here would leave out what a simulator cannot
    answer. A test of the stamp itself is marked `simulator`.
    """
    if "simulator" in request.keywords:
        return
    from sungrow_modbus import simulated

    monkeypatch.setattr(simulated, "why", lambda _serial, _host: None)


@pytest.fixture(autouse=True)
def _no_network_names(monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep the diagnosis's mDNS browse, DNS lookup and ARP read off the network.

    `tests/test_network_records.py` tests them, with this stub's targets
    patched its own way.
    """
    from custom_components.sungrow_modbus import network_records
    from sungrow_modbus import network_names

    async def nothing_heard(_hass: object) -> object:
        return network_names.BrowseResult(adverts=(), heard=0)

    def nowhere(_host: str) -> None:
        """No adapters to read, which is "not determined", not "off-segment"."""
        return

    async def no_answer(_host: str) -> None:
        return None

    monkeypatch.setattr(network_records, "_async_adverts", nothing_heard)
    monkeypatch.setattr(network_records, "async_hostname", no_answer)
    monkeypatch.setattr(network_records, "async_mac_prefix", no_answer)
    monkeypatch.setattr(network_records, "on_device_segment", nowhere)


@pytest.fixture
def full_unit(sungrow_unit: MockModbusUnit) -> MockModbusUnit:
    """Return an inverter that states its own limits, so every bound resolves.

    The shared fixture leaves registers 5622, 5623 and 5628 unseeded, which is a
    faithful picture of a device that does not answer them -- and a run against
    it is worth having, because it exercises the path where the procedure
    declines to guess. This one is the other case.

    It also states the reference machine's firmware at register 13250, which
    multiplies a word written to 13074 as this double does: where the scale
    probe declines, a run writes at the factor measured on that firmware
    (`export_scale.WRITE_SCALE_ON_FIRMWARE`) and at none on an unnamed one.
    """
    sungrow_unit.input[5621] = 0  # export limit minimum, 10 W per count
    sungrow_unit.input[5622] = 1000  # export limit maximum: 10 kW
    sungrow_unit.input[5627] = 50  # BDC rated power, 100 W per count: 5 kW
    for offset, word in enumerate(encode_string(REFERENCE_FIRMWARE, 15)):
        sungrow_unit.input[13249 + offset] = word
    return sungrow_unit


class FieldsInverter:
    """Answers `field` from a dict, which is all `Derived` asks of it."""

    def __init__(self, values: dict[str, Any]) -> None:
        """Keep the values to answer from."""
        self.values = values

    def field(self, name: str) -> Any:
        """Return a field's value, None for one not given."""
        return self.values.get(name)

    def shown(self, name: str) -> Any:
        """Return the same: a dict has no register to stand in for."""
        return self.field(name)


async def preflighted_run(unit: MockModbusUnit, **options: Any) -> CapabilityTest:
    """Return a capability test on `unit`, planned and past its preflight."""
    from sungrow_modbus import SungrowInverter
    from sungrow_modbus.capability_test import CapabilityTest, Options

    inverter = SungrowInverter(unit)
    await inverter.async_update()
    run = CapabilityTest(inverter, options=Options(**options), clock=FakeClock())
    run._plan_budget()
    await run._preflight()
    return run
