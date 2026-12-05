from importlib.resources import files

import yaml
from pydantic import ValidationError

from celosia.models import CheckDefinition
from celosia.registry import find_collector


class CatalogError(Exception):
    pass


def parse_definition(text: str, file_stem: str) -> CheckDefinition:
    try:
        definition = CheckDefinition.model_validate(yaml.safe_load(text))
    except (yaml.YAMLError, ValidationError) as exc:
        raise CatalogError(f"{file_stem}: {exc}") from exc
    if definition.id != file_stem:
        raise CatalogError(f"{file_stem}: id '{definition.id}' must match the file name")
    unregistered = [p for p in definition.platforms if find_collector(definition.id, p) is None]
    if unregistered:
        names = ", ".join(unregistered)
        raise CatalogError(f"{file_stem}: no collector registered for {names}")
    return definition


def load_catalog() -> list[CheckDefinition]:
    yaml_files = sorted(
        (
            entry
            for entry in (files("celosia") / "catalog").iterdir()
            if entry.name.endswith(".yaml")
        ),
        key=lambda entry: entry.name,
    )
    return [
        parse_definition(entry.read_text(encoding="utf-8"), entry.name.removesuffix(".yaml"))
        for entry in yaml_files
    ]
