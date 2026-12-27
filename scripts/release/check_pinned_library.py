#!/usr/bin/env python3
"""Check that the pinned library provides what the integration imports.

`manifest.json` pins `sungrow-modbus==X.Y.Z`, and Home Assistant pip-installs
that exact version on the first start after somebody copies the integration
in. So the integration's `from sungrow_modbus... import ...` lines are a
promise about a **published artefact**, and nothing else in this repository
tests that promise: every test, and the whole dev container, runs against the
editable install from `src/`, which satisfies any import the source tree can
satisfy. An integration that imports a module the pinned wheel lacks passes
every test, ruff and hassfest, and fails with an `ImportError` at the moment a
user clicks *Add integration*. This is unzipping the wheel to look, as a
command.

    make build                                                         # local build
    python scripts/release/check_pinned_library.py --wheel <one wheel>
    python scripts/release/check_pinned_library.py                     # PyPI

**Only the first mode is a CI gate**, and the distinction is the point:

- `--wheel` asks whether the wheel built from *this tree* serves *this*
  integration. That is answerable offline, and true whenever the tree is
  consistent, so CI and `make build` gate on it. It catches a module the build
  configuration does not pick up -- invisible to every other check, because an
  editable install has no build configuration.
- Without `--wheel` it downloads the version the manifest pins and asks the
  same question of it. On a development branch that is legitimately red: the
  integration moves ahead of the last release, which is why users install a
  release and not the branch. Run
  it before telling anyone to install something, and after a release.

Nothing here executes the downloaded wheel. Modules and their public names are
read with `ast`, so a wheel is inspected, never trusted.
"""

from __future__ import annotations

import argparse
import ast
import json
from pathlib import Path
import sys
import tempfile
import urllib.error
import urllib.request
import zipfile

REPO = Path(__file__).resolve().parents[2]
INTEGRATION = REPO / "custom_components" / "sungrow_modbus"
MANIFEST = INTEGRATION / "manifest.json"

#: The scripts that run on the published library rather than on a checkout:
#: the diagnosis, the capability test and the two wallbox tests, fetched by
#: their launchers through `uv`. Each pins the version the manifest does
#: (`sync_version.SCRIPTS`), so the same wheel has to serve their imports too.
SCRIPT_DIRECTORIES = (REPO / "device-diagnosis" / "scripts" / "python",)


def sources() -> list[Path]:
    """Every file whose library imports the pinned wheel has to satisfy."""
    found = sorted(INTEGRATION.glob("*.py"))
    for directory in SCRIPT_DIRECTORIES:
        found += sorted(directory.glob("*.py"))
    return found


LIBRARY = "sungrow_modbus"
DISTRIBUTION = "sungrow-modbus"
PYPI = "https://pypi.org/pypi/{name}/{version}/json"

# Exit codes, so a caller can tell "the promise is broken" from "I could not
# find out". A release must never treat the second as the first.
OK = 0
BROKEN = 1
UNDETERMINED = 2


def pinned_version() -> str:
    """Read the version manifest.json promises, straight out of `requirements`."""
    manifest = json.loads(MANIFEST.read_text())
    for requirement in manifest.get("requirements", []):
        name, _, version = requirement.partition("==")
        if name.strip() == DISTRIBUTION and version:
            return version.strip()
    raise SystemExit(f"{MANIFEST} has no {DISTRIBUTION}== pin in its requirements")


def required() -> dict[str, set[str]]:
    """Collect what the integration and the scripts import: module -> names.

    The empty module name is the package itself, so `from sungrow_modbus
    import TIERS` is recorded against `sungrow_modbus`.
    """
    wanted: dict[str, set[str]] = {}
    for source in sources():
        tree = ast.parse(source.read_text(), filename=str(source))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom):
                module = node.module or ""
                if module == LIBRARY or module.startswith(f"{LIBRARY}."):
                    names = {alias.name for alias in node.names}
                    wanted.setdefault(module, set()).update(names)
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name == LIBRARY or alias.name.startswith(f"{LIBRARY}."):
                        wanted.setdefault(alias.name, set())
    return wanted


def public_names(source: str, filename: str) -> set[str]:
    """Collect the module-level names a source file defines or imports.

    Read rather than executed, and deliberately generous: a name assigned
    inside `if TYPE_CHECKING` or under a `try` still counts, because the
    question here is "would this import resolve", not "is this good API".
    """
    names: set[str] = set()
    tree = ast.parse(source, filename=filename)
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef):
            names.add(node.name)
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    names.add(target.id)
        elif isinstance(node, ast.AnnAssign):
            if isinstance(node.target, ast.Name):
                names.add(node.target.id)
        elif isinstance(node, ast.ImportFrom | ast.Import):
            names.update(
                alias.asname or alias.name.split(".")[0] for alias in node.names
            )
    return names


