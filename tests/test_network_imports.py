import ast
from pathlib import Path

NETWORK_MODULES = {
    "socket",
    "ssl",
    "urllib.request",
    "http.client",
    "requests",
    "httpx",
    "urllib3",
    "aiohttp",
}
ALLOWED = {Path("ai/download.py")}
SOURCE = Path(__file__).resolve().parent.parent / "src" / "celosia"


def imported_modules(path: Path) -> set[str]:
    names: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.add(node.module)
            names.update(f"{node.module}.{alias.name}" for alias in node.names)
    return names


def test_only_the_downloader_imports_network_modules() -> None:
    offenders = {
        path.relative_to(SOURCE).as_posix()
        for path in SOURCE.rglob("*.py")
        if path.relative_to(SOURCE) not in ALLOWED and imported_modules(path) & NETWORK_MODULES
    }

    assert offenders == set()
    assert imported_modules(SOURCE / "ai" / "download.py") & NETWORK_MODULES
