"""The diagnosis's single-versus-block comparison through a module."""

from __future__ import annotations

from modbus_connection import IllegalDataAddressError, ModbusTimeoutError
import pytest

from sungrow_modbus import read_framing
from sungrow_modbus.addresses import reg
from sungrow_modbus.model import Silent

#: One holding band of ten words from register 33201, read in blocks of five.
BANDS = (("holding", reg(33201), 10, "test band"),)
BLOCK = 5


class _Dongle:
    """Answer as a WiNet-S does: a read starting on 33208 gets its own copy.

    `words` is what the inverter holds; `alone` what the dongle answers a
    read that *starts* on that register with. Anything in `fails` raises.
    """

    def __init__(self, words, alone=None, fails=None, change=None):
        self.words = dict(words)
        self.alone = alone or {}
        self.fails = fails or {}
        self.change = change or {}
        self.calls: list[tuple[int, int]] = []

    async def read(self, space, address, count):
        assert space == "holding"
        self.calls.append((address, count))
        for register, error in self.fails.items():
            if address <= reg(register) < address + count:
                raise error
        # A setting the house changes after the first read of it.
        for register, word in self.change.items():
            if (reg(register), 1) in self.calls[:-1]:
                self.words[register] = word
        out = [self.words[a] for a in range(address + 1, address + 1 + count)]
        start = address + 1
        if start in self.alone:
            out[0] = self.alone[start]
        return out


def _inverter() -> dict[int, int]:
    return {33201 + i: 100 + i for i in range(10)}


def _dump(words: dict[int, int | None]) -> dict[str, int | None]:
    return {str(reg(register)): word for register, word in words.items()}


async def _compare(dongle, holding, **kwargs):
    return await read_framing.async_compare(
        dongle.read, holding, block=BLOCK, bands=BANDS, **kwargs
    )


async def test_a_word_read_alone_differently_is_named_by_register() -> None:
    words = _inverter()
    dongle = _Dongle(words, alone={33208: 0})
    section = await _compare(dongle, _dump(words))
    assert section["differs"] == [{"register": 33208, "block": 107, "alone": 0}]
    assert section["moved"] == [] and section["lost"] == []
    assert section["compared"] == section["of"] == 10
    assert section["not_reached"] is False
    # The difference is read again, block and single word both: the block
    # holding 33208 is 33206-33210.
    assert (reg(33206), 5) in dongle.calls
    assert dongle.calls.count((reg(33208), 1)) == 1 + read_framing.CONFIRMATIONS
    assert dongle.calls.count((reg(33206), 5)) == read_framing.CONFIRMATIONS


async def test_agreeing_words_cost_one_read_each() -> None:
    words = _inverter()
    dongle = _Dongle(words)
    section = await _compare(dongle, _dump(words))
    assert section["differs"] == [] and section["moved"] == []
    assert sorted(dongle.calls) == [(reg(r), 1) for r in sorted(words)]


async def test_a_setting_changed_between_the_reads_is_moved() -> None:
    # The dump read 107; the house wrote 85 before the comparison came.
    words = _inverter()
    dump = _dump(words)
    words[33208] = 85
    dongle = _Dongle(words)
    section = await _compare(dongle, dump)
    assert section["differs"] == []
    assert section["moved"] == [
        {"register": 33208, "block": 107, "block_again": 85, "alone": 85}
    ]


@pytest.mark.parametrize(
    "reads",
    [
        [1326, 1325, 1326, 1326, 1325],  # gerd's 5038, and the next block moved on
        [1326, 1325, 1327, 1325, 1326],  # the single reads disagree
    ],
)
async def test_a_measurement_that_moves_is_no_difference(reads: list[int]) -> None:
    """Alone, block, alone, block, alone, after a dump that read 1325."""
    answers = iter(reads)

    async def read(_space: str, address: int, count: int) -> list[int]:
        word = next(answers)
        return [word if a == reg(33208) else 0 for a in range(address, address + count)]

    section = await read_framing.async_compare(
        read, {str(reg(33208)): 1325}, block=BLOCK, bands=BANDS
    )
    assert section["differs"] == []
    assert [entry["register"] for entry in section["moved"]] == [33208]


