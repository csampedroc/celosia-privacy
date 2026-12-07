"""The models command group: the only way Celosia ever downloads anything."""

import importlib.util
import shutil
from functools import partial
from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console
from rich.progress import BarColumn, DownloadColumn, Progress, TextColumn, TransferSpeedColumn
from rich.table import Table

from celosia.i18n import detect_lang, message
from celosia.models import Lang

models_app = typer.Typer(no_args_is_help=True, help="Download and inspect the local AI models.")
YES_ANSWERS = {"y", "yes", "s", "si", "sí"}
LangOption = Annotated[Lang | None, typer.Option("--lang", help="Interface language.")]


def format_size(size: int, lang: Lang) -> str:
    text = f"{size / 1e9:.1f} GB" if size >= 1e9 else f"{size / 1e6:.0f} MB"
    return text.replace(".", ",") if lang == Lang.ES else text


def _require_ai_extra(lang: Lang) -> None:
    if importlib.util.find_spec("platformdirs") is None:
        typer.echo(message("ai_extra_missing", lang), err=True)
        raise typer.Exit(1)


def _confirm(question: str, lang: Lang, console: Console) -> bool:
    try:
        answer = console.input(f"{question} [{message('yes_no', lang)}] ", markup=False)
    except EOFError:
        return False
    return answer.strip().lower() in YES_ANSWERS


@models_app.command()
def status(lang: LangOption = None) -> None:
    """Show which local AI models are installed."""
    lang = lang or detect_lang()
    _require_ai_extra(lang)
    from celosia.ai.registry import load_models, model_state, models_dir

    directory = models_dir()
    table = Table(
        message("model", lang),
        message("license", lang),
        message("size", lang),
        message("state", lang),
    )
    for spec in load_models():
        if spec.selected:
            state = model_state(spec, directory)
            table.add_row(
                spec.id, spec.license, format_size(spec.size, lang), message(f"state_{state}", lang)
            )
    console = Console()
    console.print(table)
    console.print(f"{message('folder', lang)}: {directory}", markup=False)


@models_app.command()
def pull(
    yes: Annotated[
        bool, typer.Option("--yes", help="Download without asking for confirmation.")
    ] = False,
    lang: LangOption = None,
) -> None:
    """Download the local AI models after showing what, where and how much."""
    lang = lang or detect_lang()
    _require_ai_extra(lang)
    from celosia.ai.download import DownloadError, download
    from celosia.ai.registry import ModelState, load_models, model_state, models_dir

    console = Console()
    directory = models_dir()
    pending = [
        s for s in load_models() if s.selected and model_state(s, directory) != ModelState.INSTALLED
    ]
    if not pending:
        console.print(message("already_installed", lang))
        return
    table = Table(message("model", lang), message("license", lang), message("size", lang))
    for spec in pending:
        table.add_row(spec.id, spec.license, format_size(spec.size, lang))
    console.print(table)
    total = sum(spec.size for spec in pending)
    question = message("download_question", lang).format(
        size=format_size(total, lang), folder=directory
    )
    if not yes and not _confirm(question, lang, console):
        console.print(message("download_cancelled", lang))
        raise typer.Exit(1)
    if _free_bytes(directory) < total:
        typer.echo(
            message("not_enough_space", lang).format(size=format_size(total, lang)), err=True
        )
        raise typer.Exit(1)
    for spec in pending:
        with Progress(
            TextColumn(spec.id),
            BarColumn(),
            DownloadColumn(),
            TransferSpeedColumn(),
            console=console,
        ) as bar:
            task = bar.add_task(spec.id, total=spec.size)
            try:
                download(spec, directory, partial(bar.advance, task))
            except DownloadError as exc:
                reason = message(exc.problem.value, lang)
                typer.echo(
                    message("download_failed", lang).format(model=spec.id, error=reason), err=True
                )
                raise typer.Exit(1) from exc
        console.print(message("download_verified", lang).format(model=spec.id))


def _free_bytes(directory: Path) -> int:
    directory.mkdir(parents=True, exist_ok=True)
    return shutil.disk_usage(directory).free
