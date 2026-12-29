"""The zip a release carries, which is what the Marketplace and HACS install.

`hacs.json` names it, `.github/workflows/release.yml` builds and attaches it.
If the two disagree, or the files are not at the zip's root, every install and
every update of that release fails.
"""

from __future__ import annotations

import io
import json
from pathlib import Path
import shlex
import subprocess
import zipfile

import yaml

REPO = Path(__file__).resolve().parent.parent
INTEGRATION = "custom_components/sungrow_modbus"
HACS = json.loads((REPO / "hacs.json").read_text(encoding="utf-8"))
JOBS = yaml.safe_load(
    (REPO / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
)["jobs"]


def _step(job: str, name: str) -> dict:
    (step,) = [
        step
        for step in JOBS[job]["steps"]
        if name in (step.get("name", ""), step.get("uses", "").split("@")[0])
    ]
    return step


def test_the_release_attaches_the_file_hacs_json_names() -> None:
    assert HACS["zip_release"] is True
    name = HACS["filename"]
    assert _step("release", "Hand the integration's zip on")["with"]["path"] == name
    attached = _step("github", "softprops/action-gh-release")["with"]
    assert attached["files"] == name
    assert attached["fail_on_unmatched_files"] is True
    assert attached["overwrite_files"] is False


def test_pypi_is_never_handed_the_zip() -> None:
    """The `pypi` job uploads everything in the artifact it downloads."""
    handed = _step("release", "Hand the integration's zip on")["with"]["name"]
    taken = _step("pypi", "actions/download-artifact")["with"]["name"]
    assert handed != taken
    assert _step("github", "actions/download-artifact")["with"]["name"] == handed


def test_the_zip_holds_the_integration_at_its_root() -> None:
    """Built by the workflow's own command, to stdout instead of the file."""
    command = shlex.split(_step("release", "Zip the integration")["run"])
    assert command[:2] == ["git", "archive"]
    output = f"--output={HACS['filename']}"
    assert output in command
    command.remove(output)
    data = subprocess.run(command, cwd=REPO, capture_output=True, check=True).stdout
    tracked = subprocess.run(
        ["git", "ls-tree", "-r", "--name-only", f"HEAD:{INTEGRATION}"],
        cwd=REPO,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.splitlines()
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        files = [name for name in archive.namelist() if not name.endswith("/")]
        manifest = json.loads(archive.read("manifest.json"))
    assert sorted(files) == sorted(tracked)
    assert manifest["domain"] == "sungrow_modbus"
