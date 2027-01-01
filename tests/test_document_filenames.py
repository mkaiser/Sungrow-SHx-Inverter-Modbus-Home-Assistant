"""A document from the button is named the way this repository names one.

Two tools write this format:
`device-diagnosis/scripts/python/sungrow_diagnosis.py` from a
terminal, and the diagnosis button inside Home Assistant. They already agree on
the schema, the probe table, the stand-in and the vocabulary. The filename was
the last thing they did not agree on, and it is the one a maintainer sees
first — twenty documents in a downloads folder sort by name or they do not
sort at all, and `device-diagnosis/` should be able to take one without
renaming it.

`document_label.label_for` derives that name from the **published document
alone**, where the scanner derives it from the structures it holds before
publishing. The proof that the two arrive at the same answer is not a pair of
unit tests: it is the corpus. Every diagnosis this repository has committed
was named by the scanner, so re-deriving each name from its own file is a
check against nine real readings from four houses, including the awkward ones
— a slave with no battery of its own, a third-party pack, a dongle read twice.
"""

import json
from pathlib import Path
import re

import pytest

from sungrow_modbus.document_label import label_for

from .corpus import ALL_DOCUMENTS, INVERTER_DOCUMENTS


def test_there_are_documents_to_check_against() -> None:
    """Otherwise the parametrised test below passes by having nothing to do."""
    assert len(INVERTER_DOCUMENTS) >= 5


@pytest.mark.parametrize("path", INVERTER_DOCUMENTS, ids=lambda p: p.stem[:40])
def test_a_committed_document_derives_its_own_filename(path: Path) -> None:
    """The name on disk, rebuilt from what is inside the file.

    A committed name may carry one extra part that the label never does: when
    a directory already holds that name from a *different* address, the
    scanner appends the address tail rather than overwriting. That is a
    property of the directory and not of the document — one dongle read on
    both its interfaces produces two legitimate readings with one label — so
    the suffix is allowed for, and so are the words of a document's day.
    """
    document = json.loads(path.read_text(encoding="utf-8"))

    assert _derives(document, path.stem), (
        f"{path.name} does not derive from its own contents"
    )


#: The schema from which the battery and transport words follow today's rules
#: (`device-diagnosis/reference.md`, 30). A committed document is never
#: renamed, so one written before carries the words of its day.
RULES_OF_30 = 30


def _derives(document: dict, stem: str) -> bool:
    """Whether `stem` is the name `document` derives, address suffix allowed.

    Before 30 a sibling probe could not say `refused`, so silence at unit 200
    on a cable was named a third-party pack (`battery-unknown` today), and a
    measured module was named `winet` (`module` today). Before 37 a pack was
    named by its capacity alone.
    """
    schema = int(document.get("schema") or 0)
    names = [label_for(document)]
    if schema < FAMILY_RULE_OF_37:
        names.append(_by_capacity_alone(document))
    if schema < RULES_OF_30:
        for label in list(names):
            names.append(label.replace("-battery-unknown", "-battery-thirdparty", 1))
            if label.endswith("-module"):
                names.append(label.removesuffix("-module") + "-winet")
    if schema < METER_RULE_OF_34:
        names += [_with_meter(name) for name in list(names)]
    return any(stem == name or stem.startswith(f"{name}-") for name in names)


#: The schema from which a pack is named in the family its firmware string
#: (13280) names, not by its capacity alone (`device-diagnosis/reference.md`,
#: *The battery word*). Two documents before it say `battery-sungrow` where
#: the family names an SBH250, and a committed document is never renamed.
FAMILY_RULE_OF_37 = 37


def _by_capacity_alone(document: dict) -> str:
    """Return the name `document` derived when a pack's family was not asked."""
    firmware = dict(document.get("firmware") or {}, battery=None)
    return label_for({**document, "firmware": firmware})


#: The schema from which a meter probe that answered 0 names no meter. Two
#: documents of one installation behind a Logger, written before, are named
#: `-meter-` from such a 0, and a committed document is never renamed.
METER_RULE_OF_34 = 34


