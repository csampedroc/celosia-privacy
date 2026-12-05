from collections import defaultdict

import pytest
import yaml

from celosia.catalog import load_catalog
from celosia.models import Lang
from celosia.rag.corpus import (
    CORPUS_ROOT,
    CorpusError,
    body_sha256,
    load_corpus,
    parse_document,
    render_document,
    section_headings,
)

BODY = "# Title\n\n## Section\n\nText.\n"
FRONT_MATTER = {
    "title": "Title",
    "url": "https://ssd.eff.org/module/title",
    "lang": "en",
    "license": "CC BY 4.0",
    "license_url": "https://creativecommons.org/licenses/by/4.0/",
    "attribution": "EFF",
    "retrieved_at": "2026-12-05",
    "sha256": body_sha256(BODY),
}


def test_parses_rendered_document() -> None:
    document = parse_document(render_document(FRONT_MATTER, BODY), "eff/en/title")

    assert document.lang == Lang.EN
    assert document.body == BODY
    assert section_headings(document.body) == ["Section"]


@pytest.mark.parametrize(
    ("text", "error"),
    [
        (render_document(FRONT_MATTER, BODY + "tampered\n"), "does not match"),
        (render_document({**FRONT_MATTER, "license": ""}, BODY), "lacks license"),
        (BODY, "invalid front matter"),
    ],
)
def test_rejects_untrustworthy_documents(text: str, error: str) -> None:
    with pytest.raises(CorpusError, match=error):
        parse_document(text, "eff/en/title")


def test_committed_guides_come_in_matching_language_pairs() -> None:
    by_page: dict[str, dict[str, list[str]]] = defaultdict(dict)
    for document in load_corpus():
        source, lang, page = document.doc_id.split("/")
        assert (source, lang) == ("eff", document.lang.value)
        by_page[page][lang] = section_headings(document.body)

    assert by_page
    for page, headings in by_page.items():
        assert set(headings) == {"en", "es"}, page
        assert len(headings["en"]) == len(headings["es"]), page


def test_mapping_covers_every_check_with_existing_sections() -> None:
    mapping = yaml.safe_load((CORPUS_ROOT / "mapping.yaml").read_text(encoding="utf-8"))
    english = {
        document.doc_id.split("/")[-1]: section_headings(document.body)
        for document in load_corpus()
        if document.lang == Lang.EN
    }

    assert set(mapping) == {definition.id for definition in load_catalog()}
    for refs in mapping.values():
        for ref in refs:
            assert ref["section"] in english[ref["page"]], ref
