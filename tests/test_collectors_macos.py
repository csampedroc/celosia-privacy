import pytest

from celosia.collectors import macos
from celosia.models import Status
from tests.conftest import FakeCommands, Response, fixture_text, ok

FIREWALL = f"{macos.SOCKETFILTERFW} --getglobalstate"
LOCK = "sysadminctl -screenLock status"
IDLE = "defaults -currentHost read com.apple.screensaver idleTime"
PMSET = "pmset -g"


@pytest.mark.parametrize(
    ("stdout", "expected"),
    [
        (fixture_text("macos/fdesetup_on.txt"), Status.PASS),
        ("FileVault is Off.\n", Status.FAIL),
        ("Error: unexpected\n", Status.UNKNOWN),
    ],
    ids=["on", "off", "unexpected"],
)
def test_disk_encryption(fake_commands: FakeCommands, stdout: str, expected: Status) -> None:
    fake_commands({"fdesetup status": ok(stdout)})

    assert macos.disk_encryption().status is expected


@pytest.mark.parametrize(
    ("stdout", "expected"),
    [
        (fixture_text("macos/socketfilterfw_disabled.txt"), Status.FAIL),
        ("Firewall is enabled. (State = 1)\n", Status.PASS),
        ("Firewall is blocking all non-essential incoming connections. (State = 2)\n", Status.PASS),
        ("garbage\n", Status.UNKNOWN),
    ],
    ids=["disabled", "enabled", "block-all", "unexpected"],
)
def test_firewall_enabled(fake_commands: FakeCommands, stdout: str, expected: Status) -> None:
    fake_commands({FIREWALL: ok(stdout)})

    assert macos.firewall_enabled().status is expected


def lock_responses(lock_stderr: str, idle: str, pmset: str) -> dict[str, Response]:
    return {
        LOCK: ok(stderr=lock_stderr),
        IDLE: ok(idle) if idle else ok(returncode=1, stderr="does not exist"),
        PMSET: ok(pmset),
    }


REAL_PMSET = fixture_text("macos/pmset_displaysleep_60.txt")
REAL_LOCK = fixture_text("macos/sysadminctl_delay_300.txt")


@pytest.mark.parametrize(
    ("lock", "idle", "pmset", "expected"),
    [
        (REAL_LOCK, fixture_text("macos/screensaver_idle_1800.txt"), REAL_PMSET, Status.FAIL),
        ("screenLock delay is immediate", "600", REAL_PMSET, Status.PASS),
        (REAL_LOCK, "", " displaysleep 10\n", Status.PASS),
        ("screenLock delay is immediate", "0", " displaysleep 0\n", Status.FAIL),
        ("screenLock is off", "60", REAL_PMSET, Status.FAIL),
        ("something new", "60", REAL_PMSET, Status.UNKNOWN),
    ],
    ids=[
        "real-35-min-fails",
        "immediate-after-10-min",
        "display-sleep-only",
        "never-idle",
        "lock-off",
        "unexpected",
    ],
)
def test_screen_lock(
    fake_commands: FakeCommands, lock: str, idle: str, pmset: str, expected: Status
) -> None:
    fake_commands(lock_responses(lock, idle, pmset))

    assert macos.screen_lock().status is expected


def test_screen_lock_evidence_shows_every_source(fake_commands: FakeCommands) -> None:
    fake_commands(lock_responses(REAL_LOCK, "1800", REAL_PMSET))

    evidence = macos.screen_lock().evidence

    assert evidence["screensaver_idle_s"] == "1800"
    assert evidence["display_sleep_s"] == "3600"
    assert evidence["sysadminctl"].endswith("screenLock delay is 300 seconds")