@pytest.mark.parametrize(
    "error", [ModbusTimeoutError(), IllegalDataAddressError(), OSError()]
)
async def test_a_word_that_does_not_come_back_is_lost(error) -> None:
    # A timeout settles nothing, and a refusal is an answer but not a word:
    # neither may read as agreement.
    words = _inverter()
    dongle = _Dongle(words, fails={33203: error})
    section = await _compare(dongle, _dump(words))
    assert section["lost"] == [33203]
    assert section["differs"] == []


async def test_a_word_the_dump_did_not_answer_is_not_read() -> None:
    words = _inverter()
    dump = _dump(words)
    dump[str(reg(33204))] = None
    dongle = _Dongle(words)
    section = await _compare(dongle, dump)
    assert (reg(33204), 1) not in dongle.calls
    assert section["of"] == 9


async def test_a_silent_range_is_not_asked_again() -> None:
    words = _inverter()
    silent = Silent()
    silent.note("holding", reg(33202), 1)
    dongle = _Dongle(words)
    section = await _compare(dongle, _dump(words), silent=silent)
    assert (reg(33202), 1) not in dongle.calls
    assert section["lost"] == [33202]


async def test_the_budget_ends_it_without_claiming_coverage() -> None:
    words = _inverter()
    section = await _compare(_Dongle(words), _dump(words), budget=-1.0)
    assert section["compared"] == 0
    assert section["not_reached"] is True


async def test_progress_counts_each_word() -> None:
    words = _inverter()
    seen: list[tuple[int, int]] = []
    await _compare(
        _Dongle(words), _dump(words), on_progress=lambda d, t: seen.append((d, t))
    )
    assert seen == [(n, 10) for n in range(1, 11)]


def test_published_drops_what_the_dump_masks() -> None:
    section = {
        "schema": 1,
        "differs": [
            {"register": 33208, "block": 107, "alone": 0},
            {"register": 33209, "block": 108, "alone": 0},
        ],
        "moved": [{"register": 33209, "block": 1, "block_again": 2, "alone": 2}],
        "lost": [33208, 33209],
    }
    masked = {str(reg(33208)): 107, str(reg(33209)): None}
    out = read_framing.published(section, masked)
    assert out["differs"] == [{"register": 33208, "block": 107, "alone": 0}]
    assert out["moved"] == []
    assert out["lost"] == [33208]


@pytest.mark.parametrize(
    ("connection", "dump", "wanted"),
    [
        ({"winet_restricted_block_6100": "refused"}, {"holding": {}}, True),
        # A timeout says nothing about the transport.
        ({"winet_restricted_block_6100": "timeout"}, {"holding": {}}, False),
        ({"winet_restricted_block_6100": "answered"}, {"holding": {}}, False),
        ({"winet_restricted_block_6100": "refused"}, None, False),
        ({"winet_restricted_block_6100": "refused"}, {"input": {}}, False),
    ],
)
def test_wanted_only_through_a_module(connection, dump, wanted) -> None:
    assert read_framing.wanted(connection, dump) is wanted


def test_the_published_section_reaches_the_document() -> None:
    from sungrow_modbus.diagnosis_document import assemble_document

    section = {
        "schema": 1,
        "compared": 1,
        "of": 1,
        "not_reached": False,
        "differs": [{"register": 33208, "block": 85, "alone": 0}],
        "moved": [],
        "lost": [],
    }
    document = assemble_document(
        command_line="home assistant diagnostics",
        read_at="2026-12-31T12:00:00Z",
        user_inputs={"reporter": "anonymous"},
        host="192.168.178.35",
        device_type_code="0x0E03",
        output_type=1,
        serial="A123456789",
        firmware={"inverter": "V1"},
        connection={"winet_restricted_block_6100": "refused"},
        readings={"values": {}},
        capability_probes={},
        register_dump={"holding": {str(reg(33208)): 85}},
        read_framing=section,
    )
    assert document["read_framing"] == section
    keys = list(document)
    assert keys.index("read_framing") == keys.index("register_dump") + 1
