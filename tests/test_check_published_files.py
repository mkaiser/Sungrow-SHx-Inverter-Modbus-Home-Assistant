"""The release's last question before an upload that skips what PyPI has.

`scripts/release/check_published_files.py`: a version already on PyPI must be
the files this run built, or the GitHub release would name other code than
`pip` installs. PyPI is not asked here: its answer is put in its place.
"""

from __future__ import annotations

import hashlib
import importlib.util
import io
import json
from pathlib import Path
from types import ModuleType
import urllib.error

import pytest

REPO = Path(__file__).resolve().parent.parent
SCRIPT = REPO / "scripts" / "release" / "check_published_files.py"


@pytest.fixture
def script() -> ModuleType:
    spec = importlib.util.spec_from_file_location("check_published_files", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def built(tmp_path: Path) -> list[Path]:
    wheel = tmp_path / "sungrow_modbus-9.9.9-py3-none-any.whl"
    sdist = tmp_path / "sungrow_modbus-9.9.9.tar.gz"
    wheel.write_bytes(b"the wheel")
    sdist.write_bytes(b"the sdist")
    return [wheel, sdist]


def _answer(files: dict[str, bytes]) -> io.BytesIO:
    return io.BytesIO(
        json.dumps(
            {
                "urls": [
                    {
                        "filename": name,
                        "digests": {"sha256": hashlib.sha256(data).hexdigest()},
                    }
                    for name, data in files.items()
                ]
            }
        ).encode()
    )


def _pypi(monkeypatch: pytest.MonkeyPatch, script: ModuleType, answer: object) -> None:
    def urlopen(url: str, timeout: float) -> object:
        assert url == "https://pypi.org/pypi/sungrow-modbus/9.9.9/json"
        if isinstance(answer, Exception):
            raise answer
        return answer

    monkeypatch.setattr(script.urllib.request, "urlopen", urlopen)


def _run(script: ModuleType, built: list[Path]) -> int:
    return int(script.main(["9.9.9", *map(str, built)]))


def test_a_version_pypi_has_not_is_free_to_publish(
    script: ModuleType, built: list[Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    missing = urllib.error.HTTPError("url", 404, "Not Found", None, None)  # type: ignore[arg-type]
    _pypi(monkeypatch, script, missing)
    assert _run(script, built) == 0


def test_the_same_files_pass(
    script: ModuleType, built: list[Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    _pypi(
        monkeypatch,
        script,
        _answer({path.name: path.read_bytes() for path in built}),
    )
    assert _run(script, built) == 0


def test_a_partial_upload_is_completed(
    script: ModuleType, built: list[Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    """PyPI has the wheel alone: the re-run uploads the sdist."""
    _pypi(monkeypatch, script, _answer({built[0].name: built[0].read_bytes()}))
    assert _run(script, built) == 0


def test_other_bytes_under_the_same_name_stop_the_release(
    script: ModuleType,
    built: list[Path],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _pypi(
        monkeypatch,
        script,
        _answer({built[0].name: b"another commit", built[1].name: b"the sdist"}),
    )
    assert _run(script, built) == 1
    err = capsys.readouterr().err
    assert built[0].name in err and built[1].name not in err


def test_a_file_the_build_has_not_stops_it(
    script: ModuleType, built: list[Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    _pypi(monkeypatch, script, _answer({"sungrow_modbus-9.9.9-cp314.whl": b"x"}))
    assert _run(script, built) == 1


@pytest.mark.parametrize(
    "answer",
    [
        urllib.error.HTTPError("url", 503, "Unavailable", None, None),  # type: ignore[arg-type]
        TimeoutError("timed out"),
        io.BytesIO(b"<html>"),
        io.BytesIO(b'{"info": {}}'),
    ],
)
def test_no_answer_is_not_unpublished(
    script: ModuleType,
    built: list[Path],
    monkeypatch: pytest.MonkeyPatch,
    answer: object,
) -> None:
    """A failed question is not a "no": the upload would skip in silence."""
    _pypi(monkeypatch, script, answer)
    assert _run(script, built) == 2


def test_the_release_asks_before_a_container_runs() -> None:
    """After the build is handed on and before a moving image sees `dist/`.

    The job fails either way, and the upload job needs it.
    """
    text = (REPO / ".github/workflows/release.yml").read_text(encoding="utf-8")
    ask = text.index("check_published_files.py")
    assert text.index("upload-artifact") < ask < text.index("actions/hassfest")
    assert "needs: release" in text


def _release_step(text: str, name: str) -> str:
    start = text.index(f"- name: {name}")
    end = text.find("\n      - ", start + 1)
    return text[start:end]


def test_the_release_refuses_a_full_release_off_main() -> None:
    """A full release only from main; a pre-release from any branch.

    The check needs the pre-release decision, so it comes after it, and
    before anything is built.
    """
    text = (REPO / ".github/workflows/release.yml").read_text(encoding="utf-8")
    name = "A full release's tagged commit must be on main"
    step = _release_step(text, name)
    assert "merge-base --is-ancestor HEAD origin/main" in step
    assert "if: steps.version.outputs.prerelease != 'true'" in step
    assert "refs/heads/beta" not in text
    assert text.index("- name: Resolve version from the tag") < text.index(name)
    assert text.index(name) < text.index("run: make ci")
