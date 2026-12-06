"""Pick the chunks that best explain a check, from trusted fields only."""

from celosia.catalog import load_catalog
from celosia.i18n import REASONS
from celosia.models import CheckDefinition, Lang, Platform, Reason
from celosia.rag.bm25 import BM25
from celosia.rag.chunker import Chunk, chunk_definition, chunk_document, load_mapping
from celosia.rag.corpus import load_corpus

RRF_K = 60
MAPPING_BONUS = 1 / RRF_K
TOP_K = 4
PLATFORM_TERMS = {
    Platform.WINDOWS: "Windows",
    Platform.MACOS: "Mac macOS",
    Platform.LINUX: "Linux Ubuntu",
}


def build_query(
    definition: CheckDefinition, platform: Platform, lang: Lang, reason: Reason | None = None
) -> str:
    parts = [definition.title.get(lang), definition.why.get(lang), PLATFORM_TERMS[platform]]
    if platform in definition.how_to_fix:
        parts.append(definition.how_to_fix[platform].get(lang))
    if reason:
        parts.append(REASONS[reason][lang])
    return " ".join(parts)


def fuse(rankings: list[list[int]], boosted: set[int]) -> list[int]:
    """Reciprocal rank fusion plus a bonus for chunks mapped to the check."""
    scores: dict[int, float] = {}
    for ranking in rankings:
        for rank, index in enumerate(ranking, start=1):
            scores[index] = scores.get(index, 0.0) + 1 / (RRF_K + rank)
    for index in boosted:
        scores[index] = scores.get(index, 0.0) + MAPPING_BONUS
    return sorted(scores, key=lambda index: (-scores[index], index))


class Retriever:
    def __init__(self, chunks: list[Chunk]) -> None:
        self._chunks = {lang: [c for c in chunks if c.lang == lang] for lang in Lang}
        self._bm25 = {
            lang: BM25([f"{c.title}\n{c.text}" for c in group])
            for lang, group in self._chunks.items()
        }

    def search(
        self, query: str, lang: Lang, check_id: str, k: int = TOP_K, use_mapping: bool = True
    ) -> list[Chunk]:
        chunks = self._chunks[lang]
        scores = self._bm25[lang].scores(query)
        ranking = sorted(
            (i for i, score in enumerate(scores) if score > 0), key=lambda i: -scores[i]
        )
        boosted = {
            i for i, chunk in enumerate(chunks) if use_mapping and check_id in chunk.check_ids
        }
        return [chunks[i] for i in fuse([ranking], boosted)[:k]]


def all_chunks() -> list[Chunk]:
    mapping = load_mapping()
    guides = [chunk for document in load_corpus() for chunk in chunk_document(document, mapping)]
    catalog = [chunk_definition(definition, lang) for definition in load_catalog() for lang in Lang]
    return guides + catalog
