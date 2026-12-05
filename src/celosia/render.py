from rich.console import Console, Group
from rich.table import Table
from rich.text import Text

from celosia.i18n import message
from celosia.models import CheckDefinition, CheckResult, Lang, Platform, ScanReport, Status

SYMBOLS = {
    Status.PASS: Text("✔", style="green"),
    Status.FAIL: Text("✘", style="red"),
    Status.UNKNOWN: Text("?", style="yellow"),
    Status.NOT_APPLICABLE: Text("–", style="dim"),
}


def _details(result: CheckResult, definition: CheckDefinition, lang: Lang) -> Group:
    lines = [Text(definition.why.get(lang))]
    if result.status is Status.FAIL:
        fix = definition.how_to_fix.get(Platform(result.platform))
        if fix:
            lines.append(Text(f"{message('how_to_fix', lang)}: {fix.get(lang)}", style="bold"))
    elif result.status is Status.UNKNOWN:
        if result.needs_admin:
            lines.append(Text(message("needs_admin", lang), style="yellow"))
        lines.append(Text(f"{message('reason', lang)}: {result.reason}", style="dim"))
    elif result.status is Status.NOT_APPLICABLE:
        lines.append(Text(message("not_applicable", lang), style="dim"))
    return Group(*lines)


def summary(results: list[CheckResult], lang: Lang) -> str:
    applicable = [r for r in results if r.status is not Status.NOT_APPLICABLE]
    ok = sum(r.status is Status.PASS for r in applicable)
    return message("summary", lang).format(
        ok=ok, total=len(applicable), review=len(applicable) - ok
    )


def print_table(
    report: ScanReport, definitions: dict[str, CheckDefinition], lang: Lang, console: Console
) -> None:
    table = Table(show_lines=True)
    table.add_column(message("status", lang), justify="center")
    table.add_column(message("check", lang), style="bold")
    table.add_column(message("details", lang))
    for result in report.results:
        definition = definitions[result.check_id]
        table.add_row(
            SYMBOLS[result.status], definition.title.get(lang), _details(result, definition, lang)
        )
    console.print(table)
    console.print(summary(report.results, lang), markup=False)


def to_json(report: ScanReport) -> str:
    return report.model_dump_json(indent=2)
