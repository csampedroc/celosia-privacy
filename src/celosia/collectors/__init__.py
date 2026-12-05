from collections.abc import Callable

from celosia.models import Finding, Status

Collector = Callable[[], Finding]

MAX_SECONDS_UNTIL_LOCK = 15 * 60


def judge_lock_delay(seconds_until_lock: int | None, evidence: dict[str, str]) -> Finding:
    """None means the screen never locks by itself."""
    if seconds_until_lock is not None and seconds_until_lock <= MAX_SECONDS_UNTIL_LOCK:
        return Finding(status=Status.PASS, evidence=evidence)
    return Finding(status=Status.FAIL, evidence=evidence)
