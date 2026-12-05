"""Run checks so that a broken collector never stops the scan."""

import time
from collections.abc import Iterable

from celosia.models import CheckDefinition, CheckResult, Finding, Platform, Status
from celosia.proc import CommandNotFoundError, CommandTimeoutError
from celosia.registry import find_collector


def _collect(definition: CheckDefinition, platform: Platform | None) -> Finding:
    collector = find_collector(definition.id, platform) if platform else None
    if platform not in definition.platforms or collector is None:
        return Finding(status=Status.NOT_APPLICABLE)
    try:
        return collector()
    except CommandNotFoundError as exc:
        return Finding(status=Status.UNKNOWN, reason=f"command not found: {exc}")
    except CommandTimeoutError as exc:
        return Finding(status=Status.UNKNOWN, reason=f"command timed out: {exc}")
    except PermissionError:
        return Finding(status=Status.UNKNOWN, needs_admin=True, reason="permission denied")
    except Exception as exc:
        return Finding(status=Status.UNKNOWN, reason=f"collector error: {type(exc).__name__}")


def run_check(definition: CheckDefinition, platform: Platform | None) -> CheckResult:
    started = time.perf_counter()
    finding = _collect(definition, platform)
    return CheckResult(
        check_id=definition.id,
        platform=platform.value if platform else "unsupported",
        duration_ms=round((time.perf_counter() - started) * 1000),
        **finding.model_dump(),
    )


def run_checks(
    definitions: Iterable[CheckDefinition], platform: Platform | None
) -> list[CheckResult]:
    return [run_check(definition, platform) for definition in definitions]
