from celosia.collectors import Collector, linux, macos, windows
from celosia.models import Platform

COLLECTORS: dict[Platform, dict[str, Collector]] = {
    Platform.WINDOWS: windows.COLLECTORS,
    Platform.MACOS: macos.COLLECTORS,
    Platform.LINUX: linux.COLLECTORS,
}


def find_collector(check_id: str, platform: Platform) -> Collector | None:
    return COLLECTORS[platform].get(check_id)
