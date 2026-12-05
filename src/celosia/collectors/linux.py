import json
import os
import re
from pathlib import Path
from typing import Any

from celosia import proc
from celosia.collectors import Collector, judge_lock_delay
from celosia.models import Finding, Status

FIREWALL_UNITS = ("ufw", "firewalld", "nftables")
UFW_CONFIG = Path("/etc/ufw/ufw.conf")
KDE_DEFAULT_TIMEOUT_MIN = 5


def _root_lineage(nodes: list[dict[str, Any]], ancestors: tuple[str, ...]) -> tuple[str, ...]:
    for node in nodes:
        lineage = (*ancestors, str(node.get("type")))
        mounts = node.get("mountpoints") or [node.get("mountpoint")]
        if "/" in mounts:
            return lineage
        found = _root_lineage(node.get("children", []), lineage)
        if found:
            return found
    return ()


def disk_encryption() -> Finding:
    output = proc.run(["lsblk", "-J", "-o", "NAME,TYPE,MOUNTPOINT"])
    try:
        devices = json.loads(output.stdout)["blockdevices"]
    except (json.JSONDecodeError, KeyError, TypeError):
        return Finding(status=Status.UNKNOWN, reason="unexpected lsblk output")
    lineage = _root_lineage(devices, ())
    if not lineage:
        return Finding(status=Status.UNKNOWN, reason="root filesystem is not on a block device")
    evidence = {"root_device_chain": " > ".join(lineage)}
    status = Status.PASS if "crypt" in lineage else Status.FAIL
    return Finding(status=status, evidence=evidence)


def _ufw_enabled_in_config() -> bool:
    """The ufw service stays active after ufw disable, so the config file decides."""
    try:
        config = UFW_CONFIG.read_text(encoding="utf-8")
    except OSError:
        return False
    return re.search(r"^ENABLED=yes\s*$", config, re.MULTILINE) is not None


def firewall_enabled() -> Finding:
    states = proc.run(["systemctl", "is-active", *FIREWALL_UNITS]).stdout.split()
    if len(states) != len(FIREWALL_UNITS):
        return Finding(status=Status.UNKNOWN, reason="unexpected systemctl output")
    evidence = dict(zip(FIREWALL_UNITS, states, strict=True))
    if evidence["ufw"] == "active" and not _ufw_enabled_in_config():
        evidence["ufw"] = "active (disabled in ufw.conf)"
    status = Status.PASS if "active" in evidence.values() else Status.FAIL
    return Finding(status=status, evidence=evidence)


def _gsetting(schema: str, key: str) -> str:
    return proc.run(["gsettings", "get", schema, key]).stdout.strip()


def _gnome_screen_lock() -> Finding:
    enabled = _gsetting("org.gnome.desktop.screensaver", "lock-enabled")
    idle = _gsetting("org.gnome.desktop.session", "idle-delay").removeprefix("uint32 ")
    delay = _gsetting("org.gnome.desktop.screensaver", "lock-delay").removeprefix("uint32 ")
    evidence = {"lock_enabled": enabled, "idle_delay_s": idle, "lock_delay_s": delay}
    if enabled == "false":
        return Finding(status=Status.FAIL, evidence=evidence)
    if enabled != "true" or not idle.isdigit() or not delay.isdigit():
        return Finding(
            status=Status.UNKNOWN, reason="unexpected gsettings output", evidence=evidence
        )
    never_idle = int(idle) == 0
    return judge_lock_delay(None if never_idle else int(idle) + int(delay), evidence)


def _kde_setting(key: str) -> str:
    args = ["--file", "kscreenlockerrc", "--group", "Daemon", "--key", key]
    try:
        return proc.run(["kreadconfig6", *args]).stdout.strip()
    except proc.CommandNotFoundError:
        return proc.run(["kreadconfig5", *args]).stdout.strip()


def _kde_screen_lock() -> Finding:
    autolock = _kde_setting("Autolock")
    timeout = _kde_setting("Timeout")
    evidence = {"autolock": autolock or "default", "timeout_min": timeout or "default"}
    if autolock == "false":
        return Finding(status=Status.FAIL, evidence=evidence)
    minutes = int(timeout) if timeout.isdigit() else KDE_DEFAULT_TIMEOUT_MIN
    return judge_lock_delay(minutes * 60 if minutes else None, evidence)


def screen_lock() -> Finding:
    desktops = os.environ.get("XDG_CURRENT_DESKTOP", "").lower().split(":")
    if "gnome" in desktops:
        return _gnome_screen_lock()
    if "kde" in desktops:
        return _kde_screen_lock()
    return Finding(
        status=Status.UNKNOWN,
        reason="unsupported desktop",
        evidence={"desktop": ":".join(desktops)},
    )


COLLECTORS: dict[str, Collector] = {
    "disk_encryption": disk_encryption,
    "firewall_enabled": firewall_enabled,
    "screen_lock": screen_lock,
}
