import pytest

from celosia import registry
from celosia.catalog import load_catalog
from celosia.models import Finding, Platform, Reason, Status
from celosia.proc import CommandNotFoundError, CommandTimeoutError
from celosia.runner import run_check

DISK = next(d for d in load_catalog() if d.id == "disk_encryption")


def install(monkeypatch: pytest.MonkeyPatch, collector: object) -> None:
    collectors = {**registry.COLLECTORS[Platform.LINUX], "disk_encryption": collector}
    monkeypatch.setitem(registry.COLLECTORS, Platform.LINUX, collectors)


def test_unsupported_platform_is_not_applicable() -> None:
    result = run_check(DISK, None)

    assert result.status is Status.NOT_APPLICABLE
    assert result.platform == "unsupported"


def test_collector_finding_becomes_a_timed_result(monkeypatch: pytest.MonkeyPatch) -> None:
    install(monkeypatch, lambda: Finding(status=Status.PASS, evidence={"k": "v"}))

    result = run_check(DISK, Platform.LINUX)

    assert (result.check_id, result.status, result.platform) == (
        "disk_encryption",
        Status.PASS,
        "linux",
    )
    assert result.evidence == {"k": "v"}
    assert result.duration_ms >= 0


@pytest.mark.parametrize(
    ("error", "needs_admin", "reason", "evidence"),
    [
        (CommandNotFoundError("lsblk"), False, Reason.COMMAND_NOT_FOUND, {"command": "lsblk"}),
        (CommandTimeoutError("lsblk"), False, Reason.COMMAND_TIMED_OUT, {"command": "lsblk"}),
        (PermissionError(), True, Reason.NEEDS_ADMIN, {}),
        (ValueError("boom"), False, Reason.COLLECTOR_ERROR, {"error": "ValueError"}),
    ],
    ids=["missing-command", "timeout", "permission", "unexpected"],
)
def test_collector_errors_become_unknown(
    monkeypatch: pytest.MonkeyPatch,
    error: Exception,
    needs_admin: bool,
    reason: Reason,
    evidence: dict[str, str],
) -> None:
    def broken() -> Finding:
        raise error

    install(monkeypatch, broken)

    result = run_check(DISK, Platform.LINUX)

    assert (result.status, result.needs_admin, result.reason, result.evidence) == (
        Status.UNKNOWN,
        needs_admin,
        reason,
        evidence,
    )
