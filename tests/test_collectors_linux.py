from pathlib import Path

import pytest

from celosia import proc
from celosia.collectors import linux
from celosia.models import Reason, Status
from tests.conftest import FIXTURES, FakeCommands, Response, fixture_text, ok

LSBLK = "lsblk -J -o NAME,TYPE,MOUNTPOINT"
SYSTEMCTL = "systemctl is-active ufw firewalld nftables"


@pytest.mark.parametrize(
    ("fixture", "expected", "chain"),
    [
        ("lsblk_luks.json", Status.PASS, "disk > part > crypt"),
        ("lsblk_lvm_on_luks.json", Status.PASS, "disk > part > crypt > lvm"),
        ("lsblk_plain.json", Status.FAIL, "disk > part"),
    ],
    ids=["luks", "lvm-on-luks", "plain"],
)
def test_disk_encryption(
    fake_commands: FakeCommands, fixture: str, expected: Status, chain: str
) -> None:
    fake_commands({LSBLK: ok(fixture_text(f"linux/{fixture}"))})

    finding = linux.disk_encryption()

    assert finding.status is expected
    assert finding.evidence == {"root_device_chain": chain}


@pytest.mark.parametrize(
    "stdout",
    [fixture_text("linux/lsblk_no_root.json"), "not json"],
    ids=["root-not-a-block-device", "unexpected"],
)
def test_disk_encryption_unknown(fake_commands: FakeCommands, stdout: str) -> None:
    fake_commands({LSBLK: ok(stdout)})

    assert linux.disk_encryption().status is Status.UNKNOWN


@pytest.mark.parametrize(
    ("states", "ufw_conf", "expected"),
    [
        ("systemctl_ufw_active.txt", "ufw_enabled.conf", Status.PASS),
        ("systemctl_ufw_active.txt", "ufw_disabled.conf", Status.FAIL),
        ("systemctl_firewalld_active.txt", "ufw_disabled.conf", Status.PASS),
        ("systemctl_none_active.txt", "ufw_enabled.conf", Status.FAIL),
    ],
    ids=["ufw-enabled", "ufw-service-up-but-disabled", "firewalld", "none"],
)
def test_firewall_enabled(
    fake_commands: FakeCommands,
    monkeypatch: pytest.MonkeyPatch,
    states: str,
    ufw_conf: str,
    expected: Status,
) -> None:
    monkeypatch.setattr(linux, "UFW_CONFIG", FIXTURES / "linux" / ufw_conf)
    fake_commands({SYSTEMCTL: ok(fixture_text(f"linux/{states}"), returncode=3)})

    assert linux.firewall_enabled().status is expected


def test_firewall_unexpected_output_is_unknown(fake_commands: FakeCommands) -> None:
    fake_commands({SYSTEMCTL: ok("active\n")})

    assert linux.firewall_enabled().status is Status.UNKNOWN


def test_missing_ufw_config_means_ufw_is_off(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(linux, "UFW_CONFIG", Path("/nonexistent/ufw.conf"))

    assert linux._ufw_enabled_in_config() is False


def gnome(lock_enabled: str, idle: str, delay: str = "uint32 0") -> dict[str, Response]:
    return {
        "gsettings get org.gnome.desktop.screensaver lock-enabled": ok(lock_enabled + "\n"),
        "gsettings get org.gnome.desktop.session idle-delay": ok(idle + "\n"),
        "gsettings get org.gnome.desktop.screensaver lock-delay": ok(delay + "\n"),
    }


@pytest.mark.parametrize(
    ("responses", "expected"),
    [
        (gnome("true", "uint32 300"), Status.PASS),
        (gnome("true", "uint32 900", "uint32 30"), Status.FAIL),
        (gnome("true", "uint32 0"), Status.FAIL),
        (gnome("false", "uint32 300"), Status.FAIL),
        (gnome("No such schema", "uint32 300"), Status.UNKNOWN),
    ],
    ids=["5-min", "over-15-with-delay", "never-idle", "lock-disabled", "unexpected"],
)
def test_gnome_screen_lock(
    fake_commands: FakeCommands,
    monkeypatch: pytest.MonkeyPatch,
    responses: dict[str, Response],
    expected: Status,
) -> None:
    monkeypatch.setenv("XDG_CURRENT_DESKTOP", "ubuntu:GNOME")
    fake_commands(responses)

    assert linux.screen_lock().status is expected


def kde(tool: str, autolock: str, timeout: str) -> dict[str, Response]:
    prefix = f"{tool} --file kscreenlockerrc --group Daemon --key"
    responses: dict[str, Response] = {
        f"{prefix} Autolock": ok(autolock),
        f"{prefix} Timeout": ok(timeout),
    }
    if tool == "kreadconfig5":
        missing = proc.CommandNotFoundError("kreadconfig6")
        responses["kreadconfig6 --file kscreenlockerrc --group Daemon --key Autolock"] = missing
        responses["kreadconfig6 --file kscreenlockerrc --group Daemon --key Timeout"] = missing
    return responses


@pytest.mark.parametrize(
    ("responses", "expected"),
    [
        (kde("kreadconfig6", "", ""), Status.PASS),
        (kde("kreadconfig6", "true", "30"), Status.FAIL),
        (kde("kreadconfig6", "false", "5"), Status.FAIL),
        (kde("kreadconfig5", "true", "10"), Status.PASS),
    ],
    ids=["defaults", "30-min", "autolock-off", "plasma-5-fallback"],
)
def test_kde_screen_lock(
    fake_commands: FakeCommands,
    monkeypatch: pytest.MonkeyPatch,
    responses: dict[str, Response],
    expected: Status,
) -> None:
    monkeypatch.setenv("XDG_CURRENT_DESKTOP", "KDE")
    fake_commands(responses)

    assert linux.screen_lock().status is expected


def test_other_desktops_are_unsupported(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("XDG_CURRENT_DESKTOP", "XFCE")

    finding = linux.screen_lock()

    assert (finding.status, finding.reason) == (Status.UNKNOWN, Reason.UNSUPPORTED_DESKTOP)
