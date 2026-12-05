from collections.abc import Callable

import pytest
from typer.testing import CliRunner

from celosia import __version__, cli, i18n
from celosia.models import CheckResult, Lang, Reason, ScanReport, Status

runner = CliRunner()


def results(*statuses: Status) -> list[CheckResult]:
    ids = ["disk_encryption", "firewall_enabled", "screen_lock"]
    return [
        CheckResult(check_id=ids[i], status=status, platform="linux", duration_ms=1)
        for i, status in enumerate(statuses)
    ]


@pytest.fixture
def scan_returns(monkeypatch: pytest.MonkeyPatch) -> Callable[..., None]:
    def install(*statuses: Status) -> None:
        monkeypatch.setattr(cli, "run_checks", lambda selected, platform: results(*statuses))

    return install


@pytest.mark.parametrize(
    ("statuses", "exit_code"),
    [
        ((Status.PASS, Status.NOT_APPLICABLE, Status.PASS), 0),
        ((Status.PASS, Status.FAIL, Status.UNKNOWN), 1),
        ((Status.PASS, Status.UNKNOWN, Status.PASS), 2),
    ],
    ids=["all-good", "any-fail", "unknown-without-fail"],
)
def test_json_report_is_valid_and_sets_exit_code(
    scan_returns: Callable[..., None], statuses: tuple[Status, ...], exit_code: int
) -> None:
    scan_returns(*statuses)

    outcome = runner.invoke(cli.app, ["scan", "--json"])

    report = ScanReport.model_validate_json(outcome.stdout)
    assert [r.status for r in report.results] == list(statuses)
    assert report.celosia_version == __version__
    assert outcome.exit_code == exit_code


def test_internal_error_exits_3(monkeypatch: pytest.MonkeyPatch) -> None:
    def broken() -> None:
        raise RuntimeError("catalog missing")

    monkeypatch.setattr(cli, "load_catalog", broken)

    outcome = runner.invoke(cli.app, ["scan"])

    assert outcome.exit_code == 3
    assert "internal error" in outcome.stderr


def test_only_runs_the_selected_checks(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[str] = []

    def fake_run(selected: list[object], platform: object) -> list[CheckResult]:
        seen.extend(d.id for d in selected)
        return results(Status.PASS)

    monkeypatch.setattr(cli, "run_checks", fake_run)

    runner.invoke(cli.app, ["scan", "--json", "--only", "disk_encryption"])

    assert seen == ["disk_encryption"]


def test_unknown_check_id_is_a_usage_error() -> None:
    outcome = runner.invoke(cli.app, ["scan", "--only", "nope"])

    assert outcome.exit_code == 2
    assert "unknown check id: nope" in outcome.stderr


@pytest.mark.parametrize(
    ("lang", "title", "summary"),
    [
        ("es", "Cifrado del disco", "1 de 2 bien, 1 por revisar"),
        ("en", "Disk encryption", "1 of 2 OK, 1 to review"),
    ],
)
def test_table_uses_the_requested_language(
    scan_returns: Callable[..., None], lang: str, title: str, summary: str
) -> None:
    scan_returns(Status.PASS, Status.FAIL, Status.NOT_APPLICABLE)

    outcome = runner.invoke(cli.app, ["scan", "--lang", lang], env={"COLUMNS": "200"})

    assert title in outcome.stdout
    assert outcome.stdout.rstrip().endswith(summary)


@pytest.mark.parametrize(
    ("lang", "fix", "reason"),
    [
        (
            "es",
            "Cómo corregirlo: El cifrado LUKS",
            "Motivo: Celosia todavía no sabe revisar este escritorio",
        ),
        ("en", "How to fix: LUKS encryption", "Reason: Celosia cannot check this desktop yet"),
    ],
)
def test_failed_check_shows_how_to_fix_and_unknown_shows_translated_reason(
    monkeypatch: pytest.MonkeyPatch, lang: str, fix: str, reason: str
) -> None:
    monkeypatch.setattr(
        cli,
        "run_checks",
        lambda selected, platform: [
            CheckResult(
                check_id="disk_encryption", status=Status.FAIL, platform="linux", duration_ms=1
            ),
            CheckResult(
                check_id="screen_lock",
                status=Status.UNKNOWN,
                platform="linux",
                reason=Reason.UNSUPPORTED_DESKTOP,
                duration_ms=1,
            ),
        ],
    )

    outcome = runner.invoke(cli.app, ["scan", "--lang", lang], env={"COLUMNS": "300"})

    assert fix in outcome.stdout
    assert reason in outcome.stdout


def test_every_reason_is_translated() -> None:
    assert all(set(i18n.REASONS[reason]) == set(Lang) for reason in Reason)


def test_version() -> None:
    outcome = runner.invoke(cli.app, ["--version"])

    assert outcome.stdout.strip() == f"celosia {__version__}"


@pytest.mark.parametrize(
    ("env_locale", "system_locale", "expected"),
    [
        ("es_ES.UTF-8", None, Lang.ES),
        ("en_US.UTF-8", None, Lang.EN),
        ("", "Spanish_Spain", Lang.ES),
        ("", "fr_FR", Lang.EN),
        ("", None, Lang.EN),
    ],
    ids=["env-spanish", "env-english", "windows-spanish", "other-language", "no-locale"],
)
def test_detect_lang(
    monkeypatch: pytest.MonkeyPatch,
    env_locale: str,
    system_locale: str | None,
    expected: Lang,
) -> None:
    for variable in ("LC_ALL", "LC_MESSAGES"):
        monkeypatch.delenv(variable, raising=False)
    monkeypatch.setenv("LANG", env_locale)
    monkeypatch.setattr(i18n.locale, "getlocale", lambda: (system_locale, None))

    assert i18n.detect_lang() is expected
