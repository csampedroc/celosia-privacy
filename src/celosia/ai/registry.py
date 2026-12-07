"""The pinned model files Celosia may download, and where they live."""

from enum import StrEnum
from pathlib import Path
from typing import Literal

import platformdirs
import yaml
from pydantic import BaseModel, ConfigDict, Field

MODELS_FILE = Path(__file__).resolve().parent / "models.yaml"
PINNED_URL = r"^https://huggingface\.co/[\w.-]+/[\w.-]+/resolve/[0-9a-f]{40}/[\w.-]+\.gguf$"


class ModelSpec(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str = Field(pattern=r"^[a-z0-9][a-z0-9.-]*$")
    role: Literal["llm", "embedding"]
    license: Literal["apache-2.0", "mit"]
    url: str = Field(pattern=PINNED_URL)
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    size: int = Field(gt=0)
    selected: bool
    score: float | None

    @property
    def filename(self) -> str:
        return self.url.rsplit("/", 1)[-1]


class ModelState(StrEnum):
    INSTALLED = "installed"
    INCOMPLETE = "incomplete"
    MISSING = "missing"


def load_models() -> list[ModelSpec]:
    raw = yaml.safe_load(MODELS_FILE.read_text(encoding="utf-8"))
    return [ModelSpec.model_validate(entry) for entry in raw["models"]]


def models_dir() -> Path:
    return Path(platformdirs.user_data_dir("celosia", appauthor=False)) / "models"


def model_state(spec: ModelSpec, directory: Path) -> ModelState:
    path = directory / spec.filename
    if not path.is_file():
        return ModelState.MISSING
    return ModelState.INSTALLED if path.stat().st_size == spec.size else ModelState.INCOMPLETE
