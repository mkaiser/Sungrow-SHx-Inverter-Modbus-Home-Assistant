"""Every form a person can see has words on it.

Two of these shipped without, and neither failed anything. `run_capability_test`
was a registered action with no entry in `strings.json`, so the one action that
**writes to somebody's inverter** would have appeared in the picker as a slug
with no description. `async_step_manual` showed a real form with no title, no
description and raw field keys -- and it is the fallback path, reached only
after automatic discovery has already failed, which is the worst moment to hand
somebody a form that looks broken.

Neither is the kind of thing a test usually catches, because nothing raises:
Home Assistant renders the key and moves on. So these compare the code against
the strings directly.
"""

from __future__ import annotations

import ast
import json
from pathlib import Path
import re
import sys

import pytest
import yaml

INTEGRATION = (
    Path(__file__).resolve().parent.parent / "custom_components/sungrow_modbus"
)


def _strings() -> dict:
    return json.loads((INTEGRATION / "strings.json").read_text())


def _english() -> dict:
    return json.loads((INTEGRATION / "translations/en.json").read_text())


def _flow_modules(flow: str) -> list[str]:
    """Every module a flow's steps are cut into: `config_flow.py` and its parts."""
    return sorted(path.name for path in INTEGRATION.glob(f"{flow}_flow*.py"))


def _steps_showing_a_form(module: str) -> set[str]:
    """Flow steps that call `async_show_form`, and therefore need words.

    A step that only decides where to go next shows nothing, so it needs
    nothing -- `user` and `start_over` are both pure redirects. Asking the
    source which ones render is the only way to tell
    them apart without listing them by hand and watching that list rot.
    """
    tree = ast.parse((INTEGRATION / module).read_text())
    showing: set[str] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
            continue
        if not node.name.startswith("async_step_"):
            continue
        for call in ast.walk(node):
            if isinstance(call, ast.Call) and getattr(call.func, "attr", "") == (
                "async_show_form"
            ):
                showing.add(node.name[len("async_step_") :])
    return showing


def test_english_is_exactly_strings():
    """`en.json` is what Home Assistant reads; `strings.json` is the source.

    Exactly, but for the references hassfest asks for (`[%key:...%]`), which
    `en.json` carries resolved: Home Assistant does not resolve them for a
    custom integration.
    """
    sys.path.insert(0, str(INTEGRATION.parents[1] / "scripts" / "generate"))
    from descriptions import resolve_references

    assert resolve_references(_strings()) == _english()


@pytest.mark.parametrize(
    "target", ["config::step::user::missing", "config::step::user::title::deeper"]
)
def test_a_reference_to_no_text_names_itself(target: str) -> None:
    """A mistyped reference stops the generator with its path, not a traceback."""
    sys.path.insert(0, str(INTEGRATION.parents[1] / "scripts" / "generate"))
    from descriptions import resolve_references

    document = {
        "config": {"step": {"user": {"title": "Set up"}}},
        "options": {"title": f"[%key:component::sungrow_modbus::{target}%]"},
    }
    with pytest.raises(SystemExit, match=target):
        resolve_references(document)


def test_every_form_step_has_a_title_and_field_labels():
    """A form with no strings renders its keys, which looks like a bug to a user."""
    strings = _strings()
    described = {
        **strings["config"].get("step", {}),
        **strings.get("options", {}).get("step", {}),
    }

    missing = sorted(
        s
        for flow in ("config", "options")
        for module in _flow_modules(flow)
        for s in _steps_showing_a_form(module)
        if s not in described
    )
    assert not missing, f"steps that show a form but have no strings: {missing}"

    for name, step in described.items():
        assert step.get("title") or step.get("description"), f"{name} says nothing"


def test_every_abort_reason_has_a_message():
    """An abort with no string shows the reason slug and explains nothing.

    These are the endings a flow can reach -- already configured, cannot
    connect, no serial number -- and they are the only thing a person sees when
    setup stops.
    """
    strings = _strings()
    for flow in ("config", "options"):
        used = {
            kw.value.value
            for module in _flow_modules(flow)
            for node in ast.walk(ast.parse((INTEGRATION / module).read_text()))
            if isinstance(node, ast.Call)
            for kw in node.keywords
            if kw.arg == "reason" and isinstance(kw.value, ast.Constant)
        }
        known = {**strings["config"].get("abort", {}), **strings[flow].get("abort", {})}
        missing = sorted(r for r in used if r not in known)
        assert not missing, f"{flow} flow: abort reasons with no message: {missing}"


def test_every_action_is_described_in_both_files():
    """`services.yaml` says what an action takes; the strings say what it is."""
    actions = yaml.safe_load((INTEGRATION / "services.yaml").read_text())
    strings = _strings()["services"]

    assert sorted(actions) == sorted(strings)
    for name, action in actions.items():
        assert strings[name].get("name"), f"{name} has no name"
        assert strings[name].get("description"), f"{name} has no description"
        fields = set((action or {}).get("fields", {}) or {})
        assert fields == set(strings[name].get("fields", {}) or {}), name


