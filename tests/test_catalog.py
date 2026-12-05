import pytest
import yaml

from celosia import registry
from celosia.catalog import CatalogError, load_catalog, parse_definition
from celosia.models import Platform

VALID = {
    "id": "sample",
    "version": 1,
    "category": "network",
    "severity": "low",
    "platforms": ["linux"],
    "title": {"es": "Título", "en": "Title"},
    "why": {"es": "Por qué", "en": "Why"},
    "how_to_fix": {"linux": {"es": "Arreglo", "en": "Fix"}},
    "sources": [{"title": "EFF", "url": "https://ssd.eff.org/"}],
}


@pytest.fixture(autouse=True)
def sample_collector(monkeypatch: pytest.MonkeyPatch) -> None:
    linux = {**registry.COLLECTORS[Platform.LINUX], "sample": lambda: None}
    monkeypatch.setitem(registry.COLLECTORS, Platform.LINUX, linux)


def test_shipped_catalog_is_valid() -> None:
    ids = [definition.id for definition in load_catalog()]

    assert ids == ["disk_encryption", "firewall_enabled", "screen_lock"]


def test_valid_definition_parses() -> None:
    assert parse_definition(yaml.safe_dump(VALID), "sample").id == "sample"


@pytest.mark.parametrize(
    ("change", "stem"),
    [
        ({"title": {"es": "Solo español"}}, "sample"),
        ({"platforms": ["linux", "macos"]}, "sample"),
        ({"command": "rm -rf /"}, "sample"),
        ({}, "other_name"),
        (
            {
                "id": "sample",
                "platforms": ["windows"],
                "how_to_fix": VALID["how_to_fix"] | {"windows": {"es": "a", "en": "b"}},
            },
            "sample",
        ),
        ({"severity": "critical"}, "sample"),
    ],
    ids=[
        "missing-language",
        "platform-without-fix",
        "commands-not-allowed",
        "id-differs-from-file",
        "no-collector-registered",
        "bad-enum",
    ],
)
def test_invalid_definition_is_rejected(change: dict[str, object], stem: str) -> None:
    with pytest.raises(CatalogError):
        parse_definition(yaml.safe_dump(VALID | change), stem)


def test_malformed_yaml_is_rejected() -> None:
    with pytest.raises(CatalogError):
        parse_definition("id: [unclosed", "sample")
