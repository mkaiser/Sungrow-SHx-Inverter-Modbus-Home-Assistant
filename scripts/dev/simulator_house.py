#!/usr/bin/env python3
"""Serve the Sungrow simulator with a house behind it: a battery that obeys.

`simulator.py` stores words, so a control can be written and read back but
nothing follows from it. Here PV, load, battery and grid are a small model that
is worked out at each request: EMS mode, the forced command and its power, the
power limits and the SoC limits decide what the battery does, and its charge
moves. It exists to try an energy manager (`doc/emhass.md`) without an inverter.

    python scripts/dev/simulator_house.py --soc 60 --speed 10

**It proves the wiring, not the inverter.** How a real one behaves at its
limits is the wiki's, and no reading from here is a finding.
"""

from __future__ import annotations

import argparse
import asyncio
import dataclasses
from datetime import datetime
import logging
import math
from pathlib import Path
import time

from pymodbus.constants import ExcCodes
from simulator import DEFAULT_SEED, build_device, serve

#: Protocol addresses (register number minus one) of what the model reads.
EMS_MODE, COMMAND, FORCED_POWER = 13049, 13050, 13051
MAX_SOC, MIN_SOC = 13057, 13058
MAX_CHARGE, MAX_DISCHARGE = 33046, 33047

_LOGGER = logging.getLogger("sungrow.house")

SELF_CONSUMPTION, FORCED = 0, 2
CHARGE, DISCHARGE, STOP = 170, 187, 204

#: The house's settings before anybody writes one.
HOLDING = {
    EMS_MODE: SELF_CONSUMPTION,
    COMMAND: STOP,
    FORCED_POWER: 0,
    MAX_SOC: 1000,
    MIN_SOC: 50,
    MAX_CHARGE: 500,
    MAX_DISCHARGE: 500,
    13099: 0,
}


@dataclasses.dataclass
class House:
    """PV, load, battery and grid, advanced by the clock at each request."""

    soc: float
    capacity_wh: float
    peak_w: float
    load_w: float
    sunrise: float
    sunset: float
    speed: float
    refuse: Path | None
    holding: dict[int, int] = dataclasses.field(default_factory=HOLDING.copy)
    last: float = dataclasses.field(default_factory=time.monotonic)

    def pv(self) -> float:
        """Return PV power now: half a sine between sunrise and sunset."""
        now = datetime.now().astimezone()
        hour = now.hour + now.minute / 60
        if not self.sunrise < hour < self.sunset:
            return 0.0
        day = (hour - self.sunrise) / (self.sunset - self.sunrise)
        return self.peak_w * math.sin(math.pi * day)

    def battery(self, pv: float) -> float:
        """Return battery power, positive while discharging, as 5214 has it."""
        held = self.holding
        if held[EMS_MODE] == FORCED:
            sign = {CHARGE: -1, DISCHARGE: 1}.get(held[COMMAND], 0)
            wanted = float(sign * held[FORCED_POWER])
        elif held[EMS_MODE] == SELF_CONSUMPTION:
            wanted = self.load_w - pv
        else:
            wanted = 0.0
        low = 0.0 if self.soc >= held[MAX_SOC] / 10 else -held[MAX_CHARGE] * 10.0
        high = 0.0 if self.soc <= held[MIN_SOC] / 10 else held[MAX_DISCHARGE] * 10.0
        return min(max(wanted, low), high)

    def input_registers(self) -> dict[int, int]:
        """Advance the battery to now, and return the words that show it."""
        now = time.monotonic()
        hours = (now - self.last) * self.speed / 3600
        self.last = now
        pv = self.pv()
        battery = self.battery(pv)
        self.soc = min(
            max(self.soc - battery * hours / self.capacity_wh * 100, 0.0), 100.0
        )
        flow = (
            (1 if pv > 0 else 0)
            | (2 if battery < 0 else 0)
            | (4 if battery > 0 else 0)
            | 8
        )
        words = {
            13000: flow,
            13021: round(abs(battery)),
            13022: round(self.soc * 10),
            13023: 1000,
            13019: 2500,
            5634: 25,
            5635: 25,
            5638: round(self.capacity_wh / 10),
        }
        for address, watts in {
            5016: pv,
            13007: self.load_w,
            13009: pv + battery - self.load_w,
            5600: self.load_w - pv - battery,
            5213: battery,
            13033: pv + battery,
        }.items():
            value = round(watts) & 0xFFFFFFFF
            words[address], words[address + 1] = value & 0xFFFF, value >> 16
        return words

    def refuses(self, address: int) -> bool:
        """Whether the refuse file exists and is empty or names this address."""
        if self.refuse is None or not self.refuse.exists():
            return False
        named = self.refuse.read_text(encoding="utf-8").split()
        return not named or str(address) in named

    async def answer(
        self,
        function: int,
        start: int,
        address: int,
        count: int,
        registers: list[int],
        values: list[int] | list[bool] | None,
    ) -> ExcCodes | None:
        """Bring the registers up to date before the server answers from them."""
        if function == 4:
            for at, word in self.input_registers().items():
                if 0 <= at - start < len(registers):
                    registers[at - start] = word
        elif function in (3, 6, 16):
            if values and self.refuses(address):
                return ExcCodes.DEVICE_FAILURE
            if values:
                self.input_registers()  # what was true until this write
                written = {address + i: int(v) for i, v in enumerate(values)}
                for at, word in written.items():
                    _LOGGER.info("write %d = %d", at, word)
                self.holding.update(
                    {at: word for at, word in written.items() if at in self.holding}
                )
            for at, word in self.holding.items():
                if 0 <= at - start < len(registers):
                    registers[at - start] = word
        return None


def main() -> None:
    """Parse arguments and start the server."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=5020)
    parser.add_argument("--soc", type=float, default=60.0, help="%% at the start")
    parser.add_argument("--capacity", type=float, default=10.0, help="kWh")
    parser.add_argument("--peak", type=float, default=5000.0, help="W of PV at noon")
    parser.add_argument("--load", type=float, default=800.0, help="W, constant")
    parser.add_argument("--sunrise", type=float, default=8.0, help="hour")
    parser.add_argument("--sunset", type=float, default=16.5, help="hour")
    parser.add_argument(
        "--speed", type=float, default=1.0, help="how much faster the battery moves"
    )
    parser.add_argument(
        "--refuse",
        type=Path,
        help="refuse writes while this file exists: all, or the addresses in it",
    )
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")

    house = House(
        soc=args.soc,
        capacity_wh=args.capacity * 1000,
        peak_w=args.peak,
        load_w=args.load,
        sunrise=args.sunrise,
        sunset=args.sunset,
        speed=args.speed,
        refuse=args.refuse,
    )
    device = dataclasses.replace(build_device(DEFAULT_SEED, 1), action=house.answer)
    try:
        asyncio.run(serve(args.host, args.port, device))
    except KeyboardInterrupt:
        _LOGGER.info("stopped")


if __name__ == "__main__":
    main()