def provided(wheel: Path) -> tuple[dict[str, set[str]], list[str]]:
    """Collect what a wheel provides: per module its names, plus the file list."""
    modules: dict[str, set[str]] = {}
    with zipfile.ZipFile(wheel) as archive:
        members = archive.namelist()
        for member in members:
            if not member.endswith(".py"):
                continue
            parts = member.split("/")
            if not parts or parts[0] != LIBRARY:
                continue
            source = archive.read(member).decode("utf-8")
            stem = (
                member.removesuffix(".py").replace("/", ".").removesuffix(".__init__")
            )
            modules[stem] = public_names(source, member)
    return modules, sorted(m for m in members if m.endswith(".py"))


#: Constructors whose result is definitely a library device, so that attribute
#: use on it can be checked. Deliberately a short list: a variable this cannot
#: prove is a device is left alone, because a false alarm in a release gate is
#: worse than a gap in one.
DEVICE_CONSTRUCTORS = frozenset({"SungrowInverter", "SungrowBattery", "SungrowWallbox"})


def attribute_names(source: str, filename: str) -> set[str]:
    """Collect the *attribute* names a library source makes available.

    Beyond `public_names`, because an import resolving is not the whole
    promise: the integration also reads attributes off library objects, and a
    renamed method ships as a perfectly good release and fails at runtime.

    Three things beyond the obvious, each because the library does it:

    * `self.x = ...` anywhere, since much of a device is assembled in
      `__init__` rather than declared on the class;
    * the keys of a `COMPONENTS` map, because each becomes an attribute via
      `setattr` and no static reader would otherwise see it;
    * class-level annotations, which is how the sub-device coordinators and
      the component holders declare what they hold.
    """
    names: set[str] = set()
    tree = ast.parse(source, filename=filename)
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef):
            names.add(node.name)
        if isinstance(node, ast.ClassDef):
            for item in node.body:
                if isinstance(item, ast.AnnAssign) and isinstance(
                    item.target, ast.Name
                ):
                    names.add(item.target.id)
                elif isinstance(item, ast.Assign):
                    names.update(t.id for t in item.targets if isinstance(t, ast.Name))
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Attribute) and (
                    getattr(target.value, "id", "") == "self"
                ):
                    names.add(target.attr)
            if any(
                getattr(t, "id", "") == "COMPONENTS" for t in node.targets
            ) and isinstance(node.value, ast.Dict):
                names.update(
                    k.value
                    for k in node.value.keys
                    if isinstance(k, ast.Constant) and isinstance(k.value, str)
                )
    return names


def _device_variables(function: ast.AST) -> set[str]:
    """Names inside one function that definitely hold a library device."""
    held: set[str] = set()
    for node in ast.walk(function):
        if (
            isinstance(node, ast.AnnAssign)
            and isinstance(node.target, ast.Name)
            and getattr(node.annotation, "id", "") in DEVICE_CONSTRUCTORS
        ):
            held.add(node.target.id)
        if (
            isinstance(node, ast.Assign)
            and len(node.targets) == 1
            and isinstance(node.targets[0], ast.Name)
        ):
            value = node.value
            if (
                isinstance(value, ast.Call)
                and (getattr(value.func, "id", "") in DEVICE_CONSTRUCTORS)
            ) or (isinstance(value, ast.Attribute) and value.attr == "device"):
                held.add(node.targets[0].id)
    args = getattr(function, "args", None)
    if args is not None:
        for arg in [*args.args, *args.kwonlyargs]:
            if getattr(arg.annotation, "id", "") in DEVICE_CONSTRUCTORS:
                held.add(arg.arg)
    return held


