import hashlib
import http.client
import io
import urllib.error
from collections.abc import Callable
from pathlib import Path

import pytest

from celosia.ai import download as download_module
from celosia.ai.download import DownloadError, DownloadProblem, download
from celosia.ai.registry import ModelSpec, ModelState, load_models, model_state

CONTENT = b"fake gguf weights"
URL = "https://huggingface.co/org/repo/resolve/" + "a" * 40 + "/model-Q4_K_M.gguf"


def make_spec(content: bytes = CONTENT, size: int | None = None) -> ModelSpec:
    return ModelSpec(
        id="fake-model",
        role="llm",
        license="mit",
        url=URL,
        sha256=hashlib.sha256(content).hexdigest(),
        size=len(content) if size is None else size,
        selected=True,
        score=None,
    )


def serve(monkeypatch: pytest.MonkeyPatch, payload: bytes) -> None:
    monkeypatch.setattr(
        download_module.urllib.request, "urlopen", lambda url, timeout: io.BytesIO(payload)
    )


def test_keeps_a_download_that_matches_its_pin(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    serve(monkeypatch, CONTENT)
    received: list[int] = []

    path = download(make_spec(), tmp_path, received.append)

    assert path.read_bytes() == CONTENT
    assert sum(received) == len(CONTENT)
    assert model_state(make_spec(), tmp_path) == ModelState.INSTALLED
    assert [p.name for p in tmp_path.iterdir()] == ["model-Q4_K_M.gguf"]


class CutStream(io.BytesIO):
    def read(self, size: int | None = -1) -> bytes:
        raise http.client.IncompleteRead(b"")


def refuse(url: str, timeout: int) -> io.BytesIO:
    raise urllib.error.URLError("offline")


@pytest.mark.parametrize(
    ("opener", "problem"),
    [
        (lambda url, timeout: io.BytesIO(b"tampered weights!"), DownloadProblem.HASH_MISMATCH),
        (lambda url, timeout: io.BytesIO(CONTENT + b"extra"), DownloadProblem.TOO_LARGE),
        (refuse, DownloadProblem.NETWORK),
        (lambda url, timeout: CutStream(), DownloadProblem.NETWORK),
    ],
)
def test_failed_downloads_leave_nothing_behind(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    opener: Callable[[str, int], io.BytesIO],
    problem: DownloadProblem,
) -> None:
    monkeypatch.setattr(download_module.urllib.request, "urlopen", opener)

    with pytest.raises(DownloadError) as caught:
        download(make_spec(), tmp_path, lambda size: None)

    assert caught.value.problem == problem
    assert list(tmp_path.iterdir()) == []


def test_unwritable_folder_is_a_write_problem(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    serve(monkeypatch, CONTENT)
    blocked = tmp_path / "models"
    blocked.write_text("not a folder")

    with pytest.raises(DownloadError) as caught:
        download(make_spec(), blocked, lambda size: None)

    assert caught.value.problem == DownloadProblem.WRITE


def test_partial_file_counts_as_incomplete(tmp_path: Path) -> None:
    (tmp_path / "model-Q4_K_M.gguf").write_bytes(CONTENT[:4])

    assert model_state(make_spec(), tmp_path) == ModelState.INCOMPLETE


def test_pinned_models_select_one_llm_and_one_embedding_model() -> None:
    selected = sorted(spec.role for spec in load_models() if spec.selected)

    assert selected == ["embedding", "llm"]
