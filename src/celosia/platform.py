import platform
import sys

from celosia.models import Platform


def current_platform() -> Platform | None:
    if sys.platform == "win32":
        return Platform.WINDOWS
    if sys.platform == "darwin":
        return Platform.MACOS
    if sys.platform.startswith("linux"):
        return Platform.LINUX
    return None


def os_name() -> str:
    detected = current_platform()
    return detected.value if detected else sys.platform


def os_version() -> str:
    if sys.platform == "darwin":
        return platform.mac_ver()[0]
    if sys.platform.startswith("linux"):
        try:
            return platform.freedesktop_os_release().get("PRETTY_NAME", platform.release())
        except OSError:
            return platform.release()
    return platform.version()
