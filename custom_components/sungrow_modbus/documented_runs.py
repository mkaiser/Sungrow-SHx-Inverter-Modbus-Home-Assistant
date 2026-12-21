"""What a runner asks of a device's own capability test, its documented table.

An SG's and an iHomeManager's test is a table (`documented_capability_test`)
with a ledger of its own. The inverter's runner (`diagnosis.DiagnosisRunner`)
runs it for an SG, the device runner (`device_diagnosis.DeviceDiagnosisRunner`)
for an iHomeManager; both ask the same three questions of it, here.

The imports are late because `documented_capability_test` imports the
coordinator, which imports the runners.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

    from .continuous import ContinuousCapabilityTest
    from .coordinator import SungrowConfigEntry


class DocumentedRuns:
    """The kept runs of a device's own test, and what auto repeat asks of them."""

    hass: HomeAssistant
    entry: SungrowConfigEntry
    #: Kept runs of its own test, for this firmware, oldest first.
    documented_runs: list[dict[str, Any]]
    #: The firmware they are kept under; None until loaded.
    _documented_firmware: str | None = None
    #: Leave out established checks in a single run; auto repeat always does.
    skip_established: bool
    continuous: ContinuousCapabilityTest

    @property
    def tests(self) -> dict[str, Any] | None:
        """The kept runs, folded as the results card reads them; None if none."""
        from sungrow_modbus.capability_test import documented_ledger

        if not self.documented_runs:
            return None
        return documented_ledger.fold(self.documented_runs)

    def _documented_established(self) -> frozenset[str]:
        """Return the checks a run leaves out: what kept runs established.

        Always under auto repeat; in a single run while *skip completed
        tests* is on, as on a hybrid.
        """
        from sungrow_modbus.capability_test import documented_ledger

        if not (self.skip_established or self.continuous.active):
            return frozenset()
        return documented_ledger.established(self.documented_runs)

    def _documented_futile(self) -> frozenset[str]:
        """Return the checks tried in vain, which a run leaves out with the rest."""
        from sungrow_modbus.capability_test import documented_ledger

        if not (self.skip_established or self.continuous.active):
            return frozenset()
        return documented_ledger.given_up(self.documented_runs)

    async def async_load_documented_runs(self) -> None:
        """Take the runs kept from before a restart, for this firmware.

        At setup, before the platforms: without them auto repeat starts each
        restart afresh, waiting again on what was established and counting
        each check's tries from zero.
        """
        from . import documented_capability_test as documented

        (
            self._documented_firmware,
            self.documented_runs,
        ) = await documented.async_ledger(
            self.hass, self.entry, documented.firmware_of(self.entry)
        )

    def documented_awaited(self) -> list[tuple[str, str]]:
        """Return (check, what it needs) for every check auto repeat waits on."""
        from . import documented_capability_test as documented

        return documented.awaited(self.entry, self.documented_runs)

    def documented_due(self) -> list[str]:
        """Return the awaited checks the device's last poll can answer."""
        from . import documented_capability_test as documented

        return documented.due(self.entry, self.documented_runs)
