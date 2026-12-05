import re

from celosia import proc
from celosia.collectors import Collector, judge_lock_delay
from celosia.models import Finding, Status

SOCKETFILTERFW = "/usr/libexec/ApplicationFirewall/socketfilterfw"


def disk_encryption() -> Finding:
    text = proc.run(["fdesetup", "status"]).stdout.strip()
    evidence = {"fdesetup": text}
    if text.startswith("FileVault is On"):
        return Finding(status=Status.PASS, evidence=evidence)
    if text.startswith("FileVault is Off"):
        return Finding(status=Status.FAIL, evidence=evidence)
    return Finding(status=Status.UNKNOWN, reason="unexpected fdesetup output", evidence=evidence)


def firewall_enabled() -> Finding:
    text = proc.run([SOCKETFILTERFW, "--getglobalstate"]).stdout.strip()
    evidence = {"socketfilterfw": text}
    state = re.search(r"State = (\d)", text)
    if state is None:
        return Finding(
            status=Status.UNKNOWN, reason="unexpected socketfilterfw output", evidence=evidence
        )
    return Finding(status=Status.PASS if int(state[1]) > 0 else Status.FAIL, evidence=evidence)


def _lock_delay_seconds(text: str) -> int | None:
    if "delay is immediate" in text:
        return 0
    delay = re.search(r"delay is (\d+) seconds", text)
    return int(delay[1]) if delay else None


def _screensaver_idle_seconds() -> int | None:
    output = proc.run(["defaults", "-currentHost", "read", "com.apple.screensaver", "idleTime"])
    value = output.stdout.strip()
    return int(value) if output.returncode == 0 and value.isdigit() else None


def _display_sleep_seconds() -> int | None:
    match = re.search(r"^\s*displaysleep\s+(\d+)", proc.run(["pmset", "-g"]).stdout, re.MULTILINE)
    return int(match[1]) * 60 if match else None


def screen_lock() -> Finding:
    lock = proc.run(["sysadminctl", "-screenLock", "status"])
    text = (lock.stdout + lock.stderr).strip()
    evidence = {"sysadminctl": text}
    if "screenLock is off" in text:
        return Finding(status=Status.FAIL, evidence=evidence)
    delay = _lock_delay_seconds(text)
    if delay is None:
        return Finding(
            status=Status.UNKNOWN, reason="unexpected sysadminctl output", evidence=evidence
        )
    idle_sources = {
        "screensaver_idle_s": _screensaver_idle_seconds(),
        "display_sleep_s": _display_sleep_seconds(),
    }
    evidence |= {key: str(value) for key, value in idle_sources.items() if value is not None}
    idle = min((value for value in idle_sources.values() if value), default=None)
    return judge_lock_delay(None if idle is None else idle + delay, evidence)


COLLECTORS: dict[str, Collector] = {
    "disk_encryption": disk_encryption,
    "firewall_enabled": firewall_enabled,
    "screen_lock": screen_lock,
}
