from celosia.catalog import load_catalog
from celosia.models import Lang
from celosia.rag.chunker import MAX_WORDS, chunk_definition, chunk_document, load_mapping
from celosia.rag.corpus import Document, load_corpus


def make_document(body: str) -> Document:
    return Document(
        doc_id="eff/en/guide",
        title="Guide",
        url="https://ssd.eff.org/module/guide",
        lang=Lang.EN,
        license="CC BY 4.0",
        license_url="https://creativecommons.org/licenses/by/4.0/",
        attribution="EFF",
        retrieved_at="2026-12-05",
        sha256="",
        body=body,
    )


def words(count: int, word: str = "word") -> str:
    return " ".join([word] * count)


def test_sections_become_chunks_named_after_their_heading() -> None:
    body = f"# Guide\n\n{words(200)}\n\n## Lock Your Screen\n\n{words(200)}\n"
    mapping = {("guide", 0): frozenset({"screen_lock"})}

    chunks = chunk_document(make_document(body), mapping)

    assert [c.chunk_id for c in chunks] == ["eff/en/guide#guide", "eff/en/guide#lock-your-screen"]
    assert [c.check_ids for c in chunks] == [frozenset(), frozenset({"screen_lock"})]


def test_short_sections_join_the_next_one() -> None:
    body = f"# Guide\n\n## Short\n\n{words(20)}\n\n## Next\n\n{words(200)}\n"
    mapping = {("guide", 1): frozenset({"firewall_enabled"})}

    chunks = chunk_document(make_document(body), mapping)

    assert len(chunks) == 1
    assert chunks[0].chunk_id == "eff/en/guide#short"
    assert chunks[0].check_ids == frozenset({"firewall_enabled"})


def test_long_sections_split_into_similar_parts() -> None:
    body = "# Guide\n\n## Long\n\n" + "\n\n".join(words(100) for _ in range(5)) + "\n"

    chunks = chunk_document(make_document(body), {})

    assert [c.chunk_id for c in chunks] == ["eff/en/guide#long-1", "eff/en/guide#long-2"]
    assert all(len(c.text.split()) <= MAX_WORDS for c in chunks)


def test_spanish_sections_inherit_english_mapping_by_position() -> None:
    mapping = load_mapping()
    spanish = next(d for d in load_corpus() if d.doc_id == "eff/es/how-to-encrypt-your-computer")

    mac = next(
        c for c in chunk_document(spanish, mapping) if c.chunk_id.endswith("#como-cifrar-tu-mac")
    )

    assert mac.check_ids == frozenset({"disk_encryption"})


def test_catalog_chunk_carries_why_and_every_fix() -> None:
    definition = next(d for d in load_catalog() if d.id == "firewall_enabled")

    chunk = chunk_definition(definition, Lang.ES)

    assert chunk.chunk_id == "celosia-catalog/es/firewall_enabled"
    assert definition.why.es in chunk.text
    assert all(fix.es in chunk.text for fix in definition.how_to_fix.values())
