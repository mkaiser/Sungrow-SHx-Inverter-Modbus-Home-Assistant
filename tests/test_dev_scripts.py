"""The dev scripts, the hooks' checks and the workflows: what a mistake there costs.

A workflow that pastes text into a shell runs it, a release step in the wrong
place publishes what no check saw, and `make forget` beside a running instance
forgets nothing.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import subprocess

import pytest
import yaml

REPO = Path(__file__).resolve().parents[1]
WORKFLOWS = sorted((REPO / ".github" / "workflows").glob("*.y*ml"))
NOREPLY = "1+somebody@users.noreply.github.com"


def _steps(workflow: Path) -> list[tuple[str, dict]]:
    jobs = yaml.safe_load(workflow.read_text(encoding="utf-8"))["jobs"]
    return [(name, step) for name, job in jobs.items() for step in job["steps"]]


@pytest.mark.parametrize("workflow", WORKFLOWS, ids=lambda path: path.name)
def test_no_workflow_pastes_an_expression_into_a_shell(workflow: Path) -> None:
    """`${{ }}` in a `run:` is typed text, executed: `env:` carries it instead."""
    pasted = [
        f"{job}: {step.get('name', step['run'][:40])}"
        for job, step in _steps(workflow)
        if "${{" in step.get("run", "")
    ]
    assert not pasted


def test_the_release_hands_its_build_on_before_a_container_runs() -> None:
    """Hassfest and HACS run a moving image with `dist/` writable under it."""
    steps = [
        step
        for job, step in _steps(REPO / ".github/workflows/release.yml")
        if job == "release"
    ]
    uses = [step.get("uses", "") for step in steps]
    upload = next(i for i, action in enumerate(uses) if "upload-artifact" in action)
    containers = [
        i for i, action in enumerate(uses) if "hassfest" in action or "hacs/" in action
    ]
    assert len(containers) == 2
    assert "make ci" in steps[upload - 1]["run"]
    assert upload < min(containers)


@pytest.mark.parametrize(
    ("tag", "prerelease"),
    [
        ("v1.0.12", "false"),
        ("v1.1.0b1", "true"),
        ("v1.1.0rc2", "true"),
        ("v1.1.0a1", "true"),
        ("v0.1.58", "true"),
    ],
)
def test_only_a_release_tag_is_a_full_release(
    tmp_path: Path, tag: str, prerelease: str
) -> None:
    """A full release must be on main; only a pre-release may come from a branch.

    The step that decides it is run as the workflow runs it, with the tag in
    its environment.
    """
    steps = {
        step.get("name"): step
        for job, step in _steps(REPO / ".github/workflows/release.yml")
        if job == "release"
    }
    resolve = steps["Resolve version from the tag"]
    guard = steps["A full release's tagged commit must be on main"]
    assert guard["if"] == "steps.version.outputs.prerelease != 'true'"
    output = tmp_path / "output"
    subprocess.run(
        ["bash", "-e", "-c", resolve["run"]],
        env={**os.environ, "TAG": tag, "GITHUB_OUTPUT": str(output)},
        check=True,
    )

    assert f"prerelease={prerelease}" in output.read_text().splitlines()


def _forget(tmp_path: Path, pid: int) -> tuple[subprocess.CompletedProcess[str], Path]:
    config = tmp_path / "config"
    (config / ".storage").mkdir(parents=True)
    (config / ".HA_VERSION").write_text("2026.11.0")
    (config / "configuration.yaml").write_text("")
    (config / ".ha_run.lock").write_text(json.dumps({"pid": pid}))
    store = config / ".storage" / "core.config_entries"
    store.write_text(json.dumps({"data": {"entries": [{"domain": "sungrow_modbus"}]}}))
    ran = subprocess.run(
        [str(REPO / "scripts/dev/develop.sh"), "--forget"],
        env={**os.environ, "SUNGROW_DEV_CONFIG": os.path.relpath(config, REPO)},
        capture_output=True,
        text=True,
        check=False,
    )
    return ran, store


def test_forget_refuses_beside_a_running_instance(tmp_path: Path) -> None:
    """It holds the entries in memory and would write the forgotten one back."""
    ran, store = _forget(tmp_path, os.getpid())

    assert ran.returncode == 1, ran.stdout + ran.stderr
    assert "running" in ran.stderr
    assert json.loads(store.read_text())["data"]["entries"]


def test_forget_takes_a_lock_file_nobody_holds(tmp_path: Path) -> None:
    """Home Assistant leaves the file behind on exit: only a live pid counts."""
    gone = subprocess.Popen(["true"])
    gone.wait()
    ran, store = _forget(tmp_path, gone.pid)

    assert ran.returncode == 0, ran.stdout + ran.stderr
    assert not json.loads(store.read_text())["data"]["entries"]


@pytest.mark.parametrize(
    ("index", "kept", "said"),
    [
        # Offline: no answer, and the venv of the clone's month works on.
        (None, "2027.2", ""),
        (
            "homeassistant (2027.2.1)\nAvailable versions: 2027.2.1, 2027.2.0",
            "2027.2",
            "",
        ),
        # Dev a month past every pre-release: the newest one is kept.
        (
            "homeassistant (2027.1.0b3)\nAvailable versions: 2027.1.0b3, 2026.12.5",
            "2027.1",
            "using the newest, 2027.1.0b3",
        ),
    ],
    ids=["offline", "released", "ahead"],
)
def test_the_marketplace_venv_is_kept_at_its_month(
    tmp_path: Path, index: str | None, kept: str, said: str
) -> None:
    """hassfest.sh sources it under `set -euo pipefail`: no answer must not end it."""
    const = tmp_path / ".reference/core/homeassistant/const.py"
    const.parent.mkdir(parents=True)
    const.write_text("MAJOR_VERSION: Final = 2027\nMINOR_VERSION: Final = 2\n")
    venv_python = tmp_path / ".venv-marketplace/bin/python"
    venv_python.parent.mkdir(parents=True)
    venv_python.write_text(f"#!/bin/sh\necho {kept}\n")
    venv_python.chmod(0o755)
    fake = tmp_path / "bin/python3"
    fake.parent.mkdir()
    answer = "exit 1" if index is None else f"printf '%s\\n' '{index}'"
    fake.write_text(
        f'#!/bin/sh\nif [ "$1 $2 $3" = "-m pip index" ]; then {answer}; fi\n'
        f'exec {shutil.which("python3")} "$@"\n'
    )
    fake.chmod(0o755)

    ran = subprocess.run(
        [
            "bash",
            "-c",
            f"set -euo pipefail; source {REPO / 'scripts/dev/ha_venv.sh'}; echo done",
        ],
        cwd=tmp_path,
        env={**os.environ, "PATH": f"{fake.parent}{os.pathsep}{os.environ['PATH']}"},
        capture_output=True,
        text=True,
        check=False,
    )

    assert ran.returncode == 0, ran.stdout + ran.stderr
    assert "building" not in ran.stdout
    assert said in ran.stdout
    assert ran.stdout.endswith("done\n")


def _git(repo: Path, *args: str, email: str = NOREPLY) -> str:
    identity = {
        f"GIT_{who}_{what}": value
        for who in ("AUTHOR", "COMMITTER")
        for what, value in (("NAME", "somebody"), ("EMAIL", email))
    }
    env = {**os.environ, **identity, "GIT_CONFIG_GLOBAL": os.devnull}
    env.pop("GIT_DIR", None)
    env.pop("GIT_INDEX_FILE", None)
    return subprocess.run(
        ["git", "-c", "core.hooksPath=", *args],
        cwd=repo,
        env=env,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()


@pytest.mark.parametrize(
    ("tagger", "code"), [(NOREPLY, 0), ("somebody@example.com", 1)]
)
def test_a_pushed_tag_s_tagger_address_is_checked(
    tmp_path: Path, tagger: str, code: int
) -> None:
    """An annotated tag publishes its tagger with every release, in no commit."""
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "commit", "-q", "--allow-empty", "-m", "one")
    _git(tmp_path, "tag", "-a", "v1.0.0", "-m", "a release", email=tagger)
    tag = _git(tmp_path, "rev-parse", "refs/tags/v1.0.0")
    env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull}
    env.pop("GIT_DIR", None)
    env.pop("GIT_INDEX_FILE", None)

    ran = subprocess.run(
        ["bash", str(REPO / "scripts/dev/check_commit_email.sh"), "--push", "origin"],
        cwd=tmp_path,
        env=env,
        input=f"refs/tags/v1.0.0 {tag} refs/tags/v1.0.0 {'0' * 40}\n",
        capture_output=True,
        text=True,
        check=False,
    )

    assert ran.returncode == code, ran.stderr
    assert ("tagger" in ran.stderr) is bool(code)