def _with_meter(label: str) -> str:
    """Return `label` as it was when a probe's 0 named a meter."""
    if "-meter-" in label:
        return label
    return re.sub(r"(-battery-[a-z0-9]+)(?=-)", r"\1-meter", label, count=1)


def test_a_meter_named_from_a_zero_does_not_name_a_new_document() -> None:
    """The allowance is for the past only: from 34 a 0 is no meter."""
    path = next(
        p
        for p in INVERTER_DOCUMENTS
        if "-meter-" in p.name
        and "-meter-" not in label_for(json.loads(p.read_text(encoding="utf-8")))
    )
    document = json.loads(path.read_text(encoding="utf-8"))
    assert _derives(document, path.stem)

    document["schema"] = METER_RULE_OF_34
    assert not _derives(document, path.stem)


def test_a_name_by_capacity_alone_does_not_name_a_new_document() -> None:
    """The allowance is for the past only: from 37 the family names the pack.

    bleughb's SBH reads 25.34 kWh, inside both SBH250's and SBR256's
    tolerance, so by capacity alone it was `battery-sungrow`.
    """
    path = next(p for p in INVERTER_DOCUMENTS if "-bleughb-" in p.name)
    assert "-battery-sungrow-" in path.name
    document = json.loads(path.read_text(encoding="utf-8"))
    assert "-battery-sbh250-" in label_for(document)
    assert _derives(document, path.stem)

    document["schema"] = FAMILY_RULE_OF_37
    assert not _derives(document, path.stem)


def test_the_words_of_before_30_do_not_name_a_new_document() -> None:
    """The allowance is for the past only: from 30 the old words fail."""
    path = next(p for p in INVERTER_DOCUMENTS if "-battery-thirdparty-" in p.name)
    document = json.loads(path.read_text(encoding="utf-8"))
    assert _derives(document, path.stem)

    document["schema"] = RULES_OF_30
    assert not _derives(document, path.stem)


@pytest.mark.parametrize(
    "path",
    [path for path in ALL_DOCUMENTS if path not in INVERTER_DOCUMENTS],
    ids=lambda p: p.stem[:40],
)
def test_every_kind_of_document_is_named_by_the_one_entry_point(path: Path) -> None:
    """A wallbox's, an iHomeManager's or an SG's document, through `label_for`.

    Each kind has its own deriver, and `label_for` routes to it by the
    document's `"document"`: handed straight to the inverter's naming, one
    comes out as `unknown-anonymous-battery-unreadable`.
    """
    document = json.loads(path.read_text(encoding="utf-8"))
    label = label_for(document)

    assert path.stem == label or path.stem.startswith(f"{label}-"), (
        f"{path.name} does not derive from its own contents"
    )
    assert not label.startswith("unknown-")


def test_a_name_never_carries_the_real_serial_or_a_full_address() -> None:
    """The guard that matters, asserted on the deriver rather than on files.

    A filename is published exactly as a document is, and it is the easier
    place to leak: the document's fields were designed around what may be
    said, while a name is assembled from whatever is to hand. So the
    stand-in is used only when it says it is one — `anon-` cannot occur in a
    Sungrow serial — and a serial handed over in the wrong field is dropped
    rather than slugified into something that slides past a search for it.
    """
    document = {
        "device": {
            "device_type_code": "0x0E03",
            "output_type": "three phase 3P4L",
            # Not a stand-in: the shape of a real serial, in the field the
            # stand-in belongs in. The name must refuse it.
            "serial_anonymized_hashed": "A123456789",
        },
        "user_inputs": {"reporter": "somebody", "transport": "direct_lan"},
        "connection": {"verdict": "direct to the inverter's LAN port"},
        "capability_probes": {},
    }

    label = label_for(document)

    assert "a123456789" not in label
    assert "A123456789" not in label
    # And the parts that are safe are still there, so the refusal is
    # specific rather than the whole name collapsing.
    assert label.startswith("sh10rt-3p-somebody")
