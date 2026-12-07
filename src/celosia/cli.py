import io
import sys
from datetime import UTC, datetime
from enum import IntEnum
from typing import Annotated, NoReturn

import typer
from rich.console import Console

from celosia import __version__
from celosia.catalog import load_catalog
from celosia.cli_models import models_app
from celosia.i18n import detect_lang
from celosia.models import CheckResult, Lang, ScanReport, Status
from celosia.platform import current_platform, os_name, os_version
from celosia.render import print_table, to_json
from celosia.runner import run_checks


class ExitCode(IntEnum):
    OK = 0
    FAIL = 1
    UNKNOWN = 2
    INTERNAL_ERROR = 3


app = typer.Typer(add_completion=False, no_args_is_help=True)
app.add_typer(models_app, name="models")


def exit_code_for(results: list[CheckResult]) -> ExitCode:
    statuses = {result.status for result in results}
    if Status.FAIL in statuses:
        return ExitCode.FAIL
    if Status.UNKNOWN in statuses:
        return ExitCode.UNKNOWN
    return ExitCode.OK


def _internal_error(exc: Exception) -> NoReturn:
    typer.echo(f"celosia: internal error: {type(exc).__name__}: {exc}", err=True)
    raise typer.Exit(ExitCode.INTERNAL_ERROR) from exc


def _print_version(value: bool) -> None:
    if value:
        typer.echo(f"celosia {__version__}")
        raise typer.Exit()


@app.callback()
def root(
    version: Annotated[
        bool,
        typer.Option("--version", callback=_print_version, is_eager=True, help="Show version."),
    ] = False,
) -> None:
    """Celosia: your privacy guard, explained in plain language."""


@app.command()
def scan(
    as_json: Annotated[bool, typer.Option("--json", help="Print the report as JSON.")] = False,
    lang: Annotated[Lang | None, typer.Option("--lang", help="Interface language.")] = None,
    only: Annotated[
        list[str] | None, typer.Option("--only", help="Run only this check id (repeatable).")
    ] = None,
) -> None:
    """Review this computer's privacy settings (read-only)."""
    try:
        definitions = {definition.id: definition for definition in load_catalog()}
    except Exception as exc:
        _internal_error(exc)
    unknown_ids = set(only or []) - set(definitions)
    if unknown_ids:
        raise typer.BadParameter(f"unknown check id: {', '.join(sorted(unknown_ids))}")
    try:
        selected = [d for d in definitions.values() if not only or d.id in only]
        report = ScanReport(
            celosia_version=__version__,
            os=os_name(),
            os_version=os_version(),
            generated_at=datetime.now(UTC),
            results=run_checks(selected, current_platform()),
        )
        if as_json:
            sys.stdout.write(to_json(report) + "\n")
        else:
            print_table(report, definitions, lang or detect_lang(), Console())
    except Exception as exc:
        _internal_error(exc)
    raise typer.Exit(exit_code_for(report.results))


def _force_utf8_output_on_legacy_consoles() -> None:
    for stream in (sys.stdout, sys.stderr):
        if isinstance(stream, io.TextIOWrapper):
            stream.reconfigure(encoding="utf-8", errors="replace")


def main() -> None:
    _force_utf8_output_on_legacy_consoles()
    app()