def unresolved_attributes(wheel: Path) -> dict[str, str]:
    """Attributes the integration reads off a library device that a wheel lacks.

    This is the half `required()` cannot see. It reads imports; a wheel can
    satisfy every one of them and still be missing the method somebody added
    last week. That gap is not hypothetical -- `field_names`,
    `probed_capabilities` and `inverter_serial` were all added to the library
    and used from the integration in one sitting.

    It only inspects variables it can *prove* hold a device, because a release
    gate that cries wolf gets switched off.
    """
    available: set[str] = set()
    with zipfile.ZipFile(wheel) as archive:
        for member in archive.namelist():
            if member.endswith(".py") and member.split("/")[0] == LIBRARY:
                available |= attribute_names(
                    archive.read(member).decode("utf-8"), member
                )
    missing: dict[str, str] = {}
    for path in sources():
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for function in ast.walk(tree):
            if not isinstance(function, ast.FunctionDef | ast.AsyncFunctionDef):
                continue
            held = _device_variables(function)
            for node in ast.walk(function):
                if (
                    isinstance(node, ast.Attribute)
                    and isinstance(node.value, ast.Name)
                    and node.value.id in held
                    and node.attr not in available
                ):
                    missing[node.attr] = f"{path.name}:{node.lineno}"
    return missing


def module_aliases(tree: ast.Module, modules: dict[str, set[str]]) -> dict[str, str]:
    """Return the names one file gives a library module, and which module each is.

    `from sungrow_modbus import battery`, `from sungrow_modbus.wallbox import
    managed_test as mt`. A name the file also binds to anything else is left
    out: which of the two a use means is not knowable here.
    """
    aliases: dict[str, str] = {}
    bound: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module and not node.level:
            for alias in node.names:
                if f"{node.module}.{alias.name}" in modules:
                    aliases[alias.asname or alias.name] = f"{node.module}.{alias.name}"
        elif isinstance(node, ast.Name) and not isinstance(node.ctx, ast.Load):
            bound.add(node.id)
        elif isinstance(node, ast.arg):
            bound.add(node.arg)
    return {name: module for name, module in aliases.items() if name not in bound}


def unresolved_module_members(wheel: Path) -> dict[str, str]:
    """`module.name` uses whose name the wheel's module lacks.

    `from sungrow_modbus import battery` resolves against any wheel with that
    package, and `battery.probe_units(...)` then fails on the first one that
    predates the function.
    """
    modules, _files = provided(wheel)
    missing: dict[str, str] = {}
    for path in sources():
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        aliases = module_aliases(tree, modules)
        for node in ast.walk(tree):
            if not (
                isinstance(node, ast.Attribute)
                and isinstance(node.value, ast.Name)
                and (module := aliases.get(node.value.id))
            ):
                continue
            if node.attr in modules[module] or f"{module}.{node.attr}" in modules:
                continue
            if not node.attr.startswith("__"):
                missing.setdefault(
                    f"{module}.{node.attr}", f"{path.name}:{node.lineno}"
                )
    return missing


def class_members(wheel: Path) -> dict[str, set[str]]:
    """Collect, per class the wheel defines, the names its body and bases give.

    Bases are followed by name, within the wheel only: an enum's own `value`
    and `name` come from the standard library, which is why
    `unresolved_class_members` asks only about UPPER_CASE names.
    """
    bodies: dict[str, set[str]] = {}
    bases: dict[str, list[str]] = {}
    with zipfile.ZipFile(wheel) as archive:
        for member in archive.namelist():
            if not (member.endswith(".py") and member.split("/")[0] == LIBRARY):
                continue
            tree = ast.parse(archive.read(member).decode("utf-8"), filename=member)
            for node in ast.walk(tree):
                if not isinstance(node, ast.ClassDef):
                    continue
                names = bodies.setdefault(node.name, set())
                for item in node.body:
                    if isinstance(item, ast.Assign):
                        names.update(
                            t.id for t in item.targets if isinstance(t, ast.Name)
                        )
                    elif isinstance(item, ast.AnnAssign) and isinstance(
                        item.target, ast.Name
                    ):
                        names.add(item.target.id)
                    elif isinstance(
                        item, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef
                    ):
                        names.add(item.name)
                bases.setdefault(node.name, []).extend(
                    base.id for base in node.bases if isinstance(base, ast.Name)
                )

    def resolve(name: str, seen: frozenset[str] = frozenset()) -> set[str]:
        found = set(bodies.get(name, set()))
        for base in bases.get(name, []):
            if base not in seen:
                found |= resolve(base, seen | {name})
        return found

    return {name: resolve(name) for name in bodies}


