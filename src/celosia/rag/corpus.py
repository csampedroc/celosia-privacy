"""Load the committed corpus of trusted guides and their front matter."""

import hashlib
from dataclasses import dataclass
from pathlib import Path

import yaml

from celosia.models import Lang

CORPUS_ROOT = Path(__file__).resolve().parent.parent / "corpus"
FRONT_MATTER_FIELDS = (
    "title",
    "url",
    "lang",
    "license",
    "license_url",
    "attribution",
    "retrieved_at",
    "sha256",
)


class CorpusError(Exception):
    pass


@dataclass(frozen=True)
class Document:
    doc_id: str
    title: str
    url: str
    lang: Lang
    license: str
    license_url: str
    attribution: str
    retrieved_at: str
    sha256: str
    body: str


def body_sha256(body: str) -> str:
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


def render_document(front_matter: dict[str, str], body: str) -> str:
    header = yaml.safe_dump(front_matter, allow_unicode=True, sort_keys=False)
    return f"---\n{header}---\n\n{body}"


def parse_document(text: str, doc_id: str) -> Document:
    try:
        _, header, body = text.split("---\n", 2)
        meta = yaml.safe_load(header)
    except (ValueError, yaml.YAMLError) as exc:
        raise CorpusError(f"{doc_id}: missing or invalid front matter") from exc
    missing = [field for field in FRONT_MATTER_FIELDS if not meta.get(field)]
    if missing:
        raise CorpusError(f"{doc_id}: front matter lacks {', '.join(missing)}")
    body = body.lstrip("\n")
    if body_sha256(body) != meta["sha256"]:
        raise CorpusError(f"{doc_id}: body does not match its sha256")
    fields = {field: str(meta[field]) for field in FRONT_MATTER_FIELDS if field != "lang"}
    return Document(doc_id=doc_id, lang=Lang(meta["lang"]), body=body, **fields)


def section_headings(body: str) -> list[str]:
    return [line.lstrip("#").strip() for line in body.splitlines() if line.startswith("##")]


def load_corpus(root: Path = CORPUS_ROOT) -> list[Document]:
    """Every Markdown guide under root; doc ids look like eff/es/keeping-your-data-safe."""
    return [
        parse_document(
            path.read_text(encoding="utf-8"), path.relative_to(root).with_suffix("").as_posix()
        )
        for path in sorted(root.glob("**/*.md"))
    ]