def test_every_repair_issue_has_a_message():
    """A repair with no strings is a warning triangle that explains nothing."""
    described = set(_strings().get("issues", {}))
    used = {
        kw.value.value
        for path in INTEGRATION.glob("*.py")
        if "repair" in path.name
        for node in ast.walk(ast.parse(path.read_text()))
        if isinstance(node, ast.Call)
        for kw in node.keywords
        if kw.arg == "translation_key" and isinstance(kw.value, ast.Constant)
    }

    missing = sorted(k for k in used if k not in described)
    assert not missing, f"repair issues with no strings: {missing}"


def test_a_fixable_repair_has_its_text_only_in_the_fix_flow():
    """An issue takes `description` or `fix_flow` in hassfest, never both.

    `make check` does not run hassfest, and the release workflow does: an
    issue carrying both stopped a release at the tag.
    """
    for name in ("strings.json", "translations/en.json", "translations/de.json"):
        issues = json.loads((INTEGRATION / name).read_text()).get("issues", {})
        both = sorted(
            key
            for key, issue in issues.items()
            if "description" in issue and "fix_flow" in issue
        )
        assert not both, f"{name}: description beside fix_flow in {both}"
        unworded = sorted(
            key
            for key, issue in issues.items()
            if "description" not in issue and "fix_flow" not in issue
        )
        assert not unworded, f"{name}: neither description nor fix_flow in {unworded}"


def test_no_translation_string_carries_a_url() -> None:
    """Hassfest refuses one, and `make check` does not run it.

    A URL goes in through `description_placeholders` instead.
    """

    def urls(node: object, path: str) -> list[str]:
        if isinstance(node, dict):
            return [
                found
                for key, value in node.items()
                for found in urls(value, f"{path}.{key}")
            ]
        if isinstance(node, str) and re.search(r"https?://", node):
            return [path]
        return []

    assert urls(_strings(), "") == []
    assert urls(_english(), "") == []


def test_no_flow_text_repeats_another():
    """A config or options flow text that repeats another is a reference to it.

    hassfest warns on each copy (`find_duplicate_strings` in Home Assistant's
    `script/hassfest/translations.py`): the same step description, field
    label, field description, abort or error, word for word, written twice.
    Mirrored here, so a copy fails the gate rather than a release run's log.
    """
    reference = re.compile(r"^\[%key:.+%\]$")
    copies: dict[tuple[str, str], list[str]] = {}
    strings = _strings()
    for flow in ("config", "options"):
        for step_id, step in strings.get(flow, {}).get("step", {}).items():
            texts = [("description", "description", step.get("description"))]
            for kind in ("data", "data_description"):
                texts += [
                    (kind, f"{kind}.{field}", value)
                    for field, value in step.get(kind, {}).items()
                ]
            for kind, where, value in texts:
                if isinstance(value, str) and not reference.match(value):
                    copies.setdefault((kind, value), []).append(
                        f"{flow}.step.{step_id}.{where}"
                    )
        for kind in ("abort", "error"):
            for key, value in strings.get(flow, {}).get(kind, {}).items():
                if isinstance(value, str) and not reference.match(value):
                    copies.setdefault(("message", value), []).append(
                        f"{flow}.{kind}.{key}"
                    )
    repeated = [paths for paths in copies.values() if len(paths) > 1]
    assert not repeated, f"write the copies as [%key:...%] references: {repeated}"


def _exception_keys() -> set[str]:
    """Every key an error of this integration is raised or sent with.

    An error names its text by `translation_domain` and `translation_key`, as
    a service's refusal and the dashboard's websocket refusals do; the
    interactive diagnosis names its refusals by constant (`REFUSALS`).
    """
    from custom_components.sungrow_modbus.interactive_diagnosis import REFUSALS

    return set(REFUSALS) | {
        kw.value.value
        for path in INTEGRATION.glob("*.py")
        for node in ast.walk(ast.parse(path.read_text()))
        if isinstance(node, ast.Call)
        and any(kw.arg == "translation_domain" for kw in node.keywords)
        for kw in node.keywords
        if kw.arg == "translation_key" and isinstance(kw.value, ast.Constant)
    }


@pytest.mark.parametrize(
    "name", ["strings.json", "translations/en.json", "translations/de.json"]
)
def test_every_error_has_a_message_in_each_language(name: str) -> None:
    """A key without its text reaches the card, or the action's caller, as a slug.

    The dashboard's cards show a refusal by its key in the reader's language
    (`errorText` in `frontend/shared.js`), so each key needs its German too.
    """
    exceptions = json.loads((INTEGRATION / name).read_text()).get("exceptions", {})
    keys = _exception_keys()
    assert {"dashboard_device_not_loaded", "interactive_step_running"} <= keys
    missing = sorted(key for key in keys if not exceptions.get(key, {}).get("message"))
    assert not missing, f"{name}: errors with no message: {missing}"