def unresolved_class_members(wheel: Path) -> dict[str, str]:
    """`Class.MEMBER` uses whose member the wheel's class lacks.

    The third half. `from sungrow_modbus... import Capability` resolves
    against any wheel that has the enum, and `Capability.DISCHARGE_SCHEDULE`
    then fails at import time on every install whose wheel predates the
    member -- in a module-level description table, before the integration
    has even loaded. Only UPPER_CASE members are asked about (enum members and
    class constants), so an enum's inherited `value` never cries wolf.
    """
    members = class_members(wheel)
    missing: dict[str, str] = {}
    for path in sources():
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        classes: dict[str, str] = {}
        for node in tree.body:
            if isinstance(node, ast.ImportFrom) and (
                (node.module or "") == LIBRARY
                or (node.module or "").startswith(f"{LIBRARY}.")
            ):
                for alias in node.names:
                    if alias.name in members:
                        classes[alias.asname or alias.name] = alias.name
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Attribute)
                and isinstance(node.value, ast.Name)
                and node.value.id in classes
                and node.attr.isupper()
                and node.attr not in members[classes[node.value.id]]
            ):
                key = f"{classes[node.value.id]}.{node.attr}"
                missing.setdefault(key, f"{path.name}:{node.lineno}")
    return missing


def class_parameters(wheel: Path) -> tuple[dict[str, set[str]], set[str]]:
    """Per class the wheel defines, the keywords its constructor accepts.

    Two sources, because the library uses both: a dataclass declares its
    fields as annotated class-level names, and a hand-written `__init__`
    declares parameters. Bases are followed by name within the wheel, so a
    subclass of a dataclass inherits its fields.

    The second return is the classes that take `**kwargs`, which accept any
    keyword and must therefore never be reported.
    """
    fields: dict[str, set[str]] = {}
    bases: dict[str, list[str]] = {}
    open_ended: set[str] = set()
    with zipfile.ZipFile(wheel) as archive:
        for member in archive.namelist():
            if not (member.endswith(".py") and member.split("/")[0] == LIBRARY):
                continue
            tree = ast.parse(archive.read(member).decode("utf-8"), filename=member)
            for node in ast.walk(tree):
                if not isinstance(node, ast.ClassDef):
                    continue
                names = fields.setdefault(node.name, set())
                for item in node.body:
                    if isinstance(item, ast.AnnAssign) and isinstance(
                        item.target, ast.Name
                    ):
                        names.add(item.target.id)
                    elif isinstance(item, ast.FunctionDef) and item.name == "__init__":
                        names.update(
                            arg.arg
                            for arg in [*item.args.args, *item.args.kwonlyargs]
                            if arg.arg != "self"
                        )
                        if item.args.kwarg is not None:
                            open_ended.add(node.name)
                bases.setdefault(node.name, []).extend(
                    base.id for base in node.bases if isinstance(base, ast.Name)
                )

    def resolve(name: str, seen: frozenset[str] = frozenset()) -> set[str]:
        found = set(fields.get(name, set()))
        for base in bases.get(name, []):
            if base in open_ended:
                open_ended.add(name)
            if base not in seen:
                found |= resolve(base, seen | {name})
        return found

    return {name: resolve(name) for name in fields}, open_ended


def unresolved_keywords(wheel: Path) -> dict[str, str]:
    """`Class(keyword=...)` calls whose keyword the wheel's class does not take.

    The fourth half, and the one that cost a day. `Options` gained
    `configured_battery_w` and the integration started passing it in the same
    commit; the pin still named the release before it, every import resolved,
    and the capability test died on the first press with
    `TypeError: Options.__init__() got an unexpected keyword argument`
    (#786, Korsberg, 2026-11-18).

    Nothing earlier here could see it: a keyword is not an import, not an
    attribute read off a device, and not an UPPER_CASE class member.

    As conservative as its neighbours. Only a class imported by name from the
    library, or used through one of its modules, is asked about, a class
    taking `**kwargs` is never reported, and a call this cannot resolve is
    left alone.
    """
    parameters, open_ended = class_parameters(wheel)
    modules, _files = provided(wheel)
    missing: dict[str, str] = {}
    for path in sources():
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        classes: dict[str, str] = {}
        for node in tree.body:
            if isinstance(node, ast.ImportFrom) and (
                (node.module or "") == LIBRARY
                or (node.module or "").startswith(f"{LIBRARY}.")
            ):
                for alias in node.names:
                    if alias.name in parameters:
                        classes[alias.asname or alias.name] = alias.name
        aliases = module_aliases(tree, modules)
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            name = None
            if isinstance(node.func, ast.Name):
                name = classes.get(node.func.id)
            elif (
                isinstance(node.func, ast.Attribute)
                and isinstance(node.func.value, ast.Name)
                and node.func.value.id in aliases
                and node.func.attr in parameters
            ):
                name = node.func.attr
            if name is None or name in open_ended:
                continue
            for keyword in node.keywords:
                if keyword.arg is None:  # **mapping: any keyword, unknowable
                    continue
                if keyword.arg not in parameters[name]:
                    key = f"{name}(... {keyword.arg}=...)"
                    missing.setdefault(key, f"{path.name}:{node.lineno}")
    return missing


