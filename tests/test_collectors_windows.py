import sys

import pytest

from celosia.collectors import windows
from celosia.models import Status
from tests.conftest import FakeCommands, fixture_text, ok

POWERSHELL = f"powershell -NoProfile -NonInteractive -Command {windows.BITLOCKER_SCRIPT}"
FW_POLICY = windows.FIREWALL_POLICY_KEY
FW_LOCAL = windows.FIREWALL_LOCAL_KEY

Registry = dict[tuple[str, str, str], str | int]


@pytest.fixture
def registry(monkeypatch: pytest.MonkeyPatch) -> Registry:
    values: Registry = {}
    monkeypatch.setattr(
        windows, "read_registry", lambda hive, path, name: values.get((hive, path, name))
    )
    return values


@pytest.mark.parametrize(
    ("stdout", "expected"),
    [
        (fixture_text("windows/bitlocker_on.json"), Status.PASS),
        ('{"ProtectionStatus":"On","VolumeStatus":"FullyEncrypted"}', Status.PASS),
        (fixture_text("windows/bitlocker_off.json"), Status.FAIL),
        ('{"ProtectionStatus":2,"VolumeStatus":4}', Status.UNKNOWN),
    ],
    ids=["on", "on-as-string", "off", "protection-unknown"],
)
def test_disk_encryption(fake_commands: FakeCommands, stdout: str, expected: Status) -> None:
    fake_commands({POWERSHELL: ok(stdout)})

    assert windows.disk_encryption().status is expected


@pytest.mark.parametrize(("admin", "needs_admin"), [(False, True), (True, False)])
def test_disk_encryption_without_data_is_unknown(
    fake_commands: FakeCommands, monkeypatch: pytest.MonkeyPatch, admin: bool, needs_admin: bool
) -> None:
    monkeypatch.setattr(windows, "is_admin", lambda: admin)
    fake_commands(
        {POWERSHELL: ok(stderr=fixture_text("windows/bitlocker_access_denied.txt"), returncode=1)}
    )

    finding = windows.disk_encryption()

    assert (finding.status, finding.needs_admin) == (Status.UNKNOWN, needs_admin)


def set_firewall(registry: Registry, base: str, **profiles: int) -> None:
    for name, value in profiles.items():
        key = windows.FIREWALL_PROFILES[name]
        registry["HKLM", rf"{base}\{key}", "EnableFirewall"] = value


def test_firewall_all_profiles_on_passes(registry: Registry) -> None:
    set_firewall(registry, FW_LOCAL, domain=1, private=1, public=1)

    assert windows.firewall_enabled().status is Status.PASS


def test_firewall_reports_the_profile_that_is_off(registry: Registry) -> None:
    set_firewall(registry, FW_LOCAL, domain=1, private=1, public=0)

    finding = windows.firewall_enabled()

    assert finding.status is Status.FAIL
    assert finding.evidence == {"domain": "on", "private": "on", "public": "off"}


def test_firewall_group_policy_wins(registry: Registry) -> None:
    set_firewall(registry, FW_LOCAL, domain=1, private=1, public=1)
    set_firewall(registry, FW_POLICY, private=0)

    assert windows.firewall_enabled().evidence["private"] == "off"


def test_firewall_without_registry_data_is_unknown(registry: Registry) -> None:
    assert windows.firewall_enabled().status is Status.UNKNOWN


def set_saver(registry: Registry, active: str, secure: str, timeout: str, exe: str) -> None:
    for name, value in {
        "ScreenSaveActive": active,
        "ScreenSaverIsSecure": secure,
        "ScreenSaveTimeOut": timeout,
        "SCRNSAVE.EXE": exe,
    }.items():
        registry["HKCU", windows.DESKTOP_KEY, name] = value


def test_inactivity_policy_within_limit_passes(registry: Registry) -> None:
    registry["HKLM", windows.INACTIVITY_POLICY_KEY, "InactivityTimeoutSecs"] = 600

    assert windows.screen_lock().status is Status.PASS


@pytest.mark.parametrize(
    ("saver", "expected"),
    [
        (("1", "1", "600", r"C:\Windows\system32\scrnsave.scr"), Status.PASS),
        (("1", "1", "1800", r"C:\Windows\system32\scrnsave.scr"), Status.UNKNOWN),
        (("1", "0", "600", r"C:\Windows\system32\scrnsave.scr"), Status.UNKNOWN),
        (("1", "1", "600", ""), Status.UNKNOWN),
    ],
    ids=["secure-10-min", "too-long", "not-secure", "no-saver-chosen"],
)
def test_screen_saver_lock(
    registry: Registry, saver: tuple[str, str, str, str], expected: Status
) -> None:
    set_saver(registry, *saver)

    assert windows.screen_lock().status is expected


def test_screen_saver_policy_overrides_user_value(registry: Registry) -> None:
    set_saver(registry, "1", "1", "1800", "scrnsave.scr")
    registry["HKCU", windows.DESKTOP_POLICY_KEY, "ScreenSaveTimeOut"] = "300"

    assert windows.screen_lock().status is Status.PASS


@pytest.mark.skipif(sys.platform == "win32", reason="checks the non-Windows guard")
def test_registry_is_unavailable_off_windows() -> None:
    with pytest.raises(OSError):
        windows.read_registry("HKCU", windows.DESKTOP_KEY, "ScreenSaveActive")


@pytest.mark.skipif(sys.platform != "win32", reason="reads the real registry")
def test_missing_registry_value_is_none() -> None:
    assert windows.read_registry("HKCU", windows.DESKTOP_KEY, "CelosiaMissingValue") is None
