"""Actions that can reach a credential run from a commit, not a moving tag.

A job holds a credential when it has a write permission, `id-token`, an
environment, a secret or the job's token; a job another one of those needs
builds what it publishes, and counts too. Every action such a job uses is
pinned to a full commit SHA with its tag in a comment beside it; read-only
jobs keep their tags (`doc/maintainer_setup.md`).
"""

from __future__ import annotations

import json
from pathlib import Path
import re

import pytest
import yaml

DIRECTORY = Path(__file__).resolve().parent.parent / ".github" / "workflows"
WORKFLOWS = sorted(DIRECTORY.glob("*.y*ml"))
PINNED = re.compile(r"^[^@\s]+@[0-9a-f]{40}$")
CREDENTIAL = re.compile(r"\$\{\{\s*(secrets\.|github\.token\b)")


def _holds_credential(job: dict, default_permissions: object) -> bool:
    permissions = job.get("permissions", default_permissions)
    if permissions is None:
        # Unwritten: the repository's default token, which a setting can widen.
        return True
    if isinstance(permissions, str):
        writes = permissions != "read-all"
    else:
        writes = "write" in permissions.values()
    return writes or "environment" in job or bool(CREDENTIAL.search(json.dumps(job)))


def credentialed_jobs(workflow: dict) -> set[str]:
    jobs = workflow["jobs"]
    default = workflow.get("permissions")
    pending = [name for name, job in jobs.items() if _holds_credential(job, default)]
    found: set[str] = set()
    while pending:
        name = pending.pop()
        if name not in found:
            found.add(name)
            needs = jobs[name].get("needs", [])
            pending.extend([needs] if isinstance(needs, str) else needs)
    return found


def _uses(job: dict) -> list[str]:
    steps = [step["uses"] for step in job.get("steps", []) if "uses" in step]
    return steps + ([job["uses"]] if "uses" in job else [])


@pytest.mark.parametrize("path", WORKFLOWS, ids=lambda path: path.name)
def test_actions_in_credentialed_jobs_are_pinned_to_a_commit(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    workflow = yaml.safe_load(text)
    moving = [
        f"{name}: {uses}"
        for name in sorted(credentialed_jobs(workflow))
        for uses in _uses(workflow["jobs"][name])
        if not uses.startswith(("./", "docker://")) and not PINNED.match(uses)
    ]
    assert not moving, f"pin these to a commit, the tag in a comment: {moving}"
    for pin in re.findall(r"uses:\s*(\S+@[0-9a-f]{40})(.*)", text):
        assert re.match(r"\s+#\s*\S", pin[1]), f"{pin[0]} names no tag beside it"


def test_the_rule_sees_the_credentials_it_is_for() -> None:
    release = yaml.safe_load((DIRECTORY / "release.yml").read_text(encoding="utf-8"))
    # pypi (id-token) and github (contents: write) hold them; release builds
    # what both publish.
    assert credentialed_jobs(release) == {"release", "pypi", "github"}
    read_only = {"permissions": {"contents": "read"}}
    assert not _holds_credential({"steps": []}, read_only["permissions"])
    assert _holds_credential(
        {"env": {"T": "${{ secrets.X }}"}}, read_only["permissions"]
    )
    assert _holds_credential({"environment": "pypi"}, read_only["permissions"])
    assert _holds_credential({}, None)
