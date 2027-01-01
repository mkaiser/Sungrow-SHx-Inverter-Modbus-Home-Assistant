"""The seam every Sungrow device offers, and the base most of them share.

Hybrid, string inverter, battery and wallbox are separate packages because no
address means the same thing on two of them. What they share is how they are
asked: a set of components on one Modbus unit, each refreshed on its own, a
value by field name, and raw words for a diagnosis's dump. `Device` is that
seam, which the entity layer and the diagnosis type against; `MappedDevice` is
the implementation the SG, the battery, the wallbox and the iHomeManager are
built on. The hybrid meets `Device` on its own: its tiers skip what firmware
rules out.

**A lost connection** is a component's failure on a sub-device (a pack, a
wallbox behind an inverter), and the poll's on a device that is its entry's
own (an SG, an iHomeManager): there it is retried once per component, because
a session the device closed is not always a dead link, and then raised, as
the hybrid's tiers do (`MappedDevice.lost_link_fails_the_poll`).

**A component failing costs only itself.** A Sungrow answers a different
subset of its map by model, firmware and what is wired up, so a refused block
is normal operation, recorded in the `UpdateReport` and nothing more.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
import logging
from typing import TYPE_CHECKING, Any, Protocol, runtime_checkable

from modbus_connection import (
    IllegalDataAddressError,
    ModbusConnectionError,
    ModbusError,
    ModbusExceptionError,
    ModbusTimeoutError,
)
from modbus_connection.model import Component

from .addresses import Address, read, read_words
from .model import UpdateReport, present

if TYPE_CHECKING:
    from modbus_connection import ModbusUnit

    from .identity import InverterIdentity

_LOGGER = logging.getLogger(__name__)

#: How often `async_link_back` asks. Each ask that gets nothing waits out the
#: link's own timeout (10 s), so this outlasts the 20 s a proxy was measured to
#: hold the link.
LINK_BACK_ASKS = 3


async def async_link_back(unit: Any, address: int) -> bool:
    """Ask a unit for one input word it always has until the link answers.

    A Modbus proxy repeats an unanswered question itself and holds the link
    for about 20 s, then closes the session; what is asked in that time is
    lost although the device would answer it (#813). False when every ask got
    nothing.
    """
    for _ask in range(LINK_BACK_ASKS):
        try:
            await unit.read_input_registers(address, 1)
        except ModbusExceptionError:
            return True  # A refusal is an answer.
        except (ModbusError, TimeoutError, OSError) as err:
            _LOGGER.debug("The link is not back after a silence: %s", err)
            continue
        return True
    return False


@runtime_checkable
class Device(Protocol):
    """What every device offers the entity layer and the diagnosis."""

    def component(self, attribute: str) -> Component:
        """Return one component by the name descriptions refer to it by."""
        ...

    @property
    def field_names(self) -> frozenset[str]:
        """Every field name this device can be asked for, by `field()`."""
        ...

    def field(self, name: str) -> object:
        """Return one value by name, wherever it lives."""
        ...

    def shown(self, name: str) -> object:
        """Return `field(name)`, or its stand-in where that does not report."""
        ...

    async def async_read_words(self, space: str, address: int, count: int) -> list[int]:
        """Read raw words at one protocol address; raises, never guesses."""
        ...


@runtime_checkable
class Inverter(Device, Protocol):
    """A device that is an entry's own inverter: hybrid or string.

    Both answer the identity block (`identity.InverterIdentity`), which is
    what the device registry is built from.
    """

    identity: InverterIdentity

    @property
    def serial_number(self) -> str | None:
        """Serial number, or None until the identity has been read."""
        ...

    @property
    def model(self) -> str | None:
        """Model name, or None where the type code is unknown."""
        ...

    async def async_update_identity(self) -> None:
        """Read the identity block. Raises on failure; the caller decides."""
        ...


#: How many polls in a row a block that never answered may get nothing, the
#: link answering right after each, before it counts as silent
#: (`RefusalMemory`). Three, as a diagnosis's block test asks.
SILENT_AFTER = 3


def says_absent(err: BaseException | None) -> bool:
    """Whether the device answered that an address is not there.

    Exception 0x02 is the protocol's word for it. 0x00 is no code of the
    protocol's: one WiNet-S gives it for every block it does not pass on
    (`.wiki/wiki/entities/device-winet-s.md`).
    """
    return isinstance(err, ModbusExceptionError) and err.exception_code in (0, 2)


class RefusalMemory:
    """Remember components a device refused, or never answered, before an answer.

    An exception 0x02 (illegal data address) is an answer: the device says the
    block is not there. A WiNet-S says it of 2612, the history from 6196 and an
    SBR's or SBH's cells and modules on every poll
    (`.wiki/wiki/entities/device-winet-s.md`), and asking again spends a session
    on a link that has few. With `skip_refused`, such a component is not asked
    again by this object, so a new object -- a reload -- asks once more. A
    component that ever answered is never skipped: a later refusal is news.
    Exception 0x00 (`says_absent`) means the same from one dongle and nothing
    in the protocol, so it has to come `SILENT_AFTER` times in a row.

    Some firmware never refuses: it stays silent until the timeout, or closes
    the connection (13250-13280 and 13200 on several SAPPHIRE versions,
    `hybrid_inverter.capabilities.ABSENT_ON_FIRMWARE`). Behind a Modbus proxy
    each such read costs the other clients their link too. A component that
    never answered and got nothing `SILENT_AFTER` times in a row, the device
    answering right after each (the caller says so: `link_answered`), is
    **silent**, and skipped like a refused one. A device that is not
    answering at all is not counted: its caller raises instead.

    Off by default, because a diagnosis and its recording report every refusal
    each round; the integration turns it on for the devices it polls.
    """

    skip_refused = False

    def _init_refusals(self) -> None:
        self._refused: set[str] = set()
        self._answered: set[str] = set()
        self._silent: set[str] = set()
        #: Failures in a row, and the set the component joins at `SILENT_AFTER`.
        self._runs: dict[str, tuple[set[str], int]] = {}

    @property
    def silent_components(self) -> frozenset[str]:
        """Components that never answered and got nothing `SILENT_AFTER` times."""
        return frozenset(self._silent)

    def _skips(self, attribute: str) -> bool:
        return self.skip_refused and (
            attribute in self._refused or attribute in self._silent
        )

    def _note_answer(self, attribute: str) -> None:
        self._answered.add(attribute)
        self._refused.discard(attribute)
        self._runs.pop(attribute, None)
        self._silent.discard(attribute)

    def _note_failure(
        self, attribute: str, err: Exception, link_answered: bool = False
    ) -> None:
        if attribute in self._answered:
            return
        if isinstance(err, IllegalDataAddressError):
            self._refused.add(attribute)
            return
        if says_absent(err):
            given_up = self._refused
        elif link_answered and isinstance(
            err, (ModbusTimeoutError, ModbusConnectionError)
        ):
            given_up = self._silent
        else:
            # Anything else breaks the run: it was neither.
            self._runs.pop(attribute, None)
            return
        # A run is of one kind: a refusal among silences starts a new one.
        kind, runs = self._runs.get(attribute, (given_up, 0))
        runs = runs + 1 if kind is given_up else 1
        self._runs[attribute] = (given_up, runs)
        if runs >= SILENT_AFTER:
            given_up.add(attribute)


class MappedDevice(RefusalMemory):
    """A device made of the components in one map, on one Modbus unit.

    Every component is bound at construction and held as an attribute under
    its key in the map, so a subclass declares them for `mypy --strict`.
    """

    #: Whether a lost connection fails the whole poll, after one retry per
    #: component, rather than only its component. True where the device is
    #: its entry's own, so "the link is gone" is told apart from a refusal.
    lost_link_fails_the_poll = False

    def __init__(
        self,
        unit: ModbusUnit,
        components: Mapping[str, type[Component]],
        unit_id: int,
    ) -> None:
        """Bind every component to a unit handle, remembering which id it is."""
        self._unit = unit
        self._init_refusals()
        #: Which unit id answered, kept because it is worth reporting: one
        #: device on two paths answers on two ids, which do not read alike.
        self.unit_id = unit_id
        self._components = tuple(components)
        for attribute, component in components.items():
            setattr(self, attribute, component(unit))
        # Properties included: a decoded meaning is asked for like a register.
        self._fields = {
            name: attribute
            for attribute, component in components.items()
            for name in vars(component)
            if not name.startswith("_")
            and name not in {"register_space", "declared_fields"}
        }

    def component(self, attribute: str) -> Component:
        """Return one component by the name descriptions refer to it by."""
        return getattr(self, attribute)  # type: ignore[no-any-return]

    @property
    def field_names(self) -> frozenset[str]:
        """Every field name this device can be asked for, by `field()`.

        Public because callers outside the library need to enumerate what a
        device offers -- the diagnosis publishes one value per field, and the
        diagnostics download does the same. Reading `_fields` instead would
        be worse here than it usually is: this library is pinned by version in
        the integration's manifest, so renaming a private attribute would ship
        as a perfectly good release and break the integration at runtime.
        """
        return frozenset(self._fields)

    def fields_of(self, attributes: Iterable[str]) -> frozenset[str]:
        """Every field name that lives in the named components.

        A diagnosis leaves a failed component's fields out of its report rather
        than publishing them as None: a None says the device reported the
        point unavailable, which a block that never answered did not.
        """
        wanted = set(attributes)
        return frozenset(
            name for name, attribute in self._fields.items() if attribute in wanted
        )

    def field(self, name: str) -> object:
        """Return one value by name, decoded meanings included."""
        attribute = self._fields.get(name)
        if attribute is None:
            raise AttributeError(f"no {type(self).__name__} value named {name!r}")
        return present(getattr(self.component(attribute), name))

    def shown(self, name: str) -> object:
        """Return `field(name)`: no register of this device has a stand-in."""
        return self.field(name)

    async def async_read_words(self, space: str, address: int, count: int) -> list[int]:
        """Read raw words at one protocol address, for a diagnosis's dump.

        Raises, because only the caller can tell a refusal from a timeout.
        """
        return await read_words(self._unit, space, address, count)

    async def async_read(self, where: Address) -> list[int]:
        """Read one named block -- see `addresses`. Raises, like `async_read_words`."""
        return await read(self._unit, where)

    async def async_write_words(self, address: int, words: list[int]) -> None:
        """Write raw holding words: one with 0x06, more with 0x10.

        Only a capability test calls it (`capability_test.documented`), which
        writes what a document describes and puts the snapshot's words back.
        Nothing in a device's own map writes. Raises, like `async_read_words`.
        """
        if len(words) == 1:
            await self._unit.write_register(address, words[0])
        else:
            await self._unit.write_registers(address, list(words))

    async def _async_update_components(
        self, attributes: Iterable[str] | None = None
    ) -> UpdateReport:
        """Refresh each named component (all by default), each failing alone.

        With `lost_link_fails_the_poll`, a lost connection is retried once and
        then raised instead of recorded.
        """
        updated: set[str] = set()
        failed: dict[str, ModbusError] = {}
        for attribute in self._components if attributes is None else attributes:
            if self._skips(attribute):
                # Neither updated nor failed: not asked (`RefusalMemory`).
                continue
            component = self.component(attribute)
            try:
                try:
                    await component.async_update()
                except ModbusConnectionError as err:
                    if not self.lost_link_fails_the_poll:
                        raise
                    _LOGGER.debug("%s lost the link, retrying: %s", attribute, err)
                    await component.async_update()
            except ModbusConnectionError as err:
                if self.lost_link_fails_the_poll:
                    raise
                failed[attribute] = err
            except ModbusError as err:
                failed[attribute] = err
                self._note_failure(attribute, err)
            else:
                updated.add(attribute)
                self._note_answer(attribute)
        return UpdateReport(updated=frozenset(updated), failed=failed)
