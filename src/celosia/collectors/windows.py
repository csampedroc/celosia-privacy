"""Windows collectors; registry reads avoid localized command output."""

import json
import sys

from celosia import proc
from celosia.collectors import MAX_SECONDS_UNTIL_LOCK, Collector
from celosia.models import Finding, Status

POWERSHELL_TIMEOUT_S = 15.0
BITLOCKER_SCRIPT = (
    "Get-BitLockerVolume -MountPoint $env:SystemDrive"
    " | Select-Object MountPoint,ProtectionStatus,VolumeStatus"
    " | ConvertTo-Json -Compress"
)
PROTECTION_ON = (1, "On")
PROTECTION_OFF = (0, "Off")

FIREWALL_PROFILES = {
    "domain": "DomainProfile",
    "private": "StandardProfile",
    "public": "PublicProfile",
}
FIREWALL_POLICY_KEY = r"SOFTWARE\Policies\Microsoft\WindowsFirewall"
FIREWALL_LOCAL_KEY = r"SYSTEM\CurrentControlSet\Services\SharedAccess\Parameters\FirewallPolicy"

DESKTOP_POLICY_KEY = r"Software\Policies\Microsoft\Windows\Control Panel\Desktop"
DESKTOP_KEY = r"Control Panel\Desktop"
INACTIVITY_POLICY_KEY = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System"

RegistryValue = str | int | None


def read_registry(hive: str, path: str, name: str) -> RegistryValue:
    """Return a string or integer value, or None when it does not exist."""
    if sys.platform != "win32":
        raise OSError("the registry only exists on Windows")
    import winreg

    root = winreg.HKEY_LOCAL_MACHINE if hive == "HKLM" else winreg.HKEY_CURRENT_USER
    try:
        with winreg.OpenKey(root, path) as key:
            value, _ = winreg.QueryValueEx(key, name)
    except FileNotFoundError:
        return None
    return value if isinstance(value, str | int) else None


def is_admin() -> bool:
    if sys.platform != "win32":
        return False
    import ctypes

    return bool(ctypes.windll.shell32.IsUserAnAdmin())


def disk_encryption() -> Finding:
    output = proc.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-Command", BITLOCKER_SCRIPT],
        timeout=POWERSHELL_TIMEOUT_S,
    )
    try:
        volume = json.loads(output.stdout)
        protection = volume["ProtectionStatus"]
    except (json.JSONDecodeError, KeyError, TypeError):
        if not is_admin():
            return Finding(
                status=Status.UNKNOWN, needs_admin=True, reason="BitLocker status needs admin"
            )
        return Finding(
            status=Status.UNKNOWN,
            reason="Get-BitLockerVolume returned no data",
            evidence={"stderr": output.stderr},
        )
    evidence = {"protection": str(protection), "volume_status": str(volume.get("VolumeStatus"))}
    if protection in PROTECTION_ON:
        return Finding(status=Status.PASS, evidence=evidence)
    if protection in PROTECTION_OFF:
        return Finding(status=Status.FAIL, evidence=evidence)
    return Finding(status=Status.UNKNOWN, reason="BitLocker protection unknown", evidence=evidence)


def _firewall_profile_enabled(profile_key: str) -> RegistryValue:
    policy = read_registry("HKLM", rf"{FIREWALL_POLICY_KEY}\{profile_key}", "EnableFirewall")
    if policy is not None:
        return policy
    return read_registry("HKLM", rf"{FIREWALL_LOCAL_KEY}\{profile_key}", "EnableFirewall")


def firewall_enabled() -> Finding:
    states = {name: _firewall_profile_enabled(key) for name, key in FIREWALL_PROFILES.items()}
    if None in states.values():
        return Finding(status=Status.UNKNOWN, reason="firewall profile state not found")
    evidence = {name: "on" if value == 1 else "off" for name, value in states.items()}
    status = Status.PASS if "off" not in evidence.values() else Status.FAIL
    return Finding(status=status, evidence=evidence)


def _desktop_setting(name: str) -> str:
    value = read_registry("HKCU", DESKTOP_POLICY_KEY, name)
    if value is None:
        value = read_registry("HKCU", DESKTOP_KEY, name)
    return "" if value is None else str(value)


def screen_lock() -> Finding:
    """Sleep with sign-in on wake may still lock, so no evidence means unknown, not fail."""
    inactivity = read_registry("HKLM", INACTIVITY_POLICY_KEY, "InactivityTimeoutSecs")
    if isinstance(inactivity, int) and 0 < inactivity <= MAX_SECONDS_UNTIL_LOCK:
        return Finding(status=Status.PASS, evidence={"inactivity_timeout_s": str(inactivity)})
    saver = {
        name: _desktop_setting(name)
        for name in ("ScreenSaveActive", "ScreenSaverIsSecure", "ScreenSaveTimeOut", "SCRNSAVE.EXE")
    }
    timeout = saver["ScreenSaveTimeOut"]
    secure_saver = (
        saver["ScreenSaveActive"] == "1"
        and saver["ScreenSaverIsSecure"] == "1"
        and saver["SCRNSAVE.EXE"] != ""
        and timeout.isdigit()
        and int(timeout) <= MAX_SECONDS_UNTIL_LOCK
    )
    if secure_saver:
        return Finding(status=Status.PASS, evidence=saver)
    return Finding(
        status=Status.UNKNOWN,
        reason="no locking screen saver or inactivity policy found",
        evidence=saver,
    )


COLLECTORS: dict[str, Collector] = {
    "disk_encryption": disk_encryption,
    "firewall_enabled": firewall_enabled,
    "screen_lock": screen_lock,
}
