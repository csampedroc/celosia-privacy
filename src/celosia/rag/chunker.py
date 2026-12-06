"""Split trusted guides and catalog texts into citable chunks."""

import math
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

import yaml

from celosia.models import CheckDefinition, Lang
from celosia.rag.corpus import CORPUS_ROOT, Document, section_headings

MIN_WORDS = 150
MAX_WORDS = 350
CATALOG_SOURCE = "celosia-catalog"


@dataclass(frozen=True)
class Chunk:
    chunk_id: str
    lang: Lang
    title: str
    url: str
    text: str
    check_ids: frozenset[str]


@dataclass(frozen=True)
class _Section:
    heading: str
    text: str
    check_ids: frozenset[str]

    @property
    def words(self) -> int:
        return len(self.text.split())


def slugify(text: str) -> str:
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", ascii_text.lower()).strip("-")


def load_mapping(root: Path = CORPUS_ROOT) -> dict[tuple[str, int], frozenset[str]]:
    """Map (page, section position) to check ids; positions come from the English headings."""
    raw = yaml.safe_load((root / "mapping.yaml").read_text(encoding="utf-8"))
    english = {
        path.stem: section_headings(path.read_text(encoding="utf-8"))
        for path in (root / "eff" / "en").glob("*.md")
    }
    mapping: dict[tuple[str, int], set[str]] = {}
    for check_id, refs in raw.items():
        for ref in refs:
            key = (ref["page"], english[ref["page"]].index(ref["section"]))
            mapping.setdefault(key, set()).add(check_id)
    return {key: frozenset(ids) for key, ids in mapping.items()}


def _sections(document: Document, mapping: dict[tuple[str, int], frozenset[str]]) -> list[_Section]:
    page = document.doc_id.rsplit("/", 1)[-1]
    parts = re.split(r"^#{2,3} (.+)$", document.body, flags=re.MULTILINE)
    intro = parts[0].split("\n", 1)[-1] if parts[0].startswith("# ") else parts[0]
    sections = [_Section(document.title, intro.strip(), frozenset())]
    for position, (heading, text) in enumerate(zip(parts[1::2], parts[2::2], strict=True)):
        ids = mapping.get((page, position), frozenset())
        sections.append(_Section(heading.strip(), f"{heading.strip()}\n\n{text.strip()}", ids))
    return [section for section in sections if section.text]


def _pack(sections: list[_Section]) -> list[_Section]:
    """Merge short neighbours so every chunk carries enough context."""
    packed: list[_Section] = []
    for section in sections:
        previous = packed[-1] if packed else None
        if previous and previous.words < MIN_WORDS and previous.words + section.words <= MAX_WORDS:
            packed[-1] = _Section(
                previous.heading,
                f"{previous.text}\n\n{section.text}",
                previous.check_ids | section.check_ids,
            )
        else:
            packed.append(section)
    return packed


def _split(text: str) -> list[str]:
    """Cut a long section at paragraph breaks into parts of similar length."""
    words = len(text.split())
    target = words / math.ceil(words / MAX_WORDS)
    parts: list[str] = []
    current: list[str] = []
    for paragraph in text.split("\n\n"):
        current.append(paragraph)
        if len(" ".join(current).split()) >= target:
            parts.append("\n\n".join(current))
            current = []
    if current:
        parts.append("\n\n".join(current))
    return parts


def chunk_document(
    document: Document, mapping: dict[tuple[str, int], frozenset[str]]
) -> list[Chunk]:
    chunks: list[Chunk] = []
    for section in _pack(_sections(document, mapping)):
        base_id = f"{document.doc_id}#{slugify(section.heading)}"
        parts = _split(section.text)
        for number, text in enumerate(parts, start=1):
            chunk_id = base_id if len(parts) == 1 else f"{base_id}-{number}"
            chunks.append(
                Chunk(
                    chunk_id,
                    document.lang,
                    f"{document.title} — {section.heading}",
                    document.url,
                    text,
                    section.check_ids,
                )
            )
    return chunks


def chunk_definition(definition: CheckDefinition, lang: Lang) -> Chunk:
    fixes = "\n".join(
        f"- {platform.value}: {fix.get(lang)}" for platform, fix in definition.how_to_fix.items()
    )
    return Chunk(
        chunk_id=f"{CATALOG_SOURCE}/{lang.value}/{definition.id}",
        lang=lang,
        title=definition.title.get(lang),
        url=definition.sources[0].url,
        text=f"{definition.title.get(lang)}\n\n{definition.why.get(lang)}\n\n{fixes}",
        check_ids=frozenset({definition.id}),
    )
