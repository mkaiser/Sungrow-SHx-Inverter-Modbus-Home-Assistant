"""A document from the button is named the way this repository names one.

Two tools write this format:
`device-diagnosis/scripts/python/sungrow_diagnosis.py` from a
terminal, and the diagnosis button inside Home Assistant. They already agree on
the schema, the probe table, the stand-in and the vocabulary. The filename was
the last thing they did not agree on, and it is the one a maintainer sees
first — twenty documents in a downloads folder sort by name or they do not
sort at all, and `device-diagnosis/` should be able to take one without
renaming it.

`diagnosis_document.label_for` derives that name from the **published document
alone**, where the scanner derives it from the structures it holds before
publishing. The proof that the two arrive at the same answer is not a pair of
unit tests: it is the corpus. Every diagnosis this repository has committed
was named by the scanner, so re-deriving each name from its own file is a
check against nine real readings from four houses, including the awkward ones
— a slave with no battery of its own, a third-party pack, a dongle read twice.
"""

import json
from pathlib import Path

import pytest

from sungrow_modbus.diagnosis_document import label_for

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
#: (`diagnosis_document.SCHEMA`'s note on 30). A committed document is never
#: renamed, so one written before carries the words of its day.
RULES_OF_30 = 30


def _derives(document: dict, stem: str) -> bool:
    """Whether `stem` is the name `document` derives, address suffix allowed.

    Before 30 a sibling probe could not say `refused`, so silence at unit 200
    on a cable was named a third-party pack (`battery-unknown` today), and a
    measured module was named `winet` (`module` today).
    """
    label = label_for(document)
    names = [label]
    if int(document.get("schema") or 0) < RULES_OF_30:
        names.append(label.replace("-battery-unknown", "-battery-thirdparty", 1))
        if label.endswith("-module"):
            names.append(label.removesuffix("-module") + "-winet")
    return any(stem == name or stem.startswith(f"{name}-") for name in names)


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
