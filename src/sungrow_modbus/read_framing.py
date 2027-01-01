"""Whether a communication module answers one register alone as it does in a block.

A WiNet-S answers a read by its first register: one that starts on a register
it tracks gets the dongle's own copy, any other goes through to the inverter.
Measured at bar12 (P023) and gerd (P022) on 2026-12-19, cable beside dongle:
the dump's blocks through the dongle held the cable's word at all 487 holding
addresses, while reads of one register were wrong at 18 and 8 of them, the
charge window 33210-33214 among them (wiki: dongle read framing). Through a
WiNet-S2 an MG6RL read 33208 as 0 alone and 85 in a block (#786), and no S2
had been compared. An MG has no LAN port of its own, so its dongle is the only
way to read it.

So a diagnosis taken through a module reads every holding word that answered
in its dump once more, alone, and publishes where the two differ. Holding
only: those are the settings a restore writes back, nearly all of them stand
still, and there are about 490 of them. A difference is read again --
the block and the single register both, `CONFIRMATIONS` times -- before it is
called one, so a word that changed in between is `moved`, not `differs`. Read
only.

Which of two answers is the inverter's needs a cable beside the dongle; this
says only that there are two. And it says so for the moment it ran: the
dongle refreshes its copy, and nine of bar12's eighteen agreed again on
2026-12-31. A register missing from `differs` is not cleared for good.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
import time
from typing import Any

from modbus_connection import ModbusError

from .addresses import reg, register_number
from .dump import BLOCK, DUMP_BANDS, Read
from .model import Silent

#: The section's own version, beside the document's `SCHEMA`.
SCHEMA = 1

#: Seconds the comparison may take. 487 single reads took 84 s through a
#: WiNet-S over a VPN (bar12, 2026-12-31) and about 185 s through gerd's behind
#: a proxy (2027-01-01), where 180 s ended 13 words early, two of his eight
#: differences among them. A slower link still ends here, and the section says
#: what it did not cover (`not_reached`).
BUDGET = 300.0

#: How often a difference is read again, block and single word, before it is
#: called one. Once was not enough: 5038, a measurement among the settings, read
#: 1325, 1326, 1325, 1326 at gerd and passed for a dongle's stale copy.
CONFIRMATIONS = 2

#: Called with (words compared, words to compare).
Progress = Callable[[int, int], None]


def wanted(
    connection: Mapping[str, Any], register_dump: Mapping[str, Any] | None
) -> bool:
    """Whether a diagnosis takes the comparison: a dump, through a module.

    Through a module is 6100 **refused**, an exception from the path -- not
    a timeout, which settles nothing about the transport. Over the
    inverter's own port every read goes to the inverter, so the comparison
    would add a minute to every cable diagnosis to find nothing.
    """
    if not register_dump or not isinstance(register_dump.get("holding"), Mapping):
        return False
    return connection.get("winet_restricted_block_6100") == "refused"


def _block_of(
    address: int, bands: tuple[tuple[str, int, int, str], ...], block: int
) -> tuple[int, int] | None:
    """Return the dump's block holding `address`: its first address and size."""
    for space, start, count, _why in bands:
        if space != "holding" or not start <= address < start + count:
            continue
        first = start + (address - start) // block * block
        return first, min(block, start + count - first)
    return None


async def _async_word(read: Read, address: int, count: int, at: int) -> int | None:
    """Read `count` holding words from `address` and return the one at `at`.

    None where no word came back: a timeout, a lost link, what
    `model.SETTLES_NOTHING` names (a busy dongle's 0x04 among them), or a
    refusal. A refusal is an answer, but not a word, so the caller records it
    with the rest as `lost`.
    """
    try:
        words = await read("holding", address, count)
    except (ModbusError, TimeoutError, OSError):
        return None
    return int(words[at - address])


async def async_compare(
    read: Read,
    holding: Mapping[str, int | None],
    *,
    budget: float = BUDGET,
    block: int = BLOCK,
    bands: tuple[tuple[str, int, int, str], ...] = DUMP_BANDS,
    silent: Silent | None = None,
    on_progress: Progress | None = None,
) -> dict[str, Any]:
    """Read each answered holding word of a dump alone, and compare.

    `holding` is the dump's `holding` band, keyed by protocol address as a
    string, as `dump.async_dump` returns it, with the block reads' words.
    Each entry names its **register number**; what the published dump masks
    is dropped by `published`.
    """
    targets = sorted(int(key) for key, word in holding.items() if word is not None)
    differs: list[dict[str, int]] = []
    moved: list[dict[str, int]] = []
    lost: list[int] = []
    started = time.perf_counter()
    reached = 0
    for number, address in enumerate(targets, 1):
        if time.perf_counter() - started > budget:
            break
        reached = number
        if on_progress is not None:
            on_progress(number, len(targets))
        if silent is not None and silent.covers("holding", address, 1):
            lost.append(register_number(address))
            continue
        block_word = int(holding[str(address)])  # type: ignore[arg-type]
        alone = await _async_word(read, address, 1, address)
        if alone is None:
            lost.append(register_number(address))
            continue
        if alone == block_word:
            continue
        span = _block_of(address, bands, block)
        entry: dict[str, int] = {
            "register": register_number(address),
            "block": block_word,
            "alone": alone,
        }
        for _ in range(CONFIRMATIONS):
            again = await _async_word(read, *span, address) if span else None
            alone_again = await _async_word(read, address, 1, address)
            if again is None or alone_again is None:
                lost.append(register_number(address))
                break
            if (again, alone_again) != (block_word, alone):
                moved.append({**entry, "block_again": again, "alone": alone_again})
                break
        else:
            differs.append(entry)
    return {
        "schema": SCHEMA,
        "compared": reached,
        "of": len(targets),
        "not_reached": reached < len(targets),
        "differs": differs,
        "moved": moved,
        "lost": lost,
    }


def published(
    section: Mapping[str, Any], masked_holding: Mapping[str, int | None]
) -> dict[str, Any]:
    """Return the section without any register the published dump masks.

    The dump is masked in `assemble_document`, not by a caller, so the
    comparison may have read a word the document will not publish; this
    drops it, by the same rule: a register whose dump word is None in the
    published dump is not named here either.
    """

    def kept(register: int) -> bool:
        return masked_holding.get(str(reg(register))) is not None

    return {
        **section,
        "differs": [e for e in section.get("differs", []) if kept(e["register"])],
        "moved": [e for e in section.get("moved", []) if kept(e["register"])],
        "lost": [r for r in section.get("lost", []) if kept(r)],
    }
