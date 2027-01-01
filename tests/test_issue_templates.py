"""The issue forms take what a device is from a file, never from a typed field.

Model, firmware, connection and attached devices are read from a diagnosis or
the diagnostics download. GitHub also drops a form it cannot parse without a
word, so the shape it needs is checked here.
"""

from __future__ import annotations

from pathlib import Path
import re
from typing import Any

import pytest
import yaml

TEMPLATES = Path(__file__).resolve().parents[1] / ".github" / "ISSUE_TEMPLATE"
FORMS = sorted(p for p in TEMPLATES.glob("*.yml") if p.name != "config.yml")

#: What a register answers, so no field may ask for it.
READ_FROM_THE_DEVICE = re.compile(
    r"firmware|model|connect|transport|winet|battery|meter|wallbox|inverters",
    re.IGNORECASE,
)


def _load(path: Path) -> dict[str, Any]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _fields(path: Path) -> list[dict[str, Any]]:
    return [item for item in _load(path)["body"] if item["type"] != "markdown"]


def test_the_templates_are_forms_and_a_blank_issue_stays_open() -> None:
    """A Markdown template cannot require the file; a blank issue is the way out."""
    assert FORMS
    assert not list(TEMPLATES.glob("*.md"))
    assert _load(TEMPLATES / "config.yml")["blank_issues_enabled"] is True


@pytest.mark.parametrize("path", FORMS, ids=lambda p: p.name)
def test_the_form_is_one_github_shows(path: Path) -> None:
    form = _load(path)
    assert form["name"]
    assert form["description"]
    ids = [field["id"] for field in _fields(path)]
    assert len(ids) == len(set(ids))
    assert all(field["attributes"]["label"] for field in _fields(path))


@pytest.mark.parametrize("path", FORMS, ids=lambda p: p.name)
def test_no_field_asks_what_the_device_answers(path: Path) -> None:
    asked = [
        field["id"]
        for field in _fields(path)
        if READ_FROM_THE_DEVICE.search(f"{field['id']} {field['attributes']['label']}")
    ]
    assert not asked, f"{path.name} asks for what a diagnosis reads: {asked}"


def test_the_diagnosis_is_offered_first() -> None:
    """GitHub lists the forms by file name, so the number is the order."""
    names = [_load(path)["name"] for path in FORMS]
    assert names == ["Send a diagnosis", "Bug report", "Feature request"]


def test_a_bug_report_needs_the_file() -> None:
    fields = {f["id"]: f for f in _fields(TEMPLATES / "2-bug.yml")}
    assert fields["diagnostics"]["validations"]["required"] is True


def test_a_diagnosis_gets_the_label_the_ingest_looks_for() -> None:
    """The integration links to this file by name, with a title of its own."""
    form = _load(TEMPLATES / "1-diagnosis.yml")
    assert form["labels"] == ["diagnosis"]
    fields = {f["id"]: f for f in _fields(TEMPLATES / "1-diagnosis.yml")}
    assert fields["diagnosis"]["validations"]["required"] is True


def test_no_template_names_the_yaml_packages_file() -> None:
    for path in TEMPLATES.iterdir():
        assert "modbus_sungrow.yaml" not in path.read_text(encoding="utf-8"), path.name