def download(version: str, into: Path) -> Path:
    """Fetch the wheel for one published version. Raises on anything unclear."""
    url = PYPI.format(name=DISTRIBUTION, version=version)
    try:
        with urllib.request.urlopen(url, timeout=30) as answer:
            release = json.load(answer)
    except urllib.error.HTTPError as error:
        if error.code == 404:
            raise LookupError(f"{DISTRIBUTION} {version} is not on PyPI") from error
        raise LookupError(f"PyPI answered {error.code} for {version}") from error
    except OSError as error:  # no network, DNS, TLS
        raise LookupError(f"could not reach PyPI: {error}") from error

    wheels = [f for f in release.get("urls", []) if f["filename"].endswith(".whl")]
    if not wheels:
        raise LookupError(f"{DISTRIBUTION} {version} has no wheel on PyPI")
    wheel = wheels[0]
    target = into / wheel["filename"]
    try:
        with urllib.request.urlopen(wheel["url"], timeout=60) as answer:
            target.write_bytes(answer.read())
    except OSError as error:
        raise LookupError(f"could not download {wheel['filename']}: {error}") from error
    return target


def report(wheel: Path, label: str) -> int:
    """Print the comparison, and return the exit code that describes it."""
    modules, files = provided(wheel)
    wanted = required()

    gaps: list[str] = []
    for module in sorted(wanted):
        if module not in modules:
            gaps.append(f"module {module} is not in the wheel")
            continue
        for name in sorted(wanted[module] - modules[module]):
            # `from sungrow_modbus import diagnosis_document` names a *submodule*,
            # which resolves at runtime without appearing anywhere in the
            # package's `__init__.py`. Checking only module-level names calls
            # that a missing symbol -- and it is how this integration reaches
            # the diagnosis tables, so getting it wrong would have made the
            # script cry wolf on a correct tree.
            if f"{module}.{name}" in modules:
                continue
            gaps.append(f"{module} does not provide {name}")

    # The other half. An import can resolve against a wheel that is still
    # missing the method added beside it -- which fails later, at runtime, on
    # somebody's inverter rather than here.
    attributes = unresolved_attributes(wheel)
    gaps += [
        f"a device has no {attr} in this wheel (used at {where})"
        for attr, where in sorted(attributes.items())
    ]
    gaps += [
        f"{member} is not in this wheel (used at {where})"
        for member, where in sorted(
            (unresolved_class_members(wheel) | unresolved_module_members(wheel)).items()
        )
    ]
    gaps += [
        f"this wheel's {call} takes no such keyword (passed at {where})"
        for call, where in sorted(unresolved_keywords(wheel).items())
    ]

    print(f"imports      {len(wanted)} library modules, integration and scripts")
    print(f"wheel        {wheel.name} -- {len(files)} modules ({label})")
    if not gaps:
        print("verdict      every import and device attribute resolves against ")
        print(f"             {DISTRIBUTION} {label}")
        return OK

    print("verdict      the pin does not provide what the integration uses")
    for gap in gaps:
        print(f"  {gap}")
    print()
    print("A copy of this integration installed against that version will fail")
    print("to start, or to read a device, and so will a diagnosis or capability test")
    print("fetched through uv. Either release a version that has it,")
    print("or do not use it yet: `python scripts/release/sync_version.py --set X.Y.Z`")
    print("moves every pin.")
    return BROKEN


def main(argv: list[str] | None = None) -> int:
    """Run the check against a local wheel, or against the pinned release."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--wheel",
        type=Path,
        help="a locally built wheel to check instead of the published one",
    )
    args = parser.parse_args(argv)

    if args.wheel:
        if not args.wheel.is_file():
            print(f"no such wheel: {args.wheel}", file=sys.stderr)
            return UNDETERMINED
        return report(args.wheel, "built here")

    version = pinned_version()
    with tempfile.TemporaryDirectory() as scratch:
        try:
            wheel = download(version, Path(scratch))
        except LookupError as error:
            print(f"undetermined  {error}", file=sys.stderr)
            print(
                "              nothing is proven either way; a release must not "
                "read this as success",
                file=sys.stderr,
            )
            return UNDETERMINED
        return report(wheel, f"PyPI {version}, the version manifest.json pins")


if __name__ == "__main__":
    raise SystemExit(main())
