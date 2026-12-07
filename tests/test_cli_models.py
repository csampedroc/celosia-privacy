from pathlib import Path

import pytest
from typer.testing import CliRunner

from celosia import cli, cli_models
from celosia.ai import download as download_module
from celosia.ai import registry
from celosia.models import Lang
from tests.test_ai_download import CONTENT, make_spec, refuse, serve

runner = CliRunner()


@pytest.fixture
def models_home(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    monkeypatch.setattr(registry, "models_dir", lambda: tmp_path)
    monkeypatch.setattr(registry, "load_models", lambda: [make_spec()])
    serve(monkeypatch, CONTENT)
    return tmp_path


@pytest.mark.parametrize(
    ("args", "answer", "downloaded"),
    [
        (["--lang", "es"], "s\n", True),
        (["--lang", "en"], "y\n", True),
        (["--lang", "es"], "n\n", False),
        (["--lang", "en"], "", False),
        (["--yes"], "", True),
    ],
)
def test_pull_downloads_only_after_consent(
    models_home: Path, args: list[str], answer: str, downloaded: bool
) -> None:
    outcome = runner.invoke(cli.app, ["models", "pull", *args], input=answer)

    assert outcome.exit_code == (0 if downloaded else 1)
    assert (models_home / "model-Q4_K_M.gguf").exists() == downloaded


def test_pull_shows_what_where_and_how_much(models_home: Path) -> None:
    outcome = runner.invoke(cli.app, ["models", "pull", "--lang", "en"], input="n\n")

    assert "fake-model" in outcome.output
    assert "mit" in outcome.output
    assert "[y/N]" in outcome.output
    assert str(models_home) in outcome.output.replace("\n", "")


def test_pull_skips_installed_models(models_home: Path) -> None:
    (models_home / "model-Q4_K_M.gguf").write_bytes(CONTENT)

    outcome = runner.invoke(cli.app, ["models", "pull", "--lang", "en"])

    assert outcome.exit_code == 0
    assert "already downloaded" in outcome.output


def test_pull_stops_when_the_disk_is_full(
    models_home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(cli_models, "_free_bytes", lambda directory: 0)

    outcome = runner.invoke(cli.app, ["models", "pull", "--yes", "--lang", "en"])

    assert outcome.exit_code == 1
    assert "Not enough disk space" in outcome.output
    assert not (models_home / "model-Q4_K_M.gguf").exists()


@pytest.mark.parametrize(
    ("payload", "lang", "expected"),
    [
        (
            b"tampered weights!",
            "es",
            "No se pudo descargar fake-model: el archivo no coincide con su huella",
        ),
        (None, "en", "Could not download fake-model: the connection failed."),
    ],
)
def test_pull_explains_failures_in_the_chosen_language(
    models_home: Path,
    monkeypatch: pytest.MonkeyPatch,
    payload: bytes | None,
    lang: str,
    expected: str,
) -> None:
    if payload is None:
        monkeypatch.setattr(download_module.urllib.request, "urlopen", refuse)
    else:
        serve(monkeypatch, payload)

    outcome = runner.invoke(cli.app, ["models", "pull", "--yes", "--lang", lang])

    assert outcome.exit_code == 1
    assert expected in " ".join(outcome.output.split())
    assert list(models_home.iterdir()) == []


def test_status_lists_each_selected_model(models_home: Path) -> None:
    outcome = runner.invoke(cli.app, ["models", "status", "--lang", "es"])

    assert outcome.exit_code == 0
    assert "fake-model" in outcome.output
    assert "No descargado" in outcome.output


@pytest.mark.parametrize("command", ["pull", "status"])
def test_models_commands_explain_how_to_install_ai(
    monkeypatch: pytest.MonkeyPatch, command: str
) -> None:
    monkeypatch.setattr(cli_models.importlib.util, "find_spec", lambda name: None)

    outcome = runner.invoke(cli.app, ["models", command, "--lang", "en"])

    assert outcome.exit_code == 1
    assert 'pip install "celosia[ai]"' in outcome.output


@pytest.mark.parametrize(
    ("size", "lang", "text"),
    [
        (2497281120, Lang.ES, "2,5 GB"),
        (2497281120, Lang.EN, "2.5 GB"),
        (639150592, Lang.ES, "639 MB"),
    ],
)
def test_sizes_read_naturally_in_each_language(size: int, lang: Lang, text: str) -> None:
    assert cli_models.format_size(size, lang) == text
