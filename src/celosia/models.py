import unicodedata
from datetime import datetime
from enum import StrEnum
from typing import Annotated, Self

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, model_validator

MAX_EVIDENCE_CHARS = 200


class Platform(StrEnum):
    WINDOWS = "windows"
    MACOS = "macos"
    LINUX = "linux"


class Lang(StrEnum):
    ES = "es"
    EN = "en"


class Category(StrEnum):
    BOOT = "boot"
    LOCAL_MACHINE = "local_machine"
    ENCRYPTION = "encryption"
    BROWSER = "browser"
    NETWORK = "network"
    IDENTITY = "identity"


class Severity(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class Status(StrEnum):
    PASS = "pass"
    FAIL = "fail"
    UNKNOWN = "unknown"
    NOT_APPLICABLE = "not_applicable"


class Reason(StrEnum):
    COMMAND_NOT_FOUND = "command_not_found"
    COMMAND_TIMED_OUT = "command_timed_out"
    NEEDS_ADMIN = "needs_admin"
    COLLECTOR_ERROR = "collector_error"
    UNEXPECTED_OUTPUT = "unexpected_output"
    NO_STATE_REPORTED = "no_state_reported"
    ROOT_NOT_ON_BLOCK_DEVICE = "root_not_on_block_device"
    UNSUPPORTED_DESKTOP = "unsupported_desktop"
    NO_LOCK_SETTING_FOUND = "no_lock_setting_found"


def clip(text: str) -> str:
    """Strip control characters and truncate untrusted system text."""
    printable = "".join(" " if unicodedata.category(ch).startswith("C") else ch for ch in text)
    return printable.strip()[:MAX_EVIDENCE_CHARS]


def _clip_values(evidence: dict[str, str]) -> dict[str, str]:
    return {clip(key): clip(value) for key, value in evidence.items()}


Evidence = Annotated[dict[str, str], AfterValidator(_clip_values)]


class Localized(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    es: str = Field(min_length=1)
    en: str = Field(min_length=1)

    def get(self, lang: Lang) -> str:
        return self.es if lang == Lang.ES else self.en


class Source(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    title: str = Field(min_length=1)
    url: str = Field(pattern=r"^https://")


class CheckDefinition(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    id: str = Field(pattern=r"^[a-z][a-z0-9_]*$")
    version: int = Field(ge=1)
    category: Category
    severity: Severity
    platforms: list[Platform] = Field(min_length=1)
    title: Localized
    why: Localized
    how_to_fix: dict[Platform, Localized]
    sources: list[Source] = Field(min_length=1)

    @model_validator(mode="after")
    def _every_platform_has_fix(self) -> Self:
        missing = set(self.platforms) - set(self.how_to_fix)
        if missing:
            raise ValueError(f"how_to_fix missing for: {', '.join(sorted(missing))}")
        return self


class Finding(BaseModel):
    """What a collector observed, before the runner adds identity and timing."""

    status: Status
    needs_admin: bool = False
    reason: Reason | None = None
    evidence: Evidence = Field(default_factory=dict)


class CheckResult(BaseModel):
    check_id: str
    status: Status
    platform: str
    needs_admin: bool = False
    reason: Reason | None = None
    evidence: Evidence = Field(default_factory=dict)
    duration_ms: int = Field(ge=0)


class ScanReport(BaseModel):
    celosia_version: str
    os: str
    os_version: str
    generated_at: datetime
    results: list[CheckResult]
